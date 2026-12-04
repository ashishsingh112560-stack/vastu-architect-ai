"""
viewer_3d.py
Editorial Vellum Technical-Plate 3D & Orthographic Studio for Vastu Architect AI.
Features:
- Warm Architectural Vellum (#EAE0C8) & Evening Dusk (#0E1218) dual-palette support
- Transparent THREE.ShadowMaterial ground plane (PCFSoftShadowMap), compound walls & landscaping
- 3 Core Modes: RENDERED (camera-angle smart auto-cutaway walls), WIREFRAME (charcoal CAD lines), EXPLODED (vertical floor separation + leader callouts)
- Toggleable CSS2DRenderer floating 3D room pill tags
- Right-hand stacked Orthographic Plates: Front Elevation, Side Elevation, and Clickable Top Floor Plan
- Synced Room Interior & Vastu Inspector Card
"""

from __future__ import annotations
import json
import streamlit.components.v1 as components
from typing import Dict, Any, Optional, List

from models.house_schema import FloorPlan
from interior_designer import generate_interior_plan, InteriorPlan, DEFAULT_STYLE
from ui_theme import get_palette


def render_interactive_3d_viewer(
    floor_plan: FloorPlan,
    interior_plan: Optional[InteriorPlan] = None,
    vastu_report: Optional[List[Any]] = None,
    glb_path: Optional[str] = None,
    tokens: Optional[Dict[str, Any]] = None,
    height: int = 720,
    theme_mode: str = "vellum"
):
    """Renders the Editorial Vellum / Evening Dusk Technical-Plate 3D + Orthographic Studio."""
    fp_dict = json.loads(floor_plan.model_dump_json())

    if interior_plan is None:
        style_name = getattr(floor_plan.plot, "interior_style", DEFAULT_STYLE)
        interior_plan = generate_interior_plan(floor_plan, style_name=style_name)

    interior_dict = json.loads(interior_plan.model_dump_json())
    pal = get_palette(theme_mode)

    vastu_map = {}
    for item in getattr(floor_plan, "vastu_audit", []):
        z_name = getattr(item.assigned_zone, "value", str(item.assigned_zone))
        vastu_map[item.room_name] = {
            "zone": z_name,
            "score": item.score,
            "status": item.status,
            "remedy": item.remedy or "Naturally optimal Vedic alignment."
        }

    fp_json_str = json.dumps(fp_dict)
    interior_json_str = json.dumps(interior_dict)
    vastu_json_str = json.dumps(vastu_map)
    pal_json_str = json.dumps(pal)

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Vastu Architect AI - Technical Plate Studio</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700&family=Playfair+Display:ital,wght@0,700;0,800;1,600&family=Plus+Jakarta+Sans:wght@500;600;700&display=swap" rel="stylesheet">

    <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/renderers/CSS2DRenderer.js"></script>

    <style>
        :root {{
            --bg: {pal['bg']};
            --ink: {pal['ink']};
            --muted: {pal['muted']};
            --primary: {pal['primary']};
            --accent: {pal['accent']};
            --surface: {pal['surface']};
            --hairline: {pal['hairline']};
            --btn-fg: {pal['btn_primary_fg']};
        }}

        * {{ box-sizing: border-box; margin: 0; padding: 0; user-select: none; }}

        body, html {{
            width: 100%;
            height: 100%;
            overflow: hidden;
            background-color: var(--bg);
            color: var(--ink);
            font-family: 'Plus Jakarta Sans', sans-serif;
        }}

        #plate-shell {{
            display: flex;
            flex-direction: column;
            width: 100%;
            height: 100vh;
            border: 1px solid var(--hairline);
            border-radius: 10px;
            overflow: hidden;
            background-color: var(--bg);
            background-image:
                radial-gradient({pal['grid_dot']} 1px, transparent 1px),
                linear-gradient(to right, {pal['grid_line']} 1px, transparent 1px),
                linear-gradient(to bottom, {pal['grid_line']} 1px, transparent 1px);
            background-size: 24px 24px, 120px 120px, 120px 120px;
        }}

        /* TOP PLATE CONTROL BAR */
        #top-bar {{
            height: 46px;
            flex-shrink: 0;
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0 12px;
            background: var(--surface);
            border-bottom: 1px solid var(--hairline);
            gap: 8px;
            overflow-x: auto;
        }}

        .ctrl-row {{ display: flex; align-items: center; gap: 5px; flex-shrink: 0; }}

        .plate-btn {{
            background: transparent;
            border: 1px solid var(--hairline);
            color: var(--ink);
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.68rem;
            font-weight: 600;
            padding: 4px 9px;
            border-radius: 5px;
            cursor: pointer;
            transition: all 0.18s ease;
            white-space: nowrap;
        }}

        .plate-btn:hover {{
            border-color: var(--primary);
            color: var(--primary);
        }}

        .plate-btn.active {{
            background: var(--primary);
            border-color: var(--primary);
            color: var(--btn-fg);
            font-weight: 700;
        }}

        .plate-btn.gold-active {{
            background: var(--accent);
            border-color: var(--accent);
            color: var(--btn-fg);
            font-weight: 700;
        }}

        .solar-box {{
            display: flex;
            align-items: center;
            gap: 6px;
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.68rem;
            color: var(--muted);
            padding: 3px 8px;
            border: 1px solid var(--hairline);
            border-radius: 5px;
        }}

        input[type="range"] {{ accent-color: var(--primary); width: 64px; cursor: pointer; }}

        /* SPLIT STAGE: LEFT 64% 3D PLATE + RIGHT 36% STACKED ORTHOGRAPHIC VIEWS */
        #stage-body {{
            display: flex;
            flex: 1;
            min-height: 0;
            width: 100%;
        }}

        #viewport-3d-pane {{
            position: relative;
            width: 64%;
            height: 100%;
            border-right: 1px solid var(--hairline);
            overflow: hidden;
        }}

        #ortho-stack-pane {{
            width: 36%;
            height: 100%;
            display: flex;
            flex-direction: column;
            min-height: 0;
            background: var(--surface);
        }}

        .plate-caption {{
            height: 28px;
            flex-shrink: 0;
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0 10px;
            border-bottom: 1px solid var(--hairline);
            font-family: 'Playfair Display', Georgia, serif;
            font-size: 0.78rem;
            font-weight: 800;
            color: var(--ink);
            letter-spacing: 0.02em;
        }}

        .plate-meta {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.62rem;
            font-weight: 600;
            color: var(--muted);
        }}

        /* ORTHOGRAPHIC CARDS */
        .ortho-panel {{
            display: flex;
            flex-direction: column;
            min-height: 0;
            border-bottom: 1px solid var(--hairline);
        }}

        #panel-front-elev {{ height: 24%; }}
        #panel-side-elev {{ height: 24%; }}
        #panel-top-plan {{ height: 52%; border-bottom: none; }}

        .svg-wrap {{
            flex: 1;
            min-height: 0;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 6px 10px;
        }}

        .ortho-svg {{ width: 100%; height: 100%; max-height: 100%; }}

        .svg-room-polygon {{ cursor: pointer; transition: all 0.2s ease; }}
        .svg-room-polygon:hover {{ filter: brightness(1.08); }}

        .svg-room-text {{
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-weight: 700;
            fill: var(--ink);
            pointer-events: none;
            text-anchor: middle;
            dominant-baseline: middle;
        }}

        .svg-room-dim {{
            font-family: 'JetBrains Mono', monospace;
            font-weight: 500;
            fill: var(--muted);
            pointer-events: none;
            text-anchor: middle;
            dominant-baseline: middle;
        }}

        .svg-room-vastu {{
            font-family: 'JetBrains Mono', monospace;
            font-weight: 700;
            fill: var(--accent);
            pointer-events: none;
            text-anchor: middle;
            dominant-baseline: middle;
        }}

        /* FLOATING CSS2D ROOM PILL TAGS & LEADER LINES */
        .room-tag-pill {{
            display: flex;
            flex-direction: column;
            align-items: center;
            pointer-events: auto;
            cursor: pointer;
        }}

        .room-tag-badge {{
            background: var(--bg);
            color: var(--ink);
            border: 1px solid var(--hairline);
            border-radius: 999px;
            padding: 2px 8px;
            font-family: 'JetBrains Mono', monospace;
            font-size: 10px;
            font-weight: 600;
            white-space: nowrap;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.14);
            transition: all 0.15s ease;
        }}

        .room-tag-badge.selected {{
            background: var(--primary);
            color: var(--btn-fg);
            border-color: var(--accent);
        }}

        .leader-stem {{
            width: 1px;
            height: 0px;
            background: var(--primary);
            opacity: 0.75;
            transition: height 0.25s ease;
        }}

        .leader-stem.exploded {{
            height: 20px;
        }}

        /* ROOM INTERIOR & VASTU INSPECTOR OVERLAY */
        #inspector-card {{
            position: absolute;
            left: 12px;
            bottom: 12px;
            width: 280px;
            max-width: 280px;
            max-height: 240px;
            overflow-y: auto;
            overflow-x: hidden;
            word-break: break-word;
            box-sizing: border-box;
            background: var(--bg);
            border: 1px solid var(--hairline);
            border-left: 3px solid var(--primary);
            border-radius: 8px;
            padding: 10px 12px;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.18);
            z-index: 20;
            pointer-events: auto;
        }}

        .insp-head {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 5px;
        }}

        .insp-title {{
            font-family: 'Playfair Display', Georgia, serif;
            font-size: 0.96rem;
            font-weight: 800;
            color: var(--ink);
        }}

        .insp-score {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.68rem;
            font-weight: 700;
            color: var(--accent);
            border: 1px solid var(--accent);
            padding: 1px 6px;
            border-radius: 4px;
            font-variant-numeric: tabular-nums;
        }}

        .insp-grid {{
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 6px;
            border-top: 1px solid var(--hairline);
            padding-top: 6px;
            margin-top: 4px;
        }}

        .insp-lbl {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.58rem;
            color: var(--muted);
            text-transform: uppercase;
        }}

        .insp-val {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.70rem;
            font-weight: 600;
            color: var(--ink);
            font-variant-numeric: tabular-nums;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }}

        #viewport-badge {{
            position: absolute;
            top: 10px;
            left: 12px;
            font-family: 'Playfair Display', Georgia, serif;
            font-size: 0.85rem;
            font-weight: 800;
            color: var(--ink);
            background: var(--surface);
            border: 1px solid var(--hairline);
            padding: 4px 10px;
            border-radius: 6px;
            z-index: 15;
            pointer-events: none;
        }}

        @media (max-width: 900px) {{
            #stage-body {{ flex-direction: column; }}
            #viewport-3d-pane {{ width: 100%; height: 55%; border-right: none; border-bottom: 1px solid var(--hairline); }}
            #ortho-stack-pane {{ width: 100%; height: 45%; }}
        }}
    </style>
</head>
<body>
    <div id="plate-shell">
        <!-- TOP PLATE CONTROL BAR -->
        <div id="top-bar">
            <div class="ctrl-row" id="mode-pills">
                <button class="plate-btn active" data-mode="rendered">RENDERED</button>
                <button class="plate-btn" data-mode="wireframe">WIREFRAME</button>
                <button class="plate-btn" data-mode="exploded">EXPLODED</button>
            </div>

            <div class="ctrl-row" id="floor-pills"></div>

            <div class="ctrl-row">
                <button class="plate-btn gold-active" id="btn-room-tags">🏷️ Room Tags</button>
                <button class="plate-btn" id="btn-rot-l">⟲ L</button>
                <button class="plate-btn" id="btn-rot-r">⟳ R</button>
                <button class="plate-btn" id="btn-zoom-in">+ Zoom</button>
                <button class="plate-btn" id="btn-zoom-out">− Zoom</button>
                <button class="plate-btn" id="btn-reset">↺ Reset</button>
            </div>

            <div class="solar-box">
                <span>☀️</span>
                <input type="range" id="solar-slider" min="6" max="18" step="0.25" value="10.5">
                <span id="solar-lbl" style="min-width: 50px; font-variant-numeric: tabular-nums;">10:30 AM</span>
            </div>
        </div>

        <!-- SPLIT BODY: 3D PLATE + STACKED ORTHOGRAPHIC VIEWS -->
        <div id="stage-body">
            <!-- LEFT: 3D TECHNICAL PLATE -->
            <div id="viewport-3d-pane">
                <div id="viewport-badge">3D ARCHITECTURAL PERSPECTIVE · SMART AUTO-CUTAWAY</div>
                <div id="gl-wrap" style="width:100%; height:100%; position:relative;"></div>

                <!-- FLOATING ROOM INTERIOR INSPECTOR -->
                <div id="inspector-card">
                    <div class="insp-head">
                        <span class="insp-title" id="insp-name">Master Suite · 1F</span>
                        <span class="insp-score" id="insp-score">🧭 100/100</span>
                    </div>
                    <div style="font-size:0.70rem; color:var(--muted);" id="insp-vastu-note">Nairutya (Earth) • Optimal Vedic Placement</div>
                    <div class="insp-grid">
                        <div>
                            <div class="insp-lbl">Dimensions</div>
                            <div class="insp-val" id="insp-dims">12.0' × 14.0'</div>
                        </div>
                        <div>
                            <div class="insp-lbl">Est. Interior</div>
                            <div class="insp-val" id="insp-cost" style="color:var(--primary);">₹ 2.40 L</div>
                        </div>
                        <div>
                            <div class="insp-lbl">Wall Finish</div>
                            <div class="insp-val" id="insp-wall">Warm Lime-wash</div>
                        </div>
                        <div>
                            <div class="insp-lbl">Flooring</div>
                            <div class="insp-val" id="insp-floor">Travertine Stone</div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- RIGHT: STACKED ORTHOGRAPHIC PLATES -->
            <div id="ortho-stack-pane">
                <div class="ortho-panel" id="panel-front-elev">
                    <div class="plate-caption">
                        <span>FRONT ELEVATION</span>
                        <span class="plate-meta" id="meta-front-elev">ORTHO · SCALE FT</span>
                    </div>
                    <div class="svg-wrap"><svg class="ortho-svg" id="svg-front-elev" preserveAspectRatio="xMidYMid meet"></svg></div>
                </div>

                <div class="ortho-panel" id="panel-side-elev">
                    <div class="plate-caption">
                        <span>SIDE ELEVATION</span>
                        <span class="plate-meta">DATUM FFL ±0.0'</span>
                    </div>
                    <div class="svg-wrap"><svg class="ortho-svg" id="svg-side-elev" preserveAspectRatio="xMidYMid meet"></svg></div>
                </div>

                <div class="ortho-panel" id="panel-top-plan">
                    <div class="plate-caption">
                        <span>TOP FLOOR PLAN</span>
                        <span class="plate-meta" id="meta-top-plan">1F · CLICK ROOM</span>
                    </div>
                    <div class="svg-wrap"><svg class="ortho-svg" id="svg-top-plan" preserveAspectRatio="xMidYMid meet"></svg></div>
                </div>
            </div>
        </div>
    </div>

    <script>
        const floorplan = {fp_json_str};
        const interiorData = {interior_json_str};
        const vastuData = {vastu_json_str};
        const PAL = {pal_json_str};

        const numFloors = floorplan.num_floors || (floorplan.plot ? floorplan.plot.floors : 1) || 1;
        const plotW = floorplan.plot ? (floorplan.plot.unit === 'feet' ? floorplan.plot.plot_width * 0.3048 : floorplan.plot.plot_width) : 12;
        const plotL = floorplan.plot ? (floorplan.plot.unit === 'feet' ? floorplan.plot.plot_length * 0.3048 : floorplan.plot.plot_length) : 18;
        const themeMaterials = interiorData.theme_materials || {{}};
        const styleName = interiorData.style_name || "Neo-Vedic Teak & Brass";

        let viewMode = 'rendered'; // rendered | wireframe | exploded
        let activeFloor = 1;       // 1..numFloors | 'all'
        let active2DFloor = 1;
        let showTags = true;
        let selectedRoomId = null;

        function floorLabel(f) {{
            if (f === 'all') return 'All Floors';
            if (f === 1) return '1F Ground';
            if (f === 2) return '2F First';
            if (f === 3) return '3F Second';
            return `${{f}}F`;
        }}

        function setupFloorPills() {{
            const grp = document.getElementById('floor-pills');
            grp.innerHTML = '';
            for (let f = 1; f <= numFloors; f++) {{
                const b = document.createElement('button');
                b.className = 'plate-btn' + (activeFloor === f ? ' active' : '');
                b.innerText = floorLabel(f);
                b.addEventListener('click', () => setFloor(f));
                grp.appendChild(b);
            }}
            if (numFloors > 1) {{
                const ba = document.createElement('button');
                ba.className = 'plate-btn' + (activeFloor === 'all' ? ' active' : '');
                ba.innerText = 'All Floors';
                ba.addEventListener('click', () => setFloor('all'));
                grp.appendChild(ba);
            }}
        }}

        // ----------------------------------------------------
        // 1. RIGHT-HAND STACKED ORTHOGRAPHIC PLATES (SVG)
        // ----------------------------------------------------
        function drawElevations() {{
            const fHeightFt = 10.0;
            const totalHFt = numFloors * fHeightFt + 2.5;
            const plotWFt = plotW * 3.28084;
            const plotLFt = plotL * 3.28084;

            // Front Elevation
            const svgF = document.getElementById('svg-front-elev');
            svgF.innerHTML = '';
            const padX = 5, padY = 4;
            svgF.setAttribute('viewBox', `0 0 ${{plotWFt + padX * 2}} ${{totalHFt + padY * 2}}`);

            const baseY = totalHFt + padY;
            const bldgW = plotWFt * 0.78;
            const bldgX = padX + (plotWFt - bldgW) / 2;

            // Ground line & Compound Wall
            const gLine = document.createElementNS('http://www.w3.org/2000/svg', 'line');
            gLine.setAttribute('x1', 1); gLine.setAttribute('y1', baseY);
            gLine.setAttribute('x2', plotWFt + padX * 2 - 1); gLine.setAttribute('y2', baseY);
            gLine.setAttribute('stroke', PAL.ink); gLine.setAttribute('stroke-width', '0.45');
            svgF.appendChild(gLine);

            // Compound Fence
            const comp = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
            comp.setAttribute('x', padX); comp.setAttribute('y', baseY - 4.5);
            comp.setAttribute('width', plotWFt); comp.setAttribute('height', 4.5);
            comp.setAttribute('fill', 'none'); comp.setAttribute('stroke', PAL.muted);
            comp.setAttribute('stroke-width', '0.25'); comp.setAttribute('stroke-dasharray', '0.8 0.5');
            svgF.appendChild(comp);

            for (let f = 0; f < numFloors; f++) {{
                const fy = baseY - (f + 1) * fHeightFt;
                const story = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
                story.setAttribute('x', bldgX); story.setAttribute('y', fy);
                story.setAttribute('width', bldgW); story.setAttribute('height', fHeightFt);
                story.setAttribute('fill', f === active2DFloor - 1 ? 'rgba(184,74,39,0.12)' : 'rgba(181,130,37,0.06)');
                story.setAttribute('stroke', PAL.ink); story.setAttribute('stroke-width', '0.35');
                svgF.appendChild(story);

                // Architectural Glazing Bays
                for (let w = 0; w < 3; w++) {{
                    const wx = bldgX + bldgW * (0.14 + w * 0.28);
                    const win = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
                    win.setAttribute('x', wx); win.setAttribute('y', fy + 2.4);
                    win.setAttribute('width', bldgW * 0.16); win.setAttribute('height', 4.6);
                    win.setAttribute('fill', 'rgba(181,130,37,0.18)');
                    win.setAttribute('stroke', PAL.primary); win.setAttribute('stroke-width', '0.25');
                    svgF.appendChild(win);
                }}

                // Datum Elevation Tick
                const lbl = document.createElementNS('http://www.w3.org/2000/svg', 'text');
                lbl.setAttribute('x', bldgX + bldgW + 1.2); lbl.setAttribute('y', fy + 1.2);
                lbl.setAttribute('font-size', '2.1'); lbl.setAttribute('fill', PAL.muted);
                lbl.setAttribute('font-family', 'JetBrains Mono, monospace');
                lbl.textContent = `+${{((f + 1) * 10).toFixed(0)}}'`;
                svgF.appendChild(lbl);
            }}

            // Side Elevation
            const svgS = document.getElementById('svg-side-elev');
            svgS.innerHTML = '';
            svgS.setAttribute('viewBox', `0 0 ${{plotLFt + padX * 2}} ${{totalHFt + padY * 2}}`);
            const sW = plotLFt * 0.78;
            const sX = padX + (plotLFt - sW) / 2;

            const gsLine = document.createElementNS('http://www.w3.org/2000/svg', 'line');
            gsLine.setAttribute('x1', 1); gsLine.setAttribute('y1', baseY);
            gsLine.setAttribute('x2', plotLFt + padX * 2 - 1); gsLine.setAttribute('y2', baseY);
            gsLine.setAttribute('stroke', PAL.ink); gsLine.setAttribute('stroke-width', '0.45');
            svgS.appendChild(gsLine);

            for (let f = 0; f < numFloors; f++) {{
                const fy = baseY - (f + 1) * fHeightFt;
                const story = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
                story.setAttribute('x', sX); story.setAttribute('y', fy);
                story.setAttribute('width', sW); story.setAttribute('height', fHeightFt);
                story.setAttribute('fill', f === active2DFloor - 1 ? 'rgba(184,74,39,0.12)' : 'rgba(181,130,37,0.06)');
                story.setAttribute('stroke', PAL.ink); story.setAttribute('stroke-width', '0.35');
                svgS.appendChild(story);

                const slabLine = document.createElementNS('http://www.w3.org/2000/svg', 'line');
                slabLine.setAttribute('x1', sX - 1.5); slabLine.setAttribute('y1', fy);
                slabLine.setAttribute('x2', sX + sW + 1.5); slabLine.setAttribute('y2', fy);
                slabLine.setAttribute('stroke', PAL.primary); slabLine.setAttribute('stroke-width', '0.4');
                svgS.appendChild(slabLine);

                const lbl = document.createElementNS('http://www.w3.org/2000/svg', 'text');
                lbl.setAttribute('x', sX + sW + 2.0); lbl.setAttribute('y', fy + 1.2);
                lbl.setAttribute('font-size', '2.1'); lbl.setAttribute('fill', PAL.muted);
                lbl.setAttribute('font-family', 'JetBrains Mono, monospace');
                lbl.textContent = `FFL +${{(f * 10).toFixed(0)}}'`;
                svgS.appendChild(lbl);
            }}
        }}

        function drawTopFloorPlan(floorLevel) {{
            const svg = document.getElementById('svg-top-plan');
            svg.innerHTML = '';
            const pad = 1.0;
            svg.setAttribute('viewBox', `0 0 ${{plotW + pad * 2}} ${{plotL + pad * 2}}`);

            const rectPlot = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
            rectPlot.setAttribute('x', pad); rectPlot.setAttribute('y', pad);
            rectPlot.setAttribute('width', plotW); rectPlot.setAttribute('height', plotL);
            rectPlot.setAttribute('fill', 'none'); rectPlot.setAttribute('stroke', PAL.muted);
            rectPlot.setAttribute('stroke-dasharray', '0.35 0.2'); rectPlot.setAttribute('stroke-width', '0.09');
            svg.appendChild(rectPlot);

            const rooms = (floorplan.rooms || []).filter(r => (r.floor || 1) === floorLevel);
            rooms.forEach(r => {{
                const rx = r.x + pad;
                const ry = (plotL - (r.y + r.length)) + pad;
                const rw = r.width, rl = r.length;
                const isSel = selectedRoomId === r.id;
                const rLow = (r.name || '').toLowerCase();

                let fillCol = 'rgba(181, 130, 37, 0.08)';
                if (isSel) fillCol = 'rgba(184, 74, 39, 0.22)';
                else if (rLow.includes('pool')) fillCol = 'rgba(22, 160, 175, 0.26)';
                else if (rLow.includes('theater')) fillCol = 'rgba(184, 74, 39, 0.16)';

                const poly = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
                poly.setAttribute('x', rx); poly.setAttribute('y', ry);
                poly.setAttribute('width', rw); poly.setAttribute('height', rl);
                poly.setAttribute('rx', '0.08');
                poly.setAttribute('fill', fillCol);
                poly.setAttribute('stroke', isSel ? PAL.primary : PAL.ink);
                poly.setAttribute('stroke-width', isSel ? '0.24' : '0.11');
                poly.setAttribute('class', 'svg-room-polygon');
                poly.addEventListener('click', () => selectRoom(r.id));
                svg.appendChild(poly);

                const cx = rx + rw / 2, cy = ry + rl / 2;
                const tSize = Math.max(0.22, Math.min(rw * 0.13, rl * 0.13, 0.48));
                let disp = r.name;
                if (rw < 3.4) {{
                    disp = disp.replace('Master Bedroom', 'Master Bed').replace("Children's Bedroom", 'Kids Bed').replace('Car Parking / Porch', 'Parking').replace('Living Room', 'Living').replace('Open Roof Terrace', 'Terrace');
                }}

                const tName = document.createElementNS('http://www.w3.org/2000/svg', 'text');
                tName.setAttribute('x', cx); tName.setAttribute('y', cy - tSize * 0.55);
                tName.setAttribute('font-size', tSize.toFixed(3));
                tName.setAttribute('class', 'svg-room-text');
                tName.textContent = disp;
                svg.appendChild(tName);

                const tDim = document.createElementNS('http://www.w3.org/2000/svg', 'text');
                tDim.setAttribute('x', cx); tDim.setAttribute('y', cy + tSize * 0.55);
                tDim.setAttribute('font-size', (tSize * 0.72).toFixed(3));
                tDim.setAttribute('class', 'svg-room-dim');
                tDim.textContent = `${{(rw * 3.28084).toFixed(1)}}'×${{(rl * 3.28084).toFixed(1)}}'`;
                svg.appendChild(tDim);
            }});

            document.getElementById('meta-top-plan').innerText = `${{floorLevel}}F · CLICK ROOM`;
        }}

        // ----------------------------------------------------
        // 2. THREE.JS 3D TECHNICAL PLATE + CSS2D TAGS
        // ----------------------------------------------------
        const glWrap = document.getElementById('gl-wrap');
        const scene = new THREE.Scene();
        scene.background = new THREE.Color(PAL.bg);

        const camera = new THREE.PerspectiveCamera(40, glWrap.clientWidth / Math.max(1, glWrap.clientHeight), 0.1, 400);
        const renderer = new THREE.WebGLRenderer({{ antialias: true, powerPreference: 'high-performance' }});
        renderer.setSize(glWrap.clientWidth, glWrap.clientHeight);
        renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
        renderer.shadowMap.enabled = true;
        renderer.shadowMap.type = THREE.PCFSoftShadowMap;
        renderer.toneMapping = THREE.ACESFilmicToneMapping;
        renderer.toneMappingExposure = 1.08;
        glWrap.appendChild(renderer.domElement);

        const labelRenderer = new THREE.CSS2DRenderer();
        labelRenderer.setSize(glWrap.clientWidth, glWrap.clientHeight);
        labelRenderer.domElement.style.position = 'absolute';
        labelRenderer.domElement.style.top = '0px';
        labelRenderer.domElement.style.left = '0px';
        labelRenderer.domElement.style.pointerEvents = 'none';
        glWrap.appendChild(labelRenderer.domElement);

        const controls = new THREE.OrbitControls(camera, renderer.domElement);
        controls.enableDamping = true;
        controls.dampingFactor = 0.06;
        controls.maxPolarAngle = Math.PI / 2.04;
        controls.minDistance = 5;
        controls.maxDistance = 85;

        scene.add(new THREE.AmbientLight(0xFFFDF8, PAL.mode === 'vellum' ? 0.78 : 0.55));
        scene.add(new THREE.HemisphereLight(0xFFFBF0, 0x3D352C, 0.45));

        const sunLight = new THREE.DirectionalLight(0xFFF3DB, 1.25);
        sunLight.castShadow = true;
        sunLight.shadow.mapSize.width = 2048;
        sunLight.shadow.mapSize.height = 2048;
        sunLight.shadow.camera.near = 1;
        sunLight.shadow.camera.far = 90;
        const d = Math.max(plotW, plotL) * 1.1;
        sunLight.shadow.camera.left = -d; sunLight.shadow.camera.right = d;
        sunLight.shadow.camera.top = d; sunLight.shadow.camera.bottom = -d;
        sunLight.shadow.bias = -0.0005;
        scene.add(sunLight);

        // Transparent ShadowMaterial Plane directly on Vellum Canvas
        const shadowPlane = new THREE.Mesh(
            new THREE.PlaneGeometry(140, 140),
            new THREE.ShadowMaterial({{ opacity: PAL.mode === 'vellum' ? 0.22 : 0.42 }})
        );
        shadowPlane.rotation.x = -Math.PI / 2;
        shadowPlane.position.set(plotW / 2, -0.01, plotL / 2);
        shadowPlane.receiveShadow = true;
        scene.add(shadowPlane);

        // Landscaped Plot Perimeter & Compound Walls
        const landscapeGroup = new THREE.Group();
        scene.add(landscapeGroup);

        const lawnMat = new THREE.MeshStandardMaterial({{ color: 0x7A8C62, roughness: 0.92, transparent: true, opacity: 0.28 }});
        const lawnApron = new THREE.Mesh(new THREE.BoxGeometry(plotW + 1.8, 0.03, plotL + 1.8), lawnMat);
        lawnApron.position.set(plotW / 2, 0.015, plotL / 2);
        lawnApron.receiveShadow = true;
        landscapeGroup.add(lawnApron);

        // Perimeter Compound Wall & Gate Pillars
        const compMat = new THREE.MeshStandardMaterial({{ color: new THREE.Color(PAL.ink), roughness: 0.85, transparent: true, opacity: 0.35 }});
        const wallH = 0.75, wallT = 0.14;
        [
            [plotW + 0.4, wallH, wallT, plotW / 2, wallH / 2, -0.15],
            [wallT, wallH, plotL + 0.4, -0.15, wallH / 2, plotL / 2],
            [wallT, wallH, plotL + 0.4, plotW + 0.15, wallH / 2, plotL / 2],
            [plotW * 0.35, wallH, wallT, plotW * 0.175, wallH / 2, plotL + 0.15],
            [plotW * 0.35, wallH, wallT, plotW * 0.825, wallH / 2, plotL + 0.15],
        ].forEach(([w, h, l, x, y, z]) => {{
            const cw = new THREE.Mesh(new THREE.BoxGeometry(w, h, l), compMat);
            cw.position.set(x, y, z);
            cw.castShadow = true;
            landscapeGroup.add(cw);
        }});

        // Architectural Materials
        const wallColor = new THREE.Color(themeMaterials.wall_color_hex || '#F7F3E9');
        const floorColor = new THREE.Color(themeMaterials.flooring_hex || '#DDD2BE');
        const woodColor = new THREE.Color(themeMaterials.wood_hex || '#9C6234');
        const metalColor = new THREE.Color(themeMaterials.metal_hex || '#B58225');
        const fabricColor = new THREE.Color(themeMaterials.fabric_hex || '#D4C8B8');

        const floorSlabMat = new THREE.MeshStandardMaterial({{ color: floorColor, roughness: 0.48 }});
        const woodMat = new THREE.MeshStandardMaterial({{ color: woodColor, roughness: 0.55 }});
        const metalMat = new THREE.MeshStandardMaterial({{ color: metalColor, roughness: 0.32, metalness: 0.80 }});
        const fabricMat = new THREE.MeshStandardMaterial({{ color: fabricColor, roughness: 0.90 }});
        const cadWireMat = new THREE.LineBasicMaterial({{ color: new THREE.Color(PAL.mode === 'vellum' ? '#1E1B18' : '#E5A93C') }});

        function buildFurniture(room) {{
            const rn = (room.name || '').toLowerCase();
            const rt = (room.room_type || '').toLowerCase();
            const rw = room.width, rl = room.length;
            const g = new THREE.Group();

            if (rn.includes('pool') || rt.includes('pool')) {{
                const deck = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.88, 0.08, rl * 0.82), new THREE.MeshStandardMaterial({{ color: 0xD8D1C2, roughness: 0.65 }}));
                deck.position.set(0, 0.04, 0);
                g.add(deck);
                const water = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.72, 0.06, rl * 0.66), new THREE.MeshPhysicalMaterial({{
                    color: 0x00A8C6, roughness: 0.08, transmission: 0.78, transparent: true, opacity: 0.82
                }}));
                water.position.set(0, 0.07, 0);
                g.add(water);
            }} else if (rn.includes('theater') || rt.includes('theater')) {{
                const riser = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.84, 0.22, rl * 0.38), new THREE.MeshStandardMaterial({{ color: 0x22201E }}));
                riser.position.set(0, 0.11, rl * 0.18);
                g.add(riser);
                const scr = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.70, 1.15, 0.05), new THREE.MeshBasicMaterial({{ color: 0x263E5A }}));
                scr.position.set(0, 1.15, -rl * 0.40);
                g.add(scr);
                const recMat = new THREE.MeshStandardMaterial({{ color: 0x7A2E1E, roughness: 0.7 }});
                for (let i = -1; i <= 1; i++) {{
                    const c = new THREE.Mesh(new THREE.BoxGeometry(0.50, 0.48, 0.50), recMat);
                    c.position.set(i * (rw * 0.23), 0.25, -rl * 0.05);
                    g.add(c);
                }}
            }} else if (rn.includes('living') || rn.includes('lounge')) {{
                const sofa = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.48, 0.36, rl * 0.22), fabricMat);
                sofa.position.set(0, 0.20, rl * 0.15); sofa.castShadow = true;
                g.add(sofa);
                const tbl = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.24, 0.28, rl * 0.16), woodMat);
                tbl.position.set(0, 0.15, -rl * 0.04); tbl.castShadow = true;
                g.add(tbl);
            }} else if (rn.includes('master') || rn.includes('bed') || rn.includes('gym')) {{
                const bed = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.46, 0.44, rl * 0.50), fabricMat);
                bed.position.set(0, 0.24, -rl * 0.05); bed.castShadow = true;
                g.add(bed);
                const hb = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.54, 1.0, 0.10), woodMat);
                hb.position.set(0, 0.54, -rl * 0.32);
                g.add(hb);
            }} else if (rn.includes('kitchen')) {{
                const cnt = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.74, 0.85, 0.60), new THREE.MeshStandardMaterial({{ color: 0x262422 }}));
                cnt.position.set(0, 0.44, -rl * 0.30); cnt.castShadow = true;
                g.add(cnt);
            }} else if (rn.includes('dining')) {{
                const tbl = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.46, 0.75, rl * 0.34), woodMat);
                tbl.position.set(0, 0.38, 0); tbl.castShadow = true;
                g.add(tbl);
            }} else if (rn.includes('puja') || rn.includes('pooja')) {{
                const base = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.56, 0.45, rl * 0.44), woodMat);
                base.position.set(0, 0.23, 0);
                g.add(base);
                const idol = new THREE.Mesh(new THREE.ConeGeometry(0.18, 0.42, 14), metalMat);
                idol.position.set(0, 0.66, 0);
                g.add(idol);
            }} else if (rn.includes('park')) {{
                const car = new THREE.Mesh(new THREE.BoxGeometry(Math.min(1.8, rw * 0.62), 0.62, Math.min(3.6, rl * 0.66)), new THREE.MeshStandardMaterial({{ color: 0x3A3D42, roughness: 0.35, metalness: 0.5 }}));
                car.position.set(0, 0.42, 0); car.castShadow = true;
                g.add(car);
            }}
            return g;
        }}

        const FLOOR_H = 3.0;
        const WALL_FULL_H = 2.65;
        const OUTER_WALL_T = 0.23;   // 9" (≈0.75ft → 0.23m in scene units)
        const INNER_WALL_T = 0.11;   // 4.5" (≈0.375ft → 0.11m)
        const PLINTH_H = 0.46;       // 1.5ft raised stone plinth
        const floorGroups = [];
        const roomRecords = [];
        const clickTargets = [];
        const smartWalls = [];

        // ── Raised Stone Plinth ───────────────────────────────────────────
        const plinthMat = new THREE.MeshStandardMaterial({{ color: 0xC9B79C, roughness: 0.88 }});
        const plinthMesh = new THREE.Mesh(
            new THREE.BoxGeometry(plotW + 0.46, PLINTH_H, plotL + 0.46), plinthMat
        );
        plinthMesh.position.set(plotW / 2, PLINTH_H / 2 - 0.01, plotL / 2);
        plinthMesh.receiveShadow = true;
        scene.add(plinthMesh);

        // Helper: add a sunshade chajja above a window
        function addChajja(parent, wx, wy, wz, wWidth) {{
            const chajjaMat = new THREE.MeshStandardMaterial({{ color: 0xD4C4A0, roughness: 0.75 }});
            const c = new THREE.Mesh(new THREE.BoxGeometry(wWidth + 0.3, 0.06, 0.55), chajjaMat);
            c.position.set(wx, wy + 0.72, wz - 0.28);
            c.castShadow = true;
            parent.add(c);
        }}

        // Helper: build a 3D staircase flight with handrails
        function buildStaircase(parent, rw, rl, floorH) {{
            const nSteps = 14;
            const stepH = floorH / nSteps;
            const stepD = rl / nSteps;
            const stepMat = new THREE.MeshStandardMaterial({{ color: 0xC4AC88, roughness: 0.70 }});
            const railMat = new THREE.MeshStandardMaterial({{ color: 0xB58225, roughness: 0.30, metalness: 0.65 }});
            for (let s = 0; s < nSteps; s++) {{
                const tread = new THREE.Mesh(
                    new THREE.BoxGeometry(rw * 0.80, stepH, stepD),
                    stepMat
                );
                tread.position.set(0, (s + 0.5) * stepH, (-rl / 2) + (s + 0.5) * stepD);
                tread.castShadow = true;
                parent.add(tread);
            }}
            // Handrails (two sides)
            [-1, 1].forEach(side => {{
                const rail = new THREE.Mesh(
                    new THREE.BoxGeometry(0.05, floorH * 0.92, rl * 0.9),
                    railMat
                );
                rail.position.set(side * rw * 0.37, floorH * 0.46, 0);
                parent.add(rail);
            }});
        }}

        // Helper: glazed window panel with frame
        function buildWindow(parent, wx, wy, wz, wW, wH, faceNX, faceNZ) {{
            const frameMat = new THREE.MeshStandardMaterial({{ color: 0x8B6D44, roughness: 0.60 }});
            const glassMat = new THREE.MeshPhysicalMaterial({{
                color: 0xB8D4E8, roughness: 0.05, transmission: 0.78, transparent: true, opacity: 0.55
            }});
            const frame = new THREE.Mesh(new THREE.BoxGeometry(
                faceNZ !== 0 ? wW : 0.08,
                wH + 0.08,
                faceNX !== 0 ? wW : 0.08
            ), frameMat);
            frame.position.set(wx, wy, wz);
            parent.add(frame);
            const pane = new THREE.Mesh(new THREE.BoxGeometry(
                faceNZ !== 0 ? wW * 0.88 : 0.04,
                wH * 0.88,
                faceNX !== 0 ? wW * 0.88 : 0.04
            ), glassMat);
            pane.position.set(wx, wy, wz);
            parent.add(pane);
            addChajja(parent, wx, wy, wz + faceNZ * 0.1, wW);
        }}

        // Helper: build balcony glass railing
        function buildBalconyRailing(parent, rw, rl) {{
            const glassMat = new THREE.MeshPhysicalMaterial({{
                color: 0xC8DEEE, roughness: 0.05, transmission: 0.72,
                transparent: true, opacity: 0.48
            }});
            const postMat = new THREE.MeshStandardMaterial({{ color: 0xB58225, metalness: 0.75, roughness: 0.25 }});
            // Front railing panel
            const panel = new THREE.Mesh(new THREE.BoxGeometry(rw - 0.1, 0.9, 0.04), glassMat);
            panel.position.set(0, 0.46, -rl / 2 + 0.02);
            parent.add(panel);
            // Posts
            for (let p = -1; p <= 1; p++) {{
                const post = new THREE.Mesh(new THREE.BoxGeometry(0.05, 1.0, 0.05), postMat);
                post.position.set(p * (rw / 2 - 0.1), 0.50, -rl / 2 + 0.02);
                parent.add(post);
            }}
        }}

        // Helper: wooden main entrance door
        function buildMainDoor(parent, doorW, wallH) {{
            const doorMat = new THREE.MeshStandardMaterial({{ color: 0x7A4A1E, roughness: 0.65 }});
            const handleMat = new THREE.MeshStandardMaterial({{ color: 0xB58225, metalness: 0.80, roughness: 0.20 }});
            const door = new THREE.Mesh(new THREE.BoxGeometry(doorW, wallH * 0.82, 0.08), doorMat);
            door.position.set(0, wallH * 0.41, 0);
            parent.add(door);
            const handle = new THREE.Mesh(new THREE.SphereGeometry(0.055, 8, 8), handleMat);
            handle.position.set(doorW * 0.38, wallH * 0.42, 0.06);
            parent.add(handle);
        }}


        for (let i = 0; i < numFloors; i++) {{
            const fg = new THREE.Group();
            fg.userData = {{ floorIndex: i + 1, targetY: i * FLOOR_H }};
            fg.position.y = i * FLOOR_H;
            scene.add(fg);
            floorGroups.push(fg);
        }}

        (floorplan.rooms || []).forEach(r => {{
            const fIdx = (r.floor || 1) - 1;
            const fg = floorGroups[fIdx];
            if (!fg) return;

            const rw = r.width, rl = r.length;
            const cx = r.x + rw / 2, cz = r.y + rl / 2;

            const rg = new THREE.Group();
            rg.position.set(cx, 0, cz);

            const slab = new THREE.Mesh(new THREE.BoxGeometry(rw, 0.12, rl), floorSlabMat.clone());
            slab.position.y = 0.06; slab.receiveShadow = true;
            slab.userData = {{ roomId: r.id }};
            rg.add(slab);
            clickTargets.push(slab);

            const hlPlate = new THREE.Mesh(
                new THREE.BoxGeometry(rw - 0.06, 0.04, rl - 0.06),
                new THREE.MeshBasicMaterial({{ color: new THREE.Color(PAL.primary), transparent: true, opacity: 0.25 }})
            );
            hlPlate.position.y = 0.14;
            hlPlate.visible = false;
            rg.add(hlPlate);

            const wireEdges = new THREE.LineSegments(
                new THREE.EdgesGeometry(new THREE.BoxGeometry(rw, WALL_FULL_H, rl)),
                cadWireMat
            );
            wireEdges.position.y = WALL_FULL_H / 2;
            rg.add(wireEdges);

            // 4 Smart Auto-Cutaway Walls — differentiated outer vs inner thickness
            const rn_low = (r.name || '').toLowerCase();
            const isOuter = true; // all rooms share outer shell; use OUTER_WALL_T for perimeter
            const t = rn_low.includes('corridor') || rn_low.includes('passage') ? INNER_WALL_T : OUTER_WALL_T;
            const wMat = new THREE.MeshStandardMaterial({{ color: wallColor, roughness: 0.80 }});
            const wDefs = [
                {{ w: rw, d: t, x: 0, z: -rl / 2 + t / 2, nx: 0, nz: -1, horiz: true, worldAxis: r.y }},
                {{ w: rw, d: t, x: 0, z: rl / 2 - t / 2, nx: 0, nz: 1, horiz: true, worldAxis: r.y + rl }},
                {{ w: t, d: rl - t * 2, x: -rw / 2 + t / 2, z: 0, nx: -1, nz: 0, horiz: false, worldAxis: r.x }},
                {{ w: t, d: rl - t * 2, x: rw / 2 - t / 2, z: 0, nx: 1, nz: 0, horiz: false, worldAxis: r.x + rw }},
            ];
            const floorDoors = (floorplan.doors || []).filter(d => (d.floor || 1) === (r.floor || 1));
            const DOOR_OPEN_H = 2.15;
            const solidMeshes = [slab];
            wDefs.forEach((wd, wi) => {{
                const spanLen = wd.horiz ? wd.w : wd.d;
                const openings = [];
                floorDoors.forEach(d => {{
                    if (wd.horiz) {{
                        if (Math.abs(d.y - wd.worldAxis) < 0.25 && d.x >= r.x - 0.15 && d.x <= r.x + rw + 0.15) {{
                            const lc = d.x - cx;
                            openings.push([lc - d.width / 2, lc + d.width / 2]);
                        }}
                    }} else {{
                        if (Math.abs(d.x - wd.worldAxis) < 0.25 && d.y >= r.y - 0.15 && d.y <= r.y + rl + 0.15) {{
                            const lc = d.y - cz;
                            openings.push([lc - d.width / 2, lc + d.width / 2]);
                        }}
                    }}
                }});
                openings.sort((a, b) => a[0] - b[0]);

                const addWallSeg = (segStart, segEnd, segH, baseY) => {{
                    const len = segEnd - segStart;
                    if (len < 0.08) return;
                    const mid = (segStart + segEnd) / 2;
                    const sw = wd.horiz ? len : wd.w;
                    const sd = wd.horiz ? wd.d : len;
                    const sx = wd.horiz ? mid : wd.x;
                    const sz = wd.horiz ? wd.z : mid;
                    const geo = new THREE.BoxGeometry(sw, segH, sd);
                    geo.translate(0, segH / 2, 0);
                    const mesh = new THREE.Mesh(geo, wMat.clone());
                    mesh.position.set(sx, baseY, sz);
                    mesh.castShadow = true; mesh.receiveShadow = true;
                    mesh.userData = {{ roomId: r.id }};
                    rg.add(mesh);
                    solidMeshes.push(mesh);
                    clickTargets.push(mesh);
                    smartWalls.push({{ mesh, nx: wd.nx, nz: wd.nz, worldX: cx + sx, worldZ: cz + sz, targetScaleY: 1.0 }});
                }};

                let cursor = -spanLen / 2;
                const spanEnd = spanLen / 2;
                openings.forEach(([o0, o1]) => {{
                    const c0 = Math.max(-spanLen / 2, o0);
                    const c1 = Math.min(spanLen / 2, o1);
                    if (c1 <= c0) return;
                    if (c0 > cursor + 0.05) addWallSeg(cursor, c0, WALL_FULL_H, 0);
                    // Lintel above doorway/archway
                    addWallSeg(c0, c1, WALL_FULL_H - DOOR_OPEN_H, DOOR_OPEN_H);
                    cursor = Math.max(cursor, c1);
                }});
                if (spanEnd > cursor + 0.05) addWallSeg(cursor, spanEnd, WALL_FULL_H, 0);

                // Add glazed windows on exterior-facing walls (front & back)
                if (!rn_low.includes('bath') && !rn_low.includes('stair') && !rn_low.includes('corridor')) {{
                    if (wi === 0) {{ // front wall — add window + chajja
                        buildWindow(rg, 0, WALL_FULL_H * 0.52, wd.z - 0.06, Math.min(rw * 0.42, 1.4), 0.9, 0, -1);
                    }}
                    if (wi === 1 && fIdx === 0) {{ // back wall ground floor
                        buildWindow(rg, 0, WALL_FULL_H * 0.52, wd.z + 0.06, Math.min(rw * 0.38, 1.2), 0.85, 0, 1);
                    }}
                }}

                // Add main door on front wall of living/foyer on ground floor
                if (wi === 0 && fIdx === 0 && (rn_low.includes('living') || rn_low.includes('foyer') || rn_low.includes('lobby'))) {{
                    buildMainDoor(rg, 1.1, WALL_FULL_H);
                }}
            }});

            // Staircase — replace plain walls with 3D stepped flight
            if (rn_low.includes('stair')) {{
                rg.children = rg.children.filter(c => c === slab || c === wireEdges || c === hlPlate);
                buildStaircase(rg, rw, rl, FLOOR_H);
            }}

            // Balcony — add glass railings instead of solid walls
            if (rn_low.includes('balcony') || rn_low.includes('terrace')) {{
                buildBalconyRailing(rg, rw, rl);
            }}

            // Corridor — add doorway cutout visual (lower wall height)
            if (rn_low.includes('corridor') || rn_low.includes('passage')) {{
                rg.children.forEach(c => {{
                    if (c.userData && c.userData.roomId) {{
                        c.scale.y = 0.42; // doorway-height corridor walls
                    }}
                }});
            }}

            const furn = buildFurniture(r);
            rg.add(furn);
            solidMeshes.push(furn);

            // Floating CSS2D Room Pill Tag
            const tagEl = document.createElement('div');
            tagEl.className = 'room-tag-pill';
            const badgeEl = document.createElement('div');
            badgeEl.className = 'room-tag-badge';
            badgeEl.textContent = `${{r.name}} · ${{(r.width * r.length * 10.7639).toFixed(0)}} sf`;
            badgeEl.addEventListener('click', (e) => {{
                e.stopPropagation();
                selectRoom(r.id);
            }});
            const stemEl = document.createElement('div');
            stemEl.className = 'leader-stem';
            tagEl.appendChild(badgeEl);
            tagEl.appendChild(stemEl);

            const tagObj = new THREE.CSS2DObject(tagEl);
            tagObj.position.set(0, 1.85, 0);
            rg.add(tagObj);

            fg.add(rg);
            roomRecords.push({{ room: r, rg, hlPlate, wireEdges, solidMeshes, badgeEl, stemEl, tagObj }});
        }});

        function refreshState() {{
            const isExploded = viewMode === 'exploded';
            const isWire = viewMode === 'wireframe';

            floorGroups.forEach((fg, idx) => {{
                const fNum = idx + 1;
                if (activeFloor === 'all' || isExploded) {{
                    fg.visible = true;
                    fg.userData.targetY = idx * (isExploded ? FLOOR_H * 1.95 : FLOOR_H);
                }} else {{
                    fg.visible = (fNum === activeFloor);
                    fg.userData.targetY = 0;
                }}
            }});

            roomRecords.forEach(rec => {{
                const fVisible = floorGroups[(rec.room.floor || 1) - 1]?.visible;
                rec.solidMeshes.forEach(m => {{ m.visible = !isWire; }});
                rec.wireEdges.visible = true;
                rec.tagObj.visible = showTags && Boolean(fVisible);
                rec.stemEl.classList.toggle('exploded', isExploded);
                const isSel = rec.room.id === selectedRoomId;
                rec.hlPlate.visible = isSel && !isWire;
                rec.badgeEl.classList.toggle('selected', isSel);
            }});

            document.getElementById('viewport-badge').innerText =
                isWire ? 'CAD WIREFRAME PLATE' : (isExploded ? 'EXPLODED AXONOMETRIC STACK' : 'RENDERED · SMART AUTO-CUTAWAY');
        }}

        function setFloor(fVal) {{
            activeFloor = fVal;
            active2DFloor = fVal === 'all' ? 1 : fVal;
            setupFloorPills();
            drawElevations();
            drawTopFloorPlan(active2DFloor);
            const floorRooms = (floorplan.rooms || []).filter(r => (r.floor || 1) === active2DFloor);
            if (floorRooms.length > 0 && (!selectedRoomId || !floorRooms.some(r => r.id === selectedRoomId))) {{
                selectRoom(floorRooms[0].id);
            }} else {{
                refreshState();
            }}
        }}

        function selectRoom(roomId) {{
            const rec = roomRecords.find(x => x.room.id === roomId);
            if (!rec) return;
            selectedRoomId = roomId;
            const r = rec.room;
            if (activeFloor !== 'all' && activeFloor !== (r.floor || 1)) {{
                activeFloor = r.floor || 1;
                setupFloorPills();
            }}
            active2DFloor = r.floor || 1;
            drawElevations();
            drawTopFloorPlan(active2DFloor);
            refreshState();

            // Update Inspector Card
            document.getElementById('insp-name').innerText = `${{r.name}} · ${{r.floor || 1}}F`;
            const vInfo = vastuData[r.name] || {{ score: r.vastu_score || 95, zone: r.zone || 'North' }};
            document.getElementById('insp-score').innerText = `🧭 ${{vInfo.score}}/100`;
            document.getElementById('insp-vastu-note').innerText = `${{vInfo.zone}} • ${{vInfo.remedy || 'Optimal placement'}}`;
            document.getElementById('insp-dims').innerText = `${{(r.width * 3.28084).toFixed(1)}}' × ${{(r.length * 3.28084).toFixed(1)}}'`;

            const spec = (interiorData.rooms || []).find(s => s.room_id === r.id || s.room_name === r.name);
            document.getElementById('insp-cost').innerText = spec && spec.formatted_cost ? spec.formatted_cost : '₹ 2.40 L';
            document.getElementById('insp-wall').innerText = spec && spec.wall_finish ? spec.wall_finish : 'Warm Lime-wash';
            document.getElementById('insp-floor').innerText = spec && spec.flooring_material ? spec.flooring_material : 'Travertine Porcelain';
        }}

        // Raycaster click in 3D
        const raycaster = new THREE.Raycaster();
        const mouse = new THREE.Vector2();
        let downPos = {{ x: 0, y: 0 }};
        renderer.domElement.addEventListener('pointerdown', e => {{ downPos = {{ x: e.clientX, y: e.clientY }}; }});
        renderer.domElement.addEventListener('pointerup', e => {{
            if (Math.hypot(e.clientX - downPos.x, e.clientY - downPos.y) > 5) return;
            const rect = renderer.domElement.getBoundingClientRect();
            mouse.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
            mouse.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
            raycaster.setFromCamera(mouse, camera);
            const visHits = clickTargets.filter(o => o.parent && o.parent.parent && o.parent.parent.visible);
            const hits = raycaster.intersectObjects(visHits, false);
            if (hits.length > 0 && hits[0].object.userData.roomId) {{
                selectRoom(hits[0].object.userData.roomId);
            }}
        }});

        // Toolbar Events
        document.querySelectorAll('#mode-pills .plate-btn').forEach(btn => {{
            btn.addEventListener('click', () => {{
                viewMode = btn.getAttribute('data-mode');
                document.querySelectorAll('#mode-pills .plate-btn').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                refreshState();
            }});
        }});

        document.getElementById('btn-room-tags').addEventListener('click', (e) => {{
            showTags = !showTags;
            e.target.classList.toggle('gold-active', showTags);
            refreshState();
        }});

        function resetCamera() {{
            camera.position.set(plotW * 1.48, Math.max(12, numFloors * 4.8), plotL * 1.55);
            controls.target.set(plotW / 2, numFloors > 1 && activeFloor === 'all' ? (numFloors * FLOOR_H) * 0.35 : 0.9, plotL / 2);
            controls.update();
        }}

        document.getElementById('btn-rot-l').addEventListener('click', () => {{
            const o = camera.position.clone().sub(controls.target).applyAxisAngle(new THREE.Vector3(0, 1, 0), 0.35);
            camera.position.copy(controls.target).add(o); controls.update();
        }});
        document.getElementById('btn-rot-r').addEventListener('click', () => {{
            const o = camera.position.clone().sub(controls.target).applyAxisAngle(new THREE.Vector3(0, 1, 0), -0.35);
            camera.position.copy(controls.target).add(o); controls.update();
        }});
        document.getElementById('btn-zoom-in').addEventListener('click', () => {{
            const o = camera.position.clone().sub(controls.target).multiplyScalar(0.82);
            camera.position.copy(controls.target).add(o); controls.update();
        }});
        document.getElementById('btn-zoom-out').addEventListener('click', () => {{
            const o = camera.position.clone().sub(controls.target).multiplyScalar(1.22);
            camera.position.copy(controls.target).add(o); controls.update();
        }});
        document.getElementById('btn-reset').addEventListener('click', resetCamera);

        function updateSun(hr) {{
            const rad = ((hr - 6) / 12) * Math.PI;
            sunLight.position.set(Math.cos(rad) * 28 + plotW / 2, Math.sin(rad) * 26 + 5, -10 + plotL / 2);
            const h = Math.floor(hr), m = Math.round((hr - h) * 60);
            const ap = h >= 12 ? 'PM' : 'AM', hd = h > 12 ? h - 12 : (h === 0 ? 12 : h);
            document.getElementById('solar-lbl').innerText = `${{hd}}:${{m.toString().padStart(2, '0')}} ${{ap}}`;
        }}
        document.getElementById('solar-slider').addEventListener('input', e => updateSun(parseFloat(e.target.value)));

        window.addEventListener('resize', () => {{
            const w = glWrap.clientWidth, h = Math.max(1, glWrap.clientHeight);
            camera.aspect = w / h;
            camera.updateProjectionMatrix();
            renderer.setSize(w, h);
            labelRenderer.setSize(w, h);
        }});

        // Initialize
        updateSun(10.5);
        setFloor(1);
        resetCamera();

        function animate() {{
            requestAnimationFrame(animate);

            // Smooth Exploded Floor Elevation Interpolation
            floorGroups.forEach(fg => {{
                fg.position.y += (fg.userData.targetY - fg.position.y) * 0.10;
            }});

            // Camera-Angle Smart Auto-Cutaway Front Walls
            const toCamX = camera.position.x - plotW / 2;
            const toCamZ = camera.position.z - plotL / 2;
            const lenCam = Math.hypot(toCamX, toCamZ) || 1;
            const dirX = toCamX / lenCam, dirZ = toCamZ / lenCam;

            smartWalls.forEach(sw => {{
                let targetScale = 1.0;
                if (viewMode === 'rendered') {{
                    const dot = sw.nx * dirX + sw.nz * dirZ;
                    if (dot > 0.14) targetScale = 0.16; // Drop camera-facing walls to low cutaway
                }}
                sw.mesh.scale.y += (targetScale - sw.mesh.scale.y) * 0.12;
            }});

            controls.update();
            renderer.render(scene, camera);
            labelRenderer.render(scene, camera);
        }}
        animate();
    </script>
</body>
</html>
"""
    components.html(html_content, height=height, scrolling=False)
