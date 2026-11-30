"""
Task 5 — Landscape (L 16:9) & Portrait (P 9:16) Camera Rig + S3 >= 10 cm Clearance Assertion.
Azimuth convention (Plan §2):
  0 deg = dead ahead of nose (+Y)
  90 deg = driver's (left) side (-X)
  180 deg = dead rear (-Y)
  270 deg = passenger (right) side (+X)
"""
import math
import bpy
import numpy as np
from mathutils import Vector


def smoothstep(t):
    t = max(0.0, min(1.0, float(t)))
    return t * t * (3.0 - 2.0 * t)


def azimuth_to_xy(azimuth_deg, dist_m):
    th = math.radians(azimuth_deg)
    return (-dist_m * math.sin(th), dist_m * math.cos(th))


def catmull_rom(pts, t):
    """Evaluate open uniform Catmull-Rom spline across 3D waypoints for t in [0, 1]."""
    pts = [Vector(p) for p in pts]
    n = len(pts) - 1
    if t <= 0.0:
        return pts[0].copy()
    if t >= 1.0:
        return pts[-1].copy()
    u = t * n
    i = min(int(u), n - 1)
    f = u - i
    p0 = pts[max(i - 1, 0)]
    p1 = pts[i]
    p2 = pts[min(i + 1, n)]
    p3 = pts[min(i + 2, n)]
    f2, f3 = f * f, f * f * f
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * f
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * f2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * f3
    )


def create_camera_rig(scene, col, name="LKS_Cam"):
    cd = bpy.data.cameras.new(name)
    cd.sensor_width = 36.0
    cd.clip_start = 0.04
    cd.clip_end = 250.0
    cam = bpy.data.objects.new(name, cd)
    col.objects.link(cam)
    tgt = bpy.data.objects.new(f"{name}_Target", None)
    col.objects.link(tgt)
    tr = cam.constraints.new("TRACK_TO")
    tr.target = tgt
    tr.track_axis = "TRACK_NEGATIVE_Z"
    tr.up_axis = "UP_Y"
    scene.camera = cam
    return cam, tgt


def shot_frame_pose(shot_cfg, orient, frame_idx):
    """Return (cam_loc, tgt_loc, lens_mm, door_angle_deg, cabin_light_energy) for exact shot frame."""
    sid = shot_cfg["shot_id"]
    n = max(int(shot_cfg["frames"]) - 1, 1)
    t = frame_idx / n
    s = smoothstep(t)
    lens = float(shot_cfg["lens_mm"][orient]) if "lens_mm" in shot_cfg else (42.0 if orient == "L" else 32.0)

    if sid == "S0":
        c = shot_cfg["camera"]
        az = c["start_azimuth_deg"] + (c["end_azimuth_deg"] - c["start_azimuth_deg"]) * s
        dist = c["start_dist_m"][orient] + (c["end_dist_m"][orient] - c["start_dist_m"][orient]) * s
        cz = c["start_z_m"][orient] + (c["end_z_m"][orient] - c["start_z_m"][orient]) * s
        cx, cy = azimuth_to_xy(az, dist)
        return Vector((cx, cy, cz)), Vector((0.0, 0.0, c["target_z_m"])), lens, 0.0, 2.0

    if sid == "S1":
        c = shot_cfg["camera"]
        az = c["start_azimuth_deg"] + (c["end_azimuth_deg"] - c["start_azimuth_deg"]) * s
        dist = c["start_dist_m"][orient] + (c["end_dist_m"][orient] - c["start_dist_m"][orient]) * s
        cz = c["start_z_m"][orient] + (c["end_z_m"][orient] - c["start_z_m"][orient]) * s
        cx, cy = azimuth_to_xy(az, dist)
        ts = Vector(c["target_start"])
        te = Vector(c["target_end"])
        return Vector((cx, cy, cz)), ts.lerp(te, s), lens, 0.0, 2.0

    if sid == "S2":
        # Strictly LOCKED camera matching end of S1 (theta=105 deg) while door opens 0 -> 65 deg!
        dist = 4.2 if orient == "L" else 5.4
        cz = 1.16 if orient == "L" else 1.24
        lens = 42.0 if orient == "L" else 32.0
        cx, cy = azimuth_to_xy(105.0, dist)
        # Hold closed [0..0.07], swing smoothly [0.07..0.82], damped rest at 65 deg [0.82..1.0]
        door_t = smoothstep((t - 0.07) / 0.75)
        light_t = smoothstep((t - 0.04) / 0.25)
        return Vector((cx, cy, cz)), Vector((-0.35, -0.05, 0.68)), lens, 65.0 * door_t, 2.0 + 42.0 * light_t

    if sid == "S3":
        c = shot_cfg["camera"]
        wps = c[f"waypoints_{orient}"]
        loc = catmull_rom(wps, s)
        ts = Vector(c["look_target_start"])
        te = Vector(c["look_target_end"])
        # Smoothly widen lens from K2 (42/32mm) to wide cockpit entry (24/20mm)
        start_lens = 42.0 if orient == "L" else 32.0
        cur_lens = start_lens + (lens - start_lens) * s
        return loc, ts.lerp(te, s), cur_lens, 65.0, 44.0

    if sid == "S5":
        c = shot_cfg["camera"]
        az = c["start_azimuth_deg"] + (c["end_azimuth_deg"] - c["start_azimuth_deg"]) * s
        dist = c["start_dist_m"][orient] + (c["end_dist_m"][orient] - c["start_dist_m"][orient]) * s
        cz = c["start_z_m"][orient] + (c["end_z_m"][orient] - c["start_z_m"][orient]) * s
        cx, cy = azimuth_to_xy(az, dist)
        ts = Vector(c["target_start"])
        te = Vector(c["target_end"])
        start_lens = 42.0 if orient == "L" else 32.0
        cur_lens = start_lens + (lens - start_lens) * s
        return Vector((cx, cy, cz)), ts.lerp(te, s), cur_lens, 0.0, 2.0

    raise ValueError(f"Unsupported shot_id: {sid}")


def spin_frame_pose(spin_cfg, orient, frame_idx):
    az = (float(spin_cfg["start_azimuth_deg"]) + float(spin_cfg["step_deg"]) * frame_idx) % 360.0
    c = spin_cfg["camera"]
    dist = float(c["dist_m"][orient])
    cz = float(c["z_m"][orient])
    cx, cy = azimuth_to_xy(az, dist)
    return Vector((cx, cy, cz)), Vector(c["target"]), float(spin_cfg["lens_mm"][orient]), az


def assert_s3_clearance(s3_cfg, objects_dict, min_clearance_m=0.10):
    """
    Task 5 hard assertion: verify every frame of S3 (L and P) clears the open Door_Proxy (65 deg),
    Blockout_Seat_Driver, and Blockout_Steering_Wheel by at least `min_clearance_m` (0.10 m).
    """
    door = objects_dict["door"]
    door.rotation_euler = (0.0, 0.0, -math.radians(65.0))
    bpy.context.view_layer.update()

    obstacles = [
        ("Door_Proxy", door),
        ("Blockout_Seat_Driver", objects_dict["seat_driver"]),
        ("Blockout_Steering_Wheel", objects_dict["steering_wheel"]),
    ]

    report = {}
    for orient in ("L", "P"):
        min_by_obs = {name: 999.0 for name, _ in obstacles}
        n_frames = int(s3_cfg["frames"])
        for f in range(n_frames):
            cam_loc, _, _, _, _ = shot_frame_pose(s3_cfg, orient, f)
            for name, obj in obstacles:
                inv = obj.matrix_world.inverted()
                local_pt = inv @ cam_loc
                hit, closest, _, _ = obj.closest_point_on_mesh(local_pt)
                if hit:
                    world_closest = obj.matrix_world @ closest
                    dist = (world_closest - cam_loc).length
                    if dist < min_by_obs[name]:
                        min_by_obs[name] = dist
        report[orient] = {k: round(v, 4) for k, v in min_by_obs.items()}
        for name, d in min_by_obs.items():
            assert d >= min_clearance_m, (
                f"S3_{orient} camera clearance violation against {name}: "
                f"{d*100:.1f} cm < required {min_clearance_m*100:.1f} cm!"
            )
    print(f"  [S3 Clearance ASSERT PASS >= {min_clearance_m*100:.0f}cm] {report}", flush=True)
    return report
