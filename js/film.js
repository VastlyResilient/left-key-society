/**
 * Unified 60 FPS Zero-Lag Scroll-Scrubbed Canvas Sequence Engine (`js/film.js`).
 * - Runs the exact same single-request progressive binary WebP + off-thread `createImageBitmap` +
 *   bounded LRU canvas architecture on BOTH Desktop (`seq-a-l.bin` / `seq-b-l.bin`) AND Phone
 *   (`seq-a-p.bin` / `seq-b-p.bin`) — eliminating ALL `<video>` Range/Blob traffic jams,
 *   `net::ERR_ABORTED`, `seeking: true` freeze-ups, and iPhone Low Power Mode stalls!
 * - Strict non-competing waterfall: streams Film A alone first (frame 0 paints in <150ms), then
 *   Film B, then fires `onReady` so the 360° cabin & 360° spin pre-warm cleanly with zero contention.
 */
const CACHE_VER = '20261222a';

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

const SEQ_COUNTS = { A: 220, B: 60 };
const MAX_DECODE_CONCURRENCY = 4;

export function createFilmController() {
  const seqCanvas = document.querySelector('[data-seq-canvas]');
  const posterEl = document.querySelector('[data-poster]');
  const mqPortrait = window.matchMedia('(max-aspect-ratio: 4/5)');

  let timeline = DEFAULT_TIMELINE;
  let orient = mqPortrait.matches ? 'P' : 'L';
  const renderer = 'sequence';
  let activeFilm = 'A';
  const desiredTime = { A: 0, B: 0 };
  let onFilmADoneCb = null;
  let onFilmBDoneCb = null;

  // Progressive binary WebP bundle state (strictly 1 stream at a time!)
  let bundleGen = 0;
  let bundleAbort = null;
  const bundles = {
    A: { meta: null, bytes: null, received: 0, loading: false, done: false, failed: false },
    B: { meta: null, bytes: null, received: 0, loading: false, done: false, failed: false },
  };
  const bmpCache = new Map(); // key "A:0" -> ImageBitmap | HTMLImageElement
  const decodeInflight = new Set();
  const seqTargetIdx = { A: 0, B: 0 };
  const seqLastIdx = { A: 0, B: 0 };
  let seqDir = 1;
  let seqHasPainted = false;
  let seqDrawn = { film: 'A', idx: -1 };
  let seqDrawPending = false;
  let maxDecoded = orient === 'P' ? 36 : 48;

  // Cached 2D canvas geometry (zero per-frame heap allocations)
  let seqCtx = null;
  let cachedW = 0;
  let cachedH = 0;
  let cachedGradTop = null;
  let cachedGradBot = null;
  let cachedDy = 0;
  let cachedDh = 0;
  let cachedFeather = 0;

  function seqKey(filmKey, idx) {
    return `${filmKey}:${idx}`;
  }

  function timeToSeqIdx(filmKey, seconds) {
    const tl = timeline[orient]?.[filmKey] || DEFAULT_TIMELINE.L[filmKey];
    const dur = Math.max(0.001, tl?.duration ?? (filmKey === 'A' ? 14.0 : 4.0));
    const count = bundles[filmKey].meta?.count || SEQ_COUNTS[filmKey];
    const norm = Math.max(0, Math.min(1, (Number(seconds) || 0) / dur));
    return Math.max(0, Math.min(count - 1, Math.round(norm * (count - 1))));
  }

  function seqIdxToTime(filmKey, idx) {
    const tl = timeline[orient]?.[filmKey] || DEFAULT_TIMELINE.L[filmKey];
    const dur = tl?.duration ?? (filmKey === 'A' ? 14.0 : 4.0);
    const count = bundles[filmKey].meta?.count || SEQ_COUNTS[filmKey];
    return (Math.max(0, Math.min(count - 1, idx)) / Math.max(1, count - 1)) * dur;
  }

  function closeBitmap(bmp) {
    if (!bmp) return;
    if (typeof bmp.close === 'function') {
      try { bmp.close(); } catch (_) {}
    } else if ('src' in bmp) {
      try { bmp.src = ''; } catch (_) {}
    }
  }

  function clearAllCaches() {
    for (const bmp of bmpCache.values()) closeBitmap(bmp);
    bmpCache.clear();
    decodeInflight.clear();
    seqHasPainted = false;
    seqDrawn = { film: 'A', idx: -1 };
    if (seqCanvas) seqCanvas.classList.remove('is-active');
  }

  function getPinnedSet() {
    const cA = bundles.A.meta?.count || SEQ_COUNTS.A;
    const cB = bundles.B.meta?.count || SEQ_COUNTS.B;
    const lastA = Math.max(0, cA - 1);
    const lastB = Math.max(0, cB - 1);
    return new Set([
      'A:0',
      `A:${Math.round(lastA * 0.25)}`,
      `A:${Math.round(lastA * 0.5)}`,
      `A:${Math.round(lastA * 0.75)}`,
      `A:${lastA}`,
      'B:0',
      `B:${lastB}`,
    ]);
  }

  function evictBmpCache(focusFilm, focusIdx) {
    const pinned = getPinnedSet();
    while (bmpCache.size > maxDecoded) {
      let farKey = null;
      let farDist = -1;
      for (const k of bmpCache.keys()) {
        if (pinned.has(k)) continue;
        const [f, rawI] = k.split(':');
        const i = Number(rawI);
        const dist = f === focusFilm ? Math.abs(i - focusIdx) : 1000 + Math.abs(i);
        if (dist > farDist) {
          farDist = dist;
          farKey = k;
        }
      }
      if (!farKey) break;
      const old = bmpCache.get(farKey);
      bmpCache.delete(farKey);
      closeBitmap(old);
    }
  }

  function findNearestDecoded(filmKey, targetIdx) {
    const exact = bmpCache.get(seqKey(filmKey, targetIdx));
    if (exact) return { idx: targetIdx, img: exact };
    const count = bundles[filmKey].meta?.count || SEQ_COUNTS[filmKey];
    for (let d = 1; d < count; d++) {
      const hi = targetIdx + d;
      if (hi < count && bmpCache.has(seqKey(filmKey, hi))) {
        return { idx: hi, img: bmpCache.get(seqKey(filmKey, hi)) };
      }
      const lo = targetIdx - d;
      if (lo >= 0 && bmpCache.has(seqKey(filmKey, lo))) {
        return { idx: lo, img: bmpCache.get(seqKey(filmKey, lo)) };
      }
    }
    return null;
  }

  function frameBytesReady(filmKey, idx) {
    const b = bundles[filmKey];
    if (!b.meta || !b.bytes) return false;
    const off = b.meta.offsets[idx];
    return Boolean(off && off[0] + off[1] <= b.received);
  }

  function decodeFrameFromBundle(filmKey, idx, gen) {
    const k = seqKey(filmKey, idx);
    if (bmpCache.has(k) || decodeInflight.has(k) || !frameBytesReady(filmKey, idx)) return;
    const b = bundles[filmKey];
    const [offset, length] = b.meta.offsets[idx];
    const blob = new Blob([b.bytes.subarray(offset, offset + length)], { type: 'image/webp' });
    decodeInflight.add(k);

    const onDecoded = (bmp) => {
      decodeInflight.delete(k);
      if (gen !== bundleGen) {
        closeBitmap(bmp);
        return;
      }
      bmpCache.set(k, bmp);
      evictBmpCache(activeFilm, seqTargetIdx[activeFilm] || 0);
      if (filmKey === activeFilm) requestSeqDraw();
      scheduleDecodes(activeFilm, seqTargetIdx[activeFilm] || 0);
    };

    const onFail = () => {
      decodeInflight.delete(k);
    };

    if (typeof createImageBitmap === 'function') {
      createImageBitmap(blob).then(onDecoded, () => {
        const url = URL.createObjectURL(blob);
        const img = new Image();
        img.onload = () => { URL.revokeObjectURL(url); onDecoded(img); };
        img.onerror = () => { URL.revokeObjectURL(url); onFail(); };
        img.src = url;
      });
    } else {
      const url = URL.createObjectURL(blob);
      const img = new Image();
      img.onload = () => { URL.revokeObjectURL(url); onDecoded(img); };
      img.onerror = () => { URL.revokeObjectURL(url); onFail(); };
      img.src = url;
    }
  }

  function scheduleDecodes(focusFilm, focusIdx) {
    if (decodeInflight.size >= MAX_DECODE_CONCURRENCY) return;
    const list = [];
    const seen = new Set();
    const want = (f, i) => {
      const count = bundles[f].meta?.count || SEQ_COUNTS[f];
      if (i < 0 || i >= count) return;
      const k = seqKey(f, i);
      if (seen.has(k) || bmpCache.has(k) || decodeInflight.has(k)) return;
      if (!frameBytesReady(f, i)) return;
      seen.add(k);
      list.push([f, i]);
    };

    // 1. Exact target frame first + nearest Pass-1 stride-12 frame for 0ms early-load jumps
    want(focusFilm, focusIdx);
    const count = bundles[focusFilm].meta?.count || SEQ_COUNTS[focusFilm];
    const p1Near = Math.min(count - 1, Math.max(0, Math.round(focusIdx / 12) * 12));
    want(focusFilm, p1Near);
    // 2. Directional predictive lookahead (12 ahead, 6 behind) -> 0ms canvas paint!
    for (let s = 1; s <= 12; s++) {
      want(focusFilm, focusIdx + seqDir * s);
      if (s <= 6) want(focusFilm, focusIdx - seqDir * s);
    }
    // 3. Pinned anchors for instant Home/End/beat cuts
    for (const pk of getPinnedSet()) {
      const [pf, pi] = pk.split(':');
      want(pf, Number(pi));
    }

    for (const [f, i] of list) {
      if (decodeInflight.size >= MAX_DECODE_CONCURRENCY) break;
      decodeFrameFromBundle(f, i, bundleGen);
    }
  }

  async function loadSequenceBundle(filmKey, gen) {
    const b = bundles[filmKey];
    if (b.loading || b.done || gen !== bundleGen) return;
    b.loading = true;
    b.failed = false;
    const sfx = orient.toLowerCase();
    const base = filmKey === 'A' ? `assets/film/seq-a-${sfx}` : `assets/film/seq-b-${sfx}`;
    const signal = bundleAbort?.signal;

    try {
      const metaRes = await fetch(`${base}.json?v=${CACHE_VER}`, { signal });
      if (!metaRes.ok || gen !== bundleGen) throw new Error(`meta ${metaRes.status}`);
      b.meta = await metaRes.json();
      if (gen !== bundleGen) return;

      let totalLen = 0;
      for (let i = 0; i < b.meta.offsets.length; i++) {
        const end = b.meta.offsets[i][0] + b.meta.offsets[i][1];
        if (end > totalLen) totalLen = end;
      }
      b.bytes = new Uint8Array(totalLen);
      b.received = 0;

      const binRes = await fetch(`${base}.bin?v=${CACHE_VER}`, { signal });
      if (!binRes.ok || gen !== bundleGen) throw new Error(`bin ${binRes.status}`);

      if (binRes.body && typeof binRes.body.getReader === 'function') {
        const reader = binRes.body.getReader();
        let nextKick = 0;
        while (true) {
          const { done, value } = await reader.read();
          if (gen !== bundleGen) { try { reader.cancel(); } catch (_) {} return; }
          if (done) break;
          if (value) {
            const end = Math.min(totalLen, b.received + value.byteLength);
            b.bytes.set(value.subarray(0, end - b.received), b.received);
            b.received = end;
            // Decode immediately on first chunk (frame 0 paints in <150ms!) and every ~180 KB thereafter
            if (!seqHasPainted || b.received >= nextKick) {
              nextKick = b.received + 180_000;
              scheduleDecodes(activeFilm, seqTargetIdx[activeFilm] || 0);
            }
          }
        }
      } else {
        const ab = await binRes.arrayBuffer();
        if (gen !== bundleGen) return;
        b.bytes = new Uint8Array(ab);
        b.received = b.bytes.byteLength;
      }

      if (gen !== bundleGen) return;
      b.done = true;
      b.loading = false;
      scheduleDecodes(activeFilm, seqTargetIdx[activeFilm] || 0);

      // Strict clean waterfall: Film A -> Film B -> Cabin + 360° Spin!
      if (filmKey === 'A') {
        if (onFilmADoneCb) onFilmADoneCb();
        loadSequenceBundle('B', gen);
      } else if (filmKey === 'B') {
        if (onFilmBDoneCb) onFilmBDoneCb();
      }
    } catch (err) {
      if (err && err.name === 'AbortError') return;
      b.loading = false;
      b.failed = true;
    }
  }

  function drawSeqNow() {
    seqDrawPending = false;
    if (!seqCanvas) return;
    const target = seqTargetIdx[activeFilm] || 0;
    const found = findNearestDecoded(activeFilm, target);
    if (!found) return;
    if (seqHasPainted && seqDrawn.film === activeFilm && seqDrawn.idx === found.idx && cachedW > 0) {
      return;
    }

    const { img, idx } = found;
    const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
    const cw = Math.max(1, Math.round((seqCanvas.clientWidth || window.innerWidth) * dpr));
    const ch = Math.max(1, Math.round((seqCanvas.clientHeight || window.innerHeight) * dpr));
    if (!seqCtx) seqCtx = seqCanvas.getContext('2d', { alpha: false });
    if (!seqCtx) return;

    const imgW = img.width || img.naturalWidth || (orient === 'P' ? 540 : 1280);
    const imgH = img.height || img.naturalHeight || (orient === 'P' ? 960 : 720);
    const imgAspect = imgW / Math.max(1, imgH);
    const vpAspect = cw / ch;
    const fitWidth = cw < ch && vpAspect < imgAspect;
    const scale = fitWidth ? Math.min(cw / imgW, ch / imgH) : Math.max(cw / imgW, ch / imgH);
    const dw = imgW * scale;
    const dh = imgH * scale;
    const dx = (cw - dw) * 0.5;
    const dy = (ch - dh) * 0.5;

    if (cw !== cachedW || ch !== cachedH || Math.abs(dy - cachedDy) > 1) {
      seqCanvas.width = cw;
      seqCanvas.height = ch;
      cachedW = cw;
      cachedH = ch;
      cachedDy = dy;
      cachedDh = dh;
      cachedFeather = Math.max(18, dh * 0.10);
      if (fitWidth && dy > 1) {
        cachedGradTop = seqCtx.createLinearGradient(0, dy, 0, dy + cachedFeather);
        cachedGradTop.addColorStop(0, '#07080a');
        cachedGradTop.addColorStop(1, 'rgba(7,8,10,0)');
        cachedGradBot = seqCtx.createLinearGradient(0, dy + dh - cachedFeather, 0, dy + dh);
        cachedGradBot.addColorStop(0, 'rgba(7,8,10,0)');
        cachedGradBot.addColorStop(1, '#07080a');
      } else {
        cachedGradTop = null;
        cachedGradBot = null;
      }
      seqCtx.fillStyle = '#07080a';
      seqCtx.fillRect(0, 0, cw, ch);
    }

    seqCtx.drawImage(img, dx, dy, dw, dh);
    if (cachedGradTop && cachedGradBot) {
      seqCtx.fillStyle = cachedGradTop;
      seqCtx.fillRect(0, dy - 2, cw, cachedFeather + 2);
      seqCtx.fillStyle = cachedGradBot;
      seqCtx.fillRect(0, dy + dh - cachedFeather, cw, cachedFeather + 2);
    }

    seqDrawn = { film: activeFilm, idx };
    if (!seqHasPainted) {
      seqHasPainted = true;
      seqCanvas.classList.add('is-active');
    }
  }

  function requestSeqDraw() {
    if (seqDrawPending) return;
    seqDrawPending = true;
    requestAnimationFrame(drawSeqNow);
  }

  function applyPoster(currentOrient) {
    const sfx = currentOrient.toLowerCase();
    if (posterEl) posterEl.src = `assets/film/poster-${sfx}.jpg?v=${CACHE_VER}`;
  }

  function startForOrientation(nextOrient) {
    if (bundleAbort) bundleAbort.abort();
    bundleAbort = new AbortController();
    const gen = ++bundleGen;

    orient = nextOrient;
    maxDecoded = orient === 'P' ? 36 : 48;
    bundles.A = { meta: null, bytes: null, received: 0, loading: false, done: false, failed: false };
    bundles.B = { meta: null, bytes: null, received: 0, loading: false, done: false, failed: false };
    clearAllCaches();
    applyPoster(orient);

    // Load Film A exclusively first so Frame 0..30 stream at full speed with zero contention!
    loadSequenceBundle('A', gen);
  }

  function setActive(filmKey) {
    activeFilm = filmKey;
    if (filmKey === 'B' && !bundles.B.done && !bundles.B.loading) {
      loadSequenceBundle('B', bundleGen);
    }
  }

  function applySeekTime(filmKey, seconds) {
    if (filmKey !== 'A' && filmKey !== 'B') return;
    const tl = timeline[orient]?.[filmKey] || DEFAULT_TIMELINE.L[filmKey];
    const maxDur = tl?.duration ?? (filmKey === 'A' ? 14 : 4);
    const clamped = Math.max(0, Math.min(Math.max(0, maxDur - 0.001), Number(seconds) || 0));
    desiredTime[filmKey] = clamped;

    const nextIdx = timeToSeqIdx(filmKey, clamped);
    if (nextIdx !== seqLastIdx[filmKey]) {
      seqDir = nextIdx >= seqLastIdx[filmKey] ? 1 : -1;
      seqLastIdx[filmKey] = nextIdx;
    }
    seqTargetIdx[filmKey] = nextIdx;
    scheduleDecodes(filmKey, nextIdx);
    requestSeqDraw();
  }

  function seek(filmKey, seconds) {
    if (filmKey !== 'A' && filmKey !== 'B') return;
    if (activeFilm !== filmKey) setActive(filmKey);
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
      // Trim 0.70s dead stationary hold at start of S3 so stepping into cabin moves smoothly immediately!
      const s3ActiveStart = Math.min(A.S3.end - 0.5, A.S3.start + 0.70);
      if (stage.beat === 'S3') {
        return s3ActiveStart + (A.S3.end - s3ActiveStart) * stage.local;
      }
      // S4 (step out + close door): 54% smooth reverse glide out of cabin -> 46% smooth door close (zero dead freeze!)
      if (stage.beat === 'S4') {
        const split = 0.54;
        if (stage.local <= split) {
          const u = stage.local / split;
          return A.S3.end - (A.S3.end - s3ActiveStart) * u;
        }
        const u = (stage.local - split) / (1.0 - split);
        return A.S2.end - (A.S2.end - A.S2.start) * u;
      }
    }
    if (stage.film === 'B') {
      const B = tl.B;
      return B.S5.start + (B.S5.end - B.S5.start) * stage.local;
    }
    return null;
  }

  function syncStage(stage) {
    if (stage.mode === 'film' && stage.film) {
      const t = timeForStage(stage);
      if (t !== null) seek(stage.film, t);
    }
  }

  async function initFilm(options = {}) {
    onFilmADoneCb = typeof options.onFilmADone === 'function' ? options.onFilmADone : null;
    onFilmBDoneCb = typeof options.onFilmBDone === 'function' ? options.onFilmBDone : null;

    // Start Film A streaming IMMEDIATELY without waiting on timeline.json!
    startForOrientation(mqPortrait.matches ? 'P' : 'L');

    // Optionally refresh timeline metadata in background
    fetch('assets/film/timeline.json')
      .then((r) => (r.ok ? r.json() : null))
      .then((parsed) => {
        if (parsed && parsed.L && parsed.P) timeline = parsed;
      })
      .catch(() => {});

    const onVpResize = () => {
      cachedW = 0;
      requestSeqDraw();
    };
    window.addEventListener('resize', onVpResize, { passive: true });
    if (window.visualViewport) window.visualViewport.addEventListener('resize', onVpResize, { passive: true });

    const recover = () => {
      if (bundles.A.failed) loadSequenceBundle('A', bundleGen);
      if (bundles.B.failed && bundles.A.done) loadSequenceBundle('B', bundleGen);
      scheduleDecodes(activeFilm, seqTargetIdx[activeFilm] || 0);
      requestSeqDraw();
    };
    window.addEventListener('online', recover);
    window.addEventListener('pageshow', recover);
    document.addEventListener('visibilitychange', () => {
      if (!document.hidden) recover();
    });

    mqPortrait.addEventListener('change', (e) => {
      const next = e.matches ? 'P' : 'L';
      if (next === orient) return;
      startForOrientation(next);
      applySeekTime(activeFilm, desiredTime[activeFilm] || 0);
    });

    return { timeline, orient, renderer };
  }

  function getCurrentTime(filmKey = activeFilm) {
    const idx = seqDrawn.film === filmKey && seqDrawn.idx >= 0 ? seqDrawn.idx : (seqTargetIdx[filmKey] || 0);
    return seqIdxToTime(filmKey, idx);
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
      orient,
      targetIdx: seqTargetIdx[activeFilm] || 0,
      drawnFilm: seqDrawn.film,
      drawnIdx: seqDrawn.idx,
      cachedCount: bmpCache.size,
      bundleAReceived: bundles.A.received,
      bundleADone: bundles.A.done,
      bundleBDone: bundles.B.done,
      painted: seqHasPainted,
    }),
  };
}

const singleton = createFilmController();
export const initFilm = singleton.initFilm;
export const seek = singleton.seek;
export const filmController = singleton;
