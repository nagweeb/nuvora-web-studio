// Is the site ready for a domain of its own? Builds it for a made-up one, serves it the way Cloudflare would, and checks the pages that forward from the old address.
import { execSync } from 'node:child_process';
import { cpSync, existsSync, readFileSync, readdirSync, rmSync, statSync } from 'node:fs';
import { createServer } from 'node:http';
import { join } from 'node:path';
import { chromium } from 'playwright-core';
import worker from '../cloudflare/worker.js';
const SITE = 'https://example.com', OUT = '.test-domain', fail = [];
const yes = (ok, what) => { console.log(ok ? 'ok  ' : 'FAIL', what); if (!ok) fail.push(what); };
const env = { ...process.env, SITE_URL: SITE, BASE_PATH: '/', WORKERS_CI: '1' };
execSync(`npx astro build --outDir ${OUT} --silent`, { stdio: 'inherit', env });
const files = readdirSync(OUT, { recursive: true }).map((f) => f.replaceAll('\\', '/')).filter((f) => statSync(join(OUT, f)).isFile());
const text = (f) => readFileSync(join(OUT, f), 'utf8'), pages = files.filter((f) => f.endsWith('index.html'));
yes(pages.every((f) => /village/.test(f) ? /name="robots" content="noindex"/.test(text(f)) : text(f).includes(`<link rel="canonical" href="${SITE}/${f.replace('index.html', '')}"`)), `canonical address on ${pages.length} pages`);
yes(pages.every((f) => text(f).includes(`property="og:url" content="${SITE}/`) && text(f).includes(`property="og:image" content="${SITE}/`)), 'share address and picture');
yes(!files.some((f) => /\.(html|js|css|xml|txt)$/.test(f) && /nagweeb\.github\.io\/nuvora|localhost|"\/nuvora-web-studio/.test(text(f))), 'the old address is nowhere');
yes(text('robots.txt').includes(`Sitemap: ${SITE}/sitemap-index.xml`) && text('robots.txt').includes('Allow: /'), 'robots.txt at the root names the sitemap');
const listed = [...text('sitemap-0.xml').matchAll(/<loc>(.*?)<\/loc>/g)].map((m) => m[1]);
yes(listed.length === pages.length - 1 && listed.every((u) => u.startsWith(`${SITE}/`) && existsSync(join(OUT, new URL(u).pathname, 'index.html'))), `sitemap lists ${listed.length} pages that exist`);
yes(JSON.parse(text('index.html').match(/ld\+json">(.*?)<\/script>/)[1])['@graph'].every((g) => g.url === `${SITE}/`), 'structured data');
yes(/served by Cloudflare/.test(text('privacy/index.html')), 'the privacy page names the new host');
yes(files.includes('_headers') && text('_redirects').includes('/nuvora-web-studio/* /:splat 301'), 'rules for the host');
yes(files.every((f) => statSync(join(OUT, f)).size < 25 * 1024 * 1024) && files.length < 20000, `${files.length} files, none over the host's 25 MB`);

const types = { html: 'text/html', js: 'text/javascript', css: 'text/css', svg: 'image/svg+xml', mp4: 'video/mp4', xml: 'application/xml', txt: 'text/plain' };
/* Cloudflare's own behavior: always the whole file, whatever part was asked for. */
const ASSETS = { fetch: async (request) => { let path = decodeURIComponent(new URL(request.url).pathname); if (path.endsWith('/')) path += 'index.html'; const at = join(OUT, path), there = existsSync(at) && statSync(at).isFile(), body = readFileSync(there ? at : join(OUT, '404.html')); return new Response(request.method === 'HEAD' ? null : body, { status: there ? 200 : 404, headers: { 'content-type': there ? types[path.split('.').pop()] ?? 'application/octet-stream' : 'text/html', 'content-length': String(body.length), etag: '"one"' } }); } };
const film = '/film/mid-film-s-h264.mp4', all = readFileSync(join(OUT, film));
const ask = (headers = {}, method = 'GET', path = film) => worker.fetch(new Request(SITE + path, { headers, method }), { ASSETS });
const part = async (range, from, to) => { const r = await ask({ range }); return r.status === 206 && r.headers.get('content-range') === `bytes ${from}-${to}/${all.length}` && Buffer.from(await r.arrayBuffer()).equals(all.subarray(from, to + 1)); };
yes(await part('bytes=0-1', 0, 1) && await part('bytes=500-', 500, all.length - 1) && await part('bytes=-100', all.length - 100, all.length - 1) && await part(`bytes=10-${all.length * 2}`, 10, all.length - 1), 'film: the parts Safari asks for');
yes((await ask()).status === 200 && (await ask({}, 'HEAD')).status === 200 && (await ask({ range: 'bytes=99999999-' })).status === 416 && (await ask({ range: 'bytes=0-1', 'if-range': '"old"' })).status === 200 && (await ask({}, 'GET', '/film/none.mp4')).status === 404, 'film: whole, header only, out of range, changed file, missing file');
const config = JSON.parse(readFileSync('wrangler.jsonc', 'utf8').replace(/^\s*\/\/.*$/gm, '')), first = config.assets.run_worker_first.map((p) => new RegExp(`^${p.replaceAll('.', '\\.').replaceAll('*', '.*')}$`));
yes(files.filter((f) => f.endsWith('.mp4')).every((f) => first.some((r) => r.test(`/${f}`))), 'every film goes through it');

const server = createServer(async (q, a) => { const url = `http://${q.headers.host}${q.url}`, request = new Request(url, { method: q.method, headers: q.headers.range ? { range: q.headers.range } : {} }), r = first.some((x) => x.test(new URL(url).pathname)) ? await worker.fetch(request, { ASSETS }) : await ASSETS.fetch(request); a.writeHead(r.status, Object.fromEntries(r.headers)); a.end(Buffer.from(await r.arrayBuffer())); }).listen(0, '127.0.0.1');
await new Promise((done) => server.once('listening', done)); const at = `http://127.0.0.1:${server.address().port}`;
const browser = await chromium.launch({ channel: 'chrome', headless: true }), page = await browser.newPage({ viewport: { width: 390, height: 844 } }), bad = [];
page.on('pageerror', (e) => bad.push(e.message)); page.on('response', (r) => r.status() >= 400 && bad.push(`${r.status()} ${r.url()}`));
await page.goto(`${at}/`); yes(await page.waitForFunction(() => document.querySelector('[data-hero]').dataset.state === 'resting', null, { timeout: 25000 }).then(() => true, () => false), 'the opening plays to its end');
const links = new Set(); for (const f of pages) { await page.goto(`${at}/${f.replace('index.html', '')}`); (await page.$$eval('a[href]', (a) => a.map((x) => x.href.split('#')[0]))).filter((u) => u.startsWith(at)).forEach((u) => links.add(u)); await page.waitForTimeout(150); }
for (const u of links) if ((await fetch(u)).status !== 200) bad.push(`link ${u}`);
yes(bad.length === 0, `${pages.length} pages and ${links.size} links work at the root of a domain ${bad.slice(0, 4).join(', ')}`);

/* The old address, once it only forwards. The script works on dist/, so it runs in a copy. */
const old = '.test-domain-old'; rmSync(old, { recursive: true, force: true }); cpSync(OUT, `${old}/dist`, { recursive: true });
execSync(`node ../scripts/forward.mjs ${SITE} /nuvora-web-studio`, { cwd: old, stdio: 'inherit' });
const left = readdirSync(`${old}/dist`, { recursive: true }).filter((f) => statSync(join(old, 'dist', f)).isFile());
yes(left.length === pages.length + 1 && left.every((f) => f.endsWith('.html')), 'only forwarding pages are left at the old address');
await page.route(`${SITE}/**`, (route) => route.fulfill({ contentType: 'text/html', body: 'new' }));
await page.route('https://old.example/**', (route) => { let p = new URL(route.request().url()).pathname.replace('/nuvora-web-studio/', ''); if (p === '' || p.endsWith('/')) p += 'index.html'; const f = join(old, 'dist', p), there = existsSync(f); return route.fulfill({ status: there ? 200 : 404, contentType: 'text/html', body: readFileSync(there ? f : join(old, 'dist/404.html')) }); });
const lands = async (from) => { await page.goto(`https://old.example/nuvora-web-studio/${from}`).catch(() => {}); await page.waitForURL(`${SITE}/**`, { timeout: 5000 }).catch(() => {}); return page.url(); };
for (const path of ['', 'work/robs-tires/', 'contact/?about=demo#main', 'never/was/here']) { const to = await lands(path); yes(to === `${SITE}/${path}`, `old /${path} lands on ${to}`); }
rmSync(old, { recursive: true, force: true }); rmSync(OUT, { recursive: true, force: true });
await browser.close(); server.close(); console.log(fail.length ? `${fail.length} failed` : 'all passed'); process.exit(fail.length ? 1 : 0);
