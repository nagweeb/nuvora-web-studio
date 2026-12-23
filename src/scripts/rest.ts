/** Resolves once the page is not being scrolled, or at the first press. Building a 3D scene takes the browser a moment, and a moment is only felt while scrolling. */
let last = 0;
addEventListener('scroll', () => { last = performance.now(); }, { passive: true });
export const rest = (most = Infinity) => new Promise<void>((done) => {
  const asked = performance.now();
  const end = () => { clearInterval(watch); removeEventListener('pointerdown', end); removeEventListener('keydown', end); done(); };
  const watch = setInterval(() => { const now = performance.now(); if (now - last > 160 || now - asked > most) end(); }, 60);
  addEventListener('pointerdown', end, { passive: true });
  addEventListener('keydown', end);
});
