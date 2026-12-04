"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  analyzeUploadedMap,
  checkApiHealth,
  downloadExportArtifact,
  generateDesign,
  optimizeVastuDesign,
  parseArchitectPrompt,
} from "../../lib/api";
import { evaluateEligibilityFallback } from "../../lib/fallbackEngine";
import {
  CompassDirection,
  GenerateResponse,
  MapAnalysisResponse,
  PlotConfig,
  RoomData,
  ThemeMode,
} from "../../lib/types";
import FloorPlan2DSvg from "./FloorPlan2DSvg";
import Building3DCanvas from "./Building3DCanvas";
import RoomDioramaCanvas from "./RoomDioramaCanvas";

const FACING_OPTIONS: CompassDirection[] = [
  "North",
  "North-East",
  "East",
  "South-East",
  "South",
  "South-West",
  "West",
  "North-West",
];

const INTERIOR_STYLES = [
  "Neo-Vedic Teak & Brass",
  "Warm Japandi",
  "Contemporary Indian",
  "Modern Minimalist",
];

const PRESETS: Record<string, Partial<PlotConfig>> = {
  starter: {
    plot_width: 25,
    plot_length: 45,
    facing: "East",
    target_bhk: 2,
    target_bathrooms: 2,
    floors: 1,
    target_budget_lakhs: 25,
    include_parking: true,
    include_swimming_pool: false,
    include_home_theater: false,
    budget_tier: "Economy",
    interior_style: "Modern Minimalist",
  },
  duplex: {
    plot_width: 30,
    plot_length: 50,
    facing: "North",
    target_bhk: 3,
    target_bathrooms: 3,
    floors: 2,
    target_budget_lakhs: 55,
    include_parking: true,
    include_swimming_pool: false,
    include_home_theater: false,
    budget_tier: "Standard",
    interior_style: "Neo-Vedic Teak & Brass",
  },
  luxury: {
    plot_width: 40,
    plot_length: 60,
    facing: "North",
    target_bhk: 4,
    target_bathrooms: 4,
    floors: 3,
    target_budget_lakhs: 110,
    include_parking: true,
    include_swimming_pool: true,
    include_home_theater: true,
    budget_tier: "Premium",
    interior_style: "Neo-Vedic Teak & Brass",
  },
};

const DEFAULT_CONFIG: PlotConfig = {
  plot_width: 30,
  plot_length: 50,
  unit: "feet",
  facing: "North",
  target_bhk: 3,
  target_bathrooms: 3,
  target_budget_lakhs: 55,
  floors: 2,
  include_parking: true,
  include_swimming_pool: false,
  include_home_theater: false,
  include_pooja_room: true,
  budget_tier: "Standard",
  interior_style: "Neo-Vedic Teak & Brass",
};

export default function StudioWorkspace() {
  const searchParams = useSearchParams();
  const [theme, setTheme] = useState<ThemeMode>("vellum");
  const [apiOnline, setApiOnline] = useState(false);
  const [config, setConfig] = useState<PlotConfig>(DEFAULT_CONFIG);
  const [design, setDesign] = useState<GenerateResponse | null>(null);
  const [activeFloor, setActiveFloor] = useState<number>(1);
  const [view3DFloor, setView3DFloor] = useState<number | "all">(1);
  const [selectedRoom, setSelectedRoom] = useState<RoomData | null>(null);
  const [promptText, setPromptText] = useState("");
  const [mapReport, setMapReport] = useState<MapAnalysisResponse | null>(null);
  const [mapNotice, setMapNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [activeTab, setActiveTab] = useState<"vastu" | "interior" | "nbc" | "boq" | "export">("vastu");
  const [optMessage, setOptMessage] = useState<string | null>(null);
  const [exportStatus, setExportStatus] = useState<string | null>(null);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
  }, [theme]);

  const eligibility = useMemo(
    () =>
      evaluateEligibilityFallback(
        config.plot_width,
        config.plot_length,
        config.floors,
        config.target_budget_lakhs,
        mapReport
      ),
    [config.plot_width, config.plot_length, config.floors, config.target_budget_lakhs, mapReport]
  );

  // Force-uncheck ineligible amenities automatically
  useEffect(() => {
    setConfig((prev) => {
      const nextPark = prev.include_parking && eligibility.parking.eligible;
      const nextPool = prev.include_swimming_pool && eligibility.pool.eligible;
      const nextTheater = prev.include_home_theater && eligibility.theater.eligible;
      const nextPooja = prev.include_pooja_room && eligibility.pooja.eligible;
      if (
        nextPark === prev.include_parking &&
        nextPool === prev.include_swimming_pool &&
        nextTheater === prev.include_home_theater &&
        nextPooja === prev.include_pooja_room
      ) {
        return prev;
      }
      return {
        ...prev,
        include_parking: nextPark,
        include_swimming_pool: nextPool,
        include_home_theater: nextTheater,
        include_pooja_room: nextPooja,
      };
    });
  }, [eligibility]);

  const runGenerate = useCallback(
    async (nextCfg: PlotConfig, nextMap: MapAnalysisResponse | null = mapReport) => {
      setBusy(true);
      try {
        const res = await generateDesign(nextCfg, nextMap);
        setDesign(res);
        setActiveFloor(1);
        setView3DFloor(1);
        setSelectedRoom(res.floorplan.rooms[0] || null);
      } finally {
        setBusy(false);
      }
    },
    [mapReport]
  );

  useEffect(() => {
    checkApiHealth().then((h) => setApiOnline(h.online));
    const presetKey = searchParams.get("preset");
    const initial = presetKey && PRESETS[presetKey] ? { ...DEFAULT_CONFIG, ...PRESETS[presetKey] } : DEFAULT_CONFIG;
    setConfig(initial);
    runGenerate(initial, null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handlePromptSynthesize = async () => {
    if (!promptText.trim()) return;
    setBusy(true);
    try {
      const parsed = await parseArchitectPrompt(promptText, config);
      setConfig(parsed);
      await runGenerate(parsed);
    } finally {
      setBusy(false);
    }
  };

  const handleMapUpload = async (file: File | null) => {
    if (!file) return;
    setBusy(true);
    try {
      const extras = [
        config.include_parking ? "parking" : "",
        config.include_swimming_pool ? "pool" : "",
        config.include_home_theater ? "theater" : "",
      ].filter(Boolean);
      const rpt = await analyzeUploadedMap(file, config.plot_width, config.plot_length, extras);
      setMapReport(rpt);
      setConfig((prev) => ({
        ...prev,
        plot_width: rpt.detected_width_ft || prev.plot_width,
        plot_length: rpt.detected_length_ft || prev.plot_length,
        facing: rpt.detected_facing || prev.facing,
      }));
    } finally {
      setBusy(false);
    }
  };

  const handleBuildFromMap = async () => {
    if (!mapReport) return;
    const elig = evaluateEligibilityFallback(
      mapReport.detected_width_ft,
      mapReport.detected_length_ft,
      Math.max(2, config.floors),
      config.target_budget_lakhs,
      mapReport
    );
    const nextCfg: PlotConfig = {
      ...config,
      plot_width: mapReport.detected_width_ft,
      plot_length: mapReport.detected_length_ft,
      facing: mapReport.detected_facing,
      floors: mapReport.feasibility?.staircase?.allowed ? Math.max(2, config.floors) : config.floors,
      include_parking: config.include_parking && elig.parking.eligible,
      include_swimming_pool: config.include_swimming_pool && elig.pool.eligible,
      include_home_theater: config.include_home_theater && elig.theater.eligible,
    };
    setConfig(nextCfg);
    await runGenerate(nextCfg, mapReport);
    setMapNotice(
      `Built from uploaded map (${nextCfg.plot_width}' × ${nextCfg.plot_length}', ${nextCfg.facing} facing) — blocked amenities automatically skipped.`
    );
  };

  const handleOptimizeVastu = async () => {
    setBusy(true);
    try {
      const res = await optimizeVastuDesign(config);
      setDesign(res);
      setOptMessage(res.explanation || "Vastu alignment optimized.");
    } finally {
      setBusy(false);
    }
  };

  const handleExport = async (fmt: "png" | "dxf" | "pdf" | "glb") => {
    setExportStatus(`Exporting ${fmt.toUpperCase()}...`);
    try {
      const { blob, filename } = await downloadExportArtifact(fmt, config);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
      setExportStatus(`Downloaded ${filename}`);
    } catch (err) {
      setExportStatus(err instanceof Error ? err.message : "Start FastAPI backend for binary CAD/PDF/GLB exports.");
    }
  };

  const floorplan = design?.floorplan;
  const specialists = design?.specialist_audit?.specialists || [];
  const floorList = floorplan ? Array.from(new Set(floorplan.rooms.map((r) => r.floor))).sort() : [1];

  return (
    <div style={{ minHeight: "100vh", color: "var(--ink)", paddingBottom: 48 }}>
      {/* TOP BAR */}
      <header
        style={{
          position: "sticky",
          top: 0,
          zIndex: 40,
          background: "color-mix(in srgb, var(--bg) 94%, transparent)",
          backdropFilter: "blur(10px)",
          borderBottom: "1px solid var(--hairline)",
        }}
      >
        <div
          style={{
            maxWidth: 1440,
            margin: "0 auto",
            padding: "12px 24px",
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            gap: 12,
            flexWrap: "wrap",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <span className="font-display" style={{ fontWeight: 800, fontSize: "1.2rem" }}>
              🏛️ VASTU ARCHITECT <span style={{ color: "var(--primary)" }}>AI</span>
            </span>
            <span
              className="font-mono-tech"
              style={{
                fontSize: "0.68rem",
                padding: "3px 8px",
                borderRadius: 999,
                border: "1px solid var(--hairline)",
                background: "var(--surface)",
                color: apiOnline ? "#2D6A4F" : "var(--accent)",
              }}
            >
              {apiOnline ? "● FASTAPI ONLINE" : "● CLIENT ENGINE"}
            </span>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <button
              type="button"
              onClick={() => setTheme((t) => (t === "vellum" ? "dusk" : "vellum"))}
              className="font-mono-tech"
              style={{
                padding: "7px 12px",
                borderRadius: 6,
                border: "1px solid var(--hairline)",
                background: "var(--surface)",
                color: "var(--ink)",
                fontSize: "0.74rem",
                cursor: "pointer",
              }}
            >
              {theme === "vellum" ? "🌙 Evening Dusk" : "📜 Vellum Plate"}
            </button>
            <Link
              href="/"
              className="font-mono-tech"
              style={{
                padding: "7px 14px",
                borderRadius: 6,
                border: "1px solid var(--hairline)",
                background: "var(--surface)",
                color: "var(--ink)",
                fontSize: "0.74rem",
                textDecoration: "none",
              }}
            >
              ← Overview
            </Link>
          </div>
        </div>
      </header>

      <div style={{ maxWidth: 1440, margin: "0 auto", padding: "18px 24px", display: "grid", gridTemplateColumns: "320px 1fr", gap: 20 }}>
        {/* LEFT SIDEBAR: CONFIGURATOR + MAP UPLOADER */}
        <aside style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          <div style={{ background: "var(--surface)", border: "1px solid var(--hairline)", borderRadius: 12, padding: 16 }}>
            <div className="font-syne" style={{ fontWeight: 800, fontSize: "0.95rem", marginBottom: 10 }}>
              📐 CAD Parameters
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 10 }}>
              <label style={{ fontSize: "0.74rem" }}>
                Width (ft)
                <input
                  type="number"
                  value={config.plot_width}
                  min={15}
                  max={200}
                  onChange={(e) => setConfig({ ...config, plot_width: Number(e.target.value) || 20 })}
                  style={{ width: "100%", padding: "6px 8px", borderRadius: 6, border: "1px solid var(--hairline)", background: "var(--bg)", color: "var(--ink)" }}
                />
              </label>
              <label style={{ fontSize: "0.74rem" }}>
                Length (ft)
                <input
                  type="number"
                  value={config.plot_length}
                  min={20}
                  max={250}
                  onChange={(e) => setConfig({ ...config, plot_length: Number(e.target.value) || 30 })}
                  style={{ width: "100%", padding: "6px 8px", borderRadius: 6, border: "1px solid var(--hairline)", background: "var(--bg)", color: "var(--ink)" }}
                />
              </label>
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 10 }}>
              <label style={{ fontSize: "0.74rem" }}>
                Facing
                <select
                  value={config.facing}
                  onChange={(e) => setConfig({ ...config, facing: e.target.value as CompassDirection })}
                  style={{ width: "100%", padding: "6px 8px", borderRadius: 6, border: "1px solid var(--hairline)", background: "var(--bg)", color: "var(--ink)" }}
                >
                  {FACING_OPTIONS.map((f) => (
                    <option key={f} value={f}>{f}</option>
                  ))}
                </select>
              </label>
              <label style={{ fontSize: "0.74rem" }}>
                Floors
                <select
                  value={config.floors}
                  onChange={(e) => setConfig({ ...config, floors: Number(e.target.value) })}
                  style={{ width: "100%", padding: "6px 8px", borderRadius: 6, border: "1px solid var(--hairline)", background: "var(--bg)", color: "var(--ink)" }}
                >
                  <option value={1}>1 (Ground)</option>
                  <option value={2}>2 Storeys</option>
                  <option value={3}>3 Storeys</option>
                </select>
              </label>
            </div>

            <label style={{ fontSize: "0.74rem", display: "block", marginBottom: 10 }}>
              Target Budget: <strong>₹{config.target_budget_lakhs}L</strong>
              <input
                type="range"
                min={15}
                max={250}
                step={5}
                value={config.target_budget_lakhs}
                onChange={(e) => setConfig({ ...config, target_budget_lakhs: Number(e.target.value) })}
                style={{ width: "100%" }}
              />
            </label>

            <label style={{ fontSize: "0.74rem", display: "block", marginBottom: 12 }}>
              Interior Theme
              <select
                value={config.interior_style}
                onChange={(e) => setConfig({ ...config, interior_style: e.target.value })}
                style={{ width: "100%", padding: "6px 8px", borderRadius: 6, border: "1px solid var(--hairline)", background: "var(--bg)", color: "var(--ink)" }}
              >
                {INTERIOR_STYLES.map((stName) => (
                  <option key={stName} value={stName}>{stName}</option>
                ))}
              </select>
            </label>

            <div style={{ display: "flex", flexDirection: "column", gap: 6, marginBottom: 10 }}>
              <span style={{ fontSize: "0.74rem", fontWeight: 700, color: "var(--muted)", textTransform: "uppercase", letterSpacing: "0.06em" }}>
                What do you want in your house? (Optional Custom Requirements)
              </span>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
                {[
                  ["+ Parking", "car parking"],
                  ["+ Pooja", "pooja room in North-East"],
                  ["+ Theater", "acoustic home theater"],
                  ["+ Pool", "swimming pool"],
                ].map(([lbl, phrase]) => (
                  <button
                    key={lbl}
                    type="button"
                    onClick={() => {
                      const cur = (config.custom_requirements || "").trim();
                      if (!cur.toLowerCase().includes(phrase.toLowerCase())) {
                        setConfig({
                          ...config,
                          custom_requirements: cur ? `${cur}, ${phrase}` : phrase,
                        });
                      }
                    }}
                    style={{
                      fontSize: "0.68rem",
                      padding: "3px 7px",
                      borderRadius: 999,
                      border: "1px solid var(--hairline)",
                      background: "transparent",
                      color: "var(--ink)",
                      cursor: "pointer",
                    }}
                  >
                    {lbl}
                  </button>
                ))}
              </div>
              <textarea
                rows={2}
                value={config.custom_requirements || ""}
                onChange={(e) => setConfig({ ...config, custom_requirements: e.target.value })}
                placeholder="e.g. Spacious Master Suite, Pooja room in NE, 2-car porch, duplex lounge…"
                style={{
                  width: "100%",
                  padding: "6px 8px",
                  borderRadius: 6,
                  border: "1px solid var(--hairline)",
                  background: "var(--bg)",
                  color: "var(--ink)",
                  fontSize: "0.78rem",
                  resize: "vertical",
                }}
              />
            </div>

            <button
              type="button"
              disabled={busy}
              onClick={() => runGenerate(config)}
              style={{
                width: "100%",
                padding: "10px 14px",
                borderRadius: 8,
                background: "var(--primary)",
                color: "#FAF7EE",
                fontWeight: 700,
                border: "none",
                cursor: "pointer",
              }}
            >
              {busy ? "Designing…" : "🚀 Generate My House"}
            </button>
          </div>

          {/* UPLOAD EXISTING HOUSE MAP */}
          <div style={{ background: "var(--surface)", border: "1px solid var(--hairline)", borderRadius: 12, padding: 16 }}>
            <div className="font-syne" style={{ fontWeight: 800, fontSize: "0.95rem", marginBottom: 6 }}>
              🗺️ Upload Existing House Map
            </div>
            <p style={{ fontSize: "0.74rem", color: "var(--muted)", marginBottom: 8 }}>
              Upload PNG / JPG / PDF to detect rooms, setbacks, and block infeasible additions.
            </p>
            <input
              type="file"
              accept=".png,.jpg,.jpeg,.pdf"
              onChange={(e) => handleMapUpload(e.target.files?.[0] || null)}
              style={{ width: "100%", fontSize: "0.74rem", marginBottom: 10 }}
            />

            {mapReport && (
              <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                <div className="font-mono-tech" style={{ fontSize: "0.72rem", color: "var(--muted)" }}>
                  Detected: <strong>{mapReport.detected_width_ft}&apos; × {mapReport.detected_length_ft}&apos;</strong> • {mapReport.detected_facing}
                </div>
                {Object.entries(mapReport.feasibility).map(([k, dec]) => (
                  <div key={k} style={{ fontSize: "0.74rem" }}>
                    {dec.allowed ? "✅" : "🚫"} <strong>{dec.item}:</strong>{" "}
                    <span style={{ color: "var(--muted)" }}>{dec.reason}</span>
                  </div>
                ))}
                <button
                  type="button"
                  onClick={handleBuildFromMap}
                  style={{
                    marginTop: 6,
                    width: "100%",
                    padding: "9px 12px",
                    borderRadius: 8,
                    background: "var(--primary)",
                    color: "#FAF7EE",
                    fontWeight: 700,
                    fontSize: "0.78rem",
                    border: "none",
                    cursor: "pointer",
                  }}
                >
                  🚀 Generate House From Uploaded Map
                </button>
              </div>
            )}
          </div>
        </aside>

        {/* MAIN WORKSPACE */}
        <main style={{ display: "flex", flexDirection: "column", gap: 16, minWidth: 0 }}>
          {mapNotice && (
            <div style={{ background: "var(--surface)", border: "1px solid var(--hairline)", borderLeft: "4px solid var(--primary)", borderRadius: 8, padding: "10px 14px", fontSize: "0.84rem" }}>
              {mapNotice}
            </div>
          )}

          {/* AI PROMPT + QUICK-START TEMPLATES */}
          <div style={{ background: "var(--surface)", border: "1px solid var(--hairline)", borderRadius: 12, padding: 14, display: "flex", flexDirection: "column", gap: 10 }}>
            <div style={{ display: "flex", gap: 8 }}>
              <input
                type="text"
                value={promptText}
                onChange={(e) => setPromptText(e.target.value)}
                placeholder="Describe your house (e.g. '40x60 North 4BHK duplex with pool and theater at 110L')"
                style={{ flex: 1, padding: "9px 12px", borderRadius: 8, border: "1px solid var(--hairline)", background: "var(--bg)", color: "var(--ink)", fontSize: "0.85rem" }}
              />
              <button
                type="button"
                onClick={handlePromptSynthesize}
                style={{ padding: "9px 16px", borderRadius: 8, background: "var(--primary)", color: "#FAF7EE", fontWeight: 700, border: "none", cursor: "pointer" }}
              >
                ✨ Synthesize
              </button>
            </div>

            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
              {Object.entries(PRESETS).map(([key, p]) => (
                <button
                  key={key}
                  type="button"
                  onClick={() => {
                    const next = { ...config, ...p };
                    setConfig(next);
                    runGenerate(next);
                  }}
                  className="font-mono-tech"
                  style={{
                    padding: "6px 12px",
                    borderRadius: 6,
                    border: "1px solid var(--hairline)",
                    background: "var(--bg)",
                    color: "var(--ink)",
                    fontSize: "0.72rem",
                    cursor: "pointer",
                  }}
                >
                  ⚡ {key.toUpperCase()} ({p.plot_width}×{p.plot_length} • ₹{p.target_budget_lakhs}L)
                </button>
              ))}
            </div>

            {/* HARD LAND + BUDGET AMENITY CHECKBOXES */}
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(190px, 1fr))", gap: 8, paddingTop: 4 }}>
              {(
                [
                  { k: "parking", label: "🚗 Car Parking", field: "include_parking" as const },
                  { k: "pool", label: "🏊 Swimming Pool", field: "include_swimming_pool" as const },
                  { k: "theater", label: "🎬 Home Cinema", field: "include_home_theater" as const },
                  { k: "pooja", label: "🕉️ Sacred Pooja", field: "include_pooja_room" as const },
                ] as const
              ).map((item) => {
                const e = eligibility[item.k];
                return (
                  <label
                    key={item.k}
                    title={e.reason}
                    style={{
                      display: "flex",
                      alignItems: "center",
                      gap: 6,
                      fontSize: "0.76rem",
                      padding: "6px 8px",
                      borderRadius: 6,
                      border: "1px solid var(--hairline)",
                      background: "var(--bg)",
                      opacity: e.eligible ? 1 : 0.65,
                      cursor: e.eligible ? "pointer" : "not-allowed",
                    }}
                  >
                    <input
                      type="checkbox"
                      checked={Boolean(config[item.field]) && e.eligible}
                      disabled={!e.eligible}
                      onChange={(ev) => setConfig({ ...config, [item.field]: ev.target.checked })}
                    />
                    <span>
                      {e.eligible ? `${item.label} (✓ Eligible)` : `🔒 ${item.label.slice(2)} (${e.reason})`}
                    </span>
                  </label>
                );
              })}
            </div>
          </div>

          {/* 4-SPECIALIST MASTER TEAM SIGN-OFF STRIP */}
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))", gap: 10 }}>
            {specialists.map((sp) => (
              <div
                key={sp.specialist}
                style={{
                  background: "var(--surface)",
                  border: "1px solid var(--hairline)",
                  borderRadius: 10,
                  padding: "10px 14px",
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                }}
              >
                <div>
                  <div style={{ fontWeight: 700, fontSize: "0.82rem" }}>
                    {sp.role_emoji} {sp.specialist}
                  </div>
                  <div style={{ fontSize: "0.7rem", color: "var(--muted)" }}>{sp.notes}</div>
                </div>
                <span
                  className="font-mono-tech"
                  style={{
                    fontSize: "0.68rem",
                    fontWeight: 800,
                    padding: "3px 8px",
                    borderRadius: 999,
                    background: sp.passed ? "#2D6A4F" : "#B84A27",
                    color: "#FAF7EE",
                  }}
                >
                  {sp.passed ? "PASS ✓" : "WARN"}
                </span>
              </div>
            ))}
          </div>

          {/* 3-WINDOW SYNCHRONIZED SPATIAL STAGE */}
          {floorplan && (
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1.35fr 0.95fr", gap: 14 }}>
              <section style={{ background: "var(--surface)", border: "1px solid var(--hairline)", borderRadius: 12, padding: 12 }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
                  <span className="font-syne" style={{ fontWeight: 800, fontSize: "0.88rem" }}>1. 2D CAD Map</span>
                  <div style={{ display: "flex", gap: 4 }}>
                    {floorList.map((f) => (
                      <button
                        key={f}
                        type="button"
                        onClick={() => {
                          setActiveFloor(f);
                          setView3DFloor(f);
                        }}
                        className="font-mono-tech"
                        style={{
                          padding: "3px 8px",
                          borderRadius: 5,
                          fontSize: "0.7rem",
                          border: "1px solid var(--hairline)",
                          background: activeFloor === f ? "var(--primary)" : "var(--bg)",
                          color: activeFloor === f ? "#FAF7EE" : "var(--ink)",
                          cursor: "pointer",
                        }}
                      >
                        {f}F
                      </button>
                    ))}
                    <button
                      type="button"
                      onClick={() => setView3DFloor("all")}
                      className="font-mono-tech"
                      style={{
                        padding: "3px 8px",
                        borderRadius: 5,
                        fontSize: "0.7rem",
                        border: "1px solid var(--hairline)",
                        background: view3DFloor === "all" ? "var(--primary)" : "var(--bg)",
                        color: view3DFloor === "all" ? "#FAF7EE" : "var(--ink)",
                        cursor: "pointer",
                      }}
                    >
                      All
                    </button>
                  </div>
                </div>
                <FloorPlan2DSvg
                  floorplan={floorplan}
                  activeFloor={activeFloor}
                  selectedRoomId={selectedRoom?.id || null}
                  onSelectRoom={(rm) => setSelectedRoom(rm)}
                />
              </section>

              <section style={{ background: "var(--surface)", border: "1px solid var(--hairline)", borderRadius: 12, padding: 12 }}>
                <div className="font-syne" style={{ fontWeight: 800, fontSize: "0.88rem", marginBottom: 8 }}>
                  2. Floor-Isolated 3D Model
                </div>
                <Building3DCanvas
                  floorplan={floorplan}
                  activeFloor={view3DFloor}
                  selectedRoomId={selectedRoom?.id || null}
                  theme={theme}
                  onSelectRoom={(rm) => setSelectedRoom(rm)}
                />
              </section>

              <section style={{ background: "var(--surface)", border: "1px solid var(--hairline)", borderRadius: 12, padding: 12 }}>
                <div className="font-syne" style={{ fontWeight: 800, fontSize: "0.88rem", marginBottom: 8 }}>
                  3. Isolated 3D Room Diorama
                </div>
                <RoomDioramaCanvas room={selectedRoom} interiorStyle={config.interior_style} />
              </section>
            </div>
          )}

          {/* TECHNICAL DOSSIER TABS */}
          {floorplan && (
            <section style={{ background: "var(--surface)", border: "1px solid var(--hairline)", borderRadius: 12, padding: 16 }}>
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap", borderBottom: "1px solid var(--hairline)", paddingBottom: 10, marginBottom: 14 }}>
                {(
                  [
                    ["vastu", "🧭 Vastu Audit"],
                    ["interior", "🛋️ Interior Studio"],
                    ["nbc", "📏 NBC 2016"],
                    ["boq", "₹ Material BOQ"],
                    ["export", "📦 Export Center"],
                  ] as const
                ).map(([k, lbl]) => (
                  <button
                    key={k}
                    type="button"
                    onClick={() => setActiveTab(k)}
                    className="font-mono-tech"
                    style={{
                      padding: "6px 12px",
                      borderRadius: 6,
                      border: "1px solid var(--hairline)",
                      background: activeTab === k ? "var(--primary)" : "var(--bg)",
                      color: activeTab === k ? "#FAF7EE" : "var(--ink)",
                      fontSize: "0.74rem",
                      fontWeight: 700,
                      cursor: "pointer",
                    }}
                  >
                    {lbl}
                  </button>
                ))}
              </div>

              {activeTab === "vastu" && (
                <div>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
                    <div className="font-syne" style={{ fontWeight: 800 }}>
                      Overall Vastu Harmony Score: {floorplan.vastu_compliance_score}/100
                    </div>
                    <button
                      type="button"
                      onClick={handleOptimizeVastu}
                      style={{ padding: "7px 14px", borderRadius: 6, background: "var(--primary)", color: "#FAF7EE", border: "none", fontWeight: 700, fontSize: "0.78rem", cursor: "pointer" }}
                    >
                      ✨ One-Click Optimize Vastu
                    </button>
                  </div>
                  {optMessage && <p style={{ fontSize: "0.82rem", color: "var(--muted)", marginBottom: 10 }}>{optMessage}</p>}
                  <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 8 }}>
                    {floorplan.vastu_audit.map((v) => (
                      <div key={v.room_id} style={{ background: "var(--bg)", padding: 10, borderRadius: 8, border: "1px solid var(--hairline)", fontSize: "0.76rem" }}>
                        <strong>{v.room_name}</strong> ({v.floor}F) — {v.assigned_zone} • <strong>{v.score}/100</strong>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {activeTab === "interior" && (
                <div style={{ fontSize: "0.86rem" }}>
                  <strong>Active Interior Theme:</strong> {config.interior_style} • Selected Room:{" "}
                  <strong>{selectedRoom?.name || "None"}</strong>
                </div>
              )}

              {activeTab === "nbc" && (
                <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                  {floorplan.nbc_audit.map((n, i) => (
                    <div key={i} style={{ background: "var(--bg)", padding: 10, borderRadius: 8, border: "1px solid var(--hairline)", fontSize: "0.8rem" }}>
                      {n.compliant ? "✅" : "⚠️"} <strong>{n.rule_name}</strong> — Required: {n.required_value} | Actual: {n.actual_value}
                    </div>
                  ))}
                </div>
              )}

              {activeTab === "boq" && (
                <div className="font-mono-tech" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 10, fontSize: "0.8rem" }}>
                  <div style={{ background: "var(--bg)", padding: 12, borderRadius: 8, border: "1px solid var(--hairline)" }}>
                    Total Est. Cost: <strong>₹{(floorplan.cost_breakdown.total_estimated_cost_inr / 100000).toFixed(2)} L</strong>
                  </div>
                  <div style={{ background: "var(--bg)", padding: 12, borderRadius: 8, border: "1px solid var(--hairline)" }}>
                    Built-Up Area: <strong>{Math.round(floorplan.cost_breakdown.built_up_area_sqft)} sq.ft</strong>
                  </div>
                  <div style={{ background: "var(--bg)", padding: 12, borderRadius: 8, border: "1px solid var(--hairline)" }}>
                    Cement: <strong>{floorplan.cost_breakdown.cement_bags} bags</strong>
                  </div>
                  <div style={{ background: "var(--bg)", padding: 12, borderRadius: 8, border: "1px solid var(--hairline)" }}>
                    Steel: <strong>{Math.round(floorplan.cost_breakdown.steel_kg)} kg</strong>
                  </div>
                </div>
              )}

              {activeTab === "export" && (
                <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                  <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
                    {(["png", "dxf", "pdf", "glb"] as const).map((fmt) => (
                      <button
                        key={fmt}
                        type="button"
                        onClick={() => handleExport(fmt)}
                        className="font-mono-tech"
                        style={{
                          padding: "9px 16px",
                          borderRadius: 8,
                          background: "var(--primary)",
                          color: "#FAF7EE",
                          border: "none",
                          fontWeight: 700,
                          fontSize: "0.78rem",
                          cursor: "pointer",
                        }}
                      >
                        Download {fmt.toUpperCase()}
                      </button>
                    ))}
                  </div>
                  {exportStatus && <div className="font-mono-tech" style={{ fontSize: "0.76rem", color: "var(--muted)" }}>{exportStatus}</div>}
                </div>
              )}
            </section>
          )}
        </main>
      </div>
    </div>
  );
}
