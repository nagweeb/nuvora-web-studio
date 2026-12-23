// The home page's share picture, 1200 x 630, from one frame of the film: node scripts/make-share.mjs art/out/film4/wide/216.png
import { readFileSync, writeFileSync } from 'node:fs';
import { chromium } from 'playwright-core';
const uri = (type, file) => `data:${type};base64,${readFileSync(file).toString('base64')}`;
const browser = await chromium.launch({ channel: 'chrome', headless: true });
const page = await browser.newPage({ viewport: { width: 1200, height: 630 } });
await page.setContent(`<style>
@font-face { font-family: I; src: url(${uri('font/woff2', 'node_modules/@fontsource-variable/inter-tight/files/inter-tight-latin-wght-normal.woff2')}); font-weight: 100 900; }
body { margin: 0; width: 1200px; height: 630px; overflow: hidden; position: relative; background: #050506; color: #e7e9ed; font: 560 54px/1 I; letter-spacing: -.024em; }
img { position: absolute; width: 1330px; left: -65px; top: 12px; filter: brightness(1.12); }
div { position: absolute; inset: 0; background: linear-gradient(90deg, #050506, transparent 12% 88%, #050506), linear-gradient(#050506, transparent 10% 60%, #050506 88%); }
p { position: absolute; left: 0; right: 0; bottom: 44px; margin: 0; text-align: center; }
</style><img src="${uri('image/png', process.argv[2])}"><div></div><p>Nuvora Web Studio</p>`);
await page.evaluate(() => document.fonts.ready);
await page.waitForTimeout(300);
writeFileSync('public/og/home.jpg', await page.screenshot({ type: 'jpeg', quality: 90 }));
await browser.close();
