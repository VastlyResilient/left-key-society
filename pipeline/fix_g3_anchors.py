"""Targeted Gate G3 regeneration script for the 11 rejected anchors (4 L -> 7 P)."""
import concurrent.futures
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from pipeline import gen_still as GS
from pipeline import run_anchors as RA

def run_job(j):
    lbl, pr, rf, out_p, aspect = j
    return GS.generate_still("xai:grok-imagine-image-2.0", pr, rf, out_p, aspect=aspect, image_size="2K", task_label=f"Task9 G3fix {lbl}")

# =============================================================================
# STAGE 1: 4 Landscape Fixes in Parallel (K0b_L, SP180_L, SP225_L, SP270_L)
# =============================================================================
stage1 = [
    (
        "K0b_L",
        "STRICT IN-PLACE SURGICAL EDIT OF <IMAGE_0> (K0b_L): Keep the exact camera angle, car scale, solid white paint, 20-inch 10-twin-spoke Turbo wheels, silver-grey calipers, plate-free bumper, hangar walls, and wet concrete slabs 100% IDENTICAL. "
        "Make ONLY TWO clean fixes: (1) REMOVE the protruding curved dark black roll-hoop arch rising behind the driver's headrest so the stowed convertible tonneau behind BOTH Yachting Blue headrests is completely flat, low, and flush exactly like <IMAGE_1> (K0_L) and <IMAGE_2> (photo-01) — ZERO roll hoops sticking up behind the seats! "
        "(2) Soften the blazing headlamp beams down to a calm subtle nocturnal parking glow matching <IMAGE_1> (K0_L).",
        [
            ("<IMAGE_0> — K0b_L to fix in place (REMOVE protruding black roll hoop behind driver headrest & soften headlamps!)", "pipeline/work/anchors/K0b_L.png"),
            ("<IMAGE_1> — Approved K0_L (match exact flush stowed tonneau with ZERO roll hoops and calm headlamp glow)", "pipeline/work/anchors/K0_L.png"),
            ("<IMAGE_2> — Wilberto real photo-01.jpg (confirm flush roof-down headrests with ZERO protruding roll hoops)", "production/refs/listing/photo-01.jpg"),
        ],
        "pipeline/work/anchors/K0b_L.png",
        "16:9",
    ),
    (
        "SP180_L",
        "STRICT DEAD-ON SYMMETRICAL 180-DEGREE STRAIGHT REAR VIEW matching the exact centered ~36% car width and eye-level height of <IMAGE_0> (Blender SP180_L) inside the EXACT dark gabled corrugated steel aircraft hangar with glowing upper clerestory panes and dark wet concrete apron of <IMAGE_1> (K0_L). "
        "Keep the exact rear 991.1 Carrera Cabriolet styling from <IMAGE_2> (SP180_L detail): solid white body, stowed roof flush with dark navy tonneau and symmetrical Yachting Blue headrests (ZERO roll hoops), horizontal slatted black engine lid, separate CLEAR silver-white LED tail-light lenses, crisp centered chrome PORSCHE / 911 Carrera emblem, strictly ONE single wide brushed-steel oval exhaust tip on the left and ONE on the right (2 oval tips total). "
        "CRITICAL ADDITION: Place a PLAIN BLANK MATTE DARK CHARCOAL-BLACK LICENCE PLATE HOLDER inside the rear bumper plate recess (matching the dark blank rear plate holder in <IMAGE_3> SP135_L — ZERO text or numbers, NOT bare white painted recess!).",
        [
            ("<IMAGE_0> — Blender SP180_L dead-rear eye-level scale blueprint (~36% car width, centered symmetrical rear)", "pipeline/work/passes/SP180_L_previz.png"),
            ("<IMAGE_1> — Approved K0_L (MATCH THIS EXACT DARK GABLED CORRUGATED STEEL HANGAR, UPPER CLERESTORY, AND DARK WET CONCRETE!)", "pipeline/work/anchors/K0_L.png"),
            ("<IMAGE_2> — Previous SP180_L rear car details (keep clear tail lenses, slatted lid, 2 single oval tips, crisp PORSCHE / 911 Carrera badge, add dark plate holder & pull back into dark gabled hangar!)", "pipeline/work/anchors/SP180_L.png"),
            ("<IMAGE_3> — Approved SP135_L (match exact plain blank dark charcoal-black rear plate holder!)", "pipeline/work/anchors/SP135_L.png"),
        ],
        "pipeline/work/anchors/SP180_L.png",
        "16:9",
    ),
    (
        "SP225_L",
        "STRICT IN-PLACE WHEEL REPLACEMENT EDIT OF <IMAGE_0> (SP225_L): Keep the car angle (~225 deg rear-right 3/4), solid white paint, stowed roof, Yachting Blue seats, clear LED tail lenses, horizontal slatted lid, PORSCHE badge, plain blank dark rear plate holder, strictly single wide oval exhaust tips, hangar walls, and wet concrete 100% IDENTICAL to <IMAGE_0>. "
        "REPLACE ONLY BOTH VISIBLE WHEELS (front-right and rear-right): replace the 5-Y-spoke wheels with Wilberto's EXACT 20-inch two-tone TEN TWIN-SPOKE (20 spokes total — 10 closely-spaced machined silver twin-spoke pairs with dark anthracite inner pockets, 5 lugs, and colour Porsche crest centre caps, cross-drilled discs, and plain SILVER-GREY brake calipers) matching <IMAGE_1> (photo-08) and <IMAGE_2> (SP135_L) precisely!",
        [
            ("<IMAGE_0> — SP225_L base frame (KEEP EVERYTHING IDENTICAL EXCEPT SWAP WHEELS TO EXACT 10-TWIN-SPOKE 20-SPOKE 991 TURBO WHEELS!)", "pipeline/work/anchors/SP225_L.png"),
            ("<IMAGE_1> — Wilberto real wheel close-up photo-08.jpg (EXACT 20-inch 10-twin-spoke / 20-spoke two-tone 991 Turbo wheel & plain silver-grey caliper!)", "production/refs/listing/photo-08.jpg"),
            ("<IMAGE_2> — Approved SP135_L showing exact matching 10-twin-spoke 20-spoke Turbo wheels under nocturnal hangar lighting", "pipeline/work/anchors/SP135_L.png"),
        ],
        "pipeline/work/anchors/SP225_L.png",
        "16:9",
    ),
    (
        "SP270_L",
        "PURE DEAD-ON 270-DEGREE PASSENGER-SIDE BROADSIDE PROFILE (90-degree flat side elevation with the car nose pointing DIRECTLY RIGHT and tail pointing DIRECTLY LEFT — exact mirror-opposite heading of <IMAGE_2> SP090_L, matching <IMAGE_0> Blender SP270_L and <IMAGE_1> Wilberto photo-05.jpg!). "
        "CRITICAL HEADING CHECK: Show ONLY the flat passenger-side profile — ZERO rear bumper face, ZERO rear licence plate, ZERO rear badge visible! Both front and rear wheels seen dead-on circular from the right side. "
        "Match Wilberto's exact car from <IMAGE_1> and <IMAGE_3>: glossy Solid White 2014 Porsche 911 Carrera Cabriolet (991.1), roof stowed completely flush with navy tonneau & Yachting Blue seats (ZERO roll hoops), "
        "EXACT 20-inch two-tone TEN TWIN-SPOKE (20 spokes total — 10 paired machined silver spokes with dark grey pockets, colour Porsche crest caps, cross-drilled discs, plain SILVER-GREY calipers, NOT 5-spoke!), "
        "amber right front fender side marker, clear LED tail-light lens side profile on far left, single oval exhaust tip edge on far left (NEVER twin pipes!). "
        "Dark wet concrete airfield apron in front of the exact dark gabled corrugated steel aircraft hangar with upper clerestory panes and warm corner floodlights from <IMAGE_2>.",
        [
            ("<IMAGE_0> — Blender SP270_L PURE DEAD-ON PASSENGER BROADSIDE BLUEPRINT (NOSE POINTING STRAIGHT RIGHT, TAIL STRAIGHT LEFT, ZERO REAR DECK VISIBLE!)", "pipeline/work/passes/SP270_L_previz.png"),
            ("<IMAGE_1> — Wilberto real passenger-side profile photo-05.jpg (EXACT pure 270-deg flat right-side elevation, roof down, 10-twin-spoke Turbo wheels!)", "production/refs/listing/photo-05.jpg"),
            ("<IMAGE_2> — Approved SP090_L (MATCH EXACT DARK GABLED HANGAR, WET CONCRETE, FLAT SIDE SCALE & LIGHTING — EXCEPT CAR FACES OPPOSITE WAY: NOSE RIGHT!)", "pipeline/work/anchors/SP090_L.png"),
            ("<IMAGE_3> — Wilberto real wheel close-up photo-08.jpg (EXACT 20-inch 10-twin-spoke 20-spoke Turbo wheel & plain silver-grey caliper)", "production/refs/listing/photo-08.jpg"),
        ],
        "pipeline/work/anchors/SP270_L.png",
        "16:9",
    ),
]

print("=== STAGE 1: 4 Landscape G3 Fixes ===")
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
    futs = {ex.submit(run_job, j): j[0] for j in stage1}
    for f in concurrent.futures.as_completed(futs):
        lbl = futs[f]
        print(f"[STAGE 1 OK] {lbl}:", f.result(), flush=True)

RA.make_contact_sheet([(f"{a}_L", f"pipeline/work/anchors/{a}_L.png") for a in ["K0"] + RA.L_ORDER], "review/G3/anchors_L_sheet.jpg", cols=3, thumb_w=640)

# =============================================================================
# STAGE 2: 6 Portrait Fixes in Parallel (K0b_P, K1_P, SP000_P, SP180_P, SP225_P, SP270_P)
# =============================================================================
stage2 = [
    (
        "K0b_P",
        "DEDICATED 9:16 VERTICAL PORTRAIT REFRAMING OF <IMAGE_0> (fixed K0b_L) matching the uncropped vertical framing of <IMAGE_1> (K0b_P_previz): "
        "Solid White 2014 Porsche 911 Carrera Cabriolet (991.1) front-left three-quarter view (~40 deg), full car cleanly uncropped inside left/right margins, tall dark gabled steel hangar & midnight sky above, dark calm wet concrete apron below. "
        "CRITICAL ZERO-DEFECT CHECKS: (1) Brake calipers on ALL wheels MUST BE PLAIN SILVER-GREY / DARK METAL — STRICTLY ZERO RED OR YELLOW BRAKE CALIPERS! "
        "(2) Stowed roof behind Yachting Blue headrests MUST BE COMPLETELY FLAT AND FLUSH — STRICTLY ZERO PROTRUDING BLACK ROLL HOOPS! "
        "(3) Exact 20-inch 10-twin-spoke (20-spoke) Turbo wheels, amber front marker, clean blank plate-free front bumper, calm headlamp glow.",
        [
            ("<IMAGE_0> — Fixed K0b_L Landscape twin (MATCH THIS EXACT CAR, SILVER CALIPERS, FLUSH STOWED ROOF WITH ZERO ROLL HOOPS, AND DARK HANGAR!)", "pipeline/work/anchors/K0b_L.png"),
            ("<IMAGE_1> — Blender K0b_P 9:16 portrait layout blueprint (MATCH UNCROPPED MARGINS & VERTICAL COMPOSITION!)", "pipeline/work/passes/K0b_P_previz.png"),
            ("<IMAGE_2> — Wilberto wheel photo-08.jpg (confirm plain SILVER-GREY brake calipers, NEVER red!)", "production/refs/listing/photo-08.jpg"),
        ],
        "pipeline/work/anchors/K0b_P.png",
        "9:16",
    ),
    (
        "K1_P",
        "DEDICATED 9:16 VERTICAL PORTRAIT REFRAMING OF <IMAGE_0> (approved K1_L) — FULL CAR COMPLETELY UNCROPPED INSIDE LEFT AND RIGHT MARGINS (AT LEAST 6% DARK MARGIN ON BOTH LEFT AND RIGHT EDGES, FRONT BUMPER TIP THROUGH REAR BUMPER & SINGLE OVAL EXHAUST COMPLETELY INSIDE THE FRAME!). "
        "Match <IMAGE_0> (K1_L) EXACTLY: eye-level ~105-degree driver-side flank heading (NOT steep overhead!), solid white 2014 Porsche 911 Carrera Cabriolet with driver door CLOSED flush, roof stowed down flush (zero roll hoops), "
        "Yachting Blue seats & blue steering wheel, 20-inch 10-twin-spoke (20-spoke) Turbo wheels with plain silver-grey calipers, clear LED tail lens, strictly ONE single wide brushed-steel oval exhaust tip, slatted engine lid, plain blank dark rear plate holder. "
        "Extend vertically with the tall dark gabled corrugated steel hangar + midnight sky above and generous dark wet concrete reflection apron below.",
        [
            ("<IMAGE_0> — Approved K1_L Landscape twin (MATCH EXACT EYE-LEVEL ~105 DEG FLANK ANGLE, SINGLE OVAL EXHAUST, CLEAR TAIL LENS, AND KEEP ENTIRE CAR UNCROPPED INSIDE 9:16 WIDTH!)", "pipeline/work/anchors/K1_L.png"),
            ("<IMAGE_1> — Approved K0_P (MATCH EXACT VERTICAL HANGAR PROPORTION, DARK MIDNIGHT SKY TOP, AND DARK WET CONCRETE LOWER APRON!)", "pipeline/work/anchors/K0_P.png"),
        ],
        "pipeline/work/anchors/K1_P.png",
        "9:16",
    ),
    (
        "SP000_P",
        "DEDICATED 9:16 VERTICAL PORTRAIT REFRAMING OF <IMAGE_0> (approved SP000_L) matching the centered ~55% width eye-level framing of <IMAGE_1> (SP000_P_previz): "
        "Dead-on symmetrical straight front view (0 deg) of the Solid White 2014 Porsche 911 Carrera Cabriolet roof-down, centered cleanly with generous dark margins left/right, tall dark gabled hangar & midnight sky above, and DARK calm wet concrete apron below for mobile text. "
        "CRITICAL FIX: Both Yachting Blue seat headrests MUST BE COMPLETELY SMOOTH PLAIN LEATHER WITH ZERO LETTERS OR TEXT PRINTED ON THEM (NO 'POK', NO 'PDK', NO LETTERS!). "
        "Clean plate-free front bumper, oval bi-xenon headlamps, hood Porsche crest, amber side markers, LHD steering wheel on right side of frame.",
        [
            ("<IMAGE_0> — Approved SP000_L Landscape twin (MATCH EXACT SYMMETRICAL FRONT CAR, DARK GABLED HANGAR, AND PLAIN HEADRESTS WITH ZERO TEXT!)", "pipeline/work/anchors/SP000_L.png"),
            ("<IMAGE_1> — Blender SP000_P 9:16 scale blueprint (PULL BACK SO CAR IS ~55% WIDTH WITH DARK WET CONCRETE LOWER APRON!)", "pipeline/work/passes/SP000_P_previz.png"),
            ("<IMAGE_2> — Approved K0_P (MATCH DARK WET LOWER CONCRETE BRIGHTNESS!)", "pipeline/work/anchors/K0_P.png"),
        ],
        "pipeline/work/anchors/SP000_P.png",
        "9:16",
    ),
    (
        "SP180_P",
        "DEDICATED 9:16 VERTICAL PORTRAIT REFRAMING OF <IMAGE_0> (fixed SP180_L) matching the STRICT EYE-LEVEL HORIZONTAL CAMERA HEIGHT (z = 1.32m, camera looking straight level horizontally at the rear bumper — NEVER tilted down from overhead!) of <IMAGE_1> (SP180_P_previz): "
        "Dead-on symmetrical straight rear view (180 deg) occupying ~58% of portrait frame width with generous left/right dark margins, tall dark gabled corrugated steel hangar & midnight sky above, and DARK calm wet concrete apron below. "
        "Match <IMAGE_0> exactly: Solid White 991.1 Carrera Cabriolet roof stowed down flush, symmetrical Yachting Blue headrests (do NOT look down into steering wheel or console!), horizontal slatted rear lid, separate CLEAR silver-white LED tail lenses, crisp centered chrome PORSCHE / 911 Carrera badge, PLAIN BLANK DARK CHARCOAL-BLACK REAR PLATE HOLDER in recess, strictly ONE wide oval exhaust tip left and ONE right.",
        [
            ("<IMAGE_0> — Fixed SP180_L Landscape twin (MATCH EXACT EYE-LEVEL STRAIGHT REAR CAR, BLANK DARK REAR PLATE HOLDER, CLEAR LENSES, 2 SINGLE OVAL TIPS, AND DARK GABLED HANGAR!)", "pipeline/work/anchors/SP180_L.png"),
            ("<IMAGE_1> — Blender SP180_P eye-level 9:16 blueprint (STRICT EYE-LEVEL HEIGHT — ZERO HIGH OVERHEAD LOOK-DOWN!)", "pipeline/work/passes/SP180_P_previz.png"),
            ("<IMAGE_2> — Approved SP135_P (MATCH EXACT VERTICAL SCALE & DARK WET LOWER APRON EXPOSURE!)", "pipeline/work/anchors/SP135_P.png"),
        ],
        "pipeline/work/anchors/SP180_P.png",
        "9:16",
    ),
    (
        "SP225_P",
        "DEDICATED 9:16 VERTICAL PORTRAIT REFRAMING OF <IMAGE_0> (fixed SP225_L) with full car cleanly uncropped inside left/right margins (≥6% dark margins), tall dark gabled steel hangar above and dark wet concrete below. "
        "CRITICAL WHEEL CHECK: Preserve the EXACT 20-inch two-tone TEN TWIN-SPOKE (20 spokes total — 10 paired machined silver spokes with dark grey pockets, colour Porsche crest caps, plain SILVER-GREY calipers) from <IMAGE_0> and <IMAGE_1> (photo-08) on BOTH wheels! "
        "Rear-right 225-deg heading, solid white, stowed roof, Yachting Blue seats, clear LED tail lenses, slatted lid, crisp PORSCHE badge, blank dark rear plate holder, strictly single wide oval exhaust tip per side.",
        [
            ("<IMAGE_0> — Fixed SP225_L Landscape twin (MATCH EXACT 10-TWIN-SPOKE 20-SPOKE TURBO WHEELS, SINGLE OVAL TIPS, CLEAR LENSES, DARK HANGAR!)", "pipeline/work/anchors/SP225_L.png"),
            ("<IMAGE_1> — Wilberto wheel photo-08.jpg (EXACT 20-inch 10-twin-spoke 20-spoke Turbo wheel & silver-grey caliper)", "production/refs/listing/photo-08.jpg"),
            ("<IMAGE_2> — Approved SP135_P (MATCH EXACT 9:16 VERTICAL SCALE & DARK WET LOWER APRON!)", "pipeline/work/anchors/SP135_P.png"),
        ],
        "pipeline/work/anchors/SP225_P.png",
        "9:16",
    ),
    (
        "SP270_P",
        "DEDICATED 9:16 VERTICAL PORTRAIT REFRAMING OF <IMAGE_0> (fixed SP270_L) matching <IMAGE_1> (SP270_P_previz): "
        "PURE DEAD-ON 270-DEGREE PASSENGER-SIDE BROADSIDE PROFILE (car nose pointing DIRECTLY RIGHT, tail DIRECTLY LEFT — exact mirror-opposite heading of <IMAGE_2> SP090_P, ZERO rear bumper face or rear badge visible!). "
        "Full car cleanly uncropped inside portrait margins (~84% width, ≥7% margin L/R), tall dark gabled steel hangar & midnight sky above, dark calm wet concrete apron below. "
        "Solid white, roof stowed flush, Yachting Blue seats (zero roll hoops), EXACT 20-inch 10-twin-spoke (20-spoke) Turbo wheels & plain silver-grey calipers, amber right front marker, clear tail lens profile on left, single oval exhaust tip edge on left (NEVER twin pipes!).",
        [
            ("<IMAGE_0> — Fixed SP270_L Landscape twin (PURE DEAD-ON 270-DEG PASSENGER BROADSIDE FACING RIGHT, 10-TWIN-SPOKE WHEELS!)", "pipeline/work/anchors/SP270_L.png"),
            ("<IMAGE_1> — Blender SP270_P 9:16 broadside blueprint (NOSE RIGHT, TAIL LEFT, FULL CAR UNCROPPED!)", "pipeline/work/passes/SP270_P_previz.png"),
            ("<IMAGE_2> — Approved SP090_P (MATCH EXACT 9:16 BROADSIDE SCALE, MARGINS, HANGAR & DARK WET CONCRETE — OPPOSITE HEADING!)", "pipeline/work/anchors/SP090_P.png"),
        ],
        "pipeline/work/anchors/SP270_P.png",
        "9:16",
    ),
]

print("=== STAGE 2: 6 Portrait G3 Fixes ===")
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
    futs = {ex.submit(run_job, j): j[0] for j in stage2}
    for f in concurrent.futures.as_completed(futs):
        lbl = futs[f]
        print(f"[STAGE 2 OK] {lbl}:", f.result(), flush=True)

# =============================================================================
# STAGE 3: K2_P strictly in-place pixel-locked edit of fixed uncropped K1_P!
# =============================================================================
print("=== STAGE 3: K2_P pixel-locked edit of fixed K1_P ===")
k2p_job = (
    "K2_P",
    "STRICT PIXEL-LOCKED IN-PLACE EDIT OF <IMAGE_0> (fixed uncropped K1_P): Keep the exact camera angle, car scale, uncropped left/right margins (≥6% margins), front and rear wheels, single wide oval exhaust tip, clear tail lens, hangar walls, and wet concrete 100% IDENTICAL to <IMAGE_0> everywhere outside the driver door! "
    "Modify ONLY the driver door and cabin interior matching <IMAGE_1> (approved K2_L): swing the white aluminum driver door smoothly outward 65 degrees on its front A-pillar hinge. "
    "MANDATORY ZERO-GLASS CHECK: The frameless side door window is 100% ROLLED ALL THE WAY DOWN INSIDE THE DOOR — STRICTLY ZERO GLASS PANEL, ZERO GLASS TRIANGLE, ZERO GLASS OUTLINE STICKING UP ABOVE THE TOP METAL EDGE OF THE OPEN DOOR! Only pure empty dark night hangar wall behind the top edge of the open door exactly like <IMAGE_1> (K2_L)! "
    "Bolt the white door-mounted side mirror squarely onto the forward upper white outer skin of the swung-open door (leaving the white fender & A-pillar clean with zero mirror left behind), show the Yachting Blue inner door card, perforated Yachting Blue driver bucket seat, Yachting Blue 3-spoke steering wheel with wide satin-silver spokes, brushed silver PDK console, and cast a subtle warm courtesy glow onto the wet dark concrete directly under the open door sill.",
    [
        ("<IMAGE_0> — Fixed uncropped K1_P closed-door base frame (KEEP PIXEL-LOCKED EVERYWHERE OUTSIDE DRIVER DOOR!)", "pipeline/work/anchors/K1_P.png"),
        ("<IMAGE_1> — Approved K2_L open-door reference (MATCH EXACT ZERO-GLASS COMPLETELY LOWERED WINDOW, DOOR-MOUNTED MIRROR, YACHTING BLUE CABIN, AND WARM SILL PUDDLE GLOW!)", "pipeline/work/anchors/K2_L.png"),
    ],
    "pipeline/work/anchors/K2_P.png",
    "9:16",
)
print("[STAGE 3 OK] K2_P:", run_job(k2p_job), flush=True)

RA.make_contact_sheet([(f"{a}_P", f"pipeline/work/anchors/{a}_P.png") for a in RA.P_ORDER], "review/G3/anchors_P_sheet.jpg", cols=4, thumb_w=420)
print("ALL 11 G3 FIXES DONE & CONTACT SHEETS REBUILT!")
