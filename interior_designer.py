"""
interior_designer.py
AI Interior Design Engine for Vastu Architect AI.
Generates comprehensive room-by-room interior specifications, material schedules,
lighting plans, furniture checklists, and interior furnishing cost estimates.
Enforces our strict 5-token architectural design system:
  #090B0E, #F4F2ED, #8E95A2, #D96B27, #E5A93C
"""

from __future__ import annotations
import os
import json
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

from models.house_schema import FloorPlan, Room, CompassDirection


def _load_styles_data() -> Dict[str, Any]:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_path = os.path.join(base_dir, "data", "interior_styles.json")
    if os.path.exists(data_path):
        with open(data_path, "r", encoding="utf-8") as f:
            return json.load(f).get("styles", {})
    return {}


STYLES_DB = _load_styles_data()
DEFAULT_STYLE = "Neo-Vedic Teak & Brass"


class RoomInteriorSpec(BaseModel):
    """Detailed interior architecture and furnishing specification for a single room."""
    room_id: str = Field(..., description="Unique room ID matching architectural floorplan")
    room_name: str = Field(..., description="Human-readable room name")
    room_type: str = Field(..., description="Normalized functional room category")
    floor: int = Field(default=1, description="Floor level index (1 = Ground Floor)")
    width_ft: float = Field(..., description="Room width in feet")
    length_ft: float = Field(..., description="Room length/depth in feet")
    area_sqft: float = Field(..., description="Usable room area in square feet")
    vastu_zone: str = Field(..., description="Assigned Vastu compass zone")
    element: str = Field(..., description="Vastu elemental ruling: Water, Fire, Earth, Air, Space")
    wall_finish: str = Field(..., description="Specification for wall treatment")
    wall_color_hex: str = Field(..., description="Primary wall paint/finish color hex")
    wall_accent_hex: str = Field(..., description="Accent feature wall color hex")
    flooring_material: str = Field(..., description="Flooring tile/stone/wood spec")
    flooring_hex: str = Field(..., description="Flooring color hex for 3D shaders")
    false_ceiling: str = Field(..., description="False ceiling architectural detail")
    lighting_plan: List[str] = Field(default_factory=list, description="List of lighting fixtures & circuits")
    furniture_checklist: List[Dict[str, Any]] = Field(default_factory=list, description="Furniture items with dimensions")
    decor_accents: List[str] = Field(default_factory=list, description="Curated styling & decor accents")
    wood_finish: str = Field(..., description="Wood veneer / carpentry finish")
    wood_hex: str = Field(..., description="Wood shader color hex")
    metal_accent: str = Field(..., description="Metal hardware accent finish")
    metal_hex: str = Field(..., description="Metal accent color hex")
    fabric_hex: str = Field(..., description="Upholstery / textile color hex")
    estimated_interior_cost_inr: float = Field(default=0.0, description="Estimated interior cost in INR")


class InteriorPlan(BaseModel):
    """Complete interior design dossier covering all rooms and overall aesthetic."""
    style_name: str = Field(..., description="Active interior design style name")
    style_description: str = Field(..., description="Curated theme narrative")
    tagline: str = Field(..., description="Short aesthetic tagline")
    rate_per_sqft_inr: float = Field(..., description="Base interior rate per sqft")
    total_interior_cost_inr: float = Field(default=0.0, description="Total interior woodwork & furnishing budget")
    formatted_total_inr: str = Field(default="", description="Formatted total in INR (Lakhs / Crores)")
    lighting_temperature: str = Field(default="3000K Warm White", description="Global ambient lighting color temp")
    rooms: List[RoomInteriorSpec] = Field(default_factory=list, description="Room-by-room interior specifications")
    theme_materials: Dict[str, str] = Field(default_factory=dict, description="Global theme material specifications")

    def get_room_spec(self, room_id: str) -> Optional[RoomInteriorSpec]:
        for r in self.rooms:
            if r.room_id == room_id or r.room_name.lower() == room_id.lower():
                return r
        return None


def get_available_styles() -> List[str]:
    """Returns list of curated interior style names."""
    if STYLES_DB:
        return list(STYLES_DB.keys())
    return [
        "Neo-Vedic Teak & Brass",
        "Modern Minimalist",
        "Contemporary Indian",
        "Warm Japandi"
    ]


def get_style_details(style_name: str) -> Dict[str, Any]:
    """Retrieves style configuration dictionary or default."""
    if style_name in STYLES_DB:
        return STYLES_DB[style_name]
    for k, v in STYLES_DB.items():
        if k.lower() in style_name.lower():
            return v
    return STYLES_DB.get(DEFAULT_STYLE, {})


def _resolve_vastu_element(zone_str: str) -> str:
    """Maps Vastu compass zone to the Pancha Bhutas (Five Great Elements)."""
    z = zone_str.upper()
    if "NORTH_EAST" in z or "NORTH-EAST" in z or "ISHANYA" in z or "NORTH" in z:
        return "Water"  # Jal
    elif "SOUTH_EAST" in z or "SOUTH-EAST" in z or "AGNEYA" in z:
        return "Fire"   # Agni
    elif "SOUTH_WEST" in z or "SOUTH-WEST" in z or "NAIRUTYA" in z or "SOUTH" in z:
        return "Earth"  # Prithvi
    elif "NORTH_WEST" in z or "NORTH-WEST" in z or "VAYAVYA" in z or "WEST" in z:
        return "Air"    # Vayu
    else:
        return "Space"  # Akasha (Brahmasthan / Center)


def _generate_room_furniture(room_type: str, style_name: str, wood_spec: str) -> List[Dict[str, Any]]:
    """Builds a curated list of furniture items with dimensions matching the room type and style."""
    t = room_type.lower()
    if "living" in t:
        return [
            {"item": "Sectional L-Sofa", "dimensions": "8.0 × 6.0 ft", "material": "High-resilience foam, linen/khadi upholstery", "finish": "Warm texture"},
            {"item": "Center Coffee Table", "dimensions": "3.5 × 2.0 ft", "material": f"{wood_spec} with stone / glass inlay", "finish": "Matte sealed"},
            {"item": "Media Console & TV Feature Panel", "dimensions": "7.0 × 1.5 ft", "material": f"Wall-hung fluted {wood_spec} credenza", "finish": "Concealed wire raceway"},
            {"item": "Area Rug", "dimensions": "8.0 × 5.0 ft", "material": "Textured wool / handloom weave", "finish": "Geometric border"},
            {"item": "Accent Armchair", "dimensions": "2.8 × 2.6 ft", "material": f"Curved frame in {wood_spec}", "finish": "Upholstered seat"}
        ]
    elif "master" in t:
        return [
            {"item": "King Size Floating Bed", "dimensions": "6.5 × 6.0 ft", "material": f"Engineered wood in {wood_spec} with cushioned headboard", "finish": "Concealed base LED"},
            {"item": "Twin Bedside Nightstands", "dimensions": "1.8 × 1.4 ft (each)", "material": f"{wood_spec} with soft-close drawers", "finish": "Brass / dark metal pulls"},
            {"item": "Floor-to-Ceiling 4-Door Wardrobe", "dimensions": "7.5 × 2.0 × 8.5 ft", "material": f"Soft-close acrylic/veneer shutters in {wood_spec}", "finish": "Built-in sensor LED strips"},
            {"item": "Dresser Vanity Unit", "dimensions": "3.2 × 1.6 ft", "material": f"Floating console with anti-fog LED mirror", "finish": "Hidden jewelry organizer"},
            {"item": "Bedside Reading Sconces", "dimensions": "Dual fixtures", "material": "Directional warm 3000K brass/matte fixtures", "finish": "Independent rocker switches"}
        ]
    elif "bed" in t:
        return [
            {"item": "Queen Size Ergonomic Bed", "dimensions": "6.5 × 5.0 ft", "material": f"Box storage bed frame in {wood_spec}", "finish": "Padded fabric headboard"},
            {"item": "Bedside Nightstand", "dimensions": "1.8 × 1.4 ft", "material": f"{wood_spec} drawer unit", "finish": "Integrated USB charging ports"},
            {"item": "Modular 3-Door Sliding Wardrobe", "dimensions": "6.0 × 2.0 × 8.5 ft", "material": f"Synchronized sliding shutters in {wood_spec}", "finish": "Full-height mirror leaf"},
            {"item": "Study / Work Console", "dimensions": "4.0 × 2.0 ft", "material": f"Floating desk with cable management in {wood_spec}", "finish": "Ergonomic mesh/wood chair"}
        ]
    elif "kitchen" in t:
        return [
            {"item": "Granite / Quartz Counter Slab", "dimensions": "12.0 × 2.0 ft (Total Run)", "material": "20mm seamless quartz / Black Galaxy granite", "finish": "Chamfered pencil edge"},
            {"item": "Overhead Modular Cabinets", "dimensions": "12.0 × 1.2 × 2.5 ft", "material": "Marine-grade plywood with anti-scratch laminate", "finish": "Hydraulic lift-up doors & LED under-glow"},
            {"item": "Under-Counter Base Drawers", "dimensions": "12.0 × 2.0 × 2.8 ft", "material": "Tandem box soft-close cutlery and bottle pull-out racks", "finish": "Concealed Gola aluminum profiles"},
            {"item": "Kitchen Chimney & 3-Burner Hob", "dimensions": "60 cm auto-clean", "material": "Curved glass & stainless steel auto-ignition", "finish": "Baffle filter"},
            {"item": "Under-mount Sink & Faucet", "dimensions": "24 × 18 in", "material": "304 grade brushed stainless steel single bowl", "finish": "Gooseneck 360° pull-down spray"}
        ]
    elif "dining" in t:
        return [
            {"item": "6-Seater Architectural Dining Table", "dimensions": "5.5 × 3.2 ft", "material": f"Solid {wood_spec} frame with beveled quartz/wood top", "finish": "Satin waterborne seal"},
            {"item": "Cushioned Dining Chairs (Set of 6)", "dimensions": "1.6 × 1.6 ft (each)", "material": f"Ergonomically contoured {wood_spec} frames", "finish": "Stain-resistant fabric upholstery"},
            {"item": "Suspended Linear Pendant Bar", "dimensions": "4.0 ft length", "material": "Brushed brass or matte black linear fixture", "finish": "Warm dimmable 2700K-3000K"},
            {"item": "Crockery Storage Credenza", "dimensions": "4.5 × 1.5 × 3.0 ft", "material": f"{wood_spec} with fluted tinted glass shutters", "finish": "Internal warm sensor LED"}
        ]
    elif "puja" in t or "pooja" in t:
        return [
            {"item": "Vedic Mandir Altar Pedestal", "dimensions": "4.0 × 2.0 × 5.5 ft", "material": f"Solid {wood_spec} with sacred Makrana marble altar base", "finish": "Intricate CNC carved back panel"},
            {"item": "Backlit Om / Gayatri Aura Panel", "dimensions": "3.0 × 3.0 ft", "material": "Brushed brass silhouette with warm 2700K halo LED", "finish": "Diffused glow"},
            {"item": "Mandir Accessory Drawers", "dimensions": "3.5 × 1.8 × 1.2 ft", "material": f"{wood_spec} with concealed soft-close runners", "finish": "Brass traditional bells & diya hooks"}
        ]
    elif "bath" in t or "toilet" in t or "wc" in t:
        return [
            {"item": "Floating Vanity Basin Counter", "dimensions": "3.0 × 1.8 ft", "material": "Waterproof HDHMR with quartz countertop and vessel basin", "finish": "Brushed brass or chrome tall pillar tap"},
            {"item": "Anti-Fog Backlit Vanity Mirror", "dimensions": "2.5 × 2.0 ft", "material": "5mm copper-free silver mirror with touch-dimmer LED", "finish": "Frosted halo perimeter"},
            {"item": "Wall-Hung Concealed WC", "dimensions": "1.8 × 1.2 ft", "material": "Vitreous china with rimless flushing bowl", "finish": "Dual-flush pneumatic glass actuator plate"},
            {"item": "Glass Shower Partition", "dimensions": "3.5 × 6.5 ft", "material": "10mm toughened clear glass with floor stabilizer bar", "finish": "Anti-limescale easy-clean coating"}
        ]
    else:  # Balcony, Staircase, Utility
        return [
            {"item": "Compact Console / Planter Rail", "dimensions": "Custom fit", "material": f"Weatherproof {wood_spec} / metal framing", "finish": "Anti-corrosion coating"},
            {"item": "Ambient Sconce Lighting", "dimensions": "Dual fixtures", "material": "IP65 rated warm outdoor wall fixtures", "finish": "Matte architectural finish"}
        ]


def _generate_decor_accents(room_type: str, style_name: str) -> List[str]:
    """Generates room-appropriate decor and accent suggestions."""
    t = room_type.lower()
    if "living" in t:
        return [
            "Curated architectural ceramic vases on coffee table",
            "Framed minimalist graphic or traditional Tanjore artwork",
            "Indoor Fiddle Leaf Fig in fluted ceramic planter"
        ]
    elif "master" in t:
        return [
            "Textured bouclé bed runner and accent cushions",
            "Abstract watercolor wall diptych above headboard",
            "Sculptural ceramic carafe and tumbler on nightstand"
        ]
    elif "bed" in t:
        return [
            "Minimalist floating wall book-ledge in matching veneer",
            "Acoustic felt memo board above study desk",
            "Warm fabric Roman blinds with blackout lining"
        ]
    elif "kitchen" in t:
        return [
            "Magnetic knife strip & brass hanging spice rails",
            "Ceramic herb planter jars on windowsill",
            "Warm under-counter ambient kick-plate LED line"
        ]
    elif "dining" in t:
        return [
            "Handcrafted terracotta / ceramic centerpiece fruit bowl",
            "Large arch wall mirror reflecting daylight",
            "Full-length sheer and acoustic drape stack"
        ]
    elif "puja" in t or "pooja" in t:
        return [
            "Solid brass hanging deepak / prayer bells with chain",
            "Natural sandalwood oil diffuser and fresh marigold tray",
            "Traditional brass Urli filled with water and floating lotus buds"
        ]
    elif "bath" in t or "toilet" in t or "wc" in t:
        return [
            "Matte ceramic lotion dispenser and soap dish set",
            "Rolled waffle-weave hand towels in woven basket",
            "Recessed niche shampoo shelf with hidden warm LED strip"
        ]
    return ["Architectural wall lighting", "Indoor green accent pot"]


def generate_interior_plan(
    floor_plan: FloorPlan,
    style_name: str = DEFAULT_STYLE,
    vastu_report: Optional[List[Any]] = None
) -> InteriorPlan:
    """
    Generates a complete, room-by-room interior specification plan
    harmonized with Vastu elemental zones and selected interior style.
    """
    style_cfg = get_style_details(style_name)
    actual_style_name = style_cfg.get("name", DEFAULT_STYLE)
    materials = style_cfg.get("materials", {})
    lighting = style_cfg.get("lighting", {})
    element_palette = style_cfg.get("vastu_element_palette", {})
    base_rate = float(style_cfg.get("rate_per_sqft_inr", 1850.0))

    # Room-type cost multipliers relative to base interior rate
    cost_multipliers = {
        "kitchen": 1.45,
        "master bedroom": 1.25,
        "living room": 1.20,
        "dining room": 1.10,
        "puja room": 1.35,
        "bathroom/wc": 1.20,
        "bedroom": 1.10,
        "balcony": 0.65,
        "staircase": 0.50,
        "utility": 0.60
    }

    room_specs: List[RoomInteriorSpec] = []
    total_interior_cost = 0.0

    # Process all rooms across all floors
    for room in floor_plan.rooms:
        w_ft = round(room.width * 3.28084, 1)
        l_ft = round(room.length * 3.28084, 1)
        area_sqft = round(room.area_sqft, 1) if hasattr(room, "area_sqft") else round(room.width * room.length * 10.7639, 1)
        z_name = getattr(room.zone, "value", str(room.zone))

        element = _resolve_vastu_element(z_name)
        elem_cfg = element_palette.get(element, {
            "accent_name": "Warm Accent",
            "accent_hex": materials.get("wall_accent_hex", "#E5A93C"),
            "wall_tint_hex": materials.get("wall_color_hex", "#FAF8F5")
        })

        wall_finish = f"{materials.get('wall_finish', 'Lime-wash finish')} with {elem_cfg.get('accent_name', 'accent tone')}"
        wall_color = elem_cfg.get("wall_tint_hex", materials.get("wall_color_hex", "#FAF8F5"))
        wall_accent = elem_cfg.get("accent_hex", materials.get("wall_accent_hex", "#E5A93C"))
        flooring_mat = materials.get("flooring_material", "Italian porcelain tiles")
        flooring_hex = materials.get("flooring_hex", "#E8DFD1")
        wood_fin = materials.get("wood_finish", "Warm teak veneer")
        wood_hex = materials.get("wood_hex", "#7A4A24")
        metal_fin = materials.get("metal_accent", "Brushed brass")
        metal_hex = materials.get("metal_hex", "#E5A93C")
        fabric_hex = materials.get("fabric_hex", "#D96B27")
        false_ceiling = materials.get("false_ceiling", "Gypsum false ceiling with warm LED cove")

        # Specific lighting circuits per room
        lighting_circuits = [
            f"Ambient Cove: {lighting.get('ambient', '3000K warm diffused cove')}",
            f"Downlights: {lighting.get('task', 'COB anti-glare spotlights')}",
            f"Feature Accent: {lighting.get('accent', 'Pendant / wall sconce highlight')}"
        ]

        furniture = _generate_room_furniture(room.name, actual_style_name, wood_fin)
        decor = _generate_decor_accents(room.name, actual_style_name)

        # Calculate estimated interior cost for room
        multiplier = 1.0
        r_name_lower = room.name.lower()
        for k_term, mult in cost_multipliers.items():
            if k_term in r_name_lower:
                multiplier = mult
                break

        room_interior_cost = round(area_sqft * base_rate * multiplier, 2)
        total_interior_cost += room_interior_cost

        spec = RoomInteriorSpec(
            room_id=room.id,
            room_name=room.name,
            room_type=room.room_type.value if hasattr(room.room_type, "value") else str(room.room_type),
            floor=getattr(room, "floor", 1),
            width_ft=w_ft,
            length_ft=l_ft,
            area_sqft=area_sqft,
            vastu_zone=z_name,
            element=element,
            wall_finish=wall_finish,
            wall_color_hex=wall_color,
            wall_accent_hex=wall_accent,
            flooring_material=flooring_mat,
            flooring_hex=flooring_hex,
            false_ceiling=false_ceiling,
            lighting_plan=lighting_circuits,
            furniture_checklist=furniture,
            decor_accents=decor,
            wood_finish=wood_fin,
            wood_hex=wood_hex,
            metal_accent=metal_fin,
            metal_hex=metal_hex,
            fabric_hex=fabric_hex,
            estimated_interior_cost_inr=room_interior_cost
        )
        room_specs.append(spec)

    # Format INR string (e.g. ₹ 18.5 Lakhs or ₹ 1.25 Cr)
    if total_interior_cost >= 10000000:
        formatted_cost = f"₹ {total_interior_cost / 10000000:.2f} Cr"
    elif total_interior_cost >= 100000:
        formatted_cost = f"₹ {total_interior_cost / 100000:.2f} Lakhs"
    else:
        formatted_cost = f"₹ {total_interior_cost:,.0f}"

    return InteriorPlan(
        style_name=actual_style_name,
        style_description=style_cfg.get("description", ""),
        tagline=style_cfg.get("tagline", ""),
        rate_per_sqft_inr=base_rate,
        total_interior_cost_inr=round(total_interior_cost, 2),
        formatted_total_inr=formatted_cost,
        lighting_temperature=materials.get("lighting_temperature", "3000K Warm White"),
        rooms=room_specs,
        theme_materials=materials
    )
