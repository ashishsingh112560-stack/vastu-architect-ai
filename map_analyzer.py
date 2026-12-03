"""
map_analyzer.py
Uploaded House-Map Analyser for Vastu Architect AI.

Parses an existing house map (PNG / JPG / PDF) via Gemini Vision
(gemini-2.5-flash) with an automatic PIL/grid-heuristic offline fallback,
then applies a Smart Feasibility Gate that blocks additions which cannot
physically fit without shrinking any bedroom below 9.5 ft.

Public API
----------
    report = analyze_uploaded_house_map(
        uploaded_bytes  : bytes,
        filename        : str,
        plot_width_ft   : float,
        plot_length_ft  : float,
        requested_extras: list[str],   # e.g. ["parking", "pool", "theater"]
    )
    # report is a MapAnalysisReport dataclass

    report.rooms          -> list[dict]   detected room dicts with name/area/width
    report.entrance_dir   -> str          e.g. "North", "East"
    report.setbacks       -> dict         {"front": ft, "rear": ft, "left": ft, "right": ft}
    report.feasibility    -> dict[str, FeasibilityDecision]
    report.summary_text   -> str          human-readable summary
"""

from __future__ import annotations

import os
import io
import re
import json
import base64
import textwrap
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class FeasibilityDecision:
    item: str
    allowed: bool
    reason: str


@dataclass
class MapAnalysisReport:
    rooms: List[Dict[str, Any]] = field(default_factory=list)
    entrance_dir: str = "Unknown"
    detected_width_ft: float = 0.0
    detected_length_ft: float = 0.0
    detected_facing: str = "North"
    detected_rooms: List[Dict[str, Any]] = field(default_factory=list)
    setbacks: Dict[str, float] = field(default_factory=lambda: {
        "front": 0.0, "rear": 0.0, "left": 0.0, "right": 0.0
    })
    feasibility: Dict[str, FeasibilityDecision] = field(default_factory=dict)
    blocked_amenities: List[str] = field(default_factory=list)
    feasible_upgrades: List[str] = field(default_factory=list)
    summary_text: str = ""
    analysis_method: str = "unknown"   # "gemini" | "heuristic"


def _infer_dims_and_facing_from_filename(
    filename: str,
    fallback_w: float,
    fallback_l: float,
) -> Tuple[float, float, str]:
    """Extract plot dimensions (e.g. '20x30') and facing from filename when available."""
    fname = (filename or "").lower()
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:ft|')?\s*[x×_]\s*(\d+(?:\.\d+)?)", fname)
    det_w, det_l = float(fallback_w), float(fallback_l)
    if m:
        w_val, l_val = float(m.group(1)), float(m.group(2))
        if 10.0 <= w_val <= 200.0 and 10.0 <= l_val <= 200.0:
            det_w, det_l = w_val, l_val

    det_facing = "North"
    for key, label in [
        ("north-east", "North-East"), ("northeast", "North-East"),
        ("north-west", "North-West"), ("northwest", "North-West"),
        ("south-east", "South-East"), ("southeast", "South-East"),
        ("south-west", "South-West"), ("southwest", "South-West"),
        ("north", "North"), ("south", "South"), ("east", "East"), ("west", "West"),
    ]:
        if key in fname:
            det_facing = label
            break

    return det_w, det_l, det_facing


def _normalize_facing(val: Optional[str], fallback: str = "North") -> str:
    if not val:
        return fallback
    v = val.strip().lower()
    mapping = {
        "north": "North", "n": "North",
        "south": "South", "s": "South",
        "east": "East", "e": "East",
        "west": "West", "w": "West",
        "north-east": "North-East", "northeast": "North-East", "ne": "North-East",
        "north-west": "North-West", "northwest": "North-West", "nw": "North-West",
        "south-east": "South-East", "southeast": "South-East", "se": "South-East",
        "south-west": "South-West", "southwest": "South-West", "sw": "South-West",
    }
    return mapping.get(v, fallback)


# ---------------------------------------------------------------------------
# Gemini Vision analysis
# ---------------------------------------------------------------------------

def _build_prompt(plot_w: float, plot_l: float, extras: List[str]) -> str:
    extras_str = ", ".join(extras) if extras else "none"
    return textwrap.dedent(f"""
        You are an expert Indian residential architect reviewing an uploaded house floor-plan image.
        Plot size: {plot_w:.1f} ft wide × {plot_l:.1f} ft deep.
        The user has requested these optional additions: {extras_str}.

        Analyse the floor-plan image carefully — read any plot dimensions (such as 20×30, 30×50) and compass/entrance direction shown on the drawing — and return ONLY a valid JSON object (no markdown, no preamble)
        with exactly these keys:

        {{
          "detected_width_ft": 20.0,
          "detected_length_ft": 30.0,
          "detected_facing": "North",
          "rooms": [
            {{"name": "Living Room", "width_ft": 14.5, "depth_ft": 18.0, "area_sqft": 261.0}},
            ...
          ],
          "entrance_direction": "North",
          "setbacks": {{
            "front_ft": 5.0,
            "rear_ft": 3.0,
            "left_ft": 2.5,
            "right_ft": 2.5
          }},
          "has_staircase": false,
          "has_corridor": false,
          "corridor_width_ft": 0.0,
          "notes": "Brief observations about the existing layout."
        }}

        If you cannot determine an exact measurement, make a reasonable estimate based on the plot size.
        Always return the JSON — never refuse.
    """).strip()


def _call_gemini_vision(
    image_bytes: bytes,
    filename: str,
    plot_w: float,
    plot_l: float,
    extras: List[str],
    api_key: str,
    primary_model: str = "gemini-4-hydrogen",
    fallback_model: str = "gemini-3.5-flash-lite",
) -> Optional[Dict[str, Any]]:
    """Call Gemini Vision via google-genai SDK and return the parsed JSON dict, or None on failure."""
    try:
        from google import genai
        from google.genai import types

        fname_lower = filename.lower()
        if fname_lower.endswith(".pdf"):
            mime = "application/pdf"
        elif fname_lower.endswith(".png"):
            mime = "image/png"
        else:
            mime = "image/jpeg"

        if mime == "application/pdf":
            try:
                import fitz  # PyMuPDF  # type: ignore
                doc = fitz.open(stream=image_bytes, filetype="pdf")
                page = doc[0]
                pix = page.get_pixmap(dpi=150)
                image_bytes = pix.tobytes("jpeg")
                mime = "image/jpeg"
            except Exception:
                pass

        client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=8000))
        prompt = _build_prompt(plot_w, plot_l, extras)
        contents = [
            types.Part.from_bytes(data=image_bytes, mime_type=mime),
            prompt,
        ]

        for model_name in dict.fromkeys([primary_model, fallback_model]):
            if not model_name:
                continue
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=types.GenerateContentConfig(response_mime_type="application/json"),
                )
                raw = (getattr(response, "text", None) or "").strip()
                if not raw:
                    continue
                if raw.startswith("```"):
                    raw = raw.split("```")[1]
                    if raw.startswith("json"):
                        raw = raw[4:]
                return json.loads(raw)
            except Exception:
                continue
        return None

    except Exception as exc:
        print(f"[map_analyzer] Gemini Vision failed: {exc}")
        return None


# ---------------------------------------------------------------------------
# PIL / grid heuristic fallback
# ---------------------------------------------------------------------------

def _heuristic_analysis(
    image_bytes: bytes,
    plot_w: float,
    plot_l: float,
) -> Dict[str, Any]:
    """
    Very lightweight fallback: partition plot into a simple 2×3 grid of
    estimated rooms when Gemini is unavailable.
    """
    n_bays  = 2
    n_rows  = 3
    bay_w   = (plot_w - 1.0) / n_bays   # subtract corridor
    row_d   = (plot_l - 1.0) / n_rows

    room_names = [
        "Living Room", "Dining Room",
        "Master Bedroom", "Bedroom 2",
        "Kitchen", "Bathroom",
    ]

    rooms = []
    for idx, name in enumerate(room_names):
        col = idx % n_bays
        row = idx // n_bays
        rooms.append({
            "name": name,
            "width_ft": round(bay_w, 1),
            "depth_ft": round(row_d, 1),
            "area_sqft": round(bay_w * row_d, 1),
        })

    return {
        "rooms": rooms,
        "entrance_direction": "North",
        "setbacks": {
            "front_ft": 5.0, "rear_ft": 3.0,
            "left_ft": 2.0, "right_ft": 2.0,
        },
        "has_staircase": False,
        "has_corridor": False,
        "corridor_width_ft": 0.0,
        "notes": "Estimated via grid heuristic (Gemini Vision unavailable).",
    }


# ---------------------------------------------------------------------------
# Smart Feasibility Gate
# ---------------------------------------------------------------------------

_MIN_BEDROOM_WIDTH = 9.5    # ft
_MIN_POOL_AREA     = 1600.0 # sq.ft
_MIN_POOL_SETBACK_W = 10.0  # ft
_MIN_POOL_SETBACK_D = 18.0  # ft
_MIN_THEATER_BUA   = 1800.0 # sq.ft
_MIN_PARKING_WIDTH  = 22.0  # ft
_MIN_PARKING_SW    = 9.0    # ft
_MIN_PARKING_SD    = 15.0   # ft


def _apply_feasibility_gate(
    plot_w: float,
    plot_l: float,
    setbacks: Dict[str, float],
    rooms: List[Dict[str, Any]],
    extras: List[str],
    has_staircase: bool,
    has_corridor: bool,
    corridor_width_ft: float,
) -> Dict[str, FeasibilityDecision]:
    """
    Evaluate each requested extra against hard spatial constraints.
    Also evaluate feasible upgrades (corridor, staircase, balcony).
    """
    plot_area = plot_w * plot_l
    bua = sum(r.get("area_sqft", 0) for r in rooms)
    front_setback = setbacks.get("front_ft", 0.0)
    left_setback  = setbacks.get("left_ft",  0.0)
    right_setback = setbacks.get("right_ft", 0.0)

    from building_rules import evaluate_amenity_eligibility
    base_elig = evaluate_amenity_eligibility(
        plot_width_ft=plot_w,
        plot_length_ft=plot_l,
        floors=2 if has_staircase else 1,
        target_budget_lakhs=95.0,  # map-only gate evaluates land & setbacks; budget checked in studio
    )

    decisions: Dict[str, FeasibilityDecision] = {}

    # --- Car Parking ---
    if "parking" in extras:
        free_front = front_setback
        free_side  = max(left_setback, right_setback)
        fits_front = (plot_w >= _MIN_PARKING_WIDTH) and (free_front >= _MIN_PARKING_SD)
        fits_side  = (free_side >= _MIN_PARKING_SW) and base_elig["parking"]["land_ok"]
        if fits_front or fits_side:
            decisions["parking"] = FeasibilityDecision(
                item="Car Parking",
                allowed=True,
                reason=f"Fits in {'front' if fits_front else 'side'} setback "
                       f"({plot_w:.1f} ft wide plot, {free_front:.1f} ft front clearance)."
            )
        else:
            decisions["parking"] = FeasibilityDecision(
                item="Car Parking",
                allowed=False,
                reason=(
                    f"Car Parking skipped: plot/setback too compact to fit a "
                    f"{_MIN_PARKING_SW:.0f}′×{_MIN_PARKING_SD:.0f}′ bay without compromising "
                    f"livable rooms. Plot width {plot_w:.1f} ft (need ≥{_MIN_PARKING_WIDTH} ft), "
                    f"front setback {front_setback:.1f} ft (need ≥{_MIN_PARKING_SD} ft)."
                )
            )

    # --- Swimming Pool ---
    if "pool" in extras or "swimming_pool" in extras:
        rear_setback = setbacks.get("rear_ft", 0.0)
        north_clear_w = max(left_setback, right_setback)
        north_clear_d = rear_setback
        area_ok  = base_elig["pool"]["land_ok"] and (plot_area >= _MIN_POOL_AREA)
        space_ok = (north_clear_w >= _MIN_POOL_SETBACK_W) and (north_clear_d >= _MIN_POOL_SETBACK_D)
        if area_ok and space_ok:
            decisions["pool"] = FeasibilityDecision(
                item="Swimming Pool",
                allowed=True,
                reason=f"Plot area {plot_area:.0f} sq.ft ≥ 1,600 and North/NE clearance sufficient."
            )
        else:
            reasons = []
            if not area_ok:
                reasons.append(f"plot area {plot_area:.0f} sq.ft < 1,600 sq.ft minimum")
            if not space_ok:
                reasons.append(
                    f"North/NE setback {north_clear_w:.1f}′×{north_clear_d:.1f}′ "
                    f"< {_MIN_POOL_SETBACK_W:.0f}′×{_MIN_POOL_SETBACK_D:.0f}′ required"
                )
            decisions["pool"] = FeasibilityDecision(
                item="Swimming Pool",
                allowed=False,
                reason="Swimming Pool blocked: " + "; ".join(reasons) + "."
            )

    # --- Home Theater ---
    if "theater" in extras or "home_theater" in extras:
        if bua >= _MIN_THEATER_BUA:
            decisions["theater"] = FeasibilityDecision(
                item="Home Theater",
                allowed=True,
                reason=f"Built-up area {bua:.0f} sq.ft ≥ 1,800 sq.ft. Theater feasible."
            )
        else:
            decisions["theater"] = FeasibilityDecision(
                item="Home Theater",
                allowed=False,
                reason=(
                    f"Home Theater blocked: total built-up area {bua:.0f} sq.ft < 1,800 sq.ft minimum. "
                    f"Need at least {_MIN_THEATER_BUA - bua:.0f} more sq.ft of built-up space."
                )
            )

    # --- Always-evaluate feasible upgrades ---

    # Walking corridor
    if has_corridor and corridor_width_ft >= 3.5:
        decisions["corridor"] = FeasibilityDecision(
            item="Walking Corridor",
            allowed=True,
            reason=f"Existing corridor {corridor_width_ft:.1f} ft wide ≥ 3.5 ft. No change needed."
        )
    else:
        corridor_space = plot_w - 2 * 0.75 - 11.0  # rough check after outer walls + staircase
        if corridor_space >= 3.5:
            decisions["corridor"] = FeasibilityDecision(
                item="Walking Corridor",
                allowed=True,
                reason=f"Space available ({corridor_space:.1f} ft clear) to carve a 3.5–4.5 ft walking corridor."
            )
        else:
            decisions["corridor"] = FeasibilityDecision(
                item="Walking Corridor",
                allowed=False,
                reason=f"Insufficient width ({plot_w:.1f} ft) to add a 3.5 ft corridor without shrinking bedrooms below 9.5 ft."
            )

    # Staircase / 2nd floor
    stair_area = 7.5 * 11.0   # 82.5 sq.ft
    if has_staircase:
        decisions["staircase"] = FeasibilityDecision(
            item="Staircase + 2nd Floor",
            allowed=True,
            reason="Existing staircase detected. Structural extension to 2nd floor is feasible."
        )
    elif bua >= stair_area * 2:
        decisions["staircase"] = FeasibilityDecision(
            item="Staircase + 2nd Floor",
            allowed=True,
            reason=f"Plot has sufficient area ({bua:.0f} sq.ft) to dedicate a 7.5′×11′ staircase core."
        )
    else:
        decisions["staircase"] = FeasibilityDecision(
            item="Staircase + 2nd Floor",
            allowed=False,
            reason=f"Plot area ({plot_area:.0f} sq.ft) too compact to fit a 7.5′×11′ staircase core without shrinking rooms."
        )

    # Balcony (always feasible if width > 10 ft)
    if plot_w >= 10.0:
        decisions["balcony"] = FeasibilityDecision(
            item="Balcony",
            allowed=True,
            reason=f"Plot width {plot_w:.1f} ft allows a cantilevered or slab balcony on any bedroom or living room."
        )
    else:
        decisions["balcony"] = FeasibilityDecision(
            item="Balcony",
            allowed=False,
            reason=f"Plot too narrow ({plot_w:.1f} ft) for a usable balcony."
        )

    return decisions


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def analyze_uploaded_house_map(
    uploaded_bytes: bytes,
    filename: str,
    plot_width_ft: float,
    plot_length_ft: float,
    requested_extras: Optional[List[str]] = None,
) -> MapAnalysisReport:
    """
    Analyse an uploaded house map and return a MapAnalysisReport with
    detected rooms, setbacks, entrance direction, and feasibility decisions.

    Parameters
    ----------
    uploaded_bytes    : Raw bytes of the uploaded PNG / JPG / PDF file.
    filename          : Original filename (used to determine MIME type).
    plot_width_ft     : User-specified plot width in feet.
    plot_length_ft    : User-specified plot depth/length in feet.
    requested_extras  : List of extra features the user wants to add,
                        e.g. ["parking", "pool", "theater"].

    Returns
    -------
    MapAnalysisReport
    """
    if requested_extras is None:
        requested_extras = []

    extras = [e.lower().strip() for e in requested_extras]

    # --- Attempt Gemini Vision ---
    api_key: Optional[str] = None
    primary_model = os.getenv("GEMINI_MODEL", "gemini-4-hydrogen")
    fallback_model = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3.5-flash-lite")
    try:
        import streamlit as st  # type: ignore
        api_key = st.secrets.get("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY")
        primary_model = st.secrets.get("GEMINI_MODEL") or primary_model
        fallback_model = st.secrets.get("GEMINI_FALLBACK_MODEL") or fallback_model
    except Exception:
        api_key = os.getenv("GEMINI_API_KEY")

    parsed: Optional[Dict[str, Any]] = None
    method = "heuristic"

    if api_key:
        parsed = _call_gemini_vision(
            uploaded_bytes, filename,
            plot_width_ft, plot_length_ft,
            extras, api_key,
            primary_model=primary_model,
            fallback_model=fallback_model,
        )
        if parsed:
            method = "gemini"

    fname_w, fname_l, fname_facing = _infer_dims_and_facing_from_filename(
        filename, plot_width_ft, plot_length_ft
    )

    if parsed is None:
        parsed = _heuristic_analysis(uploaded_bytes, fname_w, fname_l)
        if not parsed.get("entrance_direction") or parsed.get("entrance_direction") == "Unknown":
            parsed["entrance_direction"] = fname_facing

    # --- Extract fields ---
    rooms: List[Dict[str, Any]] = parsed.get("rooms", [])
    raw_det_w = parsed.get("detected_width_ft")
    raw_det_l = parsed.get("detected_length_ft")
    detected_width_ft = float(raw_det_w) if raw_det_w and float(raw_det_w) >= 10.0 else fname_w
    detected_length_ft = float(raw_det_l) if raw_det_l and float(raw_det_l) >= 10.0 else fname_l

    entrance_dir: str = parsed.get("entrance_direction", fname_facing)
    detected_facing: str = _normalize_facing(
        parsed.get("detected_facing") or entrance_dir,
        fallback=fname_facing,
    )
    if entrance_dir == "Unknown":
        entrance_dir = detected_facing

    raw_setbacks = parsed.get("setbacks", {})
    setbacks = {
        "front": float(raw_setbacks.get("front_ft", 5.0)),
        "rear":  float(raw_setbacks.get("rear_ft",  3.0)),
        "left":  float(raw_setbacks.get("left_ft",  2.0)),
        "right": float(raw_setbacks.get("right_ft", 2.0)),
    }
    has_staircase   = bool(parsed.get("has_staircase", False))
    has_corridor    = bool(parsed.get("has_corridor", False))
    corridor_width  = float(parsed.get("corridor_width_ft", 0.0))
    notes: str      = parsed.get("notes", "")

    # --- Feasibility Gate ---
    feasibility = _apply_feasibility_gate(
        plot_w=detected_width_ft,
        plot_l=detected_length_ft,
        setbacks={
            "front_ft": setbacks["front"],
            "rear_ft":  setbacks["rear"],
            "left_ft":  setbacks["left"],
            "right_ft": setbacks["right"],
        },
        rooms=rooms,
        extras=extras,
        has_staircase=has_staircase,
        has_corridor=has_corridor,
        corridor_width_ft=corridor_width,
    )

    # --- Build summary text ---
    lines = [
        f"**Uploaded Map Analysis** ({method.upper()})",
        f"Plot: {detected_width_ft:.1f} ft × {detected_length_ft:.1f} ft  |  Entrance: {detected_facing}",
        f"Setbacks — Front: {setbacks['front']:.1f} ft, Rear: {setbacks['rear']:.1f} ft, "
        f"Left: {setbacks['left']:.1f} ft, Right: {setbacks['right']:.1f} ft",
        "",
        f"**Detected rooms ({len(rooms)}):**",
    ]
    for r in rooms:
        lines.append(
            f"  • {r.get('name','Room')}: {r.get('width_ft',0):.1f}′ × {r.get('depth_ft',0):.1f}′ "
            f"= {r.get('area_sqft',0):.0f} sq.ft"
        )
    if notes:
        lines += ["", f"*Notes:* {notes}"]

    lines += ["", "**Feasibility Decisions:**"]
    for key, dec in feasibility.items():
        icon = "✅" if dec.allowed else "🚫"
        lines.append(f"  {icon} **{dec.item}:** {dec.reason}")

    summary = "\n".join(lines)

    blocked_amenities = [dec.item for dec in feasibility.values() if not dec.allowed]
    feasible_upgrades = [dec.item for dec in feasibility.values() if dec.allowed]

    return MapAnalysisReport(
        rooms=rooms,
        entrance_dir=detected_facing,
        detected_width_ft=detected_width_ft,
        detected_length_ft=detected_length_ft,
        detected_facing=detected_facing,
        detected_rooms=rooms,
        setbacks=setbacks,
        feasibility=feasibility,
        blocked_amenities=blocked_amenities,
        feasible_upgrades=feasible_upgrades,
        summary_text=summary,
        analysis_method=method,
    )


def build_floorplan_from_map_report(
    map_report: MapAnalysisReport,
    base_params: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Execute the full uploaded-map build flow:
    1. Sync detected plot dimensions & facing from map_report.
    2. Enforce feasibility gate (disable blocked parking/pool/theater; enable feasible upgrades).
    3. Generate FloorPlan via generate_vastu_layout and audit via run_specialist_team_audit.
    Returns dict with keys: plot_params, plot_input, floorplan, audit_report, built_items, skipped_items, notice.
    """
    from models.house_schema import CompassDirection, PlotInput, UnitType
    from floorplan_engine import generate_vastu_layout
    from architectural_team import run_specialist_team_audit

    params = dict(base_params or {})
    det_w = float(map_report.detected_width_ft or params.get("width", 30.0))
    det_l = float(map_report.detected_length_ft or params.get("length", 50.0))
    det_facing_str = _normalize_facing(
        map_report.detected_facing or map_report.entrance_dir or params.get("facing", "North")
    )
    try:
        facing_enum = CompassDirection(det_facing_str)
    except Exception:
        facing_enum = CompassDirection.NORTH

    feas = map_report.feasibility or {}
    park_dec = feas.get("parking")
    pool_dec = feas.get("pool")
    theater_dec = feas.get("theater")
    stair_dec = feas.get("staircase")
    corr_dec = feas.get("corridor")
    balc_dec = feas.get("balcony")

    eff_parking = False if (park_dec is not None and not park_dec.allowed) else bool(params.get("parking", True))
    eff_pool = False if (pool_dec is not None and not pool_dec.allowed) else bool(params.get("swimming_pool", False))
    eff_theater = False if (theater_dec is not None and not theater_dec.allowed) else bool(params.get("home_theater", False))
    eff_floors = max(2, int(params.get("floors", 2))) if (stair_dec and stair_dec.allowed) else int(params.get("floors", 1))

    built_items: List[str] = []
    skipped_items: List[str] = []

    if corr_dec and corr_dec.allowed:
        built_items.append("Walking Corridor (3.5–4.5 ft)")
    if stair_dec and stair_dec.allowed:
        built_items.append("Staircase + 2nd Floor")
    if balc_dec and balc_dec.allowed:
        built_items.append("Balcony")
    if eff_parking:
        built_items.append("Car Parking")
    elif park_dec is not None and not park_dec.allowed:
        skipped_items.append("Car Parking")
    if eff_pool:
        built_items.append("Swimming Pool")
    elif pool_dec is not None and not pool_dec.allowed:
        skipped_items.append("Swimming Pool")
    if eff_theater:
        built_items.append("Home Theater")
    elif theater_dec is not None and not theater_dec.allowed:
        skipped_items.append("Home Theater")

    updated_params = {
        **params,
        "width": det_w,
        "length": det_l,
        "unit": "Feet",
        "facing": facing_enum.value,
        "floors": eff_floors,
        "parking": eff_parking,
        "swimming_pool": eff_pool,
        "home_theater": eff_theater,
    }

    plot_input = PlotInput(
        plot_width=det_w,
        plot_length=det_l,
        unit=UnitType.FEET,
        facing=facing_enum,
        target_bhk=int(updated_params.get("bhk", 3)),
        target_bathrooms=int(updated_params.get("bathrooms", 3)),
        target_budget_lakhs=float(updated_params.get("budget_lakhs", 65.0)),
        include_parking=eff_parking,
        include_swimming_pool=eff_pool,
        include_home_theater=eff_theater,
        include_pooja_room=bool(updated_params.get("pooja_room", True)),
        floors=eff_floors,
        budget_tier=str(updated_params.get("tier", "Standard")),
        interior_style=str(updated_params.get("style", "Neo-Vedic Teak & Brass")),
    )

    floorplan = generate_vastu_layout(plot_input)
    audit_report = run_specialist_team_audit(
        floorplan,
        budget_lakhs=float(updated_params.get("budget_lakhs", 65.0)),
        map_report=map_report,
    )

    built_str = ", ".join(built_items) if built_items else "Core Rooms"
    skipped_str = ", ".join(skipped_items) if skipped_items else "None"
    notice = (
        f"Built from uploaded map ({det_w:.0f}' × {det_l:.0f}', {facing_enum.value} facing) — "
        f"Built: {built_str} | Skipped (Feasibility Gate): {skipped_str}."
    )

    return {
        "plot_params": updated_params,
        "plot_input": plot_input,
        "floorplan": floorplan,
        "audit_report": audit_report,
        "built_items": built_items,
        "skipped_items": skipped_items,
        "notice": notice,
    }
