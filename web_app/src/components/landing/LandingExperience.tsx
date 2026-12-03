"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import IntroCurtain from "./IntroCurtain";
import PavilionCanvas from "./PavilionCanvas";
import { ThemeMode } from "../../lib/types";

const PILLARS = [
  {
    num: "01 / DETERMINISTIC GEOMETRY",
    title: "Zero-Overlap Shapely Spatial Packing",
    desc: "Automated 2-bay × 4-band grid partitioning strictly inside Indian NBC 2016 setbacks with 3.5–4.5 ft walking corridors and aligned staircase shafts.",
    tags: ["SHAPELY VALIDATED", "NBC 2016 SETBACKS", "CORRIDOR SPINE"],
  },
  {
    num: "02 / VEDIC VASTU SHASTRA",
    title: "8-Zone Directional Quadrant Intelligence",
    desc: "Places Master Suite in South-West, Kitchen in Agni South-East, Puja in Ishanya North-East, and Sanitary shafts in Vayu North-West.",
    tags: ["8 VEDIC ZONES", "BRAHMASTHAN", "1-CLICK OPTIMIZER"],
  },
  {
    num: "03 / 3-WINDOW LIVE 3D",
    title: "Synchronized 2D CAD, 3D Model & Room Diorama",
    desc: "Click any room in 2D to isolate it in 3D with full-scale furniture, solar path shadows, smart cutaway walls, and interior theme materials.",
    tags: ["60 FPS THREE.JS", "SOLAR PATH", "INTERIOR DIORAMA"],
  },
  {
    num: "04 / BUDGET-DRIVEN UNLOCKING",
    title: "Smart Land + ₹ Gate & Fabrication Exports",
    desc: "Real-time land and budget eligibility locks for Parking, Pool & Home Cinema, plus ₹ Material BOQ, AutoCAD DXF, PDF Dossiers, and GLB.",
    tags: ["₹ INSTANT BOQ", "AUTOCAD DXF", "PDF + GLB"],
  },
];

const SPECIALISTS = [
  { emoji: "🏛️", title: "Chief Architect", desc: "Enforces 3.5–4.5 ft walking corridors, natural cross-ventilation & habitable aspect ratios." },
  { emoji: "🏗️", title: "Structural Engineer", desc: "Validates ≥7.5'×11' stacked staircase cores, wet-shaft alignment & ≤16 ft RCC spans." },
  { emoji: "🧱", title: "Master Builder", desc: "Verifies 9″ outer / 4.5″ inner brick walls, door swing clearances & ₹ Lakh BOQ fit." },
  { emoji: "🛋️", title: "Interior Designer", desc: "Audits full-scale furniture clearances: ≥9.5' bedrooms, ≥12' living & ≥5'×7' baths." },
];

const TEMPLATES = [
  { key: "starter", tier: "Starter Residence", name: "Starter 2BHK • ₹25L", specs: "25×45 ft • East • 1 Floor • Modern Minimalist" },
  { key: "duplex", tier: "Vedic Family Home", name: "Vastu 3BHK Duplex • ₹55L", specs: "30×50 ft • North • 2 Floors • Neo-Vedic Teak" },
  { key: "luxury", tier: "Flagship Estate (G+2)", name: "Luxury 4BHK Villa • ₹1.1Cr", specs: "40×60 ft • North • 3 Floors • Pool & Cinema" },
];

export default function LandingExperience() {
  const [theme, setTheme] = useState<ThemeMode>("vellum");
  const [specFocus, setSpecFocus] = useState(0);
  const [soundOn, setSoundOn] = useState(false);
  const [spot, setSpot] = useState({ x: 50, y: 35 });
  const crosshairRef = useRef<HTMLDivElement | null>(null);
  const audioRef = useRef<{ ctx: AudioContext; gain: GainNode } | null>(null);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
  }, [theme]);

  useEffect(() => {
    const onMove = (e: MouseEvent) => {
      if (crosshairRef.current) {
        crosshairRef.current.style.left = `${e.clientX}px`;
        crosshairRef.current.style.top = `${e.clientY}px`;
      }
      setSpot({
        x: Math.round((e.clientX / window.innerWidth) * 100),
        y: Math.round((e.clientY / window.innerHeight) * 100),
      });
    };
    window.addEventListener("mousemove", onMove, { passive: true });
    return () => window.removeEventListener("mousemove", onMove);
  }, []);

  const toggleSound = () => {
    if (!soundOn) {
      const Ctx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      if (!Ctx) return;
      if (!audioRef.current) {
        const ctx = new Ctx();
        const gain = ctx.createGain();
        gain.gain.value = 0.03;
        gain.connect(ctx.destination);
        [196.0, 293.66, 392.0].forEach((f) => {
          const osc = ctx.createOscillator();
          osc.type = "sine";
          osc.frequency.value = f;
          osc.connect(gain);
          osc.start();
        });
        audioRef.current = { ctx, gain };
      } else {
        audioRef.current.ctx.resume();
        audioRef.current.gain.gain.value = 0.03;
      }
      setSoundOn(true);
    } else {
      if (audioRef.current) audioRef.current.gain.gain.value = 0;
      setSoundOn(false);
    }
  };

  return (
    <div style={{ position: "relative", minHeight: "100vh", color: "var(--ink)" }}>
      <IntroCurtain />
      <PavilionCanvas />

      <div
        style={{
          position: "fixed",
          inset: 0,
          zIndex: 1,
          pointerEvents: "none",
          background: `radial-gradient(560px circle at ${spot.x}% ${spot.y}%, rgba(181,130,37,0.16), transparent 70%)`,
        }}
      />

      <div
        ref={crosshairRef}
        className="hidden md:block"
        style={{
          position: "fixed",
          width: 28,
          height: 28,
          borderRadius: "50%",
          border: "1.5px solid rgba(181,130,37,0.75)",
          transform: "translate(-50%, -50%)",
          pointerEvents: "none",
          zIndex: 80,
        }}
      />

      <header
        style={{
          position: "sticky",
          top: 0,
          zIndex: 50,
          background: "color-mix(in srgb, var(--bg) 92%, transparent)",
          backdropFilter: "blur(12px)",
          borderBottom: "1px solid var(--hairline)",
        }}
      >
        <div
          style={{
            maxWidth: 1200,
            margin: "0 auto",
            padding: "14px 24px",
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            gap: 16,
            flexWrap: "wrap",
          }}
        >
          <div className="font-syne" style={{ fontWeight: 800, fontSize: "1.05rem", display: "flex", alignItems: "center", gap: 8 }}>
            <span>🏛️</span>
            <span>
              VASTU ARCHITECT <span style={{ color: "var(--primary)" }}>AI</span>
            </span>
          </div>

          <nav style={{ display: "flex", alignItems: "center", gap: 18, flexWrap: "wrap" }}>
            <a href="#top-section" className="font-mono-tech" style={{ fontSize: "0.75rem", color: "var(--muted)", textDecoration: "none" }}>
              Top
            </a>
            <a href="#system-section" className="font-mono-tech" style={{ fontSize: "0.75rem", color: "var(--muted)", textDecoration: "none" }}>
              4-Core System
            </a>
            <a href="#specialist-team-section" className="font-mono-tech" style={{ fontSize: "0.75rem", color: "var(--muted)", textDecoration: "none" }}>
              4-Specialist Team
            </a>
            <button
              type="button"
              onClick={() => setTheme((t) => (t === "vellum" ? "dusk" : "vellum"))}
              className="font-mono-tech"
              style={{
                padding: "6px 12px",
                borderRadius: 6,
                border: "1px solid var(--hairline)",
                background: "var(--surface)",
                color: "var(--ink)",
                fontSize: "0.72rem",
                cursor: "pointer",
              }}
            >
              {theme === "vellum" ? "🌙 Dusk" : "📜 Vellum"}
            </button>
            <Link
              href="/studio"
              style={{
                padding: "9px 18px",
                borderRadius: 8,
                background: "var(--primary)",
                color: "#FAF7EE",
                fontWeight: 700,
                fontSize: "0.82rem",
                textDecoration: "none",
              }}
            >
              Enter Architectural Studio →
            </Link>
          </nav>
        </div>
      </header>

      <main id="top-section" style={{ position: "relative", zIndex: 2, maxWidth: 1200, margin: "0 auto", padding: "0 24px" }}>
        <section style={{ minHeight: "82vh", display: "flex", flexDirection: "column", justifyContent: "center", padding: "56px 0 36px" }}>
          <div className="font-mono-tech" style={{ fontSize: "0.75rem", color: "var(--primary)", fontWeight: 700, letterSpacing: "0.1em", marginBottom: 14 }}>
            🧭 VEDIC VASTU SHASTRA • NBC 2016 • REAL-TIME 3D
          </div>
          <h1 className="font-display" style={{ fontSize: "clamp(2.4rem, 5vw, 4.1rem)", fontWeight: 800, lineHeight: 1.08, maxWidth: 820, marginBottom: 18 }}>
            Sacred Geometry Meets <span style={{ color: "var(--primary)" }}>Deterministic</span> Spatial Engineering.
          </h1>
          <p style={{ fontSize: "1.08rem", lineHeight: 1.65, color: "var(--muted)", maxWidth: 680, marginBottom: 28 }}>
            Generate zero-overlap residential blueprints, audit Vedic energy quadrants, and step inside every room with a synchronized 3-window 2D CAD, floor-isolated 3D, and furnished interior studio.
          </p>

          <div style={{ display: "flex", gap: 14, flexWrap: "wrap", marginBottom: 38 }}>
            <Link
              href="/studio"
              style={{
                padding: "14px 28px",
                borderRadius: 10,
                background: "var(--primary)",
                color: "#FAF7EE",
                fontWeight: 700,
                fontSize: "0.95rem",
                textDecoration: "none",
              }}
            >
              Enter Architectural Studio →
            </Link>
            <a
              href="#system-section"
              style={{
                padding: "14px 24px",
                borderRadius: 10,
                border: "1px solid var(--hairline)",
                background: "var(--surface)",
                color: "var(--ink)",
                fontWeight: 600,
                fontSize: "0.95rem",
                textDecoration: "none",
              }}
            >
              Explore System ↓
            </a>
          </div>

          <div
            className="font-mono-tech"
            style={{
              background: "var(--surface)",
              border: "1px solid var(--hairline)",
              borderRadius: 10,
              padding: "14px 20px",
              display: "flex",
              justifyContent: "space-between",
              flexWrap: "wrap",
              gap: 14,
              fontSize: "0.75rem",
              fontWeight: 600,
            }}
          >
            <span>08 VEDIC ZONES</span>
            <span style={{ color: "var(--primary)" }}>•</span>
            <span>NBC 2016 COMPLIANT</span>
            <span style={{ color: "var(--primary)" }}>•</span>
            <span>3-WINDOW LIVE 3D</span>
            <span style={{ color: "var(--primary)" }}>•</span>
            <span>₹ INSTANT BOQ</span>
            <span style={{ color: "var(--primary)" }}>•</span>
            <span>AUTOCAD DXF + GLB</span>
          </div>
        </section>

        <section id="system-section" style={{ padding: "56px 0" }}>
          <div className="font-mono-tech" style={{ fontSize: "0.74rem", color: "var(--accent)", fontWeight: 700, letterSpacing: "0.1em" }}>
            SPATIAL SYNTHESIS PIPELINE
          </div>
          <h2 className="font-syne" style={{ fontSize: "1.95rem", fontWeight: 800, margin: "8px 0 26px" }}>
            Four Pillars of Autonomous Residence Design
          </h2>

          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: 20 }}>
            {PILLARS.map((p) => (
              <div
                key={p.num}
                style={{
                  background: "var(--surface)",
                  border: "1px solid var(--hairline)",
                  borderRadius: 14,
                  padding: 26,
                  boxShadow: "0 8px 24px rgba(30,27,24,0.06)",
                }}
              >
                <div className="font-mono-tech" style={{ fontSize: "0.74rem", color: "var(--primary)", fontWeight: 700, marginBottom: 10 }}>
                  {p.num}
                </div>
                <h3 className="font-syne" style={{ fontSize: "1.2rem", fontWeight: 800, marginBottom: 10 }}>
                  {p.title}
                </h3>
                <p style={{ fontSize: "0.92rem", lineHeight: 1.6, color: "var(--muted)", marginBottom: 16 }}>
                  {p.desc}
                </p>
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                  {p.tags.map((t) => (
                    <span
                      key={t}
                      className="font-mono-tech"
                      style={{
                        fontSize: "0.68rem",
                        padding: "3px 9px",
                        borderRadius: 5,
                        border: "1px solid rgba(181,130,37,0.3)",
                        color: "var(--accent)",
                        background: "rgba(181,130,37,0.09)",
                      }}
                    >
                      {t}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </section>

        <section id="specialist-team-section" style={{ padding: "48px 0 84px", borderTop: "1px solid var(--hairline)" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12, marginBottom: 20 }}>
            <div>
              <div className="font-mono-tech" style={{ fontSize: "0.74rem", color: "var(--accent)", fontWeight: 700 }}>
                4-SPECIALIST MASTER TEAM
              </div>
              <h2 className="font-syne" style={{ fontSize: "1.85rem", fontWeight: 800 }}>
                Autonomous Multi-Disciplinary Sign-Off
              </h2>
            </div>
            <button
              type="button"
              onClick={() => setSpecFocus((i) => (i + 1) % SPECIALISTS.length)}
              className="font-mono-tech"
              style={{
                padding: "8px 14px",
                borderRadius: 8,
                border: "1px solid var(--hairline)",
                background: "var(--surface)",
                color: "var(--ink)",
                fontSize: "0.75rem",
                fontWeight: 700,
                cursor: "pointer",
              }}
            >
              Cycle 3D Focus →
            </button>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 14, marginBottom: 32 }}>
            {SPECIALISTS.map((sp, idx) => (
              <div
                key={sp.title}
                onClick={() => setSpecFocus(idx)}
                style={{
                  background: "var(--surface)",
                  border: idx === specFocus ? "1.5px solid var(--primary)" : "1px solid var(--hairline)",
                  borderRadius: 12,
                  padding: 18,
                  cursor: "pointer",
                  transform: idx === specFocus ? "translateY(-4px)" : "none",
                  transition: "all 0.25s ease",
                }}
              >
                <div style={{ fontSize: "1.35rem" }}>{sp.emoji}</div>
                <div className="font-syne" style={{ fontWeight: 800, margin: "6px 0 4px" }}>
                  {sp.title}
                </div>
                <div style={{ fontSize: "0.82rem", color: "var(--muted)", lineHeight: 1.45 }}>{sp.desc}</div>
              </div>
            ))}
          </div>

          <div
            style={{
              background: "var(--surface)",
              border: "1px solid var(--hairline)",
              borderRadius: 16,
              padding: 32,
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", flexWrap: "wrap", gap: 12, marginBottom: 22 }}>
              <div>
                <div className="font-mono-tech" style={{ fontSize: "0.74rem", color: "var(--primary)", fontWeight: 700 }}>
                  READY TO DESIGN
                </div>
                <h3 className="font-syne" style={{ fontSize: "1.65rem", fontWeight: 800 }}>
                  Quick-Launch Residence Templates
                </h3>
              </div>
              <Link
                href="/studio"
                style={{
                  padding: "12px 24px",
                  borderRadius: 10,
                  background: "var(--primary)",
                  color: "#FAF7EE",
                  fontWeight: 700,
                  textDecoration: "none",
                }}
              >
                Launch Main Working Area →
              </Link>
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: 16 }}>
              {TEMPLATES.map((tpl) => (
                <Link
                  key={tpl.key}
                  href={`/studio?preset=${tpl.key}`}
                  style={{
                    background: "var(--bg)",
                    border: "1px solid var(--hairline)",
                    borderRadius: 12,
                    padding: 18,
                    textDecoration: "none",
                    color: "var(--ink)",
                    display: "flex",
                    flexDirection: "column",
                    gap: 10,
                  }}
                >
                  <span className="font-mono-tech" style={{ fontSize: "0.68rem", color: "var(--accent)", textTransform: "uppercase" }}>
                    {tpl.tier}
                  </span>
                  <span className="font-syne" style={{ fontSize: "1.06rem", fontWeight: 800 }}>
                    {tpl.name}
                  </span>
                  <span className="font-mono-tech" style={{ fontSize: "0.74rem", color: "var(--muted)" }}>
                    {tpl.specs}
                  </span>
                  <span style={{ fontSize: "0.82rem", fontWeight: 700, color: "var(--primary)" }}>
                    Load Template →
                  </span>
                </Link>
              ))}
            </div>
          </div>
        </section>
      </main>

      <button
        type="button"
        onClick={toggleSound}
        className="font-mono-tech"
        style={{
          position: "fixed",
          right: 22,
          bottom: 22,
          zIndex: 60,
          padding: "8px 14px",
          borderRadius: 999,
          border: "1px solid var(--hairline)",
          background: "var(--surface)",
          color: "var(--ink)",
          fontSize: "0.72rem",
          fontWeight: 700,
          cursor: "pointer",
        }}
      >
        {soundOn ? "🔊 Atelier Sound" : "🔇 Sound Off"}
      </button>
    </div>
  );
}
