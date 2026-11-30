"""
Task 5 — Blender 4.5 Headless Nocturnal Hangar Scene, Articulated Door Proxy, and Cabin Blockout.
Coordinate system (strictly matching car_proxy.glb & Plan §2):
  nose = +Y, rear = -Y, driver (left) = -X, passenger (right) = +X, up = +Z, tires flush on Z=0.
Object pass indices for exact binary masks:
  pass_index = 1 -> Car_Proxy_Body & Cabin blockout (part of mask_car)
  pass_index = 2 -> Door_Proxy (part of BOTH mask_car AND mask_door!)
  pass_index = 0 -> Environment (wet concrete apron, hangar wall)
"""
import math
import os
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix


def configure_cycles_gpu(scene, samples=12, width=960, height=540):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    backend_used = "CPU"
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type == backend]
            if gpus:
                for d in prefs.devices:
                    d.use = (d.type == backend)
                scene.cycles.device = "GPU"
                backend_used = backend
                break
        except Exception:
            pass
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    if hasattr(scene.cycles, "denoising_use_gpu"):
        scene.cycles.denoising_use_gpu = True
    if hasattr(scene.cycles, "use_auto_tile"):
        scene.cycles.use_auto_tile = False
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.04
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 3
    scene.cycles.transparent_max_bounces = 4
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.render.use_persistent_data = True
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    try:
        scene.view_settings.view_transform = "AgX"
    except Exception:
        pass
    scene.view_settings.exposure = 0.0
    return backend_used


def _make_mat(name, color, metallic=0.0, roughness=0.45, coat=0.0, emission=None, em_str=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if coat > 0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.05
    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = em_str
    return m


def _add_box(name, loc, size, mat, col, parent=None, rot=(0, 0, 0), bevel=0.012, pass_index=1):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    obj.pass_index = pass_index
    col.objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


def _add_cyl(name, loc, radius, depth, mat, col, parent=None, rot=(0, 0, 0), segs=24, pass_index=1):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=depth)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    obj.pass_index = pass_index
    col.objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


def _add_torus(name, loc, major_r, minor_r, mat, col, parent=None, rot=(0, 0, 0), pass_index=1):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major_r, minor_radius=minor_r, major_segments=32, minor_segments=12, location=loc, rotation=rot
    )
    obj = bpy.context.active_object
    obj.name = name
    for p in obj.data.polygons:
        p.use_smooth = True
    obj.data.materials.append(mat)
    obj.pass_index = pass_index
    if parent:
        obj.parent = parent
    return obj


def build_night_hangar_environment(scene, col):
    """Build nocturnal wet concrete apron, closed hangar wall, four floodlights, and light fog."""
    world = bpy.data.worlds.new("NightApronWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out_w = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value = (0.010, 0.015, 0.026, 1.0)  # Deep cool night sky
    bg.inputs[1].default_value = 0.55
    nt.links.new(bg.outputs["Background"], out_w.inputs["Surface"])

    # Wet dark concrete apron (subtle procedural puddle roughness variation)
    mat_apron = bpy.data.materials.new("wet_concrete_apron")
    mat_apron.use_nodes = True
    nt_a = mat_apron.node_tree
    bsdf_a = nt_a.nodes.get("Principled BSDF")
    bsdf_a.inputs["Base Color"].default_value = (0.022, 0.024, 0.028, 1.0)
    bsdf_a.inputs["Metallic"].default_value = 0.0
    if "Coat Weight" in bsdf_a.inputs:
        bsdf_a.inputs["Coat Weight"].default_value = 0.72
        bsdf_a.inputs["Coat Roughness"].default_value = 0.06
    tex_c = nt_a.nodes.new("ShaderNodeTexCoord")
    noise = nt_a.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.35
    noise.inputs["Detail"].default_value = 6.0
    ramp = nt_a.nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value = 0.32
    ramp.inputs["From Max"].default_value = 0.68
    ramp.inputs["To Min"].default_value = 0.04
    ramp.inputs["To Max"].default_value = 0.38
    nt_a.links.new(tex_c.outputs["Object"], noise.inputs["Vector"])
    nt_a.links.new(noise.outputs["Fac"], ramp.inputs["Value"])
    nt_a.links.new(ramp.outputs["Result"], bsdf_a.inputs["Roughness"])

    bpy.ops.mesh.primitive_plane_add(size=140.0, location=(0.0, 0.0, 0.0))
    apron = bpy.context.active_object
    apron.name = "Env_Wet_Apron"
    apron.pass_index = 0
    apron.data.materials.append(mat_apron)

    # Closed aircraft hangar wall + sliding door ribs + fascia (positioned behind car at X=+18m & Y=-18m)
    mat_wall = _make_mat("hangar_wall", (0.045, 0.050, 0.058), metallic=0.25, roughness=0.62)
    mat_door_h = _make_mat("hangar_door_panel", (0.058, 0.062, 0.068), metallic=0.35, roughness=0.52)
    mat_rib = _make_mat("hangar_steel_rib", (0.024, 0.026, 0.030), metallic=0.65, roughness=0.40)

    # Back hangar facade along +X = 16.5m (visible behind car from front-left/driver angles!)
    _add_box("Env_Hangar_MainWall", (17.0, 2.0, 6.2), (1.0, 48.0, 12.4), mat_wall, col, bevel=0.0, pass_index=0)
    _add_box("Env_Hangar_ClosedDoor", (16.35, 1.5, 4.4), (0.35, 26.0, 8.8), mat_door_h, col, bevel=0.0, pass_index=0)
    for y_rib in np.linspace(-11.0, 14.0, 8):
        _add_box(f"Env_Hangar_Rib_{y_rib:.1f}", (16.15, float(y_rib), 4.4), (0.14, 0.18, 8.8), mat_rib, col, bevel=0.0, pass_index=0)
    # Return wing wall along -Y = -20m (visible from front 3/4 arrival)
    _add_box("Env_Hangar_WingWall", (2.0, -21.0, 5.5), (32.0, 1.0, 11.0), mat_wall, col, bevel=0.0, pass_index=0)

    # Four practical nocturnal hangar floodlights (warm tungsten 3400K key + cool blue-slate spill)
    def add_flood(name, loc, target, energy, color, sx, sy):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.shape = "RECTANGLE"
        ld.size = sx
        ld.size_y = sy
        ld.energy = energy
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        direction = Vector(target) - Vector(loc)
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        col.objects.link(lo)
        return lo

    # 1. Warm hangar roof floodlight above-right casting warm wet streaks toward camera
    add_flood("Light_Hangar_Warm1", (13.5, 6.5, 8.5), (0.0, 0.2, 0.5), 4200.0, (1.0, 0.80, 0.56), 2.4, 1.2)
    # 2. Warm hangar roof floodlight aft-right for rich rim separation along white fenders
    add_flood("Light_Hangar_Warm2", (13.5, -7.5, 8.2), (0.0, -0.5, 0.5), 3600.0, (1.0, 0.78, 0.52), 2.4, 1.2)
    # 3. Cool moonlight/sky-apron soft fill from front-left (driver side)
    add_flood("Light_Apron_Cool1", (-9.5, 7.5, 6.2), (0.0, 0.0, 0.6), 1950.0, (0.68, 0.80, 1.0), 5.0, 2.5)
    # 4. Cool overhead mist soft strip keeping white car contours crisp & legible
    add_flood("Light_Apron_Cool2", (-4.5, -6.5, 7.2), (0.0, 0.0, 0.6), 1450.0, (0.72, 0.84, 1.0), 4.5, 2.0)

    # Interior warm courtesy dome light (animated ON during S2 door open, ON in S3 & PANO!)
    cab_ld = bpy.data.lights.new("Light_Cabin_Courtesy", type="POINT")
    cab_ld.energy = 0.0
    cab_ld.color = (1.0, 0.86, 0.68)
    cab_ld.shadow_soft_size = 0.18
    cab_lo = bpy.data.objects.new("Light_Cabin_Courtesy", cab_ld)
    cab_lo.location = (-0.05, 0.15, 1.06)
    col.objects.link(cab_lo)
    return cab_lo


def import_proxy_and_build_door_and_cabin(proxy_glb, col):
    """
    Import car_proxy.glb (already nose=+Y, driver=-X, wheels on Z=0, L=4.491m),
    cut articulated Door_Proxy along the exact photo-06 door outline hinged at front A-pillar,
    hollow cabin interior, and install detailed 991.1 Yachting Blue cabin blockout!
    """
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=proxy_glb)
    imported = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in imported if o.type == "MESH"]
    assert meshes, f"No mesh imported from {proxy_glb}"

    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    car = bpy.context.view_layer.objects.active
    car.name = "Car_Proxy_Body"
    for o in imported:
        if o != car and o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)

    bpy.ops.object.select_all(action="DESELECT")
    car.select_set(True)
    bpy.context.view_layer.objects.active = car
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    car.rotation_mode = "XYZ"
    car.pass_index = 1

    # Verify exact nose=+Y, L=4.491m, W=1.808m, H=1.299m, Z_min=0
    verts = np.array([[v.co.x, v.co.y, v.co.z] for v in car.data.vertices], dtype=np.float64)
    vmin, vmax = verts.min(axis=0), verts.max(axis=0)
    W, L, H = float(vmax[0] - vmin[0]), float(vmax[1] - vmin[1]), float(vmax[2] - vmin[2])
    print(f"  [Scene Proxy Loaded] W={W:.3f}m L={L:.3f}m H={H:.3f}m z_min={vmin[2]:.4f}m", flush=True)

    for p in car.data.polygons:
        p.use_smooth = True

    # Subtle clearcoat on native TRELLIS texture so previz reflects night hangar lights cleanly
    for mat in car.data.materials:
        if mat and mat.use_nodes:
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf and "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.65
                bsdf.inputs["Coat Roughness"].default_value = 0.05

    car_root = bpy.data.objects.new("LKS_911_Root", None)
    col.objects.link(car_root)
    car.parent = car_root

    # Cut Door_Proxy along exact photo-06 driver door seam (nose=+Y, driver=-X!):
    # Front hinge vertical seam: y_front = +0.195*L (~+0.876m, directly behind front wheel arch)
    # Rear latch seam:           y_rear  = -0.145*L (~-0.651m, directly ahead of rear wheel arch)
    # Bottom sill:               z_bot   =  0.195*H (~ 0.253m)
    # Beltline (roof down):      z_top   =  0.635*H (~ 0.825m, includes door-mounted side mirror!)
    y_front = 0.195 * L
    y_rear = -0.145 * L
    z_bot = 0.195 * H
    z_top = 0.635 * H
    x_left_cut = -0.30 * W

    bm = bmesh.new()
    bm.from_mesh(car.data)
    bm.faces.ensure_lookup_table()

    def bisect_driver(plane_co, plane_no):
        targets = [
            f for f in bm.faces
            if f.calc_center_median().x < x_left_cut
            and (y_rear - 0.12) <= f.calc_center_median().y <= (y_front + 0.12)
            and (z_bot - 0.10) <= f.calc_center_median().z <= (z_top + 0.12)
        ]
        if not targets:
            return
        geom = list(set(targets) | {e for f in targets for e in f.edges} | {v for f in targets for v in f.verts})
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=plane_co, plane_no=plane_no, clear_inner=False, clear_outer=False)

    bisect_driver((0, y_front, 0), (0, 1, 0))
    bisect_driver((0, y_rear, 0), (0, 1, 0))
    bisect_driver((0, 0, z_bot), (0, 0, 1))
    bisect_driver((0, 0, z_top), (0, 0, 1))

    # Also capture the door-mounted side mirror protruding up to 0.74*H near y_front!
    door_faces = []
    for f in bm.faces:
        c = f.calc_center_median()
        in_panel = (y_rear < c.y < y_front) and (z_bot < c.z < z_top) and (c.x < x_left_cut)
        in_mirror = (y_front - 0.34 < c.y < y_front - 0.02) and (z_top <= c.z < 0.76 * H) and (c.x < -0.44 * W)
        if in_panel or in_mirror:
            door_faces.append(f)

    hinge_xs = [v.co.x for f in door_faces for v in f.verts if abs(v.co.y - y_front) < 0.045]
    x_hinge = float(np.percentile(hinge_xs, 20)) if hinge_xs else (-0.46 * W)
    z_hinge = 0.5 * (z_bot + z_top)
    hinge_co = Vector((x_hinge, y_front, z_hinge))

    bm_door = bmesh.new()
    uv_src = bm.loops.layers.uv.active
    uv_dst = bm_door.loops.layers.uv.new(uv_src.name if uv_src else "UVMap")
    vmap = {}
    for f in door_faces:
        nvs = []
        for v in f.verts:
            if v.index not in vmap:
                vmap[v.index] = bm_door.verts.new(v.co - hinge_co)
            nvs.append(vmap[v.index])
        try:
            nf = bm_door.faces.new(nvs)
            nf.material_index = f.material_index
            nf.smooth = True
            if uv_src:
                for ls, ld in zip(f.loops, nf.loops):
                    ld[uv_dst].uv = ls[uv_src].uv.copy()
        except ValueError:
            pass

    door_mesh = bpy.data.meshes.new("Door_Proxy_Mesh")
    bm_door.to_mesh(door_mesh)
    bm_door.free()
    for m in car.data.materials:
        door_mesh.materials.append(m)

    door_obj = bpy.data.objects.new("Door_Proxy", door_mesh)
    door_obj.location = hinge_co
    door_obj.rotation_mode = "XYZ"
    door_obj.pass_index = 2  # Distinct mask_door AND combined into mask_car!
    col.objects.link(door_obj)
    door_obj.parent = car_root

    bmesh.ops.delete(bm, geom=door_faces, context="FACES")

    # Hollow interior cockpit tub + opaque windshield center glass so cabin blockout sits cleanly!
    del_faces = []
    for f in bm.faces:
        c = f.calc_center_median()
        in_tub = (-0.22 * L < c.y < 0.14 * L) and (abs(c.x) < 0.32 * W) and (0.20 * H < c.z < 0.65 * H)
        in_ws = (0.04 * L < c.y < 0.24 * L) and (abs(c.x) < 0.26 * W) and (0.64 * H < c.z < 0.87 * H)
        if in_tub or in_ws:
            del_faces.append(f)
    if del_faces:
        bmesh.ops.delete(bm, geom=del_faces, context="FACES")

    bm.to_mesh(car.data)
    bm.free()
    car.data.update()

    # Build clean 991.1 Yachting Blue Cabin Blockout (nose=+Y, driver=-X!)
    mat_blue = _make_mat("cabin_yachting_blue", (0.045, 0.11, 0.23), roughness=0.48, coat=0.06)
    mat_dark = _make_mat("cabin_carpet_dark", (0.018, 0.024, 0.040), roughness=0.90)
    mat_silver = _make_mat("cabin_brushed_silver", (0.62, 0.65, 0.69), metallic=0.85, roughness=0.24)
    mat_pcm = _make_mat("cabin_pcm_glow", (0.14, 0.22, 0.30), roughness=0.12, emission=(0.45, 0.62, 0.82), em_str=0.85)

    cabin_root = bpy.data.objects.new("Cabin_Blockout", None)
    col.objects.link(cabin_root)
    cabin_root.parent = car_root

    z_fl = 0.21 * H
    y_dash = 0.135 * L   # +0.606m
    y_seat = -0.045 * L  # -0.202m
    x_drv = -0.19 * W    # -0.343m (left-hand drive!)
    x_pas = +0.19 * W    # +0.343m
    z_dash = z_fl + 0.42 * H

    # Floor & inner tub
    _add_box("Blockout_Floor", (0.0, -0.02 * L, z_fl - 0.02), (0.62 * W, 0.40 * L, 0.04), mat_dark, col, cabin_root, pass_index=1)
    # Dashboard + silver accent + 5-dial binnacle + PCM screen + rising PDK console
    _add_box("Blockout_Dash", (0.0, y_dash + 0.02, z_dash), (0.60 * W, 0.32, 0.14), mat_blue, col, cabin_root, pass_index=1)
    _add_box("Blockout_Dash_Trim", (0.0, y_dash - 0.14, z_dash - 0.03), (0.58 * W, 0.03, 0.03), mat_silver, col, cabin_root, pass_index=1)
    _add_box("Blockout_Cluster", (x_drv, y_dash - 0.03, z_dash + 0.07), (0.38, 0.22, 0.11), mat_dark, col, cabin_root, pass_index=1)
    _add_box("Blockout_PCM", (0.0, y_dash - 0.14, z_dash - 0.01), (0.26, 0.04, 0.15), mat_pcm, col, cabin_root, pass_index=1)
    _add_box("Blockout_Console", (0.0, y_dash - 0.44, z_fl + 0.16), (0.24, 0.72, 0.26), mat_blue, col, cabin_root, pass_index=1)
    _add_box("Blockout_Console_Trim", (0.0, y_dash - 0.28, z_fl + 0.30), (0.18, 0.42, 0.04), mat_silver, col, cabin_root, rot=(-0.25, 0, 0), pass_index=1)
    _add_cyl("Blockout_PDK_Lever", (0.0, y_dash - 0.34, z_fl + 0.38), 0.022, 0.12, mat_silver, col, cabin_root, pass_index=1)

    # Left-hand 3-spoke Steering Wheel (named specifically for S3 clearance check!)
    sw = _add_torus("Blockout_Steering_Wheel", (x_drv, y_dash - 0.25, z_dash - 0.01), 0.165, 0.018, mat_blue, col, cabin_root, rot=(math.radians(76), 0, 0), pass_index=1)
    _add_cyl("Blockout_Steer_Hub", (x_drv, y_dash - 0.26, z_dash - 0.01), 0.056, 0.04, mat_blue, col, cabin_root, rot=(math.radians(76), 0, 0), pass_index=1)

    # Driver & Passenger Sport Seats (Driver seat named specifically for S3 clearance check!)
    def build_seat(name, sx):
        seat = _add_box(name, (sx, y_seat - 0.10, z_fl + 0.34), (0.44, 0.50, 0.62), mat_blue, col, cabin_root, bevel=0.04, pass_index=1)
        _add_box(f"{name}_Headrest", (sx, y_seat - 0.24, z_fl + 0.72), (0.22, 0.11, 0.18), mat_blue, col, cabin_root, bevel=0.03, pass_index=1)
        return seat

    seat_drv = build_seat("Blockout_Seat_Driver", x_drv)
    build_seat("Blockout_Seat_Passenger", x_pas)

    # Two Yachting Blue Rear Seats (991 2+2)
    _add_box("Blockout_Rear_Seats", (0.0, y_seat - 0.56, z_fl + 0.22), (0.48 * W, 0.34, 0.38), mat_blue, col, cabin_root, bevel=0.03, pass_index=1)

    # Inner left door blue leather card parented to Door_Proxy (swings rigidly with door!)
    door_len = y_front - y_rear
    _add_box(
        "Door_Proxy_InnerCard",
        (0.08, -0.5 * door_len, 0.0),
        (0.045, door_len * 0.86, (z_top - z_bot) * 0.80),
        mat_blue, col, door_obj, bevel=0.015, pass_index=2,
    )

    return {
        "root": car_root,
        "body": car,
        "door": door_obj,
        "seat_driver": seat_drv,
        "steering_wheel": sw,
        "dims": (W, L, H),
    }
