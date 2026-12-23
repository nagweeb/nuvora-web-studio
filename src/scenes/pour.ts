/** Plays the pour over the finished shake. The clip stops on the same frame as the picture under it, at the same size, and then steps aside. */
const START_BY = 4000;
export function pourer(stage: HTMLElement) {
  const box = stage.querySelector<HTMLElement>('[data-box]')!;
  const video = box.querySelector('video')!;
  let run = 0;
  const stop = () => { run++; video.pause(); box.dataset.state = ''; };
  async function pour() {
    const mine = ++run;
    box.dataset.state = 'first';
    try {
      if (!video.src) { video.src = stage.dataset.video!; video.load(); }
      video.pause();
      await Promise.race([
        video.readyState >= 4 ? null : new Promise((done, fail) => {
          video.addEventListener('canplaythrough', done, { once: true });
          video.addEventListener('error', fail, { once: true });
        }),
        new Promise((_, fail) => setTimeout(fail, START_BY)),
      ]);
      video.currentTime = 0;
      const shown = new Promise<void>((done) => ('requestVideoFrameCallback' in video ? video.requestVideoFrameCallback(() => done()) : setTimeout(done, 60)));
      await video.play();
      await shown;
      if (mine === run) box.dataset.state = 'pour';
    } catch {
      // Too slow, blocked or missing: the finished shake is already there.
      if (mine === run) box.dataset.state = '';
    }
  }
  video.addEventListener('ended', () => (box.dataset.state = ''));
  // Never plays off screen. It simply finishes.
  new IntersectionObserver(([entry]) => { if (!entry!.isIntersecting && box.dataset.state) stop(); }).observe(stage);
  return { pour, stop };
}
