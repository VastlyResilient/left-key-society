# Feel-first demos, design previews and site speed — Starwell.bot, October 28–30, 2026

Owner-approved on starwell.bot ("this is a solid job"). Source: `~/starwell-si-site`, live section
`src/components/steps/SolaGlass.tsx`. Transfer the reasons and mechanisms; derive each company's own look.

## 1. Explain the service the way an owner feels it

The owner's rule: **owners care less about the product than about how it makes them feel.** A "how it works"
section for non-technical owners succeeded only after these changes, each a direct owner correction:

- **Show a computer doing the work.** Each step card holds a small app window: a title bar, a sidebar listing
  the steps with the current one lit, and a main pane split into labelled sections. A pointer moves and clicks
  through it, as in the Sola reference (`framer33-sola`). The window sits inset in the card and runs off its
  right and bottom edges rather than filling it ("cut in, not full screen").
- **Plain words only.** Use "Book your free call", "What you told us", "Needs your OK", "Sound right?". Cut
  dropdowns, sliders, info icons and progress bars that only a technical visitor would read.
- **One thing per screen, unhurried.** The owner rejected a click that both booked a time and showed notes.
  Give each state change its own screen:
  - Book a time, with a "Booked for Wednesday at 2:00" confirmation.
  - The call itself: two people taking turns, a bar filling, then "Call ended".
  - Only then the notes, and only then the "Send my plan" button.

  Hold results for 1.5–3.5 s. A full scene loop of about 25 s is fine.
- **Every approval goes somewhere.** A click must not just tick a box. It moves the window to a screen showing
  what happened (the plan opens, the test call plays, the reply is delivered in the conversation), then to a
  **calm "done" screen**: a softly breathing ring, one reassuring line ("All caught up. Nothing else needs
  you right now."), and the shade over the photo lifts with a warm glow. This should read as relief, not a
  celebration: no confetti.
- **Show the real thing.** Display the actual customer message and the exact drafted reply. It should be warm,
  professional and specific: what you'll do, a price range, two time slots, and a closing question. The owner
  wrote the final reply copy; offer a draft and let them edit it.
- **Use their words.** Write the call notes as quotes from the owner ("I miss calls after 5."), under "What you
  told us", in the site's italic serif. That reads as listening rather than as a report.
- **Name the pain under each screen.** Add a two-row breakdown: "As it is" (the pain, in the owner's words, in
  grey) above "With [company]" (the fix, in bold, on a dark strip that wipes in once). Keep each row to one
  short line.
- **Flag example content.** Names, prices and times in demos are illustrative. List them for the owner to
  approve; never present them as client results.

Ideas the owner liked for next steps:
- A few seconds of real call audio with live captions.
- An approval arriving on a phone lock screen.
- An evening summary text.
- The customer's side of the conversation.
- Physical swipe or sling buttons (React Bits, library `x-004`).

### Implementation notes (all verified)
- **Loop engine:** a phase index advanced by `setTimeout`. It pauses while off screen (`useInView`). With
  reduced motion it shows a meaningful still phase, not the empty first frame.
- **Screens:** stacked absolutely in one positioned pane, with a cross-fade plus a 0.8em rise and 0.985 scale.
  The pointer is positioned in that pane, so measure targets relative to it with `getBoundingClientRect`.
  Measuring relative to the window gives offsets wrong by the title bar and sidebar.
- **Phone scaling:** give the card `container-type: inline-size` and the window `font-size: clamp(…, 2.9cqi, …)`
  with every size in `em`. Phones then show the same scene, smaller. This satisfies mobile parity without a
  separate layout.
- **Reveals that must not be missed:** watch the wrapper, not an element clipped to nothing. Use
  `margin: '100000px 0px -12% 0px'` so a box already scrolled past still counts as seen after a fast flick.

## 2. Liquid glass that doesn't slow Safari

Use the Liquid Glass Agency recipe (library `motion-018`, `build/src/index.css` lines 34–93):
- A near-clear gradient fill (`rgba(255,255,255,.2)` → `.07`).
- An inset 1px top highlight.
- A 1.4px `::before` rim whose vertical gradient glints at the top and bottom edges, masked to a ring with
  `mask-composite: exclude` / `-webkit-mask-composite: xor`.

**Do not use a live `backdrop-filter`** for the frosted look. Place the glass over a copy of the photo that is
**already blurred** (bake the blur in PIL at the displayed scale; about 17 KB at 600 px). It looks the same and
costs nothing to scroll. The same trick replaced a full-screen `backdrop-filter: blur(8px)` in the Rivelle
projector panels.

## 3. Showing design options as previews

The owner liked this way of choosing between designs:
1. **Build options as recreations, behind a query parameter.** Build each option as a recreation of one
   library reference: read its `dossier.md`, its `rebuild/`, and its capture frames, where
   `capture/home/desktop/f-NNN.jpg` sits at scrollY = NNN × 225. Swap in the company's real content and put
   the option behind `?h=N` on the live page.
2. **Keep the live page unchanged until the owner picks.** Keep every past option reachable afterwards.
3. **Run options in parallel safely.** Pre-wire a stub file per option into the page, then give each parallel
   agent one file, its own `vite --port`, and the rules: no build, deploy or commit; facts only from the
   content file; no live backdrop blur or SVG filters; phones must work.
4. **Review everything yourself.** Screenshot every option on desktop and phone, test Safari frame rate,
   check every fact, then publish.
5. **Report to the owner.** Send the preview links and screenshot sheets. List each deviation from the
   reference and every invented example.

## 4. When the owner says the site is "laggy"

Measure **input lag**, not only frames per second. The site ran at 54–60 fps and still felt laggy:
- **The cause:** Lenis with `duration: 1.1` restarts a 1.1-second ease on every wheel tick, so the page kept
  moving about 0.7 s after the input stopped.
- **The fix:** switch to `lerp: 0.3`. The trailing drops to about 0.1–0.25 s, and the smooth feel stays. Lenis
  is already off on touch devices.
- **The test:** `scripts/qa-lag.mjs` measures it.

Safari paints on the main thread, so test it on a **Retina screen**: `scripts/qa-webkit-ab.mjs` with `DSF=2`.
It turns one suspected cost off at a time (`V='name|css'`); a screen at 1× hides paint cost.
- **SVG `feTurbulence` grain** used as a background image re-rasterizes on every scroll strip:
  - Give the grain layer its own compositing layer (`will-change: transform`).
  - Draw it as a **small tile**: `container-type: size` on the grain layer, a `::before` with
    `background-size: 33.333cqmin`, and `baseFrequency` divided by 3. The old single image was sized to the
    layer's shorter side (`contain`), so this gives identical grain, not just similar grain.
  - Result: Safari at Retina went from 54 to 60 fps. Compare grain samples by eye and with image statistics
    before shipping.
- **Avoid shipping baked grain images.** A 1440 px noise image costs 1–3 MB, which makes loading slower.
- **Preload each page's code chunk** with a `transformIndexHtml` plugin that adds `<link rel="modulepreload">`.

**Screenshot trap:** headless Chrome at device scale factor 1.5 or above shows black, unpainted tiles in
screenshots. Confirm with headed Chrome (real GPU) before chasing a rendering bug that visitors never see.

## 5. Team headshots that match

- **Cut-out:** Apple Vision foreground mask (Swift `VNGenerateForegroundInstanceMaskRequest`), then one shared
  studio-grey radial backdrop for every person.
- **Framing:** square crops matched to the same face scale.
- **Backdrop spill:** remove tint from the old backdrop caught in hair edges, e.g. a blue studio wall. Grey out
  blue- or green-leaning pixels in the hair region; skin is red-dominant, so it is safe.
- **Small sources:** blend a Real-ESRGAN x4 pass at 50% with a plain upscale. A full pass over-smooths skin.
- **Never alter faces.** Use only real photos of the real people. If a sharp original is available, use it
  instead of upscaling.
