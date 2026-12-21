
import base64
import json
import re
import html as html_lib

import streamlit as st

from product_service import get_product_service
from llm_service import GroqLLMService


# ==========================================
# PRODUCT SERVICE
# ==========================================

@st.cache_resource
def load_product_service():
    return get_product_service()


# ==========================================
# GROQ LLM SERVICE
# ==========================================

@st.cache_resource
def load_llm_service():
    return GroqLLMService()


def generate_llm_response(prompt, system_instruction=None):
    """Generate a conversational response using Groq."""

    try:
        llm = load_llm_service()
        messages = st.session_state.get("messages", [])

        conversation_history = [
            {
                "role": message["role"],
                "content": message["content"],
            }
            for message in messages[:-1]
            if (
                message.get("role") in ("user", "assistant")
                and message.get("content")
            )
        ]

        return llm.generate_response(
            prompt=prompt,
            conversation_history=conversation_history[-8:],
            system_instruction=system_instruction,
        )

    except Exception as error:
        print(f"Groq LLM error: {type(error).__name__}: {error}")
        return None


# ==========================================
# PRODUCT DATA FOR GROQ
# ==========================================

def _clean_product_value(value):
    if value is None:
        return ""

    value = str(value).strip()

    if value.lower() in ("", "nan", "none", "null"):
        return ""

    return value


def _format_product_price(product):

    price_type = _clean_product_value(
        product.get("price_type")
    ).lower()

    price = product.get("matched_price_inr")

    if not price_type:

        verification_status = _clean_product_value(
            product.get("verification_status")
        ).lower()

        if verification_status == "verified_current":
            price_type = "verified_current"
            price = product.get("price_inr")

        elif product.get("price_inr") is not None:
            price_type = "catalogue"
            price = product.get("price_inr")

        elif product.get("historical_price_inr") is not None:
            price_type = "historical"
            price = product.get("historical_price_inr")

        else:
            return "Price unavailable", "Price not verified"

    if price is None:

        if price_type == "catalogue":
            price = product.get("price_inr")

        elif price_type == "historical":
            price = product.get("historical_price_inr")

    try:
        numeric_price = float(price)

        if (
            numeric_price != numeric_price
            or numeric_price <= 0
            or numeric_price == float("inf")
        ):
            raise ValueError

    except (TypeError, ValueError, OverflowError):
        return "Price unavailable", "Price not verified"

    formatted_price = f"₹{numeric_price:,.0f}"

    if price_type == "verified_current":
        return formatted_price, "Verified current price"

    if price_type == "historical":
        return formatted_price, "Historical dataset price — not live"

    if price_type == "catalogue":
        return formatted_price, "Catalogue price — not live verified"

    return "Price unavailable", "Price not verified"


def _prepare_products_for_llm(products):

    llm_products = []

    for product in products:

        price, price_label = _format_product_price(product)

        llm_products.append({
            "product_id": _clean_product_value(
                product.get("product_id")
            ),
            "name": _clean_product_value(product.get("name")),
            "brand": _clean_product_value(product.get("brand")),
            "category": _clean_product_value(product.get("category")),
            "price": price,
            "price_status": price_label,
            "rating": _clean_product_value(product.get("rating")),
            "num_reviews": _clean_product_value(
                product.get("num_reviews")
            ),
            "processor": _clean_product_value(
                product.get("processor")
            ),
            "ram": _clean_product_value(product.get("ram")),
            "storage": _clean_product_value(product.get("storage")),
            "graphics": _clean_product_value(product.get("graphics")),
            "display": _clean_product_value(product.get("display")),
            "operating_system": _clean_product_value(
                product.get("operating_system")
            ),
            "specs": _clean_product_value(product.get("specs")),
            "key_features": _clean_product_value(
                product.get("key_features")
            ),
            "best_for": _clean_product_value(product.get("best_for")),
            "description": _clean_product_value(
                product.get("description")
            ),
            "recommendation_reason": _clean_product_value(
                product.get("recommendation_reason")
            ),
            "recommendation_strength": _clean_product_value(
                product.get("recommendation_strength")
            ),
            "in_stock": _clean_product_value(product.get("in_stock")),
        })

    return llm_products


# ==========================================
# PRODUCT EXPLANATION
# ==========================================

def generate_product_explanation(prompt, products):

    if not products:
        return "I couldn't find a matching product in the current catalogue."

    catalogue_data = _prepare_products_for_llm(products)

    instruction = (
        "You are ShopMate AI, a conversational electronics shopping assistant. "
        "Explain the supplied catalogue results naturally. "
        "Use only the provided product data. "
        "Do not invent products, specifications, ratings, review counts, "
        "prices, battery claims, performance claims or availability. "
        "Do not claim a product is the best unless the data supports it. "
        "Be concise, conversational and useful. "
        "Do not repeat every field because product cards show specifications."
    )

    request = (
        f"User request: {prompt}\n\n"
        "Exact products selected by the Python recommendation engine:\n"
        + json.dumps(catalogue_data, ensure_ascii=False)
    )

    answer = generate_llm_response(
        request,
        system_instruction=instruction,
    )

    return answer or (
        "I've found these catalogue matches. "
        "Their specifications and prices are shown below."
    )


# ==========================================
# PAGE CONFIGURATION
# ==========================================

def html(block: str):
    st.markdown(block, unsafe_allow_html=True)


# ==========================================
# PRODUCT ILLUSTRATIONS
# ==========================================

def laptop_image(label, c1, c2, base="#9AA3B5"):

    svg = f"""
    <svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 300 190'>
      <defs>
        <linearGradient id='g' x1='0' y1='0' x2='1' y2='1'>
          <stop offset='0' stop-color='{c1}'/>
          <stop offset='1' stop-color='{c2}'/>
        </linearGradient>
      </defs>
      <ellipse cx='150' cy='176' rx='125' ry='7' fill='#000' opacity='.12'/>
      <rect x='55' y='14' width='190' height='122' rx='8' fill='#1B1F2B'/>
      <rect x='61' y='20' width='178' height='110' rx='3' fill='url(#g)'/>
      <text x='150' y='82' text-anchor='middle' font-family='Arial'
       font-weight='800' font-size='24' fill='#fff'>{label}</text>
      <path d='M30 142 H270 L286 164 Q288 170 280 170 H20 Q12 170 14 164 Z'
       fill='{base}'/>
      <rect x='120' y='142' width='60' height='5' rx='2.5' fill='#7C8497'/>
    </svg>
    """

    return "data:image/svg+xml;base64," + base64.b64encode(
        svg.encode("utf-8")
    ).decode("utf-8")


# ==========================================
# CHAT / REQUIREMENT HELPERS
# ==========================================

def extract_currency(prompt):

    query = prompt.lower()

    if "$" in query or re.search(r"\b(usd|dollars?)\b", query):
        return "USD"

    if "£" in query or re.search(r"\b(gbp|pounds?)\b", query):
        return "GBP"

    if "€" in query or re.search(r"\b(eur|euros?)\b", query):
        return "EUR"

    if "₹" in query or re.search(r"\b(inr|rupees?|rs\.?)\b", query):
        return "INR"

    return "INR"


def _convert_budget_amount(amount, unit=None):

    value = float(amount)

    if unit in ("k", "thousand"):
        value *= 1000

    elif unit in ("lakh", "lakhs"):
        value *= 100000

    return int(value)


def extract_budget_range(prompt):

    query = (
        prompt.lower()
        .replace(",", "")
        .replace("\u20b9", "rs ")
    )

    amount = r"(\d+(?:\.\d+)?)"
    unit = r"(k|thousand|lakh|lakhs)?"
    currency = r"(?:rs\.?\s*)?"

    patterns = [
        (
            rf"\bbetween\s*{currency}{amount}\s*{unit}"
            rf"\s+and\s+{currency}{amount}\s*{unit}\b"
        ),
        (
            rf"\bfrom\s*{currency}{amount}\s*{unit}"
            rf"\s+to\s+{currency}{amount}\s*{unit}\b"
        ),
    ]

    for pattern in patterns:

        match = re.search(pattern, query, re.IGNORECASE)

        if match:

            minimum = _convert_budget_amount(
                match.group(1),
                match.group(2),
            )

            maximum = _convert_budget_amount(
                match.group(3),
                match.group(4),
            )

            return min(minimum, maximum), max(minimum, maximum)

    return None, None


def extract_budget(prompt):

    minimum, maximum = extract_budget_range(prompt)

    if maximum is not None:
        return maximum

    query = (
        prompt.lower()
        .replace(",", "")
        .replace("\u20b9", "rs ")
    )

    pattern = (
        r"(?:under|below|less than|within|"
        r"budget(?:\s+of)?|up\s+to|upto|"
        r"for|around|approximately|approx\.?)"
        r"\s*(?:rs\.?\s*)?"
        r"(\d+(?:\.\d+)?)"
        r"\s*(k|thousand|lakh|lakhs)?\b"
    )

    match = re.search(pattern, query, re.IGNORECASE)

    if not match:
        return None

    return _convert_budget_amount(
        match.group(1),
        match.group(2),
    )


def extract_requested_count(prompt, default=2, maximum=10):

    query = prompt.lower()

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

    number_pattern = r"(?<!\w)(\d{1,2})(?!\w)"

    word_pattern = (
        r"(?<!\w)(one|two|three|four|five|six|seven|"
        r"eight|nine|ten)(?!\w)"
    )

    count_patterns = [
        rf"\b(?:only|just|top|best|show|suggest|recommend|give me|find|compare)\s+{number_pattern}",
        rf"\b(?:give me|show me|recommend|suggest|pick|choose)\s+(?:the\s+)?(?:best|top)\s+{number_pattern}",
        rf"{number_pattern}\s+(?:products?|recommendations?|options?|alternatives?|choices?|laptops?|phones?|smartphones?|headphones?|earbuds?)\b",
        rf"\b(?:only|just|top|best|show|suggest|recommend|give me|find|compare)\s+{word_pattern}",
        rf"\b(?:give me|show me|recommend|suggest|pick|choose)\s+(?:the\s+)?(?:best|top)\s+{word_pattern}",
        rf"\b{word_pattern}\s+(?:products?|recommendations?|options?|alternatives?|choices?|laptops?|phones?|smartphones?|headphones?|earbuds?)\b",
    ]

    for pattern in count_patterns:

        match = re.search(pattern, query, re.IGNORECASE)

        if not match:
            continue

        raw_count = match.group(1).lower()

        count = (
            int(raw_count)
            if raw_count.isdigit()
            else number_words[raw_count]
        )

        if count > 0:
            return min(count, maximum)

    return default


def extract_category(prompt):

    query = prompt.lower()

    if re.search(r"\b(earbuds?|earphones?)\b", query):
        return "Earbuds"

    if re.search(r"\b(headphones?|headsets?)\b", query):
        return "Headphones"

    if re.search(r"\b(laptops?|notebooks?|computers?)\b", query):
        return "Laptop"

    if re.search(r"\b(smart\s*phones?|mobiles?|phones?)\b", query):
        return "Smartphone"

    return None



def extract_brand(prompt):

    service = load_product_service()
    catalogue = service.get_products(limit=10000)

    if "brand" not in catalogue.columns:
        return None

    brands = (
        catalogue["brand"]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )

    query = prompt.casefold()

    for brand in sorted(brands, key=len, reverse=True):

        pattern = (
            rf"(?<!\w){re.escape(brand.casefold())}(?!\w)"
        )

        if re.search(pattern, query):
            return brand

    return None



def is_greeting(prompt):

    query = prompt.lower().strip()
    query = re.sub(r"[!.?,]+$", "", query)

    if query in {
        "hi",
        "hello",
        "hey",
        "good morning",
        "good afternoon",
        "good evening",
        "how are you",
    }:
        return True

    return bool(
        re.fullmatch(
            r"(?:hi|hello|hey)\s+(?:there\s+)?how are you",
            query,
        )
    )


def is_general_knowledge_question(prompt):

    query = prompt.lower().strip()

    technical_terms = (
        "ram", "storage", "ssd", "hdd", "processor", "cpu",
        "gpu", "graphics card", "refresh rate", "resolution",
        "battery", "bluetooth", "wifi", "wi-fi", "operating system",
        "amoled", "oled", "lcd", "cache", "rom",
    )

    asks_difference = bool(
        re.search(
            r"\b(what is the difference|difference between|"
            r"explain the difference|how does .* differ)\b",
            query,
        )
    )

    return asks_difference and any(
        term in query for term in technical_terms
    )


def is_comparison_request(prompt):

    query = prompt.lower()

    if is_general_knowledge_question(prompt):
        return False

    if re.search(r"\b(compare|comparison|side[- ]by[- ]side)\b", query):
        return True

    product_context = bool(
        extract_category(prompt)
        or extract_brand(prompt)
        or re.search(r"\b(product|model|device|laptop|phone)\b", query)
    )

    return product_context and bool(
        re.search(r"\b(difference between|which is better)\b", query)
    )


def is_final_recommendation_request(prompt):

    query = re.sub(
        r"\s+",
        " ",
        prompt.casefold(),
    ).strip()

    patterns = (
        r"\b(final conclusion|final verdict|final recommendation|conclude|give me the conclusion)\b",

        r"\b(which one should i buy|which should i buy|which one do i recommend|"
        r"which one is best|which is the best one|pick one|choose one|select one)\b",

        r"\b(best one among (?:them|these|those)|best among (?:them|these|those)|"
        r"recommend one among (?:them|these|those))\b",
    )

    return any(
        re.search(pattern, query)
        for pattern in patterns
    )


# ==========================================
# PREVIOUS PRODUCT SHORTLIST
# ==========================================

def get_previous_candidate_products():
    """
    Retrieve the latest exact product shortlist.

    Priority:
    1. Latest comparison products.
    2. Latest recommendation products.
    3. Previous conversation product records.
    """

    service = load_product_service()

    comparison_ids = st.session_state.get(
        "last_comparison_ids",
        [],
    )

    if comparison_ids:

        products = [
            service.get_product_by_id(product_id)
            for product_id in comparison_ids
        ]

        products = [
            product for product in products
            if product
        ]

        if products:
            return products

    recommendation_ids = st.session_state.get(
        "last_recommendations",
        [],
    )

    if recommendation_ids:

        products = [
            service.get_product_by_id(product_id)
            for product_id in recommendation_ids
        ]

        products = [
            product for product in products
            if product
        ]

        if products:
            return products

    for message in reversed(
        st.session_state.get("messages", [])[:-1]
    ):

        products = (
            message.get("comparison_products")
            or message.get("products")
            or []
        )

        if not products and message.get("product_ids"):

            products = [
                product
                for product_id in message["product_ids"]
                if (
                    product := service.get_product_by_id(product_id)
                )
            ]

        if products:

            unique = []
            seen = set()

            for product in products:

                if hasattr(product, "to_dict"):
                    product = product.to_dict()

                product_id = str(
                    product.get("product_id")
                    or product.get("name")
                )

                if product_id not in seen:
                    seen.add(product_id)
                    unique.append(product)

            return unique

    return []


# ==========================================
# FINAL PRODUCT DECISION
# ==========================================

def select_final_products(prompt, candidates):
    """
    Groq chooses the final products.

    Python validates product IDs and ensures that only products
    from the original candidate shortlist can be displayed.
    """

    if not candidates:

        return [], (
            "I don't have a recent product shortlist to evaluate. "
            "Please search for products first."
        )

    requested_count = extract_requested_count(
        prompt,
        default=1,
        maximum=10,
    )

    requested_count = max(
        1,
        min(requested_count, len(candidates)),
    )

    catalogue_data = _prepare_products_for_llm(candidates)

    valid_ids = [
        str(product.get("product_id"))
        for product in candidates
        if product.get("product_id")
    ]

    if not valid_ids:

        return [], (
            "The shortlisted products do not have valid catalogue IDs."
        )

    instruction = f"""
You are ShopMate AI's final purchasing decision assistant.

Choose the most suitable product from the supplied candidates.

STRICT RULES:

1. Select ONLY products from the supplied candidate list.
2. Use exact product IDs.
3. Never invent or modify product IDs.
4. Consider the user's actual requirements.
5. Evaluate specifications, price, ratings and availability.
6. Do not automatically choose the cheapest product.
7. Do not automatically choose the most expensive product.
8. Consider trade-offs between products.
9. Never recommend an out-of-stock product when an equally suitable
   in-stock alternative exists.
10. Never introduce products outside the supplied candidate list.

Return ONLY valid JSON:

{{
    "selected_product_ids": ["exact_product_id"],
    "reason": "Brief explanation of the decision"
}}

Select exactly {requested_count} product(s).

For a request asking which single product to buy, select exactly one.
"""

    request = (
        f"USER REQUIREMENTS:\n{prompt}\n\n"
        f"ALLOWED PRODUCT IDS:\n{json.dumps(valid_ids)}\n\n"
        f"EXACT CANDIDATE DATA:\n"
        f"{json.dumps(catalogue_data, ensure_ascii=False)}\n\n"
        "Return the decision as JSON."
    )

    raw = generate_llm_response(
        request,
        system_instruction=instruction,
    )

    selected_ids = []

    if raw:

        cleaned = re.sub(
            r"^```(?:json)?\s*|\s*```$",
            "",
            raw.strip(),
            flags=re.IGNORECASE,
        )

        try:
            data = json.loads(cleaned)

        except json.JSONDecodeError:

            match = re.search(
                r"\{.*\}",
                cleaned,
                flags=re.DOTALL,
            )

            try:
                data = (
                    json.loads(match.group(0))
                    if match else {}
                )

            except json.JSONDecodeError:
                data = {}

        if isinstance(data, dict):

            raw_ids = data.get(
                "selected_product_ids",
                [],
            )

            if isinstance(raw_ids, str):
                raw_ids = [raw_ids]

            if isinstance(raw_ids, list):

                allowed = set(valid_ids)

                selected_ids = list(dict.fromkeys(
                    str(product_id)
                    for product_id in raw_ids
                    if str(product_id) in allowed
                ))

    # Fallback if Groq returns invalid JSON or invalid IDs.
    # Never introduce products outside the candidate shortlist.

    selected_ids = selected_ids[:requested_count]

    if not selected_ids:
        selected_ids = valid_ids[:requested_count]

    products_by_id = {
        str(product.get("product_id")): product
        for product in candidates
    }

    selected_products = [
        products_by_id[product_id]
        for product_id in selected_ids
        if product_id in products_by_id
    ]

    if not selected_products:

        return [], (
            "I couldn't determine a valid product from the shortlist."
        )

    # Generate the explanation only after the selected product
    # has been validated.

    selected_data = _prepare_products_for_llm(
        selected_products
    )

    explanation_instruction = """
You are ShopMate AI.

Explain why the already-selected product is suitable.

IMPORTANT:

- The selected product cannot be changed.
- Discuss only the supplied selected product.
- Never mention alternative product names.
- Never invent specifications.
- Never invent prices or ratings.
- Never invent availability.
- Explain relevant strengths and trade-offs.
- Be honest when information is missing.
- Keep the explanation concise and conversational.
"""

    explanation_request = (
        f"User requirements: {prompt}\n\n"
        f"Selected product data:\n"
        f"{json.dumps(selected_data, ensure_ascii=False)}\n\n"
        "Explain this final recommendation."
    )

    explanation = generate_llm_response(
        explanation_request,
        system_instruction=explanation_instruction,
    )

    if not explanation:

        explanation = (
            "Based on the available catalogue specifications, "
            "this is the strongest match among the shortlisted products."
        )

    return selected_products, explanation


# ==========================================
# PRICE FILTER
# ==========================================

def _get_product_price_for_filter(product):

    for key in [
        "matched_price_inr",
        "price_inr",
    ]:

        value = product.get(key)

        try:
            price = float(value)

            if price > 0 and price != float("inf"):
                return price

        except (TypeError, ValueError, OverflowError):
            continue

    return None


# ==========================================
# BRAND DIVERSITY
# ==========================================

def _prioritize_brand_diversity(results, requested_count):

    if results is None or results.empty or requested_count <= 1:
        return results

    if "brand" not in results.columns:
        return results

    selected_indices = []
    seen_brands = set()

    for index, row in results.iterrows():

        brand = _clean_product_value(
            row.get("brand")
        ).casefold()

        if brand and brand not in seen_brands:

            selected_indices.append(index)
            seen_brands.add(brand)

            if len(selected_indices) >= requested_count:
                break

    if len(selected_indices) < requested_count:

        for index in results.index:

            if index not in selected_indices:

                selected_indices.append(index)

                if len(selected_indices) >= requested_count:
                    break

    return results.loc[selected_indices]


def _normalise_bool(value):
    if isinstance(value, bool):
        return value

    if isinstance(value, str):
        return value.strip().casefold() in {
            "true", "yes", "1"
        }

    return bool(value)


def _is_contextual_follow_up(prompt):
    """
    Detect short messages that modify the previous shopping search,
    such as 'What about Lenovo?' or 'And Dell?'.
    """

    previous_category = st.session_state.get("last_category")

    if not previous_category:
        return False

    explicit_brand = extract_brand(prompt)

    if not explicit_brand:
        return False

    explicit_category = extract_category(prompt)

    # A newly specified category is a new explicit search.
    if explicit_category:
        return False

    query = prompt.casefold().strip()

    follow_up_patterns = [
        r"what about",
        r"how about",
        r"and",
        r"show me",
        r"try",
        r"also show",
        r"recommend",
    ]

    return (
        len(query.split()) <= 7
        and any(
            re.search(pattern, query)
            for pattern in follow_up_patterns
        )
    )

# ==========================================
# LLM CONVERSATION UNDERSTANDING
# ==========================================


def interpret_user_message(prompt):

    service = load_product_service()
    catalogue = service.get_products(limit=10000)

    categories = sorted(
        catalogue["category"]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )

    brands = sorted(
        catalogue["brand"]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )

    context = {
        "previous_category": st.session_state.get("last_category"),
        "previous_budget_max_inr": st.session_state.get("last_budget"),
        "previous_budget_min_inr": st.session_state.get("last_min_budget"),
        "previous_brand": st.session_state.get("last_brand"),
        "previous_recommendation_ids": st.session_state.get(
            "last_recommendations", []
        ),
    }

    instruction = (
        "You are the intent parser for ShopMate AI. "
        "Return ONLY valid JSON. "
        "Classify the current message using conversation context. "
        "Valid intents: shopping, comparison, general, greeting, clarification. "
        "Return keys: intent, category, brand, min_budget_inr, "
        "max_budget_inr, requested_count, is_follow_up, search_query. "
        "Category must be an exact available catalogue category or null. "
        "Brand must be an exact available catalogue brand or null. "
        "Budget values must be numeric INR values or null. "
        "Count must be an integer from 1 to 10 or null. "
        "Do not invent filters or specifications. "
        "A short brand-only message referring to the previous search "
        "should be treated as a follow-up. "
        "Carry forward previous filters only when the message refers "
        "to the previous shopping search. "
        "General knowledge questions must remain general. "
        "Do not classify unrelated technical questions as shopping."
    )

    request = (
        f"Available categories: {json.dumps(categories)}\n"
        f"Available brands: {json.dumps(brands)}\n"
        f"Previous shopping context: {json.dumps(context)}\n"
        f"Current message: {prompt}\n\n"
        "Return the JSON object."
    )

    raw = generate_llm_response(
        request,
        system_instruction=instruction,
    )

    if not raw:
        return None

    raw = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        raw.strip(),
        flags=re.IGNORECASE,
    )

    try:
        data = json.loads(raw)

    except json.JSONDecodeError:

        match = re.search(
            r"\{.*\}",
            raw,
            flags=re.DOTALL,
        )

        if not match:
            return None

        try:
            data = json.loads(match.group(0))
        except json.JSONDecodeError:
            return None

    if not isinstance(data, dict):
        return None

    # --------------------------------------
    # Intent validation
    # --------------------------------------

    allowed_intents = {
        "shopping",
        "comparison",
        "general",
        "greeting",
        "clarification",
    }

    intent = str(
        data.get("intent", "general")
    ).casefold().strip()

    if intent not in allowed_intents:
        intent = "general"

    # --------------------------------------
    # Explicit requirements from user
    # --------------------------------------

    explicit_category = extract_category(prompt)
    explicit_brand = extract_brand(prompt)

    category_lookup = {
        value.casefold(): value
        for value in categories
    }

    brand_lookup = {
        value.casefold(): value
        for value in brands
    }

    parsed_category = data.get("category")
    parsed_brand = data.get("brand")

    category = (
        category_lookup.get(str(parsed_category).casefold())
        if parsed_category else None
    )

    brand = (
        brand_lookup.get(str(parsed_brand).casefold())
        if parsed_brand else None
    )

    # Explicit user requirements always take priority.
    if explicit_category:
        category = category_lookup.get(
            explicit_category.casefold()
        )

    if explicit_brand:
        brand = brand_lookup.get(
            explicit_brand.casefold()
        )

    # --------------------------------------
    # Follow-up detection
    # --------------------------------------

    follow_up = _normalise_bool(
        data.get("is_follow_up", False)
    )

    contextual_follow_up = _is_contextual_follow_up(prompt)

    if contextual_follow_up:
        follow_up = True
        intent = "shopping"

    # Preserve the previous category for brand-only follow-ups.
    if (
        follow_up
        and category is None
        and not explicit_category
    ):
        category = st.session_state.get("last_category")

    # --------------------------------------
    # Budget validation
    # --------------------------------------

    for key in (
        "min_budget_inr",
        "max_budget_inr",
    ):

        value = data.get(key)

        try:
            value = float(value)

            if value <= 0 or value == float("inf"):
                value = None

        except (TypeError, ValueError, OverflowError):
            value = None

        data[key] = value

    # Explicit budget extraction takes priority.
    minimum, maximum = extract_budget_range(prompt)

    if maximum is not None:
        data["min_budget_inr"] = minimum
        data["max_budget_inr"] = maximum

    else:

        explicit_budget = extract_budget(prompt)

        if explicit_budget is not None:
            data["max_budget_inr"] = explicit_budget

    # --------------------------------------
    # Requested product count
    # --------------------------------------

    explicit_count = extract_requested_count(
        prompt,
        default=None,
        maximum=10,
    )

    if explicit_count is not None:
        requested_count = explicit_count

    else:

        try:
            requested_count = int(data.get("requested_count"))

            requested_count = max(
                1,
                min(requested_count, 10),
            )

        except (TypeError, ValueError, OverflowError):
            requested_count = 2

    # --------------------------------------
    # Final validated interpretation
    # --------------------------------------

    data["intent"] = intent
    data["category"] = category
    data["brand"] = brand
    data["requested_count"] = requested_count
    data["is_follow_up"] = follow_up

    data["search_query"] = str(
        data.get("search_query") or prompt
    ).strip()

    return data



# ==========================================
# RECOMMENDATION SEARCH
# ==========================================


def get_recommendations(prompt, intent_data=None):

    intent_data = intent_data or {}

    follow_up = _normalise_bool(
        intent_data.get("is_follow_up", False)
    )

    # Previous filters are available only for follow-ups.
    previous_category = (
        st.session_state.get("last_category")
        if follow_up else None
    )

    previous_budget = (
        st.session_state.get("last_budget")
        if follow_up else None
    )

    previous_min_budget = (
        st.session_state.get("last_min_budget")
        if follow_up else None
    )

    previous_brand = (
        st.session_state.get("last_brand")
        if follow_up else None
    )

    # Current-message requirements take priority.
    explicit_category = extract_category(prompt)
    explicit_brand = extract_brand(prompt)

    category = (
        explicit_category
        or intent_data.get("category")
        or previous_category
    )

    brand = (
        explicit_brand
        or intent_data.get("brand")
        or previous_brand
    )

    budget = intent_data.get("max_budget_inr")

    if budget is None:
        budget = previous_budget

    minimum_budget = intent_data.get("min_budget_inr")

    if minimum_budget is None:
        minimum_budget = previous_min_budget

    requested_count = intent_data.get("requested_count") or 2

    requested_count = max(
        1,
        min(int(requested_count), 10),
    )

    service = load_product_service()

    results = service.get_recommendations(
        query=intent_data.get("search_query") or prompt,
        category=category,
        brand=brand,
        budget_inr=budget,
        top_k=300,
    )

    if results is None:
        results = service.get_products(limit=0)

    if not results.empty:

        results = results.copy()

        # Enforce exact brand filtering.
        if brand and "brand" in results.columns:

            results = results[
                results["brand"]
                .fillna("")
                .astype(str)
                .str.casefold()
                == str(brand).casefold()
            ]

        # Enforce exact category filtering.
        if category and "category" in results.columns:

            results = results[
                results["category"]
                .fillna("")
                .astype(str)
                .str.casefold()
                == str(category).casefold()
            ]

        # Enforce minimum price.
        if minimum_budget is not None:

            results["_filter_price"] = results.apply(
                lambda row: _get_product_price_for_filter(
                    row.to_dict()
                ),
                axis=1,
            )

            results = results[
                results["_filter_price"].notna()
                & (
                    results["_filter_price"]
                    >= minimum_budget
                )
            ].drop(
                columns=["_filter_price"],
                errors="ignore",
            )

    products = results.head(
        requested_count
    ).to_dict(orient="records")

    # Save active filters for the next conversational turn.
    st.session_state.last_category = category
    st.session_state.last_budget = budget
    st.session_state.last_min_budget = minimum_budget
    st.session_state.last_brand = brand

    return (
        products,
        category,
        budget,
        brand,
        minimum_budget,
    )



# ==========================================
# PRODUCT COMPARISON SEARCH
# ==========================================

def _comparison_requested_count(prompt, intent_data=None):

    explicit_count = extract_requested_count(
        prompt,
        default=None,
        maximum=10,
    )

    if explicit_count is not None:

        return max(
            2,
            min(int(explicit_count), 10),
        )

    number_words = {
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

    all_match = re.search(
        r"\b(?:all|every)\s+(two|three|four|five|six|seven|eight|nine|ten|\d{1,2})\b",
        prompt.lower(),
    )

    if all_match:

        raw = all_match.group(1)

        count = (
            int(raw)
            if raw.isdigit()
            else number_words[raw]
        )

        return max(
            2,
            min(count, 10),
        )

    parsed_count = (
        intent_data or {}
    ).get("requested_count")

    try:
        parsed_count = int(parsed_count)

    except (TypeError, ValueError):
        parsed_count = 2

    return max(
        2,
        min(parsed_count, 10),
    )


def find_comparison_products(prompt, intent_data=None):

    query = prompt.casefold()

    requested_count = _comparison_requested_count(
        prompt,
        intent_data,
    )

    service = load_product_service()

    catalogue = service.get_products(limit=10000)

    catalogue_records = catalogue.to_dict(
        orient="records"
    )

    # 1. Exact product-name matches.

    matches = []

    for product in catalogue_records:

        name = str(
            product.get("name") or ""
        ).strip()

        if not name:
            continue

        position = query.find(name.casefold())

        if position >= 0:
            matches.append(
                (position, -len(name), product)
            )

    matches.sort(
        key=lambda item: (item[1], item[0])
    )

    selected = []
    occupied = []
    seen_ids = set()

    for position, negative_length, product in matches:

        name = str(
            product.get("name") or ""
        ).strip()

        end_position = position + len(name)

        if any(
            position < end and end_position > start
            for start, end in occupied
        ):
            continue

        product_id = str(
            product.get("product_id") or name
        ).casefold()

        if product_id in seen_ids:
            continue

        selected.append((position, product))

        occupied.append(
            (position, end_position)
        )

        seen_ids.add(product_id)

    if selected:

        selected.sort(
            key=lambda item: item[0]
        )

        return [
            product
            for _, product in selected[:requested_count]
        ]

    # 2. Previous products only when explicitly referenced.

    refers_to_previous = bool(
        re.search(
            r"\b(these|those|them|above products|previous products|"
            r"recommended products|the results|these options)\b|"
            r"\b(?:top|best)\s+(?:\d+|two|three|four|five|six|seven|eight|nine|ten)\b",
            query,
        )
    )

    if refers_to_previous:

        previous_ids = st.session_state.get(
            "last_recommendations",
            [],
        )

        previous_products = []

        for product_id in previous_ids:

            product = service.get_product_by_id(
                product_id
            )

            if product:
                previous_products.append(product)

        return previous_products[:requested_count]

    # 3. Explicit brand comparison.

    available_brands = (
        catalogue["brand"]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
        if "brand" in catalogue.columns
        else []
    )

    matched_brands = [
        brand
        for brand in sorted(
            available_brands,
            key=len,
            reverse=True,
        )
        if re.search(
            rf"(?<!\w){re.escape(brand.casefold())}(?!\w)",
            query,
        )
    ]

    comparison_category = (
        extract_category(prompt)
        or st.session_state.get("last_category")
    )

    if len(matched_brands) >= 2:

        brand_products = []

        for brand in matched_brands[:requested_count]:

            brand_matches = service.get_products(
                brand=brand,
                category=comparison_category,
                limit=1,
            )

            if not brand_matches.empty:

                brand_products.append(
                    brand_matches.iloc[0].to_dict()
                )

        return brand_products[:requested_count]

    return []


# ==========================================
# PRODUCT CARD
# ==========================================

def render_product_card(product):

    name = html_lib.escape(
        _clean_product_value(
            product.get("name")
        ) or "Unnamed product"
    )

    brand = html_lib.escape(
        _clean_product_value(
            product.get("brand")
        )
    )

    category = html_lib.escape(
        _clean_product_value(
            product.get("category")
        )
    )

    description = html_lib.escape(
        _clean_product_value(
            product.get("description")
        )
    )

    price, price_label = _format_product_price(product)

    specification_fields = [
        ("Processor", "processor"),
        ("RAM", "ram"),
        ("Storage", "storage"),
        ("Graphics", "graphics"),
        ("Display", "display"),
        ("Operating System", "operating_system"),
    ]

    specifications = []

    for label, key in specification_fields:

        value = _clean_product_value(
            product.get(key)
        )

        if value:

            specifications.append(
                f"<li><b>{label}:</b> "
                f"{html_lib.escape(value)}</li>"
            )

    specs_html = "".join(specifications)

    image_url = _clean_product_value(
        product.get("image_url")
    )

    if image_url.startswith(("https://", "http://")):

        image_html = (
            f'<img src="{html_lib.escape(image_url, quote=True)}" '
            f'alt="{name}">'
        )

    else:

        image_html = (
            '<div class="product-placeholder">🛍️</div>'
        )

    recommendation_reason = html_lib.escape(
        _clean_product_value(
            product.get("recommendation_reason")
        )
    )

    strength = html_lib.escape(
        _clean_product_value(
            product.get("recommendation_strength")
        )
    )

    html(f"""
    <div class="pcard chat-product-card">

      {image_html}

      <h4>{name}</h4>

      <div class="product-category">
        {brand} {category}
      </div>

      <div class="price">
        {price}
      </div>

      <div class="price-label">
        {html_lib.escape(price_label)}
      </div>

      <ul>{specs_html}</ul>

      <p class="product-description">
        {description}
      </p>

      <p class="product-description">
        {recommendation_reason}
      </p>

      <div class="product-category">
        {strength}
      </div>

    </div>
    """)


# ==========================================
# PRODUCT COMPARISON
# ==========================================

def render_comparison(products):

    if len(products) < 2:

        st.info(
            "Please ask me to compare at least two products. "
            "For example: Compare Lenovo and HP laptops."
        )

        return

    st.markdown("#### ⚖️ Product comparison")

    fields = [
        ("Brand", "brand"),
        ("Category", "category"),
        ("Price", "price"),
        ("Processor", "processor"),
        ("RAM", "ram"),
        ("Storage", "storage"),
        ("Graphics", "graphics"),
        ("Display", "display"),
        ("Operating System", "operating_system"),
        ("Availability", "in_stock"),
    ]

    rows = []

    for label, key in fields:

        row = {
            "Specification": label
        }

        for product in products:

            product_name = _clean_product_value(
                product.get("name")
            ) or "Unnamed product"

            if key == "price":

                value, price_label = _format_product_price(
                    product
                )

                value = f"{value} ({price_label})"

            elif key == "in_stock":

                stock_value = product.get("in_stock")

                if (
                    stock_value is True
                    or str(stock_value).lower() == "true"
                ):
                    value = "In stock"

                elif (
                    stock_value is False
                    or str(stock_value).lower() == "false"
                ):
                    value = "Out of stock"

                else:
                    value = "Not available"

            else:

                value = _clean_product_value(
                    product.get(key)
                ) or "Not available"

            row[product_name] = value

        rows.append(row)

    st.dataframe(
        rows,
        use_container_width=True,
        hide_index=True,
    )


# ==========================================
# SIDEBAR
# ==========================================

def render_sidebar():

    with st.sidebar:

        html("""
        <div class="brand">
          <div class="logo">🛍️</div>
          <div class="bh">ShopMate AI</div>
          <div class="sub">Product Recommendation Assistant</div>
          <div class="tag">Smarter Shopping. Powered by AI.</div>
        </div>
        """)

        st.divider()

        page = st.radio(
            "NAVIGATION",
            [
                "💬 Chat Assistant",
                "ℹ️ About Project",
            ],
            key="page_radio",
            label_visibility="collapsed",
        )

        st.divider()

        st.write("")

        st.caption(
            "Demo catalogue currently contains 300 products."
        )

        if st.button(
            "Clear conversation",
            use_container_width=True,
        ):

            for key in [
                "messages",
                "last_recommendations",
                "last_comparison_ids",
                "last_category",
                "last_budget",
                "last_min_budget",
                "last_brand",
            ]:

                st.session_state.pop(
                    key,
                    None,
                )

            st.rerun()

    return page


# ==========================================
# HEADER
# ==========================================

def render_header():

    html("""
    <div class="hero">

      <div class="ttl">

        <div class="spark">✨</div>

        <div>

          <div class="hh">
            Your AI Shopping Assistant
          </div>

          <div class="hp">
            Describe what you need. I'll help you find the right product.
          </div>

        </div>

      </div>

      <div class="hero-art">🛍️</div>

    </div>
    """)


# ==========================================
# MESSAGE PROCESSING
# ==========================================

def process_prompt(prompt):

    prompt = prompt.strip()

    if not prompt:
        return

    st.session_state.messages.append({
        "role": "user",
        "content": prompt,
    })

    # ======================================
    # FINAL RECOMMENDATION
    # ======================================

    previous_candidates = get_previous_candidate_products()

    if (
        previous_candidates
        and is_final_recommendation_request(prompt)
    ):

        selected_products, decision = select_final_products(
            prompt,
            previous_candidates,
        )

        if selected_products:

            selected_ids = [
                product.get("product_id")
                for product in selected_products
                if product.get("product_id")
            ]

            # Update the active shortlist.
            st.session_state.last_recommendations = selected_ids

            # Clear the old comparison shortlist.
            st.session_state.last_comparison_ids = []

            winner = selected_products[0]

            winner_name = _clean_product_value(
                winner.get("name")
            ) or "Selected product"

            response = (
                "## My final recommendation\n\n"
                f"**My pick: {winner_name}**\n\n"
                f"{decision}\n\n"
            )

            if len(selected_products) == 1:

                response += (
                    "Based on the available catalogue information, "
                    "I would choose this product."
                )

            else:

                response += (
                    f"I've selected {len(selected_products)} "
                    "strongest options from the products we evaluated."
                )

            st.session_state.messages.append({

                "role": "assistant",

                "content": response,

                "products": selected_products,

                "product_ids": selected_ids,

                "replace_previous_results": True,

                "final_recommendation": True,

            })

        else:

            st.session_state.messages.append({
                "role": "assistant",
                "content": decision,
            })

        return

    # ======================================
    # INTERPRET USER MESSAGE
    # ======================================

    intent_data = interpret_user_message(prompt)

    if not intent_data:

        response = generate_llm_response(
            prompt,
            system_instruction=(
                "You are ShopMate AI. Respond naturally to the user's "
                "latest message. If it is unclear whether they want "
                "a product search, ask one short clarifying question. "
                "Do not claim to have searched the catalogue unless "
                "a search was performed."
            ),
        ) or (
            "I didn't quite understand that. "
            "Could you rephrase what you'd like help with?"
        )

        st.session_state.messages.append({
            "role": "assistant",
            "content": response,
        })

        return

    intent = intent_data["intent"]

    # ======================================
    # GENERAL CONVERSATION
    # ======================================

    if intent in {
        "general",
        "greeting",
        "clarification",
    }:

        response = generate_llm_response(
            prompt,
            system_instruction=(
                "You are ShopMate AI, a friendly and capable "
                "conversational assistant. Answer the user's actual "
                "question directly and naturally. Do not force the "
                "conversation back to shopping. Do not claim to have "
                "searched products. If a question is ambiguous, "
                "ask one concise clarification."
            ),
        ) or (
            "I'm here to help. "
            "Could you tell me a little more about what you mean?"
        )

        st.session_state.last_category = None
        st.session_state.last_budget = None
        st.session_state.last_min_budget = None
        st.session_state.last_brand = None

        st.session_state.messages.append({
            "role": "assistant",
            "content": response,
        })

        return

    # ======================================
    # COMPARISON
    # ======================================

    if intent == "comparison":

        # Clear the previous comparison before a new comparison.
        st.session_state.last_comparison_ids = []

        products = find_comparison_products(
            prompt,
            intent_data,
        )

        if len(products) >= 2:

            explanation = generate_llm_response(
                f"Compare only these {len(products)} exact catalogue products. "
                "Explain the meaningful differences and say when data is "
                "missing. Do not invent facts. User request: "
                + prompt
                + "\nCatalogue data: "
                + json.dumps(
                    _prepare_products_for_llm(products),
                    ensure_ascii=False,
                ),

                system_instruction=(
                    "You are ShopMate AI. Compare only the supplied "
                    "catalogue records. Do not add outside specifications, "
                    "prices, ratings or performance claims. Be concise "
                    "and explain which product fits which stated priority "
                    "only when the provided data supports it."
                ),
            ) or (
                "Here is the side-by-side comparison "
                "of the catalogue products."
            )

            # IMPORTANT:
            # Save the exact IDs used in this comparison.

            st.session_state.last_comparison_ids = [
                product.get("product_id")
                for product in products
                if product.get("product_id")
            ]

            # The comparison shortlist becomes the active shortlist.
            st.session_state.last_recommendations = (
                st.session_state.last_comparison_ids.copy()
            )

            st.session_state.messages.append({

                "role": "assistant",

                "content": explanation,

                "comparison_products": products,

            })

        else:

            response = generate_llm_response(
                prompt,
                system_instruction=(
                    "The user wants to compare products, but the "
                    "catalogue matcher could not identify two exact "
                    "products. Ask them to name the two products, "
                    "or ask whether they want to find options first."
                ),
            ) or (
                "Which two products would you like me to compare?"
            )

            st.session_state.messages.append({
                "role": "assistant",
                "content": response,
            })

        return

    # ======================================
    # SHOPPING RECOMMENDATION
    # ======================================

    products, category, budget, brand, minimum_budget = (
        get_recommendations(
            prompt,
            intent_data,
        )
    )

    st.session_state.last_recommendations = [
        product.get("product_id")
        for product in products
        if product.get("product_id")
    ]

    # A new shopping search replaces the previous comparison.
    st.session_state.last_comparison_ids = []

    if products:

        explanation = generate_product_explanation(
            prompt,
            products,
        )

        response = (
            f"I found **{len(products)} matching product(s)** "
            "in the catalogue.\n\n"
        )

        if category:

            response += (
                f"**Category:** {category}\n\n"
            )

        if minimum_budget is not None and budget is not None:

            response += (
                f"**Budget range:** "
                f"₹{minimum_budget:,.0f} – ₹{budget:,.0f}\n\n"
            )

        elif budget is not None:

            response += (
                f"**Maximum budget:** ₹{budget:,.0f}\n\n"
            )

        if brand:

            response += (
                f"**Brand:** {brand}\n\n"
            )

        response += (
            explanation
            + "\n\nHere are the recommended products:"
        )

        st.session_state.messages.append({

            "role": "assistant",

            "content": response,

            "products": products,

        })

    else:

        response = generate_llm_response(

            "The catalogue search returned zero products for this request. "
            "Explain that no matching catalogue items were found, mention "
            "the applied filters, and ask one useful question or suggest "
            "a reasonable way to broaden the search. Do not claim that "
            "other products exist.\n"
            f"User request: {prompt}\n"
            "Applied filters: "
            + json.dumps({
                "category": category,
                "brand": brand,
                "min_budget_inr": minimum_budget,
                "max_budget_inr": budget,
            }),

            system_instruction=(
                "You are ShopMate AI. Be transparent that the local "
                "catalogue search returned no results. Never invent "
                "products or claim to have searched external stores."
            ),
        ) or (
            "I couldn't find a matching product in the current catalogue. "
            "Would you like to adjust the budget or category?"
        )

        st.session_state.messages.append({
            "role": "assistant",
            "content": response,
        })


# ==========================================
# CHAT ASSISTANT
# ==========================================

def render_chat():

    render_header()

    html("""
    <div class="chat-intro">

      <span>💬</span>

      <div>

        <b>Let's find your perfect product</b>

        <p>
          Ask questions naturally. No fixed prompts required.
        </p>

      </div>

    </div>
    """)

    if "messages" not in st.session_state:

        st.session_state.messages = [{
            "role": "assistant",
            "content": (
                "Hello! Welcome to ShopMate AI.\n\n"
                "I'm here to help you find the right product. "
                "What are you shopping for today?"
            ),
        }]

    messages = st.session_state.messages

    replacement_index = max(
        (
            index
            for index, item in enumerate(messages)
            if item.get("replace_previous_results")
        ),
        default=-1,
    )

    for message_index, message in enumerate(messages):

        with st.chat_message(message["role"]):

            st.markdown(message["content"])

            # Hide earlier result panels after the final recommendation.
            show_result_panel = (
                message_index >= replacement_index
            )

            products = (
                message.get("products", [])
                if show_result_panel
                else []
            )

            if (
                show_result_panel
                and not products
                and message.get("product_ids")
            ):

                service = load_product_service()

                products = [
                    product
                    for product_id in message["product_ids"]
                    if (
                        product := service.get_product_by_id(
                            product_id
                        )
                    )
                ]

            if products:

                columns = st.columns(
                    min(len(products), 3)
                )

                for index, product in enumerate(products):

                    with columns[index % len(columns)]:

                        render_product_card(product)

            comparison_products = (
                message.get("comparison_products", [])
                if show_result_panel
                else []
            )

            if (
                show_result_panel
                and not comparison_products
                and message.get("comparison_ids")
            ):

                service = load_product_service()

                comparison_products = [
                    product
                    for product_id in message["comparison_ids"]
                    if (
                        product := service.get_product_by_id(
                            product_id
                        )
                    )
                ]

            if comparison_products:

                render_comparison(
                    comparison_products
                )

    prompt = st.chat_input(
        "Ask anything about laptops, smartphones, headphones..."
    )

    if prompt:

        process_prompt(prompt)

        st.rerun()


# ==========================================
# ABOUT PROJECT
# ==========================================

def render_about():

    html(
        '<div class="section-heading">About ShopMate AI</div>'
    )

    st.write(
        "ShopMate AI is an AI-based e-commerce product recommendation "
        "assistant designed to understand natural-language shopping "
        "requirements and recommend suitable electronics."
    )

    st.markdown("### Supported product categories")

    st.markdown(
        "- Laptops\n"
        "- Smartphones\n"
        "- Headphones\n"
        "- Earbuds"
    )

    st.markdown("### Technology stack")

    st.markdown(
        "- Python and Streamlit\n"
        "- Groq API (LLM integration)\n"
        "- TF-IDF and cosine similarity\n"
        "- Scikit-learn\n"
        "- Pandas\n"
        "- Local product catalogue"
    )

    st.info(
        "Groq interprets natural-language messages, identifies shopping "
        "requirements and explains results. The Python recommendation "
        "engine performs catalogue filtering and ranking. Product facts "
        "shown to the assistant come from the local catalogue."
    )


# ==========================================
# MAIN APPLICATION
# ==========================================

def render_app():

    page = render_sidebar()

    if page == "💬 Chat Assistant":

        render_chat()

    else:

        render_about()

    html("""
    <div class="footer-text">
      ShopMate AI • Built with Python, Streamlit and Groq
    </div>
    """)


# ==========================================
# APPLICATION ENTRY POINT
# ==========================================

if __name__ == "__main__":
    render_app()
