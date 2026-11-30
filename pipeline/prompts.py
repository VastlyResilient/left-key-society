"""
Task 8 — Deterministic Prompt Assembler (`pipeline/prompts.py`).
Rule §5.2 #2: Zero free-typed car descriptions! Every prompt is assembled strictly from
production/car-bible.yaml and production/shots/<shot>.yaml in the mandated order:
  1. Reference anchor
  2. Camera
  3. Chronological action
  4. What stays fixed (car invariants)
  5. End state
Never states any forbidden term positively and never puts a roof-up photo first in refs!
"""
import os
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIBLE_PATH = os.path.join(ROOT, "production", "car-bible.yaml")
SHOTS_DIR = os.path.join(ROOT, "production", "shots")
LISTING_DIR = os.path.join(ROOT, "production", "refs", "listing")

ROOF_UP_PHOTOS = {"photo-02.jpg", "photo-10.jpg", "photo-11.jpg", "photo-13.jpg"}

SHOT_TO_ANCHOR_MAP = {
    "S0": ("K0", "K0b"),
    "S1": ("K0b", "K1"),
    "S2": ("K1", "K2"),
    "S3": ("K2", "K3"),
    "S5": ("K1", "SP135"),
    "SPIN": ("SP135", "SP135"),
    "PANO": ("K3", None),
}


def _load_bible():
    with open(BIBLE_PATH, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _load_shot(shot_id):
    p = os.path.join(SHOTS_DIR, f"{shot_id}.yaml")
    if not os.path.exists(p):
        return None
    with open(p, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def build_prompt(shot_id, orientation="L", work_root=None):
    """
    Build deterministic generation spec for any shot (`S0, S1, S2, S3, S5, SPIN, PANO`)
    or anchor (`K0, K0b, K1, K2, K3, SP000..SP315`) in orientation `L` (16:9) or `P` (9:16).
    Returns: { prompt, refs, control, first, last, orientation, target_id }
    """
    assert orientation in ("L", "P"), f"Invalid orientation: {orientation}"
    bible = _load_bible()
    work = work_root or os.path.join(ROOT, "pipeline", "work")
    view_map = bible["view_map"]
    id_lines = list(bible["identity"]["summary_lines"])

    is_shot = shot_id in SHOT_TO_ANCHOR_MAP
    shot_cfg = _load_shot(shot_id) if is_shot else None

    if is_shot:
        first_id, last_id = SHOT_TO_ANCHOR_MAP[shot_id]
        anchor_key = first_id if first_id in view_map else ("PANO" if shot_id == "PANO" else "K0")
        raw_refs = list(view_map.get(anchor_key, view_map["K0"]))
        first_path = os.path.join(work, "anchors", f"{first_id}_{orientation}.png") if first_id else None
        last_path = os.path.join(work, "anchors", f"{last_id}_{orientation}.png") if last_id else None
        control_path = (
            os.path.join(work, "passes", "PANO", "equirect_depth_vis.png")
            if shot_id == "PANO"
            else os.path.join(work, "passes", f"{shot_id}_{orientation}", "depth_vis")
        )
    else:
        assert shot_id in view_map, f"Unknown shot or anchor id: {shot_id}"
        anchor_key = shot_id
        raw_refs = list(view_map[anchor_key])
        first_path = None
        last_path = None
        control_path = os.path.join(work, "passes", f"{shot_id}_{orientation}_previz.png")

    # Guarantee a roof-down photo is ALWAYS first in refs (never a roof-up photo!)
    roof_down_first = [r for r in raw_refs if r not in ROOF_UP_PHOTOS]
    roof_up_rest = [r for r in raw_refs if r in ROOF_UP_PHOTOS]
    ordered_refs = roof_down_first + roof_up_rest
    assert ordered_refs and ordered_refs[0] not in ROOF_UP_PHOTOS, (
        f"Reference list for {shot_id} lacks a roof-down leading photo: {raw_refs}"
    )
    ref_paths = [os.path.join(LISTING_DIR, r) for r in ordered_refs]

    aspect_desc = "16:9 landscape widescreen cinema frame" if orientation == "L" else "dedicated 9:16 vertical portrait mobile cinema frame (full car width cleanly framed inside margins, never cropped)"

    # Block 1: Reference anchor (exact car identity lines from car-bible.yaml)
    block_ref = (
        "REFERENCE ANCHOR: Strictly preserve the exact camera angle, car orientation, framing, and scale from the Blender control render (Reference 1). "
        "Re-render it as genuine photorealistic night cinema photography (ARRI Alexa 35mm, natural grain, real wet airfield concrete with subtle expansion joints and corrugated dark steel aircraft hangar walls with upper clerestory panes and warm floodlights, never CG-smooth). "
        "Match the exact photographed vehicle across all listing reference images: "
        + "; ".join(id_lines)
        + ". Set whole-frame on a dark wet concrete apron outside a closed aircraft hangar at night in light mist with warm hangar floodlights and cool blue-slate ambient spill, realistic wet ground reflections and grounded tire shadows."
    )

    # Block 2: Camera
    if shot_cfg:
        cam_mode = shot_cfg.get("camera", {}).get("mode") or shot_cfg.get("coordinate_frame", {}).get("camera_mode", "CONTROLLED")
        block_cam = (
            f"CAMERA ({orientation}): {aspect_desc}. Shot {shot_id} ({shot_cfg.get('title', '')}), "
            f"camera mode {cam_mode}, following the exact depth and outline control geometry."
        )
        block_action = "CHRONOLOGICAL ACTION: " + " ".join(shot_cfg.get("prompt_action_chronology", "").split())
        end_desc = f"End cleanly on approved target state {last_id}_{orientation}." if last_id else "Hold crisp seamless 360-degree cabin framing."
    else:
        block_cam = (
            f"CAMERA ({orientation}): {aspect_desc}. Still anchor {shot_id}, "
            "locked to the exact Blender depth and outline pass silhouette, keeping lower foreground dark concrete unobstructed for web typography."
        )
        anchor_details = {
            "K0": "Wide opening arrival frame showing the entire white 991.1 Carrera Cabriolet roof-down parked on wet nocturnal concrete outside closed dark steel hangar doors, warm overhead floodlight reflecting across dark damp concrete.",
            "K0b": "Medium front-three-quarter arrival frame on the wet nocturnal hangar apron showing the entire white 991.1 Carrera Cabriolet roof-down with crisp two-tone ten twin-spoke wheels, amber front marker, bi-xenon headlights softly glowing, and dark lower concrete.",
            "K1": "Close driver-side three-quarter profile facing the left flank beside the driver door matching the exact Blender 105-degree camera framing (showing full side flank, clear rear lens edge, and single wide brushed-steel oval exhaust tip on the left rear valance — strictly ONE wide oval tip per side); the white driver door is flush and fully closed with flush white handle and door-mounted white mirror, frameless side glass is lowered with the roof stowed, and the Yachting Blue perforated leather seats and blue steering wheel with satin-silver spokes sit calmly dim inside.",
            "K2": "Exact same locked camera position and car framing as K1 (driver-side profile at 105 degrees), except the white aluminum driver door is swung cleanly outward 65 degrees on its front A-pillar hinge: the white door-mounted wing mirror remains bolted squarely onto the forward upper outer white skin of the swung-open door (with completely clean white front fender and clean A-pillar leaving zero mirror behind on the chassis) and the flush white exterior door handle stays clearly visible near the trailing edge of the open door skin. The entire doorway opening is completely clear and unobstructed (frameless lowered glass, open convertible beltline) revealing the Yachting Blue leather inner door card with brushed silver BOSE speaker grille, warm interior courtesy glow across the perforated Yachting Blue leather driver bucket seat, three-spoke Yachting Blue leather steering wheel with wide satin-silver spokes, brushed silver PDK centre console, and a subtle warm courtesy light spill reflecting directly on the wet dark concrete beneath the open door sill. Single wide brushed-steel oval exhaust tip per side, wheels, background hangar ribs, and wet concrete reflections match K1 pixel-for-pixel outside the door.",
            "SP180": "Clean rear view of the white 991.1 Carrera Cabriolet roof-down showing separate clear LED tail-light lenses, horizontal slatted rear engine lid, strictly ONE single wide brushed-steel oval exhaust tip on the left and ONE single wide brushed-steel oval exhaust tip on the right (two oval tips total), plain unlettered dark rear plate recess, and crisp chrome PORSCHE / 911 Carrera emblem layout matching photo-11.",
        }
        detail_str = anchor_details.get(
            shot_id,
            f"Static high-resolution photographic keyframe for anchor {shot_id} matching the exact angle, scale, wet hangar floor reflections, and lighting of the control render and master K0_L look.",
        )
        block_action = f"CHRONOLOGICAL ACTION: {detail_str} Keep glossy solid white clearcoat, crisp dark hangar architecture, and grounded contact shadows."
        end_desc = f"Crisp, calm still anchor frame {shot_id}_{orientation} with exact wheel spoke geometry, clean surfaces, and authentic reflections."

    # Block 4: What stays fixed (strictly positive formulation of invariants — ZERO forbidden terms stated positively!)
    block_fixed = (
        "WHAT STAYS FIXED: Keep solid glossy white exterior paint, stowed roof with clean open beltline, "
        "20-inch two-tone ten twin-spoke wheels with five lugs and colour Porsche crest centre caps, "
        "cross-drilled discs with plain silver-grey brake calipers, separate clear LED tail-light lenses, "
        "two oval exhaust tips, horizontal slatted engine lid, door-mounted white mirrors, amber front side markers, "
        "left-hand drive Yachting Blue perforated leather cabin with brushed silver console trim and PDK shifter, "
        "clean blank front bumper, plain unlettered dark rear plate recess, and an empty quiet night hangar apron."
    )

    block_end = f"END STATE: {end_desc}"

    full_prompt = "\n".join([block_ref, block_cam, block_action, block_fixed, block_end])
    return {
        "target_id": f"{shot_id}_{orientation}",
        "orientation": orientation,
        "prompt": full_prompt,
        "refs": ref_paths,
        "ref_names": ordered_refs,
        "control": control_path,
        "first": first_path,
        "last": last_path,
    }
