"""
tests/test_interior_designer.py
Unit tests for AI Interior Design Engine and style-driven specifications.
"""

import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from models.house_schema import PlotInput, CompassDirection, UnitType
from floorplan_engine import generate_vastu_layout
from interior_designer import (
    get_available_styles,
    get_style_details,
    generate_interior_plan,
    InteriorPlan,
    RoomInteriorSpec,
    DEFAULT_STYLE
)
from cost_estimator import estimate_interior_cost
from ai_assistant import _parse_heuristic
from drawing_exporter import export_architectural_pdf


def test_available_interior_styles():
    styles = get_available_styles()
    expected = [
        "Neo-Vedic Teak & Brass",
        "Modern Minimalist",
        "Contemporary Indian",
        "Warm Japandi"
    ]
    for exp in expected:
        assert exp in styles, f"Expected style {exp} not found in available styles"


def test_style_details_attributes():
    for style_name in get_available_styles():
        details = get_style_details(style_name)
        assert "materials" in details
        assert "lighting" in details
        assert "rate_per_sqft_inr" in details
        assert details["rate_per_sqft_inr"] > 1000

        materials = details["materials"]
        assert "wall_finish" in materials
        assert "wall_color_hex" in materials
        assert "flooring_material" in materials
        assert "wood_finish" in materials
        assert "metal_accent" in materials


def test_generate_interior_plan_all_styles():
    plot = PlotInput(
        plot_width=30,
        plot_length=50,
        unit=UnitType.FEET,
        facing=CompassDirection.EAST,
        target_bhk=3,
        floors=2,
        include_parking=True
    )
    floorplan = generate_vastu_layout(plot)
    assert len(floorplan.rooms) > 0

    styles = get_available_styles()
    for s_name in styles:
        plan: InteriorPlan = generate_interior_plan(floorplan, style_name=s_name)
        assert plan.style_name == s_name
        assert plan.total_interior_cost_inr > 0
        assert len(plan.rooms) == len(floorplan.rooms)

        # Check each room spec
        for r_spec in plan.rooms:
            assert isinstance(r_spec, RoomInteriorSpec)
            assert r_spec.width_ft > 0
            assert r_spec.length_ft > 0
            assert r_spec.area_sqft > 0
            assert r_spec.element in ["Water", "Fire", "Earth", "Air", "Space"]
            assert len(r_spec.furniture_checklist) > 0
            assert r_spec.estimated_interior_cost_inr > 0
            assert r_spec.wall_color_hex.startswith("#")
            assert r_spec.flooring_hex.startswith("#")


def test_cost_estimator_interior_addon():
    res = estimate_interior_cost(built_up_area_sqft=1800, style_name="Warm Japandi")
    assert res["style_name"] == "Warm Japandi"
    assert res["rate_per_sqft"] == 1950.0
    assert res["total_interior_cost_inr"] == 1800 * 1950.0
    assert "breakdown" in res
    assert res["breakdown"]["modular_woodwork_inr"] > 0


def test_ai_nlp_interior_style_extraction():
    p1 = _parse_heuristic("Design a 30x50 East 3BHK duplex with Warm Japandi interiors and parking")
    assert p1.interior_style == "Warm Japandi"

    p2 = _parse_heuristic("40x60 North facing 4BHK with modern minimalist interior architecture")
    assert p2.interior_style == "Modern Minimalist"

    p3 = _parse_heuristic("35x55 West duplex with Contemporary Indian wooden jaali and pooja")
    assert p3.interior_style == "Contemporary Indian"

    p4 = _parse_heuristic("25x45 South 2BHK with Neo-Vedic Teak & Brass finishes")
    assert p4.interior_style == "Neo-Vedic Teak & Brass"


def test_pdf_export_incorporates_interior_plan(tmp_path):
    plot = PlotInput(
        plot_width=30,
        plot_length=50,
        unit=UnitType.FEET,
        facing=CompassDirection.NORTH,
        target_bhk=2,
        floors=1,
        interior_style="Contemporary Indian"
    )
    floorplan = generate_vastu_layout(plot)
    interior_plan = generate_interior_plan(floorplan, style_name="Contemporary Indian")

    pdf_file = str(tmp_path / "test_interior_dossier.pdf")
    out_path = export_architectural_pdf(floorplan, output_path=pdf_file, interior_plan=interior_plan)
    assert os.path.exists(out_path)
    assert os.path.getsize(out_path) > 1000
