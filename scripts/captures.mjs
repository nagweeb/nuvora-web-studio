// The first screen of each live concept, on a desktop and on a phone: node scripts/captures.mjs [slug]
// Where a concept shows a photograph whose permission is not recorded, one of this site's own cleared pictures takes its place here.
import { chromium } from 'playwright-core';
import { readFileSync } from 'node:fs';
const a = 'src/assets/';
const sites = {
  'exotic-sound-tint': { at: 'exotic-sound-tint-concept', swap: { 'main img': `${a}car/wide.png`, pos: '100% 50%', phone: '70% 60%', hide: 'main section:first-of-type canvas', desktopCss: 'transform:translate(15.5%,2%) scale(.80);-webkit-mask-image:linear-gradient(90deg,#0000,#000 9%,#000 93%,#0000),linear-gradient(#0000,#000 14%,#000 84%,#0000);-webkit-mask-composite:source-in' } },
  'princess-restaurant': { at: 'princess-restaurant-concept', swap: { 'img.photo': `${a}princess/shake.png`, pos: '50% 50%', phone: '78% 50%', hide: 'video', phoneCss: 'transform:translateY(27%) scale(.74);transform-origin:62% 50%;-webkit-mask-image:linear-gradient(90deg,#0000,#000 16%,#000 88%,#0000),linear-gradient(#0000,#000 22%);-webkit-mask-composite:source-in' } },
  'robs-tires': { at: 'robs-tires-baltimore' },
  'klines-restaurant': { at: 'klines-restaurant-concept' },
  'palma-cutz-studio': { at: 'palma-cutz-studio', swap: { 'main img': `${a}palma/high.jpg`, pos: '30% 40%', phone: '32% 40%' } },
  'k-bar': { at: 'k-bar-cumberland', swap: { 'img.hero__burger': 'art/source/kbar-burger.jpg', pos: '50% 50%', phone: '50% 50%' } },
  'village-store-diner': { at: 'village-store-diner', swap: { 'main img': `${a}posters/village-store-diner.png`, pos: '50% 50%', phone: '50% 0%', desktopCss: 'transform:translateX(23%);-webkit-mask-image:linear-gradient(90deg,#0000 4%,#0006 24%,#000 38%)', phoneCss: 'transform:translateY(-13%) scale(.86);-webkit-mask-image:linear-gradient(#000 62%,#0000 88%)' } },
};
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const jobs = Object.entries(sites).filter(([slug]) => !process.argv[2] || slug === process.argv[2]).flatMap(([slug, site]) => [['desktop', { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1.5 }], ['phone', { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true }]].map((how) => [slug, site, ...how]));
const run = async () => {
  for (let job = jobs.shift(); job; job = jobs.shift()) {
    const [slug, { at, swap }, kind, options] = job;
    const page = await (await browser.newContext({ ...options, reducedMotion: 'reduce' })).newPage();
    await page.goto(`https://nagweeb.github.io/${at}/`);
    await page.waitForTimeout(1500);
    if (swap) {
      const { pos, phone, hide, desktopCss = '', phoneCss = '', ...pictures } = swap;
      if (hide) await page.addStyleTag({ content: `${hide}{display:none!important}` });
      for (const [selector, file] of Object.entries(pictures)) {
        const data = `data:image/${file.endsWith('png') ? 'png' : 'jpeg'};base64,${readFileSync(file).toString('base64')}`;
        await page.locator(selector).first().evaluate(async (img, [src, at, css]) => { img.closest('picture')?.querySelectorAll('source').forEach((s) => s.remove()); img.removeAttribute('srcset'); img.src = src; img.style.objectPosition = at; img.style.objectFit = 'cover'; img.style.cssText += `;${css}`; await img.decode(); }, [data, kind === 'phone' ? phone : pos, kind === 'phone' ? phoneCss : desktopCss]);
      }
    }
    await page.waitForTimeout(1200);
    await page.screenshot({ path: `${a}captures/${slug}-${kind}.png` });
    await page.context().close();
    console.log(slug, kind);
  }
};
await Promise.all([run(), run(), run(), run()]);
await browser.close();
