/** Capture matching Desktop (1440x900) and Phone (390x844) Gate G1 review states into review/G1/. */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { chromium } from '../../../node_modules/@playwright/test/index.mjs';

const CHROME_BIN = path.join(os.homedir(), 'Library/Caches/ms-playwright/chromium-1248/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing');
const OUT = path.resolve('review/G1');
fs.mkdirSync(OUT, { recursive: true });

const STATES = [
  ['00-p000-opening', 0.00],
  ['01-p016-headline', 0.16],
  ['02-p026-r1-closed', 0.26],
  ['03-p038-r2-door-open', 0.38],
  ['04-p055-cabin-pano', 0.55],
  ['05-p078-walkaround', 0.78],
  ['06-p092-spin-360', 0.92],
];

const browser = await chromium.launch(fs.existsSync(CHROME_BIN) ? { executablePath: CHROME_BIN } : {});
for (const [tag, vp] of [['desktop', { width: 1440, height: 900 }], ['phone', { width: 390, height: 844 }]]) {
  const ctx = await browser.newContext({ viewport: vp, hasTouch: tag === 'phone' });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });

  await page.goto('http://127.0.0.1:4281/', { waitUntil: 'networkidle' });
  await page.waitForTimeout(450);

  for (const [name, p] of STATES) {
    await page.evaluate((targetP) => {
      const rw = document.querySelector('[data-runway]');
      const maxTravel = Math.max(1, rw.offsetHeight - window.innerHeight);
      window.scrollTo(0, rw.offsetTop + maxTravel * targetP);
    }, p);
    await page.waitForTimeout(420);
    await page.screenshot({ path: path.join(OUT, `${tag}-${name}.png`) });
  }
  // Also capture below-film chapter & footer using native scrollIntoView (honors scroll-margin-top)
  await page.evaluate(() => document.querySelector('#the-car').scrollIntoView({ block: 'start' }));
  await page.waitForTimeout(350);
  await page.screenshot({ path: path.join(OUT, `${tag}-07-the-car.png`) });
  await page.evaluate(() => document.querySelector('#reserve').scrollIntoView({ block: 'start' }));
  await page.waitForTimeout(350);
  await page.screenshot({ path: path.join(OUT, `${tag}-08-reserve.png`) });

  console.log(`Captured ${tag} G1 states; console/page errors: ${errors.length}`, errors);
  await ctx.close();
}
await browser.close();
