"""
Peaceful Pastel Pista (#DCFED3), Pure White (#FFFFFF) & Dark Forest Green (#1C4028)
Theme, Branding & UI Components for MindNest.

Includes robust Streamlit 1.40+ selectors so primary buttons, quiz options,
search bars, dropdowns, popovers, and Sign-In dialogs always stay crisp
White & Dark Forest Green—even if Windows/Browser Dark Mode is enabled.
"""

from pathlib import Path
from typing import Optional

import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = BASE_DIR / "assets"

BRAND_COLORS = {
    "pista_sidebar": "#DCFED3",
    "pista_sidebar_deep": "#DCFED3",
    "pista_soft": "#EEFCEB",
    "pista_border": "#CBE6C3",
    "pista_accent": "#3B7A4B",
    "forest_primary": "#1C4028",
    "forest_dark": "#1C4028",
    "bg_main": "#FFFFFF",
    "card_bg": "#FFFFFF",
    "text_dark": "#1C4028",
    "text_muted": "#4F6857",
    "success": "#16A34A",
    "warning": "#D97706",
    "danger": "#DC2626",
}


def get_logo_path() -> Optional[Path]:
    """Optional logo path helper kept for compatibility."""
    for filename in (
        "mindnest_logo.png",
        "mindnest_logo.jpg",
        "mindnest_logo.jpeg",
        "mindnest_logo.webp",
        "logo.png",
    ):
        path = ASSETS_DIR / filename
        if path.exists():
            return path
    return None


def apply_mindnest_theme() -> None:
    """Inject the #DCFED3 / #FFFFFF / #1C4028 theme across all Streamlit elements."""
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,600;0,700;0,800;1,400&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

        html, body, [class*="css"] {{
            font-family: 'Plus Jakarta Sans', 'Segoe UI', system-ui, sans-serif;
            color: {BRAND_COLORS["text_dark"]};
        }}

        /* Pure White Main Area */
        .stApp, [data-testid="stAppViewContainer"], section[data-testid="stMain"] {{
            background-color: {BRAND_COLORS["bg_main"]} !important;
            color: {BRAND_COLORS["text_dark"]} !important;
        }}

        /* Hide default Streamlit header bar, Deploy button & footer */
        header[data-testid="stHeader"] {{
            background-color: transparent !important;
            border-bottom: none !important;
        }}
        .stAppDeployButton, #MainMenu, footer {{
            display: none !important;
        }}

        .block-container {{
            padding-top: 1.1rem !important;
            padding-bottom: 2.5rem !important;
            max-width: 1200px;
        }}

        /* Light Pastel Pista Sidebar (#DCFED3) */
        section[data-testid="stSidebar"] {{
            background-color: {BRAND_COLORS["pista_sidebar"]} !important;
            border-right: 1px solid {BRAND_COLORS["pista_border"]} !important;
        }}
        section[data-testid="stSidebar"] * {{
            color: {BRAND_COLORS["forest_dark"]};
        }}

        /* Sidebar Navigation Buttons */
        section[data-testid="stSidebar"] button[kind="secondary"],
        section[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"] {{
            background: transparent !important;
            border: 1.5px solid transparent !important;
            box-shadow: none !important;
            color: {BRAND_COLORS["forest_dark"]} !important;
            text-align: left !important;
            justify-content: flex-start !important;
            font-weight: 500 !important;
            font-size: 0.96rem !important;
            padding: 0.55rem 1rem !important;
            border-radius: 999px !important;
            transition: all 0.15s ease;
        }}
        section[data-testid="stSidebar"] button[kind="secondary"]:hover,
        section[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"]:hover {{
            background-color: rgba(255, 255, 255, 0.48) !important;
        }}

        section[data-testid="stSidebar"] button[kind="primary"],
        section[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] {{
            background: rgba(255, 255, 255, 0.6) !important;
            color: {BRAND_COLORS["forest_dark"]} !important;
            border: 1.5px solid {BRAND_COLORS["forest_dark"]} !important;
            box-shadow: 0 2px 8px rgba(28, 64, 40, 0.08) !important;
            text-align: left !important;
            justify-content: flex-start !important;
            font-weight: 700 !important;
            font-size: 0.96rem !important;
            padding: 0.55rem 1rem !important;
            border-radius: 999px !important;
        }}

        /* Editorial Serif Headings */
        h1, h2, h3 {{
            font-family: 'Playfair Display', Georgia, serif !important;
            color: {BRAND_COLORS["forest_dark"]} !important;
            font-weight: 700 !important;
        }}

        /* Force Popups / Dialogs / Popovers to Pure White (#FFFFFF) */
        div[role="dialog"],
        div[data-testid="stDialog"] div[role="dialog"],
        div[data-testid="stPopoverBody"],
        div[data-baseweb="popover"] > div,
        ul[data-testid="stSelectboxVirtualDropdown"] {{
            background-color: #FFFFFF !important;
            color: {BRAND_COLORS["forest_dark"]} !important;
            border-radius: 18px !important;
            border: 1px solid {BRAND_COLORS["pista_border"]} !important;
        }}

        div[role="dialog"] label,
        div[role="dialog"] p,
        div[role="dialog"] span,
        div[role="dialog"] h1,
        div[role="dialog"] h2,
        div[role="dialog"] h3 {{
            color: {BRAND_COLORS["forest_dark"]} !important;
        }}

        /* Primary Buttons everywhere in Main Area & Dialogs -> #1C4028 Dark Forest Green */
        section[data-testid="stMain"] button[kind="primary"],
        section[data-testid="stMain"] button[data-testid="stBaseButton-primary"],
        section[data-testid="stMain"] button[data-testid="stBaseButton-primaryFormSubmit"],
        div[role="dialog"] button[kind="primary"],
        div[role="dialog"] button[data-testid="stBaseButton-primary"],
        div[role="dialog"] button[data-testid="stBaseButton-primaryFormSubmit"] {{
            background-color: {BRAND_COLORS["forest_primary"]} !important;
            background-image: none !important;
            color: #FFFFFF !important;
            border: none !important;
            border-radius: 999px !important;
            font-weight: 600 !important;
            padding: 0.52rem 1.3rem !important;
            box-shadow: 0 4px 12px rgba(28, 64, 40, 0.16) !important;
            transition: all 0.15s ease;
        }}
        section[data-testid="stMain"] button[kind="primary"] *,
        section[data-testid="stMain"] button[data-testid="stBaseButton-primary"] *,
        section[data-testid="stMain"] button[data-testid="stBaseButton-primaryFormSubmit"] *,
        div[role="dialog"] button[kind="primary"] *,
        div[role="dialog"] button[data-testid="stBaseButton-primary"] *,
        div[role="dialog"] button[data-testid="stBaseButton-primaryFormSubmit"] * {{
            color: #FFFFFF !important;
        }}
        section[data-testid="stMain"] button[kind="primary"]:hover,
        section[data-testid="stMain"] button[data-testid="stBaseButton-primary"]:hover,
        div[role="dialog"] button[kind="primary"]:hover {{
            background-color: #285738 !important;
            transform: translateY(-1px);
        }}

        /* Secondary Buttons (Quiz Options A/B/C/D, Save, Bell, Profile, Forgot Password) -> Crisp White */
        section[data-testid="stMain"] button[kind="secondary"],
        section[data-testid="stMain"] button[data-testid="stBaseButton-secondary"],
        section[data-testid="stMain"] button[data-testid="stBaseButton-secondaryFormSubmit"],
        section[data-testid="stMain"] [data-testid="stPopover"] button,
        div[role="dialog"] button[kind="secondary"],
        div[role="dialog"] button[data-testid="stBaseButton-secondary"] {{
            background-color: #FFFFFF !important;
            color: {BRAND_COLORS["forest_dark"]} !important;
            border: 1.25px solid {BRAND_COLORS["pista_border"]} !important;
            border-radius: 999px !important;
            font-weight: 600 !important;
            box-shadow: 0 1px 4px rgba(28, 64, 40, 0.04) !important;
        }}
        section[data-testid="stMain"] button[kind="secondary"] *,
        section[data-testid="stMain"] button[data-testid="stBaseButton-secondary"] *,
        section[data-testid="stMain"] [data-testid="stPopover"] button *,
        div[role="dialog"] button[kind="secondary"] * {{
            color: {BRAND_COLORS["forest_dark"]} !important;
        }}
        section[data-testid="stMain"] button[kind="secondary"]:hover,
        section[data-testid="stMain"] button[data-testid="stBaseButton-secondary"]:hover,
        section[data-testid="stMain"] [data-testid="stPopover"] button:hover,
        div[role="dialog"] button[kind="secondary"]:hover {{
            background-color: {BRAND_COLORS["pista_soft"]} !important;
            border-color: {BRAND_COLORS["forest_dark"]} !important;
        }}
        section[data-testid="stMain"] button:disabled {{
            background-color: #F6FAF5 !important;
            color: {BRAND_COLORS["text_muted"]} !important;
            border-color: #DFECDC !important;
            opacity: 0.9 !important;
        }}

        /* Pill-shaped Search Inputs & Selectboxes -> Always Crisp White */
        div[data-baseweb="input"] > div,
        div[data-baseweb="base-input"] > div,
        div[data-baseweb="select"] > div {{
            background-color: #FFFFFF !important;
            border: 1.25px solid #CBE6C3 !important;
            border-radius: 999px !important;
            color: {BRAND_COLORS["forest_dark"]} !important;
            padding-left: 0.45rem;
        }}
        div[data-baseweb="input"] input,
        div[data-baseweb="base-input"] input,
        div[data-baseweb="select"] span,
        div[data-baseweb="select"] div {{
            color: {BRAND_COLORS["forest_dark"]} !important;
            -webkit-text-fill-color: {BRAND_COLORS["forest_dark"]} !important;
        }}
        div[data-baseweb="input"] input::placeholder {{
            color: #6B8573 !important;
            -webkit-text-fill-color: #6B8573 !important;
        }}
        textarea {{
            background-color: #FFFFFF !important;
            border: 1.25px solid #CBE6C3 !important;
            border-radius: 14px !important;
            color: {BRAND_COLORS["forest_dark"]} !important;
        }}

        /* Crisp White Cards */
        .mn-card {{
            background: #FFFFFF;
            border: 1px solid #E3EFE0;
            border-radius: 18px;
            padding: 1.15rem 1.35rem;
            box-shadow: 0 4px 18px rgba(28, 64, 40, 0.04);
            margin-bottom: 0.9rem;
            color: {BRAND_COLORS["text_dark"]};
        }}

        /* Clean Page Header Banner */
        .mn-hero {{
            background: linear-gradient(120deg, #FFFFFF 0%, {BRAND_COLORS["pista_soft"]} 100%);
            border: 1px solid #E0EEDC;
            border-left: 5px solid {BRAND_COLORS["forest_dark"]};
            border-radius: 18px;
            padding: 1.15rem 1.5rem;
            margin-bottom: 1.25rem;
        }}
        .mn-hero h2 {{
            margin: 0 0 0.2rem 0;
            font-size: 1.55rem;
            color: {BRAND_COLORS["forest_dark"]} !important;
        }}
        .mn-hero p {{
            margin: 0;
            font-size: 0.94rem;
            color: {BRAND_COLORS["text_muted"]};
        }}

        /* Metric KPI Card */
        .mn-metric-card {{
            background: #FFFFFF;
            border: 1px solid #E3EFE0;
            border-top: 4px solid {BRAND_COLORS["forest_dark"]};
            border-radius: 16px;
            padding: 0.95rem 1.1rem;
            box-shadow: 0 3px 12px rgba(28, 64, 40, 0.04);
            margin-bottom: 0.75rem;
        }}
        .mn-metric-label {{
            font-size: 0.80rem;
            font-weight: 700;
            color: {BRAND_COLORS["text_muted"]};
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }}
        .mn-metric-value {{
            font-family: 'Playfair Display', Georgia, serif;
            font-size: 1.7rem;
            font-weight: 800;
            color: {BRAND_COLORS["forest_dark"]};
            margin-top: 0.15rem;
        }}
        .mn-metric-sub {{
            font-size: 0.78rem;
            color: {BRAND_COLORS["text_muted"]};
            margin-top: 0.15rem;
        }}

        /* Badges & Calendar Dots */
        .mn-badge {{
            display: inline-block;
            padding: 0.22rem 0.72rem;
            border-radius: 999px;
            font-size: 0.76rem;
            font-weight: 700;
        }}
        .mn-badge-low {{
            background-color: #ECFDF5;
            color: #15803D;
            border: 1px solid #BBF7D0;
        }}
        .mn-badge-medium {{
            background-color: #FFFBEB;
            color: #B45309;
            border: 1px solid #FDE68A;
        }}
        .mn-badge-high {{
            background-color: #FEF2F2;
            color: #B91C1C;
            border: 1px solid #FECACA;
        }}
        .mn-badge-pista {{
            background-color: {BRAND_COLORS["pista_soft"]};
            color: {BRAND_COLORS["forest_dark"]};
            border: 1px solid {BRAND_COLORS["pista_border"]};
        }}

        /* Top-right Profile Avatar Circle */
        .mn-avatar-circle {{
            width: 38px;
            height: 38px;
            border-radius: 50%;
            background-color: {BRAND_COLORS["forest_dark"]};
            color: #FFFFFF;
            font-weight: 700;
            font-size: 0.9rem;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            box-shadow: 0 3px 10px rgba(28, 64, 40, 0.18);
        }}

        /* Calendar Dots */
        .mn-dot {{
            display: inline-block;
            width: 11px;
            height: 11px;
            border-radius: 50%;
            margin-top: 4px;
        }}
        .mn-dot-green {{
            background-color: #16A34A;
            box-shadow: 0 0 0 3px #DCFCE7;
        }}
        .mn-dot-red {{
            background-color: #DC2626;
            box-shadow: 0 0 0 3px #FEE2E2;
        }}
        .mn-dot-pending {{
            background-color: #9CA3AF;
            box-shadow: 0 0 0 3px #F3F4F6;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_logo() -> None:
    """Render ONLY bold MindNest lettering in Dark Forest Green at top-left."""
    st.sidebar.markdown(
        """
        <div style="padding: 0.35rem 0.45rem 0.95rem 0.45rem;">
            <div style="font-family: 'Playfair Display', Georgia, serif; font-size: 1.95rem; font-weight: 800; color: #1C4028; letter-spacing: -0.01em; line-height: 1.1;">
                MindNest
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_page_hero(title: str, subtitle: str) -> None:
    """Render a calm, white-and-pastel header banner."""
    st.markdown(
        f"""
        <div class="mn-hero">
            <h2>{title}</h2>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_metric_card(
    label: str,
    value: str,
    subtext: str = "",
    accent_color: Optional[str] = None,
) -> None:
    """Render a clean MindNest KPI card."""
    border_color = accent_color or BRAND_COLORS["forest_dark"]
    st.markdown(
        f"""
        <div class="mn-metric-card" style="border-top-color: {border_color};">
            <div class="mn-metric-label">{label}</div>
            <div class="mn-metric-value">{value}</div>
            <div class="mn-metric-sub">{subtext}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def risk_badge_html(risk_level: str, label: Optional[str] = None) -> str:
    """Return an HTML pill badge for Low, Medium, or High forgetting risk."""
    level = risk_level.lower()
    display_text = label or f"{risk_level} Risk"
    if level == "low":
        css_class = "mn-badge-low"
    elif level == "medium":
        css_class = "mn-badge-medium"
    else:
        css_class = "mn-badge-high"
    return f'<span class="mn-badge {css_class}">{display_text}</span>'


def retention_color(retention_score: float) -> str:
    """Return green/amber/red hex color based on retention percentage."""
    if retention_score >= 70.0:
        return BRAND_COLORS["success"]
    if retention_score >= 45.0:
        return BRAND_COLORS["warning"]
    return BRAND_COLORS["danger"]