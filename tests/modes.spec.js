/** 3-Mode Navigation, Scrollable Details, Offline Poster Fallback, and Overflow Guard tests. */
import { test, expect } from '../../../node_modules/@playwright/test/index.mjs';

test('clicking About the Car unlocks scrollable vehicle details, and returning restores 360° loop cleanly', async ({ page }) => {
  const errors = [];
  page.on('pageerror', (err) => errors.push(err.message));
  page.on('console', (msg) => { if (msg.type() === 'error') errors.push(msg.text()); });

  await page.goto('./');
  await expect(page.locator('[data-spin-hud]')).toBeVisible();

  // Click out of 360° loop into About the Car
  await page.locator('[data-spin-hud] [data-set-mode="details"]').click();
  await page.waitForTimeout(200);

  await expect(page.locator('#the-car')).toBeVisible();
  await expect(page.locator('#trip')).toBeVisible();
  await expect(page.locator('#reserve')).toBeVisible();

  // Verify scrolling works natively and there is zero horizontal overflow
  const scrollMetrics = await page.evaluate(() => {
    window.scrollTo(0, 600);
    return {
      mode: window.__LKS.getMode(),
      scrollY: window.scrollY,
      docW: document.documentElement.scrollWidth,
      winW: window.innerWidth,
      locked: document.documentElement.classList.contains('is-locked'),
    };
  });
  expect(scrollMetrics.mode).toBe('details');
  expect(scrollMetrics.locked).toBe(false);
  expect(scrollMetrics.scrollY).toBeGreaterThan(200);
  expect(scrollMetrics.docW).toBeLessThanOrEqual(scrollMetrics.winW + 1);

  // Return to 360° View (via chapter quick button or mobile topbar back button)
  await page.locator('.chapter--reserve [data-set-mode="spin"]').click();
  await page.waitForTimeout(200);

  const backState = await page.evaluate(() => ({
    mode: window.__LKS.getMode(),
    scrollY: window.scrollY,
    spinActive: window.__LKS.getSpinState().active,
  }));
  expect(backState.mode).toBe('spin');
  expect(backState.scrollY).toBe(0);
  expect(backState.spinActive).toBe(true);
  expect(errors).toEqual([]);
});

test('when spin bundle network fails, static Porsche poster and Reserve link remain clean', async ({ page }) => {
  const pageErrors = [];
  page.on('pageerror', (err) => pageErrors.push(err.message));
  await page.route('**/assets/spin/**', (route) => route.abort());

  await page.goto('./');
  await page.waitForTimeout(400);

  const posterBox = await page.locator('[data-poster]').boundingBox();
  expect(posterBox.width).toBeGreaterThan(200);
  expect(posterBox.height).toBeGreaterThan(200);
  await expect(page.locator('[data-spin-hud] [data-reserve-link]')).toBeVisible();
  expect(pageErrors).toEqual([]);
});
