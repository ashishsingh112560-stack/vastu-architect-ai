"""
blender_generator.py
Headless Blender Python script and automation engine to extrude 2D architectural floor plans
into multi-floor 3D geometry with architectural materials, three-point lighting, and isometric rendering.

CLI Usage:
  blender --background --python blender_generator.py -- --plan <path_to_plan.json> --render <output_render.png> --glb <output_model.glb> [--blend <output.blend>]

Python API Usage:
  from blender_generator import generate_3d_house_model
  success, msg = generate_3d_house_model(floorplan_data, render_path="render.png", glb_path="model.glb")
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
    metallic: float = 0.0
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

    return mat


def _point_in_or_near_box(px: float, py: float, bx: float, by: float, bw: float, bl: float, tolerance: float = 0.4) -> bool:
    """Checks if point (px, py) is within or close to the perimeter of a rectangle."""
    return (bx - tolerance <= px <= bx + bw + tolerance) and (by - tolerance <= py <= by + bl + tolerance)


def build_blender_scene(
    data: Dict[str, Any],
    render_path: Optional[str] = None,
    glb_path: Optional[str] = None,
    blend_path: Optional[str] = None,
    resolution: Tuple[int, int] = (1280, 720)
):
    """
    Constructs multi-floor 3D walls, slabs, doors, windows, stairs, parapet,
    lighting, camera, renders isometric exterior view, and exports GLB.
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
        bg_node.inputs["Color"].default_value = (0.80, 0.88, 0.96, 1.0)
        bg_node.inputs["Strength"].default_value = 1.1

    # 3. Create Architectural Materials
    mat_ext_wall = _get_or_create_material("Mat_ExteriorPlaster", (0.88, 0.84, 0.77, 1.0), roughness=0.75)
    mat_int_wall = _get_or_create_material("Mat_InteriorPlaster", (0.96, 0.95, 0.93, 1.0), roughness=0.85)
    mat_teakwood = _get_or_create_material("Mat_Teakwood", (0.38, 0.20, 0.08, 1.0), roughness=0.35)
    mat_glass = _get_or_create_material("Mat_TintedGlass", (0.22, 0.42, 0.54, 1.0), roughness=0.05, transmission=0.92, alpha=0.35)
    mat_floor = _get_or_create_material("Mat_FloorTiles", (0.84, 0.84, 0.82, 1.0), roughness=0.22)
    mat_plinth = _get_or_create_material("Mat_PlinthConcrete", (0.60, 0.60, 0.62, 1.0), roughness=0.60)
    mat_stairs = _get_or_create_material("Mat_Staircase", (0.30, 0.18, 0.12, 1.0), roughness=0.40)
    mat_lawn = _get_or_create_material("Mat_LawnCourtyard", (0.42, 0.55, 0.38, 1.0), roughness=0.90)

    # 4. Extract FloorPlan Data
    num_floors = int(data.get("num_floors", 1))
    rooms = data.get("rooms", [])
    doors = data.get("doors", [])
    windows = data.get("windows", [])
    plot = data.get("plot", {})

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

    # 5. Ground Courtyard & Plinth Foundation Slab
    # Courtyard ground
    bpy.ops.mesh.primitive_plane_add(size=max(house_w, house_l) * 3.5, location=(cx, cy, -0.42))
    lawn = bpy.context.active_object
    lawn.name = "Courtyard_Ground"
    lawn.data.materials.append(mat_lawn)

    # Plinth Slab (z: -0.40 to 0.0)
    plinth_w = house_w + 1.0
    plinth_l = house_l + 1.0
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx, cy, -0.20))
    plinth = bpy.context.active_object
    plinth.name = "Plinth_Foundation_Slab"
    plinth.scale = (plinth_w, plinth_l, 0.40)
    plinth.data.materials.append(mat_plinth)

    # 6. Multi-Floor Extrusions
    for f in range(1, num_floors + 1):
        z_base = (f - 1) * floor_height

        # Intermediate floor slab between storeys
        if f > 1:
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx, cy, z_base - 0.08))
            inter_slab = bpy.context.active_object
            inter_slab.name = f"Floor_{f}_Intermediate_Slab"
            inter_slab.scale = (house_w + 0.3, house_l + 0.3, 0.16)
            inter_slab.data.materials.append(mat_plinth)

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
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(rcx, rcy, z_base + 0.02))
            tile = bpy.context.active_object
            tile.name = f"{rname}_FloorTile_F{f}"
            tile.scale = (max(0.1, rw - 0.05), max(0.1, rl - 0.05), 0.04)
            tile.data.materials.append(mat_floor)

            # Outer room wall box
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(rcx, rcy, rcz))
            wall_box = bpy.context.active_object
            wall_box.name = f"{rname}_Wall_F{f}"
            wall_box.scale = (rw, rl, floor_height)
            wall_box.data.materials.append(mat_ext_wall)

            # Inner void box to hollow out room
            inner_w = max(0.1, rw - 2 * wall_thickness)
            inner_l = max(0.1, rl - 2 * wall_thickness)
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(rcx, rcy, rcz + 0.1))
            inner_box = bpy.context.active_object
            inner_box.name = f"{rname}_Void_F{f}"
            inner_box.scale = (inner_w, inner_l, floor_height + 0.3)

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
                    # Cutter cube
                    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(dx + dw / 2.0, dy, z_base + dh / 2.0))
                    cutter_door = bpy.context.active_object
                    cutter_door.scale = (dw, 0.45, dh)

                    mod_door = wall_box.modifiers.new(name=f"DoorCut_{d_idx}", type='BOOLEAN')
                    mod_door.object = cutter_door
                    mod_door.operation = 'DIFFERENCE'
                    bpy.context.view_layer.objects.active = wall_box
                    bpy.ops.object.modifier_apply(modifier=f"DoorCut_{d_idx}")
                    bpy.data.objects.remove(cutter_door, do_unlink=True)

                    # Teakwood Door Panel
                    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(dx + dw / 2.0, dy, z_base + dh / 2.0))
                    door_panel = bpy.context.active_object
                    door_panel.name = f"Door_{d_idx}_Panel_F{f}"
                    door_panel.scale = (dw * 0.98, 0.05, dh * 0.98)
                    door_panel.data.materials.append(mat_teakwood)

            # Cut Window Openings & Insert Tinted Glass Panes
            for w_idx, w in enumerate(f_windows):
                wx = float(w.get("x", rx))
                wy = float(w.get("y", ry))
                ww = float(w.get("width", 1.2))
                wh = float(w.get("height", 1.2))
                ws = float(w.get("sill_height", 0.9))

                if _point_in_or_near_box(wx, wy, rx, ry, rw, rl, tolerance=0.35):
                    # Cutter cube
                    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(wx, wy, z_base + ws + wh / 2.0))
                    cutter_win = bpy.context.active_object
                    cutter_win.scale = (ww, 0.45, wh)

                    mod_win = wall_box.modifiers.new(name=f"WinCut_{w_idx}", type='BOOLEAN')
                    mod_win.object = cutter_win
                    mod_win.operation = 'DIFFERENCE'
                    bpy.context.view_layer.objects.active = wall_box
                    bpy.ops.object.modifier_apply(modifier=f"WinCut_{w_idx}")
                    bpy.data.objects.remove(cutter_win, do_unlink=True)

                    # Tinted Glass Pane
                    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(wx, wy, z_base + ws + wh / 2.0))
                    glass_pane = bpy.context.active_object
                    glass_pane.name = f"Window_{w_idx}_Glass_F{f}"
                    glass_pane.scale = (ww * 0.96, 0.02, wh * 0.96)
                    glass_pane.data.materials.append(mat_glass)

            # Staircase flights
            if "stair" in rname.lower() or rtype == "Staircase":
                num_steps = 12
                step_h = floor_height / num_steps
                step_d = rl / (num_steps + 2)
                step_w = min(1.1, rw * 0.6)
                for s in range(num_steps):
                    sz = z_base + (s + 0.5) * step_h
                    sy = ry + (s + 1) * step_d
                    sx = rx + rw / 2.0
                    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, sy, sz))
                    stair_obj = bpy.context.active_object
                    stair_obj.name = f"Stair_F{f}_Step_{s}"
                    stair_obj.scale = (step_w, step_d, step_h)
                    stair_obj.data.materials.append(mat_stairs)

    # 7. Roof Slab & Parapet Wall
    roof_z = num_floors * floor_height

    # Roof slab
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx, cy, roof_z + 0.08))
    roof_slab = bpy.context.active_object
    roof_slab.name = "Roof_Slab"
    roof_slab.scale = (house_w + 0.4, house_l + 0.4, 0.16)
    roof_slab.data.materials.append(mat_plinth)

    # Parapet walls (0.9m high around roof perimeter)
    parapet_h = 0.90
    parapet_t = 0.15
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx, cy, roof_z + 0.16 + parapet_h / 2.0))
    parapet_outer = bpy.context.active_object
    parapet_outer.name = "Roof_Parapet_Wall"
    parapet_outer.scale = (house_w + 0.4, house_l + 0.4, parapet_h)
    parapet_outer.data.materials.append(mat_ext_wall)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx, cy, roof_z + 0.16 + parapet_h / 2.0 + 0.05))
    parapet_void = bpy.context.active_object
    parapet_void.scale = (max(0.1, house_w + 0.4 - 2 * parapet_t), max(0.1, house_l + 0.4 - 2 * parapet_t), parapet_h + 0.2)

    mod_parapet = parapet_outer.modifiers.new(name="ParapetVoid", type='BOOLEAN')
    mod_parapet.object = parapet_void
    mod_parapet.operation = 'DIFFERENCE'
    bpy.context.view_layer.objects.active = parapet_outer
    bpy.ops.object.modifier_apply(modifier="ParapetVoid")
    bpy.data.objects.remove(parapet_void, do_unlink=True)

    # 8. Three-Point Sun/Sky Architectural Lighting
    # Key Light (Warm Morning Sunlight)
    bpy.ops.object.light_add(type='SUN', location=(cx + house_w * 1.3, cy - house_l * 1.5, total_height + 14.0))
    key_sun = bpy.context.active_object
    key_sun.name = "Key_Sun_Light"
    key_sun.data.energy = 4.2
    key_sun.data.color = (1.0, 0.95, 0.88)
    key_sun.rotation_euler = (0.75, 0.15, 0.65)

    # Fill Light (Cool Soft Sky Fill)
    bpy.ops.object.light_add(type='SUN', location=(cx - house_w * 1.4, cy + house_l * 1.3, total_height + 10.0))
    fill_sun = bpy.context.active_object
    fill_sun.name = "Fill_Sky_Light"
    fill_sun.data.energy = 1.8
    fill_sun.data.color = (0.85, 0.92, 1.0)
    fill_sun.rotation_euler = (0.90, -0.20, -1.8)

    # Rim Light (Crisp Silhouette Separation)
    bpy.ops.object.light_add(type='SUN', location=(cx, cy + house_l * 1.8, total_height + 12.0))
    rim_sun = bpy.context.active_object
    rim_sun.name = "Rim_Back_Light"
    rim_sun.data.energy = 1.5
    rim_sun.data.color = (1.0, 1.0, 1.0)
    rim_sun.rotation_euler = (1.1, 0.0, 3.14)

    # 9. Isometric Exterior Camera
    max_dim = max(house_w, house_l, total_height)
    cam_x = cx + max_dim * 1.35
    cam_y = cy - max_dim * 1.45
    cam_z = roof_z * 0.70 + max_dim * 0.95

    bpy.ops.object.camera_add(location=(cam_x, cam_y, cam_z))
    camera = bpy.context.active_object
    camera.name = "Architectural_Camera"
    camera.data.lens = 54.0
    scene.camera = camera

    # Orient camera to track center of building
    target_pos = mathutils.Vector((cx, cy, total_height * 0.42))
    direction = target_pos - camera.location
    camera.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

    # 10. Save .blend file if specified
    if blend_path:
        os.makedirs(os.path.dirname(os.path.abspath(blend_path)) or ".", exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(blend_path))
        print(f"[Blender] Saved scene file to: {blend_path}")

    # 11. Render Isometric Exterior View
    if render_path:
        abs_render = os.path.abspath(render_path)
        os.makedirs(os.path.dirname(abs_render) or ".", exist_ok=True)
        scene.render.resolution_x = resolution[0]
        scene.render.resolution_y = resolution[1]
        scene.render.filepath = abs_render
        scene.render.image_settings.file_format = 'PNG'
        scene.render.image_settings.color_mode = 'RGBA'

        # Prefer Cycles for raytraced architectural lighting; graceful fallback to Workbench
        try:
            scene.render.engine = 'CYCLES'
            scene.cycles.samples = 24
            scene.cycles.device = 'CPU'
            print("[Blender] Rendering architectural view with Cycles CPU...")
            bpy.ops.render.render(write_still=True)
        except Exception as e:
            print(f"[Blender] Cycles failed ({e}), falling back to Workbench...")
            scene.render.engine = 'BLENDER_WORKBENCH'
            bpy.ops.render.render(write_still=True)

        print(f"[Blender] Render saved successfully to: {abs_render}")

    # 12. Export 3D GLB Model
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
            print(f"[Blender] GLB 3D model exported successfully to: {abs_glb}")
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
    glb_path: Optional[str] = None,
    blend_path: Optional[str] = None,
    blender_bin: Optional[str] = None
) -> Tuple[bool, str]:
    """
    Executes headless Blender to build 3D architectural geometry, render isometric view, and export GLB.
    """
    if not blender_bin:
        blender_bin = find_blender_binary()

    temp_json = os.path.abspath(f"temp_plan_{floorplan_data.get('id', 'house')}.json")
    with open(temp_json, "w", encoding="utf-8") as f:
        json.dump(floorplan_data, f, indent=2)

    script_path = os.path.abspath(__file__)
    cmd = [blender_bin, "--background", "--python", script_path, "--", "--plan", temp_json]

    if render_path:
        cmd.extend(["--render", os.path.abspath(render_path)])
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
# CLI ENTRY POINT (Evaluated by Blender's Python runtime)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    if IN_BLENDER:
        argv = sys.argv
        if "--" in argv:
            custom_args = argv[argv.index("--") + 1:]
            parser = argparse.ArgumentParser(description="Headless Architectural 3D Generator for Blender")
            parser.add_argument("--plan", type=str, help="Path to input FloorPlan JSON")
            parser.add_argument("--render", type=str, default=None, help="Path to output render PNG")
            parser.add_argument("--glb", type=str, default=None, help="Path to output 3D GLB model")
            parser.add_argument("--blend", type=str, default=None, help="Path to output .blend file")

            # Check if positional arguments were passed (legacy format)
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
                        glb_path=parsed_args.glb,
                        blend_path=parsed_args.blend
                    )
                else:
                    print(f"[Blender] Invalid or missing --plan path: {parsed_args.plan}")
        else:
            print("[Blender] No CLI arguments passed after '--'.")
    else:
        print("[Host] blender_generator module loaded. Run headless via Blender CLI or call generate_3d_house_model().")
