/** Tightened 70°/60° 360° Cabin Panorama Viewer Playwright tests. */
import { test, expect } from '../../../node_modules/@playwright/test/index.mjs';

test('clicking Step Inside opens 70°/60° cabin with 2D drag, wheel pan, presets, and clean exit', async ({ page }, testInfo) => {
  await page.goto('./');
  await page.locator('[data-spin-hud] [data-set-mode="cabin"]').click();
  await page.waitForTimeout(260);

  const canvas = page.locator('[data-pano-canvas]');
  await expect(canvas).toBeVisible();

  const before = await page.evaluate(() => ({
    mode: window.__LKS.getMode(),
    pano: window.__LKS.getPanoState(),
    isPortrait: window.matchMedia('(max-aspect-ratio: 4/5)').matches,
  }));
  expect(before.mode).toBe('cabin');
  expect(before.pano.active).toBe(true);
  // Authentic tightened cockpit FOV (NOT elongated 92° wide-angle!)
  expect(before.pano.fov).toBe(before.isPortrait ? 60 : 70);

  // 2D drag rotates both yaw and pitch inside locked cabin mode
  const box = await canvas.boundingBox();
  await page.mouse.move(box.x + box.width * 0.5, box.y + box.height * 0.42);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width * 0.25, box.y + box.height * 0.30, { steps: 8 });
  await page.mouse.up();
  await page.waitForTimeout(240);

  const afterDrag = await page.evaluate(() => window.__LKS.getPanoState());
  expect(Math.abs(afterDrag.targetYaw - before.pano.targetYaw)).toBeGreaterThan(8);
  expect(Math.abs(afterDrag.targetPitch - before.pano.targetPitch)).toBeGreaterThan(2);

  // Desktop: wheel pans yaw cleanly while staying locked in cabin mode
  if (testInfo.project.name === 'chromium-desktop') {
    const yawBeforeWheel = afterDrag.targetYaw;
    await page.mouse.wheel(0, 120);
    await page.waitForTimeout(120);
    const afterWheel = await page.evaluate(() => ({
      mode: window.__LKS.getMode(),
      pano: window.__LKS.getPanoState(),
    }));
    expect(afterWheel.mode).toBe('cabin');
    expect(Math.abs(afterWheel.pano.targetYaw - yawBeforeWheel)).toBeGreaterThan(5);
  }

  // Clicking filmstrip preset eases to that VIEWS entry
  await page.locator('[data-pano-view="rear"]').click();
  await page.waitForTimeout(200);
  const rearState = await page.evaluate(() => window.__LKS.getPanoState());
  expect(Math.abs(rearState.targetYaw - 180)).toBeLessThan(2);

  // Pressing Escape returns cleanly to 360° exterior spin
  await page.keyboard.press('Escape');
  await page.waitForTimeout(200);
  const afterExit = await page.evaluate(() => ({
    mode: window.__LKS.getMode(),
    pano: window.__LKS.getPanoState(),
    spin: window.__LKS.getSpinState(),
  }));
  expect(afterExit.mode).toBe('spin');
  expect(afterExit.pano.active).toBe(false);
  expect(afterExit.pano.targetYaw).toBe(0);
  expect(afterExit.spin.active).toBe(true);
});
