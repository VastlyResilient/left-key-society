"""
Task 9 — Parallel Anchor Still Orchestrator (`pipeline/run_anchors.py`).
Generates controlled stills via OpenRouter (`pipeline/gen_still.py`), strictly grounded in:
  - exact Blender HD control pass (`pipeline/work/passes/<id>_previz.png`)
  - approved master look anchor (`K0_L` for all L anchors; approved L twin for all P anchors per §5.2 #10)
  - Wilberto's exact roof-down listing photos (`pipeline/prompts.py` -> `car-bible.yaml` view_map)
Tracks every job through `pipeline/manifest.py`, runs automatic Task 7 checks,
and builds side-by-side contact sheets in `review/G3/`.
"""
import argparse
import concurrent.futures
import json
import os
import sys
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from pipeline import prompts as P
from pipeline import gen_still as GS
from pipeline.qa import checks as C

ANCHORS_DIR = os.path.join(ROOT, "pipeline", "work", "anchors")
PASSES_DIR = os.path.join(ROOT, "pipeline", "work", "passes")

L_ORDER = ["K0b", "K1", "K2", "SP135", "SP090", "SP045", "SP000", "SP315", "SP270", "SP225", "SP180"]
P_ORDER = ["K0", "K0b", "K1", "K2", "SP135", "SP090", "SP045", "SP000", "SP315", "SP270", "SP225", "SP180"]


def make_contact_sheet(items, out_path, cols=3, thumb_w=640):
    """Build labeled contact sheet from list of (label, img_path) tuples."""
    loaded = []
    for label, p in items:
        if os.path.exists(p):
            im = Image.open(p).convert("RGB")
            sc = thumb_w / im.width
            th = int(round(im.height * sc))
            im = im.resize((thumb_w, th), Image.LANCZOS)
            loaded.append((label, im))
    if not loaded:
        return None
    cell_w = thumb_w
    cell_h = max(im.height for _, im in loaded) + 34
    rows = (len(loaded) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell_w + (cols + 1) * 12, rows * cell_h + (rows + 1) * 12), (12, 14, 18))
    draw = ImageDraw.Draw(sheet)
    for idx, (label, im) in enumerate(loaded):
        r, c = divmod(idx, cols)
        x = 12 + c * (cell_w + 12)
        y = 12 + r * (cell_h + 12)
        sheet.paste(im, (x, y + 28))
        draw.text((x + 6, y + 6), label, fill=(244, 244, 242))
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    sheet.save(out_path, quality=92)
    return out_path


def build_anchor_refs_and_prompt(anchor_id, orientation, look_l_path=None, k1_path=None, l_twin_path=None):
    spec = P.build_prompt(anchor_id, orientation)
    control_previz = os.path.join(PASSES_DIR, f"{anchor_id}_{orientation}_previz.png")
    refs = []
    extra = ""

    if anchor_id == "K2" and k1_path and os.path.exists(k1_path):
        refs.append((f"Reference 1 — Approved {anchor_id.replace('K2','K1')}_{orientation} closed-door base frame (KEEP PIXEL-LOCKED OUTSIDE THE DRIVER DOOR!)", k1_path))
        refs.append((f"Reference 2 — Blender {anchor_id}_{orientation} open-door angle guide (65 deg outward swing; ignore proxy beltline bar and place white side mirror rigidly ON the open door)", control_previz))
        extra = (
            "STRICT PIXEL-LOCKED IN-PLACE EDIT OF REFERENCE 1: Keep camera, car body, front/rear wheels, single wide oval exhaust tip, background steel hangar walls, "
            "and wet concrete floor IDENTICAL to Reference 1 everywhere outside the driver door. Open ONLY the white driver door smoothly outward 65 degrees "
            "on its front A-pillar hinge: bolt the white door-mounted wing mirror squarely onto the forward upper white outer skin of the swung-open door "
            "(leaving the white front fender and A-pillar completely clean with zero mirror left on the body!), preserve the flush white exterior door handle on the trailing outer edge of the open door, "
            "keep ZERO horizontal bar across the open frameless convertible doorway, and cast a subtle warm courtesy glow across the Yachting Blue leather inner door card (with satin-silver BOSE trim), "
            "perforated Yachting Blue driver bucket seat, Yachting Blue steering wheel with satin-silver 3 spokes, brushed silver PDK console, and onto the wet dark concrete directly beneath the open sill.\n"
        )
    else:
        refs.append((f"Reference 1 — Blender exact camera angle, framing, and scale control render for {anchor_id}_{orientation} (LOCK THIS EXACT ANGLE, HORIZON, AND ORIENTATION!)", control_previz))
        if orientation == "P" and l_twin_path and os.path.exists(l_twin_path):
            refs.append((f"Reference 2 — Approved Landscape twin {anchor_id}_L (match exact paint, reflections, wheels, hangar steel walls, warm floodlight colour and wet concrete texture in a dedicated 9:16 portrait composition)", l_twin_path))
        elif look_l_path and os.path.exists(look_l_path):
            refs.append(("Reference 2 — Approved Master Look Anchor K0_L (match exact nocturnal airfield hangar steel walls, warm overhead floodlights, mist, wet concrete reflections, and glossy Solid White paint)", look_l_path))

    # Add up to 2 leading roof-down listing photos (plus photo-11 for SP180/SP135/SP225 rear emblem/clear lens clarity!)
    for n, p in zip(spec["ref_names"][:2], spec["refs"][:2]):
        refs.append((f"Wilberto real 2014 Porsche 911 Carrera Cabriolet listing photo ({n}) — match exact car details", p))
    if anchor_id in ("SP180", "SP135", "SP225"):
        p11 = os.path.join(ROOT, "production", "refs", "listing", "photo-11.jpg")
        if os.path.exists(p11) and all(x[1] != p11 for x in refs):
            refs.append(("Wilberto real rear detail photo-11.jpg (match exact clear LED tail lenses, two oval exhaust tips, horizontal slatted decklid, and crisp chrome PORSCHE / 911 Carrera badge spacing; keep roof STOWED DOWN and plate recess BLANK!)", p11))

    return extra + spec["prompt"], refs


def gen_one(anchor_id, orientation, model, out_path, look_l_path=None, k1_path=None, l_twin_path=None, task_label=None):
    aspect = "16:9" if orientation == "L" else "9:16"
    prompt, refs = build_anchor_refs_and_prompt(anchor_id, orientation, look_l_path, k1_path, l_twin_path)
    return GS.generate_still(
        model=model,
        prompt=prompt,
        ref_images=refs,
        out_path=out_path,
        aspect=aspect,
        image_size="2K",
        task_label=task_label or f"Task9 {anchor_id}_{orientation}",
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["k0_seeds", "batch_l", "batch_p", "single"], required=True)
    ap.add_argument("--model", default="openai/gpt-5.4-image-2")
    ap.add_argument("--k2-model", default="")
    ap.add_argument("--seeds", type=int, default=4)
    ap.add_argument("--anchor", default="")
    ap.add_argument("--orient", default="L")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()

    os.makedirs(ANCHORS_DIR, exist_ok=True)
    k2_model = args.k2_model or args.model

    if args.mode == "k0_seeds":
        seed_dir = os.path.join(ANCHORS_DIR, "k0_l_seeds")
        os.makedirs(seed_dir, exist_ok=True)
        out_items = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(args.workers, args.seeds)) as ex:
            futs = {}
            for s in range(1, args.seeds + 1):
                out_p = os.path.join(seed_dir, f"K0_L_seed{s:02d}.png")
                futs[ex.submit(gen_one, "K0", "L", args.model, out_p, None, None, None, f"Task9 K0_L seed {s:02d}")] = (f"seed{s:02d}", out_p)
            for f in concurrent.futures.as_completed(futs):
                lbl, out_p = futs[f]
                try:
                    r = f.result()
                    out_items.append((lbl, out_p))
                    print(f"[DONE] {lbl}: {out_p} ({r['elapsed_sec']}s, ${r['cost_usd']:.4f})", flush=True)
                except Exception as e:
                    print(f"[ERR] {lbl}: {e}", flush=True)
        out_items.sort()
        sheet = make_contact_sheet(out_items, os.path.join(ROOT, "review", "G3", "K0_L_candidates.jpg"), cols=2, thumb_w=800)
        print(f"Contact sheet: {sheet}")

    elif args.mode == "batch_l":
        k0_l = os.path.join(ANCHORS_DIR, "K0_L.png")
        assert os.path.exists(k0_l), "Approved K0_L.png required before batch_l!"
        # Stage 1: everything except K2 in parallel (K2 depends on K1!)
        stage1 = [a for a in L_ORDER if a != "K2"]
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {}
            for a in stage1:
                out_p = os.path.join(ANCHORS_DIR, f"{a}_L.png")
                if os.path.exists(out_p):
                    print(f"[SKIP] exists: {out_p}")
                    continue
                futs[ex.submit(gen_one, a, "L", args.model, out_p, k0_l)] = (a, out_p)
            for f in concurrent.futures.as_completed(futs):
                a, out_p = futs[f]
                try:
                    f.result()
                except Exception as e:
                    print(f"[ERR] {a}_L: {e}", flush=True)
        # Stage 2: K2_L as strict pixel-locked edit of K1_L!
        k1_l = os.path.join(ANCHORS_DIR, "K1_L.png")
        k2_l = os.path.join(ANCHORS_DIR, "K2_L.png")
        if os.path.exists(k1_l) and not os.path.exists(k2_l):
            gen_one("K2", "L", k2_model, k2_l, k0_l, k1_l)
        items = [(f"{a}_L", os.path.join(ANCHORS_DIR, f"{a}_L.png")) for a in ["K0"] + L_ORDER]
        make_contact_sheet(items, os.path.join(ROOT, "review", "G3", "anchors_L_sheet.jpg"), cols=3, thumb_w=640)

    elif args.mode == "batch_p":
        k0_l = os.path.join(ANCHORS_DIR, "K0_L.png")
        # Stage 1: all P except K2_P in parallel
        stage1 = [a for a in P_ORDER if a != "K2"]
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {}
            for a in stage1:
                out_p = os.path.join(ANCHORS_DIR, f"{a}_P.png")
                l_twin = os.path.join(ANCHORS_DIR, f"{a}_L.png")
                if os.path.exists(out_p):
                    print(f"[SKIP] exists: {out_p}")
                    continue
                futs[ex.submit(gen_one, a, "P", args.model, out_p, k0_l, None, l_twin)] = (a, out_p)
            for f in concurrent.futures.as_completed(futs):
                a, out_p = futs[f]
                try:
                    f.result()
                except Exception as e:
                    print(f"[ERR] {a}_P: {e}", flush=True)
        # Stage 2: K2_P as strict pixel-locked edit of K1_P!
        k1_p = os.path.join(ANCHORS_DIR, "K1_P.png")
        k2_p = os.path.join(ANCHORS_DIR, "K2_P.png")
        k2_l = os.path.join(ANCHORS_DIR, "K2_L.png")
        if os.path.exists(k1_p) and not os.path.exists(k2_p):
            gen_one("K2", "P", k2_model, k2_p, k0_l, k1_p, k2_l)
        items = [(f"{a}_P", os.path.join(ANCHORS_DIR, f"{a}_P.png")) for a in P_ORDER]
        make_contact_sheet(items, os.path.join(ROOT, "review", "G3", "anchors_P_sheet.jpg"), cols=4, thumb_w=420)

    elif args.mode == "single":
        a = args.anchor
        o = args.orient
        out_p = os.path.join(ANCHORS_DIR, f"{a}_{o}.png")
        k0_l = os.path.join(ANCHORS_DIR, "K0_L.png")
        k1_p = os.path.join(ANCHORS_DIR, f"K1_{o}.png") if a == "K2" else None
        l_twin = os.path.join(ANCHORS_DIR, f"{a}_L.png") if o == "P" else None
        gen_one(a, o, args.model, out_p, k0_l if os.path.exists(k0_l) else None, k1_p, l_twin)


if __name__ == "__main__":
    main()
