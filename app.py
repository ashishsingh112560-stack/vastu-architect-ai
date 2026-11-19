"""
app.py
Streamlit Web Application & 3D Interactive Studio for Vastu Architect AI.
Features:
- Strict 5-token "Neo-Vedic Drafting Atelier" design system
- Spotlight Bento HUD Cards
- Animated Border-Beam AI Command Bar with Preset Chips
- Asymmetric Split Hero Stage: 58% Three.js WebGL 3D Studio + 42% 2D Blueprint & Vastu Mandala
- Complete Pill-Tabbed Workspace: Vastu Optimizer, NBC 2016, BOQ Calculator, Blender Cycles Studio, and CAD/PDF Export Center
"""

import os
import json
import importlib
import streamlit as st
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

import ui_theme
import viewer_3d
importlib.reload(ui_theme)
importlib.reload(viewer_3d)

from models.house_schema import PlotInput, CompassDirection, UnitType, FloorPlan
from floorplan_engine import generate_vastu_layout
from drawing_exporter import render_floorplan_2d, export_floorplan_dxf, export_architectural_pdf
from ai_assistant import (
    parse_natural_language_requirements,
    explain_design_choices,
    explain_and_optimize_vastu
)
from vastu_engine import get_zone_summary
from blender_generator import generate_3d_house_model, find_blender_binary
from ui_theme import (
    inject_custom_theme,
    render_brand_header,
    render_hud_bento,
    render_command_bar_container,
    render_interactive_vastu_mandala_svg
)
from viewer_3d import render_interactive_3d_viewer


def main():
    st.set_page_config(
        page_title="Vastu Architect AI — 3D Studio",
        page_icon="🏛️",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    # Inject Single-Source 5-Token Design System Theme
    inject_custom_theme()

    # Studio Header
    render_brand_header()

    # Initialize Session State
    if "plot_params" not in st.session_state:
        st.session_state.plot_params = {
            "width": 30.0,
            "length": 50.0,
            "unit": "Feet",
            "facing": CompassDirection.NORTH.value,
            "bhk": 3,
            "floors": 2,
            "parking": True,
            "tier": "Standard",
        }

    # Handle preset quick chips
    preset_triggered = None
    if "preset_prompt" in st.session_state and st.session_state.preset_prompt:
        preset_triggered = st.session_state.preset_prompt
        st.session_state.preset_prompt = None

    # Top Animated Border-Beam AI Command Bar
    render_command_bar_container()
    st.markdown('<div class="command-beam-box"><div class="command-inner">', unsafe_allow_html=True)
    c_in, c_btn = st.columns([5, 1])
    with c_in:
        ai_prompt_val = st.text_input(
            "Natural Language AI Architect Prompt",
            placeholder="Type your dream house specs (e.g. 'Design a 35x55 North-facing duplex with 4 bedrooms, pooja room, and car parking')",
            label_visibility="collapsed",
            key="ai_prompt_input"
        )
    with c_btn:
        ai_submit_btn = st.button("✨ Synthesize", type="primary", use_container_width=True)
    st.markdown('</div></div>', unsafe_allow_html=True)

    # Architectural Preset Chips
    p_col1, p_col2, p_col3, p_col4 = st.columns(4)
    with p_col1:
        if st.button("🏷️ 30×50 East 3BHK Duplex", use_container_width=True):
            st.session_state.preset_prompt = "Design a 30x50 East-facing 3BHK duplex with parking and pooja room"
            st.rerun()
    with p_col2:
        if st.button("🏷️ 25×45 South 2BHK", use_container_width=True):
            st.session_state.preset_prompt = "Design a 25x45 South-facing 2BHK single floor house with car parking"
            st.rerun()
    with p_col3:
        if st.button("🏷️ 40×60 North 4BHK Villa", use_container_width=True):
            st.session_state.preset_prompt = "Design a 40x60 North-facing 4BHK luxury duplex villa with puja and double parking"
            st.rerun()
    with p_col4:
        if st.button("🏷️ 35×55 West Duplex with Pooja", use_container_width=True):
            st.session_state.preset_prompt = "Design a 35x55 West-facing 3BHK duplex with balcony and pooja room"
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
                "floors": parsed.floors,
                "parking": parsed.include_parking,
                "tier": parsed.budget_tier
            }
            st.session_state.floorplan = generate_vastu_layout(parsed)
            st.session_state.last_opt_report = None
            st.session_state.last_opt_explanation = None
            st.success(
                f"✨ Generated: {parsed.plot_width:.1f} × {parsed.plot_length:.1f} {parsed.unit.value}, "
                f"{parsed.facing.value}-facing, {parsed.target_bhk}BHK ({parsed.floors} Storey) with "
                f"{'Car Parking' if parsed.include_parking else 'No Parking'}."
            )
            st.rerun()

    # Sidebar: CAD Parameter Inspector
    params = st.session_state.plot_params
    with st.sidebar:
        st.markdown("## 📐 CAD PARAMETERS")

        unit_idx = 0 if params.get("unit") == "Feet" else 1
        unit_str = st.radio("Measurement Unit", ["Feet", "Meters"], index=unit_idx, horizontal=True)
        unit = UnitType.FEET if unit_str == "Feet" else UnitType.METERS

        col1, col2 = st.columns(2)
        with col1:
            plot_w = st.number_input(
                f"Width ({unit_str})",
                min_value=15.0 if unit == UnitType.FEET else 4.5,
                max_value=200.0,
                value=float(params.get("width", 30.0)),
                step=1.0
            )
        with col2:
            plot_l = st.number_input(
                f"Length ({unit_str})",
                min_value=20.0 if unit == UnitType.FEET else 6.0,
                max_value=300.0,
                value=float(params.get("length", 50.0)),
                step=1.0
            )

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
        facing_idx = facing_opts.index(curr_facing) if curr_facing in facing_opts else 0
        facing_val = st.selectbox("Plot Facing (Road Direction)", facing_opts, index=facing_idx)
        facing = CompassDirection(facing_val)

        target_bhk = st.slider(
            "Target Configuration",
            min_value=1,
            max_value=5,
            value=min(5, max(1, int(params.get("bhk", 3)))),
            format="%d BHK"
        )
        curr_floors = int(params.get("floors", 2))
        num_floors = st.selectbox(
            "Number of Floors / Storeys",
            [1, 2, 3],
            index=[1, 2, 3].index(curr_floors) if curr_floors in [1, 2, 3] else 1,
            format_func=lambda x: f"{x} Storey{'s' if x > 1 else ' (Ground Only)'}"
        )
        include_parking = st.checkbox("Include Car Parking / Porch", value=bool(params.get("parking", True)))

        tier_opts = ["Economy", "Standard", "Premium"]
        curr_tier = params.get("tier", "Standard")
        tier_idx = tier_opts.index(curr_tier) if curr_tier in tier_opts else 1
        budget_tier = st.selectbox("Construction Finishing Tier", tier_opts, index=tier_idx)

        with st.expander("🛠️ Advanced NBC Setbacks"):
            override_setbacks = st.checkbox("Override Default NBC Setbacks")
            front_sb = st.number_input("Front Setback (m)", min_value=0.0, value=2.5, step=0.5) if override_setbacks else None
            rear_sb = st.number_input("Rear Setback (m)", min_value=0.0, value=1.5, step=0.5) if override_setbacks else None
            side_sb = st.number_input("Side Setback (m)", min_value=0.0, value=1.2, step=0.2) if override_setbacks else None

        generate_btn = st.button("🚀 Re-synthesize Layout", type="primary", use_container_width=True)

    # Handle manual sidebar regeneration
    if generate_btn:
        st.session_state.plot_params = {
            "width": plot_w,
            "length": plot_l,
            "unit": unit_str,
            "facing": facing.value,
            "bhk": target_bhk,
            "floors": num_floors,
            "parking": include_parking,
            "tier": budget_tier
        }
        plot_input = PlotInput(
            plot_width=plot_w,
            plot_length=plot_l,
            unit=unit,
            facing=facing,
            target_bhk=target_bhk,
            floors=num_floors,
            include_parking=include_parking,
            budget_tier=budget_tier,
            setback_front=front_sb,
            setback_rear=rear_sb,
            setback_side_left=side_sb,
            setback_side_right=side_sb
        )
        with st.spinner("Synthesizing Vastu energy flow and optimizing NBC setbacks..."):
            st.session_state.floorplan = generate_vastu_layout(plot_input)
            st.session_state.last_opt_report = None
            st.session_state.last_opt_explanation = None

    # Ensure valid active floorplan
    if "floorplan" not in st.session_state or not hasattr(st.session_state.get("floorplan"), "num_floors"):
        plot_input = PlotInput(
            plot_width=plot_w,
            plot_length=plot_l,
            unit=unit,
            facing=facing,
            target_bhk=target_bhk,
            floors=num_floors,
            include_parking=include_parking,
            budget_tier=budget_tier,
            setback_front=front_sb,
            setback_rear=rear_sb,
            setback_side_left=side_sb,
            setback_side_right=side_sb
        )
        st.session_state.floorplan = generate_vastu_layout(plot_input)

    floorplan: FloorPlan = st.session_state.floorplan
    n_floors = getattr(floorplan, "num_floors", getattr(floorplan.plot, "floors", 1))

    # Floating Spotlight Bento HUD Cards
    cost_str = floorplan.cost_breakdown.formatted_total_inr if floorplan.cost_breakdown else "N/A"
    render_hud_bento(
        vastu_score=floorplan.vastu_compliance_score,
        builtup_sqft=floorplan.total_builtup_area * 10.7639,
        builtup_sqm=floorplan.total_builtup_area,
        coverage_pct=floorplan.ground_coverage_pct,
        cost_str=cost_str,
        tier=floorplan.plot.budget_tier,
        n_floors=n_floors
    )

    # ASYMMETRIC SPLIT HERO STAGE (58% WebGL 3D Studio / 42% 2D Blueprint & Mandala)
    hero_col_3d, hero_col_2d = st.columns([58, 42], gap="medium")

    with hero_col_3d:
        st.markdown("#### 🌐 Interactive 3D WebGL Studio")
        # Check for pre-existing or rendered Blender GLB model
        glb_candidate = os.path.join(os.getcwd(), f"{floorplan.id}_house_interior_3d.glb")
        if not os.path.exists(glb_candidate):
            glb_candidate = os.path.join(os.getcwd(), "house_interior_3d.glb")

        render_interactive_3d_viewer(
            floor_plan=floorplan,
            vastu_report=floorplan.vastu_audit,
            glb_path=glb_candidate if os.path.exists(glb_candidate) else None,
            height=680
        )

    with hero_col_2d:
        st.markdown("#### 📐 2D Blueprint & Vedic Mandala")

        current_floor = 1
        if getattr(floorplan, "num_floors", 1) > 1:
            floor_labels = {1: "Ground Floor", 2: "First Floor", 3: "Second / Terrace"}
            avail_options = [floor_labels[f] for f in range(1, floorplan.num_floors + 1)]
            selected_label = st.radio("🏢 Floor Level:", avail_options, horizontal=True)
            current_floor = [k for k, v in floor_labels.items() if v == selected_label][0]

        png_path = os.path.join(os.getcwd(), f"{floorplan.id}_floor{current_floor}_plan.png")
        render_floorplan_2d(floorplan, floor=current_floor, output_path=png_path)
        if os.path.exists(png_path):
            st.image(png_path, use_container_width=True)

        # Interactive SVG Vastu Purusha Mandala
        mandala_svg = render_interactive_vastu_mandala_svg(floorplan)
        st.markdown(mandala_svg, unsafe_allow_html=True)

    # PILL-TABBED DETAILED WORKSPACE
    st.markdown("<div style='height: 20px;'></div>", unsafe_allow_html=True)
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "🧭 Vastu Shastra Audit & Optimizer",
        "🏛️ Indian NBC 2016 Compliance",
        "💰 Material & ₹ BOQ Estimator",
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
                "Score": f"{item.score:.0f}",
                "Status": item.status,
                "Audit Observation / Remedy": item.remedy or "Naturally optimal zone alignment."
            })
        st.dataframe(pd.DataFrame(audit_records), use_container_width=True)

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

    # TAB 4: Ultra-HD Blender Raytraced Studio
    with tab4:
        st.subheader("Headless Blender 5.3 Raytraced Visualization & Model Synthesis")
        st.caption("Extrudes multi-floor architecture into full 3D geometry with foundation, walls, doors, windows, stairs, procedural modern furniture, PBR materials, and three-point sun lighting.")

        exterior_render_path = os.path.join(os.getcwd(), f"{floorplan.id}_3d_exterior_render.png")
        interior_render_path = os.path.join(os.getcwd(), f"{floorplan.id}_3d_interior_cutaway.png")
        glb_model_path = os.path.join(os.getcwd(), f"{floorplan.id}_house_interior_3d.glb")
        blend_file_path = os.path.join(os.getcwd(), f"{floorplan.id}_scene.blend")

        btn_col1, btn_col2 = st.columns([2, 1])
        with btn_col1:
            blender_path = find_blender_binary()
            st.info(f"⚡ **Blender Raytracer:** Detected at `{blender_path}`")
        with btn_col2:
            st.write("")
            gen_3d_btn = st.button("🏗️ Render High-Res Dual Views & Export GLB", type="primary", use_container_width=True)

        if gen_3d_btn:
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

    # TAB 5: CAD / PDF / GLB Export Center
    with tab5:
        st.subheader("Professional Architectural Project Exports")
        st.caption("One-click downloads for construction blueprints, CAD drafting layers, engineering PDF reports, and 3D scenes.")

        d_col1, d_col2, d_col3, d_col4 = st.columns(4)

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

        # PDF Dossier
        pdf_path = os.path.join(os.getcwd(), f"{floorplan.id}_dossier.pdf")
        export_architectural_pdf(floorplan, pdf_path)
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
                st.button("📦 3D GLB (Generate in Tab 4)", disabled=True, use_container_width=True)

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
                st.button("🧊 .blend Project (Generate in Tab 4)", disabled=True, use_container_width=True)


if __name__ == "__main__":
    main()
