/**
 * The seven websites slide out from under the raised plate of the letter as dark slabs of metal, turn to the light, pass on either
 * side of the button and settle where their links already are.
 */
const clamp = (x: number) => Math.min(1, Math.max(0, x));
const ease = (x: number) => { const v = clamp(x); return v * v * (3 - 2 * v); };
/** Something heavy on its way: it gathers speed, slows into its place, goes a touch too far and comes back. 0 at the start, 1 at the end. */
const thrown = (x: number, swing: number) => { const v = clamp(x); return 1 - Math.exp(-6 * v) * (Math.cos(swing * v) + (6 / swing) * Math.sin(swing * v)) * (1 - v ** 4); };
/** One by one, from the outside in, but the middle one before its two neighbours, so its way round the button is still free. */
const ORDER = [0, 2, 6, 4, 5, 3, 1];
const STEP = 0.12, LONG = 1.15;

export function fan(hero: HTMLElement) {
  const box = hero.querySelector<HTMLElement>('[data-box]')!;
  const button = hero.querySelector<HTMLElement>('[data-start]')!;
  const lip = hero.querySelector<HTMLImageElement>('[data-lip]')!;
  const items = [...hero.querySelectorAll<HTMLElement>('.sites li')];
  const upright = matchMedia('(max-aspect-ratio: 1/1), (max-width: 700px)');
  const [from, until] = hero.dataset.held!.split(' ').map(Number) as [number, number];
  /** Lower edge of the raised plate on the held picture, as shares of the picture: left end, right end. The two films have cameras of their own. */
  const line = () => hero.dataset[upright.matches ? 'midLine' : 'wideLine']!.split(' ').map(Number) as [number, number, number, number];
  let ways: { x: number; y: number; small: number; out: number; w: number; bx: number; by: number }[] | null = null;
  let bw = 0, bh = 0;

  const measure = () => {
    const film = box.getBoundingClientRect(), [x0, y0, x1, y1] = line(), b = button.getBoundingClientRect();
    bw = b.width; bh = b.height;
    ways = items.map((item, i) => {
      const pane = item.querySelector<HTMLElement>('.pane')!, at = item.getBoundingClientRect(), k = (i + 0.5) / 7, cx = at.left + at.width / 2, cy = at.top + pane.offsetHeight / 2;
      // Small enough at first to fit behind the plate, whose height the folded panel must not pass.
      return { x: film.left + film.width * (x0 + (x1 - x0) * k) - cx, y: film.top + film.height * (y0 + (y1 - y0) * k) - cy, small: (film.height * (upright.matches ? 0.075 : 0.042)) / at.width, out: film.height * 0.12, w: at.width, bx: b.left + b.width / 2 - cx, by: b.top + b.height / 2 - cy };
    });
  };
  const clear = () => { ways = null; lip.hidden = true; for (const item of items) { item.style.transform = ''; item.style.opacity = ''; item.style.transformOrigin = ''; item.style.removeProperty('--near'); item.style.removeProperty('--slab'); } };

  return {
    /** The cut-out bar is fetched while the film runs. */
    ready() { lip.src = (upright.matches ? lip.dataset.mid : lip.dataset.src)!; },
    clear,
    /** Puts every website where it is at this moment of the film. */
    at(time: number) {
      if (time < from) return;
      if (!ways) { for (const item of items) item.style.transform = ''; measure(); hero.dataset.out = ''; }
      lip.hidden = time >= until;
      items.forEach((item, i) => {
        const u = (time - from - ORDER[i]! * STEP) / LONG, { x, y, small, out, w, bx, by } = ways![i]!, side = i <= 3 ? -1 : 1;
        // It leaves below the plate, then height, size and turn follow the way across a moment later.
        const go = thrown(u, 3.9), fall = thrown((u - 0.05) / 0.95, 4.2), grow = thrown((u - 0.06) / 0.94, 3.4), swing = thrown((u - 0.04) / 0.96, 4.6);
        const under = Math.sin(Math.PI * clamp(u / 0.6)) ** 2 * out, scale = small + (1 - small) * grow;
        let across = (1 - go) * x;
        const down = (1 - fall) * y + under * 0.9;
        // Nothing passes in front of or behind the button: at its height, a website keeps a clear distance from it. It turns aside well before and comes back after.
        const level = Math.exp(-(((down - by) / ((bh * 0.5 + w * scale * 0.55) * (down < by ? 2.3 : 1.6))) ** 4)), need = bw / 2 + (w * scale) / 2 + 16, off = (across - bx) * side;
        across += side * level * 0.5 * (need - off + Math.sqrt((need - off) ** 2 + 400)) * ease(u / 0.12) * (1 - ease((u - 0.8) / 0.2));
        const fold = -58 * (1 - swing) * side, roll = 11 * (1 - swing) * side * ease(u / 0.12), tip = 16 * (1 - swing);
        /* A dark slab first. The page on it shows as it turns to the light, its name and its reflection come as it lands. */
        item.style.setProperty('--slab', (1 - ease((u - 0.14) / 0.42)).toFixed(3));
        item.style.setProperty('--near', ease((u - 0.5) / 0.4).toFixed(3));
        item.style.transformOrigin = '50% 40%';
        item.style.opacity = u <= 0 ? '0' : String(Math.min(1, u * 11));
        item.style.transform = u >= 1 ? '' : `translate3d(${across.toFixed(2)}px,${down.toFixed(2)}px,0) perspective(800px) rotateZ(${roll.toFixed(2)}deg) rotateX(${tip.toFixed(2)}deg) rotateY(${fold.toFixed(2)}deg) scale(${scale.toFixed(4)})`;
      });
    },
  };
}
