export const services = [
  { id: 'design', about: 'website', title: 'Custom website design', text: 'A site drawn for one business from a blank page. It starts with what your customers came to do, and it is designed on a phone first.', demo: 'Watch a page come together.', ask: 'Ask about a new website' },
  { id: 'redesign', about: 'redesign', title: 'Website redesign', text: 'What your customers already use stays. What gets in their way is rebuilt: slow pages, small text, a menu nobody can find.', demo: 'Drag across to compare.', ask: 'Ask about a redesign' },
  { id: 'custom', about: 'custom', title: 'Custom development and interactions', text: 'A product people can turn and configure, a booking step, a size finder. Built for a new site, or added to the one you have.', demo: 'Type a name and choose a glaze.', ask: 'Ask about a custom feature' },
] as const;
export const steps = [
  { title: 'Conversation', text: 'Your business, your customers, and what the website has to accomplish.' },
  { title: 'Free concept', text: 'If you asked for one, you see a homepage concept before deciding whether to go ahead.' },
  { title: 'Design', text: 'The full design takes shape with your feedback. Nothing is built until you approve it.' },
  { title: 'Development', text: 'The approved design becomes a working website you can open and try.' },
  { title: 'Testing', text: 'Phones, tablets and desktops, keyboards and slow connections, before anyone else sees it.' },
  { title: 'Launch', text: 'The site goes live on your domain, with guidance on looking after it.' },
] as const;
/** The free homepage concept, in the only terms that are offered. */
export const demo = {
  title: 'See what your business could look like online.',
  text: 'Share your business and what you want your website to accomplish. Request a free homepage concept before deciding whether to move forward.',
  ask: 'Request a free demo',
  facts: [
    { q: 'What to send', a: 'What your business does, who it serves, and what a visitor should be able to do. A link to your current site helps, but you do not need one.' },
    { q: 'What you receive', a: 'A concept for one page, your homepage. It is free.' },
    { q: 'What happens next', a: 'You decide. There is no obligation, and paid work starts only after an agreement in writing.' },
  ],
} as const;
