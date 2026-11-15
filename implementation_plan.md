# Implementation Plan: Vastu Architect AI

A modular, production-ready Python platform that generates building layouts adhering to **Vastu Shastra** principles, **Indian National Building Code (NBC 2016)** bylaws, deterministic **Shapely** 2D computational geometry, material cost estimation, CAD/PDF exports, headless Blender 3D extrusion, and an interactive **Streamlit** interface.

---

## Architecture & Directory Layout

```
vastu_house_ai/
│
├── venv/                             # Python 3.11+ Virtual Environment
├── requirements.txt                  # Pinned dependencies
├── app.py                            # Streamlit interactive application UI
├── ai_assistant.py                   # Gemini LLM & fallback NLP requirement parser
├── floorplan_engine.py               # Shapely geometric layout & packing validator
├── vastu_engine.py                   # 8/16-zone directional mapper & compliance scoring
├── building_rules.py                 # Indian NBC 2016 setbacks, FSI/FAR & room sizes
├── drawing_exporter.py               # PNG visualizer, DXF CAD exporter, PDF report generator
├── cost_estimator.py                 # Indian construction material BOQ & ₹ cost calculator
├── blender_generator.py              # Headless Blender 3D script for mesh wall/door extrusion
│
├── models/
│   ├── __init__.py
│   └── house_schema.py               # Pydantic v2 core data models (Single source of truth)
│
├── data/
│   ├── vastu_rules.json              # 8-direction zone suitability, penalties, and remedies
│   └── room_standards.json           # NBC minimum dimensions, light/vent & cost rates in INR
│
└── tests/
    ├── __init__.py
    └── test_floorplan.py             # Pytest suite for geometry, Vastu, NBC, and exports
```

---

## Proposed Changes & Module Specifications

### Phase 1: Environment Setup & Dependencies
- Create virtual environment `venv` using `python -m venv venv`.
- Create `requirements.txt`:
  - `streamlit` (UI framework)
  - `shapely` (Planar geometry, spatial containment, non-overlap checks)
  - `pydantic` (Data schema validation)
  - `matplotlib` (2D floor plan rendering)
  - `reportlab` (Architectural PDF report generation)
  - `ezdxf` (AutoCAD DXF generation)
  - `google-genai` (Gemini API for architectural assistant)
  - `requests` (HTTP client)
  - `python-dotenv` (Environment variable loader)
  - `pytest` (Test runner)
- Install all dependencies in the virtual environment.

### Phase 2: Core Data Contracts (`models/house_schema.py`)
- Define rigorous Pydantic v2 schemas:
  - `CompassDirection` (Enum: `NORTH`, `NORTH_EAST`, `EAST`, `SOUTH_EAST`, `SOUTH`, `SOUTH_WEST`, `WEST`, `NORTH_WEST`, `CENTER_BRAHMASTHAN`)
  - `RoomType` (Enum: `LIVING_ROOM`, `MASTER_BEDROOM`, `BEDROOM`, `KITCHEN`, `PUJA_ROOM`, `DINING_ROOM`, `BATHROOM_WC`, `STAIRCASE`, `BALCONY`, `STORE_ROOM`, `PARKING`, `UTILITY`)
  - `PlotInput` (Dimensions in meters/feet, road facing direction, road width, setback overrides, budget tier, floors)
  - `Wall`, `Door`, `Window` (Coordinates, dimensions, opening swings, structural types)
  - `Room` (Id, name, room type, x, y, width, length, floor, zone, doors, windows, vastu score, vastu remarks)
  - `FloorPlan` (Plot, rooms, walls, doors, windows, total built-up area, carpet area, ground coverage, FAR/FSI, Vastu compliance score 0-100, cost estimate in INR)

### Phase 3: Rule Databases (`data/`)
- `data/vastu_rules.json`: Complete mapping of rooms to Ishanya (NE), Agni (SE), Nairutya (SW), Vayavya (NW), North, East, South, West, and Brahmasthan with ideal, neutral, and prohibited zones, plus practical corrective remedies.
- `data/room_standards.json`: Indian National Building Code (NBC 2016) dimensional standards (minimum carpet areas, widths, ceiling heights, ventilation ratios) and standard Indian unit construction rates (Economy, Standard, Premium in INR/sq.ft).

### Phase 4: Core Engineering Modules
- `building_rules.py`:
  - NBC 2016 front/rear/side setback calculator by plot depth & width.
  - Permissible Ground Coverage & FSI / FAR calculations.
  - Clearance and minimum room size checks.
- `vastu_engine.py`:
  - Geometric zone mapper from plot center to 8 compass quadrants.
  - Quantitative scoring engine (weighted room scores normalized to 100).
  - Remedial recommendation generator.
- `floorplan_engine.py`:
  - Deterministic space allocation within building envelope.
  - Non-overlapping layout packing with Shapely polygon containment.
  - Perimeter & interior wall extraction with door/window placements.
- `cost_estimator.py`:
  - Civil structure + architectural finishing cost calculator.
  - Material BOQ estimator (Cement bags, TMT steel, River/M-sand, Bricks, Labor, Electrical/Plumbing).
- `drawing_exporter.py`:
  - `matplotlib` 2D colored floor plan exporter with dimension lines, room labels, door arcs, and compass rose.
  - `ezdxf` DXF CAD exporter with layered geometry (`WALLS`, `ROOMS`, `DOORS`, `WINDOWS`, `DIMENSIONS`).
  - `reportlab` multi-page PDF architectural summary report.
- `blender_generator.py`:
  - Headless script reading generated `FloorPlan` JSON and constructing 3D walls, slabs, and openings using Blender's `bpy` / `bmesh`.
- `ai_assistant.py`:
  - Natural language parser (extracting BHK count, plot dimensions, facing direction from free text).
  - Gemini prompt pipeline + offline heuristic fallback parser.

### Phase 5: Streamlit Web UI (`app.py`)
- Clean, multi-tab layout:
  - **Sidebar**: Plot dimension inputs, orientation compass picker, BHK requirements, budget tier, setbacks.
  - **Tab 1: 2D Floor Plan**: Interactive Matplotlib visualization with room dimensions, zone colors, download PNG/DXF/PDF buttons.
  - **Tab 2: Vastu Audit**: Zone-by-zone audit table, radial compass diagram, score breakdown, remedies.
  - **Tab 3: NBC Building Bylaws**: Setback verification, FAR/FSI utilization, room clearance checks.
  - **Tab 4: Cost & Material BOQ**: Itemized construction budget in ₹ Lakhs / Crores, material quantities.
  - **Tab 5: 3D Visualization**: Blender script trigger & 3D instructions.
  - **Tab 6: AI Architectural Consultant**: Natural language prompt-to-layout assistant.

### Phase 6: Test Suite (`tests/test_floorplan.py`)
- Unit tests for:
  - `house_schema.py` serialization and validation.
  - Shapely geometry non-overlap and boundary containment.
  - Vastu scoring accuracy.
  - NBC setback and room size rule compliance.
  - Cost calculation consistency.

---

## Verification Plan

### Automated Tests
- Run `pytest -v tests/test_floorplan.py` within the virtual environment.

### Functional Verification
- Verify sample generation of an East-facing 30x40 ft plot and North-facing 40x60 ft plot.
- Verify DXF generation loads valid CAD entities.
- Verify PDF generation produces clean multi-page reports with embedded graphics.
- Verify Streamlit application launches without import or runtime errors (`streamlit run app.py --server.headless=true`).
