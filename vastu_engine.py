"""
vastu_engine.py
Vastu Shastra 8-Zone & Brahmasthan Compass Mapper and Compliance Evaluator.
Evaluates room placements, calculates weighted compliance scores, and suggests corrective remedies.
"""

from __future__ import annotations
import json
import os
import math
from typing import Dict, Any, List, Tuple
from models.house_schema import CompassDirection, RoomType, Room, VastuAuditItem, PlotInput


def _load_vastu_rules() -> Dict[str, Any]:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(base_dir, "data", "vastu_rules.json")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


VASTU_DATA = _load_vastu_rules()


def get_compass_zone(x: float, y: float, plot_width: float, plot_length: float, facing: CompassDirection = CompassDirection.NORTH) -> CompassDirection:
    """
    Determines the 8-directional compass zone or Brahmasthan for a point (x, y)
    relative to the plot dimensions.
    Assumes standard North-Up coordinate reference by default, with central 1/9th zone as Brahmasthan.
    """
    # 3x3 Grid partition thresholds
    x_tier = 0 if x < plot_width / 3.0 else (1 if x < 2.0 * plot_width / 3.0 else 2)
    y_tier = 0 if y < plot_length / 3.0 else (1 if y < 2.0 * plot_length / 3.0 else 2)

    # Standard Cartesian (X: 0=West, 1=Center, 2=East; Y: 0=South, 1=Center, 2=North)
    grid_map = {
        (0, 2): CompassDirection.NORTH_WEST,
        (1, 2): CompassDirection.NORTH,
        (2, 2): CompassDirection.NORTH_EAST,
        (0, 1): CompassDirection.WEST,
        (1, 1): CompassDirection.CENTER_BRAHMASTHAN,
        (2, 1): CompassDirection.EAST,
        (0, 0): CompassDirection.SOUTH_WEST,
        (1, 0): CompassDirection.SOUTH,
        (2, 0): CompassDirection.SOUTH_EAST,
    }

    return grid_map.get((x_tier, y_tier), CompassDirection.NORTH)


def evaluate_room_vastu(room_type: RoomType, assigned_zone: CompassDirection) -> Tuple[float, str, str]:
    """
    Evaluates an individual room against Vastu rules.
    Returns (score 0-100, status ['Optimal', 'Acceptable', 'Conflict'], remedy_text).
    """
    rules = VASTU_DATA.get("room_rules", {}).get(room_type.value, {})
    if not rules:
        return (85.0, "Acceptable", "Standard placement conforms to general architectural norms.")

    zone_val = assigned_zone.value
    zone_scores = rules.get("zone_scores", {})
    remedies = rules.get("remedies", {})
    ideal = [CompassDirection(z) for z in rules.get("ideal_zones", [])]
    acceptable = [CompassDirection(z) for z in rules.get("acceptable_zones", [])]
    prohibited = [CompassDirection(z) for z in rules.get("prohibited_zones", [])]

    # Explicit zone score if provided
    if zone_val in zone_scores:
        score = float(zone_scores[zone_val])
        if score >= 90:
            status = "Optimal"
            rem = f"Highly auspicious. Aligned with {zone_val} ruling planetary energies."
        elif score >= 50:
            status = "Acceptable"
            rem = remedies.get(zone_val, f"Acceptable secondary placement in {zone_val}. Maintain proper ventilation.")
        else:
            status = "Conflict"
            rem = remedies.get(zone_val, f"Vastu Conflict detected in {zone_val}. Immediate remedial neutralization advised.")
        return (score, status, rem)

    if assigned_zone in ideal:
        return (100.0, "Optimal", f"Highly auspicious. Aligned with {zone_val} ruling planetary energies.")
    elif assigned_zone in acceptable:
        rem = remedies.get(zone_val, "Acceptable secondary placement. Keep well ventilated and uncluttered.")
        return (75.0, "Acceptable", rem)
    elif assigned_zone in prohibited:
        rem = remedies.get(zone_val, f"Vastu Conflict detected in {zone_val}. Correct with Vastu energy harmonizers or color therapy.")
        return (30.0, "Conflict", rem)
    else:
        return (60.0, "Acceptable", "Neutral placement. Maintain balance of natural daylight.")


def audit_floorplan_vastu(rooms: List[Room], plot: PlotInput) -> Tuple[float, List[VastuAuditItem]]:
    """
    Audits all rooms in a floor plan and calculates overall weighted Vastu score (0 to 100).
    """
    audit_items: List[VastuAuditItem] = []
    total_weighted_score = 0.0
    total_weights = 0.0

    rules_db = VASTU_DATA.get("room_rules", {})

    for rm in rooms:
        cx, cy = rm.center
        zone = get_compass_zone(cx, cy, plot.width_m, plot.length_m, plot.facing)
        rm.zone = zone

        score, status, remedy = evaluate_room_vastu(rm.room_type, zone)
        rm.vastu_score = score
        rm.vastu_remarks = remedy

        rule_entry = rules_db.get(rm.room_type.value, {})
        ideal_zones = [CompassDirection(z) for z in rule_entry.get("ideal_zones", [])]
        weight = float(rule_entry.get("weight", 1.0))

        audit_items.append(
            VastuAuditItem(
                room_id=rm.id,
                room_name=rm.name,
                room_type=rm.room_type,
                floor=getattr(rm, "floor", 1),
                assigned_zone=zone,
                preferred_zones=ideal_zones,
                score=score,
                status=status,
                remedy=remedy if status != "Optimal" else None
            )
        )

        total_weighted_score += score * weight
        total_weights += weight

    overall_score = round(total_weighted_score / total_weights, 1) if total_weights > 0 else 85.0
    return (overall_score, audit_items)


def get_zone_summary() -> Dict[str, Any]:
    """Returns static Vastu 8-zone descriptions for UI panels."""
    return VASTU_DATA.get("zones", {})
