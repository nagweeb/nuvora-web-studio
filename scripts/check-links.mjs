// Every live concept, opened signed out: it must answer 200, carry the right title and show real content.
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';
const source = readFileSync(new URL('../src/data/projects.ts', import.meta.url), 'utf8');
const names = [...source.matchAll(/^ {4}name: '([^']+)'/gm)].map((m) => m[1]);
const repos = [...source.matchAll(/live: live\('([^']+)'\)/g)].map((m) => m[1]);
if (names.length !== 7 || repos.length !== 7) throw new Error('Expected seven projects');
const browser = await chromium.launch({ channel: 'chrome', headless: true });
let bad = 0;
await Promise.all(repos.map(async (repo, i) => {
  const page = await (await browser.newContext()).newPage();
  const url = `https://nagweeb.github.io/${repo}/`;
  try {
    const answer = await page.goto(url, { timeout: 45000 });
    await page.waitForTimeout(1500);
    const { title, words, seen } = await page.evaluate(() => ({ title: document.title, words: document.body.innerText.trim().length, seen: !!document.querySelector('h1')?.getClientRects().length }));
    const plain = (text) => text.toLowerCase().replace(/[’']/g, '').replace(/^the /, '');
    const ok = answer.status() === 200 && plain(title).includes(plain(names[i])) && words > 300 && seen;
    if (!ok) bad++;
    console.log(ok ? 'ok  ' : 'FAIL', answer.status(), url, '|', title);
  } catch (error) { bad++; console.log('FAIL', url, error.message.split('\n')[0]); }
}));
await browser.close();
process.exit(bad ? 1 : 0);
