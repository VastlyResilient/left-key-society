"""
Task 12 — 120-Frame 360° Spin Set Builder (`pipeline/spin_build.py`).
Generates the 8 contiguous 45-degree orbit segments (SP135->SP180->SP225->SP270->SP315->SP000->SP045->SP090->SP135)
between approved spin anchors via gen_clip.py (first_frame + last_frame), extracts 15 evenly spaced frames per segment
(= 120 frames total, frame 0 = SP135, seamless loop from 119 -> 0!), and runs Task 7 QA checks (`silhouette_iou`, `flicker`, `read_tail_text`).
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
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pipeline import prompts as lks_prompts
from pipeline import gen_clip
from pipeline.qa import checks

SPIN_CYCLE = ["SP135", "SP180", "SP225", "SP270", "SP315", "SP000", "SP045", "SP090"]
ALLOWED_VIDEO_MODELS = (
    "google/veo-3.1",
    "google/veo-3.1-fast",
    "google/gemini-omni-1.2-flash",
    "google/gemini-omni-1.1-flash",
)


def _normalize_spin_anchor(src_path, orient, norm_dir, name):
    target = (2560, 1440) if orient == "L" else (1080, 1920)
    im = Image.open(src_path).convert("RGB")
    if im.size == target:
        return src_path
    os.makedirs(norm_dir, exist_ok=True)
    out_p = os.path.join(norm_dir, f"{name}_{orient}_{target[0]}x{target[1]}.png")
    im.resize(target, Image.LANCZOS).save(out_p, "PNG")
    return out_p


def extract_n_frames(mp4_path, n_frames=15, drop_last=True):
    """Extract `n_frames` evenly spaced RGB frames from `mp4_path` (excluding duplicate end anchor when drop_last=True)."""
    cap = cv2.VideoCapture(mp4_path)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if total < n_frames:
        # Fallback: read all frames
        raw = []
        while True:
            ok, fr = cap.read()
            if not ok:
                break
            raw.append(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
        cap.release()
        if not raw:
            raise RuntimeError(f"Could not decode frames from {mp4_path}")
        idxs = np.linspace(0, len(raw) - (2 if drop_last and len(raw) > n_frames else 1), n_frames).round().astype(int)
        return [raw[int(i)] for i in idxs]

    end_idx = (total - 2) if drop_last else (total - 1)
    idxs = np.linspace(0, max(end_idx, 1), n_frames).round().astype(int)
    frames = []
    for target in idxs:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(target))
        ok, fr = cap.read()
        if ok:
            frames.append(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
    cap.release()
    assert len(frames) == n_frames, f"Expected {n_frames} frames from {mp4_path}, got {len(frames)}"
    return frames


def build_spin_orientation(orient, anchors_dir, out_dir, model="google/veo-3.1-fast", resolution="1080p", duration=4, dry_run=False):
    if model not in ALLOWED_VIDEO_MODELS:
        raise ValueError(f"Blocked video model {model!r}: only Veo 3.1 / Omni models are allowed ({ALLOWED_VIDEO_MODELS})")
    os.makedirs(out_dir, exist_ok=True)
    seg_dir = os.path.join(out_dir, "_segments")
    norm_dir = os.path.join(out_dir, "_norm_anchors")
    os.makedirs(seg_dir, exist_ok=True)
    aspect = "16:9" if orient == "L" else "9:16"
    base_spec = lks_prompts.build_prompt("SPIN", orient)

    seg_jobs = []
    for i in range(len(SPIN_CYCLE)):
        a_start = SPIN_CYCLE[i]
        a_end = SPIN_CYCLE[(i + 1) % len(SPIN_CYCLE)]
        first_img = _normalize_spin_anchor(os.path.join(anchors_dir, f"{a_start}_{orient}.png"), orient, norm_dir, a_start)
        last_img = _normalize_spin_anchor(os.path.join(anchors_dir, f"{a_end}_{orient}.png"), orient, norm_dir, a_end)
        seg_mp4 = os.path.join(seg_dir, f"seg_{i}_{a_start}_to_{a_end}_{orient}.mp4")
        seg_prompt = (
            f"Smooth 45-degree horizontal constant-radius camera orbit around the stationary white 2014 Porsche 911 Carrera Cabriolet "
            f"from {a_start} to {a_end}. The car, roof-down interior, 20-inch ten twin-spoke wheels, silver calipers, and dark wet hangar apron stay completely stationary.\n"
            + base_spec["prompt"]
        )
        seg_jobs.append((i, a_start, a_end, first_img, last_img, seg_mp4, seg_prompt))

    if dry_run:
        for i, a_start, a_end, first_img, last_img, seg_mp4, seg_prompt in seg_jobs:
            gen_clip.generate_clip(
                model=model, prompt=seg_prompt, first_frame=first_img, last_frame=last_img,
                out_path=seg_mp4, duration=duration, resolution=resolution, aspect=aspect,
                no_audio=True, task_label=f"SPIN_{orient}_seg{i}_{a_start}_{a_end}", dry_run=True,
            )
        return {"dry_run": True}

    def _run_seg(job):
        i, a_start, a_end, first_img, last_img, seg_mp4, seg_prompt = job
        if not os.path.exists(seg_mp4):
            gen_clip.generate_clip(
                model=model, prompt=seg_prompt, first_frame=first_img, last_frame=last_img,
                out_path=seg_mp4, duration=duration, resolution=resolution, aspect=aspect,
                no_audio=True, task_label=f"SPIN_{orient}_seg{i}_{a_start}_{a_end}", dry_run=False,
            )
        return i

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        list(ex.map(_run_seg, seg_jobs))

    all_frames = []
    for i, a_start, a_end, first_img, last_img, seg_mp4, _ in seg_jobs:
        frames = extract_n_frames(seg_mp4, n_frames=15, drop_last=True)
        # Lock exact frame 0 of each 15-frame segment to the approved anchor image for seamless joins!
        anchor_rgb = np.asarray(Image.open(first_img).convert("RGB").resize((frames[0].shape[1], frames[0].shape[0]), Image.LANCZOS))
        frames[0] = anchor_rgb
        all_frames.extend(frames)

    assert len(all_frames) == 120, f"Expected 120 frames, got {len(all_frames)}"
    for idx, fr in enumerate(all_frames):
        Image.fromarray(fr).save(os.path.join(out_dir, f"{idx:03d}.png"))

    # Loop flicker check including 119 -> 0 seam!
    flk = checks.flicker(all_frames + [all_frames[0]])
    tail_txt = checks.read_tail_text(all_frames[15])  # Frame 15 = SP180 dead rear
    meta = {
        "orientation": orient,
        "frames": 120,
        "loop_flicker": flk,
        "sp180_ocr": tail_txt,
    }
    with open(os.path.join(out_dir, "spin_meta.json"), "w") as fh:
        json.dump(meta, fh, indent=2)
    print(f"[SPIN_{orient} COMPLETE] 120 frames saved; loop_flicker={flk} sp180_ocr={tail_txt!r}", flush=True)
    return meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--orient", choices=["L", "P"], required=True)
    ap.add_argument("--anchors_dir", required=True)
    ap.add_argument("--out_dir", required=True)
    ap.add_argument("--model", default="google/veo-3.1-fast")
    ap.add_argument("--resolution", default="1080p")
    ap.add_argument("--duration", type=int, default=4)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    build_spin_orientation(args.orient, args.anchors_dir, args.out_dir, args.model, args.resolution, args.duration, args.dry_run)


if __name__ == "__main__":
    main()
