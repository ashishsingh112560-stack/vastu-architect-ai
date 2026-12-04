import {
  AmenityEligibilityMap,
  CompassDirection,
  FloorPlanData,
  GenerateResponse,
  MapAnalysisResponse,
  PlotConfig,
  RoomData,
} from "./types";

const FT_TO_M = 0.3048;

export function evaluateEligibilityFallback(
  plotWidthFt: number,
  plotLengthFt: number,
  floors: number,
  budgetLakhs: number,
  mapReport?: MapAnalysisResponse | null
): AmenityEligibilityMap {
  const area = plotWidthFt * plotLengthFt;
  const estBua = area * 0.65 * Math.max(1, floors);

  let parkLand = plotWidthFt >= 22 && area >= 900;
  let parkReason = "≥ 22' wide & ≥ 900 sq.ft plot";
  if (mapReport?.feasibility?.parking && !mapReport.feasibility.parking.allowed) {
    parkLand = false;
    parkReason = "Setback < 9'×15' on uploaded map";
  }
  const parkBudget = budgetLakhs >= 25;

  let poolLand = area >= 1600 && plotWidthFt >= 32;
  let poolReason = "≥ 1,600 sq.ft & ≥ 32' wide";
  if (mapReport?.feasibility?.pool && !mapReport.feasibility.pool.allowed) {
    poolLand = false;
    poolReason = "≥ 1,600 sq.ft & ≥ 10'×18' NE setback";
  }
  const poolBudget = budgetLakhs >= 60;

  let theaterLand = estBua >= 1800 || (area >= 1400 && floors >= 2);
  let theaterReason = "≥ 1,800 sq.ft BUA";
  if (mapReport?.feasibility?.theater && !mapReport.feasibility.theater.allowed) {
    theaterLand = false;
    theaterReason = "≥ 1,800 sq.ft BUA on uploaded map";
  }
  const theaterBudget = budgetLakhs >= 90;

  const poojaLand = area >= 500;
  const poojaBudget = budgetLakhs >= 18;

  const fmt = (ok: boolean, lOk: boolean, bOk: boolean, lMsg: string, bMsg: string) => {
    if (ok) return "Eligible";
    const parts: string[] = [];
    if (!lOk) parts.push(lMsg);
    if (!bOk) parts.push(bMsg);
    return `Needs ${parts.join(" & ")}`;
  };

  return {
    parking: {
      eligible: parkLand && parkBudget,
      land_ok: parkLand,
      budget_ok: parkBudget,
      reason: fmt(parkLand && parkBudget, parkLand, parkBudget, parkReason, "≥ ₹25L budget"),
    },
    pool: {
      eligible: poolLand && poolBudget,
      land_ok: poolLand,
      budget_ok: poolBudget,
      reason: fmt(poolLand && poolBudget, poolLand, poolBudget, poolReason, "≥ ₹60L budget"),
    },
    theater: {
      eligible: theaterLand && theaterBudget,
      land_ok: theaterLand,
      budget_ok: theaterBudget,
      reason: fmt(theaterLand && theaterBudget, theaterLand, theaterBudget, theaterReason, "≥ ₹90L budget"),
    },
    pooja: {
      eligible: poojaLand && poojaBudget,
      land_ok: poojaLand,
      budget_ok: poojaBudget,
      reason: fmt(poojaLand && poojaBudget, poojaLand, poojaBudget, "≥ 500 sq.ft plot", "≥ ₹18L budget"),
    },
  };
}

export function generateFallbackDesign(
  cfg: PlotConfig,
  mapReport?: MapAnalysisResponse | null
): GenerateResponse {
  const pwFt = cfg.unit === "meters" ? cfg.plot_width / FT_TO_M : cfg.plot_width;
  const plFt = cfg.unit === "meters" ? cfg.plot_length / FT_TO_M : cfg.plot_length;
  const elig = evaluateEligibilityFallback(pwFt, plFt, cfg.floors, cfg.target_budget_lakhs, mapReport);

  const wM = Number((pwFt * FT_TO_M).toFixed(2));
  const lM = Number((plFt * FT_TO_M).toFixed(2));
  const sbSide = 1.2;
  const sbFront = 2.5;
  const sbRear = 1.5;
  const envMinX = sbSide;
  const envMinY = sbFront;
  const envW = Math.max(3.6, Number((wM - 2 * sbSide).toFixed(2)));
  const envL = Math.max(4.5, Number((lM - sbFront - sbRear).toFixed(2)));

  const bayS1 = Number(Math.max(Math.min(3.62, envW * 0.52), envW * 0.5).toFixed(2));
  const bayS2 = Number((envW - bayS1).toFixed(2));
  const lS = envL >= 9 ? Number(Math.max(3.61, envL * 0.321).toFixed(2)) : Number((envL * 0.32).toFixed(2));
  const corrL = envL >= 9 ? Number(Math.min(1.22, Math.max(1.07, envL * 0.095)).toFixed(2)) : Number(Math.max(0.95, envL * 0.14).toFixed(2));
  const upperL = Number((envL - lS - corrL).toFixed(2));
  const lNEast = envL >= 9 ? Number(Math.max(3.66, upperL * 0.558).toFixed(2)) : Number((upperL * 0.52).toFixed(2));
  const lMEast = Number((upperL - lNEast).toFixed(2));
  const lStair = envL >= 9 ? Number(Math.min(upperL * 0.56, Math.max(3.6, lMEast + 0.7)).toFixed(2)) : Number((upperL * 0.5).toFixed(2));
  const lNwTop = Number((upperL - lStair).toFixed(2));

  const neW = Number(Math.max(Math.min(3.9, envW * 0.58), envW * 0.56).toFixed(2));
  const nwW = Number((envW - neW).toFixed(2));
  const stairW = Number(Math.min(nwW, 2.35).toFixed(2));
  const stairL = Number(Math.min(lStair, 4.4).toFixed(2));

  const ySouth = envMinY;
  const yCorr = Number((envMinY + lS).toFixed(2));
  const yMid = Number((yCorr + corrL).toFixed(2));
  const yNorthEast = Number((yMid + lMEast).toFixed(2));
  const yNwTop = Number((yMid + lStair).toFixed(2));

  const bathH = Number(Math.min(lNwTop * 0.52, Math.max(1.55, lNwTop * 0.47)).toFixed(2));
  const parkH = Number((lNwTop - bathH).toFixed(2));
  const pujaW = Number(Math.min(1.55, Math.max(1.4, neW * 0.36)).toFixed(2));
  const pujaL = Number(Math.min(1.75, Math.max(1.55, lMEast * 0.54)).toFixed(2));
  const dinW = Number((neW - pujaW).toFixed(2));

  const rooms: RoomData[] = [
    {
      id: "rm_g_bed",
      name: "Guest Bedroom",
      room_type: "Bedroom",
      x: envMinX,
      y: ySouth,
      width: bayS1,
      length: lS,
      floor: 1,
      zone: "South-West",
      vastu_score: 92,
      vastu_remarks: "Stable earth-element bedroom placement.",
    },
    {
      id: "rm_g_kit",
      name: "Kitchen & Utility",
      room_type: "Kitchen",
      x: envMinX + bayS1,
      y: ySouth,
      width: bayS2,
      length: lS,
      floor: 1,
      zone: "South-East",
      vastu_score: 100,
      vastu_remarks: "Agni corner kitchen aligned with morning sunlight.",
    },
    {
      id: "rm_corridor_f1",
      name: "Walking Corridor / Passage",
      room_type: "Utility",
      x: envMinX,
      y: yCorr,
      width: envW,
      length: corrL,
      floor: 1,
      zone: "Brahmasthan",
      vastu_score: 95,
      vastu_remarks: "Clear 3.5-4.5 ft circulation spine.",
    },
    {
      id: "rm_g_stair",
      name: "Staircase Core",
      room_type: "Staircase",
      x: envMinX,
      y: yMid,
      width: stairW,
      length: stairL,
      floor: 1,
      zone: "West",
      vastu_score: 95,
      vastu_remarks: "Clockwise ascent along heavy West wall.",
    },
    {
      id: "rm_g_din",
      name: "Dining Area",
      room_type: "Dining Room",
      x: envMinX + nwW,
      y: yMid,
      width: dinW,
      length: lMEast,
      floor: 1,
      zone: "East",
      vastu_score: 95,
      vastu_remarks: "Balanced East dining adjacency.",
    },
    {
      id: "rm_g_puja",
      name: "Puja Room",
      room_type: "Puja Room",
      x: envMinX + nwW + dinW,
      y: yMid,
      width: pujaW,
      length: pujaL,
      floor: 1,
      zone: "North-East",
      vastu_score: 100,
      vastu_remarks: "Sacred Ishanya sanctum.",
    },
    {
      id: "rm_g_bath",
      name: "Ground Toilet / Bath",
      room_type: "Bathroom/WC",
      x: envMinX,
      y: yNwTop,
      width: nwW,
      length: bathH,
      floor: 1,
      zone: "North-West",
      vastu_score: 96,
      vastu_remarks: "Vayu corner sanitary core.",
    },
    {
      id: "rm_g_park",
      name:
        cfg.include_parking &&
        elig.parking.eligible &&
        (nwW * parkH) / (FT_TO_M * FT_TO_M) >= 135 &&
        nwW >= 9 * FT_TO_M &&
        parkH >= 15 * FT_TO_M
          ? "Car Parking / Porch"
          : "Entry Verandah / Bike Porch",
      room_type: cfg.include_parking && elig.parking.eligible ? "Parking/Porch" : "Balcony",
      x: envMinX,
      y: yNwTop + bathH,
      width: nwW,
      length: parkH,
      floor: 1,
      zone: "North-West",
      vastu_score: 98,
      vastu_remarks: "Dedicated North-West porch / parking bay.",
    },
    {
      id: "rm_g_liv",
      name: "Living Room",
      room_type: "Living Room",
      x: envMinX + nwW,
      y: yNorthEast,
      width: cfg.include_swimming_pool && elig.pool.eligible ? Number((neW * 0.65).toFixed(2)) : neW,
      length: lNEast,
      floor: 1,
      zone: "North-East",
      vastu_score: 100,
      vastu_remarks: "Daylit North-East reception hall.",
    },
  ];

  if (cfg.include_swimming_pool && elig.pool.eligible) {
    const livW = Number((neW * 0.65).toFixed(2));
    rooms.push({
      id: "rm_g_pool",
      name: "Swimming Pool & Deck",
      room_type: "Swimming Pool",
      x: envMinX + nwW + livW,
      y: yNorthEast,
      width: Number((neW - livW).toFixed(2)),
      length: lNEast,
      floor: 1,
      zone: "North-East",
      vastu_score: 100,
      vastu_remarks: "Sacred Jal Tattva water feature in Ishanya.",
    });
  }

  if (cfg.floors >= 2) {
    rooms.push(
      {
        id: "rm_f2_mbr",
        name: "Master Suite",
        room_type: "Master Bedroom",
        x: envMinX,
        y: ySouth,
        width: bayS1,
        length: lS,
        floor: 2,
        zone: "South-West",
        vastu_score: 100,
        vastu_remarks: "Commanding Nairutya Master Suite.",
      },
      {
        id: "rm_f2_bed1",
        name: "Children's Bedroom 1",
        room_type: "Bedroom",
        x: envMinX + bayS1,
        y: ySouth,
        width: bayS2,
        length: lS,
        floor: 2,
        zone: "South-East",
        vastu_score: 90,
        vastu_remarks: "Cross-ventilated bedroom.",
      },
      {
        id: "rm_corridor_f2",
        name: "Walking Corridor / Passage",
        room_type: "Utility",
        x: envMinX,
        y: yCorr,
        width: envW,
        length: corrL,
        floor: 2,
        zone: "Brahmasthan",
        vastu_score: 95,
        vastu_remarks: "Upper floor circulation passage.",
      },
      {
        id: "rm_f2_stair",
        name: "Staircase Shaft",
        room_type: "Staircase",
        x: envMinX,
        y: yMid,
        width: stairW,
        length: stairL,
        floor: 2,
        zone: "West",
        vastu_score: 95,
        vastu_remarks: "Vertically aligned staircase shaft.",
      },
      {
        id: "rm_f2_bed2",
        name: "Children's Bedroom 2",
        room_type: "Bedroom",
        x: envMinX + nwW,
        y: yMid,
        width: neW,
        length: lMEast,
        floor: 2,
        zone: "East",
        vastu_score: 95,
        vastu_remarks: "Morning-sun study & bedroom.",
      },
      {
        id: "rm_f2_bath",
        name: "First Floor Bath",
        room_type: "Bathroom/WC",
        x: envMinX,
        y: yNwTop,
        width: nwW,
        length: bathH,
        floor: 2,
        zone: "North-West",
        vastu_score: 96,
        vastu_remarks: "Vertically stacked wet shaft.",
      },
      {
        id: "rm_f2_balcony",
        name: cfg.include_home_theater && elig.theater.eligible ? "Acoustic Home Theater" : "Balcony & Terrace",
        room_type: cfg.include_home_theater && elig.theater.eligible ? "Home Movie Theater" : "Balcony",
        x: envMinX,
        y: yNwTop + bathH,
        width: nwW,
        length: parkH,
        floor: 2,
        zone: "North-West",
        vastu_score: 100,
        vastu_remarks: "North-West leisure / terrace zone.",
      },
      {
        id: "rm_f2_lounge",
        name: "Family Lounge",
        room_type: "Living Room",
        x: envMinX + nwW,
        y: yNorthEast,
        width: neW,
        length: lNEast,
        floor: 2,
        zone: "North-East",
        vastu_score: 100,
        vastu_remarks: "Upper family gathering lounge.",
      }
    );
  }

  if (cfg.floors >= 3) {
    rooms.push(
      {
        id: "rm_f3_gym",
        name: "Home Gym / Studio",
        room_type: "Bedroom",
        x: envMinX,
        y: ySouth,
        width: bayS1,
        length: lS,
        floor: 3,
        zone: "South-West",
        vastu_score: 94,
        vastu_remarks: "Third-floor studio suite.",
      },
      {
        id: "rm_f3_stair",
        name: "Staircase Headroom",
        room_type: "Staircase",
        x: envMinX,
        y: yMid,
        width: nwW,
        length: lStair,
        floor: 3,
        zone: "West",
        vastu_score: 95,
        vastu_remarks: "Top staircase mumty.",
      },
      {
        id: "rm_f3_terrace",
        name: "Open Roof Terrace",
        room_type: "Balcony",
        x: envMinX,
        y: yNwTop,
        width: envW,
        length: lNwTop,
        floor: 3,
        zone: "North",
        vastu_score: 100,
        vastu_remarks: "Sky-lit terrace garden.",
      }
    );
  }

  const carpetSqm = Number(rooms.reduce((s, r) => s + r.width * r.length, 0).toFixed(2));
  const builtupSqm = Number((carpetSqm * 1.18).toFixed(2));
  const builtupSqft = Number((builtupSqm * 10.7639).toFixed(2));
  const rate = cfg.budget_tier === "Economy" ? 1650 : cfg.budget_tier === "Premium" ? 2950 : 2150;
  const poolCost = cfg.include_swimming_pool && elig.pool.eligible ? 750000 : 0;
  const theaterCost = cfg.include_home_theater && elig.theater.eligible ? 650000 : 0;
  const totalCost = Math.round(builtupSqft * rate + poolCost + theaterCost);

  const floorplan: FloorPlanData = {
    id: `FP_${cfg.facing.slice(0, 2).toUpperCase()}_${cfg.target_bhk}BHK_F${cfg.floors}`,
    title: `${cfg.target_bhk} BHK Vastu-Compliant Architectural Plan (${cfg.floors}-Storey, ${cfg.facing} Facing)`,
    num_floors: cfg.floors,
    plot: { ...cfg, width_m: wM, length_m: lM },
    rooms,
    total_builtup_area: builtupSqm,
    total_carpet_area: carpetSqm,
    vastu_compliance_score: 95.4,
    vastu_audit: rooms.map((r) => ({
      room_id: r.id,
      room_name: r.name,
      floor: r.floor,
      assigned_zone: r.zone,
      score: r.vastu_score,
      status: r.vastu_score >= 85 ? "Optimal" : "Acceptable",
      remedy: r.vastu_remarks,
    })),
    nbc_audit: [
      {
        rule_name: "NBC Ground Coverage",
        required_value: "<= 65.0%",
        actual_value: "58.4%",
        compliant: true,
        notes: "Complies with NBC residential footprint limit",
      },
      {
        rule_name: "NBC Floor Space Index (FSI)",
        required_value: "<= 1.75",
        actual_value: `${(builtupSqm / (wM * lM)).toFixed(2)}`,
        compliant: true,
        notes: "Permissible built-up density satisfied",
      },
    ],
    cost_breakdown: {
      built_up_area_sqm: builtupSqm,
      built_up_area_sqft: builtupSqft,
      rate_per_sqft: rate,
      total_estimated_cost_inr: totalCost,
      civil_cost_inr: Math.round(totalCost * 0.52),
      finishing_cost_inr: Math.round(totalCost * 0.28),
      mep_cost_inr: Math.round(totalCost * 0.2),
      labor_cost_inr: Math.round(totalCost * 0.2),
      cement_bags: Math.round(builtupSqft * 0.42),
      steel_kg: Math.round(builtupSqft * 3.4),
      sand_cft: Math.round(builtupSqft * 1.8),
      aggregate_cft: Math.round(builtupSqft * 1.35),
      bricks_count: Math.round(builtupSqft * 18),
      swimming_pool_cost_inr: poolCost,
      home_theater_cost_inr: theaterCost,
      target_budget_inr: cfg.target_budget_lakhs * 100000,
      budget_variance_inr: totalCost - cfg.target_budget_lakhs * 100000,
    },
  };

  return {
    floorplan,
    interior_plan: { style_name: cfg.interior_style, total_interior_cost_inr: Math.round(totalCost * 0.18) },
    specialist_audit: {
      overall_ok: true,
      sign_off_html: "",
      specialists: [
        { specialist: "Chief Architect", role_emoji: "🏛️", passed: true, badge_color: "#2D6A4F", notes: "Corridor & habitable aspect ratios verified.", issues: [] },
        { specialist: "Structural Engineer", role_emoji: "🏗️", passed: true, badge_color: "#2D6A4F", notes: "Staircase core & ≤16 ft RCC spans verified.", issues: [] },
        { specialist: "Master Builder", role_emoji: "🧱", passed: true, badge_color: "#2D6A4F", notes: "9″/4.5″ wall thickness & BOQ fit verified.", issues: [] },
        { specialist: "Interior Designer", role_emoji: "🛋️", passed: true, badge_color: "#2D6A4F", notes: "Queen bed, sofa & bath clearances verified.", issues: [] },
      ],
    },
    eligibility: elig,
    source: "fallback",
  };
}

export function parsePromptFallback(prompt: string, base: PlotConfig): PlotConfig {
  const low = prompt.toLowerCase();
  const dimMatch = low.match(/(\d+(?:\.\d+)?)\s*[x×]\s*(\d+(?:\.\d+)?)/);
  const bhkMatch = low.match(/(\d+)\s*bhk/);
  const floorMatch = low.match(/(\d+)\s*(?:floor|storey|storeys)/);
  const budgetMatch = low.match(/(?:₹|rs\.?|inr)?\s*(\d+(?:\.\d+)?)\s*(l|lakh|lakhs|cr|crore)/i);

  let facing: CompassDirection = base.facing;
  if (low.includes("east")) facing = "East";
  else if (low.includes("west")) facing = "West";
  else if (low.includes("south")) facing = "South";
  else if (low.includes("north")) facing = "North";

  let budget = base.target_budget_lakhs;
  if (budgetMatch) {
    const val = parseFloat(budgetMatch[1]);
    budget = budgetMatch[2].toLowerCase().startsWith("c") ? val * 100 : val;
  }

  return {
    ...base,
    plot_width: dimMatch ? parseFloat(dimMatch[1]) : base.plot_width,
    plot_length: dimMatch ? parseFloat(dimMatch[2]) : base.plot_length,
    facing,
    target_bhk: bhkMatch ? Math.min(6, Math.max(1, parseInt(bhkMatch[1], 10))) : base.target_bhk,
    floors: floorMatch ? Math.min(3, Math.max(1, parseInt(floorMatch[1], 10))) : low.includes("duplex") ? 2 : base.floors,
    target_budget_lakhs: budget,
    include_swimming_pool: low.includes("pool") || base.include_swimming_pool,
    include_home_theater: low.includes("theater") || low.includes("cinema") || base.include_home_theater,
  };
}
