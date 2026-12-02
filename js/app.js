/**
 * Main 3-Mode Immersive Controller (`js/app.js`).
 * Modes:
 * - `spin`    (default): Locked 100dvh infinite scroll-loop 360° exterior around the 911 Cabriolet.
 * - `cabin`   (clicked "Step Inside"): Locked 100dvh 70° desktop / 60° portrait 8K 360° interior.
 * - `details` (clicked "About the Car"): Unlocked scrollable editorial chapters & Reserve links.
 */
import { initPano, showPano, preloadPano, easeToEntry, getPanoState } from './pano.js?v=20261202a';
import { initSpin, showSpin, setFrame, nudgeSpin, getSpinState } from './spin.js?v=20261202a';

let mode = 'spin';

function isReducedMotion() {
  return window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

function updateModeTabs(nextMode) {
  document.querySelectorAll('[data-mode-tab]').forEach((btn) => {
    const active = btn.dataset.modeTab === nextMode;
    btn.classList.toggle('is-active', active);
    if (active) btn.setAttribute('aria-current', 'page');
    else btn.removeAttribute('aria-current');
  });
}

export function setMode(nextMode, targetAnchor = null) {
  if (nextMode !== 'spin' && nextMode !== 'cabin' && nextMode !== 'details') return;
  const prev = mode;
  mode = nextMode;

  const reduced = isReducedMotion();
  const lockViewport = !reduced && (mode === 'spin' || mode === 'cabin');

  document.documentElement.classList.toggle('is-locked', lockViewport);
  document.body.classList.remove('mode-spin', 'mode-cabin', 'mode-details');
  document.body.classList.add(`mode-${mode}`);
  updateModeTabs(mode);

  if (prev === 'cabin' && mode !== 'cabin') {
    easeToEntry();
  }

  showSpin(mode === 'spin');
  showPano(mode === 'cabin');

  if (mode === 'details') {
    if (targetAnchor) {
      requestAnimationFrame(() => {
        const el = document.querySelector(targetAnchor);
        if (el) el.scrollIntoView({ behavior: 'auto', block: 'start' });
        else window.scrollTo(0, 0);
      });
    } else {
      window.scrollTo(0, 0);
    }
  } else {
    window.scrollTo(0, 0);
  }
}

function boot() {
  initPano('assets/pano/equirect.jpg?v=20261202a');
  initSpin({
    onReady: () => {
      // Once all 120 exterior spin frames are in RAM, quietly warm the 8K cabin panorama
      if (typeof window.requestIdleCallback === 'function') {
        window.requestIdleCallback(() => preloadPano(), { timeout: 2500 });
      } else {
        setTimeout(() => preloadPano(), 600);
      }
    },
  });

  // Wire all mode switcher buttons & links
  document.querySelectorAll('[data-set-mode]').forEach((el) => {
    el.addEventListener('click', (e) => {
      const targetMode = el.dataset.setMode;
      const href = el.getAttribute('href');
      if (targetMode) {
        e.preventDefault();
        const anchor = href && href.startsWith('#') && href !== '#top' ? href : null;
        setMode(targetMode, anchor);
      }
    });
    // Start warming cabin panorama immediately on hover/touch of any "Step Inside" trigger
    if (el.dataset.setMode === 'cabin') {
      el.addEventListener('pointerenter', () => preloadPano(), { once: true, passive: true });
      el.addEventListener('touchstart', () => preloadPano(), { once: true, passive: true });
    }
  });

  // Escape key returns cleanly from Cabin or About Details back to the 360° exterior showcase
  window.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && mode !== 'spin') {
      e.preventDefault();
      setMode('spin');
    }
  });

  // Support direct hash links (#the-car, #trip, #reserve, #inside)
  function syncFromHash() {
    const h = window.location.hash;
    if (h === '#the-car' || h === '#trip' || h === '#reserve') {
      setMode('details', h);
    } else if (h === '#inside' || h === '#cabin') {
      setMode('cabin');
    }
  }
  window.addEventListener('hashchange', syncFromHash);

  window.__LKS = {
    getMode: () => mode,
    setMode,
    getSpinState,
    getPanoState,
    setSpinFrame: setFrame,
    nudgeSpin,
  };

  if (window.location.hash === '#the-car' || window.location.hash === '#trip' || window.location.hash === '#reserve') {
    setMode('details', window.location.hash);
  } else if (window.location.hash === '#inside' || window.location.hash === '#cabin') {
    setMode('cabin');
  } else {
    setMode('spin');
  }
}

boot();
