/** The seven websites come out from behind the front bar of the open letter, swing open and settle where their links already are. */
const ease = (x: number) => { const v = Math.min(1, Math.max(0, x)); return v * v * (3 - 2 * v); };
/** A thrown thing on its way: it gathers speed, slows into its place, goes a touch too far and comes back. 0 at the start, 1 at the end. */
const thrown = (x: number, swing: number) => { const v = Math.min(1, Math.max(0, x)); return 1 - Math.exp(-5.4 * v) * (Math.cos(swing * v) + (5.4 / swing) * Math.sin(swing * v)) * (1 - v ** 4); };
/** Dealt one by one, the outer ones first, so none has to pass another. */
const ORDER = [0, 2, 4, 6, 5, 3, 1];
const STEP = 0.12, LONG = 1.15;
/** Middle line of the bar on the held picture, as shares of the wide film: from its upper to its lower end. */
const BAR = { x: [0.435, 0.592], y: [0.1, 0.52] } as const;

export function fan(hero: HTMLElement) {
  const box = hero.querySelector<HTMLElement>('[data-box]')!;
  const lip = hero.querySelector<HTMLImageElement>('[data-lip]')!;
  const items = [...hero.querySelectorAll<HTMLElement>('.sites li')];
  const [from, until] = hero.dataset.held!.split(' ').map(Number) as [number, number];
  let ways: { x: number; y: number; small: number; out: number }[] | null = null;

  const measure = () => {
    const film = box.getBoundingClientRect(), wide = (film.height * 7) / 3, left = film.left + film.width / 2 - wide / 2;
    ways = items.map((item, i) => {
      const pane = item.querySelector<HTMLElement>('.pane')!, at = item.getBoundingClientRect(), k = (i + 0.5) / 7;
      const x = left + wide * (BAR.x[0] + (BAR.x[1] - BAR.x[0]) * k), y = film.top + film.height * (BAR.y[0] + (BAR.y[1] - BAR.y[0]) * k);
      return { x: x - (at.left + at.width / 2), y: y - (at.top + pane.offsetHeight / 2), small: (wide * 0.066) / at.width, out: wide * 0.062 };
    });
  };
  const clear = () => { ways = null; lip.hidden = true; for (const item of items) { item.style.transform = ''; item.style.opacity = ''; item.style.transformOrigin = ''; item.style.removeProperty('--near'); } };

  return {
    /** The cut-out bar is fetched while the film runs. */
    ready() { lip.src = lip.dataset.src!; },
    clear,
    /** Puts every website where it is at this moment of the film. */
    at(time: number) {
      if (time < from) return;
      if (!ways) { for (const item of items) item.style.transform = ''; measure(); hero.dataset.out = ''; }
      lip.hidden = time >= until;
      items.forEach((item, i) => {
        const u = (time - from - ORDER[i]! * STEP) / LONG, { x, y, small, out } = ways![i]!;
        // One path from behind the bar to its place. It drops out below the bar first, and height, size and turn follow the way across a moment later.
        const go = thrown(u, 4.1), fall = thrown((u - 0.03) / 0.97, 4.6), grow = thrown((u - 0.05) / 0.95, 3.6), swing = thrown((u - 0.04) / 0.96, 5.2);
        const under = Math.sin(Math.PI * Math.min(1, Math.max(0, u) / 0.62)) ** 2 * out, side = i < 3 ? -0.6 : 0;
        const across = (1 - go) * x + under * side, down = (1 - fall) * y + under * 0.7;
        const scale = small * 0.7 + (1 - small * 0.7) * grow, way = i < 3 ? 1 : -1;
        const fold = 72 * (1 - swing) * way, roll = -9 * (1 - swing) * way;
        /* Its name and its reflection come as it lands. */
        item.style.setProperty('--near', ease((u - 0.5) / 0.4).toFixed(3));
        item.style.transformOrigin = '50% 40%';
        item.style.opacity = u <= 0 ? '0' : String(Math.min(1, u * 16));
        item.style.transform = u >= 1 ? '' : `translate3d(${across.toFixed(2)}px,${down.toFixed(2)}px,0) perspective(700px) rotateZ(${roll.toFixed(2)}deg) rotateY(${fold.toFixed(2)}deg) scale(${scale.toFixed(4)})`;
      });
    },
  };
}
