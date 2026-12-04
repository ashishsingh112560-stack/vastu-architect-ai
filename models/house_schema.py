"""
models/house_schema.py
Single Source of Truth: Pydantic v2 data models for Vastu Architect AI.
Defines contracts for Plot inputs, Walls, Openings, Rooms, Audits, and FloorPlans.
"""

from __future__ import annotations
from enum import Enum
from typing import List, Optional, Tuple, Dict, Any
from pydantic import BaseModel, Field, model_validator


class CompassDirection(str, Enum):
    NORTH = "North"
    NORTH_EAST = "North-East"  # Ishanya
    EAST = "East"
    SOUTH_EAST = "South-East"  # Agni
    SOUTH = "South"
    SOUTH_WEST = "South-West"  # Nairutya
    WEST = "West"
    NORTH_WEST = "North-West"  # Vayavya
    CENTER_BRAHMASTHAN = "Brahmasthan"  # Central Void


class RoomType(str, Enum):
    LIVING_ROOM = "Living Room"
    MASTER_BEDROOM = "Master Bedroom"
    BEDROOM = "Bedroom"
    KITCHEN = "Kitchen"
    PUJA_ROOM = "Puja Room"
    DINING_ROOM = "Dining Room"
    BATHROOM_WC = "Bathroom/WC"
    STAIRCASE = "Staircase"
    BALCONY = "Balcony"
    STORE_ROOM = "Store Room"
    PARKING = "Parking/Porch"
    UTILITY = "Utility"
    SWIMMING_POOL = "Swimming Pool"
    HOME_THEATER = "Home Movie Theater"
    GYM_LOUNGE = "Gym / Fitness Lounge"


class UnitType(str, Enum):
    METERS = "meters"
    FEET = "feet"


class PlotInput(BaseModel):
    """Represents raw client plot specifications, orientation, and bylaws parameters."""
    plot_width: float = Field(..., gt=0, description="Plot width facing the road (in specified unit)")
    plot_length: float = Field(..., gt=0, description="Plot depth/length perpendicular to road (in specified unit)")
    unit: UnitType = Field(default=UnitType.METERS, description="Unit of measurement: meters or feet")
    facing: CompassDirection = Field(default=CompassDirection.EAST, description="Main road / plot entry facing direction")
    road_width: float = Field(default=9.0, gt=0, description="Width of the front approach road in meters")
    target_bhk: int = Field(default=3, ge=1, le=6, description="Desired BHK count: 1 to 6 BHK")
    target_bathrooms: int = Field(default=3, ge=1, le=6, description="Desired bathroom count: 1 to 6")
    target_budget_lakhs: float = Field(default=65.0, ge=15.0, le=500.0, description="Target budget in INR Lakhs")
    include_parking: bool = Field(default=True, description="Whether to include dedicated car parking/porch")
    include_swimming_pool: bool = Field(default=False, description="Whether outdoor/courtyard swimming pool is requested")
    include_home_theater: bool = Field(default=False, description="Whether dedicated home movie theater is requested")
    include_pooja_room: bool = Field(default=True, description="Whether dedicated pooja room is requested")
    include_gym_lounge: bool = Field(default=False, description="Whether gym/fitness lounge is requested")
    floors: int = Field(default=1, ge=1, le=4, description="Number of storeys")
    budget_tier: str = Field(default="Standard", description="Construction finish tier: Economy, Standard, Premium")
    interior_style: str = Field(default="Neo-Vedic Teak & Brass", description="Selected interior design theme")
    custom_requirements: str = Field(default="", description="Optional natural-language custom house wishes")
    setback_front: Optional[float] = Field(default=None, description="Front setback override in meters")
    setback_rear: Optional[float] = Field(default=None, description="Rear setback override in meters")
    setback_side_left: Optional[float] = Field(default=None, description="Left setback override in meters")
    setback_side_right: Optional[float] = Field(default=None, description="Right setback override in meters")

    @property
    def width_m(self) -> float:
        """Plot width standardized to meters."""
        return self.plot_width if self.unit == UnitType.METERS else self.plot_width * 0.3048

    @property
    def length_m(self) -> float:
        """Plot length standardized to meters."""
        return self.plot_length if self.unit == UnitType.METERS else self.plot_length * 0.3048

    @property
    def plot_area_sqm(self) -> float:
        """Total plot area in square meters."""
        if self.unit == UnitType.METERS:
            return round(self.plot_width * self.plot_length, 2)
        return round(self.width_m * self.length_m, 2)

    @property
    def plot_area_sqft(self) -> float:
        """Total plot area in square feet."""
        if self.unit == UnitType.FEET:
            return round(self.plot_width * self.plot_length, 2)
        return round(self.plot_area_sqm * 10.7639, 2)


class Wall(BaseModel):
    """Represents a 2D wall segment suitable for CAD export and 3D extrusion."""
    id: str = Field(..., description="Unique wall identifier")
    start_x: float = Field(..., description="Start point X in meters")
    start_y: float = Field(..., description="Start point Y in meters")
    end_x: float = Field(..., description="End point X in meters")
    end_y: float = Field(..., description="End point Y in meters")
    thickness: float = Field(default=0.23, description="Wall thickness in meters (0.23m ext, 0.115m int)")
    wall_type: str = Field(default="exterior", description="'exterior' or 'interior'")
    height: float = Field(default=3.0, description="Wall height in meters for 3D extrusion")
    floor: int = Field(default=1, description="Floor level index (1 = Ground Floor)")

    @property
    def length(self) -> float:
        dx = self.end_x - self.start_x
        dy = self.end_y - self.start_y
        return round((dx**2 + dy**2) ** 0.5, 3)


class Door(BaseModel):
    """Represents a door opening and swing arc."""
    id: str = Field(..., description="Unique door identifier (e.g., D1, D2)")
    wall_id: Optional[str] = Field(default=None, description="Parent wall ID")
    x: float = Field(..., description="Door center / hinge X in meters")
    y: float = Field(..., description="Door center / hinge Y in meters")
    width: float = Field(default=0.9, description="Clear opening width in meters (main entrance 1.0-1.2m, internal 0.9m)")
    height: float = Field(default=2.1, description="Clear opening height in meters (standard 2.1m)")
    swing_direction: str = Field(default="inward_right", description="inward_right, inward_left, outward")
    connects: List[str] = Field(default_factory=list, description="IDs of rooms connected by this door")
    floor: int = Field(default=1, description="Floor level index (1 = Ground Floor)")


class Window(BaseModel):
    """Represents a window opening for daylighting, ventilation, and CAD/3D."""
    id: str = Field(..., description="Unique window identifier (e.g., W1, W2)")
    wall_id: Optional[str] = Field(default=None, description="Parent wall ID")
    x: float = Field(..., description="Window center X in meters")
    y: float = Field(..., description="Window center Y in meters")
    width: float = Field(default=1.2, description="Window width in meters")
    height: float = Field(default=1.2, description="Window height in meters")
    sill_height: float = Field(default=0.9, description="Sill height from finished floor level in meters")
    floor: int = Field(default=1, description="Floor level index (1 = Ground Floor)")


class Room(BaseModel):
    """Represents a distinct functional room bounding box within the floor plan."""
    id: str = Field(..., description="Unique room ID (e.g., 'rm_living_01')")
    name: str = Field(..., description="Display label (e.g. 'Living Room', 'Master Bed')")
    room_type: RoomType = Field(..., description="Standardized functional room category")
    x: float = Field(..., description="Bottom-left origin X in meters")
    y: float = Field(..., description="Bottom-left origin Y in meters")
    width: float = Field(..., gt=0, description="Room width along X axis in meters")
    length: float = Field(..., gt=0, description="Room depth along Y axis in meters")
    floor: int = Field(default=1, description="Floor level index (1 = Ground Floor)")
    zone: CompassDirection = Field(default=CompassDirection.NORTH, description="Compass quadrant assigned")
    doors: List[Door] = Field(default_factory=list, description="Doors opening into or out of this room")
    windows: List[Window] = Field(default_factory=list, description="Windows providing light and ventilation")
    vastu_score: float = Field(default=100.0, ge=0, le=100, description="Vastu score for this room placement")
    vastu_remarks: str = Field(default="Optimal Vastu placement", description="Vastu audit feedback or remedy")

    @property
    def area_sqm(self) -> float:
        return round(self.width * self.length, 2)

    @property
    def area_sqft(self) -> float:
        return round(self.area_sqm * 10.7639, 2)

    @property
    def center(self) -> Tuple[float, float]:
        return (round(self.x + self.width / 2, 2), round(self.y + self.length / 2, 2))

    @property
    def bounds(self) -> Tuple[float, float, float, float]:
        """Returns (min_x, min_y, max_x, max_y)"""
        return (self.x, self.y, self.x + self.width, self.y + self.length)


class VastuAuditItem(BaseModel):
    """Detailed audit entry for an individual room or feature."""
    room_id: str
    room_name: str
    room_type: RoomType
    floor: int = Field(default=1, description="Floor level index")
    assigned_zone: CompassDirection
    preferred_zones: List[CompassDirection]
    score: float = Field(..., ge=0, le=100)
    status: str = Field(..., description="'Optimal', 'Acceptable', or 'Conflict'")
    remedy: Optional[str] = None


class NBCAuditItem(BaseModel):
    """Compliance check item against Indian National Building Code 2016."""
    rule_name: str
    required_value: str
    actual_value: str
    compliant: bool
    notes: str = ""


class CostBreakdown(BaseModel):
    """Itemized Indian construction budget and preliminary material Bill of Quantities (BOQ)."""
    built_up_area_sqm: float
    built_up_area_sqft: float
    rate_per_sqft: float
    total_estimated_cost_inr: float
    civil_cost_inr: float
    finishing_cost_inr: float
    mep_cost_inr: float
    labor_cost_inr: float
    cement_bags: int
    steel_kg: float
    sand_cft: float
    aggregate_cft: float
    bricks_count: int
    swimming_pool_cost_inr: float = Field(default=0.0, description="Swimming pool construction and filtration cost")
    home_theater_cost_inr: float = Field(default=0.0, description="Home movie theater acoustic & AV cost")
    target_budget_inr: float = Field(default=0.0, description="Client specified target budget in INR")
    budget_variance_inr: float = Field(default=0.0, description="Delta between target budget and total estimated cost")

    @property
    def formatted_total_inr(self) -> str:
        """Indian numbering format string (e.g., ₹ 24.50 Lakhs)."""
        if self.total_estimated_cost_inr >= 10000000:
            cr = self.total_estimated_cost_inr / 10000000
            return f"₹ {cr:.2f} Crores"
        elif self.total_estimated_cost_inr >= 100000:
            lakhs = self.total_estimated_cost_inr / 100000
            return f"₹ {lakhs:.2f} Lakhs"
        else:
            return f"₹ {self.total_estimated_cost_inr:,.0f}"


class FloorPlan(BaseModel):
    """Complete aggregated model representing the architectural house layout across 1 or more floors."""
    id: str = Field(default="fp_001", description="Floor plan identifier")
    title: str = Field(default="Vastu Compliant Floor Plan")
    plot: PlotInput
    num_floors: int = Field(default=1, ge=1, le=4, description="Total number of floors generated")
    rooms: List[Room] = Field(default_factory=list)
    walls: List[Wall] = Field(default_factory=list)
    doors: List[Door] = Field(default_factory=list)
    windows: List[Window] = Field(default_factory=list)
    total_builtup_area: float = Field(default=0.0, description="Total built-up area across all floors in sqm")
    total_carpet_area: float = Field(default=0.0, description="Total carpet area across all floors in sqm")
    ground_coverage_pct: float = Field(default=0.0, description="Ground coverage percentage (Ground Floor footprint / Plot Area)")
    fsi_far_achieved: float = Field(default=0.0, description="Floor Space Index achieved")
    vastu_compliance_score: float = Field(default=0.0, ge=0, le=100, description="Overall Vastu compliance score")
    vastu_audit: List[VastuAuditItem] = Field(default_factory=list)
    nbc_audit: List[NBCAuditItem] = Field(default_factory=list)
    cost_breakdown: Optional[CostBreakdown] = None
    ai_summary: Optional[str] = None

    def get_rooms_for_floor(self, floor: int) -> List[Room]:
        """Returns all rooms allocated to the specified floor level."""
        return [r for r in self.rooms if r.floor == floor]

    def get_walls_for_floor(self, floor: int) -> List[Wall]:
        """Returns all walls allocated to the specified floor level."""
        return [w for w in self.walls if getattr(w, "floor", 1) == floor]

    def get_doors_for_floor(self, floor: int) -> List[Door]:
        """Returns all doors allocated to the specified floor level."""
        return [d for d in self.doors if getattr(d, "floor", 1) == floor]

    def get_windows_for_floor(self, floor: int) -> List[Window]:
        """Returns all windows allocated to the specified floor level."""
        return [win for win in self.windows if getattr(win, "floor", 1) == floor]

    @model_validator(mode="after")
    def compute_aggregates(self) -> FloorPlan:
        if self.rooms:
            carpet = sum(r.area_sqm for r in self.rooms)
            self.total_carpet_area = round(carpet, 2)
            if self.total_builtup_area <= 0:
                self.total_builtup_area = round(carpet * 1.18, 2)

            # Ground floor specific footprint for ground coverage
            ground_rooms = [r for r in self.rooms if r.floor == 1]
            ground_carpet = sum(r.area_sqm for r in ground_rooms) if ground_rooms else carpet
            ground_builtup = round(ground_carpet * 1.18, 2)

            if self.plot.plot_area_sqm > 0:
                self.ground_coverage_pct = round((ground_builtup / self.plot.plot_area_sqm) * 100, 2)
                self.fsi_far_achieved = round(self.total_builtup_area / self.plot.plot_area_sqm, 2)
        return self
