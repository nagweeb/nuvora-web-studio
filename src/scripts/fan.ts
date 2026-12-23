/** The seven websites come out from behind the front bar of the open letter, swing open and settle where their links already are. */
const ease = (x: number) => { const v = Math.min(1, Math.max(0, x)); return v * v * (3 - 2 * v); };
/** Leaves gently, arrives with a long slowdown. */
const settle = (x: number) => { const v = Math.min(1, Math.max(0, x)); return 1 - (1 - v ** 1.45) ** 3.1; };
/** Which leaves when: the outer ones have the longest way. */
const ORDER = [0, 2, 4, 6, 5, 3, 1];
const STEP = 0.075, LONG = 1.6;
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
        const slide = ease(u / 0.34) * out, go = settle((u - 0.08) / 0.92), rest = 1 - go;
        const across = rest * (x - slide * 0.72), down = (1 - settle((u - 0.03) / 0.9)) * (y + slide * 0.72);
        const size = small * (0.6 + 0.4 * ease(u / 0.3)); const scale = size + (1 - size) * go;
        const fold = 64 * (1 - ease((u - 0.06) / 0.62)) * (i < 3 ? 1 : -1);
        /* Its name and its reflection come once it is past the button. */
        item.style.setProperty('--near', ease((u - 0.62) / 0.24).toFixed(3));
        item.style.transformOrigin = '50% 40%';
        item.style.opacity = u <= 0 ? '0' : String(Math.min(1, u * 14));
        item.style.transform = u >= 1 ? '' : `translate3d(${across.toFixed(2)}px,${down.toFixed(2)}px,0) perspective(700px) rotateY(${fold.toFixed(2)}deg) scale(${scale.toFixed(4)})`;
      });
    },
  };
}
