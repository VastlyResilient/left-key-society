"""
Task 10 — Spherical Panorama Projection Math, Tile Composer, & Cubemap Exporter (`pipeline/pano_build.py`).
Coordinate convention (right-handed, matching js/pano.js & Blender equirectangular +Y forward):
  yaw = 0 deg -> +Z (or forward), +yaw = right, +pitch = up.
  u in [0, W_eq): lon = (u / W_eq - 0.5) * 2*pi in [-pi, pi]
  v in [0, H_eq): lat = (0.5 - v / H_eq) * pi in [+pi/2, -pi/2]
"""
import math
import os
import cv2
import numpy as np
from PIL import Image


def _rotation_matrix(yaw_deg, pitch_deg):
    """Return 3x3 camera-to-world rotation matrix for (yaw_deg, pitch_deg)."""
    y = math.radians(yaw_deg)
    p = math.radians(pitch_deg)
    cy, sy = math.cos(y), math.sin(y)
    cp, sp = math.cos(p), math.sin(p)
    # Positive pitch tilts camera UP (+Y): rx @ [0, 0, 1] = [0, +sin(p), cos(p)]
    rx = np.array([[1.0, 0.0, 0.0], [0.0, cp, sp], [0.0, -sp, cp]], dtype=np.float64)
    ry = np.array([[cy, 0.0, sy], [0.0, 1.0, 0.0], [-sy, 0.0, cy]], dtype=np.float64)
    return ry @ rx


def perspective_dirs(width, height, fov_h_deg, yaw_deg, pitch_deg):
    """Return unit 3D ray directions (H, W, 3) for every pixel of a perspective tile."""
    half_w = math.tan(math.radians(fov_h_deg) * 0.5)
    half_h = half_w * (height / float(width))
    xs = (np.arange(width, dtype=np.float64) + 0.5) / width * 2.0 - 1.0
    ys = 1.0 - (np.arange(height, dtype=np.float64) + 0.5) / height * 2.0  # top = +1, bottom = -1
    gx, gy = np.meshgrid(xs * half_w, ys * half_h)
    gz = np.ones_like(gx)
    dirs = np.stack([gx, gy, gz], axis=-1)
    dirs /= np.linalg.norm(dirs, axis=-1, keepdims=True)
    R = _rotation_matrix(yaw_deg, pitch_deg)
    return dirs @ R.T


def dirs_to_equirect_uv(dirs, eq_w, eq_h):
    """Map unit 3D directions (..., 3) to continuous equirectangular pixel coords (u, v)."""
    lon = np.arctan2(dirs[..., 0], dirs[..., 2])  # [-pi, pi]
    lat = np.arcsin(np.clip(dirs[..., 1], -1.0, 1.0))  # [-pi/2, pi/2]
    u = ((lon / (2.0 * math.pi)) + 0.5) * eq_w - 0.5
    v = (0.5 - (lat / math.pi)) * eq_h - 0.5
    return u, v


def equirect_dirs(eq_w, eq_h):
    """Return unit 3D ray directions (eq_h, eq_w, 3) for every equirectangular pixel."""
    us = (np.arange(eq_w, dtype=np.float64) + 0.5) / eq_w
    vs = (np.arange(eq_h, dtype=np.float64) + 0.5) / eq_h
    lon, lat = np.meshgrid((us - 0.5) * 2.0 * math.pi, (0.5 - vs) * math.pi)
    x = np.cos(lat) * np.sin(lon)
    y = np.sin(lat)
    z = np.cos(lat) * np.cos(lon)
    return np.stack([x, y, z], axis=-1)


def equirect_to_perspective(equirect_rgb, out_w, out_h, fov_h_deg, yaw_deg, pitch_deg):
    """Sample a perspective tile from an equirectangular image (H_eq, W_eq, C)."""
    eq_h, eq_w = equirect_rgb.shape[:2]
    dirs = perspective_dirs(out_w, out_h, fov_h_deg, yaw_deg, pitch_deg)
    u, v = dirs_to_equirect_uv(dirs, eq_w, eq_h)
    map_x = np.mod(u, eq_w).astype(np.float32)
    map_y = np.clip(v, 0.0, eq_h - 1.0).astype(np.float32)
    return cv2.remap(equirect_rgb, map_x, map_y, interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP)


def perspective_to_equirect(tile_rgb, eq_w, eq_h, fov_h_deg, yaw_deg, pitch_deg):
    """
    Project a perspective tile (H, W, C) onto an equirectangular canvas (eq_h, eq_w, C),
    returning `(canvas_rgb, weight_mask_float)` with smooth feathered edge weights for seamless blending.
    """
    th, tw = tile_rgb.shape[:2]
    half_w = math.tan(math.radians(fov_h_deg) * 0.5)
    half_h = half_w * (th / float(tw))
    R_inv = _rotation_matrix(yaw_deg, pitch_deg).T
    dirs = equirect_dirs(eq_w, eq_h) @ R_inv.T

    z = dirs[..., 2]
    valid = z > 1e-4
    nx = np.where(valid, dirs[..., 0] / np.maximum(z, 1e-6), 10.0) / half_w
    ny = np.where(valid, dirs[..., 1] / np.maximum(z, 1e-6), 10.0) / half_h
    inside = valid & (np.abs(nx) <= 1.0) & (np.abs(ny) <= 1.0)

    px = ((nx + 1.0) * 0.5 * tw - 0.5).astype(np.float32)
    py = ((1.0 - ny) * 0.5 * th - 0.5).astype(np.float32)
    sampled = cv2.remap(tile_rgb, px, py, interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

    # Smooth cosine edge weight (highest at tile centre, tapers gently to 0 at tile border)
    wx = np.clip(1.0 - np.abs(nx), 0.0, 1.0)
    wy = np.clip(1.0 - np.abs(ny), 0.0, 1.0)
    weight = np.where(inside, (wx * wy) ** 1.2 + 1e-5, 0.0).astype(np.float32)
    canvas = np.where(inside[..., None], sampled, 0).astype(np.uint8)
    return canvas, weight


def round_trip_pixel_error(tile_w, tile_h, eq_w, eq_h, fov_h_deg, yaw_deg, pitch_deg):
    """
    Analytic geometric round-trip coordinate check (perspective -> equirect -> perspective)
    measuring maximum pixel displacement across the entire 100-deg perspective tile!
    """
    half_w = math.tan(math.radians(fov_h_deg) * 0.5)
    half_h = half_w * (tile_h / float(tile_w))
    dirs = perspective_dirs(tile_w, tile_h, fov_h_deg, yaw_deg, pitch_deg)
    u, v = dirs_to_equirect_uv(dirs, eq_w, eq_h)

    # Invert continuous (u, v) back to 3D ray -> project back to perspective pixel coordinates
    lon = ((u + 0.5) / eq_w - 0.5) * 2.0 * math.pi
    lat = (0.5 - (v + 0.5) / eq_h) * math.pi
    rx = np.cos(lat) * np.sin(lon)
    ry = np.sin(lat)
    rz = np.cos(lat) * np.cos(lon)
    dirs_rt = np.stack([rx, ry, rz], axis=-1) @ _rotation_matrix(yaw_deg, pitch_deg)

    nx = (dirs_rt[..., 0] / dirs_rt[..., 2]) / half_w
    ny = (dirs_rt[..., 1] / dirs_rt[..., 2]) / half_h
    px_rt = (nx + 1.0) * 0.5 * tile_w - 0.5
    py_rt = (1.0 - ny) * 0.5 * tile_h - 0.5

    gx, gy = np.meshgrid(np.arange(tile_w, dtype=np.float64), np.arange(tile_h, dtype=np.float64))
    err = np.hypot(px_rt - gx, py_rt - gy)
    return float(np.max(err))


def stitch_tiles_to_equirect(tile_specs, eq_w=8192, eq_h=4096):
    """Blend list of dicts `{img, fov, yaw, pitch}` smoothly into one equirectangular panorama."""
    accum = np.zeros((eq_h, eq_w, 3), dtype=np.float32)
    wsum = np.zeros((eq_h, eq_w), dtype=np.float32)
    for spec in tile_specs:
        rgb = np.asarray(spec["img"], dtype=np.uint8)
        canvas, weight = perspective_to_equirect(rgb, eq_w, eq_h, spec["fov"], spec["yaw"], spec["pitch"])
        accum += canvas.astype(np.float32) * weight[..., None]
        wsum += weight
    out = np.clip(accum / np.maximum(wsum[..., None], 1e-6), 0, 255).astype(np.uint8)
    return out


def export_cubemap_faces(equirect_rgb, out_dir, sizes=(2048, 4096)):
    """Export 6 standard cubemap faces (px, nx, py, ny, pz, nz) at requested sizes."""
    faces = {
        "pz": (0.0, 0.0),     # forward
        "px": (90.0, 0.0),    # right
        "nz": (180.0, 0.0),   # rear
        "nx": (-90.0, 0.0),   # left
        "py": (0.0, 90.0),    # up
        "ny": (0.0, -90.0),   # down
    }
    written = []
    for sz in sizes:
        sub = os.path.join(out_dir, str(sz))
        os.makedirs(sub, exist_ok=True)
        for name, (yw, pt) in faces.items():
            face = equirect_to_perspective(equirect_rgb, sz, sz, 90.0, yw, pt)
            fp = os.path.join(sub, f"{name}.jpg")
            Image.fromarray(face).save(fp, "JPEG", quality=92)
            written.append(fp)
    return written
