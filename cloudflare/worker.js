/**
 * Cloudflare answers a request for part of a file with the whole file, and Safari does not play a video from a host that does that.
 * This runs for the films only (see run_worker_first in wrangler.jsonc) and sends the part that was asked for. Everything else is plain static hosting.
 */
export default {
  async fetch(request, env) {
    const ask = new Headers(request.headers), range = ask.get('range'), only = ask.get('if-range');
    ask.delete('range'); ask.delete('if-range');
    const whole = await env.ASSETS.fetch(new Request(request.url, { method: request.method, headers: ask }));
    if (whole.status !== 200 || !/^video\//.test(whole.headers.get('content-type') ?? '')) return whole;
    const headers = new Headers(whole.headers);
    headers.set('Accept-Ranges', 'bytes');
    headers.set('Cache-Control', 'public, max-age=3600');
    headers.set('X-Content-Type-Options', 'nosniff');
    const asked = /^bytes=(\d*)-(\d*)$/.exec(range ?? '');
    if (request.method !== 'GET' || !asked || (!asked[1] && !asked[2]) || (only && only !== whole.headers.get('etag'))) return new Response(whole.body, { status: 200, headers });
    const body = await whole.arrayBuffer(), size = body.byteLength;
    const from = asked[1] ? Number(asked[1]) : Math.max(0, size - Number(asked[2]));
    const to = asked[1] && asked[2] ? Math.min(Number(asked[2]), size - 1) : size - 1;
    if (from > to || from >= size) return new Response(null, { status: 416, headers: { 'Content-Range': `bytes */${size}` } });
    headers.set('Content-Range', `bytes ${from}-${to}/${size}`);
    headers.set('Content-Length', String(to - from + 1));
    return new Response(body.slice(from, to + 1), { status: 206, headers });
  },
};
