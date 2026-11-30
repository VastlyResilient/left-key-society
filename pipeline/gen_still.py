"""
Task 8–10 — Multi-Reference Controlled Still Generator (`pipeline/gen_still.py`).
Calls OpenRouter image-generation models (`google/gemini-3-pro-image`, `google/gemini-3.1-flash-image`,
`openai/gpt-5.4-image-2`) conditioned on:
  - exact Blender control/previz pass (locks camera, silhouette, framing & lighting layout)
  - Wilberto's exact roof-down listing reference photos (from car-bible.yaml view_map)
  - optional approved K0_L look reference / landscape twin (for portrait anchors per §5.2 #10)
Reads OPENROUTER_API_KEY at runtime from ~/.zilla/.env without ever printing or committing it.
Logs every spend entry (estimate + actual) into production/spend.md.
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
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY_FILE = pathlib.Path.home() / ".zilla" / ".env"
SPEND_MD = os.path.join(ROOT, "production", "spend.md")
BASE_URL = "https://openrouter.ai/api/v1/chat/completions"

EST_COST_PER_IMAGE = {
    "google/gemini-3-pro-image": 0.14,
    "google/gemini-3.1-flash-image": 0.40,
    "openai/gpt-5.4-image-2": 0.32,
    "openai:gpt-image-2": 0.17,
    "openai:gpt-image-2.6-sunburst": 0.17,
    "openai:gpt-image-1.5": 0.12,
    "xai:grok-imagine-image-2.0": 0.07,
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


def _multipart_body(fields, files):
    """Build multipart/form-data bytes for OpenAI /v1/images/edits without external deps."""
    import uuid
    boundary = f"----LKSBoundary{uuid.uuid4().hex}"
    chunks = []
    for k, v in fields:
        chunks.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode("utf-8"))
    for field_name, filename, content_type, data in files:
        hdr = (
            f"--{boundary}\r\n"
            f"Content-Disposition: form-data; name=\"{field_name}\"; filename=\"{filename}\"\r\n"
            f"Content-Type: {content_type}\r\n\r\n"
        ).encode("utf-8")
        chunks.append(hdr + data + b"\r\n")
    chunks.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def _img_to_data_url(path, max_dim=1440):
    im = Image.open(path).convert("RGB")
    if max(im.size) > max_dim:
        sc = max_dim / max(im.size)
        im = im.resize((int(round(im.width * sc)), int(round(im.height * sc))), Image.LANCZOS)
    import io
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=92)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def append_spend_row(task_label, model, est_usd, actual_usd, status, notes):
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M")
    row = f"| {ts} | {task_label} | {model} | \\${est_usd:.4f} | \\${actual_usd:.4f} | {status} | {notes} |\n"
    with open(SPEND_MD, "a", encoding="utf-8") as fh:
        fh.write(row)


def generate_still(
    model,
    prompt,
    ref_images,
    out_path,
    aspect="16:9",
    image_size="2K",
    task_label="still",
    dry_run=False,
):
    est = EST_COST_PER_IMAGE.get(model, 0.17)

    # Direct xAI Images Edits API (`xai:grok-imagine-image-2.0` -> POST https://api.x.ai/v1/images/edits)
    if model.startswith("xai:"):
        import io
        import urllib.error
        xai_model = model.split(":", 1)[1]
        valid_refs = [(lbl, p) for lbl, p in ref_images if p and os.path.exists(p)][:5]
        ref_legend = "\n".join(f"Reference {idx+1} (<IMAGE_{idx}>): {lbl}" for idx, (lbl, _) in enumerate(valid_refs))
        full_prompt = (f"REFERENCE IMAGES:\n{ref_legend}\n\n" + prompt) if ref_legend else prompt
        xai_payload = {
            "model": xai_model,
            "prompt": full_prompt,
            "aspect_ratio": aspect,
            "resolution": "2k" if str(image_size).lower() == "2k" else "1k",
            "response_format": "b64_json",
        }
        if len(valid_refs) == 1:
            xai_payload["image"] = {"url": _img_to_data_url(valid_refs[0][1]), "type": "image_url"}
        elif len(valid_refs) > 1:
            xai_payload["images"] = [{"url": _img_to_data_url(p), "type": "image_url"} for _, p in valid_refs]

        if dry_run:
            summary = {
                "provider": "xai-direct",
                "model": xai_model,
                "aspect_ratio": aspect,
                "resolution": xai_payload["resolution"],
                "num_ref_images": len(valid_refs),
                "est_usd": est,
                "out_path": out_path,
            }
            print("DRY RUN (xai still) — not submitted, no spend:")
            print(json.dumps(summary, indent=2))
            return {"dry_run": True, "est_usd": est}

        t0 = time.time()
        key = _get_env_key("XAI_API_KEY")
        data = None
        for attempt in range(4):
            req = urllib.request.Request(
                "https://api.x.ai/v1/images/edits" if valid_refs else "https://api.x.ai/v1/images/generations",
                data=json.dumps(xai_payload).encode("utf-8"),
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json",
                    "User-Agent": "left-key-society-pipeline/1.0",
                },
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=240, context=_ssl_ctx()) as resp:
                    data = json.load(resp)
                break
            except urllib.error.HTTPError as he:
                body_err = he.read().decode("utf-8", "ignore")
                if he.code in (429, 500, 502, 503) and attempt < 3:
                    wait_s = 15 * (attempt + 1)
                    print(f"[gen_still xAI] HTTP {he.code} on {task_label}, retrying in {wait_s}s: {body_err[:200]}", flush=True)
                    time.sleep(wait_s)
                    continue
                raise RuntimeError(f"xAI image HTTP {he.code}: {body_err[:400]}")

        elapsed = round(time.time() - t0, 2)
        item = (data.get("data") or [{}])[0]
        if item.get("b64_json"):
            raw = base64.b64decode(item["b64_json"])
        elif item.get("url"):
            req2 = urllib.request.Request(item["url"], headers={"User-Agent": "left-key-society-pipeline/1.0"})
            with urllib.request.urlopen(req2, timeout=120, context=_ssl_ctx()) as r2:
                raw = r2.read()
        else:
            raise RuntimeError(f"xAI returned no image: {json.dumps(data)[:500]}")

        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        im = Image.open(io.BytesIO(raw)).convert("RGB")
        im.save(out_path, format="PNG")
        append_spend_row(task_label, model, est, est, "generated", f"xai_direct {im.size[0]}x{im.size[1]} {elapsed}s")
        print(f"[gen_still xAI OK] {out_path} ({im.size[0]}x{im.size[1]}) est=${est:.4f} in {elapsed}s", flush=True)
        return {
            "out_path": out_path,
            "width": im.size[0],
            "height": im.size[1],
            "elapsed_sec": elapsed,
            "cost_usd": est,
            "id": data.get("created", "xai"),
        }

    # Direct OpenAI Images Edits API (`openai:gpt-image-2` -> POST https://api.openai.com/v1/images/edits)
    if model.startswith("openai:"):
        import io
        oa_model = model.split(":", 1)[1]
        size_map = {
            "16:9": "2048x1152" if image_size == "2K" else "1536x864",
            "9:16": "1152x2048" if image_size == "2K" else "864x1536",
            "1:1": "2048x2048" if image_size == "2K" else "1024x1024",
        }
        oa_size = size_map.get(aspect, "2048x1152")
        valid_refs = [(lbl, p) for lbl, p in ref_images if p and os.path.exists(p)]
        ref_legend = "\n".join(f"Image {idx+1}: {lbl}" for idx, (lbl, _) in enumerate(valid_refs))
        full_prompt = (f"REFERENCE IMAGES LEGEND:\n{ref_legend}\n\n" + prompt) if ref_legend else prompt

        if dry_run:
            summary = {
                "provider": "openai-direct",
                "model": oa_model,
                "size": oa_size,
                "num_ref_images": len(valid_refs),
                "est_usd": est,
                "out_path": out_path,
            }
            print("DRY RUN (openai still) — not submitted, no spend:")
            print(json.dumps(summary, indent=2))
            return {"dry_run": True, "est_usd": est}

        t0 = time.time()
        key = _get_env_key("OPENAI_API_KEY")
        files = []
        for idx, (_, p) in enumerate(valid_refs):
            im = Image.open(p).convert("RGB")
            if max(im.size) > 1440:
                sc = 1440 / max(im.size)
                im = im.resize((int(round(im.width * sc)), int(round(im.height * sc))), Image.LANCZOS)
            buf = io.BytesIO()
            im.save(buf, format="JPEG", quality=92)
            files.append(("image[]", f"ref_{idx+1}.jpg", "image/jpeg", buf.getvalue()))

        fields = [
            ("model", oa_model),
            ("prompt", full_prompt),
            ("size", oa_size),
            ("quality", "high"),
            ("output_format", "png"),
        ]
        body, ctype = _multipart_body(fields, files)
        import urllib.error
        data = None
        for attempt in range(5):
            req = urllib.request.Request(
                "https://api.openai.com/v1/images/edits",
                data=body,
                headers={"Authorization": f"Bearer {key}", "Content-Type": ctype},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=240, context=_ssl_ctx()) as resp:
                    data = json.load(resp)
                break
            except urllib.error.HTTPError as he:
                if he.code in (429, 500, 502, 503) and attempt < 4:
                    wait_s = 25 * (attempt + 1)
                    print(f"[gen_still OpenAI] HTTP {he.code} on {task_label}, retrying in {wait_s}s (attempt {attempt+1}/5)...", flush=True)
                    time.sleep(wait_s)
                    continue
                raise

        elapsed = round(time.time() - t0, 2)
        item = (data.get("data") or [{}])[0]
        if item.get("b64_json"):
            raw = base64.b64decode(item["b64_json"])
        elif item.get("url"):
            with urllib.request.urlopen(item["url"], timeout=120, context=_ssl_ctx()) as r2:
                raw = r2.read()
        else:
            raise RuntimeError(f"OpenAI returned no image: {json.dumps(data)[:500]}")

        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        im = Image.open(io.BytesIO(raw)).convert("RGB")
        im.save(out_path, format="PNG")
        append_spend_row(task_label, model, est, est, "generated", f"openai_direct {im.size[0]}x{im.size[1]} {elapsed}s")
        print(f"[gen_still OpenAI OK] {out_path} ({im.size[0]}x{im.size[1]}) est=${est:.4f} in {elapsed}s", flush=True)
        return {
            "out_path": out_path,
            "width": im.size[0],
            "height": im.size[1],
            "elapsed_sec": elapsed,
            "cost_usd": est,
            "id": data.get("created", "openai"),
        }

    content = []
    for label, p in ref_images:
        if p and os.path.exists(p):
            content.append({"type": "text", "text": f"[Reference image — {label}]"})
            content.append({"type": "image_url", "image_url": {"url": _img_to_data_url(p)}})
    content.append({"type": "text", "text": prompt})

    payload = {
        "model": model,
        "modalities": ["image", "text"],
        "messages": [{"role": "user", "content": content}],
        "image_config": {
            "aspect_ratio": aspect,
            "image_size": image_size,
        },
    }

    if dry_run:
        summary = {
            "model": model,
            "aspect_ratio": aspect,
            "image_size": image_size,
            "num_ref_images": sum(1 for _, p in ref_images if p and os.path.exists(p)),
            "est_usd": est,
            "out_path": out_path,
        }
        print("DRY RUN (still) — not submitted, no spend:")
        print(json.dumps(summary, indent=2))
        return {"dry_run": True, "est_usd": est}

    t0 = time.time()
    key = _get_key()
    req = urllib.request.Request(
        BASE_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://leftkeysociety.local",
            "X-Title": "Left Key Society 911 Production",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=180, context=_ssl_ctx()) as resp:
        data = json.load(resp)

    elapsed = round(time.time() - t0, 2)
    usage = data.get("usage") or {}
    actual_cost = float(usage.get("cost") or est)
    gen_id = data.get("id", "unknown")

    # Extract image data URL from OpenRouter chat response
    img_url = None
    msg = (data.get("choices") or [{}])[0].get("message") or {}
    for im_item in msg.get("images") or []:
        u = (im_item.get("image_url") or {}).get("url") or im_item.get("url")
        if u:
            img_url = u
            break
    if img_url is None and isinstance(msg.get("content"), list):
        for part in msg["content"]:
            if isinstance(part, dict) and part.get("type") == "image_url":
                img_url = (part.get("image_url") or {}).get("url")
                if img_url:
                    break
    if not img_url:
        append_spend_row(task_label, model, est, actual_cost, "error_no_image", f"id={gen_id} ({elapsed}s)")
        raise RuntimeError(f"No image returned by {model}: {json.dumps(data)[:600]}")

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    if img_url.startswith("data:"):
        raw = base64.b64decode(img_url.split(",", 1)[1])
    else:
        with urllib.request.urlopen(img_url, timeout=120, context=_ssl_ctx()) as r2:
            raw = r2.read()

    # Decode and save cleanly as lossless PNG
    import io
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    im.save(out_path, format="PNG")
    append_spend_row(task_label, model, est, actual_cost, "generated", f"id={gen_id} {im.size[0]}x{im.size[1]} {elapsed}s")
    print(f"[gen_still OK] {out_path} ({im.size[0]}x{im.size[1]}) cost=${actual_cost:.4f} in {elapsed}s", flush=True)
    return {
        "out_path": out_path,
        "width": im.size[0],
        "height": im.size[1],
        "elapsed_sec": elapsed,
        "cost_usd": actual_cost,
        "id": gen_id,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="google/gemini-3-pro-image")
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--ref", action="append", default=[], help="label=path pair")
    ap.add_argument("--out", required=True)
    ap.add_argument("--aspect", default="16:9")
    ap.add_argument("--size", default="2K")
    ap.add_argument("--task", default="still")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    refs = []
    for item in args.ref:
        if "=" in item:
            lbl, p = item.split("=", 1)
            refs.append((lbl, p))
        else:
            refs.append((os.path.basename(item), item))
    generate_still(args.model, args.prompt, refs, args.out, args.aspect, args.size, args.task, args.dry_run)


if __name__ == "__main__":
    main()
