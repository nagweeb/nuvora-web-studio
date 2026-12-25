import type { APIRoute } from 'astro';
import { site } from '../config/site';
import { withBase } from '../lib/url';
const icon = (size: number) => ({ src: withBase(`icon-${size}.png`), sizes: `${size}x${size}`, type: 'image/png' });
export const GET: APIRoute = () => new Response(JSON.stringify({ name: site.name, short_name: 'Fairmore', icons: [icon(192), icon(512)], theme_color: '#06070b', background_color: '#06070b', display: 'browser' }), { headers: { 'Content-Type': 'application/manifest+json' } });
