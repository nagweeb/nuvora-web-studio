/** Whether things may move, shared by every page and scene. On, unless the visitor's device is set to reduce motion. */
const root = document.documentElement;
export const moving = () => root.classList.contains('motion');
/** Runs whenever that device setting changes while the page is open. */
export const onMotion = (run: (on: boolean) => void) => addEventListener('motionchange', () => run(moving()));

matchMedia('(prefers-reduced-motion: reduce)').addEventListener('change', ({ matches }) => {
  root.classList.toggle('motion', !matches);
  root.classList.toggle('still', matches);
  root.classList.remove('intro');
  dispatchEvent(new Event('motionchange'));
});
