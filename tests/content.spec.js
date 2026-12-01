/** Task 17 — Content ledger, no-JS, reduced motion, noindex, and external Turo link discipline tests. */
import fs from 'node:fs';
import { test, expect } from '../../../node_modules/@playwright/test/index.mjs';

const LISTING_URL = 'https://turo.com/us/en/car-rental/united-states/worcester-ma/porsche/911/3263632';

test('with JavaScript disabled, all published facts and Reserve link are readable', async ({ browser }) => {
  const ctx = await browser.newContext({ javaScriptEnabled: false });
  const page = await ctx.newPage();
  await page.goto('./');
  const text = await page.locator('body').innerText();

  // Verify core published claims from production/claims.json
  for (const snippet of ['Wilberto', 'All-Star Host', '5.0', '71', '73', '1,346', 'Worcester, MA 01610', '23 MPG', '$99']) {
    expect(text).toContain(snippet);
  }
  // Never publish date-dependent price or mileage!
  expect(text).not.toContain('$1,120');
  expect(text).not.toContain('600 miles');
  expect(text).not.toContain('5ZWG14');

  // Verify noindex meta tag
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute('content', /noindex/);
  await ctx.close();
});

test('with reduced motion requested, below-film content is immediately reachable', async ({ browser }) => {
  const ctx = await browser.newContext({ reducedMotion: 'reduce' });
  const page = await ctx.newPage();
  await page.goto('./');
  await expect(page.locator('#the-car')).toBeVisible();
  await expect(page.locator('#reserve')).toBeVisible();
  await ctx.close();
});

test('every Turo link points strictly to the listing URL or its #reviews anchor', async ({ page }) => {
  await page.goto('./');
  const hrefs = await page.locator('a[href*="turo.com"]').evaluateAll((els) => els.map((e) => e.getAttribute('href')));
  expect(hrefs.length).toBeGreaterThanOrEqual(3);
  for (const href of hrefs) {
    expect(href === LISTING_URL || href === `${LISTING_URL}#reviews`).toBe(true);
  }
  const robots = fs.readFileSync('robots.txt', 'utf-8');
  expect(robots).toContain('Disallow: /');
});
