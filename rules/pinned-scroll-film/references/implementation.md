# Approved implementation reference

Working app: /Users/bobby/Documents/New project/site-engine/nhhr
Relevant files: src/App.jsx, src/continuous.css, src/SectionMenu.jsx, src/DetailPage.jsx, src/details.css.
Owner approval covers the pinned scrolling pattern, not the existing rejected backing-up film.

Reference dimensions: 340svh desktop runway, 310svh mobile; sticky stage100svh. Divide scroll distance by runway minus viewport height. Film reaches its final frame at90% of that distance; reserve remainder as a complete-layout hold. This is a starting point, not a universal length.

Reveal ranges on normalized film progress: location .05–.18; headline .18–.45; supporting copy .43–.60; actions .60–.78; rail and invitation .78–.94. Clamp each range0–1. Keep hidden controls inert until visible enough to use. Reduced-motion shows all content and uses normal scrolling.

After release, ramp blur from0 to16px over roughly half a viewport; a slight background scale prevents blurred-edge gaps. Freeze the film at duration minus a small decoder-safe offset. Use latest-target seeking when the decoder is busy; do not play and scrub concurrently. Keep a still fallback. Encode short keyframe intervals for seeking, inspect device performance and avoid hiding playback errors as successful animation.

If mobile Safari does not visibly repaint paused-video seeks despite correct encoding, readiness and range delivery, derive an optimized mobile frame sequence from the accepted film. Map the same normalized progress to frame index and HTML stages, so the experience remains one reversible film rather than a carousel. Do not download both the desktop MP4 and mobile frames on a phone. Inspect the mobile opening, middle action, final resolved frame, release and reverse path; retain the native MP4 for verified desktop playback.

Keep decoded frame objects strongly referenced for the lifetime of the sequence. Creating temporary `Image` objects and retaining only their URLs does not guarantee that a mobile browser will keep the decoded frames. Warm the sequence after the initial page load, prioritize the opening and currently requested frames, and keep the last successful frame visible until its replacement has loaded and decoded. Rapid scroll must not repeatedly replace `src` with unfinished requests, because mobile browsers may cancel them and leave the stage blank or apparently frozen. A failed frame must reveal a verified poster without collapsing the pinned layout.

Evaluate frame-sequence resolution after the final mobile cover crop, not from the uncropped file dimensions. A landscape frame can appear soft when a narrow portrait slice is enlarged. When the mobile composition is stable, crop each frame from the accepted source film at that portrait aspect before encoding, preserve the exact timestamps and motion, avoid upscaling and lossy intermediate images, and choose compression by inspecting real rendered size alongside total transfer weight. This changes delivery quality, not the animation. Keep the original film and prior export available until the sharper sequence passes opening/middle/final and forward/reverse checks.

Header interpolation uses a smoothstep easing of the first ~30% of film progress. Background opacity, dimensions and control scale share this progress. Header remains fixed throughout, so there is no positioning snap.

Maintain native scroll: no wheel interception or forced blocking of navigation. Real company pages remain available through accessible links. Initial hash navigation in a client-rendered app must run after mount; stable image dimensions reduce anchor movement during loading.

Scroll-cue decision: first test whether the opening frame already communicates continuation. Use text only when visitors need instruction and a clean text-safe region exists. Prefer a minimal icon when wording would block the subject or weaken the art direction; omit the cue when the layout is already obvious. A moving arrow should travel only a few pixels, fade between cycles, disappear as progress advances, retain an accessible name and stop animating for reduced motion unless the visitor explicitly enables full motion.
