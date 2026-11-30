# Reference Reel Analysis — Left Key Society

- **Source file (internal, git-ignored):** `production/refs/reel/reel.mp4` (`1080×1920`, `30 fps`, `20.6 s`, phone recording of a laptop browser showing a dark luxury scroll-film website).
- **Extracted frames:** `production/refs/reel/frames/0001.png` … `0206.png` (`ffmpeg -i reel.mp4 -vf fps=10`).
- **Source attribution search (2026-11-30):** Creator identified via web search as Lynam Up Media / Agency MAX (`lynamupmedia.com`), showcasing scrubbable scroll-film websites built from sequential frames. No live public URL of this exact laptop demo site was found; per Task 2, all measurements below come strictly from the 20.6 s recording and every unobservable item is labelled `Estimated` or `Unknown`.
- **Coordinate system:** Fractions `(x, y, w, h)` measured relative to the laptop screen viewport inside the recording (`x=0` left bezel, `x=1` right bezel, `y=0` top bezel, `y=1` bottom bezel).

---

## 1. Distinct UI States Observed Across `0001.png`–`0206.png`

### State 0 — Persistent Top Navigation Bar (visible across all states, e.g. `0005.png`, `0016.png`, `0092.png`, `0106.png`)
| Element | Position `(x, y)` | Relative size | Trigger / behavior | Provenance |
|---|---|---|---|---|
| Left nav group (`CARS`, `AIRCRAFT`, `DEPARTURE`) | `x: 0.14–0.32`, `y: 0.045` | Text height ~`0.012 vh`, wide uppercase tracking | Persistent across states in reel. **Departure V4:** hidden at `p=0` on Left Key Society, revealed during S1 (`p=0.18–0.25`) as `THE CAR`, `INSIDE`, `360` (D11). | Observed (placement), Estimated (font/px), Unknown (hover/mobile collapse) |
| Centre brand mark | `x: 0.50` centered, `y: 0.045` | Circle ~`0.032 vh` diameter with italic `N` | Persistent anchor. **Adaptation (§5.2 rule 7, Task 1):** replaced by crisp uppercase text wordmark `LEFT KEY SOCIETY` (no invented emblem/monogram). | Observed (placement), Adapted (text wordmark) |
| Right action (`RESERVE`) | `x: 0.80–0.87`, `y: 0.045` | Hairline box `w≈0.075`, `h≈0.036`, `1px solid rgba(255,255,255,0.45)` | Persistent primary CTA. Visible at `p=0`. Links to Turo listing (D8). | Observed (placement & outline), Unknown (hover fill/focus) |
| Top bar backdrop | `y: 0.00–0.11` | Full width, subtle top dark vignette only | Transparent over dark upper sky/hangar (no solid opaque rectangle). | Observed |

### State 1 — Opening Night Apron & Headline (`0005.png`, `0016.png`)
| Element | Position `(x, y)` | Relative size | Trigger / behavior | Provenance |
|---|---|---|---|---|
| Wet-apron hangar night scene | Full bleed `0.00–1.00` | `100vw × 100vh` | Scroll-scrubbed footage; warm floodlights + cool mist + wet reflections. | Observed |
| Tiny eyebrow (`THREE CARS. ONE RAMP.`) | `x: 0.15`, `y: 0.72` | ~`0.011 vh`, uppercase tracked, ~65% white | Appears as hero settles. **Left Key (V4):** appears in S0 (`p=0.02–0.07`) as `WORCESTER, MA · 01610`. | Observed (`0016.png`), Estimated (timing) |
| Two-line display headline (`Escalade, Maybach / or Phantom.`) | `x: 0.15`, `y: 0.75–0.87` | ~`0.056 vh` per line (~44–56 px desktop), light-weight neo-grotesque (300), tight leading ~`1.06`, white `#F4F4F2` | Appears at lower-left over dark wet tarmac reflections (no backdrop card). **Left Key (V4):** hidden at `p=0`, revealed in word groups across S1 (`p=0.09–0.19`). | Observed (`0005.png`, `0016.png`), Estimated (font & size), Unknown (exact easing) |
| Action pill (`▶ Watch them arrive` / `Step aboard →`) | `x: 0.15`, `y: 0.90` (`0016.png`); centered `x: 0.50`, `y: 0.91` (`0106.png`) | Pill `h≈0.036 vh`, dark translucent border (`0016.png`) or warm champagne gold `#DFC078` fill with dark ink (`0106.png`) | Secondary/contextual jump pill. | Observed (`0016.png`, `0106.png`), Unknown (click behavior) |
| Progress ticks | `x: 0.82–0.87`, `y: 0.90` | 3–4 thin horizontal bars (`2px` tall, active bar bright white, inactive ~28% white) | Reflects active chapter along bottom-right edge. | Observed (`0005.png`, `0016.png`) |

### State 2 — Approach, Unattended Door Swing & Step-In (`reel-key-states.jpg` rows 1–2, `0025.png`–`0075.png`)
| Element | Position `(x, y)` | Relative size | Trigger / behavior | Provenance |
|---|---|---|---|---|
| Unobstructed full-bleed motion | Full bleed `0.00–1.00` | `100vw × 100vh` | Camera arcs from front three-quarter to side; door swings open smoothly (~65°) with **no person visible**; warm cabin light illuminates seats; camera moves cleanly through door opening into cabin. | Observed |
| Stage copy | Hidden | — | Zero lower headlines during door swing & entry so geometry and cabin reveal remain completely unobstructed. | Observed |

### State 3 — Cabin View & Filmstrip Selector (`0092.png`, `0096.png`)
| Element | Position `(x, y)` | Relative size | Trigger / behavior | Provenance |
|---|---|---|---|---|
| Cabin title (`Rolls-Royce Phantom`) | `x: 0.06`, `y: 0.77` | ~`0.042 vh` light grotesque, pure white | Shown at cabin rest plateau (`p=0.50–0.62`). Left Key: `2014 Porsche 911 Carrera`. | Observed (`0092.png`) |
| One-line spec subtitle | `x: 0.06`, `y: 0.82` | ~`0.015 vh`, muted cool light grey `rgba(244,244,242,0.72)` | Directly below title. Left Key: `991.1 Cabriolet · Solid White over Yachting Blue leather · 4 seats · PDK automatic`. | Observed (`0092.png`) |
| Right cabin pill pair (Gold primary + Outlined `← Back`) | `x: 0.80–0.94`, `y: 0.785` | Two compact rounded pills (`h≈0.036 vh`), warm gold `#DFC078` + hairline dark translucent pill | Left Key: `Continue →` (gold, scrolls smoothly past `p=0.62`) and `← Back` (scrolls smoothly to `p=0.26`). | Observed (`0092.png`), Unknown (keyboard focus) |
| Bottom thumbnail filmstrip | `x: 0.06–0.94`, `y: 0.86–0.96` | Row of horizontal 16:7 thumbnails (`h≈0.095 vh`, gap `8px`); active thumb outlined with `1.5px solid #FFFFFF`, inactive `1px solid rgba(255,255,255,0.22)`; tiny bottom-left label inside each tile | Left Key: 5 preset panorama viewpoints (`Dash`, `Driver`, `Passenger`, `Rear`, `Console`) that smoothly ease `pano.lookAt(yaw, pitch)`. | Observed (`0092.png`), Adapted (5 cabin viewpoints vs multi-car switcher) |

---

## 2. Explicit Evidence Limits
- **Observed directly:** dark wet-tarmac night palette, top 3-zone transparent nav layout, hairline rectangular `RESERVE` button, light neo-grotesque bottom-left typography without card panels, champagne-gold secondary action pill, horizontal progress ticks, unattended door-open-and-enter choreography, and bottom-docked cabin title + one-line spec + dual pills + outlined thumbnail filmstrip.
- **Estimated:** exact typeface (light neo-grotesque approximated by licensed SIL OFL `Hanken Grotesk`), exact px sizes, padding proportions, transition durations, and scroll-to-time sensitivity.
- **Unknown (not present in recording):** live font files, exact easing curves, hover/focus states, tablet & mobile responsive layout, reduced-motion / no-JS behavior, and any sections below the pinned film. Per departure **V6** and `AGENTS.md`, MotionSites and X studies supply the verified patterns for the below-film sections, CTA hierarchy, and responsive rules in `DESIGN.md`.
