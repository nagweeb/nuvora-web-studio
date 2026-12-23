// Lab numbers on the built site: a mid-range phone (4x slower CPU, 9 Mbps, 170 ms) and a desktop. Not field data.
import { chromium } from 'playwright-core';
import { serve } from './serve.mjs';
const { url, close } = await serve('dist', '/');
// node scripts/measure.mjs [desktop|phone] [part of a path, or home]
const [wantDevice = '', wantPath = ''] = process.argv.slice(2);
const paths = ['', 'work/', 'services/', 'about/', 'contact/', 'work/exotic-sound-tint/', 'work/princess-restaurant/', 'work/robs-tires/', 'work/klines-restaurant/', 'work/palma-cutz-studio/', 'work/k-bar/', 'work/village-store-diner/'].filter((path) => (wantPath === 'home' ? path === '' : path.includes(wantPath)));
const press = { '': '[data-menu-open], [data-hold]', 'work/': '[data-pick="k-bar"], [data-menu-open]', 'services/': 'h1', 'about/': 'h1', 'contact/': '#f-name', 'work/exotic-sound-tint/': '.choice label:nth-of-type(3)', 'work/princess-restaurant/': '[data-again]', 'work/robs-tires/': '[data-wheel=right]', 'work/klines-restaurant/': '[data-again]', 'work/palma-cutz-studio/': '[data-cut=high]', 'work/k-bar/': '[data-stamp]', 'work/village-store-diner/': '.sides label:nth-of-type(2)' };
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
let stalled = 0;
const median = (list) => list.sort((a, b) => a - b)[Math.floor(list.length / 2)];
console.log('page'.padEnd(30), 'device  LCP ms  CLS    press ms  KB sent');
for (const [device, size, cpu, net] of [['phone', { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 }, 4, [9e6 / 8, 170]], ['desktop', { viewport: { width: 1440, height: 900 } }, 1, [40e6 / 8, 20]]].filter(([name]) => name.includes(wantDevice))) {
  for (const path of paths) {
    const runs = [];
    for (let i = 0; i < 3; i++) {
      const context = await browser.newContext(size);
      const page = await context.newPage();
      const cdp = await context.newCDPSession(page);
      await cdp.send('Network.enable');
      await cdp.send('Network.emulateNetworkConditions', { offline: false, downloadThroughput: net[0], uploadThroughput: net[0] / 3, latency: net[1] });
      await cdp.send('Emulation.setCPUThrottlingRate', { rate: cpu });
      let bytes = 0;
      cdp.on('Network.loadingFinished', (event) => (bytes += event.encodedDataLength));
      await page.addInitScript(() => {
        window.lab = { lcp: 0, cls: 0, inp: 0, what: '' };
        new PerformanceObserver((list) => list.getEntries().forEach((e) => { lab.lcp = e.startTime; lab.what = e.element?.tagName + ' ' + (e.url?.split('/').pop() ?? ''); })).observe({ type: 'largest-contentful-paint', buffered: true });
        new PerformanceObserver((list) => list.getEntries().forEach((e) => { if (!e.hadRecentInput) lab.cls += e.value; })).observe({ type: 'layout-shift', buffered: true });
        new PerformanceObserver((list) => list.getEntries().forEach((e) => { lab.inp = Math.max(lab.inp, e.duration); })).observe({ type: 'event', durationThreshold: 16, buffered: true });
      });
      // Chrome's throttling now and then stalls a request from the local server. Such a load says nothing about the site, so it is done again.
      try { await page.goto(url + path, { waitUntil: 'load', timeout: 12000 }); } catch { stalled++; await context.close(); if (stalled < 12) i--; continue; }
      await page.waitForTimeout(1600);
      const first = await page.evaluate(() => ({ ...lab }));
      const sent = bytes;
      await page.locator(press[path]).filter({ visible: true }).first().click({ timeout: 4000 }).catch(() => {});
      await page.waitForTimeout(400);
      runs.push({ ...first, inp: await page.evaluate(() => lab.inp), bytes: sent });
      await context.close();
    }
    console.log(('/' + path).padEnd(30), device.padEnd(7), String(Math.round(median(runs.map((r) => r.lcp)))).padEnd(7), median(runs.map((r) => r.cls)).toFixed(3).padEnd(6), String(Math.round(median(runs.map((r) => r.inp)))).padEnd(9), Math.round(median(runs.map((r) => r.bytes)) / 1024), runs[0].what);
  }
}
if (stalled) console.log(`${stalled} stalled load(s) repeated`);
await browser.close(); close();
