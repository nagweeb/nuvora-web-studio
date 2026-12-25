/** Plays the opening once, rests on its loop, and steps aside for the finished picture whenever anything is missing. */
import { fan } from './fan';
import { strip } from './strip';
import { track } from './measure';
import { moving, onMotion } from './prefs';

const SEEN = 'fairmore-opening';
const seen = () => { try { return sessionStorage.getItem(SEEN) === '1'; } catch { return false; } };
const remember = () => { try { sessionStorage.setItem(SEEN, '1'); } catch { /* Private windows may refuse. The film then plays again. */ } };

/** The newer codec is half the size. It is only used where the device says it decodes it smoothly in hardware. */
async function codec(width: number, height: number) {
  try {
    const info = await navigator.mediaCapabilities.decodingInfo({ type: 'file', video: { contentType: 'video/mp4; codecs="av01.0.08M.08"', width, height, bitrate: 3e6, framerate: 30 } });
    if (info.supported && info.smooth && info.powerEfficient) return 'av1';
  } catch { /* Older browsers. */ }
  return 'h264';
}

export function opening(hero: HTMLElement) {
  const main = hero.querySelector<HTMLVideoElement>('[data-main]')!;
  const loop = hero.querySelector<HTMLVideoElement>('[data-rest]')!;
  const last = hero.querySelector<HTMLImageElement>('[data-last]')!;
  const pause = hero.querySelector<HTMLButtonElement>('[data-pause]')!;
  const upright = matchMedia('(max-aspect-ratio: 1/1), (max-width: 700px)');
  strip(hero.querySelector('[data-gallery]')!);
  const sites = fan(hero);
  const saver = (navigator as { connection?: { saveData?: boolean; effectiveType?: string } }).connection;
  let held = false; // paused by the visitor
  let shown = true; // on screen
  let watch = 0;
  const state = (to?: string) => { if (to) hero.dataset.state = to; return hero.dataset.state!; };
  const current = () => (state() === 'resting' ? loop : state() === 'playing' ? main : null);

  /** The finished picture, now. */
  const finish = () => {
    clearInterval(watch);
    main.pause(); loop.pause();
    sites.clear();
    last.loading = 'eager';
    state('done');
    remember();
  };
  const go = () => {
    const video = current();
    if (!video) return;
    if (held || !shown || document.hidden) video.pause();
    else void video.play().catch((error: Error) => { if (error.name === 'NotAllowedError') finish(); });
  };

  const source = async () => {
    // The picture is 640 or 960 pixels high. The smaller one is enough until it would have to be drawn clearly larger than that.
    const small = hero.querySelector<HTMLElement>('[data-box]')!.offsetHeight * Math.min(devicePixelRatio, 2.5) < 760;
    const kind = upright.matches ? 'mid' : 'wide';
    const kin = await codec(kind === 'mid' ? 1344 : 2240, 960);
    return (part: string) => `${hero.dataset.film}${kind}-${part}-${small ? 's' : 'l'}-${kin}.mp4`;
  };
  const rest = () => {
    remember();
    sites.clear();
    last.loading = 'eager';
    track('hero_complete');
    if (loop.readyState < 3) { finish(); return; }
    state('resting');
    go();
  };

  async function play() {
    const at = await source();
    main.src = at('film');
    main.load();
    let moved = 0, time = -1, ready = false;
    const began = performance.now();
    const show = () => {
      if (ready || state() !== 'start') return;
      ready = true;
      state('playing');
      sites.ready();
      const step = () => { if (state() !== 'playing') return; sites.at(main.currentTime); requestAnimationFrame(step); };
      step();
      track('hero_start');
      // The loop and the last picture are fetched while the film runs, never before it.
      loop.src = at('loop'); loop.preload = 'auto'; loop.load();
    };
    // Shown only once a frame is really there, so the first picture hands over without a blink.
    if ('requestVideoFrameCallback' in main) main.requestVideoFrameCallback(show); else (main as HTMLVideoElement).addEventListener('timeupdate', show, { once: true });
    main.addEventListener('ended', () => { if (state() === 'playing') rest(); }, { once: true });
    main.addEventListener('error', finish, { once: true });
    main.play().catch((error: Error) => { if (error.name !== 'AbortError') finish(); });
    // A connection that cannot keep up gets the finished picture instead of a frozen one.
    watch = window.setInterval(() => {
      const now = performance.now();
      if (state() !== 'start' && state() !== 'playing') { clearInterval(watch); return; }
      if (main.currentTime !== time || held || !shown || document.hidden) { time = main.currentTime; moved = now; }
      else if (now - Math.max(moved, began) > (ready ? 3500 : 7000)) finish();
    }, 500);
  }

  const reload = (performance.getEntriesByType('navigation')[0] as PerformanceNavigationTiming | undefined)?.type === 'reload';
  if (!moving() || saver?.saveData || /2g/.test(saver?.effectiveType ?? '') || (seen() && !reload)) finish();
  else void play();

  pause.addEventListener('click', () => {
    held = !held;
    pause.toggleAttribute('data-paused', held);
    pause.setAttribute('aria-label', held ? 'Play the opening animation' : 'Pause the opening animation');
    go();
  });
  // A hero that only touches the edge of the screen still counts as intersecting, so a visible share is asked for.
  new IntersectionObserver((entries) => { shown = entries.at(-1)!.intersectionRatio > 0.02; go(); }, { threshold: [0, 0.02, 0.05] }).observe(hero);
  document.addEventListener('visibilitychange', go);
  // Leaving halfway counts as having seen it, so coming back does not start it again.
  addEventListener('pagehide', () => { if (state() !== 'start') remember(); });
  addEventListener('pageshow', (event) => { if (event.persisted) go(); });
  // Turning the phone changes the picture, so the finished one takes over.
  upright.addEventListener('change', () => { if (state() !== 'done') finish(); });
  onMotion((on) => { if (!on) finish(); });

  // The light that follows the pointer needs WebGL, which can take a moment to start. It waits until the picture is up and nothing else is going on.
  if (matchMedia('(hover: hover) and (pointer: fine)').matches && moving()) {
    const light = () => void import('./glint').then(({ glint }) => glint(hero, current));
    const calm = () => ('requestIdleCallback' in window ? requestIdleCallback(light, { timeout: 1500 }) : setTimeout(light, 600));
    if (state() !== 'start') calm();
    else {
      const wait = new MutationObserver(() => { if (state() === 'start') return; wait.disconnect(); setTimeout(calm, 400); });
      wait.observe(hero, { attributes: true, attributeFilter: ['data-state'] });
    }
  }
}
