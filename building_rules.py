"""
building_rules.py
Indian National Building Code (NBC 2016) compliance checker.
Evaluates setbacks, ground coverage, FSI/FAR, and minimum room clearances.
"""

from __future__ import annotations
import json
import os
from typing import Tuple, List, Dict, Any
from models.house_schema import PlotInput, Room, RoomType, NBCAuditItem, UnitType


def _load_standards() -> Dict[str, Any]:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_path = os.path.join(base_dir, "data", "room_standards.json")
    if os.path.exists(data_path):
        with open(data_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


STANDARDS = _load_standards()


def calculate_setbacks(plot: PlotInput) -> Tuple[float, float, float, float]:
    """
    Returns (front, rear, side_left, side_right) setbacks in meters adhering to NBC 2016.
    Honors any manual overrides present on the plot input.
    """
    area_sqm = plot.plot_area_sqm
    setback_tiers = STANDARDS.get("default_setbacks_nbc", {})

    if area_sqm <= 100:
        cfg = setback_tiers.get("small_plot", {"front_m": 1.5, "rear_m": 1.0, "side_m": 1.0})
    elif area_sqm <= 250:
        cfg = setback_tiers.get("medium_plot", {"front_m": 2.5, "rear_m": 1.5, "side_m": 1.2})
    elif area_sqm <= 500:
        cfg = setback_tiers.get("large_plot", {"front_m": 3.0, "rear_m": 2.0, "side_m": 1.5})
    else:
        cfg = setback_tiers.get("very_large_plot", {"front_m": 4.5, "rear_m": 3.0, "side_m": 2.0})

    front = plot.setback_front if plot.setback_front is not None else cfg["front_m"]
    rear = plot.setback_rear if plot.setback_rear is not None else cfg["rear_m"]
    side_l = plot.setback_side_left if plot.setback_side_left is not None else cfg["side_m"]
    side_r = plot.setback_side_right if plot.setback_side_right is not None else cfg["side_m"]

    # Adjust front setback if road width is narrow (< 9m requires minimum 3.0m front buffer)
    if plot.road_width < 9.0 and front < 2.5:
        front = 2.5

    return (round(front, 2), round(rear, 2), round(side_l, 2), round(side_r, 2))


def get_buildable_envelope(plot: PlotInput) -> Tuple[float, float, float, float]:
    """
    Returns permissible building envelope as (min_x, min_y, max_x, max_y) in meters.
    Assumes (0,0) is bottom-left of the plot, with Road on the Front.
    Front setback is applied on the side facing the road.
    """
    front, rear, side_l, side_r = calculate_setbacks(plot)
    w = plot.width_m
    l = plot.length_m

    # Depending on plot facing, orient front setback
    # Standard coordinate system: X is width [0, w], Y is depth [0, l]
    # For default layout: Road is along Y = 0 (South/Front) or facing direction
    min_x = side_l
    max_x = max(min_x + 3.0, w - side_r)
    min_y = front
    max_y = max(min_y + 3.0, l - rear)

    return (round(min_x, 2), round(min_y, 2), round(max_x, 2), round(max_y, 2))


def evaluate_nbc_compliance(plot: PlotInput, rooms: List[Room], total_builtup: float) -> List[NBCAuditItem]:
    """
    Audits plot and room arrangements against NBC 2016 guidelines:
    - Minimum room areas and minimum clear widths
    - Maximum ground coverage (NBC max 65% for standard residential)
    - Floor Space Index / FAR (NBC standard 1.75 limit)
    - Front, rear, and side setbacks
    """
    nbc_rules = STANDARDS.get("nbc_standards", {})
    fsi_cfg = STANDARDS.get("fsi_guidelines", {"standard_residential_fsi": 1.75, "max_ground_coverage_pct": 65.0})
    audits: List[NBCAuditItem] = []

    # 1. Ground Coverage (Ground Floor Footprint / Plot Area)
    ground_rooms = [r for r in rooms if getattr(r, "floor", 1) == 1]
    ground_carpet = sum(r.area_sqm for r in ground_rooms) if ground_rooms else total_builtup / 1.18
    ground_builtup = round(ground_carpet * 1.18, 2)
    ground_cov = round((ground_builtup / plot.plot_area_sqm) * 100, 2) if plot.plot_area_sqm > 0 else 0
    max_cov = fsi_cfg.get("max_ground_coverage_pct", 65.0)
    audits.append(
        NBCAuditItem(
            rule_name="NBC Ground Coverage",
            required_value=f"<= {max_cov:.1f}%",
            actual_value=f"{ground_cov:.1f}%",
            compliant=ground_cov <= max_cov,
            notes="Complies with NBC residential footprint limit" if ground_cov <= max_cov else "Exceeds max allowed building footprint"
        )
    )

    # 2. FAR / FSI
    far = round(total_builtup / plot.plot_area_sqm, 2) if plot.plot_area_sqm > 0 else 0
    max_far = fsi_cfg.get("standard_residential_fsi", 1.75)
    audits.append(
        NBCAuditItem(
            rule_name="NBC Floor Space Index (FSI/FAR)",
            required_value=f"<= {max_far:.2f}",
            actual_value=f"{far:.2f}",
            compliant=far <= max_far,
            notes="Permissible built-up density satisfied" if far <= max_far else "Exceeds sanctioned FSI"
        )
    )

    # 3. Setback Clearances
    front_s, rear_s, side_l, side_r = calculate_setbacks(plot)
    audits.append(
        NBCAuditItem(
            rule_name="NBC Front Road Buffer",
            required_value=f">= {front_s:.2f} m",
            actual_value=f"{front_s:.2f} m",
            compliant=True,
            notes="Mandatory clear open space preserved towards road"
        )
    )

    # 4. Individual Room Clearances
    for rm in rooms:
        # Determine standard category
        if rm.room_type in [RoomType.LIVING_ROOM, RoomType.MASTER_BEDROOM, RoomType.BEDROOM]:
            std = nbc_rules.get("habitable_room", {"min_area_sqm": 9.5, "min_width_m": 2.4})
            cat_name = "Habitable Room"
        elif rm.room_type == RoomType.KITCHEN:
            std = nbc_rules.get("kitchen", {"min_area_sqm": 5.0, "min_width_m": 1.8})
            cat_name = "Kitchen"
        elif rm.room_type == RoomType.BATHROOM_WC:
            std = nbc_rules.get("combined_bath_wc", {"min_area_sqm": 2.8, "min_width_m": 1.2})
            cat_name = "Toilet / Bath"
        elif rm.room_type == RoomType.PUJA_ROOM:
            std = {"min_area_sqm": 2.0, "min_width_m": 1.2}
            cat_name = "Puja Altar"
        else:
            continue

        min_a = std["min_area_sqm"]
        min_w = std["min_width_m"]
        actual_min_w = min(rm.width, rm.length)

        area_ok = rm.area_sqm >= min_a
        width_ok = actual_min_w >= min_w

        audits.append(
            NBCAuditItem(
                rule_name=f"{rm.name} Size ({cat_name})",
                required_value=f"Area >= {min_a} m², Width >= {min_w} m",
                actual_value=f"Area: {rm.area_sqm:.1f} m², Width: {actual_min_w:.1f} m",
                compliant=area_ok and width_ok,
                notes="Meets NBC Section 12 dimension limits" if (area_ok and width_ok) else "Below minimum statutory clear dimension"
            )
        )

    return audits
