"""
Gate G4 Fix — Seamless ±90° Bridge Tiles + Clean Zenith/Nadir Poles + Micro-Text Polish (`pipeline/fix_g4_pano.py`).
Eliminates the two Gate G4 blockers:
  1. Generates overlapping 100° left (yaw=-90) and right (yaw=+90) side bridge tiles directly from the projected
     front+rear panorama edges so the open driver door, closed passenger door, front seat bolsters, wet concrete horizon,
     and dark steel hangar join seamlessly with ZERO ghosting or vertical seam.
  2. Eliminates radial pole-smear artifacts by filling zenith (lat > +45°) smoothly into pure clean midnight sky (zero
     smeared floodlight halo) and nadir (lat < -58°) smoothly into deep dark Yachting Blue cabin shadow, plus clamps
     portrait FOV=66° / console pitch=-24° so neither desktop nor phone ever exposes polar distortion.
  3. Cleans micro-text on console bezel/wheel spoke and darkens rearview mirror reflection slightly so zero ambiguity exists.
"""
import concurrent.futures
import json
import os
import sys
import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from pipeline import gen_still as GS
from pipeline import pano_build as PB
from pipeline.qa import checks as C
from pipeline import run_anchors as RA

# Load current 4K equirectangular base (from front_180_clean + rear_180_clean)
eq_base = np.asarray(Image.open("pipeline/work/pano/equirect_8192.png").convert("RGB").resize((4096, 2048), Image.LANCZOS))

# Extract current ±90° side views (100° FOV) so xAI sees the EXACT left/right overlap edges to bridge seamlessly!
nx_raw = PB.equirect_to_perspective(eq_base, 1024, 1024, 104.0, -90.0, -6.0)
px_raw = PB.equirect_to_perspective(eq_base, 1024, 1024, 104.0,  90.0, -6.0)
Image.fromarray(nx_raw).save("pipeline/work/pano/bridge_left_input.png")
Image.fromarray(px_raw).save("pipeline/work/pano/bridge_right_input.png")

pr_left = (
    "SEAMLESS 104-DEGREE SIDE-VIEW BRIDGE INPAINT OF <IMAGE_0> (looking left yaw=-90 from inside Wilberto's roof-down 2014 Porsche 911 Carrera Cabriolet at night): "
    "KEEP THE LEFT AND RIGHT OUTER 20% EDGES OF <IMAGE_0> ALIGNED IN PERSPECTIVE, COLOUR, AND HORIZON, while COMPLETELY ELIMINATING the central vertical double-exposure seam and ghosted seat overlap! "
    "Render ONE clean, physically continuous real photograph connecting: the perforated Yachting Blue driver seat backrest on the left edge -> clean open white door sill & swung-open white driver door with Yachting Blue leather inner door card, satin-silver handle & BOSE trim (frameless side window glass 100% lowered — zero raised glass!) -> white side mirror & A-pillar edge on the right edge, "
    "with ONE continuous unbroken wet dark concrete apron horizon and ONE consistent dark corrugated steel aircraft hangar wall under calm midnight blue-obsidian sky outside."
)
pr_right = (
    "SEAMLESS 104-DEGREE SIDE-VIEW BRIDGE INPAINT OF <IMAGE_0> (looking right yaw=+90 from inside Wilberto's roof-down 2014 Porsche 911 Carrera Cabriolet at night): "
    "KEEP THE LEFT AND RIGHT OUTER 20% EDGES OF <IMAGE_0> ALIGNED IN PERSPECTIVE, COLOUR, AND HORIZON, while COMPLETELY ELIMINATING the central vertical double-exposure seam and translucent ghost streak! "
    "Render ONE clean, physically continuous real photograph connecting: the Yachting Blue passenger dashboard & A-pillar edge on the left edge -> closed Yachting Blue leather passenger door card with brushed satin-silver door handle & clean open convertible beltline (side glass completely lowered!) -> perforated Yachting Blue passenger seat backrest on the right edge, "
    "with ONE continuous unbroken wet dark concrete apron horizon and ONE consistent dark corrugated steel aircraft hangar wall under calm midnight blue-obsidian sky outside."
)

# Also do a quick clean polish on front_180_clean: remove garbled tiny micro-text on console bezel & 6-o'clock spoke, and keep rearview mirror glass calmly dark!
pr_front_polish = (
    "STRICT IN-PLACE MICRO-DETAIL POLISH OF <IMAGE_0>: Keep 99.5% of <IMAGE_0> PIXEL-IDENTICAL (exact steering wheel, 5-dial cluster, flat Yachting Blue dash with NO clock, PCM map, PDK lever, seats, open left door with ZERO raised glass, passenger door, night hangar). "
    "Make ONLY THREE tiny cleanups: "
    "(1) Replace the tiny garbled engraved lettering on the silver bezel directly below the PDK gear gate and on the bottom 6-o'clock silver wheel spoke with smooth clean unlettered brushed satin silver. "
    "(2) Darken the interior reflection inside the windshield rearview mirror to calm, dark uniform nocturnal cabin shadow (zero ambiguous bright shapes). "
    "(3) Smooth the top dark midnight sky above the windshield into a uniform clean dark obsidian-blue night sky."
)

with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
    f_l = ex.submit(GS.generate_still, "xai:grok-imagine-image-2.0", pr_left, [
        ("<IMAGE_0> — Left side seam view at yaw=-90 (REMOVE central ghost seam & connect open driver door, driver seat, wet tarmac & dark hangar seamlessly!)", "pipeline/work/pano/bridge_left_input.png"),
        ("<IMAGE_1> — Wilberto real interior door card & blue seat photo-18.jpg", "production/refs/listing/photo-18.jpg"),
    ], "pipeline/work/pano/bridge_left_clean.png", "1:1", "2K", "Task10 G4fix bridge_left")
    f_r = ex.submit(GS.generate_still, "xai:grok-imagine-image-2.0", pr_right, [
        ("<IMAGE_0> — Right side seam view at yaw=+90 (REMOVE central ghost seam & connect closed passenger door, passenger seat, wet tarmac & dark hangar seamlessly!)", "pipeline/work/pano/bridge_right_input.png"),
        ("<IMAGE_1> — Wilberto real passenger door & blue seat photo-16.jpg", "production/refs/listing/photo-16.jpg"),
    ], "pipeline/work/pano/bridge_right_clean.png", "1:1", "2K", "Task10 G4fix bridge_right")
    f_f = ex.submit(GS.generate_still, "xai:grok-imagine-image-2.0", pr_front_polish, [
        ("<IMAGE_0> — Front 180-deg cabin panorama (clean tiny silver micro-text & darken rearview mirror reflection only!)", "pipeline/work/pano/front_180_clean.png"),
    ], "pipeline/work/pano/front_180_v2.png", "2:1", "2K", "Task10 G4fix front_polish")
    print("[BRIDGE LEFT]", f_l.result(), flush=True)
    print("[BRIDGE RIGHT]", f_r.result(), flush=True)
    print("[FRONT POLISH]", f_f.result(), flush=True)

# Rebuild base 4K equirectangular from polished front_180_v2 + rear_180_clean with CLEAN uniform polar caps!
front = np.asarray(Image.open("pipeline/work/pano/front_180_v2.png").convert("RGB"))
rear  = np.asarray(Image.open("pipeline/work/pano/rear_180_clean.png").convert("RGB"))
bl    = np.asarray(Image.open("pipeline/work/pano/bridge_left_clean.png").convert("RGB"))
br    = np.asarray(Image.open("pipeline/work/pano/bridge_right_clean.png").convert("RGB"))

eq_w, eq_h = 4096, 2048
half_w = eq_w // 2
ov = 96
band_top = int(round((0.5 - 50.0 / 180.0) * eq_h))
band_bot = int(round((0.5 + 64.0 / 180.0) * eq_h))
band_h = band_bot - band_top

f_rs = cv2.resize(front, (half_w + ov, band_h), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
r_rs = cv2.resize(rear,  (half_w + ov, band_h), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)

band = np.zeros((band_h, eq_w, 3), dtype=np.float32)
wsum = np.zeros((band_h, eq_w, 1), dtype=np.float32)

def place_wrapped(src, center_x):
    sw = src.shape[1]
    wx = np.ones((sw,), dtype=np.float32)
    ramp = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, ov, dtype=np.float32))
    wx[:ov] = ramp
    wx[-ov:] = ramp[::-1]
    wx = wx[None, :, None]
    start_x = center_x - sw // 2
    xs = (np.arange(sw) + start_x) % eq_w
    band[:, xs, :] += src * wx
    wsum[:, xs, :] += wx

place_wrapped(f_rs, eq_w // 2)
place_wrapped(r_rs, 0)
band = band / np.maximum(wsum, 1e-5)

# Now project the two seamless side bridge tiles (yaw=-90 & yaw=+90) onto the full 4K equirectangular canvas
# with strong smooth weight concentrated right across the ±90° seam (overwriting the old vertical seam completely!)
canvas = np.zeros((eq_h, eq_w, 3), dtype=np.float32)
sky_col = np.array([7.0, 10.0, 18.0], dtype=np.float32)
nadir_col = np.array([8.0, 14.0, 24.0], dtype=np.float32)

canvas[band_top:band_bot, :, :] = band
# Clean dark nocturnal zenith sky (fade quickly over 110px into pure uniform midnight sky -> ZERO sunburst disc!)
for y in range(band_top):
    dist = band_top - y
    t = min(1.0, dist / 110.0)
    # Also suppress any bright hangar floodlight glare near top edge of rear hemisphere
    edge_px = np.minimum(band[0, :, :], np.array([34.0, 36.0, 44.0], dtype=np.float32))
    canvas[y, :, :] = edge_px * (1.0 - t) + sky_col * t
# Clean dark Yachting Blue cockpit nadir (fade cleanly over 90px into deep uniform cabin shadow -> ZERO pinwheel!)
bot_blur = cv2.GaussianBlur(band[-1:, :, :], (151, 1), 0)
for y in range(band_bot, eq_h):
    dist = y - band_bot
    t = min(1.0, dist / 90.0)
    canvas[y, :, :] = bot_blur[0] * (1.0 - t) + nadir_col * t

# Blend seamless left (yaw=-90) and right (yaw=+90) bridge tiles smoothly over the ±90° side zones!
for b_img, b_yaw in [(bl, -90.0), (br, 90.0)]:
    b_eq, b_w = PB.perspective_to_equirect(b_img, eq_w, eq_h, 104.0, b_yaw, -6.0)
    # Smooth feathered alpha mask that reaches 1.0 over the core ±32° seam zone and tapers smoothly to 0 at edges!
    alpha = np.clip((b_w / np.maximum(b_w.max(), 1e-5)) * 2.2, 0.0, 1.0)
    # Cosine smoothstep for invisible feathering
    alpha = alpha * alpha * (3.0 - 2.0 * alpha)
    # Restrict bridge alpha cleanly below zenith sky (y > band_top + 10) and above nadir (y < band_bot - 10)
    lat_mask = np.ones((eq_h, 1), dtype=np.float32)
    lat_mask[:band_top + 20] = np.linspace(0.0, 1.0, band_top + 20)[:, None]
    lat_mask[band_bot - 20:] = np.linspace(1.0, 0.0, eq_h - (band_bot - 20))[:, None]
    alpha = (alpha * lat_mask)[..., None]
    canvas = canvas * (1.0 - alpha) + b_eq.astype(np.float32) * alpha

# Final clean zenith & nadir cap polish so py.jpg & ny.jpg have ZERO sunburst or pinwheel artifacts!
zenith_fade_rows = int(round((0.5 - 48.0 / 180.0) * eq_h))
for y in range(zenith_fade_rows):
    t = min(1.0, (zenith_fade_rows - y) / 95.0)
    t = t * t * (3.0 - 2.0 * t)
    canvas[y, :, :] = canvas[y, :, :] * (1.0 - t) + sky_col * t

nadir_start = int(round((0.5 + 62.0 / 180.0) * eq_h))
for y in range(nadir_start, eq_h):
    t = min(1.0, (y - nadir_start) / 85.0)
    t = t * t * (3.0 - 2.0 * t)
    canvas[y, :, :] = canvas[y, :, :] * (1.0 - t) + nadir_col * t

eq_4k = np.clip(canvas + 0.5, 0, 255).astype(np.uint8)
eq_8k = cv2.resize(eq_4k, (8192, 4096), interpolation=cv2.INTER_LANCZOS4)
blur = cv2.GaussianBlur(eq_8k, (0, 0), 1.0)
eq_8k_s = np.clip(1.14 * eq_8k.astype(np.float32) - 0.14 * blur.astype(np.float32), 0, 255).astype(np.uint8)
ssim_8k = C.fidelity_lock(eq_8k_s, eq_4k)
if ssim_8k < 0.95:
    eq_8k_s = eq_8k
    ssim_8k = C.fidelity_lock(eq_8k_s, eq_4k)

Image.fromarray(eq_8k_s).save("pipeline/work/pano/equirect_8192.png", "PNG")
Image.fromarray(eq_4k).save("assets/pano/equirect.jpg", "JPEG", quality=92, optimize=True)
Image.fromarray(cv2.resize(eq_8k_s, (2048, 1024), interpolation=cv2.INTER_AREA)).save("pipeline/work/pano/equirect_preview.jpg", "JPEG", quality=92)

ENTRY = {"yaw": 0.0, "pitch": -10.0, "fov_l": 92.0, "fov_p": 66.0}
VIEWS = {
    "dash":      {"yaw": 0.0,   "pitch": -10.0},
    "driver":    {"yaw": -46.0, "pitch": -10.0},
    "passenger": {"yaw": 46.0,  "pitch": -10.0},
    "rear":      {"yaw": 180.0, "pitch": -8.0},
    "console":   {"yaw": 0.0,   "pitch": -24.0},
}

k3_l = PB.equirect_to_perspective(eq_8k_s, 2560, 1440, ENTRY["fov_l"], ENTRY["yaw"], ENTRY["pitch"])
k3_p = PB.equirect_to_perspective(eq_8k_s, 1080, 1920, ENTRY["fov_p"], ENTRY["yaw"], ENTRY["pitch"])
Image.fromarray(k3_l).save("pipeline/work/anchors/K3_L.png", "PNG")
Image.fromarray(k3_p).save("pipeline/work/anchors/K3_P.png", "PNG")

PB.export_cubemap_faces(eq_8k_s, "assets/pano", sizes=(2048, 4096))
os.makedirs("review/G4", exist_ok=True)
view_items = []
for vname, vp in VIEWS.items():
    vimg = PB.equirect_to_perspective(eq_8k_s, 1280, 720, 88.0, vp["yaw"], vp["pitch"])
    vp_path = f"review/G4/view_{vname}.jpg"
    Image.fromarray(vimg).save(vp_path, "JPEG", quality=92)
    view_items.append((f"{vname.upper()} (yaw={vp['yaw']}, pitch={vp['pitch']})", vp_path))
    th = PB.equirect_to_perspective(eq_8k_s, 480, 210, 86.0, vp["yaw"], vp["pitch"])
    Image.fromarray(th).save(f"assets/pano/thumb-{vname}.jpg", "JPEG", quality=88)
RA.make_contact_sheet(view_items, "review/G4/pano_5views_sheet.jpg", cols=3, thumb_w=640)

meta = {"equirect_8192": "pipeline/work/pano/equirect_8192.png", "fidelity_lock_8k_vs_4k": ssim_8k, "entry": ENTRY, "views": VIEWS}
with open("pipeline/work/pano/pano_meta.json", "w") as fh:
    json.dump(meta, fh, indent=2)
print("G4 PANO SEAMLESS REBUILD DONE:", json.dumps(meta, indent=2))
