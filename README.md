# Nuvora Web Studio

Website of Nuvora Web Studio, an independent web design and development studio in Maryland. Seven independent concepts, each with one interaction rebuilt to try on the page, and a home page that opens with a film of liquid metal. Live at https://nagweeb.github.io/nuvora-web-studio/. Astro, TypeScript and plain CSS. Without a Google Analytics ID there are no cookies and no analytics, and the only outside request is the contact form, when someone sends it.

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

After publishing, send yourself one test and confirm it if Formspree asks. Then turn on "Restrict to Domain" there, with `nagweeb.github.io`.

Changing service? Set `endpoint` and `service` in the same file. With `endpoint` empty, the form only copies the message and says so. The form, the privacy page and the terms page change their wording by themselves.

## Publish on GitHub Pages

1. Create a repository and push this folder to its `main` branch.
2. In the repository, open Settings, Pages, and set Source to "GitHub Actions".
3. Push again, or run "Deploy to GitHub Pages" from the Actions tab.

`.github/workflows/deploy.yml` sets the address by itself for `https://<user>.github.io/<repo>/`. Moving to a domain of its own, on GitHub Pages or on Cloudflare: [docs/custom-domain.md](docs/custom-domain.md).

Google may list the site. To hide it, add `NOINDEX: '1'` next to `SITE_URL` in the workflow. The Village Store page is always hidden.

## Analytics and Search Console

Both are built in and off until their two values are added as repository variables: `PUBLIC_GA_MEASUREMENT_ID` and `PUBLIC_GOOGLE_SITE_VERIFICATION`. Steps, and where to read the numbers: [docs/analytics.md](docs/analytics.md).

In a GitHub Pages sub-folder Google ignores `robots.txt`, so submitting the sitemap matters. A domain of its own is better for search.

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
blender -b -P art/blender/film.py -- art/out/film8/wide wide 0:480:1 24 2240
blender -b -P art/blender/film.py -- art/out/film8/mid mid 0:480:1 24 1344
blender -b -P art/blender/film.py -- art/out/film8/lip-wide wide 170 24 2240 lip
blender -b -P art/blender/film.py -- art/out/film8/lip-mid mid 170 24 1344 lip
python scripts/encode-film.py art/out/film8
```

The first two take a while. Run one at a time: this scene can overload the computer. Finished frames are skipped, so a stopped render continues. The last two draw the N's raised diagonal alone, which the page lays over the websites while they come out from under it. The encoder (needs the Python packages imageio-ffmpeg, Pillow and NumPy) also writes the still pictures and `src/data/film.json`. `node scripts/make-share.mjs <frame>` makes the share picture from one frame.

## Notes

- [docs/motion.md](docs/motion.md): every animation, its source and timing
- [docs/assets.md](docs/assets.md): where every picture came from, and what was left out
- [docs/testing.md](docs/testing.md): test results and speed
