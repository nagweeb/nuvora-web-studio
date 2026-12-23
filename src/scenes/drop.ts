/** The burger falls layer by layer, then the knife. Every layer is placed by hand in each frame: iPhones drew the top bun late when the browser was left to animate it together with the knife inside it. */
const TALL = 1.08, REACT = 260, KNIFE = { at: 1360, fall: 380 };
/** Down and back up again: how far something gives when it is hit, over the time since. */
const give = (since: number) => (since <= 0 || since >= REACT ? 0 : Math.sin((Math.PI * since) / REACT) * (1 - since / REACT));
const falls = (since: number, long: number) => { const t = Math.min(1, Math.max(0, since / long)); return 1 - t * t; };

/** Pictures that are drawn the moment they are needed, not a little later. */
export const prepare = (burger: Element) => Promise.all([...burger.querySelectorAll('img')].map((img) => { img.loading = 'eager'; img.decoding = 'sync'; return img.decode().catch(() => {}); }));

const running = new WeakMap<HTMLElement, number>();
/** `scene` carries data-burger; it is "drop" from here on, also after the last frame. */
export function drop(scene: HTMLElement) {
  const burger = scene.querySelector<HTMLElement>('.burger')!, knife = burger.querySelector<HTMLElement>('.knife img')!;
  const layers = [...burger.querySelectorAll<HTMLElement>('.layer')].map((item) => ({ item, at: Number(item.dataset.at), fall: Number(item.dataset.fall) }));
  const height = burger.offsetParent!.clientHeight, hit = KNIFE.at + KNIFE.fall, end = hit + REACT;
  const still = () => { for (const element of [burger, knife, ...layers.map(({ item }) => item)]) { element.style.translate = ''; element.style.scale = ''; element.style.willChange = ''; } };
  cancelAnimationFrame(running.get(scene) ?? 0);
  scene.dataset.burger = 'wait';
  void scene.offsetWidth; // the shadows start over
  scene.dataset.burger = 'drop';
  let start = 0;
  const place = (time: number) => {
    // The stack gives a little under every landing, most under the top bun and the knife.
    let press = 0.035 * give(time - hit);
    for (const [i, { item, at, fall }] of layers.entries()) {
      item.style.translate = `0 ${(-height * TALL * falls(time - at, fall)).toFixed(1)}px`;
      press += (i === layers.length - 1 ? 0.06 : 0.025) * give(time - at - fall);
    }
    burger.style.scale = `1 ${(1 - press).toFixed(4)}`;
    knife.style.translate = `0 ${(-height * falls(time - KNIFE.at, KNIFE.fall)).toFixed(1)}px`;
  };
  const frame = (now: number) => {
    if (scene.dataset.burger !== 'drop') { still(); return; }
    start ||= now;
    if (now - start >= end) { still(); return; }
    place(now - start);
    running.set(scene, requestAnimationFrame(frame));
  };
  for (const element of [knife, ...layers.map(({ item }) => item)]) element.style.willChange = 'translate';
  place(0);
  running.set(scene, requestAnimationFrame(frame));
}
