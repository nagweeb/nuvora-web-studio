/** The motion switch, shared by every page and every scene. */
const root = document.documentElement;
export const moving = () => root.classList.contains('motion');
/** Runs now and again whenever the visitor turns motion on or off. */
export const onMotion = (run: (on: boolean) => void) => addEventListener('motionchange', () => run(moving()));

const toggles = document.querySelectorAll<HTMLButtonElement>('[data-motion-toggle]');
const show = () => {
  for (const toggle of toggles) {
    toggle.setAttribute('aria-pressed', String(moving()));
    toggle.querySelector('[data-motion-state]')!.textContent = moving() ? 'on' : 'off';
  }
};
const set = (on: boolean) => {
  root.classList.toggle('motion', on);
  root.classList.toggle('still', !on);
  root.classList.remove('intro');
  show();
  dispatchEvent(new Event('motionchange'));
};
for (const toggle of toggles) {
  toggle.addEventListener('click', () => {
    set(!moving());
    try { localStorage.setItem('nuvora-motion', moving() ? 'on' : 'off'); } catch { /* The choice then lasts for this page. */ }
  });
}
matchMedia('(prefers-reduced-motion: reduce)').addEventListener('change', (event) => {
  let saved: string | null = null;
  try { saved = localStorage.getItem('nuvora-motion'); } catch { /* Storage is off. */ }
  if (!saved) set(!event.matches);
});
show();
