// @ts-check
import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

/**
 * Where the site lives. Used for canonical links, share pictures and the sitemap.
 * - SITE_URL   the domain, for example https://nagweeb.github.io
 * - BASE_PATH  '/' on a domain of its own, or '/repo-name' in a GitHub Pages sub-folder
 * The workflow in .github/workflows/deploy.yml sets both. Set `NOINDEX=1` to keep a preview out of search.
 */
const SITE_URL = process.env.SITE_URL || 'http://localhost:4382';
const BASE_PATH = process.env.BASE_PATH || '/';

export default defineConfig({
  site: SITE_URL,
  base: BASE_PATH,
  output: 'static',
  trailingSlash: 'always',
  integrations: [sitemap({ filter: (page) => !/\/404|village-store-diner/.test(page) })],
  // Self-contained: a PostCSS config in a parent folder is not picked up.
  vite: { css: { postcss: { plugins: [] } }, build: { chunkSizeWarningLimit: 900 } },
});
