"""
tests/test_api.py
FastAPI TestClient verification for api/server.py endpoints.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from api.server import app


client = TestClient(app)


def test_api_health():
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["gemini_model"] == "gemini-4-hydrogen"
    assert set(["png", "dxf", "pdf", "glb"]).issubset(set(data["exports"]))


def test_api_eligibility():
    res = client.post(
        "/api/eligibility",
        json={
            "plot_width_ft": 30.0,
            "plot_length_ft": 50.0,
            "floors": 2,
            "target_budget_lakhs": 55.0,
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["parking"]["eligible"] is True
    assert data["pool"]["eligible"] is False
    assert data["theater"]["eligible"] is False


def test_api_generate_and_4_specialist_pass():
    res = client.post(
        "/api/generate",
        json={
            "plot_width": 30.0,
            "plot_length": 50.0,
            "unit": "feet",
            "facing": "North",
            "target_bhk": 3,
            "target_bathrooms": 3,
            "target_budget_lakhs": 65.0,
            "floors": 2,
            "include_parking": True,
            "include_swimming_pool": True,  # should be blocked by eligibility gate at 30x50
            "include_home_theater": True,   # should be blocked by eligibility gate at 65L
            "include_pooja_room": True,
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert "floorplan" in data
    assert "interior_plan" in data
    assert "specialist_audit" in data
    assert data["eligibility"]["pool"]["eligible"] is False
    specialists = data["specialist_audit"]["specialists"]
    assert len(specialists) == 4
    assert all(sp["passed"] for sp in specialists), f"Audit failed: {specialists}"


def test_api_optimize_vastu():
    res = client.post(
        "/api/optimize-vastu",
        json={
            "plot_width": 30.0,
            "plot_length": 50.0,
            "unit": "feet",
            "facing": "East",
            "target_bhk": 3,
            "floors": 1,
            "target_budget_lakhs": 65.0,
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["after_score"] >= 80.0
    assert len(data["explanation"]) > 0
    assert "floorplan" in data


def test_api_analyze_map():
    tiny_png = bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 100)
    res = client.post(
        "/api/analyze-map",
        files={"file": ("compact_20x30_north.png", tiny_png, "image/png")},
        data={
            "plot_width_ft": "30",
            "plot_length_ft": "50",
            "requested_extras": "parking,pool,theater",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["detected_width_ft"] == 20.0
    assert data["detected_length_ft"] == 30.0
    assert data["detected_facing"] == "North"
    assert data["feasibility"]["parking"]["allowed"] is False
    assert data["feasibility"]["pool"]["allowed"] is False


def test_api_exports_glb_dxf_pdf():
    payload = {
        "plot_width": 30.0,
        "plot_length": 50.0,
        "unit": "feet",
        "facing": "North",
        "target_bhk": 3,
        "floors": 2,
        "target_budget_lakhs": 65.0,
    }
    res_glb = client.post("/api/export/glb", json=payload)
    assert res_glb.status_code == 200
    assert res_glb.content[:4] == b"glTF"

    res_dxf = client.post("/api/export/dxf", json=payload)
    assert res_dxf.status_code == 200
    assert len(res_dxf.content) > 200

    res_pdf = client.post("/api/export/pdf", json=payload)
    assert res_pdf.status_code == 200
    assert res_pdf.content[:4] == b"%PDF"
