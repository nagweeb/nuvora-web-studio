# Fairmore

Website of Fairmore, an independent web design and development studio in Maryland. Seven independent concepts, each with one interaction rebuilt to try on the page, and a home page that opens with a film of liquid metal. Live at https://fairmore.tech/. Astro, TypeScript and plain CSS. Without a Google Analytics ID there are no cookies and no analytics, and the only outside request is the contact form, when someone sends it.

## Run it

Needs Node 22.18 or newer.

```
npm install
npm run dev       # http://localhost:4321
npm run build     # type check, then the finished site in dist/
npm run preview   # looks at dist/
npm test          # browser tests, needs Chrome installed
node scripts/test-consent.mjs     # analytics and consent, with a made-up ID
node scripts/test-domain.mjs      # ready for a domain of its own?
npm run links     # are the seven live concepts still up?
node scripts/measure.mjs phone    # lab speed of dist/, or: desktop
node scripts/screenshots.mjs      # review pictures in docs/screenshots
node scripts/captures.mjs         # new pictures of the seven live concepts
```

## Contact form

The form sends through [Formspree](https://formspree.io). Its address is in `src/config/site.ts` (`endpoint`). It is public, so never put a private key there.

After publishing, send yourself one test and confirm it if Formspree asks. Then turn on "Restrict to Domain" there, with `fairmore.tech`. Keep the form's CAPTCHA off: with it on, Formspree refuses messages sent by a script, which is how this form sends them.

Changing service? Set `endpoint` and `service` in the same file. With `endpoint` empty, the form only copies the message and says so. The form, the privacy page and the terms page change their wording by themselves.

## Publishing

Every push to `main` builds the site on Cloudflare and puts it on https://fairmore.tech/. The same push runs the GitHub Pages workflow, which now only forwards the old address (repository variable `MOVED_TO`). How it is set up: [docs/custom-domain.md](docs/custom-domain.md).

### A copy on GitHub Pages

1. Create a repository and push this folder to its `main` branch.
2. In the repository, open Settings, Pages, and set Source to "GitHub Actions".
3. Push again, or run "Deploy to GitHub Pages" from the Actions tab.

`.github/workflows/deploy.yml` sets the address by itself for `https://<user>.github.io/<repo>/`. Moving to a domain of its own, on GitHub Pages or on Cloudflare: [docs/custom-domain.md](docs/custom-domain.md).

Google may list the site. To hide it, add `NOINDEX: '1'` next to `SITE_URL` in the workflow. The Village Store page is always hidden.

## Analytics and Search Console

Both are built in and off until their two values are added as build variables on Cloudflare: `PUBLIC_GA_MEASUREMENT_ID` and `PUBLIC_GOOGLE_SITE_VERIFICATION`. Steps, and where to read the numbers: [docs/analytics.md](docs/analytics.md).

Search Console has the whole domain as one property, verified through DNS. The sitemap is `https://fairmore.tech/sitemap-index.xml`.

## Change things

| What | Where |
| --- | --- |
| Name, region, page title, contact | `src/config/site.ts` |
| Project order, text, links | `src/data/projects.ts` |
| Pages | `src/pages/`: home, work, services, about, contact, privacy, terms |
| Project interactions | `src/scenes/` |
| Home page sections | `src/components/home/`, service demos in `src/components/demos/` |
| Services and process text | `src/data/services.ts` |
| Privacy and terms | `src/pages/privacy.astro`, `src/pages/terms.astro`, date in `src/layouts/Text.astro` |

Adding a tool that stores or sends anything (analytics, a map, a booking widget)? Update the privacy page first.

## Change the film

`art/blender/film.py` holds the whole scene, for Blender 4.5: shapes, light, camera and timing. The logo goes in, 480 frames come out, twice: wide for screens on their side, mid for upright ones, which has a camera of its own. Frames 0 to 239 are the film, 240 to 479 the loop it rests on. The websites are not in the film: they are links on the page, moved along with it by `src/scripts/fan.ts`.

```sh
blender -b -P art/blender/film.py -- art/out/filmF/wide wide 0:480:1 24 2240
blender -b -P art/blender/film.py -- art/out/filmF/mid mid 0:480:1 24 1344
blender -b -P art/blender/film.py -- art/out/filmF/lip-wide wide 170 24 2240 lip
blender -b -P art/blender/film.py -- art/out/filmF/lip-mid mid 170 24 1344 lip
python scripts/encode-film.py art/out/filmF
```

The first two take a while. Run one at a time: this scene can overload the computer. Finished frames are skipped, so a stopped render continues. The last two draw the F's raised plate alone, which the page lays over the websites while they come out from under it. The encoder (needs the Python packages imageio-ffmpeg, Pillow and NumPy) also writes the still pictures and `src/data/film.json`. `python scripts/make-logo.py` makes the About page's F with its light maps, the phone icon and the share picture. The wordmark, icons and colors come from the studio's brand kit in `art/source/brand-kit/`, which also says how to use them.

## Notes

- [docs/motion.md](docs/motion.md): every animation, its source and timing
- [docs/assets.md](docs/assets.md): where every picture came from, and what was left out
- [docs/testing.md](docs/testing.md): test results and speed
