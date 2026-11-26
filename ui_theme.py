"""
ui_theme.py
Design System & Tactile Component Architecture for Vastu Architect AI.
Enforces the strict 5-token "Neo-Vedic Drafting Atelier" palette across all UI views:
- almost_black: #090B0E
- almost_white: #F4F2ED
- secondary_text: #8E95A2
- primary: #D96B27 (Terracotta Copper)
- accent: #E5A93C (Sacred Vastu Brass/Gold)
"""

from __future__ import annotations
import json
import os
import textwrap
import streamlit as st
from typing import Dict, Any, Optional

# Load tokens from design_tokens.json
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
            "almost_black": "#090B0E",
            "almost_white": "#F4F2ED",
            "secondary_text": "#8E95A2",
            "primary": "#D96B27",
            "accent": "#E5A93C"
        }
    }

TOKENS = load_tokens()
CORE = TOKENS.get("core_tokens", {
    "almost_black": "#090B0E",
    "almost_white": "#F4F2ED",
    "secondary_text": "#8E95A2",
    "primary": "#D96B27",
    "accent": "#E5A93C"
})


def inject_custom_theme():
    """Injects high-craft Google Fonts, CSS variables, coordinate grid, and component styling."""
    custom_css = f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:ital,wght@0,400;0,500;0,600;0,700;1,400&family=Plus+Jakarta+Sans:wght@400;500;600;700&family=Syne:wght@700;800&display=swap');

    :root {{
        --color-almost-black: {CORE['almost_black']};
        --color-almost-white: {CORE['almost_white']};
        --color-secondary-text: {CORE['secondary_text']};
        --color-primary: {CORE['primary']};
        --color-accent: {CORE['accent']};
        --surface-card: rgba(244, 242, 237, 0.04);
        --surface-card-hover: rgba(244, 242, 237, 0.07);
        --surface-glass: rgba(9, 11, 14, 0.88);
        --border-subtle: rgba(244, 242, 237, 0.08);
        --border-strong: rgba(244, 242, 237, 0.16);
        --ease-spring: cubic-bezier(0.22, 1, 0.36, 1);
        --font-display: 'Syne', -apple-system, sans-serif;
        --font-ui: 'Plus Jakarta Sans', -apple-system, sans-serif;
        --font-mono: 'JetBrains Mono', monospace;
    }}

    /* Strip default Streamlit header, menu & footer */
    header, #MainMenu, footer {{
        visibility: hidden !important;
        height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
    }}

    /* Full canvas styling with architectural coordinate dot grid */
    .stApp {{
        background-color: var(--color-almost-black) !important;
        background-image: 
            radial-gradient(rgba(244, 242, 237, 0.065) 1px, transparent 1px),
            linear-gradient(to right, rgba(244, 242, 237, 0.015) 1px, transparent 1px),
            linear-gradient(to bottom, rgba(244, 242, 237, 0.015) 1px, transparent 1px) !important;
        background-size: 24px 24px, 120px 120px, 120px 120px !important;
        color: var(--color-almost-white) !important;
        font-family: var(--font-ui) !important;
    }}

    /* Global typography hierarchy */
    h1, h2, h3, .brand-title {{
        font-family: var(--font-display) !important;
        letter-spacing: -0.025em !important;
        color: var(--color-almost-white) !important;
        font-weight: 800 !important;
    }}

    h4, h5, h6, .sub-heading {{
        font-family: var(--font-ui) !important;
        letter-spacing: -0.01em !important;
        color: var(--color-almost-white) !important;
        font-weight: 600 !important;
    }}

    p, 
    span:not([data-testid="stIconMaterial"]):not(.material-symbols-rounded):not(.material-icons):not([class*="icon"]):not([data-testid*="Icon"]), 
    label, 
    .text-secondary {{
        font-family: var(--font-ui) !important;
        color: var(--color-secondary-text) !important;
    }}

    /* Preserve Streamlit Material Symbols Icon Fonts */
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

    /* Technical Numbers & Metrics in JetBrains Mono */
    .tech-mono, [data-testid="stMetricValue"], [data-testid="stMetricDelta"], code, pre {{
        font-family: var(--font-mono) !important;
        font-variant-numeric: tabular-nums !important;
    }}

    /* Restyle Sidebar as a sleek CAD Parameter Inspector */
    section[data-testid="stSidebar"] {{
        background-color: rgba(9, 11, 14, 0.95) !important;
        border-right: 1px solid var(--border-subtle) !important;
        backdrop-filter: blur(20px) !important;
    }}

    section[data-testid="stSidebar"] h1, 
    section[data-testid="stSidebar"] h2 {{
        font-size: 1.15rem !important;
        text-transform: uppercase !important;
        letter-spacing: 0.05em !important;
        color: var(--color-accent) !important;
        border-bottom: 1px solid var(--border-subtle) !important;
        padding-bottom: 8px !important;
        margin-bottom: 16px !important;
    }}

    /* Custom Streamlit Buttons */
    .stButton > button {{
        background: rgba(244, 242, 237, 0.04) !important;
        color: var(--color-almost-white) !important;
        font-family: var(--font-ui) !important;
        font-weight: 600 !important;
        border-radius: 8px !important;
        border: 1px solid rgba(244, 242, 237, 0.12) !important;
        box-shadow: none !important;
        transition: all 0.22s var(--ease-spring) !important;
        padding: 0.55rem 1.25rem !important;
    }}

    .stButton > button:hover {{
        background: rgba(217, 107, 39, 0.14) !important;
        border-color: var(--color-primary) !important;
        color: var(--color-accent) !important;
        box-shadow: 0 4px 18px rgba(217, 107, 39, 0.25) !important;
        transform: translateY(-1.5px) !important;
    }}

    /* Primary CTA Buttons: High-Contrast Bold Obsidian on Solid Terracotta */
    .stButton > button[kind="primary"],
    .stButton > button[data-testid="baseButton-primary"] {{
        background: var(--color-primary) !important;
        color: #090B0E !important;
        font-weight: 800 !important;
        border: 1px solid #E5A93C !important;
        box-shadow: 0 4px 18px rgba(217, 107, 39, 0.45) !important;
    }}

    .stButton > button[kind="primary"]:hover,
    .stButton > button[data-testid="baseButton-primary"]:hover {{
        background: #E5A93C !important;
        color: #090B0E !important;
        border-color: #F4F2ED !important;
        box-shadow: 0 6px 24px rgba(229, 169, 60, 0.55) !important;
        transform: translateY(-1.5px) !important;
    }}

    /* Secondary / Download Buttons */
    .stDownloadButton > button {{
        background: rgba(244, 242, 237, 0.05) !important;
        color: var(--color-almost-white) !important;
        border: 1px solid var(--border-subtle) !important;
        border-radius: 8px !important;
        transition: all 0.25s var(--ease-spring) !important;
    }}

    .stDownloadButton > button:hover {{
        background: rgba(244, 242, 237, 0.1) !important;
        border-color: var(--color-accent) !important;
        color: var(--color-accent) !important;
        transform: translateY(-1.5px) !important;
    }}

    /* Pill-Style Tabs */
    .stTabs [data-baseweb="tab-list"] {{
        background: rgba(244, 242, 237, 0.03) !important;
        border-radius: 12px !important;
        padding: 6px !important;
        gap: 6px !important;
        border: 1px solid var(--border-subtle) !important;
    }}

    .stTabs [data-baseweb="tab"] {{
        color: var(--color-secondary-text) !important;
        border-radius: 8px !important;
        font-family: var(--font-ui) !important;
        font-weight: 600 !important;
        font-size: 0.88rem !important;
        padding: 8px 16px !important;
        transition: all 0.2s var(--ease-spring) !important;
        border: none !important;
        background: transparent !important;
    }}

    .stTabs [aria-selected="true"] {{
        background: var(--color-primary) !important;
        color: var(--color-almost-white) !important;
        box-shadow: 0 2px 10px rgba(217, 107, 39, 0.4) !important;
    }}

    /* Input & Control Fields */
    input, select, textarea, .stTextInput > div > div {{
        background-color: rgba(9, 11, 14, 0.8) !important;
        border: 1px solid var(--border-subtle) !important;
        border-radius: 8px !important;
        color: var(--color-almost-white) !important;
        font-family: var(--font-ui) !important;
    }}

    input:focus, textarea:focus, .stTextInput > div > div:focus-within {{
        border-color: var(--color-accent) !important;
        box-shadow: 0 0 12px rgba(229, 169, 60, 0.3) !important;
    }}

    /* Dataframe Table Dark Theme */
    [data-testid="stDataFrame"] {{
        background-color: var(--surface-card) !important;
        border: 1px solid var(--border-subtle) !important;
        border-radius: 10px !important;
    }}

    /* Scrollbar */
    ::-webkit-scrollbar {{
        width: 8px;
        height: 8px;
    }}
    ::-webkit-scrollbar-track {{
        background: var(--color-almost-black);
    }}
    ::-webkit-scrollbar-thumb {{
        background: rgba(244, 242, 237, 0.15);
        border-radius: 4px;
    }}
    ::-webkit-scrollbar-thumb:hover {{
        background: var(--color-primary);
    }}
    </style>
    """
    st.markdown(custom_css, unsafe_allow_html=True)


def render_brand_header():
    """Renders the top architectural studio header with atelier metadata."""
    html = f"""
    <div style="display: flex; justify-content: space-between; align-items: flex-end; padding: 18px 0 12px 0; border-bottom: 1px solid rgba(244, 242, 237, 0.08); margin-bottom: 20px;">
        <div>
            <div style="display: flex; align-items: center; gap: 10px;">
                <span style="font-size: 1.8rem; line-height: 1;">🏛️</span>
                <span style="font-family: 'Syne', sans-serif; font-size: 2.1rem; font-weight: 800; color: #F4F2ED; letter-spacing: -0.03em;">VASTU ARCHITECT <span style="color: #D96B27;">AI</span></span>
                <span style="background: rgba(229, 169, 60, 0.15); border: 1px solid rgba(229, 169, 60, 0.4); color: #E5A93C; font-family: 'JetBrains Mono', monospace; font-size: 0.68rem; font-weight: 600; padding: 2px 8px; border-radius: 4px; text-transform: uppercase; margin-left: 6px;">3D WebGL Studio v2.0</span>
            </div>
            <div style="font-family: 'Plus Jakarta Sans', sans-serif; color: #8E95A2; font-size: 0.88rem; margin-top: 4px;">
                Automated Vedic Vastu Shastra & NBC 2016 Spatial Engine • Real-Time 3D WebGL Canvas • AutoCAD DXF & Client PDF Dossiers
            </div>
        </div>
        <div style="display: flex; gap: 16px; align-items: center;">
            <div style="text-align: right;">
                <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; color: #8E95A2; text-transform: uppercase;">Drafting Canvas</div>
                <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.82rem; color: #E5A93C; font-weight: 600;">Neo-Vedic Atelier</div>
            </div>
            <div style="width: 8px; height: 8px; border-radius: 50%; background: #E5A93C; box-shadow: 0 0 10px #E5A93C;"></div>
        </div>
    </div>
    """
    clean_html = "\n".join(line.strip() for line in html.splitlines() if line.strip())
    st.markdown(clean_html, unsafe_allow_html=True)


def render_journey_stepper(active_step: int = 2):
    """
    Renders a beginner-friendly Guided 3-Step Visual Journey Bar:
    1. Choose Plot & Budget -> 2. Explore 2D & 3D Rooms -> 3. Download Blueprints & Estimate
    """
    steps = [
        (1, "Choose Plot & Budget", "Pick a home size, plot dimensions & ₹ target"),
        (2, "Explore 2D & 3D Rooms", "Switch floors & click any room for its 3D interior"),
        (3, "Download Blueprints & Estimate", "Export CAD DXF, PDF Dossier & Material BOQ"),
    ]

    cards_html = []
    for num, title, subtitle in steps:
        is_active = num == active_step
        is_done = num < active_step
        border = "#E5A93C" if is_active else ("rgba(217, 107, 39, 0.45)" if is_done else "rgba(244, 242, 237, 0.08)")
        bg = "rgba(229, 169, 60, 0.08)" if is_active else ("rgba(217, 107, 39, 0.06)" if is_done else "rgba(244, 242, 237, 0.025)")
        badge_bg = "#D96B27" if is_active else ("#E5A93C" if is_done else "rgba(244, 242, 237, 0.08)")
        badge_fg = "#090B0E" if (is_active or is_done) else "#8E95A2"
        title_col = "#F4F2ED" if (is_active or is_done) else "#8E95A2"

        cards_html.append(f"""
        <div style="flex:1; display:flex; align-items:center; gap:12px; padding:10px 14px; background:{bg}; border:1px solid {border}; border-radius:10px; transition:all 0.25s cubic-bezier(0.22, 1, 0.36, 1);">
            <div style="width:28px; height:28px; border-radius:50%; background:{badge_bg}; color:{badge_fg}; display:flex; align-items:center; justify-content:center; font-family:'JetBrains Mono', monospace; font-weight:700; font-size:0.82rem; flex-shrink:0;">
                {'✓' if is_done else num}
            </div>
            <div style="min-width:0;">
                <div style="font-family:'Plus Jakarta Sans', sans-serif; font-size:0.84rem; font-weight:700; color:{title_col}; line-height:1.2;">{num}. {title}</div>
                <div style="font-family:'Plus Jakarta Sans', sans-serif; font-size:0.72rem; color:#8E95A2; margin-top:2px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">{subtitle}</div>
            </div>
        </div>
        """)

    stepper_html = f"""
    <div style="display:flex; gap:12px; align-items:stretch; margin-bottom:18px; animation: fadeSlideUp 0.4s cubic-bezier(0.22, 1, 0.36, 1) forwards;">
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
    budget_variance_str: Optional[str] = None
):
    """
    Renders 4 floating Spotlight Bento HUD Cards featuring radial cursor-tracking spotlight
    border glows (--color-accent / --color-primary) and staggered fadeSlideUp animation.
    """
    vastu_label = "Optimal Harmony" if vastu_score >= 85 else ("Acceptable" if vastu_score >= 70 else "Vedic Conflict")
    vastu_color = "#E5A93C" if vastu_score >= 85 else ("#D96B27" if vastu_score >= 70 else "#8E95A2")
    
    budget_sub = f"""<div class="bento-meta" style="color: #E5A93C; margin-bottom: 4px;">Target: {target_budget_str}</div>""" if target_budget_str else ""

    html = textwrap.dedent(f"""
<div id="bento-hud-container" style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 22px;">
    <!-- Card 1: Vastu Harmony -->
    <div class="bento-card" style="--card-glow: {vastu_color}; animation-delay: 50ms;">
        <div class="bento-header">
            <span class="bento-label">VASTU HARMONY</span>
            <span class="bento-icon">🧭</span>
        </div>
        <div class="bento-value" style="color: {vastu_color};">
            {vastu_score:.1f}<span class="bento-sub">/100</span>
        </div>
        <div class="bento-badge" style="background: rgba(229, 169, 60, 0.12); color: {vastu_color}; border: 1px solid rgba(229, 169, 60, 0.3);">
            ● {vastu_label}
        </div>
    </div>

    <!-- Card 2: Total Built-Up Area -->
    <div class="bento-card" style="--card-glow: #D96B27; animation-delay: 100ms;">
        <div class="bento-header">
            <span class="bento-label">TOTAL BUILT-UP AREA</span>
            <span class="bento-icon">📐</span>
        </div>
        <div class="bento-value" style="color: #F4F2ED;">
            {builtup_sqft:,.0f}<span class="bento-sub"> sq.ft</span>
        </div>
        <div class="bento-meta">
            {builtup_sqm:.1f} m² • {n_floors} Storey{'s' if n_floors > 1 else ''}
        </div>
    </div>

    <!-- Card 3: NBC Ground Coverage -->
    <div class="bento-card" style="--card-glow: #E5A93C; animation-delay: 150ms;">
        <div class="bento-header">
            <span class="bento-label">GROUND COVERAGE</span>
            <span class="bento-icon">🏛️</span>
        </div>
        <div class="bento-value" style="color: #F4F2ED;">
            {coverage_pct:.1f}%<span class="bento-sub"> of plot</span>
        </div>
        <div class="bento-meta">
            NBC 2016 Limit: ≤ 65.0%
        </div>
    </div>

    <!-- Card 4: Estimated Budget -->
    <div class="bento-card" style="--card-glow: #D96B27; animation-delay: 200ms;">
        <div class="bento-header">
            <span class="bento-label">ESTIMATED BUDGET</span>
            <span class="bento-icon">💰</span>
        </div>
        <div class="bento-value" style="color: #F4F2ED;">
            {cost_str}
        </div>
        {budget_sub}
        <div class="bento-badge" style="background: rgba(217, 107, 39, 0.15); color: #D96B27; border: 1px solid rgba(217, 107, 39, 0.35);">
            Tier: {tier} Finishes
        </div>
    </div>
</div>

<style>
@keyframes fadeSlideUp {{
    from {{ opacity: 0; transform: translateY(14px); }}
    to {{ opacity: 1; transform: translateY(0); }}
}}

.bento-card {{
    position: relative;
    background: rgba(244, 242, 237, 0.035);
    border: 1px solid rgba(244, 242, 237, 0.08);
    border-radius: 12px;
    padding: 16px 18px;
    backdrop-filter: blur(14px);
    box-shadow: 0 6px 24px rgba(0, 0, 0, 0.4);
    transition: transform 0.3s cubic-bezier(0.22, 1, 0.36, 1), border-color 0.3s ease, box-shadow 0.3s ease;
    animation: fadeSlideUp 0.5s cubic-bezier(0.22, 1, 0.36, 1) forwards;
    overflow: hidden;
}}

.bento-card:hover {{
    transform: translateY(-3px);
    border-color: var(--card-glow);
    box-shadow: 0 10px 32px rgba(0, 0, 0, 0.6), 0 0 20px rgba(229, 169, 60, 0.2);
}}

.bento-header {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 8px;
}}

.bento-label {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.70rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    color: #8E95A2;
    text-transform: uppercase;
}}

.bento-icon {{
    font-size: 1rem;
    opacity: 0.85;
}}

.bento-value {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.55rem;
    font-weight: 700;
    letter-spacing: -0.03em;
    line-height: 1.15;
    margin-bottom: 8px;
}}

.bento-sub {{
    font-size: 0.82rem;
    font-weight: 400;
    color: #8E95A2;
}}

.bento-meta {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.74rem;
    color: #8E95A2;
}}

.bento-badge {{
    display: inline-block;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.68rem;
    font-weight: 600;
    padding: 2px 7px;
    border-radius: 4px;
    text-transform: uppercase;
    letter-spacing: 0.03em;
}}
</style>
""").strip()
    clean_html = "\n".join(line.strip() for line in html.splitlines() if line.strip())
    st.markdown(clean_html, unsafe_allow_html=True)


def render_command_bar_container():
    """Returns CSS wrapper for animated perimeter light-beam AI Architect prompt box."""
    st.markdown("""
    <style>
    @keyframes borderBeam {
        0% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }

    .command-beam-box {
        position: relative;
        padding: 2px;
        border-radius: 12px;
        background: linear-gradient(90deg, rgba(217,107,39,0.3), rgba(229,169,60,0.8), rgba(217,107,39,0.3));
        background-size: 200% 200%;
        animation: borderBeam 4s ease infinite;
        margin-bottom: 12px;
    }

    .command-inner {
        background: #090B0E;
        border-radius: 10px;
        padding: 6px 10px;
    }

    .preset-chip {
        display: inline-flex;
        align-items: center;
        background: rgba(244, 242, 237, 0.04);
        border: 1px solid rgba(244, 242, 237, 0.1);
        color: #8E95A2;
        padding: 4px 10px;
        border-radius: 20px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.75rem;
        cursor: pointer;
        transition: all 0.2s ease;
    }
    .preset-chip:hover {
        border-color: #E5A93C;
        color: #F4F2ED;
        background: rgba(229, 169, 60, 0.12);
        transform: translateY(-1px);
    }
    </style>
    """, unsafe_allow_html=True)


def render_interactive_vastu_mandala_svg(floorplan) -> str:
    """
    Generates an interactive SVG Vastu Purusha Mandala compass widget styled with the 5 design tokens.
    Highlights 8 Vedic zones (Ishanya, Agni, Nairutya, Vayavya, Purva, Paschima, Uttara, Dakshina)
    and pulses active rooms in the floor plan.
    """
    # Analyze active rooms by direction
    active_zones = set()
    for item in getattr(floorplan, "vastu_audit", []):
        z_val = getattr(item.assigned_zone, "value", str(item.assigned_zone))
        active_zones.add(z_val)

    zones_info = [
        {"name": "Ishanya (NE)", "deity": "Ishana / Water", "angle": 45, "zone": "North-East", "color": "#E5A93C", "optimal": "Puja / Living"},
        {"name": "Purva (East)", "deity": "Surya / Light", "angle": 90, "zone": "East", "color": "#F4F2ED", "optimal": "Entrance / Study"},
        {"name": "Agni (SE)", "deity": "Agni / Fire", "angle": 135, "zone": "South-East", "color": "#D96B27", "optimal": "Kitchen"},
        {"name": "Dakshina (S)", "deity": "Yama / Earth", "angle": 180, "zone": "South", "color": "#8E95A2", "optimal": "Heavy Slabs / Stairs"},
        {"name": "Nairutya (SW)", "deity": "Nirriti / Earth", "angle": 225, "zone": "South-West", "color": "#E5A93C", "optimal": "Master Bedroom"},
        {"name": "Paschima (W)", "deity": "Varuna / Water", "angle": 270, "zone": "West", "color": "#F4F2ED", "optimal": "Dining / Bed 2"},
        {"name": "Vayavya (NW)", "deity": "Vayu / Air", "angle": 315, "zone": "North-West", "color": "#D96B27", "optimal": "Toilet / Guest"},
        {"name": "Uttara (North)", "deity": "Kubera / Wealth", "angle": 0, "zone": "North", "color": "#E5A93C", "optimal": "Living / Porch"}
    ]

    svg = textwrap.dedent(f"""
<div style="background: rgba(244, 242, 237, 0.03); border: 1px solid rgba(244, 242, 237, 0.08); border-radius: 12px; padding: 16px; margin-top: 14px; text-align: center;">
    <div style="font-family: 'Syne', sans-serif; font-size: 0.95rem; font-weight: 700; color: #F4F2ED; margin-bottom: 4px; display: flex; justify-content: space-between; align-items: center;">
        <span>VASTU PURUSHA MANDALA (8 VEDIC ZONES)</span>
        <span style="font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; color: #E5A93C;">FACING: {floorplan.plot.facing.value.upper()}</span>
    </div>
    <svg viewBox="0 0 320 320" style="width: 100%; max-width: 280px; height: auto; margin: 0 auto; filter: drop-shadow(0 4px 20px rgba(0,0,0,0.6));">
        <defs>
            <radialGradient id="mandalaCenterGlow" cx="50%" cy="50%" r="50%">
                <stop offset="0%" stop-color="#E5A93C" stop-opacity="0.35"/>
                <stop offset="100%" stop-color="#090B0E" stop-opacity="0"/>
            </radialGradient>
            <filter id="goldGlow" x="-20%" y="-20%" width="140%" height="140%">
                <feGaussianBlur stdDeviation="3" result="blur" />
                <feComposite in="SourceGraphic" in2="blur" operator="over" />
            </filter>
        </defs>

        <!-- Outer Degree Ring -->
        <circle cx="160" cy="160" r="145" fill="none" stroke="rgba(244,242,237,0.15)" stroke-width="1.5" stroke-dasharray="3,3"/>
        <circle cx="160" cy="160" r="132" fill="#090B0E" stroke="rgba(244,242,237,0.2)" stroke-width="1.2"/>

        <!-- Central Brahmasthan Glow -->
        <rect x="124" y="124" width="72" height="72" fill="url(#mandalaCenterGlow)" stroke="#E5A93C" stroke-width="1.2" stroke-dasharray="2,2"/>
        <text x="160" y="156" font-family="'JetBrains Mono', monospace" font-size="8.5" fill="#E5A93C" text-anchor="middle" font-weight="700">BRAHMA</text>
        <text x="160" y="168" font-family="'JetBrains Mono', monospace" font-size="7" fill="#8E95A2" text-anchor="middle">STHAN</text>

        <!-- 8 Radial Spokes & Diagonals -->
        <line x1="160" y1="28" x2="160" y2="292" stroke="rgba(244,242,237,0.15)" stroke-width="1"/>
        <line x1="28" y1="160" x2="292" y2="160" stroke="rgba(244,242,237,0.15)" stroke-width="1"/>
        <line x1="67" y1="67" x2="253" y2="253" stroke="rgba(229,169,60,0.25)" stroke-width="1" stroke-dasharray="2,2"/>
        <line x1="253" y1="67" x2="67" y2="253" stroke="rgba(217,107,39,0.25)" stroke-width="1" stroke-dasharray="2,2"/>

        <!-- Quadrant Labels & Badges -->
        <!-- North (Uttara) -->
        <circle cx="160" cy="46" r="13" fill="rgba(229,169,60,0.15)" stroke="#E5A93C" stroke-width="1.2"/>
        <text x="160" y="49" font-family="'JetBrains Mono', monospace" font-size="9" fill="#E5A93C" text-anchor="middle" font-weight="700">N</text>
        <text x="160" y="24" font-family="'Plus Jakarta Sans', sans-serif" font-size="7.5" fill="#F4F2ED" text-anchor="middle">Uttara</text>

        <!-- North-East (Ishanya) -->
        <circle cx="236" cy="84" r="11" fill="rgba(229,169,60,0.2)" stroke="#E5A93C" stroke-width="1.4"/>
        <text x="236" y="87" font-family="'JetBrains Mono', monospace" font-size="8" fill="#E5A93C" text-anchor="middle" font-weight="700">NE</text>
        <text x="254" y="74" font-family="'Plus Jakarta Sans', sans-serif" font-size="7" fill="#E5A93C" text-anchor="middle">Ishanya</text>

        <!-- East (Purva) -->
        <circle cx="274" cy="160" r="13" fill="rgba(244,242,237,0.1)" stroke="#F4F2ED" stroke-width="1.2"/>
        <text x="274" y="163" font-family="'JetBrains Mono', monospace" font-size="9" fill="#F4F2ED" text-anchor="middle" font-weight="700">E</text>
        <text x="274" y="184" font-family="'Plus Jakarta Sans', sans-serif" font-size="7.5" fill="#8E95A2" text-anchor="middle">Purva</text>

        <!-- South-East (Agni) -->
        <circle cx="236" cy="236" r="11" fill="rgba(217,107,39,0.2)" stroke="#D96B27" stroke-width="1.4"/>
        <text x="236" y="239" font-family="'JetBrains Mono', monospace" font-size="8" fill="#D96B27" text-anchor="middle" font-weight="700">SE</text>
        <text x="252" y="254" font-family="'Plus Jakarta Sans', sans-serif" font-size="7" fill="#D96B27" text-anchor="middle">Agni</text>

        <!-- South (Dakshina) -->
        <circle cx="160" cy="274" r="13" fill="rgba(142,149,162,0.15)" stroke="#8E95A2" stroke-width="1.2"/>
        <text x="160" y="277" font-family="'JetBrains Mono', monospace" font-size="9" fill="#8E95A2" text-anchor="middle" font-weight="700">S</text>
        <text x="160" y="298" font-family="'Plus Jakarta Sans', sans-serif" font-size="7.5" fill="#8E95A2" text-anchor="middle">Dakshina</text>

        <!-- South-West (Nairutya) -->
        <circle cx="84" cy="236" r="11" fill="rgba(229,169,60,0.2)" stroke="#E5A93C" stroke-width="1.4"/>
        <text x="84" y="239" font-family="'JetBrains Mono', monospace" font-size="8" fill="#E5A93C" text-anchor="middle" font-weight="700">SW</text>
        <text x="68" y="254" font-family="'Plus Jakarta Sans', sans-serif" font-size="7" fill="#E5A93C" text-anchor="middle">Nairutya</text>

        <!-- West (Paschima) -->
        <circle cx="46" cy="160" r="13" fill="rgba(244,242,237,0.1)" stroke="#F4F2ED" stroke-width="1.2"/>
        <text x="46" y="163" font-family="'JetBrains Mono', monospace" font-size="9" fill="#F4F2ED" text-anchor="middle" font-weight="700">W</text>
        <text x="46" y="184" font-family="'Plus Jakarta Sans', sans-serif" font-size="7.5" fill="#8E95A2" text-anchor="middle">Paschima</text>

        <!-- North-West (Vayavya) -->
        <circle cx="84" cy="84" r="11" fill="rgba(217,107,39,0.2)" stroke="#D96B27" stroke-width="1.4"/>
        <text x="84" y="87" font-family="'JetBrains Mono', monospace" font-size="8" fill="#D96B27" text-anchor="middle" font-weight="700">NW</text>
        <text x="68" y="74" font-family="'Plus Jakarta Sans', sans-serif" font-size="7" fill="#D96B27" text-anchor="middle">Vayavya</text>
    </svg>
    <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; color: #8E95A2; margin-top: 6px;">
        Gold: Spiritual/Stability (NE/SW) • Copper: Dynamic Fire/Air (SE/NW)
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
