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
    if (path === '') is(title, 'Nuvora Web Studio | Web Design & Development by Youssef Naguib', 'title');
    if (/^work\/./.test(path)) is(title, `${names[slugs.indexOf(path.split('/')[1])]} | Nuvora Web Studio`, 'title');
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
test('home: leave before the entrance ends, open a project, then Back twice', async (page, go) => {
  await go('');
  await page.getByRole('link', { name: 'View my work' }).click();
  await page.waitForURL('**/work/');
  await page.locator('[data-open="robs-tires"]').click();
  await page.waitForURL('**/work/robs-tires/');
  await page.goBack();
  await page.waitForURL('**/work/');
  await page.goBack();
  await page.waitForURL(url);
  yes(!(await page.evaluate(() => document.documentElement.classList.contains('intro'))), 'the entrance must not play again');
  yes(await page.locator('[data-word] img, [data-word] canvas').first().isVisible(), 'wordmark is gone');
  await page.goForward(); await page.goForward(); await page.waitForURL('**/work/robs-tires/'); await page.reload();
  is(await page.locator('h1').textContent(), 'Rob’s Tires', 'refresh');
});
test('home: entrance settles, then the projects take turns', async (page, go) => {
  await go('');
  await until(page, () => !/intro|playing/.test(document.documentElement.className));
  yes((await page.locator('[data-crops]').boundingBox()).height > 200, 'the stage has no height');
  await page.waitForFunction(() => document.querySelector('[data-key="1"]').getAttribute('aria-pressed') === 'true', null, { timeout: 15000 });
  await until(page, () => document.querySelector('[data-line]:not([hidden])').textContent.includes('Princess'));
  await page.waitForTimeout(1400);
  is(await page.locator('[data-slide]:not([data-idle])').count(), 1, 'pictures left on the stage');
});
test('home: letters choose a project, Pause holds it', async (page, go) => {
  await go('');
  await until(page, () => 'rest' in document.querySelector('[data-word]').dataset);
  await page.locator('[data-hold]').click();
  is(await page.locator('[data-hold]').textContent(), 'Play', 'button');
  for (const key of [5, 2, 6]) await page.locator(`[data-key="${key}"]`).click();
  await until(page, () => !document.querySelector('[data-slide="6"]').hasAttribute('data-idle'));
  await until(page, () => document.querySelector('[data-line]:not([hidden])').textContent.includes('Village'));
  await page.mouse.move(5, 5);
  await page.waitForTimeout(6500);
  is(await page.locator('[data-key="6"]').getAttribute('aria-pressed'), 'true', 'moved on while paused');
});
test('home: the logo is a whole, plain picture while scrolling', async (page, go) => {
  await go('');
  await until(page, () => 'rest' in document.querySelector('[data-word]').dataset);
  await page.mouse.move(400, 500); await page.mouse.wheel(0, 90);
  await page.waitForTimeout(700);
  const seen = await page.evaluate(() => [scrollY, getComputedStyle(document.querySelector('[data-word] canvas')).visibility, getComputedStyle(document.querySelector('[data-word] img')).opacity]);
  yes(seen[0] > 20, 'did not scroll'); is(seen[1], 'hidden', 'live metal'); is(seen[2], '1', 'picture');
  await page.mouse.wheel(0, -400); await page.waitForTimeout(500);
  is(await page.evaluate(() => getComputedStyle(document.querySelector('[data-word] canvas')).visibility), 'visible', 'metal back at the top');
});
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
  yes(await page.locator('[data-word] img, [data-word] canvas').first().isVisible(), 'wordmark is gone');
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  await until(page, () => document.documentElement.classList.contains('motion'));
});
test('home: nine parts in order, and the note about concepts is on Terms', async (page, go) => {
  await go('');
  const text = await page.locator('body').innerText();
  yes(!/commissioned|endorsed|trusted by/i.test(text), 'old lines are still there');
  const heads = await page.$$eval('main h1, main h2', (all) => all.map((h) => h.textContent.trim() || h.querySelector('img')?.alt));
  const wanted = ['Nuvora', 'Websites built to be experienced.', 'From concept to reality.', 'Selected work', 'Don’t just look. Try it.', 'Built around your business.', 'How it goes', 'The person behind Nuvora.', 'Let’s build something worth visiting.'];
  is(heads.map((h) => h.replace(/\u00a0/g, ' ').replace('Nuvora Web Studio', 'Nuvora')).join(' | '), wanted.join(' | '), 'headings');
  await go('terms/');
  yes(/None was commissioned/.test(await page.locator('main').innerText()), 'the note is missing on Terms');
}, still);
for (const [from, link, words] of [['', 'Get a free demo', 'free homepage'], ['', 'Request a free demo', 'free homepage'], ['', 'Ask about a new website', 'new website'], ['services/', 'Request a free demo', 'free homepage'], ['services/', 'Ask about a redesign', 'redesign'], ['services/', 'Ask about a custom feature', 'custom']]) {
  test(`inquiry: "${link}" on /${from} fills in the contact form`, async (page, go) => {
    await go(from);
    await page.getByRole('link', { name: link }).first().click();
    await page.waitForURL('**/contact/**');
    yes((await page.locator('#f-about').inputValue()).toLowerCase().includes(words), `not filled in: ${await page.locator('#f-about').inputValue()}`);
  }, still);
}

/* The film */
const filmAt = (page, share) => page.evaluate((share) => { const f = document.querySelector('[data-film]'); const p = f.querySelector('[data-pin]'); scrollTo({ top: f.getBoundingClientRect().top + scrollY - parseFloat(getComputedStyle(p).top) + share * (f.offsetHeight - p.offsetHeight), behavior: 'instant' }); }, share);
const filmFrame = (page, low, high) => until(page, ([low, high]) => { const n = Number(document.querySelector('[data-film]').dataset.frame ?? -1); return n >= low && n <= high; }, [low, high]);
for (const [name, options] of [['desktop', {}], ['phone', phone]]) test(`film: follows the scroll forward and back on a ${name}, and ends on seven links`, async (page, go) => {
  await go('');
  await filmAt(page, 0.45); await filmFrame(page, 138, 150);
  await filmAt(page, 0.2); await filmFrame(page, 58, 70);
  await filmAt(page, 0.95); await filmFrame(page, 284, 287);
  await until(page, () => document.querySelector('[data-film]').hasAttribute('data-done'));
  const links = page.locator('[data-wall] a');
  is(await links.count(), 7, 'panels');
  for (let i = 0; i < 7; i++) {
    const hit = await links.nth(i).evaluate((a) => { const r = a.querySelector('img').getBoundingClientRect(); return r.left >= -1 && r.right <= innerWidth + 1 && r.top >= 0 && r.bottom <= innerHeight && a.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2)); });
    yes(hit, `panel ${i + 1} is cut off or covered`);
  }
  await links.nth(2).click();
  await page.waitForURL('**/work/robs-tires/');
}, options);
test('film: plays in 10 to 14 seconds, a wheel turn stops it, and it can be replayed', async (page, go) => {
  await go('');
  await filmAt(page, 0); await filmFrame(page, 0, 3);
  const button = page.locator('[data-play]');
  const start = Date.now();
  await button.click();
  await page.waitForFunction(() => document.querySelector('[data-film]').hasAttribute('data-done'), null, { timeout: 20000 });
  const seconds = (Date.now() - start) / 1000;
  yes(seconds > 10 && seconds < 14.5, `took ${seconds} s`);
  await until(page, () => document.querySelector('[data-play]').textContent === 'Replay the film');
  await button.click();
  await filmFrame(page, 8, 80);
  await page.mouse.move(500, 400); await page.mouse.wheel(0, 40);
  await until(page, () => document.querySelector('[data-play]').textContent === 'Play the film');
  const at = await page.evaluate(() => scrollY); await page.waitForTimeout(700);
  yes(Math.abs((await page.evaluate(() => scrollY)) - at) < 60, 'it kept scrolling');
});
test('film: Skip goes to the work', async (page, go) => {
  await go('');
  await filmAt(page, 0.1);
  await page.getByRole('link', { name: 'Skip to the work' }).click();
  await until(page, () => Math.abs(document.querySelector('#selected').getBoundingClientRect().top - 88) < 60);
});
test('film: without its files the pictures and the links remain', async (page, go) => {
  await page.route('**/film/*.data', (route) => route.abort());
  await go('');
  await filmAt(page, 0.95);
  await until(page, () => document.querySelector('[data-film]').hasAttribute('data-done'));
  yes(await page.locator('[data-wall] a').first().isVisible(), 'no links');
}, { allow: /ERR_FAILED|film/ });
test('film: with reduced motion it is one finished picture with its links', async (page, go) => {
  const asked = [];
  page.on('request', (request) => /film\/.*data/.test(request.url()) && asked.push(request.url()));
  await go('');
  yes((await page.locator('[data-film]').boundingBox()).height < 900, 'the long scroll is still there');
  yes(await page.locator('[data-wall] a').first().isVisible(), 'no links');
  await page.waitForTimeout(3500);
  is(asked.length, 0, 'film files loaded');
}, still);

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
  await page.locator('[data-cut="1"]').click(); await page.waitForTimeout(900);
  yes((await page.locator('[data-strip]').evaluate((e) => e.scrollLeft)) > 100, 'the haircuts did not move');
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
test('home: the closing N is drawn in 3D and follows the pointer', async (page, go) => {
  await go('');
  await page.locator('[data-closing]').evaluate((e) => e.scrollIntoView());
  await until(page, () => 'ready' in document.querySelector('[data-closing]').dataset);
  await page.waitForTimeout(1800);
  const shot = () => page.locator('[data-closing] canvas').screenshot();
  await page.mouse.move(200, 300); await page.waitForTimeout(1500); const one = await shot();
  await page.mouse.move(1300, 700); await page.waitForTimeout(1500);
  yes(Buffer.compare(one, await shot()) !== 0, 'the light did not move');
});
test('home: without WebGL every part still has its picture', async (page, go) => {
  await page.addInitScript(() => { const real = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (kind, ...rest) { return /webgl/.test(kind) ? null : real.call(this, kind, ...rest); }; });
  await go('');
  await page.locator('[data-closing]').evaluate((e) => e.scrollIntoView());
  await page.waitForTimeout(1500);
  is(await page.locator('[data-closing] img').evaluate((e) => getComputedStyle(e).opacity), '1', 'closing picture');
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
