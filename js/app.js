/**
 * Main Scroll-Film Orchestrator (`js/app.js`).
 * Zero forced layout reflows during scroll: caches runway/stage dimensions on mount & resize only,
 * reads only compositor-cached `window.scrollY` inside rAF, and tracks iOS Safari touch momentum cleanly.
 */
import { getStage } from './stage.js?v=20261222c';
import { filmController } from './film.js?v=20261222c';
import { applyLettering } from './lettering.js?v=20261222c';
import { initPano, showPano, preloadPano, easeToEntry, getPanoState } from './pano.js?v=20261222c';
import { initSpin, showSpin, preloadSpin, setFrame, getSpinState } from './spin.js?v=20261222c';

const runway = document.querySelector('[data-runway]');
const stageEl = document.querySelector('[data-stage]');
const motionBtn = document.querySelector('[data-motion-toggle]');
const cabinBackBtn = document.querySelector('[data-cabin-back]');
const cabinContinueBtn = document.querySelector('[data-cabin-continue]');

let lastMode = 'film';
let lastBeat = 'S0';
let lastReleased = null;
let rafScheduled = false;
let momentumRaf = 0;
let momentumLastY = -1;
let momentumIdleFrames = 0;

// Cached layout geometry — ONLY refreshed on boot, resize, or visualViewport resize (ZERO reflow on scroll!)
let cachedRunwayTop = 0;
let cachedMaxTravel = 1;

function measureLayout() {
  if (!runway) return;
  const stageH = stageEl ? stageEl.offsetHeight : window.innerHeight;
  cachedMaxTravel = Math.max(1, runway.offsetHeight - stageH);
  cachedRunwayTop = runway.getBoundingClientRect().top + window.scrollY;
}

function getProgressFromScroll() {
  const scrolled = Math.max(0, window.scrollY - cachedRunwayTop);
  return Math.max(0, Math.min(1, scrolled / cachedMaxTravel));
}

function scrollToProgress(targetP) {
  measureLayout();
  window.scrollTo({ top: cachedRunwayTop + cachedMaxTravel * targetP, behavior: 'smooth' });
}

function update() {
  rafScheduled = false;
  if (document.body.classList.contains('is-reduced-motion')) return;

  const scrolled = Math.max(0, window.scrollY - cachedRunwayTop);
  const p = Math.max(0, Math.min(1, scrolled / cachedMaxTravel));
  const stage = getStage(p);

  const released = scrolled >= cachedMaxTravel - 8;
  if (released !== lastReleased) {
    lastReleased = released;
    document.body.classList.toggle('is-released', released);
  }

  if (stage.mode !== lastMode) {
    if (lastMode === 'pano') easeToEntry();
    showPano(stage.mode === 'pano');
    showSpin(stage.mode === 'spin');
    if (stage.mode === 'spin' && lastBeat === 'S5') {
      setFrame(0);
    }
    lastMode = stage.mode;
  }
  if (stage.beat === 'S3') {
    preloadPano();
  }
  if (stage.beat === 'S4' || stage.beat === 'S5') {
    preloadSpin();
  }
  lastBeat = stage.beat;

  if (stage.mode === 'film') {
    filmController.syncStage(stage);
  }
  applyLettering(p, stage);
}

function onScroll() {
  if (!rafScheduled) {
    rafScheduled = true;
    requestAnimationFrame(update);
  }
}

function onResize() {
  measureLayout();
  onScroll();
}

function startMomentumWatch() {
  momentumIdleFrames = 0;
  if (momentumRaf) return;
  const step = () => {
    const y = window.scrollY;
    if (Math.abs(y - momentumLastY) > 0.25) {
      momentumLastY = y;
      momentumIdleFrames = 0;
      update();
    } else {
      momentumIdleFrames++;
    }
    if (momentumIdleFrames < 18) {
      momentumRaf = requestAnimationFrame(step);
    } else {
      momentumRaf = 0;
    }
  };
  momentumRaf = requestAnimationFrame(step);
}

function applyMotionPreference(reduced) {
  document.body.classList.toggle('is-reduced-motion', reduced);
  if (motionBtn) {
    motionBtn.setAttribute('aria-pressed', reduced ? 'true' : 'false');
    motionBtn.textContent = reduced ? 'Motion: Off' : 'Motion';
  }
  measureLayout();
  if (!reduced) update();
}

async function boot() {
  measureLayout();
  let saved = null;
  try { saved = localStorage.getItem('lks_reduced_motion'); } catch (_) {}
  applyMotionPreference(saved === '1');

  if (motionBtn) {
    motionBtn.addEventListener('click', () => {
      const next = !document.body.classList.contains('is-reduced-motion');
      try { localStorage.setItem('lks_reduced_motion', next ? '1' : '0'); } catch (_) {}
      applyMotionPreference(next);
    });
  }

  if (cabinBackBtn) cabinBackBtn.addEventListener('click', () => scrollToProgress(0.26));
  if (cabinContinueBtn) cabinContinueBtn.addEventListener('click', () => scrollToProgress(0.75));
  const navInside = document.querySelector('[data-nav-link="inside"]');
  const navSpin = document.querySelector('[data-nav-link="spin"]');
  if (navInside) navInside.addEventListener('click', (e) => { e.preventDefault(); scrollToProgress(0.56); });
  if (navSpin) navSpin.addEventListener('click', (e) => { e.preventDefault(); scrollToProgress(0.92); });

  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('touchmove', startMomentumWatch, { passive: true });
  window.addEventListener('touchend', startMomentumWatch, { passive: true });
  window.addEventListener('resize', onResize, { passive: true });
  if (window.visualViewport) {
    window.visualViewport.addEventListener('resize', onResize, { passive: true });
    window.visualViewport.addEventListener('scroll', onScroll, { passive: true });
  }

  window.__LKS = {
    getProgress: getProgressFromScroll,
    getStage: () => getStage(getProgressFromScroll()),
    film: filmController,
    getPanoState,
    getSpinState,
    scrollToProgress,
  };

  initPano();
  initSpin();
  update();

  await filmController.initFilm({
    onFilmADone: () => {
      // Once Film A is 100% in RAM, warm Cabin 360° panorama immediately (no contention with boot!)
      preloadPano();
    },
    onFilmBDone: () => {
      // Once Film B is 100% in RAM, warm Exterior 360° spin bundle so p=0.86 is instant!
      preloadSpin();
    },
  });
  measureLayout();
  update();
}

boot();
