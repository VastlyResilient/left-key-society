/**
 * Main Scroll-Film Orchestrator (`js/app.js`).
 * Connects native scroll -> stage.js -> film.js, lettering.js, pano.js, spin.js.
 * Scroll owns the playhead; stopping scroll stops all progression; reduced motion remains accessible.
 */
import { getStage } from './stage.js';
import { filmController } from './film.js';
import { applyLettering } from './lettering.js';
import { initPano, showPano, easeToEntry, getPanoState } from './pano.js';
import { initSpin, showSpin, setFrame, getSpinState } from './spin.js';

const runway = document.querySelector('[data-runway]');
const motionBtn = document.querySelector('[data-motion-toggle]');
const cabinBackBtn = document.querySelector('[data-cabin-back]');
const cabinContinueBtn = document.querySelector('[data-cabin-continue]');

let lastMode = 'film';
let lastBeat = 'S0';
let rafScheduled = false;

function getProgressFromScroll() {
  if (!runway) return 0;
  const maxTravel = Math.max(1, runway.offsetHeight - window.innerHeight);
  const y = Math.max(0, window.scrollY - runway.offsetTop);
  return Math.max(0, Math.min(1, y / maxTravel));
}

function scrollToProgress(targetP) {
  if (!runway) return;
  const maxTravel = Math.max(1, runway.offsetHeight - window.innerHeight);
  window.scrollTo({ top: runway.offsetTop + maxTravel * targetP, behavior: 'smooth' });
}

function update() {
  rafScheduled = false;
  if (document.body.classList.contains('is-reduced-motion')) return;

  const p = getProgressFromScroll();
  const stage = getStage(p);

  // Release state behind below-film editorial sections
  const maxTravel = runway ? Math.max(1, runway.offsetHeight - window.innerHeight) : 1;
  document.body.classList.toggle('is-released', window.scrollY >= (runway?.offsetTop || 0) + maxTravel - 8);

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

function applyMotionPreference(reduced) {
  document.body.classList.toggle('is-reduced-motion', reduced);
  if (motionBtn) {
    motionBtn.setAttribute('aria-pressed', reduced ? 'true' : 'false');
    motionBtn.textContent = reduced ? 'Motion: Off' : 'Motion';
  }
  if (!reduced) update();
}

async function boot() {
  await filmController.initFilm();
  initPano();
  initSpin();

  // Honor explicit saved reduced-motion override if set, else default to automatic scroll film
  let saved = null;
  try { saved = localStorage.getItem('lks_reduced_motion'); } catch (_) {}
  if (saved === '1') {
    applyMotionPreference(true);
  } else {
    applyMotionPreference(false);
  }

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
  window.addEventListener('resize', onScroll, { passive: true });
  update();

  // Expose read-only inspection hooks for automated Playwright verification
  window.__LKS = {
    getProgress: getProgressFromScroll,
    getStage: () => getStage(getProgressFromScroll()),
    film: filmController,
    getPanoState,
    getSpinState,
    scrollToProgress,
  };
}

boot();
