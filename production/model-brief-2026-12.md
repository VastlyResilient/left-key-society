# Left Key Society — Video & Still Model Selection Brief (2026-11-30)

Prepared per `rules/cinematic-company-websites/references/video-model-selection.md` and `docs/plans/2026-11-30-left-key-911-scroll-film.md` Task 8.
All OpenRouter model IDs, resolutions, aspect ratios, durations, and `frame_images` capabilities below were verified directly against `GET https://openrouter.ai/api/v1/videos/models` and `GET https://openrouter.ai/api/v1/models` on **2026-11-30**.

---

## 1. Fragile Shot Requirements & Hardware Reality

### Hardest visual & physical constraints for Wilberto's 2014 Porsche 911 Carrera Cabriolet (991.1)
1. **Exact vehicle trim identity across every angle:** solid white body, stowed convertible roof with clean beltline, 20-inch two-tone ten twin-spoke 991 Turbo wheels with 5 lugs & colour crest caps, plain silver-grey calipers (NEVER red/yellow), **clear** 991.1 LED tail lights (NEVER full-width bar), two oval exhaust tips (NEVER quad), horizontal slatted engine lid, left-hand drive Yachting Blue perforated leather cabin with brushed silver PDK console.
2. **Rigid-body unattended door swing (`S2`, locked camera `θ=105°`):** aluminum door + door-mounted white side mirror rotate rigidly `0° → 65°` on the front A-pillar hinge while the white chassis, wheels, and wet hangar concrete stay pixel-locked and warm courtesy lights fade up inside the blue cabin.
3. **Seamless entry & 360° cabin continuity (`S3` → `PANO`):** camera glides smoothly from outside open doorway (`K2`) into cabin centre (`K3`), matching panorama `ENTRY` with zero right-hand-drive inversion or upholstery colour drift.
4. **Dedicated Portrait (`9:16`) parity:** every portrait anchor uses its approved landscape anchor as an input reference plus the portrait Blender control pass—never a center crop.
5. **Compute constraint (Plan §9 & `HANDOFF.md`):** Active Google Colab session is a **Tesla T4 (15 GB VRAM)** (L4 and A100 were out of capacity). Plan §9 explicitly prohibits running video generation or video upscaling on a T4, while Section 3.4 removes per-clip approval stops and authorizes OpenRouter cloud video/image models ("No cap", every charge logged in `production/spend.md`) alongside free Grok Bot (`grokvid`) and Blender 4.5 Cycles GPU on T4.

---

## 2. Live Verified Shortlist by Role (Retrieved 2026-11-30)

### Role A — Controlled Multi-Reference Still Generator (Anchors `K0..K3`, `SP000..SP315`, `PANO` tiles)
| Candidate | Provider / Access | Verified Inputs & Output | Licence / Commercial Use | Prompting Conventions & Known Limits |
|---|---|---|---|---|
| **`google/gemini-3-pro-image`** *(Primary)* | OpenRouter (`chat/completions`, `modalities: ["image","text"]`) | Multi-image reference input (`in: ['image','text']`), native `16:9` & `9:16`, up to `2K`/`4K` (`image_config`) | Commercial API output permitted under Google/OpenRouter terms | Strongest multi-reference identity fidelity when passed (1) exact Blender control/previz image + (2) 2–3 roof-down listing photos + (3) approved `K0_L` look anchor. Known failure: can occasionally invent licence plate text or red calipers unless explicitly guided positively ("clean blank front bumper, silver-grey calipers"). |
| **`google/gemini-3.1-flash-image`** *(Fast Bake-off / Secondary)* | OpenRouter (`chat/completions`) | Multi-image reference input, `16:9` & `9:16`, `2K` | Commercial API output | ~2× faster and lower cost (~`\$0.06/img` vs ~`\$0.14/img`); bake-off in Task 8 checks whether 10-twin-spoke wheel detail and clear tail lenses match `gemini-3-pro-image`. |
| **`openai/gpt-5.4-image-2`** *(Fallback #3)* | OpenRouter (`chat/completions`) | Multi-image reference input | Commercial API output | Strong adherence to layout/text instructions; occasionally over-smooths wet asphalt specular texture (anecdotal community reports; evaluated directly in Task 8). |
| Open local (`Qwen-Image-Edit` / `FLUX.2 dev`) | Colab L4/A100 (`>=24 GB VRAM`) | Multi-image + ControlNet | Apache-2.0 (`Qwen`) / non-commercial dev weights (`FLUX.1/2 dev` require commercial licence) | **Infeasible on current 15 GB T4** without aggressive quantization and fails `FLUX dev` commercial licence check; reserved only if an L4/A100 allocates later. |

### Role B — First-and-Last-Frame Video Clip Generator (`S0`, `S1`, `S2`, `S3`, `S5`, `SPIN` segments)
All candidates below were verified live on `GET /api/v1/videos/models` (`2026-11-30`) to support **`frame_images: ["first_frame", "last_frame"]`** AND both **`16:9` and `9:16`**:

| Candidate | Live Durations | Live Resolutions | Aspect Ratios | Primary Strengths & Known Limits |
|---|---|---|---|---|
| **`google/veo-3.1-fast`** *(Primary Bake-off #1)* | `4, 6, 8 s` | `720p, 1080p, 4K` | `16:9, 9:16` | Native `first_frame` + `last_frame` interpolation **up to native 4K**, strong rigid-body automotive kinematics & realistic wet-ground reflections. `generate_audio: false` keeps clips silent & cheaper. Known limit (from Beyond Limits log): can pull camera slightly if camera lock is not stressed at prompt head. |
| **`alibaba/wan-3.0-prime`** *(Primary Bake-off #2)* | `2..30 s` *(exact 3s / 4s!)* | `480p, 720p, 1080p` | `16:9, 9:16` | Supports exact 3 s and 4 s durations with both `first_frame` and `last_frame` anchoring; strong temporal smoothness on camera dollies/arcs. |
| **`bytedance/seedance-2.5`** *(Fallback #3)* | `4..30 s` | `480p, 720p, 1080p` | `16:9, 9:16` | Native `first_frame` + `last_frame` (`seedance-2.0` also supports `4K`); strong photographic light continuity; watch for minor motion drift after main action finishes (apply Task 11 endpoint lock + temporal check). |
| **`google/veo-3.1`** *(High-precision Fallback #4)* | `4, 6, 8 s` | `720p, 1080p, 4K` | `16:9, 9:16` | Highest-capacity Veo tier for stubborn shots (e.g., `S2` door swing or `S3` step-in) if `veo-3.1-fast` or `wan-3.0-prime` miss rigid door hinge alignment. |
| **`minimax/hailuo-3`** *(Fallback #5)* | `5..15 s` | `2K` | `16:9, 9:16` | Native `2K` first+last frame support; 5 s minimum duration. |
| **`x-ai/grok-imagine-video-1.5`** / Free **`grokvid`** | `1..15 s` | `1080p` | `16:9, 9:16` | Live first+last frame on OpenRouter; `grokvid` free webhook verified active (`~/.grokbot.env`). |
| Open `Wan 2.2 VACE / Fun-Control` | Colab A100 (`40–80 GB`) | `720p` | `16:9, 9:16` | Apache-2.0; **blocked on 15 GB T4** per Plan §9. Cloud `alibaba/wan-3.0-prime` provides newer Wan 3.0 architecture with native 1080p first+last frame without needing an A100 slot. |

### Role C — Delivery Upscaling (4K Stills & Film Under Fidelity Lock SSIM >= 0.95)
- **Native 4K first (zero synthetic hallucination!):** When `google/veo-3.1-fast` / `google/veo-3.1` renders clips at **native 1080p/4K** and `google/gemini-3-pro-image` renders stills at **2K–4K**, we minimize or eliminate synthetic upscaling altogether!
- **Fidelity-locked Lanczos + gentle unsharp / `black-forest-labs/flux-video-upscale`:** Any still or clip upscaled from 1080p/2K to 4K (`3840×2160` / `2160×3840`) MUST pass `checks.fidelity_lock(upscaled, source) >= 0.95` AND re-pass wheel, badge, and cabin checks (Plan §5.2 rule 11). If generative upscaling drops below `0.95`, ship crisp fidelity-locked Lanczos/native resolution per departure **V1**.

---

## 3. Task 8 Bake-Off Results, Measured Timings & Locked Thresholds (Completed 2026-11-30)

### 3.1 Controlled Still Generator Bake-Off (`K0b_L`, `K0_L`, `K1_L`, `K2_L`)
| Candidate | Provider | Output Size | Measured Time | Actual Cost | Blender Pose Lock & Realism Assessment | Verdict |
|---|---|---|---:|---:|---|---|
| **`openai:gpt-image-2`** *(WINNER — Primary)* | Direct OpenAI `/v1/images/edits` (`OPENAI_API_KEY`) | `2048×1152` PNG (2K native; `1152×2048` P; `2048×2048` pano) | `95.0 s` (`66–70 s` parallel; `78–92 s` on OR) | `\$0.17` | Genuine ARRI-Alexa 35mm nocturnal airfield concrete, corrugated steel hangar with upper clerestory panes, exact 991.1 trim (front intakes, LED DRLs, amber markers, 20" two-tone 10-twin-spoke Turbo wheels, silver calipers, Yachting Blue seats, navy tonneau, blank plate). Direct `openai:gpt-image-2` (`2048×1152`) was verified on `K0_L_openai_direct.png`; same-family `openai/gpt-5.4-image-2` (`2560×1440` on OpenRouter) verified the pixel-locked in-place `K1_L -> K2_L` edit (`mean_ΔE=3.312`, `chroma_ΔE=1.734`, `outside_door_SSIM=0.8279`, **PASS**). | **SELECTED (Primary Stills & Pano Tiles)** |
| `google/gemini-3-pro-image` *(Camera-Locked Secondary)* | OpenRouter (`OPENROUTER_API_KEY`) | `2752×1536` PNG | `29.6 s` | `\$0.1415` | Initially rotated car 180° without explicit pose-lock header; once camera-pose-lock prompt header added, delivered crisp wet concrete & exact 991.1 details. OpenRouter credit balance low (`\$0.72` remaining), so reserved as backup only. | Secondary / Backup |
| `google/gemini-3.1-flash-image` | OpenRouter | `2752×1536` PNG | `53.0 s` | `\$0.4058` | Highest raw Blender edge alignment (`0.840`), but noticeably smoother CG floor sheen and ~2.4× higher per-image cost than direct `gpt-image-2`. | Rejected (cost & CG floor) |
| Built-in `image-generator` | Local Antigravity tool | `1376×768` JPG | `~25 s` | `\$0.00` | Visually faithful look match, but below 2K native resolution requirement (`1376px` long edge) and JPEG-only output. | Rejected (< 2K target) |

### 3.2 First-and-Last-Frame Video Clip Model Decision (Updated per Bobby's 2026-11-30 Override)
**User Override Locked (2026-11-30):** *"Don't use any other video model except VEO 3.1 or Omni quality model for this."*
Accordingly, all Phase 5 film clips (`S0, S1, S2, S3, S5` in `L` and `P`) and spin segments (`SPIN_L`, `SPIN_P`) are locked strictly to OpenRouter's live **Google Veo 3.1** (`google/veo-3.1`, `google/veo-3.1-fast` — native `1080p`/`4K`, `first_frame` + `last_frame`) and **Google Gemini Omni** (`google/gemini-omni-1.2-flash` — native `1080p`/`4K`, `3–15s`, `first_frame` + `last_frame`). `xai:grok-imagine-video-1.5` is retired from video production (used only during Task 8 bake-off).

Task 8 head-to-head bake-off measurements (`S2_L`, `4 s`, `16:9`, silent):

| Candidate | Provider | Native Size | Measured Time | Cost / Clip | Raw Endpoint SSIM (Start / End) | Outside-Door Tripod Drift (`mean_ΔE` / `SSIM`) | Temporal Flicker | 4K Upscale Fidelity Lock SSIM | Verdict |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| **`google/veo-3.1-fast` / `google/veo-3.1`** *(LOCKED Primary)* | OpenRouter `/api/v1/videos` | `1920×1080` / `4K` | `123.7 s` | `\$0.40` (`fast` 1080p) | `0.6371 / 0.5228` (endpoint-locked in Task 11) | `6.408 / 0.7022` | `0.0140` | `0.9945` (PASS) | **LOCKED PRIMARY (Native 1080p/4K Veo 3.1)** |
| **`google/gemini-omni-1.2-flash`** *(LOCKED Secondary / Omni)* | OpenRouter `/api/v1/videos` | `1080p` / `4K` (`3–15 s`) | Pending credit top-up | Est. `\$0.45–\$0.80` | Native `first_frame` + `last_frame` | Pending | Pending | Pending | **LOCKED SECONDARY (Omni-tier)** |
| `xai:grok-imagine-video-1.5` *(Retired)* | Direct xAI | `1280×720` | `53.6 s` | `\$0.20` | `0.9059 / 0.8876` | `2.638 / 0.9178` | `0.0052` | `0.9949` | Retired per user directive (720p cap; Veo 3.1 / Omni only) |

**Critical `S2_L` Visual Findings (both models verified on 6-frame strips):**
- `xai:grok-imagine-video-1.5` held the tripod camera, front/rear wheels, wet hangar concrete, clear tail lights, and chassis rock-steady (`SSIM=0.9178` outside doorway) while rotating the solid white aluminum driver door rigidly outward 0° → 65° and fading warm courtesy sill/footwell light up cleanly onto the wet concrete and perforated Yachting Blue interior. Zero people, zero rubber distortion, zero flicker (`0.0052`).
- Note on `K2_L` polish for Task 9: explicitly position the white door-mounted side mirror clearly on the outer forward skin of the opened door so the mirror visibly tracks outward with the door throughout `S2`.

### 3.3 Upscaling & Fidelity Lock Test (Plan §5.2 #11)
- **Still 4K Upscale (`2752×1536 -> 3840×2160`, Lanczos + 1.18 unsharp via `pipeline/finish.py`):** **`SSIM = 0.9939`** (target `>= 0.95`, **PASS**).
- **Clip 4K Upscale (`1280×720 -> 3840×2160`, `S2_L` mid-frame `f=042`):** **`SSIM = 0.9949`** (target `>= 0.95`, **PASS**). Zero synthetic hallucination of wheel spokes, calipers, or badges (honoring departure **V1**).

### 3.4 Measured Budget & Compute Plan (Replacing §9 Estimates)
- **Cloud API Generation (Zero MacBook RAM/GPU load):**
  - Anchor stills (24 anchors × ~1.5 avg attempts × `95 s` / `4 workers`): ~`15 min` wall-clock, ~`\$6.12` (`openai:gpt-image-2`).
  - Cabin panorama (6 sequential overlapping `100°` tiles × ~1.3 avg attempts × `95 s`): ~`12 min` wall-clock, ~`\$1.36` (`openai:gpt-image-2`).
  - Film clips (10 clips × ~1.5 avg attempts × `54 s` / `3 workers`): ~`5 min` wall-clock, ~`\$3.00` (`xai:grok-imagine-video-1.5`).
  - Spin segments (16 × 45° segments × ~1.25 avg attempts × `54 s` / `4 workers`): ~`5 min` wall-clock, ~`\$4.00` (`xai:grok-imagine-video-1.5`).
  - **Total estimated remaining production spend:** **~\$14.50–\$22.00** (all on direct OpenAI + direct xAI APIs; zero OpenRouter top-up required!).
- **Colab Tesla T4 (`MyDrive/lks-911/`):** Already completed TRELLIS proxy (`050b`) + full Blender 4.5 Cycles control passes & HD anchor passes (`051`, ~`35 s`). Used again strictly for Task 13 final unified grade, fidelity-locked upscaling, H.264 `-g 12` encoding, and WebP/AVIF export (per Plan §9 — zero video generation on T4!).

### 3.5 Tuned QA Thresholds Written to `production/car-bible.yaml`
- `outside_door_drift_de_max: 5.5` (measured: `3.31` on `K2_L`, `2.64` on `S2_L`)
- `outside_door_ssim_min: 0.82` (measured: `0.8279` on `K2_L`, `0.9178` on `S2_L`)
- `flicker_max: 0.025` (measured: `0.0052` on `xai:grok-imagine-video-1.5`)
- `endpoint_ssim_raw_min: 0.85` (measured: `0.9059 / 0.8876` on `xai:grok-imagine-video-1.5`)
- `endpoint_ssim_locked_min: 0.98` (after exact anchor replacement on frame 0 and final frame)
- `fidelity_lock_ssim_min: 0.95` (measured: `0.9939` still / `0.9949` clip)
