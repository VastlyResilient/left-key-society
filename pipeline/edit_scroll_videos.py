"""
Surgical Video Editor for Left Key Society Scroll-Film (`pipeline/edit_scroll_videos.py`).
Fixes the exact visual defects reported on the scroll-film clips WITHOUT changing the story/UX:
  1. Removes random red/white tail-light & 3rd brake-light flashes in S0-S1, S2 (plus portrait red floor puddle), and S5.
  2. Smoothly match-zooms S3's final frames (f304..f335) into pixel-exact 70° (L) / 60° (P) cabin entry from equirect.jpg
     (eliminating the elongated 92° wide-angle dash and matching S4 reverse exit cleanly).
  3. Smoothly aligns S5's final frames (f72..f95) directly onto stabilized spin-{l,p}.bin #000 (0.00 cut snap at p=0.86).
  4. Re-encodes zero-B-frame (-bf 0 -g 6) desktop scrub MP4s and repacks mobile portrait seq-a-p.bin & seq-b-p.bin.
"""
import io
import json
import math
import os
import subprocess
import tempfile
import cv2
import numpy as np
from PIL import Image

ROOT = "/Users/bobby/Documents/New project/site-engine/left-key-society"
ORIG_DIR = os.path.join(ROOT, "pipeline/work/orig_film_backup")
FILM_DIR = os.path.join(ROOT, "assets/film")
SPIN_DIR = os.path.join(ROOT, "assets/spin")
PANO_PATH = os.path.join(ROOT, "assets/pano/equirect.jpg")
AUDIT_DIR = os.path.join(ROOT, "review/bobby_audit")


def smoothstep(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def render_pano_entry(out_w: int, out_h: int, fov_deg: float, yaw_deg: float = 0.0, pitch_deg: float = -9.0) -> np.ndarray:
    """Exact match to js/pano.js WebGL shader projection (BGR uint8)."""
    eq = cv2.imread(PANO_PATH)
    eh, ew = eq.shape[:2]
    aspect = out_w / float(out_h)
    half_w = math.tan(math.radians(fov_deg) * 0.5)
    half_h = half_w / aspect

    # Shader v_uv: (0,0) = bottom-left, (1,1) = top-right -> image row 0 is top (ndc_y = +1)
    xs = np.linspace(-1.0, 1.0, out_w, dtype=np.float32)
    ys = np.linspace(1.0, -1.0, out_h, dtype=np.float32)
    nx, ny = np.meshgrid(xs, ys)

    dx = nx * half_w
    dy = ny * half_h
    dz = np.ones_like(dx)
    inv_len = 1.0 / np.sqrt(dx * dx + dy * dy + dz * dz)
    dx *= inv_len
    dy *= inv_len
    dz *= inv_len

    cp, sp = math.cos(math.radians(pitch_deg)), math.sin(math.radians(pitch_deg))
    dy2 = dy * cp + dz * sp
    dz2 = -dy * sp + dz * cp
    dy, dz = dy2, dz2

    cy, sy = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    dx2 = dx * cy + dz * sy
    dz3 = -dx * sy + dz * cy
    dx, dz = dx2, dz3

    lon = np.arctan2(dx, dz)
    lat = np.arcsin(np.clip(dy, -1.0, 1.0))
    u = (0.5 + lon / (2.0 * math.pi)) % 1.0
    v = np.clip(0.5 - lat / math.pi, 0.0, 1.0)

    map_x = (u * (ew - 1)).astype(np.float32)
    map_y = (v * (eh - 1)).astype(np.float32)
    return cv2.remap(eq, map_x, map_y, interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP)


def load_spin_frame0(bundle_name: str, target_w: int, target_h: int) -> np.ndarray:
    with open(os.path.join(SPIN_DIR, f"{bundle_name}.json")) as jf:
        meta = json.load(jf)
    off, ln = meta["offsets"][0]
    with open(os.path.join(SPIN_DIR, f"{bundle_name}.bin"), "rb") as bf:
        bf.seek(off)
        raw = bf.read(ln)
    rgb = np.array(Image.open(io.BytesIO(raw)).convert("RGB"))
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    if bgr.shape[1] != target_w or bgr.shape[0] != target_h:
        bgr = cv2.resize(bgr, (target_w, target_h), interpolation=cv2.INTER_CUBIC)
    return bgr


def estimate_affine_to_target(src_bgr: np.ndarray, dst_bgr: np.ndarray):
    """Estimate smooth isotropic scale + translation mapping src_bgr -> dst_bgr (forward warpAffine)."""
    g_src = cv2.cvtColor(cv2.resize(src_bgr, (0, 0), fx=0.5, fy=0.5), cv2.COLOR_BGR2GRAY)
    g_dst = cv2.cvtColor(cv2.resize(dst_bgr, (0, 0), fx=0.5, fy=0.5), cv2.COLOR_BGR2GRAY)
    warp = np.eye(2, 3, dtype=np.float32)
    criteria = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 150, 1e-5)
    try:
        # findTransformECC(template=g_src, input=g_dst) solves p_dst = W * p_src -> direct forward warpAffine!
        _, warp = cv2.findTransformECC(g_src, g_dst, warp, cv2.MOTION_AFFINE, criteria, None, 3)
        s = float(np.clip(0.5 * (warp[0, 0] + warp[1, 1]), 0.90, 1.25))
        # Convert origin-centered warpAffine translation to center-anchored (cx, cy) translation
        h, w = src_bgr.shape[:2]
        cx, cy = w * 0.5, h * 0.5
        tx_full = float(warp[0, 2] * 2.0)
        ty_full = float(warp[1, 2] * 2.0)
        # In apply_scale_shift: x' = s*(x - cx) + cx + tx_c = s*x + (1-s)*cx + tx_c
        tx_c = float(np.clip(tx_full - (1.0 - s) * cx, -120.0, 120.0))
        ty_c = float(np.clip(ty_full - (1.0 - s) * cy, -100.0, 100.0))
        warped = apply_scale_shift(src_bgr, s, tx_c, ty_c)
        mae_before = float(np.mean(np.abs(src_bgr.astype(np.float32) - dst_bgr.astype(np.float32))))
        mae_after = float(np.mean(np.abs(warped.astype(np.float32) - dst_bgr.astype(np.float32))))
        print(f"    ECC align verified: s={s:.3f}, tx={tx_c:.1f}, ty={ty_c:.1f} | MAE {mae_before:.2f} -> {mae_after:.2f}")
        if mae_after < mae_before:
            return s, tx_c, ty_c
    except Exception as e:
        print(f"    ECC fallback: {e}")
    return 1.0, 0.0, 0.0


def apply_scale_shift(img: np.ndarray, s: float, tx: float, ty: float) -> np.ndarray:
    h, w = img.shape[:2]
    cx, cy = w * 0.5, h * 0.5
    M = np.array([[s, 0.0, (1.0 - s) * cx + tx], [0.0, s, (1.0 - s) * cy + ty]], dtype=np.float32)
    return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def suppress_red_taillight_roi(img: np.ndarray, x0f: float, x1f: float, y0f: float, y1f: float, desat_floor: float = 0.52) -> np.ndarray:
    """Cleanly calm glowing red brake/tail light pixels inside ROI back to cool unlit clear-lens tone."""
    out = img.copy()
    h, w = out.shape[:2]
    x0, x1 = int(x0f * w), int(x1f * w)
    y0, y1 = int(y0f * h), int(y1f * h)
    roi = out[y0:y1, x0:x1].astype(np.float32)
    b, g, r = roi[:, :, 0], roi[:, :, 1], roi[:, :, 2]
    red_excess = r - np.maximum(g, b)
    # Detect glowing red LEDs + soft red bloom halo
    mask = ((red_excess > 24.0) & (r > 88.0)).astype(np.float32)
    if np.sum(mask) < 8:
        return out
    mask = cv2.dilate(mask, np.ones((5, 5), np.uint8), iterations=1)
    mask = cv2.GaussianBlur(mask, (9, 9), 0)
    alpha = np.clip(mask * 1.15, 0.0, 1.0)[:, :, None]
    # Replace glowing red with cool neutral unlit lens/slat gray
    gray = (0.15 * r + 0.55 * g + 0.30 * b) * desat_floor
    neutral = np.stack([gray * 1.05, gray * 1.02, gray * 0.98], axis=2)
    blended = roi * (1.0 - alpha) + neutral * alpha
    out[y0:y1, x0:x1] = np.clip(blended, 0, 255).astype(np.uint8)
    return out


def suppress_s5_white_and_red_lights(img: np.ndarray, is_p: bool) -> np.ndarray:
    """Remove random bright white LED tail-light flash & red 3rd brake light strip in S5."""
    out = img.copy()
    h, w = out.shape[:2]

    # 1. Red 3rd brake light bar on dark black rear engine-lid slats (never touches red lower bumper reflector!)
    if not is_p:
        out = suppress_red_taillight_roi(out, 0.55, 0.77, 0.45, 0.54, desat_floor=0.32)
    else:
        out = suppress_red_taillight_roi(out, 0.55, 0.92, 0.44, 0.51, desat_floor=0.35)

    # 2. Bright white LED tail-light strip inside dark tail-light bezel (L only; P is already clean)
    if not is_p:
        x0, x1 = int(0.53 * w), int(0.76 * w)
        y0, y1 = int(0.515 * h), int(0.595 * h)
        roi = out[y0:y1, x0:x1].astype(np.float32)
        lum = 0.114 * roi[:, :, 0] + 0.587 * roi[:, :, 1] + 0.299 * roi[:, :, 2]

        # Key discrimination: tail-light LEDs are super-bright (>210) AND bordered immediately above/below by dark housing (<95)!
        dark_bezel = (lum < 95.0).astype(np.uint8)
        # Dilate dark bezel vertically & horizontally to find the interior of the tail-light cavity only
        near_dark = cv2.dilate(dark_bezel, np.ones((15, 19), np.uint8), iterations=1) > 0
        # Also verify dark pixels exist BOTH above and below within 16px (true narrow horizontal lamp strip!)
        dark_above = cv2.dilate(dark_bezel, np.ones((14, 7), np.uint8), anchor=(3, 13), iterations=1) > 0
        dark_below = cv2.dilate(dark_bezel, np.ones((14, 7), np.uint8), anchor=(3, 0), iterations=1) > 0
        inside_lamp = near_dark & (dark_above | dark_below)

        bright_led = ((lum > 198.0) & inside_lamp).astype(np.float32)
        if np.sum(bright_led) > 15:
            bright_led = cv2.dilate(bright_led, np.ones((5, 7), np.uint8), iterations=1)
            bright_led = cv2.GaussianBlur(bright_led, (9, 9), 0)
            alpha = np.clip(bright_led * 1.15, 0.0, 1.0)[:, :, None]
            # Cool unlit clear-lens metallic grey (~128-146, matching f0 & f95!)
            target_l = np.clip(lum * 0.56, 75.0, 142.0)
            cool = np.stack([target_l * 1.04, target_l * 1.01, target_l * 0.98], axis=2)
            out[y0:y1, x0:x1] = np.clip(roi * (1.0 - alpha) + cool * alpha, 0, 255).astype(np.uint8)

    return out


def make_feather_mask(h: int, w: int, x0: int, y0: int, x1: int, y1: int, feather: int = 26) -> np.ndarray:
    m = np.zeros((h, w), dtype=np.float32)
    m[y0:y1, x0:x1] = 1.0
    k = feather * 2 + 1
    m = cv2.GaussianBlur(m, (k, k), 0)
    return m[:, :, None]


def encode_h264_scrub(frames_bgr, out_path: str, fps: float = 24.0):
    """Write zero-B-frame (-bf 0 -g 6) H.264 scrub master via ffmpeg stdin pipe (low RAM, nice-safe)."""
    h, w = frames_bgr[0].shape[:2]
    tmp_out = out_path + ".tmp.mp4"
    cmd = [
        "nice", "-n", "19", "ffmpeg", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps),
        "-i", "-",
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-bf", "0", "-g", "6", "-keyint_min", "6",
        "-crf", "19", "-preset", "fast", "-threads", "4",
        "-movflags", "+faststart",
        tmp_out,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    for fr in frames_bgr:
        proc.stdin.write(fr.tobytes())
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed ({rc}) for {out_path}")
    os.replace(tmp_out, out_path)


def pack_portrait_seq(frames_bgr, out_base: str, count: int, out_w: int = 540, out_h: int = 960, q: int = 78):
    """Repack mobile portrait seq-{a,b}-p.bin + .json from cleaned portrait frames."""
    n_src = len(frames_bgr)
    offsets = []
    pos = 0
    with open(f"{out_base}.bin", "wb") as bf:
        for i in range(count):
            src_idx = min(n_src - 1, int(round(i * (n_src - 1) / max(1, count - 1))))
            rgb = cv2.cvtColor(cv2.resize(frames_bgr[src_idx], (out_w, out_h), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)
            buf = io.BytesIO()
            Image.fromarray(rgb).save(buf, "WEBP", quality=q, method=4)
            data = buf.getvalue()
            bf.write(data)
            offsets.append([pos, len(data)])
            pos += len(data)
    meta = {"count": count, "width": out_w, "height": out_h, "offsets": offsets}
    with open(f"{out_base}.json", "w") as jf:
        json.dump(meta, jf, separators=(",", ":"))
    print(f"  Packed {os.path.basename(out_base)}.bin ({count}f -> {pos/1e6:.2f} MB)")


def edit_film_a(is_p: bool):
    tag = "P" if is_p else "L"
    vname = "a-p-1080.mp4" if is_p else "a-l-1440.mp4"
    cap = cv2.VideoCapture(os.path.join(ORIG_DIR, vname))
    frames = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        frames.append(fr)
    cap.release()
    h, w = frames[0].shape[:2]
    print(f"[Film A {tag}] Loaded {len(frames)} frames ({w}x{h})")

    # Render exact 70° (L) / 60° (P) cabin entry from equirect.jpg
    target_fov = 60.0 if is_p else 70.0
    orig_fov = 66.0 if is_p else 92.0
    k3_target = render_pano_entry(w, h, target_fov, yaw_deg=0.0, pitch_deg=-9.0)
    zoom_ratio = math.tan(math.radians(orig_fov * 0.5)) / math.tan(math.radians(target_fov * 0.5))
    # Estimate exact fine scale + vertical shift from zoomed f335 -> k3_target
    f335_zoomed = apply_scale_shift(frames[335], zoom_ratio, 0.0, 0.0)
    corr_s, corr_tx, corr_ty = estimate_affine_to_target(f335_zoomed, k3_target)
    final_zoom = zoom_ratio * corr_s
    print(f"[Film A {tag}] S3 cabin zoom={final_zoom:.3f}x -> {target_fov:.0f}° FOV (align tx={corr_tx:.1f}, ty={corr_ty:.1f})")

    # Build stationary S2 right-rear patch mask from f168 (100% unlit clear tail light + clean tarmac)
    f168_ref = frames[168].astype(np.float32)
    if not is_p:
        s2_mask = make_feather_mask(h, w, int(0.625 * w), int(0.42 * h), int(0.86 * w), int(0.76 * h), feather=26)
    else:
        s2_mask = make_feather_mask(h, w, int(0.61 * w), int(0.43 * h), int(0.99 * w), int(0.77 * h), feather=24)

    audit_before_s2, audit_after_s2 = None, None
    audit_before_s3, audit_after_s3 = frames[335].copy(), None

    edited = []
    for i, fr in enumerate(frames):
        cur = fr.copy()
        # 1. S0-S1 stray red tail-light flash calm (f96..f167)
        if 96 <= i <= 167:
            if not is_p:
                cur = suppress_red_taillight_roi(cur, 0.60, 0.90, 0.46, 0.63, desat_floor=0.58)
            else:
                cur = suppress_red_taillight_roi(cur, 0.58, 0.98, 0.46, 0.56, desat_floor=0.58)

        # 2. S2 locked-camera door open: remove red glowing tail light + portrait red wet-floor puddle!
        if 169 <= i <= 250:
            if i == 216:
                audit_before_s2 = fr.copy()
            cur = np.clip(cur.astype(np.float32) * (1.0 - s2_mask) + f168_ref * s2_mask, 0, 255).astype(np.uint8)
            if i == 216:
                audit_after_s2 = cur.copy()

        # 3. S3 step-in smooth zoom into authentic 70° (L) / 60° (P) cabin entry!
        if 304 <= i <= 335:
            t = smoothstep((i - 304) / 31.0)
            s = 1.0 + t * (final_zoom - 1.0)
            tx = t * corr_tx
            ty = t * corr_ty
            cur = apply_scale_shift(cur, s, tx, ty)
            # Final 6 frames micro-blend cleanly into exact rendered equirect 70°/60° entry
            if i >= 329:
                tb = smoothstep((i - 329) / 6.0)
                cur = np.clip(cur.astype(np.float32) * (1.0 - tb) + k3_target.astype(np.float32) * tb, 0, 255).astype(np.uint8)
            if i == 335:
                audit_after_s3 = cur.copy()

        edited.append(cur)

    # Save visual audit BEFORE vs AFTER for S2 & S3
    tw, th = (360, 640) if is_p else (640, 360)
    row1 = np.hstack([cv2.resize(audit_before_s2, (tw, th)), cv2.resize(audit_after_s2, (tw, th))])
    row2 = np.hstack([cv2.resize(audit_before_s3, (tw, th)), cv2.resize(audit_after_s3, (tw, th))])
    cv2.putText(row1, f"{tag} S2 f216 BEFORE", (14, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (255,255,255), 2)
    cv2.putText(row1, f"{tag} S2 f216 AFTER (red light/puddle fixed)", (tw + 14, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.72, (120,255,150), 2)
    cv2.putText(row2, f"{tag} S3 f335 BEFORE ({orig_fov:.0f} deg)", (14, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (255,255,255), 2)
    cv2.putText(row2, f"{tag} S3 f335 AFTER ({target_fov:.0f} deg match)", (tw + 14, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.72, (120,255,150), 2)
    cv2.imwrite(os.path.join(AUDIT_DIR, f"08_fix_filmA_{tag.lower()}.jpg"), np.vstack([row1, row2]), [cv2.IMWRITE_JPEG_QUALITY, 90])

    if not is_p:
        encode_h264_scrub(edited, os.path.join(FILM_DIR, vname))
        print(f"  Wrote {vname} ({os.path.getsize(os.path.join(FILM_DIR, vname))/1e6:.2f} MB)")
    else:
        encode_h264_scrub(edited, os.path.join(FILM_DIR, vname))
        pack_portrait_seq(edited, os.path.join(FILM_DIR, "seq-a-p"), count=140)


def edit_film_b(is_p: bool):
    tag = "P" if is_p else "L"
    vname = "b-p-1080.mp4" if is_p else "b-l-1440.mp4"
    bname = "spin-p" if is_p else "spin-l"
    cap = cv2.VideoCapture(os.path.join(ORIG_DIR, vname))
    frames = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        frames.append(fr)
    cap.release()
    h, w = frames[0].shape[:2]
    sp0 = load_spin_frame0(bname, w, h)

    # First clean tail-light flashes on all frames
    cleaned = [suppress_s5_white_and_red_lights(fr, is_p) if 20 <= i <= 88 else fr.copy() for i, fr in enumerate(frames)]

    # Estimate exact smooth scale + shift aligning S5 f95 -> spin #000 (eliminates back-angle camera jump!)
    s_end, tx_end, ty_end = estimate_affine_to_target(cleaned[-1], sp0)
    print(f"[Film B {tag}] S5 -> {bname} #000 align: scale={s_end:.3f}, tx={tx_end:.1f}, ty={ty_end:.1f}")

    edited = []
    for i, fr in enumerate(cleaned):
        cur = fr
        if i >= 68:
            t = smoothstep((i - 68) / 27.0)
            s = 1.0 + t * (s_end - 1.0)
            cur = apply_scale_shift(cur, s, t * tx_end, t * ty_end)
            if i >= 90:
                tb = smoothstep((i - 90) / 5.0)
                cur = np.clip(cur.astype(np.float32) * (1.0 - tb) + sp0.astype(np.float32) * tb, 0, 255).astype(np.uint8)
        edited.append(cur)

    # Save BEFORE vs AFTER audit for S5 f60 (white/red flash) & f95 vs Spin #000
    tw, th = (360, 640) if is_p else (640, 360)
    row1 = np.hstack([cv2.resize(frames[60], (tw, th)), cv2.resize(edited[60], (tw, th))])
    row2 = np.hstack([cv2.resize(edited[95], (tw, th)), cv2.resize(sp0, (tw, th))])
    cv2.putText(row1, f"{tag} S5 f60 BEFORE", (14, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (255,255,255), 2)
    cv2.putText(row1, f"{tag} S5 f60 AFTER (white/red flash removed)", (tw + 14, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.70, (120,255,150), 2)
    cv2.putText(row2, f"{tag} S5 f95 AFTER (aligned)", (14, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (120,255,150), 2)
    cv2.putText(row2, f"{tag} Spin #000 target (0 cut jump)", (tw + 14, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (120,255,150), 2)
    cv2.imwrite(os.path.join(AUDIT_DIR, f"08_fix_filmB_{tag.lower()}.jpg"), np.vstack([row1, row2]), [cv2.IMWRITE_JPEG_QUALITY, 90])

    if not is_p:
        encode_h264_scrub(edited, os.path.join(FILM_DIR, vname))
        print(f"  Wrote {vname} ({os.path.getsize(os.path.join(FILM_DIR, vname))/1e6:.2f} MB)")
    else:
        encode_h264_scrub(edited, os.path.join(FILM_DIR, vname))
        pack_portrait_seq(edited, os.path.join(FILM_DIR, "seq-b-p"), count=40)


if __name__ == "__main__":
    edit_film_a(is_p=False)
    edit_film_a(is_p=True)
    edit_film_b(is_p=False)
    edit_film_b(is_p=True)
    print("DONE: All scroll-film video edits completed.")
