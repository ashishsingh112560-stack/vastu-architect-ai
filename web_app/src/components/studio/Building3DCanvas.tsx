"use client";

import React, { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { CSS2DObject, CSS2DRenderer } from "three/examples/jsm/renderers/CSS2DRenderer.js";
import { FloorPlanData, RoomData, ThemeMode } from "../../lib/types";

interface Building3DCanvasProps {
  floorplan: FloorPlanData;
  activeFloor: number | "all";
  selectedRoomId: string | null;
  theme: ThemeMode;
  onSelectRoom: (room: RoomData) => void;
}

export default function Building3DCanvas({
  floorplan,
  activeFloor,
  selectedRoomId,
  theme,
  onSelectRoom,
}: Building3DCanvasProps) {
  const mountRef = useRef<HTMLDivElement | null>(null);
  const [viewMode, setViewMode] = useState<"rendered" | "wireframe" | "exploded">("rendered");
  const [solarHour, setSolarHour] = useState(10.5);
  const [showLabels, setShowLabels] = useState(true);

  useEffect(() => {
    const container = mountRef.current;
    if (!container) return;

    const width = container.clientWidth || 560;
    const height = 380;

    const scene = new THREE.Scene();
    const wM = floorplan.plot.width_m || floorplan.plot.plot_width * 0.3048;
    const lM = floorplan.plot.length_m || floorplan.plot.plot_length * 0.3048;

    const camera = new THREE.PerspectiveCamera(42, width / height, 0.1, 200);
    camera.position.set(wM * 1.4, Math.max(wM, lM) * 1.1, lM * 1.5);

    const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;

    const labelRenderer = new CSS2DRenderer();
    labelRenderer.setSize(width, height);
    labelRenderer.domElement.style.position = "absolute";
    labelRenderer.domElement.style.top = "0";
    labelRenderer.domElement.style.left = "0";
    labelRenderer.domElement.style.pointerEvents = "none";

    container.innerHTML = "";
    container.appendChild(renderer.domElement);
    container.appendChild(labelRenderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.target.set(wM / 2, 1.5, lM / 2);

    const amb = new THREE.AmbientLight(0xfff6e5, theme === "vellum" ? 0.9 : 0.65);
    scene.add(amb);

    const sun = new THREE.DirectionalLight(0xffe0b2, 1.35);
    sun.castShadow = true;
    sun.shadow.mapSize.set(1024, 1024);
    const angle = ((solarHour - 6) / 12) * Math.PI;
    sun.position.set(wM / 2 + Math.cos(angle) * 20, 4 + Math.sin(angle) * 22, lM / 2 + 12);
    scene.add(sun);

    // Transparent ShadowMaterial ground plane
    const shadowPlane = new THREE.Mesh(
      new THREE.PlaneGeometry(wM * 3, lM * 3),
      new THREE.ShadowMaterial({ opacity: theme === "vellum" ? 0.22 : 0.42 })
    );
    shadowPlane.rotation.x = -Math.PI / 2;
    shadowPlane.position.set(wM / 2, 0, lM / 2);
    shadowPlane.receiveShadow = true;
    scene.add(shadowPlane);

    // Raised Stone Plinth
    const plinth = new THREE.Mesh(
      new THREE.BoxGeometry(wM + 0.4, 0.46, lM + 0.4),
      new THREE.MeshStandardMaterial({ color: 0xc9b79c, roughness: 0.88 })
    );
    plinth.position.set(wM / 2, 0.23, lM / 2);
    plinth.receiveShadow = true;
    plinth.castShadow = true;
    scene.add(plinth);

    const clickMeshes: THREE.Mesh[] = [];
    const floorH = 3.0;
    const isWire = viewMode === "wireframe";
    const isExploded = viewMode === "exploded";

    const visibleFloors =
      activeFloor === "all" || isExploded
        ? Array.from(new Set(floorplan.rooms.map((r) => r.floor))).sort()
        : [activeFloor];

    visibleFloors.forEach((fl, fIdx) => {
      const fGroup = new THREE.Group();
      const baseY = 0.46 + fIdx * (isExploded ? floorH * 1.85 : floorH);
      fGroup.position.y = baseY;
      scene.add(fGroup);

      const flRooms = floorplan.rooms.filter((r) => r.floor === fl);
      flRooms.forEach((r) => {
        const isSel = r.id === selectedRoomId;
        const wallH = r.name.toLowerCase().includes("corridor") ? 1.1 : r.room_type === "Balcony" ? 1.05 : 2.55;
        const wallT = 0.14;
        const cx = r.x + r.width / 2;
        const cz = r.y + r.length / 2;

        const floorColor =
          r.room_type === "Swimming Pool"
            ? 0x3aa0d8
            : r.room_type === "Home Movie Theater"
            ? 0x3b314d
            : isSel
            ? 0xe8c77b
            : 0xf4ecda;

        const slab = new THREE.Mesh(
          new THREE.BoxGeometry(r.width, 0.08, r.length),
          new THREE.MeshStandardMaterial({ color: floorColor, roughness: 0.78, wireframe: isWire })
        );
        slab.position.set(cx, 0.04, cz);
        slab.receiveShadow = true;
        slab.userData = { room: r };
        clickMeshes.push(slab);
        fGroup.add(slab);

        const wallColor = isSel ? 0xb58225 : theme === "vellum" ? 0xe7dec8 : 0x2b3342;
        const wallMat = new THREE.MeshStandardMaterial({
          color: wallColor,
          roughness: 0.75,
          wireframe: isWire,
          transparent: viewMode === "rendered",
          opacity: viewMode === "rendered" ? 0.92 : 1,
        });

        // North & West/East walls (split at doorway/archway openings + smart front-wall cutaway)
        const floorDoors = (floorplan.doors || []).filter((d) => (d.floor || 1) === (r.floor || 1));
        const DOOR_OPEN_H = 2.1;
        const addSplitWall = (horiz: boolean, axisWorld: number, fixedCoord: number, spanLen: number, centerOffset: number) => {
          const openings: Array<[number, number]> = [];
          for (const d of floorDoors) {
            if (horiz) {
              if (Math.abs(d.y - axisWorld) < 0.25 && d.x >= r.x - 0.15 && d.x <= r.x + r.width + 0.15) {
                const lc = d.x - cx;
                openings.push([lc - d.width / 2, lc + d.width / 2]);
              }
            } else {
              if (Math.abs(d.x - axisWorld) < 0.25 && d.y >= r.y - 0.15 && d.y <= r.y + r.length + 0.15) {
                const lc = d.y - cz;
                openings.push([lc - d.width / 2, lc + d.width / 2]);
              }
            }
          }
          openings.sort((a, b) => a[0] - b[0]);
          const pushSeg = (s0: number, s1: number, segH: number, baseY: number) => {
            const len = s1 - s0;
            if (len < 0.08) return;
            const mid = (s0 + s1) / 2;
            const geo = horiz
              ? new THREE.BoxGeometry(len, segH, wallT)
              : new THREE.BoxGeometry(wallT, segH, len);
            const m = new THREE.Mesh(geo, wallMat);
            m.position.set(
              horiz ? cx + mid : fixedCoord,
              baseY + segH / 2,
              horiz ? fixedCoord : cz + mid
            );
            m.castShadow = true;
            fGroup.add(m);
          };
          let cursor = -spanLen / 2;
          const end = spanLen / 2;
          for (const [o0, o1] of openings) {
            const c0 = Math.max(-spanLen / 2, o0);
            const c1 = Math.min(spanLen / 2, o1);
            if (c1 <= c0) continue;
            if (c0 > cursor + 0.05) pushSeg(cursor, c0, wallH, 0);
            if (wallH > DOOR_OPEN_H + 0.05) pushSeg(c0, c1, wallH - DOOR_OPEN_H, DOOR_OPEN_H);
            cursor = Math.max(cursor, c1);
          }
          if (end > cursor + 0.05) pushSeg(cursor, end, wallH, 0);
          void centerOffset;
        };

        addSplitWall(true, r.y, r.y + wallT / 2, r.width, cx);
        addSplitWall(false, r.x, r.x + wallT / 2, r.length, cz);
        addSplitWall(false, r.x + r.width, r.x + r.width - wallT / 2, r.length, cz);

        // Chajja sunshade + window glaze on exterior rooms
        if (r.room_type !== "Swimming Pool" && r.room_type !== "Balcony" && !r.name.toLowerCase().includes("corridor")) {
          const chajja = new THREE.Mesh(
            new THREE.BoxGeometry(Math.min(1.4, r.width * 0.45), 0.08, 0.35),
            new THREE.MeshStandardMaterial({ color: 0xb84a27 })
          );
          chajja.position.set(cx, wallH * 0.78, r.y - 0.12);
          fGroup.add(chajja);
        }

        // Staircase 3D steps
        if (r.room_type === "Staircase") {
          for (let s = 0; s < 8; s++) {
            const step = new THREE.Mesh(
              new THREE.BoxGeometry(r.width * 0.65, 0.18, r.length / 9),
              new THREE.MeshStandardMaterial({ color: 0x8b6239 })
            );
            step.position.set(cx, 0.18 + s * 0.28, r.y + (s + 1) * (r.length / 9.5));
            fGroup.add(step);
          }
        }

        if (showLabels) {
          const div = document.createElement("div");
          div.textContent = r.name;
          div.style.cssText =
            "font-family:JetBrains Mono,monospace;font-size:10px;padding:2px 6px;border-radius:4px;background:rgba(246,241,227,0.88);color:#1E1B18;border:1px solid rgba(30,27,24,0.2);white-space:nowrap;";
          const lbl = new CSS2DObject(div);
          lbl.position.set(cx, wallH + 0.25, cz);
          fGroup.add(lbl);
        }
      });
    });

    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    const onClick = (ev: MouseEvent) => {
      const rect = renderer.domElement.getBoundingClientRect();
      pointer.x = ((ev.clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((ev.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);
      const hits = raycaster.intersectObjects(clickMeshes);
      if (hits.length > 0) {
        const room = hits[0].object.userData?.room as RoomData | undefined;
        if (room) onSelectRoom(room);
      }
    };
    renderer.domElement.addEventListener("click", onClick);

    let raf = 0;
    const animate = () => {
      raf = requestAnimationFrame(animate);
      controls.update();
      renderer.render(scene, camera);
      labelRenderer.render(scene, camera);
    };
    animate();

    return () => {
      cancelAnimationFrame(raf);
      renderer.domElement.removeEventListener("click", onClick);
      controls.dispose();
      renderer.dispose();
    };
  }, [floorplan, activeFloor, selectedRoomId, theme, viewMode, solarHour, showLabels, onSelectRoom]);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
        <div style={{ display: "flex", gap: 6 }}>
          {(["rendered", "wireframe", "exploded"] as const).map((m) => (
            <button
              key={m}
              type="button"
              onClick={() => setViewMode(m)}
              className="font-mono-tech"
              style={{
                padding: "4px 10px",
                borderRadius: 6,
                fontSize: "0.7rem",
                fontWeight: 700,
                border: "1px solid var(--hairline)",
                background: viewMode === m ? "var(--primary)" : "var(--bg)",
                color: viewMode === m ? "#FAF7EE" : "var(--ink)",
                cursor: "pointer",
                textTransform: "uppercase",
              }}
            >
              {m}
            </button>
          ))}
          <button
            type="button"
            onClick={() => setShowLabels((v) => !v)}
            className="font-mono-tech"
            style={{
              padding: "4px 10px",
              borderRadius: 6,
              fontSize: "0.7rem",
              border: "1px solid var(--hairline)",
              background: "var(--bg)",
              color: "var(--ink)",
              cursor: "pointer",
            }}
          >
            {showLabels ? "🏷️ Labels On" : "🏷️ Labels Off"}
          </button>
        </div>

        <div className="font-mono-tech" style={{ display: "flex", alignItems: "center", gap: 6, fontSize: "0.7rem" }}>
          <span>☀️ {Math.floor(solarHour)}:00</span>
          <input
            type="range"
            min={6}
            max={18}
            step={0.5}
            value={solarHour}
            onChange={(e) => setSolarHour(parseFloat(e.target.value))}
          />
        </div>
      </div>

      <div
        ref={mountRef}
        style={{
          position: "relative",
          width: "100%",
          height: 380,
          borderRadius: 10,
          border: "1px solid var(--hairline)",
          background: "var(--bg)",
          overflow: "hidden",
        }}
      />
    </div>
  );
}
