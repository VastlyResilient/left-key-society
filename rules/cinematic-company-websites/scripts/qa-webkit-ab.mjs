// Copied from ~/starwell-si-site/qa (October 2026). Run from a folder with playwright installed; BASE= the site URL.
// WebKit desktop A/B: same wheel scroll, one suspected cost removed per variant.
import { webkit } from 'playwright';
const base = process.env.BASE || 'https://starwell.bot/';
const pages = (process.env.PAGES || 'services,security,index').split(',');
const V = {
  baseline: {},
  'no-lenis': { js: () => window.__lenis?.destroy() },
  'no-noise': { css: '.bg-noise,.noise-overlay{display:none!important}' },
  'no-backdrop': { css: '*{-webkit-backdrop-filter:none!important;backdrop-filter:none!important}' },
  'no-blend': { css: '*{mix-blend-mode:normal!important}' },
};
const only = process.env.V ? process.env.V.split('|') : Object.keys(V);
const b = await webkit.launch();
for (const pg of pages) for (const name of only) {
  const v = V[name] || { css: name };
  const p = await (await b.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: Number(process.env.DSF || 1) })).newPage();
  await p.goto(`${base}${pg}.html`, { waitUntil: 'load' });
  if (v.css) await p.addStyleTag({ content: v.css });
  if (v.js) await p.evaluate(v.js);
  await p.waitForTimeout(1500);
  await p.evaluate(() => { window.__fr = []; let last = performance.now(); const tick = (t) => { window.__fr.push(t - last); last = t; window.__raf = requestAnimationFrame(tick); }; window.__raf = requestAnimationFrame(tick); });
  for (let i = 0; i < 30; i++) { await p.mouse.wheel(0, 180); await p.waitForTimeout(50); }
  await p.waitForTimeout(800);
  const f = await p.evaluate(() => { cancelAnimationFrame(window.__raf); return window.__fr.slice(2); });
  const s = [...f].sort((a, b) => a - b);
  console.log(`${pg.padEnd(10)} ${name.slice(0, 40).padEnd(40)} fps ${(f.length / (f.reduce((a, b) => a + b, 0) / 1000)).toFixed(0)} p95 ${s[Math.floor(s.length * 0.95)].toFixed(0)}ms janky ${f.filter((x) => x > 34).length}/${f.length}`);
  await p.context().close();
}
await b.close();
