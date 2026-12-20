
import base64
<<<<<<< HEAD
import re
import html as html_lib
import streamlit as st

=======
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
        print(f"Groq LLM error: {error}")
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
    """
    Asks Groq to explain recommendations using only
    the products returned by the Python recommendation engine.
    """

    product_data = _prepare_products_for_llm(products)

    system_instruction = """
You are ShopMate AI, an intelligent e-commerce shopping assistant.

Your task is to explain product recommendations to the user.

STRICT RULES:

1. Use only the product information supplied in the user message.
2. Never invent product names, prices, specifications, ratings,
   availability, features, or review counts.
3. Do not modify or replace the products selected by the
   application's recommendation engine.
4. If a specification is unavailable, do not guess it.
5. Clearly distinguish catalogue prices from verified current prices.
6. Do not describe catalogue prices as live or verified prices.
7. Explain why the returned products may suit the user's requirements.
8. Keep the response concise, natural, and useful.
9. You may compare the supplied products using their actual data.
10. Do not recommend products that are not in the supplied data.

The Python recommendation engine is responsible for product
filtering and ranking. You are responsible only for explaining
the returned results.
"""

    explanation_prompt = f"""
The user asked:

{prompt}

The Python recommendation engine returned these products:

{json.dumps(product_data, indent=2, ensure_ascii=False, default=str)}

Explain these recommendations to the user.

Mention relevant differences between the products when useful.
Do not repeat every specification because the product cards
will display the detailed information separately.
"""

    return generate_llm_response(
        explanation_prompt,
        system_instruction=system_instruction,
    )


def generate_comparison_explanation(prompt, products):
    """
    Generates a comparison summary using actual catalogue data.
    """

    product_data = _prepare_products_for_llm(products)

    system_instruction = """
You are ShopMate AI, an e-commerce product comparison assistant.

Compare only the products supplied in the user's message.

Rules:
- Never invent specifications, prices, ratings, or features.
- Never assume a missing specification.
- Clearly identify unavailable information.
- Do not claim that catalogue prices are live verified prices.
- Explain meaningful differences using the supplied information.
- Do not declare a universal winner.
- If one product is better for a particular use case, explain why
  using only the available product data.
- Keep the comparison concise and easy to understand.
"""

    comparison_prompt = f"""
The user requested:

{prompt}

Compare these actual catalogue products:

{json.dumps(product_data, indent=2, ensure_ascii=False, default=str)}

Explain the most important differences and which product may
be more suitable for different needs.
"""

    return generate_llm_response(
        comparison_prompt,
        system_instruction=system_instruction,
    )

>>>>>>> backup/local-initial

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
<<<<<<< HEAD
    return "data:image/svg+xml;base64," + base64.b64encode(
        svg.encode()
    ).decode()


# ==========================================
# DEMO PRODUCT CATALOGUE
# Add smartphones and headphones in Phase 3.
# ==========================================

SAMPLE_PRODUCTS = [
    {
        "id": 1,
        "name": "Lenovo IdeaPad Slim 5",
        "brand": "Lenovo",
        "category": "Laptop",
        "price": 57990,
        "rating": 4.5,
        "reviews": "12k",
        "tag": "Best Value",
        "description": "Balanced performance for programming and everyday work.",
        "specs": "16GB RAM • 512GB SSD • Ryzen 7",
        "ram": "16 GB",
        "storage": "512 GB SSD",
        "cpu": "Ryzen 7",
        "battery": "Up to 10 hrs",
        "features": ["16 GB RAM, 512 GB SSD", "AMD Ryzen 7", "Good battery life"],
        "image": laptop_image("Lenovo", "#E8203A", "#4B1D8F"),
    },
    {
        "id": 2,
        "name": "HP Pavilion 15",
        "brand": "HP",
        "category": "Laptop",
        "price": 54990,
        "rating": 4.3,
        "reviews": "8k",
        "tag": "",
        "description": "A versatile laptop for productivity and students.",
        "specs": "16GB RAM • 512GB SSD • Intel Core i5",
        "ram": "16 GB",
        "storage": "512 GB SSD",
        "cpu": "Intel i5",
        "battery": "Up to 9 hrs",
        "features": ["16 GB RAM, 512 GB SSD", "Intel i5", "Slim and lightweight"],
        "image": laptop_image("HP", "#1E90FF", "#0B3D91"),
    },
    {
        "id": 3,
        "name": "Dell Inspiron 15",
        "brand": "Dell",
        "category": "Laptop",
        "price": 59990,
        "rating": 4.4,
        "reviews": "7k",
        "tag": "",
        "description": "Reliable everyday laptop for work and study.",
        "specs": "16GB RAM • 512GB SSD • Intel Core i5",
        "ram": "16 GB",
        "storage": "512 GB SSD",
        "cpu": "Intel i5",
        "battery": "Up to 8 hrs",
        "features": ["16 GB RAM, 512 GB SSD", "Intel i5", "Reliable performance"],
        "image": laptop_image("DELL", "#0A84D6", "#06306B"),
    },
]
=======

    return "data:image/svg+xml;base64," + base64.b64encode(
        svg.encode("utf-8")
    ).decode("utf-8")
>>>>>>> backup/local-initial


# ==========================================
# CHAT / REQUIREMENT HELPERS
# ==========================================

<<<<<<< HEAD
def extract_budget(prompt):
    query = prompt.lower().replace(",", "").replace("₹", "")

    match = re.search(
        r"(?:under|below|less than|within|budget of|upto|up to)"
        r"\s*(\d+(?:\.\d+)?)\s*(k|thousand|lakh|lakhs)?",
        query,
    )

    if not match:
        return None

    amount = float(match.group(1))
    unit = match.group(2)

    if unit in ("k", "thousand"):
        amount *= 1000
    elif unit in ("lakh", "lakhs"):
        amount *= 100000

    return int(amount)
=======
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
>>>>>>> backup/local-initial


def extract_category(prompt):
    query = prompt.lower()

<<<<<<< HEAD
    if any(word in query for word in [
        "laptop", "notebook", "computer"
    ]):
        return "Laptop"

    if any(word in query for word in [
        "smartphone", "smart phone", "mobile", "phone"
    ]):
        return "Smartphone"

    if any(word in query for word in [
        "headphone", "headphones", "earbuds", "earphones"
    ]):
        return "Headphones"

=======
    if re.search(r"\b(earbuds?|earphones?)\b", query):
        return "Earbuds"

    if re.search(r"\b(headphones?|headsets?)\b", query):
        return "Headphones"

    if re.search(r"\b(laptops?|notebooks?|computers?)\b", query):
        return "Laptop"

    if re.search(r"\b(smart\s*phones?|mobiles?|phones?)\b", query):
        return "Smartphone"

>>>>>>> backup/local-initial
    return None


def extract_brand(prompt):
    brands = [
<<<<<<< HEAD
        "Lenovo", "HP", "Dell", "Samsung",
        "Apple", "OnePlus", "Sony", "JBL", "boAt"
=======
        "Lenovo",
        "HP",
        "Dell",
        "Samsung",
        "Apple",
        "OnePlus",
        "Sony",
        "JBL",
        "boAt",
>>>>>>> backup/local-initial
    ]

    query = prompt.lower()

    for brand in brands:
<<<<<<< HEAD
        if brand.lower() in query:
=======
        if re.search(
            rf"(?<!\w){re.escape(brand.lower())}(?!\w)",
            query,
        ):
>>>>>>> backup/local-initial
            return brand

    return None


def is_greeting(prompt):
    query = prompt.lower().strip()
    query = re.sub(r"[!.?,]+$", "", query)

    return query in {
<<<<<<< HEAD
        "hi", "hello", "hey", "good morning",
        "good afternoon", "good evening",
        "how are you"
=======
        "hi",
        "hello",
        "hey",
        "good morning",
        "good afternoon",
        "good evening",
        "how are you",
>>>>>>> backup/local-initial
    }


def is_comparison_request(prompt):
    query = prompt.lower()

<<<<<<< HEAD
    return any(word in query for word in [
        "compare", "comparison", "difference between",
        "which is better", "side by side"
    ])


def get_recommendations(prompt):
    previous_category = st.session_state.get("last_category")
    previous_budget = st.session_state.get("last_budget")
    previous_brand = st.session_state.get("last_brand")

    category = extract_category(prompt) or previous_category
    budget = extract_budget(prompt)
    brand = extract_brand(prompt) or previous_brand

    # A new category starts a new search context.
    if extract_category(prompt):
        previous_budget = None
        previous_brand = None

    if budget is None:
        budget = previous_budget or 150000

    if brand is None:
        brand = previous_brand

    st.session_state.last_category = category
    st.session_state.last_budget = budget
    st.session_state.last_brand = brand

    products = SAMPLE_PRODUCTS.copy()

    if category:
        products = [
            p for p in products
            if p["category"] == category
        ]

    if brand:
        products = [
            p for p in products
            if p["brand"].lower() == brand.lower()
        ]

    products = [
        p for p in products
        if p["price"] <= budget
    ]

    products.sort(key=lambda p: p["price"])

    return products, category, budget, brand


def find_comparison_products(prompt):
    query = prompt.lower()

    # First use the products from the previous recommendation.
    previous_ids = st.session_state.get(
        "last_recommendations", []
    )

    products = [
        p for p in SAMPLE_PRODUCTS
        if p["id"] in previous_ids
    ]

    # If product names are explicitly mentioned, use those.
    named = [
        p for p in SAMPLE_PRODUCTS
        if p["name"].lower() in query
        or p["brand"].lower() in query
    ]

    if len(named) >= 2:
        return named[:3]
=======
    return any(
        word in query
        for word in [
            "compare",
            "comparison",
            "difference between",
            "which is better",
            "side by side",
        ]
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


# ==========================================
# RECOMMENDATION SEARCH
# ==========================================

def get_recommendations(prompt):
    previous_category = st.session_state.get("last_category")
    previous_budget = st.session_state.get("last_budget")
    previous_min_budget = st.session_state.get("last_min_budget")
    previous_brand = st.session_state.get("last_brand")

    detected_category = extract_category(prompt)
    detected_budget = extract_budget(prompt)

    detected_min_budget, detected_max_budget = extract_budget_range(
        prompt
    )

    detected_brand = extract_brand(prompt)

    # A new category starts a fresh filter context.
    if detected_category:
        previous_budget = None
        previous_min_budget = None
        previous_brand = None

    category = detected_category or previous_category

    budget = (
        detected_budget
        if detected_budget is not None
        else previous_budget
    )

    minimum_budget = (
        detected_min_budget
        if detected_min_budget is not None
        else previous_min_budget
    )

    brand = detected_brand or previous_brand

    # Store conversation context.
    st.session_state.last_category = category
    st.session_state.last_budget = budget
    st.session_state.last_min_budget = minimum_budget
    st.session_state.last_brand = brand

    service = load_product_service()

    # Retrieve a larger candidate set when a minimum budget exists.
    requested_count = 300 if minimum_budget is not None else 10

    results = service.get_recommendations(
        query=prompt,
        category=category,
        brand=brand,
        budget_inr=budget,
        top_k=requested_count,
    )

    # Apply the minimum budget after ProductService applies
    # the maximum budget.
    if minimum_budget is not None and not results.empty:
        results = results.copy()

        results["_filter_price"] = results.apply(
            lambda row: _get_product_price_for_filter(
                row.to_dict()
            ),
            axis=1,
        )

        results = results[
            results["_filter_price"].notna()
            & (results["_filter_price"] >= minimum_budget)
        ]

        results = results.drop(
            columns=["_filter_price"],
            errors="ignore",
        )

        results = results.head(10)

    products = results.to_dict(orient="records")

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

def find_comparison_products(prompt):
    query = prompt.lower()
    service = load_product_service()

    previous_ids = st.session_state.get(
        "last_recommendations",
        [],
    )

    products = []

    for product_id in previous_ids:
        product = service.get_product_by_id(product_id)

        if product:
            products.append(product)

    catalogue = service.get_products(limit=7908)

    named_products = []

    for product in catalogue.to_dict(orient="records"):
        name = str(product.get("name", "")).lower()

        if name and name in query:
            named_products.append(product)

    if len(named_products) >= 2:
        return named_products[:3]

    available_brands = (
        catalogue["brand"]
        .dropna()
        .astype(str)
        .unique()
    )

    matched_brands = [
        brand
        for brand in sorted(
            available_brands,
            key=len,
            reverse=True,
        )
        if brand.lower() in query
    ]

    if len(matched_brands) >= 2:
        brand_products = []

        for brand in matched_brands:
            matches = service.get_products(
                brand=brand,
                category=st.session_state.get("last_category"),
                limit=1,
            )

            if not matches.empty:
                brand_products.append(
                    matches.iloc[0].to_dict()
                )

        if len(brand_products) >= 2:
            return brand_products[:3]
>>>>>>> backup/local-initial

    return products[:3]


# ==========================================
<<<<<<< HEAD
=======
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
>>>>>>> backup/local-initial
# PRODUCT CARD
# ==========================================

def render_product_card(product):
<<<<<<< HEAD
    features = "".join(
        f"<li>{html_lib.escape(item)}</li>"
        for item in product["features"]
    )

    name = html_lib.escape(product["name"])
    image = product["image"]

    html(f"""
    <div class="pcard chat-product-card">
      <img src="{image}" alt="{name}">
      <h4>{name}</h4>
      <div class="price">₹{product['price']:,}</div>
      <div class="rate">
        <b>★</b> {product['rating']} ({product['reviews']} reviews)
      </div>
      <ul>{features}</ul>
      <p class="product-description">
        {html_lib.escape(product['description'])}
      </p>
=======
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
>>>>>>> backup/local-initial
    </div>
    """)


<<<<<<< HEAD
=======
# ==========================================
# PRODUCT COMPARISON
# ==========================================

>>>>>>> backup/local-initial
def render_comparison(products):
    if len(products) < 2:
        st.info(
            "Please ask me to compare at least two products. "
            "For example: Compare Lenovo and HP laptops."
        )
        return

    st.markdown("#### ⚖️ Product comparison")

<<<<<<< HEAD
    rows = []

    fields = [
        ("Brand", "brand"),
        ("Price", "price"),
        ("RAM", "ram"),
        ("Storage", "storage"),
        ("Processor", "cpu"),
        ("Battery", "battery"),
        ("Rating", "rating"),
    ]

=======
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
        ("Availability", "availability"),
    ]

    rows = []

>>>>>>> backup/local-initial
    for label, key in fields:
        row = {"Specification": label}

        for product in products:
<<<<<<< HEAD
            value = product.get(key, "Not available")

            if key == "price":
                value = f"₹{value:,}"
            elif key == "rating":
                value = f"⭐ {value}/5"

            row[product["name"]] = value
=======
            product_name = _clean_product_value(
                product.get("name")
            ) or "Unnamed product"

            if key == "price":
                value, price_label = _format_product_price(
                    product
                )

                value = f"{value} ({price_label})"

            else:
                value = _clean_product_value(
                    product.get(key)
                ) or "Not available"

            row[product_name] = value
>>>>>>> backup/local-initial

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

<<<<<<< HEAD
        html('<div class="side-title">Project Status</div>')
        html('<div class="status-warn">🟡 MongoDB: not connected</div>')
        html('<div class="status-warn">🟡 AI: integration pending</div>')

        st.write("")
        st.caption("Demo catalogue currently contains laptops.")

        if st.button("Clear conversation", use_container_width=True):
            for key in [
                "messages", "last_recommendations",
                "last_category", "last_budget", "last_brand"
=======
        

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
>>>>>>> backup/local-initial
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

    st.session_state.messages.append({
        "role": "user",
        "content": prompt,
    })

<<<<<<< HEAD
    if is_greeting(prompt):
        st.session_state.messages.append({
            "role": "assistant",
            "content": (
                "Hello! 👋 Welcome to ShopMate AI.\n\n"
                "I can help you explore laptops, smartphones, "
                "headphones and earbuds. Tell me what you're "
                "looking for, your budget and what matters most to you!"
            ),
        })
        return

=======
    # --------------------------------------
    # GREETING HANDLING WITH GROQ
    # --------------------------------------

    if is_greeting(prompt):
        response = generate_llm_response(
            prompt=(
                f"The user greeted you with: {prompt}\n\n"
                "Respond naturally as ShopMate AI. Briefly introduce "
                "yourself and explain that you can help with laptops, "
                "smartphones, headphones, and earbuds."
            )
        )

        if not response:
            response = (
                "Hello! Welcome to ShopMate AI.\n\n"
                "I can help you explore laptops, smartphones, "
                "headphones and earbuds. Tell me what you're "
                "looking for, your budget and what matters most to you!"
            )

        st.session_state.messages.append({
            "role": "assistant",
            "content": response,
        })

        return

    # --------------------------------------
    # CURRENCY VALIDATION
    # --------------------------------------

    currency = extract_currency(prompt)

    if currency != "INR":
        st.session_state.messages.append({
            "role": "assistant",
            "content": (
                f"I detected your budget in {currency}, but ShopMate AI "
                "currently supports INR budgets only. Please enter your "
                "budget in Indian Rupees (₹), for example: "
                "'Suggest a laptop under ₹50,000'."
            ),
        })

        return

    # --------------------------------------
    # PRODUCT COMPARISON
    # --------------------------------------

>>>>>>> backup/local-initial
    if is_comparison_request(prompt):
        products = find_comparison_products(prompt)

        if len(products) >= 2:
<<<<<<< HEAD
            st.session_state.messages.append({
                "role": "assistant",
                "content": "Here is the side-by-side comparison you requested:",
                "comparison_ids": [p["id"] for p in products],
            })
        else:
            st.session_state.messages.append({
                "role": "assistant",
                "content": (
                    "Sure! Which products would you like me to compare? "
                    "You can mention two or more product names, or first "
                    "ask me to find some products."
                ),
            })
        return

    category = extract_category(prompt)
    budget = extract_budget(prompt)
    brand = extract_brand(prompt)

    shopping_context = (
        category or budget or brand
=======
            explanation = generate_comparison_explanation(
                prompt,
                products,
            )

            if not explanation:
                explanation = (
                    "Here is the side-by-side comparison "
                    "you requested:"
                )

            st.session_state.messages.append({
                "role": "assistant",
                "content": explanation,
                "comparison_products": products,
            })

        else:
            response = generate_llm_response(
                prompt=(
                    f"The user wants a product comparison: {prompt}\n\n"
                    "No two matching products could be identified. "
                    "Ask the user to mention two product names or "
                    "first request product recommendations."
                )
            )

            if not response:
                response = (
                    "Sure! Which products would you like me to compare? "
                    "You can mention two or more product names, or first "
                    "ask me to find some products."
                )

            st.session_state.messages.append({
                "role": "assistant",
                "content": response,
            })

        return

    # --------------------------------------
    # SHOPPING INTENT DETECTION
    # --------------------------------------

    category = extract_category(prompt)
    budget = extract_budget(prompt)
    minimum_budget, maximum_budget = extract_budget_range(prompt)
    brand = extract_brand(prompt)

    shopping_context = (
        category
        or budget is not None
        or brand
>>>>>>> backup/local-initial
        or st.session_state.get("last_category")
    )

    shopping_words = [
<<<<<<< HEAD
        "find", "show", "recommend", "suggest",
        "need", "want", "buy", "best",
        "looking for", "search", "product"
    ]

    has_shopping_intent = any(
        word in prompt.lower() for word in shopping_words
    )

    if not shopping_context and not has_shopping_intent:
        st.session_state.messages.append({
            "role": "assistant",
            "content": (
                "I'm your shopping assistant! 😊\n\n"
                "Tell me what you're shopping for and I'll help "
                "you explore suitable products. You can ask questions "
                "naturally, just like talking to an AI assistant."
            ),
        })
        return

    products, category, budget, brand = get_recommendations(prompt)

    ids = [p["id"] for p in products]
    st.session_state.last_recommendations = ids

    if products:
        category_label = category or "All categories"

        response = (
            f"I found **{len(products)} matching product(s)** "
            f"from our current demo catalogue.\n\n"
            f"**Category:** {category_label}\n\n"
            f"**Maximum budget:** ₹{budget:,}\n\n"
            "Here are the available matches:"
        )

        st.session_state.messages.append({
            "role": "assistant",
            "content": response,
            "product_ids": ids,
        })

    else:
        # Show closest alternatives, but clearly identify budget mismatches.
        alternatives = [
            p for p in SAMPLE_PRODUCTS
            if (not category or p["category"] == category)
            and (not brand or p["brand"].lower() == brand.lower())
        ]

        alternatives.sort(
            key=lambda p: abs(p["price"] - budget)
        )

        alternative_ids = [
            p["id"] for p in alternatives[:2]
        ]

        if alternatives:
            response = (
                f"I couldn't find an exact match within ₹{budget:,} "
                "in our current demo catalogue.\n\n"
                "Here are the closest available alternatives. "
                "Some may exceed your budget."
            )
        else:
            response = (
                "I couldn't find matching products in our current "
                "demo catalogue.\n\n"
                "Our catalogue currently has limited sample data. "
                "We'll expand it with laptops, smartphones and "
                "headphones before the final recommendation engine."
            )

        st.session_state.messages.append({
            "role": "assistant",
            "content": response,
            "product_ids": alternative_ids,
=======
        "find",
        "show",
        "recommend",
        "suggest",
        "need",
        "want",
        "buy",
        "best",
        "looking for",
        "search",
        "product",
    ]

    has_shopping_intent = any(
        word in prompt.lower()
        for word in shopping_words
    )

    # --------------------------------------
    # GENERAL CONVERSATION WITH GROQ
    # --------------------------------------

    if not shopping_context and not has_shopping_intent:
        response = generate_llm_response(
            prompt=(
                f"The user said: {prompt}\n\n"
                "Respond naturally and helpfully as ShopMate AI. "
                "You can answer general conversational questions, "
                "but guide the conversation toward finding suitable "
                "electronics when appropriate. Do not claim to have "
                "searched the product catalogue."
            )
        )

        if not response:
            response = (
                "I'm your shopping assistant!\n\n"
                "Tell me what you're shopping for and I'll help "
                "you explore suitable products. You can ask questions "
                "naturally, just like talking to an AI assistant."
            )

        st.session_state.messages.append({
            "role": "assistant",
            "content": response,
        })

        return

    # --------------------------------------
    # PYTHON RECOMMENDATION ENGINE
    # --------------------------------------

    (
        products,
        category,
        budget,
        brand,
        minimum_budget,
    ) = get_recommendations(prompt)

    product_ids = [
        product["product_id"]
        for product in products
        if product.get("product_id")
    ]

    st.session_state.last_recommendations = product_ids

    # --------------------------------------
    # PRODUCTS FOUND
    # --------------------------------------

    if products:
        # Groq explains the real results.
        explanation = generate_product_explanation(
            prompt,
            products,
        )

        # Deterministic fallback if Groq is unavailable.
        if not explanation:
            explanation = (
                f"I found **{len(products)} matching product(s)** "
                "in our electronics catalogue."
            )

        response = (
            f"I found **{len(products)} matching product(s)** "
            "in our electronics catalogue.\n\n"
            f"**Category:** {category or 'All categories'}\n\n"
        )

        if minimum_budget is not None and budget is not None:
            response += (
                f"**Budget range:** INR {minimum_budget:,.0f} "
                f"– INR {budget:,.0f}\n\n"
            )

        elif budget is not None:
            response += (
                f"**Maximum / target budget:** INR {budget:,.0f}\n\n"
            )

        if brand:
            response += f"**Brand:** {brand}\n\n"

        response += explanation
        response += "\n\nHere are the recommended products:"

        st.session_state.messages.append({
            "role": "assistant",
            "content": response,
            "products": products,
        })

    # --------------------------------------
    # NO PRODUCTS FOUND
    # --------------------------------------

    else:
        response = (
            "I couldn't find products matching your current "
            "requirements in the catalogue.\n\n"
        )

        if minimum_budget is not None and budget is not None:
            response += (
                f"No matching products were found in the budget range "
                f"INR {minimum_budget:,.0f} – INR {budget:,.0f}.\n\n"
            )

        elif budget is not None:
            response += (
                f"No matching products with an eligible INR price "
                f"were found within your budget of INR {budget:,.0f}.\n\n"
            )

        response += (
            "You can try adjusting your budget, changing the brand, "
            "or exploring another category."
        )

        st.session_state.messages.append({
            "role": "assistant",
            "content": response,
>>>>>>> backup/local-initial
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
        <p>Ask questions naturally. No fixed prompts required.</p>
      </div>
    </div>
    """)

    if "messages" not in st.session_state:
        st.session_state.messages = [{
            "role": "assistant",
            "content": (
<<<<<<< HEAD
                "Hello! 👋 Welcome to ShopMate AI.\n\n"
=======
                "Hello! Welcome to ShopMate AI.\n\n"
>>>>>>> backup/local-initial
                "I'm here to help you find the right product. "
                "What are you shopping for today?"
            ),
        }]

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

<<<<<<< HEAD
            if message.get("product_ids"):
                products = [
                    p for p in SAMPLE_PRODUCTS
                    if p["id"] in message["product_ids"]
                ]

                columns = st.columns(
                    min(len(products), 3)
                )
=======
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
>>>>>>> backup/local-initial

                for index, product in enumerate(products):
                    with columns[index % len(columns)]:
                        render_product_card(product)

<<<<<<< HEAD
            if message.get("comparison_ids"):
                products = [
                    p for p in SAMPLE_PRODUCTS
                    if p["id"] in message["comparison_ids"]
                ]
                render_comparison(products)
=======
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
>>>>>>> backup/local-initial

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
<<<<<<< HEAD
    st.markdown(
        "- Laptops\n"
        "- Smartphones\n"
        "- Headphones and earbuds"
    )

    st.markdown("### Technology stack")
    st.markdown(
        "- Python and Streamlit\n"
        "- Hugging Face LLM\n"
        "- MongoDB Atlas\n"
        "- Scikit-learn\n"
        "- Pandas"
    )

    st.info(
        "The current version uses temporary sample data. "
        "Database and LLM integration are planned next."
=======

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
        "Groq handles conversational responses and product explanations. "
        "The Python recommendation engine handles catalogue filtering "
        "and product ranking. The current version uses a local product "
        "catalogue; MongoDB integration is not connected yet."
>>>>>>> backup/local-initial
    )


# ==========================================
# MAIN APPLICATION
# ==========================================

def render_app():
    page = render_sidebar()

    if page == "💬 Chat Assistant":
        render_chat()
<<<<<<< HEAD
=======

>>>>>>> backup/local-initial
    else:
        render_about()

    html("""
    <div class="footer-text">
<<<<<<< HEAD
      ShopMate AI • Built with Python and Streamlit
=======
      ShopMate AI • Built with Python, Streamlit and Groq
>>>>>>> backup/local-initial
    </div>
    """)
