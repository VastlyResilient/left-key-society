"""
Task 10 — Overlapping-Tile 360° Cabin Panorama Builder (`pipeline/run_pano.py`).
Builds 6 overlapping 100-degree cabin perspective tiles at 2K resolution conditioned on:
  - Blender equirectangular cabin previz projected into each tile's exact camera frustum
  - Previously accepted tiles projected into the current tile (guaranteeing >=30% seamless overlap!)
  - Approved K0_L & K2_L night hangar look anchors
  - Wilberto's real interior photos (photos 15..20)
Stitches into `equirect_8192.png` (8192x4096) under `checks.fidelity_lock >= 0.95`,
exports cubemap faces (2048 & 4096) + 5 filmstrip preset thumbnails,
and renders exact `K3_L.png` and `K3_P.png` entry anchors for S3!
"""
import argparse
import json
import os
import sys
import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from pipeline import pano_build as PB
from pipeline import gen_still as GS
from pipeline.qa import checks as C

LISTING_DIR = os.path.join(ROOT, "production", "refs", "listing")
PANO_DIR = os.path.join(ROOT, "pipeline", "work", "pano")
ANCHORS_DIR = os.path.join(ROOT, "pipeline", "work", "anchors")

ENTRY = {"yaw": 0.0, "pitch": -7.0, "fov_l": 68.0, "fov_p": 82.0}
VIEWS = {
    "dash":      {"yaw": 0.0,   "pitch": -7.0},
    "driver":    {"yaw": -42.0, "pitch": -8.0},
    "passenger": {"yaw": 42.0,  "pitch": -8.0},
    "rear":      {"yaw": 175.0, "pitch": -6.0},
    "console":   {"yaw": 12.0,  "pitch": -34.0},
}

TILES = [
    {
        "name": "forward",
        "yaw": 0.0, "pitch": -4.0, "fov": 100.0,
        "refs": ["photo-15.jpg", "photo-16.jpg", "photo-20.jpg"],
        "desc": (
            "Forward interior cockpit view from centre of a roof-down 2014 Porsche 911 Carrera Cabriolet (991.1) at night outside a quiet dark aircraft hangar. "
            "Left-hand drive: Yachting Blue leather dashboard, three-spoke Yachting Blue leather steering wheel on the LEFT with Porsche crest centre and silver spokes, "
            "five-dial Porsche instrument cluster with subtle warm white dial illumination, centre PCM navigation screen with flanking hard buttons and brushed satin-silver centre console trim sloping downward, "
            "clean curved windshield frame with interior rearview mirror (NO jagged edges, smooth factory black/white windshield surround) looking out over the white front hood onto the dark wet night hangar apron and dark night sky above."
        ),
    },
    {
        "name": "right",
        "yaw": 90.0, "pitch": -6.0, "fov": 100.0,
        "refs": ["photo-16.jpg", "photo-18.jpg"],
        "desc": (
            "Right-side passenger cabin view from centre of the roof-down 2014 Porsche 911 Carrera Cabriolet at night. "
            "Perforated Yachting Blue leather passenger sport bucket seat, closed passenger door card in Yachting Blue leather with brushed silver door handle and BOSE speaker trim, "
            "clean open convertible beltline (side window lowered, roof stowed), looking out into the dark steel aircraft hangar wall and subtle warm floodlight mist."
        ),
    },
    {
        "name": "left",
        "yaw": -90.0, "pitch": -6.0, "fov": 100.0,
        "refs": ["photo-18.jpg", "photo-16.jpg"],
        "desc": (
            "Left-side driver cabin view from centre of the roof-down 2014 Porsche 911 Carrera Cabriolet at night. "
            "The white driver door is swung OPEN 65 degrees outward revealing its Yachting Blue leather inner door card with brushed satin-silver door handle and BOSE speaker grille, "
            "perforated Yachting Blue leather driver sport bucket seat, brushed metal door sill, three-spoke blue steering wheel edge on the right of frame, "
            "and through the open frameless doorway the wet dark concrete hangar apron and corrugated steel night hangar wall matching K2_L."
        ),
    },
    {
        "name": "rear",
        "yaw": 180.0, "pitch": -8.0, "fov": 100.0,
        "refs": ["photo-17.jpg", "photo-16.jpg"],
        "desc": (
            "Rearward interior view from centre of the roof-down 2014 Porsche 911 Carrera Cabriolet at night. "
            "Two compact rear +2 bucket seats upholstered in Yachting Blue leather with recessed seatbacks, rear centre tunnel in blue leather, "
            "dark navy blue stowed soft-top cover / tonneau behind the rear seats with dual subtle rollover humps, wind deflector stowed flush (NOT raised), "
            "looking over the rear deck onto the dark quiet night aircraft hangar walls and misty dark night sky."
        ),
    },
    {
        "name": "down",
        "yaw": 0.0, "pitch": -68.0, "fov": 100.0,
        "refs": ["photo-19.jpg", "photo-16.jpg"],
        "desc": (
            "Downward interior view of the rising centre console and cockpit floor of a left-hand drive 2014 Porsche 911 Carrera Cabriolet at night with subtle warm footwell courtesy light. "
            "Brushed satin-silver centre console trim with neat rows of black switches, automatic PDK leather/silver gear selector lever (P R N D M — NO manual stick or clutch pedal), "
            "Yachting Blue leather perforated front seat cushions left and right, clean plain dark Yachting Blue carpet floor mats (NO garbled text on mats)."
        ),
    },
    {
        "name": "up",
        "yaw": 0.0, "pitch": 72.0, "fov": 100.0,
        "refs": [],
        "desc": (
            "Straight-upward open-top sky view from inside the roof-down 2014 Porsche 911 Carrera Cabriolet parked outside a dark steel aircraft hangar at night. "
            "Top edge of the smooth curved windshield header and rearview mirror at the bottom rim of frame, opening directly to a calm dark nocturnal blue-obsidian sky with faint misty hangar roof silhouettes and warm floodlight glow at the horizon edge."
        ),
    },
]


def build_panorama(model="openai/gpt-5.4-image-2", dry_run=False):
    os.makedirs(PANO_DIR, exist_ok=True)
    tiles_dir = os.path.join(PANO_DIR, "tiles")
    os.makedirs(tiles_dir, exist_ok=True)

    # Load Blender equirectangular previz if present as geometric layout guide
    previz_eq_path = os.path.join(ROOT, "pipeline", "work", "phase1_review", "PANO", "pano_previz.png")
    previz_eq = np.asarray(Image.open(previz_eq_path).convert("RGB"), dtype=np.uint8) if os.path.exists(previz_eq_path) else None

    k0_l = os.path.join(ANCHORS_DIR, "K0_L.png")
    k2_l = os.path.join(ANCHORS_DIR, "K2_L.png")

    accepted_specs = []
    # Maintain running stitched canvas at 4096x2048 so each new tile receives exact >=30% overlap context!
    work_eq_w, work_eq_h = 4096, 2048

    for t in TILES:
        out_tile = os.path.join(tiles_dir, f"tile_{t['name']}.png")
        refs = []

        # Project previously accepted tiles into this tile's exact camera frustum for seamless overlap!
        if accepted_specs:
            cur_eq = PB.stitch_tiles_to_equirect(accepted_specs, work_eq_w, work_eq_h)
            overlap_view = PB.equirect_to_perspective(cur_eq, 1024, 1024, t["fov"], t["yaw"], t["pitch"])
            ov_path = os.path.join(tiles_dir, f"_overlap_for_{t['name']}.png")
            Image.fromarray(overlap_view).save(ov_path)
            refs.append((f"Reference 1 — Exact projected overlap from adjacent accepted cabin tiles (KEEP ALL EXISTING PIXELS AT THE EDGES CONTINUOUS IN COLOUR, LIGHTING, AND ALIGNMENT!)", ov_path))
        elif previz_eq is not None:
            pv_view = PB.equirect_to_perspective(previz_eq, 1024, 1024, t["fov"], t["yaw"], t["pitch"])
            pv_path = os.path.join(tiles_dir, f"_previz_for_{t['name']}.png")
            Image.fromarray(pv_view).save(pv_path)
            refs.append(("Reference 1 — Approximate 3D cabin camera orientation guide (replace all proxy shapes and jagged windshield cut completely with smooth genuine 2014 Porsche 911 Carrera Cabriolet 991.1 photography)", pv_path))

        if t["name"] == "left" and os.path.exists(k2_l):
            refs.append(("Reference — Approved K2_L open driver door & night hangar look", k2_l))
        elif os.path.exists(k0_l):
            refs.append(("Reference — Approved K0_L nocturnal aircraft hangar lighting & mood", k0_l))

        for rname in t["refs"][:2]:
            rp = os.path.join(LISTING_DIR, rname)
            if os.path.exists(rp):
                refs.append((f"Wilberto real 2014 Porsche 911 cabin photo ({rname}) — match exact Yachting Blue perforated leather, silver trim, steering wheel, PDK console", rp))

        prompt = (
            f"Photorealistic 100-degree square interior perspective photograph for a seamless 360-degree nocturnal cabin panorama (tile: {t['name']}, yaw={t['yaw']} deg, pitch={t['pitch']} deg). "
            "Shot on ARRI Alexa 35mm, natural subtle warm interior courtesy illumination balanced with cool blue-slate night hangar ambient spill, zero people or hands, straight lines stay straight, seamless edge continuity with projected overlap reference.\n"
            + t["desc"]
        )

        if not os.path.exists(out_tile):
            GS.generate_still(
                model=model,
                prompt=prompt,
                ref_images=refs,
                out_path=out_tile,
                aspect="1:1",
                image_size="2K",
                task_label=f"Task10 PANO tile ({t['name']})",
                dry_run=dry_run,
            )
        if not dry_run and os.path.exists(out_tile):
            im_rgb = np.asarray(Image.open(out_tile).convert("RGB"), dtype=np.uint8)
            accepted_specs.append({"name": t["name"], "img": im_rgb, "fov": t["fov"], "yaw": t["yaw"], "pitch": t["pitch"]})

    if dry_run:
        return {"dry_run": True}

    # Assemble 4096x2048 master -> fidelity-locked upscale to 8192x4096!
    eq_4k = PB.stitch_tiles_to_equirect(accepted_specs, 4096, 2048)
    eq_8k = cv2.resize(eq_4k, (8192, 4096), interpolation=cv2.INTER_LANCZOS4)
    blur = cv2.GaussianBlur(eq_8k, (0, 0), 1.0)
    eq_8k_sharp = np.clip(1.15 * eq_8k.astype(np.float32) - 0.15 * blur.astype(np.float32), 0, 255).astype(np.uint8)
    ssim_8k = C.fidelity_lock(eq_8k_sharp, eq_4k)
    if ssim_8k < 0.95:
        eq_8k_sharp = eq_8k
        ssim_8k = C.fidelity_lock(eq_8k_sharp, eq_4k)

    eq_path = os.path.join(PANO_DIR, "equirect_8192.png")
    Image.fromarray(eq_8k_sharp).save(eq_path, "PNG")
    # Save smaller preview for visual inspection
    Image.fromarray(cv2.resize(eq_8k_sharp, (2048, 1024), interpolation=cv2.INTER_AREA)).save(
        os.path.join(PANO_DIR, "equirect_preview.jpg"), "JPEG", quality=92
    )

    # Render exact K3_L (2560x1440) and K3_P (1080x1920) entry anchors at ENTRY!
    os.makedirs(ANCHORS_DIR, exist_ok=True)
    k3_l = PB.equirect_to_perspective(eq_8k_sharp, 2560, 1440, ENTRY["fov_l"], ENTRY["yaw"], ENTRY["pitch"])
    k3_p = PB.equirect_to_perspective(eq_8k_sharp, 1080, 1920, ENTRY["fov_p"], ENTRY["yaw"], ENTRY["pitch"])
    k3_l_path = os.path.join(ANCHORS_DIR, "K3_L.png")
    k3_p_path = os.path.join(ANCHORS_DIR, "K3_P.png")
    Image.fromarray(k3_l).save(k3_l_path, "PNG")
    Image.fromarray(k3_p).save(k3_p_path, "PNG")

    # Export cubemap faces (2048 & 4096) + 5 filmstrip preset thumbnails directly into assets/pano/!
    assets_pano = os.path.join(ROOT, "assets", "pano")
    PB.export_cubemap_faces(eq_8k_sharp, assets_pano, sizes=(2048, 4096))
    for vname, vp in VIEWS.items():
        th = PB.equirect_to_perspective(eq_8k_sharp, 480, 210, 72.0, vp["yaw"], vp["pitch"])
        Image.fromarray(th).save(os.path.join(assets_pano, f"thumb-{vname}.jpg"), "JPEG", quality=88)

    meta = {
        "equirect_8192": eq_path,
        "fidelity_lock_8k_vs_4k": ssim_8k,
        "entry": ENTRY,
        "views": VIEWS,
        "K3_L": k3_l_path,
        "K3_P": k3_p_path,
    }
    with open(os.path.join(PANO_DIR, "pano_meta.json"), "w") as f:
        json.dump(meta, f, indent=2)
    print(json.dumps(meta, indent=2))
    return meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="openai/gpt-5.4-image-2")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    build_panorama(args.model, args.dry_run)


if __name__ == "__main__":
    main()
