"""
Main Entry Point for the MindNest Web Application.

Matches the peaceful #DCFED3 / #FFFFFF / #1C4028 mockup:
- Bold 'MindNest' text-only brand at top-left of sidebar
- Clean pill-outlined active sidebar navigation (Home, My Learning, AI Quiz, Planning, Saved, Retention Analysis)
- Italic tagline at bottom of sidebar
- Top-right Notification Bell + circular Profile Avatar (or Sign In / Sign Up pill)
"""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st

from frontend.api_client import APIClientError, check_health
from frontend.components.auth_ui import render_top_bar
from frontend.styles import BRAND_COLORS, apply_mindnest_theme, render_sidebar_logo
from frontend.views import (
    ai_quiz,
    home,
    my_learning,
    planning,
    retention_analysis,
    saved,
)

# Must be the first Streamlit command
st.set_page_config(
    page_title="MindNest — Learn it. Remember it. Master it.",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_mindnest_theme()
render_sidebar_logo()

NAV_ITEMS = [
    ("HOME", "🏠", "Home", home.render),
    ("MY LEARNING", "📚", "My Learning", my_learning.render),
    ("AI QUIZ", "✨", "AI Quiz", ai_quiz.render),
    ("PLANNING", "📅", "Planning", planning.render),
    ("SAVED", "🔖", "Saved", saved.render),
    ("RETENTION ANALYSIS", "🧠", "Retention Analysis", retention_analysis.render),
]

if "current_page" not in st.session_state:
    st.session_state["current_page"] = "HOME"

current_page = st.session_state["current_page"]

# Clean pill-style sidebar navigation matching the mockup
for page_key, icon, label, _ in NAV_ITEMS:
    is_active = current_page == page_key
    btn_text = f"{icon}   {label}"
    if st.sidebar.button(
        btn_text,
        key=f"nav_{page_key}",
        type="primary" if is_active else "secondary",
        use_container_width=True,
    ):
        st.session_state["current_page"] = page_key
        st.rerun()

# Subtle divider & poetic tagline at bottom of sidebar (matching mockup)
st.sidebar.markdown(
    f"<hr style='margin:2rem 0 0.8rem 0; border:none; border-top:1px solid {BRAND_COLORS['pista_border']};'/>",
    unsafe_allow_html=True,
)
st.sidebar.markdown(
    """
    <div style="font-family:'Playfair Display',Georgia,serif; font-style:italic; font-size:0.95rem; color:#1C4028; line-height:1.45; padding:0 0.4rem;">
        Learn it.<br/>Remember it.<br/>Master it. ✨
    </div>
    """,
    unsafe_allow_html=True,
)

try:
    health = check_health()
    ai_note = "AI Ready" if health.get("ai_configured") else "Offline Mode"
    st.sidebar.markdown(
        f"<div style='font-size:0.74rem; color:#4F6857; padding:0.75rem 0.4rem 0 0.4rem;'>🟢 Online • {ai_note}</div>",
        unsafe_allow_html=True,
    )
except APIClientError:
    st.sidebar.markdown(
        "<div style='font-size:0.74rem; color:#B91C1C; padding:0.75rem 0.4rem 0 0.4rem;'>🔴 Backend Offline</div>",
        unsafe_allow_html=True,
    )

# Top-right Notification Bell & Profile Avatar / Sign In bar
PAGE_TITLES = {
    "HOME": "Home",
    "MY LEARNING": "My Learning",
    "AI QUIZ": "AI Quiz",
    "PLANNING": "Planning",
    "SAVED": "Saved",
    "RETENTION ANALYSIS": "Retention Analysis",
}
render_top_bar(PAGE_TITLES.get(current_page, "Home"))

# Render active page
page_map = {key: fn for key, _, _, fn in NAV_ITEMS}
page_map.get(current_page, home.render)()