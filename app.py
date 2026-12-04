"""
app.py
Vastu Architect AI — Autonomous Generative BIM & Vedic Architecture Studio.
Synchronized Split 2D CAD Blueprint + 3D WebGL Studio, AI Interior Design Engine,
Vastu Shastra Compliance, NBC 2016 Bylaws, and Material BOQ Cost Estimator.
Strictly Enforces our 5-Token Architectural Design System:
  #090B0E, #F4F2ED, #8E95A2, #D96B27, #E5A93C
"""

from __future__ import annotations
import os
import json
import shutil
import pandas as pd
import streamlit as st

from models.house_schema import PlotInput, CompassDirection, UnitType, FloorPlan
from floorplan_engine import generate_vastu_layout
from drawing_exporter import render_floorplan_2d, export_floorplan_dxf, export_architectural_pdf
import importlib
import ai_assistant as _ai_assistant_mod
if not hasattr(_ai_assistant_mod, "parse_custom_requirements_with_eligibility"):
    _ai_assistant_mod = importlib.reload(_ai_assistant_mod)
from ai_assistant import (
    parse_natural_language_requirements,
    parse_custom_requirements_with_eligibility,
    explain_design_choices,
    explain_and_optimize_vastu
)
from vastu_engine import get_zone_summary
from blender_generator import generate_3d_house_model, find_blender_binary, generate_python_glb_and_dual_views
from map_analyzer import analyze_uploaded_house_map, build_floorplan_from_map_report
from building_rules import evaluate_amenity_eligibility
from architectural_team import run_specialist_team_audit
from ui_theme import (
    inject_custom_theme,
    inject_landing_chrome,
    render_brand_header,
    render_journey_stepper,
    render_hud_bento,
    render_command_bar_container,
    render_interactive_vastu_mandala_svg
)
from landing_showcase import render_landing_showcase
from viewer_3d import render_interactive_3d_viewer
from interior_designer import (
    generate_interior_plan,
    get_available_styles,
    get_style_details,
    DEFAULT_STYLE
)
from cost_estimator import estimate_interior_cost


def clean_html(raw: str) -> str:
    """Strip leading indentation from multiline HTML so Streamlit Markdown never renders <pre><code> blocks."""
    return " ".join(line.strip() for line in raw.splitlines() if line.strip())


def _apply_preset_and_enter_studio(preset_key: str | None = None):
    """Configures plot_params and floorplan for an optional quick-launch preset and enters 'studio' mode."""
    presets = {
        "starter": {
            "width": 25.0, "length": 45.0, "unit": "Feet", "facing": CompassDirection.EAST.value,
            "bhk": 2, "bathrooms": 2, "floors": 1, "budget_lakhs": 25.0,
            "parking": True, "swimming_pool": False, "home_theater": False, "pooja_room": True,
            "tier": "Economy", "style": "Modern Minimalist"
        },
        "duplex": {
            "width": 30.0, "length": 50.0, "unit": "Feet", "facing": CompassDirection.NORTH.value,
            "bhk": 3, "bathrooms": 3, "floors": 2, "budget_lakhs": 55.0,
            "parking": True, "swimming_pool": False, "home_theater": False, "pooja_room": True,
            "tier": "Standard", "style": "Neo-Vedic Teak & Brass"
        },
        "luxury": {
            "width": 40.0, "length": 60.0, "unit": "Feet", "facing": CompassDirection.NORTH.value,
            "bhk": 4, "bathrooms": 4, "floors": 3, "budget_lakhs": 110.0,
            "parking": True, "swimming_pool": True, "home_theater": True, "pooja_room": True,
            "tier": "Premium", "style": "Neo-Vedic Teak & Brass"
        },
    }
    if preset_key in presets:
        cfg = presets[preset_key]
        st.session_state.plot_params.update(cfg)
        p_in = PlotInput(
            plot_width=cfg["width"],
            plot_length=cfg["length"],
            unit=UnitType.FEET,
            facing=CompassDirection(cfg["facing"]),
            target_bhk=cfg["bhk"],
            target_bathrooms=cfg["bathrooms"],
            target_budget_lakhs=cfg["budget_lakhs"],
            floors=cfg["floors"],
            include_parking=cfg["parking"],
            include_swimming_pool=cfg["swimming_pool"],
            include_home_theater=cfg["home_theater"],
            include_pooja_room=cfg["pooja_room"],
            budget_tier=cfg["tier"],
            interior_style=cfg["style"]
        )
        st.session_state.floorplan = generate_vastu_layout(p_in)
        st.session_state.last_opt_report = None
        st.session_state.last_opt_explanation = None

    st.session_state.view_mode = "studio"


def main():
    st.set_page_config(
        page_title="Vastu Architect AI — Synchronized 2D/3D Studio",
        page_icon="🏛️",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    # Initialize Session State
    if "theme_mode" not in st.session_state:
        st.session_state.theme_mode = "vellum"

    if "view_mode" not in st.session_state:
        st.session_state.view_mode = "landing"

    if "plot_params" not in st.session_state:
        st.session_state.plot_params = {
            "width": 30.0,
            "length": 50.0,
            "unit": "Feet",
            "facing": CompassDirection.NORTH.value,
            "bhk": 3,
            "bathrooms": 3,
            "floors": 2,
            "budget_lakhs": 55.0,
            "parking": True,
            "swimming_pool": False,
            "home_theater": False,
            "pooja_room": True,
            "tier": "Standard",
            "style": DEFAULT_STYLE
        }

    # Handle Query-Param Handoff (?view=studio&preset=...) BEFORE theme injection
    if st.query_params.get("view") == "studio":
        preset_q = st.query_params.get("preset")
        _apply_preset_and_enter_studio(preset_q)
        st.session_state["view_mode"] = "studio"
        st.query_params.clear()

    theme_mode = st.session_state.theme_mode
    # Inject Editorial Vellum / Evening Dusk Theme
    inject_custom_theme(theme_mode, view_mode=st.session_state.get("view_mode", "landing"))

    # =========================================================================
    # VIEW MODE 1: OPENING INTRO & SCROLL-CHOREOGRAPHED LANDING SHOWCASE
    # =========================================================================
    if st.session_state.view_mode == "landing":
        inject_landing_chrome("landing")
        launch_payload = render_landing_showcase()
        if isinstance(launch_payload, dict) and launch_payload.get("view") == "studio":
            preset_val = launch_payload.get("preset") or None
            _apply_preset_and_enter_studio(preset_val)
            st.session_state["view_mode"] = "studio"
            st.rerun()
        return

    # =========================================================================
    # VIEW MODE 2: MAIN 3-WINDOW ARCHITECTURAL STUDIO
    # =========================================================================
    # Studio Header with Theme Toggle ("Evening Dusk" <-> "Vellum") and "← Overview" pill
    hdr_col, th_col, ov_col = st.columns([5.6, 1.3, 1.0])
    with hdr_col:
        render_brand_header(theme_mode=theme_mode)
    with th_col:
        st.markdown("<div style='height: 24px;'></div>", unsafe_allow_html=True)
        toggle_lbl = "🌙 Evening Dusk" if theme_mode == "vellum" else "📜 Vellum Plate"
        if st.button(toggle_lbl, key="studio_theme_toggle", use_container_width=True):
            st.session_state.theme_mode = "dusk" if theme_mode == "vellum" else "vellum"
            st.rerun()
    with ov_col:
        st.markdown("<div style='height: 24px;'></div>", unsafe_allow_html=True)
        if st.button("← Overview", key="studio_back_overview", use_container_width=True):
            st.query_params.clear()
            st.session_state["view_mode"] = "landing"
            st.rerun()

    # Guided 3-Step Visual Journey Bar
    render_journey_stepper(active_step=2, theme_mode=theme_mode)

    if st.session_state.get("map_build_notice"):
        st.success(st.session_state["map_build_notice"])
    if st.session_state.get("custom_req_notice"):
        st.info(st.session_state["custom_req_notice"])

    # Simple vs. Pro Mode Toggle Bar
    mode_c1, mode_c2 = st.columns([3.5, 1.5])
    with mode_c1:
        st.markdown(
            "<div style='font-family: \"Plus Jakarta Sans\", sans-serif; font-size: 0.88rem; color: var(--color-muted); padding-top: 6px;'>"
            "Start with a <strong style='color:var(--color-ink);'>Quick-Start Home Card</strong> or adjust the sliders below — click any room on the plate to inspect it in 3D."
            "</div>",
            unsafe_allow_html=True
        )
    with mode_c2:
        studio_mode = st.radio(
            "Studio Mode",
            ["✨ Beginner Mode", "🛠️ Pro CAD Mode"],
            index=0,
            horizontal=True,
            label_visibility="collapsed",
            key="studio_mode_toggle"
        )
    is_pro_mode = (studio_mode == "🛠️ Pro CAD Mode")

    # Handle preset quick chips
    preset_triggered = None
    if "preset_prompt" in st.session_state and st.session_state.preset_prompt:
        preset_triggered = st.session_state.preset_prompt
        st.session_state.preset_prompt = None

    # PRO CAD MODE ONLY: AI Command Bar & Architectural Presets
    if is_pro_mode:
        c_in, c_btn = st.columns([5, 1])
        with c_in:
            ai_prompt_val = st.text_input(
                "Natural Language AI Architect Prompt",
                placeholder="Type your dream house specs (e.g. 'Design a 40x60 North 4BHK 3-storey with pool, theater, and ₹110L budget')",
                label_visibility="collapsed",
                key="ai_prompt_input"
            )
        with c_btn:
            ai_submit_btn = st.button("✨ Synthesize", type="primary", use_container_width=True)

        p_col1, p_col2, p_col3, p_col4 = st.columns(4)
        with p_col1:
            if st.button("🏷️ 30×50 East 3BHK Japandi", use_container_width=True):
                st.session_state.preset_prompt = "Design a 30x50 East-facing 3BHK duplex with Warm Japandi interiors, parking and pooja room"
                st.rerun()
        with p_col2:
            if st.button("🏷️ 25×45 South 2BHK Minimal", use_container_width=True):
                st.session_state.preset_prompt = "Design a 25x45 South-facing 2BHK single floor house with Modern Minimalist interiors and car parking"
                st.rerun()
        with p_col3:
            if st.button("🏷️ 40×60 North 4BHK (Pool + Theater)", use_container_width=True):
                st.session_state.preset_prompt = "Design a 40x60 North-facing 4BHK luxury duplex villa with pool, theater, parking, and Neo-Vedic Teak & Brass interiors at ₹110L budget"
                st.rerun()
        with p_col4:
            if st.button("🏷️ 35×55 West Contemporary", use_container_width=True):
                st.session_state.preset_prompt = "Design a 35x55 West-facing 3BHK duplex with Contemporary Indian interiors, balcony and pooja room"
                st.rerun()
    else:
        ai_prompt_val = None
        ai_submit_btn = False

    # BEGINNER MODE: Visual Quick-Start Home Cards
    if not is_pro_mode:
        st.markdown(
            "<div style='font-family: \"JetBrains Mono\", monospace; font-size: 0.72rem; color: var(--color-accent); text-transform: uppercase; letter-spacing: 0.08em; margin: 10px 0 8px 0;'>"
            "⚡ Quick-Start Home Templates (One-Click Generate)"
            "</div>",
            unsafe_allow_html=True
        )
        qc1, qc2, qc3 = st.columns(3)
        with qc1:
            st.markdown(
                "<div style='background: var(--surface-card); border: 1px solid var(--border-hairline); border-radius: 8px; padding: 12px 14px; margin-bottom: 8px;'>"
                "<div style='font-family: \"Playfair Display\", Georgia, serif; font-weight: 800; color: var(--color-ink); font-size: 0.98rem;'>🏡 Starter 2BHK • ₹25L</div>"
                "<div style='font-family: \"JetBrains Mono\", monospace; font-size: 0.72rem; color: var(--color-muted); margin-top: 3px;'>25×45 ft • 1 Floor • Modern Minimalist</div>"
                "</div>",
                unsafe_allow_html=True
            )
            if st.button("Select Starter 2BHK", key="qs_starter", use_container_width=True):
                st.session_state.plot_params.update({
                    "width": 25.0, "length": 45.0, "unit": "Feet", "facing": CompassDirection.EAST.value,
                    "bhk": 2, "bathrooms": 2, "floors": 1, "budget_lakhs": 25.0,
                    "parking": True, "swimming_pool": False, "home_theater": False, "pooja_room": True,
                    "tier": "Economy", "style": "Modern Minimalist"
                })
                p_in = PlotInput(
                    plot_width=25.0, plot_length=45.0, unit=UnitType.FEET, facing=CompassDirection.EAST,
                    target_bhk=2, target_bathrooms=2, target_budget_lakhs=25.0, floors=1,
                    include_parking=True, budget_tier="Economy", interior_style="Modern Minimalist"
                )
                st.session_state.floorplan = generate_vastu_layout(p_in)
                for _wk in ("brief_w", "brief_l", "brief_budget", "brief_floors", "brief_park", "brief_pool", "brief_theater", "brief_puja", "side_w", "side_l", "side_floors", "side_park", "side_pool", "side_theater"):
                    st.session_state.pop(_wk, None)
                st.rerun()

        with qc2:
            st.markdown(
                "<div style='background: var(--surface-card); border: 1px solid var(--color-accent); border-radius: 8px; padding: 12px 14px; margin-bottom: 8px;'>"
                "<div style='font-family: \"Playfair Display\", Georgia, serif; font-weight: 800; color: var(--color-accent); font-size: 0.98rem;'>🏛️ Vastu 3BHK Duplex • ₹55L</div>"
                "<div style='font-family: \"JetBrains Mono\", monospace; font-size: 0.72rem; color: var(--color-muted); margin-top: 3px;'>30×50 ft • 2 Floors • Neo-Vedic Teak &amp; Brass</div>"
                "</div>",
                unsafe_allow_html=True
            )
            if st.button("Select Vastu 3BHK Duplex", key="qs_duplex", use_container_width=True):
                st.session_state.plot_params.update({
                    "width": 30.0, "length": 50.0, "unit": "Feet", "facing": CompassDirection.NORTH.value,
                    "bhk": 3, "bathrooms": 3, "floors": 2, "budget_lakhs": 55.0,
                    "parking": True, "swimming_pool": False, "home_theater": False, "pooja_room": True,
                    "tier": "Standard", "style": "Neo-Vedic Teak & Brass"
                })
                p_in = PlotInput(
                    plot_width=30.0, plot_length=50.0, unit=UnitType.FEET, facing=CompassDirection.NORTH,
                    target_bhk=3, target_bathrooms=3, target_budget_lakhs=55.0, floors=2,
                    include_parking=True, budget_tier="Standard", interior_style="Neo-Vedic Teak & Brass"
                )
                st.session_state.floorplan = generate_vastu_layout(p_in)
                for _wk in ("brief_w", "brief_l", "brief_budget", "brief_floors", "brief_park", "brief_pool", "brief_theater", "brief_puja", "side_w", "side_l", "side_floors", "side_park", "side_pool", "side_theater"):
                    st.session_state.pop(_wk, None)
                st.rerun()

        with qc3:
            st.markdown(
                "<div style='background: var(--surface-card); border: 1px solid var(--color-primary); border-radius: 8px; padding: 12px 14px; margin-bottom: 8px;'>"
                "<div style='font-family: \"Playfair Display\", Georgia, serif; font-weight: 800; color: var(--color-primary); font-size: 0.98rem;'>💎 Luxury 4BHK Villa • ₹1.1Cr</div>"
                "<div style='font-family: \"JetBrains Mono\", monospace; font-size: 0.72rem; color: var(--color-muted); margin-top: 3px;'>40×60 ft • G+2 • Pool &amp; Home Cinema</div>"
                "</div>",
                unsafe_allow_html=True
            )
            if st.button("Select Luxury 4BHK Villa", key="qs_luxury", use_container_width=True):
                st.session_state.plot_params.update({
                    "width": 40.0, "length": 60.0, "unit": "Feet", "facing": CompassDirection.NORTH.value,
                    "bhk": 4, "bathrooms": 4, "floors": 3, "budget_lakhs": 110.0,
                    "parking": True, "swimming_pool": True, "home_theater": True, "pooja_room": True,
                    "tier": "Premium", "style": "Neo-Vedic Teak & Brass"
                })
                p_in = PlotInput(
                    plot_width=40.0, plot_length=60.0, unit=UnitType.FEET, facing=CompassDirection.NORTH,
                    target_bhk=4, target_bathrooms=4, target_budget_lakhs=110.0, floors=3,
                    include_parking=True, include_swimming_pool=True, include_home_theater=True,
                    budget_tier="Premium", interior_style="Neo-Vedic Teak & Brass"
                )
                st.session_state.floorplan = generate_vastu_layout(p_in)
                for _wk in ("brief_w", "brief_l", "brief_budget", "brief_floors", "brief_park", "brief_pool", "brief_theater", "brief_puja", "side_w", "side_l", "side_floors", "side_park", "side_pool", "side_theater"):
                    st.session_state.pop(_wk, None)
                st.rerun()

    prompt_to_run = preset_triggered or (ai_prompt_val if ai_submit_btn else None)
    if prompt_to_run:
        with st.spinner("AI Architect is synthesizing spatial requirements and optimizing Vedic energy lines..."):
            parsed = parse_natural_language_requirements(prompt_to_run)
            st.session_state.plot_params = {
                "width": parsed.plot_width,
                "length": parsed.plot_length,
                "unit": "Feet" if parsed.unit == UnitType.FEET else "Meters",
                "facing": parsed.facing.value,
                "bhk": parsed.target_bhk,
                "bathrooms": getattr(parsed, "target_bathrooms", min(parsed.target_bhk, 4)),
                "floors": parsed.floors,
                "budget_lakhs": getattr(parsed, "target_budget_lakhs", 65.0),
                "parking": parsed.include_parking,
                "swimming_pool": getattr(parsed, "include_swimming_pool", False),
                "home_theater": getattr(parsed, "include_home_theater", False),
                "pooja_room": getattr(parsed, "include_pooja_room", True),
                "tier": parsed.budget_tier,
                "style": getattr(parsed, "interior_style", DEFAULT_STYLE)
            }
            st.session_state.floorplan = generate_vastu_layout(parsed)
            st.session_state.last_opt_report = None
            st.session_state.last_opt_explanation = None
            st.success(
                f"✨ Generated: {parsed.plot_width:.1f} × {parsed.plot_length:.1f} {parsed.unit.value}, "
                f"{parsed.facing.value}-facing, {parsed.target_bhk}BHK ({parsed.floors} Storey) with "
                f"'{getattr(parsed, 'interior_style', DEFAULT_STYLE)}' interior style."
            )
            st.rerun()

    # -------------------------------------------------------------------------
    # MAIN PAGE: PROJECT BRIEF & BUDGET CONFIGURATOR PANEL
    # -------------------------------------------------------------------------
    params = st.session_state.plot_params

    st.markdown(clean_html("""
    <div style="background: var(--surface-card); border: 1px solid var(--border-hairline); border-radius: 8px; padding: 14px 18px 8px 18px; margin: 14px 0 12px 0;">
        <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border-hairline); padding-bottom: 6px; margin-bottom: 10px;">
            <div style="display: flex; align-items: center; gap: 8px;">
                <span style="font-size: 1.15rem;">📋</span>
                <span style="font-family: 'Playfair Display', Georgia, serif; font-size: 1.05rem; font-weight: 800; color: var(--color-ink); letter-spacing: -0.01em;">1. CHOOSE PLOT, ROOMS &amp; BUDGET</span>
            </div>
            <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; color: var(--color-accent);">
                Plain-English Controls • Auto-Calibrated Amenities
            </div>
        </div>
    </div>
    """), unsafe_allow_html=True)

    r1_c1, r1_c2, r1_c3, r1_c4 = st.columns([1.1, 1.3, 1.3, 2.3])
    with r1_c1:
        unit_choice = st.radio("Unit", ["Feet", "Meters"], index=0 if params.get("unit") == "Feet" else 1, horizontal=True, key="brief_unit")
        active_unit = UnitType.FEET if unit_choice == "Feet" else UnitType.METERS
    with r1_c2:
        brief_w = st.slider(
            f"Plot Width ({unit_choice})",
            min_value=15.0 if active_unit == UnitType.FEET else 5.0,
            max_value=120.0 if active_unit == UnitType.FEET else 40.0,
            value=min(120.0, float(params.get("width", 30.0))),
            step=1.0,
            key="brief_w"
        )
    with r1_c3:
        brief_l = st.slider(
            f"Plot Length ({unit_choice})",
            min_value=20.0 if active_unit == UnitType.FEET else 6.0,
            max_value=150.0 if active_unit == UnitType.FEET else 50.0,
            value=min(150.0, float(params.get("length", 50.0))),
            step=1.0,
            key="brief_l"
        )
    with r1_c4:
        facing_opts = [
            CompassDirection.NORTH.value,
            CompassDirection.EAST.value,
            CompassDirection.NORTH_EAST.value,
            CompassDirection.NORTH_WEST.value,
            CompassDirection.WEST.value,
            CompassDirection.SOUTH.value,
            CompassDirection.SOUTH_EAST.value,
            CompassDirection.SOUTH_WEST.value,
        ]
        curr_facing = params.get("facing", CompassDirection.NORTH.value)
        brief_facing = st.selectbox("Plot Facing (Entry Road)", facing_opts, index=facing_opts.index(curr_facing) if curr_facing in facing_opts else 0, key="brief_facing")

    r2_c1, r2_c2, r2_c3, r2_c4 = st.columns([1.2, 1.2, 1.3, 2.3])
    with r2_c1:
        brief_bhk = st.slider("Bedrooms", 1, 6, min(6, max(1, int(params.get("bhk", 3)))), format="%d BHK", key="brief_bhk")
    with r2_c2:
        brief_baths = st.slider("Bathrooms", 1, 6, min(6, max(1, int(params.get("bathrooms", 3)))), format="%d Baths", key="brief_baths")
    with r2_c3:
        curr_f = int(params.get("floors", 2))
        f_opts = [1, 2, 3]
        brief_floors = st.selectbox("Floors", f_opts, index=f_opts.index(curr_f) if curr_f in f_opts else 1, format_func=lambda x: f"{x} Floor{'s (G+' + str(x-1) + ')' if x > 1 else ' (Ground Only)'}", key="brief_floors")
    with r2_c4:
        curr_b = float(params.get("budget_lakhs", 55.0))
        brief_budget = st.slider("Target Budget (₹ Lakhs)", 15.0, 250.0, curr_b, step=2.5, format="₹ %.1f L", key="brief_budget")
        if brief_budget < 40.0:
            st.caption("🏷️ **Economy Spec** (Standard Masonry & Basic Finishes)")
            inferred_tier = "Economy"
        elif brief_budget <= 85.0:
            st.caption("🏷️ **Standard Spec** (Vitrified Tiles & Branded Fittings)")
            inferred_tier = "Standard"
        else:
            st.caption("🏷️ **Luxury Spec** (Teak, Travertine & Smart Home)")
            inferred_tier = "Premium"

    st.markdown("<div style='font-family: JetBrains Mono, monospace; font-size: 0.70rem; color: #8E95A2; text-transform: uppercase; margin-top: 4px; margin-bottom: 6px;'>Included Rooms & Amenities</div>", unsafe_allow_html=True)
    _brief_w_ft = brief_w * 3.28084 if active_unit == UnitType.METERS else brief_w
    _brief_l_ft = brief_l * 3.28084 if active_unit == UnitType.METERS else brief_l
    _elig = evaluate_amenity_eligibility(
        plot_width_ft=_brief_w_ft,
        plot_length_ft=_brief_l_ft,
        floors=brief_floors,
        target_budget_lakhs=brief_budget,
        map_report=st.session_state.get("map_report"),
    )
    for _ek, _wkey in (("parking", "brief_park"), ("pool", "brief_pool"), ("theater", "brief_theater"), ("pooja", "brief_puja")):
        if not _elig[_ek]["eligible"]:
            st.session_state[_wkey] = False

    am_c1, am_c2, am_c3, am_c4 = st.columns(4)
    with am_c1:
        _p_ok = _elig["parking"]["eligible"]
        brief_parking = st.checkbox(
            "🚗 Car Parking (✓ Eligible)" if _p_ok else f"🔒 Car Parking ({_elig['parking']['reason']})",
            value=bool(params.get("parking", True)) if _p_ok else False,
            disabled=not _p_ok,
            help="Unlocks at ≥ 22' wide, ≥ 900 sq.ft plot (with ≥ 9'×15' setback if map uploaded) and ≥ ₹25L budget.",
            key="brief_park",
        )
    with am_c2:
        _pl_ok = _elig["pool"]["eligible"]
        brief_pool = st.checkbox(
            "🏊 Swimming Pool (✓ Eligible)" if _pl_ok else f"🔒 Swimming Pool ({_elig['pool']['reason']})",
            value=bool(params.get("swimming_pool", False)) if _pl_ok else False,
            disabled=not _pl_ok,
            help="Unlocks at ≥ 1,600 sq.ft plot, ≥ 32' wide (≥ 10'×18' North/NE setback if map uploaded) and ≥ ₹60L budget.",
            key="brief_pool",
        )
    with am_c3:
        _th_ok = _elig["theater"]["eligible"]
        brief_theater = st.checkbox(
            "🎬 Home Cinema (✓ Eligible)" if _th_ok else f"🔒 Home Cinema ({_elig['theater']['reason']})",
            value=bool(params.get("home_theater", False)) if _th_ok else False,
            disabled=not _th_ok,
            help="Unlocks at ≥ 1,800 sq.ft BUA (or ≥ 1,400 sq.ft 2-storey) and ≥ ₹90L budget.",
            key="brief_theater",
        )
    with am_c4:
        _pj_ok = _elig["pooja"]["eligible"]
        brief_puja = st.checkbox(
            "🕉️ Sacred Pooja Room (✓ Eligible)" if _pj_ok else f"🔒 Sacred Pooja Room ({_elig['pooja']['reason']})",
            value=bool(params.get("pooja_room", True)) if _pj_ok else False,
            disabled=not _pj_ok,
            help="Unlocks at ≥ 500 sq.ft plot and ≥ ₹18L budget.",
            key="brief_puja",
        )

    st.markdown(
        "<div style='font-family: JetBrains Mono, monospace; font-size: 0.70rem; color: #8E95A2; text-transform: uppercase; letter-spacing: 0.08em; margin-top: 10px; margin-bottom: 4px;'>What do you want in your house? (Optional Custom Requirements)</div>",
        unsafe_allow_html=True,
    )
    if "brief_custom_req" not in st.session_state:
        st.session_state["brief_custom_req"] = params.get("custom_requirements", "")
    _chip_cols = st.columns(5)
    _chips = [
        ("+ Car Parking", "car parking"),
        ("+ Pooja Room", "pooja room in North-East"),
        ("+ Home Theater", "acoustic home theater"),
        ("+ Swimming Pool", "swimming pool"),
        ("+ 2-Storey Duplex", "2-storey duplex with family lounge"),
    ]
    for _ci, (_clbl, _cphrase) in enumerate(_chips):
        with _chip_cols[_ci]:
            if st.button(_clbl, key=f"brief_chip_{_ci}", use_container_width=True):
                _cur = st.session_state.get("brief_custom_req", "").strip()
                if _cphrase.lower() not in _cur.lower():
                    st.session_state["brief_custom_req"] = f"{_cur}, {_cphrase}".strip(", ")
                st.rerun()

    brief_custom_req = st.text_area(
        "What do you want in your house?",
        placeholder="e.g. Spacious Master Suite, Pooja room in NE, 2-car porch, home office, or duplex balcony…",
        height=68,
        label_visibility="collapsed",
        key="brief_custom_req",
    )

    btn_row_c1, btn_row_c2 = st.columns([3.2, 1.8])
    with btn_row_c2:
        apply_config_btn = st.button("🚀 Generate My House", type="primary", use_container_width=True, key="brief_apply_btn")

    if apply_config_btn:
        _eff_park = bool(brief_parking and _elig["parking"]["eligible"])
        _eff_pool = bool(brief_pool and _elig["pool"]["eligible"])
        _eff_theater = bool(brief_theater and _elig["theater"]["eligible"])
        _eff_puja = bool(brief_puja and _elig["pooja"]["eligible"])
        plot_input = PlotInput(
            plot_width=brief_w,
            plot_length=brief_l,
            unit=active_unit,
            facing=CompassDirection(brief_facing),
            target_bhk=brief_bhk,
            target_bathrooms=brief_baths,
            target_budget_lakhs=brief_budget,
            floors=brief_floors,
            include_parking=_eff_park,
            include_swimming_pool=_eff_pool,
            include_home_theater=_eff_theater,
            include_pooja_room=_eff_puja,
            budget_tier=inferred_tier,
            interior_style=params.get("style", DEFAULT_STYLE),
            custom_requirements=brief_custom_req.strip(),
        )
        if brief_custom_req.strip():
            _custom_res = parse_custom_requirements_with_eligibility(
                brief_custom_req.strip(),
                plot_input,
                map_report=st.session_state.get("map_report"),
            )
            plot_input = _custom_res["plot_input"]
            st.session_state["custom_req_notice"] = _custom_res["summary"]
        else:
            st.session_state.pop("custom_req_notice", None)

        st.session_state.plot_params = {
            "width": plot_input.plot_width,
            "length": plot_input.plot_length,
            "unit": unit_choice,
            "facing": plot_input.facing.value,
            "bhk": plot_input.target_bhk,
            "bathrooms": plot_input.target_bathrooms,
            "floors": plot_input.floors,
            "budget_lakhs": plot_input.target_budget_lakhs,
            "parking": plot_input.include_parking,
            "swimming_pool": plot_input.include_swimming_pool,
            "home_theater": plot_input.include_home_theater,
            "pooja_room": plot_input.include_pooja_room,
            "tier": plot_input.budget_tier,
            "style": plot_input.interior_style,
            "custom_requirements": plot_input.custom_requirements,
        }
        with st.spinner("Designing your Vastu-compliant house and furnishing 3D rooms..."):
            st.session_state.floorplan = generate_vastu_layout(plot_input)
            st.session_state.last_opt_report = None
            st.session_state.last_opt_explanation = None
        st.rerun()

    # Sidebar: CAD Parameter Inspector
    with st.sidebar:
        st.markdown("## 📐 CAD PARAMETERS")

        s_unit_idx = 0 if params.get("unit") == "Feet" else 1
        s_unit_str = st.radio("Measurement Unit", ["Feet", "Meters"], index=s_unit_idx, horizontal=True, key="side_unit")
        s_unit = UnitType.FEET if s_unit_str == "Feet" else UnitType.METERS

        col1, col2 = st.columns(2)
        with col1:
            plot_w = st.number_input(
                f"Width ({s_unit_str})",
                min_value=15.0 if s_unit == UnitType.FEET else 4.5,
                max_value=250.0,
                value=float(params.get("width", 30.0)),
                step=1.0,
                key="side_w"
            )
        with col2:
            plot_l = st.number_input(
                f"Length ({s_unit_str})",
                min_value=20.0 if s_unit == UnitType.FEET else 6.0,
                max_value=350.0,
                value=float(params.get("length", 50.0)),
                step=1.0,
                key="side_l"
            )

        s_curr_facing = params.get("facing", CompassDirection.NORTH.value)
        s_facing_idx = facing_opts.index(s_curr_facing) if s_curr_facing in facing_opts else 0
        facing_val = st.selectbox("Plot Facing (Road Direction)", facing_opts, index=s_facing_idx, key="side_facing")
        facing = CompassDirection(facing_val)

        target_bhk = st.slider(
            "Target Configuration",
            min_value=1,
            max_value=6,
            value=min(6, max(1, int(params.get("bhk", 3)))),
            format="%d BHK",
            key="side_bhk"
        )
        curr_floors = int(params.get("floors", 2))
        num_floors = st.selectbox(
            "Number of Floors / Storeys",
            [1, 2, 3],
            index=[1, 2, 3].index(curr_floors) if curr_floors in [1, 2, 3] else 1,
            format_func=lambda x: f"{x} Storey{'s' if x > 1 else ' (Ground Only)'}",
            key="side_floors"
        )
        _side_w_ft = plot_w * 3.28084 if s_unit == UnitType.METERS else plot_w
        _side_l_ft = plot_l * 3.28084 if s_unit == UnitType.METERS else plot_l
        _side_elig = evaluate_amenity_eligibility(
            plot_width_ft=_side_w_ft,
            plot_length_ft=_side_l_ft,
            floors=num_floors,
            target_budget_lakhs=float(params.get("budget_lakhs", 65.0)),
            map_report=st.session_state.get("map_report"),
        )
        for _ek, _wkey in (("parking", "side_park"), ("pool", "side_pool"), ("theater", "side_theater")):
            if not _side_elig[_ek]["eligible"]:
                st.session_state[_wkey] = False

        include_parking = st.checkbox(
            "🚗 Car Parking (✓ Eligible)" if _side_elig["parking"]["eligible"] else f"🔒 Car Parking ({_side_elig['parking']['reason']})",
            value=bool(params.get("parking", True)) if _side_elig["parking"]["eligible"] else False,
            disabled=not _side_elig["parking"]["eligible"],
            help="Unlocks at ≥ 22' wide, ≥ 900 sq.ft plot and ≥ ₹25L budget.",
            key="side_park",
        )
        include_pool_s = st.checkbox(
            "🏊 Swimming Pool (✓ Eligible)" if _side_elig["pool"]["eligible"] else f"🔒 Swimming Pool ({_side_elig['pool']['reason']})",
            value=bool(params.get("swimming_pool", False)) if _side_elig["pool"]["eligible"] else False,
            disabled=not _side_elig["pool"]["eligible"],
            help="Unlocks at ≥ 1,600 sq.ft plot, ≥ 32' wide and ≥ ₹60L budget.",
            key="side_pool",
        )
        include_theater_s = st.checkbox(
            "🎬 Home Cinema (✓ Eligible)" if _side_elig["theater"]["eligible"] else f"🔒 Home Cinema ({_side_elig['theater']['reason']})",
            value=bool(params.get("home_theater", False)) if _side_elig["theater"]["eligible"] else False,
            disabled=not _side_elig["theater"]["eligible"],
            help="Unlocks at ≥ 1,800 sq.ft BUA (or ≥ 1,400 sq.ft 2-storey) and ≥ ₹90L budget.",
            key="side_theater",
        )

        tier_opts = ["Economy", "Standard", "Premium"]
        curr_tier = params.get("tier", "Standard")
        tier_idx = tier_opts.index(curr_tier) if curr_tier in tier_opts else 1
        budget_tier = st.selectbox("Construction Finishing Tier", tier_opts, index=tier_idx, key="side_tier")

        # Curated Interior Style Selector
        style_opts = get_available_styles()
        curr_style = params.get("style", DEFAULT_STYLE)
        style_idx = style_opts.index(curr_style) if curr_style in style_opts else 0
        interior_style = st.selectbox("🎨 Interior Design Theme", style_opts, index=style_idx, key="side_style")

        if is_pro_mode:
            vastu_strictness = st.select_slider(
                "Vastu Strictness Weight",
                options=["Flexible Modern", "Standard", "Strict Vedic"],
                value="Standard",
                key="side_vastu_strict"
            )
            with st.expander("🛠️ Advanced NBC Setbacks"):
                override_setbacks = st.checkbox("Override Default NBC Setbacks", key="side_ovr_sb")
                front_sb = st.number_input("Front Setback (m)", min_value=0.0, value=2.5, step=0.5, key="side_fsb") if override_setbacks else None
                rear_sb = st.number_input("Rear Setback (m)", min_value=0.0, value=1.5, step=0.5, key="side_rsb") if override_setbacks else None
                side_sb = st.number_input("Side Setback (m)", min_value=0.0, value=1.2, step=0.2, key="side_ssb") if override_setbacks else None
        else:
            front_sb = rear_sb = side_sb = None

        if "side_custom_req" not in st.session_state:
            st.session_state["side_custom_req"] = params.get("custom_requirements", "")
        side_custom_req = st.text_area(
            "What do you want in your house? (Optional Custom Requirements)",
            placeholder="e.g. Pooja in NE, car porch, home theater, duplex lounge…",
            height=68,
            key="side_custom_req",
        )
        _sc1, _sc2 = st.columns(2)
        with _sc1:
            if st.button("+ Parking", key="side_chip_park", use_container_width=True):
                _cur = st.session_state.get("side_custom_req", "").strip()
                if "parking" not in _cur.lower():
                    st.session_state["side_custom_req"] = f"{_cur}, car parking".strip(", ")
                st.rerun()
        with _sc2:
            if st.button("+ Pooja", key="side_chip_puja", use_container_width=True):
                _cur = st.session_state.get("side_custom_req", "").strip()
                if "pooja" not in _cur.lower():
                    st.session_state["side_custom_req"] = f"{_cur}, pooja room".strip(", ")
                st.rerun()

        generate_btn = st.button("🚀 Generate My House", type="primary", use_container_width=True, key="side_gen_btn")

        # ── Upload Existing House Map ────────────────────────────────────
        st.markdown("---")
        st.markdown("### 🗺️ Upload Existing House Map")
        st.caption("Upload a PNG / JPG / PDF of your existing plot or house plan. The AI will detect rooms, setbacks, and check which additions physically fit.")
        uploaded_map = st.file_uploader(
            "Upload Existing House Map (PNG / JPG / PDF)",
            type=["png", "jpg", "jpeg", "pdf"],
            key="sidebar_map_upload"
        )
        if uploaded_map is not None:
            _upload_id = f"{uploaded_map.name}:{uploaded_map.size}"
            if st.session_state.get("last_uploaded_map_id") != _upload_id:
                extras_requested = []
                if params.get("parking"):
                    extras_requested.append("parking")
                if params.get("swimming_pool"):
                    extras_requested.append("pool")
                if params.get("home_theater"):
                    extras_requested.append("theater")
                with st.spinner("🔍 Analysing uploaded map with Gemini Vision…"):
                    map_bytes = uploaded_map.read()
                    try:
                        map_report = analyze_uploaded_house_map(
                            uploaded_bytes=map_bytes,
                            filename=uploaded_map.name,
                            plot_width_ft=float(params.get("width", 30.0)),
                            plot_length_ft=float(params.get("length", 50.0)),
                            requested_extras=extras_requested,
                        )
                        st.session_state["map_report"] = map_report
                        st.session_state["last_uploaded_map_id"] = _upload_id
                        # Auto-sync detected dimensions & facing on first upload without overwriting later manual edits
                        if map_report.detected_width_ft and map_report.detected_length_ft:
                            st.session_state.plot_params["width"] = float(map_report.detected_width_ft)
                            st.session_state.plot_params["length"] = float(map_report.detected_length_ft)
                            st.session_state.plot_params["unit"] = "Feet"
                        if map_report.detected_facing in [d.value for d in CompassDirection]:
                            st.session_state.plot_params["facing"] = map_report.detected_facing
                        for _wk in ("side_w", "side_l", "side_facing"):
                            st.session_state.pop(_wk, None)
                        st.rerun()
                    except Exception as _map_err:
                        st.warning(f"Map analysis failed: {_map_err}")
                        st.session_state["map_report"] = None

        # Show feasibility badges & one-click Generate House From Uploaded Map CTA
        _map_rpt = st.session_state.get("map_report")
        if _map_rpt is not None:
            st.markdown(
                f"<div style='font-size:0.78rem;color:#665E52;margin-bottom:4px;'>"
                f"Detected: <strong>{_map_rpt.detected_width_ft:.0f}' × {_map_rpt.detected_length_ft:.0f}'</strong> "
                f"• Facing <strong>{_map_rpt.detected_facing}</strong></div>",
                unsafe_allow_html=True,
            )
            st.markdown("**Feasibility Decisions:**")
            for _key, _dec in _map_rpt.feasibility.items():
                _icon = "✅" if _dec.allowed else "🚫"
                st.markdown(
                    f"<div style='font-size:0.78rem;padding:3px 0;'>{_icon} <strong>{_dec.item}:</strong> "
                    f"<span style='color:#665E52;'>{_dec.reason[:90]}{'…' if len(_dec.reason)>90 else ''}</span></div>",
                    unsafe_allow_html=True
                )

            if st.button(
                "🚀 Generate House From Uploaded Map",
                type="primary",
                use_container_width=True,
                key="side_build_from_map_btn",
            ):
                _build_res = build_floorplan_from_map_report(_map_rpt, base_params=params)
                st.session_state.plot_params = _build_res["plot_params"]
                st.session_state.floorplan = _build_res["floorplan"]
                st.session_state["specialist_audit"] = _build_res["audit_report"]
                st.session_state["map_build_notice"] = _build_res["notice"]
                for _wk in ("side_w", "side_l", "side_facing", "side_floors", "side_park", "side_pool", "side_theater"):
                    st.session_state.pop(_wk, None)
                st.rerun()

    # Handle manual sidebar regeneration
    if generate_btn:
        _eff_s_park = bool(include_parking and _side_elig["parking"]["eligible"])
        _eff_s_pool = bool(include_pool_s and _side_elig["pool"]["eligible"])
        _eff_s_theater = bool(include_theater_s and _side_elig["theater"]["eligible"])
        plot_input = PlotInput(
            plot_width=plot_w,
            plot_length=plot_l,
            unit=s_unit,
            facing=facing,
            target_bhk=target_bhk,
            target_bathrooms=params.get("bathrooms", 3),
            target_budget_lakhs=params.get("budget_lakhs", 65.0),
            floors=num_floors,
            include_parking=_eff_s_park,
            include_swimming_pool=_eff_s_pool,
            include_home_theater=_eff_s_theater,
            include_pooja_room=params.get("pooja_room", True),
            budget_tier=budget_tier,
            interior_style=interior_style,
            setback_front=front_sb,
            setback_rear=rear_sb,
            setback_side_left=side_sb,
            setback_side_right=side_sb,
            custom_requirements=side_custom_req.strip(),
        )
        if side_custom_req.strip():
            _custom_res = parse_custom_requirements_with_eligibility(
                side_custom_req.strip(),
                plot_input,
                map_report=st.session_state.get("map_report"),
            )
            plot_input = _custom_res["plot_input"]
            st.session_state["custom_req_notice"] = _custom_res["summary"]
        else:
            st.session_state.pop("custom_req_notice", None)

        st.session_state.plot_params = {
            "width": plot_input.plot_width,
            "length": plot_input.plot_length,
            "unit": s_unit_str,
            "facing": plot_input.facing.value,
            "bhk": plot_input.target_bhk,
            "bathrooms": plot_input.target_bathrooms,
            "floors": plot_input.floors,
            "budget_lakhs": plot_input.target_budget_lakhs,
            "parking": plot_input.include_parking,
            "swimming_pool": plot_input.include_swimming_pool,
            "home_theater": plot_input.include_home_theater,
            "pooja_room": plot_input.include_pooja_room,
            "tier": plot_input.budget_tier,
            "style": plot_input.interior_style,
            "custom_requirements": plot_input.custom_requirements,
        }
        with st.spinner("Synthesizing Vastu energy flow and optimizing NBC setbacks..."):
            st.session_state.floorplan = generate_vastu_layout(plot_input)
            st.session_state.last_opt_report = None
            st.session_state.last_opt_explanation = None
        st.rerun()

    # Ensure valid active floorplan
    if "floorplan" not in st.session_state or not hasattr(st.session_state.get("floorplan"), "num_floors"):
        cur_u = UnitType.FEET if params.get("unit") == "Feet" else UnitType.METERS
        plot_input = PlotInput(
            plot_width=float(params.get("width", 30.0)),
            plot_length=float(params.get("length", 50.0)),
            unit=cur_u,
            facing=CompassDirection(params.get("facing", CompassDirection.NORTH.value)),
            target_bhk=int(params.get("bhk", 3)),
            target_bathrooms=int(params.get("bathrooms", 3)),
            target_budget_lakhs=float(params.get("budget_lakhs", 65.0)),
            floors=int(params.get("floors", 2)),
            include_parking=bool(params.get("parking", True)),
            include_swimming_pool=bool(params.get("swimming_pool", False)),
            include_home_theater=bool(params.get("home_theater", False)),
            include_pooja_room=bool(params.get("pooja_room", True)),
            budget_tier=params.get("tier", "Standard"),
            interior_style=params.get("style", DEFAULT_STYLE)
        )
        st.session_state.floorplan = generate_vastu_layout(plot_input)

    floorplan: FloorPlan = st.session_state.floorplan
    n_floors = getattr(floorplan, "num_floors", getattr(floorplan.plot, "floors", 1))

    # Generate or retrieve active Interior Plan
    active_style_name = getattr(floorplan.plot, "interior_style", params.get("style", DEFAULT_STYLE))
    interior_plan = generate_interior_plan(floorplan, style_name=active_style_name)

    # Floating Spotlight Bento HUD Cards
    cost_str = floorplan.cost_breakdown.formatted_total_inr if floorplan.cost_breakdown else "N/A"
    target_budget_str = f"₹ {floorplan.plot.target_budget_lakhs:.1f} Lakhs" if getattr(floorplan.plot, "target_budget_lakhs", None) else None
    render_hud_bento(
        vastu_score=floorplan.vastu_compliance_score,
        builtup_sqft=floorplan.total_builtup_area * 10.7639,
        builtup_sqm=floorplan.total_builtup_area,
        coverage_pct=floorplan.ground_coverage_pct,
        cost_str=cost_str,
        tier=floorplan.plot.budget_tier,
        n_floors=n_floors,
        target_budget_str=target_budget_str,
        theme_mode=theme_mode
    )

    # ── 4-Specialist Team Sign-Off Strip ────────────────────────────────────
    st.markdown("#### 👷 Specialist Team Sign-Off")
    try:
        _map_rpt_for_audit = st.session_state.get("map_report")
        _budget = float(params.get("budget_lakhs", 55.0))
        _audit_report = run_specialist_team_audit(
            floorplan=floorplan,
            budget_lakhs=_budget,
            map_report=_map_rpt_for_audit,
            theme_mode=theme_mode
        )
        st.markdown(clean_html(_audit_report.sign_off_html), unsafe_allow_html=True)
        if _audit_report.overall_ok:
            st.success("✅ All 4 specialists have cleared this design for construction.")
        else:
            _fails = [r.specialist for r in _audit_report.specialists if not r.passed]
            st.warning(f"⚠️ Specialist review flagged issues with: {', '.join(_fails)}. Expand each badge for details.")
    except Exception as _audit_err:
        st.caption(f"Specialist audit skipped: {_audit_err}")

    # TECHNICAL-PLATE 3D & STACKED ORTHOGRAPHIC VIEWS STAGE
    st.markdown("#### 🌐 2. Explore 3D Model & Orthographic Plates")
    glb_candidate = os.path.join(os.getcwd(), f"{floorplan.id}_house_interior_3d.glb")
    if not os.path.exists(glb_candidate):
        glb_candidate = os.path.join(os.getcwd(), "house_interior_3d.glb")

    render_interactive_3d_viewer(
        floor_plan=floorplan,
        interior_plan=interior_plan,
        vastu_report=floorplan.vastu_audit,
        glb_path=glb_candidate if os.path.exists(glb_candidate) else None,
        height=700,
        theme_mode=theme_mode
    )

    # PILL-TABBED DETAILED WORKSPACE
    st.markdown("<div style='height: 20px;'></div>", unsafe_allow_html=True)
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "🧭 Vastu Shastra Audit & Optimizer",
        "🏛️ Indian NBC 2016 Compliance",
        "💰 Material & ₹ BOQ Estimator",
        "🎨 Curated AI Interior Design Studio",
        "📸 Ultra-HD Blender Raytraced Studio",
        "📥 CAD / PDF / 3D GLB Export Center"
    ])

    # TAB 1: Vastu Audit & Optimizer
    with tab1:
        st.subheader(f"Vedic Spatial Compliance Audit (Overall Harmony: {floorplan.vastu_compliance_score:.1f}/100)")
        
        opt_col1, opt_col2 = st.columns([3, 1])
        with opt_col1:
            st.caption(
                "Detect suboptimal rooms (e.g. toilets or bedrooms in conflict quadrants) and shift them "
                "toward their ideal Vedic quadrants: Master in SW (Nairutya), Kitchen in SE (Agni), "
                "Toilets in NW (Vayu), and Puja in NE (Ishanya)."
            )
        with opt_col2:
            optimize_btn = st.button("🪄 One-Click Optimize Vastu", type="primary", use_container_width=True)

        if optimize_btn:
            with st.spinner("Analyzing spatial energy lines and computing optimal Vastu layout..."):
                expl, opt_plan, rep = explain_and_optimize_vastu(floorplan)
                st.session_state.floorplan = opt_plan
                st.session_state.last_opt_report = rep
                st.session_state.last_opt_explanation = expl
                st.rerun()

        if st.session_state.get("last_opt_report"):
            rep = st.session_state.last_opt_report
            delta_str = f"+{rep['delta']:.1f}" if rep['delta'] >= 0 else f"{rep['delta']:.1f}"
            st.success(
                f"🎉 **Vastu Optimization Complete!** Harmony Score: **{rep['before_score']:.1f}/100** ➔ "
                f"**{rep['after_score']:.1f}/100** ({delta_str} points delta)."
            )
            with st.expander("📖 Vedic Realignment Rationale & Room Adjustments", expanded=True):
                if st.session_state.get("last_opt_explanation"):
                    st.markdown(st.session_state.last_opt_explanation)
                for opt in rep.get("optimizations", []):
                    st.markdown(f"- ✅ {opt}")

        audit_records = []
        for item in floorplan.vastu_audit:
            pref = ", ".join([z.value for z in item.preferred_zones])
            audit_records.append({
                "Level": f"Floor {getattr(item, 'floor', 1)}",
                "Room": item.room_name,
                "Assigned Zone": item.assigned_zone.value,
                "Optimal Zones": pref,
                "Status": item.status,
                "Score": f"{item.score:.0f}/100",
                "Evaluation & Vedic Remedy": item.remedy if item.remedy else "Naturally aligned with cosmic flow."
            })
        st.dataframe(pd.DataFrame(audit_records), use_container_width=True)

        # Interactive SVG Vastu Purusha Mandala Compass
        st.markdown("### 🧭 Interactive Vastu Purusha Mandala Compass")
        mandala_svg = render_interactive_vastu_mandala_svg(floorplan, theme_mode=theme_mode)
        st.markdown(mandala_svg, unsafe_allow_html=True)

        with st.expander("📖 Vedic 8-Direction Zone Reference Guide"):
            zones = get_zone_summary()
            z_cols = st.columns(3)
            idx = 0
            for z_name, z_info in zones.items():
                with z_cols[idx % 3]:
                    st.markdown(f"**{z_name}** ({z_info.get('ruling_deity', '')})")
                    st.caption(f"Element: {z_info.get('element', '')} | Nature: {z_info.get('nature', '')}")
                    st.caption(f"Recommended: {', '.join(z_info.get('recommended_rooms', []))}")
                idx += 1

    # TAB 2: NBC 2016 Bylaws
    with tab2:
        st.subheader("National Building Code (NBC 2016) Statutory Checks")
        nbc_records = []
        for n in floorplan.nbc_audit:
            nbc_records.append({
                "Bylaw Rule": n.rule_name,
                "Mandatory Standard": n.required_value,
                "Proposed Plan": n.actual_value,
                "Compliance": "✅ COMPLIANT" if n.compliant else "⚠️ NON-COMPLIANT",
                "Remarks": n.notes
            })
        st.dataframe(pd.DataFrame(nbc_records), use_container_width=True)

    # TAB 3: Cost & Material BOQ
    with tab3:
        if floorplan.cost_breakdown:
            cb = floorplan.cost_breakdown
            st.subheader(f"Estimated Construction Budget: {cb.formatted_total_inr}")
            st.caption(f"Based on {cb.built_up_area_sqft:.0f} sq.ft built-up area at ₹{cb.rate_per_sqft:,.0f}/sq.ft ({floorplan.plot.budget_tier} Finishes)")

            c_c1, c_c2, c_c3 = st.columns(3)
            with c_c1:
                st.info(f"**Civil Structure (52%)**\n\n₹ {cb.civil_cost_inr:,.0f}")
            with c_c2:
                st.success(f"**Finishing & Fixtures (28%)**\n\n₹ {cb.finishing_cost_inr:,.0f}")
            with c_c3:
                st.warning(f"**MEP & Electrical (20%)**\n\n₹ {cb.mep_cost_inr:,.0f}")

            # Premium Architectural Amenities (Pool & Theater)
            pool_cost = getattr(cb, "swimming_pool_cost_inr", 0.0)
            theater_cost = getattr(cb, "home_theater_cost_inr", 0.0)
            target_b_inr = getattr(cb, "target_budget_inr", 0.0)
            var_b_inr = getattr(cb, "budget_variance_inr", 0.0)

            if pool_cost > 0 or theater_cost > 0:
                st.markdown("### 🏊 Premium Architectural Amenities (BOQ)")
                am_cols = st.columns(2)
                if pool_cost > 0:
                    with am_cols[0]:
                        st.info(f"**Vastu Swimming Pool & Filtration**\n\n₹ {pool_cost:,.0f} (Civil basin, coping deck & pumps)")
                if theater_cost > 0:
                    with am_cols[1]:
                        st.info(f"**Acoustic Home Movie Theater**\n\n₹ {theater_cost:,.0f} (Tiered risers, soundproofing & 16:9 AV)")

            # Budget Target & Variance Analysis
            if target_b_inr > 0:
                st.markdown("### 📊 Budget Target & Variance Analysis")
                var_c1, var_c2, var_c3 = st.columns(3)
                with var_c1:
                    st.metric("Target Client Budget", f"₹ {target_b_inr/100000:.1f} Lakhs")
                with var_c2:
                    st.metric("Estimated Total Cost", cb.formatted_total_inr)
                with var_c3:
                    delta_lakhs = var_b_inr / 100000
                    st.metric("Budget Delta", f"{'+' if delta_lakhs > 0 else ''}{delta_lakhs:.2f} L", delta_color="inverse" if delta_lakhs > 0 else "normal")
                
                if var_b_inr > 0:
                    st.warning(f"⚠️ Construction estimate (₹ {cb.total_estimated_cost_inr/100000:.2f}L) exceeds target budget (₹ {target_b_inr/100000:.2f}L) by ₹ {var_b_inr/100000:.2f} Lakhs. Consider adjusting finishing tier or optimizing built-up area.")
                else:
                    st.success(f"✅ Construction estimate is within target budget with a ₹ {abs(var_b_inr)/100000:.2f} Lakhs contingency buffer.")

            # Optional Interior Furnishing Addition Toggle
            st.markdown("### 🛋️ Interior Design & Woodwork Furnishing Add-on")
            inc_interior = st.checkbox(
                f"Include {interior_plan.style_name} Furnishing & Woodwork ({interior_plan.formatted_total_inr})",
                value=True
            )
            if inc_interior:
                grand_total = cb.total_estimated_cost_inr + interior_plan.total_interior_cost_inr
                g_str = f"₹ {grand_total / 10000000:.2f} Cr" if grand_total >= 10000000 else f"₹ {grand_total / 100000:.2f} Lakhs"
                st.success(
                    f"🏷️ **Combined Construction + Interior Budget:** **{g_str}** "
                    f"(Civil & Finishes: {cb.formatted_total_inr} + Interior: {interior_plan.formatted_total_inr})"
                )

            st.markdown("### 🧱 Material Bill of Quantities (BOQ)")
            boq_df = pd.DataFrame([
                {"Material Component": "Cement (Grade 43/53)", "Estimated Quantity": f"{cb.cement_bags:,} Bags (50kg)", "Estimated Share": "16%"},
                {"Material Component": "TMT Fe550 Reinforcement Steel", "Estimated Quantity": f"{cb.steel_kg:,.0f} kg ({cb.steel_kg/1000:.2f} Metric Tonnes)", "Estimated Share": "24%"},
                {"Material Component": "Coarse Sand / M-Sand", "Estimated Quantity": f"{cb.sand_cft:,.0f} cu.ft", "Estimated Share": "7%"},
                {"Material Component": "Coarse Aggregate (20mm)", "Estimated Quantity": f"{cb.aggregate_cft:,.0f} cu.ft", "Estimated Share": "5%"},
                {"Material Component": "Standard Red / Fly Ash Bricks", "Estimated Quantity": f"{cb.bricks_count:,} Units", "Estimated Share": "10%"},
                {"Material Component": "Labor & Masonry Charges", "Estimated Quantity": f"₹ {cb.labor_cost_inr:,.0f}", "Estimated Share": "38% of Civil"},
            ])
            st.dataframe(boq_df, use_container_width=True)

    # TAB 4: Curated AI Interior Design Studio
    with tab4:
        st.subheader(f"🎨 Curated Interior Design Studio — {interior_plan.style_name}")
        st.caption(f"**{interior_plan.tagline}** — {interior_plan.style_description}")

        # Aesthetic Palette Swatches Banner
        t_mat = interior_plan.theme_materials
        sw_col1, sw_col2, sw_col3, sw_col4, sw_col5 = st.columns(5)
        with sw_col1:
            st.markdown(
                f"<div style='background:{t_mat.get('wall_color_hex', '#FAF8F5')}; width:100%; height:40px; border-radius:6px; border:1px solid rgba(244,242,237,0.2); margin-bottom:6px;'></div>"
                f"<div style='font-family:\"JetBrains Mono\", monospace; font-size:0.75rem; color:#F4F2ED;'>Wall Lime-wash</div>"
                f"<div style='font-size:0.65rem; color:#8E95A2;'>{t_mat.get('wall_color_hex', '#FAF8F5')}</div>",
                unsafe_allow_html=True
            )
        with sw_col2:
            st.markdown(
                f"<div style='background:{t_mat.get('flooring_hex', '#E8DFD1')}; width:100%; height:40px; border-radius:6px; border:1px solid rgba(244,242,237,0.2); margin-bottom:6px;'></div>"
                f"<div style='font-family:\"JetBrains Mono\", monospace; font-size:0.75rem; color:#F4F2ED;'>Flooring Spec</div>"
                f"<div style='font-size:0.65rem; color:#8E95A2;'>{t_mat.get('flooring_hex', '#E8DFD1')}</div>",
                unsafe_allow_html=True
            )
        with sw_col3:
            st.markdown(
                f"<div style='background:{t_mat.get('wood_hex', '#7A4A24')}; width:100%; height:40px; border-radius:6px; border:1px solid rgba(244,242,237,0.2); margin-bottom:6px;'></div>"
                f"<div style='font-family:\"JetBrains Mono\", monospace; font-size:0.75rem; color:#F4F2ED;'>Wood Veneer</div>"
                f"<div style='font-size:0.65rem; color:#8E95A2;'>{t_mat.get('wood_hex', '#7A4A24')}</div>",
                unsafe_allow_html=True
            )
        with sw_col4:
            st.markdown(
                f"<div style='background:{t_mat.get('metal_hex', '#E5A93C')}; width:100%; height:40px; border-radius:6px; border:1px solid rgba(244,242,237,0.2); margin-bottom:6px;'></div>"
                f"<div style='font-family:\"JetBrains Mono\", monospace; font-size:0.75rem; color:#F4F2ED;'>Metal Accents</div>"
                f"<div style='font-size:0.65rem; color:#8E95A2;'>{t_mat.get('metal_hex', '#E5A93C')}</div>",
                unsafe_allow_html=True
            )
        with sw_col5:
            st.markdown(
                f"<div style='background:{t_mat.get('fabric_hex', '#D96B27')}; width:100%; height:40px; border-radius:6px; border:1px solid rgba(244,242,237,0.2); margin-bottom:6px;'></div>"
                f"<div style='font-family:\"JetBrains Mono\", monospace; font-size:0.75rem; color:#F4F2ED;'>Textiles & Upholstery</div>"
                f"<div style='font-size:0.65rem; color:#8E95A2;'>{t_mat.get('fabric_hex', '#D96B27')}</div>",
                unsafe_allow_html=True
            )

        st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)
        st.info(
            f"💡 **Estimated Total Interior Budget:** **{interior_plan.formatted_total_inr}** "
            f"(@ ₹{interior_plan.rate_per_sqft_inr:,.0f}/sq.ft base rate) | "
            f"**Lighting:** {interior_plan.lighting_temperature} | "
            f"**Ceiling:** {t_mat.get('false_ceiling', 'Gypsum with cove')}"
        )

        st.markdown("### 📋 Room-by-Room Interior Architecture & Furnishing Schedule")
        for spec in interior_plan.rooms:
            with st.expander(f"🚪 {spec.room_name} (Floor {spec.floor}) — {spec.width_ft:.1f}' × {spec.length_ft:.1f}' ({spec.area_sqft:.0f} sq.ft) — ₹ {spec.estimated_interior_cost_inr:,.0f}", expanded=False):
                r_c1, r_c2 = st.columns([1, 1])
                with r_c1:
                    st.markdown(f"**Vastu Zone & Element:** `{spec.vastu_zone}` ({spec.element})")
                    st.markdown(f"**Wall Finish:** {spec.wall_finish}")
                    st.markdown(f"**Flooring Material:** {spec.flooring_material}")
                    st.markdown(f"**False Ceiling:** {spec.false_ceiling}")
                    st.markdown("**Lighting Plan:**")
                    for l_circuit in spec.lighting_plan:
                        st.markdown(f"- 💡 {l_circuit}")

                with r_c2:
                    st.markdown("**Furniture & Fixture Checklist:**")
                    for furn in spec.furniture_checklist:
                        st.markdown(f"- 🛋️ **{furn['item']}** ({furn['dimensions']}) — *{furn['material']}*")
                    st.markdown("**Curated Styling Accents:**")
                    for dec in spec.decor_accents:
                        st.markdown(f"- 🏺 {dec}")
                    st.metric("Estimated Room Furnishing Cost", f"₹ {spec.estimated_interior_cost_inr:,.0f}")

    # TAB 5: Ultra-HD Blender Raytraced Studio
    with tab5:
        st.subheader("Headless Blender Raytraced Visualization & Model Synthesis")
        st.caption("Extrudes multi-floor architecture into full 3D geometry with foundation, walls, doors, windows, stairs, procedural modern furniture, PBR materials, and three-point sun lighting.")

        exterior_render_path = os.path.join(os.getcwd(), f"{floorplan.id}_3d_exterior_render.png")
        interior_render_path = os.path.join(os.getcwd(), f"{floorplan.id}_3d_interior_cutaway.png")
        glb_model_path = os.path.join(os.getcwd(), f"{floorplan.id}_house_interior_3d.glb")
        blend_file_path = os.path.join(os.getcwd(), f"{floorplan.id}_scene.blend")

        blender_exe = shutil.which("blender")
        blender_candidate = find_blender_binary() if blender_exe is None else blender_exe
        blender_available = bool(blender_exe) or (
            isinstance(blender_candidate, str)
            and os.path.isabs(blender_candidate)
            and os.path.exists(blender_candidate)
        )

        btn_col1, btn_col2 = st.columns([2, 1])
        with btn_col1:
            if blender_available:
                blender_path = blender_exe or blender_candidate
                st.info(f"⚡ **Blender Raytracer:** Detected at `{blender_path}`")
            else:
                blender_path = None
                st.info(
                    "☁️ **Three.js WebGL 3D Engine Active:** Local `blender` CLI binary is not installed in this server environment. "
                    "The 3-Window Synchronized WebGL Studio above handles all interactive 3D modeling cleanly."
                )
        with btn_col2:
            st.write("")
            gen_3d_btn = st.button(
                "🏗️ Render High-Res Dual Views & Export GLB",
                type="primary",
                use_container_width=True,
                disabled=False   # always enabled — fallback handles Cloud
            )

        if gen_3d_btn:
            if blender_available and blender_path:
                with st.spinner("Executing headless Blender to extrude geometry, place modern 3D furniture, apply PBR materials, and render dual views..."):
                    fp_dict = json.loads(floorplan.model_dump_json())
                    success, output_log = generate_3d_house_model(
                        floorplan_data=fp_dict,
                        render_path=exterior_render_path,
                        interior_render_path=interior_render_path,
                        glb_path=glb_model_path,
                        blend_path=blend_file_path,
                        blender_bin=blender_path
                    )
                    if success and (os.path.exists(exterior_render_path) or os.path.exists(interior_render_path)):
                        st.success("🎉 **Raytraced Exterior & Furnished Interior Cutaway generated successfully!**")
                        st.rerun()
                    else:
                        st.error(f"Failed to generate 3D model:\n{output_log}")
            else:
                # Pure-Python fallback (Streamlit Community Cloud — no Blender)
                with st.spinner("⚙️ Generating pure-Python 3D model & dual renders (no Blender required)…"):
                    try:
                        _out_dir = os.path.join(os.getcwd(), "output")
                        _glb_p, _ext_p, _int_p = generate_python_glb_and_dual_views(
                            floorplan=floorplan,
                            output_dir=_out_dir
                        )
                        st.success("✅ **Pure-Python 3D GLB and dual renders generated!**")
                        # Persist paths for display below
                        st.session_state["py3d_glb"] = _glb_p
                        st.session_state["py3d_ext"] = _ext_p
                        st.session_state["py3d_int"] = _int_p
                        st.rerun()
                    except Exception as _py3d_err:
                        st.error(f"Pure-Python 3D generation failed: {_py3d_err}")

        has_ext = os.path.exists(exterior_render_path)
        has_int = os.path.exists(interior_render_path)
        if has_ext or has_int:
            st.markdown("### 📸 Dual Architectural Renders")
            r_col1, r_col2 = st.columns(2)
            with r_col1:
                if has_ext:
                    st.image(exterior_render_path, caption=f"Exterior Architectural View: {floorplan.title}", use_container_width=True)
            with r_col2:
                if has_int:
                    st.image(interior_render_path, caption="Furnished Interior Cutaway (Top-Down 45° Dollhouse View)", use_container_width=True)
        else:
            st.info("👆 Click **'Render High-Res Dual Views & Export GLB'** above to compile the 3D model and render both isometric exterior and interior dollhouse cutaway views.")

        # Pure-Python render outputs (Cloud fallback)
        _py_glb = st.session_state.get("py3d_glb")
        _py_ext = st.session_state.get("py3d_ext")
        _py_int = st.session_state.get("py3d_int")
        if _py_ext and os.path.exists(_py_ext) or _py_int and os.path.exists(_py_int or ""):
            st.markdown("### 📸 Pure-Python 3D Renders")
            _rc1, _rc2 = st.columns(2)
            with _rc1:
                if _py_ext and os.path.exists(_py_ext):
                    st.image(_py_ext, caption="Exterior Isometric (Pure-Python matplotlib)", use_container_width=True)
            with _rc2:
                if _py_int and os.path.exists(_py_int):
                    st.image(_py_int, caption="Interior Cutaway (Pure-Python matplotlib)", use_container_width=True)
            # Download buttons
            _dl1, _dl2, _dl3 = st.columns(3)
            with _dl1:
                if _py_glb and os.path.exists(_py_glb):
                    with open(_py_glb, "rb") as _f:
                        st.download_button("📦 Download GLB", _f.read(),
                            file_name=os.path.basename(_py_glb), mime="model/gltf-binary",
                            use_container_width=True)
            with _dl2:
                if _py_ext and os.path.exists(_py_ext):
                    with open(_py_ext, "rb") as _f:
                        st.download_button("🖼️ Download Exterior PNG", _f.read(),
                            file_name=os.path.basename(_py_ext), mime="image/png",
                            use_container_width=True)
            with _dl3:
                if _py_int and os.path.exists(_py_int):
                    with open(_py_int, "rb") as _f:
                        st.download_button("🖼️ Download Cutaway PNG", _f.read(),
                            file_name=os.path.basename(_py_int), mime="image/png",
                            use_container_width=True)

    # TAB 6: CAD / PDF / GLB Export Center
    with tab6:
        st.subheader("Professional Architectural Project Exports")
        st.caption("One-click downloads for construction blueprints, CAD drafting layers, engineering PDF reports, and 3D scenes.")

        d_col1, d_col2, d_col3, d_col4, d_col5 = st.columns(5)

        # DXF
        dxf_path = os.path.join(os.getcwd(), f"{floorplan.id}_cad.dxf")
        export_floorplan_dxf(floorplan, dxf_path)
        with d_col1:
            if os.path.exists(dxf_path):
                with open(dxf_path, "rb") as f:
                    st.download_button(
                        "📐 Download AutoCAD DXF",
                        f.read(),
                        file_name=f"{floorplan.id}_cad.dxf",
                        mime="application/dxf",
                        use_container_width=True
                    )

        # PDF Dossier (Incorporating Interior Schedule)
        pdf_path = os.path.join(os.getcwd(), f"{floorplan.id}_dossier.pdf")
        export_architectural_pdf(floorplan, pdf_path, interior_plan=interior_plan)
        with d_col2:
            if os.path.exists(pdf_path):
                with open(pdf_path, "rb") as f:
                    st.download_button(
                        "📄 Download Client PDF Dossier",
                        f.read(),
                        file_name=f"{floorplan.id}_dossier.pdf",
                        mime="application/pdf",
                        use_container_width=True
                    )

        # GLB 3D Model
        glb_export_path = os.path.join(os.getcwd(), f"{floorplan.id}_house_interior_3d.glb")
        if not os.path.exists(glb_export_path):
            glb_export_path = os.path.join(os.getcwd(), "house_interior_3d.glb")
        with d_col3:
            if os.path.exists(glb_export_path):
                with open(glb_export_path, "rb") as f:
                    st.download_button(
                        "📦 Download Furnished 3D GLB",
                        f.read(),
                        file_name=f"{floorplan.id}_house_interior_3d.glb",
                        mime="model/gltf-binary",
                        use_container_width=True
                    )
            else:
                st.button("📦 3D GLB (Generate in Tab 5)", disabled=True, use_container_width=True)

        # Blender .blend project
        blend_export_path = os.path.join(os.getcwd(), f"{floorplan.id}_scene.blend")
        if not os.path.exists(blend_export_path):
            blend_export_path = os.path.join(os.getcwd(), "house_interior_3d.blend")
        with d_col4:
            if os.path.exists(blend_export_path):
                with open(blend_export_path, "rb") as f:
                    st.download_button(
                        "🧊 Download Blender Project",
                        f.read(),
                        file_name=f"{floorplan.id}_scene.blend",
                        mime="application/x-blender",
                        use_container_width=True
                    )
            else:
                st.button("🧊 .blend Project (Generate in Tab 5)", disabled=True, use_container_width=True)

        # Standalone Static Web Build (.zip)
        with d_col5:
            import io
            import zipfile
            static_dir = os.path.join(os.getcwd(), "static_web_app")
            static_zip_path = os.path.join(os.getcwd(), "output", "vastu-architect-tiiny.zip")
            zip_bytes = None
            if os.path.exists(static_zip_path):
                with open(static_zip_path, "rb") as zf:
                    zip_bytes = zf.read()
            elif os.path.isdir(static_dir):
                buf = io.BytesIO()
                with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
                    for fn in ("index.html", "styles.css", "engine.js"):
                        fp = os.path.join(static_dir, fn)
                        if os.path.exists(fp):
                            zf.write(fp, fn)
                zip_bytes = buf.getvalue()
            if zip_bytes:
                st.download_button(
                    "🌐 Static Web App (.zip)",
                    zip_bytes,
                    file_name="vastu-architect-tiiny.zip",
                    mime="application/zip",
                    use_container_width=True
                )


if __name__ == "__main__":
    main()
