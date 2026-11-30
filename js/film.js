/**
 * Scroll-scrubbed dual-film engine (`js/film.js`, Task 14 & pinned-scroll-film Mobile Parity).
 * - Selects L (16:9) vs P (9:16) BEFORE setting src / calling load() (phones never download desktop MP4!).
 * - iPhone Safari unlock: muted playsinline preload="auto" + silent play()->pause() on load & first gesture.
 * - Zero autoplay fallback! Only seeks when readyState >= 1.
 * - Hard instant cut across Film A <-> Film B boundary at p=0.74 (zero intermediate S2/S3 flash!).
 * - Maps rising local [0..1] in S4 cleanly to falling Film A time (S3 reversed -> S2 reversed).
 * - Fades 4K rest-stop stills (R1, R2) cleanly in when scrolling pauses at rest stops.
 */
const DEFAULT_TIMELINE = {
  fps: 24,
  L: {
    A: {
      S0: { start: 0.0, end: 3.0 },
      S1: { start: 3.0, end: 7.0 },
      S2: { start: 7.0, end: 10.5 },
      S3: { start: 10.5, end: 14.0 },
      duration: 14.0,
    },
    B: { S5: { start: 0.0, end: 4.0 }, duration: 4.0 },
  },
  P: {
    A: {
      S0: { start: 0.0, end: 3.0 },
      S1: { start: 3.0, end: 7.0 },
      S2: { start: 7.0, end: 10.5 },
      S3: { start: 10.5, end: 14.0 },
      duration: 14.0,
    },
    B: { S5: { start: 0.0, end: 4.0 }, duration: 4.0 },
  },
};

const isIOS = () =>
  typeof navigator !== 'undefined' &&
  (/iPad|iPhone|iPod/.test(navigator.userAgent) ||
    (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1));

export function createFilmController() {
  const vidA = document.querySelector('[data-film="A"]');
  const vidB = document.querySelector('[data-film="B"]');
  const posterEl = document.querySelector('[data-poster]');
  const restR1 = document.querySelector('[data-rest="R1"]');
  const restR2 = document.querySelector('[data-rest="R2"]');
  const restR1Avif = document.querySelector('[data-rest-avif="R1"]');
  const restR2Avif = document.querySelector('[data-rest-avif="R2"]');
  const mqPortrait = window.matchMedia('(max-aspect-ratio: 4/5)');

  let timeline = DEFAULT_TIMELINE;
  let orient = mqPortrait.matches ? 'P' : 'L';
  let activeFilm = 'A';
  const desiredTime = { A: 0, B: 0 };
  let unlocked = false;
  let idleTimer = null;

  function pickUrl(videoEl, currentOrient) {
    const hiDpr = (window.devicePixelRatio || 1) >= 1.5 && window.innerWidth >= 1600;
    if (currentOrient === 'P') {
      return (hiDpr && videoEl.dataset.srcPUhd) ? videoEl.dataset.srcPUhd : videoEl.dataset.srcP;
    }
    return (hiDpr && videoEl.dataset.srcLUhd) ? videoEl.dataset.srcLUhd : videoEl.dataset.srcL;
  }

  function applyPosterAndStills(currentOrient) {
    const sfx = currentOrient.toLowerCase();
    if (posterEl) posterEl.src = `assets/film/poster-${sfx}.jpg`;
    if (vidA) vidA.poster = currentOrient === 'P' ? vidA.dataset.posterP : vidA.dataset.posterL;
    if (vidB) vidB.poster = currentOrient === 'P' ? vidB.dataset.posterP : vidB.dataset.posterL;
    if (restR1) restR1.src = `assets/stills/r1-${sfx}.jpg`;
    if (restR2) restR2.src = `assets/stills/r2-${sfx}.jpg`;
    if (timeline?.avif) {
      if (restR1Avif) restR1Avif.srcset = `assets/stills/r1-${sfx}.avif`;
      if (restR2Avif) restR2Avif.srcset = `assets/stills/r2-${sfx}.avif`;
    } else {
      if (restR1Avif) restR1Avif.removeAttribute('srcset');
      if (restR2Avif) restR2Avif.removeAttribute('srcset');
    }
  }

  async function loadVideoSource(videoEl, url) {
    if (!videoEl || !url) return;
    if (videoEl.dataset.loadedUrl === url) return;
    videoEl.dataset.loadedUrl = url;
    // Stream directly over HTTP Range on iOS; use in-memory blob on desktop for instant frame-exact seeking
    if (!isIOS()) {
      try {
        const res = await fetch(url);
        if (res.ok) {
          const blob = await res.blob();
          const objUrl = URL.createObjectURL(blob);
          videoEl.src = objUrl;
          videoEl.load();
          return;
        }
      } catch (_) {
        // Fall back to direct URL cleanly (works gracefully when requests are blocked in tests)
      }
    }
    videoEl.src = url;
    videoEl.load();
  }

  function unlockSafariVideo(videoEl, key) {
    if (!videoEl || !videoEl.src) return;
    const keep = desiredTime[key] || 0;
    try {
      const p = videoEl.play();
      if (p && typeof p.then === 'function') {
        p.then(() => {
          videoEl.pause();
          if (videoEl.readyState >= 1) videoEl.currentTime = keep;
        }).catch(() => {});
      }
    } catch (_) {}
  }

  function unlockAll() {
    if (unlocked) return;
    unlocked = true;
    unlockSafariVideo(vidA, 'A');
    unlockSafariVideo(vidB, 'B');
  }

  function setActive(filmKey) {
    activeFilm = filmKey;
    if (vidA) vidA.classList.toggle('is-active', filmKey === 'A');
    if (vidB) vidB.classList.toggle('is-active', filmKey === 'B');
  }

  function applySeekTime(filmKey, seconds) {
    if (filmKey !== 'A' && filmKey !== 'B') return;
    const v = filmKey === 'A' ? vidA : vidB;
    const tl = timeline[orient]?.[filmKey];
    const maxDur = tl?.duration ?? (v && Number.isFinite(v.duration) ? v.duration : 14);
    const clamped = Math.max(0, Math.min(Math.max(0, maxDur - 0.001), Number(seconds) || 0));
    desiredTime[filmKey] = clamped;
    if (!v) return;
    if (v.readyState >= 1) {
      if (Math.abs(v.currentTime - clamped) > 0.008) {
        try {
          v.currentTime = clamped;
        } catch (_) {}
      }
    }
  }

  function seek(filmKey, seconds) {
    if (filmKey !== 'A' && filmKey !== 'B') return;
    // Hard instant swap when changing between Film A and Film B — never interpolate across S2/S3!
    if (activeFilm !== filmKey) {
      setActive(filmKey);
    }
    applySeekTime(filmKey, seconds);
  }

  function timeForStage(stage) {
    const tl = timeline[orient] || DEFAULT_TIMELINE.L;
    if (!stage || !stage.film) return null;
    if (stage.film === 'A') {
      const A = tl.A;
      if (stage.beat === 'S0') return A.S0.start + (A.S0.end - A.S0.start) * stage.local;
      if (stage.beat === 'S1') return A.S1.start + (A.S1.end - A.S1.start) * stage.local;
      if (stage.beat === 'S2') return A.S2.start + (A.S2.end - A.S2.start) * stage.local;
      if (stage.beat === 'S3') return A.S3.start + (A.S3.end - A.S3.start) * stage.local;
      if (stage.beat === 'S4') {
        // Step out: rising local [0..1] plays S3 then S2 strictly backwards (A.S3.end -> A.S2.start)!
        return A.S3.end - (A.S3.end - A.S2.start) * stage.local;
      }
    }
    if (stage.film === 'B') {
      const B = tl.B;
      return B.S5.start + (B.S5.end - B.S5.start) * stage.local;
    }
    return null;
  }

  function hideRestStills() {
    if (restR1) restR1.classList.remove('is-shown');
    if (restR2) restR2.classList.remove('is-shown');
  }

  function updateRestStills(p, isIdle) {
    if (!isIdle) {
      hideRestStills();
      return;
    }
    const nearR1 = Math.abs(p - 0.26) < 0.015 || Math.abs(p - 0.74) < 0.015;
    const nearR2 = Math.abs(p - 0.38) < 0.015;
    if (restR1) restR1.classList.toggle('is-shown', nearR1);
    if (restR2) restR2.classList.toggle('is-shown', nearR2);
  }

  function syncStage(stage) {
    hideRestStills();
    clearTimeout(idleTimer);
    if (stage.mode === 'film' && stage.film) {
      const t = timeForStage(stage);
      if (t !== null) seek(stage.film, t);
      idleTimer = setTimeout(() => updateRestStills(stage.p, true), 180);
    }
  }

  async function initFilm() {
    try {
      const res = await fetch('assets/film/timeline.json');
      if (res.ok) {
        const parsed = await res.json();
        if (parsed && parsed.L && parsed.P) timeline = parsed;
      }
    } catch (_) {}

    orient = mqPortrait.matches ? 'P' : 'L';
    applyPosterAndStills(orient);

    if (vidA) {
      vidA.addEventListener('loadedmetadata', () => applySeekTime('A', desiredTime.A));
      await loadVideoSource(vidA, pickUrl(vidA, orient));
    }
    if (vidB) {
      vidB.addEventListener('loadedmetadata', () => applySeekTime('B', desiredTime.B));
      await loadVideoSource(vidB, pickUrl(vidB, orient));
    }
    setActive(activeFilm);

    // iPhone Safari unlock once on load + once on first user gesture
    unlockSafariVideo(vidA, 'A');
    unlockSafariVideo(vidB, 'B');
    const gestureOpts = { capture: true, passive: true, once: true };
    window.addEventListener('touchstart', unlockAll, gestureOpts);
    window.addEventListener('pointerdown', unlockAll, gestureOpts);
    window.addEventListener('keydown', unlockAll, gestureOpts);

    mqPortrait.addEventListener('change', async (e) => {
      const next = e.matches ? 'P' : 'L';
      if (next === orient) return;
      orient = next;
      applyPosterAndStills(orient);
      if (vidA) await loadVideoSource(vidA, pickUrl(vidA, orient));
      if (vidB) await loadVideoSource(vidB, pickUrl(vidB, orient));
    });

    return { timeline, orient };
  }

  return {
    initFilm,
    seek,
    syncStage,
    timeForStage,
    getOrient: () => orient,
    getTimeline: () => timeline,
    getActiveFilm: () => activeFilm,
    getDesiredTime: () => ({ ...desiredTime }),
  };
}

const singleton = createFilmController();
export const initFilm = singleton.initFilm;
export const seek = singleton.seek;
export const filmController = singleton;
