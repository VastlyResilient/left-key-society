# Photographic credibility and film continuity

Updated 2026-09-27. The user's twenty-part framework is the starting production specification. The choices and acceptance checks below are practical direction, not proven guarantees of model performance.

## Build a coherent shot before writing adjectives

Specify the commercial purpose, dominant subject and one readable action. Write a compact scene ledger: subject identities, foreground/midground/background, dimensions and contacts, camera location/height/distance, lens/sensor interpretation, focus plane, aperture intent, lighting sources, materials, motion path, text-safe region and final state. Resolve contradictions before generation.

### User framework, operationalized

1. Geometry: consistent world scale, perspective, horizon, vanishing directions, plausible intersections and floor contact. Verify sport markings against an appropriate authoritative source when exact geometry matters; don't guess dimensions.
2. Camera: choose one plausible camera position and route. A dolly changes perspective; a zoom changes field of view. Do not request both as interchangeable words.
3. Lens: choose by distance and framing. Approximate full-frame equivalents: environmental 28–50mm, portrait 50–105mm, phone-like 24–28mm, landscape 20–50mm; these are choices, not mandatory recipes. Avoid face-distorting close wide angles unless intentional.
4. Exposure: believable highlight rolloff and shadow density, restrained dynamic range; avoid independently brightening every subject.
5. Lighting: one coherent system, which may include several motivated practical lights. State key direction, source size, color temperature relationship and falloff. Do not force one lamp onto a naturally multi-source room.
6. Shadows: feet and equipment anchored; shadow direction follows lights and softness follows source geometry. No painted-on halos.
7. Indirect light: subtle bounce and material color spill shared across subjects.
8. Materials: distinguish matte court, felt ball, racquet strings, rubber shoes, knit clothes, skin, metal and glass. Reflections obey scene geometry.
9. Wear: sparse context-appropriate scuffs and variation, not universal grime or a noise overlay.
10. Skin: varied tone/specularity and optically resolvable pores; avoid sharpening pore detail on distant faces.
11. Anatomy: stable joints, believable grip and finger overlap, correct limb ownership and equipment contact; inspect hands at meaningful resolution.
12. Asymmetry: natural small variation in hair, posture and clothing, not malformed faces.
13. Weight: center of mass consistent with support; shoe-floor contact and compression; no sliding planted feet.
14. Fabric: folds follow pose, gravity and tension, with appropriate thickness and seams.
15. Environment: plausible low-level variation and lived-in detail; preserve structural order where architecture requires it.
16. Optics: subtle imperfections only when justified by light and lens. Bloom requires a bright source; aberration is not a universal realism filter.
17. Depth: consistent with lens, aperture, distance and focus; preserve readable scene structure where useful.
18. Composition: motivated photographer position and restrained asymmetry; commercial copy space is intentional, not arbitrary empty space.
19. Color: natural skin separation, restrained saturation, nuanced highlights/shadows; grade scene-wide rather than giving each object a different look.
20. Coherence: reconcile time, weather, practical light, clothing, reflections, materials, exposure, pose and space into the same moment.

## Improvements beyond the still-image checklist

- Temporal identity: same face, proportions, clothing seams, racquet shape/string pattern, ball count, architecture and court lines throughout. Track persistent landmarks at beginning, middle and end and at occlusions.
- Causal motion: acceleration, weight transfer, impact and follow-through have a plausible order. For a tennis contact shot, require a single identifiable ball trajectory and credible contact; if defective, simplify the shot or request an authorized revision, not hide the error with blur.
- Occlusion: objects disappear only behind something or beyond frame and return with the same identity. Reflections move consistently.
- Camera feasibility: no passage through a net, wall or person; constant lens unless a motivated change is specified; no unexplained focus breathing or horizon drift.
- Complexity budget: one main action and one main camera move per short generated shot by default. Several sports belong in separately planned scenes, not a magical morph between facilities presented as documentary footage.
- Pause quality: every important scroll stop must work as a still. Keep motion blur compatible with scrubbing; do not make a full fast rally the only available readable frame.
- Website geometry: record desktop and mobile safe regions separately. Keep headline and CTA out of faces, racquets, ball paths and bright lights. No titles, logos, reviews or buttons burned into generated pixels.
- Reversal: film seeks backward when the user reverses scroll. Avoid irreversible cause/effect that looks absurd in reverse where possible; camera-led exploration tolerates reversal better than impacts or spills.
- Provenance: document synthetic advertising scenes internally; use appropriate public context where footage could reasonably be mistaken for evidence of specific premises, people or outcomes. Realism is an aesthetic objective, not a license for false factual claims.

## Prompt construction

STILL: Purpose and crop → one subject/action state → scene layout and persistent landmarks → camera/lens/focus → coherent lighting → a few material/contact details → copy-safe region → relevant exclusions.

MOTION from image: Start with the inspected frame. Describe what changes, direction, speed, camera path, start/end state and invariants. Avoid repeatedly describing already fixed appearance or injecting a contradictory action. Write positively where the model's guide recommends it; negative fields are model-specific, not universal.

Example NHHR-inspired keyframe direction (creative scene, not a documented venue):
"Photographic commercial sports frame in a plausible indoor Connecticut community tennis club. Blue-green matte court, geometrically consistent white lines and taut net, dark burgundy curtain accents. One adult recreational player on the right, racquet held naturally in a ready position, grounded shoes and relaxed asymmetric posture. Camera around chest height outside the playing path, moderate 35mm-equivalent field of view, enough depth for net and court structure to remain recognizable. Broad overhead practical light with coherent soft contact shadows, subtle reflected court color, natural skin and fabric texture. Understated photographic contrast. Keep the left portion quiet and darker for separate HTML typography. No signage, fabricated trophies, text or UI in the image."

For purposeful sports action, use the shot-contract and causal-motion process in [physical-action-direction.md](physical-action-direction.md). The earlier ready-position weight-shift example was rejected by the owner as semantically weak for a hero film and is retired.

## Acceptance

Inspect the still at intended desktop/mobile crops. Inspect video endpoints, evenly spaced samples AND dense samples around contacts, occlusions and transitions; watch normal-speed motion when tooling supports it. Then inspect actual scroll seeking forward/reverse, including fast input and held intermediate frames. Reject material identity drift, extra/missing limbs or objects, warped court lines, floating contact, impossible ball motion, flicker, text contamination or unsafe copy contrast. Log specific failures. A schema validator is not a realism test. Revisions consuming money need new authorization.

## Primary source grounding

- [Google DeepMind Veo prompt guide](https://deepmind.google/models/veo/prompt-guide/): use framing, camera movement, lighting, location and action as deliberate direction.
- [Runway image-to-video guide](https://help.runwayml.com/hc/en-us/articles/48324313115155-Image-to-Video-Prompting-Guide): the input frame anchors appearance; motion prompts explain change. Input artifacts can persist or intensify. Use this as model-specific guidance, not proof of identical OpenRouter behavior.

The geometry, continuity and quality-gating additions are our production synthesis of the user's requirements; NHHR paid generations have exposed trajectory failures; these rules reduce ambiguity and enforce rejection, but do not establish a measured generation success rate.
