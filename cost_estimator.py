"""
cost_estimator.py
Preliminary Indian construction cost and material Bill of Quantities (BOQ) calculator.
Estimates civil, finishing, MEP, and material quantities in INR.
"""

from __future__ import annotations
import json
import os
from typing import Dict, Any, Optional
from models.house_schema import CostBreakdown


def _load_standards() -> Dict[str, Any]:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_path = os.path.join(base_dir, "data", "room_standards.json")
    if os.path.exists(data_path):
        with open(data_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


STANDARDS = _load_standards()


def estimate_construction_cost(
    built_up_area_sqm: float,
    tier: str = "Standard",
    include_pool: bool = False,
    include_theater: bool = False,
    target_budget_lakhs: Optional[float] = None
) -> CostBreakdown:
    """
    Computes preliminary construction budget and material estimates based on built-up area.
    Supported tiers: 'Economy', 'Standard', 'Premium'
    """
    from typing import Optional
    cost_data = STANDARDS.get("cost_rates_inr", {})
    tiers = cost_data.get("tiers", {})
    tier_info = tiers.get(tier, tiers.get("Standard", {"rate_per_sqft": 2150}))

    rate_per_sqft = float(tier_info.get("rate_per_sqft", 2150))
    built_up_sqft = round(built_up_area_sqm * 10.7639, 2)
    base_structure_cost = round(built_up_sqft * rate_per_sqft, 2)

    pool_cost = 750000.0 if include_pool else 0.0
    theater_cost = 650000.0 if include_theater else 0.0
    total_cost = base_structure_cost + pool_cost + theater_cost

    splits = cost_data.get("cost_component_split", {
        "civil_structure_pct": 52.0,
        "finishing_architectural_pct": 28.0,
        "mep_electrical_plumbing_pct": 20.0
    })

    civil_cost = round(base_structure_cost * (splits["civil_structure_pct"] / 100.0) + (pool_cost * 0.65), 2)
    finishing_cost = round(base_structure_cost * (splits["finishing_architectural_pct"] / 100.0) + (theater_cost * 0.70) + (pool_cost * 0.20), 2)
    mep_cost = round(base_structure_cost * (splits["mep_electrical_plumbing_pct"] / 100.0) + (theater_cost * 0.30) + (pool_cost * 0.15), 2)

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

    target_budget_inr = round(float(target_budget_lakhs) * 100000.0, 2) if target_budget_lakhs is not None else 0.0
    budget_variance_inr = round(total_cost - target_budget_inr, 2) if target_budget_inr > 0 else 0.0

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
        bricks_count=bricks_count,
        swimming_pool_cost_inr=pool_cost,
        home_theater_cost_inr=theater_cost,
        target_budget_inr=target_budget_inr,
        budget_variance_inr=budget_variance_inr
    )


def estimate_interior_cost(built_up_area_sqft: float, style_name: str = "Neo-Vedic Teak & Brass") -> Dict[str, Any]:
    """
    Estimates interior design, modular woodwork, and furnishing cost.
    Rates vary by style:
    - Neo-Vedic Teak & Brass: ~₹1,850/sqft
    - Modern Minimalist: ~₹1,650/sqft
    - Contemporary Indian: ~₹2,100/sqft
    - Warm Japandi: ~₹1,950/sqft
    """
    style_rates = {
        "Neo-Vedic Teak & Brass": 1850.0,
        "Modern Minimalist": 1650.0,
        "Contemporary Indian": 2100.0,
        "Warm Japandi": 1950.0
    }
    rate = style_rates.get(style_name, 1850.0)
    total_cost = round(built_up_area_sqft * rate, 2)
    woodwork_cost = round(total_cost * 0.50, 2)
    false_ceiling_lighting = round(total_cost * 0.22, 2)
    flooring_wall_finishes = round(total_cost * 0.16, 2)
    decor_soft_furnishings = round(total_cost * 0.12, 2)

    if total_cost >= 10000000:
        formatted_total = f"₹ {total_cost / 10000000:.2f} Cr"
    elif total_cost >= 100000:
        formatted_total = f"₹ {total_cost / 100000:.2f} Lakhs"
    else:
        formatted_total = f"₹ {total_cost:,.0f}"

    return {
        "style_name": style_name,
        "rate_per_sqft": rate,
        "built_up_sqft": built_up_area_sqft,
        "total_interior_cost_inr": total_cost,
        "formatted_total": formatted_total,
        "breakdown": {
            "modular_woodwork_inr": woodwork_cost,
            "false_ceiling_lighting_inr": false_ceiling_lighting,
            "flooring_wall_finishes_inr": flooring_wall_finishes,
            "decor_soft_furnishings_inr": decor_soft_furnishings
        }
    }
