import {
  AmenityEligibilityMap,
  GenerateResponse,
  MapAnalysisResponse,
  PlotConfig,
} from "./types";
import {
  evaluateEligibilityFallback,
  generateFallbackDesign,
  parsePromptFallback,
} from "./fallbackEngine";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

async function fetchWithTimeout(url: string, options: RequestInit, timeoutMs = 4500): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...options, signal: controller.signal });
  } finally {
    clearTimeout(timer);
  }
}

export async function checkApiHealth(): Promise<{ online: boolean; geminiModel?: string }> {
  try {
    const res = await fetchWithTimeout(`${API_BASE}/api/health`, { method: "GET" }, 2500);
    if (!res.ok) return { online: false };
    const data = await res.json();
    return { online: true, geminiModel: data.gemini_model };
  } catch {
    return { online: false };
  }
}

export async function fetchEligibility(
  plotWidthFt: number,
  plotLengthFt: number,
  floors: number,
  targetBudgetLakhs: number,
  mapReport?: MapAnalysisResponse | null
): Promise<AmenityEligibilityMap> {
  if (!mapReport) {
    try {
      const res = await fetchWithTimeout(
        `${API_BASE}/api/eligibility`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            plot_width_ft: plotWidthFt,
            plot_length_ft: plotLengthFt,
            floors,
            target_budget_lakhs: targetBudgetLakhs,
          }),
        },
        3000
      );
      if (res.ok) return (await res.json()) as AmenityEligibilityMap;
    } catch {
      // Fall through to local deterministic gate
    }
  }
  return evaluateEligibilityFallback(plotWidthFt, plotLengthFt, floors, targetBudgetLakhs, mapReport);
}

export async function generateDesign(
  config: PlotConfig,
  mapReport?: MapAnalysisResponse | null
): Promise<GenerateResponse> {
  try {
    const res = await fetchWithTimeout(
      `${API_BASE}/api/generate`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(config),
      },
      8000
    );
    if (res.ok) {
      const data = (await res.json()) as GenerateResponse;
      return { ...data, source: "api" };
    }
  } catch {
    // Fall through to local deterministic engine
  }
  return generateFallbackDesign(config, mapReport);
}

export async function optimizeVastuDesign(config: PlotConfig): Promise<GenerateResponse & { explanation?: string }> {
  try {
    const res = await fetchWithTimeout(
      `${API_BASE}/api/optimize-vastu`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(config),
      },
      12000
    );
    if (res.ok) {
      const data = await res.json();
      return {
        floorplan: data.floorplan,
        interior_plan: {},
        specialist_audit: data.specialist_audit,
        eligibility: data.eligibility,
        explanation: data.explanation,
        source: "api",
      };
    }
  } catch {
    // Fallback
  }
  const fb = generateFallbackDesign(config);
  return {
    ...fb,
    explanation: "Aligned Master Suite to South-West, Kitchen to South-East, Puja Room to North-East, and Living Room to North-East.",
  };
}

export async function parseArchitectPrompt(prompt: string, current: PlotConfig): Promise<PlotConfig> {
  try {
    const res = await fetchWithTimeout(
      `${API_BASE}/api/parse-prompt`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt }),
      },
      10000
    );
    if (res.ok) {
      const parsed = await res.json();
      return {
        ...current,
        plot_width: Number(parsed.plot_width ?? current.plot_width),
        plot_length: Number(parsed.plot_length ?? current.plot_length),
        facing: parsed.facing ?? current.facing,
        target_bhk: Number(parsed.target_bhk ?? current.target_bhk),
        target_bathrooms: Number(parsed.target_bathrooms ?? current.target_bathrooms),
        target_budget_lakhs: Number(parsed.target_budget_lakhs ?? current.target_budget_lakhs),
        floors: Number(parsed.floors ?? current.floors),
        include_parking: Boolean(parsed.include_parking ?? current.include_parking),
        include_swimming_pool: Boolean(parsed.include_swimming_pool ?? current.include_swimming_pool),
        include_home_theater: Boolean(parsed.include_home_theater ?? current.include_home_theater),
        include_pooja_room: Boolean(parsed.include_pooja_room ?? current.include_pooja_room),
        budget_tier: parsed.budget_tier ?? current.budget_tier,
        interior_style: parsed.interior_style ?? current.interior_style,
      };
    }
  } catch {
    // Fallback regex parser
  }
  return parsePromptFallback(prompt, current);
}

export async function analyzeUploadedMap(
  file: File,
  plotWidthFt: number,
  plotLengthFt: number,
  extras: string[]
): Promise<MapAnalysisResponse> {
  const form = new FormData();
  form.append("file", file);
  form.append("plot_width_ft", String(plotWidthFt));
  form.append("plot_length_ft", String(plotLengthFt));
  form.append("requested_extras", extras.join(","));

  try {
    const res = await fetchWithTimeout(`${API_BASE}/api/analyze-map`, { method: "POST", body: form }, 15000);
    if (res.ok) {
      return (await res.json()) as MapAnalysisResponse;
    }
  } catch {
    // Offline filename/dimension fallback
  }

  const m = file.name.toLowerCase().match(/(\d+(?:\.\d+)?)\s*[x×_]\s*(\d+(?:\.\d+)?)/);
  const detW = m ? parseFloat(m[1]) : plotWidthFt;
  const detL = m ? parseFloat(m[2]) : plotLengthFt;
  const elig = evaluateEligibilityFallback(detW, detL, 2, 65);
  return {
    detected_width_ft: detW,
    detected_length_ft: detL,
    detected_facing: file.name.toLowerCase().includes("east") ? "East" : "North",
    entrance_dir: "North",
    rooms: [
      { name: "Living Room", width_ft: Number((detW * 0.5).toFixed(1)), depth_ft: Number((detL * 0.35).toFixed(1)), area_sqft: Math.round(detW * detL * 0.18) },
      { name: "Master Bedroom", width_ft: Number((detW * 0.5).toFixed(1)), depth_ft: Number((detL * 0.32).toFixed(1)), area_sqft: Math.round(detW * detL * 0.16) },
    ],
    feasibility: {
      parking: { item: "Car Parking", allowed: elig.parking.eligible, reason: elig.parking.reason },
      pool: { item: "Swimming Pool", allowed: elig.pool.eligible, reason: elig.pool.reason },
      theater: { item: "Home Theater", allowed: elig.theater.eligible, reason: elig.theater.reason },
      corridor: { item: "Walking Corridor", allowed: detW >= 18, reason: "3.5–4.5 ft passage feasible" },
      staircase: { item: "Staircase + 2nd Floor", allowed: detW * detL >= 450, reason: "7.5'×11' staircase core feasible" },
    },
    blocked_amenities: [
      ...(!elig.parking.eligible ? ["Car Parking"] : []),
      ...(!elig.pool.eligible ? ["Swimming Pool"] : []),
    ],
    feasible_upgrades: ["Walking Corridor", "Staircase + 2nd Floor"],
    summary_text: `Detected ${detW}' × ${detL}' plan.`,
    analysis_method: "heuristic",
  };
}

export async function downloadExportArtifact(
  fmt: "png" | "dxf" | "pdf" | "glb",
  config: PlotConfig
): Promise<{ blob: Blob; filename: string }> {
  const res = await fetchWithTimeout(
    `${API_BASE}/api/export/${fmt}`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(config),
    },
    25000
  );
  if (!res.ok) {
    throw new Error(`Export ${fmt.toUpperCase()} failed (${res.status})`);
  }
  const blob = await res.blob();
  return { blob, filename: `vastu_plan.${fmt}` };
}
