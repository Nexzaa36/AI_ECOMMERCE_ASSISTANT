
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
    """
    Generates a conversational response using Groq.

    Previous conversation messages are passed as context.
    The current user message is excluded from history because
    generate_response() adds the current prompt itself.
    """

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
        # Keep the detailed error in server logs, not in the user interface.
        print(
            f"Groq LLM error: {type(error).__name__}: {error}"
        )
        return None


def _prepare_products_for_llm(products):
    """
    Creates a restricted, JSON-serializable representation
    of real catalogue products.

    Only existing product information is passed to Groq.
    """

    llm_products = []

    for product in products:
        price, price_label = _format_product_price(product)

        llm_products.append({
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
            "graphics": _clean_product_value(
                product.get("graphics")
            ),
            "display": _clean_product_value(
                product.get("display")
            ),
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


def generate_product_explanation(prompt, products):
    """Ask Groq to explain only the catalogue products actually returned."""
    if not products:
        return "I couldn't find a matching product in the current catalogue."

    catalogue_data = _prepare_products_for_llm(products)
    instruction = (
        "You are ShopMate AI, a conversational electronics shopping assistant. "
        "Explain the supplied catalogue results naturally and help the user "
        "understand why they may fit the request. You MUST use only the "
        "provided product data. Do not invent products, specifications, "
        "ratings, review counts, prices, battery claims, performance claims, "
        "or availability. Do not claim a product is the best unless the "
        "provided data supports that. Mention that prices are catalogue "
        "prices and are not live verified when the data says so. Keep the "
        "answer concise, conversational, and useful. Do not repeat every "
        "field because the product cards already show specifications. "
        "If information is missing, do not guess."
    )
    request = (
        f"User request: {prompt}\n\n"
        "The following are the exact products selected by the Python "
        "recommendation engine. Explain these products only:\n"
        + json.dumps(catalogue_data, ensure_ascii=False)
    )
    answer = generate_llm_response(request, system_instruction=instruction)
    return answer or "I've found these catalogue matches. Their available specifications and prices are shown on the product cards below."


def generate_comparison_explanation(prompt, products):
    """Keep comparison narration factual; the comparison table has the data."""
    if len(products) < 2:
        return "I need at least two matching catalogue products to compare."
    names = [
        _clean_product_value(product.get("name")) or "Unnamed product"
        for product in products
    ]
    return (
        "Here is a side-by-side comparison of the catalogue products: "
        + ", ".join(f"**{name}**" for name in names)
        + ". The table below shows the available specifications; missing "
          "details are marked as not available."
    )


# ==========================================
# PAGE CONFIGURATION
# ==========================================

def html(block: str):
    st.markdown(block, unsafe_allow_html=True)


# ==========================================
# ORIGINAL PRODUCT ILLUSTRATIONS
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
    """
    Returns (minimum_budget, maximum_budget).

    Examples:
        between ₹20,000 and ₹35,000 -> (20000, 35000)
        between 20k and 35k         -> (20000, 35000)
        from 20,000 to 35,000       -> (20000, 35000)

    Returns (None, None) when no range is detected.
    """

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
    """
    Extracts the maximum/target budget.

    For a range, returns the upper limit.
    """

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
    """Extract how many products the user explicitly requested.

    Supports examples such as "only 2", "top 2", "suggest 2 laptops",
    "2 products", and number words from one to ten.
    Defaults to the top 2 products when the user does not specify a count.
    """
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
    word_pattern = r"(?<!\w)(one|two|three|four|five|six|seven|eight|nine|ten)(?!\w)"

    # Prefer a number close to a product-count phrase so budget amounts
    # such as ₹50,000 are not mistaken for the requested result count.
    count_patterns = [
        rf"\b(?:only|just|top|best|show|suggest|recommend|give me|find)\s+{number_pattern}",
        rf"{number_pattern}\s+(?:products?|recommendations?|options?|laptops?|phones?|smartphones?|headphones?|earbuds?)\b",
        rf"\b(?:only|just|top|best|show|suggest|recommend|give me|find)\s+{word_pattern}",
        rf"\b{word_pattern}\s+(?:products?|recommendations?|options?|laptops?|phones?|smartphones?|headphones?|earbuds?)\b",
    ]

    for index, pattern in enumerate(count_patterns):
        match = re.search(pattern, query, re.IGNORECASE)
        if not match:
            continue

        raw_count = match.group(1).lower()
        count = int(raw_count) if raw_count.isdigit() else number_words[raw_count]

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
    brands = [
        "Lenovo",
        "HP",
        "Dell",
        "Samsung",
        "Apple",
        "OnePlus",
        "Sony",
        "JBL",
        "boAt",
    ]

    query = prompt.lower()

    for brand in brands:
        if re.search(
            rf"(?<!\w){re.escape(brand.lower())}(?!\w)",
            query,
        ):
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

    # Treat common greeting follow-ups as greetings too, without
    # classifying messages that contain an actual shopping request.
    return bool(
        re.fullmatch(
            r"(?:hi|hello|hey)\s+(?:there\s+)?how are you",
            query,
        )
    )


def is_general_knowledge_question(prompt):
    """Identify common technical questions that are not product comparisons."""
    query = prompt.lower().strip()

    technical_terms = (
        "ram", "storage", "ssd", "hdd", "processor", "cpu",
        "gpu", "graphics card", "refresh rate", "resolution",
        "battery", "bluetooth", "wifi", "wi-fi", "operating system",
        "amoled", "oled", "lcd", "cache", "rom",
    )

    asks_difference = bool(
        re.search(r"\b(what is the difference|difference between|"
                    r"explain the difference|how does .* differ)\b", query)
    )

    return asks_difference and any(term in query for term in technical_terms)


def is_comparison_request(prompt):
    """Return True for product comparisons, not general technical questions."""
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


# ==========================================
# PRICE FILTER HELPER
# ==========================================

def _get_product_price_for_filter(product):
    """
    Gets the price used for budget-range filtering.

    Prioritizes the matched price supplied by ProductService.
    Falls back to the catalogue price when necessary.
    """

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


def _prioritize_brand_diversity(results, requested_count):
    """Prefer different brands among the first recommendations.

    The recommendation engine's relevance order is preserved within each
    brand. If the catalogue has too few distinct brands, remaining products
    are appended in their original ranking order.
    """
    if results is None or results.empty or requested_count <= 1:
        return results

    if "brand" not in results.columns:
        return results

    selected_indices = []
    seen_brands = set()

    # First pass: best-ranked product from each available brand.
    for index, row in results.iterrows():
        brand = _clean_product_value(row.get("brand")).casefold()
        if brand and brand not in seen_brands:
            selected_indices.append(index)
            seen_brands.add(brand)
            if len(selected_indices) >= requested_count:
                break

    # Second pass: fill remaining slots with the original ranked results.
    if len(selected_indices) < requested_count:
        for index in results.index:
            if index not in selected_indices:
                selected_indices.append(index)
                if len(selected_indices) >= requested_count:
                    break

    return results.loc[selected_indices]


# ==========================================
# LLM CONVERSATION UNDERSTANDING
# ==========================================

def interpret_user_message(prompt):
    """Use Groq to classify the message and extract shopping requirements.

    The LLM decides whether the user is shopping, comparing, chatting, or
    asking a general question. Python still validates and executes filters.
    """
    service = load_product_service()
    catalogue = service.get_products(limit=10000)
    categories = sorted(
        catalogue["category"].dropna().astype(str).unique().tolist()
    ) if "category" in catalogue.columns else [
        "Laptop", "Smartphone", "Headphones", "Earbuds"
    ]
    brands = sorted(
        catalogue["brand"].dropna().astype(str).unique().tolist()
    ) if "brand" in catalogue.columns else []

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
        "You are the intent and requirement parser for ShopMate AI. "
        "Return ONLY one valid JSON object, with no markdown and no prose. "
        "Classify the user's CURRENT message using the conversation context. "
        "Valid intent values: shopping, comparison, general, greeting, "
        "clarification. Output these keys: intent, category, brand, "
        "min_budget_inr, max_budget_inr, requested_count, is_follow_up, "
        "search_query. category must be one of the supplied catalogue "
        "categories or null. brand must be an exact available catalogue "
        "brand or null. Numeric budget values must be numbers in INR, not "
        "strings; use null when absent. requested_count must be an integer "
        "from 1 to 10 or null. is_follow_up is a boolean. search_query is "
        "a concise search phrase retaining product requirements and use case. "
        "IMPORTANT: a general question such as 'what is day and moon', "
        "'what is the moon', or 'explain photosynthesis' is general, NOT "
        "shopping, even if the previous conversation was about laptops. "
        "Only carry over a previous category or budget when the current "
        "message clearly refers to the previous shopping search, such as "
        "'show cheaper ones', 'what about HP', or 'show top 2'. A new, "
        "unrelated question must not inherit old shopping filters. "
        "A product request without a count has requested_count null; the "
        "application will use its default of two. If the user asks a "
        "comparison, use comparison intent. Do not treat general knowledge "
        "questions about technical concepts as product comparisons. "
        "Do not infer a budget or specification that the user did not state."
    )

    request = (
        f"Available categories: {json.dumps(categories)}\n"
        f"Available brands: {json.dumps(brands)}\n"
        f"Current shopping context: {json.dumps(context)}\n"
        f"Current user message: {prompt}\n\n"
        "Return the required JSON object now."
    )
    raw = generate_llm_response(request, system_instruction=instruction)
    if not raw:
        return None

    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.IGNORECASE)
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
        if not match:
            return None
        try:
            data = json.loads(match.group(0))
        except json.JSONDecodeError:
            return None

    if not isinstance(data, dict):
        return None

    allowed_intents = {"shopping", "comparison", "general", "greeting", "clarification"}
    intent = str(data.get("intent", "general")).lower().strip()
    if intent not in allowed_intents:
        intent = "general"
    data["intent"] = intent

    category = data.get("category")
    category_lookup = {str(value).casefold(): value for value in categories}
    data["category"] = category_lookup.get(str(category).casefold()) if category else None

    brand = data.get("brand")
    brand_lookup = {str(value).casefold(): value for value in brands}
    data["brand"] = brand_lookup.get(str(brand).casefold()) if brand else None

    for key in ("min_budget_inr", "max_budget_inr"):
        value = data.get(key)
        try:
            data[key] = float(value) if value is not None else None
            if data[key] is not None and data[key] <= 0:
                data[key] = None
        except (TypeError, ValueError):
            data[key] = None

    try:
        count = int(data.get("requested_count"))
        data["requested_count"] = max(1, min(count, 10))
    except (TypeError, ValueError):
        data["requested_count"] = 2

    data["is_follow_up"] = bool(data.get("is_follow_up", False))
    data["search_query"] = str(data.get("search_query") or prompt).strip()
    return data


# ==========================================
# RECOMMENDATION SEARCH
# ==========================================

def get_recommendations(prompt, intent_data=None):
    """Retrieve products using requirements interpreted by Groq."""
    intent_data = intent_data or {}
    follow_up = bool(intent_data.get("is_follow_up"))

    previous_category = st.session_state.get("last_category") if follow_up else None
    previous_budget = st.session_state.get("last_budget") if follow_up else None
    previous_min_budget = st.session_state.get("last_min_budget") if follow_up else None
    previous_brand = st.session_state.get("last_brand") if follow_up else None

    category = intent_data.get("category") or previous_category
    budget = intent_data.get("max_budget_inr")
    if budget is None:
        budget = previous_budget
    minimum_budget = intent_data.get("min_budget_inr")
    if minimum_budget is None:
        minimum_budget = previous_min_budget
    brand = intent_data.get("brand") or previous_brand

    requested_count = intent_data.get("requested_count") or 2
    requested_count = max(1, min(int(requested_count), 10))

    # Persist only the active shopping context. General questions never call
    # this function, so they cannot accidentally inherit or overwrite it.
    st.session_state.last_category = category
    st.session_state.last_budget = budget
    st.session_state.last_min_budget = minimum_budget
    st.session_state.last_brand = brand

    service = load_product_service()
    results = service.get_recommendations(
        query=intent_data.get("search_query") or prompt,
        category=category,
        brand=brand,
        budget_inr=budget,
        top_k=300,
    )

    if minimum_budget is not None and not results.empty:
        results = results.copy()
        results["_filter_price"] = results.apply(
            lambda row: _get_product_price_for_filter(row.to_dict()),
            axis=1,
        )
        results = results[
            results["_filter_price"].notna()
            & (results["_filter_price"] >= minimum_budget)
        ].drop(columns=["_filter_price"], errors="ignore")

    # Keep the recommendation engine's relevance ranking intact. Do not
    # reorder its best matches merely to force brand diversity.
    products = results.head(requested_count).to_dict(orient="records")
    return products, category, budget, brand, minimum_budget


# ==========================================
# PRODUCT COMPARISON SEARCH
# ==========================================

def find_comparison_products(prompt):
    """Find only products relevant to the explicit comparison request.

    Previous recommendations are reused only when the user explicitly
    refers to them (for example, "compare these products").
    """
    query = prompt.lower()
    service = load_product_service()

    refers_to_previous = bool(
        re.search(
            r"\b(these|those|them|above products|previous products|"
            r"recommended products)\b",
            query,
        )
    )

    if refers_to_previous:
        previous_ids = st.session_state.get("last_recommendations", [])
        previous_products = []

        for product_id in previous_ids:
            product = service.get_product_by_id(product_id)
            if product:
                previous_products.append(product)

        if len(previous_products) >= 2:
            return previous_products[:3]

    catalogue = service.get_products(limit=7908)
    catalogue_records = catalogue.to_dict(orient="records")

    # Prefer exact catalogue product names mentioned by the user.
    named_products = []
    for product in catalogue_records:
        name = str(product.get("name", "")).strip()
        if name and name.lower() in query:
            named_products.append(product)

    if len(named_products) >= 2:
        return named_products[:3]

    # Match brands mentioned in the request against actual catalogue brands.
    available_brands = (
        catalogue["brand"].dropna().astype(str).unique()
        if "brand" in catalogue.columns else []
    )
    matched_brands = [
        brand for brand in sorted(available_brands, key=len, reverse=True)
        if re.search(rf"(?<!\w){re.escape(brand.lower())}(?!\w)", query)
    ]

    comparison_category = (
        extract_category(prompt)
        or st.session_state.get("last_category")
    )

    if len(matched_brands) >= 2:
        brand_products = []
        for brand in matched_brands[:3]:
            matches = service.get_products(
                brand=brand,
                category=comparison_category,
                limit=1,
            )
            if not matches.empty:
                brand_products.append(matches.iloc[0].to_dict())

        # Do not silently substitute products from an earlier search.
        return brand_products if len(brand_products) >= 2 else []

    return []


# ==========================================
# PRODUCT CARD HELPERS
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


# ==========================================
# PRODUCT CARD
# ==========================================

def render_product_card(product):
    name = html_lib.escape(
        _clean_product_value(product.get("name"))
        or "Unnamed product"
    )

    brand = html_lib.escape(
        _clean_product_value(product.get("brand"))
    )

    category = html_lib.escape(
        _clean_product_value(product.get("category"))
    )

    description = html_lib.escape(
        _clean_product_value(product.get("description"))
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
        value = _clean_product_value(product.get(key))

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

      <div class="price">{price}</div>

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
        row = {"Specification": label}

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
                if stock_value is True or str(stock_value).lower() == "true":
                    value = "In stock"
                elif stock_value is False or str(stock_value).lower() == "false":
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
            ["💬 Chat Assistant", "ℹ️ About Project"],
            key="page_radio",
            label_visibility="collapsed",
        )

        st.divider()

        

        st.write("")
        st.caption("Demo catalogue currently contains 300 products.")

        if st.button(
            "Clear conversation",
            use_container_width=True,
        ):
            for key in [
                "messages",
                "last_recommendations",
                "last_category",
                "last_budget",
                "last_min_budget",
                "last_brand",
            ]:
                st.session_state.pop(key, None)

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
          <div class="hh">Your AI Shopping Assistant</div>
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

    st.session_state.messages.append({"role": "user", "content": prompt})

    # Groq interprets every new message before the application chooses a path.
    intent_data = interpret_user_message(prompt)
    if not intent_data:
        response = generate_llm_response(
            prompt,
            system_instruction=(
                "You are ShopMate AI. Respond naturally to the user's latest "
                "message. If it is unclear whether they want a product search, "
                "ask one short clarifying question. Do not claim to have "
                "searched the catalogue unless a search was performed."
            ),
        ) or "I didn't quite understand that. Could you rephrase what you'd like help with?"
        st.session_state.messages.append({"role": "assistant", "content": response})
        return

    intent = intent_data["intent"]

    # A new non-shopping topic must not reuse the previous product category.
    if intent in {"general", "greeting", "clarification"}:
        response = generate_llm_response(
            prompt,
            system_instruction=(
                "You are ShopMate AI, a friendly and capable conversational "
                "assistant. Answer the user's actual question directly and "
                "naturally. Do not force the conversation back to shopping. "
                "Do not claim to have searched products. If a question is "
                "ambiguous, ask one concise clarification."
            ),
        ) or "I'm here to help. Could you tell me a little more about what you mean?"
        st.session_state.last_category = None
        st.session_state.last_budget = None
        st.session_state.last_min_budget = None
        st.session_state.last_brand = None
        st.session_state.messages.append({"role": "assistant", "content": response})
        return

    if intent == "comparison":
        products = find_comparison_products(prompt)
        if len(products) >= 2:
            explanation = generate_llm_response(
                "Compare only these exact catalogue products. Explain the "
                "meaningful differences and say when data is missing. Do not "
                "invent any facts. User request: " + prompt + "\nCatalogue data: "
                + json.dumps(_prepare_products_for_llm(products), ensure_ascii=False),
                system_instruction=(
                    "You are ShopMate AI. Compare only the supplied catalogue "
                    "records. Do not add outside specifications, prices, "
                    "ratings, or performance claims. Be concise and explain "
                    "which product fits which stated priority only when the "
                    "provided data supports it."
                ),
            ) or "Here is the side-by-side comparison of the catalogue products."
            st.session_state.messages.append({
                "role": "assistant",
                "content": explanation,
                "comparison_products": products,
            })
        else:
            response = generate_llm_response(
                prompt,
                system_instruction=(
                    "The user wants to compare products, but the catalogue "
                    "matcher could not identify two exact products. Ask them "
                    "to name the two products, or ask whether they want you "
                    "to find options first."
                ),
            ) or "Which two products would you like me to compare?"
            st.session_state.messages.append({"role": "assistant", "content": response})
        return

    # Shopping request: only the interpreted structured requirements reach
    # the catalogue engine. Product selection remains deterministic in Python.
    products, category, budget, brand, minimum_budget = get_recommendations(
        prompt, intent_data
    )
    st.session_state.last_recommendations = [
        product.get("product_id") for product in products
        if product.get("product_id")
    ]

    if products:
        explanation = generate_product_explanation(prompt, products)
        response = f"I found **{len(products)} matching product(s)** in the catalogue.\n\n"
        if category:
            response += f"**Category:** {category}\n\n"
        if minimum_budget is not None and budget is not None:
            response += f"**Budget range:** ₹{minimum_budget:,.0f} – ₹{budget:,.0f}\n\n"
        elif budget is not None:
            response += f"**Maximum budget:** ₹{budget:,.0f}\n\n"
        if brand:
            response += f"**Brand:** {brand}\n\n"
        response += explanation + "\n\nHere are the recommended products:"
        st.session_state.messages.append({
            "role": "assistant", "content": response, "products": products,
        })
    else:
        response = generate_llm_response(
            "The catalogue search returned zero products for this request. "
            "Explain that no matching catalogue items were found, mention "
            "the applied filters, and ask one useful question or suggest a "
            "reasonable way to broaden the search. Do not claim that other "
            "products exist.\nUser request: " + prompt +
            "\nApplied filters: " + json.dumps({
                "category": category,
                "brand": brand,
                "min_budget_inr": minimum_budget,
                "max_budget_inr": budget,
            }),
            system_instruction=(
                "You are ShopMate AI. Be transparent that the local catalogue "
                "search returned no results. Never invent products or claim "
                "to have searched external stores."
            ),
        ) or "I couldn't find a matching product in the current catalogue. Would you like to adjust the budget or category?"
        st.session_state.messages.append({"role": "assistant", "content": response})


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
        <p>Ask questions naturally. No fixed prompts required.</p>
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

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

            products = message.get("products", [])

            if not products and message.get("product_ids"):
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
                columns = st.columns(min(len(products), 3))

                for index, product in enumerate(products):
                    with columns[index % len(columns)]:
                        render_product_card(product)

            comparison_products = message.get(
                "comparison_products",
                [],
            )

            if (
                not comparison_products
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
                render_comparison(comparison_products)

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
    html('<div class="section-heading">About ShopMate AI</div>')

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
        "requirements, and explains results. The Python recommendation "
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
