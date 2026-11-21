"""
viewer_3d.py
Synchronized Split 2D Blueprint + 3D WebGL Studio for Vastu Architect AI.
Renders an interactive Two-Stage Workspace:
- Left: Interactive 2D CAD SVG Blueprint with real-time room highlight and click events.
- Right: Three.js WebGL 3D Studio with smooth camera fly-to animation, style-driven materials,
  enriched room furniture, solar path shadows, and floating Room Interior & Vastu Card.
Strict 5-Token Color Palette:
  #090B0E, #F4F2ED, #8E95A2, #D96B27, #E5A93C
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
    height: int = 720
):
    """
    Renders the synchronized split 2D CAD blueprint and 3D WebGL studio embedded in Streamlit.
    Features:
    - Real-time zero-flicker 2D-to-3D interaction inside a single unified component
    - Crisp 2D CAD SVG blueprint with walls, doors, windows, room dimensions, Vastu zones
    - Interactive room hovering and clicking with smooth 0.7s camera fly-to animation
    - Style-driven 3D materials (Neo-Vedic, Minimalist, Contemporary Indian, Japandi)
    - Enriched procedural furniture (rugs, TV panels, pendants, kitchen counters, beds, wardrobes, mandir)
    - Floating Room Interior & Vastu Card with materials, lighting, furniture, and 'Reset View' button
    - Dynamic solar path slider with soft shadow casting
    """
    fp_dict = json.loads(floor_plan.model_dump_json())

    # Ensure interior plan exists
    if interior_plan is None:
        style_name = getattr(floor_plan.plot, "interior_style", DEFAULT_STYLE)
        interior_plan = generate_interior_plan(floor_plan, style_name=style_name)

    interior_dict = json.loads(interior_plan.model_dump_json())

    # Build room lookup map for Vastu audit items
    vastu_map = {}
    for item in getattr(floor_plan, "vastu_audit", []):
        z_name = getattr(item.assigned_zone, "value", str(item.assigned_zone))
        vastu_map[item.room_name] = {
            "zone": z_name,
            "score": item.score,
            "status": item.status,
            "remedy": item.remedy or "Naturally optimal Vedic alignment."
        }

    # Encode GLB file if present
    glb_b64 = ""
    if glb_path and os.path.exists(glb_path):
        try:
            with open(glb_path, "rb") as f:
                glb_b64 = base64.b64encode(f.read()).decode("utf-8")
        except Exception:
            glb_b64 = ""

    fp_json_str = json.dumps(fp_dict)
    interior_json_str = json.dumps(interior_dict)
    vastu_json_str = json.dumps(vastu_map)

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Vastu Architect AI - Synchronized 2D/3D Studio</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@500;600;700&family=Syne:wght@700;800&display=swap" rel="stylesheet">
    
    <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/loaders/GLTFLoader.js"></script>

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

        #stage-wrapper {{
            display: flex;
            width: 100%;
            height: 100%;
            position: relative;
            background: #090B0E;
            border: 1px solid rgba(244, 242, 237, 0.12);
            border-radius: 14px;
            overflow: hidden;
            box-shadow: 0 16px 40px rgba(0, 0, 0, 0.7);
        }}

        /* LEFT PANEL: Interactive 2D CAD Blueprint */
        #panel-2d {{
            width: 38%;
            min-width: 320px;
            max-width: 480px;
            height: 100%;
            background: rgba(9, 11, 14, 0.96);
            border-right: 1px solid rgba(244, 242, 237, 0.12);
            display: flex;
            flex-direction: column;
            position: relative;
            z-index: 5;
            transition: all 0.3s cubic-bezier(0.22, 1, 0.36, 1);
        }}

        .cad-header {{
            padding: 12px 16px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            border-bottom: 1px solid rgba(244, 242, 237, 0.08);
            background: rgba(244, 242, 237, 0.02);
        }}

        .cad-title-wrap {{
            display: flex;
            align-items: center;
            gap: 8px;
        }}

        .cad-title {{
            font-family: 'Syne', sans-serif;
            font-size: 0.82rem;
            font-weight: 800;
            color: #F4F2ED;
            letter-spacing: 0.08em;
            text-transform: uppercase;
        }}

        .cad-badge {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.62rem;
            font-weight: 600;
            background: rgba(229, 169, 60, 0.15);
            color: #E5A93C;
            border: 1px solid rgba(229, 169, 60, 0.3);
            border-radius: 4px;
            padding: 2px 6px;
        }}

        .cad-floor-tabs {{
            display: flex;
            gap: 4px;
            background: rgba(9, 11, 14, 0.8);
            padding: 3px;
            border-radius: 8px;
            border: 1px solid rgba(244, 242, 237, 0.1);
        }}

        .cad-floor-btn {{
            background: transparent;
            border: none;
            color: #8E95A2;
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.68rem;
            font-weight: 600;
            padding: 3px 8px;
            border-radius: 5px;
            cursor: pointer;
            transition: all 0.2s cubic-bezier(0.22, 1, 0.36, 1);
        }}

        .cad-floor-btn:hover {{
            color: #F4F2ED;
            background: rgba(244, 242, 237, 0.06);
        }}

        .cad-floor-btn.active {{
            background: #D96B27;
            color: #F4F2ED;
            box-shadow: 0 1px 6px rgba(217, 107, 39, 0.5);
        }}

        #svg-container {{
            flex: 1;
            width: 100%;
            height: 100%;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 12px;
            position: relative;
            overflow: hidden;
            background: 
                radial-gradient(circle at 1px 1px, rgba(244, 242, 237, 0.04) 1px, transparent 0);
            background-size: 16px 16px;
        }}

        svg {{
            width: 100%;
            height: 100%;
            max-height: 100%;
            filter: drop-shadow(0 4px 12px rgba(0, 0, 0, 0.6));
        }}

        /* 2D SVG Room Polygons */
        .svg-room-polygon {{
            cursor: pointer;
            transition: all 0.25s cubic-bezier(0.22, 1, 0.36, 1);
        }}

        .svg-room-polygon:hover {{
            stroke: #D96B27 !important;
            stroke-width: 0.18 !important;
            filter: drop-shadow(0 0 6px rgba(217, 107, 39, 0.7));
        }}

        .svg-room-polygon.selected {{
            stroke: #E5A93C !important;
            stroke-width: 0.24 !important;
            filter: drop-shadow(0 0 10px rgba(229, 169, 60, 0.9));
        }}

        .svg-room-text {{
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-weight: 700;
            fill: #F4F2ED;
            pointer-events: none;
            text-anchor: middle;
            dominant-baseline: middle;
            letter-spacing: 0.01em;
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

        .cad-footer {{
            padding: 8px 14px;
            border-top: 1px solid rgba(244, 242, 237, 0.08);
            background: rgba(9, 11, 14, 0.8);
            display: flex;
            align-items: center;
            justify-content: space-between;
        }}

        .cad-tip {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.64rem;
            color: #8E95A2;
            display: flex;
            align-items: center;
            gap: 5px;
        }}

        .cad-tip span {{
            color: #E5A93C;
        }}

        /* RIGHT PANEL: Three.js 3D Viewport */
        #canvas-container {{
            flex: 1;
            height: 100%;
            position: relative;
            background: radial-gradient(circle at 60% 40%, #151921 0%, #090B0E 80%);
            overflow: hidden;
        }}

        /* Floating Glassmorphic HUD Header Controls */
        .hud-top {{
            position: absolute;
            top: 14px;
            left: 14px;
            right: 14px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            pointer-events: none;
            z-index: 10;
        }}

        .hud-group {{
            display: flex;
            gap: 6px;
            background: rgba(9, 11, 14, 0.88);
            border: 1px solid rgba(244, 242, 237, 0.12);
            border-radius: 10px;
            padding: 4px;
            backdrop-filter: blur(16px);
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.6);
            pointer-events: auto;
        }}

        .hud-btn {{
            background: transparent;
            border: none;
            color: #8E95A2;
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 0.74rem;
            font-weight: 600;
            padding: 6px 11px;
            border-radius: 6px;
            cursor: pointer;
            transition: all 0.2s cubic-bezier(0.22, 1, 0.36, 1);
        }}

        .hud-btn:hover {{
            color: #F4F2ED;
            background: rgba(244, 242, 237, 0.08);
        }}

        .hud-btn.active {{
            background: #D96B27;
            color: #F4F2ED;
            box-shadow: 0 2px 10px rgba(217, 107, 39, 0.45);
        }}

        /* HUD Bottom Bar: Sun Slider & Reset Camera */
        .hud-bottom {{
            position: absolute;
            bottom: 14px;
            left: 14px;
            right: 14px;
            display: flex;
            justify-content: space-between;
            align-items: flex-end;
            pointer-events: none;
            z-index: 10;
        }}

        .solar-slider-wrap {{
            display: flex;
            align-items: center;
            gap: 8px;
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.72rem;
            color: #8E95A2;
        }}

        input[type=range] {{
            -webkit-appearance: none;
            width: 120px;
            background: rgba(244, 242, 237, 0.15);
            height: 4px;
            border-radius: 2px;
            outline: none;
        }}

        input[type=range]::-webkit-slider-thumb {{
            -webkit-appearance: none;
            width: 14px;
            height: 14px;
            border-radius: 50%;
            background: #E5A93C;
            cursor: pointer;
            box-shadow: 0 0 10px #E5A93C;
        }}

        /* FLOATING ROOM INTERIOR & VASTU CARD */
        #room-interior-card {{
            display: none;
            position: absolute;
            top: 60px;
            right: 14px;
            width: 320px;
            background: rgba(9, 11, 14, 0.94);
            border: 1px solid rgba(229, 169, 60, 0.4);
            border-radius: 12px;
            padding: 14px 16px;
            backdrop-filter: blur(24px);
            box-shadow: 0 16px 48px rgba(0, 0, 0, 0.85), 0 0 24px rgba(229, 169, 60, 0.2);
            pointer-events: auto;
            z-index: 20;
            transition: transform 0.25s cubic-bezier(0.22, 1, 0.36, 1);
            max-height: calc(100% - 130px);
            overflow-y: auto;
        }}

        .card-top {{
            display: flex;
            align-items: flex-start;
            justify-content: space-between;
            margin-bottom: 6px;
        }}

        .card-title {{
            font-family: 'Syne', sans-serif;
            font-size: 1.05rem;
            font-weight: 800;
            color: #F4F2ED;
        }}

        .card-close-btn {{
            background: transparent;
            border: none;
            color: #8E95A2;
            cursor: pointer;
            font-size: 1rem;
            line-height: 1;
            padding: 2px;
        }}

        .card-close-btn:hover {{
            color: #F4F2ED;
        }}

        .card-vastu-badge {{
            display: inline-flex;
            align-items: center;
            gap: 6px;
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.68rem;
            font-weight: 600;
            padding: 3px 8px;
            border-radius: 4px;
            background: rgba(229, 169, 60, 0.15);
            color: #E5A93C;
            border: 1px solid rgba(229, 169, 60, 0.3);
            margin-bottom: 10px;
        }}

        .card-style-pill {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.65rem;
            color: #D96B27;
            background: rgba(217, 107, 39, 0.12);
            border: 1px solid rgba(217, 107, 39, 0.3);
            border-radius: 4px;
            padding: 2px 6px;
            margin-bottom: 10px;
            display: inline-block;
        }}

        .card-section {{
            margin-bottom: 10px;
            padding-bottom: 8px;
            border-bottom: 1px solid rgba(244, 242, 237, 0.08);
        }}

        .card-section-label {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.65rem;
            font-weight: 600;
            color: #8E95A2;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-bottom: 4px;
        }}

        .card-swatch-row {{
            display: flex;
            align-items: center;
            gap: 8px;
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 0.75rem;
            color: #F4F2ED;
        }}

        .card-swatch {{
            width: 14px;
            height: 14px;
            border-radius: 3px;
            border: 1px solid rgba(244, 242, 237, 0.2);
            flex-shrink: 0;
        }}

        .card-furn-list {{
            list-style: none;
            padding: 0;
            margin: 0;
            display: flex;
            flex-direction: column;
            gap: 4px;
        }}

        .card-furn-item {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.68rem;
            color: #F4F2ED;
            background: rgba(244, 242, 237, 0.04);
            padding: 3px 6px;
            border-radius: 4px;
            display: flex;
            justify-content: space-between;
        }}

        .card-furn-dim {{
            color: #8E95A2;
        }}

        .card-cost-row {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-top: 8px;
            margin-bottom: 12px;
            font-family: 'JetBrains Mono', monospace;
        }}

        .card-cost-val {{
            font-size: 0.95rem;
            font-weight: 700;
            color: #E5A93C;
        }}

        .card-reset-btn {{
            width: 100%;
            background: #D96B27;
            border: none;
            color: #F4F2ED;
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 0.78rem;
            font-weight: 700;
            padding: 8px;
            border-radius: 6px;
            cursor: pointer;
            box-shadow: 0 4px 14px rgba(217, 107, 39, 0.4);
            transition: all 0.2s cubic-bezier(0.22, 1, 0.36, 1);
        }}

        .card-reset-btn:hover {{
            background: #E5A93C;
            color: #090B0E;
            box-shadow: 0 4px 18px rgba(229, 169, 60, 0.5);
        }}

        /* Scrollbar */
        ::-webkit-scrollbar {{
            width: 4px;
        }}
        ::-webkit-scrollbar-track {{
            background: transparent;
        }}
        ::-webkit-scrollbar-thumb {{
            background: rgba(244, 242, 237, 0.15);
            border-radius: 2px;
        }}
    </style>
</head>
<body>
    <div id="stage-wrapper">
        <!-- LEFT: Interactive 2D CAD Blueprint -->
        <div id="panel-2d">
            <div class="cad-header">
                <div class="cad-title-wrap">
                    <span class="cad-title">📐 CAD Floorplan</span>
                    <span class="cad-badge" id="cad-style-badge">Neo-Vedic</span>
                </div>
                <div class="cad-floor-tabs" id="cad-floor-tabs">
                    <!-- Populated dynamically -->
                </div>
            </div>

            <div id="svg-container">
                <svg id="cad-svg" viewBox="0 0 100 100" preserveAspectRatio="xMidYMid meet">
                    <!-- Dynamic architectural SVG contents -->
                </svg>
            </div>

            <div class="cad-footer">
                <div class="cad-tip">
                    <span>💡</span> Click room to fly 3D camera
                </div>
                <div style="font-family:'JetBrains Mono', monospace; font-size: 0.65rem; color: #E5A93C;">
                    N ↑ 0°
                </div>
            </div>
        </div>

        <!-- RIGHT: Interactive 3D WebGL Viewport -->
        <div id="canvas-container">
            <!-- HUD Top Controls -->
            <div class="hud-top">
                <div class="hud-group" id="view-mode-group">
                    <button class="hud-btn active" data-mode="cutaway">Dollhouse Cutaway</button>
                    <button class="hud-btn" data-mode="exterior">Full Exterior</button>
                    <button class="hud-btn" data-mode="exploded">Exploded</button>
                    <button class="hud-btn" data-mode="wireframe">Wireframe</button>
                </div>

                <div class="hud-group" id="model-source-group" style="display: {'flex' if glb_b64 else 'none'};">
                    <button class="hud-btn active" data-src="cad">Procedural 3D</button>
                    <button class="hud-btn" data-src="glb">Blender GLB</button>
                </div>
            </div>

            <!-- HUD Bottom Controls -->
            <div class="hud-bottom">
                <div class="hud-group solar-slider-wrap">
                    <span>☀️ Sun Path:</span>
                    <input type="range" id="solar-slider" min="6" max="18" step="0.25" value="11">
                    <span id="solar-time-label" style="min-width: 45px;">11:00 AM</span>
                </div>

                <div class="hud-group">
                    <button class="hud-btn" id="btn-reset-view">↺ Reset 3D View</button>
                </div>
            </div>

            <!-- FLOATING ROOM INTERIOR & VASTU CARD -->
            <div id="room-interior-card">
                <div class="card-top">
                    <div class="card-title" id="card-room-name">Master Bedroom</div>
                    <button class="card-close-btn" id="card-close-btn">&times;</button>
                </div>
                <div class="card-vastu-badge" id="card-vastu-badge">
                    <span>🧭</span> Nairutya (Earth) • 95/100
                </div>
                <div class="card-style-pill" id="card-style-pill">
                    🎨 Neo-Vedic Teak & Brass
                </div>

                <div class="card-section">
                    <div class="card-section-label">Wall & Ceiling Finish</div>
                    <div class="card-swatch-row">
                        <div class="card-swatch" id="card-wall-swatch" style="background: #FAF8F5;"></div>
                        <span id="card-wall-text">Warm Lime-wash</span>
                    </div>
                </div>

                <div class="card-section">
                    <div class="card-section-label">Flooring Material</div>
                    <div class="card-swatch-row">
                        <div class="card-swatch" id="card-floor-swatch" style="background: #E8DFD1;"></div>
                        <span id="card-floor-text">Italian Travertine Porcelain</span>
                    </div>
                </div>

                <div class="card-section">
                    <div class="card-section-label">Lighting Plan</div>
                    <div style="font-family:'Plus Jakarta Sans',sans-serif; font-size:0.72rem; color:#8E95A2; line-height:1.4;" id="card-lighting-text">
                        3000K warm diffused cove LED & brass reading sconces
                    </div>
                </div>

                <div class="card-section">
                    <div class="card-section-label">Furniture Checklist</div>
                    <ul class="card-furn-list" id="card-furn-list">
                        <!-- Populated dynamically -->
                    </ul>
                </div>

                <div class="card-cost-row">
                    <span style="font-size: 0.72rem; color: #8E95A2;">Est. Interior Budget</span>
                    <span class="card-cost-val" id="card-cost-val">₹ 2.85 Lakhs</span>
                </div>

                <button class="card-reset-btn" id="card-reset-cam-btn">↺ Reset to Full House View</button>
            </div>
        </div>
    </div>

    <script>
        // DATA INJECTION
        const floorplan = {fp_json_str};
        const interiorData = {interior_json_str};
        const vastuData = {vastu_json_str};
        const glbBase64 = "{glb_b64}";

        const numFloors = floorplan.num_floors || (floorplan.plot ? floorplan.plot.floors : 1) || 1;
        let currentFloor = 1;
        let selectedRoomId = null;

        // Styling Theme Tokens
        const themeMaterials = interiorData.theme_materials || {{}};
        const styleName = interiorData.style_name || "Neo-Vedic Teak & Brass";

        // Update badges
        const styleBadge = document.getElementById('cad-style-badge');
        if (styleBadge) styleBadge.innerText = styleName.split(' ')[0] || "Design";

        // ----------------------------------------------------
        // 1. SETUP INTERACTIVE 2D CAD SVG BLUEPRINT
        // ----------------------------------------------------
        function setupCadFloorTabs() {{
            const tabsWrap = document.getElementById('cad-floor-tabs');
            tabsWrap.innerHTML = '';
            for (let f = 1; f <= numFloors; f++) {{
                const btn = document.createElement('button');
                btn.className = 'cad-floor-btn' + (f === currentFloor ? ' active' : '');
                btn.innerText = numFloors === 1 ? 'Plan' : (f === 1 ? 'GF' : (f === 2 ? 'F1' : 'F' + f));
                btn.addEventListener('click', () => {{
                    switchFloor(f);
                }});
                tabsWrap.appendChild(btn);
            }}
        }}

        function renderCadSvg(floorLevel) {{
            const svg = document.getElementById('cad-svg');
            svg.innerHTML = '';

            // Compute plot bounds in meters
            const plotW = floorplan.plot ? (floorplan.plot.unit === 'feet' ? floorplan.plot.plot_width * 0.3048 : floorplan.plot.plot_width) : 12;
            const plotL = floorplan.plot ? (floorplan.plot.unit === 'feet' ? floorplan.plot.plot_length * 0.3048 : floorplan.plot.plot_length) : 18;

            const pad = 1.2;
            const vbW = plotW + pad * 2;
            const vbH = plotL + pad * 2;
            svg.setAttribute('viewBox', `0 0 ${{vbW}} ${{vbH}}`);

            // Background plot boundary
            const rectPlot = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
            rectPlot.setAttribute('x', pad);
            rectPlot.setAttribute('y', pad);
            rectPlot.setAttribute('width', plotW);
            rectPlot.setAttribute('height', plotL);
            rectPlot.setAttribute('fill', 'rgba(244, 242, 237, 0.02)');
            rectPlot.setAttribute('stroke', 'rgba(244, 242, 237, 0.15)');
            rectPlot.setAttribute('stroke-dasharray', '0.4 0.2');
            rectPlot.setAttribute('stroke-width', '0.08');
            svg.appendChild(rectPlot);

            // Filter rooms for active floor
            const rooms = (floorplan.rooms || []).filter(r => (r.floor || 1) === floorLevel);
            
            // Map Vastu zone colors
            function getVastuFill(zone, roomType, roomName) {{
                const rN = (roomName || '').toLowerCase();
                const rT = (roomType || '').toLowerCase();
                if (rN.includes('pool') || rT.includes('pool')) return 'rgba(56, 189, 248, 0.22)';
                if (rN.includes('theater') || rT.includes('theater')) return 'rgba(217, 107, 39, 0.20)';
                const z = (zone || '').toUpperCase();
                if (z.includes('NORTH_EAST') || z.includes('ISHANYA') || z.includes('NORTH')) return 'rgba(74, 144, 226, 0.09)';
                if (z.includes('SOUTH_EAST') || z.includes('AGNEYA')) return 'rgba(217, 107, 39, 0.12)';
                if (z.includes('SOUTH_WEST') || z.includes('NAIRUTYA') || z.includes('SOUTH')) return 'rgba(122, 74, 36, 0.12)';
                if (z.includes('NORTH_WEST') || z.includes('VAYAVYA') || z.includes('WEST')) return 'rgba(142, 149, 162, 0.09)';
                return 'rgba(229, 169, 60, 0.10)'; // Brahmasthan / Center
            }}

            // Draw Rooms
            rooms.forEach(r => {{
                const rx = r.x + pad;
                const ry = (plotL - (r.y + r.length)) + pad; // flip Y for CAD standard
                const rw = r.width;
                const rl = r.length;

                const poly = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
                poly.setAttribute('id', 'svg-room-' + r.id);
                poly.setAttribute('class', 'svg-room-polygon' + (selectedRoomId === r.id ? ' selected' : ''));
                poly.setAttribute('x', rx);
                poly.setAttribute('y', ry);
                poly.setAttribute('width', rw);
                poly.setAttribute('height', rl);
                poly.setAttribute('rx', '0.12');
                poly.setAttribute('fill', getVastuFill(r.zone, r.room_type, r.name));
                poly.setAttribute('stroke', selectedRoomId === r.id ? '#E5A93C' : 'rgba(244, 242, 237, 0.22)');
                poly.setAttribute('stroke-width', selectedRoomId === r.id ? '0.24' : '0.12');

                poly.addEventListener('click', (e) => {{
                    e.stopPropagation();
                    selectRoom(r.id, '2d');
                }});

                poly.addEventListener('mouseenter', () => {{
                    if (selectedRoomId !== r.id) {{
                        poly.setAttribute('stroke', '#D96B27');
                        poly.setAttribute('stroke-width', '0.18');
                    }}
                }});

                poly.addEventListener('mouseleave', () => {{
                    if (selectedRoomId !== r.id) {{
                        poly.setAttribute('stroke', 'rgba(244, 242, 237, 0.22)');
                        poly.setAttribute('stroke-width', '0.12');
                    }}
                }});

                svg.appendChild(poly);

                // Proportional CAD Text Sizing
                const cx = rx + rw / 2;
                const cy = ry + rl / 2;

                const titleSize = Math.max(0.24, Math.min(rw * 0.14, rl * 0.14, 0.55));
                const dimSize = titleSize * 0.72;
                const vastuSize = titleSize * 0.65;

                // Name abbreviation for narrow rooms to guarantee zero overflow
                let displayName = r.name;
                if (rw < 3.2) {{
                    displayName = displayName
                        .replace('Master Bedroom', 'Master Bed')
                        .replace('Bedroom', 'Bed')
                        .replace('Car Parking / Porch', 'Parking')
                        .replace('Bathroom/WC', 'Bath/WC')
                        .replace('Living Room', 'Living');
                }}

                const txtName = document.createElementNS('http://www.w3.org/2000/svg', 'text');
                txtName.setAttribute('x', cx);
                txtName.setAttribute('y', rl >= 2.0 ? (cy - titleSize * 0.85) : (cy - titleSize * 0.5));
                txtName.setAttribute('font-size', titleSize.toFixed(3));
                txtName.setAttribute('class', 'svg-room-text');
                txtName.textContent = displayName;
                svg.appendChild(txtName);

                // Room Dimensions in feet
                const wFt = (rw * 3.28084).toFixed(1);
                const lFt = (rl * 3.28084).toFixed(1);
                const txtDim = document.createElementNS('http://www.w3.org/2000/svg', 'text');
                txtDim.setAttribute('x', cx);
                txtDim.setAttribute('y', rl >= 2.0 ? (cy + titleSize * 0.25) : (cy + titleSize * 0.6));
                txtDim.setAttribute('font-size', dimSize.toFixed(3));
                txtDim.setAttribute('class', 'svg-room-dim');
                txtDim.textContent = `${{wFt}}' × ${{lFt}}'`;
                svg.appendChild(txtDim);

                // Vastu Tag (rendered when vertical room depth allows clean fit)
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

                // Amenity CAD Accents: Swimming Pool Waves or Theater Screen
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
                        wave.setAttribute('stroke-linecap', 'round');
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

            // Draw Doors on this floor
            const doors = (floorplan.doors || []).filter(d => (d.floor || 1) === floorLevel);
            doors.forEach(d => {{
                const dx = d.x + pad;
                const dy = (plotL - d.y) + pad;
                const arc = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
                arc.setAttribute('cx', dx);
                arc.setAttribute('cy', dy);
                const dRadius = Math.max(0.40, Math.min((d.width || 0.9) * 0.65, 0.70));
                arc.setAttribute('r', dRadius);
                arc.setAttribute('fill', 'none');
                arc.setAttribute('stroke', '#D96B27');
                arc.setAttribute('stroke-width', '0.10');
                svg.appendChild(arc);
            }});

            // Draw Windows on this floor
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
        }}

        function updateSvgSelection() {{
            const polys = document.querySelectorAll('.svg-room-polygon');
            polys.forEach(p => {{
                const id = p.getAttribute('id').replace('svg-room-', '');
                if (id === selectedRoomId) {{
                    p.classList.add('selected');
                    p.setAttribute('stroke', '#E5A93C');
                    p.setAttribute('stroke-width', '0.24');
                }} else {{
                    p.classList.remove('selected');
                    p.setAttribute('stroke', 'rgba(244, 242, 237, 0.22)');
                    p.setAttribute('stroke-width', '0.12');
                }}
            }});
        }}

        // ----------------------------------------------------
        // 2. THREE.JS 3D WEBGL STUDIO SETUP
        // ----------------------------------------------------
        const container = document.getElementById('canvas-container');
        const scene = new THREE.Scene();
        scene.background = new THREE.Color(0x090B0E);
        scene.fog = new THREE.FogExp2(0x090B0E, 0.015);

        const camera = new THREE.PerspectiveCamera(42, container.clientWidth / container.clientHeight, 0.1, 1000);
        const renderer = new THREE.WebGLRenderer({{ antialias: true, alpha: false, powerPreference: "high-performance" }});
        renderer.setSize(container.clientWidth, container.clientHeight);
        renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
        renderer.shadowMap.enabled = true;
        renderer.shadowMap.type = THREE.PCFSoftShadowMap;
        renderer.toneMapping = THREE.ACESFilmicToneMapping;
        renderer.toneMappingExposure = 1.15;
        container.appendChild(renderer.domElement);

        const controls = new THREE.OrbitControls(camera, renderer.domElement);
        controls.enableDamping = true;
        controls.dampingFactor = 0.05;
        controls.maxPolarAngle = Math.PI / 2.05;
        controls.minDistance = 4;
        controls.maxDistance = 80;

        // Lighting System
        const ambientLight = new THREE.AmbientLight(0xF4F2ED, 0.55);
        scene.add(ambientLight);

        const hemiLight = new THREE.HemisphereLight(0xF4F2ED, 0x151921, 0.4);
        scene.add(hemiLight);

        const sunLight = new THREE.DirectionalLight(0xFFF2DC, 1.35);
        sunLight.castShadow = true;
        sunLight.shadow.mapSize.width = 2048;
        sunLight.shadow.mapSize.height = 2048;
        sunLight.shadow.bias = -0.0003;
        scene.add(sunLight);

        // Ground Plane Grid
        const gridHelper = new THREE.GridHelper(70, 70, 0xD96B27, 0x22262E);
        gridHelper.position.y = -0.05;
        scene.add(gridHelper);

        // Architectural Groups
        const houseGroup = new THREE.Group();
        scene.add(houseGroup);

        const floorGroups = [];
        for (let i = 0; i < numFloors; i++) {{
            const fg = new THREE.Group();
            fg.userData = {{ floorIndex: i + 1 }};
            houseGroup.add(fg);
            floorGroups.push(fg);
        }}

        // Style-Driven Palette Parsing
        function hexToThreeColor(hexStr, fallbackHex) {{
            try {{
                const clean = (hexStr || '').replace('#', '');
                if (clean.length === 6) return new THREE.Color(parseInt(clean, 16));
            }} catch(e) {{}}
            return new THREE.Color(fallbackHex);
        }}

        const wallColor = hexToThreeColor(themeMaterials.wall_color_hex, 0xFAF8F5);
        const floorColor = hexToThreeColor(themeMaterials.flooring_hex, 0xE8DFD1);
        const woodColor = hexToThreeColor(themeMaterials.wood_hex, 0x7A4A24);
        const metalColor = hexToThreeColor(themeMaterials.metal_hex, 0xE5A93C);
        const fabricColor = hexToThreeColor(themeMaterials.fabric_hex, 0xD96B27);

        // 3D Materials
        const extWallMat = new THREE.MeshStandardMaterial({{
            color: wallColor,
            roughness: 0.85,
            metalness: 0.05
        }});

        const cutawayWallMat = new THREE.MeshStandardMaterial({{
            color: wallColor,
            roughness: 0.82,
            metalness: 0.05
        }});

        const floorSlabMat = new THREE.MeshStandardMaterial({{
            color: floorColor,
            roughness: 0.45,
            metalness: 0.12
        }});

        const woodMat = new THREE.MeshStandardMaterial({{
            color: woodColor,
            roughness: 0.55,
            metalness: 0.08
        }});

        const metalMat = new THREE.MeshStandardMaterial({{
            color: metalColor,
            roughness: 0.32,
            metalness: 0.85
        }});

        const fabricMat = new THREE.MeshStandardMaterial({{
            color: fabricColor,
            roughness: 0.90,
            metalness: 0.02
        }});

        const glassMat = new THREE.MeshPhysicalMaterial({{
            color: 0x90CAF9,
            metalness: 0.1,
            roughness: 0.1,
            transmission: 0.88,
            transparent: true,
            opacity: 0.55
        }});

        const wireframeMat = new THREE.MeshBasicMaterial({{
            color: 0xE5A93C,
            wireframe: true
        }});

        // Selected Room Perimeter Glow
        const selectionBoxGeo = new THREE.BufferGeometry();
        const selectionBoxMat = new THREE.LineBasicMaterial({{ color: 0xE5A93C, linewidth: 3 }});
        const selectionBoxLine = new THREE.LineSegments(selectionBoxGeo, selectionBoxMat);
        selectionBoxLine.visible = false;
        scene.add(selectionBoxLine);

        // Procedural Furniture Helpers
        function createLivingFurniture(room) {{
            const group = new THREE.Group();
            const rw = room.width;
            const rl = room.length;

            // Area Rug
            const rugGeo = new THREE.BoxGeometry(rw * 0.55, 0.02, rl * 0.50);
            const rugMat = new THREE.MeshStandardMaterial({{ color: fabricColor.clone().multiplyScalar(0.75), roughness: 0.95 }});
            const rug = new THREE.Mesh(rugGeo, rugMat);
            rug.position.set(0, 0.01, 0);
            rug.receiveShadow = true;
            group.add(rug);

            // L-Sectional Sofa
            const sofaBaseGeo = new THREE.BoxGeometry(rw * 0.48, 0.35, rl * 0.22);
            const sofa = new THREE.Mesh(sofaBaseGeo, fabricMat);
            sofa.position.set(0, 0.2, rl * 0.15);
            sofa.castShadow = true;
            group.add(sofa);

            const sofaLGeo = new THREE.BoxGeometry(rw * 0.18, 0.35, rl * 0.25);
            const sofaL = new THREE.Mesh(sofaLGeo, fabricMat);
            sofaL.position.set(rw * 0.15, 0.2, -rl * 0.02);
            sofaL.castShadow = true;
            group.add(sofaL);

            // Coffee Table
            const tableGeo = new THREE.BoxGeometry(rw * 0.24, 0.28, rl * 0.16);
            const table = new THREE.Mesh(tableGeo, woodMat);
            table.position.set(0, 0.15, -rl * 0.04);
            table.castShadow = true;
            group.add(table);

            // TV Console & Acoustic Wall Panel
            const tvPanelGeo = new THREE.BoxGeometry(rw * 0.45, 1.4, 0.05);
            const tvPanel = new THREE.Mesh(tvPanelGeo, woodMat);
            tvPanel.position.set(0, 1.0, -rl * 0.42);
            group.add(tvPanel);

            const tvScreenGeo = new THREE.BoxGeometry(rw * 0.32, 0.65, 0.03);
            const tvScreenMat = new THREE.MeshBasicMaterial({{ color: 0x111111 }});
            const tvScreen = new THREE.Mesh(tvScreenGeo, tvScreenMat);
            tvScreen.position.set(0, 1.1, -rl * 0.39);
            group.add(tvScreen);

            return group;
        }}

        function createBedroomFurniture(room) {{
            const group = new THREE.Group();
            const rw = room.width;
            const rl = room.length;

            // Bed Base & Mattress
            const bedGeo = new THREE.BoxGeometry(rw * 0.45, 0.45, rl * 0.55);
            const bed = new THREE.Mesh(bedGeo, fabricMat);
            bed.position.set(0, 0.25, -rl * 0.05);
            bed.castShadow = true;
            group.add(bed);

            // Headboard
            const hbGeo = new THREE.BoxGeometry(rw * 0.52, 1.0, 0.1);
            const hb = new THREE.Mesh(hbGeo, woodMat);
            hb.position.set(0, 0.55, -rl * 0.35);
            group.add(hb);

            // Nightstands
            const nsGeo = new THREE.BoxGeometry(rw * 0.10, 0.35, 0.35);
            const nsLeft = new THREE.Mesh(nsGeo, woodMat);
            nsLeft.position.set(-rw * 0.30, 0.18, -rl * 0.28);
            group.add(nsLeft);

            const nsRight = new THREE.Mesh(nsGeo, woodMat);
            nsRight.position.set(rw * 0.30, 0.18, -rl * 0.28);
            group.add(nsRight);

            // Wardrobe
            const wardGeo = new THREE.BoxGeometry(rw * 0.65, 2.3, 0.55);
            const ward = new THREE.Mesh(wardGeo, woodMat);
            ward.position.set(0, 1.15, rl * 0.38);
            ward.castShadow = true;
            group.add(ward);

            return group;
        }}

        function createKitchenFurniture(room) {{
            const group = new THREE.Group();
            const rw = room.width;
            const rl = room.length;

            // L-Counter Top Slab
            const counterGeo = new THREE.BoxGeometry(rw * 0.75, 0.85, 0.65);
            const counterMat = new THREE.MeshStandardMaterial({{ color: 0x1A1C1E, roughness: 0.25, metalness: 0.3 }});
            const counter = new THREE.Mesh(counterGeo, counterMat);
            counter.position.set(0, 0.45, -rl * 0.32);
            counter.castShadow = true;
            group.add(counter);

            // Return Counter
            const returnGeo = new THREE.BoxGeometry(0.65, 0.85, rl * 0.45);
            const retCounter = new THREE.Mesh(returnGeo, counterMat);
            retCounter.position.set(-rw * 0.35, 0.45, 0);
            group.add(retCounter);

            // Overhead Cabinets
            const ohGeo = new THREE.BoxGeometry(rw * 0.75, 0.75, 0.38);
            const ohCab = new THREE.Mesh(ohGeo, woodMat);
            ohCab.position.set(0, 2.0, -rl * 0.35);
            group.add(ohCab);

            // Stainless Chimney
            const chimGeo = new THREE.BoxGeometry(0.5, 0.5, 0.4);
            const chim = new THREE.Mesh(chimGeo, metalMat);
            chim.position.set(0, 1.8, -rl * 0.32);
            group.add(chim);

            return group;
        }}

        function createDiningFurniture(room) {{
            const group = new THREE.Group();
            const rw = room.width;
            const rl = room.length;

            // Dining Table
            const tableGeo = new THREE.BoxGeometry(rw * 0.45, 0.75, rl * 0.32);
            const table = new THREE.Mesh(tableGeo, woodMat);
            table.position.set(0, 0.38, 0);
            table.castShadow = true;
            group.add(table);

            // Chairs
            const chairGeo = new THREE.BoxGeometry(0.38, 0.42, 0.38);
            for (let i = -1; i <= 1; i += 2) {{
                const c1 = new THREE.Mesh(chairGeo, fabricMat);
                c1.position.set(i * (rw * 0.15), 0.22, -rl * 0.24);
                group.add(c1);

                const c2 = new THREE.Mesh(chairGeo, fabricMat);
                c2.position.set(i * (rw * 0.15), 0.22, rl * 0.24);
                group.add(c2);
            }}

            // Suspended Pendant Bar
            const pendGeo = new THREE.CylinderGeometry(0.04, 0.04, rw * 0.40);
            const pend = new THREE.Mesh(pendGeo, metalMat);
            pend.rotation.z = Math.PI / 2;
            pend.position.set(0, 2.0, 0);
            group.add(pend);

            return group;
        }}

        function createPujaFurniture(room) {{
            const group = new THREE.Group();
            const rw = room.width;
            const rl = room.length;

            // Stepped Mandir Pedestal
            const baseGeo = new THREE.BoxGeometry(rw * 0.55, 0.45, rl * 0.45);
            const base = new THREE.Mesh(baseGeo, woodMat);
            base.position.set(0, 0.23, 0);
            group.add(base);

            // Mandir Back Canopy
            const canGeo = new THREE.BoxGeometry(rw * 0.50, 1.2, 0.08);
            const canopy = new THREE.Mesh(canGeo, woodMat);
            canopy.position.set(0, 0.95, -rl * 0.18);
            group.add(canopy);

            // Golden Idol Silhouette
            const idolGeo = new THREE.ConeGeometry(0.18, 0.4, 16);
            const idol = new THREE.Mesh(idolGeo, metalMat);
            idol.position.set(0, 0.65, 0);
            group.add(idol);

            // Warm Mandir Accent Point Light
            const mandirLight = new THREE.PointLight(0xFFB74D, 0.8, 3.5);
            mandirLight.position.set(0, 1.2, 0);
            group.add(mandirLight);

            return group;
        }}

        function createSwimmingPool(room) {{
            const group = new THREE.Group();
            const rw = room.width;
            const rl = room.length;

            // Coping Deck Border
            const deckGeo = new THREE.BoxGeometry(rw * 0.88, 0.08, rl * 0.82);
            const deckMat = new THREE.MeshStandardMaterial({{ color: 0xD8D4CD, roughness: 0.65 }});
            const deck = new THREE.Mesh(deckGeo, deckMat);
            deck.position.set(0, 0.04, 0);
            deck.receiveShadow = true;
            group.add(deck);

            // Water Basin
            const waterGeo = new THREE.BoxGeometry(rw * 0.72, 0.06, rl * 0.66);
            const waterMat = new THREE.MeshPhysicalMaterial({{
                color: 0x00B4D8,
                roughness: 0.05,
                metalness: 0.1,
                transmission: 0.85,
                transparent: true,
                opacity: 0.78,
                reflectivity: 0.9
            }});
            const water = new THREE.Mesh(waterGeo, waterMat);
            water.position.set(0, 0.07, 0);
            group.add(water);

            // Underwater Cyan Glow
            const poolLight = new THREE.PointLight(0x00E5FF, 1.2, 4.5);
            poolLight.position.set(0, 0.25, 0);
            group.add(poolLight);

            // Stainless Steel Pool Ladder / Rail
            const railGeo = new THREE.CylinderGeometry(0.02, 0.02, 0.55);
            const railMat = new THREE.MeshStandardMaterial({{ color: 0xEEEEEE, metalness: 0.95, roughness: 0.1 }});
            const rail1 = new THREE.Mesh(railGeo, railMat);
            rail1.position.set(-rw * 0.30, 0.28, -rl * 0.28);
            group.add(rail1);

            const rail2 = new THREE.Mesh(railGeo, railMat);
            rail2.position.set(-rw * 0.24, 0.28, -rl * 0.28);
            group.add(rail2);

            return group;
        }}

        function createHomeTheater(room) {{
            const group = new THREE.Group();
            const rw = room.width;
            const rl = room.length;

            // Carpeted Acoustic Floor / Tier 1 Riser
            const riserGeo = new THREE.BoxGeometry(rw * 0.85, 0.22, rl * 0.40);
            const riserMat = new THREE.MeshStandardMaterial({{ color: 0x1A1C23, roughness: 0.95 }});
            const riser = new THREE.Mesh(riserGeo, riserMat);
            riser.position.set(0, 0.11, rl * 0.18);
            riser.receiveShadow = true;
            group.add(riser);

            // Cinema Screen on Front Wall (16:9 Curved Look)
            const screenW = rw * 0.75;
            const screenH = Math.min(1.6, screenW * 0.56);
            const screenFrameGeo = new THREE.BoxGeometry(screenW + 0.1, screenH + 0.1, 0.06);
            const frameMat = new THREE.MeshStandardMaterial({{ color: 0x090B0E, roughness: 0.4 }});
            const screenFrame = new THREE.Mesh(screenFrameGeo, frameMat);
            screenFrame.position.set(0, 1.2, -rl * 0.44);
            group.add(screenFrame);

            const screenGeo = new THREE.BoxGeometry(screenW, screenH, 0.04);
            const screenMat = new THREE.MeshBasicMaterial({{ color: 0x243B55 }}); // Cinematic blue glow
            const screen = new THREE.Mesh(screenGeo, screenMat);
            screen.position.set(0, 1.2, -rl * 0.42);
            group.add(screen);

            // Recliner Rows (Row 1: Floor level, Row 2: Raised on Riser)
            const reclinerMat = new THREE.MeshStandardMaterial({{ color: 0x4A1E18, roughness: 0.75 }}); // Rich burgundy/terracotta leather
            const chairGeo = new THREE.BoxGeometry(0.55, 0.50, 0.55);

            // Row 1
            for (let i = -1; i <= 1; i++) {{
                const chair = new THREE.Mesh(chairGeo, reclinerMat);
                chair.position.set(i * (rw * 0.24), 0.25, -rl * 0.05);
                chair.castShadow = true;
                group.add(chair);
            }}

            // Row 2 (Tiered)
            for (let i = -1; i <= 1; i++) {{
                const chair2 = new THREE.Mesh(chairGeo, reclinerMat);
                chair2.position.set(i * (rw * 0.24), 0.47, rl * 0.18);
                chair2.castShadow = true;
                group.add(chair2);
            }}

            // Ambient Sconces
            const sconceLight = new THREE.PointLight(0xE5A93C, 0.6, 3.5);
            sconceLight.position.set(0, 1.8, 0);
            group.add(sconceLight);

            return group;
        }}

        function createBathroomFurniture(room) {{
            const group = new THREE.Group();
            const rw = room.width;
            const rl = room.length;

            // Vanity Counter
            const vanGeo = new THREE.BoxGeometry(rw * 0.35, 0.45, 0.45);
            const van = new THREE.Mesh(vanGeo, woodMat);
            van.position.set(-rw * 0.25, 0.55, -rl * 0.25);
            group.add(van);

            // Vanity Mirror
            const mirGeo = new THREE.BoxGeometry(rw * 0.30, 0.65, 0.02);
            const mirror = new THREE.Mesh(mirGeo, glassMat);
            mirror.position.set(-rw * 0.25, 1.15, -rl * 0.45);
            group.add(mirror);

            // WC
            const wcGeo = new THREE.BoxGeometry(0.35, 0.40, 0.50);
            const wcMat = new THREE.MeshStandardMaterial({{ color: 0xFDFDFD, roughness: 0.15 }});
            const wc = new THREE.Mesh(wcGeo, wcMat);
            wc.position.set(rw * 0.25, 0.25, -rl * 0.20);
            group.add(wc);

            // Glass Shower Partition
            const partGeo = new THREE.BoxGeometry(0.04, 2.0, rl * 0.45);
            const part = new THREE.Mesh(partGeo, glassMat);
            part.position.set(0, 1.0, rl * 0.20);
            group.add(part);

            return group;
        }}

        // Populate Multi-Floor Procedural Model
        const roomMeshMap = new Map();
        const FLOOR_H = 3.0;
        const WALL_CUT_H = 1.35; // Dollhouse Cutaway Wall Height
        const WALL_FULL_H = 2.85; // Full Exterior Height

        function buildProceduralHouse() {{
            const rooms = floorplan.rooms || [];
            
            rooms.forEach(r => {{
                const fIdx = (r.floor || 1) - 1;
                const fg = floorGroups[fIdx];
                if (!fg) return;

                const baseElevation = fIdx * FLOOR_H;
                const rw = r.width;
                const rl = r.length;
                const cx = r.x + rw / 2;
                const cz = r.y + rl / 2;

                const roomGroup = new THREE.Group();
                roomGroup.position.set(cx, baseElevation, cz);
                roomGroup.userData = {{
                    roomId: r.id,
                    roomName: r.name,
                    floor: r.floor || 1,
                    width: rw,
                    length: rl,
                    cx: cx,
                    cz: cz,
                    baseElevation: baseElevation
                }};

                // Floor Slab
                const slabGeo = new THREE.BoxGeometry(rw, 0.12, rl);
                const slabMesh = new THREE.Mesh(slabGeo, floorSlabMat);
                slabMesh.position.y = 0.06;
                slabMesh.receiveShadow = true;
                slabMesh.userData = {{ roomId: r.id, isFloorTile: true }};
                roomGroup.add(slabMesh);

                // Room Walls (Cutaway mode default: 1.35m height)
                const t = 0.16; // wall thickness
                const wGeoN = new THREE.BoxGeometry(rw, WALL_CUT_H, t);
                const wN = new THREE.Mesh(wGeoN, cutawayWallMat);
                wN.position.set(0, WALL_CUT_H / 2, -rl / 2 + t / 2);
                wN.castShadow = true;
                wN.receiveShadow = true;
                wN.userData = {{ isWall: true }};
                roomGroup.add(wN);

                const wGeoS = new THREE.BoxGeometry(rw, WALL_CUT_H, t);
                const wS = new THREE.Mesh(wGeoS, cutawayWallMat);
                wS.position.set(0, WALL_CUT_H / 2, rl / 2 - t / 2);
                wS.castShadow = true;
                wS.receiveShadow = true;
                wS.userData = {{ isWall: true }};
                roomGroup.add(wS);

                const wGeoW = new THREE.BoxGeometry(t, WALL_CUT_H, rl - t * 2);
                const wW = new THREE.Mesh(wGeoW, cutawayWallMat);
                wW.position.set(-rw / 2 + t / 2, WALL_CUT_H / 2, 0);
                wW.castShadow = true;
                wW.receiveShadow = true;
                wW.userData = {{ isWall: true }};
                roomGroup.add(wW);

                const wGeoE = new THREE.BoxGeometry(t, WALL_CUT_H, rl - t * 2);
                const wE = new THREE.Mesh(wGeoE, cutawayWallMat);
                wE.position.set(rw / 2 - t / 2, WALL_CUT_H / 2, 0);
                wE.castShadow = true;
                wE.receiveShadow = true;
                wE.userData = {{ isWall: true }};
                roomGroup.add(wE);

                // Furniture Placement
                const rName = r.name.toLowerCase();
                const rType = (r.room_type || '').toLowerCase();
                let furn = null;
                if (rName.includes('pool') || rType.includes('pool')) furn = createSwimmingPool(r);
                else if (rName.includes('theater') || rType.includes('theater')) furn = createHomeTheater(r);
                else if (rName.includes('living')) furn = createLivingFurniture(r);
                else if (rName.includes('master')) furn = createBedroomFurniture(r);
                else if (rName.includes('bed')) furn = createBedroomFurniture(r);
                else if (rName.includes('kitchen')) furn = createKitchenFurniture(r);
                else if (rName.includes('dining')) furn = createDiningFurniture(r);
                else if (rName.includes('puja') || rName.includes('pooja')) furn = createPujaFurniture(r);
                else if (rName.includes('bath') || rName.includes('toilet') || rName.includes('wc')) furn = createBathroomFurniture(r);

                if (furn) {{
                    furn.userData = {{ isFurniture: true }};
                    roomGroup.add(furn);
                }}

                fg.add(roomGroup);
                roomMeshMap.set(r.id, roomGroup);
            }});

            // Center Scene Camera
            const plotW = floorplan.plot ? (floorplan.plot.unit === 'feet' ? floorplan.plot.plot_width * 0.3048 : floorplan.plot.plot_width) : 12;
            const plotL = floorplan.plot ? (floorplan.plot.unit === 'feet' ? floorplan.plot.plot_length * 0.3048 : floorplan.plot.plot_length) : 18;
            defaultTarget.set(plotW / 2, (numFloors * FLOOR_H) / 3, plotL / 2);
            defaultCamPos.set(plotW * 1.6, Math.max(numFloors * 5.5, 14), plotL * 1.8);

            camera.position.copy(defaultCamPos);
            controls.target.copy(defaultTarget);
            controls.update();
        }}

        const defaultCamPos = new THREE.Vector3(20, 16, 25);
        const defaultTarget = new THREE.Vector3(7, 2, 9);

        buildProceduralHouse();

        // ----------------------------------------------------
        // 3. SYNCHRONIZED ROOM SELECTION & CAMERA FLY-TO
        // ----------------------------------------------------
        let isAnimatingCamera = false;
        let animProgress = 0;
        let startCamPos = new THREE.Vector3();
        let targetCamPos = new THREE.Vector3();
        let startTarget = new THREE.Vector3();
        let endTarget = new THREE.Vector3();

        function selectRoom(roomId, source) {{
            selectedRoomId = roomId;
            updateSvgSelection();

            const roomGroup = roomMeshMap.get(roomId);
            if (!roomGroup) return;

            const uData = roomGroup.userData;
            const rFloor = uData.floor;

            // Automatically switch floor to reveal room
            if (currentFloor !== rFloor) {{
                switchFloor(rFloor);
            }}

            // Highlight selected room floor outline in 3D
            const halfW = uData.width / 2;
            const halfL = uData.length / 2;
            const yElevation = uData.baseElevation + 0.14;

            const boxPoints = [
                new THREE.Vector3(-halfW, 0, -halfL),
                new THREE.Vector3(halfW, 0, -halfL),
                new THREE.Vector3(halfW, 0, halfL),
                new THREE.Vector3(-halfW, 0, halfL),
                new THREE.Vector3(-halfW, 0, -halfL)
            ];
            selectionBoxGeo.setFromPoints(boxPoints);
            selectionBoxLine.position.set(uData.cx, yElevation, uData.cz);
            selectionBoxLine.visible = true;

            // Automatically set Cutaway mode with lowered walls (3.2 ft = 0.98m) during inspection
            const INSPECTION_WALL_H = 0.98; // 3.2 ft
            setViewMode('cutaway', INSPECTION_WALL_H);

            // Setup Smooth Camera Fly-To Lerp (ease-out over ~0.7s)
            startCamPos.copy(camera.position);
            startTarget.copy(controls.target);

            // Position camera slightly higher and further back from room centroid
            const roomMaxDim = Math.max(uData.width, uData.length);
            endTarget.set(uData.cx, uData.baseElevation + 2.5, uData.cz);
            targetCamPos.set(
                uData.cx + roomMaxDim * 1.15,
                uData.baseElevation + 14,
                uData.cz + roomMaxDim * 1.15
            );

            isAnimatingCamera = true;
            animProgress = 0;

            // Populate & Display Room Interior & Vastu Card
            showRoomInteriorCard(roomId);
        }}

        function showRoomInteriorCard(roomId) {{
            const card = document.getElementById('room-interior-card');
            const roomGroup = roomMeshMap.get(roomId);
            if (!card || !roomGroup) return;

            const uData = roomGroup.userData;
            const roomName = uData.roomName;

            // Query interior spec & vastu
            const rSpec = (interiorData.rooms || []).find(r => r.room_id === roomId || r.room_name === roomName);
            const vItem = vastuData[roomName] || {{ zone: "Central", score: 90 }};

            document.getElementById('card-room-name').innerText = roomName + ` (Level ${{uData.floor}})`;
            document.getElementById('card-vastu-badge').innerHTML = `<span>🧭</span> ${{vItem.zone}} • Score: ${{Math.round(vItem.score)}}/100`;
            document.getElementById('card-style-pill').innerText = `🎨 ${{styleName}}`;

            if (rSpec) {{
                document.getElementById('card-wall-swatch').style.background = rSpec.wall_color_hex || '#FAF8F5';
                document.getElementById('card-wall-text').innerText = rSpec.wall_finish || 'Textured Lime-wash';

                document.getElementById('card-floor-swatch').style.background = rSpec.flooring_hex || '#E8DFD1';
                document.getElementById('card-floor-text').innerText = rSpec.flooring_material || 'Porcelain Tile';

                document.getElementById('card-lighting-text').innerText = (rSpec.lighting_plan && rSpec.lighting_plan[0]) || '3000K warm cove LED';

                const listEl = document.getElementById('card-furn-list');
                listEl.innerHTML = '';
                (rSpec.furniture_checklist || []).slice(0, 4).forEach(f => {{
                    const li = document.createElement('li');
                    li.className = 'card-furn-item';
                    li.innerHTML = `<span>${{f.item}}</span><span class="card-furn-dim">${{f.dimensions}}</span>`;
                    listEl.appendChild(li);
                }});

                const costVal = rSpec.estimated_interior_cost_inr || 0;
                const costStr = costVal >= 100000 ? `₹ ${{ (costVal / 100000).toFixed(2) }} Lakhs` : `₹ ${{ Math.round(costVal).toLocaleString('en-IN') }}`;
                document.getElementById('card-cost-val').innerText = costStr;
            }}

            card.style.display = 'block';
        }}

        function resetToFullHouseView() {{
            selectedRoomId = null;
            updateSvgSelection();
            selectionBoxLine.visible = false;
            document.getElementById('room-interior-card').style.display = 'none';

            // Restore standard cutaway wall height
            setViewMode('cutaway', WALL_CUT_H);

            // Reset camera smoothly
            startCamPos.copy(camera.position);
            startTarget.copy(controls.target);
            targetCamPos.copy(defaultCamPos);
            endTarget.copy(defaultTarget);

            isAnimatingCamera = true;
            animProgress = 0;
        }}

        // Card button events
        document.getElementById('card-close-btn').addEventListener('click', () => {{
            document.getElementById('room-interior-card').style.display = 'none';
        }});
        document.getElementById('card-reset-cam-btn').addEventListener('click', resetToFullHouseView);
        document.getElementById('btn-reset-view').addEventListener('click', resetToFullHouseView);

        // Floor Switching (Synced between 2D and 3D)
        function switchFloor(floorNum) {{
            currentFloor = floorNum;
            setupCadFloorTabs();
            renderCadSvg(floorNum);

            // Filter 3D floors
            floorGroups.forEach((fg, i) => {{
                fg.visible = (i + 1) === floorNum;
            }});
        }}

        // View Modes: Cutaway, Exterior, Exploded, Wireframe
        function setViewMode(mode, customCutHeight) {{
            document.querySelectorAll('#view-mode-group .hud-btn').forEach(b => {{
                b.classList.toggle('active', b.dataset.mode === mode);
            }});

            const cutH = customCutHeight || WALL_CUT_H;

            floorGroups.forEach((fg, fIdx) => {{
                fg.traverse(child => {{
                    if (child.userData && child.userData.isWall) {{
                        if (mode === 'cutaway') {{
                            child.scale.y = cutH / WALL_CUT_H;
                            child.position.y = (cutH / 2);
                            child.material = cutawayWallMat;
                        }} else if (mode === 'exterior') {{
                            child.scale.y = WALL_FULL_H / WALL_CUT_H;
                            child.position.y = (WALL_FULL_H / 2);
                            child.material = extWallMat;
                        }} else if (mode === 'wireframe') {{
                            child.scale.y = 1.0;
                            child.position.y = (WALL_CUT_H / 2);
                            child.material = wireframeMat;
                        }}
                    }}
                }});

                // Exploded mode height separation
                if (mode === 'exploded') {{
                    fg.position.y = fIdx * (FLOOR_H * 1.5);
                }} else {{
                    fg.position.y = 0;
                }}
            }});
        }}

        document.querySelectorAll('#view-mode-group .hud-btn').forEach(btn => {{
            btn.addEventListener('click', () => setViewMode(btn.dataset.mode));
        }});

        // Solar Sun Path Simulation
        const solarSlider = document.getElementById('solar-slider');
        const solarLabel = document.getElementById('solar-time-label');

        function updateSunPosition(hour) {{
            const rad = ((hour - 6) / 12) * Math.PI;
            const sunX = Math.cos(rad) * 35;
            const sunY = Math.sin(rad) * 30;
            const sunZ = Math.sin(rad * 0.8) * 15;
            sunLight.position.set(sunX, Math.max(sunY, 4), sunZ);

            const hrInt = Math.floor(hour);
            const minInt = Math.round((hour - hrInt) * 60);
            const ampm = hrInt >= 12 ? 'PM' : 'AM';
            const displayHr = hrInt > 12 ? hrInt - 12 : (hrInt === 0 ? 12 : hrInt);
            solarLabel.innerText = `${{displayHr}}:${{minInt < 10 ? '0' : ''}}${{minInt}} ${{ampm}}`;
        }}

        solarSlider.addEventListener('input', (e) => updateSunPosition(parseFloat(e.target.value)));
        updateSunPosition(11.0);

        // Raycasting for Direct 3D Room Clicks
        const raycaster = new THREE.Raycaster();
        const mouse = new THREE.Vector2();

        container.addEventListener('click', (e) => {{
            const rect = renderer.domElement.getBoundingClientRect();
            mouse.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
            mouse.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;

            raycaster.setFromCamera(mouse, camera);
            const intersects = raycaster.intersectObjects(houseGroup.children, true);

            for (let hit of intersects) {{
                let obj = hit.object;
                while (obj && obj !== houseGroup) {{
                    if (obj.userData && obj.userData.roomId) {{
                        selectRoom(obj.userData.roomId, '3d');
                        return;
                    }}
                    obj = obj.parent;
                }}
            }}
        }});

        // Resize Listener
        window.addEventListener('resize', () => {{
            camera.aspect = container.clientWidth / container.clientHeight;
            camera.updateProjectionMatrix();
            renderer.setSize(container.clientWidth, container.clientHeight);
        }});

        // Initialize 2D
        setupCadFloorTabs();
        renderCadSvg(1);

        // Render & Animation Loop
        function animate() {{
            requestAnimationFrame(animate);

            // Smooth Camera Interpolation (Ease-Out Lerp)
            if (isAnimatingCamera) {{
                animProgress += 0.04;
                if (animProgress >= 1.0) {{
                    animProgress = 1.0;
                    isAnimatingCamera = false;
                }}
                // Cubic ease out
                const t = 1 - Math.pow(1 - animProgress, 3);
                camera.position.lerpVectors(startCamPos, targetCamPos, t);
                controls.target.lerpVectors(startTarget, endTarget, t);
            }}

            controls.update();
            renderer.render(scene, camera);
        }}
        animate();
    </script>
</body>
</html>
"""

    components.html(html_content, height=height, scrolling=False)
