/**
 * Staged scroll-controlled HTML lettering & HUD choreography (Task 14 / DESIGN.md §4).
 * Hard rule V4: at true p = 0, ONLY wordmark and top-right Reserve are visible.
 * Every other text element has its own scroll interval, stays inert while hidden,
 * and returns deterministically to opacity 0 on reverse scroll.
 */
function ramp(p, start, end) {
  if (p <= start) return 0;
  if (p >= end) return 1;
  return (p - start) / (end - start);
}

function windowAlpha(p, inStart, inEnd, outStart, outEnd) {
  const aIn = ramp(p, inStart, inEnd);
  if (outStart == null) return aIn;
  const aOut = 1 - ramp(p, outStart, outEnd);
  return Math.max(0, Math.min(1, Math.min(aIn, aOut)));
}

function setNode(el, alpha, shiftPx = 12, interactiveThreshold = 0.75) {
  if (!el) return;
  const a = Math.max(0, Math.min(1, alpha));
  el.style.opacity = a.toFixed(4);
  if (shiftPx !== 0) {
    el.style.transform = `translate3d(0, ${((1 - a) * shiftPx).toFixed(2)}px, 0)`;
  }
  const active = a >= interactiveThreshold;
  el.style.pointerEvents = active ? 'auto' : 'none';
  if ('inert' in el) el.inert = !active;
  el.setAttribute('aria-hidden', active ? 'false' : 'true');
  el.classList.toggle('is-interactive', active);
}

export function applyLettering(p, stage) {
  const topbar = document.querySelector('[data-topbar]');
  if (topbar) {
    // Continuous smooth header settle across p = 0..0.12 (never a sudden Boolean threshold!)
    const settle = ramp(p, 0.0, 0.12);
    topbar.style.setProperty('--settle', settle.toFixed(4));
  }

  // T1: Location eyebrow (Worcester, MA · 01610) — enters in S0, exits before door opens
  setNode(document.querySelector('[data-reveal="loc"]'), windowAlpha(p, 0.02, 0.06, 0.21, 0.25), 10, 0.5);

  // T2a & T2b: Staggered display headline lines across S1 (also hide parent h1 cleanly at p=0!)
  const a1 = windowAlpha(p, 0.09, 0.13, 0.22, 0.25);
  const a2 = windowAlpha(p, 0.13, 0.17, 0.22, 0.25);
  setNode(document.querySelector('.hero-copy__title'), Math.max(a1, a2), 0, 0.5);
  setNode(document.querySelector('[data-reveal="h1a"]'), a1, 14, 0.5);
  setNode(document.querySelector('[data-reveal="h1b"]'), a2, 14, 0.5);

  // T3: Top-left nav links (THE CAR · INSIDE · 360) — strictly hidden & inert at p=0, arrive late S1 and stay!
  const navAlpha = ramp(p, 0.18, 0.24);
  setNode(document.querySelector('[data-reveal="nav"]'), navAlpha, 0, 0.8);

  // Motion toggle utility button appears subtly alongside nav links
  const motionBtn = document.querySelector('[data-motion-toggle]');
  if (motionBtn) motionBtn.classList.toggle('is-shown', navAlpha > 0.7);

  // T4: Bottom-right progress ticks (hidden during interactive C cabin dock and SP spin bar so controls never overlap!)
  const ticksWrap = document.querySelector('[data-reveal="ticks"]');
  if (ticksWrap) {
    const inInteractive = stage && (stage.beat === 'C' || stage.beat === 'SP');
    const tAlpha = inInteractive ? 0 : windowAlpha(p, 0.05, 0.08, 0.985, 1.0);
    ticksWrap.style.opacity = tAlpha.toFixed(4);
    const activeIdx = p < 0.26 ? 0 : p < 0.50 ? 1 : p < 0.74 ? 2 : 3;
    ticksWrap.querySelectorAll('[data-tick]').forEach((el, idx) => {
      el.classList.toggle('is-active', idx === activeIdx);
    });
  }

  // T5: Cabin UI Dock (Beat C strictly p=0.50..0.62 — NEVER visible over half-open door!)
  const inCabin = stage && stage.beat === 'C';
  const cabinAlpha = inCabin ? windowAlpha(p, 0.50, 0.515, 0.605, 0.62) : 0;
  setNode(document.querySelector('[data-reveal="cabin"]'), cabinAlpha, 12, 0.6);

  // T6: Walk-around spec line (Beat S5 p=0.76..0.86)
  setNode(document.querySelector('[data-reveal="walk-spec"]'), windowAlpha(p, 0.76, 0.80, 0.84, 0.86), 10, 0.5);

  // T7: Spin proof bar + Reserve CTA (Beat SP p=0.87..1.00)
  const inSpin = stage && stage.beat === 'SP';
  const spinAlpha = inSpin ? ramp(p, 0.87, 0.90) : 0;
  setNode(document.querySelector('[data-reveal="spin-bar"]'), spinAlpha, 10, 0.6);
}
