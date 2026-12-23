export const services = [
  { id: 'design', about: 'website', title: 'Custom website design', text: 'A site drawn for your business from a blank page, not a template with your name on it. It works on a phone first.', demo: 'Watch a page come together.', ask: 'Ask about a new website' },
  { id: 'redesign', about: 'redesign', title: 'Website redesign', text: 'I keep what your customers already use and rebuild what gets in their way: slow pages, small text, a menu nobody can find.', demo: 'Drag across to compare.', ask: 'Ask about a redesign' },
  { id: 'custom', about: 'custom', title: 'Custom development and interactions', text: 'A product people can turn and configure, a booking step, a size finder. Built for your site, or added to the one you have.', demo: 'Type a name and choose a glaze.', ask: 'Ask about a custom feature' },
] as const;
export const steps = [
  { title: 'Discover', text: 'I learn about your business, customers and goals.' },
  { title: 'Design', text: 'You receive a working preview of your website and provide feedback.' },
  { title: 'Develop', text: 'I build the functionality, refine the experience and optimize it across devices.' },
  { title: 'Launch', text: 'Your website goes live on your domain, with guidance on maintaining it.' },
] as const;
