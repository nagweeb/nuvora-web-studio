// The first screen of each live concept, on a desktop, on a phone, at the shape of its panel on the front page and, for the wide ones, nearly square for the row on phones (near): node scripts/captures.mjs [slug or all] [kind]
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
// The panels at the ends of the row are nearly square and the middle one is wide, so each site is opened in a window of that shape.
const panels = {
  'exotic-sound-tint': [900, 830, 'main > section:first-of-type, main > :first-child{min-height:830px!important}'], 'village-store-diner': [900, 830],
  'princess-restaurant': [860, 790], 'k-bar': [1000, 920], 'robs-tires': [1000, 735], 'palma-cutz-studio': [1000, 735], 'klines-restaurant': [1000, 638],
};
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const jobs = Object.entries(sites).filter(([slug]) => !process.argv[2] || process.argv[2] === 'all' || slug === process.argv[2]).flatMap(([slug, site]) => [['desktop', { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1.5 }], ['phone', { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true }], ['panel', { viewport: { width: panels[slug][0], height: panels[slug][1] }, deviceScaleFactor: 1.5 }], ['near', { viewport: { width: 860, height: 790 }, deviceScaleFactor: 1.25 }]].filter(([kind]) => kind !== 'near' || panels[slug][0] / panels[slug][1] > 1.2).filter(([kind]) => !process.argv[3] || kind === process.argv[3]).map((how) => [slug, site, ...how]));
const run = async () => {
  for (let job = jobs.shift(); job; job = jobs.shift()) {
    const [slug, { at, swap }, kind, options] = job;
    const page = await (await browser.newContext({ ...options, reducedMotion: 'reduce' })).newPage();
    await page.goto(`https://nagweeb.github.io/${at}/`);
    await page.waitForTimeout(1500);
    if (kind === 'panel' && panels[slug][2]) await page.addStyleTag({ content: panels[slug][2] });
    if (swap) {
      const { pos, phone, hide, desktopCss = '', phoneCss = '', ...pictures } = swap;
      if (hide) await page.addStyleTag({ content: `${hide}{display:none!important}` });
      for (const [selector, file] of Object.entries(pictures)) {
        const data = `data:image/${file.endsWith('png') ? 'png' : 'jpeg'};base64,${readFileSync(file).toString('base64')}`;
        await page.locator(selector).first().evaluate(async (img, [src, at, css]) => { img.closest('picture')?.querySelectorAll('source').forEach((s) => s.remove()); img.removeAttribute('srcset'); img.src = src; img.style.objectPosition = at; img.style.objectFit = 'cover'; img.style.cssText += `;${css}`; await img.decode(); }, [data, kind === 'phone' ? phone : pos, kind === 'phone' ? phoneCss : desktopCss]);
      }
    }
    await page.waitForTimeout(1200);
    await page.screenshot({ path: kind === 'panel' ? `${a}previews/${slug}.png` : kind === 'near' ? `${a}previews/${slug}-near.png` : `${a}captures/${slug}-${kind}.png` });
    await page.context().close();
    console.log(slug, kind);
  }
};
await Promise.all([run(), run(), run(), run()]);
await browser.close();
