# DESIGN.md — Left Key Society (2014 Porsche 911 Carrera Cabriolet Scroll Film)

Maintained design contract for `/Users/bobby/Documents/New project/site-engine/left-key-society/`. Built from the owner-approved reference reel (`production/reel-analysis.md`) plus directly inspected MotionSites and X studies in `/Users/bobby/Documents/New project/site-engine/research/`.

---

## 1. Contract Summary

- **Site / audience / visitor task:** One-page cinematic pitch site for **Left Key Society** (hosted by Wilberto, Turo All-Star Host in Worcester, MA 01610) showcasing his exact **2014 Porsche 911 Carrera Cabriolet (991.1)** so prospective guests can inspect the exact car inside and out via scroll, orbit it 360°, verify host credibility, and click **Reserve on Turo**.
- **Identity / memorable idea:** *"Where every drive begins on the left."* A single continuous nocturnal hangar apron film of Wilberto's white-over-Yachting-Blue 991.1 Cabriolet with roof stowed—approaching the driver's door, swinging it open into the lit blue cabin for an interactive 360° panorama, stepping back out, walking around, and handing over a 120-frame 360° exterior spin before settling into calm, dark editorial specs and Reserve.
- **Protected baseline:** Approved plan (`docs/plans/2026-11-30-left-key-911-scroll-film.md`), calls `D1–D11`, departures `V1–V6`, and `production/car-bible.yaml`. Zero listing photos published; only verified claims from `production/claims.json` (`publish: true`); `<meta name="robots" content="noindex">` + `robots.txt` disallow-all.
- **Palette (exact tokens & contrast):**
  - Stage / page ground: `#07080A` (deep wet-tarmac obsidian)
  - Below-film frosted dark veil over pre-blurred final still: `rgba(7, 8, 10, 0.78)`
  - Elevated calm editorial hairline/surface (below-film ONLY — NEVER over hero film!): `rgba(255, 255, 255, 0.035)` with `1px solid rgba(255, 255, 255, 0.12)`
  - Primary ink: `#F4F4F2` (contrast `> 17:1` on `#07080A`)
  - Secondary muted ink: `#A8ADB8` (`rgba(244, 244, 242, 0.70)`, contrast `> 8.5:1` on `#07080A`)
  - Subtle hairline divider: `rgba(255, 255, 255, 0.14)`
  - Warm champagne-gold accent (observed in reel pills `0092.png` / `0106.png` & `x-040`): `#DFC078` with `#0B0C0E` button ink (contrast `> 10.5:1`)
  - Yachting Blue subtle accent echo (derived from `car-bible.yaml` leather `#14335E` / `#8096BE`): `#6E8FB8` for restrained focus rings & active specification markers
- **Typography (verified licensed open-source faces — ZERO Fraunces; distinct from Tawa/NHHR/KLCC):**
  - **Display & Body Sans:** `Hanken Grotesk` (SIL OFL 1.1, Google Fonts, weights `300, 400, 500, 600`; **estimated** closest licensed neo-grotesque to the reel's light display face; fallback `system-ui, -apple-system, sans-serif`).
    - Hero H1: `clamp(2.25rem, 4.6vw, 4.25rem)`, weight `300`, line-height `1.04`, tracking `-0.03em`.
    - Cabin car title: `clamp(1.75rem, 3.2vw, 2.75rem)`, weight `300`, line-height `1.08`, tracking `-0.025em`.
    - Section headings (below film): `clamp(1.65rem, 2.8vw, 2.5rem)`, weight `300`, line-height `1.12`, tracking `-0.02em`.
    - Body copy: `clamp(0.95rem, 1.05vw, 1.0625rem)`, weight `400`, line-height `1.65`, measure `≤ 62ch`.
    - Nav / eyebrow / pills: `0.6875rem`–`0.75rem` (`11–12px`), weight `500`, uppercase, tracking `0.16em`.
  - **Technical Specs / Coordinates Mono:** `JetBrains Mono` (SIL OFL 1.1, Google Fonts, weights `400, 500`, sourced from MotionSites `motion-288`; fallback `ui-monospace, monospace`) for exact numeric specs (`4,491 MM`, `23 MPG`, `01610`, `5.0 / 71`, progress ticks).
- **Geometry & Breakpoints:**
  - Spacing scale: `8 / 12 / 16 / 24 / 32 / 48 / 64 / 96 / 128px`.
  - Content container below film: `max-width: 1180px`, horizontal gutter `clamp(20px, 5vw, 64px)`.
  - Breakpoints: Desktop `≥ 1024px`, Tablet `768–1023px`, Phone `≤ 767px` (portrait film switch via `matchMedia('(max-aspect-ratio: 4/5)')`, NEVER a center crop).
  - Minimum interactive tap target: `≥ 44×44px` on mobile (learned from `motion-027` defect where 40px fell short).
- **Components & Icons:**
  - Zero invented icons or monogram (plan §5.2 rule 7). Text wordmark `LEFT KEY SOCIETY` only.
  - Small utility directional arrows (`←`, `→`, `↗`) strictly from **Lucide** (sourced via X bookmark `x-024`, `https://x.com/neropursue/status/2099827788521889995`, stroke `1.5px`, `14–16px` optical size, MIT licence) or clean HTML text labels.
  - Primary top-right CTA: hairline rectangular outline `RESERVE` (`1px solid rgba(255,255,255,0.48)`, hover fills `#F4F4F2` / `#07080A` ink, `2px solid #DFC078` focus-visible ring).
  - Cabin / Final Reserve CTA: champagne-gold pill (`#DFC078` fill, `#0B0C0E` ink) paired with quiet hairline secondary link (`Read guest reviews on Turo ↗`).
- **Signature motion:** Native scroll across a `1000vh` pinned stage (`p ∈ [0, 1]`) drives **Film A** (`S0→S1→S2→S3`), switches cleanly into the interactive **360° Cabin Panorama (`C`)** at `p=0.50–0.62`, plays **Film A in reverse (`S4`)** across `p=0.62–0.74`, executes a hard-seek swap to **Film B (`S5`)** at `p=0.74–0.86`, and settles into the **120-frame 360° Drag-to-Spin (`SP`)** at `p=0.86–1.00`, before releasing smoothly over a pre-blurred darkened final still into calm editorial HTML sections. Scroll owns the playhead; stopping scroll stops all film & text progression; vertical swipes never get trapped (`touch-action: pan-y`).
- **Image treatment:** Whole-frame generation only (zero cut-out compositing per §5.2 rule 13). Zero card panels or rectangular bands behind text over landing film; legibility comes from dark wet-apron composition + restrained feathered edge vignette (`linear-gradient` strictly transparent through central 55% of viewport). Below-film backdrop uses a **pre-blurred darkened static still** (zero live `backdrop-filter`).
- **Exceptions / uncertainty:** Approved departures `V1–V6` (section 3.3 of plan). Live URL of reference reel site was not available; typography (`Hanken Grotesk`), spacing, and easing are explicitly recorded as **estimates** from the 20.6 s recording (`production/reel-analysis.md`). Physical iPhone Safari playback remains unverified until Bobby's Task 19 check.

---

## 2. Reference-to-Design Map (MotionSites + X + Owner Reel)

| Section / Element | Source & Evidence File | Observed Pattern | Left Key Society Application | Evidence Limit |
|---|---|---|---|---|
| **Pinned stage, top bar, hero overlay, cabin UI & filmstrip** | Owner-selected reel (`production/refs/reel/reel.mp4`, analyzed in `production/reel-analysis.md`) | Full-bleed dark wet-apron night scroll film; transparent 3-zone top bar (3 uppercase links left, mark center, outlined `RESERVE` right); lower-left light grotesque headline + progress ticks; unattended door open -> enter cabin -> title + one-line spec + gold/outline pills + bottom 5-tile filmstrip. | Direct structural & motion reconstruction with approved departures: text-free `p=0` frame (**V4**), text wordmark only (**§5.2 #7**), 1-car 5-viewpoint cabin panorama filmstrip (**D6**), and in-page anchors `THE CAR · INSIDE · 360` (**D11**). | 20.6 s laptop phone recording; exact fonts, easing, hover & mobile layout are estimated/unknown. |
| **Below-film "The Car" specification matrix** | MotionSites `motion-033` (*Monolithic / ORBIS R8*, `research/motionsites/motion-033/visual-review.md`) | Monochrome high-contrast editorial finale featuring a restrained six-row hairline specification table with tight negative-tracked headings and numeric callouts over dark backdrop. | Clean 2-column hairline specification table for the 2014 911 Carrera Cabriolet (`Model`, `Exterior`, `Wheels & Brakes`, `Cabin`, `Powertrain`, `Dimensions`) in `Hanken Grotesk` + `JetBrains Mono`, keeping full reading order unobstructed under reduced motion (explicitly avoiding `motion-033`'s loaded-cutout obstruction bug). | Observed in static/reduced-motion browser audit of captured original; normal-motion timings unverified. |
| **Exterior-to-interior continuity & responsive guardrails** | MotionSites `motion-027` (*Luxury Hero*, `research/motionsites/motion-027/visual-review.md`) | Single persistent brand/nav header connecting exterior arrival film to interior reveal without visual break. | Keeps one continuous transparent-to-settled header across S0–SP and below-film chapters; decouples responsive font sizes from scroll transitions, enforces `>= 44px` tap targets, and reconciles mobile drawer state on resize (directly repairing `motion-027`'s observed defects). | Generated Vite reconstruction audited under reduced-motion; exact original fonts unverified. |
| **Transition from spectacle to rental offer ("What the Trip Includes")** | MotionSites `motion-201` (*Avelon Drive*, `research/curated/batch-05/analysis.md`) | Isolates dark luxury vehicle in opening spectacle, then transitions crisply into practical service conditions (pickup location, capacity, features, booking terms) and direct `Reserve` CTA. | Structures the post-film **"What the Trip Includes"** chapter around verified `claims.json` facts only (Worcester 01610 pickup, 4 seats, premium gas, 23 MPG, included features, Travelers insurance, free cancellation, 25+ age rule, optional \$99 unlimited miles extra — zero date-dependent prices). | Official preview sample + saved prompt; final mid-transition typography not visually settled in preview. |
| **Automotive technical mono typography pairing** | MotionSites `motion-288` (*Automotive AI*, `research/curated/batch-06/analysis.md`) | Dark automotive visual paired with tight grotesque + `JetBrains Mono` (`400;500`) for precision numeric readouts and compact metadata. | Uses `JetBrains Mono` (`400;500`, SIL OFL) strictly for numeric measurements, coordinates (`01610`), progress indicators, and Turo proof metrics (`5.0 · 71 RATINGS · 1,346 TRIPS`). | Saved source specification + preview sample; interactive behavior unverified. |
| **Grotesque display character over dark imagery** | X `x-034` (*Nero — four font references*, `https://x.com/neropursue/status/2099083873095225417`, `research/curated/x-completion/analysis.json`) | Large white grotesque sans-serif lettering (`Neue Montreal` / `Aktiv Grotesk` / `Apfel Grotezk` aesthetic) set cleanly over dark atmospheric scenes without text boxes. | Supports selecting clean light-weight grotesque `Hanken Grotesk` (`300/400/500`, SIL OFL) directly over dark wet concrete without any panel or card behind hero text. | Static specimen comparison post; does not supply web font licences (hence SIL OFL `Hanken Grotesk`). |
| **Host Proof & Closing Reserve CTA group** | X `x-040` (*Arafat — HVMANITY*, `https://x.com/yeasindesign/status/2098415899195941158`, `research/curated/x-completion/analysis.json`) + `x-024` (*Nero — icon resources*, Lucide) | Almost-black ground with warm golden accent, sparse uppercase annotations, generous whitespace, and a crisp hairline button anchored cleanly beneath the subject. | Below-film **Host Proof & Reserve** finale: large aggregate proof metrics (`5.0` rating / `71` ratings / `73` car trips / `1,346` host trips / `7` years All-Star Host — **D9**), paired with primary champagne-gold `Reserve on Turo` button (**D8**) and restrained hairline `Read guest reviews on Turo` link using Lucide `arrow-up-right` (`x-024`). | Single-screen X design post; interactive/responsive states authored and verified in our Playwright suite. |

---

## 3. Film & Scroll Contract

Pinned full-screen stage (`height: 100svh`, sticky inside `1000vh` scroll runway). Normalized progress `p ∈ [0, 1]`. Every beat and `local ∈ [0, 1]` is defined solely in `js/stage.js`.

| `p` range | Beat | Mode | Film | Camera | Car state | Rest stop |
|---|---|---|---|---|---|---|
| `0.00–0.08` | **S0 Arrival** | `film` | `A` | Wide slow push-in, car ~30% frame width, `θ≈40°` | Parked, roof down, lights on | — |
| `0.08–0.26` | **S1 Approach** | `film` | `A` | Push-in and arc to `θ≈105°`, close on driver door | Unchanged | **R1** at `0.26` (4K still, door closed) |
| `0.26–0.38` | **S2 Door** | `film` | `A` | Locked (`θ≈105°`) | Driver door swings open ~65°; warm cabin light illuminates | **R2** at `0.38` (4K still, door open) |
| `0.38–0.50` | **S3 Step in** | `film` | `A` | Travels smoothly through open doorway to cabin centre | Door remains open | Ends pixel-exact on panorama `ENTRY` (`K3`) |
| `0.50–0.62` | **C Cabin** | `pano` | `null` | Visitor drags horizontally/vertically to look 360° (vertical swipe scrolls page) | — | 8192×4096 cubemap panorama |
| `0.62–0.74` | **S4 Step out** | `film` | `A` (rev) | S3 reversed, then S2 reversed (`local` 0→1 maps to falling time in Film A) | Door closes cleanly | **R1** again at `0.74` |
| `0.74–0.86` | **S5 Walk-around** | `film` | `B` | Hard-seek swap at `0.74`; arcs `θ≈105° → 135°`, pulls back to full-car framing | Unchanged | Ends pixel-exact on `SP135` (`SPIN` frame 0) |
| `0.86–1.00` | **SP Spin** | `spin` | `null` | Visitor drags horizontally to orbit 360° (120 frames, wrapping 119↔0; vertical swipe scrolls page) | — | Any ready spin frame |
| `> 1.00` | **Release** | normal flow | static backdrop | Pre-blurred darkened final still (`SP135`) frozen behind calm HTML sections (`#the-car`, `#trip`, `#host`, `#reserve`) | — | — |

---

## 4. Opening & Stage Lettering Inventory (Hard Owner Rule — Text-Free `p=0`)

At true `p = 0.00` (`scrollY = 0`), **ONLY** the centre wordmark (`LEFT KEY SOCIETY`) and top-right `RESERVE` button are visible. Every other word has `opacity: 0`, `pointer-events: none`, and `inert` / `aria-hidden="true"` until its dedicated scroll window opens. Reversing scroll restores the text-free `p=0` frame deterministically.

| ID | Element / Copy | Scroll Enter `p` | Hold `p` | Exit `p` | Entrance Choreography |
|---|---|---|---|---|---|
| `T0` | Wordmark `LEFT KEY SOCIETY` + Top-right `RESERVE` | Always visible (`p=0.00`) | `0.00–1.00+` | Never (settles smoothly on release) | Continuous smooth header scale/padding settle (`0.00–0.12`), zero sudden threshold jump |
| `T1` | Location eyebrow: `WORCESTER, MA · 01610` | `0.02–0.06` | `0.06–0.21` | `0.21–0.25` | Quiet letter-spaced rise (`10px → 0`) |
| `T2a` | Headline group 1: `2014 Porsche 911` | `0.09–0.13` | `0.13–0.22` | `0.22–0.25` | Crisp word-group rise + clip unmask |
| `T2b` | Headline group 2: `Carrera Cabriolet.` | `0.13–0.17` | `0.17–0.22` | `0.22–0.25` | Sequential staggered word-group arrival |
| `T3` | Top-left nav links: `THE CAR`, `INSIDE`, `360` | `0.18–0.24` (staggered) | `0.24–1.00+` | Never | Individual staggered fade-in; remain inert until `opacity >= 0.8` |
| `T4` | Bottom-right chapter progress ticks (`01`–`04`) | `0.05–0.08` | `0.08–1.00` | `1.00` (on release) | Quiet fade-in; highlights active chapter |
| `T5` | Cabin UI (`2014 Porsche 911 Carrera`, one-line spec, 5-tile filmstrip, `Back`, `Continue`) | `0.50–0.52` | `0.52–0.60` | `0.60–0.62` | Crisp bottom-docked reveal matching reel `0092.png`; completely absent during `S2`, `S3`, `S4` |
| `T6` | Walk-around spec line: `SOLID WHITE · YACHTING BLUE LEATHER · ROOF DOWN` | `0.76–0.80` | `0.80–0.84` | `0.84–0.86` | Subtle lower-left fade during S5 arc |
| `T7` | Spin proof line (`5.0 ★ · 71 RATINGS · 73 TRIPS · ALL-STAR HOST`) + drag cue + `Reserve on Turo` pill | `0.87–0.90` | `0.90–1.00` | On release (`>1.00`) | Lower-left proof + lower-right gold `Reserve on Turo` CTA; drag cue fades out on first horizontal drag |

---

## 5. Text-Safe Regions (Landscape 16:9 & Portrait 9:16)

- **Landscape (`L`, 16:9, e.g. `1440×900`, `1920×1080`, `3840×2160`):**
  - Top bar safe band: `y ∈ [0.00, 0.11]` — dark hangar ceiling / night sky, zero bright floodlights behind `LEFT KEY SOCIETY` or `RESERVE`.
  - Lower-left copy zone (`T1`, `T2`, `T6`, `T7`): `x ∈ [0.05, 0.44]`, `y ∈ [0.70, 0.93]` — wet dark apron foreground; car tires sit above `y ≈ 0.72` in S0/S1/S5 so copy never crosses the white fenders.
  - Cabin bottom dock (`T5`): `x ∈ [0.05, 0.95]`, `y ∈ [0.75, 0.97]` — over lower seat cushions / console floor area; steering wheel, five-dial cluster, and PCM screen remain centered above `y = 0.72`.
- **Portrait (`P`, 9:16, e.g. `390×844`, `1080×1920`, `1440×2560`):**
  - Top bar safe band: `y ∈ [0.00, 0.10]` — night sky/hangar upper dark margin.
  - Car vertical framing band: `y ∈ [0.34, 0.68]` — full car width kept comfortably inside horizontal margins (`x ∈ [0.06, 0.94]`), NEVER a center crop of landscape!
  - Lower copy & controls zone: `x ∈ [0.06, 0.94]`, `y ∈ [0.72, 0.94]` — dark foreground concrete reflection below front bumper, ensuring `>= 4.5:1` legibility with zero card panels.
  - Cabin bottom dock (`T5`): compact 2-row dock `y ∈ [0.74, 0.96]` with horizontally scrollable 5-tile filmstrip (`touch-action: pan-x`) so vertical swipes over the upper 74% panorama always scroll the page.

---

## 6. Exported Asset Size Record (Verified in Task 13)

All delivery assets graded under one unified nocturnal studio grade + restrained grain pass (`pipeline/colab_phase6_finish.py` + `pipeline/colab_phase6_delta.py`), inspected by eye at native display size (`review/phase6/eye_*.jpg`, zero softness/blocking/banding), and verified `h264 / yuv420p / 24 fps / -g 12 / +faststart / -an (zero audio)`:

| Asset | Resolution / Format | Size | Fidelity / QA Metric |
|---|---|---:|---|
| `assets/film/a-l-1440.mp4` | `1920×1080` · H.264 Main `-bf 0 -g 6` · `14.0s` (`336f`) | `16.71 MB` | Zero-B-frame desktop scrub master + background RAM Blob upgrade (`50.8` true seeked fps) |
| `assets/film/a-l-2160.mp4` | `3840×2160` · H.264 · `14.0s` (`336f`) | `46.29 MB` | Archived 4K master (`min_fidelity_ssim = 0.9955`) |
| `assets/film/b-l-1440.mp4` | `1920×1080` · H.264 Main `-bf 0 -g 6` · `4.0s` (`96f`) | `4.91 MB` | Zero-B-frame desktop scrub master + background RAM Blob upgrade |
| `assets/film/b-l-2160.mp4` | `3840×2160` · H.264 · `4.0s` (`96f`) | `16.57 MB` | Archived 4K master (`min_fidelity_ssim = 0.9968`) |
| `assets/film/a-p-1080.mp4` | `1080×1920` · H.264 · `14.0s` (`336f`) | `18.16 MB` | `min_fidelity_ssim = 0.9919` (upgraded `S2_P`) |
| `assets/film/a-p-1440.mp4` | `1440×2560` · H.264 · `14.0s` (`336f`) | `23.18 MB` | `min_fidelity_ssim = 0.9919` (upgraded `S2_P`) |
| `assets/film/b-p-1080.mp4` | `1080×1920` · H.264 · `4.0s` (`96f`) | `5.31 MB` | `min_fidelity_ssim = 0.9903` (unbroken single-take `105°→135°` `Veo 3.1 Quality`) |
| `assets/film/b-p-1440.mp4` | `1440×2560` · H.264 · `4.0s` (`96f`) | `7.12 MB` | `min_fidelity_ssim = 0.9903` (unbroken single-take `105°→135°` `Veo 3.1 Quality`) |
| `assets/film/seq-{a,b}-p.{bin,json}` | `540×960` · WebP `q=76` binary packs (`140f` + `40f`) | `5.26 MB` / `1.32 MB` | Single-request progressive iPhone bundle + off-thread `createImageBitmap` + 36-frame LRU (`<=74 MB` RAM, zero MP4 on phone) |
| `assets/film/poster-{l,p}.{avif,jpg}` | `2560×1440` / `1080×1920` · AVIF + JPEG | `1.71 MB` total | AVIF `379 KB` / `234 KB`; JPEG fallback `698 KB` / `403 KB` |
| `assets/stills/r1-{l,p}, r2-{l,p}.{avif,jpg}` | `3840×2160` / `2160×3840` · AVIF + JPEG | `8.16 MB` total | 4K rest-stop stills (`avif: true`) + pre-blurred `backdrop-blur-{l,p}.jpg` (`37 KB` / `31 KB`) |
| `assets/spin/l/` & `assets/spin/l-hi/` | `120f` WebP (`1600×900` & `2560×1440`) | `18.36 MB` / `41.78 MB` | `loop_flicker = 0.0217`, `min_fidelity_ssim = 0.9874` |
| `assets/spin/p/` & `assets/spin/p-hi/` | `120f` WebP (`720×1280` & `1080×1920`) | `6.59 MB` / `16.48 MB` | `loop_flicker = 0.0291`, `min_fidelity_ssim = 1.0000` |
| `assets/pano/` (`equirect.jpg`, `2048/`, `4096/`, 5 thumbs) | `4096×2048` + 6×`2048²` + 6×`4096²` JPEG | `15.65 MB` total | Unified nocturnal grade; 5 preset thumbs `20–29 KB` |
| **Total `assets/` payload** | All release media | **`253.48 MB`** | Every file `< 50 MB`; well under GitHub Pages `1,024 MB` limit |
