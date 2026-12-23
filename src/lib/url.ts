/** Keeps links and files working at a domain root and in a GitHub Pages sub-folder. */
const base = import.meta.env.BASE_URL.replace(/\/?$/, '/');
export const withBase = (path = '') => base + path.replace(/^\//, '');
