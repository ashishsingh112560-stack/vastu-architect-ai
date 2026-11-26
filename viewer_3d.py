"""
viewer_3d.py
Three-Window Synchronized Spatial Stage for Vastu Architect AI.
Renders a unified, responsive 3-Pane Architectural Stage inside Streamlit:
- Shared Top Control Bar: Floor Selector Pills (1F, 2F, 3F, All Floors) & Beginner Camera Controls.
- Window 1 (Left, 28%): Interactive 2D CAD Floor Map for the active floor.
- Window 2 (Center, 40%): Floor-Isolated Three.js 3D Floor Model with gold room highlighting.
- Window 3 (Right, 32%): Dedicated Second Three.js WebGL Viewport rendering an Isolated 3D Room Interior Diorama.

Strict 5-Token Color Palette:
  #090B0E (Obsidian), #F4F2ED (Vellum), #8E95A2 (Slate), #D96B27 (Terracotta), #E5A93C (Vastu Brass)
"""

from __future__ import annotations
import json
import os
import base64
import streamlit as st
import streamlit.components.v1 as components
from typing import Dict, Any, Optional, List

from models.house_schema import FloorPlan
from interior_designer import generate_interior_plan, InteriorPlan, DEFAULT_STYLE


def render_interactive_3d_viewer(
    floor_plan: FloorPlan,
    interior_plan: Optional[InteriorPlan] = None,
    vastu_report: Optional[List[Any]] = None,
    glb_path: Optional[str] = None,
    tokens: Optional[Dict[str, Any]] = None,
    height: int = 660
):
    """
    Renders the Three-Window Synchronized Spatial Stage embedded in Streamlit.
    """
    fp_dict = json.loads(floor_plan.model_dump_json())

    if interior_plan is None:
        style_name = getattr(floor_plan.plot, "interior_style", DEFAULT_STYLE)
        interior_plan = generate_interior_plan(floor_plan, style_name=style_name)

    interior_dict = json.loads(interior_plan.model_dump_json())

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

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Vastu Architect AI - Three-Window Spatial Stage</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@500;600;700&family=Syne:wght@700;800&display=swap" rel="stylesheet">
    
    <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js"></script>

    <style>
        * {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
            user-select: none;
        }}

        body, html {{
            width: 100%;
            height: 100%;
            overflow: hidden;
            background-color: #090B0E;
            font-family: 'Plus Jakarta Sans', sans-serif;
            color: #F4F2ED;
        }}

        #stage-shell {{
            display: flex;
            flex-direction: column;
            width: 100%;
            height: 100vh;
            border: 1px solid rgba(244, 242, 237, 0.10);
            border-radius: 12px;
            overflow: hidden;
            background: #090B0E;
        }}

        /* SHARED TOP CONTROL BAR */
        #top-control-bar {{
            height: 48px;
            flex-shrink: 0;
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0 12px;
            background: rgba(9, 11, 14, 0.96);
            border-bottom: 1px solid rgba(244, 242, 237, 0.08);
            gap: 10px;
            overflow-x: auto;
        }}

        .ctrl-group {{
            display: flex;
            align-items: center;
            gap: 5px;
            flex-shrink: 0;
        }}

        .floor-pill {{
            background: rgba(244, 242, 237, 0.04);
            border: 1px solid rgba(244, 242, 237, 0.10);
            color: #8E95A2;
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 0.72rem;
            font-weight: 600;
            padding: 5px 10px;
            border-radius: 7px;
            cursor: pointer;
            transition: all 0.2s cubic-bezier(0.22, 1, 0.36, 1);
            white-space: nowrap;
        }}

        .floor-pill:hover {{
            border-color: #D96B27;
            color: #F4F2ED;
        }}

        .floor-pill.active {{
            background: #D96B27;
            border-color: #E5A93C;
            color: #090B0E;
            font-weight: 700;
            box-shadow: 0 2px 10px rgba(217, 107, 39, 0.35);
        }}

        .cam-btn {{
            background: rgba(244, 242, 237, 0.04);
            border: 1px solid rgba(244, 242, 237, 0.10);
            color: #F4F2ED;
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.68rem;
            font-weight: 600;
            padding: 4px 8px;
            border-radius: 6px;
            cursor: pointer;
            transition: all 0.18s ease;
            white-space: nowrap;
        }}

        .cam-btn:hover {{
            border-color: #E5A93C;
            color: #E5A93C;
            background: rgba(229, 169, 60, 0.10);
        }}

        .cam-btn.active {{
            background: #E5A93C;
            color: #090B0E;
            border-color: #E5A93C;
        }}

        .solar-wrap {{
            display: flex;
            align-items: center;
            gap: 6px;
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.68rem;
            color: #8E95A2;
            padding: 3px 8px;
            background: rgba(244, 242, 237, 0.03);
            border: 1px solid rgba(244, 242, 237, 0.08);
            border-radius: 6px;
        }}

        input[type="range"] {{
            accent-color: #D96B27;
            cursor: pointer;
            width: 68px;
        }}

        /* 3-PANE STAGE */
        #panes-row {{
            display: flex;
            flex: 1;
            min-height: 0;
            width: 100%;
        }}

        .pane {{
            position: relative;
            display: flex;
            flex-direction: column;
            height: 100%;
            min-width: 0;
            overflow: hidden;
        }}

        #pane-2d {{
            width: 28%;
            border-right: 1px solid rgba(244, 242, 237, 0.08);
            background: rgba(244, 242, 237, 0.018);
        }}

        #pane-3d-floor {{
            width: 40%;
            border-right: 1px solid rgba(244, 242, 237, 0.08);
            background: #090B0E;
        }}

        #pane-3d-room {{
            width: 32%;
            background: #090B0E;
        }}

        .pane-header {{
            height: 36px;
            flex-shrink: 0;
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0 12px;
            background: rgba(9, 11, 14, 0.85);
            border-bottom: 1px solid rgba(244, 242, 237, 0.07);
            z-index: 5;
        }}

        .pane-title {{
            font-family: 'Syne', sans-serif;
            font-size: 0.78rem;
            font-weight: 800;
            color: #F4F2ED;
            letter-spacing: 0.02em;
            white-space: nowrap;
        }}

        .pane-badge {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.65rem;
            font-weight: 600;
            padding: 2px 7px;
            border-radius: 4px;
            background: rgba(229, 169, 60, 0.14);
            color: #E5A93C;
            border: 1px solid rgba(229, 169, 60, 0.30);
            white-space: nowrap;
        }}

        /* WINDOW 1: 2D SVG */
        #svg-container {{
            flex: 1;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 10px;
            min-height: 0;
        }}

        #cad-svg {{
            width: 100%;
            height: 100%;
            max-height: 100%;
        }}

        .svg-room-polygon {{
            cursor: pointer;
            transition: all 0.2s cubic-bezier(0.22, 1, 0.36, 1);
        }}

        .svg-room-polygon:hover {{
            filter: brightness(1.3);
        }}

        .svg-room-text {{
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-weight: 700;
            fill: #F4F2ED;
            pointer-events: none;
            text-anchor: middle;
            dominant-baseline: middle;
        }}

        .svg-room-dim {{
            font-family: 'JetBrains Mono', monospace;
            font-weight: 500;
            fill: #8E95A2;
            pointer-events: none;
            text-anchor: middle;
            dominant-baseline: middle;
        }}

        .svg-room-vastu {{
            font-family: 'JetBrains Mono', monospace;
            font-weight: 600;
            fill: #E5A93C;
            pointer-events: none;
            text-anchor: middle;
            dominant-baseline: middle;
        }}

        .pane-footer {{
            height: 28px;
            flex-shrink: 0;
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0 12px;
            border-top: 1px solid rgba(244, 242, 237, 0.06);
            font-size: 0.66rem;
            color: #8E95A2;
            font-family: 'JetBrains Mono', monospace;
        }}

        /* WINDOW 2 & 3 CANVAS CONTAINERS */
        .gl-wrap {{
            flex: 1;
            position: relative;
            width: 100%;
            min-height: 0;
            overflow: hidden;
        }}

        /* WINDOW 3 OVERLAY BADGE */
        #diorama-overlay {{
            position: absolute;
            left: 10px;
            right: 10px;
            bottom: 10px;
            background: rgba(9, 11, 14, 0.90);
            border: 1px solid rgba(229, 169, 60, 0.38);
            border-radius: 10px;
            padding: 10px 12px;
            backdrop-filter: blur(14px);
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.7);
            z-index: 10;
            pointer-events: auto;
        }}

        .dio-top {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 6px;
        }}

        .dio-name {{
            font-family: 'Syne', sans-serif;
            font-size: 0.92rem;
            font-weight: 800;
            color: #F4F2ED;
        }}

        .dio-score {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.70rem;
            font-weight: 700;
            color: #E5A93C;
            background: rgba(229, 169, 60, 0.14);
            border: 1px solid rgba(229, 169, 60, 0.35);
            padding: 2px 7px;
            border-radius: 4px;
            font-variant-numeric: tabular-nums;
        }}

        .dio-grid {{
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 6px;
            border-top: 1px solid rgba(244, 242, 237, 0.08);
            padding-top: 6px;
        }}

        .dio-cell-label {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.58rem;
            color: #8E95A2;
            text-transform: uppercase;
        }}

        .dio-cell-val {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.72rem;
            font-weight: 600;
            color: #F4F2ED;
            font-variant-numeric: tabular-nums;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }}

        @media (max-width: 960px) {{
            #panes-row {{ flex-direction: column; }}
            #pane-2d, #pane-3d-floor, #pane-3d-room {{ width: 100%; height: 33.3%; border-right: none; border-bottom: 1px solid rgba(244,242,237,0.08); }}
        }}
    </style>
</head>
<body>
    <div id="stage-shell">
        <!-- SHARED TOP CONTROL BAR -->
        <div id="top-control-bar">
            <div class="ctrl-group" id="floor-selector-group">
                <!-- Populated dynamically -->
            </div>

            <div class="ctrl-group">
                <button class="cam-btn" id="btn-rot-left" title="Rotate Left">⟲ Rotate L</button>
                <button class="cam-btn" id="btn-rot-right" title="Rotate Right">⟳ Rotate R</button>
                <button class="cam-btn" id="btn-zoom-in" title="Zoom In">+ Zoom</button>
                <button class="cam-btn" id="btn-zoom-out" title="Zoom Out">− Zoom</button>
                <button class="cam-btn" id="btn-top-down" title="Top-Down View">⬇ Top-Down</button>
                <button class="cam-btn" id="btn-auto-rot" title="Toggle Turntable">🔄 Auto-Rotate</button>
                <button class="cam-btn" id="btn-reset-view" title="Reset Camera">↺ Reset</button>
            </div>

            <div class="solar-wrap">
                <span>☀️</span>
                <input type="range" id="solar-slider" min="6" max="18" step="0.25" value="11">
                <span id="solar-time-label" style="min-width: 52px; font-variant-numeric: tabular-nums;">11:00 AM</span>
            </div>
        </div>

        <!-- THREE SYNCHRONIZED WINDOWS -->
        <div id="panes-row">
            <!-- WINDOW 1: 2D FLOOR MAP (28%) -->
            <div class="pane" id="pane-2d">
                <div class="pane-header">
                    <span class="pane-title">📐 2D FLOOR MAP</span>
                    <span class="pane-badge" id="badge-2d-floor">Ground Floor (1F)</span>
                </div>
                <div id="svg-container">
                    <svg id="cad-svg" viewBox="0 0 100 100" preserveAspectRatio="xMidYMid meet"></svg>
                </div>
                <div class="pane-footer">
                    <span>Click room to inspect in 3D</span>
                    <span style="color: #E5A93C;">N ↑ 0°</span>
                </div>
            </div>

            <!-- WINDOW 2: 3D FLOOR MODEL (40%) -->
            <div class="pane" id="pane-3d-floor">
                <div class="pane-header">
                    <span class="pane-title">🏠 3D FLOOR MODEL</span>
                    <span class="pane-badge" id="badge-3d-floor">Floor-Isolated Cutaway</span>
                </div>
                <div class="gl-wrap" id="gl-floor-container"></div>
                <div class="pane-footer">
                    <span>Drag: Orbit • Scroll: Zoom • WASD: Pan</span>
                    <span id="footer-room-count" style="color: #D96B27;">-- rooms</span>
                </div>
            </div>

            <!-- WINDOW 3: ISOLATED 3D ROOM INTERIOR DIORAMA (32%) -->
            <div class="pane" id="pane-3d-room">
                <div class="pane-header">
                    <span class="pane-title">🛋️ 3D ROOM DIORAMA</span>
                    <span class="pane-badge" id="badge-room-theme">Neo-Vedic</span>
                </div>
                <div class="gl-wrap" id="gl-room-container">
                    <div id="diorama-overlay">
                        <div class="dio-top">
                            <span class="dio-name" id="dio-room-name">Master Suite • 1F</span>
                            <span class="dio-score" id="dio-vastu-score">🧭 100/100</span>
                        </div>
                        <div class="dio-grid">
                            <div>
                                <div class="dio-cell-label">Dimensions</div>
                                <div class="dio-cell-val" id="dio-dims">12.0' × 14.0'</div>
                            </div>
                            <div>
                                <div class="dio-cell-label">Theme</div>
                                <div class="dio-cell-val" id="dio-theme">Neo-Vedic</div>
                            </div>
                            <div>
                                <div class="dio-cell-label">Est. Interior</div>
                                <div class="dio-cell-val" id="dio-cost" style="color: #E5A93C;">₹ 2.85 L</div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        const floorplan = {fp_json_str};
        const interiorData = {interior_json_str};
        const vastuData = {vastu_json_str};

        const numFloors = floorplan.num_floors || (floorplan.plot ? floorplan.plot.floors : 1) || 1;
        let activeFloorFilter = 1; // 1..numFloors or 'all'
        let active2DFloor = 1;
        let selectedRoomId = null;

        const themeMaterials = interiorData.theme_materials || {{}};
        const styleName = interiorData.style_name || "Neo-Vedic Teak & Brass";

        const themeBadge = document.getElementById('badge-room-theme');
        if (themeBadge) themeBadge.innerText = styleName.split(' ')[0] || 'Interior';

        function floorLabel(f) {{
            if (f === 'all') return 'All Floors (Full Building)';
            if (f === 1) return 'Ground Floor (1F)';
            if (f === 2) return 'First Floor (2F)';
            if (f === 3) return 'Second Floor (3F)';
            return `Floor ${{f}} (${{f}}F)`;
        }}

        function floorShort(f) {{
            return `${{f}}F`;
        }}

        // ----------------------------------------------------
        // 1. FLOOR SELECTOR PILLS
        // ----------------------------------------------------
        function setupFloorPills() {{
            const grp = document.getElementById('floor-selector-group');
            grp.innerHTML = '';
            for (let f = 1; f <= numFloors; f++) {{
                const btn = document.createElement('button');
                btn.className = 'floor-pill' + (activeFloorFilter === f ? ' active' : '');
                btn.setAttribute('data-floor', String(f));
                btn.innerText = floorLabel(f);
                btn.addEventListener('click', () => setFloorView(f));
                grp.appendChild(btn);
            }}
            if (numFloors > 1) {{
                const btnAll = document.createElement('button');
                btnAll.className = 'floor-pill' + (activeFloorFilter === 'all' ? ' active' : '');
                btnAll.setAttribute('data-floor', 'all');
                btnAll.innerText = 'All Floors (Full Building)';
                btnAll.addEventListener('click', () => setFloorView('all'));
                grp.appendChild(btnAll);
            }}
        }}

        // ----------------------------------------------------
        // 2. WINDOW 1: 2D CAD SVG BLUEPRINT
        // ----------------------------------------------------
        function getVastuFill(zone, roomType, roomName, isSelected) {{
            if (isSelected) return 'rgba(229, 169, 60, 0.28)';
            const rN = (roomName || '').toLowerCase();
            const rT = (roomType || '').toLowerCase();
            if (rN.includes('pool') || rT.includes('pool')) return 'rgba(56, 189, 248, 0.20)';
            if (rN.includes('theater') || rT.includes('theater')) return 'rgba(217, 107, 39, 0.20)';
            const z = (zone || '').toUpperCase();
            if (z.includes('NORTH_EAST') || z.includes('ISHANYA') || z.includes('NORTH')) return 'rgba(74, 144, 226, 0.09)';
            if (z.includes('SOUTH_EAST') || z.includes('AGNEYA')) return 'rgba(217, 107, 39, 0.12)';
            if (z.includes('SOUTH_WEST') || z.includes('NAIRUTYA') || z.includes('SOUTH')) return 'rgba(122, 74, 36, 0.12)';
            if (z.includes('NORTH_WEST') || z.includes('VAYAVYA') || z.includes('WEST')) return 'rgba(142, 149, 162, 0.09)';
            return 'rgba(229, 169, 60, 0.10)';
        }}

        function renderCadSvg(floorLevel) {{
            const svg = document.getElementById('cad-svg');
            svg.innerHTML = '';

            const plotW = floorplan.plot ? (floorplan.plot.unit === 'feet' ? floorplan.plot.plot_width * 0.3048 : floorplan.plot.plot_width) : 12;
            const plotL = floorplan.plot ? (floorplan.plot.unit === 'feet' ? floorplan.plot.plot_length * 0.3048 : floorplan.plot.plot_length) : 18;

            const pad = 1.1;
            const vbW = plotW + pad * 2;
            const vbH = plotL + pad * 2;
            svg.setAttribute('viewBox', `0 0 ${{vbW}} ${{vbH}}`);

            const rectPlot = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
            rectPlot.setAttribute('x', pad);
            rectPlot.setAttribute('y', pad);
            rectPlot.setAttribute('width', plotW);
            rectPlot.setAttribute('height', plotL);
            rectPlot.setAttribute('fill', 'rgba(244, 242, 237, 0.02)');
            rectPlot.setAttribute('stroke', 'rgba(244, 242, 237, 0.16)');
            rectPlot.setAttribute('stroke-dasharray', '0.4 0.2');
            rectPlot.setAttribute('stroke-width', '0.08');
            svg.appendChild(rectPlot);

            const rooms = (floorplan.rooms || []).filter(r => (r.floor || 1) === floorLevel);

            rooms.forEach(r => {{
                const rx = r.x + pad;
                const ry = (plotL - (r.y + r.length)) + pad;
                const rw = r.width;
                const rl = r.length;
                const isSel = selectedRoomId === r.id;

                const poly = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
                poly.setAttribute('id', 'svg-room-' + r.id);
                poly.setAttribute('class', 'svg-room-polygon' + (isSel ? ' selected' : ''));
                poly.setAttribute('x', rx);
                poly.setAttribute('y', ry);
                poly.setAttribute('width', rw);
                poly.setAttribute('height', rl);
                poly.setAttribute('rx', '0.12');
                poly.setAttribute('fill', getVastuFill(r.zone, r.room_type, r.name, isSel));
                poly.setAttribute('stroke', isSel ? '#E5A93C' : 'rgba(244, 242, 237, 0.24)');
                poly.setAttribute('stroke-width', isSel ? '0.26' : '0.11');

                poly.addEventListener('click', (e) => {{
                    e.stopPropagation();
                    selectRoom(r.id);
                }});
                svg.appendChild(poly);

                const cx = rx + rw / 2;
                const cy = ry + rl / 2;
                const titleSize = Math.max(0.22, Math.min(rw * 0.13, rl * 0.13, 0.50));
                const dimSize = titleSize * 0.72;
                const vastuSize = titleSize * 0.64;

                let displayName = r.name;
                if (rw < 3.4) {{
                    displayName = displayName
                        .replace('Master Bedroom', 'Master Bed')
                        .replace("Children's Bedroom", 'Kids Bed')
                        .replace('Bedroom', 'Bed')
                        .replace('Car Parking / Porch', 'Parking')
                        .replace('Bathroom/WC', 'Bath/WC')
                        .replace('Home Gym / Studio', 'Gym/Studio')
                        .replace('Open Roof Terrace', 'Roof Terrace')
                        .replace('Staircase Headroom', 'Staircase')
                        .replace('Store & Utility', 'Store/Util')
                        .replace('Living Room', 'Living');
                }}

                const txtName = document.createElementNS('http://www.w3.org/2000/svg', 'text');
                txtName.setAttribute('x', cx);
                txtName.setAttribute('y', rl >= 2.0 ? (cy - titleSize * 0.85) : (cy - titleSize * 0.45));
                txtName.setAttribute('font-size', titleSize.toFixed(3));
                txtName.setAttribute('class', 'svg-room-text');
                txtName.textContent = displayName;
                svg.appendChild(txtName);

                const wFt = (rw * 3.28084).toFixed(1);
                const lFt = (rl * 3.28084).toFixed(1);
                const txtDim = document.createElementNS('http://www.w3.org/2000/svg', 'text');
                txtDim.setAttribute('x', cx);
                txtDim.setAttribute('y', rl >= 2.0 ? (cy + titleSize * 0.25) : (cy + titleSize * 0.55));
                txtDim.setAttribute('font-size', dimSize.toFixed(3));
                txtDim.setAttribute('class', 'svg-room-dim');
                txtDim.textContent = `${{wFt}}' × ${{lFt}}'`;
                svg.appendChild(txtDim);

                if (rl >= 2.0) {{
                    const txtVastu = document.createElementNS('http://www.w3.org/2000/svg', 'text');
                    txtVastu.setAttribute('x', cx);
                    txtVastu.setAttribute('y', cy + titleSize * 1.25);
                    txtVastu.setAttribute('font-size', vastuSize.toFixed(3));
                    txtVastu.setAttribute('class', 'svg-room-vastu');
                    const zShort = (r.zone || '').split('_').pop();
                    txtVastu.textContent = `[${{zShort}}]`;
                    svg.appendChild(txtVastu);
                }}

                const lowName = (r.name || '').toLowerCase();
                const lowType = (r.room_type || '').toLowerCase();
                if (lowName.includes('pool') || lowType.includes('pool')) {{
                    for (let wi = 1; wi <= 2; wi++) {{
                        const wave = document.createElementNS('http://www.w3.org/2000/svg', 'path');
                        const wy = ry + (rl * (wi === 1 ? 0.22 : 0.78));
                        const wSpan = rw * 0.70;
                        const wLeft = cx - wSpan / 2;
                        wave.setAttribute('d', `M ${{wLeft}} ${{wy}} Q ${{cx - wSpan * 0.25}} ${{wy - 0.15}}, ${{cx}} ${{wy}} T ${{wLeft + wSpan}} ${{wy}}`);
                        wave.setAttribute('fill', 'none');
                        wave.setAttribute('stroke', '#38BDF8');
                        wave.setAttribute('stroke-width', '0.08');
                        svg.appendChild(wave);
                    }}
                }} else if (lowName.includes('theater') || lowType.includes('theater')) {{
                    const screen = document.createElementNS('http://www.w3.org/2000/svg', 'path');
                    const sy = ry + 0.35;
                    const sSpan = rw * 0.65;
                    const sLeft = cx - sSpan / 2;
                    screen.setAttribute('d', `M ${{sLeft}} ${{sy}} Q ${{cx}} ${{sy + 0.20}}, ${{sLeft + sSpan}} ${{sy}}`);
                    screen.setAttribute('fill', 'none');
                    screen.setAttribute('stroke', '#E5A93C');
                    screen.setAttribute('stroke-width', '0.14');
                    svg.appendChild(screen);
                }}
            }});

            const doors = (floorplan.doors || []).filter(d => (d.floor || 1) === floorLevel);
            doors.forEach(d => {{
                const dx = d.x + pad;
                const dy = (plotL - d.y) + pad;
                const arc = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
                arc.setAttribute('cx', dx);
                arc.setAttribute('cy', dy);
                arc.setAttribute('r', Math.max(0.35, Math.min((d.width || 0.9) * 0.60, 0.65)));
                arc.setAttribute('fill', 'none');
                arc.setAttribute('stroke', '#D96B27');
                arc.setAttribute('stroke-width', '0.10');
                svg.appendChild(arc);
            }});

            const windows = (floorplan.windows || []).filter(w => (w.floor || 1) === floorLevel);
            windows.forEach(w => {{
                const wx = w.x + pad;
                const wy = (plotL - w.y) + pad;
                const winLine = document.createElementNS('http://www.w3.org/2000/svg', 'line');
                winLine.setAttribute('x1', wx - 0.35);
                winLine.setAttribute('y1', wy);
                winLine.setAttribute('x2', wx + 0.35);
                winLine.setAttribute('y2', wy);
                winLine.setAttribute('stroke', '#E5A93C');
                winLine.setAttribute('stroke-width', '0.12');
                svg.appendChild(winLine);
            }});

            document.getElementById('badge-2d-floor').innerText = floorLabel(floorLevel);
        }}

        // ----------------------------------------------------
        // 3. SHARED PROCEDURAL MATERIALS & FURNITURE FACTORY
        // ----------------------------------------------------
        const wallColor = new THREE.Color(themeMaterials.wall_color_hex || '#FAF8F5');
        const floorColor = new THREE.Color(themeMaterials.flooring_hex || '#E8DFD1');
        const woodColor = new THREE.Color(themeMaterials.wood_hex || '#A06233');
        const metalColor = new THREE.Color(themeMaterials.metal_hex || '#E5A93C');
        const fabricColor = new THREE.Color(themeMaterials.fabric_hex || '#D4C8B8');

        const cutawayWallMat = new THREE.MeshStandardMaterial({{ color: wallColor, roughness: 0.78, metalness: 0.04 }});
        const floorSlabMat = new THREE.MeshStandardMaterial({{ color: floorColor, roughness: 0.45, metalness: 0.08 }});
        const woodMat = new THREE.MeshStandardMaterial({{ color: woodColor, roughness: 0.55, metalness: 0.08 }});
        const metalMat = new THREE.MeshStandardMaterial({{ color: metalColor, roughness: 0.30, metalness: 0.85 }});
        const fabricMat = new THREE.MeshStandardMaterial({{ color: fabricColor, roughness: 0.90, metalness: 0.02 }});
        const glassMat = new THREE.MeshPhysicalMaterial({{
            color: 0x90CAF9, metalness: 0.1, roughness: 0.1, transmission: 0.85, transparent: true, opacity: 0.55
        }});

        function createFurnitureForRoom(room, includeInteriorLights = false) {{
            const rName = (room.name || '').toLowerCase();
            const rType = (room.room_type || '').toLowerCase();
            const rw = room.width;
            const rl = room.length;
            const g = new THREE.Group();

            if (rName.includes('pool') || rType.includes('pool')) {{
                const deck = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.88, 0.08, rl * 0.82), new THREE.MeshStandardMaterial({{ color: 0xD8D4CD, roughness: 0.65 }}));
                deck.position.set(0, 0.04, 0);
                deck.receiveShadow = true;
                g.add(deck);

                const water = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.72, 0.06, rl * 0.66), new THREE.MeshPhysicalMaterial({{
                    color: 0x00B4D8, roughness: 0.05, metalness: 0.1, transmission: 0.85, transparent: true, opacity: 0.78
                }}));
                water.position.set(0, 0.07, 0);
                g.add(water);

                if (includeInteriorLights) {{
                    const pl = new THREE.PointLight(0x00E5FF, 1.4, 5.0);
                    pl.position.set(0, 0.4, 0);
                    g.add(pl);
                }}
            }} else if (rName.includes('theater') || rType.includes('theater')) {{
                const riser = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.84, 0.22, rl * 0.38), new THREE.MeshStandardMaterial({{ color: 0x1A1C23, roughness: 0.95 }}));
                riser.position.set(0, 0.11, rl * 0.18);
                g.add(riser);

                const screenW = rw * 0.72;
                const screenH = Math.min(1.5, screenW * 0.56);
                const frame = new THREE.Mesh(new THREE.BoxGeometry(screenW + 0.1, screenH + 0.1, 0.06), new THREE.MeshStandardMaterial({{ color: 0x090B0E }}));
                frame.position.set(0, 1.25, -rl * 0.42);
                g.add(frame);

                const scr = new THREE.Mesh(new THREE.BoxGeometry(screenW, screenH, 0.04), new THREE.MeshBasicMaterial({{ color: 0x2A4B7C }}));
                scr.position.set(0, 1.25, -rl * 0.39);
                g.add(scr);

                const recMat = new THREE.MeshStandardMaterial({{ color: 0x5C2218, roughness: 0.75 }});
                const cGeo = new THREE.BoxGeometry(0.52, 0.50, 0.52);
                for (let i = -1; i <= 1; i++) {{
                    const c1 = new THREE.Mesh(cGeo, recMat);
                    c1.position.set(i * (rw * 0.23), 0.25, -rl * 0.05);
                    c1.castShadow = true;
                    g.add(c1);
                    const c2 = new THREE.Mesh(cGeo, recMat);
                    c2.position.set(i * (rw * 0.23), 0.47, rl * 0.18);
                    c2.castShadow = true;
                    g.add(c2);
                }}
            }} else if (rName.includes('living') || rName.includes('lounge')) {{
                const rug = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.55, 0.02, rl * 0.50), new THREE.MeshStandardMaterial({{ color: fabricColor.clone().multiplyScalar(0.72), roughness: 0.95 }}));
                rug.position.set(0, 0.01, 0);
                rug.receiveShadow = true;
                g.add(rug);

                const sofa = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.48, 0.36, rl * 0.22), fabricMat);
                sofa.position.set(0, 0.20, rl * 0.15);
                sofa.castShadow = true;
                g.add(sofa);

                const sofaL = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.18, 0.36, rl * 0.24), fabricMat);
                sofaL.position.set(rw * 0.15, 0.20, -rl * 0.02);
                sofaL.castShadow = true;
                g.add(sofaL);

                const tbl = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.24, 0.28, rl * 0.16), woodMat);
                tbl.position.set(0, 0.15, -rl * 0.04);
                tbl.castShadow = true;
                g.add(tbl);

                const tvPanel = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.45, 1.4, 0.06), woodMat);
                tvPanel.position.set(0, 1.0, -rl * 0.42);
                g.add(tvPanel);

                const tv = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.32, 0.65, 0.03), new THREE.MeshBasicMaterial({{ color: 0x111111 }}));
                tv.position.set(0, 1.1, -rl * 0.38);
                g.add(tv);
            }} else if (rName.includes('master') || rName.includes('bed') || rName.includes('gym') || rName.includes('studio')) {{
                const bed = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.46, 0.44, rl * 0.52), fabricMat);
                bed.position.set(0, 0.24, -rl * 0.05);
                bed.castShadow = true;
                g.add(bed);

                const hb = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.54, 1.05, 0.10), woodMat);
                hb.position.set(0, 0.55, -rl * 0.33);
                g.add(hb);

                const nsGeo = new THREE.BoxGeometry(rw * 0.11, 0.36, 0.34);
                const ns1 = new THREE.Mesh(nsGeo, woodMat);
                ns1.position.set(-rw * 0.31, 0.18, -rl * 0.26);
                g.add(ns1);
                const ns2 = new THREE.Mesh(nsGeo, woodMat);
                ns2.position.set(rw * 0.31, 0.18, -rl * 0.26);
                g.add(ns2);

                const ward = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.62, 2.15, 0.52), woodMat);
                ward.position.set(0, 1.08, rl * 0.36);
                ward.castShadow = true;
                g.add(ward);
            }} else if (rName.includes('kitchen')) {{
                const cMat = new THREE.MeshStandardMaterial({{ color: 0x1E2126, roughness: 0.25, metalness: 0.3 }});
                const cnt = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.74, 0.85, 0.62), cMat);
                cnt.position.set(0, 0.44, -rl * 0.30);
                cnt.castShadow = true;
                g.add(cnt);

                const ret = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.85, rl * 0.42), cMat);
                ret.position.set(-rw * 0.32, 0.44, 0);
                g.add(ret);

                const oh = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.74, 0.70, 0.36), woodMat);
                oh.position.set(0, 1.95, -rl * 0.34);
                g.add(oh);
            }} else if (rName.includes('dining')) {{
                const tbl = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.46, 0.75, rl * 0.34), woodMat);
                tbl.position.set(0, 0.38, 0);
                tbl.castShadow = true;
                g.add(tbl);

                const chGeo = new THREE.BoxGeometry(0.38, 0.44, 0.38);
                for (let i = -1; i <= 1; i += 2) {{
                    const c1 = new THREE.Mesh(chGeo, fabricMat);
                    c1.position.set(i * (rw * 0.15), 0.22, -rl * 0.24);
                    g.add(c1);
                    const c2 = new THREE.Mesh(chGeo, fabricMat);
                    c2.position.set(i * (rw * 0.15), 0.22, rl * 0.24);
                    g.add(c2);
                }}
            }} else if (rName.includes('puja') || rName.includes('pooja')) {{
                const base = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.56, 0.45, rl * 0.44), woodMat);
                base.position.set(0, 0.23, 0);
                g.add(base);
                const idol = new THREE.Mesh(new THREE.ConeGeometry(0.18, 0.42, 16), metalMat);
                idol.position.set(0, 0.66, 0);
                g.add(idol);
            }} else if (rName.includes('bath') || rName.includes('toilet') || rName.includes('wc')) {{
                const van = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.40, 0.45, 0.42), woodMat);
                van.position.set(-rw * 0.22, 0.50, -rl * 0.22);
                g.add(van);
                const wc = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.40, 0.48), new THREE.MeshStandardMaterial({{ color: 0xFDFDFD, roughness: 0.15 }}));
                wc.position.set(rw * 0.22, 0.22, -rl * 0.18);
                g.add(wc);
                const part = new THREE.Mesh(new THREE.BoxGeometry(0.04, 1.9, rl * 0.42), glassMat);
                part.position.set(0, 0.95, rl * 0.18);
                g.add(part);
            }} else if (rName.includes('stair')) {{
                const steps = 8;
                const stepW = rw * 0.72;
                const stepD = (rl * 0.72) / steps;
                const stepH = 1.3 / steps;
                for (let s = 0; s < steps; s++) {{
                    const stMesh = new THREE.Mesh(new THREE.BoxGeometry(stepW, stepH * (s + 1), stepD * 0.92), woodMat);
                    stMesh.position.set(0, (stepH * (s + 1)) / 2, -rl * 0.34 + s * stepD);
                    stMesh.castShadow = true;
                    g.add(stMesh);
                }}
            }} else if (rName.includes('park')) {{
                const carBody = new THREE.Mesh(new THREE.BoxGeometry(Math.min(1.85, rw * 0.65), 0.65, Math.min(3.8, rl * 0.68)), new THREE.MeshStandardMaterial({{ color: 0x2C333D, roughness: 0.3, metalness: 0.6 }}));
                carBody.position.set(0, 0.45, 0);
                carBody.castShadow = true;
                g.add(carBody);
                const carTop = new THREE.Mesh(new THREE.BoxGeometry(Math.min(1.55, rw * 0.55), 0.50, Math.min(2.0, rl * 0.36)), glassMat);
                carTop.position.set(0, 0.95, -0.1);
                g.add(carTop);
            }} else if (rName.includes('balcony') || rName.includes('terrace')) {{
                const tbl = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.42, 0.55, 16), woodMat);
                tbl.position.set(0, 0.28, 0);
                g.add(tbl);
                const pot = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.16, 0.45, 12), new THREE.MeshStandardMaterial({{ color: 0xD96B27, roughness: 0.7 }}));
                pot.position.set(-rw * 0.30, 0.23, -rl * 0.30);
                g.add(pot);
                const foliage = new THREE.Mesh(new THREE.SphereGeometry(0.32, 12, 12), new THREE.MeshStandardMaterial({{ color: 0x3A6B4C, roughness: 0.85 }}));
                foliage.position.set(-rw * 0.30, 0.60, -rl * 0.30);
                g.add(foliage);
            }} else {{
                const rack = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.6, 1.5, 0.45), woodMat);
                rack.position.set(0, 0.75, -rl * 0.3);
                g.add(rack);
            }}

            return g;
        }}

        // ----------------------------------------------------
        // 4. WINDOW 2: FLOOR-ISOLATED 3D FLOOR MODEL
        // ----------------------------------------------------
        const floorContainer = document.getElementById('gl-floor-container');
        const scene2 = new THREE.Scene();
        scene2.background = new THREE.Color(0x090B0E);
        scene2.fog = new THREE.FogExp2(0x090B0E, 0.012);

        const camera2 = new THREE.PerspectiveCamera(42, floorContainer.clientWidth / Math.max(1, floorContainer.clientHeight), 0.1, 500);
        const renderer2 = new THREE.WebGLRenderer({{ antialias: true, powerPreference: 'high-performance' }});
        renderer2.setSize(floorContainer.clientWidth, floorContainer.clientHeight);
        renderer2.setPixelRatio(Math.min(window.devicePixelRatio, 2));
        renderer2.shadowMap.enabled = true;
        renderer2.shadowMap.type = THREE.PCFSoftShadowMap;
        renderer2.toneMapping = THREE.ACESFilmicToneMapping;
        renderer2.toneMappingExposure = 1.15;
        floorContainer.appendChild(renderer2.domElement);

        const controls2 = new THREE.OrbitControls(camera2, renderer2.domElement);
        controls2.enableDamping = true;
        controls2.dampingFactor = 0.06;
        controls2.maxPolarAngle = Math.PI / 2.04;
        controls2.minDistance = 4;
        controls2.maxDistance = 75;

        scene2.add(new THREE.AmbientLight(0xF4F2ED, 0.60));
        scene2.add(new THREE.HemisphereLight(0xF4F2ED, 0x151921, 0.40));
        const sunLight2 = new THREE.DirectionalLight(0xFFF2DC, 1.30);
        sunLight2.castShadow = true;
        sunLight2.shadow.mapSize.width = 2048;
        sunLight2.shadow.mapSize.height = 2048;
        scene2.add(sunLight2);

        const gridHelper2 = new THREE.GridHelper(60, 60, 0xD96B27, 0x22262E);
        gridHelper2.position.y = -0.02;
        scene2.add(gridHelper2);

        const FLOOR_H = 3.0;
        const WALL_CUT_H = 1.35;
        const floorGroups2 = [];
        const roomMeta2 = new Map();
        const clickTargets2 = [];

        const plotW = floorplan.plot ? (floorplan.plot.unit === 'feet' ? floorplan.plot.plot_width * 0.3048 : floorplan.plot.plot_width) : 12;
        const plotL = floorplan.plot ? (floorplan.plot.unit === 'feet' ? floorplan.plot.plot_length * 0.3048 : floorplan.plot.plot_length) : 18;

        for (let i = 0; i < numFloors; i++) {{
            const fg = new THREE.Group();
            fg.userData = {{ floorIndex: i + 1 }};
            scene2.add(fg);
            floorGroups2.push(fg);
        }}

        function buildFloorModel() {{
            const rooms = floorplan.rooms || [];
            rooms.forEach(r => {{
                const fIdx = (r.floor || 1) - 1;
                const fg = floorGroups2[fIdx];
                if (!fg) return;

                const rw = r.width;
                const rl = r.length;
                const cx = r.x + rw / 2;
                const cz = r.y + rl / 2;

                const rg = new THREE.Group();
                rg.position.set(cx, 0, cz);

                const slab = new THREE.Mesh(new THREE.BoxGeometry(rw, 0.12, rl), floorSlabMat.clone());
                slab.position.y = 0.06;
                slab.receiveShadow = true;
                slab.userData = {{ roomId: r.id }};
                rg.add(slab);
                clickTargets2.push(slab);

                // Gold highlight glow plate (hidden unless selected)
                const glowPlate = new THREE.Mesh(
                    new THREE.BoxGeometry(rw - 0.08, 0.03, rl - 0.08),
                    new THREE.MeshBasicMaterial({{ color: 0xE5A93C, transparent: true, opacity: 0.32 }})
                );
                glowPlate.position.y = 0.135;
                glowPlate.visible = false;
                rg.add(glowPlate);

                // Gold wireframe highlight box
                const hlBox = new THREE.LineSegments(
                    new THREE.EdgesGeometry(new THREE.BoxGeometry(rw + 0.04, WALL_CUT_H + 0.08, rl + 0.04)),
                    new THREE.LineBasicMaterial({{ color: 0xE5A93C }})
                );
                hlBox.position.y = WALL_CUT_H / 2;
                hlBox.visible = false;
                rg.add(hlBox);

                const t = 0.15;
                const wallSpecs = [
                    [rw, WALL_CUT_H, t, 0, WALL_CUT_H / 2, -rl / 2 + t / 2],
                    [rw, WALL_CUT_H, t, 0, WALL_CUT_H / 2, rl / 2 - t / 2],
                    [t, WALL_CUT_H, rl - t * 2, -rw / 2 + t / 2, WALL_CUT_H / 2, 0],
                    [t, WALL_CUT_H, rl - t * 2, rw / 2 - t / 2, WALL_CUT_H / 2, 0],
                ];
                const wallMeshes = [];
                wallSpecs.forEach(([w, h, d, x, y, z]) => {{
                    const wm = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), cutawayWallMat.clone());
                    wm.position.set(x, y, z);
                    wm.castShadow = true;
                    wm.receiveShadow = true;
                    wm.userData = {{ roomId: r.id }};
                    rg.add(wm);
                    wallMeshes.push(wm);
                    clickTargets2.push(wm);
                }});

                const furn = createFurnitureForRoom(r, false);
                rg.add(furn);

                fg.add(rg);
                roomMeta2.set(r.id, {{ group: rg, glowPlate, hlBox, wallMeshes, room: r }});
            }});
        }}

        let cam2Anim = null;
        const defaultTarget2 = new THREE.Vector3(plotW / 2, 0.8, plotL / 2);
        const defaultPos2 = new THREE.Vector3(plotW * 1.45, Math.max(11, plotW * 0.9), plotL * 1.55);

        function updateFloorIsolation() {{
            const isAll = activeFloorFilter === 'all';
            floorGroups2.forEach((fg, idx) => {{
                const fNum = idx + 1;
                if (isAll) {{
                    fg.visible = true;
                    fg.position.y = idx * FLOOR_H;
                }} else {{
                    fg.visible = (fNum === activeFloorFilter);
                    fg.position.y = 0; // Isolated floor rests cleanly on drafting grid
                }}
            }});

            const badge = document.getElementById('badge-3d-floor');
            if (badge) {{
                badge.innerText = isAll ? 'Full Building Stack' : `Isolated: ${{floorLabel(activeFloorFilter)}}`;
            }}

            const visRooms = (floorplan.rooms || []).filter(r => isAll ? true : (r.floor || 1) === activeFloorFilter);
            const rc = document.getElementById('footer-room-count');
            if (rc) rc.innerText = `${{visRooms.length}} rooms`;

            if (isAll) {{
                defaultTarget2.set(plotW / 2, (numFloors * FLOOR_H) * 0.38, plotL / 2);
                defaultPos2.set(plotW * 1.65, Math.max(numFloors * 5.2, 13), plotL * 1.75);
            }} else {{
                defaultTarget2.set(plotW / 2, 0.7, plotL / 2);
                defaultPos2.set(plotW * 1.38, Math.max(10.5, plotW * 0.88), plotL * 1.45);
            }}

            cam2Anim = {{
                startPos: camera2.position.clone(),
                endPos: defaultPos2.clone(),
                startTgt: controls2.target.clone(),
                endTgt: defaultTarget2.clone(),
                t: 0
            }};
        }}

        function highlightRoomInWindow2(roomId) {{
            roomMeta2.forEach((meta, id) => {{
                const isSel = id === roomId;
                meta.glowPlate.visible = isSel;
                meta.hlBox.visible = isSel;
                meta.wallMeshes.forEach(wm => {{
                    wm.material.emissive.setHex(isSel ? 0xE5A93C : 0x000000);
                    wm.material.emissiveIntensity = isSel ? 0.25 : 0.0;
                }});
            }});

            const meta = roomMeta2.get(roomId);
            if (meta) {{
                const r = meta.room;
                const yOff = activeFloorFilter === 'all' ? ((r.floor || 1) - 1) * FLOOR_H : 0;
                const cx = r.x + r.width / 2;
                const cz = r.y + r.length / 2;
                const span = Math.max(r.width, r.length, 3.5);
                cam2Anim = {{
                    startPos: camera2.position.clone(),
                    endPos: new THREE.Vector3(cx + span * 1.45, yOff + span * 1.35 + 1.5, cz + span * 1.55),
                    startTgt: controls2.target.clone(),
                    endTgt: new THREE.Vector3(cx, yOff + 0.55, cz),
                    t: 0
                }};
            }}
        }}

        // Raycaster click on Window 2
        const raycaster2 = new THREE.Raycaster();
        const mouse2 = new THREE.Vector2();
        let downXY = {{ x: 0, y: 0 }};
        renderer2.domElement.addEventListener('pointerdown', e => {{ downXY = {{ x: e.clientX, y: e.clientY }}; }});
        renderer2.domElement.addEventListener('pointerup', e => {{
            if (Math.hypot(e.clientX - downXY.x, e.clientY - downXY.y) > 5) return;
            const rect = renderer2.domElement.getBoundingClientRect();
            mouse2.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
            mouse2.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
            raycaster2.setFromCamera(mouse2, camera2);
            const hits = raycaster2.intersectObjects(clickTargets2.filter(o => o.parent && o.parent.parent && o.parent.parent.visible), false);
            if (hits.length > 0 && hits[0].object.userData.roomId) {{
                selectRoom(hits[0].object.userData.roomId);
            }}
        }});

        // ----------------------------------------------------
        // 5. WINDOW 3: ISOLATED 3D ROOM INTERIOR DIORAMA
        // ----------------------------------------------------
        const roomContainer = document.getElementById('gl-room-container');
        const scene3 = new THREE.Scene();
        scene3.background = new THREE.Color(0x090B0E);

        const camera3 = new THREE.PerspectiveCamera(40, roomContainer.clientWidth / Math.max(1, roomContainer.clientHeight), 0.1, 200);
        const renderer3 = new THREE.WebGLRenderer({{ antialias: true, powerPreference: 'high-performance' }});
        renderer3.setSize(roomContainer.clientWidth, roomContainer.clientHeight);
        renderer3.setPixelRatio(Math.min(window.devicePixelRatio, 2));
        renderer3.shadowMap.enabled = true;
        renderer3.shadowMap.type = THREE.PCFSoftShadowMap;
        renderer3.toneMapping = THREE.ACESFilmicToneMapping;
        renderer3.toneMappingExposure = 1.22;
        roomContainer.appendChild(renderer3.domElement);

        const controls3 = new THREE.OrbitControls(camera3, renderer3.domElement);
        controls3.enableDamping = true;
        controls3.dampingFactor = 0.06;
        controls3.maxPolarAngle = Math.PI / 2.04;
        controls3.minDistance = 2.5;
        controls3.maxDistance = 22;

        scene3.add(new THREE.AmbientLight(0xF4F2ED, 0.55));
        const keyLight3 = new THREE.DirectionalLight(0xFFF3DE, 1.0);
        keyLight3.position.set(6, 10, 7);
        keyLight3.castShadow = true;
        scene3.add(keyLight3);

        const dioramaGroup = new THREE.Group();
        scene3.add(dioramaGroup);

        function buildRoomDiorama(room) {{
            while (dioramaGroup.children.length > 0) {{
                dioramaGroup.remove(dioramaGroup.children[0]);
            }}
            if (!room) return;

            const rw = room.width;
            const rl = room.length;
            const spec = (interiorData.rooms || []).find(s => s.room_id === room.id || s.room_name === room.name);

            const rWallHex = spec && spec.wall_color_hex ? spec.wall_color_hex : (themeMaterials.wall_color_hex || '#FAF8F5');
            const rFloorHex = spec && spec.flooring_hex ? spec.flooring_hex : (themeMaterials.flooring_hex || '#E8DFD1');

            // Studio Pedestal
            const ped = new THREE.Mesh(
                new THREE.BoxGeometry(rw + 0.55, 0.16, rl + 0.55),
                new THREE.MeshStandardMaterial({{ color: 0x12151B, roughness: 0.7, metalness: 0.2 }})
            );
            ped.position.set(0, -0.08, 0);
            ped.receiveShadow = true;
            dioramaGroup.add(ped);

            // Pedestal Gold Trim
            const trim = new THREE.LineSegments(
                new THREE.EdgesGeometry(new THREE.BoxGeometry(rw + 0.56, 0.17, rl + 0.56)),
                new THREE.LineBasicMaterial({{ color: 0xE5A93C }})
            );
            trim.position.set(0, -0.08, 0);
            dioramaGroup.add(trim);

            // Room Floor Tile Slab
            const rFloorMat = new THREE.MeshStandardMaterial({{ color: new THREE.Color(rFloorHex), roughness: 0.42, metalness: 0.08 }});
            const slab = new THREE.Mesh(new THREE.BoxGeometry(rw, 0.08, rl), rFloorMat);
            slab.position.set(0, 0.04, 0);
            slab.receiveShadow = true;
            dioramaGroup.add(slab);

            const fullH = 2.75;
            const cutH = 0.42;
            const t = 0.14;
            const rWallMat = new THREE.MeshStandardMaterial({{ color: new THREE.Color(rWallHex), roughness: 0.78, metalness: 0.04 }});

            // 2 Full Interior Walls (Back -Z and Left -X)
            const backWall = new THREE.Mesh(new THREE.BoxGeometry(rw, fullH, t), rWallMat);
            backWall.position.set(0, fullH / 2, -rl / 2 + t / 2);
            backWall.castShadow = true;
            backWall.receiveShadow = true;
            dioramaGroup.add(backWall);

            const leftWall = new THREE.Mesh(new THREE.BoxGeometry(t, fullH, rl - t), rWallMat);
            leftWall.position.set(-rw / 2 + t / 2, fullH / 2, t / 2);
            leftWall.castShadow = true;
            leftWall.receiveShadow = true;
            dioramaGroup.add(leftWall);

            // Fluted Wood Accent Panel on Back Wall
            const accentPanel = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.48, fullH * 0.86, 0.03), woodMat);
            accentPanel.position.set(0, fullH * 0.45, -rl / 2 + t + 0.02);
            dioramaGroup.add(accentPanel);

            // False Ceiling Cove Rim along Back & Left Walls
            const coveBack = new THREE.Mesh(
                new THREE.BoxGeometry(rw - 0.1, 0.10, 0.24),
                new THREE.MeshStandardMaterial({{ color: 0xF4F2ED, emissive: 0xE5A93C, emissiveIntensity: 0.45 }})
            );
            coveBack.position.set(0, fullH - 0.08, -rl / 2 + t + 0.12);
            dioramaGroup.add(coveBack);

            const coveLeft = new THREE.Mesh(
                new THREE.BoxGeometry(0.24, 0.10, rl - 0.2),
                new THREE.MeshStandardMaterial({{ color: 0xF4F2ED, emissive: 0xE5A93C, emissiveIntensity: 0.45 }})
            );
            coveLeft.position.set(-rw / 2 + t + 0.12, fullH - 0.08, 0.05);
            dioramaGroup.add(coveLeft);

            // 2 Low Cutaway Walls (Front +Z and Right +X)
            const frontWall = new THREE.Mesh(new THREE.BoxGeometry(rw, cutH, t), rWallMat);
            frontWall.position.set(0, cutH / 2, rl / 2 - t / 2);
            dioramaGroup.add(frontWall);

            const rightWall = new THREE.Mesh(new THREE.BoxGeometry(t, cutH, rl - t * 2), rWallMat);
            rightWall.position.set(rw / 2 - t / 2, cutH / 2, 0);
            dioramaGroup.add(rightWall);

            // Warm Interior Point Light
            const warmLight = new THREE.PointLight(0xFFE0B2, 1.35, Math.max(rw, rl) * 2.5);
            warmLight.position.set(0, fullH - 0.35, 0);
            warmLight.castShadow = true;
            dioramaGroup.add(warmLight);

            // Furnishing
            const furn = createFurnitureForRoom(room, true);
            dioramaGroup.add(furn);

            // Frame Diorama Camera cleanly
            const span = Math.max(rw, rl, 3.6);
            camera3.position.set(span * 1.25, span * 0.92 + 0.8, span * 1.35);
            controls3.target.set(0, 0.85, 0);
            controls3.update();

            // Update Overlay Card
            document.getElementById('dio-room-name').innerText = `${{room.name}} • ${{floorShort(room.floor || 1)}}`;
            const vInfo = vastuData[room.name] || {{ score: room.vastu_score || 95 }};
            document.getElementById('dio-vastu-score').innerText = `🧭 ${{vInfo.score}}/100`;
            const wFt = (rw * 3.28084).toFixed(1);
            const lFt = (rl * 3.28084).toFixed(1);
            document.getElementById('dio-dims').innerText = `${{wFt}}' × ${{lFt}}'`;
            document.getElementById('dio-theme').innerText = styleName.split('&')[0].trim();
            document.getElementById('dio-cost').innerText = spec && spec.formatted_cost ? spec.formatted_cost : '₹ 2.40 Lakhs';
        }}

        // ----------------------------------------------------
        // 6. UNIFIED SYNCHRONIZATION DISPATCHER
        // ----------------------------------------------------
        function pickDefaultRoomForFloor(fLevel) {{
            const fRooms = (floorplan.rooms || []).filter(r => (r.floor || 1) === fLevel);
            if (!fRooms.length) return (floorplan.rooms || [])[0] || null;
            return (
                fRooms.find(r => r.name.toLowerCase().includes('master')) ||
                fRooms.find(r => r.name.toLowerCase().includes('living')) ||
                fRooms.find(r => r.name.toLowerCase().includes('gym')) ||
                fRooms.find(r => !r.name.toLowerCase().includes('stair')) ||
                fRooms[0]
            );
        }}

        function setFloorView(fVal) {{
            activeFloorFilter = fVal;
            active2DFloor = fVal === 'all' ? 1 : fVal;
            setupFloorPills();

            const defRoom = pickDefaultRoomForFloor(active2DFloor);
            selectedRoomId = defRoom ? defRoom.id : null;

            renderCadSvg(active2DFloor);
            updateFloorIsolation();

            if (defRoom) {{
                // Highlight selected room gently without zooming away from floor overview
                roomMeta2.forEach((meta, id) => {{
                    const isSel = id === defRoom.id;
                    meta.glowPlate.visible = isSel;
                    meta.hlBox.visible = isSel;
                }});
                buildRoomDiorama(defRoom);
            }}
        }}

        function selectRoom(roomId) {{
            const room = (floorplan.rooms || []).find(r => r.id === roomId);
            if (!room) return;
            selectedRoomId = roomId;

            const rFloor = room.floor || 1;
            if (activeFloorFilter !== 'all' && activeFloorFilter !== rFloor) {{
                activeFloorFilter = rFloor;
                active2DFloor = rFloor;
                setupFloorPills();
                updateFloorIsolation();
            }} else if (activeFloorFilter === 'all' && active2DFloor !== rFloor) {{
                active2DFloor = rFloor;
            }}

            renderCadSvg(active2DFloor);
            highlightRoomInWindow2(roomId);
            buildRoomDiorama(room);
        }}

        // ----------------------------------------------------
        // 7. BEGINNER CAMERA BUTTONS, SOLAR PATH & WASD
        // ----------------------------------------------------
        let autoRotate = false;

        document.getElementById('btn-rot-left').addEventListener('click', () => {{
            const offset = camera2.position.clone().sub(controls2.target);
            offset.applyAxisAngle(new THREE.Vector3(0, 1, 0), 0.35);
            camera2.position.copy(controls2.target).add(offset);
            controls2.update();
        }});
        document.getElementById('btn-rot-right').addEventListener('click', () => {{
            const offset = camera2.position.clone().sub(controls2.target);
            offset.applyAxisAngle(new THREE.Vector3(0, 1, 0), -0.35);
            camera2.position.copy(controls2.target).add(offset);
            controls2.update();
        }});
        document.getElementById('btn-zoom-in').addEventListener('click', () => {{
            const offset = camera2.position.clone().sub(controls2.target).multiplyScalar(0.82);
            camera2.position.copy(controls2.target).add(offset);
            controls2.update();
        }});
        document.getElementById('btn-zoom-out').addEventListener('click', () => {{
            const offset = camera2.position.clone().sub(controls2.target).multiplyScalar(1.22);
            camera2.position.copy(controls2.target).add(offset);
            controls2.update();
        }});
        document.getElementById('btn-top-down').addEventListener('click', () => {{
            const yOff = activeFloorFilter === 'all' ? (numFloors * FLOOR_H) * 0.4 : 0;
            cam2Anim = {{
                startPos: camera2.position.clone(),
                endPos: new THREE.Vector3(plotW / 2, yOff + Math.max(plotW, plotL) * 1.45, plotL / 2 + 0.01),
                startTgt: controls2.target.clone(),
                endTgt: new THREE.Vector3(plotW / 2, yOff, plotL / 2),
                t: 0
            }};
        }});
        document.getElementById('btn-auto-rot').addEventListener('click', (e) => {{
            autoRotate = !autoRotate;
            controls2.autoRotate = autoRotate;
            controls2.autoRotateSpeed = 1.6;
            controls3.autoRotate = autoRotate;
            controls3.autoRotateSpeed = 1.2;
            e.target.classList.toggle('active', autoRotate);
        }});
        document.getElementById('btn-reset-view').addEventListener('click', () => {{
            updateFloorIsolation();
            if (selectedRoomId) {{
                const r = (floorplan.rooms || []).find(rm => rm.id === selectedRoomId);
                if (r) buildRoomDiorama(r);
            }}
        }});

        // WASD Keyboard Pan
        window.addEventListener('keydown', (e) => {{
            const step = 0.7;
            const fwd = new THREE.Vector3();
            camera2.getWorldDirection(fwd);
            fwd.y = 0;
            fwd.normalize();
            const right = new THREE.Vector3().crossVectors(fwd, new THREE.Vector3(0, 1, 0)).normalize();

            const k = e.key.toLowerCase();
            const delta = new THREE.Vector3();
            if (k === 'w') delta.addScaledVector(fwd, step);
            else if (k === 's') delta.addScaledVector(fwd, -step);
            else if (k === 'a') delta.addScaledVector(right, -step);
            else if (k === 'd') delta.addScaledVector(right, step);
            else return;

            camera2.position.add(delta);
            controls2.target.add(delta);
            controls2.update();
        }});

        // Solar Path
        function updateSunPosition(hour) {{
            const rad = ((hour - 6) / 12) * Math.PI;
            sunLight2.position.set(Math.cos(rad) * 26 + plotW / 2, Math.sin(rad) * 24 + 5, -10 + plotL / 2);
            const hInt = Math.floor(hour);
            const mInt = Math.round((hour - hInt) * 60);
            const ampm = hInt >= 12 ? 'PM' : 'AM';
            const hDisp = hInt > 12 ? hInt - 12 : (hInt === 0 ? 12 : hInt);
            document.getElementById('solar-time-label').innerText = `${{hDisp}}:${{mInt.toString().padStart(2, '0')}} ${{ampm}}`;
        }}
        document.getElementById('solar-slider').addEventListener('input', (e) => updateSunPosition(parseFloat(e.target.value)));

        // Resize Handler for Both Viewports
        window.addEventListener('resize', () => {{
            if (floorContainer.clientWidth > 0 && floorContainer.clientHeight > 0) {{
                camera2.aspect = floorContainer.clientWidth / floorContainer.clientHeight;
                camera2.updateProjectionMatrix();
                renderer2.setSize(floorContainer.clientWidth, floorContainer.clientHeight);
            }}
            if (roomContainer.clientWidth > 0 && roomContainer.clientHeight > 0) {{
                camera3.aspect = roomContainer.clientWidth / roomContainer.clientHeight;
                camera3.updateProjectionMatrix();
                renderer3.setSize(roomContainer.clientWidth, roomContainer.clientHeight);
            }}
        }});

        // ----------------------------------------------------
        // 8. INITIALIZE & ANIMATE (60 FPS)
        // ----------------------------------------------------
        buildFloorModel();
        updateSunPosition(11.0);
        setFloorView(1);
        camera2.position.copy(defaultPos2);
        controls2.target.copy(defaultTarget2);
        controls2.update();

        function animate() {{
            requestAnimationFrame(animate);
            if (cam2Anim) {{
                cam2Anim.t += 0.055;
                const ease = 1 - Math.pow(1 - Math.min(cam2Anim.t, 1), 3);
                camera2.position.lerpVectors(cam2Anim.startPos, cam2Anim.endPos, ease);
                controls2.target.lerpVectors(cam2Anim.startTgt, cam2Anim.endTgt, ease);
                if (cam2Anim.t >= 1) cam2Anim = null;
            }}
            controls2.update();
            controls3.update();
            renderer2.render(scene2, camera2);
            renderer3.render(scene3, camera3);
        }}
        animate();
    </script>
</body>
</html>
"""
    components.html(html_content, height=height, scrolling=False)
