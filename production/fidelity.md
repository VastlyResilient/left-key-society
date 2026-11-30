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
