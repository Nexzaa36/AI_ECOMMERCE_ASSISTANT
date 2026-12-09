# import re
# import streamlit as st

# # =========================================================
# # SHOPMATE AI — CHAT-FIRST MULTI-CATEGORY ASSISTANT
# # Temporary sample data until MongoDB integration.
# # All sample prices/specifications are illustrative.
# # =========================================================

# SAMPLE_PRODUCTS = [
#     # ---------------- LAPTOPS ----------------
#     {
#         "id": 1,
#         "name": "Lenovo IdeaPad Slim 5",
#         "brand": "Lenovo",
#         "category": "Laptop",
#         "price": 54990,
#         "rating": 4.4,
#         "reviews": "12k",
#         "specs": "16 GB RAM • 512 GB SSD • Ryzen 7",
#         "description": "Balanced performance for programming and multitasking.",
#         "features": "programming coding battery performance student",
#         "image": "https://placehold.co/600x400/e9e4ff/25234b?text=Lenovo+Laptop",
#         "ram": "16 GB",
#         "storage": "512 GB SSD",
#         "processor": "AMD Ryzen 7",
#         "battery": "Up to 10 hours",
#     },
#     {
#         "id": 2,
#         "name": "HP Pavilion 15",
#         "brand": "HP",
#         "category": "Laptop",
#         "price": 58990,
#         "rating": 4.3,
#         "reviews": "8k",
#         "specs": "16 GB RAM • 512 GB SSD • Intel Core i5",
#         "description": "Versatile laptop for productivity and students.",
#         "features": "programming coding battery productivity student",
#         "image": "https://placehold.co/600x400/e9e4ff/25234b?text=HP+Laptop",
#         "ram": "16 GB",
#         "storage": "512 GB SSD",
#         "processor": "Intel Core i5",
#         "battery": "Up to 9 hours",
#     },
#     {
#         "id": 3,
#         "name": "Dell Inspiron 15",
#         "brand": "Dell",
#         "category": "Laptop",
#         "price": 59990,
#         "rating": 4.2,
#         "reviews": "7k",
#         "specs": "16 GB RAM • 512 GB SSD • Intel Core i5",
#         "description": "Reliable everyday laptop for work and learning.",
#         "features": "programming coding performance student productivity",
#         "image": "https://placehold.co/600x400/e9e4ff/25234b?text=Dell+Laptop",
#         "ram": "16 GB",
#         "storage": "512 GB SSD",
#         "processor": "Intel Core i5",
#         "battery": "Up to 8 hours",
#     },

#     # ---------------- SMARTPHONES ----------------
#     {
#         "id": 4,
#         "name": "Samsung Galaxy Budget 5G",
#         "brand": "Samsung",
#         "category": "Smartphone",
#         "price": 9990,
#         "rating": 4.2,
#         "reviews": "5k",
#         "specs": "6 GB RAM • 128 GB • 50 MP Camera",
#         "description": "Budget smartphone for everyday use.",
#         "features": "camera battery photography 5g gaming display",
#         "image": "https://placehold.co/600x400/e9e4ff/25234b?text=Samsung+Phone",
#         "ram": "6 GB",
#         "storage": "128 GB",
#         "processor": "Octa-core",
#         "battery": "5000 mAh",
#     },
#     {
#         "id": 5,
#         "name": "OnePlus Nord Series",
#         "brand": "OnePlus",
#         "category": "Smartphone",
#         "price": 22990,
#         "rating": 4.5,
#         "reviews": "9k",
#         "specs": "8 GB RAM • 128 GB • 50 MP Camera",
#         "description": "Performance-focused smartphone for daily use.",
#         "features": "camera battery gaming performance photography display",
#         "image": "https://placehold.co/600x400/e9e4ff/25234b?text=OnePlus+Phone",
#         "ram": "8 GB",
#         "storage": "128 GB",
#         "processor": "Snapdragon",
#         "battery": "5000 mAh",
#     },
#     {
#         "id": 6,
#         "name": "Apple iPhone Demo",
#         "brand": "Apple",
#         "category": "Smartphone",
#         "price": 49990,
#         "rating": 4.6,
#         "reviews": "15k",
#         "specs": "128 GB Storage • Advanced Camera",
#         "description": "Premium smartphone experience and camera quality.",
#         "features": "camera photography video performance display",
#         "image": "https://placehold.co/600x400/e9e4ff/25234b?text=Apple+iPhone",
#         "ram": "Not specified",
#         "storage": "128 GB",
#         "processor": "Apple chipset",
#         "battery": "All-day usage",
#     },

#     # ---------------- HEADPHONES ----------------
#     {
#         "id": 7,
#         "name": "Sony Wireless Headphones",
#         "brand": "Sony",
#         "category": "Headphones",
#         "price": 4990,
#         "rating": 4.5,
#         "reviews": "6k",
#         "specs": "Wireless • Over-ear • Bluetooth",
#         "description": "Comfortable wireless headphones for music.",
#         "features": "music bass sound quality comfort wireless battery",
#         "image": "https://placehold.co/600x400/e9e4ff/25234b?text=Sony+Headphones",
#         "ram": "N/A",
#         "storage": "N/A",
#         "processor": "N/A",
#         "battery": "Up to 50 hours",
#     },
#     {
#         "id": 8,
#         "name": "JBL Wireless Headphones",
#         "brand": "JBL",
#         "category": "Headphones",
#         "price": 2990,
#         "rating": 4.3,
#         "reviews": "4k",
#         "specs": "Wireless • Deep Bass • Bluetooth",
#         "description": "Wireless headphones with a bass-focused sound profile.",
#         "features": "music bass sound quality comfort wireless battery",
#         "image": "https://placehold.co/600x400/e9e4ff/25234b?text=JBL+Headphones",
#         "ram": "N/A",
#         "storage": "N/A",
#         "processor": "N/A",
#         "battery": "Up to 40 hours",
#     },
#     {
#         "id": 9,
#         "name": "boAt Wireless Headphones",
#         "brand": "boAt",
#         "category": "Headphones",
#         "price": 1490,
#         "rating": 4.1,
#         "reviews": "3k",
#         "specs": "Wireless • Extra Bass • Bluetooth",
#         "description": "Affordable wireless headphones for everyday listening.",
#         "features": "music bass sound quality comfort wireless battery",
#         "image": "https://placehold.co/600x400/e9e4ff/25234b?text=boAt+Headphones",
#         "ram": "N/A",
#         "storage": "N/A",
#         "processor": "N/A",
#         "battery": "Up to 30 hours",
#     },
# ]


# # =========================================================
# # SESSION STATE
# # =========================================================

# def init_state():
#     st.session_state.setdefault("messages", [])
#     st.session_state.setdefault("last_recommendations", [])
#     st.session_state.setdefault("selected_category", "All Categories")


# # =========================================================
# # SIDEBAR
# # =========================================================

# def render_sidebar():

#     with st.sidebar:

#         st.markdown(
#             """
#             <div class="brand-block">
#                 <div class="brand-icon">🛍️</div>
#                 <div class="brand-title">AI E-Commerce</div>
#                 <div class="brand-subtitle">
#                     Product Recommendation Assistant
#                 </div>
#                 <div class="brand-tagline">
#                     Smarter Shopping. Powered by AI.
#                 </div>
#             </div>
#             """,
#             unsafe_allow_html=True,
#         )

#         page = st.radio(
#             "Navigation",
#             ["Chat Assistant", "About"],
#             label_visibility="collapsed",
#         )

#         st.markdown('<div class="sidebar-separator"></div>',
#                     unsafe_allow_html=True)

#         st.markdown("### Filters")

#         category = st.selectbox(
#             "Category",
#             [
#                 "All Categories",
#                 "Laptop",
#                 "Smartphone",
#                 "Headphones",
#             ],
#         )

#         max_price = st.slider(
#             "Maximum Budget (₹)",
#             min_value=1000,
#             max_value=150000,
#             value=60000,
#             step=1000,
#         )

#         brand = st.selectbox(
#             "Brand",
#             [
#                 "All Brands",
#                 "Lenovo",
#                 "HP",
#                 "Dell",
#                 "Samsung",
#                 "Apple",
#                 "OnePlus",
#                 "Sony",
#                 "JBL",
#                 "boAt",
#             ],
#         )

#         st.markdown(
#             """
#             <div class="sidebar-status">
#                 <span class="status-dot"></span>
#                 Demo catalogue active
#             </div>
#             <div class="sidebar-note">
#                 MongoDB: Not connected yet<br>
#                 AI engine: Integration pending
#             </div>
#             """,
#             unsafe_allow_html=True,
#         )

#         if st.button("＋ New Conversation", use_container_width=True):
#             st.session_state.messages = []
#             st.session_state.last_recommendations = []
#             st.rerun()

#     return page, category, max_price, brand


# # =========================================================
# # QUERY UNDERSTANDING — TEMPORARY PYTHON LOGIC
# # Later this will be replaced/enhanced by Hugging Face.
# # =========================================================


# def extract_budget(prompt):
#     query = prompt.lower().replace(",", "").replace("₹", "")

#     match = re.search(
#         r"(?:under|below|less than|within|budget of|upto|up to)"
#         r"\s*(\d+(?:\.\d+)?)\s*(k|thousand|lakh|lakhs)?",
#         query,
#     )

#     if not match:
#         return None

#     amount = float(match.group(1))
#     unit = match.group(2)

#     if unit == "k" or unit == "thousand":
#         amount *= 1000
#     elif unit in ("lakh", "lakhs"):
#         amount *= 100000

#     return int(amount)


# def extract_category(prompt):

#     query = prompt.lower()

#     if any(word in query for word in [
#         "laptop", "notebook", "programming laptop"
#     ]):
#         return "Laptop"

#     if any(word in query for word in [
#         "phone", "smartphone", "mobile"
#     ]):
#         return "Smartphone"

#     if any(word in query for word in [
#         "headphone", "headphones", "earbuds",
#         "earphone", "earphones", "headset"
#     ]):
#         return "Headphones"

#     return None


# def extract_brand(prompt):

#     query = prompt.lower()

#     brands = [
#         "Lenovo", "HP", "Dell",
#         "Samsung", "Apple", "OnePlus",
#         "Sony", "JBL", "boAt",
#     ]

#     for brand in brands:
#         if brand.lower() in query:
#             return brand

#     return None


# def is_greeting(prompt):
#     greetings = [
#         "hi",
#         "hello",
#         "hey",
#         "good morning",
#         "good afternoon",
#         "good evening",
#         "how are you",
#     ]

#     query = prompt.lower().strip()
#     query = re.sub(r"[!.?,]+$", "", query)

#     return query in greetings


# def is_comparison_request(prompt):

#     query = prompt.lower()

#     keywords = [
#         "compare",
#         "comparison",
#         "versus",
#         " vs ",
#         "difference between",
#         "which is better",
#         "better between",
#     ]

#     return any(word in query for word in keywords)


# # =========================================================
# # RECOMMENDATION ENGINE — TEMPORARY
# # =========================================================

# def get_recommendations(
#     prompt,
#     sidebar_category,
#     sidebar_budget,
#     sidebar_brand,
# ):

#     query_category = extract_category(prompt)
#     query_budget = extract_budget(prompt)
#     query_brand = extract_brand(prompt)

#     # Explicit chat requirements take priority over sidebar filters.
#     category = query_category or sidebar_category
#     budget = query_budget if query_budget is not None else sidebar_budget
#     brand = query_brand or sidebar_brand

#     products = SAMPLE_PRODUCTS.copy()

#     if category != "All Categories":
#         products = [
#             p for p in products
#             if p["category"] == category
#         ]

#     if brand != "All Brands":
#         products = [
#             p for p in products
#             if p["brand"].lower() == brand.lower()
#         ]

#     products = [
#         p for p in products
#         if p["price"] <= budget
#     ]

#     # Lightweight keyword relevance scoring.
#     keywords = [
#         word for word in re.findall(r"[a-zA-Z]+", prompt.lower())
#         if len(word) > 2
#     ]

#     for product in products:
#         searchable = (
#             product["name"] + " " +
#             product["description"] + " " +
#             product["features"] + " " +
#             product["specs"]
#         ).lower()

#         product["_score"] = sum(
#             1 for word in keywords if word in searchable
#         )

#     products.sort(
#         key=lambda p: (p["_score"], p["rating"]),
#         reverse=True,
#     )

#     return products, category, budget


# # =========================================================
# # PRODUCT CARDS
# # =========================================================

# def render_product_cards(product_ids):

#     products = [
#         p for p in SAMPLE_PRODUCTS
#         if p["id"] in product_ids
#     ]

#     if not products:
#         return

#     columns = st.columns(min(len(products), 3))

#     for index, product in enumerate(products):

#         with columns[index % 3]:

#             st.markdown('<div class="product-card">',
#                         unsafe_allow_html=True)

#             st.image(
#                 product["image"],
#                 use_container_width=True,
#             )

#             st.markdown(
#                 f'<div class="product-name">{product["name"]}</div>',
#                 unsafe_allow_html=True,
#             )

#             st.markdown(
#                 f'<div class="product-price">₹{product["price"]:,}</div>',
#                 unsafe_allow_html=True,
#             )

#             st.markdown(
#                 f'<div class="product-rating">'
#                 f'⭐ {product["rating"]} '
#                 f'<span>({product["reviews"]} reviews)</span>'
#                 f'</div>',
#                 unsafe_allow_html=True,
#             )

#             st.markdown(
#                 f'<div class="product-specs">✓ {product["specs"]}</div>',
#                 unsafe_allow_html=True,
#             )

#             st.caption(product["description"])

#             st.markdown('</div>', unsafe_allow_html=True)


# # =========================================================
# # PRODUCT COMPARISON
# # Only shown when the user requests comparison.
# # =========================================================

# def find_products_to_compare(prompt):

#     query = prompt.lower()

#     matches = []

#     # Match explicitly mentioned product names or brands.
#     for product in SAMPLE_PRODUCTS:

#         if product["name"].lower() in query:
#             matches.append(product)
#             continue

#         brand = product["brand"].lower()

#         if brand in query:
#             if product not in matches:
#                 matches.append(product)

#     # If the user says "compare these", use previous recommendations.
#     if len(matches) < 2:

#         previous_ids = st.session_state.last_recommendations

#         matches = [
#             p for p in SAMPLE_PRODUCTS
#             if p["id"] in previous_ids
#         ]

#     return matches[:3]


# def render_comparison(products):

#     if len(products) < 2:

#         st.info(
#             "Please mention at least two products or brands "
#             "you want to compare."
#         )

#         return

#     st.markdown("### ⚖️ Product Comparison")

#     rows = []

#     comparison_fields = [
#         ("Price", lambda p: f"₹{p['price']:,}"),
#         ("Brand", lambda p: p["brand"]),
#         ("Category", lambda p: p["category"]),
#         ("Specifications", lambda p: p["specs"]),
#         ("Rating", lambda p: f"{p['rating']} / 5"),
#         ("Battery", lambda p: p["battery"]),
#         ("Processor", lambda p: p["processor"]),
#         ("Storage", lambda p: p["storage"]),
#     ]

#     for label, getter in comparison_fields:

#         row = {"Specification": label}

#         for product in products:
#             row[product["name"]] = getter(product)

#         rows.append(row)

#     st.dataframe(
#         rows,
#         use_container_width=True,
#         hide_index=True,
#     )


# # =========================================================
# # CHAT MESSAGE PROCESSING
# # =========================================================


# def process_prompt(
#     prompt,
#     sidebar_category,
#     sidebar_budget,
#     sidebar_brand,
# ):

#     st.session_state.messages.append({
#         "role": "user",
#         "content": prompt,
#     })

#     # 1. Handle greetings
#     if is_greeting(prompt):

#         st.session_state.messages.append({
#             "role": "assistant",
#             "content": (
#                 "Hello! 👋 Welcome to ShopMate AI. "
#                 "I'm here to help you find the right product.\n\n"
#                 "You can ask me about laptops, smartphones, "
#                 "headphones and earbuds. Tell me your budget "
#                 "and requirements to get started!"
#             ),
#         })

#         return

#     # 2. Handle comparison requests
#     if is_comparison_request(prompt):

#         products = find_products_to_compare(prompt)

#         if len(products) >= 2:

#             st.session_state.messages.append({
#                 "role": "assistant",
#                 "content": (
#                     "Here is the comparison you requested. "
#                     "These are illustrative demo specifications."
#                 ),
#                 "comparison_ids": [
#                     p["id"] for p in products
#                 ],
#             })

#         else:

#             st.session_state.messages.append({
#                 "role": "assistant",
#                 "content": (
#                     "Sure! Which products would you like me to compare? "
#                     "For example: Compare Samsung and OnePlus phones."
#                 ),
#             })

#         return

#     # 3. Understand shopping requirements
#     query_category = extract_category(prompt)
#     query_budget = extract_budget(prompt)
#     query_brand = extract_brand(prompt)

#     shopping_keywords = [
#         "find", "show", "recommend", "suggest",
#         "need", "want", "buy", "best",
#         "looking for", "search",
#     ]

#     has_shopping_intent = any(
#         keyword in prompt.lower()
#         for keyword in shopping_keywords
#     )

#     has_product_context = (
#         query_category is not None
#         or query_brand is not None
#         or query_budget is not None
#     )

#     if not has_shopping_intent and not has_product_context:

#         st.session_state.messages.append({
#             "role": "assistant",
#             "content": (
#                 "I'm here to help you shop! 😊\n\n"
#                 "Are you looking for a laptop, smartphone, "
#                 "headphones or earbuds? You can also tell me "
#                 "your budget."
#             ),
#         })

#         return

#     # 4. Get recommendations
#     products, category, budget = get_recommendations(
#         prompt,
#         sidebar_category,
#         sidebar_budget,
#         sidebar_brand,
#     )

#     product_ids = [p["id"] for p in products]

#     st.session_state.last_recommendations = product_ids

#     if products:

#         response = (
#             f"Great! I found **{len(products)} matching products** "
#             f"for your requirements.\n\n"
#             f"Category: **{category}**\n\n"
#             f"Maximum budget: **₹{budget:,}**\n\n"
#             "Here are my recommendations:"
#         )

#         st.session_state.messages.append({
#             "role": "assistant",
#             "content": response,
#             "product_ids": product_ids,
#         })

#     else:

#         # Find closest alternatives without hiding the budget mismatch.
#         alternatives = [
#             p for p in SAMPLE_PRODUCTS
#             if (
#                 (category == "All Categories"
#                  or p["category"] == category)
#                 and (query_brand is None
#                      or p["brand"].lower() == query_brand.lower())
#             )
#         ]

#         alternatives.sort(
#             key=lambda p: p["price"] - budget
#             if p["price"] > budget else 0
#         )

#         alternative_ids = [
#             p["id"] for p in alternatives[:2]
#         ]

#         response = (
#             f"I couldn't find a product matching all your "
#             f"requirements within ₹{budget:,}.\n\n"
#         )

#         if alternatives:

#             response += (
#                 "However, here are the closest alternatives. "
#                 "Some may exceed your budget:"
#             )

#         else:

#             response += (
#                 "I couldn't find a suitable product in our "
#                 "current catalogue. Try another brand or category."
#             )

#         st.session_state.messages.append({
#             "role": "assistant",
#             "content": response,
#             "product_ids": alternative_ids,
#         })


# # =========================================================
# # HERO SECTION
# # =========================================================

# def render_hero():

#     st.markdown(
#         """
#         <div class="hero-banner">
#             <div class="hero-copy">
#                 <div class="hero-title">
#                     ✨ Your AI Shopping Assistant
#                 </div>
#                 <div class="hero-subtitle">
#                     Tell me what you're looking for,
#                     and I'll find the best products for you!
#                 </div>
#             </div>
#             <div class="hero-pill">
#                 Powered by Hugging Face 🤗
#             </div>
#         </div>
#         """,
#         unsafe_allow_html=True,
#     )


# # =========================================================
# # CHAT ASSISTANT
# # =========================================================

# def render_chat(category, budget, brand):

#     render_hero()

#     if not st.session_state.messages:

#         st.markdown(
#             """
#             <div class="welcome-note">
#                 <b>Welcome to ShopMate AI!</b><br>
#                 Describe what you need in everyday language.
#                 I'll recommend products from our catalogue.
#                 Ask me to compare products whenever you want.
#             </div>
#             """,
#             unsafe_allow_html=True,
#         )

#         st.markdown("**Try asking**")

#         suggestions = [
#             "Laptop under ₹60,000 for programming",
#             "Smartphone under ₹10,000",
#             "Headphones under ₹5,000",
#         ]

#         columns = st.columns(3)

#         for index, suggestion in enumerate(suggestions):

#             with columns[index]:

#                 if st.button(
#                     suggestion,
#                     key=f"suggestion_{index}",
#                     use_container_width=True,
#                 ):

#                     process_prompt(
#                         suggestion,
#                         category,
#                         budget,
#                         brand,
#                     )

#                     st.rerun()

#     # Display conversation history.
#     for message in st.session_state.messages:

#         with st.chat_message(message["role"]):

#             st.markdown(message["content"])

#             if message.get("product_ids"):
#                 render_product_cards(message["product_ids"])

#             if message.get("comparison_ids"):

#                 products = [
#                     p for p in SAMPLE_PRODUCTS
#                     if p["id"] in message["comparison_ids"]
#                 ]

#                 render_comparison(products)

#     # Single chat input.
#     prompt = st.chat_input(
#         "Ask anything... e.g. Find a phone under ₹10,000"
#     )

#     if prompt:

#         process_prompt(
#             prompt,
#             category,
#             budget,
#             brand,
#         )

#         st.rerun()


# # =========================================================
# # ABOUT
# # =========================================================

# def render_about():

#     st.markdown("## About ShopMate AI")

#     st.write(
#         """
#         AI-Based E-Commerce Product Recommendation Assistant
#         helps users discover suitable products using natural-language
#         requirements and intelligent recommendation techniques.
#         """
#     )

#     st.markdown("### Product Categories")

#     st.markdown(
#         """
#         - Laptops — Lenovo, HP, Dell
#         - Smartphones — Samsung, Apple, OnePlus
#         - Headphones & Earbuds — Sony, JBL, boAt
#         """
#     )

#     st.markdown("### Technology Stack")

#     st.markdown(
#         """
#         - Python
#         - Streamlit
#         - Hugging Face
#         - MongoDB Atlas
#         - Scikit-learn
#         - Pandas
#         - Pytest
#         """
#     )

#     st.info(
#         "The current application uses illustrative sample data. "
#         "AI and database integration are pending."
#     )


# # =========================================================
# # MAIN APPLICATION
# # =========================================================

# def render_app():

#     init_state()

#     page, category, budget, brand = render_sidebar()

#     if page == "Chat Assistant":

#         render_chat(
#             category,
#             budget,
#             brand,
#         )

#     else:

#         render_about()


import streamlit as st
import pandas as pd


# =========================================================
# SHOPMATE AI — COMPLETE CHAT-FIRST INTERFACE
# =========================================================

# ------------------------- PRODUCT DATA -------------------

SAMPLE_PRODUCTS = [
    {
        "id": 1,
        "name": "Lenovo IdeaPad Slim 5",
        "brand": "Lenovo",
        "category": "Laptop",
        "price": 54990,
        "rating": 4.4,
        "reviews": "12k",
        "description": "Balanced performance for programming and everyday work.",
        "specs": "16 GB RAM • 512 GB SSD • AMD Ryzen 7",
        "image": "https://placehold.co/600x400/e9e4ff/25234b?text=Lenovo+IdeaPad",
        "ram": "16 GB",
        "storage": "512 GB SSD",
        "processor": "AMD Ryzen 7",
        "battery": "Up to 10 hours",
    },
    {
        "id": 2,
        "name": "HP Pavilion 15",
        "brand": "HP",
        "category": "Laptop",
        "price": 58990,
        "rating": 4.3,
        "reviews": "8k",
        "description": "A versatile laptop for productivity, study and multitasking.",
        "specs": "16 GB RAM • 512 GB SSD • Intel Core i5",
        "image": "https://placehold.co/600x400/e9e4ff/25234b?text=HP+Pavilion",
        "ram": "16 GB",
        "storage": "512 GB SSD",
        "processor": "Intel Core i5",
        "battery": "Up to 9 hours",
    },
    {
        "id": 3,
        "name": "Dell Inspiron 15",
        "brand": "Dell",
        "category": "Laptop",
        "price": 59990,
        "rating": 4.2,
        "reviews": "7k",
        "description": "Reliable everyday laptop for work, learning and development.",
        "specs": "16 GB RAM • 512 GB SSD • Intel Core i5",
        "image": "https://placehold.co/600x400/e9e4ff/25234b?text=Dell+Inspiron",
        "ram": "16 GB",
        "storage": "512 GB SSD",
        "processor": "Intel Core i5",
        "battery": "Up to 8 hours",
    },
]


# =========================================================
# CUSTOM CSS
# =========================================================

def inject_custom_css():

    st.markdown(
        """
        <style>

        @import url(
            'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap'
        );

        :root {
            --navy: #14213d;
            --navy-light: #1d2c4a;
            --blue: #2862ed;
            --blue-dark: #174bc7;
            --background: #f5f6fb;
            --white: #ffffff;
            --text: #11182d;
            --muted: #68718a;
            --border: #e5e8f0;
            --green: #159b58;
        }

        /* GLOBAL */

        html, body, [class*="css"] {
            font-family: 'Inter', sans-serif;
        }

        .stApp {
            background: var(--background);
            color: var(--text);
        }

        .block-container {
            max-width: 1650px;
            padding-top: 1rem;
            padding-bottom: 1.5rem;
        }

        #MainMenu,
        footer {
            visibility: hidden;
        }

        header[data-testid="stHeader"] {
            background: transparent;
        }

        /* SIDEBAR */

        section[data-testid="stSidebar"] {
            background: linear-gradient(
                180deg,
                #14213d 0%,
                #1b2b48 100%
            );

            border-right: 1px solid #293956;
        }

        section[data-testid="stSidebar"] > div {
            padding: 1.1rem 0.85rem;
        }

        section[data-testid="stSidebar"] * {
            color: #f4f6fc;
        }

        /* BRAND */

        .brand-block {
            padding: 0.3rem 0.2rem 1.1rem;
        }

        .brand-icon {
            font-size: 2.4rem;
            margin-bottom: 0.4rem;
        }

        .brand-title {
            font-size: 1.25rem;
            font-weight: 800;
            color: #ffffff;
            letter-spacing: -0.5px;
        }

        .brand-subtitle {
            font-size: 0.72rem;
            font-weight: 700;
            margin-top: 0.2rem;
            color: #f0f3fc;
        }

        .brand-tagline {
            font-size: 0.72rem;
            margin-top: 0.45rem;
            color: #aebbd2;
        }

        .sidebar-separator {
            border-top: 1px solid rgba(255,255,255,0.16);
            margin: 0.9rem 0 1rem;
        }

        /* NAVIGATION */

        section[data-testid="stSidebar"]
        [data-testid="stRadio"] > label {
            display: none;
        }

        section[data-testid="stSidebar"]
        [data-testid="stRadio"] > div {
            gap: 0.3rem;
        }

        section[data-testid="stSidebar"]
        [data-testid="stRadio"] label {
            background: transparent;
            border-radius: 9px;
            padding: 0.48rem 0.6rem;
            transition: 0.2s ease;
        }

        section[data-testid="stSidebar"]
        [data-testid="stRadio"] label:hover {
            background: #293c5c;
        }

        section[data-testid="stSidebar"]
        [data-testid="stRadio"] label:has(input:checked) {
            background: var(--blue);
        }

        section[data-testid="stSidebar"]
        [data-testid="stRadio"] label p {
            color: #ffffff !important;
            font-size: 0.84rem;
            font-weight: 600;
        }

        /* FILTERS */

        section[data-testid="stSidebar"] h3 {
            color: #ffffff !important;
            font-size: 1rem;
            font-weight: 750;
        }

        section[data-testid="stSidebar"]
        [data-testid="stSelectbox"] > label,
        section[data-testid="stSidebar"]
        [data-testid="stSlider"] > label {
            color: #e5eaf5 !important;
            font-size: 0.78rem;
            font-weight: 600;
        }

        /* SELECT BOX */

        section[data-testid="stSidebar"]
        div[data-baseweb="select"] > div {
            background: #253652 !important;
            border: 1px solid #465b7c !important;
            border-radius: 8px !important;
            min-height: 38px;
        }

        section[data-testid="stSidebar"]
        div[data-baseweb="select"] input {
            color: #ffffff !important;
            -webkit-text-fill-color: #ffffff !important;
        }

        section[data-testid="stSidebar"]
        div[data-baseweb="select"] span {
            color: #ffffff !important;
        }

        section[data-testid="stSidebar"]
        div[data-baseweb="select"] svg {
            fill: #cbd5e5 !important;
        }

        /* DROPDOWN OPTIONS */

        div[data-baseweb="popover"] {
            background: #ffffff !important;
        }

        div[data-baseweb="popover"] li,
        div[data-baseweb="popover"] li * {
            color: #17233b !important;
        }

        div[data-baseweb="popover"] li:hover {
            background: #eaf0ff !important;
        }

        /* SLIDER */

        section[data-testid="stSidebar"]
        [data-testid="stSlider"] [role="slider"] {
            background: var(--blue) !important;
            border-color: var(--blue) !important;
        }

        /* SIDEBAR BUTTON */

        section[data-testid="stSidebar"]
        .stButton > button {
            background: var(--blue) !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 8px;
            font-weight: 700;
            min-height: 2.5rem;
        }

        section[data-testid="stSidebar"]
        .stButton > button:hover {
            background: var(--blue-dark) !important;
        }

        /* HERO */

        .hero-banner {
            min-height: 112px;
            padding: 1.5rem 1.8rem;
            margin-bottom: 1rem;
            border-radius: 17px;

            background: linear-gradient(
                110deg,
                #dce7ff 0%,
                #d9ceff 55%,
                #c8dcff 100%
            );

            border: 1px solid #d9dafa;

            display: flex;
            align-items: center;
        }

        .hero-title {
            color: #111a3a;
            font-size: clamp(1.35rem, 2vw, 1.8rem);
            font-weight: 800;
            letter-spacing: -0.7px;
        }

        .hero-subtitle {
            color: #303753;
            font-size: 0.84rem;
            margin-top: 0.5rem;
        }

        /* WELCOME */

        .welcome-note {
            background: #ffffff;
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 1rem;
            margin: 0.5rem 0 1rem;
            color: #27324a;
            line-height: 1.7;
        }

        /* CHAT */

        [data-testid="stChatMessage"] {
            background: transparent;
            border: none;
            padding: 0.35rem 0;
        }

        [data-testid="stChatMessageContent"] {
            background: #ffffff;
            border: 1px solid #e9ebf3;
            border-radius: 14px;
            padding: 0.9rem;
            color: #17213b;
        }

        [data-testid="stChatInput"] {
            background: #ffffff;
            border: 1px solid #dce1ec;
            border-radius: 30px;
            box-shadow: 0 3px 14px rgba(30,45,90,0.06);
        }

        [data-testid="stChatInput"] textarea {
            color: #11182d !important;
        }

        /* PRODUCT CARDS */

        [data-testid="stVerticalBlockBorderWrapper"] {
            background: #ffffff;
            border-radius: 13px;
            border-color: #e5e8f0 !important;
        }

        .product-name {
            color: #151b31;
            font-size: 0.88rem;
            font-weight: 750;
            line-height: 1.4;
            min-height: 2.4rem;
            margin-top: 0.3rem;
        }

        .product-price {
            color: #11182d;
            font-size: 1.2rem;
            font-weight: 800;
            margin: 0.4rem 0;
        }

        .product-rating {
            color: #e9a21a;
            font-size: 0.8rem;
            font-weight: 700;
        }

        .product-rating span {
            color: #6c7488;
            font-weight: 400;
        }

        .product-specs {
            color: #26334a;
            font-size: 0.75rem;
            line-height: 1.7;
            margin: 0.6rem 0;
        }

        /* COMPARISON PANEL */

        .compare-heading {
            color: #17213b;
            font-size: 1rem;
            font-weight: 800;
            background: #ffffff;
            border: 1px solid #e5e8f0;
            border-radius: 12px 12px 0 0;
            padding: 1rem;
        }

        .compare-empty {
            background: #ffffff;
            border: 1px solid #e5e8f0;
            border-top: none;
            border-radius: 0 0 12px 12px;
            text-align: center;
            padding: 1.7rem 0.8rem;
            color: #25314b;
            font-size: 0.8rem;
            line-height: 1.6;
        }

        .compare-product-name {
            font-size: 0.74rem;
            font-weight: 700;
            color: #17213b;
            min-height: 2.5rem;
        }

        .compare-price {
            font-size: 0.95rem;
            font-weight: 800;
            color: #11182d;
            margin: 0.4rem 0;
        }

        .compare-label {
            color: #526079;
            font-size: 0.72rem;
            font-weight: 600;
        }

        .compare-value {
            color: #17213b;
            font-size: 0.73rem;
            font-weight: 600;
        }

        /* GENERAL BUTTONS */

        .stButton > button {
            border: 1px solid #d6e1fb;
            border-radius: 9px;
            background: #e7efff;
            color: #1748bb;
            font-weight: 700;
            min-height: 2.4rem;
            transition: all 0.18s ease;
        }

        .stButton > button:hover {
            border-color: var(--blue);
            background: #d8e6ff;
            color: #123da6;
        }

        .stButton > button[kind="primary"] {
            background: var(--blue);
            color: #ffffff;
            border: none;
        }

        /* DATA TABLE */

        [data-testid="stDataFrame"] {
            border: 1px solid var(--border);
            border-radius: 12px;
            overflow: hidden;
        }

        /* HEADINGS */

        h1, h2, h3 {
            color: var(--text);
            letter-spacing: -0.35px;
        }

        /* RESPONSIVE */

        @media (max-width: 1100px) {
            .hero-title {
                font-size: 1.4rem;
            }
        }

        @media (max-width: 760px) {
            .block-container {
                padding: 0.8rem;
            }

            .hero-banner {
                padding: 1.1rem;
                min-height: auto;
            }

            .hero-title {
                font-size: 1.3rem;
            }

            .hero-subtitle {
                font-size: 0.8rem;
            }
        }

        </style>
        """,
        unsafe_allow_html=True,
    )


# =========================================================
# SESSION STATE
# =========================================================

def init_state():

    defaults = {
        "messages": [],
        "last_recommendations": [],
        "last_comparison_ids": [],
        "main_navigation": "Home",
        "pending_category": "All Categories",
        "pending_brand": "All Brands",
        "pending_price": (0, 150000),
        "applied_category": "All Categories",
        "applied_brand": "All Brands",
        "applied_min_price": 0,
        "applied_max_price": 150000,
    }

    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


# =========================================================
# SIDEBAR
# =========================================================

def render_sidebar():

    with st.sidebar:

        # BRAND
        st.markdown(
            """
            <div class="brand-block">

                <div class="brand-icon">🛍️</div>

                <div class="brand-title">
                    AI E-Commerce
                </div>

                <div class="brand-subtitle">
                    Product Recommendation Assistant
                </div>

                <div class="brand-tagline">
                    Smarter Shopping. Powered by AI.
                </div>

            </div>
            """,
            unsafe_allow_html=True,
        )

        # NAVIGATION
        st.radio(
            "Navigation",
            [
                "Home",
                "Chat Assistant",
                "Browse Products",
                "Compare Products",
                "About",
            ],
            key="main_navigation",
            label_visibility="collapsed",
        )

        st.markdown(
            '<div class="sidebar-separator"></div>',
            unsafe_allow_html=True,
        )

        # FILTERS
        st.markdown("### Filters")

        st.selectbox(
            "Category",
            [
                "All Categories",
                "Laptop",
                "Smartphone",
                "Headphones",
            ],
            key="pending_category",
        )

        st.slider(
            "Price Range (₹)",
            min_value=0,
            max_value=150000,
            step=1000,
            key="pending_price",
        )

        st.selectbox(
            "Brand",
            [
                "All Brands",
                "Lenovo",
                "HP",
                "Dell",
                "Samsung",
                "Apple",
                "OnePlus",
                "Sony",
                "JBL",
                "boAt",
            ],
            key="pending_brand",
        )

        # APPLY FILTERS
        if st.button(
            "Apply Filters",
            use_container_width=True,
            type="primary",
            key="apply_filters",
        ):

            st.session_state.applied_category = (
                st.session_state.pending_category
            )

            st.session_state.applied_min_price = (
                st.session_state.pending_price[0]
            )

            st.session_state.applied_max_price = (
                st.session_state.pending_price[1]
            )

            st.session_state.applied_brand = (
                st.session_state.pending_brand
            )

            st.rerun()

    return (
        st.session_state.applied_category,
        st.session_state.applied_min_price,
        st.session_state.applied_max_price,
        st.session_state.applied_brand,
    )


# =========================================================
# DATA HELPERS
# =========================================================

def format_price(price):

    return f"₹{price:,.0f}"


def get_filtered_products(filters):

    category, min_price, max_price, brand = filters

    products = SAMPLE_PRODUCTS.copy()

    if category != "All Categories":

        products = [
            p for p in products
            if p["category"] == category
        ]

    if brand != "All Brands":

        products = [
            p for p in products
            if p["brand"].lower() == brand.lower()
        ]

    products = [
        p for p in products
        if min_price <= p["price"] <= max_price
    ]

    return products


# =========================================================
# PRODUCT SEARCH
# =========================================================

def products_mentioned_by_user(prompt):

    query = prompt.lower()

    matches = []

    for product in SAMPLE_PRODUCTS:

        name_parts = product["name"].lower().split()

        brand_match = product["brand"].lower() in query

        name_match = product["name"].lower() in query

        model_match = any(
            part in query
            for part in name_parts
            if len(part) >= 5
        )

        if name_match or (brand_match and model_match):

            matches.append(product)

    if len(matches) < 2:

        for product in SAMPLE_PRODUCTS:

            if (
                product["brand"].lower() in query
                and product not in matches
            ):

                matches.append(product)

    return matches


def find_recommendations(prompt, filters):

    products = get_filtered_products(filters)

    query = prompt.lower()

    if any(
        word in query
        for word in ["smartphone", "phone", "mobile"]
    ):

        products = [
            p for p in products
            if p["category"] == "Smartphone"
        ]

    elif any(
        word in query
        for word in ["headphone", "earbud", "headset"]
    ):

        products = [
            p for p in products
            if p["category"] == "Headphones"
        ]

    elif any(
        word in query
        for word in ["laptop", "programming", "coding", "student"]
    ):

        products = [
            p for p in products
            if p["category"] == "Laptop"
        ]

    return products


def is_comparison_request(prompt):

    query = prompt.lower()

    comparison_words = [
        "compare",
        "comparison",
        "difference between",
        "versus",
        " vs ",
        "which is better",
        "better between",
    ]

    return any(
        word in query
        for word in comparison_words
    )


# =========================================================
# HERO BANNER
# =========================================================

def render_hero():

    st.markdown(
        """
        <div class="hero-banner">

            <div class="hero-copy">

                <div class="hero-title">
                    ✨ Your AI Shopping Assistant
                </div>

                <div class="hero-subtitle">
                    Tell me what you're looking for,
                    and I'll find the best products for you!
                </div>

            </div>

        </div>
        """,
        unsafe_allow_html=True,
    )


# =========================================================
# PRODUCT CARDS
# =========================================================

def render_product_cards(product_ids):

    products = [
        p for p in SAMPLE_PRODUCTS
        if p["id"] in product_ids
    ]

    if not products:
        return

    cols = st.columns(
        min(len(products), 3)
    )

    for index, product in enumerate(products):

        with cols[index % 3]:

            with st.container(border=True):

                st.image(
                    product["image"],
                    use_container_width=True,
                )

                st.markdown(
                    f"""
                    <div class="product-name">
                        {product["name"]}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                st.markdown(
                    f"""
                    <div class="product-price">
                        {format_price(product["price"])}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                st.markdown(
                    f"""
                    <div class="product-rating">
                        ⭐ {product["rating"]}
                        <span>({product["reviews"]} reviews)</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                st.markdown(
                    f"""
                    <div class="product-specs">
                        ✓ &nbsp;{product["ram"]}<br>
                        ✓ &nbsp;{product["storage"]}<br>
                        ✓ &nbsp;{product["processor"]}<br>
                        ✓ &nbsp;Good battery life
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                st.button(
                    "View Details →",
                    key=f"details_{product['id']}_{len(st.session_state.messages)}",
                    use_container_width=True,
                    on_click=None,
                    disabled=True,
                )


# =========================================================
# COMPARISON TABLE
# =========================================================

def render_comparison_table(product_ids):

    products = [
        p for p in SAMPLE_PRODUCTS
        if p["id"] in product_ids
    ]

    if len(products) < 2:

        st.info(
            "Please mention at least two products or brands "
            "you want to compare."
        )

        return

    rows = []

    fields = [
        ("Price", lambda p: format_price(p["price"])),
        ("Brand", lambda p: p["brand"]),
        ("RAM", lambda p: p["ram"]),
        ("Storage", lambda p: p["storage"]),
        ("Processor", lambda p: p["processor"]),
        ("Battery Life", lambda p: p["battery"]),
        ("Rating", lambda p: f'{p["rating"]} / 5'),
    ]

    for label, getter in fields:

        row = {
            "Specification": label
        }

        for product in products:

            row[product["name"]] = getter(product)

        rows.append(row)

    st.dataframe(
        pd.DataFrame(rows),
        use_container_width=True,
        hide_index=True,
    )


# =========================================================
# RIGHT SIDE COMPARISON PANEL
# =========================================================

def render_compare_panel():

    comparison_ids = (
        st.session_state.last_comparison_ids
        or st.session_state.last_recommendations
    )

    products = [
        p for p in SAMPLE_PRODUCTS
        if p["id"] in comparison_ids
    ][:2]

    st.markdown(
        """
        <div class="compare-heading">
            ⚖ Compare Products
        </div>
        """,
        unsafe_allow_html=True,
    )

    if len(products) < 2:

        st.markdown(
            """
            <div class="compare-empty">

                <div style="font-size:2rem;">
                    ⚖️
                </div>

                <b>Compare Products</b>

                <p>
                    Ask me to recommend products
                    and compare them side by side.
                </p>

            </div>
            """,
            unsafe_allow_html=True,
        )

        return

    columns = st.columns(2)

    for index, product in enumerate(products):

        with columns[index]:

            st.markdown(
                f"""
                <div class="compare-product-name">
                    {product["name"]}
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.image(
                product["image"],
                use_container_width=True,
            )

            st.markdown(
                f"""
                <div class="compare-price">
                    {format_price(product["price"])}
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.divider()

    fields = [
        ("RAM", "ram"),
        ("Storage", "storage"),
        ("Processor", "processor"),
        ("Battery", "battery"),
        ("Rating", "rating"),
    ]

    for label, field in fields:

        values = st.columns(2)

        for index, product in enumerate(products):

            with values[index]:

                st.markdown(
                    f"""
                    <div class="compare-label">
                        {label}
                    </div>

                    <div class="compare-value">
                        {product[field]}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        st.divider()

    if st.button(
        "View Full Comparison →",
        use_container_width=True,
        type="primary",
        key="full_comparison",
    ):

        st.session_state.main_navigation = "Compare Products"
        st.rerun()


# =========================================================
# CHAT PROCESSING
# =========================================================

def process_prompt(prompt, filters):

    st.session_state.messages.append({
        "role": "user",
        "content": prompt,
    })

    # COMPARISON REQUEST
    if is_comparison_request(prompt):

        mentioned = products_mentioned_by_user(prompt)

        if len(mentioned) < 2:

            previous = st.session_state.last_recommendations

            mentioned = [
                p for p in SAMPLE_PRODUCTS
                if p["id"] in previous
            ]

        if len(mentioned) >= 2:

            ids = [
                p["id"]
                for p in mentioned[:3]
            ]

            st.session_state.last_comparison_ids = ids

            st.session_state.messages.append({
                "role": "assistant",
                "content": (
                    "Here is the side-by-side comparison "
                    "you asked for. These figures are "
                    "illustrative demo data for now."
                ),
                "comparison_ids": ids,
            })

        else:

            st.session_state.messages.append({
                "role": "assistant",
                "content": (
                    "I can compare products for you. "
                    "Please tell me the two product names "
                    "or brands you want to compare, for example: "
                    "**Compare Lenovo and HP laptops.**"
                ),
            })

        return

    # PRODUCT RECOMMENDATION
    products = find_recommendations(
        prompt,
        filters,
    )

    st.session_state.last_recommendations = [
        p["id"] for p in products
    ]

    st.session_state.last_comparison_ids = []

    if products:

        response = (
            "Great! Here are the products from our "
            "**demo catalogue** that match your request "
            "and selected filters. The product details "
            "and prices are illustrative for now."
        )

        product_ids = [
            p["id"] for p in products
        ]

    else:

        response = (
            "I couldn't find a matching product in the "
            "current demo catalogue. Try changing your "
            "category, brand or price filters. "
            "Our current sample catalogue contains laptop entries only."
        )

        product_ids = []

    st.session_state.messages.append({
        "role": "assistant",
        "content": response,
        "product_ids": product_ids,
    })


# =========================================================
# CHAT INTERFACE
# =========================================================

def render_chat(filters):

    render_hero()

    if not st.session_state.messages:

        st.markdown(
            """
            <div class="welcome-note">

                <b>Welcome to ShopMate AI!</b><br>

                Describe what you're looking for
                in everyday language. I'll help you
                discover suitable products.

            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("**Try asking**")

        suggestions = [
            "Laptop under ₹60,000 for programming",
            "Best laptop for students",
            "Show me laptops under ₹55,000",
        ]

        cols = st.columns(3)

        for index, suggestion in enumerate(suggestions):

            with cols[index]:

                if st.button(
                    suggestion,
                    key=f"suggestion_{index}",
                    use_container_width=True,
                ):

                    process_prompt(
                        suggestion,
                        filters,
                    )

                    st.rerun()

    # CHAT HISTORY
    for message in st.session_state.messages:

        with st.chat_message(message["role"]):

            st.markdown(
                message["content"]
            )

            if message.get("product_ids"):

                render_product_cards(
                    message["product_ids"]
                )

            if message.get("comparison_ids"):

                render_comparison_table(
                    message["comparison_ids"]
                )

    # CHAT INPUT
    prompt = st.chat_input(
        "Ask anything... (e.g. Compare these laptops)"
    )

    if prompt:

        process_prompt(
            prompt,
            filters,
        )

        st.rerun()


# =========================================================
# BROWSE PRODUCTS
# =========================================================

def render_browse_products(filters):

    st.markdown("## Browse Products")

    products = get_filtered_products(filters)

    if not products:

        st.info(
            "No products match your selected filters."
        )

        return

    st.markdown(
        f"Showing **{len(products)} products**"
    )

    render_product_cards(
        [p["id"] for p in products]
    )


# =========================================================
# FULL COMPARISON PAGE
# =========================================================

def render_full_comparison():

    st.markdown("## Compare Products")

    ids = (
        st.session_state.last_comparison_ids
        or st.session_state.last_recommendations
    )

    if not ids:

        st.info(
            "Start a conversation and ask me to compare products."
        )

        return

    render_comparison_table(ids)


# =========================================================
# ABOUT PAGE
# =========================================================

def render_about():

    st.markdown("## About ShopMate AI")

    st.write(
        "AI-Based E-Commerce Product Recommendation Assistant "
        "helps users discover suitable electronics through "
        "natural-language requests. Product discovery and "
        "comparison are handled inside the chat."
    )

    st.markdown("### Technology Stack")

    st.markdown(
        """
        - Python
        - Streamlit
        - Hugging Face hosted inference
        - MongoDB Atlas
        - Scikit-learn
        - Pandas
        - Pytest
        """
    )

    st.info(
        "The current interface uses illustrative sample data. "
        "Database and AI integration are separate implementation stages."
    )


# =========================================================
# MAIN APPLICATION
# =========================================================

def render_app():

    init_state()

    inject_custom_css()

    filters = render_sidebar()

    page = st.session_state.main_navigation

    # HOME AND CHAT
    if page in ["Home", "Chat Assistant"]:

        main_column, compare_column = st.columns(
            [2.35, 0.95],
            gap="medium",
        )

        with main_column:

            render_chat(filters)

        with compare_column:

            render_compare_panel()

    # BROWSE
    elif page == "Browse Products":

        render_hero()

        render_browse_products(filters)

    # COMPARE
    elif page == "Compare Products":

        render_full_comparison()

    # ABOUT
    elif page == "About":

        render_about()
