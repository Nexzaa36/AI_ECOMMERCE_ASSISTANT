
import base64
import re
import html as html_lib
import streamlit as st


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


# ==========================================
# CHAT / REQUIREMENT HELPERS
# ==========================================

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


def extract_category(prompt):
    query = prompt.lower()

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

    return None


def extract_brand(prompt):
    brands = [
        "Lenovo", "HP", "Dell", "Samsung",
        "Apple", "OnePlus", "Sony", "JBL", "boAt"
    ]

    query = prompt.lower()

    for brand in brands:
        if brand.lower() in query:
            return brand

    return None


def is_greeting(prompt):
    query = prompt.lower().strip()
    query = re.sub(r"[!.?,]+$", "", query)

    return query in {
        "hi", "hello", "hey", "good morning",
        "good afternoon", "good evening",
        "how are you"
    }


def is_comparison_request(prompt):
    query = prompt.lower()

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

    return products[:3]


# ==========================================
# PRODUCT CARD
# ==========================================

def render_product_card(product):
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
    </div>
    """)


def render_comparison(products):
    if len(products) < 2:
        st.info(
            "Please ask me to compare at least two products. "
            "For example: Compare Lenovo and HP laptops."
        )
        return

    st.markdown("#### ⚖️ Product comparison")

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

    for label, key in fields:
        row = {"Specification": label}

        for product in products:
            value = product.get(key, "Not available")

            if key == "price":
                value = f"₹{value:,}"
            elif key == "rating":
                value = f"⭐ {value}/5"

            row[product["name"]] = value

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

        html('<div class="side-title">Project Status</div>')
        html('<div class="status-warn">🟡 MongoDB: not connected</div>')
        html('<div class="status-warn">🟡 AI: integration pending</div>')

        st.write("")
        st.caption("Demo catalogue currently contains laptops.")

        if st.button("Clear conversation", use_container_width=True):
            for key in [
                "messages", "last_recommendations",
                "last_category", "last_budget", "last_brand"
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

    if is_comparison_request(prompt):
        products = find_comparison_products(prompt)

        if len(products) >= 2:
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
        or st.session_state.get("last_category")
    )

    shopping_words = [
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
                "Hello! 👋 Welcome to ShopMate AI.\n\n"
                "I'm here to help you find the right product. "
                "What are you shopping for today?"
            ),
        }]

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

            if message.get("product_ids"):
                products = [
                    p for p in SAMPLE_PRODUCTS
                    if p["id"] in message["product_ids"]
                ]

                columns = st.columns(
                    min(len(products), 3)
                )

                for index, product in enumerate(products):
                    with columns[index % len(columns)]:
                        render_product_card(product)

            if message.get("comparison_ids"):
                products = [
                    p for p in SAMPLE_PRODUCTS
                    if p["id"] in message["comparison_ids"]
                ]
                render_comparison(products)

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
      ShopMate AI • Built with Python and Streamlit
    </div>
    """)
