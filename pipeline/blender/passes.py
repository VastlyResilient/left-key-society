"""
Task 5 — Cycles GPU Control Pass & Previz Renderer (`depth`, `outline`, `mask_car`, `mask_door`, `previz.mp4`).
Usage (Colab Blender 4.5 headless):
  /content/blender/blender -b --python-exit-code 1 -P pipeline/blender/passes.py -- \
    --proxy /content/drive/MyDrive/lks-911/proxy/car_proxy.glb \
    --shots_dir production/shots \
    --out_dir /content/work_lks/passes \
    --drive_out /content/drive/MyDrive/lks-911/passes \
    --samples 10
"""
import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import time
import bpy
import numpy as np
import yaml
from PIL import Image
from scipy.ndimage import sobel

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
import scene as lks_scene
import cameras as lks_cams


def setup_compositor_passes(scene):
    """Enable Z depth and Object Index passes + File Output nodes for exact frame-aligned control passes."""
    vl = scene.view_layers[0]
    vl.use_pass_z = True
    vl.use_pass_object_index = True

    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()

    rl = nt.nodes.new("CompositorNodeRLayers")
    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], comp.inputs["Image"])

    # Depth EXR output (exact metric camera-space Z depth!)
    out_depth = nt.nodes.new("CompositorNodeOutputFile")
    out_depth.name = "Out_Depth"
    out_depth.format.file_format = "OPEN_EXR"
    out_depth.format.color_depth = "32"
    out_depth.format.color_mode = "BW"
    nt.links.new(rl.outputs["Depth"], out_depth.inputs[0])

    # Object Index EXR output (exact 0=env, 1=car, 2=door -> converted cleanly to mask_car, mask_door, outline!)
    out_id = nt.nodes.new("CompositorNodeOutputFile")
    out_id.name = "Out_Index"
    out_id.format.file_format = "OPEN_EXR"
    out_id.format.color_depth = "32"
    out_id.format.color_mode = "BW"
    nt.links.new(rl.outputs["IndexOB"], out_id.inputs[0])

    return out_depth, out_id


def read_exr_single_channel(path):
    """Load single-channel float EXR via Blender's built-in Image API (zero extra OpenEXR dependency!)."""
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    arr = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))[:, :, 0]
    bpy.data.images.remove(img)
    return np.flipud(arr)


def postprocess_passes(depth_exr, id_exr, previz_png, out_outline, out_mask_car, out_mask_door, out_depth_vis):
    """Derive razor-clean binary masks, normalized depth PNG, and crisp structural outline PNG."""
    z = read_exr_single_channel(depth_exr)
    oid = read_exr_single_channel(id_exr)

    mask_car = (oid >= 0.5)
    mask_door = (oid >= 1.5)
    Image.fromarray((mask_car.astype(np.uint8) * 255)).save(out_mask_car)
    Image.fromarray((mask_door.astype(np.uint8) * 255)).save(out_mask_door)

    # Smooth inverse depth visualization (bright=near, dark=far, ideal for ControlNet / Wan Depth)
    z_clean = np.where((z > 0.05) & (z < 120.0), z, 120.0)
    inv_z = 1.0 / np.clip(z_clean, 0.25, 45.0)
    lo, hi = np.percentile(inv_z, 2), np.percentile(inv_z, 99.5)
    dn = np.clip((inv_z - lo) / max(hi - lo, 1e-6), 0.0, 1.0)
    Image.fromarray((dn * 255).astype(np.uint8)).save(out_depth_vis)

    # Crisp outline combining inverse-depth edges + car/door silhouette edges + previz luma detail inside car
    gx = sobel(dn, axis=1)
    gy = sobel(dn, axis=0)
    edge_d = np.hypot(gx, gy)
    edge_d = np.clip(edge_d * 2.4, 0.0, 1.0)

    lum = np.asarray(Image.open(previz_png).convert("L"), dtype=np.float32) / 255.0
    eg_l = np.hypot(sobel(lum, axis=1), sobel(lum, axis=0))
    eg_l = np.where(mask_car, np.clip(eg_l * 1.15, 0.0, 1.0), 0.0)

    id_edge = np.hypot(sobel(oid, axis=1), sobel(oid, axis=0)) > 0.25
    outline = np.clip(np.maximum.reduce([edge_d, eg_l * 0.65, id_edge.astype(np.float32)]), 0.0, 1.0)
    Image.fromarray((outline * 255).astype(np.uint8)).save(out_outline)


def encode_previz_mp4(frames_dir, out_mp4, fps=24):
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-framerate", str(fps),
            "-i", os.path.join(frames_dir, "%04d.png"),
            "-c:v", "libx264", "-crf", "20", "-g", "12", "-pix_fmt", "yuv420p",
            "-an", "-movflags", "+faststart",
            out_mp4,
        ],
        check=True,
    )


def render_shot(scene, cam, tgt, objs, cab_light, out_depth, out_id, shot_cfg, orient, out_root, w, h, samples):
    sid = shot_cfg["shot_id"]
    shot_dir = os.path.join(out_root, f"{sid}_{orient}")
    d_previz = os.path.join(shot_dir, "previz_frames")
    d_depth = os.path.join(shot_dir, "depth")
    d_dvis = os.path.join(shot_dir, "depth_vis")
    d_outl = os.path.join(shot_dir, "outline")
    d_mcar = os.path.join(shot_dir, "mask_car")
    d_mdoor = os.path.join(shot_dir, "mask_door")
    d_tmp = os.path.join(shot_dir, "_tmp_id")
    for d in (d_previz, d_depth, d_dvis, d_outl, d_mcar, d_mdoor, d_tmp):
        os.makedirs(d, exist_ok=True)

    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.cycles.samples = samples
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 1
    cam.data.type = "PERSP"

    out_depth.base_path = d_depth
    out_id.base_path = d_tmp

    n_frames = int(shot_cfg["frames"])
    t0 = time.time()
    for f in range(n_frames):
        loc, look, lens, door_deg, cab_e = lks_cams.shot_frame_pose(shot_cfg, orient, f)
        cam.location = loc
        tgt.location = look
        cam.data.lens = lens
        objs["door"].rotation_euler = (0.0, 0.0, -math.radians(door_deg))
        cab_light.data.energy = cab_e
        scene.frame_set(f)

        out_depth.file_slots[0].path = f"{f:04d}_"
        out_id.file_slots[0].path = f"{f:04d}_"
        p_prev = os.path.join(d_previz, f"{f:04d}.png")
        scene.render.filepath = p_prev
        bpy.ops.render.render(write_still=True)

        # Rename Blender's appended frame number cleanly to %04d.exr
        raw_d = os.path.join(d_depth, f"{f:04d}_{f:04d}.exr")
        dst_d = os.path.join(d_depth, f"{f:04d}.exr")
        if os.path.exists(raw_d):
            os.replace(raw_d, dst_d)
        raw_id = os.path.join(d_tmp, f"{f:04d}_{f:04d}.exr")

        postprocess_passes(
            dst_d, raw_id, p_prev,
            os.path.join(d_outl, f"{f:04d}.png"),
            os.path.join(d_mcar, f"{f:04d}.png"),
            os.path.join(d_mdoor, f"{f:04d}.png"),
            os.path.join(d_dvis, f"{f:04d}.png"),
        )
        if os.path.exists(raw_id):
            os.remove(raw_id)
        if (f + 1) % 24 == 0 or f == 0 or f == n_frames - 1:
            print(f"  [{sid}_{orient}] frame {f+1}/{n_frames} ({time.time()-t0:.1f}s)", flush=True)

    shutil.rmtree(d_tmp, ignore_errors=True)
    mp4_path = os.path.join(shot_dir, "previz.mp4")
    encode_previz_mp4(d_previz, mp4_path, fps=int(shot_cfg.get("fps", 24)))
    print(f"  [{sid}_{orient} DONE] {mp4_path} ({os.path.getsize(mp4_path)/1e6:.2f} MB in {time.time()-t0:.1f}s)", flush=True)
    return mp4_path


def render_spin(scene, cam, tgt, objs, cab_light, out_depth, out_id, spin_cfg, orient, out_root, w, h, samples):
    shot_dir = os.path.join(out_root, f"SPIN_{orient}")
    d_previz = os.path.join(shot_dir, "previz_frames")
    d_depth = os.path.join(shot_dir, "depth")
    d_dvis = os.path.join(shot_dir, "depth_vis")
    d_outl = os.path.join(shot_dir, "outline")
    d_mcar = os.path.join(shot_dir, "mask_car")
    d_mdoor = os.path.join(shot_dir, "mask_door")
    d_tmp = os.path.join(shot_dir, "_tmp_id")
    for d in (d_previz, d_depth, d_dvis, d_outl, d_mcar, d_mdoor, d_tmp):
        os.makedirs(d, exist_ok=True)

    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.cycles.samples = samples
    cam.data.type = "PERSP"
    objs["door"].rotation_euler = (0.0, 0.0, 0.0)
    cab_light.data.energy = 2.0
    out_depth.base_path = d_depth
    out_id.base_path = d_tmp

    n_frames = int(spin_cfg["frames"])
    t0 = time.time()
    for f in range(n_frames):
        loc, look, lens, az = lks_cams.spin_frame_pose(spin_cfg, orient, f)
        cam.location = loc
        tgt.location = look
        cam.data.lens = lens
        scene.frame_set(f)
        out_depth.file_slots[0].path = f"{f:04d}_"
        out_id.file_slots[0].path = f"{f:04d}_"
        p_prev = os.path.join(d_previz, f"{f:04d}.png")
        scene.render.filepath = p_prev
        bpy.ops.render.render(write_still=True)

        raw_d = os.path.join(d_depth, f"{f:04d}_{f:04d}.exr")
        dst_d = os.path.join(d_depth, f"{f:04d}.exr")
        if os.path.exists(raw_d):
            os.replace(raw_d, dst_d)
        raw_id = os.path.join(d_tmp, f"{f:04d}_{f:04d}.exr")
        postprocess_passes(
            dst_d, raw_id, p_prev,
            os.path.join(d_outl, f"{f:04d}.png"),
            os.path.join(d_mcar, f"{f:04d}.png"),
            os.path.join(d_mdoor, f"{f:04d}.png"),
            os.path.join(d_dvis, f"{f:04d}.png"),
        )
        if os.path.exists(raw_id):
            os.remove(raw_id)
        if (f + 1) % 30 == 0 or f == 0:
            print(f"  [SPIN_{orient}] frame {f+1}/{n_frames} az={az:.0f} ({time.time()-t0:.1f}s)", flush=True)

    shutil.rmtree(d_tmp, ignore_errors=True)
    mp4_path = os.path.join(shot_dir, "previz.mp4")
    encode_previz_mp4(d_previz, mp4_path, fps=24)
    print(f"  [SPIN_{orient} DONE] {mp4_path} ({time.time()-t0:.1f}s)", flush=True)
    return mp4_path


def render_pano_pass(scene, cam, tgt, objs, cab_light, out_depth, out_id, pano_cfg, out_root):
    p_dir = os.path.join(out_root, "PANO")
    d_depth = os.path.join(p_dir, "depth")
    d_tmp = os.path.join(p_dir, "_tmp_id")
    os.makedirs(d_depth, exist_ok=True)
    os.makedirs(d_tmp, exist_ok=True)

    # Temporarily remove TRACK_TO so equirectangular camera points strictly along +Y (yaw=0 -> forward!)
    for c in list(cam.constraints):
        c.mute = True
    cam.data.type = "PANO"
    if hasattr(cam.data, "panorama_type"):
        cam.data.panorama_type = "EQUIRECTANGULAR"
    elif hasattr(cam.data.cycles, "panorama_type"):
        cam.data.cycles.panorama_type = "EQUIRECTANGULAR"

    cam.location = tuple(pano_cfg["camera"]["location"])
    cam.rotation_euler = (math.radians(90.0), 0.0, 0.0)  # +Y forward, +Z up
    objs["door"].rotation_euler = (0.0, 0.0, -math.radians(float(pano_cfg["camera"]["door_driver_angle_deg"])))
    cab_light.data.energy = 48.0

    scene.render.resolution_x = 2048
    scene.render.resolution_y = 1024
    scene.cycles.samples = 24
    scene.frame_set(0)
    out_depth.base_path = d_depth
    out_id.base_path = d_tmp
    out_depth.file_slots[0].path = "pano_depth_"
    out_id.file_slots[0].path = "pano_id_"

    prev_png = os.path.join(p_dir, "pano_previz.png")
    scene.render.filepath = prev_png
    bpy.ops.render.render(write_still=True)

    raw_d = os.path.join(d_depth, "pano_depth_0000.exr")
    dst_d = os.path.join(p_dir, "equirect_depth.exr")
    if os.path.exists(raw_d):
        os.replace(raw_d, dst_d)
    raw_id = os.path.join(d_tmp, "pano_id_0000.exr")
    postprocess_passes(
        dst_d, raw_id, prev_png,
        os.path.join(p_dir, "equirect_outline.png"),
        os.path.join(p_dir, "equirect_mask_car.png"),
        os.path.join(p_dir, "equirect_mask_door.png"),
        os.path.join(p_dir, "equirect_depth_vis.png"),
    )
    shutil.rmtree(d_tmp, ignore_errors=True)
    for c in list(cam.constraints):
        c.mute = False
    cam.data.type = "PERSP"
    print(f"  [PANO EQUIRECT DONE] {prev_png} & {dst_d}", flush=True)


def concat_films_and_timeline(out_root, shots_cfgs):
    """Build combined previz Film A (S0+S1+S2+S3) & Film B (S5) + exact timeline.json for Task 6 fixture!"""
    films_dir = os.path.join(out_root, "films")
    os.makedirs(films_dir, exist_ok=True)
    timeline = {"fps": 24, "L": {"A": {}, "B": {}}, "P": {"A": {}, "B": {}}}
    for orient in ("L", "P"):
        # Film A = S0 + S1 + S2 + S3
        a_list = os.path.join(films_dir, f"concat_A_{orient}.txt")
        cur_t = 0.0
        with open(a_list, "w") as fh:
            for sid in ("S0", "S1", "S2", "S3"):
                mp4 = os.path.join(out_root, f"{sid}_{orient}", "previz.mp4")
                fh.write(f"file '{mp4}'\n")
                dur = int(shots_cfgs[sid]["frames"]) / 24.0
                timeline[orient]["A"][sid] = {"start": round(cur_t, 5), "end": round(cur_t + dur, 5), "frames": int(shots_cfgs[sid]["frames"])}
                cur_t += dur
        timeline[orient]["A"]["duration"] = round(cur_t, 5)
        out_a = os.path.join(films_dir, f"previz-a-{orient.lower()}.mp4")
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", a_list,
             "-c:v", "libx264", "-crf", "20", "-g", "12", "-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart", out_a],
            check=True,
        )
        # Film B = S5
        s5_dur = int(shots_cfgs["S5"]["frames"]) / 24.0
        timeline[orient]["B"]["S5"] = {"start": 0.0, "end": round(s5_dur, 5), "frames": int(shots_cfgs["S5"]["frames"])}
        timeline[orient]["B"]["duration"] = round(s5_dur, 5)
        out_b = os.path.join(films_dir, f"previz-b-{orient.lower()}.mp4")
        shutil.copy2(os.path.join(out_root, f"S5_{orient}", "previz.mp4"), out_b)

    tl_path = os.path.join(films_dir, "timeline.json")
    with open(tl_path, "w") as f:
        json.dump(timeline, f, indent=2)
    print(f"  [FILMS + TIMELINE DONE] {tl_path}", flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--proxy", required=True)
    ap.add_argument("--shots_dir", required=True)
    ap.add_argument("--out_dir", required=True)
    ap.add_argument("--samples", type=int, default=8)
    ap.add_argument("--width_l", type=int, default=960)
    ap.add_argument("--height_l", type=int, default=540)
    args = ap.parse_args(argv)

    os.makedirs(args.out_dir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    col = scene.collection
    backend = lks_scene.configure_cycles_gpu(scene, samples=args.samples, width=args.width_l, height=args.height_l)
    print(f"[passes.py] Cycles backend={backend}", flush=True)

    cab_light = lks_scene.build_night_hangar_environment(scene, col)
    objs = lks_scene.import_proxy_and_build_door_and_cabin(args.proxy, col)
    cam, tgt = lks_cams.create_camera_rig(scene, col)
    out_depth, out_id = setup_compositor_passes(scene)

    shots_cfgs = {}
    for sid in ("S0", "S1", "S2", "S3", "S5", "SPIN", "PANO"):
        with open(os.path.join(args.shots_dir, f"{sid}.yaml")) as f:
            shots_cfgs[sid] = yaml.safe_load(f)

    # Mandatory Task 5 S3 >= 10 cm clearance assertion BEFORE rendering!
    clearance = lks_cams.assert_s3_clearance(shots_cfgs["S3"], objs, min_clearance_m=0.10)
    with open(os.path.join(args.out_dir, "s3_clearance_report.json"), "w") as f:
        json.dump(clearance, f, indent=2)

    # Save master Blender scene file for reproducibility & anchor renders
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(args.out_dir, "lks_911_scene.blend"))

    for orient, (w, h) in (("L", (args.width_l, args.height_l)), ("P", (args.height_l, args.width_l))):
        for sid in ("S0", "S1", "S2", "S3", "S5"):
            render_shot(scene, cam, tgt, objs, cab_light, out_depth, out_id, shots_cfgs[sid], orient, args.out_dir, w, h, args.samples)
        render_spin(scene, cam, tgt, objs, cab_light, out_depth, out_id, shots_cfgs["SPIN"], orient, args.out_dir, w, h, max(4, args.samples - 2))

    render_pano_pass(scene, cam, tgt, objs, cab_light, out_depth, out_id, shots_cfgs["PANO"], args.out_dir)
    concat_films_and_timeline(args.out_dir, shots_cfgs)
    print("=== ALL TASK 5 BLENDER PASSES & PREVIZ COMPLETE ===", flush=True)


if __name__ == "__main__":
    main()
