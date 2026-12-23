// After the move, the old address on GitHub Pages only sends people on: node scripts/forward.mjs https://new-domain
// Turns every page in dist/ into one that forwards to the same page on the new domain, and removes everything else. GitHub Pages cannot send a real 301; search engines treat an instant refresh like one.
import { readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { join, relative } from 'node:path';
const to = new URL('/', process.argv[2]).href, old = (process.argv[3] ?? '').replace(/\/*$/, '');
if (!to.startsWith('https://')) throw new Error('The new address must start with https://');
const files = readdirSync('dist', { recursive: true }).map((f) => join('dist', f)).filter((f) => statSync(f).isFile());
const page = (url, script) => `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Nuvora Web Studio has moved</title>
<link rel="canonical" href="${url}">
<script>${script}</script>
<meta http-equiv="refresh" content="0; url=${url}">
<style>body{margin:0;min-height:100vh;display:grid;place-items:center;background:#050506;color:#e7e9ed;font:1.125rem/1.5 system-ui,sans-serif}a{color:inherit}</style></head>
<body><p>Nuvora Web Studio has moved to <a href="${url}">${new URL(to).host}</a>.</p></body></html>
`;
let pages = 0;
for (const file of files) {
  const path = relative('dist', file).replaceAll('\\', '/');
  if (!path.endsWith('.html')) { rmSync(file); continue; }
  // An address that never existed: the same path on the new domain, which has its own page for that.
  if (path === '404.html') writeFileSync(file, page(to, `location.replace(${JSON.stringify(to)}+location.pathname.replace(${JSON.stringify(old + '/')},'').replace(/^\\/+/,'')+location.search+location.hash)`));
  else { const url = to + path.replace(/index\.html$/, ''); writeFileSync(file, page(url, `location.replace(${JSON.stringify(url)}+location.search+location.hash)`)); }
  pages++;
}
console.log(`${pages} pages now forward to ${to}`);
