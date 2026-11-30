"""
ui_theme.py
Design System & Tactile Technical-Plate Component Architecture for Vastu Architect AI.
Supports:
- Warm Architectural Vellum (#EAE0C8) technical-plate aesthetic (Default)
- Evening Dusk (#0E1218) 1-click toggle palette
Typography: Playfair Display (plate titles), Plus Jakarta Sans (UI controls), JetBrains Mono (tabular-nums).
"""

from __future__ import annotations
import json
import os
import textwrap
import streamlit as st
from typing import Dict, Any, Optional

TOKENS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "design_tokens.json")


def load_tokens() -> Dict[str, Any]:
    if os.path.exists(TOKENS_FILE):
        try:
            with open(TOKENS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {
        "core_tokens": {
            "almost_black": "#0E1218",
            "almost_white": "#EAE0C8",
            "secondary_text": "#665E52",
            "primary": "#B84A27",
            "accent": "#B58225"
        }
    }


TOKENS = load_tokens()


def get_palette(theme_mode: str = "vellum") -> Dict[str, str]:
    """Returns color tokens for 'vellum' (Warm Architectural Vellum) or 'dusk' (Evening Dusk)."""
    if (theme_mode or "vellum").lower() == "dusk":
        return {
            "mode": "dusk",
            "label": "Evening Dusk",
            "bg": "#0E1218",
            "ink": "#F4F2ED",
            "muted": "#8E95A2",
            "primary": "#D96B27",
            "accent": "#E5A93C",
            "surface": "rgba(244, 242, 237, 0.04)",
            "surface_alt": "rgba(244, 242, 237, 0.07)",
            "hairline": "rgba(244, 242, 237, 0.14)",
            "btn_primary_fg": "#0E1218",
            "grid_dot": "rgba(244, 242, 237, 0.065)",
            "grid_line": "rgba(244, 242, 237, 0.018)",
            "sidebar_bg": "#0B0E13",
            "input_bg": "rgba(14, 18, 24, 0.85)",
        }
    return {
        "mode": "vellum",
        "label": "Architectural Vellum",
        "bg": "#EAE0C8",
        "ink": "#1E1B18",
        "muted": "#665E52",
        "primary": "#B84A27",
        "accent": "#B58225",
        "surface": "rgba(255, 250, 240, 0.56)",
        "surface_alt": "rgba(30, 27, 24, 0.045)",
        "hairline": "rgba(30, 27, 24, 0.20)",
        "btn_primary_fg": "#FAF6EC",
        "grid_dot": "rgba(30, 27, 24, 0.12)",
        "grid_line": "rgba(30, 27, 24, 0.045)",
        "sidebar_bg": "#E2D6BA",
        "input_bg": "rgba(255, 251, 242, 0.72)",
    }


def inject_custom_theme(theme_mode: str = "vellum", view_mode: str = "studio"):
    # Call landing chrome injection when needed
    if view_mode == "landing":
        # Hide Streamlit UI chrome and force full‑bleed layout
        landing_css = f"""
        <style>
        [data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"], footer {{
            display: none !important;
            height: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
        }}
    /* Alert box styling */
    [data-testid="stAlert"], [data-baseweb="notification"], .stAlert {{
        background: #F6F1E3 !important;
        color: #1E1B18 !important;
        border: 1px solid rgba(30, 27, 24, 0.22) !important;
        border-left: 4px solid #B84A27 !important;
    }}
    [data-testid="stAlert"] p, [data-testid="stAlert"] span, [data-testid="stAlert"] div {{
        color: #1E1B18 !important;
    }}
        [data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stMainBlockContainer"], .main .block-container, [data-testid="stElementContainer"], [data-testid="stCustomComponentV1"] {{
            max-width: 100vw !important;
            width: 100vw !important;
            padding: 0 !important;
            margin: 0 !important;
            border: none !important;
            overflow-x: hidden !important;
        }}
    /* Alert box styling */
    [data-testid="stAlert"], [data-baseweb="notification"], .stAlert {{
        background: #F6F1E3 !important;
        color: #1E1B18 !important;
        border: 1px solid rgba(30, 27, 24, 0.22) !important;
        border-left: 4px solid #B84A27 !important;
    }}
    [data-testid="stAlert"] p, [data-testid="stAlert"] span, [data-testid="stAlert"] div {{
        color: #1E1B18 !important;
    }}
        iframe[title="streamlit_components_v1.html_v1"], [data-testid="stCustomComponentV1"] {{
            width: 100vw !important;
            max-width: 100vw !important;
            border: none !important;
            display: block !important;
            margin: 0 !important;
        }}
    /* Alert box styling */
    [data-testid="stAlert"], [data-baseweb="notification"], .stAlert {{
        background: #F6F1E3 !important;
        color: #1E1B18 !important;
        border: 1px solid rgba(30, 27, 24, 0.22) !important;
        border-left: 4px solid #B84A27 !important;
    }}
    [data-testid="stAlert"] p, [data-testid="stAlert"] span, [data-testid="stAlert"] div {{
        color: #1E1B18 !important;
    }}
        </style>
        """
        st.markdown(landing_css, unsafe_allow_html=True)

    """Injects Playfair Display, Plus Jakarta Sans, JetBrains Mono, and technical-plate theme rules."""
    p = get_palette(theme_mode)
    custom_css = f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:ital,wght@0,400;0,500;0,600;0,700;1,400&family=Playfair+Display:ital,wght@0,700;0,800;1,600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

    :root {{
        --color-bg: {p['bg']};
        --color-ink: {p['ink']};
        --color-muted: {p['muted']};
        --color-primary: {p['primary']};
        --color-accent: {p['accent']};
        --surface-card: {p['surface']};
        --surface-card-hover: {p['surface_alt']};
        --border-hairline: {p['hairline']};
        --ease-spring: cubic-bezier(0.22, 1, 0.36, 1);
        --font-display: 'Playfair Display', Georgia, serif;
        --font-ui: 'Plus Jakarta Sans', -apple-system, sans-serif;
        --font-mono: 'JetBrains Mono', monospace;
    }}
    /* Alert box styling */
    [data-testid="stAlert"], [data-baseweb="notification"], .stAlert {{
        background: #F6F1E3 !important;
        color: #1E1B18 !important;
        border: 1px solid rgba(30, 27, 24, 0.22) !important;
        border-left: 4px solid #B84A27 !important;
    }}
    [data-testid="stAlert"] p, [data-testid="stAlert"] span, [data-testid="stAlert"] div {{
        color: #1E1B18 !important;
    }}

    header, #MainMenu, footer {{
        visibility: hidden !important;
        height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
    }}
    /* Alert box styling */
    [data-testid="stAlert"], [data-baseweb="notification"], .stAlert {{
        background: #F6F1E3 !important;
        color: #1E1B18 !important;
        border: 1px solid rgba(30, 27, 24, 0.22) !important;
        border-left: 4px solid #B84A27 !important;
    }}
    [data-testid="stAlert"] p, [data-testid="stAlert"] span, [data-testid="stAlert"] div {{
        color: #1E1B18 !important;
    }}

    .stApp {{
        background-color: var(--color-bg) !important;
        background-image:
            radial-gradient({p['grid_dot']} 1px, transparent 1px),
            linear-gradient(to right, {p['grid_line']} 1px, transparent 1px),
            linear-gradient(to bottom, {p['grid_line']} 1px, transparent 1px) !important;
        background-size: 24px 24px, 120px 120px, 120px 120px !important;
        color: var(--color-ink) !important;
        font-family: var(--font-ui) !important;
    }}
    /* Alert box styling */
    [data-testid="stAlert"], [data-baseweb="notification"], .stAlert {{
        background: #F6F1E3 !important;
        color: #1E1B18 !important;
        border: 1px solid rgba(30, 27, 24, 0.22) !important;
        border-left: 4px solid #B84A27 !important;
    }}
    [data-testid="stAlert"] p, [data-testid="stAlert"] span, [data-testid="stAlert"] div {{
        color: #1E1B18 !important;
    }}

    h1, h2, h3, .brand-title {{
        font-family: var(--font-display) !important;
        letter-spacing: -0.02em !important;
        color: var(--color-ink) !important;
        font-weight: 800 !important;
    }}
    /* Alert box styling */
    [data-testid="stAlert"], [data-baseweb="notification"], .stAlert {{
        background: #F6F1E3 !important;
        color: #1E1B18 !important;
        border: 1px solid rgba(30, 27, 24, 0.22) !important;
        border-left: 4px solid #B84A27 !important;
    }}
    [data-testid="stAlert"] p, [data-testid="stAlert"] span, [data-testid="stAlert"] div {{
        color: #1E1B18 !important;
    }}

    h4, h5, h6, .sub-heading {{
        font-family: var(--font-ui) !important;
        letter-spacing: -0.01em !important;
        color: var(--color-ink) !important;
        font-weight: 700 !important;
    }}
    /* Alert box styling */
    [data-testid="stAlert"], [data-baseweb="notification"], .stAlert {{
        background: #F6F1E3 !important;
        color: #1E1B18 !important;
        border: 1px solid rgba(30, 27, 24, 0.22) !important;
        border-left: 4px solid #B84A27 !important;
    }}
    [data-testid="stAlert"] p, [data-testid="stAlert"] span, [data-testid="stAlert"] div {{
        color: #1E1B18 !important;
    }}

    p,
    span:not([data-testid="stIconMaterial"]):not(.material-symbols-rounded):not(.material-icons):not([class*="icon"]):not([data-testid*="Icon"]),
    label,
    .text-secondary {{
        font-family: var(--font-ui) !important;
        color: var(--color-muted) !important;
    }}
    /* Alert box styling */
    [data-testid="stAlert"], [data-baseweb="notification"], .stAlert {{
        background: #F6F1E3 !important;
        color: #1E1B18 !important;
        border: 1px solid rgba(30, 27, 24, 0.22) !important;
        border-left: 4px solid #B84A27 !important;
    }}
    [data-testid="stAlert"] p, [data-testid="stAlert"] span, [data-testid="stAlert"] div {{
        color: #1E1B18 !important;
    }}

    [data-testid="stIconMaterial"],
    .material-symbols-rounded,
    .material-icons,
    [data-testid="stExpanderToggleIcon"],
    [data-testid="stExpander"] summary span,
    span[class*="icon"],
    span[data-testid*="Icon"],
    i[class*="icon"] {{
        font-family: 'Material Symbols Rounded', 'Material Icons', sans-serif !important;
        font-weight: normal !important;
        font-style: normal !important;
        font-size: 1.25rem !important;
        line-height: 1 !important;
        letter-spacing: normal !important;
        text-transform: none !important;
        display: inline-block !important;
        white-space: nowrap !important;
        word-wrap: normal !important;
        direction: ltr !important;
        -webkit-font-feature-settings: 'liga' !important;
        -webkit-font-smoothing: antialiased !important;
    }}
    /* Alert box styling */
    [data-testid="stAlert"], [data-baseweb="notification"], .stAlert {{
        background: #F6F1E3 !important;
        color: #1E1B18 !important;
        border: 1px solid rgba(30, 27, 24, 0.22) !important;
        border-left: 4px solid #B84A27 !important;
    }}
    [data-testid="stAlert"] p, [data-testid="stAlert"] span, [data-testid="stAlert"] div {{
        color: #1E1B18 !important;
    }}

    .tech-mono, [data-testid="stMetricValue"], [data-testid="stMetricDelta"], code, pre {{
        font-family: var(--font-mono) !important;
        font-variant-numeric: tabular-nums !important;
        color: var(--color-ink) !important;
    }}
    /* Alert box styling */
    [data-testid="stAlert"], [data-baseweb="notification"], .stAlert {{
        background: #F6F1E3 !important;
        color: #1E1B18 !important;
        border: 1px solid rgba(30, 27, 24, 0.22) !important;
        border-left: 4px solid #B84A27 !important;
    }}
    [data-testid="stAlert"] p, [data-testid="stAlert"] span, [data-testid="stAlert"] div {{
        color: #1E1B18 !important;
    }}

    section[data-testid="stSidebar"] {{
        background-color: {p['sidebar_bg']} !important;
        border-right: 1px solid var(--border-hairline) !important;
    }}
    /* Alert box styling */
    [data-testid="stAlert"], [data-baseweb="notification"], .stAlert {{
        background: #F6F1E3 !important;
        color: #1E1B18 !important;
        border: 1px solid rgba(30, 27, 24, 0.22) !important;
        border-left: 4px solid #B84A27 !important;
    }}
    [data-testid="stAlert"] p, [data-testid="stAlert"] span, [data-testid="stAlert"] div {{
        color: #1E1B18 !important;
    }}

    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2 {{
        font-size: 1.05rem !important;
        text-transform: uppercase !important;
        letter-spacing: 0.06em !important;
        color: var(--color-primary) !important;
        border-bottom: 1px solid var(--border-hairline) !important;
        padding-bottom: 8px !important;
        margin-bottom: 14px !important;
    }}
    /* Alert box styling */
    [data-testid="stAlert"], [data-baseweb="notification"], .stAlert {{
        background: #F6F1E3 !important;
        color: #1E1B18 !important;
        border: 1px solid rgba(30, 27, 24, 0.22) !important;
        border-left: 4px solid #B84A27 !important;
    }}
    [data-testid="stAlert"] p, [data-testid="stAlert"] span, [data-testid="stAlert"] div {{
        color: #1E1B18 !important;
    }}

    .stButton > button {{
        background: var(--surface-card) !important;
        color: var(--color-ink) !important;
        font-family: var(--font-ui) !important;
        font-weight: 600 !important;
        border-radius: 6px !important;
        border: 1px solid var(--border-hairline) !important;
        transition: all 0.22s var(--ease-spring) !important;
        padding: 0.5rem 1.1rem !important;
    }}
    /* Alert box styling */
    [data-testid="stAlert"], [data-baseweb="notification"], .stAlert {{
        background: #F6F1E3 !important;
        color: #1E1B18 !important;
        border: 1px solid rgba(30, 27, 24, 0.22) !important;
        border-left: 4px solid #B84A27 !important;
    }}
    [data-testid="stAlert"] p, [data-testid="stAlert"] span, [data-testid="stAlert"] div {{
        color: #1E1B18 !important;
    }}

    .stButton > button:hover {{
        background: var(--surface-card-hover) !important;
        border-color: var(--color-primary) !important;
        color: var(--color-primary) !important;
        transform: translateY(-1px) !important;
    }}
    /* Alert box styling */
    [data-testid="stAlert"], [data-baseweb="notification"], .stAlert {{
        background: #F6F1E3 !important;
        color: #1E1B18 !important;
        border: 1px solid rgba(30, 27, 24, 0.22) !important;
        border-left: 4px solid #B84A27 !important;
    }}
    [data-testid="stAlert"] p, [data-testid="stAlert"] span, [data-testid="stAlert"] div {{
        color: #1E1B18 !important;
    }}

    .stButton > button[kind="primary"],
    .stButton > button[data-testid="baseButton-primary"] {{
        background: var(--color-primary) !important;
        color: {p['btn_primary_fg']} !important;
        font-weight: 700 !important;
        border: 1px solid var(--color-primary) !important;
        box-shadow: 0 3px 14px rgba(184, 74, 39, 0.28) !important;
    }}
    /* Alert box styling */
    [data-testid="stAlert"], [data-baseweb="notification"], .stAlert {{
        background: #F6F1E3 !important;
        color: #1E1B18 !important;
        border: 1px solid rgba(30, 27, 24, 0.22) !important;
        border-left: 4px solid #B84A27 !important;
    }}
    [data-testid="stAlert"] p, [data-testid="stAlert"] span, [data-testid="stAlert"] div {{
        color: #1E1B18 !important;
    }}

    .stButton > button[kind="primary"] p,
    .stButton > button[data-testid="baseButton-primary"] p,
    .stButton > button[kind="primary"] span,
    .stButton > button[data-testid="baseButton-primary"] span {{
        color: {p['btn_primary_fg']} !important;
    }}
    /* Alert box styling */
    [data-testid="stAlert"], [data-baseweb="notification"], .stAlert {{
        background: #F6F1E3 !important;
        color: #1E1B18 !important;
        border: 1px solid rgba(30, 27, 24, 0.22) !important;
        border-left: 4px solid #B84A27 !important;
    }}
    [data-testid="stAlert"] p, [data-testid="stAlert"] span, [data-testid="stAlert"] div {{
        color: #1E1B18 !important;
    }}

    .stButton > button[kind="primary"]:hover,
    .stButton > button[data-testid="baseButton-primary"]:hover {{
        background: var(--color-accent) !important;
        border-color: var(--color-accent) !important;
        color: {p['btn_primary_fg']} !important;
        transform: translateY(-1px) !important;
    }}
    /* Alert box styling */
    [data-testid="stAlert"], [data-baseweb="notification"], .stAlert {{
        background: #F6F1E3 !important;
        color: #1E1B18 !important;
        border: 1px solid rgba(30, 27, 24, 0.22) !important;
        border-left: 4px solid #B84A27 !important;
    }}
    [data-testid="stAlert"] p, [data-testid="stAlert"] span, [data-testid="stAlert"] div {{
        color: #1E1B18 !important;
    }}

    .stDownloadButton > button {{
        background: var(--surface-card) !important;
        color: var(--color-ink) !important;
        border: 1px solid var(--border-hairline) !important;
        border-radius: 6px !important;
        transition: all 0.2s var(--ease-spring) !important;
    }}
    /* Alert box styling */
    [data-testid="stAlert"], [data-baseweb="notification"], .stAlert {{
        background: #F6F1E3 !important;
        color: #1E1B18 !important;
        border: 1px solid rgba(30, 27, 24, 0.22) !important;
        border-left: 4px solid #B84A27 !important;
    }}
    [data-testid="stAlert"] p, [data-testid="stAlert"] span, [data-testid="stAlert"] div {{
        color: #1E1B18 !important;
    }}

    .stDownloadButton > button:hover {{
        border-color: var(--color-primary) !important;
        color: var(--color-primary) !important;
    }}
    /* Alert box styling */
    [data-testid="stAlert"], [data-baseweb="notification"], .stAlert {{
        background: #F6F1E3 !important;
        color: #1E1B18 !important;
        border: 1px solid rgba(30, 27, 24, 0.22) !important;
        border-left: 4px solid #B84A27 !important;
    }}
    [data-testid="stAlert"] p, [data-testid="stAlert"] span, [data-testid="stAlert"] div {{
        color: #1E1B18 !important;
    }}

    .stTabs [data-baseweb="tab-list"] {{
        background: var(--surface-card) !important;
        border-radius: 8px !important;
        padding: 5px !important;
        gap: 6px !important;
        border: 1px solid var(--border-hairline) !important;
    }}
    /* Alert box styling */
    [data-testid="stAlert"], [data-baseweb="notification"], .stAlert {{
        background: #F6F1E3 !important;
        color: #1E1B18 !important;
        border: 1px solid rgba(30, 27, 24, 0.22) !important;
        border-left: 4px solid #B84A27 !important;
    }}
    [data-testid="stAlert"] p, [data-testid="stAlert"] span, [data-testid="stAlert"] div {{
        color: #1E1B18 !important;
    }}

    .stTabs [data-baseweb="tab"] {{
        color: var(--color-muted) !important;
        border-radius: 6px !important;
        font-family: var(--font-ui) !important;
        font-weight: 600 !important;
        font-size: 0.86rem !important;
        padding: 7px 14px !important;
        border: none !important;
        background: transparent !important;
    }}
    /* Alert box styling */
    [data-testid="stAlert"], [data-baseweb="notification"], .stAlert {{
        background: #F6F1E3 !important;
        color: #1E1B18 !important;
        border: 1px solid rgba(30, 27, 24, 0.22) !important;
        border-left: 4px solid #B84A27 !important;
    }}
    [data-testid="stAlert"] p, [data-testid="stAlert"] span, [data-testid="stAlert"] div {{
        color: #1E1B18 !important;
    }}

    .stTabs [aria-selected="true"] {{
        background: var(--color-primary) !important;
        color: {p['btn_primary_fg']} !important;
    }}
    /* Alert box styling */
    [data-testid="stAlert"], [data-baseweb="notification"], .stAlert {{
        background: #F6F1E3 !important;
        color: #1E1B18 !important;
        border: 1px solid rgba(30, 27, 24, 0.22) !important;
        border-left: 4px solid #B84A27 !important;
    }}
    [data-testid="stAlert"] p, [data-testid="stAlert"] span, [data-testid="stAlert"] div {{
        color: #1E1B18 !important;
    }}

    input, select, textarea, .stTextInput > div > div, [data-baseweb="select"] > div {{
        background-color: {p['input_bg']} !important;
        border: 1px solid var(--border-hairline) !important;
        border-radius: 6px !important;
        color: var(--color-ink) !important;
        font-family: var(--font-ui) !important;
    }}
    /* Alert box styling */
    [data-testid="stAlert"], [data-baseweb="notification"], .stAlert {{
        background: #F6F1E3 !important;
        color: #1E1B18 !important;
        border: 1px solid rgba(30, 27, 24, 0.22) !important;
        border-left: 4px solid #B84A27 !important;
    }}
    [data-testid="stAlert"] p, [data-testid="stAlert"] span, [data-testid="stAlert"] div {{
        color: #1E1B18 !important;
    }}

    [data-testid="stDataFrame"], [data-testid="stExpander"] {{
        background-color: var(--surface-card) !important;
        border: 1px solid var(--border-hairline) !important;
        border-radius: 8px !important;
    }}
    /* Alert box styling */
    [data-testid="stAlert"], [data-baseweb="notification"], .stAlert {{
        background: #F6F1E3 !important;
        color: #1E1B18 !important;
        border: 1px solid rgba(30, 27, 24, 0.22) !important;
        border-left: 4px solid #B84A27 !important;
    }}
    [data-testid="stAlert"] p, [data-testid="stAlert"] span, [data-testid="stAlert"] div {{
        color: #1E1B18 !important;
    }}

    ::-webkit-scrollbar {{ width: 8px; height: 8px; }}
    ::-webkit-scrollbar-track {{ background: var(--color-bg); }}
    ::-webkit-scrollbar-thumb {{ background: var(--border-hairline); border-radius: 4px; }}
    ::-webkit-scrollbar-thumb:hover {{ background: var(--color-primary); }}
    </style>
    """
    st.markdown(custom_css, unsafe_allow_html=True)


def render_brand_header(theme_mode: str = "vellum"):
    """Renders the top architectural technical-plate header."""
    p = get_palette(theme_mode)
    html = f"""
    <div style="display: flex; justify-content: space-between; align-items: flex-end; padding: 14px 0 12px 0; border-bottom: 1px solid {p['hairline']}; margin-bottom: 16px;">
        <div>
            <div style="display: flex; align-items: center; gap: 10px; flex-wrap: wrap;">
                <span style="font-size: 1.65rem; line-height: 1;">🏛️</span>
                <span style="font-family: 'Playfair Display', Georgia, serif; font-size: 2.05rem; font-weight: 800; color: {p['ink']}; letter-spacing: -0.02em;">Vastu Architect <span style="color: {p['primary']}; font-style: italic;">AI</span></span>
                <span style="background: {p['surface']}; border: 1px solid {p['accent']}; color: {p['accent']}; font-family: 'JetBrains Mono', monospace; font-size: 0.66rem; font-weight: 700; padding: 2px 8px; border-radius: 4px; text-transform: uppercase; letter-spacing: 0.06em;">PLATE IV · {p['label']}</span>
            </div>
            <div style="font-family: 'Plus Jakarta Sans', sans-serif; color: {p['muted']}; font-size: 0.86rem; margin-top: 4px;">
                Vedic Vastu Shastra &amp; NBC 2016 Spatial Engine • Live 3D Technical Plate &amp; Orthographic Elevations • AutoCAD DXF &amp; PDF Dossiers
            </div>
        </div>
        <div style="display: flex; gap: 14px; align-items: center;">
            <div style="text-align: right;">
                <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.68rem; color: {p['muted']}; text-transform: uppercase;">Drafting Plate</div>
                <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.80rem; color: {p['accent']}; font-weight: 700;">{p['label']}</div>
            </div>
            <div style="width: 8px; height: 8px; border-radius: 50%; background: {p['primary']};"></div>
        </div>
    </div>
    """
    clean_html = "\n".join(line.strip() for line in html.splitlines() if line.strip())
    st.markdown(clean_html, unsafe_allow_html=True)


def render_journey_stepper(active_step: int = 2, theme_mode: str = "vellum"):
    """Renders a 3-Step Visual Journey Bar matching the active technical-plate palette."""
    p = get_palette(theme_mode)
    steps = [
        (1, "Choose Plot & Budget", "Pick home size, plot dimensions & ₹ target"),
        (2, "Explore 3D & Technical Plates", "Inspect rendered/wireframe/exploded & elevations"),
        (3, "Download CAD, PDF & Static App", "Export DXF, PDF Dossier, Material BOQ & Web Zip"),
    ]

    cards_html = []
    for num, title, subtitle in steps:
        is_active = num == active_step
        is_done = num < active_step
        border = p["accent"] if is_active else (p["primary"] if is_done else p["hairline"])
        bg = p["surface"] if (is_active or is_done) else p["surface_alt"]
        badge_bg = p["primary"] if is_active else (p["accent"] if is_done else p["surface_alt"])
        badge_fg = p["btn_primary_fg"] if (is_active or is_done) else p["muted"]
        title_col = p["ink"] if (is_active or is_done) else p["muted"]

        cards_html.append(f"""
        <div style="flex:1; display:flex; align-items:center; gap:12px; padding:10px 14px; background:{bg}; border:1px solid {border}; border-radius:8px; transition:all 0.25s cubic-bezier(0.22, 1, 0.36, 1);">
            <div style="width:26px; height:26px; border-radius:50%; background:{badge_bg}; color:{badge_fg}; display:flex; align-items:center; justify-content:center; font-family:'JetBrains Mono', monospace; font-weight:700; font-size:0.80rem; flex-shrink:0;">
                {'✓' if is_done else num}
            </div>
            <div style="min-width:0;">
                <div style="font-family:'Plus Jakarta Sans', sans-serif; font-size:0.82rem; font-weight:700; color:{title_col}; line-height:1.2;">{num}. {title}</div>
                <div style="font-family:'Plus Jakarta Sans', sans-serif; font-size:0.70rem; color:{p['muted']}; margin-top:2px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">{subtitle}</div>
            </div>
        </div>
        """)

    stepper_html = f"""
    <div style="display:flex; gap:12px; align-items:stretch; margin-bottom:16px; animation: fadeSlideUp 0.4s cubic-bezier(0.22, 1, 0.36, 1) forwards;">
        {''.join(cards_html)}
    </div>
    """
    clean_html = "\n".join(line.strip() for line in stepper_html.splitlines() if line.strip())
    st.markdown(clean_html, unsafe_allow_html=True)


def render_hud_bento(
    vastu_score: float,
    builtup_sqft: float,
    builtup_sqm: float,
    coverage_pct: float,
    cost_str: str,
    tier: str,
    n_floors: int = 1,
    target_budget_str: Optional[str] = None,
    budget_variance_str: Optional[str] = None,
    theme_mode: str = "vellum"
):
    """Renders 4 Technical-Plate KPI Bento Cards with tabular-nums JetBrains Mono metrics."""
    p = get_palette(theme_mode)
    vastu_label = "Optimal Harmony" if vastu_score >= 85 else ("Acceptable" if vastu_score >= 70 else "Vedic Conflict")
    vastu_color = p["accent"] if vastu_score >= 85 else (p["primary"] if vastu_score >= 70 else p["muted"])
    budget_sub = f"""<div class="bento-meta" style="color: {p['accent']}; margin-bottom: 4px;">Target: {target_budget_str}</div>""" if target_budget_str else ""

    html = textwrap.dedent(f"""
<div id="bento-hud-container" style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 18px;">
    <div class="bento-card" style="--card-glow: {vastu_color}; animation-delay: 40ms;">
        <div class="bento-header">
            <span class="bento-label">VASTU HARMONY</span>
            <span class="bento-icon">🧭</span>
        </div>
        <div class="bento-value" style="color: {vastu_color};">
            {vastu_score:.1f}<span class="bento-sub">/100</span>
        </div>
        <div class="bento-badge" style="color: {vastu_color}; border: 1px solid {vastu_color};">
            ● {vastu_label}
        </div>
    </div>

    <div class="bento-card" style="--card-glow: {p['primary']}; animation-delay: 80ms;">
        <div class="bento-header">
            <span class="bento-label">TOTAL BUILT-UP AREA</span>
            <span class="bento-icon">📐</span>
        </div>
        <div class="bento-value" style="color: {p['ink']};">
            {builtup_sqft:,.0f}<span class="bento-sub"> sq.ft</span>
        </div>
        <div class="bento-meta">
            {builtup_sqm:.1f} m² • {n_floors} Storey{'s' if n_floors > 1 else ''}
        </div>
    </div>

    <div class="bento-card" style="--card-glow: {p['accent']}; animation-delay: 120ms;">
        <div class="bento-header">
            <span class="bento-label">GROUND COVERAGE</span>
            <span class="bento-icon">🏛️</span>
        </div>
        <div class="bento-value" style="color: {p['ink']};">
            {coverage_pct:.1f}%<span class="bento-sub"> of plot</span>
        </div>
        <div class="bento-meta">
            NBC 2016 Limit: ≤ 65.0%
        </div>
    </div>

    <div class="bento-card" style="--card-glow: {p['primary']}; animation-delay: 160ms;">
        <div class="bento-header">
            <span class="bento-label">ESTIMATED BUDGET</span>
            <span class="bento-icon">💰</span>
        </div>
        <div class="bento-value" style="color: {p['ink']};">
            {cost_str}
        </div>
        {budget_sub}
        <div class="bento-badge" style="color: {p['primary']}; border: 1px solid {p['primary']};">
            Tier: {tier} Finishes
        </div>
    </div>
</div>

<style>
@keyframes fadeSlideUp {{
    from {{ opacity: 0; transform: translateY(10px); }}
    to {{ opacity: 1; transform: translateY(0); }}
}}
.bento-card {{
    position: relative;
    background: {p['surface']};
    border: 1px solid {p['hairline']};
    border-radius: 8px;
    padding: 14px 16px;
    transition: transform 0.25s cubic-bezier(0.22, 1, 0.36, 1), border-color 0.25s ease;
    animation: fadeSlideUp 0.45s cubic-bezier(0.22, 1, 0.36, 1) forwards;
    overflow: hidden;
}}
.bento-card:hover {{
    transform: translateY(-2px);
    border-color: var(--card-glow);
}}
.bento-header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }}
.bento-label {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.68rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    color: {p['muted']};
    text-transform: uppercase;
}}
.bento-icon {{ font-size: 0.95rem; opacity: 0.85; }}
.bento-value {{
    font-family: 'JetBrains Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 1.5rem;
    font-weight: 700;
    letter-spacing: -0.025em;
    line-height: 1.15;
    margin-bottom: 6px;
}}
.bento-sub {{ font-size: 0.80rem; font-weight: 500; color: {p['muted']}; }}
.bento-meta {{
    font-family: 'JetBrains Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 0.72rem;
    color: {p['muted']};
}}
.bento-badge {{
    display: inline-block;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.66rem;
    font-weight: 700;
    padding: 2px 7px;
    border-radius: 4px;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    background: {p['surface_alt']};
}}
</style>
""").strip()
    clean_html = "\n".join(line.strip() for line in html.splitlines() if line.strip())
    st.markdown(clean_html, unsafe_allow_html=True)


def render_command_bar_container():
    """CSS helpers for prompt presets."""
    st.markdown("""
    <style>
    .preset-chip {
        display: inline-flex;
        align-items: center;
        border-radius: 20px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.75rem;
    }
    </style>
    """, unsafe_allow_html=True)


def render_interactive_vastu_mandala_svg(floorplan, theme_mode: str = "vellum") -> str:
    """Generates a technical-plate Vastu Purusha Mandala SVG compass widget."""
    p = get_palette(theme_mode)
    svg = textwrap.dedent(f"""
<div style="display:flex; flex-direction:column; align-items:center; justify-content:center; padding:12px; background:{p['surface']}; border:1px solid {p['hairline']}; border-radius:8px;">
    <div style="font-family:'Playfair Display', serif; font-size:0.95rem; font-weight:800; color:{p['ink']}; letter-spacing:0.02em; margin-bottom:6px;">
        VASTU PURUSHA MANDALA (8-ZONE)
    </div>
    <svg viewBox="0 0 320 320" width="290" height="290" style="overflow:visible;">
        <circle cx="160" cy="160" r="142" fill="none" stroke="{p['hairline']}" stroke-width="1" stroke-dasharray="4 4"/>
        <circle cx="160" cy="160" r="105" fill="none" stroke="{p['accent']}" stroke-width="1.2" opacity="0.5"/>
        <circle cx="160" cy="160" r="46" fill="{p['surface_alt']}" stroke="{p['accent']}" stroke-width="1.5"/>
        <line x1="160" y1="20" x2="160" y2="300" stroke="{p['hairline']}" stroke-width="1"/>
        <line x1="20" y1="160" x2="300" y2="160" stroke="{p['hairline']}" stroke-width="1"/>
        <line x1="60" y1="60" x2="260" y2="260" stroke="{p['hairline']}" stroke-width="1"/>
        <line x1="260" y1="60" x2="60" y2="260" stroke="{p['hairline']}" stroke-width="1"/>

        <text x="160" y="156" font-family="'Playfair Display', serif" font-size="9" font-weight="800" fill="{p['accent']}" text-anchor="middle">BRAHMASTHAN</text>
        <text x="160" y="168" font-family="'JetBrains Mono', monospace" font-size="7.5" fill="{p['muted']}" text-anchor="middle">Open Core</text>

        <circle cx="160" cy="46" r="13" fill="{p['surface']}" stroke="{p['accent']}" stroke-width="1.4"/>
        <text x="160" y="49" font-family="'JetBrains Mono', monospace" font-size="9" fill="{p['accent']}" text-anchor="middle" font-weight="700">N</text>
        <text x="160" y="25" font-family="'Plus Jakarta Sans', sans-serif" font-size="8" fill="{p['ink']}" text-anchor="middle">Kubera</text>

        <circle cx="236" cy="84" r="11" fill="{p['surface']}" stroke="{p['accent']}" stroke-width="1.4"/>
        <text x="236" y="87" font-family="'JetBrains Mono', monospace" font-size="8" fill="{p['accent']}" text-anchor="middle" font-weight="700">NE</text>
        <text x="254" y="74" font-family="'Plus Jakarta Sans', sans-serif" font-size="7.5" fill="{p['accent']}" text-anchor="middle">Ishanya</text>

        <circle cx="274" cy="160" r="13" fill="{p['surface']}" stroke="{p['ink']}" stroke-width="1.2"/>
        <text x="274" y="163" font-family="'JetBrains Mono', monospace" font-size="9" fill="{p['ink']}" text-anchor="middle" font-weight="700">E</text>
        <text x="274" y="184" font-family="'Plus Jakarta Sans', sans-serif" font-size="7.5" fill="{p['muted']}" text-anchor="middle">Purva</text>

        <circle cx="236" cy="236" r="11" fill="{p['surface']}" stroke="{p['primary']}" stroke-width="1.4"/>
        <text x="236" y="239" font-family="'JetBrains Mono', monospace" font-size="8" fill="{p['primary']}" text-anchor="middle" font-weight="700">SE</text>
        <text x="252" y="254" font-family="'Plus Jakarta Sans', sans-serif" font-size="7.5" fill="{p['primary']}" text-anchor="middle">Agni</text>

        <circle cx="160" cy="274" r="13" fill="{p['surface']}" stroke="{p['muted']}" stroke-width="1.2"/>
        <text x="160" y="277" font-family="'JetBrains Mono', monospace" font-size="9" fill="{p['muted']}" text-anchor="middle" font-weight="700">S</text>
        <text x="160" y="298" font-family="'Plus Jakarta Sans', sans-serif" font-size="7.5" fill="{p['muted']}" text-anchor="middle">Dakshina</text>

        <circle cx="84" cy="236" r="11" fill="{p['surface']}" stroke="{p['accent']}" stroke-width="1.4"/>
        <text x="84" y="239" font-family="'JetBrains Mono', monospace" font-size="8" fill="{p['accent']}" text-anchor="middle" font-weight="700">SW</text>
        <text x="68" y="254" font-family="'Plus Jakarta Sans', sans-serif" font-size="7.5" fill="{p['accent']}" text-anchor="middle">Nairutya</text>

        <circle cx="46" cy="160" r="13" fill="{p['surface']}" stroke="{p['ink']}" stroke-width="1.2"/>
        <text x="46" y="163" font-family="'JetBrains Mono', monospace" font-size="9" fill="{p['ink']}" text-anchor="middle" font-weight="700">W</text>
        <text x="46" y="184" font-family="'Plus Jakarta Sans', sans-serif" font-size="7.5" fill="{p['muted']}" text-anchor="middle">Paschima</text>

        <circle cx="84" cy="84" r="11" fill="{p['surface']}" stroke="{p['primary']}" stroke-width="1.4"/>
        <text x="84" y="87" font-family="'JetBrains Mono', monospace" font-size="8" fill="{p['primary']}" text-anchor="middle" font-weight="700">NW</text>
        <text x="68" y="74" font-family="'Plus Jakarta Sans', sans-serif" font-size="7.5" fill="{p['primary']}" text-anchor="middle">Vayavya</text>
    </svg>
    <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; color: {p['muted']}; margin-top: 6px;">
        Gold: Spiritual/Stability (NE/SW) • Terracotta: Fire/Air (SE/NW)
    </div>
</div>
""").strip()
    return "\n".join(line.strip() for line in svg.splitlines() if line.strip())


def inject_landing_chrome():
    """Applies full-bleed edge-to-edge layout rules when view_mode == 'landing'."""
    st.markdown("""
    <style>
    section[data-testid="stSidebar"], [data-testid="collapsedControl"] {
        display: none !important;
    }
    .main .block-container, [data-testid="stAppViewBlockContainer"] {
        padding-top: 0rem !important;
        padding-bottom: 0.75rem !important;
        padding-left: 0rem !important;
        padding-right: 0rem !important;
        max-width: 100% !important;
    }
    iframe[title="streamlit_components_v1.html"], iframe {
        border: none !important;
        display: block !important;
    }
    .st-key-bridge_starter, .st-key-bridge_duplex, .st-key-bridge_luxury {
        position: fixed !important;
        left: -9999px !important;
        opacity: 0.01 !important;
        height: 1px !important;
        overflow: hidden !important;
    }
    </style>
    """, unsafe_allow_html=True)
