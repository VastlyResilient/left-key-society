/** Task 15 — 360° Cabin Panorama Viewer Playwright tests. */
import { test, expect } from '../../../node_modules/@playwright/test/index.mjs';

async function scrollToP(page, p) {
  await page.evaluate((targetP) => {
    const rw = document.querySelector('[data-runway]');
    const maxTravel = Math.max(1, rw.offsetHeight - window.innerHeight);
    window.scrollTo(0, rw.offsetTop + maxTravel * targetP);
  }, p);
  await page.waitForTimeout(300);
}

test('cabin plateau activates panorama, horizontal drag rotates yaw, filmstrip updates view', async ({ page }) => {
  await page.goto('./');
  await scrollToP(page, 0.55);

  const canvas = page.locator('[data-pano-canvas]');
  await expect(canvas).toBeVisible();
  const before = await page.evaluate(() => window.__LKS.getPanoState());
  expect(before.active).toBe(true);

  const box = await canvas.boundingBox();
  await page.mouse.move(box.x + box.width * 0.5, box.y + box.height * 0.45);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width * 0.25, box.y + box.height * 0.45, { steps: 8 });
  await page.mouse.up();
  await page.waitForTimeout(250);

  const afterDrag = await page.evaluate(() => window.__LKS.getPanoState());
  expect(Math.abs(afterDrag.targetYaw - before.targetYaw)).toBeGreaterThan(8);

  // Clicking filmstrip preset eases to that VIEWS entry
  await page.locator('[data-pano-view="rear"]').click();
  await page.waitForTimeout(200);
  const rearState = await page.evaluate(() => window.__LKS.getPanoState());
  expect(Math.abs(rearState.targetYaw - 180)).toBeLessThan(2);

  // Scrolling past p=0.62 hides pano and eases back toward ENTRY
  await scrollToP(page, 0.68);
  const afterExit = await page.evaluate(() => window.__LKS.getPanoState());
  expect(afterExit.active).toBe(false);
  expect(afterExit.targetYaw).toBe(0);
});

test('vertical swipe on cabin canvas preserves native page scroll (touch-action: pan-y)', async ({ page }) => {
  await page.goto('./');
  await scrollToP(page, 0.55);
  const touchAction = await page.locator('[data-pano-canvas]').evaluate((el) => getComputedStyle(el).touchAction);
  expect(touchAction).toContain('pan-y');
});
