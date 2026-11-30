"""
Proxy geometry QA checks (Task 4):
- ratios(glb_path): checks exact length_mm, width_mm, height_mm, wheelbase_over_length, height_over_length
  for nose=+Y, width=X, up=+Z car_proxy.glb.
- silhouette_iou(glb_path, photo_or_mask_path, azimuth): projects 3D car silhouette at azimuth theta
  (0=front/+Y, 90=driver/-X, 180=rear/-Y, 270=passenger/+X) and computes IoU against masked photo.
"""
import math
import os
import numpy as np
from PIL import Image
from scipy.ndimage import binary_closing, binary_fill_holes
import trimesh


def _load_vertices_zup(glb_path, max_pts=80000):
    scene = trimesh.load(glb_path, force="scene")
    pts = []
    for name, geom in scene.geometry.items():
        if hasattr(geom, "vertices") and len(geom.vertices) > 0:
            v = np.asarray(geom.vertices, dtype=np.float64)
            # Apply node world transform if present in scene graph
            nodes = scene.graph.geometry_nodes.get(name, [])
            if nodes:
                mat, _ = scene.graph.get(nodes[0])
                v = trimesh.transformations.transform_points(v, mat)
            pts.append(v)
    if not pts:
        raise ValueError(f"No mesh vertices found in {glb_path}")
    v = np.vstack(pts)
    if len(v) > max_pts:
        idx = np.linspace(0, len(v) - 1, max_pts, dtype=int)
        v = v[idx]
    # glTF is Y-up (+Y up, +Z toward viewer). Convert back to Blender Z-up: (x, -z, y)
    return np.column_stack([v[:, 0], -v[:, 2], v[:, 1]])


def ratios(glb_path):
    """Return physical proportions of car_proxy.glb (expected nose along +Y, wheels on Z=0)."""
    v = _load_vertices_zup(glb_path)
    vmin = v.min(axis=0)
    vmax = v.max(axis=0)
    ext = vmax - vmin
    width_m = float(ext[0])
    length_m = float(ext[1])
    height_m = float(ext[2])

    # Estimate wheelbase from tire ground-contact clusters (bottom 6% of height, outer wheel tracks)
    z_band = vmin[2] + 0.065 * height_m
    y_mid = 0.5 * (vmin[1] + vmax[1])
    low = v[v[:, 2] <= z_band]
    # Keep outer wheel bands (avoid low front splitter or exhaust tips near centerline)
    outer = low[np.abs(low[:, 0] - 0.5 * (vmin[0] + vmax[0])) > 0.22 * width_m]
    if len(outer) < 20:
        outer = low
    front_pts = outer[outer[:, 1] > y_mid]
    rear_pts = outer[outer[:, 1] < y_mid]
    if len(front_pts) > 5 and len(rear_pts) > 5:
        y_front = float(np.median(front_pts[:, 1]))
        y_rear = float(np.median(rear_pts[:, 1]))
        wheelbase_m = abs(y_front - y_rear)
    else:
        wheelbase_m = 0.0

    return {
        "length_mm": round(length_m * 1000.0, 2),
        "width_mm": round(width_m * 1000.0, 2),
        "height_mm": round(height_m * 1000.0, 2),
        "wheelbase_mm": round(wheelbase_m * 1000.0, 2),
        "wheelbase_over_length": round(wheelbase_m / max(length_m, 1e-6), 5),
        "height_over_length": round(height_m / max(length_m, 1e-6), 5),
        "z_min_mm": round(float(vmin[2]) * 1000.0, 2),
    }


def _extract_binary_mask(path):
    im = Image.open(path)
    if im.mode == "RGBA":
        arr = np.asarray(im)[:, :, 3] > 127
    else:
        arr = np.asarray(im.convert("L")) > 127
    ys, xs = np.where(arr)
    if len(xs) < 100:
        raise ValueError(f"Empty mask in {path}")
    return arr[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]


def silhouette_iou(glb_path, photo_or_mask_path, azimuth=90.0, res=256):
    """
    Compute silhouette IoU between proxy projected at camera azimuth theta
    (0=+Y front, 90=-X driver side, 180=-Y rear, 270=+X passenger side)
    and the tightly cropped binary mask of the reference photo.
    """
    v = _load_vertices_zup(glb_path)
    # Camera placed at azimuth theta in XY plane looking toward origin:
    # theta=0 -> cam at (0, +R), right vector = (-1, 0)
    # theta=90 -> cam at (-R, 0) driver side, right vector = (0, -1) -> nose (+Y) on LEFT!
    # theta=270 -> cam at (+R, 0) passenger side, right vector = (0, +1) -> nose (+Y) on RIGHT!
    th = math.radians(float(azimuth))
    cam_dir = np.array([-math.sin(th), math.cos(th)])  # unit vector from origin to camera
    right_vec = np.array([-math.cos(th), -math.sin(th)])  # camera screen-right in XY

    # Slight perspective projection matching real telephoto (~75mm at ~9m distance)
    dist = 9.5
    depth = dist - (v[:, 0] * cam_dir[0] + v[:, 1] * cam_dir[1])
    depth = np.maximum(depth, 0.5)
    u = (v[:, 0] * right_vec[0] + v[:, 1] * right_vec[1]) / depth
    w = v[:, 2] / depth

    ref_crop = _extract_binary_mask(photo_or_mask_path)
    rh, rw = ref_crop.shape
    aspect = rw / max(rh, 1)
    out_w = res
    out_h = max(32, int(round(res / max(aspect, 0.25))))
    ref_b = np.asarray(
        Image.fromarray((ref_crop.astype(np.uint8) * 255)).resize((out_w, out_h), Image.NEAREST)
    ) > 127

    # Rasterize projected silhouette into matching aspect box (no non-uniform distortion!)
    u_span = max(u.max() - u.min(), 1e-6)
    w_span = max(w.max() - w.min(), 1e-6)
    scale = min((out_w - 1) / u_span, (out_h - 1) / w_span)
    u_off = 0.5 * ((out_w - 1) - u_span * scale)
    w_off = 0.5 * ((out_h - 1) - w_span * scale)
    iu = np.clip(np.round((u - u.min()) * scale + u_off).astype(int), 0, out_w - 1)
    iv = np.clip(np.round((out_h - 1) - ((w - w.min()) * scale + w_off)).astype(int), 0, out_h - 1)

    grid = np.zeros((out_h, out_w), dtype=bool)
    grid[iv, iu] = True
    grid = binary_fill_holes(binary_closing(grid, iterations=3))

    inter = float(np.logical_and(grid, ref_b).sum())
    union = float(np.logical_or(grid, ref_b).sum())
    return round(inter / max(union, 1.0), 4)
