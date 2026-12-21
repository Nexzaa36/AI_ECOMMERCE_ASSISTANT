import base64
import html as html_lib
import json
import re
import time

import pandas as pd
import streamlit as st

from llm_service import GroqLLMService
from product_service import get_product_service


# ==========================================
# CATEGORY & DISPLAY CONFIGURATION
# ==========================================

CATEGORY_META = [
    ("Laptop", "Laptops"),
    ("Smartphone", "Smartphones"),
    ("Headphones", "Headphones"),
    ("Earbuds", "Earbuds"),
]

CATEGORY_LABELS = dict(CATEGORY_META)
BUDGET_PRESETS = [15000, 30000, 50000, 70000, 100000, 150000]
DEFAULT_GRID_PAGE_SIZE = 12


def _category_label(cat: str) -> str:
    """Return user-facing plural label for a product_service category key."""
    return CATEGORY_LABELS.get(cat, cat or "All Categories")


# ==========================================
# SERVICES (CACHED)
# ==========================================

@st.cache_resource
def load_product_service():
    """Load and cache the local ProductService (300 products + TF-IDF)."""
    return get_product_service()


@st.cache_resource
def load_llm_service():
    """Load and cache the Groq LLM service."""
    return GroqLLMService()


def _html(block: str):
    """Render trusted HTML markup inside Streamlit without Markdown code-block indentation."""
    cleaned = "\n".join(line.strip() for line in block.splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


# ==========================================
# PRODUCT VALUE, SPECS & PRICE HELPERS
# ==========================================

def _clean_product_value(value) -> str:
    """Safely convert any catalogue field to a clean display string."""
    if value is None:
        return ""
    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass
    text = str(value).strip()
    if text.lower() in ("", "nan", "none", "null"):
        return ""
    return text


def _parse_specs_dict(product: dict) -> dict:
    """Parse the JSON `specs` column from products.csv safely."""
    raw = product.get("specs")
    if isinstance(raw, dict):
        return raw
    text = _clean_product_value(raw)
    if not text:
        return {}
    try:
        parsed = json.loads(text)
        return parsed if isinstance(parsed, dict) else {}
    except (json.JSONDecodeError, TypeError):
        return {}


def _get_product_price_number(product: dict):
    """Return numeric INR price for filtering/sorting, or None if unavailable."""
    for key in ("matched_price_inr", "price_inr", "historical_price_inr"):
        value = product.get(key)
        if value is None:
            continue
        try:
            num = float(value)
            if num == num and num > 0 and num != float("inf"):
                return num
        except (TypeError, ValueError, OverflowError):
            continue
    return None


def _format_product_price(product: dict):
    """Return formatted INR price string and honest price status label."""
    price_type = _clean_product_value(product.get("price_type")).lower()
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

    if price is None:
        return "Price unavailable", "Price not verified"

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

    formatted = f"₹{numeric_price:,.0f}"
    if price_type == "verified_current":
        return formatted, "Verified current price"
    if price_type == "historical":
        return formatted, "Historical dataset price — not live"
    if price_type == "catalogue":
        return formatted, "Catalogue price — not live verified"
    return "Price unavailable", "Price not verified"


def _get_product_rating(product: dict) -> float:
    """Return numeric product rating (0.0 if missing)."""
    value = product.get("rating")
    if value is None:
        return 0.0
    try:
        val = float(value)
        return val if val == val else 0.0
    except (TypeError, ValueError):
        return 0.0


def _get_product_reviews(product: dict) -> int:
    """Return integer review count (0 if missing)."""
    value = product.get("num_reviews")
    if value is None:
        return 0
    try:
        val = float(value)
        return int(val) if val == val else 0
    except (TypeError, ValueError):
        return 0


def _is_in_stock(product: dict) -> bool:
    """Return True unless explicitly marked out of stock."""
    val = product.get("in_stock")
    if isinstance(val, bool):
        return val
    text = _clean_product_value(val).lower()
    if text in ("false", "0", "no", "out of stock"):
        return False
    return True


def _get_card_specs(product: dict) -> list:
    """Return 4 category-specific (label, value) pairs from JSON specs or columns."""
    specs = _parse_specs_dict(product)
    cat = _clean_product_value(product.get("category"))

    if cat == "Laptop":
        cpu = _clean_product_value(specs.get("cpu") or product.get("processor")) or "—"
        mem = _clean_product_value(specs.get("memory_storage"))
        if not mem:
            ram = _clean_product_value(product.get("ram"))
            sto = _clean_product_value(product.get("storage"))
            mem = " / ".join(p for p in (ram, sto) if p) or "—"
        gpu = _clean_product_value(specs.get("gpu") or product.get("graphics")) or "—"
        disp = _clean_product_value(specs.get("display") or product.get("display")) or "—"
        return [("CPU", cpu), ("RAM / SSD", mem), ("GPU", gpu), ("Display", disp)]

    if cat == "Smartphone":
        proc = _clean_product_value(specs.get("processor") or product.get("processor")) or "—"
        cam = _clean_product_value(specs.get("camera")) or "—"
        bat_raw = specs.get("battery_mah")
        bat = f"{bat_raw}mAh" if _clean_product_value(bat_raw) else "—"
        ram_sto = _clean_product_value(specs.get("storage_ram"))
        if not ram_sto:
            sto = _clean_product_value(product.get("storage"))
            ram = _clean_product_value(product.get("ram"))
            ram_sto = " / ".join(p for p in (sto, ram) if p) or "—"
        return [
            ("Processor", proc),
            ("Camera", cam),
            ("Battery", bat),
            ("RAM / Storage", ram_sto),
        ]

    if cat == "Headphones":
        ff = _clean_product_value(specs.get("form_factor")) or "—"
        nc = _clean_product_value(specs.get("noise_control")) or "—"
        bat = _clean_product_value(specs.get("battery_life")) or "—"
        wt_raw = specs.get("weight_grams")
        wt = f"{wt_raw}g" if _clean_product_value(wt_raw) else "—"
        return [
            ("Form Factor", ff),
            ("Noise Control", nc),
            ("Battery", bat),
            ("Weight", wt),
        ]

    # Earbuds / Audio fallback
    ff = _clean_product_value(specs.get("form_factor")) or "—"
    bud_h = _clean_product_value(specs.get("bud_battery_hours"))
    case_h = _clean_product_value(specs.get("total_case_hours"))
    if bud_h and case_h:
        bat = f"{bud_h}h / {case_h}h"
    else:
        bat = _clean_product_value(specs.get("battery_life")) or "—"
    water = _clean_product_value(specs.get("water_resistance")) or "—"
    bt = _clean_product_value(specs.get("bluetooth") or specs.get("connectivity")) or "—"
    return [
        ("Form Factor", ff),
        ("Bud / Case", bat),
        ("Water Rating", water),
        ("Bluetooth", bt),
    ]


def _format_best_for(product: dict) -> str:
    """Format semicolon-separated best_for tags into a clean dot-separated line."""
    raw = _clean_product_value(product.get("best_for") or product.get("use_cases"))
    if not raw:
        return ""
    parts = [part.strip() for part in re.split(r"[;,]", raw) if part.strip()]
    return " · ".join(parts)


# ==========================================
# MONOCHROME STUDIO HARDWARE ILLUSTRATIONS
# ==========================================

def _studio_svg_data_uri(product: dict) -> str:
    """Return a monochrome studio hardware SVG as a base64 data URI."""
    cat = _clean_product_value(product.get("category"))
    brand_tag = html_lib.escape((_clean_product_value(product.get("brand")) or "Item")[:10])

    if cat == "Laptop":
        svg = (
            "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 220 124'>"
            "<ellipse cx='110' cy='113' rx='84' ry='5' fill='#000' opacity='.14'/>"
            "<rect x='34' y='10' width='152' height='88' rx='7' fill='#171717' stroke='#404040' stroke-width='1.5'/>"
            "<rect x='40' y='16' width='140' height='76' rx='3' fill='#262626'/>"
            "<rect x='52' y='30' width='54' height='5' rx='2.5' fill='#fff' opacity='.22'/>"
            "<rect x='52' y='40' width='84' height='4' rx='2' fill='#fff' opacity='.14'/>"
            f"<text x='110' y='76' text-anchor='middle' font-family='Inter,Arial,sans-serif' font-size='11' font-weight='600' fill='#F5F5F5'>{brand_tag}</text>"
            "<path d='M18 99 H202 L212 108 Q213 111 208 111 H12 Q7 111 8 108 Z' fill='#C4C4C8'/>"
            "<rect x='92' y='99' width='36' height='3.5' rx='1.75' fill='#737373'/>"
            "</svg>"
        )
    elif cat == "Smartphone":
        svg = (
            "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 160 124'>"
            "<ellipse cx='80' cy='116' rx='46' ry='4' fill='#000' opacity='.14'/>"
            "<rect x='34' y='14' width='46' height='94' rx='9' fill='#404040' stroke='#525252' stroke-width='1.2'/>"
            "<rect x='40' y='21' width='18' height='28' rx='5' fill='#171717'/>"
            "<circle cx='49' cy='28' r='3.6' fill='#262626' stroke='#737373' stroke-width='1.2'/>"
            "<circle cx='49' cy='39' r='3.6' fill='#262626' stroke='#737373' stroke-width='1.2'/>"
            "<rect x='70' y='8' width='52' height='104' rx='10' fill='#171717' stroke='#525252' stroke-width='1.5'/>"
            "<rect x='74' y='12' width='44' height='96' rx='7' fill='#2A2A2A'/>"
            f"<text x='96' y='64' text-anchor='middle' font-family='Inter,Arial,sans-serif' font-size='9.5' font-weight='600' fill='#FFFFFF'>{brand_tag}</text>"
            "<rect x='87' y='101' width='18' height='2.2' rx='1.1' fill='#fff' opacity='.45'/>"
            "</svg>"
        )
    elif cat == "Headphones":
        svg = (
            "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 180 124'>"
            "<ellipse cx='90' cy='114' rx='54' ry='4.5' fill='#000' opacity='.14'/>"
            "<path d='M44 68 C44 26, 136 26, 136 68' fill='none' stroke='#333' stroke-width='9' stroke-linecap='round'/>"
            "<rect x='31' y='62' width='24' height='42' rx='11' fill='#1C1C1C' stroke='#525252' stroke-width='1.5'/>"
            "<rect x='51' y='66' width='8' height='34' rx='4' fill='#525252'/>"
            "<rect x='125' y='62' width='24' height='42' rx='11' fill='#1C1C1C' stroke='#525252' stroke-width='1.5'/>"
            "<rect x='121' y='66' width='8' height='34' rx='4' fill='#525252'/>"
            f"<text x='90' y='96' text-anchor='middle' font-family='Inter,Arial,sans-serif' font-size='10' font-weight='600' fill='#737373'>{brand_tag}</text>"
            "</svg>"
        )
    else:
        svg = (
            "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 180 124'>"
            "<ellipse cx='90' cy='112' rx='52' ry='4.5' fill='#000' opacity='.14'/>"
            "<rect x='46' y='18' width='88' height='36' rx='16' fill='#E5E5E5' stroke='#CCC' stroke-width='1.5'/>"
            "<rect x='46' y='44' width='88' height='58' rx='18' fill='#F5F5F5' stroke='#CCC' stroke-width='1.5'/>"
            "<line x1='48' y1='54' x2='132' y2='54' stroke='#CCC' stroke-width='1.2'/>"
            "<circle cx='72' cy='54' r='10' fill='#1C1C1C'/>"
            "<rect x='69' y='60' width='6' height='18' rx='3' fill='#404040'/>"
            "<circle cx='108' cy='54' r='10' fill='#1C1C1C'/>"
            "<rect x='105' y='60' width='6' height='18' rx='3' fill='#404040'/>"
            f"<text x='90' y='39' text-anchor='middle' font-family='Inter,Arial,sans-serif' font-size='9.5' font-weight='600' fill='#525252'>{brand_tag}</text>"
            "</svg>"
        )

    encoded = base64.b64encode(svg.encode("utf-8")).decode("utf-8")
    return f"data:image/svg+xml;base64,{encoded}"


def _product_media_img_html(product: dict, height_px: int = 122) -> str:
    """Return <img> markup using real image_url if valid, else monochrome studio SVG."""
    name = html_lib.escape(_clean_product_value(product.get("name")) or "Product")
    image_url = _clean_product_value(product.get("image_url"))
    src = (
        html_lib.escape(image_url, quote=True)
        if image_url.startswith(("https://", "http://"))
        else _studio_svg_data_uri(product)
    )
    return (
        f'<img src="{src}" alt="{name}" '
        f'style="max-width:100%;max-height:{height_px}px;object-fit:contain;" />'
    )


# ==========================================
# SESSION STATE MANAGEMENT
# ==========================================

def _default_filters(category="All", max_budget=None, brands=None) -> dict:
    """Create a fresh filter state dictionary for a chat thread."""
    return {
        "category": category,
        "max_budget": max_budget,
        "brands": list(brands) if brands else [],
        "min_rating": 0.0,
        "in_stock_only": False,
        "sort_by": "relevance",
        "page_size": DEFAULT_GRID_PAGE_SIZE,
    }


def _new_chat_dict(chat_id: str, title: str = "New chat", category: str = "All") -> dict:
    """Create a fresh isolated chat session object."""
    return {
        "id": chat_id,
        "title": title,
        "category": category,
        "filters": _default_filters(category=category),
        "compare_ids": [],
        "last_inline_ids": [],
        "updated_at": time.time(),
        "messages": [],
    }


def _init_session_state():
    """Initialize all Streamlit session state keys cleanly on first load."""
    if "theme" not in st.session_state:
        st.session_state.theme = "light"

    if "chats" not in st.session_state:
        first_id = "chat-initial"
        st.session_state.chats = {first_id: _new_chat_dict(first_id)}
        st.session_state.active_chat_id = first_id

    if (
        "active_chat_id" not in st.session_state
        or st.session_state.active_chat_id not in st.session_state.chats
    ):
        st.session_state.active_chat_id = next(iter(st.session_state.chats))

    defaults = {
        "saved_ids": [],
        "panel_open": False,
        "panel_tab": "details",
        "panel_wide": False,
        "panel_product_id": None,
        "panel_details_mode": "single",
        "panel_from_saved": False,
        "expanded_details": set(),
        "expanded_saved": set(),
        "compare_diffs_only": False,
        "panel_qa": {},
        "show_about": False,
        "last_category": None,
        "last_budget": None,
        "last_min_budget": None,
        "last_brand": None,
        "last_recommendations": [],
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _get_active_chat() -> dict:
    """Return the currently active chat session dictionary."""
    return st.session_state.chats[st.session_state.active_chat_id]


def _sync_legacy_context_from_chat(chat: dict):
    """Keep legacy context keys aligned with the active chat for Groq prompts."""
    cat = chat["filters"]["category"]
    st.session_state.last_category = None if cat == "All" else cat
    st.session_state.last_budget = chat["filters"]["max_budget"]
    st.session_state.last_brand = (
        chat["filters"]["brands"][0] if len(chat["filters"]["brands"]) == 1 else None
    )
    st.session_state.last_recommendations = list(chat.get("last_inline_ids", []))


def _create_new_chat(category: str = "All", title: str = "New chat", open_grid: bool = False):
    """Create or reuse an empty chat, or start a fresh category session."""
    if not open_grid:
        for cid, existing in st.session_state.chats.items():
            if not existing["messages"]:
                st.session_state.active_chat_id = cid
                st.session_state.panel_product_id = None
                st.session_state.panel_details_mode = "single"
                st.session_state.panel_from_saved = False
                _sync_legacy_context_from_chat(existing)
                return

    new_id = f"chat-{int(time.time() * 1000)}"
    chat = _new_chat_dict(new_id, title=title, category=category)
    if open_grid:
        chat["messages"].append({"role": "assistant", "content": "", "show_grid": True})
    st.session_state.chats[new_id] = chat
    st.session_state.active_chat_id = new_id
    st.session_state.panel_open = False
    st.session_state.panel_product_id = None
    st.session_state.panel_details_mode = "single"
    st.session_state.panel_from_saved = False
    _sync_legacy_context_from_chat(chat)


def _switch_chat(chat_id: str):
    """Switch active thread while preserving all messages, filters, and comparisons."""
    if chat_id not in st.session_state.chats:
        return
    st.session_state.active_chat_id = chat_id
    chat = st.session_state.chats[chat_id]
    st.session_state.panel_product_id = None
    st.session_state.panel_details_mode = (
        "all" if len(chat["compare_ids"]) >= 2 else "single"
    )
    st.session_state.panel_from_saved = False
    _sync_legacy_context_from_chat(chat)


def _delete_chat(chat_id: str):
    """Delete a chat from Recent chats cleanly."""
    if chat_id not in st.session_state.chats:
        return
    del st.session_state.chats[chat_id]
    if not st.session_state.chats:
        _create_new_chat()
        return
    if st.session_state.active_chat_id == chat_id:
        next_id = sorted(
            st.session_state.chats.values(),
            key=lambda c: c.get("updated_at", 0),
            reverse=True,
        )[0]["id"]
        _switch_chat(next_id)


def _open_panel(tab: str, product_id: str | None = None, from_saved: bool = False):
    """Open the right-hand workspace panel on the requested tab."""
    chat = _get_active_chat()
    st.session_state.panel_open = True
    st.session_state.panel_tab = tab
    st.session_state.panel_from_saved = from_saved
    if product_id:
        st.session_state.panel_product_id = product_id
        st.session_state.panel_details_mode = "single"
    else:
        st.session_state.panel_product_id = None
        st.session_state.panel_details_mode = (
            "all" if tab == "details" and len(chat["compare_ids"]) >= 2 else "single"
        )


def _close_panel():
    """Close the right-hand workspace panel and clear any stale selected product."""
    st.session_state.panel_open = False
    st.session_state.panel_product_id = None
    st.session_state.panel_details_mode = "single"
    st.session_state.panel_from_saved = False


def _toggle_compare(product_id: str):
    """Add or remove a product in the active chat's unlimited Compare tray."""
    chat = _get_active_chat()
    if product_id in chat["compare_ids"]:
        chat["compare_ids"].remove(product_id)
        if st.session_state.panel_product_id == product_id and not st.session_state.panel_from_saved:
            st.session_state.panel_product_id = None
        if len(chat["compare_ids"]) < 2 and st.session_state.panel_details_mode == "all":
            st.session_state.panel_details_mode = "single"
    else:
        chat["compare_ids"].append(product_id)


def _toggle_save(product_id: str):
    """Toggle bookmark status for a product across all chats."""
    if product_id in st.session_state.saved_ids:
        st.session_state.saved_ids.remove(product_id)
        st.session_state.expanded_saved.discard(product_id)
        if st.session_state.panel_product_id == product_id and st.session_state.panel_from_saved:
            st.session_state.panel_product_id = None
            st.session_state.panel_from_saved = False
    else:
        st.session_state.saved_ids.append(product_id)


# ==========================================
# GROQ LLM HELPERS (GROUNDED)
# ==========================================

def generate_llm_response(prompt: str, system_instruction: str | None = None):
    """Generate a conversational response using Groq with recent chat context."""
    try:
        llm = load_llm_service()
        chat = _get_active_chat()
        messages = chat.get("messages", [])
        conversation_history = [
            {"role": m["role"], "content": m["content"]}
            for m in messages[:-1]
            if m.get("role") in ("user", "assistant") and m.get("content")
        ]
        return llm.generate_response(
            prompt=prompt,
            conversation_history=conversation_history[-8:],
            system_instruction=system_instruction,
        )
    except Exception as error:
        print(f"Groq LLM error: {type(error).__name__}: {error}")
        return None


def _prepare_products_for_llm(products: list) -> list:
    """Create a restricted JSON-serializable snapshot of real catalogue products."""
    llm_products = []
    for product in products:
        price, price_label = _format_product_price(product)
        llm_products.append({
            "product_id": _clean_product_value(product.get("product_id")),
            "name": _clean_product_value(product.get("name")),
            "brand": _clean_product_value(product.get("brand")),
            "category": _clean_product_value(product.get("category")),
            "price": price,
            "price_status": price_label,
            "rating": _get_product_rating(product),
            "num_reviews": _get_product_reviews(product),
            "in_stock": _is_in_stock(product),
            "specs": _parse_specs_dict(product),
            "best_for": _clean_product_value(product.get("best_for")),
            "description": _clean_product_value(product.get("description")),
        })
    return llm_products


def generate_product_qa_response(question: str, products: list) -> str:
    """Answer any product question strictly from the supplied catalogue records."""
    if not products:
        return "Pick a category or select a product first so I can answer directly from its catalogue specs."

    catalogue_data = _prepare_products_for_llm(products[:6])
    instruction = (
        "You are ShopMate AI, a grounded electronics shopping assistant. "
        "Answer the user's question using ONLY the supplied catalogue JSON. "
        "Be concise, direct, and honest. If the requested detail (such as "
        "chargers, bags, sleeves, or unlisted box contents) is not in the "
        "supplied data, explicitly state that it is not listed in the catalogue "
        "and advise verifying with the seller. Never invent specs, live prices, "
        "or availability."
    )
    request = (
        f"User question: {question}\n\n"
        f"Catalogue records:\n{json.dumps(catalogue_data, ensure_ascii=False)}"
    )
    answer = generate_llm_response(request, system_instruction=instruction)
    if answer:
        return answer

    # Deterministic fallback if Groq is unreachable
    q = question.lower()
    if re.search(r"\b(charger|adapter|bag|sleeve|box|include|included|warranty)\b", q):
        return (
            "**Not listed in the catalogue** — chargers, bags, and unlisted box "
            "contents are not tracked in `products.csv`. Verify with the seller before buying."
        )
    lines = []
    for p in products[:3]:
        price, _ = _format_product_price(p)
        lines.append(
            f"**{_clean_product_value(p.get('name'))}** ({price}, ★{_get_product_rating(p):.1f}): "
            f"{_clean_product_value(p.get('description'))}"
        )
    return "\n\n".join(lines)


def interpret_user_message(prompt: str):
    """Use Groq to classify intent and extract shopping requirements cleanly."""
    service = load_product_service()
    catalogue = service.get_products(limit=10000)
    categories = (
        sorted(catalogue["category"].dropna().astype(str).unique().tolist())
        if "category" in catalogue.columns
        else ["Laptop", "Smartphone", "Headphones", "Earbuds"]
    )
    brands = (
        sorted(catalogue["brand"].dropna().astype(str).unique().tolist())
        if "brand" in catalogue.columns
        else []
    )
    chat = _get_active_chat()
    context = {
        "active_category": None if chat["filters"]["category"] == "All" else chat["filters"]["category"],
        "active_budget_max_inr": chat["filters"]["max_budget"],
        "active_brands": chat["filters"]["brands"],
        "last_shown_product_ids": chat.get("last_inline_ids", []),
        "compared_product_ids": chat.get("compare_ids", []),
    }

    instruction = (
        "You are the intent and requirement parser for ShopMate AI. "
        "Return ONLY one valid JSON object with no markdown or extra prose. "
        "Tolerate user spelling mistakes (e.g. 'compaire'/'cmpra' -> comparison, 'lptop' -> Laptop). "
        "Valid intent values: shopping, comparison, product_qa, general, greeting, clarification. "
        "Output keys: intent, category, brand, min_budget_inr, max_budget_inr, "
        "requested_count, sort_preference, is_follow_up, search_query. "
        "Use 'product_qa' when the user asks a factual or follow-up question about "
        "products in the current category/results (e.g. 'is the charger included?', "
        "'which one has the best battery life?', 'tell me about HP Victus'). "
        "Use 'comparison' when the user asks to compare products. "
        "sort_preference must be one of: relevance, price_asc, price_desc, rating_desc. "
        "If the user mentions 'low price', 'cheapest', 'low budget', or 'affordable', "
        "set sort_preference to 'price_asc'. If they mention 'expensive' or 'high price', "
        "set 'price_desc'. If they ask for 'best' or 'top rated', set 'rating_desc'. "
        "category must be one of the supplied categories or null. "
        "brand must be an exact supplied brand or null. "
        "requested_count must be an integer 1..10 or null. "
        "General non-shopping questions (e.g. 'what is photosynthesis') must be 'general'."
    )
    request = (
        f"Available categories: {json.dumps(categories)}\n"
        f"Available brands: {json.dumps(brands)}\n"
        f"Current shopping context: {json.dumps(context)}\n"
        f"Current user message: {prompt}\n\n"
        "Return the JSON object now."
    )
    raw = generate_llm_response(request, system_instruction=instruction)
    if not raw:
        return None

    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.IGNORECASE)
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

    allowed_intents = {
        "shopping", "comparison", "product_qa", "general", "greeting", "clarification"
    }
    intent = str(data.get("intent", "general")).lower().strip()
    data["intent"] = intent if intent in allowed_intents else "general"

    cat_lookup = {str(v).casefold(): v for v in categories}
    cat_val = data.get("category")
    data["category"] = cat_lookup.get(str(cat_val).casefold()) if cat_val else None

    brand_lookup = {str(v).casefold(): v for v in brands}
    brand_val = data.get("brand")
    data["brand"] = brand_lookup.get(str(brand_val).casefold()) if brand_val else None

    for key in ("min_budget_inr", "max_budget_inr"):
        try:
            val = data.get(key)
            num = float(val) if val is not None else None
            data[key] = num if (num is not None and num > 0) else None
        except (TypeError, ValueError):
            data[key] = None

    try:
        cnt = data.get("requested_count")
        data["requested_count"] = max(1, min(int(cnt), 10)) if cnt is not None else None
    except (TypeError, ValueError):
        data["requested_count"] = None

    sort_pref = str(data.get("sort_preference", "relevance")).lower().strip()
    if sort_pref not in ("relevance", "price_asc", "price_desc", "rating_desc"):
        sort_pref = "relevance"
    data["sort_preference"] = sort_pref
    data["is_follow_up"] = bool(data.get("is_follow_up", False))
    data["search_query"] = str(data.get("search_query") or prompt).strip()
    return data


# ==========================================
# CATALOGUE FILTERING & SORTING
# ==========================================

def _get_filtered_catalogue(filters: dict) -> list:
    """Filter and sort products from ProductService according to toolbar filters."""
    service = load_product_service()
    cat = None if filters["category"] == "All" else filters["category"]
    df = service.get_products(category=cat, limit=10000)
    if df.empty:
        return []

    records = df.to_dict(orient="records")
    filtered = []
    for p in records:
        price = _get_product_price_number(p)
        if filters["max_budget"] is not None:
            if price is None or price > filters["max_budget"]:
                continue
        if filters["brands"]:
            if _clean_product_value(p.get("brand")) not in filters["brands"]:
                continue
        if filters["min_rating"] > 0:
            if _get_product_rating(p) < filters["min_rating"]:
                continue
        if filters["in_stock_only"] and not _is_in_stock(p):
            continue
        filtered.append(p)

    sort_by = filters.get("sort_by", "relevance")
    if sort_by == "price_asc":
        filtered.sort(
            key=lambda p: (
                not _is_in_stock(p),
                _get_product_price_number(p) or float("inf"),
                -_get_product_rating(p),
            )
        )
    elif sort_by == "price_desc":
        filtered.sort(
            key=lambda p: (
                not _is_in_stock(p),
                -(_get_product_price_number(p) or 0.0),
                -_get_product_rating(p),
            )
        )
    elif sort_by == "rating_desc":
        filtered.sort(
            key=lambda p: (
                not _is_in_stock(p),
                -_get_product_rating(p),
                -_get_product_reviews(p),
            )
        )

    return filtered


def _get_top_pick_id(products: list):
    """Return product_id of the highest-rated in-stock product in the list."""
    in_stock = [p for p in products if _is_in_stock(p)]
    if not in_stock:
        return None
    best = max(in_stock, key=lambda p: (_get_product_rating(p), _get_product_reviews(p)))
    return _clean_product_value(best.get("product_id"))


def _sort_products_by_preference(products: list, sort_pref: str) -> list:
    """Sort candidate products by price or rating while prioritizing in-stock items."""
    if sort_pref == "price_asc":
        return sorted(
            products,
            key=lambda p: (
                not _is_in_stock(p),
                _get_product_price_number(p) or float("inf"),
                -_get_product_rating(p),
            ),
        )
    if sort_pref == "price_desc":
        return sorted(
            products,
            key=lambda p: (
                not _is_in_stock(p),
                -(_get_product_price_number(p) or 0.0),
                -_get_product_rating(p),
            ),
        )
    return sorted(
        products,
        key=lambda p: (
            not _is_in_stock(p),
            -_get_product_rating(p),
            -_get_product_reviews(p),
        ),
    )


def _find_named_products(prompt: str, active_category: str = "All") -> list:
    """Match explicit product names mentioned in the user's message."""
    service = load_product_service()
    cat = None if active_category == "All" else active_category
    df = service.get_products(category=cat, limit=10000)
    q = prompt.lower()
    matches = []
    for rec in df.to_dict(orient="records"):
        full_name = _clean_product_value(rec.get("name")).lower()
        base_name = full_name.split("(")[0].strip()
        if full_name and (full_name in q or (len(base_name) >= 5 and base_name in q)):
            matches.append(rec)
    return matches


# ==========================================
# DYNAMIC MONOCHROME THEME INJECTION
# ==========================================

def _inject_theme_tokens():
    """Inject Light or Dark ChatGPT monochrome CSS tokens for the active theme."""
    if st.session_state.theme == "dark":
        tokens = """
        :root {
          --canvas: #212121;
          --sidebar: #171717;
          --sidebar-border: #333338;
          --surface: #262626;
          --surface-subtle: #2F2F2F;
          --surface-hover: #3A3A3A;
          --studio-bg: #1B1B1B;
          --border: #4A4A52;
          --card-border: #686872;
          --card-hover-border: #E4E4E7;
          --input-bg: #2F2F2F;
          --input-border: #787882;
          --text: #ECECEC;
          --text-secondary: #A1A1AA;
          --muted: #8E8E93;
          --primary-bg: #FFFFFF;
          --primary-text: #0D0D0D;
          --primary-hover: #E4E4E7;
          --star: #F59E0B;
          --in-stock: #4ADE80;
          --out-stock: #F87171;
          --out-stock-bg: rgba(248, 113, 113, 0.14);
          --out-stock-border: rgba(248, 113, 113, 0.35);
          --table-head: #1C1C1E;
        }
        """
    else:
        tokens = """
        :root {
          --canvas: #FFFFFF;
          --sidebar: #F9F9F9;
          --sidebar-border: #D4D4D8;
          --surface: #FFFFFF;
          --surface-subtle: #F4F4F4;
          --surface-hover: #EAEAEA;
          --studio-bg: #F6F6F6;
          --border: #C4C9D2;
          --card-border: #71717A;
          --card-hover-border: #0D0D0D;
          --input-bg: #FFFFFF;
          --input-border: #52525B;
          --text: #0D0D0D;
          --text-secondary: #525252;
          --muted: #6B7280;
          --primary-bg: #0D0D0D;
          --primary-text: #FFFFFF;
          --primary-hover: #2A2A2A;
          --star: #D97706;
          --in-stock: #15803D;
          --out-stock: #B91C1C;
          --out-stock-bg: #FEF2F2;
          --out-stock-border: #FECACA;
          --table-head: #F7F7F8;
        }
        """
    _html(f"<style>{tokens}</style>")


# ==========================================
# RENDER: PRODUCT CARD & COMPARISON TABLE
# ==========================================

def render_product_card(product: dict, key_prefix: str, top_pick_id: str | None = None):
    """Render a monochrome category-aware product card with native action buttons."""
    pid = _clean_product_value(product.get("product_id"))
    name = html_lib.escape(_clean_product_value(product.get("name")) or "Unnamed product")
    brand = html_lib.escape(_clean_product_value(product.get("brand")) or "Catalogue")
    price, _ = _format_product_price(product)
    rating = _get_product_rating(product)
    reviews = _get_product_reviews(product)
    in_stock = _is_in_stock(product)
    specs = _get_card_specs(product)
    best_for = html_lib.escape(_format_best_for(product))

    badge_html = ""
    if not in_stock:
        badge_html = '<span class="sm-badge sm-badge-out">Out of Stock</span>'
    elif top_pick_id and pid == top_pick_id:
        badge_html = '<span class="sm-badge sm-badge-top">Top Pick</span>'

    stock_dot_cls = "in" if in_stock else "out"
    stock_title = "In stock" if in_stock else "Out of stock"

    specs_html = "".join(
        f'<div class="sm-spec-tile">'
        f'<div class="sm-spec-k">{html_lib.escape(k)}</div>'
        f'<div class="sm-spec-v" title="{html_lib.escape(v)}">{html_lib.escape(v)}</div>'
        f"</div>"
        for k, v in specs
    )

    best_for_html = (
        f'<div class="sm-best-for"><strong>Best for:</strong> {best_for}</div>'
        if best_for
        else ""
    )

    with st.container(border=True):
        _html(f"""
        <div class="sm-card-inner">
          <div class="sm-card-media">
            {badge_html}
            <span class="sm-stock-dot {stock_dot_cls}" title="{stock_title}"></span>
            {_product_media_img_html(product, height_px=116)}
          </div>
          <div class="sm-card-brand">{brand}</div>
          <div class="sm-card-title" title="{name}">{name}</div>
          <div class="sm-card-price-row">
            <span class="sm-card-price">{html_lib.escape(price)}</span>
            <span class="sm-card-rating">
              <span class="sm-star">★ {rating:.1f}</span> ({reviews:,})
            </span>
          </div>
          <div class="sm-spec-grid">{specs_html}</div>
          {best_for_html}
        </div>
        """)

        chat = _get_active_chat()
        is_cmp = pid in chat["compare_ids"]
        is_saved = pid in st.session_state.saved_ids

        c1, c2, c3 = st.columns([1.05, 0.85, 1.1])
        with c1:
            if st.button(
                "✓ Comparing" if is_cmp else "Compare",
                key=f"cmp_{key_prefix}_{pid}",
                type="primary" if is_cmp else "secondary",
                use_container_width=True,
            ):
                _toggle_compare(pid)
                st.rerun()
        with c2:
            if st.button(
                "✓ Saved" if is_saved else "Save",
                key=f"sav_{key_prefix}_{pid}",
                type="primary" if is_saved else "secondary",
                use_container_width=True,
            ):
                _toggle_save(pid)
                st.rerun()
        with c3:
            if st.button(
                "Details / Ask",
                key=f"det_{key_prefix}_{pid}",
                use_container_width=True,
            ):
                _open_panel("details", product_id=pid, from_saved=False)
                st.rerun()


def render_comparison_table(products: list, diffs_only: bool = False):
    """Render a category-aware, label-keyed HTML comparison table."""
    if len(products) < 2:
        st.info("Select more than 1 product using **Compare** to view them side by side.")
        return

    spec_maps = {}
    ordered_labels = []
    for p in products:
        pid = _clean_product_value(p.get("product_id"))
        pairs = _get_card_specs(p)
        spec_maps[pid] = dict(pairs)
        for label, _ in pairs:
            if label not in ordered_labels:
                ordered_labels.append(label)

    categories = {_clean_product_value(p.get("category")) for p in products}
    is_mixed = len(categories) > 1

    valid_prices = [v for v in (_get_product_price_number(p) for p in products) if v is not None]
    min_price = min(valid_prices) if valid_prices else None
    max_rating = max((_get_product_rating(p) for p in products), default=0.0)

    rows = []
    if is_mixed:
        rows.append((
            "Category",
            [html_lib.escape(_category_label(_clean_product_value(p.get("category")))) for p in products],
            [_clean_product_value(p.get("category")) for p in products],
        ))

    price_cells = []
    price_raws = []
    for p in products:
        p_str, _ = _format_product_price(p)
        p_num = _get_product_price_number(p)
        tag = ' <span class="sm-win-dot" title="Lowest price">●</span>' if (min_price and p_num == min_price) else ""
        price_cells.append(f"<strong>{html_lib.escape(p_str)}</strong>{tag}")
        price_raws.append(p_str)
    rows.append(("Price", price_cells, price_raws))

    rating_cells = []
    rating_raws = []
    for p in products:
        r = _get_product_rating(p)
        rev = _get_product_reviews(p)
        tag = ' <span class="sm-win-dot" title="Highest rated">●</span>' if (max_rating > 0 and r == max_rating) else ""
        rating_cells.append(f'<span class="sm-star">★ {r:.1f}</span> ({rev:,}){tag}')
        rating_raws.append(f"{r:.1f}-{rev}")
    rows.append(("Rating", rating_cells, rating_raws))

    stock_cells = []
    stock_raws = []
    for p in products:
        ins = _is_in_stock(p)
        stock_cells.append(
            '<span class="sm-stock-in">In stock</span>'
            if ins
            else '<span class="sm-stock-out">Out of stock</span>'
        )
        stock_raws.append(str(ins))
    rows.append(("Stock", stock_cells, stock_raws))

    for label in ordered_labels:
        cells = []
        raws = []
        for p in products:
            pid = _clean_product_value(p.get("product_id"))
            val = spec_maps[pid].get(label, "—")
            cells.append(html_lib.escape(val))
            raws.append(val)
        rows.append((label, cells, raws))

    if diffs_only:
        rows = [row for row in rows if len(set(row[2])) > 1]

    headers_html = "".join(
        f'<th>{html_lib.escape(_clean_product_value(p.get("name")) or "Product")}</th>'
        for p in products
    )
    body_html = "".join(
        f'<tr><td class="sm-cmp-sticky">{html_lib.escape(label)}</td>'
        + "".join(f"<td>{cell}</td>" for cell in cells)
        + "</tr>"
        for label, cells, _ in rows
    )
    best_for_cells = "".join(
        f"<td>{html_lib.escape(_format_best_for(p) or '—')}</td>"
        for p in products
    )

    _html(f"""
    <div class="sm-cmp-wrap">
      <div class="sm-cmp-scroll">
        <table class="sm-cmp-table">
          <thead>
            <tr>
              <th class="sm-cmp-sticky">Attribute</th>
              {headers_html}
            </tr>
          </thead>
          <tbody>
            {body_html}
            <tr class="sm-cmp-best">
              <td class="sm-cmp-sticky">Best for</td>
              {best_for_cells}
            </tr>
          </tbody>
        </table>
      </div>
      <div class="sm-cmp-foot">Catalogue prices from products.csv — not live retailer prices.</div>
    </div>
    """)


# ==========================================
# RENDER: FILTER & SORT TOOLBAR
# ==========================================

def render_filter_toolbar(chat: dict, matched_count: int, total_in_category: int):
    """Render Flipkart/Amazon-style Filter & Sort controls above the product grid."""
    f = chat["filters"]
    service = load_product_service()
    cat_for_brands = None if f["category"] == "All" else f["category"]
    brand_df = service.get_products(category=cat_for_brands, limit=10000)
    available_brands = (
        sorted(brand_df["brand"].dropna().astype(str).unique().tolist())
        if "brand" in brand_df.columns
        else []
    )

    with st.container(border=True):
        c_cat, c_bud, c_stk, c_sort = st.columns([1.25, 1.25, 0.95, 1.35])

        cat_options = ["All"] + [k for k, _ in CATEGORY_META]
        with c_cat:
            new_cat = st.selectbox(
                "Category",
                options=cat_options,
                index=cat_options.index(f["category"]) if f["category"] in cat_options else 0,
                format_func=lambda c: "All Categories" if c == "All" else _category_label(c),
                key=f"flt_cat_{chat['id']}",
                label_visibility="collapsed",
            )
            if new_cat != f["category"]:
                if chat["title"] == "New chat" and chat["messages"]:
                    chat["title"] = (
                        _category_label(f["category"])
                        if f["category"] != "All"
                        else "Shopping session"
                    )
                chat["updated_at"] = time.time() - 1
                label = "All Categories" if new_cat == "All" else _category_label(new_cat)
                _create_new_chat(category=new_cat, title=label, open_grid=True)
                st.rerun()

        current_budget = int(f["max_budget"]) if f["max_budget"] is not None else None
        budget_opts = [None] + sorted(
            set(BUDGET_PRESETS + ([current_budget] if current_budget is not None else [])),
            key=lambda x: (x is not None, x or 0),
        )
        with c_bud:
            new_budget = st.selectbox(
                "Budget",
                options=budget_opts,
                index=budget_opts.index(current_budget) if current_budget in budget_opts else 0,
                format_func=lambda v: "Any Budget" if v is None else f"Under ₹{v:,}",
                key=f"flt_bud_{chat['id']}",
                label_visibility="collapsed",
            )
            if new_budget != f["max_budget"]:
                f["max_budget"] = new_budget
                f["page_size"] = DEFAULT_GRID_PAGE_SIZE
                chat["last_inline_ids"] = []
                _sync_legacy_context_from_chat(chat)
                st.rerun()

        with c_stk:
            new_stock = st.checkbox(
                "In-stock only",
                value=f["in_stock_only"],
                key=f"flt_stk_{chat['id']}",
            )
            if new_stock != f["in_stock_only"]:
                f["in_stock_only"] = new_stock
                chat["last_inline_ids"] = []
                st.rerun()

        sort_options = [
            ("relevance", "Sort: Relevance"),
            ("price_asc", "Price: Low to High"),
            ("price_desc", "Price: High to Low"),
            ("rating_desc", "Rating: High to Low"),
        ]
        sort_keys = [k for k, _ in sort_options]
        sort_labels = dict(sort_options)
        with c_sort:
            new_sort = st.selectbox(
                "Sort by",
                options=sort_keys,
                index=sort_keys.index(f["sort_by"]) if f["sort_by"] in sort_keys else 0,
                format_func=lambda k: sort_labels[k],
                key=f"flt_sort_{chat['id']}",
                label_visibility="collapsed",
            )
            if new_sort != f["sort_by"]:
                f["sort_by"] = new_sort
                chat["last_inline_ids"] = []
                st.rerun()

        active_extra = len(f["brands"]) + (1 if f["min_rating"] > 0 else 0)
        with st.expander(
            f"More filters{f' ({active_extra})' if active_extra else ''}",
            expanded=False,
        ):
            m1, m2, m3 = st.columns([1.4, 1.0, 1.0])
            with m1:
                valid_default_brands = [b for b in f["brands"] if b in available_brands]
                selected_brands = st.multiselect(
                    "Brand",
                    options=available_brands,
                    default=valid_default_brands,
                    key=f"flt_brands_{chat['id']}",
                )
                if selected_brands != f["brands"]:
                    f["brands"] = selected_brands
                    chat["last_inline_ids"] = []
                    st.rerun()

            with m2:
                rating_opts = [0.0, 4.0, 4.4, 4.6]
                new_rating = st.radio(
                    "Minimum rating",
                    options=rating_opts,
                    index=rating_opts.index(f["min_rating"]) if f["min_rating"] in rating_opts else 0,
                    format_func=lambda r: "Any" if r == 0.0 else f"{r:.1f}★+",
                    horizontal=True,
                    key=f"flt_rat_{chat['id']}",
                )
                if new_rating != f["min_rating"]:
                    f["min_rating"] = new_rating
                    chat["last_inline_ids"] = []
                    st.rerun()

            with m3:
                slider_val = st.slider(
                    "Max budget (₹)",
                    min_value=5000,
                    max_value=250000,
                    step=5000,
                    value=int(f["max_budget"]) if f["max_budget"] else 250000,
                    key=f"flt_sld_{chat['id']}",
                )
                mapped_budget = None if slider_val >= 250000 else slider_val
                if mapped_budget != f["max_budget"]:
                    f["max_budget"] = mapped_budget
                    chat["last_inline_ids"] = []
                    st.rerun()

        chips = []
        if f["category"] != "All":
            chips.append(_category_label(f["category"]))
        if f["max_budget"]:
            chips.append(f"Under ₹{int(f['max_budget']):,}")
        chips.extend(f["brands"])
        if f["min_rating"] > 0:
            chips.append(f"{f['min_rating']:.1f}★+")
        if f["in_stock_only"]:
            chips.append("In stock only")

        left_col, right_col = st.columns([3.2, 1.0])
        with left_col:
            chips_html = "".join(
                f'<span class="sm-chip">{html_lib.escape(c)}</span>' for c in chips
            )
            _html(
                f'<div class="sm-active-strip">'
                f'{chips_html or "<span class=sm-muted>No active filters</span>"}'
                f'<span class="sm-count">Showing <strong>{matched_count}</strong> of {total_in_category} products</span>'
                f"</div>"
            )
        with right_col:
            if len(chips) > (1 if f["category"] != "All" else 0):
                if st.button("Reset filters", key=f"flt_rst_{chat['id']}", use_container_width=True):
                    keep_cat = f["category"]
                    chat["filters"] = _default_filters(category=keep_cat)
                    chat["last_inline_ids"] = []
                    _sync_legacy_context_from_chat(chat)
                    st.rerun()


# ==========================================
# RENDER: RIGHT-HAND WORKSPACE PANEL
# ==========================================

def _render_detail_block(product: dict, compact: bool = False):
    """Render a single product's Details card with View more / View less toggle."""
    pid = _clean_product_value(product.get("product_id"))
    name = html_lib.escape(_clean_product_value(product.get("name")) or "Product")
    brand = html_lib.escape(_clean_product_value(product.get("brand")))
    cat_lbl = html_lib.escape(_category_label(_clean_product_value(product.get("category"))))
    price, _ = _format_product_price(product)
    rating = _get_product_rating(product)
    reviews = _get_product_reviews(product)
    in_stock = _is_in_stock(product)
    expanded = pid in st.session_state.expanded_details
    specs_dict = _parse_specs_dict(product)
    top3 = _get_card_specs(product)[:3]
    best_for = html_lib.escape(_format_best_for(product))
    desc = html_lib.escape(_clean_product_value(product.get("description")))

    with st.container(border=True):
        if compact:
            _html(f"""
            <div class="sm-saved-row">
              <div class="sm-saved-thumb">{_product_media_img_html(product, height_px=52)}</div>
              <div class="sm-saved-info">
                <div class="sm-card-brand">{brand} · {cat_lbl}</div>
                <div class="sm-panel-title">{name}</div>
                <div class="sm-panel-meta">
                  <strong>{html_lib.escape(price)}</strong>
                  <span><span class="sm-star">★ {rating:.1f}</span> ({reviews:,})</span>
                </div>
              </div>
            </div>
            """)
        else:
            stock_html = (
                '<span class="sm-stock-in">In stock</span>'
                if in_stock
                else '<span class="sm-stock-out">Out of stock</span>'
            )
            _html(f"""
            <div class="sm-card-media" style="height:138px;margin-bottom:10px;">
              {_product_media_img_html(product, height_px=112)}
            </div>
            <div class="sm-card-brand">{brand} · {cat_lbl}</div>
            <div class="sm-panel-title-lg">{name}</div>
            <div class="sm-panel-meta" style="margin:6px 0 10px;">
              <strong style="font-size:18px;">{html_lib.escape(price)}</strong>
              <span><span class="sm-star">★ {rating:.1f}</span> ({reviews:,}) · {stock_html}</span>
            </div>
            """)

            chat = _get_active_chat()
            is_cmp = pid in chat["compare_ids"]
            is_saved = pid in st.session_state.saved_ids
            b1, b2 = st.columns(2)
            with b1:
                if st.button(
                    "✓ Comparing" if is_cmp else "Add to Compare",
                    key=f"pdet_cmp_{pid}",
                    type="primary" if is_cmp else "secondary",
                    use_container_width=True,
                ):
                    _toggle_compare(pid)
                    st.rerun()
            with b2:
                if st.button(
                    "✓ Saved" if is_saved else "Save",
                    key=f"pdet_sav_{pid}",
                    type="primary" if is_saved else "secondary",
                    use_container_width=True,
                ):
                    _toggle_save(pid)
                    st.rerun()

        h1, h2 = st.columns([2.2, 1])
        with h1:
            st.caption("FULL SPECIFICATIONS" if expanded else "KEY HIGHLIGHTS")
        with h2:
            if st.button(
                "View less" if expanded else "View more",
                key=f"pdet_exp_{pid}",
                use_container_width=True,
            ):
                if expanded:
                    st.session_state.expanded_details.discard(pid)
                else:
                    st.session_state.expanded_details.add(pid)
                st.rerun()

        if expanded and specs_dict:
            rows_html = "".join(
                f'<div class="sm-kv-row"><span>{html_lib.escape(str(k).replace("_", " ").title())}</span>'
                f'<strong>{html_lib.escape(str(v))}</strong></div>'
                for k, v in specs_dict.items()
            )
            extra = f'<div class="sm-desc-text">{desc}</div>' if desc else ""
        else:
            rows_html = "".join(
                f'<div class="sm-kv-row"><span>{html_lib.escape(k)}</span>'
                f'<strong>{html_lib.escape(v)}</strong></div>'
                for k, v in top3
            )
            extra = ""

        bf_html = (
            f'<div class="sm-best-for" style="margin-top:8px;"><strong>Best for:</strong> {best_for}</div>'
            if best_for
            else ""
        )
        _html(f"{rows_html}{bf_html}{extra}")


def render_workspace_panel():
    """Render the right-hand Details & Ask / Compare / Saved workspace column."""
    service = load_product_service()
    chat = _get_active_chat()
    cmp_products = [
        p for pid in chat["compare_ids"] if (p := service.get_product_by_id(pid))
    ]
    saved_products = [
        p for pid in st.session_state.saved_ids if (p := service.get_product_by_id(pid))
    ]

    with st.container(border=True):
        t1, t2, t3, t_exp, t_cls = st.columns([1.3, 1.35, 1.15, 0.55, 0.55])
        with t1:
            if st.button(
                "Details & Ask",
                key="ptab_details",
                type="primary" if st.session_state.panel_tab == "details" else "secondary",
                use_container_width=True,
            ):
                st.session_state.panel_tab = "details"
                if len(cmp_products) >= 2 and not st.session_state.panel_product_id:
                    st.session_state.panel_details_mode = "all"
                st.rerun()
        with t2:
            if st.button(
                f"Compare ({len(cmp_products)})",
                key="ptab_compare",
                type="primary" if st.session_state.panel_tab == "compare" else "secondary",
                use_container_width=True,
            ):
                st.session_state.panel_tab = "compare"
                st.session_state.panel_from_saved = False
                st.rerun()
        with t3:
            if st.button(
                f"Saved ({len(saved_products)})",
                key="ptab_saved",
                type="primary" if st.session_state.panel_tab == "saved" else "secondary",
                use_container_width=True,
            ):
                st.session_state.panel_tab = "saved"
                st.session_state.panel_from_saved = False
                st.rerun()
        with t_exp:
            if st.button(
                "⤡" if st.session_state.panel_wide else "⤢",
                key="ptab_expand",
                help="Toggle Compact / Wide panel",
                use_container_width=True,
            ):
                st.session_state.panel_wide = not st.session_state.panel_wide
                st.rerun()
        with t_cls:
            if st.button("×", key="ptab_close", help="Close panel", use_container_width=True):
                _close_panel()
                st.rerun()

        st.divider()

        # TAB 1: DETAILS & ASK
        if st.session_state.panel_tab == "details":
            explicit_p = (
                service.get_product_by_id(st.session_state.panel_product_id)
                if st.session_state.panel_product_id
                else None
            )
            show_multi = len(cmp_products) >= 2 and (
                not explicit_p
                or st.session_state.panel_details_mode == "all"
                or _clean_product_value(explicit_p.get("product_id")) in chat["compare_ids"]
            )
            is_all_mode = show_multi and st.session_state.panel_details_mode == "all"

            if not explicit_p and len(cmp_products) < 2:
                st.caption(
                    "No product selected yet. Click **Details / Ask** on any product card "
                    "to inspect specs and ask questions, or compare more than 1 product."
                )
                return

            if st.session_state.panel_from_saved:
                if st.button("← Back to Saved", key="pdet_back_saved"):
                    st.session_state.panel_tab = "saved"
                    st.session_state.panel_from_saved = False
                    st.rerun()

            if show_multi:
                sw_cols = st.columns(min(len(cmp_products) + 1, 4))
                with sw_cols[0]:
                    if st.button(
                        f"All ({len(cmp_products)})",
                        key="psw_all",
                        type="primary" if is_all_mode else "secondary",
                        use_container_width=True,
                    ):
                        st.session_state.panel_details_mode = "all"
                        st.rerun()
                for idx, item in enumerate(cmp_products[:3]):
                    item_id = _clean_product_value(item.get("product_id"))
                    short = (_clean_product_value(item.get("name")).split("(")[0].strip())[:16]
                    focused_id = _clean_product_value(
                        (explicit_p or cmp_products[0]).get("product_id")
                    )
                    with sw_cols[idx + 1]:
                        if st.button(
                            short,
                            key=f"psw_{item_id}",
                            type="primary" if (not is_all_mode and focused_id == item_id) else "secondary",
                            use_container_width=True,
                        ):
                            st.session_state.panel_details_mode = "single"
                            st.session_state.panel_product_id = item_id
                            st.rerun()

            if is_all_mode:
                for item in cmp_products:
                    _render_detail_block(item, compact=True)
                qa_targets = cmp_products
                qa_key = f"cmp:{chat['id']}"
                qa_placeholder = f"Ask about these {len(cmp_products)} compared products..."
            else:
                focused = explicit_p or cmp_products[0]
                _render_detail_block(focused, compact=False)
                qa_targets = [focused]
                qa_key = f"prod:{_clean_product_value(focused.get('product_id'))}"
                qa_placeholder = (
                    f"Ask about {_clean_product_value(focused.get('name')).split('(')[0].strip()}..."
                )

            st.caption("In-the-box extras (charger, bag, sleeve) aren't tracked in products.csv.")

            history = st.session_state.panel_qa.get(qa_key, [])
            for entry in history:
                _html(
                    f'<div class="sm-qa-entry">'
                    f'<div class="sm-qa-q">{html_lib.escape(entry["q"])}</div>'
                    f'<div class="sm-qa-a">{html_lib.escape(entry["a"])}</div>'
                    f"</div>"
                )

            with st.form(key=f"panel_qa_form_{qa_key}", clear_on_submit=True):
                q_col, b_col = st.columns([3.5, 1])
                with q_col:
                    qa_input = st.text_input(
                        "Ask about this product",
                        placeholder=qa_placeholder,
                        label_visibility="collapsed",
                    )
                with b_col:
                    submitted = st.form_submit_button("Ask", type="primary", use_container_width=True)
                if submitted and qa_input.strip():
                    ans = generate_product_qa_response(qa_input.strip(), qa_targets)
                    st.session_state.panel_qa.setdefault(qa_key, []).append(
                        {"q": qa_input.strip(), "a": ans}
                    )
                    st.rerun()

        # TAB 2: COMPARE (UNLIMITED, > 1 RULE)
        elif st.session_state.panel_tab == "compare":
            if not cmp_products:
                st.caption("Select more than 1 product using **Compare** to view them side by side.")
                return

            c_left, c_right = st.columns([2, 1])
            with c_left:
                diffs = st.checkbox(
                    "Diffs only",
                    value=st.session_state.compare_diffs_only,
                    key="cmp_diffs_chk",
                )
                if diffs != st.session_state.compare_diffs_only:
                    st.session_state.compare_diffs_only = diffs
                    st.rerun()
            with c_right:
                if st.button("Clear all", key="cmp_clear_all", use_container_width=True):
                    chat["compare_ids"] = []
                    st.session_state.panel_product_id = None
                    st.session_state.panel_details_mode = "single"
                    st.rerun()

            if len(cmp_products) == 1:
                st.info("Select at least 1 more product — comparison requires more than 1 product.")
            else:
                render_comparison_table(cmp_products, diffs_only=st.session_state.compare_diffs_only)

            st.caption("Manage compared items:")
            rem_cols = st.columns(min(len(cmp_products), 3))
            for idx, item in enumerate(cmp_products):
                pid = _clean_product_value(item.get("product_id"))
                short = _clean_product_value(item.get("name")).split("(")[0].strip()[:20]
                with rem_cols[idx % len(rem_cols)]:
                    if st.button(f"× {short}", key=f"cmp_rm_{pid}", use_container_width=True):
                        _toggle_compare(pid)
                        st.rerun()

        # TAB 3: SAVED SHORTLIST
        else:
            if not saved_products:
                st.caption("No saved products yet. Click **Save** on any product card to bookmark it here.")
                return

            for p in saved_products:
                pid = _clean_product_value(p.get("product_id"))
                name = html_lib.escape(_clean_product_value(p.get("name")))
                price, _ = _format_product_price(p)
                rating = _get_product_rating(p)
                reviews = _get_product_reviews(p)
                cat_lbl = html_lib.escape(_category_label(_clean_product_value(p.get("category"))))
                is_exp = pid in st.session_state.expanded_saved
                is_cmp = pid in chat["compare_ids"]

                with st.container(border=True):
                    _html(f"""
                    <div class="sm-saved-row">
                      <div class="sm-saved-thumb">{_product_media_img_html(p, height_px=52)}</div>
                      <div class="sm-saved-info">
                        <div class="sm-panel-title">{name}</div>
                        <div class="sm-panel-meta">
                          <strong>{html_lib.escape(price)}</strong>
                          <span>{cat_lbl} · <span class="sm-star">★ {rating:.1f}</span> ({reviews:,})</span>
                        </div>
                      </div>
                    </div>
                    """)

                    if is_exp:
                        specs_html = "".join(
                            f'<div class="sm-spec-tile"><div class="sm-spec-k">{html_lib.escape(k)}</div>'
                            f'<div class="sm-spec-v">{html_lib.escape(v)}</div></div>'
                            for k, v in _get_card_specs(p)
                        )
                        desc = html_lib.escape(_clean_product_value(p.get("description")))
                        _html(f'<div class="sm-spec-grid" style="margin-top:8px;">{specs_html}</div>')
                        if desc:
                            _html(f'<div class="sm-desc-text">{desc}</div>')

                    s1, s2, s3, s4 = st.columns(4)
                    with s1:
                        if st.button(
                            "View less" if is_exp else "View more",
                            key=f"sav_exp_{pid}",
                            use_container_width=True,
                        ):
                            if is_exp:
                                st.session_state.expanded_saved.discard(pid)
                            else:
                                st.session_state.expanded_saved.add(pid)
                            st.rerun()
                    with s2:
                        if st.button(
                            "✓ Comparing" if is_cmp else "Compare",
                            key=f"sav_cmp_{pid}",
                            type="primary" if is_cmp else "secondary",
                            use_container_width=True,
                        ):
                            _toggle_compare(pid)
                            st.rerun()
                    with s3:
                        if st.button("Details", key=f"sav_det_{pid}", use_container_width=True):
                            _open_panel("details", product_id=pid, from_saved=True)
                            st.rerun()
                    with s4:
                        if st.button("Remove", key=f"sav_rm_{pid}", use_container_width=True):
                            _toggle_save(pid)
                            st.rerun()


# ==========================================
# MESSAGE PROCESSING (GROQ + DETERMINISTIC PYTHON)
# ==========================================

def process_prompt(prompt: str):
    """Route user chat messages to shopping, comparison, product_qa, or general chat."""
    prompt = prompt.strip()
    if not prompt:
        return

    chat = _get_active_chat()
    service = load_product_service()

    if not chat["messages"]:
        chat["title"] = prompt[:28] + ("…" if len(prompt) > 28 else "")
    chat["updated_at"] = time.time()
    chat["messages"].append({"role": "user", "content": prompt})

    intent_data = interpret_user_message(prompt)
    if not intent_data:
        q = prompt.lower()
        if re.search(r"\b(compare|cmpr|cmpra|compaire|comapre|side by side|vs)\b", q):
            intent_data = {
                "intent": "comparison",
                "category": None,
                "brand": None,
                "min_budget_inr": None,
                "max_budget_inr": None,
                "requested_count": None,
                "sort_preference": "price_asc" if re.search(r"\b(low|cheap|budget|affordable)\b", q) else "rating_desc",
                "is_follow_up": True,
                "search_query": prompt,
            }
        elif re.search(r"\b(charger|adapter|bag|sleeve|battery|camera|warranty|include|included|specs)\b", q):
            intent_data = {
                "intent": "product_qa",
                "category": None,
                "brand": None,
                "min_budget_inr": None,
                "max_budget_inr": None,
                "requested_count": None,
                "sort_preference": "relevance",
                "is_follow_up": True,
                "search_query": prompt,
            }
        else:
            intent_data = {
                "intent": "shopping",
                "category": None if chat["filters"]["category"] == "All" else chat["filters"]["category"],
                "brand": None,
                "min_budget_inr": None,
                "max_budget_inr": None,
                "requested_count": 2,
                "sort_preference": "relevance",
                "is_follow_up": True,
                "search_query": prompt,
            }

    intent = intent_data["intent"]

    # 1. GREETING / GENERAL / CLARIFICATION
    if intent in {"general", "greeting", "clarification"}:
        reply = generate_llm_response(
            prompt,
            system_instruction=(
                "You are ShopMate AI, a friendly and concise conversational assistant. "
                "Answer naturally without forcing shopping or claiming to have searched products."
            ),
        ) or "Hello! Pick a category or tell me what laptop, smartphone, headphone, or earbud you're looking for."
        chat["messages"].append({"role": "assistant", "content": reply})
        return

    # 2. PRODUCT Q&A
    if intent == "product_qa":
        active_cat = intent_data["category"] or chat["filters"]["category"]
        targets = _find_named_products(prompt, active_cat)
        if not targets and chat["compare_ids"]:
            targets = [p for pid in chat["compare_ids"] if (p := service.get_product_by_id(pid))]
        if not targets and chat["last_inline_ids"]:
            targets = [p for pid in chat["last_inline_ids"] if (p := service.get_product_by_id(pid))]
        if not targets:
            targets = _get_filtered_catalogue(chat["filters"])[:6]
        reply = generate_product_qa_response(prompt, targets)
        chat["messages"].append({"role": "assistant", "content": reply})
        return

    # 3. COMPARISON
    if intent == "comparison":
        active_cat = intent_data["category"] or chat["filters"]["category"]
        named = _find_named_products(prompt, active_cat)
        last_inline = [
            p for pid in chat.get("last_inline_ids", []) if (p := service.get_product_by_id(pid))
        ]
        filtered_pool = _get_filtered_catalogue(chat["filters"])
        req_count = intent_data.get("requested_count")
        sort_pref = intent_data.get("sort_preference", "rating_desc")

        if len(named) >= 2:
            pool = named
        elif len(last_inline) >= 2 and (req_count is None or req_count <= len(last_inline)):
            pool = last_inline
        elif filtered_pool:
            pool = filtered_pool
        else:
            cat_arg = None if active_cat == "All" else active_cat
            pool = service.get_products(category=cat_arg, limit=100).to_dict(orient="records")

        if intent_data.get("max_budget_inr"):
            max_b = intent_data["max_budget_inr"]
            pool = [p for p in pool if (_get_product_price_number(p) or float("inf")) <= max_b]

        ranked = _sort_products_by_preference(pool, sort_pref)
        if req_count is not None:
            picks = ranked[:req_count]
        elif len(named) >= 2:
            picks = ranked
        elif pool is last_inline:
            picks = ranked
        else:
            picks = ranked[: min(3, len(ranked))]

        if len(picks) < 2:
            chat["messages"].append({
                "role": "assistant",
                "content": "Comparison requires more than 1 matching product. Try broadening your filters or naming 2+ models.",
            })
            return

        chat["compare_ids"] = [_clean_product_value(p.get("product_id")) for p in picks]
        sort_note = (
            " (lowest price)" if sort_pref == "price_asc"
            else " (highest price)" if sort_pref == "price_desc"
            else ""
        )
        chat["messages"].append({
            "role": "assistant",
            "content": f"Comparing top {len(picks)}{sort_note}.",
        })
        _open_panel("compare")
        return

    # 4. SHOPPING / RECOMMENDATIONS
    target_cat = intent_data["category"]
    if target_cat and chat["filters"]["category"] not in ("All", target_cat) and len(chat["messages"]) > 1:
        old_msg = chat["messages"].pop()
        if chat["title"] == "New chat":
            chat["title"] = _category_label(chat["filters"]["category"])
        _create_new_chat(category=target_cat, title=prompt[:28])
        chat = _get_active_chat()
        chat["messages"].append(old_msg)

    effective_cat = target_cat or (
        None if chat["filters"]["category"] == "All" else chat["filters"]["category"]
    )
    max_budget = intent_data["max_budget_inr"]
    if max_budget is None and intent_data["is_follow_up"]:
        max_budget = chat["filters"]["max_budget"]
    min_budget = intent_data["min_budget_inr"]
    brand = intent_data["brand"]
    if brand is None and intent_data["is_follow_up"] and len(chat["filters"]["brands"]) == 1:
        brand = chat["filters"]["brands"][0]

    req_count = intent_data.get("requested_count") or 2
    sort_pref = intent_data.get("sort_preference", "relevance")

    if effective_cat:
        chat["filters"]["category"] = effective_cat
        chat["category"] = effective_cat
    if max_budget is not None:
        chat["filters"]["max_budget"] = int(max_budget)
    if brand:
        chat["filters"]["brands"] = [brand]
    if sort_pref != "relevance":
        chat["filters"]["sort_by"] = sort_pref

    results_df = service.get_recommendations(
        query=intent_data.get("search_query") or prompt,
        category=effective_cat,
        brand=brand,
        budget_inr=max_budget,
        top_k=50,
    )

    products = results_df.to_dict(orient="records") if not results_df.empty else []
    if min_budget is not None:
        products = [
            p for p in products if (_get_product_price_number(p) or 0.0) >= min_budget
        ]
    if sort_pref in ("price_asc", "price_desc", "rating_desc") and products:
        products = _sort_products_by_preference(products, sort_pref)

    selected = products[:req_count]
    chat["last_inline_ids"] = [
        _clean_product_value(p.get("product_id")) for p in selected if p.get("product_id")
    ]
    _sync_legacy_context_from_chat(chat)

    if selected:
        mode_note = (
            "lowest-priced" if sort_pref == "price_asc"
            else "highest-priced" if sort_pref == "price_desc"
            else "matching"
        )
        cat_word = _category_label(effective_cat).lower() if effective_cat else "products"
        chat["messages"].append({
            "role": "assistant",
            "content": f"Here are {len(selected)} {mode_note} {cat_word} from the catalogue:",
            "inline_ids": chat["last_inline_ids"],
        })
    else:
        chat["messages"].append({
            "role": "assistant",
            "content": (
                "No products in `products.csv` matched those exact filters. "
                "Try raising your budget or switching categories."
            ),
        })


# ==========================================
# RENDER: SIDEBAR, HEADER, ZERO-STATE & THREAD
# ==========================================

def render_sidebar():
    """Render navigation-only ChatGPT-style st.sidebar."""
    with st.sidebar:
        _html("""
        <div class="sm-brand">
          <div class="sm-brand-mark">S</div>
          <div class="sm-brand-name">ShopMate AI</div>
        </div>
        """)

        if st.button("+ New chat", key="sb_new_chat", use_container_width=True):
            st.session_state.show_about = False
            _create_new_chat()
            st.rerun()

        st.caption("RECENT CHATS")

        sorted_chats = sorted(
            st.session_state.chats.values(),
            key=lambda c: c.get("updated_at", 0),
            reverse=True,
        )
        for c in sorted_chats:
            is_active = c["id"] == st.session_state.active_chat_id
            col_title, col_del = st.columns([4.4, 0.8])
            with col_title:
                if st.button(
                    c["title"],
                    key=f"sb_chat_{c['id']}",
                    type="primary" if is_active else "secondary",
                    use_container_width=True,
                ):
                    st.session_state.show_about = False
                    _switch_chat(c["id"])
                    st.rerun()
            with col_del:
                if st.button("×", key=f"sb_del_{c['id']}", help="Delete chat"):
                    _delete_chat(c["id"])
                    st.rerun()

        st.divider()
        f1, f2 = st.columns(2)
        with f1:
            is_dark = st.session_state.theme == "dark"
            if st.button(
                "☀️ Light" if is_dark else "🌙 Dark",
                key="sb_theme",
                use_container_width=True,
            ):
                st.session_state.theme = "light" if is_dark else "dark"
                st.rerun()
        with f2:
            if st.button("About", key="sb_about", use_container_width=True):
                st.session_state.show_about = not st.session_state.show_about
                st.rerun()


def render_top_bar():
    """Render the clean monochrome top header with Compare and Saved triggers."""
    chat = _get_active_chat()
    cmp_cnt = len(chat["compare_ids"])
    sav_cnt = len(st.session_state.saved_ids)
    cat = chat["filters"]["category"]

    cat_badge = (
        f'<span class="sm-hdr-badge">{html_lib.escape(_category_label(cat))}</span>'
        if chat["messages"] and cat != "All"
        else ""
    )

    h_left, h_cmp, h_sav = st.columns([4.2, 1.15, 1.05])
    with h_left:
        _html(f"""
        <div class="sm-topbar-left">
          <span class="sm-topbar-title">ShopMate AI</span>
          {cat_badge}
          <span class="sm-honesty-pill" title="Prices come from the local products.csv snapshot and are not live verified.">
            Catalogue prices · Not live
          </span>
        </div>
        """)
    with h_cmp:
        if st.button(
            f"Compare ({cmp_cnt})",
            key="hdr_cmp_btn",
            type="primary" if cmp_cnt > 0 else "secondary",
            use_container_width=True,
        ):
            _open_panel("compare")
            st.rerun()
    with h_sav:
        if st.button(
            f"Saved ({sav_cnt})",
            key="hdr_sav_btn",
            type="primary" if sav_cnt > 0 else "secondary",
            use_container_width=True,
        ):
            _open_panel("saved")
            st.rerun()


def render_zero_state():
    """Render the calm category-first start screen."""
    service = load_product_service()
    summary = service.get_catalogue_summary()
    counts = summary.get("categories", {})

    _html("""
    <div class="sm-zero-head">
      <h1>What are you shopping for today?</h1>
      <p>Pick a category below or ask anything using the chat bar at the bottom.</p>
    </div>
    """)

    cols = st.columns(4)
    for idx, (cat_key, cat_label) in enumerate(CATEGORY_META):
        cnt = counts.get(cat_key, 0)
        with cols[idx]:
            if st.button(
                f"{cat_label}\n({cnt} items)",
                key=f"zero_cat_{cat_key}",
                use_container_width=True,
            ):
                chat = _get_active_chat()
                chat["title"] = cat_label
                chat["category"] = cat_key
                chat["filters"] = _default_filters(category=cat_key)
                chat["updated_at"] = time.time()
                chat["messages"] = [
                    {"role": "user", "content": f"Show me {cat_label}"},
                    {"role": "assistant", "content": "", "show_grid": True},
                ]
                _sync_legacy_context_from_chat(chat)
                st.rerun()


def render_about_view():
    """Render concise project overview when About is toggled."""
    c1, c2 = st.columns([4, 1])
    with c1:
        st.subheader("About ShopMate AI")
    with c2:
        if st.button("← Back to Chat", key="about_back", use_container_width=True):
            st.session_state.show_about = False
            st.rerun()

    st.write(
        "ShopMate AI pairs deterministic Python catalogue retrieval "
        "(TF-IDF, cosine similarity, and MMR diversity over `products.csv`) "
        "with Groq LLM intent understanding and grounded product Q&A."
    )
    st.markdown(
        "**Supported Categories:** Laptops · Smartphones · Headphones · Earbuds  \n"
        "**Stack:** Python, Streamlit, Pandas, Scikit-learn, Groq API"
    )
    st.info(
        "All displayed prices come from the local `products.csv` catalogue snapshot "
        "and are not live verified retailer prices."
    )


def render_chat_column():
    """Render either the zero-state or active thread + filterable product grid."""
    if st.session_state.show_about:
        render_about_view()
        return

    chat = _get_active_chat()
    if not chat["messages"]:
        render_zero_state()
        return

    service = load_product_service()
    f = chat["filters"]
    matched = _get_filtered_catalogue(f)
    total_cat_df = service.get_products(
        category=None if f["category"] == "All" else f["category"],
        limit=10000,
    )
    total_in_cat = len(total_cat_df)
    grid_top_id = _get_top_pick_id(matched)

    cards_per_row = 1 if (st.session_state.panel_open and st.session_state.panel_wide) else 2

    for msg_idx, msg in enumerate(chat["messages"]):
        role = msg.get("role", "assistant")
        content = msg.get("content", "")

        if role == "user":
            with st.chat_message("user"):
                st.markdown(content)
            continue

        if content:
            with st.chat_message("assistant"):
                st.markdown(content)

        if msg.get("show_grid"):
            render_filter_toolbar(chat, len(matched), total_in_cat)
            if not matched:
                st.warning("No products match your current filters. Try widening your budget or resetting filters.")
            else:
                visible = matched[: f.get("page_size", DEFAULT_GRID_PAGE_SIZE)]
                for i in range(0, len(visible), cards_per_row):
                    row_cols = st.columns(cards_per_row)
                    for j, prod in enumerate(visible[i : i + cards_per_row]):
                        with row_cols[j]:
                            render_product_card(prod, key_prefix=f"grid_{msg_idx}_{i+j}", top_pick_id=grid_top_id)

                if len(matched) > len(visible):
                    if st.button(
                        f"Show more ({len(matched) - len(visible)} remaining)",
                        key=f"show_more_{chat['id']}_{msg_idx}",
                        use_container_width=True,
                    ):
                        f["page_size"] = f.get("page_size", DEFAULT_GRID_PAGE_SIZE) + 12
                        st.rerun()

        inline_ids = msg.get("inline_ids") or []
        if inline_ids:
            inline_prods = [p for pid in inline_ids if (p := service.get_product_by_id(pid))]
            inline_top_id = _get_top_pick_id(inline_prods)
            for i in range(0, len(inline_prods), cards_per_row):
                row_cols = st.columns(cards_per_row)
                for j, prod in enumerate(inline_prods[i : i + cards_per_row]):
                    with row_cols[j]:
                        render_product_card(prod, key_prefix=f"inl_{msg_idx}_{i+j}", top_pick_id=inline_top_id)


# ==========================================
# MAIN APPLICATION ENTRYPOINT
# ==========================================

def render_app():
    """Main Streamlit entrypoint called by app.py."""
    _init_session_state()
    _inject_theme_tokens()
    render_sidebar()
    render_top_bar()

    if st.session_state.panel_open:
        ratios = [1.05, 1.35] if st.session_state.panel_wide else [1.45, 1.0]
        main_col, panel_col = st.columns(ratios, gap="medium")
        with main_col:
            render_chat_column()
        with panel_col:
            render_workspace_panel()
    else:
        render_chat_column()

    if not st.session_state.show_about:
        prompt = st.chat_input(
            "Ask about laptops, smartphones, headphones, earbuds, or type 'compare'..."
        )
        if prompt:
            process_prompt(prompt)
            st.rerun()