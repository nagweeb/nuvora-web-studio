// Preview pictures (1800 x 1200) and share images (1200 x 630), taken from the scenes on the built site.
// Run `npm run build`, `npm run preview`, then: node scripts/make-posters.mjs
import { chromium } from 'playwright-core';
import { mkdirSync } from 'node:fs';
const URL_ = process.env.URL || 'http://localhost:4382/';
const only = process.argv.slice(2);
mkdirSync('public/og', { recursive: true });
const full = '[data-vt]{position:fixed!important;inset:0!important;z-index:999!important;width:100vw!important;height:100vh!important;min-height:0!important;max-height:none!important;margin:0!important}';
const scenes = {
  'princess-restaurant': `${full} .words{display:none!important} .picture{--w:200cqh!important;left:calc(100cqw - 200cqh)!important}`,
  'robs-tires': `${full} .sizes,.wheel-controls{display:none!important} .show{display:grid!important;place-items:center!important;grid-template-columns:1fr!important;padding:0!important;background:radial-gradient(60% 80% at 50% 45%,#25282c,#08090a 75%)!important} .wheel{width:98vh!important;max-width:none!important;grid-column:1!important}`,
  'klines-restaurant': `${full} .hero{--stage:100vh!important} .words{display:none!important} .burger{left:auto!important;right:calc(50vw - 33vh)!important;width:66vh!important;bottom:9vh!important}`,
  'palma-cutz-studio': `${full} .wall{padding:0!important} .top,.cue,.cuts span{display:none!important} .cuts{grid-template-columns:repeat(3,1fr)!important;height:100vh;gap:0!important} .cuts li:nth-child(n+4){display:none} .cuts li,.cuts a{height:100%} .cuts img{height:100%!important;aspect-ratio:auto!important;object-position:50% 30%!important}`,
  'k-bar': `${full} .counter{padding:0 70px!important;grid-template-columns:1fr 1fr!important} .counter .words{grid-column:1!important} .counter .ticket{grid-column:2!important} fieldset,.go{display:none!important} .kbar h2{font-size:172px!important}`,
  'village-store-diner': `${full} .open h2{display:none!important} .map{grid-column:1/-1!important;height:100vh} .settle{width:100vw;margin-top:-13vw}`,
};
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const shoot = async (path, css, size, file, extra) => {
  const page = await browser.newPage({ viewport: size, deviceScaleFactor: size.height === 800 ? 1.5 : 1, reducedMotion: 'reduce' });
  await page.goto(URL_ + path);
  await page.addStyleTag({ content: css });
  await page.waitForTimeout(3500);
  if (extra) await extra(page);
  await page.screenshot({ path: file, ...(file.endsWith('jpg') ? { type: 'jpeg', quality: 86 } : {}) });
  await page.close();
  console.log(file);
};
await Promise.all(Object.entries(scenes).filter(([slug]) => !only.length || only.includes(slug)).map(([slug, css]) => shoot(`work/${slug}/`, css, { width: 1200, height: 800 }, `src/assets/posters/${slug}.png`)));
// The first preview is the same car as the hero, seen close at the nose.
if (!only.length || only.includes('exotic-sound-tint')) {
  await shoot('work/exotic-sound-tint/', '.frame{position:fixed!important;left:-60px!important;top:-440px!important;z-index:999!important;width:2500px!important;height:1250px!important;max-height:none!important;max-width:none!important}', { width: 1200, height: 800 }, 'src/assets/posters/exotic-sound-tint.png', (page) => page.waitForTimeout(500));
}
if (!only.length || only.includes('og')) {
  const og = { width: 1200, height: 630 };
  await Promise.all([
    ...Object.entries(scenes).map(([slug, css]) => shoot(`work/${slug}/`, css, og, `public/og/${slug}.jpg`)),
    shoot('work/exotic-sound-tint/', '.frame{position:fixed!important;inset:0!important;z-index:999!important;width:100vw!important;height:100vh!important;max-height:none!important}', og, 'public/og/exotic-sound-tint.jpg', (page) => page.locator('.frame').scrollIntoViewIfNeeded()),
    shoot('', 'header,.actions,.replay,.pitch,figcaption,.where{display:none!important} .hero{display:block!important;position:fixed!important;inset:0!important;z-index:99;background:#060708;padding:46px 60px!important;min-height:0!important} .who{display:flex;justify-content:space-between;margin-top:22px} .by{margin:0!important} .show{position:absolute!important;left:210px;right:-40px;bottom:-60px;width:auto!important}', og, 'public/og/home.jpg'),
  ]);
}
await browser.close();
