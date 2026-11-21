"""
tests/test_floorplan.py
Pytest suite verifying data models, geometry, Vastu scoring, NBC compliance, and exporters.
"""

import os
import pytest
from shapely.geometry import box

from models.house_schema import (
    CompassDirection,
    RoomType,
    PlotInput,
    UnitType,
    FloorPlan,
    Room,
    Wall,
    Door,
    Window
)
from building_rules import calculate_setbacks, get_buildable_envelope, evaluate_nbc_compliance
from vastu_engine import get_compass_zone, audit_floorplan_vastu, evaluate_room_vastu
from cost_estimator import estimate_construction_cost
from floorplan_engine import generate_vastu_layout, validate_room_geometries
from drawing_exporter import render_floorplan_2d, export_floorplan_dxf, export_architectural_pdf
from ai_assistant import (
    parse_natural_language_requirements,
    explain_and_optimize_vastu,
    _parse_json_to_plot_input,
    PLOT_INPUT_SCHEMA
)


def test_plot_input_conversions():
    """Verify metric and imperial unit conversions and area formulas."""
    p_ft = PlotInput(plot_width=30, plot_length=40, unit=UnitType.FEET, facing=CompassDirection.EAST)
    assert round(p_ft.width_m, 2) == 9.14
    assert round(p_ft.length_m, 2) == 12.19
    assert p_ft.plot_area_sqft == 1200.0

    p_m = PlotInput(plot_width=10, plot_length=15, unit=UnitType.METERS, facing=CompassDirection.NORTH)
    assert p_m.width_m == 10.0
    assert p_m.length_m == 15.0
    assert p_m.plot_area_sqm == 150.0


def test_vastu_compass_mapping():
    """Verify 8-direction zone mapping and Brahmasthan."""
    # Plot 12m x 15m
    w, l = 12.0, 15.0
    # SW corner (0.5, 0.5)
    assert get_compass_zone(0.5, 0.5, w, l) == CompassDirection.SOUTH_WEST
    # SE corner (11.5, 0.5)
    assert get_compass_zone(11.5, 0.5, w, l) == CompassDirection.SOUTH_EAST
    # NE corner (11.5, 14.5)
    assert get_compass_zone(11.5, 14.5, w, l) == CompassDirection.NORTH_EAST
    # NW corner (0.5, 14.5)
    assert get_compass_zone(0.5, 14.5, w, l) == CompassDirection.NORTH_WEST
    # Center (Brahmasthan) (6.0, 7.5)
    assert get_compass_zone(6.0, 7.5, w, l) == CompassDirection.CENTER_BRAHMASTHAN


def test_vastu_room_evaluation():
    """Verify ideal vs conflict Vastu room placements."""
    score, status, _ = evaluate_room_vastu(RoomType.MASTER_BEDROOM, CompassDirection.SOUTH_WEST)
    assert score == 100.0
    assert status == "Optimal"

    score_def, status_def, _ = evaluate_room_vastu(RoomType.KITCHEN, CompassDirection.NORTH_EAST)
    assert score_def <= 35.0
    assert status_def == "Conflict"


def test_toilet_bathroom_vastu_rules():
    """
    Verify refined Toilet/Bathroom Vastu rules:
    - NW and West score 100 (Optimal/Ideal)
    - SE transition scores 60 (Acceptable with remedy)
    - South, South-West, North-East, and Brahmasthan score <= 30 (Conflict with specific remedies)
    """
    # 1. Ideal Zones
    score_nw, status_nw, _ = evaluate_room_vastu(RoomType.BATHROOM_WC, CompassDirection.NORTH_WEST)
    assert score_nw == 100.0
    assert status_nw == "Optimal"

    score_w, status_w, _ = evaluate_room_vastu(RoomType.BATHROOM_WC, CompassDirection.WEST)
    assert score_w == 100.0
    assert status_w == "Optimal"

    # 2. Transition Zone
    score_se, status_se, rem_se = evaluate_room_vastu(RoomType.BATHROOM_WC, CompassDirection.SOUTH_EAST)
    assert score_se == 60.0
    assert status_se == "Acceptable"
    assert "Agni" in rem_se

    # 3. Conflict Zones
    for conflict_zone in [CompassDirection.SOUTH, CompassDirection.SOUTH_WEST, CompassDirection.NORTH_EAST, CompassDirection.CENTER_BRAHMASTHAN]:
        score, status, rem = evaluate_room_vastu(RoomType.BATHROOM_WC, conflict_zone)
        assert score <= 30.0, f"Expected score <= 30 for Toilet in {conflict_zone}, got {score}"
        assert status == "Conflict", f"Expected 'Conflict' status for Toilet in {conflict_zone}, got {status}"
        assert len(rem) > 10, f"Missing remedy for Toilet in {conflict_zone}"


def test_multifloor_layout_generation():
    """
    Verify multi-floor generation (Floor 1 & Floor 2) with vertical alignment:
    - Floor 1 includes Living, Kitchen, Parking, Guest Bedroom, and Staircase
    - Floor 2 places Master Suite, Children's Bedrooms, Family Lounge, Balcony
    - Staircase shaft coordinates match 100% vertically between floors
    """
    plot = PlotInput(
        plot_width=30,
        plot_length=50,
        unit=UnitType.FEET,
        facing=CompassDirection.EAST,
        target_bhk=3,
        floors=2,
        include_parking=True
    )
    plan = generate_vastu_layout(plot)

    assert plan.num_floors == 2
    assert len(plan.rooms) >= 12

    # Floor 1 (Ground Floor) rooms
    f1_rooms = plan.get_rooms_for_floor(1)
    f1_types = {r.room_type for r in f1_rooms}
    assert RoomType.LIVING_ROOM in f1_types
    assert RoomType.KITCHEN in f1_types
    assert RoomType.PARKING in f1_types
    assert RoomType.BEDROOM in f1_types
    assert RoomType.STAIRCASE in f1_types

    # Floor 2 (First Floor) rooms
    f2_rooms = plan.get_rooms_for_floor(2)
    f2_types = {r.room_type for r in f2_rooms}
    assert RoomType.MASTER_BEDROOM in f2_types
    assert RoomType.BEDROOM in f2_types
    assert RoomType.LIVING_ROOM in f2_types  # Family Lounge
    assert RoomType.BALCONY in f2_types
    assert RoomType.STAIRCASE in f2_types

    # Vertical Alignment Check for Staircase Shaft
    stair_f1 = [r for r in f1_rooms if r.room_type == RoomType.STAIRCASE][0]
    stair_f2 = [r for r in f2_rooms if r.room_type == RoomType.STAIRCASE][0]
    assert (stair_f1.x, stair_f1.y, stair_f1.width, stair_f1.length) == (stair_f2.x, stair_f2.y, stair_f2.width, stair_f2.length)

    # Master Bedroom in SW on Floor 2
    mbr_f2 = [r for r in f2_rooms if r.room_type == RoomType.MASTER_BEDROOM][0]
    assert mbr_f2.zone == CompassDirection.SOUTH_WEST

    # Non-overlap check for both floors
    env = get_buildable_envelope(plot)
    v1, e1 = validate_room_geometries(f1_rooms, env)
    assert v1, f"Floor 1 geometry error: {e1}"
    v2, e2 = validate_room_geometries(f2_rooms, env)
    assert v2, f"Floor 2 geometry error: {e2}"


def test_three_floor_layout_and_exports(tmp_path):
    """Verify 3-floor layout generation and multi-floor CAD/PDF exports."""
    plot = PlotInput(
        plot_width=30,
        plot_length=50,
        unit=UnitType.FEET,
        facing=CompassDirection.NORTH,
        target_bhk=3,
        floors=3,
        include_parking=True
    )
    plan = generate_vastu_layout(plot)
    assert plan.num_floors == 3

    # Check Floor 3 rooms
    f3_rooms = plan.get_rooms_for_floor(3)
    f3_types = {r.room_type for r in f3_rooms}
    assert RoomType.STAIRCASE in f3_types
    assert RoomType.BALCONY in f3_types  # Open Roof Terrace

    # Check DXF multi-floor export
    dxf_path = str(tmp_path / "three_floor.dxf")
    export_floorplan_dxf(plan, dxf_path)
    assert os.path.exists(dxf_path)
    assert os.path.getsize(dxf_path) > 1000

    # Check PDF multi-floor dossier export
    pdf_path = str(tmp_path / "three_floor_dossier.pdf")
    export_architectural_pdf(plan, pdf_path)
    assert os.path.exists(pdf_path)
    assert os.path.getsize(pdf_path) > 1000


def test_nbc_setbacks():
    """Verify Indian National Building Code setbacks calculation."""
    plot = PlotInput(plot_width=30, plot_length=40, unit=UnitType.FEET, facing=CompassDirection.NORTH)
    front, rear, side_l, side_r = calculate_setbacks(plot)
    assert front >= 1.5
    assert rear >= 1.0
    assert side_l >= 1.0
    assert side_r >= 1.0


def test_deterministic_layout_generation():
    """Verify complete floor plan generation, geometry containment, and zero overlaps."""
    plot = PlotInput(
        plot_width=30,
        plot_length=50,
        unit=UnitType.FEET,
        facing=CompassDirection.EAST,
        target_bhk=2
    )
    plan = generate_vastu_layout(plot)

    assert plan is not None
    assert len(plan.rooms) >= 5
    assert plan.total_builtup_area > 0
    assert plan.vastu_compliance_score >= 80.0
    assert len(plan.walls) > 0
    assert len(plan.doors) > 0

    # Validate with Shapely
    env = get_buildable_envelope(plot)
    valid, errors = validate_room_geometries(plan.rooms, env)
    assert valid, f"Geometric validation errors: {errors}"


def test_cost_estimator():
    """Verify material BOQ and tiered cost calculations."""
    cost_std = estimate_construction_cost(100.0, tier="Standard")
    assert cost_std.total_estimated_cost_inr > 0
    assert cost_std.cement_bags > 0
    assert cost_std.steel_kg > 0
    assert cost_std.sand_cft > 0
    assert cost_std.bricks_count > 0

    cost_prem = estimate_construction_cost(100.0, tier="Premium")
    assert cost_prem.total_estimated_cost_inr > cost_std.total_estimated_cost_inr


def test_export_engines(tmp_path):
    """Verify 2D PNG, DXF, and PDF file generation."""
    plot = PlotInput(plot_width=30, plot_length=40, unit=UnitType.FEET, facing=CompassDirection.NORTH, target_bhk=2)
    plan = generate_vastu_layout(plot)

    png_path = str(tmp_path / "test_plan.png")
    dxf_path = str(tmp_path / "test_cad.dxf")
    pdf_path = str(tmp_path / "test_report.pdf")

    out_png = render_floorplan_2d(plan, png_path)
    assert os.path.exists(out_png)
    assert os.path.getsize(out_png) > 1000

    out_dxf = export_floorplan_dxf(plan, dxf_path)
    assert os.path.exists(out_dxf)
    assert os.path.getsize(out_dxf) > 500

    out_pdf = export_architectural_pdf(plan, pdf_path)
    assert os.path.exists(out_pdf)
    assert os.path.getsize(out_pdf) > 1000


def test_ai_nlp_parser():
    """Verify natural language requirement parser with fallback regex."""
    query = "Design a 3bhk house on 40x60 feet plot facing North with luxury budget"
    parsed = parse_natural_language_requirements(query)
    assert parsed.plot_width == 40.0
    assert parsed.plot_length == 60.0
    assert parsed.unit == UnitType.FEET
    assert parsed.facing == CompassDirection.NORTH
    assert parsed.target_bhk == 3
    assert parsed.budget_tier == "Premium"


def test_ai_schema_parser():
    """Verify structured JSON schema parsing into typed PlotInput parameters."""
    sample_json = '''{
        "plot_width": 35.0,
        "plot_length": 55.0,
        "unit": "feet",
        "facing": "North",
        "floors": 2,
        "bedrooms": 4,
        "bathrooms": 3,
        "parking": true,
        "pooja_room": true,
        "budget_tier": "Standard"
    }'''
    parsed = _parse_json_to_plot_input(sample_json)
    assert parsed is not None
    assert parsed.plot_width == 35.0
    assert parsed.plot_length == 55.0
    assert parsed.unit == UnitType.FEET
    assert parsed.facing == CompassDirection.NORTH
    assert parsed.target_bhk == 4
    assert parsed.floors == 2
    assert parsed.include_parking is True
    assert parsed.budget_tier == "Standard"
    assert "properties" in PLOT_INPUT_SCHEMA
    assert "required" in PLOT_INPUT_SCHEMA


def test_vastu_optimizer_and_explanation():
    """Verify one-click Vastu optimizer reassigns rooms to ideal zones and returns homeowner explanation."""
    plot = PlotInput(plot_width=30, plot_length=50, unit=UnitType.FEET, facing=CompassDirection.EAST, target_bhk=3)
    plan = generate_vastu_layout(plot)

    explanation, opt_plan, report = explain_and_optimize_vastu(plan)
    assert opt_plan is not None
    assert "before_score" in report
    assert "after_score" in report
    assert "optimizations" in report
    assert len(report["optimizations"]) > 0
    assert len(explanation) > 0
    assert opt_plan.vastu_compliance_score >= 80.0


def test_blender_3d_house_generation(tmp_path):
    """Verify headless Blender 3D extrusion, modern interior furniture, dual rendering, and GLB export."""
    from blender_generator import generate_3d_house_model, find_blender_binary
    import json

    blender_exe = find_blender_binary()
    if not os.path.exists(blender_exe):
        pytest.skip("Blender executable not found on system.")

    plot = PlotInput(plot_width=30, plot_length=45, unit=UnitType.FEET, facing=CompassDirection.NORTH, target_bhk=3, floors=2, include_parking=True)
    plan = generate_vastu_layout(plot)
    plan_dict = json.loads(plan.model_dump_json())

    exterior_out = str(tmp_path / "3d_exterior_render.png")
    interior_out = str(tmp_path / "3d_interior_cutaway.png")
    glb_out = str(tmp_path / "house_interior_3d.glb")
    blend_out = str(tmp_path / "test_scene.blend")

    success, log = generate_3d_house_model(
        plan_dict,
        render_path=exterior_out,
        interior_render_path=interior_out,
        glb_path=glb_out,
        blend_path=blend_out,
        blender_bin=blender_exe
    )
    assert success is True, f"Blender generation failed: {log}"
    assert os.path.exists(exterior_out) and os.path.getsize(exterior_out) > 5000
    assert os.path.exists(interior_out) and os.path.getsize(interior_out) > 5000
    assert os.path.exists(glb_out) and os.path.getsize(glb_out) > 1000
    assert os.path.exists(blend_out) and os.path.getsize(blend_out) > 1000


def test_amenities_and_budget_variance():
    """Verify Swimming Pool in Ishanya, Home Theater in Varuna, and target budget calculations."""
    plot = PlotInput(
        plot_width=40,
        plot_length=60,
        unit=UnitType.FEET,
        facing=CompassDirection.NORTH,
        target_bhk=4,
        floors=2,
        include_parking=True,
        include_swimming_pool=True,
        include_home_theater=True,
        target_budget_lakhs=110.0,
        budget_tier="Premium"
    )
    plan = generate_vastu_layout(plot)
    assert plan is not None
    assert plan.num_floors == 2

    # Check room allocations
    f1_rooms = plan.get_rooms_for_floor(1)
    f2_rooms = plan.get_rooms_for_floor(2)

    pool_room = next((r for r in f1_rooms if r.room_type == RoomType.SWIMMING_POOL), None)
    assert pool_room is not None, "Swimming Pool should be generated on Floor 1"
    assert pool_room.zone == CompassDirection.NORTH_EAST, "Pool must be in sacred Ishanya (NE)"
    assert pool_room.vastu_score == 100.0

    theater_room = next((r for r in f2_rooms if r.room_type == RoomType.HOME_THEATER), None)
    assert theater_room is not None, "Home Theater should be generated on Floor 2"
    assert theater_room.zone in [CompassDirection.WEST, CompassDirection.NORTH_WEST]
    assert theater_room.vastu_score == 100.0

    # Geometric non-overlap checks on both floors
    env = get_buildable_envelope(plot)
    v1, e1 = validate_room_geometries(f1_rooms, env)
    assert v1, f"Floor 1 geometry error with pool: {e1}"
    v2, e2 = validate_room_geometries(f2_rooms, env)
    assert v2, f"Floor 2 geometry error with theater: {e2}"

    # Cost breakdown checks
    cb = plan.cost_breakdown
    assert cb is not None
    assert cb.swimming_pool_cost_inr == 750000.0
    assert cb.home_theater_cost_inr == 650000.0
    assert cb.target_budget_inr == 11000000.0
    assert cb.total_estimated_cost_inr > (750000.0 + 650000.0)
    assert hasattr(cb, "budget_variance_inr")



