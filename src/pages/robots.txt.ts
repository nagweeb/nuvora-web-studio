import type { APIRoute } from 'astro';
import { withBase } from '../lib/url';
/** Read by search engines only at the root of a domain. In a GitHub Pages sub-folder it is ignored, so submit the sitemap by hand. */
export const GET: APIRoute = ({ site }) =>
  new Response(`User-agent: *\nAllow: /\n\nSitemap: ${new URL(withBase('sitemap-index.xml'), site)}\n`, { headers: { 'Content-Type': 'text/plain' } });
