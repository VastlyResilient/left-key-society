# Complete reference experience audit

Use this when the owner asks for deep reference research or when a website build proposes to reproduce a specific reference behavior. A catalog entry, screenshot, computed-style trace, or convincing animation name is **not** a complete audit. The audit records what a visitor can actually encounter, what the browser reveals, and what an authorized editor explicitly shows. Never fill an unknown field with an inference.

## Classify the source before studying it

Record its stable ID, direct gallery/listing URL, runnable preview URL, source or editor URL if authorized, capture date, source revision if known, and relationship to duplicate records. Distinguish a working site, saved runnable code, recorded clip, gallery mockup, and text prompt. A mockup can support visual composition; a clip supports only visible frames; neither supports unshown menus, reverse scroll, mobile, route coverage, or exact timing. Do not call a record a unique website if it is another entry for the same destination.

## Build the visitor route and state graph

For every publicly reachable route, inventory its sections, visible controls, media, forms, dialogs, drawers, disclosures, tabs, carousels, sticky objects, anchors, error/empty states, and internal destinations. Follow every safe visitor action through to its resulting state or route. Inspect hidden controls revealed by opening menus, drawers, accordions and carousels. Label external transactions, live form submissions, authentication, and inaccessible states explicitly instead of pretending they were exercised. Include the 404 route and relevant legal/support routes when the site exposes them. Close the route inventory using navigation, sitemap and discovered links; note any pagination or dynamic route family not fully traversed.

## Observe each motion as a causal sequence

For each moving element or group, save an evidence-linked sequence record:

1. **Role and layout:** Section and element identity, typography, imagery, spatial hierarchy, overlap/crop, and the visitor decision it supports. Explain the observed design move, not just its visual style.
2. **Start and trigger:** Initial visual state before load/scroll/hover/click; whether the trigger is time, viewport entry, scroll progress, pointer, keyboard, media playback, route change, or a combination. Run a no-scroll waiting control before attributing changes to scrolling.
3. **Timeline:** Capture intermediate frames, pauses, end and exit states at measured scroll positions or elapsed times. Record order and overlap among text, image, line, card and control; record where a pinned object starts and releases.
4. **Dynamics:** Measure duration, delay, easing or spring parameters, opacity, transform, clip, scale, blur and media time when exposed. State whether values came from authored source/editor, browser CSS/WAAPI, frame measurement, or estimate. Private editor settings remain unknown without authorized access.
5. **Interruption:** Stop halfway, scroll backward, scroll quickly past, revisit, resize, refresh mid-state, and test repeated activation. Record whether the sequence reverses, snaps, replays, freezes, or retains state.
6. **Interaction states:** Hover, keyboard focus, click/tap, open/close, Escape, backdrop click, disabled, active and error states for each applicable control. Record exact visual and navigation outcomes, including no-ops and placeholder destinations.
7. **Responsive behavior:** Repeat at desktop, tablet and phone widths and at least one short viewport. Check a real touch device/browser when the claim concerns touch, iOS video or native scroll. Note effects that reorder, shorten, disappear or change trigger on mobile.
8. **Viewer experience:** Describe how the page guides attention and action from arrival through footer and into the next route; identify moments of confusion, inaccessible controls, low contrast, fatigue, or meaningful delight. Separate observations from taste or transfer recommendations.

Use screen recording or closely spaced frames for sequences whose timing matters. A three-frame opening/middle/footer board is a route map, not a motion timeline. Preserve raw trace and browser/error metadata beside any interpretation. Verify media, stylesheet and font loading and allow preloaders to settle before judging the site's behavior.

## Certification and retrieval

Each route receives `unobserved`, `captured`, `interpreted`, or `interaction-verified`. A source reaches `experience-audited` only when every available route and relevant control state has been visually and behaviorally reviewed at supported viewports, with exact/estimated/unknown provenance on every significant motion claim. A separate `editor-verified` flag applies only to components whose authored settings were actually inspected; it never implies all source routes share those settings. For an unavailable source, record `source-unavailable` and its missing evidence; do not silently substitute a lookalike.

Only promote a reusable move to the decision library after identifying its causal mechanism, observed visitor value, mobile adaptation, and any defect that must not be copied. For a new company, choose references by business fit and visitor task, then restyle and test the selected move within that company's identity. Do not copy a complete reference facade across businesses. A new source revision or changed live site requires rechecking the affected claims. Report the audit's completed and inaccessible parts separately; never turn the number of indexed or captured records into a statement that they were exhaustively studied.
