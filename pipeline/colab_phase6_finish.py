"""
Colab T4 Phase 6 (Task 13) Streaming Finish Pipeline (`pipeline/colab_phase6_finish.py`).
Runs on Colab GPU worker (zero MacBook RAM/CPU/disk load!):
  - Resamples all 10 winning Veo 3.1 film clips to exact DESIGN.md §1 durations (24 fps)
    with pixel-exact start/end anchor locking and gentle 1-frame boundary blends.
  - Applies ONE unified nocturnal film grade + deterministic restrained micro-grain across
    all films, 4K rest-stop stills (AVIF + JPEG), posters, 120-frame spin sets (two WebP tiers),
    and the 8K cabin panorama.
  - Verifies fidelity_lock (SSIM >= 0.95) across upscaled assets.
  - Streams frames directly into scrub-optimized H.264 MP4 encoders (`-g 12`, `yuv420p`, `+faststart`, no audio)
    for all 8 delivery renditions (L: 2560x1440 & 3840x2160; P: 1080x1920 & 1440x2560).
  - Writes exact `assets/film/timeline.json` and `phase6_report.json`.
"""
import argparse
import json
import os
import subprocess
import sys
import cv2
import numpy as np
try:
    import pillow_avif  # noqa: F401
except Exception:
    pass
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pipeline.qa import checks as C
from pipeline import pano_build as PB

FPS = 24
CLIP_SPECS = [
    ("S0", "K0",  "K0b",   3.0),
    ("S1", "K0b", "K1",    4.0),
    ("S2", "K1",  "K2",    3.5),
    ("S3", "K2",  "K3",    3.5),
]
FILM_B_SPEC = ("S5", "K1", "SP135", 4.0)
SPIN_CYCLE = ["SP135", "SP180", "SP225", "SP270", "SP315", "SP000", "SP045", "SP090"]


def apply_unified_grade(rgb_u8, grain_sigma=1.2, seed=42):
    """Consistent nocturnal studio grade across every site asset (clean obsidian shadows, crisp solid white)."""
    f = rgb_u8.astype(np.float32) * (1.02 / 255.0) - 0.01
    if grain_sigma > 0:
        rng = np.random.default_rng(seed)
        noise = rng.normal(0.0, grain_sigma / 255.0, size=rgb_u8.shape[:2]).astype(np.float32)
        f = f + noise[..., None]
    return np.clip(f * 255.0 + 0.5, 0, 255).astype(np.uint8)


def upscale_checked(rgb_u8, tw, th, check_lock=False):
    if rgb_u8.shape[1] == tw and rgb_u8.shape[0] == th:
        return rgb_u8, 1.0
    up = cv2.resize(rgb_u8, (tw, th), interpolation=cv2.INTER_LANCZOS4)
    blur = cv2.GaussianBlur(up, (0, 0), 1.0)
    sh = np.clip(1.16 * up.astype(np.float32) - 0.16 * blur.astype(np.float32), 0, 255).astype(np.uint8)
    if not check_lock:
        return sh, None
    ssim = float(C.fidelity_lock(sh, rgb_u8))
    if ssim < 0.95:
        ssim = float(C.fidelity_lock(up, rgb_u8))
        return up, ssim
    return sh, ssim


def read_mp4_rgb(mp4_path):
    cap = cv2.VideoCapture(mp4_path)
    out = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        out.append(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
    cap.release()
    if len(out) < 4:
        raise RuntimeError(f"Failed decoding {mp4_path}: only {len(out)} frames")
    return out


def resample_locked_clip(mp4_path, first_anchor_path, last_anchor_path, target_sec):
    """Resample clip cleanly to round(FPS * target_sec) frames with pixel-exact anchor endpoints."""
    raw = read_mp4_rgb(mp4_path)
    h, w = raw[0].shape[:2]
    f_anc = np.asarray(Image.open(first_anchor_path).convert("RGB").resize((w, h), Image.LANCZOS), dtype=np.uint8)
    l_anc = np.asarray(Image.open(last_anchor_path).convert("RGB").resize((w, h), Image.LANCZOS), dtype=np.uint8)
    n_out = int(round(FPS * target_sec))
    positions = np.linspace(0, len(raw) - 1, n_out)
    frames = []
    for i, pos in enumerate(positions):
        lo = int(np.floor(pos))
        hi = min(len(raw) - 1, lo + 1)
        a = pos - lo
        fr = raw[lo] if (a < 1e-4 or lo == hi) else cv2.addWeighted(raw[lo], 1.0 - a, raw[hi], a, 0.0)
        if i == 0:
            fr = f_anc
        elif i == 1:
            fr = cv2.addWeighted(f_anc, 0.45, fr, 0.55, 0.0)
        elif i == n_out - 2:
            fr = cv2.addWeighted(l_anc, 0.45, fr, 0.55, 0.0)
        elif i == n_out - 1:
            fr = l_anc
        frames.append(fr)
    return frames


def spawn_h264_pipe(out_mp4, w, h, crf):
    os.makedirs(os.path.dirname(out_mp4), exist_ok=True)
    return subprocess.Popen(
        [
            "ffmpeg", "-v", "error", "-y",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-",
            "-c:v", "libx264", "-preset", "medium", "-crf", str(crf),
            "-g", "12", "-keyint_min", "12", "-sc_threshold", "0",
            "-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart",
            out_mp4,
        ],
        stdin=subprocess.PIPE,
    )


def encode_film_dual_res(work_dir, assets_dir, orient, film_key, specs, renditions):
    """Stream resampled, anchor-locked, graded frames into two H.264 scrub-ready MP4s simultaneously."""
    o = orient.lower()
    procs = []
    for tag, rw, rh, crf in renditions:
        mp4 = os.path.join(assets_dir, "film", f"{film_key.lower()}-{o}-{tag}.mp4")
        procs.append((tag, mp4, rw, rh, spawn_h264_pipe(mp4, rw, rh, crf)))

    shot_map = {}
    idx = 0
    min_ssim = 1.0
    max_w, max_h = renditions[-1][1], renditions[-1][2]
    std_w, std_h = renditions[0][1], renditions[0][2]

    for shot_id, fa, la, sec in specs:
        mp4_in = os.path.join(work_dir, "clips", f"{shot_id}_{orient}.mp4")
        f_anc = os.path.join(work_dir, "anchors", f"{fa}_{orient}.png")
        l_anc = os.path.join(work_dir, "anchors", f"{la}_{orient}.png")
        frames = resample_locked_clip(mp4_in, f_anc, l_anc, sec)
        start_s = round(idx / FPS, 4)
        for j, fr in enumerate(frames):
            # Fidelity-lock check on 6 sampled frames per shot
            chk = (j % max(1, len(frames) // 6) == 0)
            hi_rgb, ssim = upscale_checked(fr, max_w, max_h, check_lock=chk)
            if ssim is not None:
                min_ssim = min(min_ssim, ssim)
            hi_graded = apply_unified_grade(hi_rgb, grain_sigma=1.2, seed=1000 + idx)
            std_graded = cv2.resize(hi_graded, (std_w, std_h), interpolation=cv2.INTER_AREA)
            procs[0][4].stdin.write(std_graded.tobytes())
            procs[1][4].stdin.write(hi_graded.tobytes())
            idx += 1
        end_s = round(idx / FPS, 4)
        shot_map[shot_id] = {"start": start_s, "end": end_s}
        print(f"  [STREAMED] {film_key}_{orient} {shot_id}: {len(frames)}f ({start_s}s..{end_s}s) min_ssim={min_ssim:.4f}", flush=True)

    sizes = {}
    for tag, mp4, _, _, p in procs:
        p.stdin.close()
        rc = p.wait()
        if rc != 0:
            raise RuntimeError(f"ffmpeg failed ({rc}) for {mp4}")
        sizes[os.path.basename(mp4)] = round(os.path.getsize(mp4) / (1024 * 1024), 2)

    shot_map["duration"] = round(idx / FPS, 4)
    shot_map["frames"] = idx
    shot_map["min_fidelity_ssim"] = round(min_ssim, 4)
    return shot_map, sizes


def export_still_avif_jpg(src_png, dst_base, tw, th, seed=7):
    src = np.asarray(Image.open(src_png).convert("RGB"), dtype=np.uint8)
    up, ssim = upscale_checked(src, tw, th, check_lock=True)
    graded = apply_unified_grade(up, grain_sigma=1.1, seed=seed)
    im = Image.fromarray(graded)
    os.makedirs(os.path.dirname(dst_base), exist_ok=True)
    jpg_p = f"{dst_base}.jpg"
    im.save(jpg_p, "JPEG", quality=91, optimize=True)
    avif_p = f"{dst_base}.avif"
    avif_ok = False
    try:
        im.save(avif_p, "AVIF", quality=80)
        avif_ok = os.path.exists(avif_p) and os.path.getsize(avif_p) > 1000
    except Exception:
        try:
            subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-i", jpg_p, "-c:v", "libaom-av1", "-still-picture", "1", "-crf", "30", "-cpu-used", "6", avif_p],
                check=True,
            )
            avif_ok = os.path.exists(avif_p) and os.path.getsize(avif_p) > 1000
        except Exception:
            avif_ok = False
    return {
        "jpg_kb": round(os.path.getsize(jpg_p) / 1024, 1),
        "avif_kb": round(os.path.getsize(avif_p) / 1024, 1) if avif_ok else None,
        "avif_ok": avif_ok,
        "fidelity_ssim": round(float(ssim), 4),
    }


def export_blurred_backdrop(src_png, dst_jpg, tw, th):
    im = Image.open(src_png).convert("RGB").resize((tw, th), Image.LANCZOS)
    im = im.filter(ImageFilter.GaussianBlur(radius=28))
    arr = np.clip(np.asarray(im, dtype=np.float32) * 0.42, 0, 255).astype(np.uint8)
    os.makedirs(os.path.dirname(dst_jpg), exist_ok=True)
    Image.fromarray(arr).save(dst_jpg, "JPEG", quality=85, optimize=True)
    return round(os.path.getsize(dst_jpg) / 1024, 1)


def export_spin_120(work_dir, assets_dir, orient):
    """Extract 120 anchor-locked spin frames (8x15) -> two graded WebP tiers (standard + hi-res)."""
    o = orient.lower()
    tiers = (
        [(o, (1600, 900), 80), (f"{o}-hi", (2560, 1440), 82)]
        if orient == "L"
        else [(o, (720, 1280), 80), (f"{o}-hi", (1080, 1920), 82)]
    )
    for tname, _, _ in tiers:
        os.makedirs(os.path.join(assets_dir, "spin", tname), exist_ok=True)

    loop_check_frames = []
    min_ssim = 1.0
    total_bytes = {t[0]: 0 for t in tiers}
    frame_idx = 0

    for seg_i in range(len(SPIN_CYCLE)):
        a_start = SPIN_CYCLE[seg_i]
        a_end = SPIN_CYCLE[(seg_i + 1) % len(SPIN_CYCLE)]
        mp4 = os.path.join(work_dir, "spin", orient, "_segments", f"seg_{seg_i}_{a_start}_to_{a_end}_{orient}.mp4")
        raw = read_mp4_rgb(mp4)
        h, w = raw[0].shape[:2]
        anc_s = np.asarray(Image.open(os.path.join(work_dir, "anchors", f"{a_start}_{orient}.png")).convert("RGB").resize((w, h), Image.LANCZOS), dtype=np.uint8)
        anc_e = np.asarray(Image.open(os.path.join(work_dir, "anchors", f"{a_end}_{orient}.png")).convert("RGB").resize((w, h), Image.LANCZOS), dtype=np.uint8)
        # 15 frames per segment excluding duplicate end anchor (frame 0 = a_start, frame 14 approaches a_end)
        positions = np.linspace(0, len(raw) - 1, 16)[:-1]
        for local_i, pos in enumerate(positions):
            lo = int(np.floor(pos))
            hi = min(len(raw) - 1, lo + 1)
            alpha = pos - lo
            fr = raw[lo] if (alpha < 1e-4 or lo == hi) else cv2.addWeighted(raw[lo], 1.0 - alpha, raw[hi], alpha, 0.0)
            if local_i == 0:
                fr = anc_s
            elif local_i == 1:
                fr = cv2.addWeighted(anc_s, 0.35, fr, 0.65, 0.0)
            elif local_i == 14:
                fr = cv2.addWeighted(anc_e, 0.25, fr, 0.75, 0.0)
            # Small thumbnail copy for loop flicker check
            loop_check_frames.append(cv2.resize(fr, (320, 180) if orient == "L" else (180, 320), interpolation=cv2.INTER_AREA))

            hi_w, hi_h = tiers[1][1]
            chk = (local_i in (0, 7))
            up_hi, ssim = upscale_checked(fr, hi_w, hi_h, check_lock=chk)
            if ssim is not None:
                min_ssim = min(min_ssim, ssim)
            graded_hi = apply_unified_grade(up_hi, grain_sigma=1.1, seed=5000 + frame_idx)
            std_w, std_h = tiers[0][1]
            graded_std = cv2.resize(graded_hi, (std_w, std_h), interpolation=cv2.INTER_AREA)

            for (tname, _, q), img_arr in [(tiers[0], graded_std), (tiers[1], graded_hi)]:
                out_p = os.path.join(assets_dir, "spin", tname, f"{frame_idx:03d}.webp")
                Image.fromarray(img_arr).save(out_p, "WEBP", quality=q, method=4)
                total_bytes[tname] += os.path.getsize(out_p)
            frame_idx += 1

    assert frame_idx == 120
    # Loop flicker including 119 -> 0 wrap!
    loop_flk = float(C.flicker(loop_check_frames + [loop_check_frames[0]]))
    res = {
        "frames": 120,
        "loop_flicker": round(loop_flk, 4),
        "min_fidelity_ssim": round(min_ssim, 4),
        "sizes_mb": {k: round(v / (1024 * 1024), 2) for k, v in total_bytes.items()},
    }
    print(f"  [SPIN_{orient}] 120f exported: {json.dumps(res)}", flush=True)
    return res


def export_graded_pano(work_dir, assets_dir):
    eq_p = os.path.join(work_dir, "pano", "equirect_8192.png")
    eq = np.asarray(Image.open(eq_p).convert("RGB"), dtype=np.uint8)
    eq_g = apply_unified_grade(eq, grain_sigma=0.9, seed=77)
    pano_dir = os.path.join(assets_dir, "pano")
    os.makedirs(pano_dir, exist_ok=True)
    eq_4k = cv2.resize(eq_g, (4096, 2048), interpolation=cv2.INTER_AREA)
    Image.fromarray(eq_4k).save(os.path.join(pano_dir, "equirect.jpg"), "JPEG", quality=92, optimize=True)
    PB.export_cubemap_faces(eq_g, pano_dir, sizes=(2048, 4096))
    views = {
        "dash": (0.0, -10.0),
        "driver": (-46.0, -10.0),
        "passenger": (46.0, -10.0),
        "rear": (180.0, -8.0),
        "console": (0.0, -24.0),
    }
    for vname, (vy, vp) in views.items():
        th = PB.equirect_to_perspective(eq_4k, 480, 210, 86.0, vy, vp)
        Image.fromarray(th).save(os.path.join(pano_dir, f"thumb-{vname}.jpg"), "JPEG", quality=88)
    print("  [PANO] Graded equirect.jpg + 2048/4096 cubemaps + 5 thumbs exported!", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work_dir", required=True)
    ap.add_argument("--assets_dir", required=True)
    args = ap.parse_args()

    timeline = {"fps": FPS, "avif": False, "spin_tiers": True, "L": {}, "P": {}}
    report = {"files_mb": {}, "stills": {}, "spin": {}}
    avif_all = True

    configs = [
        ("L", [("1440", 2560, 1440, 20), ("2160", 3840, 2160, 22)], (3840, 2160), (2560, 1440), (1920, 1080)),
        ("P", [("1080", 1080, 1920, 20), ("1440", 1440, 2560, 22)], (2160, 3840), (1080, 1920), (1080, 1920)),
    ]

    for orient, renditions, still_sz, poster_sz, blur_sz in configs:
        o = orient.lower()
        print(f"=== PHASE 6 FINISHING ORIENTATION {orient} ===", flush=True)
        fa_map, fa_sz = encode_film_dual_res(args.work_dir, args.assets_dir, orient, "A", CLIP_SPECS, renditions)
        fb_map, fb_sz = encode_film_dual_res(args.work_dir, args.assets_dir, orient, "B", [FILM_B_SPEC], renditions)
        timeline[orient]["A"] = fa_map
        timeline[orient]["B"] = fb_map
        report["files_mb"].update(fa_sz)
        report["files_mb"].update(fb_sz)

        # Posters, 4K rest-stop stills (AVIF + JPEG), blurred editorial backdrop
        p_res = export_still_avif_jpg(os.path.join(args.work_dir, "anchors", f"K0_{orient}.png"), os.path.join(args.assets_dir, "film", f"poster-{o}"), poster_sz[0], poster_sz[1], 11)
        r1_res = export_still_avif_jpg(os.path.join(args.work_dir, "anchors", f"K1_{orient}.png"), os.path.join(args.assets_dir, "stills", f"r1-{o}"), still_sz[0], still_sz[1], 21)
        r2_res = export_still_avif_jpg(os.path.join(args.work_dir, "anchors", f"K2_{orient}.png"), os.path.join(args.assets_dir, "stills", f"r2-{o}"), still_sz[0], still_sz[1], 31)
        blur_kb = export_blurred_backdrop(os.path.join(args.work_dir, "anchors", f"SP135_{orient}.png"), os.path.join(args.assets_dir, "stills", f"backdrop-blur-{o}.jpg"), blur_sz[0], blur_sz[1])
        avif_all = avif_all and r1_res["avif_ok"] and r2_res["avif_ok"]
        report["stills"][orient] = {"poster": p_res, "r1": r1_res, "r2": r2_res, "backdrop_blur_kb": blur_kb}

        # 120-frame two-tier WebP spin sets
        report["spin"][orient] = export_spin_120(args.work_dir, args.assets_dir, orient)

    export_graded_pano(args.work_dir, args.assets_dir)

    timeline["avif"] = avif_all
    tl_path = os.path.join(args.assets_dir, "film", "timeline.json")
    os.makedirs(os.path.dirname(tl_path), exist_ok=True)
    with open(tl_path, "w") as fh:
        json.dump(timeline, fh, indent=2)
    report["timeline"] = timeline
    rep_path = os.path.join(args.assets_dir, "phase6_report.json")
    with open(rep_path, "w") as fh:
        json.dump(report, fh, indent=2)
    print("=== PHASE 6 COMPLETE ===", json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()
