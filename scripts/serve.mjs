// A small static server that behaves like GitHub Pages: a sub-folder, index files, and the site's own 404 page.
import { createServer } from 'node:http';
import { readFile, stat } from 'node:fs/promises';
import { extname, join, normalize } from 'node:path';
const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.avif': 'image/avif', '.mp4': 'video/mp4', '.woff2': 'font/woff2', '.xml': 'application/xml', '.txt': 'text/plain', '.glb': 'model/gltf-binary' };
export const serve = (dir, base, port = 0) => new Promise((done) => {
  const server = createServer(async (request, response) => {
    const path = decodeURIComponent(new URL(request.url, 'http://x').pathname);
    const send = async (file, status = 200) => {
      const body = await readFile(file);
      const type = types[extname(file)] ?? 'application/octet-stream';
      const range = /^bytes=(\d+)-(\d*)$/.exec(request.headers.range ?? '');
      if (range && status === 200) {
        const from = Number(range[1]);
        const to = range[2] ? Number(range[2]) : body.length - 1;
        response.writeHead(206, { 'Content-Type': type, 'Accept-Ranges': 'bytes', 'Content-Range': `bytes ${from}-${to}/${body.length}`, 'Content-Length': to - from + 1 });
        return response.end(body.subarray(from, to + 1));
      }
      response.writeHead(status, { 'Content-Type': type, 'Accept-Ranges': 'bytes', 'Content-Length': body.length });
      response.end(body);
    };
    try {
      if (!path.startsWith(base)) throw 0;
      let file = join(dir, normalize(path.slice(base.length)));
      if ((await stat(file)).isDirectory()) {
        if (!path.endsWith('/')) { response.writeHead(301, { Location: `${path}/` }); return response.end(); }
        file = join(file, 'index.html');
      }
      await send(file);
    } catch { await send(join(dir, '404.html'), 404).catch(() => { response.writeHead(404); response.end(); }); }
  }).listen(port, '127.0.0.1', () => done({ url: `http://127.0.0.1:${server.address().port}${base}`, close: () => server.close() }));
});
if (process.argv[1]?.endsWith('serve.mjs')) console.log((await serve(process.argv[2] ?? 'dist', process.argv[3] ?? '/', Number(process.argv[4] ?? 4390))).url);
