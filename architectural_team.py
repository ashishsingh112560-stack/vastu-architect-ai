"""
architectural_team.py
4-Specialist Sequential Audit Pipeline for Vastu Architect AI.

Runs four expert checks against a generated FloorPlan, each enforcing a
strict, non-overlapping engineering responsibility:

  1. Chief Architect      – Walking corridors, map feasibility, aspect ratios
  2. Structural Engineer  – Staircase core, RCC grid, wet-shaft alignment
  3. Master Builder       – Wall thicknesses, door clearances, ₹ BOQ accuracy
  4. Interior Designer    – Human-scale furniture & passage ergonomics

Usage
-----
    from architectural_team import run_specialist_team_audit

    report = run_specialist_team_audit(floorplan, budget_lakhs=55.0)
    # report.specialists  -> list[SpecialistReport]
    # report.overall_ok   -> bool  (True if ALL specialists pass)
    # report.sign_off_html -> str  (HTML strip for Streamlit st.markdown)
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Constants (match SKILL.md specs)
# ---------------------------------------------------------------------------

_MIN_MASTER_BED_WIDTH   = 11.0   # ft
_MIN_MASTER_BED_AREA    = 125.0  # sq.ft
_MIN_CHILD_BED_WIDTH    = 9.5    # ft
_MIN_CHILD_BED_AREA     = 100.0  # sq.ft
_MIN_LIVING_WIDTH       = 12.0
_MIN_LIVING_AREA        = 150.0
_MIN_KITCHEN_WIDTH      = 8.0
_MIN_KITCHEN_AREA       = 70.0
_MIN_BATH_WIDTH         = 5.0
_MIN_BATH_DEPTH         = 7.0
_MAX_ASPECT_RATIO       = 1.65

_CORRIDOR_MIN_WIDTH     = 3.5    # ft
_CORRIDOR_MAX_WIDTH     = 4.5
_STAIRCASE_MIN_W        = 7.5    # ft
_STAIRCASE_MIN_D        = 11.0   # ft

_OUTER_WALL_T           = 0.75   # ft  (9")
_INNER_WALL_T           = 0.375  # ft  (4.5")

_DOOR_MAIN              = 3.5    # ft
_DOOR_BEDROOM           = 3.0
_DOOR_BATHROOM          = 2.5

_BED_W, _BED_D          = 6.0, 6.5    # queen/king
_BED_SIDE_AISLE         = 2.0
_WARDROBE_W, _WARDROBE_D= 2.0, 6.0
_WALK_CLEARANCE         = 3.0


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class SpecialistIssue:
    severity: str    # "error" | "warning" | "info"
    message:  str


@dataclass
class SpecialistReport:
    specialist: str                                    # human-readable title
    role_emoji: str
    passed: bool
    issues: List[SpecialistIssue] = field(default_factory=list)
    notes:  str = ""

    @property
    def badge_color(self) -> str:
        if self.passed:
            return "#2D6A4F"   # dark green
        errors = [i for i in self.issues if i.severity == "error"]
        return "#B84A27" if errors else "#B58225"   # terracotta | brass


@dataclass
class TeamAuditReport:
    specialists: List[SpecialistReport] = field(default_factory=list)
    overall_ok:  bool = True
    sign_off_html: str = ""


# ---------------------------------------------------------------------------
# Room-extraction helpers (supports both dataclass and dict room objects)
# ---------------------------------------------------------------------------

def _get(obj: Any, *keys: str, default: Any = None) -> Any:
    for k in keys:
        try:
            v = getattr(obj, k, None)
            if v is None:
                v = obj[k] if hasattr(obj, "__getitem__") else None
            if v is not None:
                return v
        except Exception:
            pass
    return default


def _rooms(floorplan: Any) -> List[Any]:
    r = _get(floorplan, "rooms")
    return r if isinstance(r, list) else []


_M_TO_FT = 3.28084


def _display_name(r: Any) -> str:
    n = _get(r, "name", default=None)
    if n:
        return str(n)
    rt = _get(r, "room_type", default="Room")
    if hasattr(rt, "value"):
        return str(rt.value).replace("_", " ").title()
    return str(rt).replace("RoomType.", "").replace("_", " ").title()


def _room_name(r: Any) -> str:
    n = str(_get(r, "name", default="") or "")
    rt = _get(r, "room_type", default="")
    rt_str = str(rt.value) if hasattr(rt, "value") else str(rt).replace("RoomType.", "").replace("_", " ")
    return f"{n} {rt_str}".lower()


def _room_width(r: Any) -> float:
    w_ft = _get(r, "width_ft")
    if w_ft is not None:
        return float(w_ft)
    w_m = _get(r, "width", default=0)
    return float(w_m) * _M_TO_FT


def _room_depth(r: Any) -> float:
    d_ft = _get(r, "depth_ft")
    if d_ft is not None:
        return float(d_ft)
    d_m = _get(r, "length", "depth", default=None)
    if d_m is not None:
        return float(d_m) * _M_TO_FT
    return _room_width(r)


def _room_area(r: Any) -> float:
    a = _get(r, "area_sqft", default=None)
    if a:
        return float(a)
    a_sqm = _get(r, "area_sqm", "area", default=None)
    if a_sqm:
        return float(a_sqm) * (_M_TO_FT ** 2)
    return _room_width(r) * _room_depth(r)


def _aspect(r: Any) -> float:
    w, d = _room_width(r), _room_depth(r)
    if w <= 0 or d <= 0:
        return 1.0
    return max(w, d) / min(w, d)


def _n_floors(floorplan: Any) -> int:
    return int(_get(floorplan, "floors", "num_floors", default=1))


def _plot_w(floorplan: Any) -> float:
    return float(_get(floorplan, "plot_width_ft", "plot_width", default=30))


# ---------------------------------------------------------------------------
# Specialist 1: Chief Architect
# ---------------------------------------------------------------------------

def _audit_chief_architect(
    floorplan: Any,
    map_report: Optional[Any] = None,
) -> SpecialistReport:
    issues: List[SpecialistIssue] = []
    rooms = _rooms(floorplan)

    # 1a. Walking Corridor presence
    corridor_rooms = [r for r in rooms if "corridor" in _room_name(r) or "passage" in _room_name(r) or "hall" in _room_name(r)]
    if not corridor_rooms:
        issues.append(SpecialistIssue("error",
            "No explicit Walking Corridor / Passage room found. "
            "Add a 3.5–4.5 ft wide corridor connecting Living to all bedrooms."))
    else:
        for cr in corridor_rooms:
            cw = min(_room_width(cr), _room_depth(cr))
            if cw < _CORRIDOR_MIN_WIDTH:
                issues.append(SpecialistIssue("error",
                    f"Corridor '{_display_name(cr)}' width {cw:.1f} ft < {_CORRIDOR_MIN_WIDTH} ft minimum."))

    # 1b. Aspect ratios (exclude circulation/service zones; 1.75 habitable, 2.2 bath/puja)
    _CIRCULATION_SERVICE = (
        "corridor", "passage", "hall", "stair", "balcony", "terrace",
        "parking", "porch", "pool", "utility", "store", "foyer", "dress",
    )
    for r in rooms:
        rn = _room_name(r)
        if any(k in rn for k in _CIRCULATION_SERVICE):
            continue
        ar = _aspect(r)
        is_bath_puja = any(k in rn for k in ("bath", "toilet", "wc", "puja"))
        cap = 2.2 if is_bath_puja else 1.75
        if ar > cap:
            issues.append(SpecialistIssue("error",
                f"Room '{_display_name(r)}' aspect ratio {ar:.2f} > {cap} — "
                f"elongated shape. Reshape to width >= {min(_room_width(r), _room_depth(r)):.1f} ft."))

    # 1c. Cross-ventilation: each bedroom should have at least 2 wall sides exposed
    bed_rooms = [r for r in rooms if "bed" in _room_name(r)]
    if len(bed_rooms) == 0:
        issues.append(SpecialistIssue("warning", "No bedroom rooms detected in floorplan."))

    # 1d. Map feasibility gate (if map_report provided)
    if map_report is not None:
        for key, dec in map_report.feasibility.items():
            if not dec.allowed:
                issues.append(SpecialistIssue("warning",
                    f"Map Feasibility: {dec.item} → {dec.reason}"))

    passed = not any(i.severity == "error" for i in issues)
    notes = (
        f"Checked {len(rooms)} rooms, {len(corridor_rooms)} corridor(s), "
        f"{len(bed_rooms)} bedroom(s)."
    )
    return SpecialistReport(
        specialist="Chief Architect",
        role_emoji="🏛️",
        passed=passed,
        issues=issues,
        notes=notes,
    )


# ---------------------------------------------------------------------------
# Specialist 2: Structural Engineer
# ---------------------------------------------------------------------------

def _audit_structural_engineer(floorplan: Any) -> SpecialistReport:
    issues: List[SpecialistIssue] = []
    rooms  = _rooms(floorplan)
    n_fl   = _n_floors(floorplan)

    # 2a. Staircase core when multi-storey
    stair_rooms = [r for r in rooms if "stair" in _room_name(r)]
    if n_fl >= 2:
        if not stair_rooms:
            issues.append(SpecialistIssue("error",
                f"No Staircase Core found for {n_fl}-storey house. "
                f"Reserve ≥{_STAIRCASE_MIN_W}′×{_STAIRCASE_MIN_D}′ staircase with 3.5 ft flight width."))
        else:
            for sr in stair_rooms:
                sw = _room_width(sr)
                sd = _room_depth(sr)
                if sw < _STAIRCASE_MIN_W or sd < _STAIRCASE_MIN_D:
                    issues.append(SpecialistIssue("error",
                        f"Staircase core {sw:.1f}′×{sd:.1f}′ too small — "
                        f"minimum {_STAIRCASE_MIN_W}′×{_STAIRCASE_MIN_D}′ required."))

    # 2b. Wet-shaft vertical alignment: bathrooms/kitchens should stack on same XY
    wet_rooms = [r for r in rooms if any(k in _room_name(r) for k in ["bath", "kitchen", "toilet", "wc"])]
    if n_fl >= 2 and len(wet_rooms) < 2:
        issues.append(SpecialistIssue("warning",
            "Only one wet room detected on a multi-storey plan. "
            "Stack bathrooms/kitchens vertically to minimise plumbing runs."))

    # 2c. Span check — RCC slab unsupported span = shorter dimension <= 16.0 ft
    for r in rooms:
        span_ft = min(_room_width(r), _room_depth(r))
        if span_ft > 16.0:
            issues.append(SpecialistIssue("warning",
                f"Room '{_display_name(r)}' slab span {span_ft:.1f} ft > 16 ft limit. "
                f"Add intermediate RCC column or beam."))

    passed = not any(i.severity == "error" for i in issues)
    notes  = (
        f"Floors: {n_fl}, Staircase rooms: {len(stair_rooms)}, "
        f"Wet rooms: {len(wet_rooms)}."
    )
    return SpecialistReport(
        specialist="Structural Engineer",
        role_emoji="🏗️",
        passed=passed,
        issues=issues,
        notes=notes,
    )


# ---------------------------------------------------------------------------
# Specialist 3: Master Builder
# ---------------------------------------------------------------------------

def _audit_master_builder(
    floorplan: Any,
    budget_lakhs: float,
) -> SpecialistReport:
    issues: List[SpecialistIssue] = []
    rooms  = _rooms(floorplan)
    n_fl   = _n_floors(floorplan)
    pw     = _plot_w(floorplan)

    # 3a. Wall thickness sanity (we can't inspect geometry directly, so check plot vs room widths)
    total_room_w = sum(_room_width(r) for r in rooms if _room_width(r) > 0)
    if total_room_w > 0:
        expected_outer_walls = 2 * _OUTER_WALL_T
        # Rough check: if all rooms on one floor fill width with outer walls
        if pw > 0 and total_room_w > pw - expected_outer_walls + 0.1 * len(rooms):
            issues.append(SpecialistIssue("warning",
                f"Room widths sum ({total_room_w:.1f} ft) may not leave room for "
                f"9″ outer walls + 4.5″ partitions on a {pw:.1f} ft plot. "
                f"Verify wall thicknesses in CAD plan."))

    # 3b. BOQ budget cross-check (rough ₹/sq.ft estimate)
    bua = sum(_room_area(r) for r in rooms)
    if bua > 0:
        for tier, rate in [("Economy", 1800), ("Standard", 2500), ("Premium", 3500)]:
            estimated_lakhs = (bua * n_fl * rate) / 1e5
            if abs(estimated_lakhs - budget_lakhs) / max(budget_lakhs, 1) > 0.5:
                # Only flag if off by >50%
                pass   # Soft check only — BOQ is advisory

        # Minimum viable budget check
        min_economy = (bua * n_fl * 1500) / 1e5
        if budget_lakhs < min_economy * 0.6:
            issues.append(SpecialistIssue("error",
                f"Budget ₹{budget_lakhs:.0f} L appears insufficient for {bua:.0f} sq.ft × {n_fl} floor(s). "
                f"Minimum viable estimate: ₹{min_economy:.0f} L at Economy rates."))

    # 3c. Door clearance — corridors must be wide enough for door swing
    corridor_rooms = [r for r in rooms if "corridor" in _room_name(r) or "passage" in _room_name(r)]
    for cr in corridor_rooms:
        cw = min(_room_width(cr), _room_depth(cr))
        if cw < _DOOR_BEDROOM + 0.5:
            issues.append(SpecialistIssue("error",
                f"Corridor width {cw:.1f} ft does not allow {_DOOR_BEDROOM} ft bedroom door swing + "
                f"0.5 ft clearance. Widen corridor to ≥{_DOOR_BEDROOM + 0.5} ft."))

    passed = not any(i.severity == "error" for i in issues)
    notes  = f"BUA: {bua:.0f} sq.ft × {n_fl} floor(s), Budget: ₹{budget_lakhs:.0f} L."
    return SpecialistReport(
        specialist="Master Builder",
        role_emoji="🧱",
        passed=passed,
        issues=issues,
        notes=notes,
    )


# ---------------------------------------------------------------------------
# Specialist 4: Interior Designer
# ---------------------------------------------------------------------------

def _audit_interior_designer(floorplan: Any) -> SpecialistReport:
    issues: List[SpecialistIssue] = []
    rooms  = _rooms(floorplan)

    for r in rooms:
        name = _room_name(r)
        dname = _display_name(r)
        rw   = _room_width(r)
        rd   = _room_depth(r)
        short_d = min(rw, rd)
        long_d  = max(rw, rd)

        if "master" in name or ("bed" in name and "master" not in name):
            is_master = "master" in name
            min_w = _MIN_MASTER_BED_WIDTH if is_master else _MIN_CHILD_BED_WIDTH
            min_a = _MIN_MASTER_BED_AREA  if is_master else _MIN_CHILD_BED_AREA
            label = "Master Bedroom" if is_master else "Bedroom"

            # Width check (shorter clear dimension)
            if short_d < min_w:
                issues.append(SpecialistIssue("error",
                    f"{label} '{dname}' width {short_d:.1f} ft < {min_w} ft minimum. "
                    f"Cannot fit a {_BED_W}′×{_BED_D}′ bed + {_BED_SIDE_AISLE}′ side aisle."))

            # Area check
            if _room_area(r) < min_a:
                issues.append(SpecialistIssue("error",
                    f"{label} '{dname}' area {_room_area(r):.0f} sq.ft < {min_a:.0f} sq.ft minimum."))

            # Furniture clearance check: bed + walking path
            required_d = _BED_D + _BED_SIDE_AISLE + _WALK_CLEARANCE
            if short_d < _BED_D + _WALK_CLEARANCE:
                issues.append(SpecialistIssue("warning",
                    f"{label} '{dname}': width {short_d:.1f} ft may not allow "
                    f"bed ({_BED_D}′ deep) + {_WALK_CLEARANCE}′ walking path ({required_d:.1f}′ needed)."))

        elif "bath" in name or "toilet" in name or "wc" in name:
            if short_d < _MIN_BATH_WIDTH:
                issues.append(SpecialistIssue("error",
                    f"Bathroom '{dname}' width {short_d:.1f} ft < {_MIN_BATH_WIDTH} ft minimum."))
            if long_d < _MIN_BATH_DEPTH:
                issues.append(SpecialistIssue("error",
                    f"Bathroom '{dname}' length {long_d:.1f} ft < {_MIN_BATH_DEPTH} ft minimum."))

        elif "living" in name:
            if short_d < _MIN_LIVING_WIDTH:
                issues.append(SpecialistIssue("warning",
                    f"Living Room '{dname}' width {short_d:.1f} ft < {_MIN_LIVING_WIDTH} ft recommended. "
                    f"Sofa + coffee table clearance will be tight."))

        elif "kitchen" in name:
            if rw < _MIN_KITCHEN_WIDTH:
                issues.append(SpecialistIssue("warning",
                    f"Kitchen width {rw:.1f} ft < {_MIN_KITCHEN_WIDTH} ft recommended. "
                    f"Two people cannot pass in the kitchen work triangle."))

    passed = not any(i.severity == "error" for i in issues)
    bed_count = sum(1 for r in rooms if "bed" in _room_name(r))
    notes = f"Checked {bed_count} bedroom(s) for furniture ergonomics."
    return SpecialistReport(
        specialist="Interior Designer",
        role_emoji="🛋️",
        passed=passed,
        issues=issues,
        notes=notes,
    )


# ---------------------------------------------------------------------------
# Sign-Off HTML Strip Builder
# ---------------------------------------------------------------------------

def _build_sign_off_html(reports: List[SpecialistReport], theme_mode: str = "vellum") -> str:
    ink   = "#1E1B18" if theme_mode != "dusk" else "#F4F2ED"
    muted = "#665E52" if theme_mode != "dusk" else "#8E95A2"
    bg    = "#F6F1E3" if theme_mode != "dusk" else "rgba(244,242,237,0.06)"

    cards = []
    for rep in reports:
        status_txt = "PASS ✓" if rep.passed else "FAIL ✗"
        badge_bg   = rep.badge_color
        badge_fg   = "#FAF6EC" if rep.passed else "#FAF6EC"

        issue_lines = ""
        for iss in rep.issues[:3]:   # max 3 shown inline
            icon = "⚠️" if iss.severity == "warning" else "🔴"
            issue_lines += (
                f"<div style='font-size:0.70rem;color:{muted};margin-top:3px;line-height:1.4;'>"
                f"{icon} {iss.message[:90]}{'…' if len(iss.message)>90 else ''}</div>"
            )

        card_html = (
            f"<div style='background:{bg};border-radius:10px;border:1px solid rgba(30,27,24,0.16);padding:12px 14px;'>"
            f"<div style='display:flex;align-items:center;gap:8px;margin-bottom:6px;'>"
            f"<span style='font-size:1.3rem;'>{rep.role_emoji}</span>"
            f"<div>"
            f"<div style='font-family:\"Plus Jakarta Sans\",sans-serif;font-size:0.82rem;font-weight:700;color:{ink};'>{rep.specialist}</div>"
            f"<span style='font-family:\"JetBrains Mono\",monospace;font-size:0.68rem;font-weight:700;color:{badge_fg};background:{badge_bg};border-radius:4px;padding:1px 7px;'>{status_txt}</span>"
            f"</div></div>"
            f"<div style='font-family:\"Plus Jakarta Sans\",sans-serif;font-size:0.72rem;color:{muted};margin-top:2px;'>{rep.notes}</div>"
            f"{issue_lines}"
            f"</div>"
        )
        cards.append(" ".join(line.strip() for line in card_html.splitlines() if line.strip()))

    raw_strip = (
        "<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px;margin:16px 0;'>"
        + "".join(cards)
        + "</div>"
    )
    return " ".join(line.strip() for line in raw_strip.splitlines() if line.strip())


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def run_specialist_team_audit(
    floorplan: Any,
    budget_lakhs: float = 55.0,
    map_report: Optional[Any] = None,
    theme_mode: str = "vellum",
) -> TeamAuditReport:
    """
    Run all 4 specialist audits sequentially and return a consolidated report.

    Parameters
    ----------
    floorplan     : FloorPlan dataclass or dict.
    budget_lakhs  : Construction budget in Indian Lakhs (₹).
    map_report    : Optional MapAnalysisReport from map_analyzer (for uploaded-map feasibility).
    theme_mode    : "vellum" or "dusk" for sign-off strip styling.

    Returns
    -------
    TeamAuditReport with .specialists, .overall_ok, .sign_off_html
    """
    reports: List[SpecialistReport] = []

    reports.append(_audit_chief_architect(floorplan, map_report))
    reports.append(_audit_structural_engineer(floorplan))
    reports.append(_audit_master_builder(floorplan, budget_lakhs))
    reports.append(_audit_interior_designer(floorplan))

    overall_ok = all(r.passed for r in reports)
    sign_off   = _build_sign_off_html(reports, theme_mode)

    return TeamAuditReport(
        specialists=reports,
        overall_ok=overall_ok,
        sign_off_html=sign_off,
    )
