# Non-regression release gate

The owner repeatedly saw a previously working feature disappear after an unrelated edit: Beyond Limits menu labels were hidden by a new responsive breakpoint; scroll films on several sites appeared frozen after styling or delivery changes. Treat preservation of accepted behavior as a release requirement. A successful build, a single viewport screenshot, and a newly repaired component do not establish that preservation.

## Before editing

Record the site's current accepted invariants in a compact project-specific checklist: visible navigation and its destinations, logo/header states, film or frame progress, staged text, primary CTAs, important content routes, and mobile behavior. Save representative rendered before states. Identify shared CSS, JavaScript, assets, state/storage and breakpoints touched by the proposed edit, including indirect dependents. Keep existing user-approved behavior unless the user explicitly asks to change it.

## During the edit

Make the narrowest coherent change. When an approved feature's behavior changes, update the acceptance checklist and explain why. Convert recurring failures into project regression checks that assert **visible behavior**, not only DOM presence or HTTP success: menu labels within the available width, film frames actually changing during forward and reverse scroll, text appearing in the intended order, overlays dismissing and restoring focus, links reaching the intended redesigned destination. Do not rely on opacity, element count or successful asset loading alone to prove that the visitor can see and use the feature.

## Before publication

Compare before and after at the actual user/browser width, representative desktop and phone widths, and immediately on both sides of every changed breakpoint. Inspect initial, intermediate, final and reverse scroll states; light/dark section boundaries; open/closed menus and disclosures; keyboard/touch equivalents; reload and direct anchors. Verify old approved features alongside the new work, with scope expanded for shared header, global CSS, media loader or routing changes. Recheck image/video quality and real text contrast where layers move over one another.

Run the relevant automated regression checks and have an independent agent review the rendered affected states from a visitor's perspective. Fix every material regression it finds and repeat the affected checks. Publish only after the local gate passes, then repeat a focused smoke test on the **deployed URL and exact revision**; verify that the actual host serves the new assets and that the owner-facing viewport still matches. If public behavior differs, repair and redeploy before calling the task complete. Record tested widths/engines and any unverified physical-device limits precisely.

Do not promise that any website can never fail under every browser, cache or network condition. This gate is a hard obligation to detect and repair foreseeable regressions before delivery, and to avoid claiming completion when a known accepted element is missing or invisible.
