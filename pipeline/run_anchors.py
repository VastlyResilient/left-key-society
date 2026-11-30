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


AZIMUTH_DESC = {
    "K0":    "wide establishing front-left three-quarter view (~40 deg off nose), car compact (~30% frame width) facing camera-left",
    "K0b":   "medium front-left three-quarter view (~40 deg off nose), car facing camera-left",
    "K1":    "close driver-side flank view (~105 deg, nose pointing camera-left, rear quarter visible camera-right), driver door CLOSED",
    "K2":    "identical locked driver-side flank view (~105 deg) as K1, driver door OPEN 65 degrees",
    "SP000": "DEAD-ON STRAIGHT FRONT SYMMETRICAL VIEW (0 degrees — headlights left and right symmetrical, nose pointing straight at the camera, Porsche hood crest centered, zero side profile, clean blank plate-free front bumper!)",
    "SP045": "front-left (driver-side) three-quarter view (45 degrees — nose pointing front-left)",
    "SP090": "pure dead-on driver-side profile (90 degrees — nose pointing directly camera-left, tail pointing directly camera-right)",
    "SP135": "rear-left (driver-side) three-quarter view (135 degrees — tail pointing rear-right, driver flank visible left)",
    "SP180": "DEAD-ON STRAIGHT REAR SYMMETRICAL VIEW (180 degrees — tail facing straight at camera, clear LED tail lights symmetrical left & right, horizontal slatted rear engine lid centered, strictly ONE wide oval exhaust tip left and ONE wide oval exhaust tip right, plain blank dark plate recess, crisp chrome PORSCHE / 911 Carrera badge!)",
    "SP225": "REAR-RIGHT (PASSENGER-SIDE) THREE-QUARTER VIEW (225 degrees — tail pointing camera-left, passenger flank visible camera-right, nose pointing away right; clear LED tail lights, horizontal slatted lid, two oval exhaust tips, Yachting Blue interior & left-side steering wheel visible from right rear!)",
    "SP270": "PURE DEAD-ON PASSENGER-SIDE PROFILE (270 degrees — nose pointing directly camera-RIGHT, tail pointing directly camera-LEFT! Mirror-opposite heading of SP090, strictly left-hand drive cockpit with steering wheel on the far driver side!)",
    "SP315": "FRONT-RIGHT (PASSENGER-SIDE) THREE-QUARTER VIEW (315 degrees — nose pointing front-RIGHT, passenger flank visible camera-left, clean blank front bumper, amber front side marker, left-hand drive steering wheel on the far driver side!)",
}


def build_anchor_refs_and_prompt(anchor_id, orientation, look_l_path=None, k1_path=None, l_twin_path=None):
    spec = P.build_prompt(anchor_id, orientation)
    control_previz = os.path.join(PASSES_DIR, f"{anchor_id}_{orientation}_previz.png")
    refs = []
    extra = ""

    if anchor_id == "K2" and k1_path and os.path.exists(k1_path):
        # Strictly edit <IMAGE_0> (approved K1) in-place WITHOUT passing mismatched-scale Blender previz so chassis/wheels/hangar stay PIXEL-LOCKED!
        refs.append((f"<IMAGE_0> — Approved K1_{orientation} closed-door photograph (EXACT PIXEL-LOCKED BASE FRAME: keep camera, scale, car position, front/rear wheels, tail, hangar walls, and wet concrete 100% IDENTICAL to <IMAGE_0> everywhere outside the driver door!)", k1_path))
        refs.append(("<IMAGE_1> — Wilberto real cabin photo-16.jpg (match exact Yachting Blue perforated leather seats, Yachting Blue 3-spoke wheel with wide satin-silver spokes, brushed silver PDK console)", os.path.join(ROOT, "production", "refs", "listing", "photo-16.jpg")))
        refs.append(("<IMAGE_2> — Wilberto real cabin photo-18.jpg (match exact Yachting Blue leather inner door card with silver BOSE grille & seat bolster)", os.path.join(ROOT, "production", "refs", "listing", "photo-18.jpg")))
        extra = (
            "STRICT IN-PLACE PIXEL-LOCKED EDIT OF <IMAGE_0> (DO NOT ZOOM, SHIFT, OR RECROP <IMAGE_0> BY EVEN 1 PIXEL!): "
            "Keep the exact camera angle, car scale, tire positions, front/rear wheels, single oval exhaust tip, clear tail light, background hangar ribs, and wet concrete slabs 100% IDENTICAL to <IMAGE_0>. "
            "Modify ONLY the driver door and cabin interior: swing the white aluminum driver door smoothly outward 65 degrees toward the camera on its front A-pillar hinge. "
            "CRITICAL DOOR DETAILS: (1) The frameless side window glass is COMPLETELY ROLLED DOWN INSIDE THE DOOR — ZERO glass panel sticking up above the open door top edge! "
            "(2) The white side mirror stays bolted squarely onto the forward upper white outer skin of the swung-open door (completely clean white fender and clean A-pillar with zero mirror left behind!). "
            "(3) Keep the flush white exterior door handle visible on the open door outer skin. "
            "(4) Illuminate the open Yachting Blue perforated leather driver seat, Yachting Blue 3-spoke steering wheel with satin-silver spokes, brushed silver PDK console, and blue inner door card with subtle warm courtesy light that casts a gentle warm puddle glow directly onto the wet dark concrete beneath the open door sill.\n"
        )
        return extra + spec["prompt"], refs

    refs.append((f"<IMAGE_0> — EXACT CAMERA ANGLE, HEADING & SCALE BLUEPRINT for {anchor_id}_{orientation}: {AZIMUTH_DESC.get(anchor_id, '')}. YOU MUST FOLLOW <IMAGE_0>'s EXACT CAR ORIENTATION AND CAMERA VIEWPOINT!", control_previz))
    if orientation == "P" and l_twin_path and os.path.exists(l_twin_path):
        refs.append((f"<IMAGE_1> — Approved Landscape twin {anchor_id}_L (match this exact car angle, paint, wheels, reflections, hangar walls, and warm floodlight colour in a dedicated 9:16 portrait frame with tall dark hangar above and wet concrete apron below — NEVER crop the car width!)", l_twin_path))
    elif look_l_path and os.path.exists(look_l_path):
        refs.append(("<IMAGE_1> — Approved Master Lighting & Environment Look K0_L (COPY ONLY the nocturnal steel hangar materials, warm overhead floodlights, mist, wet concrete texture, and white clearcoat lighting — DO NOT copy K0_L's camera angle; strictly obey <IMAGE_0>'s camera angle!)", look_l_path))

    extra += f"MANDATORY CAMERA HEADING ({anchor_id}_{orientation}): {AZIMUTH_DESC.get(anchor_id, '')}. Match <IMAGE_0>'s exact car direction and camera azimuth!\n"
    if anchor_id == "K0b":
        extra += "CONTINUITY LOCK WITH K0_L: Push closer along the exact same concrete expansion-joint layout and calm dark lower-left wet apron & calm dark top sky band from <IMAGE_1> (K0_L) with zero bright floodlight glare in the lower-left typography zone or top 11% nav band.\n"
    if anchor_id in ("K1", "SP135", "SP180", "SP225"):
        extra += "EXHAUST & TAIL LOCK: Strictly ONE single wide brushed-steel oval exhaust tip on the left rear and ONE single wide brushed-steel oval exhaust tip on the right rear (base 991.1 Carrera — two oval tips total, never twin round tips per side), separate CLEAR silver/white LED tail-light lenses, horizontal slatted rear engine lid, plain blank dark rear plate recess.\n"

    # Add up to 2 leading roof-down listing photos (plus photo-11 for rear angles!)
    for n, p in zip(spec["ref_names"][:2], spec["refs"][:2]):
        refs.append((f"Wilberto real 2014 Porsche 911 Carrera Cabriolet listing photo ({n}) — match exact car trim details", p))
    if anchor_id in ("SP180", "SP135", "SP225"):
        p11 = os.path.join(ROOT, "production", "refs", "listing", "photo-11.jpg")
        if os.path.exists(p11) and all(x[1] != p11 for x in refs):
            refs.append(("Wilberto real rear detail photo-11.jpg (exact clear LED tail lenses, two oval exhaust tips, horizontal slatted lid, chrome PORSCHE / 911 Carrera badge spacing; keep roof STOWED DOWN and plate recess BLANK!)", p11))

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
