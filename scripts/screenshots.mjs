// Saves the review pictures in docs/screenshots from the built site: node scripts/screenshots.mjs
import { mkdirSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { serve } from './serve.mjs';
const { url, close } = await serve('dist', '/');
mkdirSync('docs/screenshots', { recursive: true });
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
const sizes = { desktop: { viewport: { width: 1440, height: 900 } }, phone: { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 } };
const slugs = ['exotic-sound-tint', 'princess-restaurant', 'robs-tires', 'klines-restaurant', 'palma-cutz-studio', 'k-bar', 'village-store-diner', 'privacy', 'terms'];
const jobs = Object.keys(sizes).flatMap((size) => [['home', ''], ['work', 'work/', true], ['services', 'services/', true], ['about', 'about/', true], ['contact', 'contact/', true], ...slugs.map((slug) => [slug, /privacy|terms/.test(slug) ? `${slug}/` : `work/${slug}/`])].map((job) => [size, ...job]));
const work = async () => {
  for (let job = jobs.shift(); job; job = jobs.shift()) {
    const [size, name, path, full] = job;
    const context = await browser.newContext(sizes[size]);
    const page = await context.newPage();
    await page.goto(url + path);
    await page.waitForTimeout(full ? 1500 : 6000);
    if (full) {
      await page.evaluate(async () => { for (let y = 0; y < document.body.scrollHeight; y += 500) { scrollTo(0, y); await new Promise((r) => setTimeout(r, 120)); } scrollTo(0, 0); });
      await page.waitForTimeout(5000);
    }
    await page.screenshot({ path: `docs/screenshots/${name}-${size}.jpg`, type: 'jpeg', quality: 84, fullPage: !!full });
    await context.close();
  }
};
await Promise.all([work(), work(), work(), work()]);
await browser.close(); close();
