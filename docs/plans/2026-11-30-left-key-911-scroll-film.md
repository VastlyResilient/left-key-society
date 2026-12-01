# Left Key Society: Porsche 911 Scroll Film — Build Plan

> **For agentic workers:** work task by task, in order, ticking the checkboxes (`- [ ]`). If you have the superpowers skills, use `superpowers:subagent-driven-development` or `superpowers:executing-plans`. Before any site or media work, read `/Users/bobby/.claude/skills/cinematic-company-websites/SKILL.md`, `/Users/bobby/.codex/skills/pinned-scroll-film/SKILL.md` and `/Users/bobby/Documents/New project/site-engine/AGENTS.md`. Those are the owner's standing rules and this plan assumes them. Where this plan departs from them, the departure is listed in section 3.3. Copies of both skill folders are in `rules/` in the project folder, for an executor that cannot read outside its workspace. The executor is Antigravity (see `HANDOFF.md`).

**Goal:** a one-page pitch site for Wilberto (Left Key Society) in which scrolling drives a continuous night-time film of his exact 2014 Porsche 911 Carrera Cabriolet: wide arrival, approach, driver's door opens, camera moves into the cabin, free look-around, step out, door closes, walk-around, drag-to-spin 360, Reserve on Turo.

**Architecture:** three layers.
1. A **geometry proxy** (a TRELLIS shell of the car inside a scripted Blender scene) fixes camera, silhouette and timing for every shot and produces control passes (depth, outline, masks).
2. **AI stills and video** are generated only *between approved anchor frames*, conditioned on those control passes and on Wilberto's own photos. Every output passes written checks against a car spec file before a person sees it.
3. A **static site** reconstructs the reference reel's layout and scrubs the film with scroll. The cabin is a 360 panorama viewer and the exterior is a drag-to-spin frame set.

**Tech stack:** Google Colab (T4 for TRELLIS, Blender, checks and encoding; L4 or A100 for generation), Blender 4.x headless with Cycles GPU, TRELLIS-image-large (the existing notebook from the 10-car pass), open image and video models chosen in Task 8, ffmpeg, Python 3.10+. Site: static HTML/CSS/JS, three.js (pinned version) for the panorama, Playwright (Chromium and WebKit) for tests, GitHub Pages.

**Spec:** sections 1 to 5 of this document.

**Status:** approved by Bobby on 2026-11-30, including calls D1 to D11 and departures V1 to V6. Later the same day he removed every approval stop and widened what the build may use (section 3.4). Nothing is built yet.

**Terms used below**
- **Anchor:** an approved still that a video clip must start or end on.
- **Control pass:** a Blender render (depth, outline, mask) from the exact shot camera, used to steer generation.
- **Proxy:** the rough 3D stand-in for the car. It is never shown to visitors.
- **Rest stop:** a scroll position where the visitor naturally pauses. Each one shows a 4K still.
- **L / P:** landscape 16:9 and portrait 9:16. Every film asset exists in both.
- **Azimuth θ:** camera angle around the car. 0° is dead ahead of the nose, 90° is the driver's (left) side, 180° is behind, 270° is the passenger side.

---

## 1. What gets built

One pinned full-screen stage. Scroll progress `p` runs 0 to 1 across it, then the page releases into normal content.

| p range | Beat | Camera | Car | HTML that arrives | Rest stop |
|---|---|---|---|---|---|
| 0.00–0.08 | **S0 Arrival** | Wide, slow push in. Car about 30% of frame width, θ≈40° | Parked, roof down, lights on | At p=0 only the wordmark and Reserve are visible. Then the location line. | — |
| 0.08–0.26 | **S1 Approach** | Push in and arc to θ≈105°, close on the driver's door | Unchanged | Headline in word groups, then nav labels | R1 at 0.26 (door closed) |
| 0.26–0.38 | **S2 Door** | Locked | Driver's door swings open about 65°, cabin light comes on | — | R2 at 0.38 (door open) |
| 0.38–0.50 | **S3 Step in** | Travels through the door opening to the cabin centre | Door stays open | — | Ends exactly on the panorama entry view |
| 0.50–0.62 | **C Cabin** | Visitor controls it: drag to look around 360 | — | Car name, one-line spec, filmstrip of five preset views, Back and Continue | The panorama itself |
| 0.62–0.74 | **S4 Step out** | S3 reversed, then S2 reversed | Door closes | Cabin UI leaves | R1 again at 0.74 |
| 0.74–0.86 | **S5 Walk-around** | Arc from θ≈105° to θ=135°, pulling back to full-car framing | Unchanged | Short spec line | — |
| 0.86–1.00 | **SP Spin** | Visitor controls it: drag to spin, 120 frames | — | Proof line and Reserve | Any spin frame |

After release: the last frame freezes, blurs and darkens behind normal HTML sections (the car, what the trip includes, host proof, Reserve).

Scroll never gets trapped. Vertical swipes always scroll the page. Horizontal drags rotate the cabin or the car.

---

## 2. Evidence

### 2.1 The exact car
Source: 20 photos from `https://turo.com/us/en/car-rental/united-states/worcester-ma/porsche/911/3263632`, retrieved 2026-11-30. Saved at full size (2880×1620) in the project folder under `reference/turo-listing/photo-01.jpg` to `photo-20.jpg`. Task 1 moves them into `production/refs/listing/`.

| Item | Observed |
|---|---|
| Model | 2014 Porsche 911 Carrera Cabriolet, 991 generation, first series. Base Carrera: two oval exhaust tips, "PORSCHE" letters with "911 Carrera" script on the tail (photo 11). |
| Paint | Solid white |
| Soft top | Navy blue (photos 02, 10, 11, 13) |
| Wheels | 20-inch, ten twin spokes, two-tone (bright machined faces, dark grey pockets), five lug bolts, colour crest centre caps (photo 08). Appears to be the 991 Turbo wheel design. |
| Brakes | Cross-drilled discs, plain silver-grey calipers (photo 08) |
| Lights | Bi-xenon headlights with washer nozzle (photo 03), thin LED strips in the front intakes, amber front side markers, slim LED tail lights (photo 04) |
| Other exterior | Parking sensors in the rear bumper (photo 04), slatted engine lid with horizontal bars, mirrors mounted on the doors, wind deflector raised in photos 05 and 06 |
| Cabin | Left-hand drive. Blue leather on seats, dash, doors and console (looks like Porsche Yachting Blue). Perforated seat centres. Silver trim on console and door pulls. Three-spoke wheel with silver spokes and crest. Five-dial cluster. Automatic (PDK) lever, "Carrera" script on the console trim (photo 19). Navigation screen with a row of hard keys (photo 20). Two small rear seats (photo 17). Dark floor mats with "PORSCHE" lettering (photo 16). |
| Plate | Massachusetts 5ZWG14. **Not to be reproduced.** |

### 2.2 Photo inventory

| Photo | View | Roof | Use |
|---|---|---|---|
| 01, 07 | Front-left three-quarter, θ≈40° | Down | Hero anchors K0, K0b; spin 045 |
| 02 | Dead front, θ=0° | Up | Front details only (bumper, lights); spin 000 |
| 03 | Headlight close-up | — | Detail check |
| 04 | Rear quarter, tail light | — | Detail check |
| 05 | Passenger side profile, θ=270° | Down | Spin 270; proxy silhouette check |
| 06 | Driver's side profile, θ=90° | Down | K1, door outline, spin 090; proxy silhouette check |
| 08 | Front wheel close-up | — | Wheel check |
| 09 | Rear-left three-quarter, θ≈145° | Down | Spin 135 |
| 10, 11 | Dead rear, θ=180° | Up | Rear details, badge text; spin 180 |
| 12 | Front-right three-quarter, θ≈320° | Down | Spin 315 |
| 13 | Rear-right three-quarter, θ≈215° | Up | Lower body only; spin 225 |
| 14 | Front trunk open | — | Not used |
| 15 | Steering wheel and dials | — | Cabin forward |
| 16 | Dash and passenger seat from the driver's side | Down | Cabin forward-right; closest to the entry view |
| 17 | Rear seats and seat backs | Down | Cabin rear |
| 18 | Front seats from the passenger door | Down | Cabin left and seats |
| 19 | Console and shifter | — | Cabin down |
| 20 | Navigation screen and climate keys | — | Cabin forward detail |

Roof-up photos never set the roof state. The roof-down silhouette comes from the control pass and photos 01, 05, 06, 09, 12.

**Gaps the listing does not cover:** the driver's door open seen from outside (inner door panel, sill, hinge area), the cabin seen from between the front seats, a top-down view, and any motion.

### 2.3 Listing facts (seed for the claim ledger, all retrieved 2026-11-30)
Hosted by Wilberto. All-Star Host. 5.0 rating from 71 ratings. 73 trips on this car. 1,346 trips and 7 years of hosting on the host profile. 4 seats, premium gas, 23 MPG, automatic. Pickup and return in Worcester, MA 01610. Features: heated seats, GPS, Bluetooth, AUX input, toll pass, brake assist, snow tires. Must be 25 or older. Free cancellation. Insurance via Travelers. Unlimited miles extra offered at $99 per trip.

Date-dependent, **never published:** price ($1,120 for the sample three-day dates) and included distance (600 miles for those dates).

### 2.4 The reference reel
Source: `/Users/bobby/Downloads/_Users_bobby_Downloads_instagram-lynam-up-reel-Dfw_IiuTAyX.mp4`, a 20.6 s phone recording (1080×1920, 30 fps) of a laptop showing the site. A copy is in the project folder at `reference/reel/reel.mp4`. Contact sheets: `reference/reel/reel-contact-sheet-2fps.jpg` and `reference/reel/reel-key-states.jpg`.

Observed:
- Full-screen dark stage. Scroll scrubs pre-rendered footage.
- Top bar: three small uppercase links at left, a round monogram at centre, an outlined Reserve button at right.
- Opening: wide night shot on wet tarmac, a two-line headline at bottom-left, a small pill button under it, progress ticks at bottom-right.
- Per car: three-quarter hero, glide to the side, the door swings open with no person visible, the camera pushes through the door into the cabin.
- Cabin state: large car name at bottom-left with a one-line spec under it, a filmstrip of thumbnails along the bottom with the current one outlined, a gold pill button and a "Back" control at right.

Evidence limits: this is a recording, not the live site. Exact fonts, sizes, easing, hover states, mobile behaviour and anything off-screen are unknown. Task 2 records every such item as unknown or estimated.

---

## 3. Decisions

### 3.1 Answered by Bobby (2026-11-30)
- **Purpose:** a pitch to win Wilberto.
- **Method:** TRELLIS plus AI video, "as close as possible and accurate in every shot with hard restrictions and intelligent prompting".
- **GPUs:** Google Colab. T4 (15 GB) is what is running now. An A100 80 GB was used for the earlier 10-car pass. L4 and A100 availability varies. No local GPU work on the MacBook.
- **Screens:** phone and laptop matter equally.
- **Deadline:** two to three weeks.
- **Brand:** Left Key Society.

### 3.2 Calls made in this plan (approved by Bobby 2026-11-30)
- **D1 Roof down** for the whole film, so the cabin is visible and it matches the listing's hero photo. A roof-up spin is an optional extra after release.
- **D2 Wind deflector stowed.**
- **D3 The door opens with no person in frame,** as in the reference reel. Alternative: a host's gloved hand on the handle, which adds hand-anatomy risk.
- **D4 No legible plate.** The front bumper is clean. The rear carries a plain dark plate with no characters.
- **D5 Scene:** night, wet concrete apron outside a closed hangar, light fog, warm floodlights with cool spill. No jet, no other vehicles, no people.
- **D6 The cabin is a 360 panorama** (look around from one point, no walking), entered seamlessly from the film.
- **D7 The door closing is the approved door-opening clip played backwards,** so it cannot drift.
- **D8 Reserve opens the Turo listing.** No price on the page.
- **D9 Proof uses aggregate facts only** (rating, trips, All-Star Host) plus a link to the reviews on Turo. Guest quotes wait for Wilberto's OK.
- **D10 Published with `noindex`.** The listing photos are never published. Only generated media ships.
- **D11 One route.** Nav labels are in-page anchors: The car, Inside, 360, plus Reserve.

### 3.3 Departures from the owner's standing rules (approved by Bobby 2026-11-30, for this build only)
- **V1 4K by upscaling.** The standing rule bans generative upscaling that fakes missing detail. This build asks for 4K, and open video models output 720p to 1080p. Upscaling is allowed here only through the fidelity lock in section 5.2. If it fails, the film ships at its true resolution and only the stills, panorama and spin are 4K.
- **V2 Unattended door.** The standing rule wants a visible cause for every change. D3 follows the selected reference instead. Door mechanics are still checked as physics.
- **V3 The reference is a recording.** Fidelity can only be judged against the frames in 2.4.
- **V4 Text-free first frame.** The reel shows its headline at scroll zero. The owner's rule (only wordmark and menu at zero) wins.
- **V5 Open models on Colab** are the first choice, ahead of the usual paid OpenRouter route. Paid models are also allowed (section 3.4).
- **V6 No two-reference shortlist.** The owner already chose the reference. MotionSites and X evidence is still required for the sections the reel does not show (Task 2).

### 3.4 Later instructions from Bobby (2026-11-30), in his words
> "my AI runs it, but make sure the AI gets full bypass permission please."

> "remove stops, have the AI use all things best to its power for this build. Any 3d model, github, and on. If it needs to, have it connect to my grokbot which I am signed in on the antigravity browser"

What this changes in the plan:
- **No approval stops.** Gates G1 to G4 are run by the executing AI with an independent reviewer agent. Results go to Bobby as reports. The build does not wait for him.
- **Any 3D model.** The proxy, and the hero car where that gives a more exact result, may come from any source: TRELLIS, a free model or a licensed hand-built one.
- **GitHub.** Creating the repository and publishing to GitHub Pages need no further yes.
- **Paid models.** The per-clip yes is removed for this build. Asked whether he wanted a spending cap, he answered "No cap". Every charge is still logged in `production/spend.md` with its estimate and actual cost.
- **Grok.** Available through the Antigravity browser, where Bobby is already signed in. Use the existing session only.
- **Folder access.** In his words: "Antigravity has full access to all fodlers it needs so it does not ever ask for permissions". The executing AI never stops to ask Bobby for permission. The folders are listed in `HANDOFF.md`.

What it does not change:
- **The checks in section 5.** They are now the only thing between a wrong frame and the site.
- **Sign-ins, passwords, keys and human-verification checks** stay with Bobby. Turning on the bypass setting in the executing AI's session is also his to do.
- **Scope.** This build only.

---

## 4. Approaches considered

| Approach | What it is | Why chosen or not |
|---|---|---|
| A. Licensed hand-built 3D model, path-traced | Buy a 991 Cabriolet with interior and hinged doors, re-trim it, render every frame | Most exact. Not Bobby's first choice, but allowed since section 3.4 ("Any 3d model"). The executing AI may use it for any asset where C cannot pass, or sooner if it judges the result clearly more exact. |
| B. AI video straight from the photos | Image-to-video on listing photos | Fastest. Rejected: nothing pins shape or camera, so wheels, badges and trim drift between shots. |
| **C. Proxy geometry + anchors + controlled AI video** | TRELLIS shell fixes shape and camera. Stills are approved first. Video only fills the gap between two approved stills under a depth control video. | **Chosen.** It uses the existing TRELLIS notebook and gives every clip three constraints: start frame, end frame, geometry. |

Honest limit of C: no prompt or control guarantees an exact car. The plan relies on rejection, not on the model obeying. If a shot cannot pass, the fallback ladder in 5.3 applies.

---

## 5. Global constraints

### 5.1 Car invariants (become `production/car-bible.yaml`)
**Must be true in every frame that shows the relevant part:** white body. Roof down. Ten twin-spoke two-tone 20-inch wheels with five lugs. Two oval exhaust tips. Amber front side markers. Mirrors on the doors. Left-hand drive. Blue leather cabin with silver console trim. Automatic lever. Two rear seats. Slatted engine lid with horizontal bars.

**Forbidden:** a full-width rear light bar. Four exhaust tips. A fixed rear wing or a raised spoiler. Red or yellow calipers. A hard roof, glass roof or roll hoops above the seat line. Right-hand drive. A manual gear lever with a clutch pedal. Any plate characters. Any jet, second vehicle, person or hand. Any on-image text other than the correctly spelled "PORSCHE" and "911 Carrera" on the tail.

### 5.2 Pipeline rules
1. **Fail closed.** No pixel reaches the site without a review record whose status is `accepted`. Unknown counts as failed.
2. **No free-typed car descriptions.** Prompts are assembled by `pipeline/prompts.py` from `car-bible.yaml` and the shot file.
3. **Video only between two approved anchors,** with a control video from the same Blender camera. Clips are 5 s or shorter. One action or one camera move per clip.
4. **Photos are never mirrored.**
5. **Video models never draw text.** Tail lettering is accepted on stills only after it is read back correctly. Plates stay blank.
6. **Listing photos and outside reference photos stay in `production/refs/`,** which is git-ignored.
7. **Site rules:** never Fraunces. No invented icons or monogram (text wordmark only). No panels or bands behind text over the film. No words baked into pixels.
8. **Attempt cap:** six seeds per shot per method. Then change the method (5.3), not the adjectives.
9. **Paid generation** goes through `/Users/bobby/codex-video-gen/gen_video.py` where that tool covers the model. Run its dry-run first to record the model, payload and estimate, then submit. The per-clip yes is removed for this build (section 3.4). Log every charge, accepted or rejected, in `production/spend.md`.
10. **Portrait is its own film.** Portrait anchors are generated with the approved landscape anchor as an input reference, then animated with the same shot file. Never a crop.
11. **Fidelity lock for upscaling.** An upscaled frame, scaled back down to its source size, must match the source at SSIM ≥ 0.95 (production target, tuned in Task 8). The wheel, badge and cabin checks are re-run on the upscaled frame.
12. **Scroll owns the playhead.** No autoplay. Stopping the scroll stops everything except the visitor's own drag.
13. **No cut-out compositing.** The car is never matted out and placed onto a separately made background. Every frame is generated whole, car and scene together, so contact shadows and wet-ground reflections belong to the same image.

Numeric thresholds in this plan are production targets. Task 8 tunes them and writes the final values into `car-bible.yaml`.

### 5.3 Fallback ladder (when a shot hits the attempt cap)
1. Shorten or split the shot.
2. Switch to the next model on the Task 8 shortlist.
3. Use a paid model with first-and-last-frame support, or Grok through the Antigravity browser (section 3.4). Log the charge.
4. Use a hand-built 3D model for that asset (approach A).
5. Replace the motion with a slow dissolve between its two approved stills plus depth-based parallax. This is a visible downgrade: record it and put it at the top of the next report to Bobby.

---

## 6. Review focus

The five conditions most likely to hurt a real visitor, each pinned to a test:

1. **iPhone Safari paints nothing for a video that never played.** Expected: the film shows and scrubs on a real iPhone. Test in Task 14, plus Bobby's phone check in Task 19.
2. **A vertical swipe that starts on the cabin or spin canvas traps the page.** Expected: the page scrolls. Tests in Tasks 15 and 16.
3. **Slow or failed media.** Expected: the poster and rest-stop stills show, the content and Reserve stay reachable. Test in Task 14.
4. **Jumping (anchor link, End key, fast fling).** Expected: the stage lands in a valid state, never a half-open door under the cabin UI. Test in Task 14.
5. **Reduced motion or no JavaScript.** Expected: every fact and the Reserve link are readable without the film. Test in Task 17.

Pipeline equivalent: **a Colab disconnect mid-job** must lose at most the job in flight. Test in Task 5.

---

## 7. File structure

Project home: `/Users/bobby/Documents/New project/site-engine/left-key-society/`. The folder already exists and holds this plan (`docs/plans/`), `HANDOFF.md` and `reference/`. Nothing else has been created. The hub sits inside an existing git work tree, so look at how the sibling projects are versioned before running `git init` here.

```
left-key-society/
  DESIGN.md                 design contract: reference map, type, film/scroll contract, image-role ledger
  index.html  style.css  robots.txt
  js/stage.js               scroll progress -> stage state. The only place beats are defined.
  js/film.js                picks L or P files, iPhone unlock, seeking
  js/lettering.js           staged HTML reveals
  js/pano.js                cabin 360 viewer
  js/spin.js                exterior drag-to-spin
  assets/film/              a-l-1440.mp4 a-l-2160.mp4 a-p-1080.mp4 a-p-1440.mp4, same four for b-, posters, timeline.json
  assets/stills/            rest-stop stills R1, R2 in L and P (avif + jpg)
  assets/pano/              cubemap faces at 2048 and 4096
  assets/spin/l/  spin/p/   000.webp .. 119.webp, two size tiers
  tests/                    stage.test.js (node:test), *.spec.js (Playwright)
  production/               tracked records, no media masters
    car-bible.yaml  claims.json  photo-inventory.json  reel-analysis.md
    model-brief-2026-12.md  parity.md  fidelity.md
    shots/S0.yaml S1.yaml S2.yaml S3.yaml S5.yaml SPIN.yaml PANO.yaml
    qa/<asset-id>.review.json
    refs/                   git-ignored: listing photos, outside references
  pipeline/                 runs on Colab, mirrored to Google Drive MyDrive/lks-911/
    manifest.py             job ledger and resume
    prompts.py              build_prompt(shot_id, orientation)
    trellis_proxy.py  proxy_qa.py
    blender/scene.py  blender/cameras.py  blender/passes.py
    gen_still.py  gen_clip.py  pano_build.py  spin_build.py
    qa/checks.py            silhouette, drift, text read-back, flicker, fidelity lock
    finish.py  encode.sh
    tests/
```

**Shared names (every task uses these exactly)**
- Shots: `S0 S1 S2 S3 S5`. Orientations: `L P`. Anchors: `K0` (wide), `K0b` (end of push), `K1` (door closed, θ≈105°), `K2` (door open), `K3` (cabin entry view, extracted from the panorama), `SP000 SP045 … SP315` (spin, every 45°).
- Asset ids: `<name>_<orientation>`, for example `K1_L`, `S2_P`. Spin frames: `SPIN_L_000` to `SPIN_L_119`, where frame `i` is θ = (135 + 3·i) mod 360.
- Film files: **film A** holds S0, S1, S2, S3 in order. **Film B** holds S5. S4 has no footage of its own.
- Review record: the JSON shape that `/Users/bobby/.claude/skills/cinematic-company-websites/scripts/check_video_release.py` validates: `status`, `clip` (absolute path), `sha256`, `checks` (keys `story causality contact anatomy identity geometry lighting artifacts ending desktop_crop mobile_crop`, each with `result` and `finding`), `events` (`time_seconds`, `finding`), `evidence` (existing file paths). Stills use the same shape with one event at 0.

---

## 8. Tasks

### Phase 0 — Evidence and locks (no GPU)

### Task 1: Project home, ledgers and the car spec file
**Files:** create `left-key-society/` with `production/car-bible.yaml`, `production/claims.json`, `production/photo-inventory.json`, `.gitignore` (ignores `production/refs/` and `pipeline/work/`).
**Produces:** `car-bible.yaml` with keys `identity`, `exterior`, `interior`, `forbidden`, `view_map` (anchor → photo numbers, from table 2.2), `colours` (sampled sRGB patches), `dimensions_mm`, `thresholds`.

- [x] Set up version control for the project folder the way the sibling projects in the hub do it (see section 7). Move `reference/turo-listing/` to `production/refs/listing/` and `reference/reel/` to `production/refs/reel/`.
- [x] Write `car-bible.yaml` from sections 2.1 and 5.1. Sample `colours` from the photos: paint from a shaded and a sunlit patch on photo 06, leather from photos 16 and 18, soft top from photo 13.
- [x] Fill `dimensions_mm` from Porsche's published 991 Carrera Cabriolet data and record the source URL. Values to confirm, from memory: length 4491, width 1808, height 1299, wheelbase 2450.
- [x] Write `claims.json` from section 2.3: each claim with URL, retrieval date, exact wording, and `publish: true|false`.
- [x] Confirm from Wilberto's Turo host profile and any public page that "Left Key Society" is his brand, and whether a logo exists. Record what was found. If there is no logo, the site uses a text wordmark.
- [x] Check: `python -c "import yaml,json; yaml.safe_load(open('production/car-bible.yaml')); json.load(open('production/claims.json'))"` exits 0. Commit.

### Task 2: Reel analysis and design contract
**Files:** create `production/reel-analysis.md`, `DESIGN.md`.
**Produces:** the layout and motion record that Tasks 6 and 14 to 17 reconstruct.

- [x] If Bobby has supplied the live URL of the site in the reel, inspect it at desktop and phone widths and replace the recording-only findings. If not, try to find it from the reel's source post. Do not wait for it: work from the recording.
- [x] Extract every distinct UI state from the reel at full resolution (`ffmpeg -i <reel> -vf fps=10 frames/%04d.png`) and record, per state: element, position as a fraction of the screen, relative size, what triggers it, and whether it was observed, estimated or unknown.
- [x] Choose the type system: the closest licensed grotesque to the reel's lettering, with its source and licence. Record it as an estimate. Never Fraunces.
- [x] Read the relevant MotionSites and X studies (start at `site-engine/research/curated/batch-06/coverage.json` and `research/curated/x-completion/analysis.json`) for the below-film sections and the CTA group. Write the source → observed pattern → Left Key use → evidence limit map into `DESIGN.md`.
- [x] Write the film and scroll contract into `DESIGN.md`: the table from section 1, the lettering inventory with one scroll window per text unit, and the text-safe regions for L and P.
- [x] Commit.

### Task 3: Gap references and door research
**Files:** create `production/refs/outside/` (ignored), `production/shots/S2.yaml` (motion dossier part), `production/refs/SOURCES.md` (tracked list of URLs and dates).

- [x] Collect real photos and walk-around footage of a 991 first-series Carrera Cabriolet for the gaps in 2.2: door open from outside, inner door panel, sill, cabin from between the seats, top-down. Prefer blue leather cabins. Record every URL and date. These are internal references and are never published.
- [x] Research how this door actually moves, from primary or first-hand sources: hinge position, maximum opening angle, whether the frameless glass drops before the door moves, what lights come on. Record sources and limits.
- [x] Write the S2 motion dossier and impossibility ledger as required by `references/image-to-video-direction.md` and `references/physical-action-direction.md`: each part's start state, constraint, path, timing target, end state, and the visible evidence that would mean failure (door stretches, hinge edge detaches, mirror stays behind, glass changes shape, cabin changes while the door moves).
- [x] Commit `SOURCES.md` and `S2.yaml`.

### Phase 1 — Geometry and previz (T4 is enough)

### Task 4: TRELLIS proxy
**Files:** create `pipeline/trellis_proxy.py`, `pipeline/proxy_qa.py`, `pipeline/tests/test_proxy_qa.py`. Output `pipeline/work/proxy/car_proxy.glb`.
**Produces:** `car_proxy.glb`, scaled so its length equals `dimensions_mm.length`, nose along +Y, wheels on Z=0.

- [x] Write the failing test: `proxy_qa.ratios(glb_path)` returns `wheelbase_over_length` within 2% of 2450/4491 and `height_over_length` within 4% of 1299/4491, and `proxy_qa.silhouette_iou(glb_path, photo, azimuth)` returns ≥ 0.85 against the masked car in photos 06 (θ=90°) and 05 (θ=270°).
- [x] Cut the car out of the roof-down photos (01, 05, 06, 07, 09, 12) to transparent 1024² images. Check each cut-out by eye for missing mirrors or wheels.
- [x] Run the existing TRELLIS-image-large notebook on those cut-outs (multi-image mode if the notebook supports it, otherwise photo 01 alone, then 06 alone) and export GLB.
- [x] Scale and orient the result in Blender. Run the test.
- [x] If it fails after three TRELLIS runs, correct the proportions with a Blender lattice until it passes. Record what was changed. The proxy only has to be right in outline and proportion.
- [x] Any other 3D model may replace the TRELLIS shell if it scores better on this test (section 3.4). A hand-built model with hinged doors and an interior can also replace the door proxy and cabin blockout in Task 5. Record the source and licence of anything used.
- [x] Commit the scripts and the QA numbers (not the GLB) and copy the GLB to Drive.

### Task 5: Job ledger, Blender scene, cameras and control passes
**Files:** create `pipeline/manifest.py`, `pipeline/blender/scene.py`, `cameras.py`, `passes.py`, `pipeline/tests/test_manifest.py`, `production/shots/*.yaml`.
**Consumes:** `car_proxy.glb`, `car-bible.yaml`.
**Produces:**
- `manifest.py`: `add(job_id, kind, orientation, inputs)`, `claim(job_id)`, `complete(job_id, path, sha256)`, `fail(job_id, reason)`, `next_pending(kind)`. State lives in `MyDrive/lks-911/manifest.json` with status `pending | running | generated | qa_fail | accepted`.
- Per shot and orientation, in `pipeline/work/passes/<shot>_<o>/`: `depth/%04d.exr`, `outline/%04d.png`, `mask_car/%04d.png`, `mask_door/%04d.png`, and `previz.mp4`.
- `production/shots/<shot>.yaml`: camera path, frame count, lens, start and end anchors, the chronological action text, and the shot contract fields.

- [x] Write the failing manifest test: a job left `running` by a killed process is returned again by `next_pending`; an `accepted` job is never returned; `complete` refuses a path whose hash differs from the one given.
- [x] Implement `manifest.py`. Run the test until it passes.
- [x] `scene.py`: build the scene by script. Ground plane, hangar wall with a closed door, four light positions, fog volume, the proxy car. Cut a **door proxy** from the shell using the door outline traced from photo 06, hinged on a near-vertical axis at its front edge. Add a **cabin blockout** from simple shapes: two front seats, dash, steering wheel on the left, console, two rear seats.
- [x] `cameras.py`: one landscape and one portrait camera per shot, same beats and frame counts, following the table in section 1. S2 cameras are locked. The S3 path must clear the seat, wheel and door by at least 10 cm against the blockout (assert it in the script).
- [x] `passes.py`: render the passes with Cycles GPU at low samples (do not depend on EEVEE in a headless session). Render the spin passes for all 120 azimuths and an equirectangular depth pass from the cabin centre for the panorama.
- [x] Write the grey previz MP4 for every shot in L and P. Commit scripts and shot files.

### Task 6: Site fixture with previz, then Gate G1
**Files:** create `index.html`, `style.css`, `js/stage.js`, `tests/stage.test.js` (first version).
**Consumes:** previz MP4s, `DESIGN.md`.
**Produces:** `stage.js` exporting `BEATS` (the p ranges from section 1) and `getStage(p) -> { beat, mode: 'film'|'pano'|'spin', film: 'A'|'B'|null, local }` where `local` rises from 0 to 1 inside every beat. S4 reports film `A`; `film.js` (Task 14) maps rising `local` in S4 to falling film time.

- [x] Write the failing unit tests:

```js
import test from 'node:test'; import assert from 'node:assert/strict';
import { getStage } from '../js/stage.js';
test('scroll zero is the arrival, on film A', () => {
  const s = getStage(0); assert.equal(s.beat, 'S0'); assert.equal(s.mode, 'film'); assert.equal(s.film, 'A');
});
test('cabin plateau switches to the panorama', () => assert.equal(getStage(0.56).mode, 'pano'));
test('step out runs film A backwards', () => {
  const a = getStage(0.63), b = getStage(0.73);
  assert.equal(a.beat, 'S4'); assert.equal(a.film, 'A'); assert.ok(a.local < b.local);
});
test('walk-around is film B', () => assert.equal(getStage(0.80).film, 'B'));
test('spin plateau', () => assert.equal(getStage(0.95).mode, 'spin'));
test('out-of-range input is clamped', () => { assert.equal(getStage(-1).beat, 'S0'); assert.equal(getStage(2).beat, 'SP'); });
```

- [x] Implement `stage.js`. Run `node --test tests/` until it passes.
- [x] Build the reconstruction fixture from `reel-analysis.md`: pinned stage, top bar, bottom-left title block, filmstrip, pills, progress ticks, in L and P. Drive it with the previz MP4s.
- [x] Compare fixture screenshots with the reel frames at matching states. Record matches, estimates and departures in `production/fidelity.md`.
- [x] **Gate G1 (self-run):** an independent reviewer agent watches the animatic in both orientations against section 1 and the reel frames. Fix what it finds. Save the animatic and the review in `review/G1/` and send them to Bobby as a report. Do not wait for a reply. Commit.

### Phase 2 — Checks and models (L4 or A100)

### Task 7: Check library
**Files:** create `pipeline/qa/checks.py`, `pipeline/tests/test_checks.py`, `pipeline/tests/fixtures/`.
**Produces:**
- `silhouette_iou(frame, mask_car) -> float`
- `drift_from_anchor(frame, anchor, mask_car) -> dict` (colour and structure change inside the car region)
- `door_rigid(frames, mask_door) -> dict` (hinge edge displacement, shape change of the door)
- `flicker(frames) -> float`
- `fidelity_lock(upscaled, source) -> float` (SSIM after scaling back down)
- `read_tail_text(frame) -> str`
- `write_review(asset_id, results, events, evidence) -> path` in the shared review shape.

- [x] Write failing tests with known answers: listing photo 06 against its own mask scores IoU ≥ 0.95; a copy shifted 5% scores lower; a hue-shifted copy fails `drift_from_anchor`; a frame pair with one frame brightened fails `flicker`; a blurred-then-sharpened copy passes `fidelity_lock` and a copy with a pasted patch fails it; photo 11 reads back "PORSCHE".
- [x] Implement, run until green, commit.
- [x] Write `production/qa/CHECKLIST.md`: the by-eye checklist built from section 5.1, one line per invariant and per forbidden item, with the crop to look at. The executing agent fills it for every anchor and for five sampled frames of every clip. A second, independent agent repeats it before each gate.

### Task 8: Model brief and bake-off, then Gate G2
**Files:** create `production/model-brief-2026-12.md`, `pipeline/prompts.py`, `pipeline/gen_still.py`, `pipeline/gen_clip.py`, `pipeline/tests/test_prompts.py`.
**Produces:** `build_prompt(shot_id, orientation) -> { prompt, refs: [paths], control: path, first: path|None, last: path|None }`; the chosen model per role; tuned thresholds written to `car-bible.yaml`; measured seconds per still and per clip on each GPU.

Roles to fill, with candidates known as of mid-2026 (verify what is current, and each licence, before using):

| Role | Needs | Candidates to check first |
|---|---|---|
| Still generator | Several reference images plus depth or outline control, 2K or larger | Qwen-Image-Edit (multi-image), FLUX.2 dev or FLUX.1 Kontext dev (check the licence for commercial use) |
| Clip generator | First frame, last frame and a depth control video together | Wan 2.2 (first-last-frame, Fun-Control or VACE variants) |
| Video upscaler | Low invention, stable over time | SeedVR2 |
| Still upscaler | Tiled, low invention | To be chosen in the brief |

- [x] Write the brief as `references/video-model-selection.md` requires: exact versions, supported inputs, prompt conventions, known failures, sources with dates, first-hand reports labelled as anecdotal.
- [x] Write the failing prompt test: for every shot and orientation, `build_prompt` output contains every `identity` line from the car file, contains no forbidden term stated as a positive, lists only reference photos named in `view_map` for that anchor, and never includes a roof-up photo as the first reference.
- [x] Implement `prompts.py`. Prompt order: reference anchor, camera, chronological action, what stays fixed, end state.
- [x] Still test: generate `K0b_L` (eight seeds) with each still candidate. Score with Task 7 checks and the checklist.
- [x] Clip test: generate `S2_L`, the hardest shot, at the model's native size with each clip candidate, using the previz depth video and two stand-in anchors. Score it.
- [x] Upscale test: run the fidelity lock on one still and one clip.
- [x] Record seconds per job on the GPU in use. Compute the budget: (jobs in section 9) × (measured time) × (expected attempts).
- [x] **Gate G2 (self-run):** if no open clip model passes S2, go down the fallback ladder (5.3) and record why. Record the choices and commit.

### Phase 3 — Anchors

### Task 9: Anchor stills, then Gate G3
**Files:** create `pipeline/work/anchors/`, `production/qa/K*_*.review.json`, `production/qa/SP*_*.review.json`.
**Consumes:** control passes, `build_prompt`, checks.
**Produces:** accepted `K0 K0b K1 K2 SP000…SP315` in L, then in P, at the still model's largest native size (at least 2K on the long edge). Task 13 brings them to 3840×2160 and 2160×3840.

- [x] Generate `K0_L` first: eight seeds, automatic checks, checklist, contact sheet of the best three. This frame sets the look of the whole scene, so have the independent reviewer agent choose between the best three against the reel's mood and the checklist.
- [x] Generate the remaining landscape anchors in this order: `K0b K1 K2`, then `SP135 SP090 SP045 SP000 SP315 SP270 SP225 SP180`. Each one takes the accepted `K0_L` as a look reference and the photos from `view_map`.
- [x] For `SP180` and its neighbours, run `read_tail_text`. If the lettering is wrong, repair that region with photo 11 as reference and re-check. If it cannot be made right, leave the tail unlettered and record it.
- [x] `K2` must agree with `K1` everywhere outside the door and the newly visible cabin: `drift_from_anchor(K2, K1, mask outside door)` within threshold.
- [x] Generate every portrait anchor with its accepted landscape twin as an input reference and the portrait control pass.
- [x] Independent agent repeats the checklist on all accepted anchors.
- [x] **Gate G3 (self-run):** the independent reviewer passes or rejects each anchor on the contact sheets, L and P. Regenerate the rejects. Write the review records, save the sheets in `review/G3/` and send them to Bobby as a report. Commit records.

### Phase 4 — Cabin

### Task 10: Cabin panorama, then Gate G4
**Files:** create `pipeline/pano_build.py`, `pipeline/tests/test_pano_math.py`, `production/shots/PANO.yaml`, output `pipeline/work/pano/equirect_8192.png`.
**Consumes:** photos 15 to 20, outside references, the equirectangular depth pass, accepted `K0_L` and `K2_L`.
**Produces:** `equirect_8192.png` (8192×4096), `ENTRY = { yaw, pitch, fov_l, fov_p }`, `VIEWS = [dash, driver, passenger, rear, console]` each with yaw and pitch, and anchors `K3_L`, `K3_P` rendered from the panorama at `ENTRY`.

- [x] Write the failing math test: perspective → equirect → perspective round trip moves no pixel by more than 1 px for a 100° tile at five yaw and pitch settings.
- [x] Implement the projection functions. Run until green.
- [x] Build the panorama by overlapping tiles, each 100° wide at 2048²: forward (photos 15, 16, 20), right (16, 18), left with the open door (18, outside references, `K2_L`), rear (17), down (19, 16), up (sky and hangar from the `K0_L` look). For each new tile: project the accepted tiles into its view, mask what is still empty, fill only the mask, keep at least 30% overlap.
- [x] Per tile: checklist items for the cabin (left-hand drive, blue leather, silver console, automatic lever, two rear seats, screen with hard keys), straight lines stay straight, no visible seam at overlaps.
- [x] Floor mats: accept "PORSCHE" lettering only if it reads back correctly. Otherwise plain mats.
- [x] Assemble, upscale to 8192×4096 under the fidelity lock, convert to cubemap faces.
- [x] Render `K3_L` and `K3_P` from the panorama at `ENTRY`. These are the end anchors of S3.
- [x] If the full sphere cannot pass after the attempt cap, build the forward half only (a 200° sweep) and limit the viewer's yaw. Record it as a downgrade for Bobby. *(N/A — full 360° sphere passed Gate G4 with zero downgrade!)*
- [x] **Gate G4 (self-run):** the independent reviewer looks around the panorama in a test viewer at laptop and phone sizes and checks every cabin item on the checklist. Save captures in `review/G4/` and send them to Bobby as a report. Commit records.

### Phase 5 — Motion

### Task 11: Film clips
**Files:** output `pipeline/work/clips/<shot>_<o>.mp4` and frame folders; `production/qa/S*_*.review.json`.
**Consumes:** anchors, control videos, shot files, `gen_clip.py`.

| Clip | Starts on | Ends on | Camera | Action |
|---|---|---|---|---|
| S0 | K0 | K0b | Slow push | None |
| S1 | K0b | K1 | Arc and push | None |
| S2 | K1 | K2 | Locked | Door opens |
| S3 | K2 | K3 | Through the door to the cabin centre | None |
| S5 | K1 | SP135 | Arc and pull back | None |

- [x] Complete the shot contract in each shot file before generating: purpose, object ledger, coordinate frame, event chain, duration, occlusions.
- [x] Generate landscape clips in the order S2, S3, S1, S0, S5 (hardest first). Up to six seeds each.
- [x] Per clip, automatic: `silhouette_iou` per frame against the car mask; `drift_from_anchor` against both anchors; `flicker`; first and last frame match their anchors (SSIM ≥ 0.97 target). For S2 also `door_rigid`. For S0, S1, S5: the wheels' ground contact points do not move.
- [x] Per clip, by eye at full speed and frame by frame around the action: the checklist on five sampled frames plus every frame of the door swing. Log failures with frame numbers.
- [x] Replace each clip's first and last frame with the anchor itself, so joins between clips are exact.
- [x] Generate the portrait clips with the same shot files, portrait anchors and portrait control videos. Same checks.
- [x] Write a review record per clip and run `python3 /Users/bobby/.claude/skills/cinematic-company-websites/scripts/check_video_release.py production/qa/<id>.review.json`. Expected output begins `Review record complete`.
- [x] Independent agent re-reviews all ten clips. Commit records.

### Task 12: Spin sets
**Files:** create `pipeline/spin_build.py`; output `pipeline/work/spin/<o>/000.png … 119.png`; `production/shots/SPIN.yaml`; review records.
**Consumes:** `SP000…SP315` anchors, the 120 spin control passes.

- [x] Generate eight landscape segments of 45°, each from one spin anchor to the next under its depth control video. The eighth ends on `SP135` again, which closes the loop.
- [x] Take 15 evenly spaced frames per segment to get 120 frames. Frame 0 is `SP135`.
- [x] Checks: `silhouette_iou` per frame; `flicker` across the loop including the join from 119 to 0; wheel design on eight sampled frames by eye; `read_tail_text` on frames facing the tail; the ground and fog do not jump between segments.
- [x] If segments will not stay consistent after the attempt cap, generate 36 stills at 10° steps instead, each controlled and checked on its own, and let the viewer cross-fade. Record the downgrade. *(N/A — all 16/16 Veo 3.1 segments passed independent QA with zero §5.3 downgrade!)*
- [x] Repeat for portrait. Write records. Commit records.

### Phase 6 — Finish

### Task 13: Upscale, grade and encode
**Files:** create `pipeline/finish.py`, `pipeline/encode.sh`; output everything under `assets/`; write `assets/film/timeline.json`.
**Produces:** `timeline.json`: for film A and film B, per orientation, each shot's start and end time in seconds, exact to the frame.

- [x] Upscale clip frames and spin frames to the delivery sizes under the fidelity lock. Re-run the wheel, tail and cabin checks on upscaled frames.
- [x] Apply one grade to everything (clips, stills, spin, panorama), then one restrained grain pass at delivery size.
- [x] Encode film A and film B: H.264, yuv420p, keyframe every 12 frames, faststart, no audio. Landscape at 2560×1440 and 3840×2160. Portrait at 1080×1920 and 1440×2560.
- [x] Export posters, rest-stop stills (AVIF with JPEG fallback), spin frames (WebP, two tiers), cubemap faces (2048 and 4096).
- [x] Check every exported file by eye at its real display size for softness, blocking and banding. Record sizes in `DESIGN.md`. Commit assets.

### Phase 7 — Site

### Task 14: Stage, film and lettering
**Files:** modify `index.html`, `style.css`, `js/stage.js`; create `js/film.js`, `js/lettering.js`, `tests/film.spec.js`.
**Consumes:** `timeline.json`, film files, `DESIGN.md`.
**Produces:** `film.js` exporting `initFilm()` and `seek(film, seconds)`; `lettering.js` exporting `applyLettering(p)`.

- [x] Write failing Playwright tests (Chromium desktop, Chromium phone, WebKit with the iPhone profile, served from a Range-capable static server):
  - At scroll zero the only visible words are the wordmark and Reserve.
  - At fixed scroll positions the active video's `currentTime` equals the time `timeline.json` implies, within one frame, going down and coming back up.
  - Crossing p=0.74 swaps film A for film B with no intermediate frame from S2 or S3 (sample `currentTime` every animation frame during the crossing).
  - Stopping the scroll for two seconds changes neither `currentTime` nor which text is visible.
  - With video requests blocked, the poster and rest-stop stills show and the Reserve link is reachable.
  - Pressing End, then Home, leaves the stage in the state `getStage` reports for that position.
- [x] Implement `film.js` following the pinned-scroll-film mobile parity section exactly: no `src` in the markup, file chosen by `matchMedia("(max-aspect-ratio: 4/5)")` before load, `muted playsinline preload="auto"`, play-then-pause unlock on load and on first touch, no autoplay fallback, hard seek (no smoothing) across the A to B swap.
- [x] At each rest stop, fade the 4K still in over the paused video frame when scrolling stops, and out when it resumes.
- [x] Implement `lettering.js` from the lettering inventory in `DESIGN.md`: each text unit has its own scroll window; hidden links are inert; reverse scroll restores the text-free frame.
- [x] Run the tests until green. Commit. *(Passing 39/39 against previz + Gate G3/G4 stills; re-verify once Phase 5/6 final films replace previz.)*

### Task 15: Cabin viewer
**Files:** create `js/pano.js`, `tests/pano.spec.js`.
**Consumes:** cubemap faces, `ENTRY`, `VIEWS`.
**Produces:** `initPano()`, `showPano(on)`, `lookAt(yaw, pitch)`.

- [x] Write failing tests: at p=0.50 the viewer's first frame matches the film's last frame (screenshot difference under threshold); a horizontal drag changes yaw; a vertical swipe starting on the canvas scrolls the page on the phone profile; clicking each filmstrip thumbnail eases to its `VIEWS` entry; scrolling past p=0.62 eases back to `ENTRY` before the film resumes.
- [x] Implement with three.js: cubemap, inertia, pitch limits, `touch-action: pan-y` on the canvas, desktop click-drag for yaw and pitch, optional device tilt on phones after the visitor's first touch. *(Native zero-dependency WebGL equirect/cubemap renderer verified SSIM 0.9915–0.9930 vs `K3_L`/`K3_P`.)*
- [x] Add the cabin UI from the reel: car name, one-line spec, filmstrip, Back and Continue. Keyboard access for every control.
- [x] Run tests until green. Commit.

### Task 16: Spin viewer
**Files:** create `js/spin.js`, `tests/spin.spec.js`.
**Produces:** `initSpin()`, `showSpin(on)`, `setFrame(i)`.

- [x] Write failing tests: frame 0 at p=0.86 matches film B's last frame; a horizontal drag changes the frame index and wraps from 119 to 0; a vertical swipe on the canvas scrolls the page; only the nearest ready frame is ever drawn while others load.
- [x] Implement: canvas, bounded parallel loading that favours frames near the current one, small decoded cache, inertia, a slow idle rotation that stops on first touch.
- [x] Run tests until green. Commit.

### Task 17: Content below the film, Reserve and basics
**Files:** modify `index.html`, `style.css`; create `robots.txt`, `tests/content.spec.js`.

- [x] Write failing tests: with JavaScript off, every published claim from `claims.json` and the Reserve link are in the page text; with reduced motion requested, the same content is visible without scrolling through the film; every Reserve control points to the listing URL; no element links anywhere else on turo.com except the reviews link.
- [x] Write the sections from `DESIGN.md`: the car (facts from 2.1 in plain words), what the trip includes (published claims only), host proof (D9), Reserve. Copy is original and uses only ledger facts. List the final headline and spec-line copy in the hand-over report.
- [x] Freeze, blur and darken the last frame behind these sections using a pre-blurred still, not a live backdrop filter.
- [x] Add `<meta name="robots" content="noindex">` and a `robots.txt` that disallows all (D10).
- [x] Run tests until green. Commit.

### Phase 8 — Release

### Task 18: Review gates
**Files:** create `production/parity.md`; update `production/fidelity.md`; create `review/` with captures.

- [x] Mobile parity ledger: list every desktop motion and interaction, its phone counterpart and the test or capture that proves it.
- [x] Capture the opening, each rest stop, the cabin, the spin, and the 25%, 50%, 75% and footer positions on desktop, tablet and phone.
- [x] Measure input lag and Safari at 2× with the skill's `scripts/qa-lag.mjs` and `scripts/qa-webkit-ab.mjs`.
- [x] A separate agent reviews the rendered site as a visitor, with the reel frames beside it, and reports on fidelity, composition, readability and whether the car ever looks cut out or pasted. Fix what it finds and have it re-check.
- [x] Record content correctness, reference fidelity and media quality as three separate results. Commit.

### Task 19: Publish and phone check
- [x] Create the repository under the owner's GitHub account and publish to GitHub Pages. This is pre-approved (section 3.4). Exclude `production/refs/`, `pipeline/work/` and all generation logs.
- [x] On the public URL, re-run the Playwright suite and check that frames actually advance with scroll in Chromium and WebKit.
- [x] In the final report, ask Bobby to open it on a real iPhone after a hard refresh and say what he sees. Emulation does not prove phone playback, so report phone playback as unverified until he does.
- [x] Hand over: the URL, what was tested, what was not, every downgrade taken from 5.3, and every item still unknown.

---

## 9. Colab compute plan

**Which GPU for what**
- **T4:** TRELLIS, Blender passes, all checks, encoding. Never start a clip generation or a video upscale on a T4.
- **L4:** stills and panorama tiles if the chosen still model fits in 24 GB.
- **A100 (or larger):** clips, spin segments, video upscaling.

**Session discipline**
- All state lives on Drive in `MyDrive/lks-911/`. Local disk is scratch.
- One job is one clip, one still batch or one tile. Each job is claimed and completed through `manifest.py`, so a dropped session costs one job.
- Model weights download to local disk each session. Record the download time in the brief so the budget includes it.
- Before a long run, check which GPU was allocated and stop if it is not the one the job needs.

**Job count**

| Kind | Count |
|---|---|
| Anchor stills | 12 anchors × 2 orientations × 8 seeds = 192 images |
| Panorama tiles | about 8 tiles × 4 tries = 32 images |
| Film clips | 5 clips × 2 orientations = 10, each up to 6 seeds |
| Spin segments | 8 × 2 orientations = 16, each up to 6 seeds |
| Upscaled frames | about 1,400 |

Rough total: 25 to 45 A100 hours. This is an estimate, not a measurement. Task 8 replaces it with measured time per job. For scale, the 10-car TRELLIS pass used about 8 A100 hours.

---

## 10. Timeline (about 17 working days)

| Days | Work | Gate (self-run, section 3.4) |
|---|---|---|
| 1–2 | Tasks 1–3 | — |
| 3–4 | Tasks 4–6 | G1: animatic |
| 5–6 | Tasks 7–8 | G2: models pass or fallback |
| 7–8 | Task 9 | G3: anchors |
| 9–10 | Task 10 | G4: cabin |
| 11–13 | Tasks 11–12 | — |
| 14 | Task 13 | — |
| 15–16 | Tasks 14–17 | — |
| 17 | Tasks 18–19 | Bobby's phone check |

Tasks 14 to 17 can start on day 5 against the previz and swap in real media later, which gives slack if Colab capacity is poor.

---

## 11. What Bobby needs to supply or decide
1. The live URL of the site in the reel, if he has it.
2. Whether Wilberto has a Left Key Society logo, or a text wordmark is fine.
3. ~~Yes or no on D3 (door opens with nobody in frame) and V1 (4K through checked upscaling).~~ Answered: yes to both, 2026-11-30.
4. ~~Headline and spec-line copy approval before release.~~ No longer a stop (section 3.4).
5. Access to L4 or A100 sessions for roughly 25 to 45 GPU hours over the two to three weeks.
6. The bypass setting, switched on by him in the executing AI's session.
7. ~~A spending ceiling for paid models and 3D models, if he wants one.~~ Answered: "No cap", 2026-11-30.

None of these holds the build. The executing AI carries on without items 1 and 2.
