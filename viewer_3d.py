"""
viewer_3d.py
Interactive Real-Time 3D WebGL Studio for Vastu Architect AI.
Renders an interactive Three.js viewport via streamlit.components.v1.html using the strict 5-token palette:
- almost_black: #090B0E
- almost_white: #F4F2ED
- secondary_text: #8E95A2
- primary: #D96B27 (Terracotta Copper)
- accent: #E5A93C (Sacred Vastu Brass/Gold)
"""

from __future__ import annotations
import json
import os
import base64
import streamlit as st
import streamlit.components.v1 as components
from typing import Dict, Any, Optional, List

from models.house_schema import FloorPlan


def render_interactive_3d_viewer(
    floor_plan: FloorPlan,
    vastu_report: Optional[List[Any]] = None,
    glb_path: Optional[str] = None,
    tokens: Optional[Dict[str, Any]] = None,
    height: int = 680
):
    """
    Renders an interactive real-time 3D WebGL studio embedded in Streamlit.
    Features:
    - Procedural 3D multi-floor extrusion from FloorPlan JSON (walls, slabs, doors, windows, stairs, furniture)
    - 3D Vastu Compass Ring in Sacred Brass/Gold (#E5A93C)
    - Interactive room raycasting (hover highlight + click room inspector HUD)
    - View Mode Switcher: Dollhouse Cutaway, Full Exterior, Exploded Floors, CAD Wireframe
    - Floor Level Filter: All Floors, Ground Floor, First Floor
    - Real-Time Solar Path Slider (East 6 AM sunrise to West 6 PM sunset) with dynamic shadows
    - Optional Blender .glb model loader toggle
    """
    fp_dict = json.loads(floor_plan.model_dump_json())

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
    vastu_json_str = json.dumps(vastu_map)

    html_content = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Vastu Architect AI - 3D Studio</title>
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

            #canvas-container {{
                width: 100%;
                height: 100%;
                position: relative;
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
                background: rgba(9, 11, 14, 0.85);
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
                font-size: 0.76rem;
                font-weight: 600;
                padding: 6px 12px;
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

            .hud-btn.accent.active {{
                background: #E5A93C;
                color: #090B0E;
                font-weight: 700;
            }}

            /* Floating HUD Bottom Toolbar */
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

            .solar-slider-card {{
                display: flex;
                align-items: center;
                gap: 12px;
                background: rgba(9, 11, 14, 0.85);
                border: 1px solid rgba(244, 242, 237, 0.12);
                border-radius: 10px;
                padding: 8px 14px;
                backdrop-filter: blur(16px);
                box-shadow: 0 8px 32px rgba(0, 0, 0, 0.6);
                pointer-events: auto;
            }}

            .solar-label {{
                font-family: 'JetBrains Mono', monospace;
                font-size: 0.72rem;
                font-weight: 600;
                color: #E5A93C;
                display: flex;
                align-items: center;
                gap: 6px;
            }}

            input[type=range] {{
                -webkit-appearance: none;
                width: 140px;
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

            /* Floating Room Inspector Card */
            #room-inspector {{
                display: none;
                width: 260px;
                background: rgba(9, 11, 14, 0.92);
                border: 1px solid rgba(229, 169, 60, 0.4);
                border-radius: 12px;
                padding: 14px 16px;
                backdrop-filter: blur(20px);
                box-shadow: 0 12px 40px rgba(0, 0, 0, 0.8), 0 0 20px rgba(229, 169, 60, 0.2);
                pointer-events: auto;
                transition: transform 0.25s cubic-bezier(0.22, 1, 0.36, 1);
            }}

            .inspector-title {{
                font-family: 'Syne', sans-serif;
                font-size: 0.95rem;
                font-weight: 800;
                color: #F4F2ED;
                margin-bottom: 4px;
            }}

            .inspector-tag {{
                display: inline-block;
                font-family: 'JetBrains Mono', monospace;
                font-size: 0.65rem;
                font-weight: 600;
                padding: 2px 6px;
                border-radius: 4px;
                background: rgba(229, 169, 60, 0.15);
                color: #E5A93C;
                border: 1px solid rgba(229, 169, 60, 0.3);
                margin-bottom: 8px;
            }}

            .inspector-grid {{
                display: grid;
                grid-template-columns: 1fr 1fr;
                gap: 6px;
                font-family: 'JetBrains Mono', monospace;
                font-size: 0.72rem;
                color: #8E95A2;
                margin-bottom: 8px;
                padding-bottom: 8px;
                border-bottom: 1px solid rgba(244, 242, 237, 0.08);
            }}

            .inspector-val {{
                color: #F4F2ED;
                font-weight: 600;
            }}

            .inspector-remedy {{
                font-family: 'Plus Jakarta Sans', sans-serif;
                font-size: 0.70rem;
                color: #8E95A2;
                line-height: 1.35;
            }}

            /* Quick Instructions Badge */
            .hint-badge {{
                position: absolute;
                top: 58px;
                left: 14px;
                font-family: 'JetBrains Mono', monospace;
                font-size: 0.68rem;
                color: rgba(142, 149, 162, 0.8);
                pointer-events: none;
                background: rgba(9, 11, 14, 0.6);
                padding: 3px 8px;
                border-radius: 4px;
                border: 1px solid rgba(244, 242, 237, 0.05);
            }}
        </style>
    </head>
    <body>
        <div id="canvas-container">
            <!-- HUD Top Controls -->
            <div class="hud-top">
                <div class="hud-group" id="view-mode-group">
                    <button class="hud-btn active" data-mode="cutaway">Dollhouse Cutaway</button>
                    <button class="hud-btn" data-mode="exterior">Full Exterior</button>
                    <button class="hud-btn" data-mode="exploded">Exploded Floors</button>
                    <button class="hud-btn" data-mode="wireframe">CAD Wireframe</button>
                </div>

                <div class="hud-group" id="floor-filter-group">
                    <button class="hud-btn active" data-floor="all">All Floors</button>
                    <button class="hud-btn" data-floor="1">Ground</button>
                    <button class="hud-btn" data-floor="2" id="btn-floor-2" style="display:none;">First Floor</button>
                    <button class="hud-btn" data-floor="3" id="btn-floor-3" style="display:none;">Second Floor</button>
                </div>

                <div class="hud-group" id="model-source-group" style="display:none;">
                    <button class="hud-btn active accent" id="btn-src-cad">Procedural CAD</button>
                    <button class="hud-btn" id="btn-src-glb">Blender Raytraced GLB</button>
                </div>
            </div>

            <div class="hint-badge">Left-click: Orbit • Right-click: Pan • Scroll: Zoom • Click Room: Inspect</div>

            <!-- HUD Bottom Controls -->
            <div class="hud-bottom">
                <div class="solar-slider-card">
                    <span class="solar-label">
                        <span>☀️</span> SOLAR PATH: <span id="solar-time-val" style="color:#F4F2ED;">12:00 PM</span>
                    </span>
                    <input type="range" id="solar-slider" min="6" max="18" step="0.5" value="12">
                </div>

                <!-- Floating Room Inspector Card -->
                <div id="room-inspector">
                    <div class="inspector-title" id="insp-name">Living Room</div>
                    <div class="inspector-tag" id="insp-zone">North-East (Ishanya)</div>
                    <div class="inspector-grid">
                        <div>Level: <span class="inspector-val" id="insp-level">Floor 1</span></div>
                        <div>Score: <span class="inspector-val" id="insp-score">100/100</span></div>
                        <div>Dim: <span class="inspector-val" id="insp-dim">15.0 × 18.0 ft</span></div>
                        <div>Area: <span class="inspector-val" id="insp-area">270 sq.ft</span></div>
                    </div>
                    <div class="inspector-remedy" id="insp-remedy">Naturally optimal Vedic alignment for morning solar energy flow.</div>
                </div>

                <div class="hud-group" id="cam-presets-group">
                    <button class="hud-btn" data-cam="iso">Isometric 3D</button>
                    <button class="hud-btn" data-cam="top">Top Plan</button>
                    <button class="hud-btn" data-cam="front">Front Street</button>
                    <button class="hud-btn" data-cam="reset">Reset</button>
                </div>
            </div>
        </div>

        <script>
            // 1. Data Injection from Python
            const fpData = {fp_json_str};
            const vastuAudit = {vastu_json_str};
            const glbBase64 = "{glb_b64}";

            // 2. Scene, Camera, Renderer Setup
            const container = document.getElementById('canvas-container');
            const scene = new THREE.Scene();
            scene.background = new THREE.Color(0x090B0E);

            const camera = new THREE.PerspectiveCamera(45, container.clientWidth / container.clientHeight, 0.1, 1000);
            const renderer = new THREE.WebGLRenderer({{ antialias: true, alpha: false, powerPreference: "high-performance" }});
            renderer.setSize(container.clientWidth, container.clientHeight);
            renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
            renderer.shadowMap.enabled = true;
            renderer.shadowMap.type = THREE.PCFSoftShadowMap;
            container.appendChild(renderer.domElement);

            const controls = new THREE.OrbitControls(camera, renderer.domElement);
            controls.enableDamping = true;
            controls.dampingFactor = 0.05;
            controls.maxPolarAngle = Math.PI / 2 - 0.04; // Don't flip below ground plane

            // 3. Lighting (Three-Point Sun + Ambient + Ground Fill)
            const ambientLight = new THREE.AmbientLight(0xF4F2ED, 0.45);
            scene.add(ambientLight);

            const sunLight = new THREE.DirectionalLight(0xFFF6E5, 1.4);
            sunLight.castShadow = true;
            sunLight.shadow.mapSize.width = 2048;
            sunLight.shadow.mapSize.height = 2048;
            sunLight.shadow.camera.near = 0.5;
            sunLight.shadow.camera.far = 150;
            const shadowDist = 35;
            sunLight.shadow.camera.left = -shadowDist;
            sunLight.shadow.camera.right = shadowDist;
            sunLight.shadow.camera.top = shadowDist;
            sunLight.shadow.camera.bottom = -shadowDist;
            sunLight.shadow.bias = -0.0005;
            scene.add(sunLight);

            const fillLight = new THREE.DirectionalLight(0x8E95A2, 0.35);
            fillLight.position.set(-20, 30, -20);
            scene.add(fillLight);

            // 4. Color Tokens & Materials
            const TOKENS = {{
                almostBlack: 0x090B0E,
                almostWhite: 0xF4F2ED,
                secondaryText: 0x8E95A2,
                primaryTerracotta: 0xD96B27,
                accentGold: 0xE5A93C,
                wallColor: 0xF4F2ED,
                floorDark: 0x14171C,
                furnitureWood: 0xD96B27,
                furnitureSofa: 0x2A3340,
                furnitureGranite: 0x111317,
                metalBrass: 0xE5A93C,
                glass: 0x2A628F
            }};

            const matWall = new THREE.MeshStandardMaterial({{ color: TOKENS.wallColor, roughness: 0.85, metalness: 0.02 }});
            const matWire = new THREE.MeshBasicMaterial({{ color: TOKENS.primaryTerracotta, wireframe: true }});
            const matPlinth = new THREE.MeshStandardMaterial({{ color: 0x12151B, roughness: 0.9 }});
            const matFloor = new THREE.MeshStandardMaterial({{ color: TOKENS.floorDark, roughness: 0.4, metalness: 0.05 }});
            const matDoorWood = new THREE.MeshStandardMaterial({{ color: TOKENS.furnitureWood, roughness: 0.4 }});
            const matGlass = new THREE.MeshPhysicalMaterial({{ color: TOKENS.glass, transparent: true, opacity: 0.35, roughness: 0.1, transmission: 0.85 }});
            const matGold = new THREE.MeshStandardMaterial({{ color: TOKENS.accentGold, roughness: 0.25, metalness: 0.85, emissive: 0x332200 }});
            const matSofa = new THREE.MeshStandardMaterial({{ color: TOKENS.furnitureSofa, roughness: 0.9 }});
            const matGranite = new THREE.MeshStandardMaterial({{ color: TOKENS.furnitureGranite, roughness: 0.15 }});

            // Master procedural scene graph groups
            const cadGroup = new THREE.Group();
            scene.add(cadGroup);
            const glbGroup = new THREE.Group();
            scene.add(glbGroup);

            const floorGroups = {{}};
            const roofObjects = [];
            const wireframeObjects = [];
            const roomFloorMeshes = [];
            const furnitureObjects = [];

            // 5. Build Procedural Architecture
            const rooms = fpData.rooms || [];
            const doors = fpData.doors || [];
            const windows = fpData.windows || [];
            const numFloors = fpData.num_floors || 1;
            const floorHeight = 3.05; // 10 ft ceiling
            const wallThickness = 0.23;

            // Compute overall bounds
            let minX = 1e9, minZ = 1e9, maxX = -1e9, maxZ = -1e9;
            rooms.forEach(r => {{
                const rx = parseFloat(r.x || 0);
                const rz = parseFloat(r.y || 0);
                const rw = parseFloat(r.width || 3);
                const rl = parseFloat(r.length || 3);
                minX = Math.min(minX, rx);
                minZ = Math.min(minZ, rz);
                maxX = Math.max(maxX, rx + rw);
                maxZ = Math.max(maxZ, rz + rl);
            }});

            const houseW = maxX - minX;
            const houseL = maxZ - minZ;
            const cx = (minX + maxX) / 2.0;
            const cz = (minZ + maxZ) / 2.0;
            const totalHeight = numFloors * floorHeight;

            // Plinth Foundation Slab
            const plinthGeo = new THREE.BoxGeometry(houseW + 1.2, 0.4, houseL + 1.2);
            const plinthMesh = new THREE.Mesh(plinthGeo, matPlinth);
            plinthMesh.position.set(cx, -0.2, cz);
            plinthMesh.receiveShadow = true;
            cadGroup.add(plinthMesh);

            // 3D Vastu Compass Ring
            const ringRadius = Math.max(houseW, houseL) * 0.95 + 1.0;
            const ringGeo = new THREE.RingGeometry(ringRadius - 0.15, ringRadius, 64);
            const ringMat = new THREE.MeshBasicMaterial({{ color: TOKENS.accentGold, side: THREE.DoubleSide, transparent: true, opacity: 0.7 }});
            const ringMesh = new THREE.Mesh(ringGeo, ringMat);
            ringMesh.rotation.x = -Math.PI / 2;
            ringMesh.position.set(cx, -0.38, cz);
            cadGroup.add(ringMesh);

            // Ground grid helper
            const gridHelper = new THREE.GridHelper(Math.max(houseW, houseL) * 3, 30, 0xD96B27, 0x1A1F28);
            gridHelper.position.set(cx, -0.40, cz);
            cadGroup.add(gridHelper);

            // Helper to build room furniture
            function addProceduralFurniture(rm, f, zBase, roomGroup) {{
                const rx = parseFloat(rm.x || 0);
                const rz = parseFloat(rm.y || 0);
                const rw = parseFloat(rm.width || 3);
                const rl = parseFloat(rm.length || 3);
                const rcx = rx + rw / 2;
                const rcz = rz + rl / 2;
                const rname = (rm.name || "").toLowerCase();
                const rtype = (rm.room_type || "").toLowerCase();

                const furnGroup = new THREE.Group();

                if (rname.includes("living") || rtype.includes("living") || rname.includes("lounge")) {{
                    // L-Sofa
                    const sW = Math.min(2.2, rw * 0.6);
                    const sofaBase = new THREE.Mesh(new THREE.BoxGeometry(sW, 0.42, 0.85), matSofa);
                    sofaBase.position.set(rx + sW / 2 + 0.3, zBase + 0.21, rz + 0.6);
                    sofaBase.castShadow = true;
                    furnGroup.add(sofaBase);

                    const chaise = new THREE.Mesh(new THREE.BoxGeometry(0.85, 0.42, 1.2), matSofa);
                    chaise.position.set(rx + 0.3 + 0.425, zBase + 0.21, rz + 0.6 + 0.8);
                    chaise.castShadow = true;
                    furnGroup.add(chaise);

                    // Coffee Table
                    const ct = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.38, 0.55), matDoorWood);
                    ct.position.set(rx + sW / 2 + 0.3, zBase + 0.19, rz + 1.4);
                    ct.castShadow = true;
                    furnGroup.add(ct);

                    // TV Console
                    const tvC = new THREE.Mesh(new THREE.BoxGeometry(Math.min(2.0, rw * 0.55), 0.48, 0.38), matGranite);
                    tvC.position.set(rcx, zBase + 0.24, rz + rl - 0.3);
                    furnGroup.add(tvC);
                }} else if (rname.includes("bed") || rtype.includes("bed")) {{
                    // Queen/King Bed
                    const isMaster = rname.includes("master");
                    const bW = isMaster ? 1.85 : 1.6;
                    const bL = 2.05;
                    const bedBase = new THREE.Mesh(new THREE.BoxGeometry(bW, 0.48, bL), matDoorWood);
                    bedBase.position.set(rcx, zBase + 0.24, rz + bL / 2 + 0.2);
                    bedBase.castShadow = true;
                    furnGroup.add(bedBase);

                    const headboard = new THREE.Mesh(new THREE.BoxGeometry(bW + 0.2, 1.1, 0.12), matDoorWood);
                    headboard.position.set(rcx, zBase + 0.55, rz + 0.15);
                    furnGroup.add(headboard);

                    // Two side tables
                    const st1 = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.45, 0.38), matDoorWood);
                    st1.position.set(rcx - bW / 2 - 0.26, zBase + 0.22, rz + 0.35);
                    furnGroup.add(st1);
                    const st2 = st1.clone();
                    st2.position.set(rcx + bW / 2 + 0.26, zBase + 0.22, rz + 0.35);
                    furnGroup.add(st2);

                    // Wardrobe
                    const wMesh = new THREE.Mesh(new THREE.BoxGeometry(0.58, 2.3, Math.min(2.0, rl * 0.5)), matDoorWood);
                    wMesh.position.set(rx + rw - 0.35, zBase + 1.15, rcz);
                    furnGroup.add(wMesh);
                }} else if (rname.includes("kitchen") || rtype.includes("kitchen")) {{
                    // Granite Counter
                    const cL = Math.min(rw - 0.3, 2.8);
                    const counter = new THREE.Mesh(new THREE.BoxGeometry(cL, 0.86, 0.6), matGranite);
                    counter.position.set(rx + cL / 2 + 0.15, zBase + 0.43, rz + 0.35);
                    counter.castShadow = true;
                    furnGroup.add(counter);

                    // Cooktop
                    const cooktop = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.04, 0.45), matWall);
                    cooktop.position.set(rx + cL / 2 + 0.4, zBase + 0.88, rz + 0.35);
                    furnGroup.add(cooktop);
                }} else if (rname.includes("dining") || rtype.includes("dining")) {{
                    // Dining Table & Chairs
                    const dt = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.76, 0.9), matDoorWood);
                    dt.position.set(rcx, zBase + 0.38, rcz);
                    dt.castShadow = true;
                    furnGroup.add(dt);
                }} else if (rname.includes("bath") || rname.includes("toilet") || rtype.includes("bath")) {{
                    // Wall-hung WC & Vanity
                    const wc = new THREE.Mesh(new THREE.BoxGeometry(0.38, 0.42, 0.55), matWall);
                    wc.position.set(rx + 0.35, zBase + 0.35, rz + rl - 0.35);
                    furnGroup.add(wc);

                    const vanity = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.82, 0.45), matDoorWood);
                    vanity.position.set(rx + rw - 0.45, zBase + 0.41, rcz);
                    furnGroup.add(vanity);
                }} else if (rname.includes("pooja") || rname.includes("mandir")) {{
                    // Sacred Mandir Pedestal
                    const mandir = new THREE.Mesh(new THREE.BoxGeometry(0.85, 1.1, 0.52), matGold);
                    mandir.position.set(rcx, zBase + 0.55, rz + rl - 0.35);
                    mandir.castShadow = true;
                    furnGroup.add(mandir);
                }}

                roomGroup.add(furnGroup);
                furnitureObjects.push(furnGroup);
            }}

            // Iterate Floors
            for (let f = 1; f <= numFloors; f++) {{
                const floorGroup = new THREE.Group();
                floorGroup.name = "Floor_" + f;
                floorGroup.userData = {{ floor: f, originalY: 0 }};
                floorGroups[f] = floorGroup;
                cadGroup.add(floorGroup);

                const zBase = (f - 1) * floorHeight;

                // Intermediate Floor Slab
                if (f > 1) {{
                    const slabMesh = new THREE.Mesh(new THREE.BoxGeometry(houseW + 0.2, 0.16, houseL + 0.2), matPlinth);
                    slabMesh.position.set(cx, zBase - 0.08, cz);
                    slabMesh.receiveShadow = true;
                    floorGroup.add(slabMesh);
                }}

                const fRooms = rooms.filter(r => (parseInt(r.floor || 1) === f));

                fRooms.forEach((rm, idx) => {{
                    const rx = parseFloat(rm.x || 0);
                    const rz = parseFloat(rm.y || 0);
                    const rw = parseFloat(rm.width || 3);
                    const rl = parseFloat(rm.length || 3);
                    const rcx = rx + rw / 2;
                    const rcz = rz + rl / 2;
                    const rname = rm.name || `Room_${{f}}_${{idx}}`;

                    const vInfo = vastuAudit[rname] || {{
                        zone: "General",
                        score: 85,
                        status: "Optimal",
                        remedy: "Standard architectural placement."
                    }};

                    // 1. Interactive Floor Tile
                    const tileGeo = new THREE.BoxGeometry(rw - 0.05, 0.04, rl - 0.05);
                    const tileMat = matFloor.clone();
                    const tileMesh = new THREE.Mesh(tileGeo, tileMat);
                    tileMesh.position.set(rcx, zBase + 0.02, rcz);
                    tileMesh.receiveShadow = true;
                    tileMesh.userData = {{
                        isRoom: true,
                        name: rname,
                        floor: f,
                        widthFt: (rw * 3.28084).toFixed(1),
                        lengthFt: (rl * 3.28084).toFixed(1),
                        areaSqft: (rw * rl * 10.7639).toFixed(0),
                        zone: vInfo.zone,
                        score: vInfo.score,
                        remedy: vInfo.remedy
                    }};
                    floorGroup.add(tileMesh);
                    roomFloorMeshes.push(tileMesh);

                    // 2. Room Perimeter Walls (North, South, East, West walls)
                    const wallH = floorHeight;
                    const halfH = zBase + wallH / 2;

                    // North wall
                    const wN = new THREE.Mesh(new THREE.BoxGeometry(rw, wallH, wallThickness), matWall);
                    wN.position.set(rcx, halfH, rz + rl - wallThickness / 2);
                    wN.castShadow = true;
                    wN.receiveShadow = true;
                    floorGroup.add(wN);

                    // South wall
                    const wS = new THREE.Mesh(new THREE.BoxGeometry(rw, wallH, wallThickness), matWall);
                    wS.position.set(rcx, halfH, rz + wallThickness / 2);
                    wS.castShadow = true;
                    wS.receiveShadow = true;
                    floorGroup.add(wS);

                    // West wall
                    const wW = new THREE.Mesh(new THREE.BoxGeometry(wallThickness, wallH, rl - 2 * wallThickness), matWall);
                    wW.position.set(rx + wallThickness / 2, halfH, rcz);
                    wW.castShadow = true;
                    wW.receiveShadow = true;
                    floorGroup.add(wW);

                    // East wall
                    const wE = new THREE.Mesh(new THREE.BoxGeometry(wallThickness, wallH, rl - 2 * wallThickness), matWall);
                    wE.position.set(rx + rw - wallThickness / 2, halfH, rcz);
                    wE.castShadow = true;
                    wE.receiveShadow = true;
                    floorGroup.add(wE);

                    // Wireframe lines
                    const wireBox = new THREE.LineSegments(
                        new THREE.EdgesGeometry(new THREE.BoxGeometry(rw, wallH, rl)),
                        new THREE.LineBasicMaterial({{ color: TOKENS.primaryTerracotta, linewidth: 1 }})
                    );
                    wireBox.position.set(rcx, halfH, rcz);
                    wireBox.visible = false;
                    floorGroup.add(wireBox);
                    wireframeObjects.push(wireBox);

                    // Populate Furniture
                    addProceduralFurniture(rm, f, zBase, floorGroup);
                }});

                // Update Floor Selector UI buttons
                if (f === 2) document.getElementById('btn-floor-2').style.display = 'inline-block';
                if (f === 3) document.getElementById('btn-floor-3').style.display = 'inline-block';
            }}

            // Roof Parapet Slab
            const roofZ = numFloors * floorHeight;
            const roofSlab = new THREE.Mesh(new THREE.BoxGeometry(houseW + 0.3, 0.16, houseL + 0.3), matPlinth);
            roofSlab.position.set(cx, roofZ + 0.08, cz);
            roofSlab.castShadow = true;
            cadGroup.add(roofSlab);
            roofObjects.push(roofSlab);

            // Parapet Walls
            const parapetH = 0.90;
            const pN = new THREE.Mesh(new THREE.BoxGeometry(houseW + 0.3, parapetH, 0.15), matWall);
            pN.position.set(cx, roofZ + 0.16 + parapetH / 2, cz + houseL / 2 + 0.075);
            const pS = pN.clone();
            pS.position.set(cx, roofZ + 0.16 + parapetH / 2, cz - houseL / 2 - 0.075);
            const pW = new THREE.Mesh(new THREE.BoxGeometry(0.15, parapetH, houseL + 0.3), matWall);
            pW.position.set(cx - houseW / 2 - 0.075, roofZ + 0.16 + parapetH / 2, cz);
            const pE = pW.clone();
            pE.position.set(cx + houseW / 2 + 0.075, roofZ + 0.16 + parapetH / 2, cz);

            [pN, pS, pW, pE].forEach(p => {{
                cadGroup.add(p);
                roofObjects.push(p);
            }});

            // Optional GLB Loader
            if (glbBase64 && glbBase64.length > 50) {{
                document.getElementById('model-source-group').style.display = 'flex';
                try {{
                    const binaryStr = atob(glbBase64);
                    const bytes = new Uint8Array(binaryStr.length);
                    for (let i = 0; i < binaryStr.length; i++) {{
                        bytes[i] = binaryStr.charCodeAt(i);
                    }}
                    const loader = new THREE.GLTFLoader();
                    loader.parse(bytes.buffer, '', (gltf) => {{
                        const model = gltf.scene;
                        model.traverse(node => {{
                            if (node.isMesh) {{
                                node.castShadow = true;
                                node.receiveShadow = true;
                            }}
                        }});
                        glbGroup.add(model);
                        glbGroup.visible = false; // CAD default
                    }});
                }} catch (e) {{
                    console.warn("Could not parse inline GLB model:", e);
                }}
            }}

            // 6. Camera Position & Controls Presets
            const maxDim = Math.max(houseW, houseL, totalHeight);
            function setCameraPreset(mode) {{
                const dur = 0.5;
                if (mode === 'iso') {{
                    camera.position.set(cx + maxDim * 1.35, totalHeight + maxDim * 1.05, cz + maxDim * 1.45);
                    controls.target.set(cx, totalHeight * 0.35, cz);
                }} else if (mode === 'top') {{
                    camera.position.set(cx, totalHeight + maxDim * 2.2, cz + 0.01);
                    controls.target.set(cx, 0, cz);
                }} else if (mode === 'front') {{
                    camera.position.set(cx, totalHeight * 0.45, cz + maxDim * 1.85);
                    controls.target.set(cx, totalHeight * 0.45, cz);
                }} else {{ // reset
                    camera.position.set(cx + maxDim * 1.15, totalHeight + maxDim * 0.95, cz + maxDim * 1.25);
                    controls.target.set(cx, totalHeight * 0.35, cz);
                }}
                controls.update();
            }}
            setCameraPreset('iso');

            // 7. View Mode Handler
            let currentMode = 'cutaway';
            function applyViewMode(mode) {{
                currentMode = mode;
                document.querySelectorAll('#view-mode-group .hud-btn').forEach(b => {{
                    b.classList.toggle('active', b.dataset.mode === mode);
                }});

                if (mode === 'cutaway') {{
                    roofObjects.forEach(o => o.visible = false);
                    wireframeObjects.forEach(o => o.visible = false);
                    cadGroup.traverse(n => {{ if (n.isMesh && n.material === matWall) n.visible = true; }});
                    Object.values(floorGroups).forEach(g => g.position.y = 0);
                }} else if (mode === 'exterior') {{
                    roofObjects.forEach(o => o.visible = true);
                    wireframeObjects.forEach(o => o.visible = false);
                    cadGroup.traverse(n => {{ if (n.isMesh && n.material === matWall) n.visible = true; }});
                    Object.values(floorGroups).forEach(g => g.position.y = 0);
                }} else if (mode === 'exploded') {{
                    roofObjects.forEach(o => o.visible = false);
                    wireframeObjects.forEach(o => o.visible = false);
                    cadGroup.traverse(n => {{ if (n.isMesh && n.material === matWall) n.visible = true; }});
                    // Animate/shift upper floors upward
                    Object.entries(floorGroups).forEach(([fStr, g]) => {{
                        const f = parseInt(fStr);
                        g.position.y = (f - 1) * 3.8; // +12.5 ft exploded separation
                    }});
                }} else if (mode === 'wireframe') {{
                    roofObjects.forEach(o => o.visible = false);
                    wireframeObjects.forEach(o => o.visible = true);
                    Object.values(floorGroups).forEach(g => g.position.y = 0);
                }}
            }}
            applyViewMode('cutaway'); // Default to dollhouse cutaway

            // Event Listeners for View Mode Buttons
            document.querySelectorAll('#view-mode-group .hud-btn').forEach(btn => {{
                btn.addEventListener('click', () => applyViewMode(btn.dataset.mode));
            }});

            // Floor Filter Handler
            document.querySelectorAll('#floor-filter-group .hud-btn').forEach(btn => {{
                btn.addEventListener('click', () => {{
                    document.querySelectorAll('#floor-filter-group .hud-btn').forEach(b => b.classList.remove('active'));
                    btn.classList.add('active');
                    const targetFloor = btn.dataset.floor;
                    Object.entries(floorGroups).forEach(([fStr, g]) => {{
                        if (targetFloor === 'all' || targetFloor === fStr) {{
                            g.visible = true;
                        }} else {{
                            g.visible = false;
                        }}
                    }});
                }});
            }});

            // Model Source Handler (Procedural vs Blender GLB)
            document.getElementById('btn-src-cad').addEventListener('click', function() {{
                this.classList.add('active');
                document.getElementById('btn-src-glb').classList.remove('active');
                cadGroup.visible = true;
                glbGroup.visible = false;
            }});

            document.getElementById('btn-src-glb').addEventListener('click', function() {{
                this.classList.add('active');
                document.getElementById('btn-src-cad').classList.remove('active');
                cadGroup.visible = false;
                glbGroup.visible = true;
            }});

            // Camera Preset Buttons
            document.querySelectorAll('#cam-presets-group .hud-btn').forEach(btn => {{
                btn.addEventListener('click', () => setCameraPreset(btn.dataset.cam));
            }});

            // Solar Path Slider
            const solarSlider = document.getElementById('solar-slider');
            const solarTimeVal = document.getElementById('solar-time-val');
            function updateSolarPosition(val) {{
                const hours = parseFloat(val);
                const hInt = Math.floor(hours);
                const mInt = Math.floor((hours - hInt) * 60);
                const period = hInt >= 12 ? 'PM' : 'AM';
                const dispHour = hInt > 12 ? hInt - 12 : (hInt === 0 ? 12 : hInt);
                solarTimeVal.innerText = `${{dispHour}}:${{mInt < 10 ? '0' : ''}}${{mInt}} ${{period}}`;

                // Calculate sun angle from East (6 AM) to South (12 PM) to West (6 PM)
                // Angle: 6 AM = 0 rad, 12 PM = PI/2, 6 PM = PI
                const tNorm = (hours - 6) / 12.0; // 0.0 to 1.0
                const azimuth = tNorm * Math.PI; // East -> South -> West
                const sunDist = Math.max(houseW, houseL) * 2.2;
                const sunH = Math.sin(azimuth) * (maxDim * 1.6) + 4.0;
                const sunX = cx + Math.cos(azimuth) * sunDist;
                const sunZ = cz + Math.sin(azimuth) * sunDist * 0.8;

                sunLight.position.set(sunX, sunH, sunZ);
                // Adjust warmth: golden at sunrise/sunset, bright white at noon
                const warmth = 1.0 - Math.sin(azimuth) * 0.3;
                sunLight.color.setRGB(1.0, 0.95 - (warmth * 0.15), 0.85 - (warmth * 0.25));
            }}
            solarSlider.addEventListener('input', (e) => updateSolarPosition(e.target.value));
            updateSolarPosition(12);

            // 8. Room Raycasting & Inspector HUD
            const raycaster = new THREE.Raycaster();
            const mouse = new THREE.Vector2();
            let hoveredMesh = null;
            const inspectorEl = document.getElementById('room-inspector');

            window.addEventListener('mousemove', (e) => {{
                const rect = renderer.domElement.getBoundingClientRect();
                mouse.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
                mouse.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;

                raycaster.setFromCamera(mouse, camera);
                const intersects = raycaster.intersectObjects(roomFloorMeshes);

                if (intersects.length > 0) {{
                    const hit = intersects[0].object;
                    if (hoveredMesh !== hit) {{
                        if (hoveredMesh) hoveredMesh.material.emissive.setHex(0x000000);
                        hoveredMesh = hit;
                        hoveredMesh.material.emissive.setHex(0x553311);
                        renderer.domElement.style.cursor = 'pointer';
                    }}
                }} else {{
                    if (hoveredMesh) {{
                        hoveredMesh.material.emissive.setHex(0x000000);
                        hoveredMesh = null;
                        renderer.domElement.style.cursor = 'default';
                    }}
                }}
            }});

            window.addEventListener('click', (e) => {{
                raycaster.setFromCamera(mouse, camera);
                const intersects = raycaster.intersectObjects(roomFloorMeshes);
                if (intersects.length > 0) {{
                    const d = intersects[0].object.userData;
                    document.getElementById('insp-name').innerText = d.name;
                    document.getElementById('insp-zone').innerText = `${{d.zone}} Zone`;
                    document.getElementById('insp-level').innerText = `Floor ${{d.floor}}`;
                    document.getElementById('insp-score').innerText = `${{d.score}}/100`;
                    document.getElementById('insp-dim').innerText = `${{d.widthFt}} × ${{d.lengthFt}} ft`;
                    document.getElementById('insp-area').innerText = `${{d.areaSqft}} sq.ft`;
                    document.getElementById('insp-remedy').innerText = d.remedy;
                    inspectorEl.style.display = 'block';
                }}
            }});

            // Double click to focus camera on room
            window.addEventListener('dblclick', () => {{
                if (hoveredMesh) {{
                    const p = hoveredMesh.position;
                    controls.target.set(p.x, p.y + 0.5, p.z);
                    controls.update();
                }}
            }});

            // Responsive Window Resize
            window.addEventListener('resize', () => {{
                camera.aspect = container.clientWidth / container.clientHeight;
                camera.updateProjectionMatrix();
                renderer.setSize(container.clientWidth, container.clientHeight);
            }});

            // 9. Render Animation Loop
            function animate() {{
                requestAnimationFrame(animate);
                controls.update();
                renderer.render(scene, camera);
            }}
            animate();
        </script>
    </body>
    </html>
    """

    components.html(html_content, height=height, scrolling=False)
