/**
 * Optional analytics. With no measurement ID in the build this file does nothing at all.
 * With one, nothing is requested from Google, sent or stored until the visitor accepts. Never put anything a visitor typed into an event.
 */
const ID: string = import.meta.env.PUBLIC_GA_MEASUREMENT_ID ?? '';
const HOME: string = import.meta.env.BASE_URL.replace(/\/*$/, '/');
export const configured = /^G-[A-Z0-9]{4,}$/.test(ID);
export type Choice = 'granted' | 'denied';
declare global { interface Window { dataLayer: unknown[] } }

/* The choice is one cookie on this site's own folder. Other sites on the same address never see it. */
const NAME = 'fairmore_analytics';
export const choice = (): Choice | null => (document.cookie.match(new RegExp(`(?:^|; )${NAME}=(granted|denied)`))?.[1] as Choice | undefined) ?? null;
const keep = (to: Choice) => { document.cookie = `${NAME}=${to}; path=${HOME}; max-age=15552000; samesite=lax${location.protocol === 'https:' ? '; secure' : ''}`; };

function gtag(..._: unknown[]) { window.dataLayer.push(arguments); } // eslint-disable-line prefer-rest-params
let loaded = false;
const flag = (off: boolean) => { (window as unknown as Record<string, boolean>)[`ga-disable-${ID}`] = off; };

function load() {
  flag(false);
  if (loaded) { gtag('consent', 'update', { analytics_storage: 'granted' }); return; }
  loaded = true;
  window.dataLayer = window.dataLayer || [];
  gtag('consent', 'default', { ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied', analytics_storage: 'denied' });
  gtag('consent', 'update', { analytics_storage: 'granted' });
  // Before 'js': Google's tag configures itself when it starts, and ignores these when they only come with 'config'.
  gtag('set', {
    allow_google_signals: false,
    allow_ad_personalization_signals: false,
    cookie_domain: 'none',
    cookie_path: HOME,
    cookie_prefix: 'fairmore',
    // Without the query, so nothing in an address can ever be passed on.
    page_location: location.origin + location.pathname,
    page_referrer: document.referrer.split(/[?#]/)[0],
  });
  // The tag reads these names out of the address as a site search. This site has no search, so they are dropped first.
  const here = new URL(location.href);
  for (const name of ['q', 's', 'search', 'query', 'keyword']) here.searchParams.delete(name);
  if (here.search !== location.search) history.replaceState(history.state, '', here);
  gtag('js', new Date());
  gtag('config', ID);
  const script = document.createElement('script');
  script.async = true;
  script.src = `https://www.googletagmanager.com/gtag/js?id=${ID}`;
  document.head.append(script);
}

export function decide(to: Choice) {
  keep(to);
  if (to === 'granted') { load(); return; }
  flag(true);
  if (loaded) gtag('consent', 'update', { analytics_storage: 'denied' });
  forget();
}

/**
 * Removes the two cookies Google's tag makes for this site, and the ones it made for the whole address on 2026-12-23, before its settings
 * were read. `_ga` is shared by every site on an address: it stays when another site's Analytics cookie is still around.
 */
function forget() {
  const names = () => document.cookie.split('; ').map((part) => part.split('=')[0]!);
  for (const name of names()) if (/^fairmore_ga/.test(name)) document.cookie = `${name}=; path=${HOME}; max-age=0`;
  const labels = location.hostname.split('.');
  const remove = (name: string) => {
    const gone = `${name}=; path=/; max-age=0`;
    document.cookie = gone;
    for (let i = 0; i < labels.length - 1; i++) document.cookie = `${gone}; domain=${labels.slice(i).join('.')}`;
  };
  remove(`_ga_${ID.slice(2)}`);
  if (!names().some((name) => name.startsWith('_ga_'))) remove('_ga');
}

/** One event. Safe to call anywhere: it is dropped unless analytics is set up and accepted. */
export function track(event: string, details: Record<string, string | number> = {}) {
  if (configured && loaded && choice() === 'granted') gtag('event', event, details);
}
const once = new Set<string>();
export function trackOnce(event: string, details: Record<string, string | number> = {}) {
  const key = event + JSON.stringify(details);
  if (once.has(key) || choice() !== 'granted') return;
  once.add(key);
  track(event, details);
}

/** What visitors do, read from the page itself, so no component has to know about analytics. */
export function listen() {
  if (choice() === 'granted') load();
  const slug = () => location.pathname.match(/\/work\/([^/]+)\//)?.[1];
  if (slug()) track('view_project', { project: slug()! });
  document.addEventListener('click', (event) => {
    const at = event.target as Element;
    const link = at.closest<HTMLAnchorElement>('a[href]');
    if (link) {
      const to = new URL(link.href);
      const place = link.closest('[data-hero]') ? 'opening' : link.closest('header') ? 'header' : link.closest('footer') ? 'footer' : 'page';
      if (to.origin === location.origin && to.pathname === `${HOME}contact/`) {
        const about = to.searchParams.get('about') ?? '';
        track(about === 'demo' ? 'request_free_demo' : 'start_project', { place });
        if (['website', 'redesign', 'custom'].includes(about)) track('select_service', { service: about });
      } else if (link.matches('[data-live]')) track('open_live_concept', { project: link.dataset.live! });
    }
    const service = at.closest<HTMLElement>('[data-service] button[aria-expanded]')?.closest<HTMLElement>('[data-service]');
    if (service) trackOnce('select_service', { service: service.dataset.service! });
  });
  const played = (event: Event) => {
    const root = (event.target as Element).closest?.<HTMLElement>('[data-toys]');
    if (root) trackOnce('play', { piece: root.dataset.on! });
  };
  document.addEventListener('pointerdown', played);
  document.addEventListener('change', played);
  const marks = [25, 50, 75, 90];
  addEventListener('scroll', () => {
    const far = ((scrollY + innerHeight) / document.documentElement.scrollHeight) * 100;
    while (marks.length && far >= marks[0]!) trackOnce('scroll_depth', { percent: marks.shift()! });
  }, { passive: true });
}
