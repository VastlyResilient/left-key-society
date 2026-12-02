/**
 * Infinite Scroll-Loop 360° Exterior Viewer (`js/spin.js`).
 * - Streams ONE hero-first progressive binary WebP bundle (`spin-l.bin` / `spin-p.bin`) into RAM.
 *   Hero front-left 3/4 frame #90 arrives in the first ~38–109 KB (zero loose 120-file thrash!).
 * - Off-thread `createImageBitmap` decoding with directional lookahead and strictly bounded LRU cache
 *   (`48` frames desktop / `36` frames phone, calling `bmp.close()` on eviction for iPhone stability).
 * - Infinite seamless 360° loop driven by mouse wheel / trackpad scroll, iPhone vertical OR horizontal
 *   thumb swipes with smooth inertial glide, and keyboard arrow keys — stays locked until the visitor
 *   clicks Step Inside, About the Car, or Reserve.
 */
const FRAME_COUNT = 120;
const HERO_FRAME = 90; // SP045: iconic front-left 3/4 opening view
const CACHE_VER = '20261202a';
const MAX_DECODE_CONCURRENCY = 4;

const wrapEl = () => document.querySelector('[data-spin-wrap]');
const canvasEl = () => document.querySelector('[data-spin-canvas]');

let active = false;
let currentFrame = HERO_FRAME;
let floatFrame = HERO_FRAME;
let targetFrame = HERO_FRAME;
let velocity = 0;
let spinDir = 1;
let idleActive = true;
let hasInteracted = false;
let isDragging = false;
let rafId = 0;
let orient = 'l';

// Single-request streaming bundle state
let bundleMeta = null;         // { count, start, width, height, offsets: [[off, len], ...] }
let bundleBytes = null;        // Uint8Array(totalLen)
let bundleBytesLoaded = 0;
let bundleTotalBytes = 0;
let bundleReady = false;
let bundleAbort = null;
let bundleGen = 0;

// Bounded decoded ImageBitmap LRU cache (insertion order = LRU; delete+set refreshes recency)
const bitmapCache = new Map(); // idx -> ImageBitmap | HTMLImageElement
const decoding = new Set();    // idx currently decoding off-thread
let maxCache = 48;

// Cached canvas rendering state (ZERO per-frame heap allocations!)
let ctx = null;
let cw = 0;
let ch = 0;
let cachedGradKey = '';
let cachedGTop = null;
let cachedGBot = null;
let firstPainted = false;
let degEl = null;
let lastDegText = '';

function wrapIdx(i) {
  return ((Math.round(i) % FRAME_COUNT) + FRAME_COUNT) % FRAME_COUNT;
}

function circularDist(a, b) {
  const d = Math.abs(wrapIdx(a) - wrapIdx(b));
  return Math.min(d, FRAME_COUNT - d);
}

function prefersReducedMotion() {
  return document.body.classList.contains('is-reduced-motion')
    || window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

function isFrameInRam(idx) {
  if (!bundleMeta || !bundleBytes) return false;
  const entry = bundleMeta.offsets[idx];
  if (!entry) return false;
  return entry[0] + entry[1] <= bundleBytesLoaded;
}

function countFramesInRam() {
  if (!bundleMeta) return 0;
  if (bundleReady) return FRAME_COUNT;
  let n = 0;
  for (let i = 0; i < FRAME_COUNT; i++) {
    const e = bundleMeta.offsets[i];
    if (e[0] + e[1] <= bundleBytesLoaded) n++;
  }
  return n;
}

function releaseBitmap(bmp) {
  if (bmp && typeof bmp.close === 'function') {
    try { bmp.close(); } catch (_) {}
  }
}

function clearDecodedCache() {
  for (const bmp of bitmapCache.values()) releaseBitmap(bmp);
  bitmapCache.clear();
  decoding.clear();
}

function evictFarBitmaps(centerIdx) {
  if (bitmapCache.size <= maxCache) return;
  const keys = [...bitmapCache.keys()].sort((a, b) => circularDist(b, centerIdx) - circularDist(a, centerIdx));
  for (const far of keys) {
    if (bitmapCache.size <= maxCache) break;
    if (far % 15 === 0) continue; // Keep 8 sparse 45° anchors always warm
    const bmp = bitmapCache.get(far);
    bitmapCache.delete(far);
    releaseBitmap(bmp);
  }
}

function decodeBlobFallback(blob) {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(blob);
    const img = new Image();
    img.decoding = 'async';
    img.onload = () => { URL.revokeObjectURL(url); resolve(img); };
    img.onerror = (err) => { URL.revokeObjectURL(url); reject(err); };
    img.src = url;
  });
}

function decodeFrame(idx, gen) {
  if (decoding.has(idx) || bitmapCache.has(idx) || !isFrameInRam(idx)) return;
  decoding.add(idx);
  const [off, len] = bundleMeta.offsets[idx];
  const slice = bundleBytes.subarray(off, off + len);
  const blob = new Blob([slice], { type: 'image/webp' });

  const job = typeof createImageBitmap === 'function'
    ? createImageBitmap(blob).catch(() => decodeBlobFallback(blob))
    : decodeBlobFallback(blob);

  job.then((bmp) => {
    decoding.delete(idx);
    if (gen !== bundleGen) {
      releaseBitmap(bmp);
      return;
    }
    bitmapCache.set(idx, bmp);
    evictFarBitmaps(currentFrame);
    if (active && (!firstPainted || idx === currentFrame || circularDist(idx, currentFrame) <= 2)) {
      draw();
    }
    scheduleDecodes(currentFrame);
  }).catch(() => {
    decoding.delete(idx);
  });
}

function scheduleDecodes(centerIdx) {
  if (!bundleMeta || !bundleBytes) return;
  if (decoding.size >= MAX_DECODE_CONCURRENCY) return;

  const order = [wrapIdx(centerIdx)];
  // Directional predictive pre-decode: 12 ahead in spinDir, 5 behind
  for (let d = 1; d <= 12; d++) {
    order.push(wrapIdx(centerIdx + spinDir * d));
    if (d <= 5) order.push(wrapIdx(centerIdx - spinDir * d));
  }
  // Keep 8 sparse 45° anchors warm around the full 360° circle
  for (let k = 0; k < FRAME_COUNT; k += 15) {
    order.push(wrapIdx(HERO_FRAME + k));
  }

  for (const idx of order) {
    if (decoding.size >= MAX_DECODE_CONCURRENCY) break;
    if (bitmapCache.has(idx) || decoding.has(idx)) continue;
    if (!isFrameInRam(idx)) continue;
    decodeFrame(idx, bundleGen);
  }
}

function findNearestReady(targetIdx) {
  const t = wrapIdx(targetIdx);
  if (bitmapCache.has(t)) return bitmapCache.get(t);
  for (let d = 1; d <= FRAME_COUNT / 2; d++) {
    const a = wrapIdx(t + d);
    if (bitmapCache.has(a)) return bitmapCache.get(a);
    const b = wrapIdx(t - d);
    if (bitmapCache.has(b)) return bitmapCache.get(b);
  }
  return null;
}

let onBundleReadyCb = null;

async function loadBundle(nextOrient) {
  if (bundleAbort) bundleAbort.abort();
  bundleAbort = new AbortController();
  const { signal } = bundleAbort;
  const gen = ++bundleGen;

  orient = nextOrient;
  maxCache = orient === 'p' ? 36 : 48;
  bundleMeta = null;
  bundleBytes = null;
  bundleBytesLoaded = 0;
  bundleTotalBytes = 0;
  bundleReady = false;
  clearDecodedCache();

  const jsonUrl = `assets/spin/spin-${orient}.json?v=${CACHE_VER}`;
  const binUrl = `assets/spin/spin-${orient}.bin?v=${CACHE_VER}`;

  try {
    const metaRes = await fetch(jsonUrl, { signal });
    if (!metaRes.ok || gen !== bundleGen) return;
    const meta = await metaRes.json();
    if (gen !== bundleGen) return;

    // Total length is the max end offset across all 120 frames
    let total = 0;
    for (let i = 0; i < meta.offsets.length; i++) {
      const end = meta.offsets[i][0] + meta.offsets[i][1];
      if (end > total) total = end;
    }

    bundleMeta = meta;
    bundleTotalBytes = total;
    bundleBytes = new Uint8Array(total);

    const binRes = await fetch(binUrl, { signal });
    if (!binRes.ok || gen !== bundleGen) return;

    if (binRes.body && typeof binRes.body.getReader === 'function') {
      const reader = binRes.body.getReader();
      let offset = 0;
      let lastKick = 0;
      while (true) {
        const { done, value } = await reader.read();
        if (gen !== bundleGen) {
          try { reader.cancel(); } catch (_) {}
          return;
        }
        if (done) break;
        if (offset + value.byteLength <= bundleBytes.byteLength) {
          bundleBytes.set(value, offset);
        }
        offset += value.byteLength;
        bundleBytesLoaded = offset;

        // Kick off hero + nearby decodes as soon as bytes arrive!
        if (!firstPainted || offset - lastKick >= 180000) {
          lastKick = offset;
          scheduleDecodes(currentFrame);
        }
      }
      bundleReady = true;
      scheduleDecodes(currentFrame);
      if (onBundleReadyCb) onBundleReadyCb();
    } else {
      const arr = new Uint8Array(await binRes.arrayBuffer());
      if (gen !== bundleGen) return;
      bundleBytes = arr;
      bundleBytesLoaded = arr.byteLength;
      bundleReady = true;
      scheduleDecodes(currentFrame);
      if (onBundleReadyCb) onBundleReadyCb();
    }
  } catch (err) {
    if (err && err.name === 'AbortError') return;
    // Network offline: static poster remains visible beneath canvas cleanly
  }
}

function syncCanvasSize(canvas) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const w = Math.max(1, Math.round((canvas.clientWidth || window.innerWidth) * dpr));
  const h = Math.max(1, Math.round((canvas.clientHeight || window.innerHeight) * dpr));
  if (canvas.width !== w || canvas.height !== h) {
    canvas.width = w;
    canvas.height = h;
    cachedGradKey = '';
  }
  cw = w;
  ch = h;
}

function updateAzimuthReadout() {
  if (!degEl) degEl = document.querySelector('[data-spin-deg]');
  if (!degEl) return;
  const rel = wrapIdx(currentFrame - HERO_FRAME);
  const deg = Math.round((rel / FRAME_COUNT) * 360) % 360;
  const txt = `${String(deg).padStart(3, '0')}°`;
  if (txt !== lastDegText) {
    lastDegText = txt;
    degEl.textContent = txt;
  }
}

function draw() {
  const canvas = canvasEl();
  if (!canvas) return;
  if (!ctx) ctx = canvas.getContext('2d', { alpha: false });
  if (!cw || !ch) syncCanvasSize(canvas);

  const img = findNearestReady(currentFrame);
  if (!img) return;

  const iw = img.width || img.naturalWidth;
  const ih = img.height || img.naturalHeight;
  if (!iw || !ih) return;

  const w = cw;
  const h = ch;

  // Preserve full bumper-to-bumper car width on narrow tall phones (< 9:16), full-bleed cover otherwise.
  const imgAspect = iw / ih;
  const vpAspect = w / h;
  const fitWidth = w < h && vpAspect < imgAspect;
  const scale = fitWidth
    ? Math.min(w / iw, h / ih)
    : Math.max(w / iw, h / ih);
  const dw = iw * scale;
  const dh = ih * scale;
  const dx = (w - dw) * 0.5;
  const dy = (h - dh) * 0.5;

  if (fitWidth && dy > 0.5) {
    ctx.fillStyle = '#07080a';
    ctx.fillRect(0, 0, w, h);
  }
  ctx.drawImage(img, dx, dy, dw, dh);

  if (fitWidth && dy > 1) {
    const feather = Math.max(24, dh * 0.11);
    const gKey = `${w}:${h}:${Math.round(dy)}:${Math.round(dh)}`;
    if (gKey !== cachedGradKey) {
      cachedGradKey = gKey;
      cachedGTop = ctx.createLinearGradient(0, dy, 0, dy + feather);
      cachedGTop.addColorStop(0, '#07080a');
      cachedGTop.addColorStop(1, 'rgba(7,8,10,0)');
      cachedGBot = ctx.createLinearGradient(0, dy + dh - feather, 0, dy + dh);
      cachedGBot.addColorStop(0, 'rgba(7,8,10,0)');
      cachedGBot.addColorStop(1, '#07080a');
    }
    ctx.fillStyle = cachedGTop;
    ctx.fillRect(0, dy - 2, w, feather + 2);
    ctx.fillStyle = cachedGBot;
    ctx.fillRect(0, dy + dh - feather, w, feather + 2);
  }

  if (!firstPainted) {
    firstPainted = true;
    canvas.classList.add('is-ready');
  }
  updateAzimuthReadout();
}

function markInteracted() {
  idleActive = false;
  if (hasInteracted) return;
  hasInteracted = true;
  const cue = document.querySelector('[data-spin-cue]');
  if (cue) cue.classList.add('is-faded');
}

export function setFrame(i) {
  const idx = wrapIdx(i);
  currentFrame = idx;
  floatFrame = idx;
  targetFrame = idx;
  velocity = 0;
  scheduleDecodes(currentFrame);
  if (active) draw();
}

export function nudgeSpin(deltaFrames) {
  markInteracted();
  spinDir = deltaFrames >= 0 ? 1 : -1;
  targetFrame += deltaFrames;
  scheduleDecodes(wrapIdx(targetFrame));
}

export function getSpinState() {
  return {
    active,
    frame: currentFrame,
    floatFrame,
    targetFrame,
    orient,
    bundleBytesLoaded,
    bundleTotalBytes,
    bundleReady,
    decodedCount: bitmapCache.size,
    framesInRam: countFramesInRam(),
    firstPainted,
    loopsCompleted: Math.floor(Math.abs(floatFrame - HERO_FRAME) / FRAME_COUNT),
  };
}

function tick() {
  if (!active) return;
  rafId = requestAnimationFrame(tick);

  if (!isDragging) {
    if (Math.abs(velocity) > 0.008) {
      targetFrame += velocity;
      velocity *= 0.92;
    } else if (idleActive && !prefersReducedMotion()) {
      targetFrame += 0.045;
      spinDir = 1;
    }
  }

  const diff = targetFrame - floatFrame;
  if (Math.abs(diff) > 0.003) {
    floatFrame += diff * 0.18;
  } else {
    floatFrame = targetFrame;
  }

  const next = wrapIdx(floatFrame);
  if (next !== currentFrame) {
    spinDir = diff >= 0 ? 1 : -1;
    currentFrame = next;
    scheduleDecodes(currentFrame);
    draw();
  }
}

export function showSpin(on) {
  const wrap = wrapEl();
  const canvas = canvasEl();
  active = Boolean(on);
  if (wrap) {
    wrap.hidden = !active;
    wrap.setAttribute('aria-hidden', active ? 'false' : 'true');
  }
  if (active) {
    if (canvas) syncCanvasSize(canvas);
    scheduleDecodes(currentFrame);
    draw();
    if (!rafId) tick();
  } else {
    if (rafId) cancelAnimationFrame(rafId);
    rafId = 0;
    velocity = 0;
    isDragging = false;
  }
}

export function initSpin(options = {}) {
  onBundleReadyCb = typeof options.onReady === 'function' ? options.onReady : null;
  const canvas = canvasEl();
  if (!canvas) return;
  syncCanvasSize(canvas);
  updateAzimuthReadout();

  const mq = window.matchMedia('(max-aspect-ratio: 4/5)');
  loadBundle(mq.matches ? 'p' : 'l');
  mq.addEventListener('change', (e) => {
    const next = e.matches ? 'p' : 'l';
    if (next !== orient) {
      firstPainted = false;
      canvas.classList.remove('is-ready');
      loadBundle(next);
    }
  });

  // Infinite scroll-loop wheel handler (mouse wheel & trackpad scroll orbit 360° forever!)
  window.addEventListener('wheel', (e) => {
    if (!active || prefersReducedMotion()) return;
    e.preventDefault();
    markInteracted();
    const mult = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? 320 : 1;
    const dx = e.deltaX * mult;
    const dy = e.deltaY * mult;
    const dom = Math.abs(dx) > Math.abs(dy) ? dx : dy;
    const clamped = Math.max(-220, Math.min(220, dom));
    if (Math.abs(clamped) < 0.1) return;
    spinDir = clamped >= 0 ? 1 : -1;
    targetFrame += clamped * 0.055;
    scheduleDecodes(wrapIdx(targetFrame));
  }, { passive: false });

  // Full 2D touch & pointer drag (iPhone vertical scroll swipe OR horizontal drag orbit seamlessly!)
  let drag = null;
  const stageRoot = document.querySelector('[data-stage]') || canvas;
  stageRoot.addEventListener('pointerdown', (e) => {
    if (!active || prefersReducedMotion()) return;
    if (e.target && e.target.closest && e.target.closest('a, button')) return;
    markInteracted();
    isDragging = true;
    velocity = 0;
    drag = { id: e.pointerId, lastX: e.clientX, lastY: e.clientY, lastTime: performance.now() };
    try { stageRoot.setPointerCapture(e.pointerId); } catch (_) {}
  });
  stageRoot.addEventListener('pointermove', (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    const dx = e.clientX - drag.lastX;
    const dy = e.clientY - drag.lastY;
    drag.lastX = e.clientX;
    drag.lastY = e.clientY;
    drag.lastTime = performance.now();
    // Swiping UP on iPhone (natural scroll-down, dy < 0) OR dragging right advances the 360° loop!
    const dom = Math.abs(dx) >= Math.abs(dy) ? dx : -dy;
    const step = dom * 0.22;
    if (Math.abs(step) < 0.001) return;
    spinDir = step >= 0 ? 1 : -1;
    velocity = Math.max(-3.5, Math.min(3.5, step));
    targetFrame += step;
    floatFrame += step * 0.72;
    const next = wrapIdx(floatFrame);
    if (next !== currentFrame) {
      currentFrame = next;
      scheduleDecodes(currentFrame);
      draw();
    }
  });
  const endDrag = (e) => {
    if (!drag || (e && e.pointerId !== drag.id)) return;
    if (performance.now() - drag.lastTime > 85) velocity = 0;
    drag = null;
    isDragging = false;
  };
  stageRoot.addEventListener('pointerup', endDrag);
  stageRoot.addEventListener('pointercancel', endDrag);

  // Also capture touchmove on iOS Safari so vertical swipes in locked 360° spin NEVER rubber-band the page!
  stageRoot.addEventListener('touchmove', (e) => {
    if (!active || prefersReducedMotion()) return;
    if (e.target && e.target.closest && e.target.closest('a, button')) return;
    if (e.cancelable) e.preventDefault();
  }, { passive: false });

  // Full keyboard access for exterior 360° infinite orbit
  window.addEventListener('keydown', (e) => {
    if (!active) return;
    if (e.target && /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) return;
    if (e.key === 'ArrowRight' || e.key === 'ArrowDown') {
      e.preventDefault();
      nudgeSpin(4);
    } else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') {
      e.preventDefault();
      nudgeSpin(-4);
    }
  });

  window.addEventListener('resize', () => {
    syncCanvasSize(canvas);
    if (active) draw();
  }, { passive: true });
}
