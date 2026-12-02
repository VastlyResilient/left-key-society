/** Task 16 — 120-Frame Exterior 360° Spin Viewer Playwright tests. */
import { test, expect } from '../../../node_modules/@playwright/test/index.mjs';

async function scrollToP(page, p) {
  await page.evaluate((targetP) => {
    const rw = document.querySelector('[data-runway]');
    const maxTravel = Math.max(1, rw.offsetHeight - window.innerHeight);
    window.scrollTo(0, rw.offsetTop + maxTravel * targetP);
  }, p);
  await page.waitForTimeout(300);
}

test('spin plateau activates at p=0.92 and horizontal drag advances & wraps frame index', async ({ page }) => {
  await page.goto('./');
  await scrollToP(page, 0.92);

  const canvas = page.locator('[data-spin-canvas]');
  await expect(canvas).toBeVisible();
  const s0 = await page.evaluate(() => window.__LKS.getSpinState());
  expect(s0.active).toBe(true);

  const box = await canvas.boundingBox();
  await page.mouse.move(box.x + box.width * 0.5, box.y + box.height * 0.5);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width * 0.15, box.y + box.height * 0.5, { steps: 10 });
  await page.mouse.up();
  await page.waitForTimeout(200);

  const s1 = await page.evaluate(() => window.__LKS.getSpinState());
  expect(s1.frame).not.toBe(s0.frame);
  expect(s1.frame).toBeGreaterThanOrEqual(0);
  expect(s1.frame).toBeLessThan(120);
});

test('spin canvas keeps touch-action: pan-y so vertical swipes scroll page', async ({ page }) => {
  await page.goto('./');
  await scrollToP(page, 0.92);
  const ta = await page.locator('[data-spin-canvas]').evaluate((el) => getComputedStyle(el).touchAction);
  expect(ta).toContain('pan-y');
});
