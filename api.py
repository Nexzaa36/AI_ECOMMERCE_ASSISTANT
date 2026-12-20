import json
import math
import re
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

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


def get_llm():
    """Lazy-load GroqLLMService so /api/products works even if GROQ_API_KEY is missing."""
    global _llm_instance
    if _llm_instance is None:
        try:
            _llm_instance = GroqLLMService()
        except Exception as err:
            print(f"[ShopMate API] GroqLLMService init error: {type(err).__name__}: {err}")
            return None
    return _llm_instance


_NUMBER_WORDS = {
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

_GENERIC_RANK_WORDS = {
    "tell", "me", "show", "give", "pick", "find", "list", "recommend", "suggest",
    "the", "a", "an", "of", "in", "for", "with", "under", "below", "within", "upto",
    "best", "top", "good", "great", "cheapest", "cheap", "lowest", "highest",
    "expensive", "costliest", "low", "high", "price", "budget", "affordable", "any",
    "option", "options", "model", "models", "product", "products", "item", "items",
    "laptop", "laptops", "smartphone", "smartphones", "phone", "phones",
    "headphone", "headphones", "earbud", "earbuds", "rs", "inr",
}


def _extract_requested_count(text: str) -> Optional[int]:
    """Extract a requested item count (1–10) without grabbing prices or model numbers."""
    cleaned = re.sub(r"₹?\s*\d+(?:,\d+)*(?:\.\d+)?\s*(?:k|l|lakh|lakhs)\b", " ", text, flags=re.I)
    cleaned = re.sub(r"\b\d{4,}\b", " ", cleaned)
    cleaned = re.sub(
        r"\b(?:pro|gen|series|pixel|airpods|victus|aspire|zenfone|xperia|oneplus|buds|rtx|m|g)\s*-?\s*\d+[a-z]*\b",
        " ",
        cleaned,
        flags=re.I,
    )
    num_tok = r"(\d+|one|two|three|four|five|six|seven|eight|nine|ten)"
    m = re.search(
        rf"\b(?:best|top|first|cheapest|lowest|highest|show|tell|give|pick|list|any|recommend|suggest)\s+(?:me\s+)?(?:the\s+)?{num_tok}\b",
        cleaned,
        flags=re.I,
    )
    if not m:
        m = re.search(
            rf"\b{num_tok}\s+(?:best|top|cheapest|lowest|highest|models?|items?|products?|options?|laptops?|phones?|smartphones?|headphones?|earbuds?)\b",
            cleaned,
            flags=re.I,
        )
    if not m:
        m = re.search(r"\b([1-9]|10)\b", cleaned)
    if m:
        raw = m.group(1).lower()
        val = _NUMBER_WORDS.get(raw, int(raw) if raw.isdigit() else 0)
        if 1 <= val <= 10:
            return val
    return None


def _is_generic_ranking_query(text: str) -> bool:
    """Return True when the prompt only asks to rank/pick N items without extra feature keywords."""
    cleaned = re.sub(r"₹?\s*\d+(?:,\d+)*(?:\.\d+)?\s*(?:k|l|lakh|lakhs)?", " ", text.lower())
    tokens = [t for t in re.findall(r"[a-z]+", cleaned) if t not in _GENERIC_RANK_WORDS and t not in _NUMBER_WORDS]
    return len(tokens) == 0


def _dedupe_variants(products: List[dict]) -> List[dict]:
    """Keep the highest-ranked variant per base model name so duplicate bundles don't crowd results."""
    seen = set()
    unique = []
    for p in products:
        base_name = p["name"].split("(")[0].strip().lower()
        key = (p["brand"].lower(), base_name)
        if key in seen:
            continue
        seen.add(key)
        unique.append(p)
    return unique


class ChatRequest(BaseModel):
    prompt: str
    category: Optional[str] = None
    max_budget: Optional[float] = None
    brands: List[str] = []
    min_rating: float = 0.0
    in_stock_only: bool = False
    compare_ids: List[str] = []
    last_inline_ids: List[str] = []
    history: List[dict] = []


class QARequest(BaseModel):
    question: str
    product_ids: List[str]


def _clean_str(val) -> str:
    """Safely convert a pandas field to a clean string without 'nan' artifacts."""
    if val is None:
        return ""
    if isinstance(val, float) and math.isnan(val):
        return ""
    text = str(val).strip()
    return "" if text.lower() in ("nan", "none", "null") else text


def _serialize_product(p: dict) -> dict:
    """Convert a pandas row dict from ProductService into clean JSON."""
    raw_specs = p.get("specs")
    if isinstance(raw_specs, str):
        try:
            specs = json.loads(raw_specs)
        except Exception:
            specs = {}
    elif isinstance(raw_specs, dict):
        specs = raw_specs
    else:
        specs = {}

    price_val = p.get("price_inr")
    try:
        pf = float(price_val) if price_val is not None else 0.0
        price = int(pf) if (math.isfinite(pf) and pf > 0) else 0
    except (TypeError, ValueError, OverflowError):
        price = 0

    rating_val = p.get("rating")
    try:
        rf = float(rating_val) if rating_val is not None else 0.0
        rating = round(rf, 1) if math.isfinite(rf) else 0.0
    except (TypeError, ValueError):
        rating = 0.0

    reviews_val = p.get("num_reviews")
    try:
        rvf = float(reviews_val) if reviews_val is not None else 0.0
        reviews = int(rvf) if math.isfinite(rvf) else 0
    except (TypeError, ValueError, OverflowError):
        reviews = 0

    in_stock_raw = p.get("in_stock", True)
    if isinstance(in_stock_raw, bool):
        in_stock = in_stock_raw
    else:
        in_stock = _clean_str(in_stock_raw).lower() not in (
            "false",
            "0",
            "no",
            "out of stock",
        )

    return {
        "id": _clean_str(p.get("product_id")),
        "name": _clean_str(p.get("name")),
        "brand": _clean_str(p.get("brand")),
        "category": _clean_str(p.get("category")),
        "price": price,
        "rating": rating,
        "reviews": reviews,
        "in_stock": in_stock,
        "specs": specs,
        "best_for": _clean_str(p.get("best_for")),
        "description": _clean_str(p.get("description")),
        "image_url": _clean_str(p.get("image_url")),
    }


@app.get("/api/health")
def health():
    summary = service.get_catalogue_summary()
    return {"status": "ok", "total_products": summary.get("total_products", 0)}


@app.get("/api/products")
def list_products(
    category: Optional[str] = None,
    max_budget: Optional[float] = None,
    min_rating: float = 0.0,
    in_stock_only: bool = False,
):
    cat = None if (not category or category == "All") else category
    df = service.get_products(category=cat, limit=10000)
    if df.empty:
        return {"products": []}

    items = []
    for row in df.to_dict(orient="records"):
        p = _serialize_product(row)
        if max_budget is not None and p["price"] > max_budget:
            continue
        if min_rating > 0 and p["rating"] < min_rating:
            continue
        if in_stock_only and not p["in_stock"]:
            continue
        items.append(p)

    return {"products": items}


@app.post("/api/qa")
def product_qa(req: QARequest):
    products = []
    for pid in req.product_ids[:6]:
        p = service.get_product_by_id(pid)
        if p:
            products.append(_serialize_product(p))

    if not products:
        raise HTTPException(status_code=404, detail="No matching products found.")

    instruction = (
        "You are ShopMate AI, a grounded electronics shopping assistant. "
        "Answer the user's question using ONLY the supplied catalogue JSON. "
        "Be concise, direct, and honest. If a detail (like charger, bag, or sleeve) "
        "is not in the JSON, explicitly state it is not listed in the catalogue."
    )
    prompt = f"Question: {req.question}\n\nCatalogue JSON:\n{json.dumps(products, ensure_ascii=False)}"
    llm = get_llm()
    try:
        answer = (
            llm.generate_response(prompt=prompt, system_instruction=instruction)
            if llm
            else None
        )
    except Exception:
        answer = None

    if not answer:
        answer = (
            "That specific detail is not listed in the catalogue snapshot. "
            "Please verify live availability and in-the-box extras with the seller."
        )

    return {"answer": answer}


@app.post("/api/chat")
def chat_endpoint(req: ChatRequest):
    prompt = req.prompt.strip()
    if not prompt:
        return {"reply": "Ask me about laptops, smartphones, headphones, or earbuds.", "products": []}

    cat = None if (not req.category or req.category == "All") else req.category
    q_lower = prompt.lower()
    req_count = _extract_requested_count(prompt)
    limit = req_count if req_count is not None else 4

    wants_low = bool(re.search(r"\b(low\s*price|lowest|low\s*budget|cheap|cheapest|affordable)\b", q_lower))
    wants_high = bool(re.search(r"\b(high\s*price|highest|expensive|costliest|premium|flagship)\b", q_lower))
    wants_top_rated = bool(re.search(r"\b(best|top|highest\s*rated|top\s*rated)\b", q_lower))

    if _is_generic_ranking_query(prompt):
        df = service.get_products(category=cat, limit=10000)
        candidates = (
            [_serialize_product(r) for r in df.to_dict(orient="records")]
            if not df.empty
            else []
        )
    else:
        # Strip standalone count digits so TF-IDF doesn't match "2" against "Pro 2"
        clean_query = re.sub(r"\b([1-9]|10)\b", " ", prompt).strip() or prompt
        recs_df = service.get_recommendations(
            query=clean_query,
            category=cat,
            brand=req.brands[0] if len(req.brands) == 1 else None,
            budget_inr=req.max_budget,
            top_k=40,
        )
        candidates = (
            [_serialize_product(r) for r in recs_df.to_dict(orient="records")]
            if not recs_df.empty
            else []
        )

    # Apply all active UI filters consistently
    filtered = []
    for p in candidates:
        if req.max_budget is not None and (p["price"] <= 0 or p["price"] > req.max_budget):
            continue
        if req.brands and p["brand"] not in req.brands:
            continue
        if req.min_rating > 0 and p["rating"] < req.min_rating:
            continue
        if req.in_stock_only and not p["in_stock"]:
            continue
        filtered.append(p)

    # Rank according to user intent (always prioritizing in-stock models)
    if wants_low:
        filtered.sort(key=lambda p: (not p["in_stock"], p["price"] or float("inf"), -p["rating"]))
    elif wants_high:
        filtered.sort(key=lambda p: (not p["in_stock"], -(p["price"] or 0), -p["rating"]))
    elif wants_top_rated or _is_generic_ranking_query(prompt):
        filtered.sort(key=lambda p: (not p["in_stock"], -p["rating"], -p["reviews"]))

    # Avoid returning multiple Open-Box / Bundle variants of the exact same model
    deduped = _dedupe_variants(filtered)
    products = (deduped if len(deduped) >= limit else filtered)[:limit]

    instruction = (
        "You are ShopMate AI, a helpful monochrome shopping assistant. "
        "Give a concise 1–2 sentence response grounded strictly in the provided products. "
        "Never invent specs, mention filenames, or claim live prices."
    )
    llm_prompt = (
        f"User message: {prompt}\n"
        f"Selected products ({len(products)}): {json.dumps(products, ensure_ascii=False)}"
    )
    llm = get_llm()
    try:
        reply = (
            llm.generate_response(
                prompt=llm_prompt,
                conversation_history=req.history[-6:],
                system_instruction=instruction,
            )
            if llm
            else None
        )
    except Exception as err:
        print(f"[ShopMate API] Groq chat error: {type(err).__name__}: {err}")
        reply = None

    if not reply:
        if not products:
            reply = "No matching products found for those filters. Try widening your budget or clearing a filter."
        else:
            mode = (
                "lowest-priced"
                if wants_low
                else "highest-priced"
                if wants_high
                else "top-rated"
                if (wants_top_rated or _is_generic_ranking_query(prompt))
                else "matching"
            )
            noun = "option" if len(products) == 1 else "options"
            reply = f"Here are the {len(products)} {mode} {noun}:"

    return {"reply": reply, "products": products}


@app.get("/")
def serve_index():
    index_path = Path(__file__).parent / "public" / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return {
        "message": "ShopMate AI API is running. Place your frontend at public/index.html."
    }