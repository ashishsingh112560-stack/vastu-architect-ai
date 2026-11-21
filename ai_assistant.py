"""
ai_assistant.py
Natural Language Requirement Parser and Vastu Design Explainer.
Multi-Tier LLM Architecture:
  1. Local Ollama (http://localhost:11434/api/chat with models like qwen2.5:7b or llama3.1:8b)
     using structured JSON schema enforcement
  2. Google Gemini API (gemini-2.5-flash via google-genai SDK and GEMINI_API_KEY)
  3. Intelligent Offline Heuristic Regex & Vedic NLP Fallback
"""

from __future__ import annotations
import os
import re
import json
from typing import Dict, Any, Optional, Tuple, Union, List
import requests
from dotenv import load_dotenv

from models.house_schema import PlotInput, CompassDirection, UnitType, FloorPlan

load_dotenv()

# Read LLM Configuration from .env
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama").lower()
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL") or os.getenv("OLLAMA_HOST") or "http://localhost:11434"
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

PREFERRED_OLLAMA_MODELS = [OLLAMA_MODEL, "qwen2.5:7b", "llama3.1:8b", "qwen2.5", "llama3.1", "mistral"]

# Strict JSON Schema for Plot Extraction
PLOT_INPUT_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "plot_width": {"type": "number", "description": "Plot width facing the road"},
        "plot_length": {"type": "number", "description": "Plot length/depth perpendicular to road"},
        "unit": {"type": "string", "enum": ["feet", "meters"]},
        "facing": {
            "type": "string",
            "enum": [
                "North", "East", "South", "West",
                "North-East", "North-West", "South-East", "South-West"
            ]
        },
        "floors": {"type": "integer", "description": "Number of storeys: 1 for single/ground, 2 for duplex, 3 for triplex"},
        "bedrooms": {"type": "integer", "description": "Number of bedrooms / BHK count (1 to 5)"},
        "bathrooms": {"type": "integer", "description": "Number of bathrooms"},
        "parking": {"type": "boolean", "description": "Whether dedicated car parking/porch is needed"},
        "pooja_room": {"type": "boolean", "description": "Whether dedicated pooja room is requested"},
        "budget_tier": {"type": "string", "enum": ["Economy", "Standard", "Premium"]},
        "interior_style": {
            "type": "string",
            "enum": [
                "Neo-Vedic Teak & Brass",
                "Modern Minimalist",
                "Contemporary Indian",
                "Warm Japandi"
            ],
            "description": "Selected interior design style theme"
        }
    },
    "required": [
        "plot_width", "plot_length", "unit", "facing",
        "floors", "bedrooms", "parking", "budget_tier"
    ]
}

SYSTEM_EXTRACTION_PROMPT = (
    "You are an expert Vedic architectural assistant. Extract plot and house parameters from the user's description. "
    "Output strictly conforming to the requested JSON schema. Never include conversational text outside JSON."
)


def _probe_ollama_model() -> Optional[str]:
    """Checks if local Ollama is active and returns an available preferred model."""
    try:
        resp = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=1.0)
        if resp.status_code == 200:
            data = resp.json()
            installed = [m.get("name", "") for m in data.get("models", [])]
            for pref in PREFERRED_OLLAMA_MODELS:
                for inst in installed:
                    if pref in inst:
                        return inst
            if installed:
                return installed[0]
            return OLLAMA_MODEL
    except Exception:
        return None
    return None


def _call_ollama_chat(
    prompt: str,
    system_prompt: str,
    format_schema: Optional[Union[str, Dict[str, Any]]] = None,
    timeout: float = 30.0
) -> Optional[str]:
    """Sends a chat request to local Ollama /api/chat endpoint with optional JSON schema."""
    model = _probe_ollama_model()
    if not model:
        return None
    try:
        payload: Dict[str, Any] = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            "stream": False
        }
        if format_schema:
            payload["format"] = format_schema

        resp = requests.post(f"{OLLAMA_BASE_URL}/api/chat", json=payload, timeout=timeout)
        if resp.status_code == 200:
            return resp.json().get("message", {}).get("content", "").strip()
    except Exception:
        return None
    return None


def _call_gemini(prompt: str, system_prompt: str, json_mode: bool = False) -> Optional[str]:
    """Attempts generation via Google Gemini API (gemini-2.5-flash)."""
    api_key = GEMINI_API_KEY or os.getenv("GEMINI_API_KEY")
    if not api_key or api_key == "your_free_google_ai_studio_key_here":
        return None
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            response_mime_type="application/json" if json_mode else "text/plain"
        )
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=config
        )
        return response.text.strip()
    except Exception:
        return None


def _parse_json_to_plot_input(raw_json: Optional[str]) -> Optional[PlotInput]:
    """Validates raw JSON string and maps it into a typed PlotInput."""
    if not raw_json:
        return None
    try:
        # Strip potential markdown code fences
        cleaned = re.sub(r"^```(?:json)?\s*", "", raw_json.strip())
        cleaned = re.sub(r"\s*```$", "", cleaned)
        d = json.loads(cleaned)

        w = float(d.get("plot_width", 30.0))
        l = float(d.get("plot_length", 50.0))
        u_str = str(d.get("unit", "feet")).lower()
        unit = UnitType.FEET if ("foot" in u_str or "feet" in u_str or "ft" in u_str) else UnitType.METERS

        facing_raw = str(d.get("facing", "East"))
        facing_map = {
            "north": CompassDirection.NORTH,
            "east": CompassDirection.EAST,
            "south": CompassDirection.SOUTH,
            "west": CompassDirection.WEST,
            "north-east": CompassDirection.NORTH_EAST,
            "northeast": CompassDirection.NORTH_EAST,
            "north-west": CompassDirection.NORTH_WEST,
            "northwest": CompassDirection.NORTH_WEST,
            "south-east": CompassDirection.SOUTH_EAST,
            "southeast": CompassDirection.SOUTH_EAST,
            "south-west": CompassDirection.SOUTH_WEST,
            "southwest": CompassDirection.SOUTH_WEST,
        }
        facing = facing_map.get(facing_raw.lower(), CompassDirection.EAST)

        bhk = int(d.get("bedrooms") or d.get("target_bhk") or 2)
        bhk = max(1, min(5, bhk))

        floors = int(d.get("floors", 1))
        floors = max(1, min(3, floors))

        parking = bool(d.get("parking") if "parking" in d else d.get("include_parking", False))
        pool = bool(d.get("include_swimming_pool", False) or d.get("pool", False))
        theater = bool(d.get("include_home_theater", False) or d.get("theater", False))
        puja = bool(d.get("include_pooja_room", True) if "include_pooja_room" in d else d.get("pooja_room", True))
        budget_lakhs = float(d.get("target_budget_lakhs", 65.0))
        baths = int(d.get("bathrooms") or d.get("target_bathrooms") or min(bhk, 4))

        tier_raw = str(d.get("budget_tier", "Standard")).capitalize()
        tier = tier_raw if tier_raw in ["Economy", "Standard", "Premium"] else "Standard"

        # Interior Style resolution
        style_raw = str(d.get("interior_style", "Neo-Vedic Teak & Brass"))
        valid_styles = ["Neo-Vedic Teak & Brass", "Modern Minimalist", "Contemporary Indian", "Warm Japandi"]
        style = style_raw if style_raw in valid_styles else "Neo-Vedic Teak & Brass"

        return PlotInput(
            plot_width=w,
            plot_length=l,
            unit=unit,
            facing=facing,
            target_bhk=bhk,
            target_bathrooms=baths,
            target_budget_lakhs=budget_lakhs,
            floors=floors,
            include_parking=parking,
            include_swimming_pool=pool,
            include_home_theater=theater,
            include_pooja_room=puja,
            budget_tier=tier,
            interior_style=style
        )
    except Exception:
        return None


def _parse_heuristic(prompt: str) -> PlotInput:
    """Offline heuristic regex parser as guaranteed safety fallback."""
    text = prompt.lower()

    # Unit Detection
    unit = UnitType.FEET if ("ft" in text or "feet" in text or "foot" in text) else UnitType.METERS

    # Dimension pattern (e.g., "35x55", "35 x 55", "30 by 50", "40*60")
    dim_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:x|\*|by)\s*(\d+(?:\.\d+)?)", text)
    if dim_match:
        w_val = float(dim_match.group(1))
        l_val = float(dim_match.group(2))
    else:
        w_val = 30.0 if unit == UnitType.FEET else 9.0
        l_val = 50.0 if unit == UnitType.FEET else 15.0

    # Compass Facing Direction
    facing = CompassDirection.EAST
    if "north-east" in text or "northeast" in text or "ishanya" in text:
        facing = CompassDirection.NORTH_EAST
    elif "north-west" in text or "northwest" in text or "vayavya" in text:
        facing = CompassDirection.NORTH_WEST
    elif "south-east" in text or "southeast" in text or "agni" in text:
        facing = CompassDirection.SOUTH_EAST
    elif "south-west" in text or "southwest" in text or "nairutya" in text:
        facing = CompassDirection.SOUTH_WEST
    elif "north" in text:
        facing = CompassDirection.NORTH
    elif "south" in text:
        facing = CompassDirection.SOUTH
    elif "west" in text:
        facing = CompassDirection.WEST
    elif "east" in text:
        facing = CompassDirection.EAST

    # BHK / Bedroom Count
    bhk = 2
    bhk_match = re.search(r"(\d+)\s*(?:bhk|bedroom|bed)", text)
    if bhk_match:
        bhk = max(1, min(5, int(bhk_match.group(1))))

    # Floors / Storeys (Duplex, Triplex, Storeys)
    floors = 1
    if "triplex" in text or "3 storey" in text or "3 floor" in text or "three floor" in text:
        floors = 3
    elif "duplex" in text or "2 storey" in text or "2 floor" in text or "two floor" in text or "double storey" in text:
        floors = 2

    # Parking Detection
    has_parking = "parking" in text or "car" in text or "garage" in text or "porch" in text

    # Smart Amenities: Pool, Theater, Pooja
    has_pool = "pool" in text or "swimming" in text
    has_theater = "theater" in text or "theatre" in text or "cinema" in text or "movie" in text
    has_puja = ("pooja" in text or "puja" in text or "mandir" in text) or not ("no pooja" in text or "without pooja" in text)

    # Budget Extraction
    target_budget = 65.0
    cr_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:cr|crore)", text)
    lakh_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:lakh|lakhs|lac|l\b)", text)
    if cr_match:
        target_budget = float(cr_match.group(1)) * 100.0
    elif lakh_match:
        target_budget = float(lakh_match.group(1))
    elif has_pool or has_theater:
        target_budget = 110.0

    # Auto-enable amenities based on budget thresholds
    if target_budget >= 25.0 and not has_parking:
        has_parking = True
    if target_budget >= 60.0 and "pool" in text:
        has_pool = True
    if target_budget >= 90.0 and ("theater" in text or "theatre" in text or "cinema" in text or "movie" in text):
        has_theater = True

    # Budget Tier
    tier = "Standard"
    if "luxury" in text or "premium" in text or target_budget > 85.0:
        tier = "Premium"
    elif "economy" in text or "budget" in text or "low cost" in text or target_budget < 40.0:
        tier = "Economy"

    # Interior Style Detection
    interior_style = "Neo-Vedic Teak & Brass"
    if "japandi" in text or "wabi" in text or "scandi" in text:
        interior_style = "Warm Japandi"
    elif "minimalist" in text or "minimal" in text or "monolith" in text:
        interior_style = "Modern Minimalist"
    elif "contemporary" in text or "jaali" in text:
        interior_style = "Contemporary Indian"
    elif "teak" in text or "brass" in text or "vedic" in text or "neo-vedic" in text:
        interior_style = "Neo-Vedic Teak & Brass"

    return PlotInput(
        plot_width=w_val,
        plot_length=l_val,
        unit=unit,
        facing=facing,
        target_bhk=bhk,
        target_bathrooms=min(bhk, 4),
        target_budget_lakhs=target_budget,
        floors=floors,
        include_parking=has_parking,
        include_swimming_pool=has_pool,
        include_home_theater=has_theater,
        include_pooja_room=has_puja,
        budget_tier=tier,
        interior_style=interior_style
    )


def parse_natural_language_requirements(prompt: str) -> PlotInput:
    """
    Parses unstructured client statements into structured PlotInput.
    Respects LLM_PROVIDER from .env:
      1. When LLM_PROVIDER=ollama: calls local Ollama /api/chat with structured schema
      2. When LLM_PROVIDER=gemini: calls Google Gemini API
      3. Fallback: intelligent offline heuristic regex parser
    """
    if LLM_PROVIDER == "ollama":
        raw_ollama = _call_ollama_chat(
            prompt=prompt,
            system_prompt=SYSTEM_EXTRACTION_PROMPT,
            format_schema=PLOT_INPUT_SCHEMA,
            timeout=25.0
        )
        parsed = _parse_json_to_plot_input(raw_ollama)
        if parsed:
            return parsed

        # Alternate: Gemini
        raw_gemini = _call_gemini(prompt, SYSTEM_EXTRACTION_PROMPT, json_mode=True)
        parsed_gem = _parse_json_to_plot_input(raw_gemini)
        if parsed_gem:
            return parsed_gem

    elif LLM_PROVIDER == "gemini":
        raw_gemini = _call_gemini(prompt, SYSTEM_EXTRACTION_PROMPT, json_mode=True)
        parsed_gem = _parse_json_to_plot_input(raw_gemini)
        if parsed_gem:
            return parsed_gem

        # Alternate: Ollama
        raw_ollama = _call_ollama_chat(
            prompt=prompt,
            system_prompt=SYSTEM_EXTRACTION_PROMPT,
            format_schema=PLOT_INPUT_SCHEMA,
            timeout=25.0
        )
        parsed = _parse_json_to_plot_input(raw_ollama)
        if parsed:
            return parsed

    # Safety Fallback
    return _parse_heuristic(prompt)


def explain_design_choices(floorplan: FloorPlan) -> str:
    """
    Generates architectural and Vastu justification for the client.
    Tries Ollama -> Gemini -> Offline synthesis.
    """
    sys_prompt = (
        "You are an Indian Master Architect & Vastu Shastra Consultant. Write a concise, professional "
        "3-point architectural rationale explaining solar alignment, ventilation, and elemental Vastu zones."
    )
    user_prompt = (
        f"Plot: {floorplan.plot.plot_width}x{floorplan.plot.plot_length} {floorplan.plot.unit.value}, Facing: {floorplan.plot.facing.value}\n"
        f"Floors: {floorplan.num_floors}, BHK: {floorplan.plot.target_bhk}, Built-up: {floorplan.total_builtup_area} sqm\n"
        f"Vastu Score: {floorplan.vastu_compliance_score}/100\n"
        f"Rooms: {', '.join([f'{r.name} ({r.zone.value}, Level {r.floor})' for r in floorplan.rooms])}"
    )

    if LLM_PROVIDER == "ollama":
        res = _call_ollama_chat(user_prompt, sys_prompt, timeout=20.0)
        if res:
            return res
    elif LLM_PROVIDER == "gemini":
        res = _call_gemini(user_prompt, sys_prompt)
        if res:
            return res

    # High-Quality Offline Synthesis
    p = floorplan.plot
    f_desc = (
        f"{floorplan.num_floors}-Storey Duplex"
        if floorplan.num_floors == 2
        else (f"{floorplan.num_floors}-Storey Triplex" if floorplan.num_floors == 3 else "Single-Storey")
    )

    return (
        f"### Architectural Rationale & Vastu Balance ({f_desc})\n\n"
        f"This **{p.target_bhk} BHK design** on a **{p.plot_width:.1f} × {p.plot_length:.1f} {p.unit.value} ({p.facing.value}-facing)** plot "
        f"achieves an outstanding **{floorplan.vastu_compliance_score:.1f}/100 Vastu Harmony Score** while adhering to **Indian NBC 2016 bylaws**.\n\n"
        f"1. **Elemental Equilibrium**: The Master Bedroom is anchored in the **South-West (Nairutya)** quadrant, providing grounded stability and leadership energy. "
        f"The Kitchen is strategically positioned in the **South-East (Agni)** sector, channeling sunrise solar energy to boost household vitality.\n"
        f"2. **Cosmic Flow & Daylighting**: The Puja sanctum and living areas capture morning prana through the **North-East (Ishanya)** and **East** portals, "
        f"maximizing natural daylighting and spiritual harmony.\n"
        f"3. **Vertical Core & Structural Alignment**: In multi-storey configurations, load-bearing partition walls and the central staircase core align vertically "
        f"between Ground and Upper floors, maintaining structural rigidity and clean MEP plumbing lines in the **North-West (Vayavya)** sector."
    )


def explain_and_optimize_vastu(
    floor_plan: FloorPlan,
    vastu_report: Optional[Dict[str, Any]] = None
) -> Tuple[str, FloorPlan, Dict[str, Any]]:
    """
    Computes an optimized room assignment if any Vastu conflicts exist,
    and generates a clear homeowner explanation with before-and-after score comparison.
    """
    from floorplan_engine import optimize_floorplan_vastu

    opt_plan, report = optimize_floorplan_vastu(floor_plan)
    before_score = report.get("before_score", floor_plan.vastu_compliance_score)
    after_score = report.get("after_score", opt_plan.vastu_compliance_score)
    delta = report.get("delta", round(after_score - before_score, 1))
    optimizations = report.get("optimizations", [])

    system_prompt = (
        "You are an Indian Master Architect & Vastu Shastra Consultant. Write a concise, reassuring explanation "
        "for the homeowner detailing how spatial reorganization resolved Vastu conflicts and elevated their home's energy harmony."
    )
    user_prompt = (
        f"Initial Vastu Score: {before_score:.1f}/100 -> Optimized Score: {after_score:.1f}/100 (+{delta:.1f} pts).\n"
        f"Floor Plan: {floor_plan.plot.target_bhk} BHK, {floor_plan.num_floors} floor(s), Facing {floor_plan.plot.facing.value}.\n"
        f"Key Optimizations Performed:\n- " + "\n- ".join(optimizations)
    )

    llm_explanation = None
    if LLM_PROVIDER == "ollama":
        llm_explanation = _call_ollama_chat(user_prompt, system_prompt, timeout=20.0)
    elif LLM_PROVIDER == "gemini":
        llm_explanation = _call_gemini(user_prompt, system_prompt)

    if not llm_explanation:
        opt_bullets = "\n".join([f"- {opt}" for opt in optimizations])
        llm_explanation = (
            f"### 🌿 Vastu Harmony Optimization Report\n\n"
            f"Through sacred Vedic geometry and directional alignment, your floor plan's **Vastu Harmony Score** "
            f"has been elevated from **{before_score:.1f}/100** to **{after_score:.1f}/100** "
            f"(**+{delta:.1f} points improvement**).\n\n"
            f"#### Key Spatial Realignment:\n"
            f"{opt_bullets}\n\n"
            f"#### Homeowner Architectural Benefits:\n"
            f"1. **Elemental Equilibrium**: Fire (Agni in SE) and Water/Spirit (Ishanya in NE) zones are unblocked, ensuring vitality and abundance.\n"
            f"2. **Stability & Grounding**: The Master Suite in South-West (Nairutya) provides anchoring energy for family prosperity.\n"
            f"3. **Pranic Cleanliness**: Toilets and utility areas are strictly quarantined to the North-West (Vayavya) and West quadrants, preventing cosmic contamination."
        )

    return (llm_explanation, opt_plan, report)
