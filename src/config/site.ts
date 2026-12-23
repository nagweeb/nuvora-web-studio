/** Everything about the studio that may change lives in this one file. */
export const site = {
  name: 'Nuvora Web Studio',
  descriptor: 'Independent web design & development',
  region: 'Maryland',
  title: 'Nuvora Web Studio | Custom Web Design & Development',
  description:
    'Independent web design and development studio based in Maryland, building custom websites, interactive experiences and digital tools for businesses.',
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

/** Both come from the build environment and are off while empty. See docs/analytics.md. */
export const google = {
  /** Google Analytics 4, like G-XXXXXXXXXX. */
  analytics: /^G-[A-Z0-9]{4,}$/.test(import.meta.env.PUBLIC_GA_MEASUREMENT_ID ?? '') ? (import.meta.env.PUBLIC_GA_MEASUREMENT_ID as string) : '',
  /** The content of Search Console's HTML tag. */
  verification: (import.meta.env.PUBLIC_GOOGLE_SITE_VERIFICATION ?? '') as string,
};
