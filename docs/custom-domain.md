# Moving to a domain of its own

Done on December 25, 2026: the site is at https://fairmore.tech/, hosted on Cloudflare. It was called Nuvora before and was at nuvoraweb.dev for a day; that address forwards. The steps below are how, and what to look at when something has to change. Every address on the site (canonical links, share pictures, sitemap, `robots.txt`, structured data) follows one setting, so nothing in the pages has to be edited. `node scripts/test-domain.mjs` builds the site for a made-up domain and checks all of it, the forwarding from the old address included.

## Where to host it

Checked on December 23, 2026. Read the terms again before deciding.

| Host | Business sites on the free plan | Free allowance | Deploys from GitHub | For this site |
| --- | --- | --- | --- | --- |
| Cloudflare Workers | No rule against it in its terms | Static files free and without a limit, 3,000 build minutes a month | Yes | **First choice** |
| Netlify | Allowed, says Netlify | 300 credits a month: about 15 GB, less with every deploy. The site goes offline when they are used up | Yes | Second choice |
| Render | No rule found | Limited traffic, more is billed | Yes | Possible |
| GitHub Pages | "Not intended for" running an online business | 100 GB a month | Yes | Works today, a gray area for a studio that looks for clients |
| Vercel Hobby | No, personal use only | 100 GB a month | Yes | Not suitable |

Cloudflare sends whole files where Safari asks for a part of a film, and then Safari does not play it. `cloudflare/worker.js` answers those requests properly. It runs for the films only.

## What is set up

| Part | Where |
| --- | --- |
| Domain `fairmore.tech` | get.tech (Namify). Free for the first year through the GitHub Student Developer Pack, until **December 25, 2027**. Automatic renewal is **off**: renew it by hand before that day, about $30 a year. |
| Domain `nuvoraweb.dev` | Name.com, also free until December 25, 2027. Forwards every page to the same one on fairmore.tech with a redirect rule. It can be left to expire. |
| DNS | Cloudflare, Free plan. The registrar only holds the two nameservers. |
| Hosting | Cloudflare Worker `nuvora-web-studio` (its first name, seen by nobody), built from `main` on every push. |
| `www` | A proxied placeholder record and the redirect rule "Redirect from WWW to root". |
| Old address | GitHub Pages, repository variable `MOVED_TO`. It only forwards. |

## Choosing the domain

Look at the yearly price after the free first year, and switch automatic renewal on or off on purpose. Do not take a name that is close to another web studio's.

## The move, on Cloudflare

The order keeps the site up the whole time.

1. **Domain.** Claim it, turn on two-step sign-in at the registrar, lock the domain.
2. **Cloudflare account.** Add the domain as a site on the Free plan, then enter the two nameservers it gives you at the registrar. Wait for "Active", from minutes to a day.
3. **Build.** Workers & Pages > Create > import the GitHub repository, for this repository only. Build command `npm run build`, deploy command `npx wrangler deploy`. Under build variables: `SITE_URL` = `https://DOMAIN`, and the values of `PUBLIC_GA_MEASUREMENT_ID` and `PUBLIC_GOOGLE_SITE_VERIFICATION` if they are set on GitHub.
4. **Try it** on the `workers.dev` address: the opening on an iPhone, every page, the 404 page. Search engines are told to ignore that address.
5. **Connect the domain.** Worker > Settings > Domains & Routes > Custom domain. The certificate is made by itself.
6. **HTTPS and www.** SSL/TLS > Edge Certificates > Always Use HTTPS on. For `www`: a proxied DNS record `A www 192.0.2.1` (an address that belongs to nobody, only the rule answers), and the redirect rule template "Redirect from WWW to root", 301.
   Then DOMAIN > Speed > Real user monitoring > **Disable completely**. Cloudflare otherwise adds a visitor counter of its own to every page, before anyone agreed to it and against the privacy page. Check it with a real browser: `curl` does not get the counter.
7. **Forward the old address.** GitHub repository > Settings > Secrets and variables > Actions > Variables: `MOVED_TO` = `https://DOMAIN`, then run the deploy workflow. Every old page now sends people to the same page on the domain. Leave it on for good, a year at the least. To undo it, delete the variable and run the workflow again.
8. **Formspree.** Project > Settings > Restrict to Domain: the bare domain, without `https://` and `www`. Then send one real test from the new address. Not before step 7: until then messages can still come from the old one.
9. **Search Console.** Add a new property of the type Domain, verify it with the DNS record it shows, submit `https://DOMAIN/sitemap-index.xml`, and request indexing of the home page. The "Change of address" tool does not work for a site in a sub-folder like the old one.
10. **Analytics.** Admin > Data streams > the stream > change its address to the domain. The ID stays the same. Visitors are asked for their choice once more, because it is kept per address.
11. **Links.** The repository's website field, `README.md`, `docs/analytics.md`, the business profiles and any place that shows the old address.
12. **Check.** `http://`, `www.` and the old address all end on `https://DOMAIN/`, the lock is there, and the share picture shows up in a message.

After a few weeks without trouble, raise `max-age` of `Strict-Transport-Security` in `astro.config.mjs` to `31536000`.

## The move, staying on GitHub Pages

1. Settings > Pages of your GitHub account: verify the domain with the DNS record it shows.
2. Repository > Settings > Pages > Custom domain: enter it before touching DNS.
3. At the registrar, remove the default records. Then `A` records for `@`: `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`, and `CNAME www` to `nagweeb.github.io`. No wildcard record.
4. Repository variable `SITE_URL` = `https://DOMAIN`, then run the deploy workflow.
5. Once the certificate is ready, switch on Enforce HTTPS. GitHub redirects `www` by itself.
6. Steps 8 to 12 above.
