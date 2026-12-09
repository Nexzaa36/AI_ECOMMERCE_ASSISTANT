
from pathlib import Path

import streamlit as st

from config import APP_NAME, APP_VERSION
from ui import render_app


BASE_DIR = Path(__file__).resolve().parent
CSS_PATH = BASE_DIR / "assets" / "styles" / "styles.css"


st.set_page_config(
    page_title=APP_NAME,
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="expanded"
)


def load_css():

    if not CSS_PATH.exists():
        st.warning(f"Custom stylesheet not found: {CSS_PATH}")
        return

    css = CSS_PATH.read_text(encoding="utf-8")

    st.markdown(
        f"<style>{css}</style>",
        unsafe_allow_html=True
    )


def main():

    load_css()
    render_app()


if __name__ == "__main__":
    main()
