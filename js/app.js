/**
 * Main Scroll-Film Orchestrator (`js/app.js`).
 * Connects native scroll -> stage.js -> film.js, lettering.js, pano.js, spin.js.
 * Scroll owns the playhead; stopping scroll stops all progression; reduced motion remains accessible.
 * Uses actual pinned `.stage` height & `getBoundingClientRect()` so iOS Safari toolbar resizing never drifts progress.
 */
import { getStage } from './stage.js?v=20261201b';
import { filmController } from './film.js?v=20261201b';
import { applyLettering } from './lettering.js?v=20261201b';
import { initPano, showPano, easeToEntry, getPanoState } from './pano.js?v=20261201b';
import { initSpin, showSpin, setFrame, getSpinState } from './spin.js?v=20261201b';

const runway = document.querySelector('[data-runway]');
const stageEl = document.querySelector('[data-stage]');
const motionBtn = document.querySelector('[data-motion-toggle]');
const cabinBackBtn = document.querySelector('[data-cabin-back]');
const cabinContinueBtn = document.querySelector('[data-cabin-continue]');

let lastMode = 'film';
let lastBeat = 'S0';
let rafScheduled = false;
let momentumRaf = 0;
let momentumLastY = -1;
let momentumIdleFrames = 0;

function getMetrics() {
  if (!runway) return { maxTravel: 1, scrolled: 0 };
  const stageH = stageEl ? stageEl.offsetHeight : window.innerHeight;
  const maxTravel = Math.max(1, runway.offsetHeight - stageH);
  const scrolled = Math.max(0, -runway.getBoundingClientRect().top);
  return { maxTravel, scrolled };
}

function getProgressFromScroll() {
  const { maxTravel, scrolled } = getMetrics();
  return Math.max(0, Math.min(1, scrolled / maxTravel));
}

function scrollToProgress(targetP) {
  if (!runway) return;
  const { maxTravel } = getMetrics();
  const runwayTop = runway.getBoundingClientRect().top + window.scrollY;
  window.scrollTo({ top: runwayTop + maxTravel * targetP, behavior: 'smooth' });
}

function update() {
  rafScheduled = false;
  if (document.body.classList.contains('is-reduced-motion')) return;

  const { maxTravel, scrolled } = getMetrics();
  const p = Math.max(0, Math.min(1, scrolled / maxTravel));
  const stage = getStage(p);

  // Release state behind below-film editorial sections
  document.body.classList.toggle('is-released', scrolled >= maxTravel - 8);

  // Switch cleanly between Film, 360 Cabin Panorama, and 120-Frame Exterior Spin
  if (stage.mode !== lastMode) {
    if (lastMode === 'pano') easeToEntry();
    showPano(stage.mode === 'pano');
    showSpin(stage.mode === 'spin');
    if (stage.mode === 'spin' && lastBeat === 'S5') {
      setFrame(0); // Pixel-exact handoff from Film B last frame (SP135) -> Spin frame 0!
    }
    lastMode = stage.mode;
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

// iOS Safari touch-drag & inertial coast watcher: guarantees zero dropped frames while thumb moves or coasts,
// then stops completely the moment scrollY settles (zero idle battery drain, zero drift when stopped).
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
  if (!reduced) update();
}

async function boot() {
  // Wire UI, scroll listeners, and read-only hooks IMMEDIATELY (never block first paint on network fetch!)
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
  if (cabinContinueBtn) cabinContinueBtn.addEventListener('click', () => scrollToProgress(0.68));

  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('touchmove', startMomentumWatch, { passive: true });
  window.addEventListener('touchend', startMomentumWatch, { passive: true });
  window.addEventListener('resize', onScroll, { passive: true });
  if (window.visualViewport) {
    window.visualViewport.addEventListener('resize', onScroll, { passive: true });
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

  await filmController.initFilm();
  update();
}

boot();
