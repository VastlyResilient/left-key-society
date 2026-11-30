import concurrent.futures
import json
import os
import sys
import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pipeline import gen_still as GS
from pipeline import pano_build as PB
from pipeline.qa import checks as C
from pipeline import run_anchors as RA

os.chdir(ROOT)

pr_front = (
    "STRICT IN-PLACE EDIT OF <IMAGE_0>: Keep the entire cockpit framing, Yachting Blue leather steering wheel with silver spokes, five-dial cluster, PCM navigation screen, "
    "brushed silver PDK console, perforated Yachting Blue seats, open white driver door on left, closed passenger door on right, smooth windshield frame, and nocturnal hangar background 100% IDENTICAL. "
    "Make ONLY TWO surgical fixes: "
    "(1) REMOVE the transparent curved frameless window glass line sticking up above the open left driver door — the side glass is completely lowered inside the door so only clean dark night air & hangar wall appear above the open blue door top edge. "
    "(2) REMOVE the round Sport Chrono clock wart from the top center of the blue leather dashboard, replacing it cleanly with Wilberto's flat smooth Yachting Blue leather upper dash speaker trim exactly as shown in <IMAGE_1>."
)
refs_front = [
    ("<IMAGE_0> — Front 180-deg cabin panorama (KEEP PIXEL-IDENTICAL EXCEPT REMOVE OPEN-DOOR GLASS AND DASH CLOCK!)", "pipeline/work/pano/equirect_native_seed1.png"),
    ("<IMAGE_1> — Wilberto real cabin photo-16.jpg (exact flat Yachting Blue upper dash with NO Sport Chrono clock)", "production/refs/listing/photo-16.jpg"),
]

pr_rear = (
    "WIDE 180-DEGREE REAR CABIN PANORAMA (2:1 ultra-wide interior sweep from the exact center between the front seats looking rearward, matching the exact nocturnal lighting, Yachting Blue leather shade, and dark corrugated steel hangar horizon of <IMAGE_0> and <IMAGE_1>): "
    "Show the two Yachting Blue perforated leather front seat backs on left and right with COMPLETELY CLEAN plain Yachting Blue headrests (REMOVE the '24/35' text from <IMAGE_0> — zero numbers or text on headrests!), "
    "the Yachting Blue centre armrest, the two compact rear +2 Yachting Blue bucket seats behind them (matching <IMAGE_2>), the dark navy stowed soft-top tonneau cover flush across the rear deck (wind deflector stowed, zero roll hoops), "
    "and looking over the rear deck to the dark corrugated steel aircraft hangar with glowing upper clerestory panes and dark midnight sky above."
)
refs_rear = [
    ("<IMAGE_0> — Rear cabin composition guide (REMOVE 24/35 text from headrests and widen smoothly to 2:1 rear sweep!)", "pipeline/work/pano/tiles/tile_rear.png"),
    ("<IMAGE_1> — Front cabin panorama lighting, horizon height, and Yachting Blue leather colour reference", "pipeline/work/pano/equirect_native_seed1.png"),
    ("<IMAGE_2> — Wilberto real rear cabin photo-17.jpg (exact Yachting Blue +2 rear seats & headrests)", "production/refs/listing/photo-17.jpg"),
]

# Reuse polished hemispheres if already present (zero extra API cost!)
if not (os.path.exists("pipeline/work/pano/front_180_clean.png") and os.path.exists("pipeline/work/pano/rear_180_clean.png")):
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
        f1 = ex.submit(GS.generate_still, "xai:grok-imagine-image-2.0", pr_front, refs_front, "pipeline/work/pano/front_180_clean.png", "2:1", "2K", "Task10 PANO front 180 clean")
        f2 = ex.submit(GS.generate_still, "xai:grok-imagine-image-2.0", pr_rear, refs_rear, "pipeline/work/pano/rear_180_clean.png", "2:1", "2K", "Task10 PANO rear 180 clean")
        print("[FRONT CLEAN]", f1.result(), flush=True)
        print("[REAR CLEAN]", f2.result(), flush=True)

front = np.asarray(Image.open("pipeline/work/pano/front_180_clean.png").convert("RGB"))
rear  = np.asarray(Image.open("pipeline/work/pano/rear_180_clean.png").convert("RGB"))

eq_w, eq_h = 4096, 2048
half_w = eq_w // 2
ov = 96
band_top = int(round((0.5 - 52.0 / 180.0) * eq_h))
band_bot = int(round((0.5 + 68.0 / 180.0) * eq_h))
band_h = band_bot - band_top

f_rs = cv2.resize(front, (half_w + ov, band_h), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
r_rs = cv2.resize(rear,  (half_w + ov, band_h), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)

canvas = np.zeros((eq_h, eq_w, 3), dtype=np.float32)
sky_top = np.array([7.0, 10.0, 19.0], dtype=np.float32)
nadir_col = np.array([9.0, 15.0, 26.0], dtype=np.float32)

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

canvas[band_top:band_bot, :, :] = band
top_edge = cv2.GaussianBlur(band[0:1, :, :], (101, 1), 0)
for y in range(band_top):
    t = (y / float(max(band_top, 1))) ** 1.4
    canvas[y, :, :] = sky_top * (1.0 - t) + top_edge[0] * t
bot_edge = cv2.GaussianBlur(band[-1:, :, :], (101, 1), 0)
for y in range(band_bot, eq_h):
    t = ((y - band_bot) / float(max(eq_h - band_bot - 1, 1))) ** 0.7
    canvas[y, :, :] = bot_edge[0] * (1.0 - t) + nadir_col * t

eq_4k = np.clip(canvas + 0.5, 0, 255).astype(np.uint8)
eq_8k = cv2.resize(eq_4k, (8192, 4096), interpolation=cv2.INTER_LANCZOS4)
blur = cv2.GaussianBlur(eq_8k, (0, 0), 1.0)
eq_8k_s = np.clip(1.14 * eq_8k.astype(np.float32) - 0.14 * blur.astype(np.float32), 0, 255).astype(np.uint8)
ssim_8k = C.fidelity_lock(eq_8k_s, eq_4k)
if ssim_8k < 0.95:
    eq_8k_s = eq_8k
    ssim_8k = C.fidelity_lock(eq_8k_s, eq_4k)

Image.fromarray(eq_8k_s).save("pipeline/work/pano/equirect_8192.png", "PNG")
Image.fromarray(cv2.resize(eq_8k_s, (2048, 1024), interpolation=cv2.INTER_AREA)).save("pipeline/work/pano/equirect_preview.jpg", "JPEG", quality=92)

ENTRY = {"yaw": 0.0, "pitch": -10.0, "fov_l": 92.0, "fov_p": 76.0}
VIEWS = {
    "dash":      {"yaw": 0.0,   "pitch": -10.0},
    "driver":    {"yaw": -48.0, "pitch": -10.0},
    "passenger": {"yaw": 48.0,  "pitch": -10.0},
    "rear":      {"yaw": 180.0, "pitch": -8.0},
    "console":   {"yaw": 0.0,   "pitch": -32.0},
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
    lbl = f"{vname.upper()} (yaw={vp['yaw']}, pitch={vp['pitch']})"
    view_items.append((lbl, vp_path))
    th = PB.equirect_to_perspective(eq_8k_s, 480, 210, 86.0, vp["yaw"], vp["pitch"])
    Image.fromarray(th).save(f"assets/pano/thumb-{vname}.jpg", "JPEG", quality=88)

RA.make_contact_sheet(view_items, "review/G4/pano_5views_sheet.jpg", cols=3, thumb_w=640)
meta = {"equirect_8192": "pipeline/work/pano/equirect_8192.png", "fidelity_lock_8k_vs_4k": ssim_8k, "entry": ENTRY, "views": VIEWS}
with open("pipeline/work/pano/pano_meta.json", "w") as fh:
    json.dump(meta, fh, indent=2)
print("PANO DONE:", json.dumps(meta, indent=2))
