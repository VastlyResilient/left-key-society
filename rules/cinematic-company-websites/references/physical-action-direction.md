# Physical action direction and release gate

Owner requirement, added2026-09-28 after NHHR's first forehand clip failed ball-trajectory review. This is a permanent production process, not a guarantee that a model can obey physics. Read before every realistic video generation involving meaningful movement, contact or transformation. Detailed means unambiguous observable instructions, not more adjectives.

## Sources and limits
Reviewed2026-09-28:
- MiniMax's own H3 guide: https://huggingface.co/MiniMaxAI/MiniMax-H3/raw/main/docs/VIDEO_PROMPT_WRITING_GUIDE_base_en.md . It structures first-frame development as initial state, onset, progression and result, with consistent scene anchors and explicit camera behavior. Its full audiovisual prompt syntax is not proof of identical parsing by OpenRouter's Hailuo3Max wrapper; use supported API fields, and treat application to Max as an adaptation.
- Runway's Gen4.5 guide: https://help.runwayml.com/hc/en-us/articles/48324313115155-Image-to-Video-Prompting-Guide . It emphasizes motion-focused image-to-video direction, compatibility between starting-image cues and requested motion, and ordered actions. These are useful cross-model production principles, not measured Hailuo performance claims.
- USTA forehand instruction: https://www.usta.com/en/home/improve/tips-and-instruction/national/learning-the-basics--forehand.html . Domain grounding for a forehand; a reference is not validation of generated technique.

The release rules below are our production synthesis and the owner's requirements. Do not claim a studio credential, a statistical success rate, or an industry-wide guarantee.

## Preflight: a scene must be possible before it is beautiful
Write a shot contract before writing the model prompt:
- Business meaning and a concrete viewer takeaway; one recognizable action and resolved ending.
- Starting frame inspected for anatomy, geometry, existing object positions and implied movement. Preserve a compatible frame; recompose only when necessary, not by contradicting it in prose.
- Stable object ledger: each person/prop, handedness, starting location, material, permitted motion and expected final state. Separate a static basket of balls from the single active ball.
- Coordinate frame: fixed camera versus moving camera; world-space toward/away from subject; screen-space path only if camera is fixed and geometry supports it. Do not demand the same screen direction if a camera orbit would reverse it.
- Event chain: state before event → contact/force/source → visible consequence → recovery. Identify where velocity/direction may change and why. Distinguish vertical bounce from reversal of horizontal travel.
- Duration budget: use actual feasible motion plus short anticipation/recovery. Do not make a fast ball float to fill a long clip. Do not overconstrain a pose so natural follow-through becomes impossible.
- Occlusion: identify expected brief occlusion and where an object reappears; object permanence still applies. Choose a camera that exposes critical contact rather than hiding a bad action behind a body.
- Exposure/lens/lighting coherent with the reference; mild believable motion blur, no artificial glow, excessive dust or unnecessary focus effects. Protect text space in desktop/mobile crops.

## Prompt assembly
Use clean natural language in ordered blocks: reference anchor; camera and composition; chronological action; contact/causality rules; identity/environment invariants; final state. Include only relevant restrictions. Bind each defect prevention to a visible behavior: 'one active ball keeps traveling toward the player after its bounce; it reverses toward the far court only when struck' is useful; 'ultra-realistic masterpiece, no AI slop' is not an operational instruction.

Do not use unsupported negative_prompt, physics, reference-video or seed fields. Verify the live model schema. Do not disable provider watermarks to improve appearance. If model-specific guidance advises positive direction, express the desired physical behavior positively while keeping hard rejection rules in the production checklist.

## Industry-specific causality examples (adapt, don't paste all)
- Racquet sports: ball approach → one court bounce → continued approach → visible string/paddle contact → outgoing path → landing/recovery. Grip, racket plane, stance and body rotation remain compatible.
- Restaurant: container tilts → continuous stream follows gravity → liquid accumulates; hands grip utensils; ingredient is cut only at blade contact; steam emanates from a plausible hot surface. No vanishing food or self-refilling glass.
- Barber/salon: hand guides actual tool near a defined region; blade/scissor movement causes the change there, in a plausible amount of time. Hair does not grow, disappear or change whole styles spontaneously. Avoid unsafe tool proximity.
- Automotive/transport: tire rotation and ground speed agree, contact patches stay grounded, turn direction and body motion align; reflections track environment. No sliding parked cars or morphing badges.
- Fitness: load remains attached to hands/machine, joints track plausibly, center of mass and floor contact support the exercise, complete one controlled repetition. No elastic weights or instantaneous physique change.
- Architecture/property: straight fixed structure, coherent perspective/parallax, camera cannot pass through solids; glass/reflections consistent. Do not invent factual facility features as documentary evidence.
- Manufacturing/product: tool engages before material changes, components remain attached until a separation event, labels stay stable, product proportions remain fixed.

## Hard release restrictions
Block installation/delivery as accepted if ANY material defect occurs:
1. Unmotivated direction reversal, acceleration, hovering or gravity contradiction.
2. Missed contact, impact before touch, interpenetration, disappearing/duplicating active objects.
3. Extra/missing/merging anatomy, grip drift, foot skating, implausible joint motion or unsafe technique.
4. Identity, wardrobe, prop, architecture or lighting changes without a specified event.
5. Fake-looking exaggerated particles, plastic skin, unstable textures, unnatural reflections, flicker or unwanted text.
6. Story lacks a readable purpose or resolution; crucial action cannot be judged because it is hidden or too blurred.
7. Text-safe framing fails in actual website crops, or the ending cannot hold as a calm freeze.

These are acceptance restrictions enforced by the workflow, not hard constraints the generation model can be assumed to execute. A successful API response is never a creative pass.

## Inspection and retry discipline
Review full-frame footage at normal speed when available; inspect all frames around contacts and discontinuities, not only a sparse contact sheet. Log times/frame numbers for approach, bounce, contact, outgoing path and recovery. Inspect the ball/hand/tool at its original pixel resolution. Check forwards first; reverse scrubbing intentionally reverses time and must not be mistaken for a forward physics defect. Inspect desktop/mobile and held-frame readability separately.

Maintain an explicit QA record with source clip hash, rejected/pending/accepted state, critical event times, per-check findings and evidence paths. Unknown is not passed. Keep rejected footage and receipts separate. Never silently install a clip just because it cost money.

If generative physics fails again, change production method rather than endlessly elaborating negative instructions: domain-correct real/licensed footage, intentionally tracked 3D/composited action, or a simpler clearly identified drill. Compositing must preserve contact, perspective, scale, blur and occlusion; it cannot just paint a better ball over an impossible player. No extra paid variant or fallback model without a new approval. Report every actual charge, including rejected clips.

### Fail-closed record validation
Run `python3 scripts/check_video_release.py <review.json>` before installing a generated video (or implement an equivalent gate in the project). Review fields: status, absolute clip path, sha256, checks, events and evidence. Required check keys are listed in the script. Each check has result and finding; each event has time_seconds and finding; evidence contains existing inspection file paths. Unknown/fail/pending blocks release. The script verifies review completeness and clip identity, not visual truth: never fabricate pass findings to satisfy it. An assistant's review is not an actual human panel review; label review provenance honestly.

## Narrative causality: source, counterpart and destination
Added after owner review of NHHR return-v2: the user liked the action but correctly identified the missing opponent. Preserve that aesthetic feedback without silently changing the earlier technical contact finding into a pass.

Before generating, answer concretely: who acts; with whom or for whom; what initiates the action; where each moving object originates; what path connects cause and effect; who/what receives the result; what happens next. A two-person activity requires the counterpart to be visually established or an explicit credible off-screen setup. Never invent a projectile from an empty background and call it a rally. The same rule applies to a waiter serving a guest, a barber cutting a client's hair, a coach instructing a trainee, a driver boarding a passenger, or a machine feeding a product.

Define initial possession/contact and final recipient readiness. For NHHR, show a far-side tennis partner in the starting frame, their initiating stroke, the foreground player's return toward that partner, and the partner tracking/repositioning for the incoming return. Keep two stable people and one active ball. Do not add a partner spontaneously halfway through the video. If an essential entity is missing from the starting reference, edit/review the keyframe first rather than relying on motion prompting to invent it. Do not imply unrelated reference-image details establish the causal event.

Run a silent-viewer test: can someone watching without copy explain what happened and why? Check the whole frame AND the actual mobile crop and text overlays: if the necessary source/recipient is cropped out or covered, the story still fails in that presentation. Reframe or adapt the presentation explicitly. This check is separate from plausible physics; passing either one alone does not satisfy the requirement.


## Paired endpoints and editorial repair — owner-approved EGP lesson, October 15, 2026

When a generated physical action repeatedly misses its final geometry, consider inspected first-and-last-frame guidance on a model that explicitly supports both. Compare camera, object size, contact points, people, lighting and every prop across endpoints before spending. Remove newly invented endpoint objects (EGP's unwanted rear-view mirror) before interpolation. Endpoints improve control; they do not certify the transition.

Independently review the generated middle and ending, not just supplied frames. EGP's paired frames improved windshield seating but produced suction cups sliding across stationary glass afterward. Preserve the failed original and receipt. If the action genuinely completes before a later defect, a separately reviewed temporal edit may end at that completed state and hold it. Never crop away an unresolved installation, hide earlier failure, or claim an incomplete action finished. Record exact cutoff, hold duration, source/edit hashes and reviewer findings. A trim is not an automatic pass.

Separate candidate plausibility, browser playback, site-crop/motion verification and owner acceptance. State sampling/full-speed limits honestly. After candidate repair, continue authorized integration, desktop/mobile forward-and-reverse scroll tests, independent rendered review and deployed checks; do not stop at a generated asset when the request is a finished website. No automatic additional paid submissions.

Before video submission, verify every published reference image is accessible and byte-identical to the inspected local file. Prefer immutable references. Record each attempt before POST; preserve HTTP failures and never retry ambiguous submissions automatically. Film preparation must require an explicitly reviewed source/hash and write to a fresh staging directory, never default to old or rejected footage.
