from pathlib import Path

import streamlit as st

from ui import render_app


def load_css():
    """Load the custom monochrome stylesheet from assets/styles/styles.css."""
    css_path = Path(__file__).parent / "assets" / "styles" / "styles.css"
    if css_path.exists():
        st.markdown(
            f"<style>{css_path.read_text(encoding='utf-8')}</style>",
            unsafe_allow_html=True,
        )


def main():
    st.set_page_config(
        page_title="ShopMate AI — Product Recommendation Assistant",
        page_icon="🛍️",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    load_css()
    render_app()


if __name__ == "__main__":
    main()