// Copied from ~/starwell-si-site/qa (October 2026). Run from a folder with playwright installed; BASE= the site URL.
// Input lag: one trackpad-style flick (6 wheel events, 600px total, ~100ms) and how long the page takes to get there.
// Compares the site as shipped against Lenis turned off (native scroll), in Chrome and WebKit at Retina 2x.
import { chromium, webkit } from 'playwright';
const base = process.env.BASE || 'https://starwell.bot/';
const pages = (process.env.PAGES || 'index,services,about').split(',');
const variants = (process.env.VARS || 'shipped,native').split(',');
for (const [ln, L] of [['chrome', chromium], ['webkit', webkit]]) {
  const b = await L.launch(L === chromium ? { channel: 'chrome' } : {});
  for (const pg of pages) for (const v of variants) {
    const p = await (await b.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: ln === 'chrome' ? 1 : 2 })).newPage();
    await p.goto(`${base}${pg}.html`, { waitUntil: 'load' });
    if (v === 'native') await p.evaluate(() => { window.__lenis?.destroy(); document.documentElement.classList.remove('lenis', 'lenis-smooth'); });
    if (v.startsWith('lerp')) await p.evaluate((x) => { window.__lenis.options.duration = undefined; window.__lenis.options.lerp = Number(x); }, v.slice(4));
    await p.waitForTimeout(1500);
    await p.mouse.move(700, 450);
    await p.evaluate(() => { window.__s = []; const t0 = performance.now(); const tick = (t) => { window.__s.push([t - t0, scrollY]); if (t - t0 < 2500) requestAnimationFrame(tick); }; requestAnimationFrame(tick); window.__t0 = t0; });
    for (let i = 0; i < 6; i++) { await p.mouse.wheel(0, 100); await p.waitForTimeout(16); }
    await p.waitForTimeout(2700);
    const s = await p.evaluate(() => window.__s);
    const y0 = s[0][1], end = s.at(-1)[1] - y0;
    const when = (f) => Math.round(s.find(([, y]) => y - y0 >= end * f)?.[0] ?? -1);
    const at = (ms) => Math.round(((s.find(([t]) => t >= ms)?.[1] ?? 0) - y0) / end * 100);
    const fr = s.map(([t], i) => i ? t - s[i - 1][0] : 0).slice(1); const fps = fr.length / (fr.reduce((a, x) => a + x, 0) / 1000);
    console.log(`${ln.padEnd(6)} ${pg.padEnd(8)} ${v.padEnd(8)} moved ${end}px | 50% at ${when(0.5)}ms, 90% at ${when(0.9)}ms, settled ${when(0.995)}ms | at 150ms: ${at(150)}% there | fps ${fps.toFixed(0)}`);
    await p.context().close();
  }
  await b.close();
}
