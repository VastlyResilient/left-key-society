"""
Builds stabilized, tail-light-cleaned, single-request binary 360° WebP spin bundles:
  - assets/spin/spin-l.bin + assets/spin/spin-l.json (120 frames @ 1440x810 q=80, ~9-11 MB)
  - assets/spin/spin-p.bin + assets/spin/spin-p.json (120 frames @ 540x960 q=78, ~4-5 MB)
Fixes:
  1. Smooth circular scale & tire-horizon normalization so the car stays at constant physical distance
     around all 360 degrees (eliminates the back-angle camera zoom/readjustment jump).
  2. Suppresses localized red & over-bright white tail-light flashes in rear/side spin frames while
     preserving crisp solid white clearcoat, amber front markers, and dark wet concrete reflections.
  3. Packs all 120 frames into ONE binary file per orientation (1 HTTP request -> 60 fps zero-lag loop).
"""
import io
import json
import os
import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPIN_DIR = os.path.join(ROOT, "assets", "spin")
AUDIT_DIR = os.path.join(ROOT, "review", "bobby_audit")
os.makedirs(AUDIT_DIR, exist_ok=True)


def circular_smooth(arr, sigma=2.5):
    """Gaussian-smooth a periodic 120-element array without seam discontinuity."""
    arr = np.asarray(arr, dtype=np.float64)
    n = len(arr)
    padded = np.concatenate([arr[-20:], arr, arr[:20]])
    k = int(round(sigma * 6)) | 1
    sm = cv2.GaussianBlur(padded.reshape(1, -1), (k, 1), sigma).ravel()
    return sm[20:20 + n]


def measure_car_geometry(im, is_portrait):
    """Measure white-paint body height & vertical center (robust to dark tarmac & hangar lights)."""
    H, W = im.shape[:2]
    y0, y1 = (int(H * 0.36), int(H * 0.66)) if is_portrait else (int(H * 0.34), int(H * 0.78))
    band = im[y0:y1, :]
    r, g, b = band[:, :, 0].astype(int), band[:, :, 1].astype(int), band[:, :, 2].astype(int)
    # Neutral bright white car clearcoat (strictly excludes warm golden floodlights where r-b > 35!)
    white = (r > 132) & (g > 132) & (b > 132) & (np.abs(r - b) < 28) & (np.abs(r - g) < 18)
    ys, xs = np.where(white)
    if len(ys) < 80:
        return 0.22 if not is_portrait else 0.13, 0.54, 0.50
    yt = y0 + float(np.percentile(ys, 2))
    yb = y0 + float(np.percentile(ys, 98))
    # Also find dark tire underside just below white rocker panel (~0.08 * body_h below yb)
    bh = max(20.0, yb - yt)
    ymid = (yt + yb) * 0.5
    cx = float(np.median(xs))
    return bh / H, ymid / H, cx / W


def calm_taillight_flashes(rgb, frame_idx, is_portrait):
    """
    Neutralize unwanted red/amber/bright-white tail-light illumination on rear-facing spin frames
    (frames 0..48 and 105..119) without touching solid white body paint or front amber markers.
    """
    # Rear tail lenses are visible in segments 0,1,2,3 (frames 0..52) and late seg 7 (frames 104..119)
    rear_visible = (frame_idx <= 52) or (frame_idx >= 104)
    if not rear_visible:
        return rgb

    out = rgb.astype(np.float32)
    H, W = out.shape[:2]
    # Restrict strictly to taillight + lower rear reflection zone
    y_top = int(H * (0.42 if not is_portrait else 0.43))
    y_bot = int(H * (0.76 if not is_portrait else 0.68))
    roi = out[y_top:y_bot, :]
    r, g, b = roi[:, :, 0], roi[:, :, 1], roi[:, :, 2]

    # 1. Saturated red tail/brake/floor-glow suppression inside strict car-body height band
    #    (kills red 3rd brake light at #8, red tail lens at #8 and #40..#50, while preserving front amber markers!)
    y_lens_bot = int(H * (0.60 if not is_portrait else 0.555))
    lroi = out[y_top:y_lens_bot, :]
    lr, lg, lb = lroi[:, :, 0], lroi[:, :, 1], lroi[:, :, 2]
    is_amber_front = (lr > 140.0) & (lg > lb + 28.0) & (lg > 75.0)
    red_lens = np.clip((lr - np.maximum(lg, lb) - 12.0) / 36.0, 0.0, 1.0) * (~is_amber_front).astype(np.float32)
    red_lens *= (lr > 52.0).astype(np.float32)
    if float(red_lens.max()) > 0.10:
        mask = cv2.GaussianBlur(red_lens, (5, 5), 1.3)[..., None]
        luma = (0.299 * lr + 0.587 * lg + 0.114 * lb)[..., None]
        dark_neutral = np.clip(luma * 0.62, 16.0, 118.0)
        lroi[:] = lroi * (1.0 - mask * 0.96) + dark_neutral * (mask * 0.96)

    # Also suppress any strong red reflection on lower bumper/floor (high threshold 38 so warm tungsten stays untouched)
    red_strength = np.clip((r - np.maximum(g, b) - 38.0) / 70.0, 0.0, 1.0)
    if float(red_strength.max()) > 0.15:
        mask = cv2.GaussianBlur(red_strength, (9, 9), 2.0)[..., None]
        luma = (0.299 * r + 0.587 * g + 0.114 * b)[..., None]
        dark_neutral = np.clip(luma * 0.62, 12.0, 118.0)
        roi[:] = roi * (1.0 - mask * 0.90) + dark_neutral * (mask * 0.90)

    # 2. Localized over-bright white tail-light flare suppression (e.g. spin L #4..#18 and #28..#46)
    if 28 <= frame_idx <= 46 or 4 <= frame_idx <= 20:
        ty0 = int(H * (0.44 if not is_portrait else 0.45))
        ty1 = int(H * (0.56 if not is_portrait else 0.54))
        troi = out[ty0:ty1, :]
        tr, tg, tb = troi[:, :, 0], troi[:, :, 1], troi[:, :, 2]
        hot_white = ((tr > 228) & (tg > 224) & (tb > 220)).astype(np.float32)
        if float(hot_white.sum()) > 12:
            hmask = cv2.GaussianBlur(hot_white, (7, 7), 1.8)[..., None]
            troi[:] = troi * (1.0 - hmask * 0.42)

    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


def stabilize_frame(rgb, scale, dy_norm, dx_norm, out_w, out_h):
    """Apply smooth zoom/pan normalization around center while extending dark sky/asphalt edges cleanly."""
    H, W = rgb.shape[:2]
    # Scale around vertical center of car; clamp so we never expose artificial borders
    s = float(np.clip(scale, 0.84, 1.18))
    cx, cy = W * 0.5, H * 0.54
    tx = dx_norm * W
    ty = dy_norm * H
    M = np.array([
        [s, 0.0, (1.0 - s) * cx + tx],
        [0.0, s, (1.0 - s) * cy + ty],
    ], dtype=np.float64)
    warped = cv2.warpAffine(
        rgb, M, (W, H),
        flags=cv2.INTER_LANCZOS4,
        borderMode=cv2.BORDER_REPLICATE,
    )
    # If zoomed out slightly (s < 1.0), softly feather outer border strip into obsidian #07080a so edges stay natural
    if s < 0.995:
        pad_x = max(4, int(round((1.0 - s) * W * 0.6)))
        pad_y = max(4, int(round((1.0 - s) * H * 0.6)))
        wf = warped.astype(np.float32)
        bg = np.array([7.0, 8.0, 10.0], dtype=np.float32)
        # Top/bottom dark sky & dark tarmac blend
        if pad_y > 1:
            t_ramp = np.linspace(0.0, 1.0, pad_y, dtype=np.float32)[:, None, None]
            wf[:pad_y] = wf[:pad_y] * t_ramp + bg * (1.0 - t_ramp)
            wf[-pad_y:] = wf[-pad_y:] * t_ramp[::-1] + bg * (1.0 - t_ramp[::-1])
        if pad_x > 1:
            l_ramp = np.linspace(0.0, 1.0, pad_x, dtype=np.float32)[None, :, None]
            wf[:, :pad_x] = wf[:, :pad_x] * l_ramp + bg * (1.0 - l_ramp)
            wf[:, -pad_x:] = wf[:, -pad_x:] * l_ramp[:, ::-1] + bg * (1.0 - l_ramp[:, ::-1])
        warped = np.clip(wf + 0.5, 0, 255).astype(np.uint8)
    return cv2.resize(warped, (out_w, out_h), interpolation=cv2.INTER_AREA)


def process_orientation(tag, src_sub, out_base, out_w, out_h, q):
    is_p = (tag == "P")
    raw_frames = []
    bhs, ymids, cxs = [], [], []
    for k in range(120):
        p = os.path.join(SPIN_DIR, src_sub, f"{k:03d}.webp")
        im = np.asarray(Image.open(p).convert("RGB"), dtype=np.uint8)
        raw_frames.append(im)
        bh, ym, cx = measure_car_geometry(im, is_p)
        bhs.append(bh); ymids.append(ym); cxs.append(cx)

    # Smooth circular curves so normalization NEVER jitters frame-to-frame!
    bh_sm = circular_smooth(bhs, sigma=3.0)
    ym_sm = circular_smooth(ymids, sigma=3.0)
    cx_sm = circular_smooth(cxs, sigma=4.0)

    # Target baseline = 25th-percentile bh (true natural distance of #0 & side profiles!),
    # NEVER zoom in > 1.00 (fixes side-profile #40..#48 giant ballooning completely!) — only pull back zoomed front/rear!
    target_bh = float(np.percentile(bh_sm, 28 if not is_p else 35))
    med_ym = float(np.median(ym_sm))
    scales = np.clip((target_bh / bh_sm) ** 0.72, 0.78 if not is_p else 0.84, 1.00)
    scales = circular_smooth(scales, sigma=3.5)
    dys = circular_smooth((med_ym - ym_sm) * 0.65, sigma=3.5)
    dxs = circular_smooth((0.50 - cx_sm) * (0.20 if not is_p else 0.10), sigma=4.0)

    stab_frames = []
    for k in range(120):
        cleaned = calm_taillight_flashes(raw_frames[k], k, is_p)
        stab_frames.append(stabilize_frame(cleaned, scales[k], dys[k], dxs[k], out_w, out_h))

    # Seamless 360° loop closure: ECC-align frame #119 -> #0 and ramp smoothly across #105..#119 so wrap has ZERO jump!
    g_src = cv2.cvtColor(stab_frames[119], cv2.COLOR_RGB2GRAY).astype(np.float32)
    g_dst = cv2.cvtColor(stab_frames[0], cv2.COLOR_RGB2GRAY).astype(np.float32)
    warp_m = np.eye(2, 3, dtype=np.float32)
    try:
        cv2.findTransformECC(g_src, g_dst, warp_m, cv2.MOTION_EUCLIDEAN, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 60, 1e-4))
        w_tx, w_ty = float(np.clip(warp_m[0, 2], -40, 40)), float(np.clip(warp_m[1, 2], -30, 30))
        # Apply ramped translation across #105..#119 + gentle 2-frame closure blend at #118..#119
        for k in range(105, 120):
            t = (k - 105) / 14.0
            t = t * t * (3.0 - 2.0 * t)
            M = np.array([[1.0, 0.0, t * w_tx], [0.0, 1.0, t * w_ty]], dtype=np.float32)
            shifted = cv2.warpAffine(stab_frames[k], M, (out_w, out_h), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
            if k >= 117:
                tb = ((k - 116) / 4.0) * 0.65
                shifted = np.clip(shifted.astype(np.float32) * (1.0 - tb) + stab_frames[0].astype(np.float32) * tb, 0, 255).astype(np.uint8)
            stab_frames[k] = shifted
    except cv2.error:
        pass

    encoded = [None] * 120
    audit_tiles = []
    audit_idxs = [0, 7, 15, 22, 30, 37, 45, 52, 60, 67, 75, 82, 90, 97, 105, 112]
    new_bhs = []

    for k in range(120):
        stab = stab_frames[k]
        nbh, _, _ = measure_car_geometry(stab, is_p)
        new_bhs.append(nbh)

        buf = io.BytesIO()
        Image.fromarray(stab).save(buf, "WEBP", quality=q, method=4)
        encoded[k] = buf.getvalue()

        if k in audit_idxs:
            tw, th = (180, 320) if is_p else (320, 180)
            t = cv2.cvtColor(cv2.resize(stab, (tw, th)), cv2.COLOR_RGB2BGR)
            cv2.putText(t, f"{tag} #{k:03d} s={scales[k]:.2f}", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 2, cv2.LINE_AA)
            audit_tiles.append(t)

    order = build_progressive_order(120, start=90)
    offsets = [[0, 0] for _ in range(120)]
    pos_b = 0
    with open(f"{out_base}.bin", "wb") as bin_fh:
        for k in order:
            data = encoded[k]
            bin_fh.write(data)
            offsets[k] = [pos_b, len(data)]
            pos_b += len(data)

    meta = {"count": 120, "start": 90, "width": out_w, "height": out_h, "offsets": offsets}
    with open(f"{out_base}.json", "w") as jf:
        json.dump(meta, jf, separators=(",", ":"))

    rows = [np.hstack(audit_tiles[i:i+4]) for i in range(0, 16, 4)]
    sheet_p = os.path.join(AUDIT_DIR, f"07_spin_{tag.lower()}_stabilized.jpg")
    cv2.imwrite(sheet_p, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 90])

    print(
        f"[{tag}] Packed {os.path.basename(out_base)}.bin: 120f ({out_w}x{out_h} q={q}) -> "
        f"{pos_b/1e6:.2f} MB (avg {pos_b/120/1024:.1f} KB/f) | "
        f"body_h spread BEFORE={max(bhs)-min(bhs):.3f} -> AFTER={max(new_bhs)-min(new_bhs):.3f} | "
        f"sheet={sheet_p}"
    )


def build_progressive_order(n: int = 120, start: int = 90):
    """Stream order: hero frame first -> immediate ±6 sweep -> 16 evenly spaced 360° anchors -> rest outward."""
    seen = set()
    order = []

    def add(i):
        idx = i % n
        if idx not in seen:
            seen.add(idx)
            order.append(idx)

    add(start)
    for d in range(1, 7):
        add(start + d)
        add(start - d)
    for step in (15, 7):
        for k in range(0, n, step):
            add(start + k)
    for d in range(1, n // 2 + 1):
        add(start + d)
        add(start - d)
    return order


def reorder_existing_bundle(out_base: str, start: int = 90):
    with open(f"{out_base}.json") as jf:
        meta = json.load(jf)
    with open(f"{out_base}.bin", "rb") as bf:
        raw = bf.read()
    n = meta["count"]
    old_offsets = meta["offsets"]
    order = build_progressive_order(n, start=start)
    new_offsets = [[0, 0] for _ in range(n)]
    pos = 0
    with open(f"{out_base}.bin", "wb") as bf:
        for k in order:
            off, ln = old_offsets[k]
            chunk = raw[off:off + ln]
            bf.write(chunk)
            new_offsets[k] = [pos, ln]
            pos += ln
    meta["start"] = start
    meta["offsets"] = new_offsets
    with open(f"{out_base}.json", "w") as jf:
        json.dump(meta, jf, separators=(",", ":"))
    hero_end = new_offsets[start][0] + new_offsets[start][1]
    print(f"[REORDER] {os.path.basename(out_base)}.bin ({pos/1e6:.2f} MB) | hero #{start} ends at {hero_end/1024:.1f} KB")


if __name__ == "__main__":
    import sys
    start_idx = 0 if "--start=0" in sys.argv else 90
    if "--reorder-only" in sys.argv:
        reorder_existing_bundle(os.path.join(SPIN_DIR, "spin-l"), start=start_idx)
        reorder_existing_bundle(os.path.join(SPIN_DIR, "spin-p"), start=start_idx)
    else:
        process_orientation("L", "l-hi", os.path.join(SPIN_DIR, "spin-l"), 1440, 810, 80)
        process_orientation("P", "p-hi", os.path.join(SPIN_DIR, "spin-p"), 540, 960, 78)
