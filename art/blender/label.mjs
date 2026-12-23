// The jar label, drawn with the type of the Village Store concept.
import { chromium } from 'playwright-core'; import { readFileSync } from 'node:fs';
const font = (f) => `url(data:font/woff2;base64,${readFileSync(`node_modules/@fontsource/${f}.woff2`).toString('base64')})`;
const b = await chromium.launch({ channel: 'chrome', headless: true }); const p = await b.newPage({ viewport: { width: 1100, height: 760 }, deviceScaleFactor: 2 });
await p.setContent(`<style>@font-face{font-family:D;src:${font('libre-caslon-display/files/libre-caslon-display-latin-400-normal')}}@font-face{font-family:T;src:${font('libre-caslon-text/files/libre-caslon-text-latin-400-italic')}}
body{margin:0;background:#efe7d6;color:#16382b;height:760px;display:grid;place-content:center;justify-items:center;position:relative}body::before{content:'';position:absolute;inset:26px;border:3px solid #16382b}body::after{content:'';position:absolute;inset:38px;border:1px solid #b08d4c}
i{font:168px/1 T;width:270px;height:270px;border-radius:50%;background:#16382b;color:#efe7d6;display:grid;place-items:center;padding-bottom:16px;box-sizing:border-box}b{font:400 190px/1.05 D;margin-top:18px}</style><i>&amp;</i><b>Honey</b>`);
await p.evaluate(() => document.fonts.ready); await p.screenshot({ path: 'art/out/label.png' }); await b.close();
