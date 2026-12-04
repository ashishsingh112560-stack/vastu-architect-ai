"""
api/server.py
FastAPI Engineering Engine API for Vastu Architect AI.
Exposes deterministic floorplan generation, Vastu auditing & optimization,
NBC 2016 compliance, amenity eligibility, Gemini 4 Hydrogen prompt/map analysis,
4-specialist team audit, and binary CAD/PDF/GLB exports.
"""

from __future__ import annotations

import dataclasses
import os
import tempfile
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from ai_assistant import (
    GEMINI_MODEL,
    explain_and_optimize_vastu,
    parse_custom_requirements_with_eligibility,
    parse_natural_language_requirements,
)
from architectural_team import run_specialist_team_audit
from blender_generator import (
    find_blender_binary,
    generate_python_glb_and_dual_views,
)
from building_rules import evaluate_amenity_eligibility
from drawing_exporter import (
    export_architectural_pdf,
    export_floorplan_dxf,
    render_floorplan_2d,
)
from floorplan_engine import generate_vastu_layout
from interior_designer import generate_interior_plan
from map_analyzer import analyze_uploaded_house_map
from models.house_schema import CompassDirection, FloorPlan, PlotInput, UnitType


app = FastAPI(
    title="Vastu Architect AI Engineering API",
    version="2.5.0",
    description="Deterministic Vastu & NBC 2016 residential floorplan, 3D GLB, and CAD export API.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_origin_regex=r"https://.*\.(vercel\.app|pages\.dev)$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class EligibilityRequest(BaseModel):
    plot_width_ft: float = 30.0
    plot_length_ft: float = 50.0
    floors: int = 2
    target_budget_lakhs: float = 55.0
    map_report: Optional[Dict[str, Any]] = None


class GenerateRequest(BaseModel):
    plot_width: float = 30.0
    plot_length: float = 50.0
    unit: UnitType = UnitType.FEET
    facing: CompassDirection = CompassDirection.NORTH
    target_bhk: int = Field(default=3, ge=1, le=6)
    target_bathrooms: int = Field(default=3, ge=1, le=6)
    target_budget_lakhs: float = Field(default=55.0, ge=15.0, le=500.0)
    floors: int = Field(default=2, ge=1, le=3)
    include_parking: bool = True
    include_swimming_pool: bool = False
    include_home_theater: bool = False
    include_pooja_room: bool = True
    budget_tier: str = "Standard"
    interior_style: str = "Neo-Vedic Teak & Brass"
    custom_requirements: str = ""


class PromptRequest(BaseModel):
    prompt: str


def _to_feet(val: float, unit: UnitType) -> float:
    return val * 3.28084 if unit == UnitType.METERS else val


def _build_plot_input(req: GenerateRequest) -> tuple[PlotInput, Dict[str, Dict[str, Any]], str]:
    pw_ft = _to_feet(req.plot_width, req.unit)
    pl_ft = _to_feet(req.plot_length, req.unit)
    elig = evaluate_amenity_eligibility(
        plot_width_ft=pw_ft,
        plot_length_ft=pl_ft,
        floors=req.floors,
        target_budget_lakhs=req.target_budget_lakhs,
    )
    plot_in = PlotInput(
        plot_width=req.plot_width,
        plot_length=req.plot_length,
        unit=req.unit,
        facing=req.facing,
        target_bhk=req.target_bhk,
        target_bathrooms=req.target_bathrooms,
        target_budget_lakhs=req.target_budget_lakhs,
        floors=req.floors,
        include_parking=req.include_parking and elig["parking"]["eligible"],
        include_swimming_pool=req.include_swimming_pool and elig["pool"]["eligible"],
        include_home_theater=req.include_home_theater and elig["theater"]["eligible"],
        include_pooja_room=req.include_pooja_room and elig["pooja"]["eligible"],
        budget_tier=req.budget_tier,
        interior_style=req.interior_style,
        custom_requirements=req.custom_requirements.strip(),
    )
    custom_summary = ""
    if req.custom_requirements.strip():
        custom_res = parse_custom_requirements_with_eligibility(req.custom_requirements.strip(), plot_in)
        plot_in = custom_res["plot_input"]
        custom_summary = custom_res["summary"]
    return plot_in, elig, custom_summary


def _serialize_audit(audit: Any) -> Dict[str, Any]:
    return {
        "overall_ok": audit.overall_ok,
        "sign_off_html": audit.sign_off_html,
        "specialists": [
            {
                "specialist": sp.specialist,
                "role_emoji": sp.role_emoji,
                "passed": sp.passed,
                "badge_color": sp.badge_color,
                "notes": sp.notes,
                "issues": [
                    {"severity": iss.severity, "message": iss.message}
                    for iss in sp.issues
                ],
            }
            for sp in audit.specialists
        ],
    }


@app.get("/api/health")
def health_check() -> Dict[str, Any]:
    return {
        "status": "ok",
        "gemini_model": GEMINI_MODEL,
        "exports": ["png", "dxf", "pdf", "glb"],
        "blender_available": bool(find_blender_binary()),
    }


@app.post("/api/eligibility")
def check_eligibility(req: EligibilityRequest) -> Dict[str, Any]:
    return evaluate_amenity_eligibility(
        plot_width_ft=req.plot_width_ft,
        plot_length_ft=req.plot_length_ft,
        floors=req.floors,
        target_budget_lakhs=req.target_budget_lakhs,
    )


@app.post("/api/generate")
def generate_design(req: GenerateRequest) -> Dict[str, Any]:
    plot_in, elig, custom_summary = _build_plot_input(req)
    plan: FloorPlan = generate_vastu_layout(plot_in)
    interior = generate_interior_plan(plan, req.interior_style)
    audit = run_specialist_team_audit(plan, budget_lakhs=req.target_budget_lakhs)

    interior_data = (
        interior.model_dump(mode="json")
        if hasattr(interior, "model_dump")
        else dataclasses.asdict(interior)
        if dataclasses.is_dataclass(interior)
        else interior
    )

    return {
        "floorplan": plan.model_dump(mode="json"),
        "interior_plan": interior_data,
        "specialist_audit": _serialize_audit(audit),
        "eligibility": elig,
        "custom_req_notice": custom_summary,
    }


@app.post("/api/optimize-vastu")
def optimize_vastu(req: GenerateRequest) -> Dict[str, Any]:
    plot_in, elig, custom_summary = _build_plot_input(req)
    base_plan = generate_vastu_layout(plot_in)
    explanation, opt_plan, report = explain_and_optimize_vastu(base_plan)
    audit = run_specialist_team_audit(opt_plan, budget_lakhs=req.target_budget_lakhs)
    return {
        "before_score": report.get("before_score", base_plan.vastu_compliance_score),
        "after_score": report.get("after_score", opt_plan.vastu_compliance_score),
        "optimizations": report.get("optimizations", []),
        "explanation": explanation,
        "floorplan": opt_plan.model_dump(mode="json"),
        "specialist_audit": _serialize_audit(audit),
        "eligibility": elig,
        "custom_req_notice": custom_summary,
    }


@app.post("/api/parse-prompt")
def parse_prompt(req: PromptRequest) -> Dict[str, Any]:
    parsed = parse_natural_language_requirements(req.prompt)
    return parsed.model_dump(mode="json")


@app.post("/api/analyze-map")
async def analyze_map(
    file: UploadFile = File(...),
    plot_width_ft: float = Form(30.0),
    plot_length_ft: float = Form(50.0),
    requested_extras: str = Form("parking,pool,theater"),
) -> Dict[str, Any]:
    raw_bytes = await file.read()
    extras_list: List[str] = [e.strip() for e in requested_extras.split(",") if e.strip()]
    report = analyze_uploaded_house_map(
        uploaded_bytes=raw_bytes,
        filename=file.filename or "uploaded_map.png",
        plot_width_ft=plot_width_ft,
        plot_length_ft=plot_length_ft,
        requested_extras=extras_list,
    )
    return dataclasses.asdict(report)


@app.post("/api/export/{fmt}")
def export_artifact(fmt: str, req: GenerateRequest):
    fmt_low = fmt.lower().strip()
    if fmt_low not in ("png", "dxf", "pdf", "glb"):
        raise HTTPException(status_code=400, detail=f"Unsupported export format: {fmt}")

    plot_in, _, _ = _build_plot_input(req)
    plan = generate_vastu_layout(plot_in)
    tmp_dir = tempfile.mkdtemp(prefix="vastu_export_")

    if fmt_low == "png":
        out_path = os.path.join(tmp_dir, f"{plan.id}_floor1.png")
        render_floorplan_2d(plan, out_path, floor=1)
        return FileResponse(out_path, media_type="image/png", filename=f"{plan.id}_floor1.png")

    if fmt_low == "dxf":
        out_path = os.path.join(tmp_dir, f"{plan.id}.dxf")
        export_floorplan_dxf(plan, out_path)
        return FileResponse(out_path, media_type="application/dxf", filename=f"{plan.id}.dxf")

    if fmt_low == "pdf":
        out_path = os.path.join(tmp_dir, f"{plan.id}_dossier.pdf")
        export_architectural_pdf(plan, out_path)
        return FileResponse(out_path, media_type="application/pdf", filename=f"{plan.id}_dossier.pdf")

    glb_path, _, _ = generate_python_glb_and_dual_views(plan, output_dir=tmp_dir)
    return FileResponse(glb_path, media_type="model/gltf-binary", filename=f"{plan.id}.glb")
