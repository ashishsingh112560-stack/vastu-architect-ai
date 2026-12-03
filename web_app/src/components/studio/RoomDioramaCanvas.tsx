"use client";

import React, { useEffect, useRef } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { RoomData } from "../../lib/types";

interface RoomDioramaCanvasProps {
  room: RoomData | null;
  interiorStyle: string;
}

export default function RoomDioramaCanvas({ room, interiorStyle }: RoomDioramaCanvasProps) {
  const mountRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const container = mountRef.current;
    if (!container || !room) return;

    const width = container.clientWidth || 340;
    const height = 270;

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(42, width / height, 0.1, 100);
    camera.position.set(room.width * 1.35, 4.2, room.length * 1.35);

    const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

    container.innerHTML = "";
    container.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.autoRotate = true;
    controls.autoRotateSpeed = 1.2;

    scene.add(new THREE.AmbientLight(0xfff5e4, 0.95));
    const dir = new THREE.DirectionalLight(0xffdfb0, 1.15);
    dir.position.set(6, 10, 6);
    scene.add(dir);

    const group = new THREE.Group();
    scene.add(group);

    const woodColor = interiorStyle.includes("Teak") ? 0x6b3e26 : interiorStyle.includes("Japandi") ? 0xc2a37d : 0x8d7b68;
    const floor = new THREE.Mesh(
      new THREE.BoxGeometry(room.width, 0.14, room.length),
      new THREE.MeshStandardMaterial({ color: 0xe6dcc6, roughness: 0.7 })
    );
    group.add(floor);

    const wallMat = new THREE.MeshStandardMaterial({ color: 0xf6f1e3, roughness: 0.8 });
    const backW = new THREE.Mesh(new THREE.BoxGeometry(room.width, 2.2, 0.12), wallMat);
    backW.position.set(0, 1.1, -room.length / 2);
    group.add(backW);

    const sideW = new THREE.Mesh(new THREE.BoxGeometry(0.12, 2.2, room.length), wallMat);
    sideW.position.set(-room.width / 2, 1.1, 0);
    group.add(sideW);

    // Room-specific furniture diorama
    const rLow = room.room_type.toLowerCase();
    if (rLow.includes("bed")) {
      const bed = new THREE.Mesh(new THREE.BoxGeometry(1.8, 0.45, 2.0), new THREE.MeshStandardMaterial({ color: woodColor }));
      bed.position.set(0, 0.3, -0.3);
      group.add(bed);
      const mattress = new THREE.Mesh(new THREE.BoxGeometry(1.68, 0.22, 1.85), new THREE.MeshStandardMaterial({ color: 0xfbf8f1 }));
      mattress.position.set(0, 0.56, -0.3);
      group.add(mattress);
    } else if (rLow.includes("living")) {
      const sofa = new THREE.Mesh(new THREE.BoxGeometry(2.2, 0.65, 0.9), new THREE.MeshStandardMaterial({ color: 0xb84a27 }));
      sofa.position.set(0, 0.4, -0.5);
      group.add(sofa);
      const table = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.35, 0.65), new THREE.MeshStandardMaterial({ color: woodColor }));
      table.position.set(0, 0.25, 0.55);
      group.add(table);
    } else if (rLow.includes("kitchen")) {
      const counter = new THREE.Mesh(new THREE.BoxGeometry(room.width * 0.72, 0.88, 0.65), new THREE.MeshStandardMaterial({ color: 0x3b3834 }));
      counter.position.set(0, 0.5, -room.length / 2 + 0.45);
      group.add(counter);
    } else {
      const pedestal = new THREE.Mesh(new THREE.BoxGeometry(1.2, 0.5, 1.2), new THREE.MeshStandardMaterial({ color: woodColor }));
      pedestal.position.set(0, 0.32, 0);
      group.add(pedestal);
    }

    let raf = 0;
    const animate = () => {
      raf = requestAnimationFrame(animate);
      controls.update();
      renderer.render(scene, camera);
    };
    animate();

    return () => {
      cancelAnimationFrame(raf);
      controls.dispose();
      renderer.dispose();
    };
  }, [room, interiorStyle]);

  if (!room) {
    return (
      <div className="font-mono-tech" style={{ padding: 24, textAlign: "center", color: "var(--muted)", fontSize: "0.8rem" }}>
        Click any room in Window 1 or Window 2 to inspect its 3D interior diorama.
      </div>
    );
  }

  const wFt = (room.width * 3.28084).toFixed(1);
  const lFt = (room.length * 3.28084).toFixed(1);
  const areaSqft = Math.round(room.width * room.length * 10.7639);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
      <div
        ref={mountRef}
        style={{
          width: "100%",
          height: 270,
          borderRadius: 10,
          border: "1px solid var(--hairline)",
          background: "var(--bg)",
          overflow: "hidden",
        }}
      />
      <div style={{ fontSize: "0.82rem", display: "flex", flexDirection: "column", gap: 4 }}>
        <div className="font-syne" style={{ fontWeight: 800, fontSize: "1rem" }}>
          {room.name}
        </div>
        <div className="font-mono-tech" style={{ fontSize: "0.74rem", color: "var(--muted)" }}>
          {wFt}&apos; × {lFt}&apos; ({areaSqft} sq.ft) • Zone: {room.zone} • Vastu: {room.vastu_score}/100
        </div>
        <div style={{ fontSize: "0.78rem", color: "var(--muted)" }}>{room.vastu_remarks}</div>
      </div>
    </div>
  );
}
