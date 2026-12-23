// Photographs the live metal shader in its rest state. The page shows this picture when the shader cannot run. Needs the dev server.
import { launch } from '../qa/lib.mjs'; import sharp from 'sharp';
const b = await launch(); const p = await b.newPage({ viewport: { width: 2700, height: 1400 }, deviceScaleFactor: 2 });
await p.addInitScript(() => sessionStorage.setItem('x', '1')); await p.goto('http://localhost:4381/#top'); await p.waitForSelector('[data-word][data-live]'); await p.waitForTimeout(600);
const data = await p.evaluate(() => document.querySelector('[data-word] canvas').toDataURL('image/png')); const buf = Buffer.from(data.split(',')[1], 'base64');
const m = await sharp(buf).metadata(); console.log(m.width, m.height); await sharp(buf).resize(2400, 557, { fit: 'fill' }).png({ compressionLevel: 9 }).toFile('src/assets/brand/wordmark-metal.png'); await b.close();
