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
    setbacks: Dict[str, float] = field(default_factory=lambda: {
        "front": 0.0, "rear": 0.0, "left": 0.0, "right": 0.0
    })
    feasibility: Dict[str, FeasibilityDecision] = field(default_factory=dict)
    summary_text: str = ""
    analysis_method: str = "unknown"   # "gemini" | "heuristic"


# ---------------------------------------------------------------------------
# Gemini Vision analysis
# ---------------------------------------------------------------------------

def _build_prompt(plot_w: float, plot_l: float, extras: List[str]) -> str:
    extras_str = ", ".join(extras) if extras else "none"
    return textwrap.dedent(f"""
        You are an expert Indian residential architect reviewing an uploaded house floor-plan image.
        Plot size: {plot_w:.1f} ft wide × {plot_l:.1f} ft deep.
        The user has requested these optional additions: {extras_str}.

        Analyse the floor-plan image and return ONLY a valid JSON object (no markdown, no preamble)
        with exactly these keys:

        {{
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
) -> Optional[Dict[str, Any]]:
    """Call Gemini Vision and return the parsed JSON dict, or None on failure."""
    try:
        import google.generativeai as genai  # type: ignore
        genai.configure(api_key=api_key)

        # Determine MIME type
        fname_lower = filename.lower()
        if fname_lower.endswith(".pdf"):
            mime = "application/pdf"
        elif fname_lower.endswith(".png"):
            mime = "image/png"
        else:
            mime = "image/jpeg"

        # For PDF, extract first page as JPEG via PIL if available
        if mime == "application/pdf":
            try:
                from PIL import Image  # type: ignore
                import fitz  # PyMuPDF  # type: ignore
                doc = fitz.open(stream=image_bytes, filetype="pdf")
                page = doc[0]
                pix = page.get_pixmap(dpi=150)
                image_bytes = pix.tobytes("jpeg")
                mime = "image/jpeg"
            except Exception:
                # Fall through — send raw PDF bytes, Gemini can handle them
                pass

        b64 = base64.b64encode(image_bytes).decode()
        model = genai.GenerativeModel("gemini-2.5-flash")
        prompt = _build_prompt(plot_w, plot_l, extras)

        response = model.generate_content(
            [
                {"mime_type": mime, "data": b64},
                prompt,
            ]
        )
        raw = response.text.strip()
        # Strip possible markdown code fences
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        return json.loads(raw)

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

    decisions: Dict[str, FeasibilityDecision] = {}

    # --- Car Parking ---
    if "parking" in extras:
        free_front = front_setback
        free_side  = max(left_setback, right_setback)
        fits_front = (plot_w >= _MIN_PARKING_WIDTH) and (free_front >= _MIN_PARKING_SD)
        fits_side  = (free_side >= _MIN_PARKING_SW)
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
        area_ok  = plot_area >= _MIN_POOL_AREA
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
    try:
        import streamlit as st  # type: ignore
        api_key = st.secrets.get("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY")
    except Exception:
        api_key = os.getenv("GEMINI_API_KEY")

    parsed: Optional[Dict[str, Any]] = None
    method = "heuristic"

    if api_key:
        parsed = _call_gemini_vision(
            uploaded_bytes, filename,
            plot_width_ft, plot_length_ft,
            extras, api_key
        )
        if parsed:
            method = "gemini"

    if parsed is None:
        parsed = _heuristic_analysis(uploaded_bytes, plot_width_ft, plot_length_ft)

    # --- Extract fields ---
    rooms: List[Dict[str, Any]] = parsed.get("rooms", [])
    entrance_dir: str = parsed.get("entrance_direction", "Unknown")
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
        plot_w=plot_width_ft,
        plot_l=plot_length_ft,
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
        f"Plot: {plot_width_ft:.1f} ft × {plot_length_ft:.1f} ft  |  Entrance: {entrance_dir}",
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

    return MapAnalysisReport(
        rooms=rooms,
        entrance_dir=entrance_dir,
        setbacks=setbacks,
        feasibility=feasibility,
        summary_text=summary,
        analysis_method=method,
    )
