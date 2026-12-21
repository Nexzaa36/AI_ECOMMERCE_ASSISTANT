
import json
import math
import re
from pathlib import Path
from typing import List, Optional

import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from llm_service import GroqLLMService
from product_service import get_product_service


app = FastAPI(title="ShopMate AI API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

service = get_product_service()
_llm_instance = None


# =========================================================
# LLM
# =========================================================

def get_llm():
    global _llm_instance

    if _llm_instance is None:
        try:
            _llm_instance = GroqLLMService()
        except Exception as err:
            print(
                f"[ShopMate API] LLM initialization error: "
                f"{type(err).__name__}: {err}"
            )
            return None

    return _llm_instance


# =========================================================
# REQUEST MODELS
# =========================================================

class ChatRequest(BaseModel):
    prompt: str
    category: Optional[str] = None
    max_budget: Optional[float] = None
    brands: List[str] = Field(default_factory=list)
    min_rating: float = 0.0
    in_stock_only: bool = False
    compare_ids: List[str] = Field(default_factory=list)
    last_inline_ids: List[str] = Field(default_factory=list)
    history: List[dict] = Field(default_factory=list)


class QARequest(BaseModel):
    question: str
    product_ids: List[str] = Field(default_factory=list)


# =========================================================
# GENERAL HELPERS
# =========================================================

def clean_str(value) -> str:
    if value is None:
        return ""

    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass

    result = str(value).strip()

    if result.lower() in {"nan", "none", "null"}:
        return ""

    return result


def normalise_text(value: str) -> str:
    return re.sub(r"\s+", " ", clean_str(value)).strip().casefold()


def normalise_category(value: Optional[str]) -> Optional[str]:
    if not value or value.strip().lower() == "all":
        return None

    aliases = {
        "laptop": "Laptop",
        "laptops": "Laptop",
        "smartphone": "Smartphone",
        "smartphones": "Smartphone",
        "phone": "Smartphone",
        "phones": "Smartphone",
        "mobile": "Smartphone",
        "headphone": "Headphones",
        "headphones": "Headphones",
        "earbud": "Earbuds",
        "earbuds": "Earbuds",
    }

    return aliases.get(value.strip().lower(), value.strip())


def get_catalogue_brands() -> List[str]:
    products = service.products

    if products is None or "brand" not in products.columns:
        return []

    brands = (
        products["brand"]
        .dropna()
        .astype(str)
        .str.strip()
    )

    return sorted(
        {brand for brand in brands if brand},
        key=len,
        reverse=True,
    )


def detect_brands(prompt: str) -> List[str]:
    """
    Detect brand names using the actual catalogue.

    Longer names are checked first to avoid matching a shorter
    brand inside a longer brand name.
    """

    text = normalise_text(prompt)
    detected = []

    for brand in get_catalogue_brands():
        brand_normalised = normalise_text(brand)

        if not brand_normalised:
            continue

        pattern = (
            r"(?<![a-z0-9])"
            + re.escape(brand_normalised)
            + r"(?![a-z0-9])"
        )

        if re.search(pattern, text):
            detected.append(brand)

    return detected


def match_requested_brands(
    requested: List[str],
    prompt: str,
) -> List[str]:
    """
    Combine explicitly supplied UI brands and brands detected
    in the natural-language prompt.
    """

    available = get_catalogue_brands()
    result = []

    for requested_brand in requested:
        requested_normalised = normalise_text(requested_brand)

        for available_brand in available:
            if normalise_text(available_brand) == requested_normalised:
                result.append(available_brand)
                break

    for detected in detect_brands(prompt):
        if not any(
            normalise_text(detected) == normalise_text(existing)
            for existing in result
        ):
            result.append(detected)

    return result


def extract_requested_count(text: str) -> Optional[int]:
    number_words = {
        "one": 1,
        "two": 2,
        "three": 3,
        "four": 4,
        "five": 5,
        "six": 6,
        "seven": 7,
        "eight": 8,
        "nine": 9,
        "ten": 10,
    }

    cleaned = re.sub(
        r"₹?\s*\d[\d,]*(?:\.\d+)?\s*(?:k|l|lakh|lakhs)\b",
        " ",
        text,
        flags=re.I,
    )

    cleaned = re.sub(r"\b\d{4,}\b", " ", cleaned)

    number_token = (
        r"(\d+|one|two|three|four|five|six|seven|eight|nine|ten)"
    )

    patterns = [
        rf"\b(?:best|top|first|cheapest|lowest|highest|show|tell|give|pick|list|any|recommend|suggest)"
        rf"\s+(?:me\s+)?(?:the\s+)?{number_token}\b",

        rf"\b{number_token}\s+(?:best|top|cheapest|lowest|highest|models?|items?|products?|options?|laptops?|phones?|smartphones?|headphones?|earbuds?)\b",
    ]

    for pattern in patterns:
        match = re.search(pattern, cleaned, flags=re.I)

        if match:
            raw = match.group(1).lower()

            value = (
                number_words.get(raw)
                if not raw.isdigit()
                else int(raw)
            )

            if value and 1 <= value <= 10:
                return value

    return None


def is_generic_ranking_query(text: str) -> bool:
    ignored = {
        "tell", "me", "show", "give", "pick", "find", "list",
        "recommend", "suggest", "the", "a", "an", "of", "in",
        "for", "with", "under", "below", "within", "upto",
        "best", "top", "good", "great", "cheapest", "cheap",
        "lowest", "highest", "expensive", "costliest", "low",
        "high", "price", "budget", "affordable", "any",
        "option", "options", "model", "models", "product",
        "products", "item", "items", "laptop", "laptops",
        "smartphone", "smartphones", "phone", "phones",
        "headphone", "headphones", "earbud", "earbuds",
        "rs", "inr",
    }

    cleaned = re.sub(
        r"₹?\s*\d[\d,]*(?:\.\d+)?\s*(?:k|l|lakh|lakhs)?",
        " ",
        text.lower(),
    )

    tokens = re.findall(r"[a-z]+", cleaned)

    # Brand names are not generic ranking words.
    detected_brands = detect_brands(text)
    brand_tokens = {
        token
        for brand in detected_brands
        for token in re.findall(r"[a-z]+", brand.lower())
    }

    remaining = [
        token
        for token in tokens
        if token not in ignored
        and token not in brand_tokens
    ]

    return not remaining


# =========================================================
# CONVERSATION CONTEXT
# =========================================================

def get_history_text(history: List[dict]) -> str:
    """
    Extract recent conversational text.

    Supports common frontend message formats.
    """

    parts = []

    for message in history[-10:]:
        if not isinstance(message, dict):
            continue

        content = (
            message.get("content")
            or message.get("text")
            or message.get("message")
            or ""
        )

        if isinstance(content, str) and content.strip():
            role = message.get("role", message.get("sender", ""))
            parts.append(f"{role}: {content.strip()}")

    return "\n".join(parts)


def get_previous_category(
    history: List[dict],
) -> Optional[str]:
    for message in reversed(history):
        if not isinstance(message, dict):
            continue

        content = (
            message.get("content")
            or message.get("text")
            or message.get("message")
            or ""
        )

        if not isinstance(content, str):
            continue

        detected = detect_category(content)

        if detected:
            return detected

    return None


def detect_category(text: str) -> Optional[str]:
    text = text.lower()

    patterns = [
        (r"\b(laptops?|notebooks?)\b", "Laptop"),
        (r"\b(smartphones?|mobiles?|phones?)\b", "Smartphone"),
        (r"\bheadphones?\b", "Headphones"),
        (r"\bearbuds?\b", "Earbuds"),
    ]

    for pattern, category in patterns:
        if re.search(pattern, text):
            return category

    return None


def is_cheaper_followup(text: str) -> bool:
    return bool(
        re.search(
            r"\b(cheaper|less expensive|lower priced|lower price|"
            r"more affordable|lower budget)\b",
            text.lower(),
        )
    )


def is_comparison_request(text: str) -> bool:
    return bool(
        re.search(
            r"\b(compare|comparison|compare these|compare them)\b",
            text.lower(),
        )
    )


def get_previous_products(ids: List[str]) -> List[dict]:
    products = []

    for product_id in ids:
        product = service.get_product_by_id(product_id)

        if product:
            products.append(serialize_product(product))

    return products


# =========================================================
# PRODUCT SERIALIZATION
# =========================================================

def serialize_product(product: dict) -> dict:
    raw_specs = product.get("specs")

    if isinstance(raw_specs, str):
        try:
            specs = json.loads(raw_specs)
        except (ValueError, TypeError):
            specs = {}
    elif isinstance(raw_specs, dict):
        specs = raw_specs
    else:
        specs = {}

    if not isinstance(specs, dict):
        specs = {}

    # Prefer effective price returned by ProductService.
    price_value = product.get("matched_price_inr")

    if price_value is None:
        price_value = product.get("price_inr")

    try:
        price_float = float(price_value)
        price = (
            int(price_float)
            if math.isfinite(price_float) and price_float > 0
            else 0
        )
    except (TypeError, ValueError, OverflowError):
        price = 0

    try:
        rating_float = float(product.get("rating", 0) or 0)
        rating = (
            round(rating_float, 1)
            if math.isfinite(rating_float)
            else 0.0
        )
    except (TypeError, ValueError, OverflowError):
        rating = 0.0

    try:
        reviews_float = float(product.get("num_reviews", 0) or 0)
        reviews = (
            int(reviews_float)
            if math.isfinite(reviews_float)
            else 0
        )
    except (TypeError, ValueError, OverflowError):
        reviews = 0

    stock_value = product.get("in_stock", True)

    if isinstance(stock_value, bool):
        in_stock = stock_value
    else:
        in_stock = clean_str(stock_value).lower() not in {
            "false", "0", "no", "out of stock"
        }

    return {
        "id": clean_str(product.get("product_id")),
        "name": clean_str(product.get("name")),
        "brand": clean_str(product.get("brand")),
        "category": clean_str(product.get("category")),
        "price": price,
        "rating": rating,
        "reviews": reviews,
        "in_stock": in_stock,
        "specs": specs,
        "best_for": clean_str(product.get("best_for")),
        "description": clean_str(product.get("description")),
        "image_url": clean_str(product.get("image_url")),
    }


# =========================================================
# FILTERING AND RANKING
# =========================================================

def apply_filters(
    products: List[dict],
    brands: List[str],
    max_budget: Optional[float],
    min_rating: float,
    in_stock_only: bool,
) -> List[dict]:

    accepted_brands = {
        normalise_text(brand)
        for brand in brands
    }

    result = []

    for product in products:

        if accepted_brands and (
            normalise_text(product["brand"]) not in accepted_brands
        ):
            continue

        if max_budget is not None:
            if product["price"] <= 0 or product["price"] > max_budget:
                continue

        if min_rating > 0 and product["rating"] < min_rating:
            continue

        if in_stock_only and not product["in_stock"]:
            continue

        result.append(product)

    return result


def dedupe_variants(products: List[dict]) -> List[dict]:
    seen = set()
    unique = []

    for product in products:
        base_name = (
            product["name"]
            .split("(")[0]
            .strip()
            .lower()
        )

        key = (
            normalise_text(product["brand"]),
            base_name,
        )

        if key in seen:
            continue

        seen.add(key)
        unique.append(product)

    return unique


def sort_products(
    products: List[dict],
    prompt: str,
) -> List[dict]:

    text = prompt.lower()

    wants_low = bool(
        re.search(
            r"\b(low price|lowest|low budget|cheap|cheapest|affordable|cheaper)\b",
            text,
        )
    )

    wants_high = bool(
        re.search(
            r"\b(high price|highest|expensive|costliest|premium|flagship)\b",
            text,
        )
    )

    wants_top_rated = bool(
        re.search(
            r"\b(best|top|highest rated|top rated)\b",
            text,
        )
    )

    if wants_low:
        return sorted(
            products,
            key=lambda p: (
                not p["in_stock"],
                p["price"] if p["price"] > 0 else float("inf"),
                -p["rating"],
            ),
        )

    if wants_high:
        return sorted(
            products,
            key=lambda p: (
                not p["in_stock"],
                -p["price"],
                -p["rating"],
            ),
        )

    if wants_top_rated:
        return sorted(
            products,
            key=lambda p: (
                not p["in_stock"],
                -p["rating"],
                -p["reviews"],
            ),
        )

    return products


# =========================================================
# API: HEALTH
# =========================================================

@app.get("/api/health")
def health():
    summary = service.get_catalogue_summary()

    return {
        "status": "ok",
        "total_products": summary.get("total_products", 0),
        "categories": summary.get("categories", {}),
    }


# =========================================================
# API: PRODUCTS
# =========================================================

@app.get("/api/products")
def list_products(
    category: Optional[str] = None,
    brand: Optional[str] = None,
    max_budget: Optional[float] = None,
    min_rating: float = 0.0,
    in_stock_only: bool = False,
):

    cat = normalise_category(category)

    df = service.get_products(
        category=cat,
        limit=10000,
    )

    if df.empty:
        return {"products": []}

    products = [
        serialize_product(row)
        for row in df.to_dict(orient="records")
    ]

    brands = [brand] if brand else []

    products = apply_filters(
        products,
        brands,
        max_budget,
        min_rating,
        in_stock_only,
    )

    return {"products": products}


# =========================================================
# API: PRODUCT QUESTIONS
# =========================================================

@app.post("/api/qa")
def product_qa(req: QARequest):

    products = get_previous_products(req.product_ids[:6])

    if not products:
        raise HTTPException(
            status_code=404,
            detail="No matching products found.",
        )

    instruction = (
        "You are ShopMate AI, a grounded electronics shopping assistant. "
        "Answer using ONLY the supplied catalogue JSON. "
        "Be concise, direct and honest. "
        "Never invent specifications, accessories, warranty details, "
        "availability or prices. "
        "If a requested detail is absent, clearly say it is not listed "
        "in the catalogue."
    )

    prompt = (
        f"User question: {req.question}\n\n"
        f"Catalogue products:\n"
        f"{json.dumps(products, ensure_ascii=False)}"
    )

    llm = get_llm()

    answer = None

    if llm:
        try:
            answer = llm.generate_response(
                prompt=prompt,
                system_instruction=instruction,
            )
        except Exception as err:
            print(
                f"[ShopMate API] QA error: "
                f"{type(err).__name__}: {err}"
            )

    if not answer:
        answer = (
            "I couldn't retrieve a reliable answer for that question "
            "from the available catalogue details."
        )

    return {"answer": answer}


# =========================================================
# API: CHAT
# =========================================================

@app.post("/api/chat")
def chat_endpoint(req: ChatRequest):

    prompt = req.prompt.strip()

    if not prompt:
        return {
            "reply": (
                "Ask me about laptops, smartphones, headphones, "
                "or earbuds."
            ),
            "products": [],
        }

    # -----------------------------------------------------
    # 1. Resolve category
    # -----------------------------------------------------

    category = normalise_category(req.category)

    if category is None:
        category = detect_category(prompt)

    if category is None:
        category = get_previous_category(req.history)

    # -----------------------------------------------------
    # 2. Resolve brand
    # -----------------------------------------------------

    brands = match_requested_brands(
        req.brands,
        prompt,
    )

    # -----------------------------------------------------
    # 3. Resolve requested count
    # -----------------------------------------------------

    requested_count = extract_requested_count(prompt)
    limit = requested_count or 4

    # -----------------------------------------------------
    # 4. Retrieve previous products for follow-ups
    # -----------------------------------------------------

    previous_products = get_previous_products(
        req.last_inline_ids[:20]
    )

    # -----------------------------------------------------
    # 5. Handle comparison requests
    # -----------------------------------------------------

    if is_comparison_request(prompt) and req.compare_ids:

        comparison_products = get_previous_products(
            req.compare_ids[:6]
        )

        if comparison_products:
            llm = get_llm()

            instruction = (
                "You are ShopMate AI. The user wants a product comparison. "
                "Compare only the supplied catalogue products. "
                "Use their actual specifications and prices. "
                "Do not invent missing specifications. "
                "Give a concise, useful comparison and a clear conclusion."
            )

            comparison_prompt = (
                f"User request: {prompt}\n\n"
                f"Products to compare:\n"
                f"{json.dumps(comparison_products, ensure_ascii=False)}"
            )

            reply = None

            if llm:
                try:
                    reply = llm.generate_response(
                        prompt=comparison_prompt,
                        conversation_history=req.history[-6:],
                        system_instruction=instruction,
                    )
                except Exception as err:
                    print(
                        f"[ShopMate API] Comparison error: "
                        f"{type(err).__name__}: {err}"
                    )

            if not reply:
                reply = (
                    f"Here are the {len(comparison_products)} "
                    "products selected for comparison."
                )

            return {
                "reply": reply,
                "products": comparison_products,
            }

    # -----------------------------------------------------
    # 6. Resolve cheaper alternatives
    # -----------------------------------------------------

    cheaper_followup = is_cheaper_followup(prompt)

    effective_budget = req.max_budget

    excluded_ids = set()

    if cheaper_followup and previous_products:

        previous_prices = [
            p["price"]
            for p in previous_products
            if p["price"] > 0
        ]

        excluded_ids = {
            p["id"]
            for p in previous_products
        }

        if previous_prices:
            previous_max_price = max(previous_prices)

            if effective_budget is None:
                effective_budget = previous_max_price

    # -----------------------------------------------------
    # 7. Get candidate products
    # -----------------------------------------------------

    generic_query = is_generic_ranking_query(prompt)

    if generic_query:

        df = service.get_products(
            category=category,
            limit=10000,
        )

        candidates = (
            [
                serialize_product(row)
                for row in df.to_dict(orient="records")
            ]
            if not df.empty
            else []
        )

    else:

        clean_query = re.sub(
            r"\b(?:one|two|three|four|five|six|seven|eight|nine|ten)\b",
            " ",
            prompt,
            flags=re.I,
        )

        clean_query = re.sub(
            r"\b([1-9]|10)\b",
            " ",
            clean_query,
        ).strip()

        if not clean_query:
            clean_query = prompt

        # ProductService currently supports substring matching.
        # Exact matching is enforced again after retrieval below.
        service_brand = brands[0] if len(brands) == 1 else None

        recs_df = service.get_recommendations(
            query=clean_query,
            category=category,
            brand=service_brand,
            budget_inr=effective_budget,
            top_k=100,
        )

        candidates = (
            [
                serialize_product(row)
                for row in recs_df.to_dict(orient="records")
            ]
            if not recs_df.empty
            else []
        )

    # -----------------------------------------------------
    # 8. Apply deterministic filters
    # -----------------------------------------------------

    filtered = apply_filters(
        candidates,
        brands,
        effective_budget,
        req.min_rating,
        req.in_stock_only,
    )

    if cheaper_followup and excluded_ids:
        filtered = [
            p for p in filtered
            if p["id"] not in excluded_ids
        ]

    # -----------------------------------------------------
    # 9. Ranking and deduplication
    # -----------------------------------------------------

    filtered = sort_products(filtered, prompt)

    deduped = dedupe_variants(filtered)

    products = (
        deduped if len(deduped) >= limit else filtered
    )[:limit]

    # -----------------------------------------------------
    # 10. Build grounded LLM response
    # -----------------------------------------------------

    if not products:

        if brands:
            reply = (
                f"I couldn't find matching "
                f"{', '.join(brands)} products"
            )

            if category:
                reply += f" in the {category} category"

            reply += ". Try adjusting your filters or budget."

        else:
            reply = (
                "I couldn't find matching products for those filters. "
                "Try widening your budget or changing your requirements."
            )

        return {
            "reply": reply,
            "products": [],
        }

    instruction = (
        "You are ShopMate AI, a helpful electronics shopping assistant. "
        "Respond naturally and conversationally. "
        "Use the selected catalogue products as the source of truth. "
        "Never invent product names, brands, specifications, prices, "
        "ratings or availability. "
        "Do not claim that a product matches a brand or category "
        "unless the supplied product data confirms it. "
        "Keep the response concise and relevant to the user's request. "
        "The actual product cards are returned separately, so do not "
        "repeat the entire product list in your response."
    )

    context = get_history_text(req.history)

    llm_prompt = (
        f"Recent conversation:\n{context or 'No previous conversation.'}\n\n"
        f"Current user message: {prompt}\n\n"
        f"Resolved category: {category or 'Not specified'}\n"
        f"Resolved brands: {brands or 'Not specified'}\n"
        f"Selected products:\n"
        f"{json.dumps(products, ensure_ascii=False)}"
    )

    llm = get_llm()
    reply = None

    if llm:
        try:
            reply = llm.generate_response(
                prompt=llm_prompt,
                conversation_history=req.history[-6:],
                system_instruction=instruction,
            )
        except Exception as err:
            print(
                f"[ShopMate API] Chat error: "
                f"{type(err).__name__}: {err}"
            )

    # -----------------------------------------------------
    # 11. Reliable fallback response
    # -----------------------------------------------------

    if not reply:

        if cheaper_followup:
            reply = (
                f"I found {len(products)} more affordable "
                "alternatives from the catalogue."
            )

        elif brands:
            reply = (
                f"Here are {len(products)} matching "
                f"{', '.join(brands)} products."
            )

        else:
            reply = (
                f"Here are {len(products)} matching "
                "products from the catalogue."
            )

    return {
        "reply": reply,
        "products": products,
    }


# =========================================================
# FRONTEND
# =========================================================

@app.get("/")
def serve_index():

    index_path = (
        Path(__file__).parent
        / "public"
        / "index.html"
    )

    if index_path.exists():
        return FileResponse(index_path)

    return {
        "message": (
            "ShopMate AI API is running. "
            "Place your frontend at public/index.html."
        )
    }
