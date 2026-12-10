import base64
import streamlit as st


# ==========================================
# HELPERS
# ==========================================

def html(block: str):
    """Render HTML safely: Streamlit's markdown treats 4-space indents as code,
    so we strip leading whitespace and blank lines first."""
    cleaned = "\n".join(l.strip() for l in block.splitlines() if l.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


def laptop_image(label, c1, c2, base="#9AA3B5"):
    """Original laptop illustration (inline SVG data-URI).
    No hotlinking, no copyright issues, never breaks offline."""
    svg = f"""
    <svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 300 190'>
      <defs>
        <linearGradient id='g' x1='0' y1='0' x2='1' y2='1'>
          <stop offset='0' stop-color='{c1}'/><stop offset='1' stop-color='{c2}'/>
        </linearGradient>
        <linearGradient id='b' x1='0' y1='0' x2='0' y2='1'>
          <stop offset='0' stop-color='#C9CFDB'/><stop offset='1' stop-color='{base}'/>
        </linearGradient>
      </defs>
      <ellipse cx='150' cy='176' rx='125' ry='7' fill='#000' opacity='.12'/>
      <rect x='55' y='14' width='190' height='122' rx='8' fill='#1B1F2B'/>
      <rect x='61' y='20' width='178' height='110' rx='3' fill='url(#g)'/>
      <text x='150' y='82' text-anchor='middle' font-family='Arial' font-weight='800'
            font-size='24' fill='#fff'>{label}</text>
      <path d='M30 142 H270 L286 164 Q288 170 280 170 H20 Q12 170 14 164 Z' fill='url(#b)'/>
      <rect x='120' y='142' width='60' height='5' rx='2.5' fill='#7C8497' opacity='.6'/>
    </svg>"""
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


HERO_ART = (
    "<svg viewBox='0 0 330 120' xmlns='http://www.w3.org/2000/svg'>"
    "<rect x='60' y='22' width='120' height='76' rx='6' fill='#3A4660'/>"
    "<rect x='65' y='27' width='110' height='66' rx='3' fill='#8FB4FF'/>"
    "<path d='M42 100 H198 L206 112 H34 Z' fill='#C5CBD8'/>"
    "<path d='M215 70 a28 28 0 0 1 56 0' fill='none' stroke='#2F6BFF' stroke-width='9'/>"
    "<rect x='208' y='66' width='14' height='26' rx='6' fill='#2F6BFF'/>"
    "<rect x='264' y='66' width='14' height='26' rx='6' fill='#2F6BFF'/>"
    "<rect x='285' y='38' width='36' height='70' rx='7' fill='#23306B'/>"
    "<rect x='289' y='44' width='28' height='56' rx='3' fill='#4A6BD8'/>"
    "<polygon points='200,112 220,100 240,112 220,122' fill='#5C9BFF' opacity='.8'/>"
    "</svg>"
)


# ==========================================
# SAMPLE PRODUCT DATA
# Temporary data until MongoDB integration
# ==========================================

SAMPLE_PRODUCTS = [
    {
        "id": 1, "name": "Lenovo IdeaPad Slim 5", "brand": "Lenovo", "category": "Laptop",
        "price": 57990, "rating": 4.5, "reviews": "12k", "tag": "Best Value",
        "description": "Balanced performance for programming and everyday work.",
        "specs": "16GB RAM • 512GB SSD • Ryzen 7",
        "ram": "16 GB", "storage": "512 GB SSD", "cpu": "Ryzen 7", "battery": "Up to 10 hrs",
        "features": ["16 GB RAM, 512 GB SSD", "AMD Ryzen 7", "Good battery life"],
        "image": laptop_image("Lenovo", "#E8203A", "#4B1D8F"),
    },
    {
        "id": 2, "name": "HP Pavilion 15", "brand": "HP", "category": "Laptop",
        "price": 54990, "rating": 4.3, "reviews": "8k", "tag": "",
        "description": "A versatile laptop for productivity and students.",
        "specs": "16GB RAM • 512GB SSD • Intel Core i5",
        "ram": "16 GB", "storage": "512 GB SSD", "cpu": "Intel i5", "battery": "Up to 9 hrs",
        "features": ["16 GB RAM, 512 GB SSD", "Intel i5 13th Gen", "Slim & lightweight"],
        "image": laptop_image("hp", "#1E90FF", "#0B3D91"),
    },
    {
        "id": 3, "name": "Dell Inspiron 15", "brand": "Dell", "category": "Laptop",
        "price": 59990, "rating": 4.4, "reviews": "7k", "tag": "",
        "description": "Reliable everyday laptop for work and study.",
        "specs": "16GB RAM • 512GB SSD • Intel Core i5",
        "ram": "16 GB", "storage": "512 GB SSD", "cpu": "Intel i5", "battery": "Up to 8 hrs",
        "features": ["16 GB RAM, 512 GB SSD", "Intel i5 13th Gen", "Reliable performance"],
        "image": laptop_image("DELL", "#0A84D6", "#06306B"),
    },
]


# ==========================================
# SIDEBAR
# ==========================================

def render_sidebar():
    with st.sidebar:
        html("""
        <div class="brand">
          <div class="logo">🛍️</div>
          <div class="bh">AI E-Commerce</div>
          <div class="sub">Product Recommendation Assistant</div>
          <div class="tag">Smarter Shopping. Powered by AI.</div>
        </div>
        """)
        st.write("")

        page = st.radio(
            "NAVIGATION",
            ["🏠  Home", "💬  Chat Assistant", "▦  Browse Products",
             "⚖️  Compare Products", "ℹ️  About"],
            key="page_radio",
            label_visibility="collapsed",
        )
        page = {
            "🏠  Home": "Home", "💬  Chat Assistant": "Chat Assistant",
            "▦  Browse Products": "Browse Products",
            "⚖️  Compare Products": "Compare Products", "ℹ️  About": "About Project",
        }[page]

        st.divider()
        html('<div class="side-title">Filters</div>')

        category = st.selectbox("Category", ["All", "Laptop", "Smartphone", "Headphones"])
        max_price = st.slider("Price Range (₹)", 1000, 150000, 100000, step=1000)
        brand = st.selectbox("Brand", ["All", "Lenovo", "HP", "Dell", "Samsung", "Apple"])
        st.button("Apply Filters", use_container_width=True, type="primary")

        st.write("")
        html('<div class="status-warn">🟡 MongoDB: not connected yet</div>')
        html('<div class="status-warn">🟡 AI: coming soon</div>')

    return page, category, max_price, brand


# ==========================================
# HEADER / HERO
# ==========================================

def render_header():
    html(f"""
    <div class="topbar">
      <div class="hero">
        <div class="ttl">
          <div class="spark">✨</div>
          <div>
            <div class="hh">Your AI Shopping Assistant</div>
            <div class="hp">Tell me what you're looking for, and I'll find the best products for you!</div>
          </div>
        </div>
        {HERO_ART}
      </div>
    </div>
    """)


# ==========================================
# PRODUCT CARD
# ==========================================

def card_html(p):
    badge = f'<span class="badge-bv">{p["tag"]}</span>' if p.get("tag") else ""
    lis = "".join(f"<li>{f}</li>" for f in p["features"])
    return f"""
    <div class="pcard">
      <img src="{p['image']}" alt="{p['name']}">
      <h4>{p['name']}</h4>
      <div class="price">₹{p['price']:,}{badge}</div>
      <div class="rate"><b>★</b> {p['rating']} ({p['reviews']} reviews)</div>
      <ul>{lis}</ul>
      <div class="viewbtn">View Details →</div>
    </div>"""


def render_product_card(product):
    html(card_html(product))

    if st.button("Add to Comparison", key=f"compare_{product['id']}",
                 use_container_width=True, type="secondary"):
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
        products = [p for p in products if p["category"] == category]
    if brand != "All":
        products = [p for p in products if p["brand"] == brand]
    return [p for p in products if p["price"] <= max_price]


# ==========================================
# HOME DASHBOARD (matches the reference image)
# ==========================================

def compare_panel_html(products):
    heads = "".join(
        f"<th>{p['name']}<img src='{p['image']}'><span class='p'>₹{p['price']:,}</span></th>"
        for p in products
    )
    rows = [("RAM", "ram"), ("Storage", "storage"), ("Processor", "cpu"),
            ("Battery Life", "battery")]
    body = "".join(
        f"<tr><td>{label}</td>" + "".join(f"<td>{p[key]}</td>" for p in products) + "</tr>"
        for label, key in rows
    )
    body += "<tr><td>Rating</td>" + "".join(
        f"<td>{p['rating']} <span class='star'>★</span></td>" for p in products) + "</tr>"
    return f"""
    <div class="cmp">
      <div class="ch"><span>⚖️ Compare Products</span><i>✕</i></div>
      <table><thead><tr><th style="border:none"></th>{heads}</tr></thead>
      <tbody>{body}</tbody></table>
    </div>"""


def go_to(page_label, prompt=None):
    st.session_state.page_radio = page_label
    if prompt:
        st.session_state.pending_prompt = prompt


def render_bottom_strip():
    html("""
    <div class="strip">
      <div class="scard">
        <h4>🎯 Project Overview</h4>
        <p>A smart, AI-powered shopping assistant that helps you find the best products
        based on your needs and budget.</p>
        <span class="chip">Zero-Cost Solution</span>
      </div>
      <div class="scard">
        <h4>Architecture (Single File - app.py)</h4>
        <div class="arch">
          <div><span class="n">👤</span>User</div><span class="a">→</span>
          <div><span class="n">🎈</span><b>Streamlit</b><br>UI</div><span class="a">→</span>
          <div><span class="n">🤗</span><b>Hugging Face</b><small>(LLM)</small></div><span class="a">→</span>
          <div><span class="n">🍃</span><b>MongoDB</b><small>(Product Data)</small></div>
        </div>
        <div class="okline">✅ Everything in one file for simplicity!</div>
      </div>
      <div class="scard pcwrap">
        <h4>Pros and Cons of Using a Single File with LLM</h4>
        <div class="pc">
          <div><b class="g">☑ Pros</b></div><div><b class="r">✕ Cons</b></div>
          <div>✓ Simple and easy to deploy</div><div>✕ Harder to maintain</div>
          <div>✓ No complex file structure</div><div>✕ Less modular</div>
          <div>✓ Quick to build and demo</div><div>✕ May become large</div>
        </div>
      </div>
    </div>
    """)


def render_dashboard(category, max_price, brand):
    render_header()

    products = get_filtered_products(category, max_price, brand)
    left, right = st.columns([2.7, 1.15], gap="medium")

    with left:
        html("""
        <div class="msg"><div class="avatar">👤</div>
          <div class="bubble">I need a laptop under ₹60,000 for programming, with at least 16 GB RAM.</div>
        </div>""")

        with st.container(key="assistant_block"):
            html("""
            <div class="msg"><div class="avatar">🤖</div>
              <div class="bubble plain">Great! Here are the top laptops that match your requirements:</div>
            </div>""")
            if not products:
                st.warning("No products match your current filters.")
            else:
                cols = st.columns(3)
                for i, p in enumerate(products[:3]):
                    with cols[i]:
                        html(card_html(p))
                        if st.button("Add to Comparison", key=f"home_cmp_{p['id']}",
                                     use_container_width=True, type="secondary"):
                            sel = st.session_state.get("compare_products", [])
                            if p["id"] not in sel and len(sel) < 3:
                                sel.append(p["id"])
                                st.session_state.compare_products = sel
                                st.rerun()
            html("""
            <div class="why"><div class="ok">✓</div><div>
              <b>Why these?</b>
              <span>These laptops fit your budget, have 16 GB RAM, and are great for programming.</span>
            </div></div>""")

    with right:
        ids = st.session_state.get("compare_products", [])
        shown = [p for p in SAMPLE_PRODUCTS if p["id"] in ids] or SAMPLE_PRODUCTS[:2]
        html(compare_panel_html(shown))
        st.button("View Full Comparison  →", use_container_width=True,
                  key="full_cmp", on_click=go_to, args=("⚖️  Compare Products",))

    st.chat_input(
        "Ask anything... (e.g. 'Compare these laptops' or 'Show me budget options')",
        key="home_chat",
        on_submit=lambda: go_to("💬  Chat Assistant", st.session_state.get("home_chat")),
    )



# ==========================================
# CHAT ASSISTANT
# ==========================================

def render_chat():
    html('<div class="section-heading" style="margin-top:0">✨ AI Shopping Assistant</div>')
    st.caption("Tell us what you need. We'll help you find products that match your requirements.")
    st.divider()

    if "messages" not in st.session_state:
        st.session_state.messages = [{
            "role": "assistant",
            "content": ("Hello! 👋 Welcome to ShopMate AI. I'm here to help you find the "
                        "right product. What are you shopping for today?"),
        }]

    st.markdown("### Try asking")
    suggestions = ["Laptop under ₹60,000 for programming",
                   "Best laptop for students", "Smartphone under ₹25,000"]
    columns = st.columns(3)
    for index, suggestion in enumerate(suggestions):
        with columns[index]:
            if st.button(suggestion, key=f"suggestion_{index}",
                         use_container_width=True, type="secondary"):
                st.session_state.pending_prompt = suggestion
                st.rerun()

    st.divider()

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    prompt = st.chat_input("Describe the product you're looking for...")
    if "pending_prompt" in st.session_state:
        prompt = st.session_state.pop("pending_prompt")

    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        response = (
            f"I received your request: **{prompt}**\n\n"
            "I'm currently running in demo mode. Once we connect our AI and "
            "recommendation engine, I'll analyse your requirements and suggest "
            "matching products from our catalogue."
        )
        st.session_state.messages.append({"role": "assistant", "content": response})
        st.rerun()


# ==========================================
# PRODUCT CATALOG
# ==========================================

def render_catalog(category, max_price, brand):
    html('<div class="section-heading" style="margin-top:0">🛍️ Explore Products</div>')
    st.caption("Discover products and find the right match for your needs.")
    st.divider()

    search_query = st.text_input("🔍 Search products",
                                 placeholder="Search laptops, smartphones, brands...")
    sort_option = st.selectbox("Sort products by", [
        "Recommended", "Price: Low to High", "Price: High to Low", "Rating: High to Low"])

    products = get_filtered_products(category, max_price, brand)

    if search_query:
        q = search_query.lower().strip()
        products = [p for p in products if any(
            q in p[k].lower() for k in ("name", "brand", "category", "description", "specs"))]

    if sort_option == "Price: Low to High":
        products.sort(key=lambda p: p["price"])
    elif sort_option == "Price: High to Low":
        products.sort(key=lambda p: p["price"], reverse=True)
    elif sort_option == "Rating: High to Low":
        products.sort(key=lambda p: p["rating"], reverse=True)

    st.divider()
    st.markdown(f"**{len(products)} products found**")

    if not products:
        st.info("No products found. Try changing your search or adjusting the filters.")
        return

    columns = st.columns(3)
    for index, product in enumerate(products):
        with columns[index % 3]:
            render_product_card(product)
            with st.expander("View product details"):
                st.write(f"**Brand:** {product['brand']}")
                st.write(f"**Category:** {product['category']}")
                st.write(f"**Price:** ₹{product['price']:,}")
                st.write(f"**Specifications:** {product['specs']}")
                st.write(f"**Rating:** ⭐ {product['rating']} / 5")
                st.write(product["description"])


# ==========================================
# PRODUCT COMPARISON
# ==========================================

def render_comparison():
    html('<div class="section-heading" style="margin-top:0">⚖️ Product Comparison</div>')
    st.caption("Compare products side by side to make a smarter decision.")
    st.divider()

    selected_ids = st.session_state.get("compare_products", [])
    selected = [p for p in SAMPLE_PRODUCTS if p["id"] in selected_ids]

    if not selected:
        st.info("No products selected yet. Visit Home or Browse Products and click "
                "'Add to Comparison'.")
        return

    st.markdown(f"### Comparing {len(selected)} product(s)")
    lowest = min(p["price"] for p in selected)

    columns = st.columns(len(selected))
    for i, p in enumerate(selected):
        with columns[i]:
            html(card_html(p))
            if p["price"] == lowest:
                st.success("Lowest price")
            if st.button("Remove product", key=f"remove_compare_{p['id']}",
                         use_container_width=True, type="secondary"):
                st.session_state.compare_products = [
                    x for x in st.session_state.compare_products if x != p["id"]]
                st.rerun()

    st.divider()
    rows = [("Price", lambda p: f"₹{p['price']:,}"), ("Brand", lambda p: p["brand"]),
            ("Category", lambda p: p["category"]), ("Specifications", lambda p: p["specs"]),
            ("Battery", lambda p: p["battery"]), ("Rating", lambda p: f"⭐ {p['rating']} / 5"),
            ("Description", lambda p: p["description"])]
    table = []
    for label, get in rows:
        row = {"Specification": label}
        for p in selected:
            row[p["name"]] = get(p)
        table.append(row)

    st.markdown("### Detailed Comparison")
    st.dataframe(table, use_container_width=True, hide_index=True)
    st.divider()
    if st.button("🗑️ Clear all products", use_container_width=True):
        st.session_state.compare_products = []
        st.rerun()


# ==========================================
# ABOUT PROJECT
# ==========================================

def render_about():
    html('<div class="section-heading" style="margin-top:0">About Our Project</div>')
    st.write("AI-Based E-Commerce Product Recommendation Assistant is an intelligent "
             "shopping application that helps users discover suitable electronics using "
             "natural-language requirements and product recommendation techniques.")
    st.markdown("### Technology Stack")
    st.markdown("- Python\n- Streamlit\n- Hugging Face\n- MongoDB Atlas\n- Scikit-learn\n- Pandas")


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

    html('<div class="footer-text">AI E-Commerce Assistant • Built with Python and Streamlit</div>')
