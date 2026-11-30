"""
Render crisp Full-HD (1920x1080 L and 1080x1920 P) control passes (previz, depth_vis, outline, mask_car, mask_door)
for ALL 12 exterior anchors (`K0, K0b, K1, K2, SP000, SP045, SP090, SP135, SP180, SP225, SP270, SP315`)
directly from the saved `lks_911_scene.blend` (~25s total on Colab T4!).
"""
import argparse
import math
import os
import shutil
import sys
import time
import bpy
import yaml

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
import scene as lks_scene
import cameras as lks_cams
import passes as lks_passes


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--blend", required=True)
    ap.add_argument("--shots_dir", required=True)
    ap.add_argument("--out_dir", required=True)
    ap.add_argument("--samples", type=int, default=16)
    args = ap.parse_args(argv)

    os.makedirs(args.out_dir, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=args.blend)
    scene = bpy.context.scene
    lks_scene.configure_cycles_gpu(scene, samples=args.samples, width=1920, height=1080)

    cam = scene.camera
    tgt = bpy.data.objects.get("LKS_Cam_Target")
    door = bpy.data.objects.get("Door_Proxy")
    cab_light = bpy.data.objects.get("Light_Cabin_Courtesy")
    out_depth, out_id = lks_passes.setup_compositor_passes(scene)

    cfgs = {}
    for sid in ("S0", "S1", "S2", "SPIN"):
        with open(os.path.join(args.shots_dir, f"{sid}.yaml")) as f:
            cfgs[sid] = yaml.safe_load(f)

    # Exact 12 anchor camera poses (every anchor matches its exact clip endpoint frame!)
    anchors = [
        ("K0",    lambda o: lks_cams.shot_frame_pose(cfgs["S0"], o, 0)),
        ("K0b",   lambda o: lks_cams.shot_frame_pose(cfgs["S0"], o, int(cfgs["S0"]["frames"]) - 1)),
        ("K1",    lambda o: lks_cams.shot_frame_pose(cfgs["S2"], o, 0)),
        ("K2",    lambda o: lks_cams.shot_frame_pose(cfgs["S2"], o, int(cfgs["S2"]["frames"]) - 1)),
    ]
    for deg in (0, 45, 90, 135, 180, 225, 270, 315):
        # Frame index in SPIN where frame 0 = 135 deg, step = 3 deg
        fidx = int(((deg - 135) % 360) // 3)
        anchors.append((
            f"SP{deg:03d}",
            (lambda fi: lambda o: (*lks_cams.spin_frame_pose(cfgs["SPIN"], o, fi)[:3], 0.0, 2.0))(fidx),
        ))

    tmp_dir = os.path.join(args.out_dir, "_tmp")
    os.makedirs(tmp_dir, exist_ok=True)
    out_depth.base_path = tmp_dir
    out_id.base_path = tmp_dir

    t0 = time.time()
    for orient, (w, h) in (("L", (1920, 1080)), ("P", (1080, 1920))):
        scene.render.resolution_x = w
        scene.render.resolution_y = h
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.color_mode = "RGB"
        cam.data.type = "PERSP"
        for aid, pose_fn in anchors:
            loc, look, lens, door_deg, cab_e = pose_fn(orient)
            cam.location = loc
            tgt.location = look
            cam.data.lens = lens
            door.rotation_euler = (0.0, 0.0, -math.radians(door_deg))
            cab_light.data.energy = cab_e
            scene.frame_set(0)
            out_depth.file_slots[0].path = f"{aid}_{orient}_d_"
            out_id.file_slots[0].path = f"{aid}_{orient}_id_"

            p_prev = os.path.join(args.out_dir, f"{aid}_{orient}_previz.png")
            scene.render.filepath = p_prev
            bpy.ops.render.render(write_still=True)

            raw_d = os.path.join(tmp_dir, f"{aid}_{orient}_d_0000.exr")
            raw_id = os.path.join(tmp_dir, f"{aid}_{orient}_id_0000.exr")
            lks_passes.postprocess_passes(
                raw_d, raw_id, p_prev,
                os.path.join(args.out_dir, f"{aid}_{orient}_outline.png"),
                os.path.join(args.out_dir, f"{aid}_{orient}_mask_car.png"),
                os.path.join(args.out_dir, f"{aid}_{orient}_mask_door.png"),
                os.path.join(args.out_dir, f"{aid}_{orient}_depth.png"),
            )
            for rp in (raw_d, raw_id):
                if os.path.exists(rp):
                    os.remove(rp)
            print(f"  [anchor_pass] {aid}_{orient} ({w}x{h}) done ({time.time()-t0:.1f}s)", flush=True)

    shutil.rmtree(tmp_dir, ignore_errors=True)
    print(f"=== ALL 24 HD ANCHOR CONTROL PASSES COMPLETE ({time.time()-t0:.1f}s) ===", flush=True)


if __name__ == "__main__":
    main()
