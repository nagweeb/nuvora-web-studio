# Test results

Measured on December 23, 2026, on the production build, in Chrome on Windows unless it says otherwise.

## Browser tests

`npm test`: 98 of 98 passed. They cover every page for errors and accessibility (axe, WCAG 2.2 A and AA rules plus best practice), sideways scroll from 320 to 1920 px, all links and anchors, the 404 page, Back and refresh, the opening at eleven sizes from 320 x 568 to 3440 x 1440 (starts by itself, ignores scrolling, pauses out of view, rests on seven links, does not repeat for a returning visitor, missing files, refused autoplay, no WebGL, reduced motion), the redesign slider on both pages, the menu, the keyboard, every project scene, no JavaScript, and form checking, failure and retry. The form was tested against a fake address; nothing was sent.

`node scripts/test-consent.mjs`: all passed. It builds the site with a made-up measurement ID and answers Google itself: nothing before Accept, Reject, changing the choice, removing the cookies, and no typed text in any event.

The redesign slider was also looked at in pictures at 0, 25, 50, 75 and 100 percent, on both pages, at 320, 360, 375, 390, 393, 412, 430, 768, 1024 and 1440 px.

Firefox (desktop size and 420 px wide): the opening plays and rests, eight pages load without errors or sideways scroll. `astro check`: 0 errors. `npm run links`: all seven live concepts answered with the right page.

Not tested: real phones, Safari, and a screen reader.

## Speed in the lab

Middle value of three loads. The phone is simulated: 4x slower processor, 9 Mbps, 170 ms. Press is the time the page took to react to one press.

| Page | Phone LCP | Phone press | Phone KB at 1.6 s |
| --- | --- | --- | --- |
| Home | 1676 ms | 64 ms | 576, film still loading |
| Work, Services, About, Contact | 624 to 884 ms | 16 to 48 ms | 85 to 288 |
| Seven project pages | 800 to 1124 ms | 16 to 40 ms | 229 to 1171 |

Layout shift was 0.0001 or less.

The opening:

| | Film starts | At rest | Sent by then | Frames dropped of 379 |
| --- | --- | --- | --- | --- |
| Desktop, 40 Mbps | 1.0 to 1.8 s, first start of the browser | 14 s | 3.7 MB | 14 |
| Phone, 9 Mbps, 4x slower | 1.7 s | 14 s | 2.9 MB | 9 |
| Phone, 1.6 Mbps, 6x slower | 4.6 s | 18.5 s | 3.0 MB | 20 |

The first picture of the film is on screen before the film is. Script memory stays under 3 MB. With H.264 instead of AV1 the film is about 1.6 times as large. In a recorded scroll through the whole home page the screen kept updating in about 6 ms, with 5 to 7 updates over 50 ms and a longest one of 0.10 s on a desktop and 0.17 s on a phone, when large pictures are first drawn.

`scripts/measure.mjs` reads `dist`, so run `npm run build` first.

These are lab numbers. The targets (LCP under 2.5 s, CLS under 0.1, INP under 200 ms) are about real visitors, and are not measured here.
