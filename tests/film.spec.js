/** Task 14 — Scroll-scrubbed film & staged lettering Playwright verification suite. */
import { test, expect } from '../../../node_modules/@playwright/test/index.mjs';

async function scrollToP(page, p) {
  await page.evaluate((targetP) => {
    const rw = document.querySelector('[data-runway]');
    const st = document.querySelector('[data-stage]');
    const stageH = st ? st.offsetHeight : window.innerHeight;
    const maxTravel = Math.max(1, rw.offsetHeight - stageH);
    const top = rw.getBoundingClientRect().top + window.scrollY;
    window.scrollTo(0, top + maxTravel * targetP);
  }, p);
  await page.waitForTimeout(320);
}

test('at scroll zero only wordmark and Reserve are visible', async ({ page }) => {
  await page.goto('./');
  await page.waitForTimeout(300);

  const visibleTexts = await page.evaluate(() => {
    const stage = document.querySelector('.stage');
    const header = document.querySelector('.topbar');
    const nodes = [...header.querySelectorAll('a, button'), ...stage.querySelectorAll('h1, h2, p, a, button, span')];
    const shown = [];
    for (const el of nodes) {
      const style = getComputedStyle(el);
      const rect = el.getBoundingClientRect();
      if (rect.width === 0 || rect.height === 0) continue;
      if (parseFloat(style.opacity) > 0.05 && style.visibility !== 'hidden' && style.display !== 'none') {
        let cur = el.parentElement;
        let eff = parseFloat(style.opacity);
        while (cur && cur !== document.body) {
          eff *= parseFloat(getComputedStyle(cur).opacity);
          cur = cur.parentElement;
        }
        if (eff > 0.05 && el.textContent.trim()) {
          shown.push(el.textContent.trim());
        }
      }
    }
    return [...new Set(shown)];
  });

  expect(visibleTexts).toContain('LEFT KEY SOCIETY');
  expect(visibleTexts).toContain('Reserve');
  expect(visibleTexts.join(' ')).not.toContain('Worcester');
  expect(visibleTexts.join(' ')).not.toContain('Carrera Cabriolet');
});

test('scroll positions map currentTime within timeline going down and back up', async ({ page }) => {
  await page.goto('./');
  await page.waitForFunction(() => Boolean(window.__LKS));

  for (const p of [0.04, 0.18, 0.34, 0.46, 0.78, 0.46, 0.18, 0.0]) {
    await scrollToP(page, p);
    const info = await page.evaluate(() => {
      const st = window.__LKS.getStage();
      const desired = window.__LKS.film.timeForStage(st);
      const renderer = window.__LKS.film.getRenderer();
      const vid = st.film ? document.querySelector(`[data-film="${st.film}"]`) : null;
      const seq = window.__LKS.film.getSequenceState();
      return {
        beat: st.beat,
        film: st.film,
        desired,
        renderer,
        readyState: vid ? vid.readyState : 0,
        currentTime: window.__LKS.film.getCurrentTime(st.film),
        seq,
      };
    });
    if (info.film && info.renderer === 'video' && info.readyState >= 1) {
      expect(Math.abs(info.currentTime - info.desired)).toBeLessThanOrEqual(0.18);
    } else if (info.film && info.renderer === 'sequence' && info.seq.painted) {
      // Canvas sequence maps exact scroll time and paints the target (or immediate neighbor while streaming)
      expect(info.seq.activeFilm).toBe(info.film);
      expect(Math.abs(info.currentTime - info.desired)).toBeLessThanOrEqual(0.35);
    }
  }
});

test('crossing p=0.74 swaps film A for film B cleanly without S2/S3 flash', async ({ page }) => {
  await page.goto('./');
  await page.waitForFunction(() => Boolean(window.__LKS));
  await scrollToP(page, 0.70);
  const before = await page.evaluate(() => window.__LKS.film.getActiveFilm());
  expect(before).toBe('A');

  await scrollToP(page, 0.77);
  const after = await page.evaluate(() => ({
    active: window.__LKS.film.getActiveFilm(),
    beat: window.__LKS.getStage().beat,
    cabinVisible: parseFloat(getComputedStyle(document.querySelector('[data-reveal="cabin"]')).opacity),
  }));
  expect(after.active).toBe('B');
  expect(after.beat).toBe('S5');
  expect(after.cabinVisible).toBeLessThan(0.05);
});

test('stopping scroll for 1.5s holds playhead and lettering steady (zero autoplay drift)', async ({ page }) => {
  await page.goto('./');
  await scrollToP(page, 0.16);
  const snap1 = await page.evaluate(() => ({
    t: window.__LKS.film.getCurrentTime('A'),
    h1a: getComputedStyle(document.querySelector('[data-reveal="h1a"]')).opacity,
  }));
  await page.waitForTimeout(1500);
  const snap2 = await page.evaluate(() => ({
    t: window.__LKS.film.getCurrentTime('A'),
    h1a: getComputedStyle(document.querySelector('[data-reveal="h1a"]')).opacity,
  }));
  expect(Math.abs(snap2.t - snap1.t)).toBeLessThan(0.08);
  expect(snap2.h1a).toBe(snap1.h1a);
});

test('with video requests blocked, poster and Reserve remain visible and reachable', async ({ page }) => {
  await page.route('**/*.mp4', (route) => route.abort());
  await page.route('**/seq-*-p/*.webp', (route) => route.abort());
  await page.goto('./');
  await page.waitForTimeout(300);
  await expect(page.locator('[data-poster]')).toBeVisible();
  const reserve = page.locator('[data-reserve-link]').first();
  await expect(reserve).toBeVisible();
  await expect(reserve).toHaveAttribute('href', /turo\.com.*3263632/);
});

test('End then Home restores valid opening stage state', async ({ page }) => {
  await page.goto('./');
  await page.keyboard.press('End');
  await page.waitForTimeout(300);
  await page.keyboard.press('Home');
  await expect.poll(() => page.evaluate(() => window.__LKS.getStage().beat), { timeout: 2500 }).toBe('S0');
  const cabinOp = await page.evaluate(() => parseFloat(getComputedStyle(document.querySelector('[data-reveal="cabin"]')).opacity));
  expect(cabinOp).toBeLessThan(0.05);
});
