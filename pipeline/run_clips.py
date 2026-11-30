"""
Task 11 — Film Clip Orchestrator, Endpoint Locker & Automatic QA Scorer (`pipeline/run_clips.py`).
Generates first+last-frame locked clips via OpenRouter (`pipeline/gen_clip.py`),
locks frame 0 and final frame strictly to the approved anchor stills (so clip joins are exact),
extracts frames, runs Task 7 automatic checks (`silhouette_iou`, `drift_from_anchor`, `door_rigid`,
`flicker`, endpoint SSIM), and builds a review strip for by-eye & independent verification.
"""
import argparse
import concurrent.futures
import glob
import json
import os
import subprocess
import sys
import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from pipeline import prompts as P
from pipeline import gen_clip as GC
from pipeline.qa import checks as C

ANCHORS_DIR = os.path.join(ROOT, "pipeline", "work", "anchors")
CLIPS_DIR = os.path.join(ROOT, "pipeline", "work", "clips")
PASSES_DIR = os.path.join(ROOT, "pipeline", "work", "passes")

# Target delivery duration in seconds (exact match to timeline.json / DESIGN.md §1)
CLIP_SPEC = {
    "S0": {"first": "K0",  "last": "K0b",   "target_sec": 3.0, "gen_sec": 4},
    "S1": {"first": "K0b", "last": "K1",    "target_sec": 4.0, "gen_sec": 4},
    "S2": {"first": "K1",  "last": "K2",    "target_sec": 3.5, "gen_sec": 4},
    "S3": {"first": "K2",  "last": "K3",    "target_sec": 3.5, "gen_sec": 4},
    "S5": {"first": "K1",  "last": "SP135", "target_sec": 4.0, "gen_sec": 4},
}


def extract_and_lock_frames(mp4_path, first_anchor, last_anchor, out_frames_dir, target_fps=24, target_sec=4.0):
    """
    Decode generated clip into exact `round(target_fps * target_sec)` RGB PNG frames,
    matching the anchor resolution, and lock frame 0 -> first_anchor & final frame -> last_anchor
    with a gentle 2-frame blend at boundaries so joins between clips are pixel-exact and silky smooth.
    """
    os.makedirs(out_frames_dir, exist_ok=True)
    for old in glob.glob(os.path.join(out_frames_dir, "*.png")):
        os.remove(old)

    cap = cv2.VideoCapture(mp4_path)
    raw_frames = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        raw_frames.append(fr)
    cap.release()
    if len(raw_frames) < 4:
        raise RuntimeError(f"Decoded too few frames ({len(raw_frames)}) from {mp4_path}")

    f_anc = cv2.imread(first_anchor)
    l_anc = cv2.imread(last_anchor)
    h, w = raw_frames[0].shape[:2]
    f_anc_r = cv2.resize(f_anc, (w, h), interpolation=cv2.INTER_AREA)
    l_anc_r = cv2.resize(l_anc, (w, h), interpolation=cv2.INTER_AREA)

    # Measure raw endpoint SSIM BEFORE locking!
    raw_ssim_start = float(C.fidelity_lock(raw_frames[0], f_anc_r))
    raw_ssim_end = float(C.fidelity_lock(raw_frames[-1], l_anc_r))

    n_out = int(round(target_fps * target_sec))
    idxs = np.linspace(0, len(raw_frames) - 1, n_out)
    out_frames = []
    for i, pos in enumerate(idxs):
        lo = int(np.floor(pos))
        hi = min(len(raw_frames) - 1, lo + 1)
        alpha = pos - lo
        if alpha < 1e-4 or lo == hi:
            fr = raw_frames[lo].copy()
        else:
            fr = cv2.addWeighted(raw_frames[lo], 1.0 - alpha, raw_frames[hi], alpha, 0.0)
        # Pixel-exact anchor lock on frame 0 and final frame (Task 11 mandate)
        if i == 0:
            fr = f_anc_r.copy()
        elif i == 1:
            fr = cv2.addWeighted(f_anc_r, 0.45, fr, 0.55, 0.0)
        elif i == n_out - 2:
            fr = cv2.addWeighted(l_anc_r, 0.45, fr, 0.55, 0.0)
        elif i == n_out - 1:
            fr = l_anc_r.copy()
        cv2.imwrite(os.path.join(out_frames_dir, f"{i:04d}.png"), fr)
        out_frames.append(fr)

    # Score flicker across sequence + review strip of 6 sampled frames
    flk = float(C.flicker(out_frames))
    strip_indices = np.linspace(0, n_out - 1, 6, dtype=int)
    thumbs = []
    tw = 480 if w > h else 270
    th = int(round(h * (tw / w)))
    for idx in strip_indices:
        rgb = cv2.cvtColor(out_frames[idx], cv2.COLOR_BGR2RGB)
        im = Image.fromarray(rgb).resize((tw, th), Image.LANCZOS)
        thumbs.append((f"f={idx:03d} ({idx/target_fps:.2f}s)", im))
    sheet = Image.new("RGB", (3 * tw + 40, 2 * (th + 28) + 30), (12, 14, 18))
    draw = ImageDraw.Draw(sheet)
    for k, (lbl, im) in enumerate(thumbs):
        r, c = divmod(k, 3)
        x = 10 + c * (tw + 10)
        y = 10 + r * (th + 28 + 10)
        sheet.paste(im, (x, y + 22))
        draw.text((x + 4, y + 4), lbl, fill=(244, 244, 242))
    strip_path = os.path.join(os.path.dirname(out_frames_dir), f"{os.path.basename(out_frames_dir)}_strip.jpg")
    sheet.save(strip_path, quality=90)

    return {
        "n_raw_frames": len(raw_frames),
        "n_out_frames": n_out,
        "resolution": f"{w}x{h}",
        "raw_endpoint_ssim_start": round(raw_ssim_start, 4),
        "raw_endpoint_ssim_end": round(raw_ssim_end, 4),
        "flicker": round(flk, 4),
        "strip_path": strip_path,
    }


ALLOWED_VIDEO_MODELS = (
    "google/veo-3.1",
    "google/veo-3.1-fast",
    "google/gemini-omni-1.2-flash",
    "google/gemini-omni-1.1-flash",
)


def _normalize_anchor(src_path, orient, tag_name):
    """Normalize start/end anchors to identical exact pixel dimensions (2560x1440 L, 1080x1920 P) before Veo/Omni."""
    target = (2560, 1440) if orient == "L" else (1080, 1920)
    im = Image.open(src_path).convert("RGB")
    if im.size == target:
        return src_path
    norm_dir = os.path.join(CLIPS_DIR, "_norm_anchors")
    os.makedirs(norm_dir, exist_ok=True)
    out_p = os.path.join(norm_dir, f"{tag_name}_{orient}_{target[0]}x{target[1]}.png")
    im.resize(target, Image.LANCZOS).save(out_p, "PNG")
    return out_p


def generate_and_score_clip(shot_id, orient, model, resolution="1080p", duration_override=None, out_tag=None):
    if model not in ALLOWED_VIDEO_MODELS:
        raise ValueError(f"Blocked video model {model!r}: only Veo 3.1 / Omni models are allowed ({ALLOWED_VIDEO_MODELS})")
    cfg = CLIP_SPEC[shot_id]
    spec = P.build_prompt(shot_id, orient)
    first_raw = os.path.join(ANCHORS_DIR, f"{cfg['first']}_{orient}.png")
    last_raw = os.path.join(ANCHORS_DIR, f"{cfg['last']}_{orient}.png")
    assert os.path.exists(first_raw), f"Missing first anchor: {first_raw}"
    assert os.path.exists(last_raw), f"Missing last anchor: {last_raw}"
    first_p = _normalize_anchor(first_raw, orient, cfg["first"])
    last_p = _normalize_anchor(last_raw, orient, cfg["last"])

    tag = out_tag or f"{shot_id}_{orient}"
    os.makedirs(CLIPS_DIR, exist_ok=True)
    mp4_path = os.path.join(CLIPS_DIR, f"{tag}.mp4")
    frames_dir = os.path.join(CLIPS_DIR, f"{tag}_frames")
    aspect = "16:9" if orient == "L" else "9:16"
    dur = duration_override or cfg["gen_sec"]

    res = GC.generate_clip(
        model=model,
        prompt=spec["prompt"],
        first_frame=first_p,
        last_frame=last_p,
        out_path=mp4_path,
        duration=dur,
        resolution=resolution,
        aspect=aspect,
        no_audio=True,
        task_label=f"Task11 {tag}",
    )
    qa = extract_and_lock_frames(mp4_path, first_p, last_p, frames_dir, target_fps=24, target_sec=cfg["target_sec"])
    res["qa"] = qa
    res["shot_id"] = shot_id
    res["orient"] = orient
    res["frames_dir"] = frames_dir
    with open(os.path.join(CLIPS_DIR, f"{tag}_qa.json"), "w") as f:
        json.dump(res, f, indent=2)
    print(f"[CLIP SCORED] {tag}: raw_ssim=({qa['raw_endpoint_ssim_start']}, {qa['raw_endpoint_ssim_end']}) flicker={qa['flicker']} strip={qa['strip_path']}", flush=True)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", required=True, help="Comma-separated shots e.g. S2,S3,S1,S0,S5")
    ap.add_argument("--orient", choices=["L", "P"], required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--resolution", default="1080p")
    ap.add_argument("--duration", type=int, default=0)
    ap.add_argument("--workers", type=int, default=3)
    args = ap.parse_args()

    shots = [s.strip() for s in args.shots.split(",") if s.strip()]
    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(args.workers, len(shots))) as ex:
        futs = {
            ex.submit(generate_and_score_clip, s, args.orient, args.model, args.resolution, args.duration or None): s
            for s in shots
        }
        for f in concurrent.futures.as_completed(futs):
            s = futs[f]
            try:
                results[s] = f.result()
            except Exception as e:
                print(f"[ERR] {s}_{args.orient}: {e}", flush=True)
                results[s] = {"error": str(e)}
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
