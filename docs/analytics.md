# Analytics and Search Console

Analytics has been on since 2026-12-23; Search Console is set up separately below. Without a measurement ID in the build there is no notice, no cookie and no request to Google.

## Turn on Google Analytics 4

1. Sign in at https://analytics.google.com and choose Admin > Create > Property. Name it "Nuvora Web Studio", time zone United States, Eastern.
2. Add a data stream: Web, address `nagweeb.github.io/nuvora-web-studio/`.
3. In that stream, open Enhanced measurement (the gear) and switch off Scrolls, Outbound clicks and Form interactions. The site sends its own, so they would be counted twice.
4. Copy the Measurement ID. It looks like `G-XXXXXXXXXX`.
5. On GitHub: repository > Settings > Secrets and variables > Actions > Variables > New repository variable. Name `PUBLIC_GA_MEASUREMENT_ID`, value the ID.
6. Actions > Deploy to GitHub Pages > Run workflow.

The next build shows the notice, adds "Cookie preferences" to the footer and changes the privacy page to match. Nothing else needs editing.

## Turn on Search Console

1. Sign in at https://search.google.com/search-console and choose Add property > URL prefix. Enter `https://nagweeb.github.io/nuvora-web-studio/`.
2. Choose HTML tag. Copy only the text inside `content="..."`.
3. Add it on GitHub as the variable `PUBLIC_GOOGLE_SITE_VERIFICATION`, run the workflow again, wait until it is done, then press Verify. Leave the variable in place: Google checks again later.
4. Sitemaps > enter `sitemap-index.xml` > Submit. Then paste the home address in the bar at the top and choose Request indexing.

New sites usually take days to weeks to appear. Google decides that, not this site.

## How it works

- Basic consent mode: the Google tag is not requested before Accept. Then `consent default` (all denied) and `consent update` (analytics only) run before `config`. Advertising storage, Google signals and ad personalization stay off.
- The choice is one cookie, `nuvora_analytics`, on this site's folder for six months. Rejecting later turns the tag off and deletes the `nuvora_ga` cookies, and no other site's.
- `GTM-WVDW82WK` is the same Google tag as `G-G8DB3YGXNV`, under its container name. It is already on the site. Do not paste its snippet: it would load Google before consent.
- The settings go in `gtag('set', ...)` before `gtag('js', ...)`. Given with `config` they are ignored, and the full address is sent.
- Page addresses and referrers are sent without their query. No event carries anything a visitor typed.
- Only people who accept are counted, so the numbers are lower than the real visits.

## Where to look

- Reports > Realtime: who is on the site now. Good for checking the setup: accept the notice yourself and look here.
- Reports > Engagement > Pages and screens: visits per page.
- Reports > Engagement > Events: the list below.
- Admin > Events: mark `generate_lead` as a key event. It is only sent after the form service confirms the message.

| Event | Sent when |
|---|---|
| `page_view` | a page opens (the home page is the visit) |
| `hero_start`, `hero_complete` | the opening film starts, and reaches its end |
| `start_project` | a link to the contact form is used, with where it was |
| `request_free_demo` | the free demo link is used |
| `view_project` | a project page opens |
| `open_live_concept` | a live concept is opened |
| `play` | a playground piece is used, once per piece and page |
| `select_service` | a service is opened or asked about |
| `form_begin` | the first word is typed in the form |
| `generate_lead`, `form_failed` | the message was accepted, or not |
| `scroll_depth` | 25, 50, 75 and 90 percent of a page |

To see the details (`project`, `piece`, `place`, `service`, `percent`), add each under Admin > Custom definitions > Create custom dimension, scope Event.

`node scripts/test-consent.mjs` checks all of this with a made-up ID and never contacts Google.
