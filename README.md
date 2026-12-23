# Nuvora Web Studio

Portfolio of Youssef Naguib. Seven independent concepts, each with one interaction rebuilt to try on the page. Astro, TypeScript and plain CSS. No analytics, cookies or outside requests.

## Run it

Needs Node 22.18 or newer.

```
npm install
npm run dev       # http://localhost:4321
npm run build     # type check, then the finished site in dist/
npm run preview   # looks at dist/
npm test          # browser tests, needs Chrome installed
npm run links     # are the seven live concepts still up?
node scripts/measure.mjs phone    # lab speed of dist/, or: desktop
node scripts/screenshots.mjs      # review pictures in docs/screenshots
```

## Connect the contact form

The form does not send yet. It checks the fields and copies the inquiry. Open `src/config/site.ts` and set one of:

- `email`: a public address. Visitors get "Open email draft" and "Copy email".
- `endpoint`: your form's address from [Formspree](https://formspree.io), like `https://formspree.io/f/abcdwxyz`. The button becomes "Send inquiry", with error and retry messages. The address is public, so never put a private key there.

The form, the privacy page and the terms page change their wording by themselves. After publishing, send yourself one test, then turn on "Restrict to Domain" in Formspree. Using another service? Change `service` in the same file.

## Publish on GitHub Pages

1. Create a repository and push this folder to its `main` branch.
2. In the repository, open Settings, Pages, and set Source to "GitHub Actions".
3. Push again, or run "Deploy to GitHub Pages" from the Actions tab.

`.github/workflows/deploy.yml` sets the address by itself for `https://<user>.github.io/<repo>/`. On your own domain, set `SITE_URL` to it and `BASE_PATH` to `/` there.

**The workflow keeps the site out of Google** with `NOINDEX: '1'`. Delete that line when it may be found.

## Get found on Google

1. Delete the `NOINDEX` line and publish.
2. In [Google Search Console](https://search.google.com/search-console), add the address, verify it, and submit `sitemap-index.xml`.
3. Ask for the home page to be indexed. New sites usually take a few weeks.

In a GitHub Pages sub-folder Google ignores `robots.txt`, so submitting the sitemap matters. A domain of its own is better for search.

## Change things

| What | Where |
| --- | --- |
| Name, region, page title, contact | `src/config/site.ts` |
| Project order, text, links | `src/data/projects.ts` |
| Project interactions | `src/scenes/` |
| Privacy and terms | `src/pages/privacy.astro`, `src/pages/terms.astro`, date in `src/layouts/Text.astro` |

Adding a tool that stores or sends anything (analytics, a map, a booking widget)? Update the privacy page first.

## Notes

- [docs/motion.md](docs/motion.md): every animation, its source and timing
- [docs/assets.md](docs/assets.md): where every picture came from, and what was left out
- [docs/testing.md](docs/testing.md): test results and speed
