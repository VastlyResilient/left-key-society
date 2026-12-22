"""
Master Video Fix & High-Res Interleaved Sequence Builder (`pipeline/rebuild_clean_videos.py`).
Fixes ALL local visual & motion defects found during live video recording audit:
  1. Removes the S1 grey rectangular floor smudge completely (no broad floor ROI on S1!).
  2. Keeps S2 red tail-light / red floor-puddle removal AND S5 white tail-light / red 3rd-brake removal.
  3. Stamps crisp 4K OEM chrome `P O R S C H E` / `911 Carrera` rear emblem onto every locked frame of S2 (L & P)
     plus seamless fade-out at S5 start (f0..f14) so the rear badge NEVER vanishes on S2/S4!
  4. Rebuilds S3's smooth zoom match into authentic 70° (L) / 64° (P) cabin entry (fixing left-edge crest clip on iPhone!).
  5. Packs crisp 1440x810 q=78 desktop interleaved progressive sequences (`seq-a-l.bin` 220f, `seq-b-l.bin` 60f,
     `spin-l.bin` 120f) and portrait interleaved sequences (`seq-a-p.bin` 160f, `seq-b-p.bin` 48f) for fluid motion & Retina sharpness.
  6. Optimizes poster-l.jpg & poster-p.jpg to ~100-120 KB progressive JPEGs (kills the 0.8s black flash on load!).
"""
import io
import json
import math
import os
import cv2
import numpy as np
from PIL import Image

from edit_scroll_videos import (
    smoothstep,
    render_pano_entry,
    load_spin_frame0,
    estimate_affine_to_target,
    apply_scale_shift,
    suppress_s5_white_and_red_lights,
    make_feather_mask,
    ROOT,
    ORIG_DIR,
    FILM_DIR,
    SPIN_DIR,
    AUDIT_DIR,
)

ANC_DIR = os.path.join(ROOT, "pipeline/work/anchors")


def load_4k_oem_badge_ratio():
    """Extract pure 4K 3D chrome PORSCHE / 911 Carrera shading ratio & clean mask from SP180_L.png."""
    sp180 = cv2.imread(os.path.join(ANC_DIR, "SP180_L.png"))
    sh, sw = sp180.shape[:2]
    bx0, by0, bx1, by1 = int(0.427 * sw), int(0.544 * sh), int(0.573 * sw), int(0.600 * sh)
    crop = sp180[by0:by1, bx0:bx1].astype(np.float32)
    bg = cv2.morphologyEx(crop, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (23, 23)))
    bg = cv2.GaussianBlur(bg, (11, 11), 0)
    ratio = np.clip(crop / np.maximum(bg, 1.0), 0.15, 1.25)
    dev = np.max(np.abs(ratio - 1.0), axis=2)
    letter_mask = (dev > 0.065).astype(np.float32)
    letter_mask = cv2.dilate(letter_mask, np.ones((5, 5), np.uint8), iterations=1)
    letter_mask = cv2.GaussianBlur(letter_mask, (5, 5), 0)[:, :, None]
    bh, bw = crop.shape[:2]
    edge = np.ones((bh, bw), dtype=np.float32)
    edge[:6, :] = 0; edge[-6:, :] = 0; edge[:, :6] = 0; edge[:, -6:] = 0
    edge = cv2.GaussianBlur(edge, (9, 9), 0)[:, :, None]
    return ratio, letter_mask * edge, np.array([[0, 0], [bw - 1, 0], [bw - 1, bh - 1], [0, bh - 1]], dtype=np.float32)


def precompute_badge_overlay(h: int, w: int, is_p: bool, badge_data):
    """Precompute warped ratio & mask for locked K1/S2 rear fascia at exact video resolution (w x h)."""
    ratio, mask_clean, src_pts = badge_data
    # Scale our verified 1:1 badge quads from anchor resolution (2048x1152 L, 1584x2816 P) to video (w x h)
    if not is_p:
        sx, sy = w / 2048.0, h / 1152.0
        quad = np.array([[1584 * sx, 612 * sy], [1647 * sx, 604 * sy], [1660 * sx, 636 * sy], [1595 * sx, 644 * sy]], dtype=np.float32)
    else:
        sx, sy = w / 1584.0, h / 2816.0
        quad = np.array([[1304 * sx, 1414 * sy], [1448 * sx, 1400 * sy], [1460 * sx, 1438 * sy], [1314 * sx, 1452 * sy]], dtype=np.float32)
    H = cv2.getPerspectiveTransform(src_pts, quad)
    w_ratio = cv2.warpPerspective(ratio, H, (w, h), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_CONSTANT, borderValue=(1, 1, 1))
    w_mask = cv2.warpPerspective(mask_clean, H, (w, h), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    if w_mask.ndim == 2:
        w_mask = w_mask[:, :, None]
    return w_ratio, w_mask


def apply_badge(img_bgr: np.ndarray, w_ratio: np.ndarray, w_mask: np.ndarray, strength: float = 0.95) -> np.ndarray:
    a = np.clip(w_mask * strength, 0.0, 1.0)
    base = img_bgr.astype(np.float32)
    return np.clip(base * (1.0 - a + a * w_ratio), 0, 255).astype(np.uint8)


def interleave_order(n: int):
    """4-pass progressive delivery: start+end + stride-12 -> stride-6 -> stride-2 -> rest."""
    seen = set()
    order = []
    def add(i):
        if 0 <= i < n and i not in seen:
            seen.add(i)
            order.append(i)
    add(0)
    add(n - 1)
    for step in (12, 6, 3, 1):
        for i in range(0, n, step):
            add(i)
    return order


def pack_frames_interleaved(frames_bgr, out_base: str, count: int, out_w: int, out_h: int, q: int):
    n_src = len(frames_bgr)
    encoded = [None] * count
    for i in range(count):
        src_idx = min(n_src - 1, int(round(i * (n_src - 1) / max(1, count - 1))))
        rgb = cv2.cvtColor(cv2.resize(frames_bgr[src_idx], (out_w, out_h), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)
        buf = io.BytesIO()
        Image.fromarray(rgb).save(buf, "WEBP", quality=q, method=4)
        encoded[i] = buf.getvalue()
    order = interleave_order(count)
    offsets = [[0, 0] for _ in range(count)]
    pos = 0
    with open(f"{out_base}.bin", "wb") as bf:
        for idx in order:
            data = encoded[idx]
            bf.write(data)
            offsets[idx] = [pos, len(data)]
            pos += len(data)
    with open(f"{out_base}.json", "w") as jf:
        json.dump({"count": count, "width": out_w, "height": out_h, "offsets": offsets}, jf, separators=(",", ":"))
    p1_end = max(offsets[i][0] + offsets[i][1] for i in range(0, count, 12))
    print(f"  Packed {os.path.basename(out_base)}.bin ({count}f {out_w}x{out_h} q={q}): {pos/1e6:.2f} MB | Pass-1 full-film in {p1_end/1024:.0f} KB")


def calm_s1_red_taillight(img_bgr: np.ndarray, is_p: bool) -> np.ndarray:
    """Surgical lens-only S1 red taillight removal STRICTLY inside car-body band (far above asphalt floor!)."""
    out = img_bgr.astype(np.float32)
    h, w = out.shape[:2]
    # Strictly inside rear tail-lens height band (asphalt floor starts below y=0.63 L / 0.58 P -> ZERO floor smudge!)
    y0, y1 = (int(0.455 * h), int(0.565 * h)) if not is_p else (int(0.465 * h), int(0.535 * h))
    x0, x1 = (int(0.62 * w), int(0.92 * w)) if not is_p else (int(0.68 * w), w)
    roi = out[y0:y1, x0:x1]
    b, g, r = roi[:, :, 0], roi[:, :, 1], roi[:, :, 2]
    red = np.clip((r - np.maximum(g, b) - 18.0) / 42.0, 0.0, 1.0) * (r > 55.0).astype(np.float32)
    if float(red.max()) > 0.12:
        mask = cv2.GaussianBlur(red, (5, 5), 1.2)[:, :, None]
        luma = (0.114 * b + 0.587 * g + 0.299 * r)[:, :, None]
        neutral = np.clip(luma * 0.78, 24.0, 150.0)
        roi[:] = roi * (1.0 - mask * 0.92) + neutral * (mask * 0.92)
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


def interp_badge_quad(frame_idx: int, is_p: bool, w: int, h: int) -> np.ndarray:
    """Piecewise-linear tracked normalized badge quad across Film B f0..f95 (measured on 2% coordinate grids)."""
    if not is_p:
        keys = [
            (0,  [[0.773, 0.531], [0.804, 0.524], [0.810, 0.552], [0.778, 0.559]]),
            (32, [[0.745, 0.536], [0.788, 0.529], [0.791, 0.561], [0.748, 0.568]]),
            (64, [[0.700, 0.540], [0.750, 0.533], [0.751, 0.568], [0.701, 0.575]]),
            (95, [[0.655, 0.545], [0.718, 0.538], [0.718, 0.575], [0.655, 0.581]]),
        ]
    else:
        keys = [
            (0,  [[0.896, 0.502], [0.948, 0.496], [0.950, 0.514], [0.898, 0.520]]),
            (32, [[0.870, 0.508], [0.944, 0.499], [0.946, 0.520], [0.872, 0.528]]),
            (64, [[0.808, 0.508], [0.922, 0.498], [0.924, 0.522], [0.810, 0.530]]),
            (95, [[0.744, 0.510], [0.896, 0.501], [0.898, 0.527], [0.746, 0.534]]),
        ]
    fi = max(0, min(95, frame_idx))
    for k in range(len(keys) - 1):
        f0, q0 = keys[k]
        f1, q1 = keys[k + 1]
        if f0 <= fi <= f1:
            t = (fi - f0) / max(1, f1 - f0)
            q = np.array(q0, dtype=np.float32) * (1.0 - t) + np.array(q1, dtype=np.float32) * t
            q[:, 0] *= w
            q[:, 1] *= h
            return q
    q = np.array(keys[-1][1], dtype=np.float32)
    q[:, 0] *= w; q[:, 1] *= h
    return q


def replace_garbled_badge_with_4k(img_bgr: np.ndarray, quad: np.ndarray, badge_data, strength: float = 0.95) -> np.ndarray:
    """Cleanly lift garbled AI letters on white trunk back to smooth paint, then stamp crisp 4K OEM PORSCHE / 911 Carrera."""
    h, w = img_bgr.shape[:2]
    ratio, mask_clean, src_pts = badge_data
    # 1. Clean-lift garbled dark AI letters ONLY inside tight padded badge quad
    ctr = quad.mean(axis=0, keepdims=True)
    pad_q = ctr + (quad - ctr) * 1.18
    x0 = max(0, int(np.floor(pad_q[:, 0].min())) - 6)
    y0 = max(0, int(np.floor(pad_q[:, 1].min())) - 6)
    x1 = min(w, int(np.ceil(pad_q[:, 0].max())) + 6)
    y1 = min(h, int(np.ceil(pad_q[:, 1].max())) + 6)
    out = img_bgr.copy()
    if x1 - x0 > 8 and y1 - y0 > 6:
        patch = out[y0:y1, x0:x1]
        clean_bg = cv2.morphologyEx(patch, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17)))
        clean_bg = cv2.GaussianBlur(clean_bg, (5, 5), 0)
        poly = (pad_q - np.array([[x0, y0]], dtype=np.float32)).astype(np.int32)
        pmask = np.zeros((y1 - y0, x1 - x0), dtype=np.float32)
        cv2.fillConvexPoly(pmask, poly, 1.0)
        pmask = cv2.GaussianBlur(pmask, (7, 7), 0)[:, :, None] * strength
        # Only lift pixels darker than clean paint (preserve paint highlights/curves)
        out[y0:y1, x0:x1] = np.clip(patch.astype(np.float32) * (1.0 - pmask) + clean_bg.astype(np.float32) * pmask, 0, 255).astype(np.uint8)
    # 2. Stamp 4K OEM chrome shading ratio cleanly onto spotless paint
    H = cv2.getPerspectiveTransform(src_pts, quad)
    w_ratio = cv2.warpPerspective(ratio, H, (w, h), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_CONSTANT, borderValue=(1, 1, 1))
    w_mask = cv2.warpPerspective(mask_clean, H, (w, h), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    if w_mask.ndim == 2:
        w_mask = w_mask[:, :, None]
    return apply_badge(out, w_ratio, w_mask, strength=strength)


def rebuild_all_spins():
    """Rebuild BOTH spin-l.bin (1440x810 q=78) and spin-p.bin (540x960 q=78) with non-ballooning scale, clean lights & wrap."""
    import build_spin_bundles as bsb
    bsb.process_orientation("L", "l-hi", os.path.join(SPIN_DIR, "spin-l"), 1440, 810, 78)
    bsb.reorder_existing_bundle(os.path.join(SPIN_DIR, "spin-l"), start=0)
    bsb.process_orientation("P", "p-hi", os.path.join(SPIN_DIR, "spin-p"), 540, 960, 78)
    bsb.reorder_existing_bundle(os.path.join(SPIN_DIR, "spin-p"), start=0)


def process_film_a(is_p: bool, badge_data):
    tag = "P" if is_p else "L"
    vname = "a-p-1080.mp4" if is_p else "a-l-1440.mp4"
    cap = cv2.VideoCapture(os.path.join(ORIG_DIR, vname))
    frames = []
    while True:
        ok, fr = cap.read()
        if not ok: break
        frames.append(fr)
    cap.release()
    h, w = frames[0].shape[:2]

    # Match cabin FOV cleanly: L = 70°, pitch = -13.5° (lifts steering-wheel Porsche crest completely above dock!);
    # P = 64°, pitch = -8° (fits full steering-wheel crest inside left edge & PDK shifter above dock on iPhone!)
    target_fov = 64.0 if is_p else 70.0
    target_pitch = -8.0 if is_p else -13.5
    orig_fov = 66.0 if is_p else 92.0
    k3_target = render_pano_entry(w, h, target_fov, yaw_deg=0.0, pitch_deg=target_pitch)
    zoom_ratio = math.tan(math.radians(orig_fov * 0.5)) / math.tan(math.radians(target_fov * 0.5))
    f335_zoomed = apply_scale_shift(frames[335], zoom_ratio, 0.0, 0.0)
    corr_s, corr_tx, corr_ty = estimate_affine_to_target(f335_zoomed, k3_target)
    final_zoom = zoom_ratio * corr_s
    print(f"[Film A {tag}] S3 zoom={final_zoom:.3f}x -> {target_fov:.0f}° FOV pitch={target_pitch}° (tx={corr_tx:.1f}, ty={corr_ty:.1f})")

    # Precompute 4K OEM rear badge overlay for locked K1/S2 framing
    b_ratio, b_mask = precompute_badge_overlay(h, w, is_p, badge_data)

    # Clean unlit f168 WITH crisp 4K OEM rear badge stamped on it -> locked reference for ALL of S2!
    f168_badged = apply_badge(frames[168], b_ratio, b_mask, strength=0.95).astype(np.float32)
    if not is_p:
        s2_mask = make_feather_mask(h, w, int(0.625 * w), int(0.42 * h), int(0.86 * w), int(0.76 * h), feather=26)
    else:
        s2_mask = make_feather_mask(h, w, int(0.61 * w), int(0.43 * h), int(0.99 * w), int(0.77 * h), feather=24)

    edited = []
    for i, fr in enumerate(frames):
        cur = fr.copy()
        # Surgical lens-only S1 red taillight removal (STRICTLY inside car-body band, ZERO floor touch!)
        if 72 <= i <= 168:
            cur = calm_s1_red_taillight(cur, is_p)

        # Smoothly bring in crisp 4K OEM badge at the tail end of S1 as car settles into K1 (f162..f168)
        if 162 <= i <= 168:
            st = smoothstep((i - 162) / 6.0) * 0.95
            cur = apply_badge(cur, b_ratio, b_mask, strength=st)

        # S2 locked-camera door open: replaces red tail light + red floor puddle AND stamps crisp 4K OEM badge!
        if 169 <= i <= 251:
            cur = np.clip(cur.astype(np.float32) * (1.0 - s2_mask) + f168_badged * s2_mask, 0, 255).astype(np.uint8)

        # Early S3 (f252..f262): keep badge cleanly while camera is still at K2 before zooming into door
        if 252 <= i <= 262:
            st = (1.0 - smoothstep((i - 252) / 10.0)) * 0.95
            cur = apply_badge(cur, b_ratio, b_mask, strength=st)

        # S3 step-in smooth zoom into exact 70° (L) / 64° (P) cabin entry
        if 304 <= i <= 335:
            t = smoothstep((i - 304) / 31.0)
            s = 1.0 + t * (final_zoom - 1.0)
            cur = apply_scale_shift(cur, s, t * corr_tx, t * corr_ty)
            if i >= 329:
                tb = smoothstep((i - 329) / 6.0)
                cur = np.clip(cur.astype(np.float32) * (1.0 - tb) + k3_target.astype(np.float32) * tb, 0, 255).astype(np.uint8)

        edited.append(cur)

    # Save visual verification of fixed S1 (NO red taillight AND NO floor smudge!) & badged S2!
    tw, th = (360, 640) if is_p else (640, 360)
    v_sheet = np.hstack([cv2.resize(edited[120], (tw, th)), cv2.resize(edited[216], (tw, th))])
    cv2.putText(v_sheet, f"{tag} S1 f120 CLEAN LENS+FLOOR", (14, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.68, (120,255,150), 2)
    cv2.putText(v_sheet, f"{tag} S2 f216 + 4K OEM BADGE", (tw + 14, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.68, (120,255,150), 2)
    cv2.imwrite(os.path.join(AUDIT_DIR, f"10_verify_s1s2_{tag.lower()}.jpg"), v_sheet, [cv2.IMWRITE_JPEG_QUALITY, 92])

    if not is_p:
        pack_frames_interleaved(edited, os.path.join(FILM_DIR, "seq-a-l"), count=220, out_w=1440, out_h=810, q=76)
    else:
        pack_frames_interleaved(edited, os.path.join(FILM_DIR, "seq-a-p"), count=160, out_w=540, out_h=960, q=78)
    return edited[168].copy()


def process_film_b(is_p: bool, badge_data, a_f168_ref: np.ndarray = None):
    tag = "P" if is_p else "L"
    vname = "b-p-1080.mp4" if is_p else "b-l-1440.mp4"
    bname = "spin-p" if is_p else "spin-l"
    cap = cv2.VideoCapture(os.path.join(ORIG_DIR, vname))
    frames = []
    while True:
        ok, fr = cap.read()
        if not ok: break
        frames.append(fr)
    cap.release()
    h, w = frames[0].shape[:2]
    sp0 = load_spin_frame0(bname, w, h)

    cleaned = []
    for i, fr in enumerate(frames):
        cur = suppress_s5_white_and_red_lights(fr, is_p) if 18 <= i <= 90 else fr.copy()
        # Replace garbled AI POOOCHO/POPOCHE across ALL of S5 with tracked 4K OEM PORSCHE / 911 Carrera badge!
        # Fade gently over f86..f95 into SPIN #0's native crisp emblem on L (keep crisp on P since SPIN P #0 lacks 911 Carrera)
        st = (1.0 - smoothstep((i - 86) / 9.0)) * 0.95 if (not is_p and i >= 86) else 0.95
        if st > 0.02:
            q = interp_badge_quad(i, is_p, w, h)
            cur = replace_garbled_badge_with_4k(cur, q, badge_data, strength=st)
        cleaned.append(cur)

    # Seamless start alignment for Portrait S4->S5 (kills the MAE 20.10 iPhone car teleport!)
    if a_f168_ref is not None:
        ref0 = cv2.resize(a_f168_ref, (w, h), interpolation=cv2.INTER_AREA)
        mae0 = float(np.mean(np.abs(cleaned[0].astype(np.float32) - ref0.astype(np.float32))))
        if mae0 > 6.0:
            s0, tx0, ty0 = estimate_affine_to_target(cleaned[0], ref0)
            print(f"[Film B {tag}] S4->S5 start align (MAE {mae0:.1f}): s={s0:.3f}, tx={tx0:.1f}, ty={ty0:.1f}")
            for i in range(0, 26):
                t = 1.0 - smoothstep(i / 25.0)
                s = 1.0 + t * (s0 - 1.0)
                warped = apply_scale_shift(cleaned[i], s, t * tx0, t * ty0)
                if i <= 10:
                    tb = 1.0 - smoothstep(i / 10.0)
                    warped = np.clip(warped.astype(np.float32) * (1.0 - tb) + ref0.astype(np.float32) * tb, 0, 255).astype(np.uint8)
                cleaned[i] = warped

    s_end, tx_end, ty_end = estimate_affine_to_target(cleaned[-1], sp0)
    print(f"[Film B {tag}] S5 -> {bname} #000 align: s={s_end:.3f}, tx={tx_end:.1f}, ty={ty_end:.1f}")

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

    # Save 2x zoomed trunk verification across S5 f0, f20, f40, f60, f80, f95!
    crops = []
    for fi in (0, 20, 40, 60, 80, len(edited) - 1):
        f = edited[fi]
        c = f[int(0.46*h):int(0.66*h), int(0.55*w):int(0.86*w)] if not is_p else f[int(0.45*h):int(0.58*h), int(0.58*w):int(0.98*w)]
        c = cv2.resize(c, (360, 220))
        cv2.putText(c, f"{tag} B FIXED f{fi}", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (80,255,140), 2)
        crops.append(c)
    cv2.imwrite(os.path.join(AUDIT_DIR, f"10_verify_s5_trunk_{tag.lower()}.jpg"), np.vstack([np.hstack(crops[:3]), np.hstack(crops[3:])]), [cv2.IMWRITE_JPEG_QUALITY, 92])

    if not is_p:
        pack_frames_interleaved(edited, os.path.join(FILM_DIR, "seq-b-l"), count=60, out_w=1440, out_h=810, q=76)
    else:
        pack_frames_interleaved(edited, os.path.join(FILM_DIR, "seq-b-p"), count=48, out_w=540, out_h=960, q=78)


def optimize_posters():
    """Optimize poster-l.jpg (714KB -> ~120KB) & poster-p.jpg so opening frame loads instantly with 0 black flash."""
    for name, max_dim, q in [("poster-l.jpg", (1920, 1080), 82), ("poster-p.jpg", (1080, 1920), 80)]:
        p = os.path.join(FILM_DIR, name)
        im = Image.open(p).convert("RGB")
        im.thumbnail(max_dim, Image.Resampling.LANCZOS)
        im.save(p, "JPEG", quality=q, optimize=True, progressive=True)
        print(f"Optimized {name} -> {os.path.getsize(p)/1024:.1f} KB")


if __name__ == "__main__":
    badge_data = load_4k_oem_badge_ratio()
    rebuild_all_spins()
    a_l_168 = process_film_a(is_p=False, badge_data=badge_data)
    a_p_168 = process_film_a(is_p=True, badge_data=badge_data)
    process_film_b(is_p=False, badge_data=badge_data, a_f168_ref=a_l_168)
    process_film_b(is_p=True, badge_data=badge_data, a_f168_ref=a_p_168)
    print("ALL CLEAN HIGH-RES SEQUENCES & SPINS COMPLETE.")
