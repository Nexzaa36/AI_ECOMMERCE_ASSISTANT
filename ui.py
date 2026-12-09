
import streamlit as st


# ==========================================
# SAMPLE PRODUCT DATA
# Temporary data until MongoDB integration
# ==========================================

SAMPLE_PRODUCTS = [
    {
        "id": 1,
        "name": "Lenovo IdeaPad Slim 5",
        "brand": "Lenovo",
        "category": "Laptop",
        "price": 57990,
        "rating": 4.5,
        "description": "Balanced performance for programming and everyday work.",
        "specs": "16GB RAM • 512GB SSD • Ryzen 7",
        "image": "https://placehold.co/600x400/e9e4ff/25234b?text=Lenovo+Laptop"
    },
    {
        "id": 2,
        "name": "HP Pavilion 15",
        "brand": "HP",
        "category": "Laptop",
        "price": 54990,
        "rating": 4.3,
        "description": "A versatile laptop for productivity and students.",
        "specs": "16GB RAM • 512GB SSD • Intel Core i5",
        "image": "https://placehold.co/600x400/e9e4ff/25234b?text=HP+Laptop"
    },
    {
        "id": 3,
        "name": "Dell Inspiron 15",
        "brand": "Dell",
        "category": "Laptop",
        "price": 59990,
        "rating": 4.4,
        "description": "Reliable everyday laptop for work and study.",
        "specs": "16GB RAM • 512GB SSD • Intel Core i5",
        "image": "https://placehold.co/600x400/e9e4ff/25234b?text=Dell+Laptop"
    }
]


# ==========================================
# SIDEBAR
# ==========================================

def render_sidebar():

    with st.sidebar:

        st.markdown("## 🛍️ SHOPMATE AI")
        st.caption("Your intelligent shopping companion")

        st.divider()

        page = st.radio(
            "NAVIGATION",
            [
                "Home",
                "Chat Assistant",
                "Browse Products",
                "Compare Products",
                "About Project"
            ],
            label_visibility="visible"
        )

        st.divider()

        st.markdown("### FILTER PRODUCTS")

        category = st.selectbox(
            "Category",
            ["All", "Laptop", "Smartphone", "Headphones"]
        )

        max_price = st.slider(
            "Maximum Budget (₹)",
            min_value=1000,
            max_value=150000,
            value=60000,
            step=1000
        )

        brand = st.selectbox(
            "Brand",
            ["All", "Lenovo", "HP", "Dell", "Samsung", "Apple"]
        )

        st.divider()

        st.markdown("### SYSTEM STATUS")
        st.caption("🟢 Application running")
        st.caption("🟡 MongoDB: Not connected yet")
        st.caption("🟡 AI: Coming soon")

    return page, category, max_price, brand


# ==========================================
# HEADER / HERO
# ==========================================

def render_header():

    st.markdown(
        """
        <div class="hero-banner">
            <h1>Find Your Perfect Product ✨</h1>
            <p>
                Tell us what you're looking for.
                Our intelligent shopping assistant will help
                you discover products that match your needs.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )


# ==========================================
# PRODUCT CARD
# ==========================================

def render_product_card(product):

    st.markdown(
        f"""
        <div class="product-card">
            <img src="{product['image']}"
                 style="width:100%;height:160px;
                 object-fit:contain;border-radius:10px;">
            <h3>{product['name']}</h3>
            <div class="product-price">
                ₹{product['price']:,}
            </div>
            <p class="muted-text">{product['brand']}</p>
            <p>{product['specs']}</p>
            <p>⭐ {product['rating']} / 5</p>
            <p class="muted-text">{product['description']}</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    if st.button(
        "Add to Comparison",
        key=f"compare_{product['id']}",
        use_container_width=True
    ):

        selected = st.session_state.get("compare_products", [])

        if product["id"] not in selected:

            if len(selected) < 3:
                selected.append(product["id"])
                st.session_state.compare_products = selected
                st.success("Product added to comparison!")
            else:
                st.warning("You can compare up to 3 products.")

        else:
            st.info("Product is already selected.")


# ==========================================
# PRODUCT FILTERING
# ==========================================

def get_filtered_products(category, max_price, brand):

    products = SAMPLE_PRODUCTS.copy()

    if category != "All":
        products = [
            p for p in products
            if p["category"] == category
        ]

    if brand != "All":
        products = [
            p for p in products
            if p["brand"] == brand
        ]

    products = [
        p for p in products
        if p["price"] <= max_price
    ]

    return products


# ==========================================
# DASHBOARD
# ==========================================

def render_dashboard(category, max_price, brand):

    render_header()

    st.markdown(
        '<div class="section-heading">Recommended for you</div>',
        unsafe_allow_html=True
    )

    products = get_filtered_products(category, max_price, brand)

    if not products:
        st.warning("No products match your current filters.")
        return

    st.caption(f"{len(products)} products found")

    columns = st.columns(3)

    for index, product in enumerate(products):

        with columns[index % 3]:
            render_product_card(product)


# ==========================================
# CHAT ASSISTANT
# ==========================================


def render_chat():

    st.markdown("## ✨ AI Shopping Assistant")

    st.caption(
        "Tell us what you need. We'll help you find "
        "products that match your requirements."
    )

    st.divider()

    # Initialize chat history only once
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": (
                    "Hello! 👋 Welcome to ShopMate AI. "
                    "I'm here to help you find the right product. "
                    "What are you shopping for today?"
                )
            }
        ]

    # Suggested queries
    st.markdown("### Try asking")

    suggestions = [
        "Laptop under ₹60,000 for programming",
        "Best laptop for students",
        "Smartphone under ₹25,000"
    ]

    columns = st.columns(3)

    for index, suggestion in enumerate(suggestions):

        with columns[index]:

            if st.button(
                suggestion,
                key=f"suggestion_{index}",
                use_container_width=True
            ):
                st.session_state.pending_prompt = suggestion
                st.rerun()

    st.divider()

    # Display conversation history ONCE
    for message in st.session_state.messages:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Single chat input
    prompt = st.chat_input(
        "Describe the product you're looking for..."
    )

    # Handle suggested prompts
    if "pending_prompt" in st.session_state:
        prompt = st.session_state.pop("pending_prompt")

    if prompt:

        # Add user message
        st.session_state.messages.append({
            "role": "user",
            "content": prompt
        })

        # Temporary response until AI integration
        response = (
            f"I received your request: **{prompt}**\n\n"
            "I'm currently running in demo mode. "
            "Once we connect our AI and recommendation engine, "
            "I'll analyse your requirements and suggest "
            "matching products from our catalogue."
        )

        st.session_state.messages.append({
            "role": "assistant",
            "content": response
        })

        st.rerun()



# ==========================================
# PRODUCT CATALOG
# ==========================================


def render_catalog(category, max_price, brand):

    st.markdown("## 🛍️ Explore Products")

    st.caption(
        "Discover products and find the right match for your needs."
    )

    st.divider()

    # Search products
    search_query = st.text_input(
        "🔍 Search products",
        placeholder="Search laptops, smartphones, brands..."
    )

    # Sorting options
    sort_option = st.selectbox(
        "Sort products by",
        [
            "Recommended",
            "Price: Low to High",
            "Price: High to Low",
            "Rating: High to Low"
        ]
    )

    # Apply existing sidebar filters
    products = get_filtered_products(
        category,
        max_price,
        brand
    )

    # Search filtering
    if search_query:

        query = search_query.lower().strip()

        products = [
            product for product in products
            if query in product["name"].lower()
            or query in product["brand"].lower()
            or query in product["category"].lower()
            or query in product["description"].lower()
            or query in product["specs"].lower()
        ]

    # Sorting
    if sort_option == "Price: Low to High":
        products.sort(key=lambda p: p["price"])

    elif sort_option == "Price: High to Low":
        products.sort(
            key=lambda p: p["price"],
            reverse=True
        )

    elif sort_option == "Rating: High to Low":
        products.sort(
            key=lambda p: p["rating"],
            reverse=True
        )

    st.divider()

    st.markdown(
        f"**{len(products)} products found**"
    )

    # Empty state
    if not products:

        st.info(
            "No products found. Try changing your search "
            "or adjusting the filters."
        )

        return

    # Product grid
    columns = st.columns(3)

    for index, product in enumerate(products):

        with columns[index % 3]:

            render_product_card(product)

            with st.expander("View product details"):

                st.write(
                    f"**Product:** {product['name']}"
                )

                st.write(
                    f"**Brand:** {product['brand']}"
                )

                st.write(
                    f"**Category:** {product['category']}"
                )

                st.write(
                    f"**Price:** ₹{product['price']:,}"
                )

                st.write(
                    f"**Specifications:** {product['specs']}"
                )

                st.write(
                    f"**Rating:** ⭐ {product['rating']} / 5"
                )

                st.write(
                    product["description"]
                )


# ==========================================
# PRODUCT COMPARISON
# ==========================================


def render_comparison():

    st.markdown("## ⚖️ Product Comparison")

    st.caption(
        "Compare products side by side to make a smarter decision."
    )

    st.divider()

    # Get selected product IDs
    selected_ids = st.session_state.get(
        "compare_products", []
    )

    selected_products = [
        product for product in SAMPLE_PRODUCTS
        if product["id"] in selected_ids
    ]

    # Empty state
    if not selected_products:

        st.info(
            "No products selected yet. "
            "Visit Home or Browse Products and click "
            "'Add to Comparison'."
        )

        return

    st.markdown(
        f"### Comparing {len(selected_products)} product(s)"
    )

    # Find lowest price
    lowest_price = min(
        product["price"]
        for product in selected_products
    )

    # Product comparison cards
    columns = st.columns(len(selected_products))

    for index, product in enumerate(selected_products):

        with columns[index]:

            st.markdown(
                f"""
                <div class="product-card">
                    <h3>{product['name']}</h3>
                    <p class="product-price">
                        ₹{product['price']:,}
                    </p>
                    <p class="muted-text">
                        {product['brand']}
                    </p>
                </div>
                """,
                unsafe_allow_html=True
            )

            if product["price"] == lowest_price:
                st.success("Lowest price")

            if st.button(
                "Remove product",
                key=f"remove_compare_{product['id']}",
                use_container_width=True
            ):

                st.session_state.compare_products = [
                    product_id
                    for product_id in st.session_state.compare_products
                    if product_id != product["id"]
                ]

                st.rerun()

    st.divider()

    # Comparison table
    comparison_rows = [
        ("Price", lambda p: f"₹{p['price']:,}"),
        ("Brand", lambda p: p["brand"]),
        ("Category", lambda p: p["category"]),
        ("Specifications", lambda p: p["specs"]),
        ("Rating", lambda p: f"⭐ {p['rating']} / 5"),
        ("Description", lambda p: p["description"])
    ]

    table_data = []

    for label, get_value in comparison_rows:

        row = {"Specification": label}

        for product in selected_products:
            row[product["name"]] = get_value(product)

        table_data.append(row)

    st.markdown("### Detailed Comparison")

    st.dataframe(
        table_data,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    # Clear comparison
    if st.button(
        "🗑️ Clear all products",
        use_container_width=True
    ):

        st.session_state.compare_products = []
        st.rerun()


# ==========================================
# ABOUT PROJECT
# ==========================================

def render_about():

    st.markdown("## About Our Project")

    st.write(
        """
        AI-Based E-Commerce Product Recommendation Assistant
        is an intelligent shopping application designed to help
        users discover suitable electronics using natural-language
        requirements and product recommendation techniques.
        """
    )

    st.markdown("### Technology Stack")

    st.markdown(
        """
        - Python
        - Streamlit
        - Hugging Face
        - MongoDB Atlas
        - Scikit-learn
        - Pandas
        """
    )


# ==========================================
# MAIN UI ROUTER
# ==========================================

def render_app():

    page, category, max_price, brand = render_sidebar()

    if page == "Home":
        render_dashboard(category, max_price, brand)

    elif page == "Chat Assistant":
        render_chat()

    elif page == "Browse Products":
        render_catalog(category, max_price, brand)

    elif page == "Compare Products":
        render_comparison()

    elif page == "About Project":
        render_about()

    st.divider()

    st.markdown(
        '<div class="footer-text">'
        'AI E-Commerce Assistant • Built with Python and Streamlit'
        '</div>',
        unsafe_allow_html=True
    )
