// The analytics choice, on a build made with a made-up ID. Google is never contacted: every request to it is answered here.
import { execSync } from 'node:child_process';
import { chromium } from 'playwright-core';
import { serve } from './serve.mjs';
const BASE = process.env.AT ?? '/nuvora-web-studio/', ID = 'G-TEST000000';
execSync('npx astro build --outDir .test-ga --silent', { stdio: 'inherit', env: { ...process.env, BASE_PATH: BASE, SITE_URL: 'https://example.github.io', PUBLIC_GA_MEASUREMENT_ID: ID, PUBLIC_GOOGLE_SITE_VERIFICATION: 'made-up-token' } });
const { url, close } = await serve('.test-ga', BASE);
const browser = await chromium.launch({ channel: 'chrome', headless: true });
const fail = [];
const clear = (page) => page.evaluate(() => { const a = document.querySelector('[data-consent]').getBoundingClientRect(), b = document.querySelector('[data-start]').getBoundingClientRect(); return { free: a.height > 0 && a.top >= 0 && a.bottom <= innerHeight && (a.bottom < b.top || a.top > b.bottom || a.left > b.right || a.right < b.left), notice: [a.top, a.bottom, a.left].map(Math.round), button: [b.top, b.bottom].map(Math.round) }; }); const yes = (ok, what) => { console.log(ok ? 'ok  ' : 'FAIL', what); if (!ok) fail.push(what); };
for (const [width, height] of [[320, 454], [360, 640], [375, 553], [402, 678], [402, 874], [430, 932], [844, 390], [768, 1024], [1366, 768], [3440, 1440]]) {
  const page = await browser.newPage({ viewport: { width, height }, reducedMotion: 'reduce' }); await page.route(/google/, (route) => route.abort()); await page.goto(url); await page.waitForTimeout(500);
  const at = await clear(page); yes(at.free, `${width} x ${height}: the notice does not cover Start a project (${JSON.stringify(at)})`);
  if (width === 402) await page.screenshot({ path: `qa/out/consent-${width}x${height}.png` });
  await page.close();
}
for (const size of [{ width: 1440, height: 900 }, { width: 390, height: 844 }, { width: 320, height: 568 }]) {
  const context = await browser.newContext({ viewport: size, reducedMotion: 'reduce' }); const asked = [];
  await context.route(/google/, (route) => { asked.push(route.request().url()); return route.fulfill({ contentType: 'text/javascript', body: `document.cookie='_ga=1; path=/';document.cookie='_ga_TEST000000=1; path=/';document.cookie='fairmore_ga=1; path=${BASE}';document.cookie='fairmore_ga_TEST000000=1; path=${BASE}'` }); });
  await context.route(/formspree/, (route) => route.fulfill({ status: 200, headers: { 'access-control-allow-origin': '*' }, body: '{}' }));
  await context.addCookies([{ name: 'other_site', value: '1', url: new URL('/', url).href }]);
  const page = await context.newPage(); const at = `${size.width}: `;
  const names = async () => (await context.cookies()).map((c) => c.name).sort().join();
  const events = () => page.evaluate(() => (window.dataLayer ?? []).map((a) => [...a]).filter((a) => a[0] === 'event'));
  await page.goto(url); await page.waitForTimeout(400);
  yes(asked.length === 0 && (await names()) === 'other_site', at + 'nothing loads and no cookie is set before a choice');
  yes((await clear(page)).free, at + 'the notice does not cover Start a project');
  const [one, two] = await page.locator('[data-choice]').evaluateAll((all) => all.map((b) => { const r = b.getBoundingClientRect(), s = getComputedStyle(b); return [r.width, r.height, s.color, s.backgroundColor, s.borderColor, s.fontSize].join(); }));
  yes(one === two, at + 'Accept and Reject look the same');
  await page.screenshot({ path: `qa/out/consent-${size.width}.png` });
  await page.getByRole('button', { name: 'Reject analytics' }).click(); await page.reload(); await page.waitForTimeout(300);
  yes(asked.length === 0 && await page.locator('[data-consent]').isHidden(), at + 'Reject is remembered and nothing loads');
  await page.locator('[data-consent-open]').click(); await page.getByRole('button', { name: 'Accept analytics' }).click(); await page.waitForTimeout(400);
  yes(asked.length === 1 && asked[0].includes(ID), at + 'Accept loads the tag once');
  const layer = await page.evaluate(() => window.dataLayer.map((a) => [...a]));
  yes(layer[0][1] === 'default' && layer[0][2].analytics_storage === 'denied' && layer[1][1] === 'update' && layer[1][2].analytics_storage === 'granted' && !('ad_storage' in layer[1][2]), at + 'consent comes first, and advertising stays off');
  const kinds = layer.map((a) => a[0]);
  yes(kinds.indexOf('set') > 1 && kinds.indexOf('set') < kinds.indexOf('js'), at + 'the settings come before the tag starts');
  await page.locator('#tab-tint').click(); await page.locator('#tab-shake').click(); await page.locator('#tab-tint').click();
  yes(new Set((await events()).map((e) => JSON.stringify(e))).size === (await events()).length, at + 'no event is sent twice');
  await page.goto(`${url}contact/?about=demo&email=private%40example.com&q=private`);
  yes(!page.url().includes('q=private') && page.url().includes('about=demo'), at + 'a search word in the address is dropped, the rest stays');
  await page.locator('#f-name').fill('Private Person'); await page.locator('#f-email').fill('private@example.com'); await page.locator('[data-send]').click(); await page.waitForTimeout(400);
  const sent = JSON.stringify(await page.evaluate(() => window.dataLayer.map((a) => [...a])));
  yes(/form_begin/.test(sent) && /generate_lead/.test(sent) && !/form_failed/.test(sent), at + 'the form reports start and success');
  yes(!/private|test person|%40|@/i.test(sent), at + 'nothing personal is in any event or address');
  await page.locator('[data-consent-open]').click(); await page.getByRole('button', { name: 'Reject analytics' }).click(); await page.waitForTimeout(200);
  yes((await names()) === 'fairmore_analytics,other_site', at + `withdrawing removes this site's cookies and no others (${await names()})`);
  await context.addCookies(['_ga', '_ga_TEST000000', '_ga_OTHER'].map((name) => ({ name, value: '1', url: new URL('/', url).href })));
  await page.locator('[data-consent-open]').click(); await page.getByRole('button', { name: 'Reject analytics' }).click(); await page.waitForTimeout(200);
  yes((await names()) === '_ga,_ga_OTHER,fairmore_analytics,other_site', at + `another site's analytics cookies are left alone (${await names()})`);
  yes((await page.locator('meta[name=google-site-verification]').count()) === 0, at + 'verification tag only on the home page');
  await context.close();
}
await browser.close(); close(); console.log(fail.length ? `${fail.length} failed` : 'all passed'); process.exit(fail.length ? 1 : 0);
