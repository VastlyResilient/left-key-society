/**
 * Staged scroll-controlled HTML lettering & HUD choreography (Task 14 / DESIGN.md §4).
 * Zero layout-thrashing edition: caches all DOM nodes once and skips redundant style writes on scroll.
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

let els = null;
const nodeCache = new WeakMap();
let lastMotionShown = null;
let lastTicksAlpha = -1;
let lastActiveTick = -1;

function getEls() {
  if (els) return els;
  const ticksWrap = document.querySelector('[data-reveal="ticks"]');
  els = {
    loc: document.querySelector('[data-reveal="loc"]'),
    h1Title: document.querySelector('.hero-copy__title'),
    h1a: document.querySelector('[data-reveal="h1a"]'),
    h1b: document.querySelector('[data-reveal="h1b"]'),
    nav: document.querySelector('[data-reveal="nav"]'),
    motionBtn: document.querySelector('[data-motion-toggle]'),
    ticksWrap,
    ticks: ticksWrap ? [...ticksWrap.querySelectorAll('[data-tick]')] : [],
    cabin: document.querySelector('[data-reveal="cabin"]'),
    walkSpec: document.querySelector('[data-reveal="walk-spec"]'),
    spinBar: document.querySelector('[data-reveal="spin-bar"]'),
    scrollCue: document.querySelector('[data-reveal="scroll-cue"]'),
  };
  return els;
}

function setNode(el, alpha, shiftPx = 12, interactiveThreshold = 0.75) {
  if (!el) return;
  const a = Math.max(0, Math.min(1, alpha));
  const qA = Math.round(a * 200) / 200; // 0.5% precision avoids sub-visual string churn
  const active = qA >= interactiveThreshold;
  const prev = nodeCache.get(el);
  if (prev && prev.a === qA && prev.active === active) return;

  if (!prev || prev.a !== qA) {
    el.style.opacity = qA === 0 ? '0' : qA === 1 ? '1' : qA.toFixed(3);
    if (shiftPx !== 0) {
      const y = (1 - qA) * shiftPx;
      el.style.transform = y < 0.05 ? 'translate3d(0,0,0)' : `translate3d(0,${y.toFixed(1)}px,0)`;
    }
  }
  if (!prev || prev.active !== active) {
    el.style.pointerEvents = active ? 'auto' : 'none';
    if ('inert' in el) el.inert = !active;
    el.setAttribute('aria-hidden', active ? 'false' : 'true');
    el.classList.toggle('is-interactive', active);
  }
  nodeCache.set(el, { a: qA, active });
}

export function applyLettering(p, stage) {
  const n = getEls();

  // T0: Subtle non-text opening scroll cue hairline (visible at p=0, fades cleanly out by p=0.04)
  const reduced = document.body.classList.contains('is-reduced-motion');
  setNode(n.scrollCue, reduced ? 0 : 1 - ramp(p, 0.0, 0.04), 6, 2.0);

  // T1: Location eyebrow (Worcester, MA · 01610) — enters in S0, exits before door opens
  setNode(n.loc, windowAlpha(p, 0.02, 0.06, 0.21, 0.25), 10, 0.5);

  // T2a & T2b: Staggered display headline lines across S1
  const a1 = windowAlpha(p, 0.09, 0.13, 0.22, 0.25);
  const a2 = windowAlpha(p, 0.13, 0.17, 0.22, 0.25);
  setNode(n.h1Title, Math.max(a1, a2), 0, 0.5);
  setNode(n.h1a, a1, 14, 0.5);
  setNode(n.h1b, a2, 14, 0.5);

  // T3: Top-left nav links (THE CAR · INSIDE · 360)
  const navAlpha = ramp(p, 0.18, 0.24);
  setNode(n.nav, navAlpha, 0, 0.8);

  const motionShown = navAlpha > 0.7;
  if (n.motionBtn && motionShown !== lastMotionShown) {
    lastMotionShown = motionShown;
    n.motionBtn.classList.toggle('is-shown', motionShown);
  }

  // T4: Bottom-right progress ticks
  if (n.ticksWrap) {
    const inInteractive = stage && (stage.beat === 'C' || stage.beat === 'SP');
    const tAlpha = Math.round((inInteractive ? 0 : windowAlpha(p, 0.05, 0.08, 0.985, 1.0)) * 200) / 200;
    if (tAlpha !== lastTicksAlpha) {
      lastTicksAlpha = tAlpha;
      n.ticksWrap.style.opacity = tAlpha === 0 ? '0' : tAlpha === 1 ? '1' : tAlpha.toFixed(3);
    }
    const activeIdx = p < 0.26 ? 0 : p < 0.50 ? 1 : p < 0.74 ? 2 : 3;
    if (activeIdx !== lastActiveTick) {
      lastActiveTick = activeIdx;
      for (let i = 0; i < n.ticks.length; i++) {
        n.ticks[i].classList.toggle('is-active', i === activeIdx);
      }
    }
  }

  // T5: Cabin UI Dock (Beat C strictly p=0.50..0.62)
  const inCabin = stage && stage.beat === 'C';
  const cabinAlpha = inCabin ? windowAlpha(p, 0.50, 0.515, 0.605, 0.62) : 0;
  setNode(n.cabin, cabinAlpha, 12, 0.6);

  // T6: Walk-around spec line (Beat S5 p=0.76..0.86)
  setNode(n.walkSpec, windowAlpha(p, 0.76, 0.80, 0.84, 0.86), 10, 0.5);

  // T7: Spin proof bar + Reserve CTA (Beat SP p=0.87..1.00)
  const inSpin = stage && stage.beat === 'SP';
  const spinAlpha = inSpin ? ramp(p, 0.87, 0.90) : 0;
  setNode(n.spinBar, spinAlpha, 10, 0.6);
}
