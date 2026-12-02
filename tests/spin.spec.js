/** Infinite 360° Scroll-Loop Exterior Spin Viewer Playwright tests. */
import { test, expect } from '../../../node_modules/@playwright/test/index.mjs';

test('default mode locks 360° exterior, streams 1 binary bundle (0 mp4 / 0 loose webp), and loops infinitely', async ({ page }, testInfo) => {
  const mp4Requests = [];
  const looseWebpRequests = [];
  const binRequests = [];
  const errors = [];

  page.on('pageerror', (err) => errors.push(err.message));
  page.on('console', (msg) => { if (msg.type() === 'error') errors.push(msg.text()); });
  page.on('request', (req) => {
    const u = req.url();
    if (u.includes('.mp4')) mp4Requests.push(u);
    if (u.includes('.webp')) looseWebpRequests.push(u);
    if (u.includes('.bin')) binRequests.push(u);
  });

  await page.goto('./');
  await page.waitForFunction(() => window.__LKS && window.__LKS.getSpinState().firstPainted === true, { timeout: 20_000 });

  const initial = await page.evaluate(() => ({
    mode: window.__LKS.getMode(),
    spin: window.__LKS.getSpinState(),
    scrollY: window.scrollY,
  }));
  expect(initial.mode).toBe('spin');
  expect(initial.spin.active).toBe(true);
  expect(initial.scrollY).toBe(0);
  expect(mp4Requests).toEqual([]);
  expect(looseWebpRequests).toEqual([]);
  expect(binRequests.length).toBe(1);

  const isPortrait = await page.evaluate(() => window.matchMedia('(max-aspect-ratio: 4/5)').matches);
  expect(binRequests[0]).toContain(isPortrait ? 'spin-p.bin' : 'spin-l.bin');

  const isDesktop = testInfo.project.name === 'chromium-desktop';
  if (isDesktop) {
    // Desktop: continuous mouse wheel scrolling orbits full 360°+ infinitely while staying locked at scrollY=0
    await page.mouse.move(400, 360);
    for (let i = 0; i < 24; i++) {
      await page.mouse.wheel(0, 120);
      await page.waitForTimeout(16);
    }
    await page.waitForTimeout(350);
  } else {
    // Mobile: repeated vertical thumb swipes (scroll gesture) orbit full 360°+ infinitely while staying locked
    const box = await page.locator('[data-spin-canvas]').boundingBox();
    for (let s = 0; s < 3; s++) {
      await page.mouse.move(box.x + box.width * 0.5, box.y + box.height * 0.58);
      await page.mouse.down();
      await page.mouse.move(box.x + box.width * 0.5, box.y + box.height * 0.14, { steps: 10 });
      await page.mouse.up();
      await page.waitForTimeout(180);
    }
    await page.waitForTimeout(350);
  }

  const afterForward = await page.evaluate(() => ({
    mode: window.__LKS.getMode(),
    spin: window.__LKS.getSpinState(),
    scrollY: window.scrollY,
  }));
  expect(afterForward.mode).toBe('spin');
  expect(afterForward.scrollY).toBe(0);
  expect(afterForward.spin.targetFrame - initial.spin.targetFrame).toBeGreaterThan(120);
  expect(afterForward.spin.loopsCompleted).toBeGreaterThanOrEqual(1);
  expect(afterForward.spin.frame).toBeGreaterThanOrEqual(0);
  expect(afterForward.spin.frame).toBeLessThan(120);

  // Reverse direction wraps seamlessly backward too
  const targetBeforeRev = afterForward.spin.targetFrame;
  if (isDesktop) {
    for (let i = 0; i < 8; i++) {
      await page.mouse.wheel(0, -120);
      await page.waitForTimeout(16);
    }
  } else {
    const box = await page.locator('[data-spin-canvas]').boundingBox();
    await page.mouse.move(box.x + box.width * 0.5, box.y + box.height * 0.22);
    await page.mouse.down();
    await page.mouse.move(box.x + box.width * 0.5, box.y + box.height * 0.58, { steps: 10 });
    await page.mouse.up();
  }
  await page.waitForTimeout(220);
  const afterReverse = await page.evaluate(() => window.__LKS.getSpinState());
  expect(afterReverse.targetFrame).toBeLessThan(targetBeforeRev - 25);
  expect(errors).toEqual([]);
});

test('both horizontal drag and vertical swipe orbit the 360° exterior cleanly', async ({ page }) => {
  await page.goto('./');
  await page.waitForFunction(() => window.__LKS && window.__LKS.getSpinState().firstPainted === true, { timeout: 20_000 });

  const canvas = page.locator('[data-spin-canvas]');
  const box = await canvas.boundingBox();
  const s0 = await page.evaluate(() => window.__LKS.getSpinState());

  // Horizontal drag
  await page.mouse.move(box.x + box.width * 0.5, box.y + box.height * 0.45);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width * 0.2, box.y + box.height * 0.45, { steps: 10 });
  await page.mouse.up();
  await page.waitForTimeout(220);
  const s1 = await page.evaluate(() => window.__LKS.getSpinState());
  expect(Math.abs(s1.targetFrame - s0.targetFrame)).toBeGreaterThan(8);

  // Vertical swipe (simulating thumb scroll up on iPhone)
  await page.mouse.move(box.x + box.width * 0.5, box.y + box.height * 0.55);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width * 0.5, box.y + box.height * 0.25, { steps: 10 });
  await page.mouse.up();
  await page.waitForTimeout(220);
  const s2 = await page.evaluate(() => window.__LKS.getSpinState());
  expect(s2.targetFrame).toBeGreaterThan(s1.targetFrame + 8);
});
