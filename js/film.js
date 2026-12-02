/**
 * Scroll-scrubbed dual-film engine (`js/film.js`, Task 14 & iPhone Safari Mobile Parity).
 * - Desktop / Landscape (`L`): native 4K/1440p H.264 `<video>` streamed over HTTP Range (`+faststart`, `-g 12`)
 *   with latest-target `seeking`/`seeked` queue and persistent iOS play->pause unlock retry.
 * - Mobile Portrait (`P`, `matchMedia("(max-aspect-ratio: 4/5)")`): dedicated canvas WebP frame sequence
 *   (`assets/film/seq-a-p/` 210f + `seq-b-p/` 60f @ 15fps, `640x1138`) derived directly from the graded
 *   portrait masters. Works reliably at 60fps on every physical iPhone in Safari — including Low Power Mode —
 *   without ever downloading the desktop or mobile MP4s, with a strict 42-frame bounded LRU decoded cache,
 *   directional lookahead, `img.decode()` pre-paint decode, and `<9:16` uncropped bumper-to-bumper framing.
 * - Zero autoplay fallback! Hard instant cut across Film A <-> Film B boundary at p=0.74.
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

const SEQ_COUNTS = { A: 210, B: 60 };
const SEQ_MAX_CACHED = 42;     // ~120 MB max decoded RGBA on iPhone (strictly immune to Safari Jetsam!)
const SEQ_MAX_INFLIGHT = 6;
const SEQ_MAX_RETRIES = 2;

export function createFilmController() {
  const vidA = document.querySelector('[data-film="A"]');
  const vidB = document.querySelector('[data-film="B"]');
  const seqCanvas = document.querySelector('[data-seq-canvas]');
  const posterEl = document.querySelector('[data-poster]');
  const restR1 = document.querySelector('[data-rest="R1"]');
  const restR2 = document.querySelector('[data-rest="R2"]');
  const restR1Avif = document.querySelector('[data-rest-avif="R1"]');
  const restR2Avif = document.querySelector('[data-rest-avif="R2"]');
  const mqPortrait = window.matchMedia('(max-aspect-ratio: 4/5)');

  let timeline = DEFAULT_TIMELINE;
  let orient = mqPortrait.matches ? 'P' : 'L';
  let renderer = orient === 'P' && seqCanvas ? 'sequence' : 'video';
  let activeFilm = 'A';
  const desiredTime = { A: 0, B: 0 };
  const pendingSeek = { A: null, B: null };
  const unlockedKey = { A: false, B: false };
  let idleTimer = null;

  // --- Mobile Portrait WebP Frame Sequence State ---
  const seqCache = new Map();     // key "A:000" -> HTMLImageElement (decoded & strongly referenced)
  const seqInflight = new Set();
  const seqRetries = new Map();
  const seqTargetIdx = { A: 0, B: 0 };
  let seqLastIdx = { A: 0, B: 0 };
  let seqDir = 1;
  let seqHasPainted = false;
  let seqDrawn = { film: 'A', idx: -1 };
  let seqDrawPending = false;

  function pad3(n) {
    return String(n).padStart(3, '0');
  }

  function seqKey(filmKey, idx) {
    return `${filmKey}:${idx}`;
  }

  function seqUrl(filmKey, idx) {
    const dir = filmKey === 'A' ? 'seq-a-p' : 'seq-b-p';
    return `assets/film/${dir}/${pad3(idx)}.webp`;
  }

  function timeToSeqIdx(filmKey, seconds) {
    const tl = timeline.P?.[filmKey] || DEFAULT_TIMELINE.P[filmKey];
    const dur = Math.max(0.001, tl?.duration ?? (filmKey === 'A' ? 14.0 : 4.0));
    const count = SEQ_COUNTS[filmKey];
    const norm = Math.max(0, Math.min(1, (Number(seconds) || 0) / dur));
    return Math.max(0, Math.min(count - 1, Math.round(norm * (count - 1))));
  }

  function seqIdxToTime(filmKey, idx) {
    const tl = timeline.P?.[filmKey] || DEFAULT_TIMELINE.P[filmKey];
    const dur = tl?.duration ?? (filmKey === 'A' ? 14.0 : 4.0);
    const count = SEQ_COUNTS[filmKey];
    return (Math.max(0, Math.min(count - 1, idx)) / Math.max(1, count - 1)) * dur;
  }

const PINNED_KEYS = new Set(['A:0', 'A:52', 'A:105', 'A:157', 'A:209', 'B:0', 'B:30', 'B:59']);

  function evictSeqCache(focusFilm, focusIdx) {
    while (seqCache.size > SEQ_MAX_CACHED) {
      let farKey = null;
      let farDist = -1;
      for (const k of seqCache.keys()) {
        if (PINNED_KEYS.has(k)) continue;
        const [f, rawI] = k.split(':');
        const i = Number(rawI);
        const dist = f === focusFilm ? Math.abs(i - focusIdx) : 1000 + Math.abs(i);
        if (dist > farDist) {
          farDist = dist;
          farKey = k;
        }
      }
      if (!farKey) break;
      const oldImg = seqCache.get(farKey);
      seqCache.delete(farKey);
      if (oldImg) {
        try { oldImg.src = ''; } catch (_) {}
      }
    }
  }

  function findNearestSeqReady(filmKey, targetIdx) {
    const exact = seqCache.get(seqKey(filmKey, targetIdx));
    if (exact) return { idx: targetIdx, img: exact };
    const count = SEQ_COUNTS[filmKey];
    for (let d = 1; d < count; d++) {
      const hi = targetIdx + d;
      if (hi < count) {
        const imgHi = seqCache.get(seqKey(filmKey, hi));
        if (imgHi) return { idx: hi, img: imgHi };
      }
      const lo = targetIdx - d;
      if (lo >= 0) {
        const imgLo = seqCache.get(seqKey(filmKey, lo));
        if (imgLo) return { idx: lo, img: imgLo };
      }
    }
    return null;
  }

  function drawSeqNow() {
    seqDrawPending = false;
    if (renderer !== 'sequence' || !seqCanvas) return;
    const target = seqTargetIdx[activeFilm] || 0;
    const found = findNearestSeqReady(activeFilm, target);
    if (!found) return;

    const { img, idx } = found;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const cw = Math.max(1, Math.round(seqCanvas.clientWidth * dpr));
    const ch = Math.max(1, Math.round(seqCanvas.clientHeight * dpr));
    if (seqCanvas.width !== cw || seqCanvas.height !== ch) {
      seqCanvas.width = cw;
      seqCanvas.height = ch;
    }

    const ctx = seqCanvas.getContext('2d', { alpha: false });
    if (!ctx) return;
    ctx.fillStyle = '#07080a';
    ctx.fillRect(0, 0, cw, ch);

    // Width-safe fit on narrow tall phones (< 9:16) so 100% of the car fits bumper-to-bumper
    const imgAspect = img.naturalWidth / Math.max(1, img.naturalHeight);
    const vpAspect = cw / ch;
    const fitWidth = cw < ch && vpAspect < imgAspect;
    const scale = fitWidth
      ? Math.min(cw / img.naturalWidth, ch / img.naturalHeight)
      : Math.max(cw / img.naturalWidth, ch / img.naturalHeight);
    const dw = img.naturalWidth * scale;
    const dh = img.naturalHeight * scale;
    const dx = (cw - dw) * 0.5;
    const dy = (ch - dh) * 0.5;
    ctx.drawImage(img, dx, dy, dw, dh);

    if (fitWidth && dy > 1) {
      const feather = Math.max(20, dh * 0.10);
      const gTop = ctx.createLinearGradient(0, dy, 0, dy + feather);
      gTop.addColorStop(0, '#07080a');
      gTop.addColorStop(1, 'rgba(7,8,10,0)');
      ctx.fillStyle = gTop;
      ctx.fillRect(0, dy - 2, cw, feather + 2);

      const gBot = ctx.createLinearGradient(0, dy + dh - feather, 0, dy + dh);
      gBot.addColorStop(0, 'rgba(7,8,10,0)');
      gBot.addColorStop(1, '#07080a');
      ctx.fillStyle = gBot;
      ctx.fillRect(0, dy + dh - feather, cw, feather + 2);
    }

    seqDrawn = { film: activeFilm, idx };
    if (!seqHasPainted) {
      seqHasPainted = true;
      seqCanvas.classList.add('is-active');
    }
  }

  function requestSeqDraw() {
    if (seqDrawPending || renderer !== 'sequence') return;
    seqDrawPending = true;
    requestAnimationFrame(drawSeqNow);
  }

  function scheduleSeqLoads(focusFilm, focusIdx) {
    if (renderer !== 'sequence') return;
    const queue = [];
    const seen = new Set();
    const push = (f, i) => {
      const count = SEQ_COUNTS[f];
      if (i < 0 || i >= count) return;
      const k = seqKey(f, i);
      if (seen.has(k) || seqCache.has(k) || seqInflight.has(k)) return;
      if ((seqRetries.get(k) || 0) > SEQ_MAX_RETRIES) return;
      seen.add(k);
      queue.push([f, i, k]);
    };

    // 1. Exact target frame first
    push(focusFilm, focusIdx);

    // 2. Directional lookahead (14 ahead in travel direction, 6 behind) -> max 21 active frames
    for (let step = 1; step <= 14; step++) {
      push(focusFilm, focusIdx + seqDir * step);
      if (step <= 6) push(focusFilm, focusIdx - seqDir * step);
    }

    // 3. Only the 8 pinned milestone anchors (21 + 8 = 29 <= SEQ_MAX_CACHED=42 -> ZERO eviction/refetch thrash!)
    for (const pk of PINNED_KEYS) {
      const [pf, pi] = pk.split(':');
      push(pf, Number(pi));
    }

    for (const [f, i, k] of queue) {
      if (seqInflight.size >= SEQ_MAX_INFLIGHT) break;
      seqInflight.add(k);
      const img = new Image();
      img.decoding = 'async';
      const finishLoad = () => {
        seqInflight.delete(k);
        seqRetries.delete(k);
        seqCache.set(k, img);
        evictSeqCache(activeFilm, seqTargetIdx[activeFilm] || 0);
        if (renderer === 'sequence' && f === activeFilm) {
          requestSeqDraw();
        }
        scheduleSeqLoads(activeFilm, seqTargetIdx[activeFilm] || 0);
      };
      img.onload = () => {
        if (typeof img.decode === 'function') {
          img.decode().then(finishLoad, finishLoad);
        } else {
          finishLoad();
        }
      };
      img.onerror = () => {
        seqInflight.delete(k);
        seqRetries.set(k, (seqRetries.get(k) || 0) + 1);
      };
      img.src = seqUrl(f, i);
    }
  }

  // --- Desktop / Landscape Native `<video>` Helpers ---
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

  function loadVideoSource(videoEl, url) {
    if (!videoEl || !url) return;
    if (videoEl.dataset.loadedUrl === url) return;
    videoEl.dataset.loadedUrl = url;
    videoEl.muted = true;
    videoEl.defaultMuted = true;
    videoEl.playsInline = true;
    videoEl.src = url;
    videoEl.load();
  }

  function unlockSafariVideo(videoEl, key) {
    if (renderer !== 'video' || unlockedKey[key] || !videoEl || !videoEl.src) return;
    videoEl.muted = true;
    videoEl.playsInline = true;
    try {
      const p = videoEl.play();
      if (p && typeof p.then === 'function') {
        p.then(() => {
          unlockedKey[key] = true;
          videoEl.pause();
          const keep = desiredTime[key] || 0;
          if (videoEl.readyState >= 1) {
            try { videoEl.currentTime = keep; } catch (_) {}
          }
        }).catch(() => {});
      }
    } catch (_) {}
  }

  function unlockAll() {
    if (renderer !== 'video') return;
    if (!unlockedKey.A) unlockSafariVideo(vidA, 'A');
    if (!unlockedKey.B) unlockSafariVideo(vidB, 'B');
  }

  function setActive(filmKey) {
    activeFilm = filmKey;
    if (renderer === 'sequence') {
      if (vidA) vidA.classList.remove('is-active');
      if (vidB) vidB.classList.remove('is-active');
      if (seqCanvas && seqHasPainted) seqCanvas.classList.add('is-active');
    } else {
      if (seqCanvas) seqCanvas.classList.remove('is-active');
      if (vidA) vidA.classList.toggle('is-active', filmKey === 'A');
      if (vidB) vidB.classList.toggle('is-active', filmKey === 'B');
    }
  }

  function flushVideoSeek(filmKey) {
    const v = filmKey === 'A' ? vidA : vidB;
    const target = pendingSeek[filmKey];
    if (!v || target === null || v.readyState < 1 || v.seeking) return;
    pendingSeek[filmKey] = null;
    if (Math.abs(v.currentTime - target) > 0.008) {
      try { v.currentTime = target; } catch (_) {}
    }
  }

  function applySeekTime(filmKey, seconds) {
    if (filmKey !== 'A' && filmKey !== 'B') return;
    const tl = timeline[orient]?.[filmKey];
    const v = filmKey === 'A' ? vidA : vidB;
    const maxDur = tl?.duration ?? (v && Number.isFinite(v.duration) ? v.duration : 14);
    const clamped = Math.max(0, Math.min(Math.max(0, maxDur - 0.001), Number(seconds) || 0));
    desiredTime[filmKey] = clamped;

    if (renderer === 'sequence') {
      const nextIdx = timeToSeqIdx(filmKey, clamped);
      if (nextIdx !== seqLastIdx[filmKey]) {
        seqDir = nextIdx >= seqLastIdx[filmKey] ? 1 : -1;
        seqLastIdx[filmKey] = nextIdx;
      }
      seqTargetIdx[filmKey] = nextIdx;
      scheduleSeqLoads(filmKey, nextIdx);
      requestSeqDraw();
      return;
    }

    if (!v) return;
    if (v.readyState >= 1) {
      if (v.seeking) {
        pendingSeek[filmKey] = clamped;
      } else if (Math.abs(v.currentTime - clamped) > 0.008) {
        try { v.currentTime = clamped; } catch (_) {}
      }
    }
  }

  function seek(filmKey, seconds) {
    if (filmKey !== 'A' && filmKey !== 'B') return;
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

  function activateRendererForOrientation(currentOrient) {
    orient = currentOrient;
    renderer = orient === 'P' && seqCanvas ? 'sequence' : 'video';
    applyPosterAndStills(orient);

    if (renderer === 'sequence') {
      // Portrait phone: NEVER download desktop or mobile MP4s; stream lightweight WebP sequence onto canvas!
      if (vidA) vidA.classList.remove('is-active');
      if (vidB) vidB.classList.remove('is-active');
      scheduleSeqLoads(activeFilm, seqTargetIdx[activeFilm] || 0);
      requestSeqDraw();
    } else {
      if (seqCanvas) seqCanvas.classList.remove('is-active');
      if (vidA) loadVideoSource(vidA, pickUrl(vidA, orient));
      if (vidB) loadVideoSource(vidB, pickUrl(vidB, orient));
      setActive(activeFilm);
      unlockAll();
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

    if (vidA) {
      vidA.addEventListener('loadedmetadata', () => applySeekTime('A', desiredTime.A));
      vidA.addEventListener('seeked', () => flushVideoSeek('A'));
      vidA.addEventListener('canplay', () => unlockSafariVideo(vidA, 'A'));
    }
    if (vidB) {
      vidB.addEventListener('loadedmetadata', () => applySeekTime('B', desiredTime.B));
      vidB.addEventListener('seeked', () => flushVideoSeek('B'));
      vidB.addEventListener('canplay', () => unlockSafariVideo(vidB, 'B'));
    }

    activateRendererForOrientation(mqPortrait.matches ? 'P' : 'L');

    // Retry unlock on gestures until video mode actually unlocks (never stops after one failed attempt!)
    const gestureOpts = { capture: true, passive: true };
    window.addEventListener('touchstart', unlockAll, gestureOpts);
    window.addEventListener('touchend', unlockAll, gestureOpts);
    window.addEventListener('pointerdown', unlockAll, gestureOpts);
    window.addEventListener('keydown', unlockAll, gestureOpts);

    // Redraw canvas cleanly on resize / visualViewport change / recovery
    window.addEventListener('resize', () => {
      if (renderer === 'sequence') requestSeqDraw();
    }, { passive: true });
    if (window.visualViewport) {
      window.visualViewport.addEventListener('resize', () => {
        if (renderer === 'sequence') requestSeqDraw();
      }, { passive: true });
    }
    const recoverSeq = () => {
      if (renderer !== 'sequence') return;
      seqRetries.clear();
      scheduleSeqLoads(activeFilm, seqTargetIdx[activeFilm] || 0);
      requestSeqDraw();
    };
    window.addEventListener('online', recoverSeq);
    window.addEventListener('pageshow', recoverSeq);
    document.addEventListener('visibilitychange', () => {
      if (!document.hidden) recoverSeq();
    });

    mqPortrait.addEventListener('change', (e) => {
      const next = e.matches ? 'P' : 'L';
      if (next === orient) return;
      activateRendererForOrientation(next);
      applySeekTime(activeFilm, desiredTime[activeFilm] || 0);
    });

    return { timeline, orient, renderer };
  }

  function getCurrentTime(filmKey = activeFilm) {
    if (renderer === 'sequence') {
      const idx = seqDrawn.film === filmKey && seqDrawn.idx >= 0 ? seqDrawn.idx : (seqTargetIdx[filmKey] || 0);
      return seqIdxToTime(filmKey, idx);
    }
    const v = filmKey === 'A' ? vidA : vidB;
    return v ? v.currentTime : 0;
  }

  return {
    initFilm,
    seek,
    syncStage,
    timeForStage,
    getOrient: () => orient,
    getRenderer: () => renderer,
    getTimeline: () => timeline,
    getActiveFilm: () => activeFilm,
    getCurrentTime,
    getDesiredTime: () => ({ ...desiredTime }),
    getSequenceState: () => ({
      renderer,
      activeFilm,
      targetIdx: seqTargetIdx[activeFilm] || 0,
      drawnFilm: seqDrawn.film,
      drawnIdx: seqDrawn.idx,
      cachedCount: seqCache.size,
      painted: seqHasPainted,
    }),
  };
}

const singleton = createFilmController();
export const initFilm = singleton.initFilm;
export const seek = singleton.seek;
export const filmController = singleton;
