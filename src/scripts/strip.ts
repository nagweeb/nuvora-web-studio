/** The row of websites on upright screens: it starts at the middle one, bends as it is swiped, and has two buttons for everyone who does not swipe. */
export function strip(gallery: HTMLElement) {
  const row = gallery.querySelector<HTMLElement>('.sites')!;
  const items = [...row.querySelectorAll<HTMLElement>('li')];
  const [back, next] = gallery.querySelectorAll<HTMLButtonElement>('[data-turn]') as unknown as [HTMLButtonElement, HTMLButtonElement];
  const upright = matchMedia('(max-aspect-ratio: 1/1), (max-width: 700px)');
  let now = 3, frame = 0;
  const middle = (i: number) => items[i]!.offsetLeft + items[i]!.offsetWidth / 2 - row.clientWidth / 2;
  const bend = () => {
    frame = 0;
    if (!upright.matches) return;
    const step = items[1]!.offsetLeft - items[0]!.offsetLeft;
    const at = row.scrollLeft;
    items.forEach((item, i) => item.style.setProperty('--o', Math.max(-1.4, Math.min(1.4, (middle(i) - at) / step)).toFixed(3)));
    now = Math.round((at - middle(0)) / step);
    back.disabled = now <= 0; next.disabled = now >= items.length - 1;
  };
  const show = (i: number, smooth: boolean) => row.scrollTo({ left: middle(Math.max(0, Math.min(items.length - 1, i))), behavior: smooth && !document.documentElement.classList.contains('still') ? 'smooth' : 'instant' });
  const settle = () => { if (!upright.matches) { row.scrollLeft = 0; return; } show(now, false); bend(); };
  row.addEventListener('scroll', () => { frame ||= requestAnimationFrame(bend); }, { passive: true });
  for (const button of [back, next]) button.addEventListener('click', () => show(now + Number(button.dataset.turn), true));
  // Tabbing through the links brings each one to the middle.
  row.addEventListener('focusin', (event) => { const i = items.findIndex((item) => item.contains(event.target as Node)); if (upright.matches && i >= 0 && (event.target as Element).matches(':focus-visible')) show(i, true); });
  let width = 0;
  new ResizeObserver(() => { if (row.clientWidth !== width) { width = row.clientWidth; settle(); } }).observe(row);
  settle();
}
