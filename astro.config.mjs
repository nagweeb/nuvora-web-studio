// @ts-check
import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';
import { writeFileSync } from 'node:fs';

/**
 * Where the site lives. Used for canonical links, share pictures and the sitemap.
 * - SITE_URL   the domain, for example https://nagweeb.github.io
 * - BASE_PATH  '/' on a domain of its own, or '/repo-name' in a GitHub Pages sub-folder
 * The workflow in .github/workflows/deploy.yml sets both. On Cloudflare, SITE_URL is a build variable. Moving to a domain: docs/custom-domain.md. Set `NOINDEX=1` to keep a preview out of search.
 */
const SITE_URL = process.env.SITE_URL || 'http://localhost:4382';
const BASE_PATH = process.env.BASE_PATH || '/';

if (process.env.WORKERS_CI && !process.env.SITE_URL) throw new Error('Set the build variable SITE_URL to the address of the site, for example https://example.com');

/** Rules for a host that reads them (Cloudflare, Netlify). GitHub Pages does not, so they are only written for a site at the root of a domain. */
const rules = {
  name: 'host-rules',
  hooks: {
    'astro:build:done': (/** @type {{ dir: URL }} */ { dir }) => {
      if (BASE_PATH !== '/') return;
      writeFileSync(new URL('_redirects', dir), '/nuvora-web-studio/* /:splat 301\n');
      writeFileSync(new URL('_headers', dir), `/*
  X-Content-Type-Options: nosniff
  X-Frame-Options: DENY
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=()
  Strict-Transport-Security: max-age=86400
/_astro/*
  Cache-Control: public, max-age=31536000, immutable
https://:worker.:account.workers.dev/*
  X-Robots-Tag: noindex
`);
    },
  },
};

export default defineConfig({
  site: SITE_URL,
  base: BASE_PATH,
  output: 'static',
  trailingSlash: 'always',
  integrations: [sitemap({ filter: (page) => !/\/404|village-store-diner/.test(page) }), rules],
  // Self-contained: a PostCSS config in a parent folder is not picked up.
  vite: { css: { postcss: { plugins: [] } }, build: { chunkSizeWarningLimit: 900 } },
});
