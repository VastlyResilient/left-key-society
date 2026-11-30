import test from 'node:test';
import assert from 'node:assert/strict';
import { BEATS, getStage } from '../js/stage.js';

test('scroll zero is the arrival, on film A', () => {
  const s = getStage(0);
  assert.equal(s.beat, 'S0');
  assert.equal(s.mode, 'film');
  assert.equal(s.film, 'A');
  assert.equal(s.local, 0);
});

test('approach beat spans 0.08 to 0.26 on film A', () => {
  const s = getStage(0.17);
  assert.equal(s.beat, 'S1');
  assert.equal(s.mode, 'film');
  assert.equal(s.film, 'A');
  assert.ok(s.local > 0.4 && s.local < 0.6);
});

test('door open beat spans 0.26 to 0.38 on film A', () => {
  const s = getStage(0.32);
  assert.equal(s.beat, 'S2');
  assert.equal(s.mode, 'film');
  assert.equal(s.film, 'A');
});

test('step in beat spans 0.38 to 0.50 on film A', () => {
  const s = getStage(0.44);
  assert.equal(s.beat, 'S3');
  assert.equal(s.mode, 'film');
  assert.equal(s.film, 'A');
});

test('cabin plateau switches to the panorama', () => {
  const s = getStage(0.56);
  assert.equal(s.beat, 'C');
  assert.equal(s.mode, 'pano');
  assert.equal(s.film, null);
});

test('step out runs film A backwards', () => {
  const a = getStage(0.63);
  const b = getStage(0.73);
  assert.equal(a.beat, 'S4');
  assert.equal(a.mode, 'film');
  assert.equal(a.film, 'A');
  assert.equal(b.beat, 'S4');
  assert.equal(b.film, 'A');
  assert.ok(a.local < b.local);
});

test('walk-around is film B', () => {
  const s = getStage(0.80);
  assert.equal(s.beat, 'S5');
  assert.equal(s.mode, 'film');
  assert.equal(s.film, 'B');
});

test('spin plateau', () => {
  const s = getStage(0.95);
  assert.equal(s.beat, 'SP');
  assert.equal(s.mode, 'spin');
  assert.equal(s.film, null);
});

test('out-of-range input is clamped', () => {
  assert.equal(getStage(-1).beat, 'S0');
  assert.equal(getStage(-1).local, 0);
  assert.equal(getStage(2).beat, 'SP');
  assert.equal(getStage(2).local, 1);
});

test('BEATS covers [0, 1] continuously without gaps', () => {
  assert.equal(BEATS[0].start, 0);
  assert.equal(BEATS[BEATS.length - 1].end, 1);
  for (let i = 1; i < BEATS.length; i++) {
    assert.equal(BEATS[i].start, BEATS[i - 1].end);
  }
});
