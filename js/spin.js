/**
 * Interactive 120-Frame Exterior 360° Drag-to-Spin Viewer (`js/spin.js`, Task 16).
 * - Bounded parallel loading (max 4 concurrent requests), prioritizing frames nearest to current index.
 * - Draws ONLY the nearest ready frame while others load (never flashes blank!).
 * - Horizontal drag rotates with smooth inertia and wraps cleanly 119 <-> 0.
 * - Vertical touch swipes NEVER trap page scrolling (`touch-action: pan-y`).
 * - Gentle idle rotation stops permanently on first user touch/pointer interaction.
 */
const FRAME_COUNT = 120;
const MAX_INFLIGHT = 4;
const MAX_CACHE = 48;

const wrapEl = () => document.querySelector('[data-spin-wrap]');
const canvasEl = () => document.querySelector('[data-spin-canvas]');

let active = false;
let currentFrame = 0;
let floatFrame = 0;
let velocity = 0;
let idleActive = true;
let rafId = 0;
let orient = 'l';
let hiTier = false;

const cache = new Map();       // idx -> HTMLImageElement (bounded decoded cache <= MAX_CACHE)
const inflight = new Set();    // idx currently loading

function wrapIdx(i) {
  return ((Math.round(i) % FRAME_COUNT) + FRAME_COUNT) % FRAME_COUNT;
}

function circularDist(a, b) {
  const d = Math.abs(wrapIdx(a) - wrapIdx(b));
  return Math.min(d, FRAME_COUNT - d);
}

function evictFarFrames(centerIdx) {
  if (cache.size <= MAX_CACHE) return;
  const entries = [...cache.keys()].sort((a, b) => circularDist(b, centerIdx) - circularDist(a, centerIdx));
  while (cache.size > MAX_CACHE && entries.length) {
    const far = entries.shift();
    if (far % 15 === 0) continue; // Keep the 8 sparse 45° anchors always warm
    cache.delete(far);
  }
}

function frameUrl(idx) {
  const num = String(wrapIdx(idx)).padStart(3, '0');
  const dir = hiTier ? `${orient}-hi` : orient;
  return `assets/spin/${dir}/${num}.webp`;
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

function scheduleLoads(centerIdx) {
  if (!active) return;
  const order = [];
  for (let d = 0; d <= 24; d++) {
    order.push(wrapIdx(centerIdx + d));
    if (d > 0) order.push(wrapIdx(centerIdx - d));
  }
  // Also prefetch sparse 15-frame anchors around full circle so fast drags always have a close frame
  for (let k = 0; k < FRAME_COUNT; k += 15) order.push(k);

  for (const idx of order) {
    if (inflight.size >= MAX_INFLIGHT) break;
    if (cache.has(idx) || inflight.has(idx)) continue;
    inflight.add(idx);
    const img = new Image();
    img.decoding = 'async';
    img.onload = () => {
      inflight.delete(idx);
      cache.set(idx, img);
      evictFarFrames(currentFrame);
      if (active) draw();
      scheduleLoads(currentFrame);
    };
    img.onerror = () => {
      inflight.delete(idx);
    };
    img.src = frameUrl(idx);
  }
}

function draw() {
  const canvas = canvasEl();
  if (!canvas) return;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const w = Math.max(1, Math.round(canvas.clientWidth * dpr));
  const h = Math.max(1, Math.round(canvas.clientHeight * dpr));
  if (canvas.width !== w || canvas.height !== h) {
    canvas.width = w;
    canvas.height = h;
  }
  const ctx = canvas.getContext('2d');
  const img = findNearestReady(currentFrame);
  if (!img) return;

  ctx.fillStyle = '#07080a';
  ctx.fillRect(0, 0, w, h);

  // Preserve full bumper-to-bumper car width on narrow tall phones (< 9:16), full-bleed cover otherwise.
  const imgAspect = img.naturalWidth / img.naturalHeight;
  const vpAspect = w / h;
  const fitWidth = w < h && vpAspect < imgAspect;
  const scale = fitWidth
    ? Math.min(w / img.naturalWidth, h / img.naturalHeight)
    : Math.max(w / img.naturalWidth, h / img.naturalHeight);
  const dw = img.naturalWidth * scale;
  const dh = img.naturalHeight * scale;
  const dx = (w - dw) * 0.5;
  const dy = (h - dh) * 0.5;
  ctx.drawImage(img, dx, dy, dw, dh);

  if (fitWidth && dy > 1) {
    const feather = Math.max(24, dh * 0.11);
    const gTop = ctx.createLinearGradient(0, dy, 0, dy + feather);
    gTop.addColorStop(0, '#07080a');
    gTop.addColorStop(1, 'rgba(7,8,10,0)');
    ctx.fillStyle = gTop;
    ctx.fillRect(0, dy - 2, w, feather + 2);

    const gBot = ctx.createLinearGradient(0, dy + dh - feather, 0, dy + dh);
    gBot.addColorStop(0, 'rgba(7,8,10,0)');
    gBot.addColorStop(1, '#07080a');
    ctx.fillStyle = gBot;
    ctx.fillRect(0, dy + dh - feather, w, feather + 2);
  }
}

export function setFrame(i) {
  currentFrame = wrapIdx(i);
  floatFrame = currentFrame;
  scheduleLoads(currentFrame);
  if (active) draw();
}

export function getSpinState() {
  return { active, frame: currentFrame, loadedCount: cache.size };
}

function tick() {
  if (!active) return;
  rafId = requestAnimationFrame(tick);
  if (Math.abs(velocity) > 0.01) {
    floatFrame += velocity;
    velocity *= 0.92;
    const next = wrapIdx(floatFrame);
    if (next !== currentFrame) {
      currentFrame = next;
      scheduleLoads(currentFrame);
      draw();
    }
  } else if (idleActive && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    floatFrame += 0.08;
    const next = wrapIdx(floatFrame);
    if (next !== currentFrame) {
      currentFrame = next;
      scheduleLoads(currentFrame);
      draw();
    }
  }
}

export function showSpin(on) {
  const wrap = wrapEl();
  active = Boolean(on);
  if (wrap) {
    wrap.hidden = !active;
    wrap.setAttribute('aria-hidden', active ? 'false' : 'true');
  }
  if (active) {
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
  const mq = window.matchMedia('(max-aspect-ratio: 4/5)');
  orient = mq.matches ? 'p' : 'l';
  mq.addEventListener('change', (e) => {
    const next = e.matches ? 'p' : 'l';
    if (next !== orient) {
      orient = next;
      cache.clear();
      inflight.clear();
      scheduleLoads(currentFrame);
    }
  });

  let drag = null;
  canvas.addEventListener('pointerdown', (e) => {
    if (!active) return;
    idleActive = false;
    const cue = document.querySelector('[data-spin-cue]');
    if (cue) cue.style.opacity = '0';
    drag = { id: e.pointerId, x: e.clientX, y: e.clientY, lastX: e.clientX, lockedAxis: null };
  });
  canvas.addEventListener('pointermove', (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    const dx = e.clientX - drag.x;
    const dy = e.clientY - drag.y;
    if (!drag.lockedAxis && (Math.abs(dx) > 6 || Math.abs(dy) > 6)) {
      if (e.pointerType === 'touch' && Math.abs(dy) > Math.abs(dx) * 1.15) {
        drag = null; // Never trap vertical mobile swipe!
        return;
      }
      drag.lockedAxis = 'horiz';
      try { canvas.setPointerCapture(e.pointerId); } catch (_) {}
    }
    if (drag.lockedAxis === 'horiz') {
      const step = (e.clientX - drag.lastX) * 0.28;
      drag.lastX = e.clientX;
      velocity = step;
      floatFrame += step;
      const next = wrapIdx(floatFrame);
      if (next !== currentFrame) {
        currentFrame = next;
        scheduleLoads(currentFrame);
        draw();
      }
    }
  });
  const endDrag = () => { drag = null; };
  canvas.addEventListener('pointerup', endDrag);
  canvas.addEventListener('pointercancel', endDrag);

  // Full keyboard access for exterior 360 spin
  canvas.addEventListener('keydown', (e) => {
    if (!active) return;
    if (e.key === 'ArrowLeft') { e.preventDefault(); idleActive = false; setFrame(currentFrame - 2); }
    else if (e.key === 'ArrowRight') { e.preventDefault(); idleActive = false; setFrame(currentFrame + 2); }
  });

  // Enable hi-tier WebP automatically when timeline.json advertises two spin tiers on desktop hi-DPR
  fetch('assets/film/timeline.json').then((r) => (r.ok ? r.json() : null)).then((tl) => {
    if (tl && tl.spin_tiers && (window.devicePixelRatio || 1) >= 1.5 && window.innerWidth >= 1400) {
      hiTier = true;
    }
  }).catch(() => {});

  window.addEventListener('resize', () => { if (active) draw(); });
}
