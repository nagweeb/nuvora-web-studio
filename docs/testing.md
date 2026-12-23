# Test results

Measured on December 23, 2026, on the production build, in Chrome on Windows unless it says otherwise.

## Browser tests

`npm test`: 114 of 114 passed. They cover every page for errors and accessibility (axe, WCAG 2.2 A and AA rules plus best practice), sideways scroll from 320 to 1920 px, all links and anchors, the 404 page, Back and refresh, the opening (starts by itself, ignores scrolling, pauses out of view, rests on seven links, does not repeat for a returning visitor, missing files, refused autoplay, no WebGL, reduced motion), the redesign slider on both pages, the menu, the keyboard, every project scene, no JavaScript, and form checking, failure and retry. The form was tested against a fake address; nothing was sent.

Nothing in the opening may meet anything else: the button, the names, the heading, the arrows and the links are measured at nineteen sizes from 320 x 454 to 3440 x 1440, again while the film plays at 375 x 553, 402 x 678 and 1366 x 768, and after turning the phone, coming back and enlarging the text. The row of websites is swiped with simulated touch, and every layer of the burger is followed from above to its place.

`node scripts/test-consent.mjs`: all passed. It builds the site with a made-up measurement ID and answers Google itself: nothing before Accept, Reject, changing the choice, removing the cookies, and no typed text in any event. The notice stays clear of Start a project at thirteen sizes from 320 x 454 to 3440 x 1440.

The redesign slider was also looked at in pictures at 0, 25, 50, 75 and 100 percent, on both pages, at 320, 375, 402, 768 and 1440 px.

Firefox (desktop size and 420 px wide): the opening plays and rests, eight pages load without errors or sideways scroll. `astro check`: 0 errors. `npm run links`: all seven live concepts answered with the right page.

Not tested: real phones, Safari, and a screen reader. The iPhone sizes above are Chrome on a computer with the size of an iPhone screen, with and without Safari's toolbars.

## Speed in the lab

Middle value of three loads. The phone is simulated: 4x slower processor, 9 Mbps, 170 ms. Press is the time the page took to react to one press.

| Page | Phone LCP | Phone press | Phone KB sent |
| --- | --- | --- | --- |
| Home | 1300 ms | 64 ms | 2153, film included |
| Work, Services, About, Contact | 644 to 868 ms | 16 to 48 ms | 85 to 288 |
| Seven project pages | 804 to 1116 ms | 16 to 40 ms | 230 to 1172 |

Layout shift was 0.0001 or less.

The opening:

| | Film starts | At rest | Sent by then | Frames dropped of 368 |
| --- | --- | --- | --- | --- |
| Desktop, 40 Mbps | 1.0 s | 13 s | 2.0 MB | 19 |
| Phone, 9 Mbps, 4x slower | 2.1 s | 14.3 s | 2.1 MB | 5 |
| Phone, 1.6 Mbps, 6x slower | 4.9 s | 17.3 s | 2.2 MB | 15 |

The first picture of the film is on screen before the film is. Script memory stays under 3 MB. With H.264 instead of AV1 the film is about 1.6 times as large. In a recorded scroll through the whole home page the screen kept updating in about 6 ms, with 3 updates over 50 ms and a longest one of 0.10 s, when large pictures are first drawn.

`scripts/measure.mjs` reads `dist`, so run `npm run build` first.

These are lab numbers. The targets (LCP under 2.5 s, CLS under 0.1, INP under 200 ms) are about real visitors, and are not measured here.
