"""
Task 8, 11, 12 — First+Last Frame Controlled Video Clip Generator (`pipeline/gen_clip.py`).
Uses OpenRouter's live `/api/v1/videos` API supporting BOTH `first_frame` AND `last_frame`
(`google/veo-3.1-fast`, `google/veo-3.1`, `alibaba/wan-3.0-prime`, `bytedance/seedance-2.5`,
`minimax/hailuo-3`, `black-forest-labs/flux-3-video`).
Reads OPENROUTER_API_KEY at runtime from ~/.zilla/.env without ever printing or committing it.
Supports --dry-run and logs every spend entry (estimate + actual) into production/spend.md.
"""
import argparse
import base64
import datetime
import json
import mimetypes
import os
import pathlib
import ssl
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY_FILE = pathlib.Path.home() / ".zilla" / ".env"
SPEND_MD = os.path.join(ROOT, "production", "spend.md")
BASE = "https://openrouter.ai/api/v1"

EST_COST_PER_CLIP = {
    "google/veo-3.1-fast": 0.60,
    "google/veo-3.1": 1.40,
    "alibaba/wan-3.0-prime": 0.45,
    "bytedance/seedance-2.5": 0.55,
    "bytedance/seedance-2.0": 0.85,
    "minimax/hailuo-3": 0.70,
    "black-forest-labs/flux-3-video": 0.90,
    "xai:grok-imagine-video-1.5": 0.20,
    "xai:grok-imagine-video-1.5-lite": 0.12,
    "xai:grok-imagine-video": 0.20,
}


def _ssl_ctx():
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


def _get_env_key(key_name="OPENROUTER_API_KEY"):
    for line in KEY_FILE.read_text().splitlines():
        s = line.strip()
        if s.startswith(key_name):
            val = s.split("=", 1)[1].strip().strip("\"'")
            if val:
                return val
    raise RuntimeError(f"{key_name} missing in ~/.zilla/.env")


def _get_key():
    return _get_env_key("OPENROUTER_API_KEY")


def _xai_api(path, data=None):
    key = _get_env_key("XAI_API_KEY")
    req = urllib.request.Request(
        "https://api.x.ai/v1" + path,
        data=json.dumps(data).encode("utf-8") if data is not None else None,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "User-Agent": "left-key-society-pipeline/1.0",
        },
        method="POST" if data is not None else "GET",
    )
    with urllib.request.urlopen(req, timeout=90, context=_ssl_ctx()) as r:
        return json.load(r)


def _api(path, data=None):
    key = _get_key()
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(data).encode("utf-8") if data is not None else None,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST" if data is not None else "GET",
    )
    with urllib.request.urlopen(req, timeout=90, context=_ssl_ctx()) as r:
        return json.load(r)


def _encode_frame(path):
    mime = mimetypes.guess_type(path)[0] or "image/png"
    b64 = base64.b64encode(pathlib.Path(path).read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def append_spend_row(task_label, model, est_usd, actual_usd, status, notes):
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M")
    row = f"| {ts} | {task_label} | {model} | \\${est_usd:.4f} | \\${actual_usd:.4f} | {status} | {notes} |\n"
    with open(SPEND_MD, "a", encoding="utf-8") as fh:
        fh.write(row)


def generate_clip(
    model,
    prompt,
    first_frame,
    last_frame,
    out_path,
    duration=4,
    resolution="1080p",
    aspect="16:9",
    no_audio=True,
    task_label="clip",
    dry_run=False,
):
    est = EST_COST_PER_CLIP.get(model, 0.75)

    # Direct xAI Video API (`xai:grok-imagine-video-1.5` -> POST https://api.x.ai/v1/videos/generations)
    if model.startswith("xai:"):
        xai_model = model.split(":", 1)[1]
        # xAI reference-to-video (image + last_frame) requires 720p; text-only supports 1080p
        xai_res = "720p" if (first_frame or last_frame) and resolution == "1080p" else resolution
        xai_payload = {
            "model": xai_model,
            "prompt": prompt,
            "duration": int(duration),
            "resolution": xai_res,
            "aspect_ratio": aspect,
        }
        if first_frame:
            xai_payload["image"] = {"url": _encode_frame(first_frame)}
        if last_frame:
            xai_payload["last_frame"] = {"url": _encode_frame(last_frame)}
        if dry_run:
            shown = json.loads(json.dumps(xai_payload))
            for k in ("image", "last_frame"):
                if k in shown:
                    shown[k]["url"] = shown[k]["url"][:36] + f"...<{len(shown[k]['url'])} chars>"
            shown["est_usd"] = est
            print("DRY RUN (xai clip) — not submitted, no spend:")
            print(json.dumps(shown, indent=2))
            return {"dry_run": True, "est_usd": est}

        t0 = time.time()
        job = _xai_api("/videos/generations", xai_payload)
        req_id = job.get("request_id") or job.get("id")
        print(f"[gen_clip xAI] submitted {task_label} -> {xai_model} request_id={req_id}", flush=True)
        while True:
            st = _xai_api(f"/videos/{req_id}")
            status = str(st.get("status", "")).lower()
            vid_obj = st.get("video") or {}
            if status in ("done", "completed", "succeeded") or vid_obj.get("url"):
                break
            if status in ("failed", "cancelled", "expired", "error"):
                append_spend_row(task_label, model, est, 0.0, status, f"xai req={req_id}")
                raise RuntimeError(f"xAI video job {req_id} failed: {json.dumps(st)[:500]}")
            print(f"  [{task_label} xAI] status={status or 'pending'} ({time.time()-t0:.0f}s)...", flush=True)
            time.sleep(10)

        elapsed = round(time.time() - t0, 2)
        vid_url = (st.get("video") or {}).get("url") or st.get("url")
        if not vid_url:
            raise RuntimeError(f"xAI video done but missing URL: {json.dumps(st)[:500]}")
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        req = urllib.request.Request(vid_url, headers={"User-Agent": "left-key-society-pipeline/1.0"})
        with urllib.request.urlopen(req, timeout=300, context=_ssl_ctx()) as r, open(out_path, "wb") as f:
            f.write(r.read())
        size_mb = os.path.getsize(out_path) / (1024 * 1024)
        # xAI grok-imagine-video pricing is ~$0.05/sec -> ~$0.20 for 4s 1080p
        actual_cost = round(0.05 * int(duration), 4)
        append_spend_row(task_label, model, est, actual_cost, "generated", f"xai_req={req_id} {duration}s {resolution} {aspect} ({size_mb:.2f}MB, {elapsed}s)")
        print(f"[gen_clip xAI OK] {out_path} ({size_mb:.2f} MB) est_cost=${actual_cost:.4f} in {elapsed}s", flush=True)
        return {
            "out_path": out_path,
            "job_id": req_id,
            "cost_usd": actual_cost,
            "elapsed_sec": elapsed,
            "size_mb": round(size_mb, 2),
        }

    payload = {
        "model": model,
        "prompt": prompt,
        "duration": int(duration),
        "resolution": resolution,
        "aspect_ratio": aspect,
    }
    if no_audio:
        payload["generate_audio"] = False
    frames = []
    if first_frame:
        frames.append({
            "type": "image_url",
            "image_url": {"url": _encode_frame(first_frame)},
            "frame_type": "first_frame",
        })
    if last_frame:
        frames.append({
            "type": "image_url",
            "image_url": {"url": _encode_frame(last_frame)},
            "frame_type": "last_frame",
        })
    if frames:
        payload["frame_images"] = frames

    if dry_run:
        shown = json.loads(json.dumps(payload))
        for fi in shown.get("frame_images", []):
            fi["image_url"]["url"] = fi["image_url"]["url"][:36] + f"...<{len(fi['image_url']['url'])} chars>"
        shown["est_usd"] = est
        print("DRY RUN (clip) — not submitted, no spend:")
        print(json.dumps(shown, indent=2))
        return {"dry_run": True, "est_usd": est}

    t0 = time.time()
    job = _api("/videos", payload)
    job_id = job["id"]
    print(f"[gen_clip] submitted {task_label} -> {model} job_id={job_id} status={job.get('status')}", flush=True)

    while True:
        st = _api(f"/videos/{job_id}")
        status = st.get("status")
        if status == "completed":
            break
        if status in ("failed", "cancelled", "expired"):
            cost = float((st.get("usage") or {}).get("cost") or 0.0)
            append_spend_row(task_label, model, est, cost, status, f"job={job_id}")
            raise RuntimeError(f"Video job {job_id} ended with status={status}: {json.dumps(st)[:500]}")
        print(f"  [{task_label}] status={status} ({time.time()-t0:.0f}s)...", flush=True)
        time.sleep(15)

    elapsed = round(time.time() - t0, 2)
    cost = float((st.get("usage") or {}).get("cost") or est)
    url = st["unsigned_urls"][0]
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {_get_key()}"})
    with urllib.request.urlopen(req, timeout=300, context=_ssl_ctx()) as r, open(out_path, "wb") as f:
        f.write(r.read())
    size_mb = os.path.getsize(out_path) / (1024 * 1024)
    append_spend_row(task_label, model, est, cost, "generated", f"job={job_id} {duration}s {resolution} {aspect} ({size_mb:.2f}MB, {elapsed}s)")
    print(f"[gen_clip OK] {out_path} ({size_mb:.2f} MB) cost=${cost:.4f} in {elapsed}s", flush=True)
    return {
        "out_path": out_path,
        "job_id": job_id,
        "cost_usd": cost,
        "elapsed_sec": elapsed,
        "size_mb": round(size_mb, 2),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--first-frame", required=True)
    ap.add_argument("--last-frame", default="")
    ap.add_argument("--duration", type=int, default=4)
    ap.add_argument("--resolution", default="1080p")
    ap.add_argument("--aspect", default="16:9")
    ap.add_argument("--out", required=True)
    ap.add_argument("--task", default="clip")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    generate_clip(
        args.model, args.prompt, args.first_frame, args.last_frame or None,
        args.out, args.duration, args.resolution, args.aspect, True, args.task, args.dry_run
    )


if __name__ == "__main__":
    main()
