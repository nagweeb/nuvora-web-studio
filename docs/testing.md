# Test results

Measured on December 23, 2026, on the production build, in Chrome on Windows.

## Browser tests

`npm test`: 85 of 85 passed. They cover every page for errors and accessibility (axe, WCAG 2.2 A and AA rules plus best practice), sideways scroll at eight sizes from 320 to 1920 px, all links and anchors, project order, the 404 page, Back and refresh, the entrance, the film (scroll, Play, Skip, phone, missing files, reduced motion), the seven letters and Pause, the name while scrolling, the menu, the keyboard, every project scene, a failed video, missing WebGL, touch scrolling, slow pictures, reduced motion, also when it changes while the page is open, no JavaScript, and form checking, failure and retry. The form was tested against a fake address; nothing was sent.

`astro check`: 0 errors, 0 warnings. `npm run links`: all seven live concepts answered with the right page.

Not tested: real phones, Safari, Firefox, and a screen reader.

## Speed in the lab

Middle value of three loads. The phone is simulated: 4x slower processor, 9 Mbps, 170 ms. Press is the time the page took to react to one press.

| Page | Phone LCP | Phone press | Phone KB |
| --- | --- | --- | --- |
| Home | 2068 ms | 64 ms | 2228 so far, film still loading |
| Work, Services, About, Contact | 628 to 844 ms | 0 to 40 ms | 79 to 287 |
| Seven project pages | 808 to 1108 ms | 16 to 40 ms | 228 to 1171 |

Layout shift was 0.005 or less everywhere. On desktop, home took 1024 ms and every other page 304 ms or less.

The film is fetched after the page has loaded: 8.0 MB in four files on a desktop, 3.0 MB in three on a phone. The page works before it arrives. In a recorded scroll the screen kept updating in about 6 ms, with one stall of about 0.15 s on a desktop when the project pictures are first drawn.

`scripts/measure.mjs` reads `dist`, so run `npm run build` first.

These are lab numbers. The targets (LCP under 2.5 s, CLS under 0.1, INP under 200 ms) are about real visitors, and are not measured here.
