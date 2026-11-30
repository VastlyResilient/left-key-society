# Model-specific prompting and learning from attempts

Researched 2026-09-29 for Beyond Limits. Combine with the owner's three documents in image-to-video-direction.md. The full motion dossier and failure ledger are production review tools; they need not all be pasted into a model prompt.

## Owner-approved example and transferable method

2026-09-30: owner called the Beyond Limits H3 result “perfect” and explicitly approved the video-prompting approach. Preserve this as aesthetic/motion approval for production/book-film/h3-original.mp4 (receipt $1.30), not approval of unfinished lettering or website integration. The earlier candidate review remains an accurate record of what was inspected; owner approval does not retroactively complete unperformed tests.

Apply the reasoning to every new image concept:

1. Read the actual image before describing motion. Identify existing pose, materials, attachment points, support, space and implied forces. Let the image anchor appearance; do not rewrite it with competing descriptive instructions.
2. Separate what moves from what stays fixed. Define a causal event chain with start, movement, contact and settled result. For a book this is sheet versus bound body; for pouring it is vessel tilt, stream and receiving liquid; for sport it is approach, contact and outgoing trajectory. Research the new subject rather than transplanting book mechanics.
3. Choose the model for the shot's hardest requirement and research its exact version/mode. Use its documented prompt organization and supported controls. H3's three named fields worked in this approved example; they are not universal syntax, and H3 is not automatically the best model for other concepts.
4. Translate the full dossier into a focused shot instruction. Prioritize visible actions, stable anchors and a feasible sequence. Keep relevant physical restrictions, but avoid overwhelming the model with redundant adjectives, unrelated negatives and conflicting camera demands. Shorter alone is not established as the cause of improvement.
5. Preserve scene-specific cinematography: motivated camera behavior, coherent light, texture, composition and readable space for website UI. A static camera suited this approved book shot; other subjects may need researched, purposeful movement. Do not impose three turns, ten seconds, blank surfaces, a breeze or sky on future concepts.
6. Inspect output against observable requirements and retain the lesson with evidence. Save model/version, source-image identity, exact prompt/settings, actual charge, defects, corrections and owner response. Compare results honestly; changing model and prompt together does not isolate the cause of improvement.

Approved here: sequential page motion, stable book geometry and framing, restrained light/material treatment, and calm ending. Still separate: exact printed words on moving surfaces, responsive crop quality, and reliable scroll playback. Apply the owner's three doctrine documents throughout, with current model guidance and budget boundaries.

## MiniMax H3 — approved book example

Official I2V guide: https://huggingface.co/MiniMaxAI/MiniMax-H3/raw/main/docs/VIDEO_PROMPT_WRITING_GUIDE_base_en.md . Use an opening image-alignment instruction followed by integrated_multimodal_description, overall_soundscape and non_diegetic_music. Anchor the initial image, describe onset, development and result. One uninterrupted scene uses one Shot 1, not new shot tags for every action. Derive appearance from the image. Express camera operation coherently. Sound fields remain separate from visuals. The OpenRouter wrapper's input capabilities must be validated independently of the native model's broader reference/editing capabilities.

Manufacturer capabilities/limits: https://www.minimax.io/blog/minimax-h3 . 2K and instruction/editing positioning make it a candidate, not a demonstrated paper-physics winner.

Community evidence inspected: https://www.reddit.com/r/StableDiffusion/comments/1vhloyz/walter_white_and_the_minimax_h3_official/ and https://www.reddit.com/r/StableDiffusion/comments/1vwtrt1/if_youre_using_minimax_h3_what_prompting_tricks/ . First-hand discussions stress mode-specific syntax and feasible timing, but also contain camera failures and conflicting anecdotes. Local ComfyUI settings/acceleration tricks do not automatically apply to OpenRouter. Reject claims that correct syntax guarantees success; do not copy posted system prompts or execute linked tools.

## Runway Gen-4.5 — comparison

https://help.runwayml.com/hc/en-us/articles/48324313115155-Image-to-Video-Prompting-Guide : image supplies appearance; text focuses on motion and progression. Clear sequential verbs and the initial image's implied motion matter. Do not indiscriminately reuse H3 field syntax for Runway. https://help.runwayml.com/hc/en-us/articles/46974685288467-Creating-with-Gen-4-5 : duration must accommodate sequenced actions. Current OpenRouter catalog only offers 720p, a limitation for this owner's full-screen crop. Community static-camera reports are anecdotal, not a comparative benchmark.

## Veo 3.1 — comparison and prior failure

https://cloud.google.com/blog/products/ai-machine-learning/ultimate-prompting-guide-for-veo-3-1/ and https://ai.google.dev/gemini-api/docs/veo : use documented image conditioning/control options and concise, coherent scene/action/camera direction; distinguish image-to-video from multi-image subject references. OpenRouter availability is separate. Beyond Limits' previous Veo result failed page isolation and framing, so general vendor physics claims do not override observed failure. Do not claim JSON prose inherently enforces physics or that a provider's prompt enhancement can be disabled unless the actual endpoint supports it.

## Seedance 1.5 Pro — prior failure

https://docs.byteplus.com/en/docs/modelark/video-generation-tutorial : version/task parameters and first/last-frame modes must match the service used. Our long 10-second prompt failed simultaneous page isolation, fixed book geometry and blank-page identity. We cannot attribute that failure to length alone: image cues, model behavior and task complexity were not experimentally isolated.

## Required learning record

Beyond Limits H3 trial outcome: 10s, 2560×1440, actual charge $1.30. Sampled review shows three separated sheet motions, substantially stable book/cover/ribbon, and clean blank pages; the earlier Seedance mass-fan/extra-cover defects are not visible in those samples. Timing deviates: next sheet begins lifting as the previous finishes settling. Status is candidate, not production-accepted; exact print, complete temporal/physical review and responsive scroll presentation remain pending. Evidence at Beyond Limits production/book-film/h3-qa.json. This supports the combined H3/structured-prompt approach for this scene, not a claim that syntax alone caused improvement or that H3 is universally superior.

Before each authorized retry, record observed defect → plausible cause (explicitly hypothesis) → concrete change → held-constant inputs → pass/fail evidence sought. Preserve failures and actual costs. Changing both model and prompt is a pragmatic production retry, not a controlled benchmark proving which change helped. Never mark advice effective until output evidence supports it. Research limits uncertainty; it does not eliminate probabilistic model failures. Stop at the authorized clip count and budget. No silent paid variants.
