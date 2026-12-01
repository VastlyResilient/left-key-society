import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { chromium } from '../../node_modules/playwright/index.mjs';

const BASE_URL = process.env.BASE_URL || 'http://127.0.0.1:4285/';
const OUT_DIR = path.resolve('review/release');
fs.mkdirSync(OUT_DIR, { recursive: true });

const CHROME_BIN = path.join(
  os.homedir(),
  'Library/Caches/ms-playwright/chromium-1248/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing'
);

const VIEWPORTS = [
  { name: 'desktop', width: 1440, height: 900, isMobile: false, hasTouch: false },
  { name: 'tablet',  width: 1024, height: 768, isMobile: false, hasTouch: true  },
  { name: 'phone',   width: 390,  height: 844, isMobile: true,  hasTouch: true  },
];

// Capture all Task 18 required states: opening, R1, R2, cabin (C), spin (SP), plus 25%, 50%, 75%, and footer (100% page scroll)
const FILM_STOPS = [
  { key: '01-opening', mode: 'p', val: 0.00 },
  { key: '02-r1',      mode: 'p', val: 0.26 },
  { key: '03-r2',      mode: 'p', val: 0.38 },
  { key: '04-cabin',   mode: 'p', val: 0.56 },
  { key: '05-spin',    mode: 'p', val: 0.92 },
  { key: '06-page25',  mode: 'pct', val: 0.25 },
  { key: '07-page50',  mode: 'pct', val: 0.50 },
  { key: '08-page75',  mode: 'pct', val: 0.75 },
  { key: '09-footer',  mode: 'pct', val: 1.00 },
];

const browser = await chromium.launch({
  ...(fs.existsSync(CHROME_BIN) ? { executablePath: CHROME_BIN } : {}),
  headless: true,
});

const summary = [];

for (const vp of VIEWPORTS) {
  const ctx = await browser.newContext({
    viewport: { width: vp.width, height: vp.height },
    isMobile: vp.isMobile,
    hasTouch: vp.hasTouch,
    deviceScaleFactor: vp.name === 'phone' ? 2 : 1,
  });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(`pageerror: ${e.message}`));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });

  await page.goto(BASE_URL, { waitUntil: 'networkidle' });
  await page.waitForTimeout(1000);

  for (const st of FILM_STOPS) {
    const info = await page.evaluate(async ({ mode, val }) => {
      const runway = document.getElementById('runway');
      const maxDoc = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
      const maxRunway = Math.max(1, runway.offsetHeight - window.innerHeight);
      const targetY = mode === 'p' ? Math.round(val * maxRunway) : Math.round(val * maxDoc);
      window.scrollTo(0, targetY);
      window.dispatchEvent(new Event('scroll'));
      return { targetY, maxRunway, maxDoc };
    }, st);

    // Give video seek, 4K rest-still fade-in, WebGL pano, or spin frame time to settle cleanly
    await page.waitForTimeout(st.key === '02-r1' || st.key === '03-r2' ? 950 : 750);

    const file = path.join(OUT_DIR, `${vp.name}_${st.key}.png`);
    await page.screenshot({ path: file });
    const state = await page.evaluate(() => {
      const vA = document.getElementById('film-a');
      const vB = document.getElementById('film-b');
      return {
        scrollY: Math.round(window.scrollY),
        stageBeat: document.getElementById('stage')?.dataset?.beat || '',
        stageMode: document.getElementById('stage')?.dataset?.mode || '',
        vATime: vA ? Number(vA.currentTime.toFixed(2)) : null,
        vBTime: vB ? Number(vB.currentTime.toFixed(2)) : null,
        vAReady: vA?.readyState ?? 0,
        vBReady: vB?.readyState ?? 0,
      };
    });
    summary.push({ viewport: vp.name, stop: st.key, file: path.basename(file), ...info, ...state });
  }

  console.log(`[${vp.name}] captured ${FILM_STOPS.length} frames, console/page errors: ${errors.length}`);
  if (errors.length) console.log('  ERRORS:', errors);
  await ctx.close();
}

await browser.close();
fs.writeFileSync(path.join(OUT_DIR, 'capture-manifest.json'), JSON.stringify(summary, null, 2));
console.log(`Wrote ${summary.length} release captures -> ${OUT_DIR}`);
