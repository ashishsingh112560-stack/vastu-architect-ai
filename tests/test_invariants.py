"""
tests/test_invariants.py
Permanent Architectural, 3D, UI, and Anti-Regression Invariant Gate.
Enforces .agent/rules/vastu-invariants.md and AGENTS.md.
"""

from __future__ import annotations

import pathlib
import re
import subprocess
import time
from collections import deque
from typing import Dict, List, Set

import pytest

from ai_assistant import parse_custom_requirements_with_eligibility
from architectural_team import run_specialist_team_audit
from floorplan_engine import generate_vastu_layout
from models.house_schema import CompassDirection, PlotInput, RoomType, UnitType

_FT = 0.3048
_M2_TO_SQFT = 10.7639104
_PRIVATE_TYPES = {
    RoomType.BEDROOM,
    RoomType.MASTER_BEDROOM,
    RoomType.BATHROOM_WC,
    RoomType.KITCHEN,
    RoomType.PUJA_ROOM,
    RoomType.HOME_THEATER,
    RoomType.SWIMMING_POOL,
}


def _bfs_reachable(rooms, doors, floor: int) -> Set[str]:
    floor_rooms = {r.id: r for r in rooms if r.floor == floor}
    adj: Dict[str, List[str]] = {rid: [] for rid in floor_rooms}
    adj["EXTERIOR"] = []

    for d in doors:
        if d.floor != floor or len(d.connects) < 2:
            continue
        u, v = d.connects[0], d.connects[1]
        if u in adj and v in adj:
            adj[u].append(v)
            adj[v].append(u)

    if floor == 1:
        starts = ["EXTERIOR"]
    else:
        starts = [rid for rid, r in floor_rooms.items() if r.room_type == RoomType.STAIRCASE]

    visited: Set[str] = set(starts)
    q = deque(starts)
    while q:
        cur = q.popleft()
        # Private rooms are leaf nodes: never transit through a bedroom/bath/kitchen/puja
        if cur != "EXTERIOR" and cur in floor_rooms and floor_rooms[cur].room_type in _PRIVATE_TYPES:
            continue
        for nxt in adj.get(cur, []):
            if nxt not in visited:
                visited.add(nxt)
                q.append(nxt)
    return visited


@pytest.mark.parametrize(
    "w_ft,l_ft,floors,budget_lakhs,expect_audit_pass",
    [
        (20.0, 30.0, 1, 45.0, False),
        (20.0, 30.0, 2, 45.0, False),
        (25.0, 45.0, 2, 55.0, False),
        (30.0, 50.0, 2, 65.0, True),
        (35.0, 55.0, 2, 140.0, True),
        (40.0, 60.0, 2, 160.0, True),
        (40.0, 60.0, 3, 210.0, True),
    ],
)
def test_architectural_and_walkability_invariants(
    w_ft: float, l_ft: float, floors: int, budget_lakhs: float, expect_audit_pass: bool
):
    plot = PlotInput(
        plot_width=w_ft,
        plot_length=l_ft,
        unit=UnitType.FEET,
        facing=CompassDirection.NORTH,
        target_bhk=3 if w_ft >= 25 else 2,
        target_bathrooms=3,
        target_budget_lakhs=budget_lakhs,
        floors=floors,
        include_parking=True,
        include_pooja_room=True,
        include_swimming_pool=w_ft >= 35,
        include_home_theater=w_ft >= 35,
    )
    fp = generate_vastu_layout(plot)

    # 1. 100% BFS Walkability on every floor without private-room pass-through
    for f in range(1, fp.num_floors + 1):
        f_rooms = [r for r in fp.rooms if r.floor == f]
        assert f_rooms, f"Floor {f} has no rooms"
        visited = _bfs_reachable(fp.rooms, fp.doors, f)
        missing = [r.name for r in f_rooms if r.id not in visited]
        assert not missing, f"{w_ft}x{l_ft} F{f} unreachable rooms via BFS: {missing}"

    # 2. Floor 1 Main Exterior Entrance Door >= 3.5 ft (1.07 m)
    ext_doors = [d for d in fp.doors if d.floor == 1 and "EXTERIOR" in d.connects]
    assert ext_doors, "Missing 1F Main Exterior Entrance Door"
    assert max(d.width for d in ext_doors) >= 1.07, "1F Main Exterior Door < 3.5 ft"

    # 3. Staircase Core 75-115 sq.ft on standard multi-floor plots (25x45+) & aligned (x, y)
    if floors >= 2:
        stairs = [r for r in fp.rooms if r.room_type == RoomType.STAIRCASE]
        assert len(stairs) == floors
        xs = {round(s.x, 2) for s in stairs}
        ys = {round(s.y, 2) for s in stairs}
        assert len(xs) == 1 and len(ys) == 1, f"Staircase misaligned across floors: x={xs}, y={ys}"
        if w_ft >= 25.0:
            for s in stairs:
                area_sqft = s.width * s.length * _M2_TO_SQFT
                assert 75.0 <= area_sqft <= 115.0, f"{w_ft}x{l_ft} Staircase {area_sqft:.1f} sq.ft outside 75-115"

    # 4. Master Suite >= 140 sq.ft and strictly the largest bedroom on 30x50+
    if floors >= 2 and w_ft >= 30.0:
        masters = [r for r in fp.rooms if r.room_type == RoomType.MASTER_BEDROOM]
        beds = [r for r in fp.rooms if r.room_type == RoomType.BEDROOM]
        assert masters, "Missing Master Suite"
        m_area = masters[0].width * masters[0].length * _M2_TO_SQFT
        assert m_area >= 140.0, f"{w_ft}x{l_ft} Master Suite {m_area:.1f} sq.ft < 140"
        assert masters[0].width / _FT >= 11.0, f"Master Suite width {masters[0].width/_FT:.2f} ft < 11.0 ft"
        for b in beds:
            b_area = b.width * b.length * _M2_TO_SQFT
            assert m_area >= b_area, f"Master {m_area:.1f} < {b.name} {b_area:.1f}"

    # 5. Car Parking >= 135 sq.ft or relabeled Entry Verandah / Bike Porch
    for r in fp.rooms:
        if r.room_type == RoomType.PARKING:
            area_sqft = r.width * r.length * _M2_TO_SQFT
            if area_sqft < 135.0 or (r.width / _FT) < 9.0 or (r.length / _FT) < 15.0:
                assert "Verandah" in r.name or "Bike" in r.name, f"Compact parking {area_sqft:.1f} sq.ft not relabeled: {r.name}"

    # 6. 4-Specialist Team Audit PASS (on standard 30x50+ plots)
    audit = run_specialist_team_audit(fp, budget_lakhs=plot.target_budget_lakhs)
    if expect_audit_pass:
        assert audit.overall_ok, f"Specialist audit failed on {w_ft}x{l_ft} ({floors}F): {[sp.issues for sp in audit.specialists if not sp.passed]}"


def test_custom_requirements_parsing_and_eligibility():
    # Compact low-budget plot: pool & theater must be blocked, pooja allowed
    compact_plot = PlotInput(
        plot_width=20.0,
        plot_length=30.0,
        unit=UnitType.FEET,
        facing=CompassDirection.NORTH,
        target_bhk=2,
        target_bathrooms=2,
        target_budget_lakhs=22.0,
        floors=2,
        include_parking=False,
        include_swimming_pool=False,
        include_home_theater=False,
        include_pooja_room=False,
    )
    res = parse_custom_requirements_with_eligibility(
        "Need a pooja room in North-East, swimming pool, and home theater",
        compact_plot,
    )
    assert res["plot_input"].include_pooja_room is True
    assert res["plot_input"].include_swimming_pool is False
    assert res["plot_input"].include_home_theater is False
    assert any("Pooja" in a for a in res["applied"])
    assert any("Swimming Pool" in b for b in res["blocked"])
    assert any("Home Theater" in b for b in res["blocked"])

    # Large high-budget plot: pool & theater must be applied
    luxury_plot = PlotInput(
        plot_width=40.0,
        plot_length=60.0,
        unit=UnitType.FEET,
        facing=CompassDirection.EAST,
        target_bhk=3,
        target_bathrooms=3,
        target_budget_lakhs=150.0,
        floors=2,
        include_parking=False,
        include_swimming_pool=False,
        include_home_theater=False,
        include_pooja_room=True,
    )
    res2 = parse_custom_requirements_with_eligibility(
        "Add swimming pool, acoustic home theater, and car parking",
        luxury_plot,
    )
    assert res2["plot_input"].include_swimming_pool is True
    assert res2["plot_input"].include_home_theater is True
    assert res2["plot_input"].include_parking is True


def test_static_hygiene_and_security():
    root = pathlib.Path(__file__).resolve().parent.parent

    # 1. No .env or secrets.toml tracked in git
    out = subprocess.check_output(
        ["git", "ls-files", ".env", ".streamlit/secrets.toml"],
        cwd=str(root),
        text=True,
    ).strip()
    assert out == "", f"Secret files tracked in git: {out}"

    # 2. landing_showcase.py must not use window.top.location or window.frameElement in JS code
    landing_src = (root / "landing_showcase.py").read_text(encoding="utf-8")
    assert "window.top.location =" not in landing_src
    assert "window.top.location=" not in landing_src
    assert "window.frameElement." not in landing_src

    # 3. app.py & ui_theme.py must not pass 4-space indented HTML directly to st.markdown
    for fname in ("app.py", "ui_theme.py"):
        txt = (root / fname).read_text(encoding="utf-8")
        for m in re.finditer(r'st\.markdown\(\s*(?:f?"""|f?\'\'\')([\s\S]*?)(?:"""|\'\'\')', txt):
            arg = m.group(1)
            if "unsafe_allow_html" not in txt[m.end() : m.end() + 40]:
                continue
            assert "\n    <" not in arg, f"4-space indented HTML in {fname} around offset {m.start()}"


@pytest.mark.playwright
def test_playwright_studio_custom_wishes_and_layout():
    playwright = pytest.importorskip("playwright.sync_api")
    root = pathlib.Path(__file__).resolve().parent.parent
    proc = subprocess.Popen(
        [
            str(root / "venv" / "Scripts" / "python.exe"),
            "-m",
            "streamlit",
            "run",
            "app.py",
            "--server.port=8519",
            "--server.headless=true",
        ],
        cwd=str(root),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        time.sleep(6)
        with playwright.sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.goto("http://localhost:8519/?view=studio", wait_until="networkidle", timeout=45000)
            page.wait_for_selector("textarea", timeout=20000)

            # Verify custom requirements textarea exists above Generate My House
            txt_areas = page.locator("textarea")
            assert txt_areas.count() >= 1
            txt_areas.first.fill("Need a pooja room and car parking")
            page.get_by_role("button", name="🚀 Generate My House").first.click()
            page.wait_for_timeout(4000)

            # Verify zero <pre>/<code> inside specialist sign-off strip
            pre_count = page.locator("pre, code").count()
            # Ensure no specialist card rendered as <pre><code>
            bad_pre = page.evaluate(
                """() => Array.from(document.querySelectorAll('pre, code')).filter(
                    el => /Chief Architect|Structural Engineer|Master Builder|Interior Designer/i.test(el.innerText)
                ).length"""
            )
            assert bad_pre == 0, f"Found {bad_pre} specialist cards rendered as <pre>/<code> (pre_count={pre_count})"

            # Verify iframe Room Inspector card has no horizontal overflow
            for frame in page.frames:
                card = frame.locator("#inspector-card")
                if card.count() > 0:
                    overflow = frame.evaluate(
                        """() => {
                            const el = document.getElementById('inspector-card');
                            return el ? (el.scrollWidth - el.clientWidth) : 0;
                        }"""
                    )
                    assert overflow <= 2, f"Room Inspector card horizontal overflow: {overflow}px"
            browser.close()
    finally:
        proc.terminate()
        proc.wait(timeout=10)
