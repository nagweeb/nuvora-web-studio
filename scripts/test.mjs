// Browser tests on a production build served from a sub-folder, as GitHub Pages does.
// npm test            builds into .test-build and runs everything
// npm test -- palma   runs the tests whose name contains "palma", without building again
import { execSync } from 'node:child_process';
import { mkdirSync, writeFileSync } from 'node:fs';
import AxeBuilder from '@axe-core/playwright';
import { chromium } from 'playwright-core';
import { serve } from './serve.mjs';

const BASE = '/nuvora-web-studio/';
const only = process.argv[2];
if (!only || process.env.BUILD) execSync('npx astro build --outDir .test-build --silent', { stdio: 'inherit', env: { ...process.env, BASE_PATH: BASE, SITE_URL: 'https://example.github.io' } });
const { url, close } = await serve('.test-build', BASE);
const gpu = ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'];
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: gpu });
const slugs = ['exotic-sound-tint', 'princess-restaurant', 'robs-tires', 'klines-restaurant', 'palma-cutz-studio', 'k-bar', 'village-store-diner'];
const names = ['Exotic Sound & Tint', 'Princess Restaurant', 'Rob’s Tires', 'Kline’s Restaurant', 'Palma Cutz Studio', 'K Bar', 'The Village Store & Diner'];
const pages = ['', 'work/', 'services/', 'about/', 'contact/', ...slugs.map((slug) => `work/${slug}/`), 'privacy/', 'terms/'];

const tests = [];
const test = (name, run, options = {}) => tests.push({ name, run, options });
const is = (value, wanted, what) => { if (value !== wanted) throw new Error(`${what}: expected ${JSON.stringify(wanted)}, got ${JSON.stringify(value)}`); };
const yes = (value, what) => { if (!value) throw new Error(what); };
const phone = { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true };
const still = { reducedMotion: 'reduce' };
const until = (page, check, arg) => page.waitForFunction(check, arg, { timeout: 12000 });

/* Pages */
for (const path of pages) {
  test(`page /${path}: loads, one h1, title, no errors, axe`, async (page, go) => {
    const answer = await go(path);
    is(answer.status(), 200, 'status');
    is(await page.locator('h1').count(), 1, 'h1 count');
    const title = await page.title();
    if (path === '') is(title, 'Fairmore.tech | Maryland Web Design & Development', 'title');
    if (/^work\/./.test(path)) is(title, `${names[slugs.indexOf(path.split('/')[1])]} Website Concept | Fairmore.tech`, 'title');
    if (path.includes('village')) is(await page.locator('meta[name=robots]').getAttribute('content'), 'noindex', 'kept out of search');
    else is(await page.locator('link[rel=canonical]').getAttribute('href'), `https://example.github.io${BASE}${path}`, 'canonical');
    await page.waitForTimeout(400);
    const { violations } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa', 'best-practice']).analyze();
    yes(!violations.length, violations.map((v) => `${v.id}: ${v.nodes.slice(0, 3).map((n) => `${n.target} ${n.any[0]?.message ?? ''}`).join(' ; ')}`).join('\n'));
  }, { ...still });
  test(`page /${path}: no sideways scroll from 320 to 1920`, async (page, go) => {
    await go(path);
    for (const [width, height] of [[320, 640], [390, 844], [430, 932], [768, 1024], [844, 390], [1024, 768], [1440, 900], [1920, 1080]]) {
      await page.setViewportSize({ width, height });
      await page.waitForTimeout(60);
      const wide = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
      yes(wide <= 0, `${width}px overflows by ${wide}`);
    }
  }, still);
}
test('links: every internal link and anchor resolves', async (page, go) => {
  const seen = new Set();
  for (const path of pages) {
    await go(path);
    for (const href of await page.$$eval('a[href]', (all) => all.map((a) => a.href))) if (href.startsWith(url)) seen.add(href);
  }
  for (const href of seen) {
    const { hash } = new URL(href);
    const answer = await page.request.get(href);
    is(answer.status(), 200, href);
    if (hash) yes((await answer.text()).includes(`id="${hash.slice(1)}"`), `${href} has no target`);
  }
  yes(seen.size > 15, 'too few links found');
}, still);
test('links: seven live concepts, new tab, exact address', async (page, go) => {
  await go('work/');
  const live = await page.$$eval('main a[target=_blank]', (all) => all.map((a) => [a.href, a.rel, a.textContent.includes('Open live concept')]));
  is(live.length, 7, 'live links');
  yes(live.every(([href, rel, text]) => href.startsWith('https://nagweeb.github.io/') && rel === 'noopener' && text), 'a live link is wrong');
}, still);
test('links: project order 01 to 07 and back to 01', async (page, go) => {
  await go(`work/${slugs[0]}/`);
  for (let i = 1; i <= 7; i++) {
    await page.locator('.after .up').click();
    await page.waitForURL(`**/work/${slugs[i % 7]}/`);
    is(await page.locator('h1').textContent(), names[i % 7], 'next project');
  }
}, still);
test('404: helpful page with the right status', async (page, go) => {
  is((await go('no/such/page/')).status(), 404, 'status');
  await page.getByRole('link', { name: 'Go to the homepage' }).click();
  await page.waitForURL(url);
}, { ...still, allow: /404/ });

/* Moving around */
const hero = (page, wanted) => until(page, (wanted) => wanted.includes(document.querySelector('[data-hero]').dataset.state), wanted);
const inView = (page, selector) => page.locator(selector).evaluate((e) => { const r = e.getBoundingClientRect(); const top = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return r.top >= 0 && r.bottom <= innerHeight && r.left >= 0 && r.right <= innerWidth && e.contains(top); });
for (const [name, options] of [['desktop', {}], ['phone', phone]]) test(`opening: starts by itself, scrolling does not drive it, and it rests on seven links (${name})`, async (page, go) => {
  const files = []; page.on('request', (r) => /\/film\//.test(r.url()) && files.push(r.url().split('/').pop()));
  await go('');
  await hero(page, ['playing']);
  yes(await inView(page, '[data-start]'), 'Start a project is covered');
  const time = () => page.locator('[data-main]').evaluate((v) => v.currentTime);
  await until(page, () => document.querySelector('[data-main]').currentTime > 0.5); // past the first frames, when everything else on the page starts too
  await page.evaluate(() => scrollTo(0, 120)); const one = await time(); await page.waitForTimeout(1500); const two = await time();
  yes(two > one + 0.3 && two < one + 2.5, `scrolling changed the pace: ${one} to ${two}`);
  yes(await page.evaluate(() => scrollY) === 120, 'the page would not scroll');
  await page.evaluate(() => scrollTo(0, document.querySelector('#selected').offsetTop)); await page.waitForTimeout(500);
  const away = await time(); await page.waitForTimeout(600); is(await time(), away, 'still playing out of view');
  await page.evaluate(() => scrollTo(0, 0)); await page.waitForTimeout(500); yes((await time()) >= away, 'it started again');
  await page.waitForFunction(() => document.querySelector('[data-hero]').dataset.state === 'resting', null, { timeout: 25000 });
  is(new Set(files.map((f) => f.replace(/-(film|loop)-/, '-'))).size, 1, 'sizes downloaded');
  const links = page.locator('.sites a');
  is(await links.count(), 7, 'links');
  is(await page.locator('.sites li').evaluateAll((all) => all.filter((e) => e.style.transform || e.style.opacity).length), 0, 'websites that did not settle');
  const open = (i) => links.nth(i).evaluate((a) => { const r = a.querySelector('.pane').getBoundingClientRect(); return r.left >= -1 && r.right <= innerWidth + 1 && r.top >= 0 && r.bottom <= innerHeight && a.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2)); });
  if (name === 'desktop') for (let i = 0; i < 7; i++) yes(await open(i), `site ${i + 1} is cut off or covered`);
  else {
    // The row starts at the middle one with a neighbour on either side, and the buttons reach both ends.
    yes(await open(3), 'the middle site is cut off or covered');
    is(await links.evaluateAll((all) => all.filter((a) => { const r = a.querySelector('.pane').getBoundingClientRect(); return r.right > 20 && r.left < innerWidth - 20; }).length), 3, 'websites in view');
    for (const [label, end] of [['Next project', 6], ['Previous project', 0]]) { const button = page.getByRole('button', { name: label }); while (await button.isEnabled()) { await button.click(); await page.waitForTimeout(450); } yes(await open(end), `${label} does not reach the end`); }
  }
  await links.nth(2).click();
  await page.waitForURL('**/work/robs-tires/');
  await page.goBack();
  await hero(page, ['done', 'resting']);
}, options);
test('opening: pause holds it, and it goes on from there', async (page, go) => {
  await go('');
  await hero(page, ['playing']);
  await page.locator('[data-pause]').click();
  const at = await page.locator('[data-main]').evaluate((v) => v.currentTime); await page.waitForTimeout(600);
  yes(Math.abs(await page.locator('[data-main]').evaluate((v) => v.currentTime) - at) < 0.1, 'still moving');
  await page.getByRole('button', { name: 'Play the opening animation' }).click(); await page.waitForTimeout(700);
  yes(await page.locator('[data-main]').evaluate((v) => v.currentTime) > at + 0.2, 'did not go on');
});
test('opening: a visitor who has seen it gets the finished picture, a reload plays it again', async (page, go) => {
  await go(''); await hero(page, ['playing']);
  await page.locator('[data-start]').click(); await page.waitForURL('**/contact/');
  await page.locator('.header .mark').click(); await page.waitForURL(url); await hero(page, ['done']);
  yes(await page.locator('.sites a').first().isVisible(), 'no links');
  await page.reload(); await hero(page, ['playing']);
});
for (const [name, options, prepare] of [
  ['without its files', { allow: /ERR_FAILED|film/ }, (page) => page.route('**/film/*.mp4', (r) => r.abort())],
  ['when autoplay is refused', {}, (page) => page.addInitScript(() => { HTMLMediaElement.prototype.play = () => Promise.reject(new DOMException('no', 'NotAllowedError')); })],
  ['with reduced motion', still, () => {}],
  ['without WebGL', {}, (page) => page.addInitScript(() => { const real = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (kind, ...rest) { return /webgl/.test(kind) ? null : real.call(this, kind, ...rest); }; })],
]) test(`opening: ${name} there is still a picture and a button`, async (page, go) => {
  const files = []; page.on('request', (r) => /\/film\//.test(r.url()) && files.push(r.url()));
  await prepare(page); await go('');
  await hero(page, name === 'without WebGL' ? ['playing'] : ['done']);
  yes(await inView(page, '[data-start]'), 'Start a project is covered');
  if (name !== 'without WebGL') { yes(await page.locator('.last img').evaluate(async (i) => { await i.decode(); return i.naturalWidth > 300; }), 'no picture'); yes(await page.locator('.sites a').first().isVisible(), 'no links'); }
  if (name === 'with reduced motion') is(files.length, 0, 'film files loaded');
}, options);
/** The button, the title, the controls and every website, and which of them come closer than they may. */
const places = (page) => page.evaluate(() => {
  const box = (e) => { const r = e.getBoundingClientRect(); return { l: r.left, t: r.top, r: r.right, b: r.bottom }; };
  const title = document.createRange(); title.selectNodeContents(document.querySelector('.hero h1').lastChild);
  const line = getComputedStyle(document.querySelector('.hero .foot')).clipPath === 'none'; // upright screens have no line of text
  const all = { button: box(document.querySelector('[data-start]')), ...(line ? { title: box(title), controls: box(document.querySelector('[data-controls]')) } : {}) };
  if (getComputedStyle(document.querySelector('.sites')).visibility === 'visible' && !document.querySelector('.sites li[style*="opacity"]')) document.querySelectorAll('.sites li').forEach((e, i) => { all[`site ${i + 1}`] = box(e.querySelector('.pane')); if (Number(getComputedStyle(e.querySelector('.name')).opacity) > 0.5) all[`caption ${i + 1}`] = box(e.querySelector('.name')); });
  document.querySelectorAll('.hero .turn').forEach((e, i) => { if (e.offsetWidth) all[`arrow ${i + 1}`] = box(e); });
  const names = Object.keys(all), near = [];
  for (let i = 0; i < names.length; i++) for (let j = i + 1; j < names.length; j++) {
    const [a, b] = [all[names[i]], all[names[j]]], room = names[i] === 'button' ? 12 : 0;
    if (a.l < b.r + room && b.l < a.r + room && a.t < b.b + room && b.t < a.b + room && !(names[i][0] === 's' && names[j] === `caption ${names[i].slice(5)}`)) near.push(`${names[i]} and ${names[j]}`);
  }
  const small = [...document.querySelectorAll('.hero :is(.start, .pause, .turn, .every)')].filter((e) => e.offsetWidth && (e.offsetHeight < 44 || (e.offsetWidth < 44))).map((e) => e.className);
  const hero = document.querySelector('.hero').getBoundingClientRect();
  return { near, small, line, gap: (line ? all.title.t : box(document.querySelector('.gallery')).t) - all.button.b, inside: Math.max(...(line ? [all.title.b, all.controls.b] : [box(document.querySelector('.gallery')).b])) <= hero.bottom, wide: document.documentElement.scrollWidth - innerWidth, bottom: hero.bottom, button: all.button };
});
const clear = async (page, when) => { const p = await places(page); is(p.near.join('; '), '', `${when}: touching`); is(p.small.join(', '), '', `${when}: too small to tap`); yes(p.gap >= 16, `${when}: ${p.gap}px between the button and what follows`); yes(p.inside, `${when}: the last line leaves the hero`); is(p.wide, 0, `${when}: page is too wide`); return p; };
for (const [w, h] of [[320, 454], [320, 568], [360, 640], [375, 553], [390, 664], [393, 659], [402, 678], [402, 874], [412, 915], [430, 932], [768, 1024], [844, 390], [1024, 768], [1280, 640], [1366, 768], [1920, 1080], [2560, 1440], [3440, 1440], [1080, 1920]]) test(`opening: everything has its own place at ${w} x ${h}`, async (page, go) => {
  await go('');
  yes(await inView(page, '[data-start]'), 'Start a project is cut off or covered');
  const p = await clear(page, 'at rest');
  is(p.line, w > h && w > 700, 'the line of small text belongs to wide screens only');
  if (w > h) for (const r of await page.locator('.sites .pane').evaluateAll((all) => all.map((a) => a.getBoundingClientRect().toJSON()))) yes(r.left >= 6 && r.right <= w - 6, `a site is cut off: ${r.left} to ${r.right}`);
  yes(p.bottom <= Math.max(h, 700) + 60, `the hero is ${p.bottom} high`);
}, { ...still, viewport: { width: w, height: h } });
for (const [w, h] of [[402, 678], [375, 553], [1366, 768]]) test(`opening: nothing meets while it plays at ${w} x ${h}`, async (page, go) => {
  await go(''); await hero(page, ['playing']);
  const first = (await clear(page, 'at the start')).button;
  await page.evaluate(() => scrollTo(0, 60)); await page.waitForTimeout(200); await clear(page, 'scrolled early'); await page.evaluate(() => scrollTo(0, 0));
  // Toolbars that fold away change the height in the middle of it.
  await page.setViewportSize({ width: w, height: h + 90 }); await page.waitForTimeout(250); await clear(page, 'taller'); await page.setViewportSize({ width: w, height: h });
  await page.waitForFunction(() => document.querySelector('[data-hero]').dataset.state === 'resting', null, { timeout: 25000 });
  const last = (await clear(page, 'at the end')).button; yes(Math.abs(first.t - last.t) < 1 && Math.abs(first.l - last.l) < 1, 'the button moved');
}, { viewport: { width: w, height: h }, ...(w < 700 ? { isMobile: true, hasTouch: true } : {}) });
test('opening: the websites follow a finger, and Start a project and the page still answer to it', async (page, go) => {
  await go(''); const touch = await page.context().newCDPSession(page);
  const row = () => page.locator('.sites').evaluate((e) => e.scrollLeft);
  const swipe = async (x, y, dx, dy) => {
    await touch.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y }] });
    for (let i = 1; i <= 12; i++) { await touch.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x: x + (dx * i) / 12, y: y + (dy * i) / 12 }] }); await page.waitForTimeout(16); }
    // The finger stops before it lets go: a flick would carry the row on for as many websites as it is fast.
    for (let i = 0; i < 6; i++) { await touch.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x: x + dx + (i % 2) * 0.5, y: y + dy }] }); await page.waitForTimeout(30); }
    await touch.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }); await page.waitForTimeout(900);
  };
  await hero(page, ['done', 'resting']);
  is(await page.locator('.sites').evaluate((e) => [getComputedStyle(e).pointerEvents, getComputedStyle(e).overflowX].join()), 'auto,auto', 'a row that iPhones can swipe');
  const box = await page.locator('.sites li').nth(3).boundingBox(), y = box.y + box.height / 3, first = await row();
  await swipe(300, y, -120, 0); const second = await row(); yes(second > first + 80, `swiping left did not move the row: ${first} to ${second}`);
  yes(await page.waitForFunction(() => Math.abs(Number(document.querySelectorAll('.sites li')[4].style.getPropertyValue('--o'))) < 0.05, null, { timeout: 4000 }).then(() => true, () => false), 'the next website is not in the middle');
  await swipe(100, y, 120, 0); yes(Math.abs(await row() - first) < 3, 'swiping right did not bring it back');
  yes(await inView(page, '[data-start]'), 'the row covers Start a project');
  await swipe(200, y, 0, -200); yes(await page.evaluate(() => scrollY) > 100, 'the page does not scroll from the row');
}, { viewport: { width: 402, height: 678 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2, reducedMotion: 'reduce' });
test('selected work: the milkshake shows the flavor that was picked, by keyboard too', async (page, go) => {
  await go(''); const picker = page.locator('[data-flavors]'); await picker.scrollIntoViewIfNeeded();
  const shown = () => page.evaluate(() => [...document.querySelectorAll('.glass [data-flavor].full')].sort((a, b) => b.style.zIndex - a.style.zIndex)[0]?.dataset.flavor);
  await page.waitForTimeout(1300); is(await shown(), undefined, 'nothing pours by itself with reduced motion');
  await picker.locator('label', { hasText: 'Cherry' }).click(); is(await shown(), 'Cherry', 'click');
  await page.keyboard.press('ArrowDown'); is(await shown(), 'Strawberry', 'arrow key');
  yes(await page.locator('.glass .full').evaluateAll((all) => all.every((i) => { const a = i.getBoundingClientRect(), b = i.closest('.picture').getBoundingClientRect(); return Math.abs((a.left - b.left) / b.width - 0.58333) < 0.002 && Math.abs(a.height - b.height) < 1; })), 'the glass does not lie on the picture');
}, { ...phone, reducedMotion: 'reduce' });
test('opening: on a phone the page does not jump, and the row stands still while the websites fly', async (page, go) => {
  await page.addInitScript(() => { window.jump = 0; new PerformanceObserver((l) => l.getEntries().forEach((e) => { window.jump += e.value; })).observe({ type: 'layout-shift', buffered: true }); });
  await go(''); await hero(page, ['playing']); await page.waitForFunction(() => 'out' in document.querySelector('[data-hero]').dataset, null, { timeout: 20000 });
  const at = () => page.locator('.sites').evaluate((e) => e.scrollLeft), first = await at(); let far = 0;
  while (await page.evaluate(() => document.querySelector('[data-hero]').dataset.state === 'playing')) { far = Math.max(far, Math.abs(await at() - first)); await page.waitForTimeout(40); }
  yes(far < 4, `the row moved ${far} px`); await page.waitForTimeout(300);
  const jump = await page.evaluate(() => window.jump); yes(jump < 0.02, `layout shift ${jump}`);
}, { ...phone, viewport: { width: 402, height: 678 } });
test('no arrow is a character that phones draw as an emoji', async (page, go) => {
  for (const path of ['', 'work/', 'services/', 'about/', 'contact/', `work/${slugs[0]}/`]) { await go(path); yes(!/[\u2194-\u21aa\u2b05-\u2b07\u25b6\u25c0\u23e9-\u23fa\u2714\u2716]/.test(await page.evaluate(() => document.body.textContent)), `${path}: an emoji character`); }
}, still);
test('opening: turning the phone, coming back and larger text keep everything apart', async (page, go) => {
  await go(''); await hero(page, ['playing']);
  await page.setViewportSize({ width: 874, height: 402 }); await hero(page, ['done']); await clear(page, 'on its side');
  await page.setViewportSize({ width: 402, height: 678 }); await page.waitForTimeout(300); await clear(page, 'upright again');
  yes(await page.locator('.last img').evaluate((i) => Math.abs(i.naturalWidth / i.naturalHeight - i.clientWidth / i.clientHeight) < 0.03), 'the picture is stretched');
  await page.locator('[data-start]').click(); await page.waitForURL('**/contact/'); await page.goBack(); await hero(page, ['done', 'resting']); await clear(page, 'after coming back');
  for (const size of ['125%', '150%', '200%']) { await page.evaluate((s) => { document.documentElement.style.fontSize = s; }, size); await page.waitForTimeout(150); await clear(page, `text at ${size}`); }
}, { ...phone, viewport: { width: 402, height: 678 } });
test('work: previews change by click and by quick repeated clicks', async (page, go) => {
  await go('work/');
  for (const slug of ['k-bar', 'palma-cutz-studio', 'robs-tires']) await page.locator(`[data-pick="${slug}"]`).click();
  await until(page, () => !document.querySelector('[data-shot="robs-tires"]').hasAttribute('data-idle'));
  await page.waitForTimeout(700);
  is(await page.locator('[data-pick="robs-tires"]').getAttribute('aria-pressed'), 'true', 'pressed');
  is(await page.locator('[data-line]:not([hidden])').getAttribute('data-line'), 'robs-tires', 'caption');
});
test('menu: opens, traps, closes by button, Escape and link', async (page, go) => {
  await go('work/k-bar/');
  const open = page.locator('[data-menu-open]');
  await open.click();
  yes(await page.locator('#menu').isVisible(), 'menu did not open');
  await page.locator('[data-menu-close]').click();
  yes(!(await page.locator('#menu').isVisible()), 'menu did not close');
  await open.click();
  await page.keyboard.press('Escape');
  yes(!(await page.locator('#menu').isVisible()), 'Escape did not close it');
  yes(await open.evaluate((e) => e === document.activeElement), 'focus did not return');
  await open.click();
  await page.locator('#menu .big a', { hasText: 'About' }).click();
  await page.waitForURL('**/about/');
}, phone);
test('keyboard: skip link, then every stop on the work page has a visible focus', async (page, go) => {
  await go('work/');
  await page.keyboard.press('Tab');
  is(await page.evaluate(() => document.activeElement.textContent), 'Skip to content', 'first stop');
  await page.keyboard.press('Enter');
  const seen = new Set();
  for (let i = 0; i < 70; i++) {
    await page.keyboard.press('Tab');
    const at = await page.evaluate(() => {
      const e = document.activeElement;
      if (e === document.body) return null;
      const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
      const under = document.querySelector('.header').getBoundingClientRect();
      const fixed = !!e.closest('.header');
      return { what: `${e.tagName} ${e.getAttribute('aria-label') ?? e.textContent.trim().slice(0, 30)}`, ring: s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) >= 2, size: r.width > 0 && r.height > 0, hidden: !fixed && getComputedStyle(document.querySelector('.header')).position !== 'static' && getComputedStyle(document.querySelector('.header')).position !== 'absolute' && r.bottom < under.bottom && under.top >= 0 };
    });
    if (!at) break;
    seen.add(at.what);
    yes(at.ring && at.size, `no visible focus on ${at.what}`);
    yes(!at.hidden, `header covers ${at.what}`);
  }
  yes(seen.size > 25, `only ${seen.size} stops`);
}, still);

/* The seven scenes */
test('exotic: tint, lights, ride height and bass by keyboard and click', async (page, go) => {
  await go('work/exotic-sound-tint/');
  await page.locator('input[value="factory"][name="shade"]').focus();
  await page.keyboard.press('ArrowRight');
  is(await page.locator('strong[data-name]').textContent(), '70% tint', 'tint name');
  await page.waitForTimeout(800);
  const glass = Number(await page.locator('.glass').evaluate((e) => getComputedStyle(e).opacity));
  yes(Math.abs(glass - 0.74) < 0.02, `glass is ${glass}`);
  await page.locator('[data-switches]').scrollIntoViewIfNeeded();
  await until(page, () => !document.querySelector('[data-switches]').hidden);
  await page.locator('input[name=red]').click();
  await page.locator('input[name=height][value=factory]').check({ force: true });
  await page.locator('[data-pulse]').click();
});
test('princess: pour ends on the still, and can be repeated', async (page, go) => {
  await go('work/princess-restaurant/');
  const state = () => page.locator('[data-box]').getAttribute('data-state');
  await until(page, () => document.querySelector('[data-box]').dataset.state === 'pour');
  await until(page, () => document.querySelector('[data-box]').dataset.state === '');
  is(await page.locator('[data-box] video').evaluate((v) => v.ended), true, 'ended');
  await page.locator('[data-again]').click();
  await until(page, () => document.querySelector('[data-box]').dataset.state === 'pour');
  yes((await state()) === 'pour', 'no replay');
});
test('princess: a failed video leaves the finished shake', async (page, go) => {
  await page.route('**/*.mp4', (route) => route.abort());
  await go('work/princess-restaurant/');
  await page.waitForTimeout(1500);
  is(await page.locator('[data-box]').getAttribute('data-state'), '', 'state');
}, { allow: /ERR_FAILED|mp4/ });
test('robs: turns by button, arrow key and drag; size changes the numbers', async (page, go) => {
  await go('work/robs-tires/');
  await until(page, () => document.querySelector('[data-robs-stage]').dataset.state === 'ready');
  const yaw = () => page.locator('[data-robs-stage]').getAttribute('data-yaw').then(Number);
  await page.locator('[data-wheel=right]').click();
  const one = await yaw();
  await page.keyboard.press('ArrowRight');
  yes((await yaw()) !== one, 'arrow key did not turn it');
  const box = await page.locator('[data-robs-stage] canvas').boundingBox();
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await page.mouse.down(); await page.mouse.move(box.x + box.width / 2 + 160, box.y + box.height / 2, { steps: 6 });
  const two = await yaw(); await page.mouse.up();
  yes(Math.abs(two - one) > 0.2, 'drag did not turn it');
  await page.locator('#s-aspect').selectOption('35');
  is(await page.locator('[data-size]').textContent(), '225/35R17', 'size');
  yes((await page.locator('[data-guide]').textContent()).includes('35% = 79 mm'), 'drawing did not follow');
  await page.locator('[data-wheel=finish]').click();
  is(await page.locator('[data-wheel=finish]').getAttribute('aria-pressed'), 'true', 'finish');
});
test('robs: without WebGL, 73 angles and an honest note', async (page, go) => {
  await page.addInitScript(() => { const real = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (kind, ...rest) { return /webgl/.test(kind) ? null : real.call(this, kind, ...rest); }; });
  await go('work/robs-tires/');
  await until(page, () => document.querySelector('[data-robs-stage]').dataset.viewer === 'angles');
  yes(await page.locator('[data-honest]').isVisible(), 'no note');
  const before = await page.locator('[data-robs-stage]').getAttribute('data-yaw');
  await page.locator('[data-wheel=right]').click();
  yes((await page.locator('[data-robs-stage]').getAttribute('data-yaw')) !== before, 'angles did not turn');
}, { allow: /WebGL|THREE/ });
test('robs: a thumb on the wheel can still scroll the page', async (page, go) => {
  await go('work/robs-tires/');
  await until(page, () => /ready|fallback/.test(document.querySelector('[data-robs-stage]').dataset.state));
  await page.locator('[data-robs-stage] canvas').scrollIntoViewIfNeeded();
  const box = await page.locator('[data-robs-stage] canvas').boundingBox();
  const before = await page.evaluate(() => scrollY);
  const cdp = await page.context().newCDPSession(page);
const [x, y] = [Math.round(box.x + box.width / 2), Math.round(box.y + box.height / 2)];
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y }] });
  for (let i = 1; i <= 16; i++) { await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x, y: y - i * 16 }] }); await page.waitForTimeout(16); }
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
  await page.waitForTimeout(300);
  yes((await page.evaluate(() => scrollY)) > before + 150, 'the wheel swallowed the scroll');
}, phone);
test('exotic: the whole car shows on a phone, and lowered fenders cover the tires', async (page, go) => {
  await go('work/exotic-sound-tint/');
  const [w, h] = await page.locator('.lights .frame').evaluate((e) => [e.clientWidth, e.clientHeight]); yes(Math.abs(w / h - 2) < 0.02, `the picture is cropped: ${w} x ${h}`);
  await page.locator('input[name=height][value=lowered]').check({ force: true }); await page.waitForTimeout(200);
  is(await page.locator('.stance img').evaluateAll((all) => all.map((e) => e.className).filter(Boolean).join()), 'wheels,body', 'what lies on what');
}, { ...phone, reducedMotion: 'reduce' });
test('klines: drops once per tab, replays, then the menu', async (page, go) => {
  await go('work/klines-restaurant/');
  const state = () => page.locator('[data-burger]').getAttribute('data-burger');
  await until(page, () => ['drop', 'still'].includes(document.querySelector('[data-burger]').dataset.burger));
  await page.locator('[data-again]').click();
  is(await state(), 'drop', 'replay');
  await page.waitForTimeout(2300);
  is(await page.locator('.klines .layer').last().evaluate((e) => getComputedStyle(e).translate), 'none', 'top bun is not at rest');
  await page.reload();
  is(await state(), 'still', 'second visit');
  await page.locator('input[name=course][value=breakfast]').check({ force: true });
  yes(await page.getByText('Belgian Waffle').isVisible(), 'breakfast not shown');
  yes(!(await page.getByText('Turkey Club').isVisible()), 'sandwiches still shown');
});
for (const [where, path, open, again] of [['playground', '', '[data-tab=burger]', '[data-drop-again]'], ['klines', 'work/klines-restaurant/', null, '[data-again]']]) test(`burger: every layer falls from above and lands in its place (${where})`, async (page, go) => {
  await go(path); if (open) await page.locator(open).click();
  await page.waitForTimeout(2600);
  const run = await page.evaluate(async (again) => {
    const layers = [...document.querySelectorAll('[data-burger] .layer')], tops = () => layers.map((e) => e.getBoundingClientRect().top + scrollY), rest = tops(), seen = [];
    document.querySelector(again).click(); const start = performance.now();
    while (performance.now() - start < 2600) { await new Promise(requestAnimationFrame); if (document.querySelector('[data-burger]').dataset.burger === 'drop') seen.push(tops()); }
    return { rest, seen, end: tops(), left: layers.map((e) => e.style.translate).join('') };
  }, again);
  is(run.left, '', 'something is left behind on a layer'); is(run.end.map(Math.round).join(), run.rest.map(Math.round).join(), 'where the layers end');
  run.rest.forEach((rest, i) => {
    const all = run.seen.map((tops) => tops[i]), path = all.slice(all.indexOf(Math.min(...all))); yes(path[0] < rest - 200, `layer ${i} does not start above`);
    const landed = path.findIndex((y) => y > rest - 2); yes(landed > 4 && path.slice(1, landed).every((y, k) => y >= path[k] - 12), `layer ${i} does not fall evenly`);
  });
}, phone);
test('klines: slow pictures show the finished burger instead', async (page, go) => {
  await page.route(/patty-upper.*webp/, async (route) => { await new Promise((r) => setTimeout(r, 2500)); await route.continue(); });
  await go('work/klines-restaurant/', { waitUntil: 'commit' });
  await page.waitForSelector('[data-burger=still]', { timeout: 12000 });
});
test('palma: filter, open, step, choose and book without sending', async (page, go) => {
  const sent = [];
  page.on('request', (request) => request.method() !== 'GET' && sent.push(request.url()));
  await go('work/palma-cutz-studio/');
  await page.locator('input[name=length][value=long]').check({ force: true });
  await page.waitForTimeout(700);
  is(await page.locator('.cuts li:visible').count(), 4, 'long hair');
  const first = page.locator('[data-cut=balayage]');
  await first.click();
  await page.waitForTimeout(800);
  is(await page.locator('[data-title]').textContent(), 'Balayage', 'open');
  await page.keyboard.press('ArrowRight');
  is(await page.locator('[data-title]').textContent(), 'Updo', 'arrow key');
  await page.locator('[data-step="-1"]').click();
  is(await page.locator('[data-count]').textContent(), '1 of 4', 'count');
  await page.keyboard.press('Escape');
  await page.waitForTimeout(700);
  yes(await first.evaluate((e) => e === document.activeElement), 'focus did not return to the picture');
  await first.click(); await page.waitForTimeout(800); await page.keyboard.press('ArrowRight');
  await page.locator('[data-pick]').click();
  is(await page.locator('[data-out=service]').textContent(), 'Elegant Updo', 'service');
  is(await page.locator('[data-out=price]').textContent(), '$80+', 'price');
  await page.locator('input[name=day][value=Saturday]').check({ force: true });
  await page.locator('[data-book]').click();
  yes((await page.locator('[data-done]').textContent()).includes('Nothing was sent'), 'no honest ending');
  is(sent.length, 0, 'requests sent');
});
test('k-bar: build an order, stamp it, pause the strip', async (page, go) => {
  await go('work/k-bar/');
  await page.locator('input[value=Pancakes]').click();
  is(await page.locator('[data-list] li').count(), 3, 'items');
  await page.locator('input[value=Club]').click();
  yes(await page.locator('input[value="French Toast"]').isDisabled(), 'more than four allowed');
  await page.locator('[data-stamp]').click();
  await page.waitForTimeout(800);
  is(await page.locator('.kbar .stamp').evaluate((e) => getComputedStyle(e).opacity), '1', 'stamp');
  await page.locator('[data-pause]').click();
  is(await page.locator('.kbar .track').evaluate((e) => getComputedStyle(e).animationPlayState), 'paused', 'strip');
  is(await page.locator('[data-strip] ul li').count(), 5, 'facts read once');
});
test('village: search stays in reach, filters, clears, switches sides', async (page, go) => {
  await go('work/village-store-diner/');
  await page.locator('[data-course]').nth(3).scrollIntoViewIfNeeded();
  const bar = await page.locator('.reach').boundingBox();
  yes(bar.y >= 0 && bar.y < 80, `search bar is at ${bar.y}`);
  await page.locator('#dish').fill('breakfast');
  yes(await page.getByText('Pancakes', { exact: true }).isVisible(), 'pancakes missing');
  is(await page.locator('[data-course]:visible').count(), 1, 'sections left');
  await page.locator('#dish').fill('zzz');
  await page.locator('[data-clear]').click();
  is(await page.locator('#dish').inputValue(), '', 'cleared');
  await page.locator('input[name=side][value=store]').check({ force: true });
  yes(await page.getByText('Local honey').isVisible(), 'store not shown');
}, phone);

/* Preferences and failures */
test('motion: on by default, no switch, follows the device while open', async (page, go) => {
  await go('');
  const state = () => page.evaluate(() => /\b(motion|still)\b/.exec(document.documentElement.className)[1]);
  is(await state(), 'motion', 'at first');
  is(await page.locator('[data-motion-toggle]').count(), 0, 'switches');
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await until(page, () => document.documentElement.classList.contains('still'));
  await hero(page, ['done']);
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  await until(page, () => document.documentElement.classList.contains('motion'));
});
test('home: seven parts in order, and the note about concepts is on Terms', async (page, go) => {
  await go('');
  const text = await page.locator('body').innerText();
  yes(!/commissioned|endorsed|trusted by/i.test(text), 'old lines are still there');
  yes(!/"@type":\s*"Person"|name="author"/i.test(await page.content()), 'a personal name is on the page');
  const heads = await page.$$eval('main h1, main h2', (all) => all.map((h) => h.textContent.trim() || h.querySelector('img')?.alt));
  const wanted = ['fairmore.tech. Independent web design & development', 'Selected work', 'Don’t just look. Try it.', 'Built around your business.', 'From first conversation to launch', 'Every business deserves its own website.', 'See what your business could look like online.'];
  is(heads.map((h) => h.replace(/\u00a0/g, ' ')).join(' | '), wanted.join(' | '), 'headings');
  await go('terms/');
  yes(/None was commissioned/.test(await page.locator('main').innerText()), 'the note is missing on Terms');
}, still);
for (const [from, link, words] of [['', 'Request a free demo', 'free homepage'], ['', 'Ask about a new website', 'new website'], ['services/', 'Request a free demo', 'free homepage'], ['services/', 'Ask about a redesign', 'redesign'], ['services/', 'Ask about a custom feature', 'custom']]) {
  test(`inquiry: "${link}" on /${from} fills in the contact form`, async (page, go) => {
    await go(from);
    await page.getByRole('link', { name: link }).first().click();
    await page.waitForURL('**/contact/**');
    yes((await page.locator('#f-about').inputValue()).toLowerCase().includes(words), `not filled in: ${await page.locator('#f-about').inputValue()}`);
  }, still);
}

/* The rest of the home page */
test('playground: five pieces, one at a time, by click and arrow keys', async (page, go) => {
  await go('');
  const tab = (id) => page.locator(`#tab-${id}`);
  await tab('wheel').scrollIntoViewIfNeeded();
  await until(page, () => /ready|fallback/.test(document.querySelector('[data-wheel-stage]').dataset.state ?? ''));
  const yaw = () => page.locator('[data-wheel-stage]').getAttribute('data-yaw').then(Number);
  const before = await yaw();
  await page.locator('[data-wheel-do="right"]').click(); await page.waitForTimeout(500);
  yes((await yaw()) !== before, 'the wheel did not turn');
  await tab('tint').click();
  await page.locator('[name="play-shade"][value="20%"]').check({ force: true }); await page.waitForTimeout(800);
  yes(Math.abs(Number(await page.locator('.tint .glass').evaluate((e) => getComputedStyle(e).opacity)) - 0.19) < 0.02, 'the glass did not change');
  await tab('shake').click();
  await until(page, () => document.querySelector('#toy-shake [data-state="pour"], #toy-shake[data-state="pour"]'));
  await tab('burger').click();
  await until(page, () => document.querySelector('#toy-burger').dataset.burger === 'drop');
  await page.keyboard.press('ArrowRight');
  is(await tab('cuts').getAttribute('aria-selected'), 'true', 'arrow key');
  is(await page.locator('[data-toy]:visible').count(), 1, 'pieces on stage');
  await page.locator('[name="look"][value="updo"]').check({ force: true });
  await until(page, () => document.querySelector('[data-look="updo"]').hasAttribute('data-shown'));
  is(await page.locator('[data-look][data-shown]').count(), 1, 'photographs shown');
  yes(/evening/.test(await page.locator('[data-look-note]').textContent()), 'the note did not change');
});
test('services: the three demonstrations work', async (page, go) => {
  await go('services/');
  const edge = page.locator('[data-edge]');
  await edge.focus();
  for (let i = 0; i < 20; i++) await page.keyboard.press('ArrowRight');
  is(await page.locator('[data-compare]').evaluate((e) => e.style.getPropertyValue('--at')), '70%', 'before and after');
  await page.locator('[data-mug]').scrollIntoViewIfNeeded();
  await until(page, () => document.querySelector('[data-wait]').hidden);
  await page.locator('[data-words]').fill('Hollow Hill');
  await page.locator('[data-mug] input[value="Moss"]').check({ force: true });
  await page.locator('[data-turn]').click();
});
test('home: services open one at a time', async (page, go) => {
  await go('');
  await page.getByRole('button', { name: 'Website redesign' }).click();
  is(await page.locator('[data-service][data-open]').getAttribute('data-service'), 'redesign', 'open');
  is(await page.locator('[data-compare]:visible').count(), 1, 'its demonstration');
}, still);
for (const w of [320, 390, 768, 1440]) test(`redesign slider: whole at both ends, by drag and by key, at ${w}`, async (page, go) => {
  await go('services/');
  const pair = page.locator('[data-compare] .pair'); await pair.scrollIntoViewIfNeeded();
  const box = await pair.boundingBox();
  const inside = () => page.evaluate(() => { const p = document.querySelector('[data-compare] .pair').getBoundingClientRect(); return [...document.querySelectorAll('[data-compare] :is(.after p, .go span, .before p, .grip)')].filter((e) => { const r = e.getBoundingClientRect(); return r.width && (r.left < p.left - 1 || r.right > p.right + 1 || r.top < p.top - 1 || r.bottom > p.bottom + 1 || e.scrollWidth > e.clientWidth + 1); }).map((e) => e.className || e.textContent); });
  await page.mouse.move(box.x + box.width / 2, box.y + 40); await page.mouse.down();
  for (const share of [0.25, 0, 0.75, 1]) { await page.mouse.move(box.x + box.width * share, box.y + 60, { steps: 4 }); await until(page, (at) => Math.round(parseFloat(document.querySelector('[data-compare]').style.getPropertyValue('--at'))) === at, share * 100); is((await inside()).join(), '', 'cut off'); }
  await page.mouse.up();
  is((await pair.boundingBox()).height, box.height, 'height changed');
  await page.keyboard.press('Home'); is(await page.locator('[data-edge]').inputValue(), '0', 'Home key');
}, { viewport: { width: w, height: 900 } });
test('studio: the sample page answers its own width', async (page, go) => {
  await go('');
  await page.locator('[data-width]').evaluate((e) => { e.value = '0'; e.dispatchEvent(new Event('input')); });
  is(await page.locator('[data-size]').textContent(), '360 px', 'width'); is(await page.locator('.shop .nav').evaluate((e) => getComputedStyle(e).display), 'none', 'phone layout');
}, still);
test('analytics: with no ID there is no notice, no cookie and no request', async (page, go) => {
  const out = []; page.on('request', (r) => /google/.test(r.url()) && out.push(r.url()));
  await go(''); await page.waitForTimeout(800);
  is(await page.locator('[data-consent]').count(), 0, 'notice'); is(await page.locator('[data-consent-open]').count(), 0, 'preferences'); is((await page.context().cookies()).length, 0, 'cookies'); is(out.length, 0, 'requests');
});
test('home: without WebGL every part still has its picture', async (page, go) => {
  await page.addInitScript(() => { const real = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (kind, ...rest) { return /webgl/.test(kind) ? null : real.call(this, kind, ...rest); }; });
  await go('');
  await page.locator('#tab-wheel').scrollIntoViewIfNeeded();
  await until(page, () => document.querySelector('[data-wheel-stage]').dataset.frame);
  const before = await page.locator('[data-wheel-stage]').getAttribute('data-yaw');
  await page.locator('[data-wheel-do="right"]').click();
  yes((await page.locator('[data-wheel-stage]').getAttribute('data-yaw')) !== before, 'the angles did not turn');
}, { allow: /WebGL|THREE/ });
test('reduced motion: everything is finished at once', async (page, go) => {
  for (const path of pages) {
    await go(path);
    await page.waitForTimeout(200);
    is(await page.evaluate(() => document.getAnimations().filter((a) => a.playState === 'running').length), 0, `running animations on /${path}`);
  }
}, still);
for (const path of pages) test(`no JavaScript /${path}: content and links are there`, async (page, go) => {
  await go(path);
  yes(await page.locator('h1').isVisible(), 'h1 is hidden');
  yes(await page.locator('main a[href]').first().isVisible(), 'no links');
  is(await page.locator('.js-only:visible').count(), 0, 'dead controls shown');
  if (path.includes('klines')) yes(await page.getByText('Belgian Waffle').isVisible(), 'menu is hidden');
  if (path.includes('klines')) is(await page.locator('.burger').evaluate((e) => getComputedStyle(e).visibility), 'visible', 'burger');
}, { javaScriptEnabled: false });
test('contact: checks, failure keeps everything, retry sends once', async (page, go) => {
  const sent = [];
  await page.route(/formspree\.io\/f\//, (route) => { sent.push(route.request().postData()); return route.fulfill({ status: sent.length === 1 ? 500 : 200, headers: { 'access-control-allow-origin': '*' }, body: '{}' }); });
  await go('contact/');
  await page.locator('[data-send]').click();
  yes(await page.locator('#f-name').evaluate((e) => e === document.activeElement), 'focus not on the first problem');
  is(await page.locator('[data-error]:not(:empty)').count(), 3, 'messages');
  await page.locator('#f-name').fill('Test Person'); await page.locator('#f-email').fill('test@example'); await page.locator('#f-about').fill('A menu people can search.');
  await page.locator('[data-send]').click();
  is(await page.locator('[data-error]:not(:empty)').count(), 1, 'email message');
  is(sent.length, 0, 'sent before it was right');
  await page.locator('#f-email').fill('test@example.com');
  await page.locator('[data-send]').click();
  await until(page, () => document.querySelector('[data-status]').dataset.tone === 'bad');
  is(await page.locator('#f-about').inputValue(), 'A menu people can search.', 'words kept');
  is(await page.locator('[data-send]').textContent(), 'Try again', 'button');
  await page.locator('[data-send]').click();
  await until(page, () => document.querySelector('[data-status]').dataset.tone === 'good');
  is(sent.length, 2, 'requests');
  yes(['Test Person', 'test@example.com', 'A menu people can search.'].every((text) => sent[1].includes(text)), 'something was not sent');
}, { ...still, allow: /500/ });

/* Run, a few at a time */
const [part, parts] = (process.env.SHARD ?? '1/1').split('/').map(Number);
const queue = tests.filter(({ name }) => !only || new RegExp(only).test(name)).filter((_, i) => i % parts === part - 1);
const results = [];
const work = async () => {
  for (let next = queue.shift(); next; next = queue.shift()) {
    const { name, run, options: { allow, ...options } } = next;
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, ...options });
    // No test may ever reach the real form.
    await context.route(/formspree\.io\/f\//, (route) => route.abort());
    const page = await context.newPage();
    page.setDefaultTimeout(12000);
    const errors = [];
    page.on('pageerror', (error) => errors.push(`uncaught ${error.message} ${error.stack?.split('\n')[1] ?? ''}`));
    page.on('console', (message) => message.type() === 'error' && errors.push(message.text()));
    const start = Date.now();
    let problem = '';
    try {
      await run(page, (path, how) => page.goto(url + path, how));
      const left = errors.filter((text) => !allow?.test(text));
      if (left.length) problem = `console: ${left.join(' | ')}`;
    } catch (error) { problem = error.message.split('\nCall log')[0]; }
    await context.close();
    results.push({ name, problem, ms: Date.now() - start });
    console.log(`${problem ? 'FAIL' : 'ok  '} ${name}${problem ? `\n     ${problem}` : ''}`);
  }
};
await Promise.all(Array.from({ length: 5 }, work));
await browser.close(); close();
const failed = results.filter(({ problem }) => problem).length;
console.log(`\n${results.length - failed} of ${results.length} passed`);
if (!only) { mkdirSync('qa/out', { recursive: true }); writeFileSync('qa/out/results.json', JSON.stringify(results, null, 1)); }
process.exit(failed ? 1 : 0);
