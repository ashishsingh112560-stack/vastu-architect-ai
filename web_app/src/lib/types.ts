export type ThemeMode = "vellum" | "dusk";

export type CompassDirection =
  | "North"
  | "North-East"
  | "East"
  | "South-East"
  | "South"
  | "South-West"
  | "West"
  | "North-West"
  | "Brahmasthan";

export interface PlotConfig {
  plot_width: number;
  plot_length: number;
  unit: "feet" | "meters";
  facing: CompassDirection;
  target_bhk: number;
  target_bathrooms: number;
  target_budget_lakhs: number;
  floors: number;
  include_parking: boolean;
  include_swimming_pool: boolean;
  include_home_theater: boolean;
  include_pooja_room: boolean;
  budget_tier: "Economy" | "Standard" | "Premium";
  interior_style: string;
  custom_requirements?: string;
}

export interface AmenityEligibilityItem {
  eligible: boolean;
  land_ok: boolean;
  budget_ok: boolean;
  reason: string;
}

export interface AmenityEligibilityMap {
  parking: AmenityEligibilityItem;
  pool: AmenityEligibilityItem;
  theater: AmenityEligibilityItem;
  pooja: AmenityEligibilityItem;
}

export interface RoomData {
  id: string;
  name: string;
  room_type: string;
  x: number;
  y: number;
  width: number;
  length: number;
  floor: number;
  zone: string;
  vastu_score: number;
  vastu_remarks: string;
}

export interface CostBreakdown {
  built_up_area_sqm: number;
  built_up_area_sqft: number;
  rate_per_sqft: number;
  total_estimated_cost_inr: number;
  civil_cost_inr: number;
  finishing_cost_inr: number;
  mep_cost_inr: number;
  labor_cost_inr: number;
  cement_bags: number;
  steel_kg: number;
  sand_cft: number;
  aggregate_cft: number;
  bricks_count: number;
  swimming_pool_cost_inr: number;
  home_theater_cost_inr: number;
  target_budget_inr: number;
  budget_variance_inr: number;
}

export interface FloorPlanData {
  id: string;
  title: string;
  num_floors: number;
  plot: PlotConfig & { width_m?: number; length_m?: number };
  rooms: RoomData[];
  doors?: Array<{
    id: string;
    x: number;
    y: number;
    width: number;
    height: number;
    swing_direction?: string;
    connects?: string[];
    floor?: number;
  }>;
  total_builtup_area: number;
  total_carpet_area: number;
  vastu_compliance_score: number;
  vastu_audit: Array<{
    room_id: string;
    room_name: string;
    floor: number;
    assigned_zone: string;
    score: number;
    status: string;
    remedy: string;
  }>;
  nbc_audit: Array<{
    rule_name: string;
    required_value: string;
    actual_value: string;
    compliant: boolean;
    notes: string;
  }>;
  cost_breakdown: CostBreakdown;
}

export interface SpecialistReport {
  specialist: string;
  role_emoji: string;
  passed: boolean;
  badge_color: string;
  notes: string;
  issues: Array<{ severity: string; message: string }>;
}

export interface GenerateResponse {
  floorplan: FloorPlanData;
  interior_plan: Record<string, unknown>;
  specialist_audit: {
    overall_ok: boolean;
    sign_off_html: string;
    specialists: SpecialistReport[];
  };
  eligibility: AmenityEligibilityMap;
  source?: "api" | "fallback";
}

export interface MapAnalysisResponse {
  detected_width_ft: number;
  detected_length_ft: number;
  detected_facing: CompassDirection;
  entrance_dir: string;
  rooms: Array<{ name: string; width_ft: number; depth_ft: number; area_sqft: number }>;
  feasibility: Record<string, { item: string; allowed: boolean; reason: string }>;
  blocked_amenities: string[];
  feasible_upgrades: string[];
  summary_text: string;
  analysis_method: string;
}
