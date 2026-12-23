/** Everything about the studio that may change lives in this one file. */
export const site = {
  name: 'Nuvora Web Studio',
  wordmark: 'Nuvora',
  descriptor: 'Independent Web Design & Development',
  author: 'Youssef Naguib',
  region: 'Maryland',
  title: 'Nuvora Web Studio | Web Design & Development by Youssef Naguib',
  description:
    'I am Youssef Naguib. I design and build websites for local businesses in Maryland. Spin a wheel, compare window tint and explore seven interactive concepts.',
};

/**
 * Where a project inquiry goes. With both empty, the form only copies the message and says so.
 * - email     a public address for this studio. Shows "Open email draft" and "Copy email".
 * - endpoint  the form's address from Formspree, like https://formspree.io/f/abcdwxyz. Shows "Send inquiry". It is public in the page source,
 *             so never put a private key in it.
 */
export const contact = {
  email: '',
  endpoint: 'https://formspree.io/f/myejbwvl',
  /** Named on the privacy page. Change it if you ever use another service. */
  service: { name: 'Formspree', privacy: 'https://formspree.io/legal/privacy-policy/' },
};
