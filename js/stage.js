/**
 * Single source of truth for scroll progress -> stage state mapping (Plan §1 & Task 6).
 * Every beat, scroll range, active mode, and film identifier is defined exclusively here.
 */
export const BEATS = Object.freeze([
  Object.freeze({ beat: 'S0', start: 0.00, end: 0.08, mode: 'film', film: 'A', label: 'Arrival' }),
  Object.freeze({ beat: 'S1', start: 0.08, end: 0.26, mode: 'film', film: 'A', label: 'Approach' }),
  Object.freeze({ beat: 'S2', start: 0.26, end: 0.38, mode: 'film', film: 'A', label: 'Door' }),
  Object.freeze({ beat: 'S3', start: 0.38, end: 0.50, mode: 'film', film: 'A', label: 'Step In' }),
  Object.freeze({ beat: 'C',  start: 0.50, end: 0.62, mode: 'pano', film: null, label: 'Cabin' }),
  Object.freeze({ beat: 'S4', start: 0.62, end: 0.74, mode: 'film', film: 'A', label: 'Step Out' }),
  Object.freeze({ beat: 'S5', start: 0.74, end: 0.86, mode: 'film', film: 'B', label: 'Walk-Around' }),
  Object.freeze({ beat: 'SP', start: 0.86, end: 1.00, mode: 'spin', film: null, label: '360 Spin' }),
]);

export const REST_STOPS = Object.freeze({
  R1_IN:  0.26,
  R2:     0.38,
  CABIN:  0.56,
  R1_OUT: 0.74,
  SPIN:   0.90,
});

export function clamp01(value) {
  const n = Number(value);
  if (!Number.isFinite(n) || n <= 0) return 0;
  if (n >= 1) return 1;
  return n;
}

/**
 * Map normalized scroll progress p in [0, 1] -> { beat, mode, film, local, p }.
 * `local` rises smoothly from 0 to 1 inside every beat (film.js maps rising local in S4
 * to falling Film A time across S3 -> S2 so the car door closes cleanly in reverse).
 */
export function getStage(rawP) {
  const p = clamp01(rawP);
  for (let i = 0; i < BEATS.length; i++) {
    const b = BEATS[i];
    const isLast = i === BEATS.length - 1;
    if ((p >= b.start && p < b.end) || (isLast && p >= b.start && p <= b.end)) {
      const span = b.end - b.start;
      const local = span > 0 ? clamp01((p - b.start) / span) : 0;
      return { beat: b.beat, mode: b.mode, film: b.film, local, p };
    }
  }
  const last = BEATS[BEATS.length - 1];
  return { beat: last.beat, mode: last.mode, film: last.film, local: 1, p: 1 };
}
