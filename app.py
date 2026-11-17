"""
app.py
Streamlit Web UI for Vastu Architect AI.
Features interactive floor plan generation, Vastu & NBC audit dashboards,
CAD/PDF downloads, BOQ material cost calculator, and AI Architectural Consultant.
"""

import os
import json
import streamlit as st
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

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


def main():
    st.set_page_config(
        page_title="Vastu Architect AI",
        page_icon="🏛️",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    st.markdown("""
<style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1A5276;
        margin-bottom: 0px;
    }
    .sub-header {
        font-size: 1.05rem;
        color: #5D6D7E;
        margin-bottom: 12px;
    }
    .metric-card {
        background-color: #F8F9FA;
        border-radius: 8px;
        padding: 14px;
        border-left: 4px solid #2980B9;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 44px;
        padding-top: 10px;
        padding-bottom: 10px;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)
    st.markdown('<p class="main-header">🏛️ Vastu Architect AI</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Automated Vastu Shastra & Indian NBC 2016 Compliant Floor Plans, CAD Exports & Material BOQ</p>', unsafe_allow_html=True)

    # Initialize session state for persistent parameters
    if "plot_params" not in st.session_state:
        st.session_state.plot_params = {
            "width": 30.0,
            "length": 45.0,
            "unit": "Feet",
            "facing": CompassDirection.EAST.value,
            "bhk": 2,
            "floors": 1,
            "parking": False,
            "tier": "Standard",
        }

    # Top Conversational "AI Architect Prompt"
    with st.container():
        st.markdown("##### 💬 Conversational AI Architect Prompt")
        col_in, col_btn = st.columns([5, 1])
        with col_in:
            ai_prompt_text = st.text_input(
                "Describe your dream house requirements:",
                placeholder="e.g. Design a 35x55 North-facing duplex with 4 bedrooms, pooja room, and car parking",
                label_visibility="collapsed"
            )
        with col_btn:
            ai_submit_btn = st.button("✨ Generate with AI", type="primary", use_container_width=True)

    if ai_submit_btn and ai_prompt_text:
        with st.spinner("AI Architect is extracting specifications and synthesizing layout..."):
            parsed = parse_natural_language_requirements(ai_prompt_text)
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
                f"{'Parking' if parsed.include_parking else 'No Dedicated Parking'}."
            )
            st.rerun()

    # Sidebar: Input Form
    params = st.session_state.plot_params
    with st.sidebar:
        st.header("📐 Plot & Design Parameters")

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
                f"Length/Depth ({unit_str})",
                min_value=20.0 if unit == UnitType.FEET else 6.0,
                max_value=300.0,
                value=float(params.get("length", 45.0)),
                step=1.0
            )

        facing_opts = [
            CompassDirection.EAST.value,
            CompassDirection.NORTH.value,
            CompassDirection.NORTH_EAST.value,
            CompassDirection.NORTH_WEST.value,
            CompassDirection.WEST.value,
            CompassDirection.SOUTH.value,
            CompassDirection.SOUTH_EAST.value,
            CompassDirection.SOUTH_WEST.value,
        ]
        curr_facing = params.get("facing", CompassDirection.EAST.value)
        facing_idx = facing_opts.index(curr_facing) if curr_facing in facing_opts else 0
        facing_val = st.selectbox("Plot Facing (Road Direction)", facing_opts, index=facing_idx)
        facing = CompassDirection(facing_val)

        target_bhk = st.slider(
            "Target Configuration",
            min_value=1,
            max_value=5,
            value=min(5, max(1, int(params.get("bhk", 2)))),
            format="%d BHK"
        )
        curr_floors = int(params.get("floors", 1))
        num_floors = st.selectbox(
            "Number of Floors / Storeys",
            [1, 2, 3],
            index=[1, 2, 3].index(curr_floors) if curr_floors in [1, 2, 3] else 0,
            format_func=lambda x: f"{x} Storey{'s' if x > 1 else ' (Ground Floor Only)'}"
        )
        include_parking = st.checkbox("Include Car Parking / Porch", value=bool(params.get("parking", False)))
        
        tier_opts = ["Economy", "Standard", "Premium"]
        curr_tier = params.get("tier", "Standard")
        tier_idx = tier_opts.index(curr_tier) if curr_tier in tier_opts else 1
        budget_tier = st.selectbox("Construction Finishing Tier", tier_opts, index=tier_idx)

        with st.expander("🛠️ Advanced NBC Setbacks"):
            override_setbacks = st.checkbox("Override Default NBC Setbacks")
            front_sb = st.number_input("Front Setback (m)", min_value=0.0, value=2.5, step=0.5) if override_setbacks else None
            rear_sb = st.number_input("Rear Setback (m)", min_value=0.0, value=1.5, step=0.5) if override_setbacks else None
            side_sb = st.number_input("Side Setback (m)", min_value=0.0, value=1.2, step=0.2) if override_setbacks else None

        generate_btn = st.button("🚀 Generate Architectural Plan", type="primary", use_container_width=True)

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

    # Initialize or refresh floorplan in state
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

    # KPI Top Metrics Banner
    m_col1, m_col2, m_col3, m_col4 = st.columns(4)
    with m_col1:
        st.metric(
            "Vastu Score",
            f"{floorplan.vastu_compliance_score:.1f} / 100",
            delta="High Harmony" if floorplan.vastu_compliance_score >= 80 else "Acceptable"
        )
    with m_col2:
        st.metric(
            "Total Built-Up Area",
            f"{floorplan.total_builtup_area * 10.7639:.0f} sq.ft",
            f"{floorplan.total_builtup_area:.1f} m² ({n_floors} storeys)"
        )
    with m_col3:
        st.metric("Ground Coverage", f"{floorplan.ground_coverage_pct:.1f}%", "NBC Limit: <= 65%")
    with m_col4:
        cost_str = floorplan.cost_breakdown.formatted_total_inr if floorplan.cost_breakdown else "N/A"
        st.metric("Estimated Cost", cost_str, f"Tier: {floorplan.plot.budget_tier}")

    st.divider()

    # Multi-tab view
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "📐 2D Floor Plan",
        "🧭 Vastu Compliance Audit",
        "🏛️ NBC Bylaws Report",
        "💰 Cost & Material BOQ",
        "🧊 3D House Model & Render",
        "🤖 AI Architectural Consultant"
    ])

    # TAB 1: 2D Floor Plan
    with tab1:
        st.subheader("Architectural 2D Plan & Clearances")

        current_floor = 1
        if getattr(floorplan, "num_floors", 1) > 1:
            floor_labels = {1: "Ground Floor", 2: "First Floor", 3: "Second / Roof Terrace"}
            avail_options = [floor_labels[f] for f in range(1, floorplan.num_floors + 1)]
            selected_label = st.radio("🏢 Select Floor Level to View:", avail_options, horizontal=True)
            current_floor = [k for k, v in floor_labels.items() if v == selected_label][0]

        png_path = os.path.join(os.getcwd(), f"{floorplan.id}_floor{current_floor}_plan.png")
        render_floorplan_2d(floorplan, floor=current_floor, output_path=png_path)

        c1, c2 = st.columns([3, 1])
        with c1:
            if os.path.exists(png_path):
                st.image(png_path, use_container_width=True)
        with c2:
            st.markdown("### 📥 Project Exports")
            if os.path.exists(png_path):
                with open(png_path, "rb") as f:
                    st.download_button(
                        f"🖼️ Download Floor {current_floor} PNG",
                        f.read(),
                        file_name=f"{floorplan.id}_floor{current_floor}.png",
                        mime="image/png",
                        use_container_width=True
                    )

            dxf_path = os.path.join(os.getcwd(), f"{floorplan.id}_cad.dxf")
            export_floorplan_dxf(floorplan, dxf_path)
            if os.path.exists(dxf_path):
                with open(dxf_path, "rb") as f:
                    st.download_button(
                        "📐 Download AutoCAD DXF (All Floors)",
                        f.read(),
                        file_name=f"{floorplan.id}.dxf",
                        mime="application/dxf",
                        use_container_width=True
                    )

            pdf_path = os.path.join(os.getcwd(), f"{floorplan.id}_dossier.pdf")
            export_architectural_pdf(floorplan, pdf_path)
            if os.path.exists(pdf_path):
                with open(pdf_path, "rb") as f:
                    st.download_button(
                        "📄 Download Client PDF Dossier (All Floors)",
                        f.read(),
                        file_name=f"{floorplan.id}_dossier.pdf",
                        mime="application/pdf",
                        use_container_width=True
                    )

    # TAB 2: Vastu Compliance Audit
    with tab2:
        st.subheader(f"Vastu Shastra Spatial Audit (Current Harmony: {floorplan.vastu_compliance_score:.1f}/100)")

        # One-Click Vastu Optimizer Section
        st.markdown("---")
        opt_col1, opt_col2 = st.columns([3, 1])
        with opt_col1:
            st.markdown("#### 🪄 Instant Vedic Spatial Optimization")
            st.caption(
                "Detect suboptimal rooms (e.g. toilets or bedrooms in conflict quadrants) and shift them "
                "toward their ideal Vedic quadrants: Master in SW (Nairutya), Kitchen in SE (Agni), "
                "Toilets in NW (Vayu), and Puja in NE (Ishanya)."
            )
        with opt_col2:
            st.write("")
            optimize_btn = st.button("✨ One-Click Optimize Vastu", type="primary", use_container_width=True)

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
            with st.expander("📖 Homeowner Explanation & Vedic Realignment Details", expanded=True):
                if st.session_state.get("last_opt_explanation"):
                    st.markdown(st.session_state.last_opt_explanation)
                st.markdown("**Applied Realignment Adjustments:**")
                for opt in rep.get("optimizations", []):
                    st.markdown(f"- ✅ {opt}")
        st.markdown("---")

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

    # TAB 3: NBC Bylaws Report
    with tab3:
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

    # TAB 4: Cost & Material BOQ
    with tab4:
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

    # TAB 5: 3D House Model & Render
    with tab5:
        st.subheader("Automated Headless 3D House Visualization & Model Export")
        st.caption("Extrudes multi-floor architecture from your floor plan into complete 3D geometry with foundation slab, walls, doors, windows, stairs, procedural modern furniture, materials, and three-point sun lighting.")

        exterior_render_path = os.path.join(os.getcwd(), f"{floorplan.id}_3d_exterior_render.png")
        interior_render_path = os.path.join(os.getcwd(), f"{floorplan.id}_3d_interior_cutaway.png")
        glb_model_path = os.path.join(os.getcwd(), f"{floorplan.id}_house_interior_3d.glb")
        blend_file_path = os.path.join(os.getcwd(), f"{floorplan.id}_scene.blend")

        btn_col1, btn_col2 = st.columns([2, 1])
        with btn_col1:
            blender_path = find_blender_binary()
            st.info(f"⚡ **Blender Engine:** Detected at `{blender_path}`")
        with btn_col2:
            st.write("")
            gen_3d_btn = st.button("🏗️ Generate 3D Model & Renders", type="primary", use_container_width=True)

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
                    st.success("🎉 **3D House Model, Exterior Render, and Furnished Cutaway generated successfully!**")
                else:
                    st.error(f"Failed to generate 3D model:\n{output_log}")

        # Display rendered images if available
        has_ext = os.path.exists(exterior_render_path)
        has_int = os.path.exists(interior_render_path)

        if has_ext or has_int:
            st.markdown("### 📸 Dual Architectural Views: Exterior & Furnished Interior Cutaway")
            r_col1, r_col2 = st.columns(2)
            with r_col1:
                if has_ext:
                    st.image(exterior_render_path, caption=f"Exterior Architectural View: {floorplan.title}", use_container_width=True)
                else:
                    st.info("Exterior architectural render pending...")
            with r_col2:
                if has_int:
                    st.image(interior_render_path, caption="Furnished Interior Cutaway (Top-Down 45° Dollhouse View)", use_container_width=True)
                else:
                    st.info("Interior cutaway render pending...")

            st.markdown("### 💾 Export Furnished 3D Model & High-Resolution Renders")
            d_col1, d_col2, d_col3, d_col4 = st.columns(4)
            with d_col1:
                if has_ext:
                    with open(exterior_render_path, "rb") as f:
                        st.download_button(
                            "🖼️ Exterior Render (PNG)",
                            f.read(),
                            file_name=f"{floorplan.id}_3d_exterior_render.png",
                            mime="image/png",
                            use_container_width=True
                        )
            with d_col2:
                if has_int:
                    with open(interior_render_path, "rb") as f:
                        st.download_button(
                            "🏡 Interior Cutaway (PNG)",
                            f.read(),
                            file_name=f"{floorplan.id}_3d_interior_cutaway.png",
                            mime="image/png",
                            use_container_width=True
                        )
            with d_col3:
                if os.path.exists(glb_model_path):
                    with open(glb_model_path, "rb") as f:
                        st.download_button(
                            "📦 Furnished 3D Model (GLB)",
                            f.read(),
                            file_name=f"{floorplan.id}_house_interior_3d.glb",
                            mime="model/gltf-binary",
                            use_container_width=True
                        )
            with d_col4:
                if os.path.exists(blend_file_path):
                    with open(blend_file_path, "rb") as f:
                        st.download_button(
                            "🧊 Blender Project (.blend)",
                            f.read(),
                            file_name=f"{floorplan.id}_scene.blend",
                            mime="application/x-blender",
                            use_container_width=True
                        )
        else:
            st.info("👆 Click **'Generate 3D Model & Renders'** above to compile the furnished 3D model and render both isometric exterior and interior dollhouse cutaway views.")

    # TAB 6: AI Architectural Consultant
    with tab6:
        st.subheader("Natural Language Requirement Parser & Vedic Explainer")
        user_prompt = st.text_area(
            "Enter your requirements in free-form English:",
            value="I have a 30x45 feet plot facing East, want a 2BHK house with standard budget and maximum Vastu compliance",
            height=85
        )
        if st.button("🧠 Parse with AI & Update Plan", type="primary"):
            with st.spinner("Analyzing requirements and synthesizing layout..."):
                parsed_plot = parse_natural_language_requirements(user_prompt)
                st.session_state.floorplan = generate_vastu_layout(parsed_plot)
                st.session_state.plot_params = {
                    "width": parsed_plot.plot_width,
                    "length": parsed_plot.plot_length,
                    "unit": "Feet" if parsed_plot.unit == UnitType.FEET else "Meters",
                    "facing": parsed_plot.facing.value,
                    "bhk": parsed_plot.target_bhk,
                    "floors": parsed_plot.floors,
                    "parking": parsed_plot.include_parking,
                    "tier": parsed_plot.budget_tier
                }
                st.rerun()

        st.markdown("### Architectural & Energy Rationale")
        explanation = explain_design_choices(floorplan)
        st.markdown(explanation)


if __name__ == "__main__":
    main()
