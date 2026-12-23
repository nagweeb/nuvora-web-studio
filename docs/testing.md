# Test results

Measured on December 22, 2026, on the production build, in Chrome on Windows.

## Browser tests

`npm test`: RESULT. They cover every page for errors and accessibility (axe, WCAG 2.2 A and AA rules plus best practice), sideways scroll at eight sizes from 320 to 1920 px, all links and anchors, project order, the 404 page, Back and refresh, the entrance, the menu, the keyboard, every project scene, a failed video, missing WebGL, touch scrolling, slow pictures, the motion switch, reduced motion, no JavaScript, and form checking, failure and retry. The form was tested against a fake address; nothing was sent.

`astro check`: 0 errors, 0 warnings. `npm run links`: all seven live concepts answered with the right page.

Not tested: real phones, Safari, Firefox, and a screen reader.

## Speed in the lab

Middle value of three loads. The phone is simulated: 4x slower processor, 9 Mbps, 170 ms. Press is the time the page took to react to one press.

| Page | Phone LCP | Phone press | Phone KB |
| --- | --- | --- | --- |
| Home | 2068 ms | 56 ms | 454 |
| Seven project pages | 732 to 952 ms | 0 to 40 ms | 210 to 1152 |

Layout shift was 0.001 or less everywhere. On desktop, home took 732 ms, and project pages took 148 to 1112 ms.

These are lab numbers. The targets (LCP under 2.5 s, CLS under 0.1, INP under 200 ms) are about real visitors, and there are none to measure until the site is live.
