"""
blender_generator.py
Headless Blender Python script and automation engine to extrude 2D architectural floor plans
into multi-floor 3D geometry with modern interior furniture, PBR materials, three-point lighting,
isometric exterior rendering, top-down 45° dollhouse interior cutaway rendering, and GLB export.

CLI Usage:
  blender --background --python blender_generator.py -- --plan <path_to_plan.json> --render <exterior.png> --interior_render <cutaway.png> --glb <house_interior_3d.glb> [--blend <output.blend>]

Python API Usage:
  from blender_generator import generate_3d_house_model
  success, msg = generate_3d_house_model(floorplan_data, render_path="3d_exterior_render.png", interior_render_path="3d_interior_cutaway.png", glb_path="house_interior_3d.glb")
"""

from __future__ import annotations
import sys
import os
import glob
import json
import shutil
import argparse
import subprocess
from typing import Optional, Dict, Any, Tuple, List

# Detection of Blender's internal 'bpy' module
try:
    import bpy
    import mathutils
    IN_BLENDER = True
except ImportError:
    IN_BLENDER = False


# ---------------------------------------------------------------------------
# BLENDER RUNTIME GENERATOR (Runs inside Blender)
# ---------------------------------------------------------------------------

def _get_or_create_material(
    name: str,
    base_color: Tuple[float, float, float, float],
    roughness: float = 0.5,
    transmission: float = 0.0,
    alpha: float = 1.0,
    metallic: float = 0.0,
    emission_color: Optional[Tuple[float, float, float, float]] = None,
    emission_strength: float = 0.0
):
    """Creates or retrieves a Principled BSDF material with specified physical properties."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.blend_method = 'BLEND' if alpha < 1.0 or transmission > 0.0 else 'OPAQUE'
    nodes = mat.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")

    if bsdf:
        if "Base Color" in bsdf.inputs:
            bsdf.inputs["Base Color"].default_value = base_color
        if "Roughness" in bsdf.inputs:
            bsdf.inputs["Roughness"].default_value = roughness
        if "Metallic" in bsdf.inputs:
            bsdf.inputs["Metallic"].default_value = metallic
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = transmission
        elif "Transmission" in bsdf.inputs:
            bsdf.inputs["Transmission"].default_value = transmission
        if "Alpha" in bsdf.inputs:
            bsdf.inputs["Alpha"].default_value = alpha

        if emission_color is not None:
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = emission_color
            elif "Emission" in bsdf.inputs:
                bsdf.inputs["Emission"].default_value = emission_color
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = emission_strength

    return mat


def _point_in_or_near_box(px: float, py: float, bx: float, by: float, bw: float, bl: float, tolerance: float = 0.4) -> bool:
    """Checks if point (px, py) is within or close to the perimeter of a rectangle."""
    return (bx - tolerance <= px <= bx + bw + tolerance) and (by - tolerance <= py <= by + bl + tolerance)


def _create_box(name: str, location: Tuple[float, float, float], scale: Tuple[float, float, float], material=None):
    """Helper to create a box with location, scale, and material."""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    if material:
        obj.data.materials.append(material)
    return obj


def _create_cylinder(name: str, location: Tuple[float, float, float], radius: float, depth: float, material=None, rotation=(0, 0, 0)):
    """Helper to create a cylinder with location, radius, depth, and material."""
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=depth, location=location, rotation=rotation)
    obj = bpy.context.active_object
    obj.name = name
    if material:
        obj.data.materials.append(material)
    return obj


def _collides_with_door(fx: float, fy: float, fw: float, fl: float, doors: List[Dict[str, Any]], clearance: float = 0.85) -> bool:
    """Returns True if furniture box (fx, fy, fw, fl) falls within the door clearance zone."""
    f_min_x = fx - fw / 2.0
    f_max_x = fx + fw / 2.0
    f_min_y = fy - fl / 2.0
    f_max_y = fy + fl / 2.0

    for d in doors:
        dx = float(d.get("x", 0.0))
        dy = float(d.get("y", 0.0))
        dw = float(d.get("width", 0.9))
        dcx = dx + dw / 2.0
        dcy = dy

        if (f_min_x <= dcx + clearance and f_max_x >= dcx - clearance and
            f_min_y <= dcy + clearance and f_max_y >= dcy - clearance):
            return True
    return False


# ---------------------------------------------------------------------------
# PROCEDURAL MODERN INTERIOR FURNITURE GENERATORS
# ---------------------------------------------------------------------------

def _place_living_room(rx: float, ry: float, rw: float, rl: float, z_base: float, f: int, rname: str, room_doors: List[Dict[str, Any]], mats: Dict[str, Any]):
    """Generates modern L-shaped sofa, coffee table, TV console unit, OLED display, and area rug."""
    in_x1, in_x2 = rx + 0.23, rx + rw - 0.23
    in_y1, in_y2 = ry + 0.23, ry + rl - 0.23
    in_w = in_x2 - in_x1
    in_l = in_y2 - in_y1
    in_cx, in_cy = (in_x1 + in_x2) / 2.0, (in_y1 + in_y2) / 2.0

    # 1. Area Rug
    rug_w = min(2.5, max(1.4, in_w * 0.62))
    rug_l = min(2.1, max(1.3, in_l * 0.58))
    _create_box(f"{rname}_AreaRug_F{f}", (in_cx, in_cy, z_base + 0.015), (rug_w, rug_l, 0.02), mats["rug"])

    # 2. Modern L-Shaped Sofa
    couch_len = min(2.2, max(1.3, in_w * 0.58))
    couch_depth = 0.85
    sofa_x = in_x1 + couch_len / 2.0 + 0.15
    sofa_y = in_y1 + couch_depth / 2.0 + 0.12

    if _collides_with_door(sofa_x, sofa_y, couch_len, couch_depth, room_doors):
        sofa_y = in_y2 - couch_depth / 2.0 - 0.12

    # Main Couch Base & Cushions
    _create_box(f"{rname}_SofaBase_F{f}", (sofa_x, sofa_y, z_base + 0.22), (couch_len, couch_depth, 0.44), mats["fabric_sofa"])
    back_y = sofa_y - couch_depth/2.0 + 0.08 if sofa_y < in_cy else sofa_y + couch_depth/2.0 - 0.08
    _create_box(f"{rname}_SofaBack_F{f}", (sofa_x, back_y, z_base + 0.48), (couch_len, 0.16, 0.55), mats["fabric_sofa"])
    _create_box(f"{rname}_SofaTrim_F{f}", (sofa_x, sofa_y, z_base + 0.04), (couch_len * 1.01, couch_depth * 1.01, 0.06), mats["oak"])

    # Chaise Return (L-Return)
    chaise_len = min(1.3, max(0.85, in_l * 0.35))
    chaise_w = 0.82
    chaise_x = sofa_x - couch_len/2.0 + chaise_w/2.0
    chaise_y = sofa_y + (chaise_len/2.0 + couch_depth/2.0 - 0.2) if sofa_y < in_cy else sofa_y - (chaise_len/2.0 + couch_depth/2.0 - 0.2)
    if not _collides_with_door(chaise_x, chaise_y, chaise_w, chaise_len, room_doors):
        _create_box(f"{rname}_SofaChaise_F{f}", (chaise_x, chaise_y, z_base + 0.22), (chaise_w, chaise_len, 0.44), mats["fabric_sofa"])

    # 3. Center Coffee Table
    ct_x = sofa_x + 0.20
    ct_y = in_cy
    if not _collides_with_door(ct_x, ct_y, 0.90, 0.55, room_doors):
        _create_box(f"{rname}_CoffeeTableTop_F{f}", (ct_x, ct_y, z_base + 0.38), (0.90, 0.55, 0.04), mats["walnut"])
        _create_box(f"{rname}_CoffeeTableLegs_F{f}", (ct_x, ct_y, z_base + 0.18), (0.84, 0.49, 0.34), mats["metal"])

    # 4. TV Console Unit on Opposite Wall
    tv_y = in_y2 - 0.24 if sofa_y < in_cy else in_y1 + 0.24
    tv_x = in_cx
    console_w = min(2.0, max(1.2, in_w * 0.52))
    if not _collides_with_door(tv_x, tv_y, console_w, 0.40, room_doors):
        _create_box(f"{rname}_TVConsole_F{f}", (tv_x, tv_y, z_base + 0.25), (console_w, 0.40, 0.50), mats["walnut"])
        tv_w = min(1.4, console_w * 0.85)
        _create_box(f"{rname}_TVOLED_F{f}", (tv_x, tv_y, z_base + 1.15), (tv_w, 0.05, 0.75), mats["granite"])


def _place_bedroom(rx: float, ry: float, rw: float, rl: float, z_base: float, f: int, rname: str, rtype: str, room_doors: List[Dict[str, Any]], mats: Dict[str, Any]):
    """Generates Queen/King bed with headboard, two side tables with lamps, and floor-to-ceiling wardrobe."""
    in_x1, in_x2 = rx + 0.23, rx + rw - 0.23
    in_y1, in_y2 = ry + 0.23, ry + rl - 0.23
    in_w = in_x2 - in_x1
    in_l = in_y2 - in_y1
    in_cx, in_cy = (in_x1 + in_x2) / 2.0, (in_y1 + in_y2) / 2.0

    is_master = "master" in rname.lower() or "master" in rtype.lower()
    bed_w = 1.85 if is_master else 1.60
    bed_l = 2.05

    # 1. Bed Alignment
    head_y = in_y1 + 0.10
    bed_cy = in_y1 + bed_l / 2.0 + 0.12
    bed_cx = in_cx

    if _collides_with_door(bed_cx, bed_cy, bed_w + 0.6, bed_l, room_doors):
        head_y = in_y2 - 0.10
        bed_cy = in_y2 - bed_l / 2.0 - 0.12

    # Bed Base & Mattress
    _create_box(f"{rname}_BedBase_F{f}", (bed_cx, bed_cy, z_base + 0.18), (bed_w * 1.02, bed_l * 1.02, 0.34), mats["walnut"])
    _create_box(f"{rname}_Mattress_F{f}", (bed_cx, bed_cy, z_base + 0.45), (bed_w * 0.96, bed_l * 0.96, 0.24), mats["warm_white"])
    duvet_y = bed_cy - 0.20 if head_y < in_cy else bed_cy + 0.20
    _create_box(f"{rname}_Duvet_F{f}", (bed_cx, duvet_y, z_base + 0.50), (bed_w * 0.94, bed_l * 0.60, 0.08), mats["fabric_sofa"])
    hb_y = in_y1 + 0.06 if head_y < in_cy else in_y2 - 0.06
    _create_box(f"{rname}_Headboard_F{f}", (bed_cx, hb_y, z_base + 0.65), (bed_w + 0.30, 0.12, 1.15), mats["oak"])
    pillow_y = in_y1 + 0.35 if head_y < in_cy else in_y2 - 0.35
    _create_box(f"{rname}_Pillow1_F{f}", (bed_cx - bed_w*0.25, pillow_y, z_base + 0.60), (0.55, 0.38, 0.12), mats["warm_white"])
    _create_box(f"{rname}_Pillow2_F{f}", (bed_cx + bed_w*0.25, pillow_y, z_base + 0.60), (0.55, 0.38, 0.12), mats["warm_white"])

    # 2. Side Tables with Lamps
    for side, sign in [("Left", -1), ("Right", 1)]:
        side_x = bed_cx + sign * (bed_w / 2.0 + 0.30)
        side_y = hb_y + (0.22 if head_y < in_cy else -0.22)
        if not _collides_with_door(side_x, side_y, 0.45, 0.40, room_doors):
            _create_box(f"{rname}_Nightstand_{side}_F{f}", (side_x, side_y, z_base + 0.26), (0.46, 0.40, 0.50), mats["walnut"])
            _create_cylinder(f"{rname}_LampBase_{side}_F{f}", (side_x, side_y, z_base + 0.54), 0.08, 0.06, mats["metal"])
            _create_cylinder(f"{rname}_LampShade_{side}_F{f}", (side_x, side_y, z_base + 0.68), 0.14, 0.22, mats["warm_light"])

    # 3. Floor-to-Ceiling Wardrobe
    wardrobe_x = in_x2 - 0.32
    wardrobe_y = in_cy
    wardrobe_w = 0.62
    wardrobe_l = min(2.2, max(1.2, in_l * 0.55))
    if _collides_with_door(wardrobe_x, wardrobe_y, wardrobe_w, wardrobe_l, room_doors):
        wardrobe_x = in_x1 + 0.32
    if not _collides_with_door(wardrobe_x, wardrobe_y, wardrobe_w, wardrobe_l, room_doors):
        _create_box(f"{rname}_Wardrobe_F{f}", (wardrobe_x, wardrobe_y, z_base + 1.20), (wardrobe_w, wardrobe_l, 2.40), mats["oak"])
        _create_box(f"{rname}_WardrobeHandle_F{f}", (wardrobe_x + (-0.31 if wardrobe_x > in_cx else 0.31), wardrobe_y, z_base + 1.15), (0.02, wardrobe_l * 0.4, 0.03), mats["metal"])


def _place_kitchen(rx: float, ry: float, rw: float, rl: float, z_base: float, f: int, rname: str, room_doors: List[Dict[str, Any]], mats: Dict[str, Any]):
    """Generates modular kitchen counter slab, granite countertop, overhead cabinets, sink, and cooktop."""
    in_x1, in_x2 = rx + 0.23, rx + rw - 0.23
    in_y1, in_y2 = ry + 0.23, ry + rl - 0.23
    in_w = in_x2 - in_x1

    counter_depth = 0.60
    counter_h = 0.86
    granite_h = 0.04

    c_len = min(in_w - 0.2, max(1.6, in_w * 0.85))
    c_x = in_x1 + c_len / 2.0 + 0.10
    c_y = in_y1 + counter_depth / 2.0 + 0.02

    if _collides_with_door(c_x, c_y, c_len, counter_depth, room_doors):
        c_y = in_y2 - counter_depth / 2.0 - 0.02

    # Base Cabinetry & Granite
    _create_box(f"{rname}_CounterBase_F{f}", (c_x, c_y, z_base + counter_h/2.0), (c_len, counter_depth, counter_h), mats["warm_white"])
    _create_box(f"{rname}_GraniteSlab_F{f}", (c_x, c_y, z_base + counter_h + granite_h/2.0), (c_len * 1.01, counter_depth * 1.02, granite_h), mats["granite"])
    upper_y = c_y + (0.12 if c_y < ry + rl/2.0 else -0.12)
    _create_box(f"{rname}_UpperCabinets_F{f}", (c_x, upper_y, z_base + 1.85), (c_len * 0.95, 0.36, 0.70), mats["oak"])

    # 4-Burner Cooktop
    stove_x = c_x + c_len * 0.22
    _create_box(f"{rname}_StoveCooktop_F{f}", (stove_x, c_y, z_base + counter_h + granite_h + 0.02), (0.75, 0.50, 0.04), mats["granite"])
    for bx_off in [-0.18, 0.18]:
        for by_off in [-0.12, 0.12]:
            _create_cylinder(f"{rname}_Burner_{bx_off}_{by_off}_F{f}", (stove_x + bx_off, c_y + by_off, z_base + counter_h + granite_h + 0.045), 0.07, 0.015, mats["metal"])

    # Undermount Stainless Sink & Faucet
    sink_x = c_x - c_len * 0.25
    _create_box(f"{rname}_KitchenSink_F{f}", (sink_x, c_y, z_base + counter_h + granite_h/2.0 + 0.01), (0.60, 0.45, 0.02), mats["metal"])
    _create_cylinder(f"{rname}_Faucet_F{f}", (sink_x, c_y + 0.15, z_base + counter_h + 0.18), 0.02, 0.22, mats["metal"])


def _place_dining(rx: float, ry: float, rw: float, rl: float, z_base: float, f: int, rname: str, room_doors: List[Dict[str, Any]], mats: Dict[str, Any]):
    """Generates 4 or 6-seater dining table with chairs and hanging pendant light."""
    in_x1, in_x2 = rx + 0.23, rx + rw - 0.23
    in_y1, in_y2 = ry + 0.23, ry + rl - 0.23
    in_cx, in_cy = (in_x1 + in_x2) / 2.0, (in_y1 + in_y2) / 2.0

    t_w = min(1.65, max(1.20, (in_x2 - in_x1) * 0.55))
    t_l = 0.90
    t_h = 0.76

    # 1. Dining Tabletop & Legs
    _create_box(f"{rname}_DiningTableTop_F{f}", (in_cx, in_cy, z_base + t_h), (t_w, t_l, 0.04), mats["oak"])
    for lx in [-t_w/2.0 + 0.08, t_w/2.0 - 0.08]:
        for ly in [-t_l/2.0 + 0.08, t_l/2.0 - 0.08]:
            _create_box(f"{rname}_TableLeg_{lx}_{ly}_F{f}", (in_cx + lx, in_cy + ly, z_base + t_h/2.0), (0.06, 0.06, t_h), mats["metal"])

    # 2. Dining Chairs
    chair_offsets_x = [-t_w * 0.26, t_w * 0.26] if t_w < 1.4 else [-t_w * 0.32, 0.0, t_w * 0.32]
    for cx_off in chair_offsets_x:
        for cy_sign in [-1, 1]:
            chair_y = in_cy + cy_sign * (t_l / 2.0 + 0.26)
            chair_x = in_cx + cx_off
            if not _collides_with_door(chair_x, chair_y, 0.42, 0.42, room_doors):
                _create_box(f"{rname}_ChairSeat_{cx_off}_{cy_sign}_F{f}", (chair_x, chair_y, z_base + 0.46), (0.42, 0.42, 0.05), mats["fabric_sofa"])
                back_y = chair_y + (cy_sign * 0.18)
                _create_box(f"{rname}_ChairBack_{cx_off}_{cy_sign}_F{f}", (chair_x, back_y, z_base + 0.68), (0.42, 0.04, 0.40), mats["fabric_sofa"])
                _create_box(f"{rname}_ChairLegs_{cx_off}_{cy_sign}_F{f}", (chair_x, chair_y, z_base + 0.22), (0.36, 0.36, 0.44), mats["oak"])

    # 3. Modern Pendant Light
    _create_cylinder(f"{rname}_PendantCord_F{f}", (in_cx, in_cy, z_base + 2.55), 0.01, 0.80, mats["metal"])
    _create_cylinder(f"{rname}_PendantShade_F{f}", (in_cx, in_cy, z_base + 2.15), 0.18, 0.16, mats["warm_light"])


def _place_bathroom(rx: float, ry: float, rw: float, rl: float, z_base: float, f: int, rname: str, room_doors: List[Dict[str, Any]], mats: Dict[str, Any]):
    """Generates wall-hung WC, vanity sink counter with mirror, and frameless glass shower partition."""
    in_x1, in_x2 = rx + 0.23, rx + rw - 0.23
    in_y1, in_y2 = ry + 0.23, ry + rl - 0.23
    in_w = in_x2 - in_x1
    in_l = in_y2 - in_y1
    in_cx, in_cy = (in_x1 + in_x2) / 2.0, (in_y1 + in_y2) / 2.0

    # 1. Wall-Hung WC
    wc_x = in_x1 + 0.35
    wc_y = in_y2 - 0.32
    if _collides_with_door(wc_x, wc_y, 0.4, 0.55, room_doors):
        wc_y = in_y1 + 0.32
    _create_box(f"{rname}_WallHungWC_F{f}", (wc_x, wc_y, z_base + 0.42), (0.38, 0.54, 0.38), mats["porcelain"])
    _create_box(f"{rname}_FlushPlate_F{f}", (wc_x, in_y2 - 0.02 if wc_y > in_cy else in_y1 + 0.02, z_base + 0.85), (0.22, 0.02, 0.15), mats["metal"])

    # 2. Vanity Counter & Mirror
    vanity_x = in_x2 - 0.45
    vanity_y = in_cy
    vanity_w = 0.50
    vanity_l = min(0.90, in_l * 0.55)
    if not _collides_with_door(vanity_x, vanity_y, vanity_w, vanity_l, room_doors):
        _create_box(f"{rname}_VanityCabinet_F{f}", (vanity_x, vanity_y, z_base + 0.42), (vanity_w, vanity_l, 0.80), mats["walnut"])
        _create_box(f"{rname}_VanityBasin_F{f}", (vanity_x, vanity_y, z_base + 0.85), (vanity_w * 0.85, vanity_l * 0.70, 0.10), mats["porcelain"])
        _create_box(f"{rname}_VanityMirror_F{f}", (in_x2 - 0.02, vanity_y, z_base + 1.45), (0.02, vanity_l * 0.80, 0.75), mats["metal"])

    # 3. Frameless Glass Shower Partition
    shower_x = in_cx
    shower_y = in_y1 + min(1.0, in_l * 0.35)
    _create_box(f"{rname}_ShowerGlass_F{f}", (shower_x, shower_y, z_base + 1.05), (min(0.95, in_w * 0.65), 0.02, 2.05), mats["shower_glass"])


def _place_pooja(rx: float, ry: float, rw: float, rl: float, z_base: float, f: int, rname: str, room_doors: List[Dict[str, Any]], mats: Dict[str, Any]):
    """Generates stepped wooden mandir pedestal, brass diya accents, and warm shrine spotlight."""
    in_x1, in_x2 = rx + 0.23, rx + rw - 0.23
    in_y1, in_y2 = ry + 0.23, ry + rl - 0.23
    in_cx, in_cy = (in_x1 + in_x2) / 2.0, (in_y1 + in_y2) / 2.0

    mandir_y = in_y2 - 0.32
    mandir_x = in_cx
    if _collides_with_door(mandir_x, mandir_y, 0.8, 0.5, room_doors):
        mandir_y = in_y1 + 0.32

    # Stepped Wooden Mandir Pedestal
    _create_box(f"{rname}_MandirBase_F{f}", (mandir_x, mandir_y, z_base + 0.25), (0.85, 0.52, 0.48), mats["teakwood"])
    _create_box(f"{rname}_MandirAltar_F{f}", (mandir_x, mandir_y, z_base + 0.68), (0.74, 0.44, 0.40), mats["teakwood"])
    _create_box(f"{rname}_MandirCanopy_F{f}", (mandir_x, mandir_y, z_base + 1.05), (0.60, 0.36, 0.35), mats["teakwood"])

    # Brass Diya Accents
    _create_cylinder(f"{rname}_BrassDiya1_F{f}", (mandir_x - 0.22, mandir_y - 0.08, z_base + 0.92), 0.05, 0.12, mats["metal"])
    _create_cylinder(f"{rname}_BrassDiya2_F{f}", (mandir_x + 0.22, mandir_y - 0.08, z_base + 0.92), 0.05, 0.12, mats["metal"])

    # Warm Spotlight Fixture
    _create_cylinder(f"{rname}_PoojaSpotlight_F{f}", (mandir_x, mandir_y, z_base + 2.50), 0.10, 0.08, mats["warm_light"])


def _place_room_furniture(rm: Dict[str, Any], f: int, z_base: float, f_doors: List[Dict[str, Any]], mats: Dict[str, Any]):
    """Dispatcher to inspect room metadata and place appropriate procedural 3D modern furniture."""
    rname = rm.get("name", f"Room_{f}")
    rtype = rm.get("room_type", "")
    rx = float(rm.get("x", 0.0))
    ry = float(rm.get("y", 0.0))
    rw = float(rm.get("width", 3.0))
    rl = float(rm.get("length", 3.0))

    room_doors = [d for d in f_doors if _point_in_or_near_box(float(d.get("x", rx)), float(d.get("y", ry)), rx, ry, rw, rl, tolerance=0.35)]
    rname_l = rname.lower()
    rtype_l = rtype.lower()

    if "living" in rname_l or "living" in rtype_l or "lounge" in rname_l or "hall" in rname_l:
        _place_living_room(rx, ry, rw, rl, z_base, f, rname, room_doors, mats)
    elif "bed" in rname_l or "bed" in rtype_l:
        _place_bedroom(rx, ry, rw, rl, z_base, f, rname, rtype, room_doors, mats)
    elif "kitchen" in rname_l or "kitchen" in rtype_l:
        _place_kitchen(rx, ry, rw, rl, z_base, f, rname, room_doors, mats)
    elif "dining" in rname_l or "dining" in rtype_l:
        _place_dining(rx, ry, rw, rl, z_base, f, rname, room_doors, mats)
    elif any(k in rname_l or k in rtype_l for k in ["bath", "toilet", "wc"]):
        _place_bathroom(rx, ry, rw, rl, z_base, f, rname, room_doors, mats)
    elif "pooja" in rname_l or "pooja" in rtype_l or "mandir" in rname_l or "prayer" in rname_l:
        _place_pooja(rx, ry, rw, rl, z_base, f, rname, room_doors, mats)
    elif "balcony" in rname_l or "balcony" in rtype_l:
        _create_box(f"{rname}_Railing_F{f}", (rx + rw/2.0, ry + rl - 0.05, z_base + 0.45), (rw, 0.05, 0.90), mats["shower_glass"])


# ---------------------------------------------------------------------------
# FULL ARCHITECTURAL SCENE BUILDER
# ---------------------------------------------------------------------------

def build_blender_scene(
    data: Dict[str, Any],
    render_path: Optional[str] = None,
    interior_render_path: Optional[str] = None,
    glb_path: Optional[str] = None,
    blend_path: Optional[str] = None,
    resolution: Tuple[int, int] = (1280, 720)
):
    """
    Constructs multi-floor 3D walls, slabs, doors, windows, stairs, procedural modern furniture,
    lighting, renders both exterior and dollhouse cutaway views, and exports GLB.
    Must be executed inside Blender Python environment.
    """
    if not IN_BLENDER:
        raise RuntimeError("build_blender_scene must be run inside Blender's Python runtime.")

    # 1. Reset scene
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    # 2. Setup World Environment
    world = bpy.data.worlds.new(name="ArchitecturalWorld")
    scene.world = world
    world.use_nodes = True
    bg_node = world.node_tree.nodes.get("Background")
    if bg_node:
        bg_node.inputs["Color"].default_value = (0.82, 0.89, 0.96, 1.0)
        bg_node.inputs["Strength"].default_value = 1.15

    # 3. Create Architectural and Modern Interior Materials
    mats = {
        "ext_wall": _get_or_create_material("Mat_ExteriorPlaster", (0.90, 0.88, 0.84, 1.0), roughness=0.75),
        "int_wall": _get_or_create_material("Mat_InteriorPlaster", (0.96, 0.95, 0.93, 1.0), roughness=0.85),
        "warm_white": _get_or_create_material("Mat_WarmWhite", (0.95, 0.94, 0.92, 1.0), roughness=0.80),
        "oak": _get_or_create_material("Mat_OakWood", (0.74, 0.56, 0.36, 1.0), roughness=0.40),
        "walnut": _get_or_create_material("Mat_WalnutWood", (0.32, 0.20, 0.12, 1.0), roughness=0.35),
        "teakwood": _get_or_create_material("Mat_Teakwood", (0.42, 0.24, 0.10, 1.0), roughness=0.35),
        "metal": _get_or_create_material("Mat_BrushedMetal", (0.85, 0.85, 0.87, 1.0), roughness=0.25, metallic=0.90),
        "granite": _get_or_create_material("Mat_Granite", (0.12, 0.12, 0.14, 1.0), roughness=0.12, metallic=0.05),
        "porcelain": _get_or_create_material("Mat_PorcelainTiles", (0.92, 0.92, 0.91, 1.0), roughness=0.15),
        "fabric_sofa": _get_or_create_material("Mat_FabricSofa", (0.28, 0.32, 0.38, 1.0), roughness=0.90),
        "rug": _get_or_create_material("Mat_Rug", (0.80, 0.76, 0.70, 1.0), roughness=0.95),
        "glass": _get_or_create_material("Mat_TintedGlass", (0.22, 0.42, 0.54, 1.0), roughness=0.05, transmission=0.92, alpha=0.35),
        "shower_glass": _get_or_create_material("Mat_ShowerGlass", (0.90, 0.95, 0.98, 1.0), roughness=0.03, transmission=0.96, alpha=0.20),
        "plinth": _get_or_create_material("Mat_PlinthConcrete", (0.65, 0.65, 0.67, 1.0), roughness=0.65),
        "floor": _get_or_create_material("Mat_FloorTiles", (0.86, 0.86, 0.84, 1.0), roughness=0.20),
        "lawn": _get_or_create_material("Mat_LawnCourtyard", (0.40, 0.55, 0.35, 1.0), roughness=0.90),
        "stairs": _get_or_create_material("Mat_Staircase", (0.30, 0.18, 0.12, 1.0), roughness=0.40),
        "warm_light": _get_or_create_material("Mat_WarmLight", (1.0, 0.88, 0.68, 1.0), roughness=0.3, emission_color=(1.0, 0.88, 0.68, 1.0), emission_strength=4.5),
    }

    # 4. Extract FloorPlan Data
    num_floors = int(data.get("num_floors", 1))
    rooms = data.get("rooms", [])
    doors = data.get("doors", [])
    windows = data.get("windows", [])

    if not rooms:
        print("[Blender] No rooms provided in FloorPlan data.")
        return

    # Calculate building bounds
    min_x = min(float(r.get("x", 0.0)) for r in rooms)
    min_y = min(float(r.get("y", 0.0)) for r in rooms)
    max_x = max(float(r.get("x", 0.0)) + float(r.get("width", 3.0)) for r in rooms)
    max_y = max(float(r.get("y", 0.0)) + float(r.get("length", 3.0)) for r in rooms)

    house_w = max_x - min_x
    house_l = max_y - min_y
    cx = (min_x + max_x) / 2.0
    cy = (min_y + max_y) / 2.0

    floor_height = 3.05  # 10 ft standard ceiling
    wall_thickness = 0.23  # Standard 9-inch wall
    total_height = num_floors * floor_height

    # 5. Courtyard Ground & Plinth Foundation Slab
    bpy.ops.mesh.primitive_plane_add(size=max(house_w, house_l) * 3.5, location=(cx, cy, -0.42))
    lawn = bpy.context.active_object
    lawn.name = "Courtyard_Ground"
    lawn.data.materials.append(mats["lawn"])

    # Plinth Slab (z: -0.40 to 0.0)
    plinth_w = house_w + 1.0
    plinth_l = house_l + 1.0
    _create_box("Plinth_Foundation_Slab", (cx, cy, -0.20), (plinth_w, plinth_l, 0.40), mats["plinth"])

    # 6. Multi-Floor Extrusions & Procedural Furniture Placement
    for f in range(1, num_floors + 1):
        z_base = (f - 1) * floor_height

        # Intermediate floor slab between storeys
        if f > 1:
            _create_box(f"Floor_{f}_Intermediate_Slab", (cx, cy, z_base - 0.08), (house_w + 0.3, house_l + 0.3, 0.16), mats["plinth"])

        f_rooms = [r for r in rooms if int(r.get("floor", 1)) == f]
        f_doors = [d for d in doors if int(d.get("floor", 1)) == f]
        f_windows = [w for w in windows if int(w.get("floor", 1)) == f]

        for i, rm in enumerate(f_rooms):
            rx = float(rm.get("x", 0.0))
            ry = float(rm.get("y", 0.0))
            rw = float(rm.get("width", 3.0))
            rl = float(rm.get("length", 3.0))
            rname = rm.get("name", f"Room_{f}_{i}")
            rtype = rm.get("room_type", "")

            rcx = rx + rw / 2.0
            rcy = ry + rl / 2.0
            rcz = z_base + floor_height / 2.0

            # Room Floor Tile
            _create_box(f"{rname}_FloorTile_F{f}", (rcx, rcy, z_base + 0.02), (max(0.1, rw - 0.05), max(0.1, rl - 0.05), 0.04), mats["floor"])

            # Outer Room Wall Box
            wall_box = _create_box(f"{rname}_Wall_F{f}", (rcx, rcy, rcz), (rw, rl, floor_height), mats["ext_wall"])

            # Inner Void Box to hollow out room
            inner_w = max(0.1, rw - 2 * wall_thickness)
            inner_l = max(0.1, rl - 2 * wall_thickness)
            inner_box = _create_box(f"{rname}_Void_F{f}", (rcx, rcy, rcz + 0.1), (inner_w, inner_l, floor_height + 0.3))

            # Boolean difference: hollow out room
            mod_hollow = wall_box.modifiers.new(name="HollowRoom", type='BOOLEAN')
            mod_hollow.object = inner_box
            mod_hollow.operation = 'DIFFERENCE'
            bpy.context.view_layer.objects.active = wall_box
            bpy.ops.object.modifier_apply(modifier="HollowRoom")
            bpy.data.objects.remove(inner_box, do_unlink=True)

            # Cut Door Openings & Insert Teakwood Door Panels
            for d_idx, d in enumerate(f_doors):
                dx = float(d.get("x", rx))
                dy = float(d.get("y", ry))
                dw = float(d.get("width", 0.9))
                dh = float(d.get("height", 2.1))

                if _point_in_or_near_box(dx, dy, rx, ry, rw, rl, tolerance=0.35):
                    cutter_door = _create_box(f"DoorCutter_{d_idx}", (dx + dw / 2.0, dy, z_base + dh / 2.0), (dw, 0.45, dh))
                    mod_door = wall_box.modifiers.new(name=f"DoorCut_{d_idx}", type='BOOLEAN')
                    mod_door.object = cutter_door
                    mod_door.operation = 'DIFFERENCE'
                    bpy.context.view_layer.objects.active = wall_box
                    bpy.ops.object.modifier_apply(modifier=f"DoorCut_{d_idx}")
                    bpy.data.objects.remove(cutter_door, do_unlink=True)

                    # Teakwood Door Panel
                    _create_box(f"Door_{d_idx}_Panel_F{f}", (dx + dw / 2.0, dy, z_base + dh / 2.0), (dw * 0.98, 0.05, dh * 0.98), mats["teakwood"])

            # Cut Window Openings & Insert Tinted Glass Panes
            for w_idx, w in enumerate(f_windows):
                wx = float(w.get("x", rx))
                wy = float(w.get("y", ry))
                ww = float(w.get("width", 1.2))
                wh = float(w.get("height", 1.2))
                ws = float(w.get("sill_height", 0.9))

                if _point_in_or_near_box(wx, wy, rx, ry, rw, rl, tolerance=0.35):
                    cutter_win = _create_box(f"WinCutter_{w_idx}", (wx, wy, z_base + ws + wh / 2.0), (ww, 0.45, wh))
                    mod_win = wall_box.modifiers.new(name=f"WinCut_{w_idx}", type='BOOLEAN')
                    mod_win.object = cutter_win
                    mod_win.operation = 'DIFFERENCE'
                    bpy.context.view_layer.objects.active = wall_box
                    bpy.ops.object.modifier_apply(modifier=f"WinCut_{w_idx}")
                    bpy.data.objects.remove(cutter_win, do_unlink=True)

                    # Tinted Glass Pane
                    _create_box(f"Window_{w_idx}_Glass_F{f}", (wx, wy, z_base + ws + wh / 2.0), (ww * 0.96, 0.02, wh * 0.96), mats["glass"])

            # Staircase Flights
            if "stair" in rname.lower() or rtype == "Staircase":
                num_steps = 12
                step_h = floor_height / num_steps
                step_d = rl / (num_steps + 2)
                step_w = min(1.1, rw * 0.6)
                for s in range(num_steps):
                    sz = z_base + (s + 0.5) * step_h
                    sy = ry + (s + 1) * step_d
                    sx = rx + rw / 2.0
                    _create_box(f"Stair_F{f}_Step_{s}", (sx, sy, sz), (step_w, step_d, step_h), mats["stairs"])

            # Place 3D Modern Furniture Inside Room
            _place_room_furniture(rm, f, z_base, f_doors, mats)

    # 7. Roof Slab & Parapet Wall
    roof_z = num_floors * floor_height

    # Roof Slab
    roof_slab = _create_box("Roof_Slab", (cx, cy, roof_z + 0.08), (house_w + 0.4, house_l + 0.4, 0.16), mats["plinth"])

    # Parapet Walls (0.9m high around roof perimeter)
    parapet_h = 0.90
    parapet_t = 0.15
    parapet_outer = _create_box("Roof_Parapet_Wall", (cx, cy, roof_z + 0.16 + parapet_h / 2.0), (house_w + 0.4, house_l + 0.4, parapet_h), mats["ext_wall"])
    parapet_void = _create_box("ParapetVoid", (cx, cy, roof_z + 0.16 + parapet_h / 2.0 + 0.05), (max(0.1, house_w + 0.4 - 2 * parapet_t), max(0.1, house_l + 0.4 - 2 * parapet_t), parapet_h + 0.2))

    mod_parapet = parapet_outer.modifiers.new(name="ParapetVoid", type='BOOLEAN')
    mod_parapet.object = parapet_void
    mod_parapet.operation = 'DIFFERENCE'
    bpy.context.view_layer.objects.active = parapet_outer
    bpy.ops.object.modifier_apply(modifier="ParapetVoid")
    bpy.data.objects.remove(parapet_void, do_unlink=True)

    # 8. Three-Point Architectural Lighting + Overhead Interior Illumination
    # Key Light (Warm Sunlight)
    bpy.ops.object.light_add(type='SUN', location=(cx + house_w * 1.3, cy - house_l * 1.5, total_height + 14.0))
    key_sun = bpy.context.active_object
    key_sun.name = "Key_Sun_Light"
    key_sun.data.energy = 4.2
    key_sun.data.color = (1.0, 0.95, 0.88)
    key_sun.rotation_euler = (0.75, 0.15, 0.65)

    # Fill Light (Cool Sky Fill)
    bpy.ops.object.light_add(type='SUN', location=(cx - house_w * 1.4, cy + house_l * 1.3, total_height + 10.0))
    fill_sun = bpy.context.active_object
    fill_sun.name = "Fill_Sky_Light"
    fill_sun.data.energy = 1.8
    fill_sun.data.color = (0.85, 0.92, 1.0)
    fill_sun.rotation_euler = (0.90, -0.20, -1.8)

    # Rim Light
    bpy.ops.object.light_add(type='SUN', location=(cx, cy + house_l * 1.8, total_height + 12.0))
    rim_sun = bpy.context.active_object
    rim_sun.name = "Rim_Back_Light"
    rim_sun.data.energy = 1.5
    rim_sun.data.color = (1.0, 1.0, 1.0)
    rim_sun.rotation_euler = (1.1, 0.0, 3.14)

    # Overhead Interior Sunlight (illuminates furnished rooms in cutaway mode)
    bpy.ops.object.light_add(type='SUN', location=(cx, cy, total_height + 16.0))
    int_sun = bpy.context.active_object
    int_sun.name = "Interior_Cutaway_Light"
    int_sun.data.energy = 2.4
    int_sun.data.color = (1.0, 0.97, 0.93)
    int_sun.rotation_euler = (0.25, 0.10, 0.0)

    # 9. Cameras
    max_dim = max(house_w, house_l, total_height)

    # Camera 1: Exterior Architectural Camera
    cam_ext_x = cx + max_dim * 1.35
    cam_ext_y = cy - max_dim * 1.45
    cam_ext_z = roof_z * 0.70 + max_dim * 0.95
    bpy.ops.object.camera_add(location=(cam_ext_x, cam_ext_y, cam_ext_z))
    cam_exterior = bpy.context.active_object
    cam_exterior.name = "Architectural_Camera_Exterior"
    cam_exterior.data.lens = 54.0
    dir_ext = mathutils.Vector((cx, cy, total_height * 0.42)) - cam_exterior.location
    cam_exterior.rotation_euler = dir_ext.to_track_quat('-Z', 'Y').to_euler()

    # Camera 2: Interior Cutaway Camera (Top-down 45° dollhouse view)
    dist_cut = max_dim * 1.35
    cam_cut_x = cx + dist_cut * 0.70
    cam_cut_y = cy - dist_cut * 0.85
    cam_cut_z = total_height + dist_cut * 0.95
    bpy.ops.object.camera_add(location=(cam_cut_x, cam_cut_y, cam_cut_z))
    cam_interior = bpy.context.active_object
    cam_interior.name = "Interior_Cutaway_Camera"
    cam_interior.data.lens = 45.0
    dir_int = mathutils.Vector((cx, cy, total_height * 0.25)) - cam_interior.location
    cam_interior.rotation_euler = dir_int.to_track_quat('-Z', 'Y').to_euler()

    # Configure Common Render Settings
    scene.render.resolution_x = resolution[0]
    scene.render.resolution_y = resolution[1]
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'

    try:
        scene.render.engine = 'CYCLES'
        scene.cycles.samples = 24
        scene.cycles.device = 'CPU'
    except Exception as e:
        print(f"[Blender] Cycles failed ({e}), falling back to Workbench...")
        scene.render.engine = 'BLENDER_WORKBENCH'

    # 10. Render View 1: Exterior Architectural View
    if render_path:
        abs_render = os.path.abspath(render_path)
        os.makedirs(os.path.dirname(abs_render) or ".", exist_ok=True)
        roof_slab.hide_render = False
        roof_slab.hide_viewport = False
        parapet_outer.hide_render = False
        parapet_outer.hide_viewport = False

        scene.camera = cam_exterior
        scene.render.filepath = abs_render
        print(f"[Blender] Rendering exterior architectural view to: {abs_render} ...")
        bpy.ops.render.render(write_still=True)
        print(f"[Blender] Exterior render saved successfully.")

    # 11. Render View 2: Interior Dollhouse Cutaway (Roof Hidden)
    if interior_render_path:
        abs_int_render = os.path.abspath(interior_render_path)
        os.makedirs(os.path.dirname(abs_int_render) or ".", exist_ok=True)
        roof_slab.hide_render = True
        roof_slab.hide_viewport = True
        parapet_outer.hide_render = True
        parapet_outer.hide_viewport = True

        scene.camera = cam_interior
        scene.render.filepath = abs_int_render
        print(f"[Blender] Rendering interior dollhouse cutaway to: {abs_int_render} ...")
        bpy.ops.render.render(write_still=True)
        print(f"[Blender] Interior cutaway render saved successfully.")

    # Restore roof visibility before saving scene and exporting GLB
    roof_slab.hide_render = False
    roof_slab.hide_viewport = False
    parapet_outer.hide_render = False
    parapet_outer.hide_viewport = False

    # 12. Save .blend File
    if blend_path:
        os.makedirs(os.path.dirname(os.path.abspath(blend_path)) or ".", exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(blend_path))
        print(f"[Blender] Saved scene file to: {blend_path}")

    # 13. Export Complete Furnished 3D GLB Model
    if glb_path:
        abs_glb = os.path.abspath(glb_path)
        os.makedirs(os.path.dirname(abs_glb) or ".", exist_ok=True)
        try:
            bpy.ops.export_scene.gltf(
                filepath=abs_glb,
                export_format='GLB',
                use_selection=False,
                export_materials='EXPORT',
                export_cameras=True,
                export_lights=True
            )
            print(f"[Blender] Complete furnished 3D GLB model exported to: {abs_glb}")
        except Exception as e:
            print(f"[Blender] Error exporting GLB: {e}")


# ---------------------------------------------------------------------------
# HOST OS PYTHON AUTOMATION API
# ---------------------------------------------------------------------------

def find_blender_binary() -> str:
    """Discovers blender binary in system PATH or standard Windows installation directories."""
    which_b = shutil.which("blender")
    if which_b:
        return which_b
    candidates = glob.glob(r"C:\Program Files\Blender Foundation\Blender*\blender.exe")
    if candidates:
        return sorted(candidates)[-1]
    return "blender"


def generate_3d_house_model(
    floorplan_data: Dict[str, Any],
    render_path: Optional[str] = None,
    interior_render_path: Optional[str] = None,
    glb_path: Optional[str] = None,
    blend_path: Optional[str] = None,
    blender_bin: Optional[str] = None
) -> Tuple[bool, str]:
    """
    Executes headless Blender to build 3D architectural geometry, procedural modern furniture,
    render both exterior and dollhouse interior cutaway views, and export GLB.
    """
    if not blender_bin:
        blender_bin = find_blender_binary()

    # Automatically derive interior cutaway render path if not explicitly provided
    if render_path and not interior_render_path:
        base_dir = os.path.dirname(os.path.abspath(render_path))
        base_name, ext = os.path.splitext(os.path.basename(render_path))
        if "exterior" in base_name:
            interior_render_path = os.path.join(base_dir, base_name.replace("exterior", "interior_cutaway") + ext)
        else:
            interior_render_path = os.path.join(base_dir, f"{base_name}_interior_cutaway{ext}")

    temp_json = os.path.abspath(f"temp_plan_{floorplan_data.get('id', 'house')}.json")
    with open(temp_json, "w", encoding="utf-8") as f:
        json.dump(floorplan_data, f, indent=2)

    script_path = os.path.abspath(__file__)
    cmd = [blender_bin, "--background", "--python", script_path, "--", "--plan", temp_json]

    if render_path:
        cmd.extend(["--render", os.path.abspath(render_path)])
    if interior_render_path:
        cmd.extend(["--interior_render", os.path.abspath(interior_render_path)])
    if glb_path:
        cmd.extend(["--glb", os.path.abspath(glb_path)])
    if blend_path:
        cmd.extend(["--blend", os.path.abspath(blend_path)])

    try:
        res = subprocess.run(cmd, capture_output=True, text=True, check=True)
        output_log = res.stdout
        return True, output_log
    except FileNotFoundError:
        msg = f"Blender executable not found at '{blender_bin}'. Please install Blender Foundation 5.x."
        return False, msg
    except subprocess.CalledProcessError as e:
        msg = f"Blender execution failed:\nSTDOUT:\n{e.stdout}\nSTDERR:\n{e.stderr}"
        return False, msg
    except Exception as e:
        return False, f"Unexpected error during 3D generation: {e}"
    finally:
        if os.path.exists(temp_json):
            try:
                os.remove(temp_json)
            except Exception:
                pass


def export_floorplan_to_blender(floorplan_data: Dict[str, Any], output_blend_path: str, blender_bin: Optional[str] = None) -> bool:
    """Backward-compatible helper to generate .blend file."""
    success, _ = generate_3d_house_model(floorplan_data, blend_path=output_blend_path, blender_bin=blender_bin)
    return success


# ---------------------------------------------------------------------------
# PURE-PYTHON FALLBACK: Binary GLB 2.0 + Matplotlib Dual-View Renders
# (Used automatically on Streamlit Community Cloud where Blender is absent)
# ---------------------------------------------------------------------------

def _pack_gltf_binary(gltf_dict: dict, bin_data: bytes) -> bytes:
    """
    Pack a GLTF JSON dict + binary buffer into a valid binary GLB 2.0 file.
    GLB format: 12-byte header + JSON chunk + BIN chunk, all 4-byte aligned.
    """
    import struct as _struct

    json_bytes = json.dumps(gltf_dict, separators=(",", ":")).encode("utf-8")
    # Pad JSON chunk to 4-byte boundary with spaces (0x20)
    json_pad = (4 - len(json_bytes) % 4) % 4
    json_chunk = json_bytes + b" " * json_pad

    # Pad BIN chunk to 4-byte boundary with zeros
    bin_pad = (4 - len(bin_data) % 4) % 4
    bin_chunk = bin_data + b"\x00" * bin_pad

    total_len = 12 + 8 + len(json_chunk) + 8 + len(bin_chunk)

    header = _struct.pack("<III", 0x46546C67, 2, total_len)          # magic, version, length
    json_chunk_header = _struct.pack("<II", len(json_chunk), 0x4E4F534A)  # JSON type
    bin_chunk_header  = _struct.pack("<II", len(bin_chunk),  0x004E4942)  # BIN type

    return header + json_chunk_header + json_chunk + bin_chunk_header + bin_chunk


def _box_mesh(x: float, y: float, z: float, w: float, d: float, h: float):
    """
    Return (positions_list, indices_list) for an axis-aligned box.
    Origin at (x, y, z), dimensions w × d × h.
    """
    verts = [
        # bottom face
        (x,   y,   z),   (x+w, y,   z),   (x+w, y+d, z),   (x,   y+d, z),
        # top face
        (x,   y,   z+h), (x+w, y,   z+h), (x+w, y+d, z+h), (x,   y+d, z+h),
    ]
    tris = [
        0,1,2, 0,2,3,   # -Z
        4,6,5, 4,7,6,   # +Z
        0,4,5, 0,5,1,   # -Y
        2,6,7, 2,7,3,   # +Y
        0,3,7, 0,7,4,   # -X
        1,5,6, 1,6,2,   # +X
    ]
    return verts, tris


def generate_python_glb_and_dual_views(
    floorplan,
    output_dir: str = "output"
) -> Tuple[str, str, str]:
    """
    Pure-Python fallback for environments without Blender (e.g. Streamlit Community Cloud).

    Builds:
      1. A valid binary .glb (GLTF 2.0) mesh of the house walls, floor slab, and roof.
      2. Two high-resolution matplotlib 3D PNG renders:
         - Exterior isometric view
         - Interior cutaway view (front wall removed)

    Args:
        floorplan: FloorPlan dataclass or dict with rooms, plot info, floors count.
        output_dir: Directory to write output files into.

    Returns:
        (glb_path, exterior_png_path, interior_png_path)
    """
    import struct as _struct
    import math

    os.makedirs(output_dir, exist_ok=True)

    # --- Normalise input (supports both dataclass and dict) ---
    if hasattr(floorplan, "__dict__"):
        fp_id = getattr(floorplan, "id", "house")
        rooms = getattr(floorplan, "rooms", [])
        plot_w = float(getattr(floorplan, "plot_width_ft", 30))
        plot_d = float(getattr(floorplan, "plot_length_ft", 50))
        n_floors = int(getattr(floorplan, "floors", 1))
    else:
        fp_id = floorplan.get("id", "house")
        rooms  = floorplan.get("rooms", [])
        plot_w = float(floorplan.get("plot_width_ft", floorplan.get("plot_width", 30)))
        plot_d = float(floorplan.get("plot_length_ft", floorplan.get("plot_length", 50)))
        n_floors = int(floorplan.get("floors", 1))

    floor_h = 10.0   # feet per floor
    wall_t  = 0.75   # 9-inch outer wall
    plinth_h = 1.5   # raised stone plinth
    roof_t  = 0.5

    # --- Build geometry: collect all boxes ---
    all_positions: List[float] = []
    all_indices:  List[int]   = []
    idx_offset = 0

    def add_box(x, y, z, w, d, h):
        nonlocal idx_offset
        verts, tris = _box_mesh(x, y, z, w, d, h)
        for v in verts:
            all_positions.extend(v)
        for i in tris:
            all_indices.append(i + idx_offset)
        idx_offset += len(verts)

    total_h = n_floors * floor_h

    # Plinth slab
    add_box(0, 0, 0, plot_w, plot_d, plinth_h)

    for fl in range(n_floors):
        base_z = plinth_h + fl * floor_h
        # Floor slab
        add_box(0, 0, base_z, plot_w, plot_d, 0.3)
        # Outer walls (four sides, 9" thick)
        add_box(0,              0,              base_z, plot_w,  wall_t, floor_h)  # front
        add_box(0,              plot_d-wall_t,  base_z, plot_w,  wall_t, floor_h)  # back
        add_box(0,              wall_t,         base_z, wall_t,  plot_d-2*wall_t, floor_h)  # left
        add_box(plot_w-wall_t,  wall_t,         base_z, wall_t,  plot_d-2*wall_t, floor_h)  # right

        # Interior room partitions (4.5" inner walls)
        inner_t = 0.375
        if rooms:
            for rm in rooms:
                try:
                    rx = float(rm.x if hasattr(rm, "x") else rm.get("x", 0))
                    ry = float(rm.y if hasattr(rm, "y") else rm.get("y", 0))
                    rw = float(rm.width if hasattr(rm, "width") else rm.get("width", 0))
                    rd = float(rm.depth if hasattr(rm, "depth") else rm.get("depth", rw))
                    # Only draw partition walls for rooms not on the perimeter
                    if rx > wall_t:
                        add_box(rx, ry, base_z, inner_t, rd, floor_h * 0.95)
                    if ry > wall_t:
                        add_box(rx, ry, base_z, rw, inner_t, floor_h * 0.95)
                except Exception:
                    pass

    # Roof slab
    roof_z = plinth_h + n_floors * floor_h
    add_box(0, 0, roof_z, plot_w, plot_d, roof_t)

    # --- Pack GLB binary ---
    pos_bytes = _struct.pack(f"<{len(all_positions)}f", *all_positions)
    idx_bytes = _struct.pack(f"<{len(all_indices)}H", *all_indices)
    pos_offset = 0
    idx_offset_bytes = len(pos_bytes)
    # Align idx_offset to 4 bytes
    if idx_offset_bytes % 4 != 0:
        pad = 4 - idx_offset_bytes % 4
        idx_offset_bytes += pad
        pos_bytes = pos_bytes + b"\x00" * pad

    bin_buffer = pos_bytes + idx_bytes

    n_verts = len(all_positions) // 3
    n_indices = len(all_indices)

    # Bounding box for positions
    xs = all_positions[0::3]; ys = all_positions[1::3]; zs = all_positions[2::3]
    pos_min = [min(xs), min(ys), min(zs)]
    pos_max = [max(xs), max(ys), max(zs)]

    gltf = {
        "asset": {"version": "2.0", "generator": "VastuArchitectAI-PurePython"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0}],
        "meshes": [{
            "name": "House",
            "primitives": [{
                "attributes": {"POSITION": 0},
                "indices": 1,
                "mode": 4
            }]
        }],
        "accessors": [
            {
                "bufferView": 0,
                "byteOffset": 0,
                "componentType": 5126,  # FLOAT
                "count": n_verts,
                "type": "VEC3",
                "min": pos_min,
                "max": pos_max
            },
            {
                "bufferView": 1,
                "byteOffset": 0,
                "componentType": 5123,  # UNSIGNED_SHORT
                "count": n_indices,
                "type": "SCALAR"
            }
        ],
        "bufferViews": [
            {
                "buffer": 0,
                "byteOffset": pos_offset,
                "byteLength": len(pos_bytes),
                "target": 34962  # ARRAY_BUFFER
            },
            {
                "buffer": 0,
                "byteOffset": len(pos_bytes),
                "byteLength": len(idx_bytes),
                "target": 34963  # ELEMENT_ARRAY_BUFFER
            }
        ],
        "buffers": [{"byteLength": len(bin_buffer)}]
    }

    glb_bytes = _pack_gltf_binary(gltf, bin_buffer)
    glb_path = os.path.join(output_dir, f"{fp_id}_python3d.glb")
    with open(glb_path, "wb") as f:
        f.write(glb_bytes)

    # --- Matplotlib dual-view renders ---
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection
        import numpy as np

        def _make_box_faces(x, y, z, w, d, h):
            """Return 6 faces (each a list of 4 vertices) for a box."""
            faces = [
                [(x,y,z),(x+w,y,z),(x+w,y+d,z),(x,y+d,z)],       # bottom
                [(x,y,z+h),(x+w,y,z+h),(x+w,y+d,z+h),(x,y+d,z+h)],# top
                [(x,y,z),(x+w,y,z),(x+w,y,z+h),(x,y,z+h)],         # front
                [(x,y+d,z),(x+w,y+d,z),(x+w,y+d,z+h),(x,y+d,z+h)],# back
                [(x,y,z),(x,y+d,z),(x,y+d,z+h),(x,y,z+h)],         # left
                [(x+w,y,z),(x+w,y+d,z),(x+w,y+d,z+h),(x+w,y,z+h)],# right
            ]
            return faces

        boxes = [
            # (x, y, z, w, d, h, facecolor, alpha)
            (0, 0, 0,          plot_w, plot_d, plinth_h, "#C9B79C", 1.0),  # plinth
        ]
        for fl in range(n_floors):
            bz = plinth_h + fl * floor_h
            boxes += [
                (0, 0, bz,             plot_w, plot_d, 0.3,     "#D8CAAA", 0.9),  # floor slab
                (0, 0, bz,             plot_w, wall_t, floor_h, "#B8A882", 0.85), # front wall
                (0, plot_d-wall_t, bz, plot_w, wall_t, floor_h, "#B8A882", 0.85), # back wall
                (0, wall_t, bz,        wall_t, plot_d-2*wall_t, floor_h, "#C2AC88", 0.85), # left
                (plot_w-wall_t, wall_t, bz, wall_t, plot_d-2*wall_t, floor_h, "#C2AC88", 0.85), # right
            ]
        boxes.append((0, 0, roof_z, plot_w, plot_d, roof_t, "#A0896A", 1.0))  # roof

        def _render(ax, skip_front=False):
            for (bx, by, bz, bw, bd, bh, fc, alpha) in boxes:
                faces = _make_box_faces(bx, by, bz, bw, bd, bh)
                if skip_front:
                    faces = faces[1:]  # remove front face for cutaway
                poly = Poly3DCollection(faces, alpha=alpha, linewidth=0.4, edgecolor="#665E52")
                poly.set_facecolor(fc)
                ax.add_collection3d(poly)
            ax.set_xlim(0, plot_w); ax.set_ylim(0, plot_d)
            ax.set_zlim(0, roof_z + roof_t + 2)
            ax.set_xlabel("Width (ft)"); ax.set_ylabel("Depth (ft)"); ax.set_zlabel("Height (ft)")

        # Exterior isometric view
        fig1 = plt.figure(figsize=(14, 10), dpi=150, facecolor="#EAE0C8")
        ax1 = fig1.add_subplot(111, projection="3d", facecolor="#EAE0C8")
        _render(ax1, skip_front=False)
        ax1.view_init(elev=28, azim=225)
        ax1.set_title(f"Exterior Isometric — {fp_id}\n{plot_w:.0f}′ × {plot_d:.0f}′ · {n_floors} Floor(s)",
                      fontsize=13, color="#1E1B18", pad=14)
        plt.tight_layout()
        ext_png = os.path.join(output_dir, f"{fp_id}_exterior_render.png")
        fig1.savefig(ext_png, dpi=150, bbox_inches="tight", facecolor="#EAE0C8")
        plt.close(fig1)

        # Interior cutaway view (front walls removed)
        fig2 = plt.figure(figsize=(14, 10), dpi=150, facecolor="#EAE0C8")
        ax2 = fig2.add_subplot(111, projection="3d", facecolor="#EAE0C8")
        _render(ax2, skip_front=True)
        ax2.view_init(elev=35, azim=200)
        ax2.set_title(f"Interior Cutaway — {fp_id}\n{plot_w:.0f}′ × {plot_d:.0f}′ · {n_floors} Floor(s)",
                      fontsize=13, color="#1E1B18", pad=14)
        plt.tight_layout()
        int_png = os.path.join(output_dir, f"{fp_id}_interior_cutaway.png")
        fig2.savefig(int_png, dpi=150, bbox_inches="tight", facecolor="#EAE0C8")
        plt.close(fig2)

    except ImportError:
        # matplotlib not available — write placeholder PNGs
        ext_png = os.path.join(output_dir, f"{fp_id}_exterior_render.png")
        int_png = os.path.join(output_dir, f"{fp_id}_interior_cutaway.png")
        with open(ext_png, "wb") as f:
            f.write(b"")
        with open(int_png, "wb") as f:
            f.write(b"")

    return glb_path, ext_png, int_png


# ---------------------------------------------------------------------------
# CLI ENTRY POINT (Evaluated by Blender's Python runtime)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    if IN_BLENDER:
        argv = sys.argv
        if "--" in argv:
            custom_args = argv[argv.index("--") + 1:]
            parser = argparse.ArgumentParser(description="Headless Architectural & Modern Interior 3D Generator for Blender")
            parser.add_argument("--plan", type=str, help="Path to input FloorPlan JSON")
            parser.add_argument("--render", type=str, default=None, help="Path to output exterior render PNG")
            parser.add_argument("--interior_render", type=str, default=None, help="Path to output interior cutaway PNG")
            parser.add_argument("--glb", type=str, default=None, help="Path to output 3D GLB model")
            parser.add_argument("--blend", type=str, default=None, help="Path to output .blend file")

            if len(custom_args) >= 2 and not custom_args[0].startswith("--"):
                plan_file = custom_args[0]
                blend_file = custom_args[1]
                with open(plan_file, "r", encoding="utf-8") as f:
                    fp = json.load(f)
                build_blender_scene(fp, blend_path=blend_file)
            else:
                parsed_args, _ = parser.parse_known_args(custom_args)
                if parsed_args.plan and os.path.exists(parsed_args.plan):
                    with open(parsed_args.plan, "r", encoding="utf-8") as f:
                        fp = json.load(f)
                    build_blender_scene(
                        data=fp,
                        render_path=parsed_args.render,
                        interior_render_path=parsed_args.interior_render,
                        glb_path=parsed_args.glb,
                        blend_path=parsed_args.blend
                    )
                else:
                    print(f"[Blender] Invalid or missing --plan path: {parsed_args.plan}")
        else:
            print("[Blender] No CLI arguments passed after '--'.")
    else:
        print("[Host] blender_generator module loaded. Run headless via Blender CLI or call generate_3d_house_model().")
