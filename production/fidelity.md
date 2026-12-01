# Left Key Society — Reference Fidelity Log (`production/fidelity.md`)

Tracks side-by-side layout, motion, typography, and mobile parity fidelity against `production/refs/reel/reel-key-states.jpg`, `production/reel-analysis.md`, and `DESIGN.md` across Gate G1 (previz animatic) through Release (Task 18).

## Gate G1 — Previz Animatic Audit (2026-11-30)

- **Automated Verification:**
  - `node --test tests/stage.test.js`: **10/10 PASS**
  - `npx playwright test` (Chromium Desktop `1440×900`, Chromium Phone `390×844`, WebKit iPhone `390×844` over Range-capable `tests/serve-range.mjs`): **39/39 PASS**, 0 console/page errors.
- **Visual Parity Checklist (Desktop & Phone captures in `review/G1/`):**
  - `p = 0.00` opening (`desktop-00`, `phone-00`): Text-free except centered wordmark (`LEFT KEY SOCIETY`) and top-right hairline `RESERVE` box (Departure V4). Full roof-down white 911 on wet nocturnal concrete, zero cropping.
  - `p = 0.16` headline (`desktop-01`, `phone-01`): `WORCESTER, MA · 01610` + staggered `2014 Porsche 911 / Carrera Cabriolet.` in light `Hanken Grotesk` 300 directly over dark wet floor with feathered vignette only (zero card panel).
  - `p = 0.26` R1 closed / `p = 0.38` R2 door open (`desktop-02..03`, `phone-02..03`): Locked `θ = 105°`, unattended ~65° door swing, zero obstructing copy.
  - `p = 0.55` Cabin 360 (`desktop-04`, `phone-04`): Matches `reel-key-states.jpg` bottom dock structure (car name + one-line spec, gold `Continue` + outlined `Back`, 5-tile `16:7` filmstrip with horizontal swipe on phone, zero progress-tick overlap).
  - `p = 0.78` Walk-around (`desktop-05`, `phone-05`) & `p = 0.92` Spin 360 (`desktop-06`, `phone-06`): Hard cut Film A → Film B at `p = 0.74`, full-car 360 drag canvas (`touch-action: pan-y`), uncluttered gold `Reserve on Turo` pill + verified host proof line.
  - Below-film chapters (`desktop-07..08`, `phone-07..08`): Solid opaque `#07080a` released topbar, `scroll-margin-top: 88px` preventing heading clipping, hairline spec matrix, trip grid, 4-up / 2×2 host proof metrics, and quiet footer.
- **Previz-Only Placeholders Pending Phases 3–6:**
  - Raw proxy mesh/blockout interior & jagged proxy windshield header in `04-cabin-pano` (replaced completely by photoreal AI anchors, 8K cabin panorama, and video clips in Tasks 9–13).
  - Advisory noted for Phase 5: pull `S1_P` mid-arc camera framing slightly wider so front bumper tip stays ≥ 6% inside left phone edge throughout the arc.

## Task 18 — Final Photoreal Release Fidelity Audit (2026-12-01)

- **Independent Visitor Reviewer (`3fe80e9a-e504-4c97-be79-91ac4bef7cfb`):** Re-audited all **40** final desktop (`1440×900`), tablet (`1024×768`), phone (`390×844`), and reduced-motion captures (`review/release/`) beside `reel-key-states.jpg` and `reel-contact-sheet-2fps.jpg`.
- **Three Separate Final Verdicts (`review/release/visitor-review.md`):**
  1. **Content Correctness:** **PASS**
  2. **Reference Fidelity:** **PASS**
  3. **Media Quality:** **PASS**
- **Key Reel-Parity Refinements Verified on Final Media:**
  - Transparent `.topbar` over soft feathered vignette across the entire film (`p ∈ [0, 1]`), keeping the cabin rearview mirror completely unclipped (`desktop_04-cabin.png`, `tablet_04-cabin.png`); solid `#07080a` bar activates strictly on release (`body.is-released`).
  - Dedicated `<9:16` width-safe phone framing (`@media (max-aspect-ratio: 9/16)` + `js/spin.js`) with seamless `#07080a` edge feathering so 100% of the car stays visible bumper-to-bumper on `390×844` across film, stills, and 360° spin.
  - Corrected release stacking order (`.editorial__bg` `z:10`, `.editorial` `z:20`, `.film-runway` `z:25`) eliminating any blank void during release handoff (`phone_08-page75.png`).
  - Added `.hero-copy__title` to reduced-motion rules (`desktop_reduced-motion.png`), `Continue →` / `← Back` arrows, `rgba(7,8,10,0.74)` outlined pill fill, non-breaking `All-Star Host`, and unbroken single-take portrait Film B (`b-p-1080/1440.mp4`, `min_fidelity_ssim = 0.9903`).
- **Final 4K/1440p Input Lag & Smoothness (`qa-lag` / `qa-webkit-ab`):** Chrome `60 fps` (`199ms` settle), WebKit Retina 2× `59 fps` (`288ms` settle, `p95 = 18ms`, `1/165` jank, zero backdrop overhead).
