/**
 * Interactive 120-Frame Exterior 360° Drag-to-Spin Viewer (`js/spin.js`).
 * - Preserves exact scroll-film Beat SP UX (`touch-action: pan-y` so vertical scroll never traps page,
 *   starts at frame #000 = SP135 matching S5 exit seamlessly, smooth horizontal drag + inertia).
 * - Replaces loose 120-WebP thrash with ONE progressive binary WebP bundle (`spin-l.bin` / `spin-p.bin`)
 *   streamed into RAM + off-thread `createImageBitmap` + bounded LRU cache (`48` desktop / `36` phone,
 *   calling `bmp.close()` on eviction) for locked 60 FPS zero-lag back-angle rotation!
 */
const FRAME_COUNT = 120;
const CACHE_VER = '20261222b';
const MAX_DECODE_CONCURRENCY = 4;

const wrapEl = () => document.querySelector('[data-spin-wrap]');
const canvasEl = () => document.querySelector('[data-spin-canvas]');

let active = false;
let currentFrame = 0;
let floatFrame = 0;
let velocity = 0;
let spinDir = 1;
let idleActive = true;
let rafId = 0;
let orient = 'l';

// Single-request streaming binary bundle state
let bundleMeta = null;
let bundleBytes = null;
let bundleBytesLoaded = 0;
let bundleTotalBytes = 0;
let bundleReady = false;
let bundleStarted = false;
let bundleAbort = null;
let bundleGen = 0;

// Bounded decoded ImageBitmap LRU cache
const cache = new Map();
const decoding = new Set();
let maxCache = 48;

// Cached canvas rendering state (zero per-frame allocations)
let ctx = null;
let cw = 0;
let ch = 0;
let cachedGradKey = '';
let cachedGTop = null;
let cachedGBot = null;
let hasPainted = false;

function wrapIdx(i) {
  return ((Math.round(i) % FRAME_COUNT) + FRAME_COUNT) % FRAME_COUNT;
}

function circularDist(a, b) {
  const d = Math.abs(wrapIdx(a) - wrapIdx(b));
  return Math.min(d, FRAME_COUNT - d);
}

function isFrameInRam(idx) {
  if (!bundleMeta || !bundleBytes) return false;
  const e = bundleMeta.offsets[idx];
  return Boolean(e && e[0] + e[1] <= bundleBytesLoaded);
}

function releaseBitmap(bmp) {
  if (bmp && typeof bmp.close === 'function') {
    try { bmp.close(); } catch (_) {}
  }
}

function clearCache() {
  for (const bmp of cache.values()) releaseBitmap(bmp);
  cache.clear();
  decoding.clear();
}

function evictFarFrames(centerIdx) {
  if (cache.size <= maxCache) return;
  const entries = [...cache.keys()].sort((a, b) => circularDist(b, centerIdx) - circularDist(a, centerIdx));
  for (const far of entries) {
    if (cache.size <= maxCache) break;
    if (far % 15 === 0) continue; // Keep the 8 sparse 45° anchors always warm
    const bmp = cache.get(far);
    cache.delete(far);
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
  if (decoding.has(idx) || cache.has(idx) || !isFrameInRam(idx)) return;
  decoding.add(idx);
  const [off, len] = bundleMeta.offsets[idx];
  const blob = new Blob([bundleBytes.subarray(off, off + len)], { type: 'image/webp' });
  const job = typeof createImageBitmap === 'function'
    ? createImageBitmap(blob).catch(() => decodeBlobFallback(blob))
    : decodeBlobFallback(blob);

  job.then((bmp) => {
    decoding.delete(idx);
    if (gen !== bundleGen) {
      releaseBitmap(bmp);
      return;
    }
    cache.set(idx, bmp);
    evictFarFrames(currentFrame);
    if (active && (idx === currentFrame || circularDist(idx, currentFrame) <= 2)) draw();
    scheduleLoads(currentFrame);
  }).catch(() => {
    decoding.delete(idx);
  });
}

function scheduleLoads(centerIdx) {
  if (!bundleMeta || !bundleBytes) return;
  if (decoding.size >= MAX_DECODE_CONCURRENCY) return;
  const order = [wrapIdx(centerIdx)];
  for (let d = 1; d <= 12; d++) {
    order.push(wrapIdx(centerIdx + spinDir * d));
    if (d <= 5) order.push(wrapIdx(centerIdx - spinDir * d));
  }
  for (let k = 0; k < FRAME_COUNT; k += 15) order.push(k);

  for (const idx of order) {
    if (decoding.size >= MAX_DECODE_CONCURRENCY) break;
    if (cache.has(idx) || decoding.has(idx)) continue;
    if (!isFrameInRam(idx)) continue;
    decodeFrame(idx, bundleGen);
  }
}

function findNearestReady(targetIdx) {
  const t = wrapIdx(targetIdx);
  if (cache.has(t)) return cache.get(t);
  for (let d = 1; d <= FRAME_COUNT / 2; d++) {
    const a = wrapIdx(t + d);
    if (cache.has(a)) return cache.get(a);
    const b = wrapIdx(t - d);
    if (cache.has(b)) return cache.get(b);
  }
  return null;
}

async function loadBundle(nextOrient) {
  if (bundleAbort) bundleAbort.abort();
  bundleAbort = new AbortController();
  const { signal } = bundleAbort;
  const gen = ++bundleGen;

  orient = nextOrient;
  maxCache = orient === 'p' ? 36 : 48;
  bundleStarted = true;
  bundleMeta = null;
  bundleBytes = null;
  bundleBytesLoaded = 0;
  bundleTotalBytes = 0;
  bundleReady = false;
  hasPainted = false;
  const c = canvasEl();
  if (c) c.classList.remove('is-ready');
  clearCache();

  try {
    const metaRes = await fetch(`assets/spin/spin-${orient}.json?v=${CACHE_VER}`, { signal });
    if (!metaRes.ok || gen !== bundleGen) return;
    const meta = await metaRes.json();
    if (gen !== bundleGen) return;

    let total = 0;
    for (let i = 0; i < meta.offsets.length; i++) {
      const end = meta.offsets[i][0] + meta.offsets[i][1];
      if (end > total) total = end;
    }
    bundleMeta = meta;
    bundleTotalBytes = total;
    bundleBytes = new Uint8Array(total);

    const binRes = await fetch(`assets/spin/spin-${orient}.bin?v=${CACHE_VER}`, { signal });
    if (!binRes.ok || gen !== bundleGen) return;

    if (binRes.body && typeof binRes.body.getReader === 'function') {
      const reader = binRes.body.getReader();
      let offset = 0;
      let lastKick = 0;
      while (true) {
        const { done, value } = await reader.read();
        if (gen !== bundleGen) { try { reader.cancel(); } catch (_) {} return; }
        if (done) break;
        if (offset + value.byteLength <= bundleBytes.byteLength) {
          bundleBytes.set(value, offset);
        }
        offset += value.byteLength;
        bundleBytesLoaded = offset;
        if (offset - lastKick >= 180000 || offset < 250000) {
          lastKick = offset;
          scheduleLoads(currentFrame);
        }
      }
      bundleReady = true;
      scheduleLoads(currentFrame);
    } else {
      const arr = new Uint8Array(await binRes.arrayBuffer());
      if (gen !== bundleGen) return;
      bundleBytes = arr;
      bundleBytesLoaded = arr.byteLength;
      bundleReady = true;
      scheduleLoads(currentFrame);
    }
  } catch (err) {
    if (err && err.name === 'AbortError') return;
  }
}

export function preloadSpin() {
  if (!bundleStarted) loadBundle(orient);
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
  const imgAspect = iw / ih;
  const vpAspect = w / h;
  const fitWidth = w < h && vpAspect < imgAspect;
  const scale = fitWidth ? Math.min(w / iw, h / ih) : Math.max(w / iw, h / ih);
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
  if (!hasPainted) {
    hasPainted = true;
    canvas.classList.add('is-ready');
  }
}

export function setFrame(i) {
  currentFrame = wrapIdx(i);
  floatFrame = currentFrame;
  scheduleLoads(currentFrame);
  if (active) draw();
}

export function getSpinState() {
  return {
    active,
    frame: currentFrame,
    loadedCount: cache.size,
    bundleReady,
    bundleBytesLoaded,
  };
}

function tick() {
  if (!active) return;
  rafId = requestAnimationFrame(tick);
  if (Math.abs(velocity) > 0.01) {
    floatFrame += velocity;
    velocity *= 0.92;
    const next = wrapIdx(floatFrame);
    if (next !== currentFrame) {
      spinDir = velocity >= 0 ? 1 : -1;
      currentFrame = next;
      scheduleLoads(currentFrame);
      draw();
    }
  } else if (idleActive && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    floatFrame += 0.08;
    const next = wrapIdx(floatFrame);
    if (next !== currentFrame) {
      spinDir = 1;
      currentFrame = next;
      scheduleLoads(currentFrame);
      draw();
    }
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
    preloadSpin();
    if (canvas) syncCanvasSize(canvas);
    scheduleLoads(currentFrame);
    draw();
    if (!rafId) tick();
  } else {
    if (rafId) cancelAnimationFrame(rafId);
    rafId = 0;
  }
}

export function initSpin() {
  const canvas = canvasEl();
  if (!canvas) return;
  syncCanvasSize(canvas);

  const mq = window.matchMedia('(max-aspect-ratio: 4/5)');
  orient = mq.matches ? 'p' : 'l';
  mq.addEventListener('change', (e) => {
    const next = e.matches ? 'p' : 'l';
    if (next !== orient) {
      orient = next;
      if (bundleStarted) loadBundle(orient);
    }
  });

  let drag = null;
  canvas.addEventListener('pointerdown', (e) => {
    if (!active) return;
    idleActive = false;
    const cue = document.querySelector('[data-spin-cue]');
    if (cue) cue.style.opacity = '0';
    drag = { id: e.pointerId, x: e.clientX, y: e.clientY, lastX: e.clientX, lastTime: performance.now(), lockedAxis: null };
  });
  canvas.addEventListener('pointermove', (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    const dx = e.clientX - drag.x;
    const dy = e.clientY - drag.y;
    if (!drag.lockedAxis && (Math.abs(dx) > 6 || Math.abs(dy) > 6)) {
      if (e.pointerType === 'touch' && Math.abs(dy) > Math.abs(dx) * 1.15) {
        drag = null; // Never trap vertical mobile scroll!
        return;
      }
      drag.lockedAxis = 'horiz';
      try { canvas.setPointerCapture(e.pointerId); } catch (_) {}
    }
    if (drag.lockedAxis === 'horiz') {
      const step = (e.clientX - drag.lastX) * 0.28;
      drag.lastX = e.clientX;
      drag.lastTime = performance.now();
      spinDir = step >= 0 ? 1 : -1;
      velocity = Math.max(-3.5, Math.min(3.5, step));
      floatFrame += step;
      const next = wrapIdx(floatFrame);
      if (next !== currentFrame) {
        currentFrame = next;
        scheduleLoads(currentFrame);
        draw();
      }
    }
  });
  const endDrag = () => {
    if (drag && performance.now() - drag.lastTime > 85) velocity = 0;
    drag = null;
  };
  canvas.addEventListener('pointerup', endDrag);
  canvas.addEventListener('pointercancel', endDrag);

  // Full keyboard access for exterior 360 spin
  canvas.addEventListener('keydown', (e) => {
    if (!active) return;
    if (e.key === 'ArrowLeft') { e.preventDefault(); idleActive = false; spinDir = -1; setFrame(currentFrame - 2); }
    else if (e.key === 'ArrowRight') { e.preventDefault(); idleActive = false; spinDir = 1; setFrame(currentFrame + 2); }
  });

  window.addEventListener('resize', () => {
    syncCanvasSize(canvas);
    if (active) draw();
  }, { passive: true });
}
