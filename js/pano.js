/**
 * Interactive 360° Cabin Panorama Viewer (`js/pano.js`).
 * - Authentic Porsche 911 cockpit perspective: 70° desktop / 60° portrait FOV (zero wide-angle dash stretch).
 * - Locked 100dvh cabin mode: full 2D mouse/touch drag (horizontal + vertical) AND wheel-to-yaw panning.
 * - Native WebGL equirectangular shader with cached uniform locations & zero bare imports.
 */
export const ENTRY = Object.freeze({
  yaw: 0.0,
  pitch: -9.0,
  fovL: 70.0,
  fovP: 60.0,
});

export const VIEWS = Object.freeze({
  dash:      { yaw: 0.0,    pitch: -9.0 },
  driver:    { yaw: -46.0,  pitch: -9.0 },
  passenger: { yaw: 46.0,   pitch: -9.0 },
  rear:      { yaw: 180.0,  pitch: -7.0 },
  console:   { yaw: 0.0,    pitch: -22.0 },
});

const wrapEl = () => document.querySelector('[data-pano-wrap]');
const canvasEl = () => document.querySelector('[data-pano-canvas]');

let active = false;
let yaw = ENTRY.yaw;
let pitch = ENTRY.pitch;
let targetYaw = ENTRY.yaw;
let targetPitch = ENTRY.pitch;
let velYaw = 0;
let velPitch = 0;
let rafId = 0;
let panoImg = null;
let texUploaded = false;
let gl = null;
let glTex = null;
let glProg = null;
let uLocs = null;
let use2DFallback = false;
let cachedW = 0;
let cachedH = 0;
let hasInteracted = false;

const VS_SRC = `
attribute vec2 a_pos;
varying vec2 v_uv;
void main() {
  v_uv = a_pos * 0.5 + 0.5;
  gl_Position = vec4(a_pos, 0.0, 1.0);
}`;

const FS_SRC = `
precision highp float;
varying vec2 v_uv;
uniform sampler2D u_tex;
uniform float u_yaw;
uniform float u_pitch;
uniform float u_fov;
uniform float u_aspect;
const float PI = 3.14159265359;
void main() {
  float halfW = tan(radians(u_fov) * 0.5);
  float halfH = halfW / max(u_aspect, 0.2);
  vec2 ndc = v_uv * 2.0 - 1.0;
  vec3 dir = normalize(vec3(ndc.x * halfW, ndc.y * halfH, 1.0));
  float cp = cos(radians(u_pitch)), sp = sin(radians(u_pitch));
  dir = vec3(dir.x, dir.y * cp + dir.z * sp, -dir.y * sp + dir.z * cp);
  float cy = cos(radians(u_yaw)), sy = sin(radians(u_yaw));
  dir = vec3(dir.x * cy + dir.z * sy, dir.y, -dir.x * sy + dir.z * cy);
  float lon = atan(dir.x, dir.z);
  float lat = asin(clamp(dir.y, -1.0, 1.0));
  vec2 eqUv = vec2(0.5 + lon / (2.0 * PI), 0.5 - lat / PI);
  gl_FragColor = texture2D(u_tex, eqUv);
}`;

function initWebGL(canvas) {
  gl = canvas.getContext('webgl', { antialias: true, alpha: false, powerPreference: 'high-performance' });
  if (!gl) {
    use2DFallback = true;
    return;
  }
  const compile = (type, src) => {
    const s = gl.createShader(type);
    gl.shaderSource(s, src);
    gl.compileShader(s);
    return s;
  };
  glProg = gl.createProgram();
  gl.attachShader(glProg, compile(gl.VERTEX_SHADER, VS_SRC));
  gl.attachShader(glProg, compile(gl.FRAGMENT_SHADER, FS_SRC));
  gl.linkProgram(glProg);
  gl.useProgram(glProg);

  uLocs = {
    yaw: gl.getUniformLocation(glProg, 'u_yaw'),
    pitch: gl.getUniformLocation(glProg, 'u_pitch'),
    fov: gl.getUniformLocation(glProg, 'u_fov'),
    aspect: gl.getUniformLocation(glProg, 'u_aspect'),
  };

  const buf = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  const loc = gl.getAttribLocation(glProg, 'a_pos');
  gl.enableVertexAttribArray(loc);
  gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);

  glTex = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, glTex);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([10, 14, 22, 255]));
}

function uploadTexture(img) {
  if (!gl || !glTex) return;
  gl.bindTexture(gl.TEXTURE_2D, glTex);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
  texUploaded = true;
}

function syncCanvasSize(canvas) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const w = Math.max(1, Math.round((canvas.clientWidth || window.innerWidth) * dpr));
  const h = Math.max(1, Math.round((canvas.clientHeight || window.innerHeight) * dpr));
  if (canvas.width !== w || canvas.height !== h) {
    canvas.width = w;
    canvas.height = h;
  }
  cachedW = w;
  cachedH = h;
}

function draw() {
  const canvas = canvasEl();
  if (!canvas) return;
  if (!cachedW || !cachedH) syncCanvasSize(canvas);
  const w = cachedW;
  const h = cachedH;
  const aspect = w / Math.max(h, 1);
  const fov = aspect < 0.85 ? ENTRY.fovP : ENTRY.fovL;

  if (use2DFallback || !gl) {
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = '#090d14';
    ctx.fillRect(0, 0, w, h);
    if (panoImg && panoImg.complete && panoImg.naturalWidth > 0) {
      const uCenter = (((yaw / 360) % 1) + 1) % 1;
      const sx = uCenter * panoImg.naturalWidth;
      const sliceW = Math.max(64, panoImg.naturalWidth * (fov / 360));
      const x0 = sx - sliceW * 0.5;
      ctx.drawImage(panoImg, ((x0 % panoImg.naturalWidth) + panoImg.naturalWidth) % panoImg.naturalWidth, 0, sliceW, panoImg.naturalHeight, 0, 0, w, h);
    }
    return;
  }

  gl.viewport(0, 0, w, h);
  gl.useProgram(glProg);
  gl.uniform1f(uLocs.yaw, yaw);
  gl.uniform1f(uLocs.pitch, pitch);
  gl.uniform1f(uLocs.fov, fov);
  gl.uniform1f(uLocs.aspect, aspect);
  gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
}

function clampPitchForViewport(pDeg) {
  const w = Math.max(1, cachedW || window.innerWidth);
  const h = Math.max(1, cachedH || window.innerHeight);
  const aspect = w / h;
  const hFov = aspect < 0.85 ? ENTRY.fovP : ENTRY.fovL;
  const vFovDeg = (2 * Math.atan(Math.tan((hFov * Math.PI) / 360) / Math.max(aspect, 0.35)) * 180) / Math.PI;
  const halfV = vFovDeg * 0.5;
  const maxP = Math.max(8, Math.min(36, 60 - halfV));
  const minP = Math.min(-12, Math.max(-36, -(64 - halfV)));
  return Math.max(minP, Math.min(maxP, Number(pDeg) || 0));
}

function markInteracted() {
  if (hasInteracted) return;
  hasInteracted = true;
  const cue = document.querySelector('[data-cabin-cue]');
  if (cue) cue.classList.add('is-faded');
}

function tick() {
  if (!active) return;
  rafId = requestAnimationFrame(tick);

  if (Math.abs(velYaw) > 0.015 || Math.abs(velPitch) > 0.015) {
    targetYaw += velYaw;
    targetPitch = clampPitchForViewport(targetPitch + velPitch);
    velYaw *= 0.90;
    velPitch *= 0.88;
  }

  let dy = targetYaw - yaw;
  while (dy > 180) dy -= 360;
  while (dy < -180) dy += 360;
  yaw += dy * 0.16;
  pitch += (targetPitch - pitch) * 0.16;
  draw();
}

export function lookAt(yawDeg, pitchDeg) {
  velYaw = 0;
  velPitch = 0;
  targetYaw = Number(yawDeg) || 0;
  targetPitch = clampPitchForViewport(pitchDeg);
  if (active) draw();
}

export function easeToEntry() {
  lookAt(ENTRY.yaw, ENTRY.pitch);
}

let panoStarted = false;
let pendingPanoSrc = 'assets/pano/equirect.jpg?v=20261202a';

export function preloadPano() {
  if (panoStarted) return;
  panoStarted = true;
  panoImg = new Image();
  panoImg.crossOrigin = 'anonymous';
  panoImg.onload = () => {
    uploadTexture(panoImg);
    if (active) draw();
  };
  panoImg.src = pendingPanoSrc;
}

export function showPano(on) {
  const wrap = wrapEl();
  const canvas = canvasEl();
  active = Boolean(on);
  if (wrap) {
    wrap.hidden = !active;
    wrap.setAttribute('aria-hidden', active ? 'false' : 'true');
  }
  if (active) {
    preloadPano();
    if (canvas) syncCanvasSize(canvas);
    draw();
    if (!rafId) tick();
  } else {
    if (rafId) cancelAnimationFrame(rafId);
    rafId = 0;
    velYaw = 0;
    velPitch = 0;
    targetYaw = ENTRY.yaw;
    targetPitch = ENTRY.pitch;
  }
}

export function getPanoState() {
  const aspect = (cachedW || window.innerWidth) / Math.max(cachedH || window.innerHeight, 1);
  return {
    active,
    yaw,
    pitch,
    targetYaw,
    targetPitch,
    fov: aspect < 0.85 ? ENTRY.fovP : ENTRY.fovL,
    texUploaded,
  };
}

export function initPano(panoSrc = 'assets/pano/equirect.jpg?v=20261202a') {
  const canvas = canvasEl();
  if (!canvas) return;
  pendingPanoSrc = panoSrc;
  initWebGL(canvas);
  syncCanvasSize(canvas);

  // Full 2D drag (horizontal + vertical) inside locked cabin mode
  let drag = null;
  canvas.addEventListener('pointerdown', (e) => {
    if (!active) return;
    if (e.target && e.target.closest && e.target.closest('button, a')) return;
    markInteracted();
    velYaw = 0;
    velPitch = 0;
    drag = { id: e.pointerId, lastX: e.clientX, lastY: e.clientY };
    try { canvas.setPointerCapture(e.pointerId); } catch (_) {}
  });
  canvas.addEventListener('pointermove', (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    const dx = e.clientX - drag.lastX;
    const dy = e.clientY - drag.lastY;
    drag.lastX = e.clientX;
    drag.lastY = e.clientY;
    const dYaw = -dx * 0.22;
    const dPitch = dy * 0.16;
    targetYaw += dYaw;
    targetPitch = clampPitchForViewport(targetPitch + dPitch);
    velYaw = dYaw * 0.55;
    velPitch = dPitch * 0.45;
  });
  const endDrag = (e) => {
    if (!drag || (e && e.pointerId !== drag.id)) return;
    drag = null;
  };
  canvas.addEventListener('pointerup', endDrag);
  canvas.addEventListener('pointercancel', endDrag);
  canvas.addEventListener('touchmove', (e) => {
    if (!active) return;
    if (e.target && e.target.closest && e.target.closest('button, a')) return;
    if (e.cancelable) e.preventDefault();
  }, { passive: false });

  // Wheel / trackpad smoothly pans around the cabin 360° (stays locked in cabin mode)
  window.addEventListener('wheel', (e) => {
    if (!active) return;
    e.preventDefault();
    markInteracted();
    const mult = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? 320 : 1;
    const dx = e.deltaX * mult;
    const dy = e.deltaY * mult;
    const dom = Math.abs(dx) > Math.abs(dy) ? dx : dy;
    const clamped = Math.max(-180, Math.min(180, dom));
    targetYaw += clamped * 0.14;
  }, { passive: false });

  // Keyboard navigation while cabin is active
  window.addEventListener('keydown', (e) => {
    if (!active) return;
    if (e.target && /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) return;
    if (e.key === 'ArrowLeft') { e.preventDefault(); markInteracted(); targetYaw -= 14; }
    else if (e.key === 'ArrowRight') { e.preventDefault(); markInteracted(); targetYaw += 14; }
    else if (e.key === 'ArrowUp') { e.preventDefault(); markInteracted(); targetPitch = clampPitchForViewport(targetPitch + 7); }
    else if (e.key === 'ArrowDown') { e.preventDefault(); markInteracted(); targetPitch = clampPitchForViewport(targetPitch - 7); }
  });

  // Wire the 5 filmstrip preset viewpoint buttons
  document.querySelectorAll('[data-pano-view]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const key = btn.dataset.panoView;
      const v = VIEWS[key];
      if (!v) return;
      markInteracted();
      lookAt(v.yaw, v.pitch);
      document.querySelectorAll('[data-pano-view]').forEach((b) => {
        const on = b === btn;
        b.classList.toggle('is-active', on);
        b.setAttribute('aria-selected', on ? 'true' : 'false');
      });
    });
  });

  window.addEventListener('resize', () => {
    syncCanvasSize(canvas);
    if (active) draw();
  }, { passive: true });
}
