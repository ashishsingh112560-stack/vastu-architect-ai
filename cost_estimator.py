"""
cost_estimator.py
Preliminary Indian construction cost and material Bill of Quantities (BOQ) calculator.
Estimates civil, finishing, MEP, and material quantities in INR.
"""

from __future__ import annotations
import json
import os
from typing import Dict, Any
from models.house_schema import CostBreakdown


def _load_standards() -> Dict[str, Any]:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_path = os.path.join(base_dir, "data", "room_standards.json")
    if os.path.exists(data_path):
        with open(data_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


STANDARDS = _load_standards()


def estimate_construction_cost(built_up_area_sqm: float, tier: str = "Standard") -> CostBreakdown:
    """
    Computes preliminary construction budget and material estimates based on built-up area.
    Supported tiers: 'Economy', 'Standard', 'Premium'
    """
    cost_data = STANDARDS.get("cost_rates_inr", {})
    tiers = cost_data.get("tiers", {})
    tier_info = tiers.get(tier, tiers.get("Standard", {"rate_per_sqft": 2150}))

    rate_per_sqft = float(tier_info.get("rate_per_sqft", 2150))
    built_up_sqft = round(built_up_area_sqm * 10.7639, 2)
    total_cost = round(built_up_sqft * rate_per_sqft, 2)

    splits = cost_data.get("cost_component_split", {
        "civil_structure_pct": 52.0,
        "finishing_architectural_pct": 28.0,
        "mep_electrical_plumbing_pct": 20.0
    })

    civil_cost = round(total_cost * (splits["civil_structure_pct"] / 100.0), 2)
    finishing_cost = round(total_cost * (splits["finishing_architectural_pct"] / 100.0), 2)
    mep_cost = round(total_cost * (splits["mep_electrical_plumbing_pct"] / 100.0), 2)

    coeffs = cost_data.get("material_coefficients_per_sqft", {
        "cement_bags": 0.42,
        "steel_kg": 3.4,
        "sand_cft": 1.8,
        "aggregate_cft": 1.35,
        "bricks_count": 18.0,
        "labor_pct_of_civil": 38.0
    })

    cement_bags = int(round(built_up_sqft * coeffs["cement_bags"]))
    steel_kg = round(built_up_sqft * coeffs["steel_kg"], 1)
    sand_cft = round(built_up_sqft * coeffs["sand_cft"], 1)
    aggregate_cft = round(built_up_sqft * coeffs["aggregate_cft"], 1)
    bricks_count = int(round(built_up_sqft * coeffs["bricks_count"]))
    labor_cost = round(civil_cost * (coeffs["labor_pct_of_civil"] / 100.0), 2)

    return CostBreakdown(
        built_up_area_sqm=round(built_up_area_sqm, 2),
        built_up_area_sqft=built_up_sqft,
        rate_per_sqft=rate_per_sqft,
        total_estimated_cost_inr=total_cost,
        civil_cost_inr=civil_cost,
        finishing_cost_inr=finishing_cost,
        mep_cost_inr=mep_cost,
        labor_cost_inr=labor_cost,
        cement_bags=cement_bags,
        steel_kg=steel_kg,
        sand_cft=sand_cft,
        aggregate_cft=aggregate_cft,
        bricks_count=bricks_count
    )
