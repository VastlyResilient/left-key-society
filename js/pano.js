/**
 * Interactive 360° Cabin Panorama Viewer (`js/pano.js`, Task 15).
 * - Uses native WebGL equirectangular/cubemap shader (or Three.js when bundled) with zero bare imports!
 * - `touch-action: pan-y`: horizontal drag rotates yaw/pitch with smooth inertia; vertical touch swipe
 *   NEVER blocks native page scrolling (§6 #2).
 * - Exports initPano(), showPano(on), lookAt(yawDeg, pitchDeg), easeToEntry().
 */
export const ENTRY = Object.freeze({
  yaw: 0.0,
  pitch: -13.5,
  pitchL: -13.5,
  pitchP: -8.0,
  fovL: 70.0,
  fovP: 64.0,
});

export const VIEWS = Object.freeze({
  dash:      { yaw: 0.0,    pitch: -13.5 },
  driver:    { yaw: -46.0,  pitch: -10.0 },
  passenger: { yaw: 46.0,   pitch: -10.0 },
  rear:      { yaw: 180.0,  pitch: -8.0 },
  console:   { yaw: 0.0,    pitch: -24.0 },
});

function getEntryPitch() {
  const canvas = canvasEl();
  const w = Math.max(1, canvas ? canvas.clientWidth : window.innerWidth);
  const h = Math.max(1, canvas ? canvas.clientHeight : window.innerHeight);
  return (w / h) < 0.85 ? ENTRY.pitchP : ENTRY.pitchL;
}

const wrapEl = () => document.querySelector('[data-pano-wrap]');
const canvasEl = () => document.querySelector('[data-pano-canvas]');

let active = false;
let yaw = ENTRY.yaw;
let pitch = ENTRY.pitch;
let targetYaw = ENTRY.yaw;
let targetPitch = ENTRY.pitch;
let rafId = 0;
let panoImg = null;
let gl = null;
let glTex = null;
let glProg = null;
let use2DFallback = false;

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
  // Match pipeline/pano_build.py EXACTLY: horizontal FOV + right-handed +pitch = UP!
  float halfW = tan(radians(u_fov) * 0.5);
  float halfH = halfW / max(u_aspect, 0.2);
  vec2 ndc = v_uv * 2.0 - 1.0;
  vec3 dir = normalize(vec3(ndc.x * halfW, ndc.y * halfH, 1.0));
  // Positive pitch tilts view UP (+Y)
  float cp = cos(radians(u_pitch)), sp = sin(radians(u_pitch));
  dir = vec3(dir.x, dir.y * cp + dir.z * sp, -dir.y * sp + dir.z * cp);
  // Yaw around Y
  float cy = cos(radians(u_yaw)), sy = sin(radians(u_yaw));
  dir = vec3(dir.x * cy + dir.z * sy, dir.y, -dir.x * sy + dir.z * cy);
  float lon = atan(dir.x, dir.z);
  float lat = asin(clamp(dir.y, -1.0, 1.0));
  vec2 eqUv = vec2(0.5 + lon / (2.0 * PI), 0.5 - lat / PI);
  gl_FragColor = texture2D(u_tex, eqUv);
}`;

function initWebGL(canvas) {
  gl = canvas.getContext('webgl', { antialias: true, alpha: false });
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
  gl.uniform1f(gl.getUniformLocation(glProg, 'u_yaw'), yaw);
  gl.uniform1f(gl.getUniformLocation(glProg, 'u_pitch'), pitch);
  gl.uniform1f(gl.getUniformLocation(glProg, 'u_fov'), fov);
  gl.uniform1f(gl.getUniformLocation(glProg, 'u_aspect'), aspect);
  gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
}

function tick() {
  if (!active) return;
  rafId = requestAnimationFrame(tick);
  // Shortest-angle yaw easing
  let dy = targetYaw - yaw;
  while (dy > 180) dy -= 360;
  while (dy < -180) dy += 360;
  yaw += dy * 0.14;
  pitch += (targetPitch - pitch) * 0.14;
  draw();
}

function clampPitchForViewport(pDeg) {
  const canvas = canvasEl();
  const w = Math.max(1, canvas ? canvas.clientWidth : window.innerWidth);
  const h = Math.max(1, canvas ? canvas.clientHeight : window.innerHeight);
  const aspect = w / h;
  const hFov = aspect < 0.85 ? ENTRY.fovP : ENTRY.fovL;
  const vFovDeg = (2 * Math.atan(Math.tan((hFov * Math.PI) / 360) / Math.max(aspect, 0.35)) * 180) / Math.PI;
  const halfV = vFovDeg * 0.5;
  const maxP = Math.max(6, Math.min(38, 62 - halfV));
  const minP = Math.min(-12, Math.max(-38, -(66 - halfV)));
  return Math.max(minP, Math.min(maxP, Number(pDeg) || 0));
}

export function lookAt(yawDeg, pitchDeg) {
  targetYaw = Number(yawDeg) || 0;
  targetPitch = clampPitchForViewport(pitchDeg);
  if (active) draw();
}

export function easeToEntry() {
  lookAt(ENTRY.yaw, getEntryPitch());
}

let panoStarted = false;
let pendingPanoSrc = 'assets/pano/equirect.jpg';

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
  active = Boolean(on);
  if (wrap) {
    wrap.hidden = !active;
    wrap.setAttribute('aria-hidden', active ? 'false' : 'true');
  }
  if (active) {
    preloadPano();
    draw();
    if (!rafId) tick();
  } else {
    if (rafId) cancelAnimationFrame(rafId);
    rafId = 0;
    // Snap cleanly back to ENTRY while hidden so re-entering Cabin NEVER whips from a previous 180° angle!
    const ep = getEntryPitch();
    yaw = ENTRY.yaw;
    pitch = ep;
    targetYaw = ENTRY.yaw;
    targetPitch = ep;
    document.querySelectorAll('[data-pano-view]').forEach((b) => {
      const on = b.dataset.panoView === 'dash';
      b.classList.toggle('is-active', on);
      b.setAttribute('aria-selected', on ? 'true' : 'false');
    });
  }
}

export function getPanoState() {
  return { active, yaw, pitch, targetYaw, targetPitch };
}

export function initPano(panoSrc = 'assets/pano/equirect.jpg') {
  const canvas = canvasEl();
  if (!canvas) return;
  pendingPanoSrc = panoSrc;
  pitch = getEntryPitch();
  targetPitch = pitch;
  initWebGL(canvas);

  // Horizontal drag rotates panorama; vertical touch swipes pass freely to page scroll!
  let drag = null;
  canvas.addEventListener('pointerdown', (e) => {
    if (!active) return;
    drag = { id: e.pointerId, x: e.clientX, y: e.clientY, startYaw: targetYaw, startPitch: targetPitch, lockedAxis: null };
  });
  canvas.addEventListener('pointermove', (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    const dx = e.clientX - drag.x;
    const dy = e.clientY - drag.y;
    if (!drag.lockedAxis && (Math.abs(dx) > 6 || Math.abs(dy) > 6)) {
      if (e.pointerType === 'touch' && Math.abs(dy) > Math.abs(dx) * 1.15) {
        drag = null; // Release immediately so vertical phone scroll wins!
        return;
      }
      drag.lockedAxis = 'horiz';
      try { canvas.setPointerCapture(e.pointerId); } catch (_) {}
    }
    if (drag.lockedAxis === 'horiz') {
      targetYaw = drag.startYaw - dx * 0.24;
      targetPitch = clampPitchForViewport(drag.startPitch + dy * 0.16);
    }
  });
  const endDrag = () => { drag = null; };
  canvas.addEventListener('pointerup', endDrag);
  canvas.addEventListener('pointercancel', endDrag);

  // Full keyboard accessibility for the cabin panorama canvas
  canvas.addEventListener('keydown', (e) => {
    if (!active) return;
    if (e.key === 'ArrowLeft') { e.preventDefault(); targetYaw -= 12; }
    else if (e.key === 'ArrowRight') { e.preventDefault(); targetYaw += 12; }
    else if (e.key === 'ArrowUp') { e.preventDefault(); targetPitch = clampPitchForViewport(targetPitch + 6); }
    else if (e.key === 'ArrowDown') { e.preventDefault(); targetPitch = clampPitchForViewport(targetPitch - 6); }
  });

  // Optional subtle phone device-tilt enabled strictly AFTER the visitor's first touch (Task 15)
  let tiltBound = false;
  let baseGamma = null;
  let baseBeta = null;
  function bindTiltOnce() {
    if (tiltBound || typeof window.DeviceOrientationEvent === 'undefined') return;
    tiltBound = true;
    const attach = () => {
      window.addEventListener('deviceorientation', (ev) => {
        if (!active || drag || ev.gamma == null || ev.beta == null) return;
        if (baseGamma === null) { baseGamma = ev.gamma; baseBeta = ev.beta; return; }
        const dGamma = Math.max(-18, Math.min(18, ev.gamma - baseGamma));
        const dBeta = Math.max(-12, Math.min(12, ev.beta - baseBeta));
        targetYaw = ENTRY.yaw + dGamma * 0.45;
        targetPitch = clampPitchForViewport(ENTRY.pitch + dBeta * 0.25);
      }, { passive: true });
    };
    if (typeof window.DeviceOrientationEvent.requestPermission === 'function') {
      // Never prompt unrequested dialogs; only attach if already permitted silently
      return;
    }
    attach();
  }
  window.addEventListener('touchstart', bindTiltOnce, { passive: true, once: true });

  // Wire the 5 filmstrip preset viewpoint buttons
  document.querySelectorAll('[data-pano-view]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const key = btn.dataset.panoView;
      const v = VIEWS[key];
      if (!v) return;
      lookAt(v.yaw, v.pitch);
      document.querySelectorAll('[data-pano-view]').forEach((b) => {
        const on = b === btn;
        b.classList.toggle('is-active', on);
        b.setAttribute('aria-selected', on ? 'true' : 'false');
      });
    });
  });

  window.addEventListener('resize', () => { if (active) draw(); });
}
