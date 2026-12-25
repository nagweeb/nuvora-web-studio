/**
 * Seven slanted crops of one picture open until they meet. There is only ever one element underneath, so the crops
 * always line up and no seams can show. The slant is the one at the ends of the F.
 */
const COUNT = 7;
const LEAN = Math.tan((30 * Math.PI) / 180);
const STEPS = 14;
const ease = (t: number) => 1 - Math.pow(1 - t, 3);

const shape = (width: number, height: number, progress: number) => {
  const slant = height * LEAN;
  const pitch = (width + slant) / COUNT;
  let path = '';
  for (let i = 0; i < COUNT; i++) {
    // Each crop starts a little after the one on its left.
    const mine = ease(Math.min(1, Math.max(0, progress * 1.45 - (i / (COUNT - 1)) * 0.45)));
    const x = i * pitch - slant;
    const open = mine * (pitch + 1.5);
    const f = (value: number) => value.toFixed(1);
    path += `M${f(x + slant)} 0L${f(x + open + slant)} 0L${f(x + open)} ${f(height)}L${f(x)} ${f(height)}Z`;
  }
  return `path("${path}")`;
};

export function wipe(element: HTMLElement, duration: number, delay = 0): Animation {
  const { offsetWidth: width, offsetHeight: height } = element;
  const frames = Array.from({ length: STEPS + 1 }, (_, i) => ({ clipPath: shape(width, height, i / STEPS) }));
  return element.animate(frames, { duration, delay, fill: 'backwards' });
}
