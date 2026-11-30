# Gate G1 — Independent Animatic Review Record (2026-11-30)

- **Reviewer:** Independent read-only review agent (`f3a01c8d-b1b5-4f47-a200-e18438ab601e`)
- **Final Verdict:** **GATE G1 PASS** (after fixing all 7 P0/P1 findings from initial pass and re-verifying all desktop + phone captures)
- **Automated Verification:**
  - `node --test tests/stage.test.js`: **10/10 PASS**
  - `npx playwright test` (Chromium Desktop `1440×900`, Chromium Phone `390×844`, WebKit iPhone `390×844` on Range-capable `tests/serve-range.mjs`): **39/39 PASS**, 0 console/page errors.
- **Evidence Saved in `review/G1/`:**
  - `desktop-00-p000-opening.png` … `desktop-08-reserve.png`
  - `phone-00-p000-opening.png` … `phone-08-reserve.png`

## Defects Caught in First Pass & Verified Fixed
1. **P0 — `phone-00` Film B hijack (`js/film.js`):** `loadedmetadata` called `seek('B', 0)` which flipped `activeFilm` to `'B'`. Fixed via `applySeekTime()` so only `syncStage()` swaps active films.
2. **P0 — Portrait `r1-p.jpg` mismatch (`assets/stills/r1-p.jpg`):** Duplicate of `poster-p.jpg`; re-exported from actual portrait R1 closed-door frame (`a-p-1080.mp4` t=7.0s).
3. **P0 — `.ticks` colliding with `Reserve on Turo` (`desktop-06`) & cabin filmstrip (`desktop-04`, `phone-04`):** Fixed in `js/lettering.js` by hiding `.ticks` during `C` and `SP`.
4. **P0 — Fixed `.topbar` text bleed & `#the-car` heading clipping (`desktop-07`, `desktop-08`, `phone-07`):** Fixed via solid `body.is-released .topbar { background: #07080a; }` and `.chapter { scroll-margin-top: 88px; }`.
5. **P1 — Mobile copy / `.ticks` crowding (`phone-01`, `phone-05`):** Lifted mobile `.hero-copy` / `.walk-spec` above dedicated `.ticks` row.
6. **P1 — Contrast over floor glare / bright dash / `.topbar__motion`:** Strengthened cardless feathered bottom vignette and raised `.topbar__motion.is-shown` contrast.
7. **Missing favicon 404 (`index.html`):** Added inline SVG data-URI favicon (0 console errors).
8. **Non-blocking Phase 5 advisory:** Keep ~5% left nose margin clear in final `S1_P` portrait mid-arc clip.
