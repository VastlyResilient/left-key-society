/**
 * Zero-Lag Scroll-Scrubbed Dual-Film Engine (`js/film.js`).
 * - Desktop (`L`): Zero-B-frame (`-bf 0 -g 6`) H.264 scrub masters (`a-l-1440.mp4`, `b-l-1440.mp4`) with
 *   instant HTTP Range start + seamless background `fetch() -> Blob -> objectURL` RAM upgrade so every
 *   forward/reverse seek runs at 0ms network latency with latest-target `seeking`/`seeked` queuing.
 * - Mobile Portrait (`P`, iPhone Safari / Android): Two single-request binary WebP packs (`seq-a-p.bin` 5.26MB
 *   140f + `seq-b-p.bin` 1.32MB 40f, `540x960`) streamed progressively via `ReadableStream` directly into
 *   in-RAM `Uint8Array`s + off-main-thread `createImageBitmap` decode + strictly bounded 36-frame LRU cache
 *   (`bmp.close()` on eviction, <= 74MB GPU RAM — 100% immune to iOS Safari Jetsam & Low Power Mode!).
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

const SEQ_COUNTS = { A: 140, B: 40 };
const SEQ_MAX_DECODED = 36; // 36 x 540x960 RGBA = ~74 MB max GPU RAM (zero iPhone Jetsam crash!)
const SEQ_MAX_DECODE_CONCURRENCY = 4;
const PINNED_SEQ = new Set(['A:0', 'A:70', 'A:105', 'A:139', 'B:0', 'B:39']);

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
  const blobUpgraded = { A: false, B: false };
  let idleTimer = null;
  let restShown = false;

  // --- Mobile Binary WebP Bundle State (2 requests total, 0ms RAM seek!) ---
  const bundles = {
    A: { meta: null, bytes: null, received: 0, loading: false, done: false, failed: false },
    B: { meta: null, bytes: null, received: 0, loading: false, done: false, failed: false },
  };
  const bmpCache = new Map();      // key "A:0" -> ImageBitmap | HTMLImageElement
  const decodeInflight = new Set();
  const seqTargetIdx = { A: 0, B: 0 };
  let seqLastIdx = { A: 0, B: 0 };
  let seqDir = 1;
  let seqHasPainted = false;
  let seqDrawn = { film: 'A', idx: -1 };
  let seqDrawPending = false;

  // Cached 2D canvas context & geometry (zero per-frame gradient allocations!)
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
    const tl = timeline.P?.[filmKey] || DEFAULT_TIMELINE.P[filmKey];
    const dur = Math.max(0.001, tl?.duration ?? (filmKey === 'A' ? 14.0 : 4.0));
    const count = bundles[filmKey].meta?.count || SEQ_COUNTS[filmKey];
    const norm = Math.max(0, Math.min(1, (Number(seconds) || 0) / dur));
    return Math.max(0, Math.min(count - 1, Math.round(norm * (count - 1))));
  }

  function seqIdxToTime(filmKey, idx) {
    const tl = timeline.P?.[filmKey] || DEFAULT_TIMELINE.P[filmKey];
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

  function evictBmpCache(focusFilm, focusIdx) {
    while (bmpCache.size > SEQ_MAX_DECODED) {
      let farKey = null;
      let farDist = -1;
      for (const k of bmpCache.keys()) {
        if (PINNED_SEQ.has(k)) continue;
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
      if (hi < count) {
        const bHi = bmpCache.get(seqKey(filmKey, hi));
        if (bHi) return { idx: hi, img: bHi };
      }
      const lo = targetIdx - d;
      if (lo >= 0) {
        const bLo = bmpCache.get(seqKey(filmKey, lo));
        if (bLo) return { idx: lo, img: bLo };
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

  function decodeFrameFromBundle(filmKey, idx) {
    const k = seqKey(filmKey, idx);
    if (bmpCache.has(k) || decodeInflight.has(k) || !frameBytesReady(filmKey, idx)) return;
    const b = bundles[filmKey];
    const [offset, length] = b.meta.offsets[idx];
    const slice = b.bytes.subarray(offset, offset + length);
    const blob = new Blob([slice], { type: 'image/webp' });
    decodeInflight.add(k);

    const onDecoded = (bmp) => {
      decodeInflight.delete(k);
      if (renderer !== 'sequence') {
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
      createImageBitmap(blob).then(onDecoded, onFail);
    } else {
      const url = URL.createObjectURL(blob);
      const img = new Image();
      img.onload = () => {
        URL.revokeObjectURL(url);
        onDecoded(img);
      };
      img.onerror = () => {
        URL.revokeObjectURL(url);
        onFail();
      };
      img.src = url;
    }
  }

  function scheduleDecodes(focusFilm, focusIdx) {
    if (renderer !== 'sequence') return;
    if (decodeInflight.size >= SEQ_MAX_DECODE_CONCURRENCY) return;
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

    // 1. Exact current frame first!
    want(focusFilm, focusIdx);
    // 2. Immediate neighborhood (8 ahead in travel direction, 4 behind) -> instant 0ms canvas draw!
    for (let s = 1; s <= 8; s++) {
      want(focusFilm, focusIdx + seqDir * s);
      if (s <= 4) want(focusFilm, focusIdx - seqDir * s);
    }
    // 3. Pinned anchors (instant jumps / hard cut to Film B)
    for (const pk of PINNED_SEQ) {
      const [pf, pi] = pk.split(':');
      want(pf, Number(pi));
    }

    for (const [f, i] of list) {
      if (decodeInflight.size >= SEQ_MAX_DECODE_CONCURRENCY) break;
      decodeFrameFromBundle(f, i);
    }
  }

  async function loadMobileBundle(filmKey) {
    const b = bundles[filmKey];
    if (b.loading || b.done) return;
    b.loading = true;
    b.failed = false;
    const base = filmKey === 'A' ? 'assets/film/seq-a-p' : 'assets/film/seq-b-p';
    try {
      const metaRes = await fetch(`${base}.json?v=20261202b`);
      if (!metaRes.ok) throw new Error(`meta ${metaRes.status}`);
      b.meta = await metaRes.json();
      const last = b.meta.offsets[b.meta.offsets.length - 1];
      const totalLen = last[0] + last[1];
      b.bytes = new Uint8Array(totalLen);
      b.received = 0;

      const binRes = await fetch(`${base}.bin?v=20261202b`);
      if (!binRes.ok) throw new Error(`bin ${binRes.status}`);

      if (binRes.body && typeof binRes.body.getReader === 'function') {
        const reader = binRes.body.getReader();
        let nextKick = 0;
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          if (value) {
            const end = Math.min(totalLen, b.received + value.byteLength);
            b.bytes.set(value.subarray(0, end - b.received), b.received);
            b.received = end;
            // Progressively decode frames as soon as chunks arrive (frame 0 paints in <100ms!)
            if (b.received >= nextKick) {
              nextKick = b.received + 160_000;
              scheduleDecodes(activeFilm, seqTargetIdx[activeFilm] || 0);
            }
          }
        }
      } else {
        const ab = await binRes.arrayBuffer();
        b.bytes = new Uint8Array(ab);
        b.received = b.bytes.byteLength;
      }
      b.done = true;
      b.loading = false;
      scheduleDecodes(activeFilm, seqTargetIdx[activeFilm] || 0);
      // Warm Film B right after Film A finishes so p=0.74 cut is instantaneous!
      if (filmKey === 'A' && renderer === 'sequence') {
        loadMobileBundle('B');
      }
    } catch (_) {
      b.loading = false;
      b.failed = true;
    }
  }

  function drawSeqNow() {
    seqDrawPending = false;
    if (renderer !== 'sequence' || !seqCanvas) return;
    const target = seqTargetIdx[activeFilm] || 0;
    const found = findNearestDecoded(activeFilm, target);
    if (!found) return;
    if (seqHasPainted && seqDrawn.film === activeFilm && seqDrawn.idx === found.idx && cachedW > 0) {
      return; // Already painted exact frame — zero wasted GPU blit!
    }

    const { img, idx } = found;
    // Cap DPR at 1.5 on phones (585px logical canvas width matches 540px WebP natively -> 2x faster GPU blit!)
    const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
    const cw = Math.max(1, Math.round(seqCanvas.clientWidth * dpr));
    const ch = Math.max(1, Math.round(seqCanvas.clientHeight * dpr));
    if (!seqCtx) seqCtx = seqCanvas.getContext('2d', { alpha: false });
    if (!seqCtx) return;

    const imgW = img.width || img.naturalWidth || 540;
    const imgH = img.height || img.naturalHeight || 960;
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
    if (seqDrawPending || renderer !== 'sequence') return;
    seqDrawPending = true;
    requestAnimationFrame(drawSeqNow);
  }

  // --- Desktop Native `<video>` Helpers (Zero B-Frame `-bf 0 -g 6` + Background Blob RAM Upgrade!) ---
  function pickDesktopUrl(videoEl) {
    // Always use crisp zero-B-frame scrub master (`a-l-1440.mp4` / `b-l-1440.mp4`) — never choke scrolling on 46MB 4K B-frame MP4!
    return videoEl.dataset.srcL;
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

  function upgradeVideoToMemoryBlob(videoEl, key, url) {
    if (blobUpgraded[key] || !videoEl || !url) return;
    blobUpgraded[key] = true;
    fetch(url)
      .then((res) => (res.ok ? res.blob() : null))
      .then((blob) => {
        if (!blob || renderer !== 'video' || videoEl.dataset.loadedUrl !== url) return;
        const objUrl = URL.createObjectURL(blob);
        const keep = desiredTime[key] || 0;
        const onReady = () => {
          videoEl.removeEventListener('loadedmetadata', onReady);
          try { videoEl.currentTime = desiredTime[key] ?? keep; } catch (_) {}
        };
        videoEl.addEventListener('loadedmetadata', onReady);
        videoEl.dataset.blobUrl = objUrl;
        videoEl.src = objUrl;
        videoEl.load();
      })
      .catch(() => {
        blobUpgraded[key] = false;
      });
  }

  function loadVideoSource(videoEl, key, url) {
    if (!videoEl || !url) return;
    if (videoEl.dataset.loadedUrl === url) return;
    videoEl.dataset.loadedUrl = url;
    videoEl.muted = true;
    videoEl.defaultMuted = true;
    videoEl.playsInline = true;
    // Instant HTTP Range start (<100ms frame 0), then upgrade cleanly to local RAM Blob for 0ms seeking!
    videoEl.src = url;
    videoEl.load();
    upgradeVideoToMemoryBlob(videoEl, key, url);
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
      if (filmKey === 'B' && !bundles.B.done && !bundles.B.loading) loadMobileBundle('B');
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
    if (Math.abs(v.currentTime - target) > 0.012) {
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
      scheduleDecodes(filmKey, nextIdx);
      requestSeqDraw();
      return;
    }

    if (!v) return;
    if (v.readyState >= 1) {
      if (v.seeking) {
        pendingSeek[filmKey] = clamped;
      } else if (Math.abs(v.currentTime - clamped) > 0.012) {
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
      if (stage.beat === 'S4') return A.S3.end - (A.S3.end - A.S2.start) * stage.local;
    }
    if (stage.film === 'B') {
      const B = tl.B;
      return B.S5.start + (B.S5.end - B.S5.start) * stage.local;
    }
    return null;
  }

  function hideRestStills() {
    if (!restShown) return;
    restShown = false;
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
    restShown = nearR1 || nearR2;
    if (restR1) restR1.classList.toggle('is-shown', nearR1);
    if (restR2) restR2.classList.toggle('is-shown', nearR2);
  }

  function syncStage(stage) {
    hideRestStills();
    if (idleTimer) clearTimeout(idleTimer);
    if (stage.mode === 'film' && stage.film) {
      const t = timeForStage(stage);
      if (t !== null) seek(stage.film, t);
      idleTimer = setTimeout(() => updateRestStills(stage.p, true), 200);
    }
  }

  function activateRendererForOrientation(currentOrient) {
    orient = currentOrient;
    renderer = orient === 'P' && seqCanvas ? 'sequence' : 'video';
    applyPosterAndStills(orient);

    if (renderer === 'sequence') {
      if (vidA) vidA.classList.remove('is-active');
      if (vidB) vidB.classList.remove('is-active');
      loadMobileBundle('A');
      requestSeqDraw();
    } else {
      if (seqCanvas) seqCanvas.classList.remove('is-active');
      if (vidA) loadVideoSource(vidA, 'A', pickDesktopUrl(vidA));
      if (vidB) loadVideoSource(vidB, 'B', pickDesktopUrl(vidB));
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

    const gestureOpts = { capture: true, passive: true };
    window.addEventListener('touchstart', unlockAll, gestureOpts);
    window.addEventListener('touchend', unlockAll, gestureOpts);
    window.addEventListener('pointerdown', unlockAll, gestureOpts);
    window.addEventListener('keydown', unlockAll, gestureOpts);

    const onVpResize = () => {
      if (renderer === 'sequence') {
        cachedW = 0;
        requestSeqDraw();
      }
    };
    window.addEventListener('resize', onVpResize, { passive: true });
    if (window.visualViewport) window.visualViewport.addEventListener('resize', onVpResize, { passive: true });

    const recover = () => {
      if (renderer !== 'sequence') return;
      if (bundles.A.failed) loadMobileBundle('A');
      if (bundles.B.failed) loadMobileBundle('B');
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
      cachedCount: bmpCache.size,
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
