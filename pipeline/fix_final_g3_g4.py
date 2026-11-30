"""Stage A parallel generation: SP225_L (fresh rear-right), K2_P (2 open-top candidates), bridge_left_v3."""
import concurrent.futures
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from pipeline import gen_still as GS

jobs = [
    (
        "SP225_L",
        "PHOTOREALISTIC NOCTURNAL STUDIO AUTOMOTIVE PHOTOGRAPH — STRICT REAR-RIGHT 225-DEGREE THREE-QUARTER VIEW MATCHING THE EXACT HEADING & ORIENTATION OF <IMAGE_0>: "
        "REAR BUMPER & REAR DECK ON THE LEFT SIDE OF THE FRAME, PASSENGER DOOR & FRONT NOSE POINTING AWAY TO THE RIGHT! (STRICTLY PASSENGER-SIDE REAR-RIGHT 225° VIEW — NEVER DRIVER-SIDE!). "
        "Vehicle: Wilberto's exact 2014 Porsche 911 Carrera Cabriolet (991.1 base RWD) inside the EXACT dark gabled corrugated steel aircraft hangar with glowing upper clerestory panes and dark wet concrete airfield apron of <IMAGE_1> (SP270_L) and <IMAGE_2> (SP180_L). "
        "CRITICAL ZERO-DEFECT CHECKS: "
        "(1) SOLID WHITE glossy paint; convertible soft top 100% STOWED COMPLETELY DOWN FLUSH with dark navy tonneau and symmetrical Yachting Blue headrests — STRICTLY ZERO PROTRUDING ROLL HOOPS behind the seats (ignore any humps in <IMAGE_0>; match the flat flush tonneau of <IMAGE_1> and <IMAGE_2>)! "
        "(2) STRICTLY ONE SINGLE WIDE BRUSHED-STEEL OVAL EXHAUST TIP ON THE LEFT AND ONE ON THE RIGHT (2 oval tips total, base 991.1 Carrera matching <IMAGE_2> — STRICTLY NEVER TWIN OR QUAD ROUND PIPES!). "
        "(3) EXACT 20-inch two-tone TEN TWIN-SPOKE (20 spokes total — 10 closely-spaced machined silver twin-spoke pairs with dark anthracite pockets, colour Porsche crest caps, cross-drilled discs, and PLAIN SILVER-GREY brake calipers — NEVER 5-spoke, NEVER red calipers!) matching <IMAGE_1> and <IMAGE_3> (photo-08)! "
        "(4) Separate CLEAR silver-white LED tail-light lenses (NOT red lenses, NO full-width bar), horizontal black slatted engine lid, crisp chrome PORSCHE / 911 Carrera emblem, PLAIN BLANK MATTE DARK CHARCOAL-BLACK rear plate holder (zero text/numbers), amber right front side marker.",
        [
            ("<IMAGE_0> — Blender SP225_L EXACT REAR-RIGHT 225° HEADING BLUEPRINT (REAR BUMPER LEFT, PASSENGER DOOR & NOSE POINTING RIGHT!)", "pipeline/work/passes/SP225_L_previz.png"),
            ("<IMAGE_1> — Approved SP270_L (MATCH EXACT DARK GABLED HANGAR, WET CONCRETE, SOLID WHITE PAINT, FLUSH STOWED ROOF WITH ZERO ROLL HOOPS, AND 10-TWIN-SPOKE 20-SPOKE TURBO WHEELS!)", "pipeline/work/anchors/SP270_L.png"),
            ("<IMAGE_2> — Approved SP180_L (MATCH EXACT SINGLE WIDE OVAL EXHAUST TIPS [2 TOTAL, NEVER TWIN!], CLEAR LED TAIL LENSES, SLATTED LID, CRISP PORSCHE BADGE, AND BLANK DARK CHARCOAL REAR PLATE HOLDER!)", "pipeline/work/anchors/SP180_L.png"),
            ("<IMAGE_3> — Wilberto real wheel close-up photo-08.jpg (EXACT 20-inch 10-twin-spoke 20-spoke Turbo wheel & plain silver-grey caliper!)", "production/refs/listing/photo-08.jpg"),
        ],
        "pipeline/work/anchors/SP225_L.png",
        "16:9",
    ),
    (
        "K2_P_cand1",
        "STRICT PIXEL-LOCKED IN-PLACE EDIT OF <IMAGE_0> (K1_P): THIS IS AN OPEN-TOP CONVERTIBLE CABRIOLET WITH ITS SOFT TOP 100% STOWED DOWN — STRICTLY KEEP THE OPEN-TOP CONVERTIBLE ROOF COMPLETELY DOWN (NEVER ADD A HARDTOP ROOF, NEVER RAISE A BLACK TOP, NEVER RAISE WINDOW GLASS!). "
        "Keep the exact 9:16 portrait framing, camera distance, uncropped left/right margins, front wheel, rear wheel, rear quarter panel, clear LED tail light, single wide oval exhaust tip, slatted engine lid, Yachting Blue headrests, tall dark gabled corrugated steel hangar, and wet concrete 100% PIXEL-LOCKED IDENTICAL to <IMAGE_0> (DO NOT ZOOM, DO NOT SHIFT, DO NOT REFRAME!). "
        "Modify ONLY the white driver door and cabin interior matching <IMAGE_1> (approved K2_L): swing the white aluminum driver door smoothly outward 65 degrees on its front A-pillar hinge with the frameless side door glass 100% ROLLED ALL THE WAY DOWN INSIDE THE DOOR (ZERO glass panel or triangle above the flat horizontal top edge of the open door — pure dark hangar wall behind the door top!). "
        "Bolt the white side mirror onto the forward upper outer skin of the swung-open door (leaving the fender/A-pillar clean with zero duplicate mirror), reveal the Yachting Blue perforated leather cabin (Yachting Blue inner door card, Yachting Blue 3-spoke steering wheel with satin-silver spokes, blue driver seat, brushed-silver PDK console), and cast a subtle warm golden courtesy glow onto the wet dark concrete directly under the open door sill.",
        [
            ("<IMAGE_0> — Approved uncropped open-top K1_P closed-door base frame (KEEP 100% OPEN-TOP CONVERTIBLE & PIXEL-LOCKED EVERYWHERE OUTSIDE DRIVER DOOR!)", "pipeline/work/anchors/K1_P.png"),
            ("<IMAGE_1> — Approved open-top K2_L reference (MATCH EXACT 65-DEG OPEN DOOR, ZERO RAISED WINDOW GLASS, DOOR-MOUNTED MIRROR, YACHTING BLUE CABIN, AND WARM SILL PUDDLE GLOW!)", "pipeline/work/anchors/K2_L.png"),
        ],
        "pipeline/work/anchors/K2_P_cand1.png",
        "9:16",
    ),
    (
        "K2_P_cand2",
        "EXACT IN-PLACE DOOR-OPENING EDIT OF <IMAGE_0> (K1_P): Do NOT change the camera, framing, car size, wheels, rear bumper, tail light, exhaust, stowed convertible top, or dark corrugated hangar in ANY way — keep every pixel outside the driver doorway locked to <IMAGE_0>! "
        "CRITICAL: The car MUST REMAIN AN OPEN-TOP CONVERTIBLE CABRIOLET WITH THE ROOF COMPLETELY STOWED DOWN AND ZERO SIDE WINDOW GLASS RAISED (frameless door window 100% retracted inside the door, open dark night air above the flat top edge of the door!). "
        "ONLY open the white driver door 65 degrees outward on its front hinge (matching <IMAGE_1> K2_L), with the white side mirror attached to the open door, revealing the Yachting Blue leather interior (blue inner door trim, 3-spoke Yachting Blue steering wheel with satin-silver spokes, perforated Yachting Blue bucket seat, brushed-silver PDK center console) and a soft warm golden puddle light glow on the wet dark concrete beneath the open door sill.",
        [
            ("<IMAGE_0> — Approved uncropped open-top K1_P (LOCK FRAMING, WHEELS, OPEN-TOP ROOF-DOWN CABRIOLET SILHOUETTE, HANGAR, AND WET CONCRETE!)", "pipeline/work/anchors/K1_P.png"),
            ("<IMAGE_1> — Approved K2_L open-door reference (MATCH EXACT OPEN DOOR, ZERO GLASS, MIRROR ON DOOR, BLUE INTERIOR, WARM SILL GLOW!)", "pipeline/work/anchors/K2_L.png"),
            ("<IMAGE_2> — Wilberto real open-door interior photo-18.jpg (exact Yachting Blue inner door card, white door sill, perforated blue seat)", "production/refs/listing/photo-18.jpg"),
        ],
        "pipeline/work/anchors/K2_P_cand2.png",
        "9:16",
    ),
    (
        "bridge_left_v3",
        "STRICT IN-PLACE SURGICAL REPAIR OF ONLY THE CENTER SEAM GAP OF <IMAGE_0> (between the driver seatbelt guide on the left and the swung-open white driver door edge on the right): "
        "Keep the Yachting Blue perforated driver seat on the left, the entire open driver door on the right (white trailing edge, Yachting Blue inner door card, satin-silver handle, speaker trim, white side mirror, STRICTLY ZERO RAISED WINDOW GLASS!), and the A-pillar 100% PIXEL-LOCKED to <IMAGE_0>! "
        "Make ONLY TWO clean physical repairs right in the center vertical gap (x=40%..55%): "
        "(1) Give the Yachting Blue rear-quarter interior trim behind the black driver seatbelt a CRISP, SOLID physical boundary ending in a clean white-painted B-pillar door jamb with black rubber weatherstrip and silver striker latch cleanly separating the car body from the dark wet concrete outside — COMPLETELY ELIMINATING the blurry semi-transparent fade of blue leather into the asphalt! "
        "(2) Connect the background dark corrugated steel aircraft hangar wall behind the gap into ONE continuous unbroken horizontal dark steel hangar wall with warm downlights and ONE flat level wet concrete horizon matching the architectural style of <IMAGE_1> (bridge_right_v2)!",
        [
            ("<IMAGE_0> — bridge_left_v2.png (KEEP SEAT & OPEN DRIVER DOOR PIXEL-LOCKED WITH ZERO GLASS; FIX ONLY THE BLURRY QUARTER-PANEL-TO-TARMAC FADE & BROKEN HANGAR WALL IN THE CENTER GAP!)", "pipeline/work/pano/bridge_left_v2.png"),
            ("<IMAGE_1> — bridge_right_v2.png (MATCH THIS CONTINUOUS HORIZONTAL DARK CORRUGATED STEEL HANGAR WALL & LEVEL WET CONCRETE HORIZON!)", "pipeline/work/pano/bridge_right_v2.png"),
        ],
        "pipeline/work/pano/bridge_left_v3.png",
        "1:1",
    ),
]

def run_job(j):
    lbl, pr, rf, out_p, aspect = j
    return GS.generate_still("xai:grok-imagine-image-2.0", pr, rf, out_p, aspect=aspect, image_size="2K", task_label=f"Task9_10 fix {lbl}")

with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
    futs = {ex.submit(run_job, j): j[0] for j in jobs}
    for f in concurrent.futures.as_completed(futs):
        lbl = futs[f]
        print(f"[DONE] {lbl}:", f.result(), flush=True)
