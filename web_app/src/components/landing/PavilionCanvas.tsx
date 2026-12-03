"use client";

import React, { useEffect, useRef } from "react";
import * as THREE from "three";

export default function PavilionCanvas() {
  const mountRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const container = mountRef.current;
    if (!container) return;

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(40, window.innerWidth / window.innerHeight, 0.1, 200);
    camera.position.set(16, 12, 18);
    camera.lookAt(0, 1.8, 0);

    const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    container.innerHTML = "";
    container.appendChild(renderer.domElement);

    const amb = new THREE.AmbientLight(0xfff7e6, 0.9);
    scene.add(amb);
    const sun = new THREE.DirectionalLight(0xffdfb0, 1.3);
    sun.position.set(12, 22, 14);
    scene.add(sun);

    const houseGroup = new THREE.Group();
    scene.add(houseGroup);

    const floor1 = new THREE.Group();
    const floor2 = new THREE.Group();
    const roof = new THREE.Group();
    houseGroup.add(floor1, floor2, roof);

    const slabMat = new THREE.MeshStandardMaterial({ color: 0xded3b8, roughness: 0.85 });
    const wallMat = new THREE.MeshStandardMaterial({ color: 0xf6f1e3, roughness: 0.72 });
    const accentMat = new THREE.MeshStandardMaterial({ color: 0xb84a27, roughness: 0.55 });
    const glassMat = new THREE.MeshStandardMaterial({ color: 0x6ba8c9, transparent: true, opacity: 0.55 });

    const plinth = new THREE.Mesh(new THREE.BoxGeometry(9.2, 0.4, 12.2), slabMat);
    plinth.position.y = 0.2;
    floor1.add(plinth);

    const f1Box = new THREE.Mesh(new THREE.BoxGeometry(8.2, 2.8, 10.6), wallMat);
    f1Box.position.y = 1.8;
    floor1.add(f1Box);

    const f2Slab = new THREE.Mesh(new THREE.BoxGeometry(8.8, 0.3, 11.2), slabMat);
    f2Slab.position.y = 3.35;
    floor2.add(f2Slab);

    const f2Box = new THREE.Mesh(new THREE.BoxGeometry(7.6, 2.7, 9.6), wallMat);
    f2Box.position.y = 4.85;
    floor2.add(f2Box);

    const balconyGlass = new THREE.Mesh(new THREE.BoxGeometry(4.4, 1.0, 0.12), glassMat);
    balconyGlass.position.set(0, 4.0, 5.4);
    floor2.add(balconyGlass);

    const roofSlab = new THREE.Mesh(new THREE.BoxGeometry(8.4, 0.28, 10.2), slabMat);
    roofSlab.position.y = 6.34;
    roof.add(roofSlab);

    const pergola = new THREE.Mesh(new THREE.BoxGeometry(4.2, 0.16, 4.2), accentMat);
    pergola.position.set(-1.5, 6.65, 1.8);
    roof.add(pergola);

    const grid = new THREE.GridHelper(28, 28, 0xb58225, 0xcbbfa6);
    grid.position.y = 0.01;
    scene.add(grid);

    let scrollNorm = 0;
    let cursorX = 0;
    let cursorY = 0;

    const onScroll = () => {
      const maxS = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
      scrollNorm = Math.min(1, Math.max(0, window.scrollY / maxS));
    };
    const onMove = (e: MouseEvent) => {
      cursorX = (e.clientX / window.innerWidth - 0.5) * 2;
      cursorY = (e.clientY / window.innerHeight - 0.5) * 2;
    };
    const onResize = () => {
      camera.aspect = window.innerWidth / window.innerHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(window.innerWidth, window.innerHeight);
    };

    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("mousemove", onMove, { passive: true });
    window.addEventListener("resize", onResize);

    let raf = 0;
    const animate = () => {
      raf = requestAnimationFrame(animate);
      const explode = scrollNorm > 0.25 && scrollNorm < 0.78 ? Math.sin(((scrollNorm - 0.25) / 0.53) * Math.PI) * 2.6 : 0;
      floor2.position.y += (explode - floor2.position.y) * 0.08;
      roof.position.y += (explode * 1.9 - roof.position.y) * 0.08;

      const targetRotY = -0.5 + scrollNorm * Math.PI * 0.85 + cursorX * 0.18;
      houseGroup.rotation.y += (targetRotY - houseGroup.rotation.y) * 0.06;
      houseGroup.rotation.x += (cursorY * 0.05 - houseGroup.rotation.x) * 0.06;
      renderer.render(scene, camera);
    };
    animate();

    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("mousemove", onMove);
      window.removeEventListener("resize", onResize);
      renderer.dispose();
    };
  }, []);

  return (
    <div
      ref={mountRef}
      style={{
        position: "fixed",
        inset: 0,
        zIndex: 0,
        pointerEvents: "none",
        opacity: 0.42,
      }}
    />
  );
}
