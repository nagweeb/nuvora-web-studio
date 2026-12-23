import type { ImageMetadata } from 'astro';

const posters = import.meta.glob<{ default: ImageMetadata }>('../assets/posters/*.{jpg,png,webp}', { eager: true });
const captures = import.meta.glob<{ default: ImageMetadata }>('../assets/captures/*.{jpg,png,webp}', { eager: true });
const previews = import.meta.glob<{ default: ImageMetadata }>('../assets/previews/*.png', { eager: true });
const pick = (set: typeof posters, name: string) => Object.entries(set).find(([path]) => path.split('/').pop()!.split('.')[0] === name)?.[1].default;

export type Slug =
  | 'exotic-sound-tint'
  | 'princess-restaurant'
  | 'robs-tires'
  | 'klines-restaurant'
  | 'palma-cutz-studio'
  | 'k-bar'
  | 'village-store-diner';

export interface Project {
  slug: Slug;
  /** 01 to 07, in the order they are shown. */
  number: string;
  name: string;
  /** Under its small preview. */
  short?: string;
  /** Left out when it has not been confirmed. */
  place?: string;
  category: string;
  live: string;
  /** False only after a check in a signed-out browser fails. The link then says the demo is unavailable. */
  available: boolean;
  /** One line under the picture. */
  line: string;
  goal: string;
  tryIt: string;
  decision: { title: string; text: string[] };
  /** What the picture shows, for people who cannot see it. */
  alt: string;
  accent: string;
  /** How the two captures of the live concept are described. */
  shots: { desktop: string; phone: string };
}

const live = (repo: string) => `https://nagweeb.github.io/${repo}/`;

export const projects: Project[] = [
  {
    slug: 'exotic-sound-tint',
    number: '01',
    name: 'Exotic Sound & Tint',
    place: 'Salisbury, MD',
    category: 'Automotive customization',
    live: live('exotic-sound-tint-concept'),
    available: true,
    line: 'Change the window tint and see what each percentage really looks like.',
    goal: 'Let a driver see the tint, the lights and the ride height before asking for a quote.',
    tryIt: 'Try a different tint.',
    decision: {
      title: 'Show the choice before the form',
      text: [
        'Tint is sold by percentage, and most people do not know what 20% looks like. So the page lets you change the glass on a real side view, with the light that gets through written next to each choice.',
        'By the time someone reaches the quote form they already know which number to ask for. That is a shorter call for the shop too.',
      ],
    },
    alt: 'A dark coupe in a studio, seen from the side, its headlight on and a red glow under the sills.',
    accent: '#ff3b2f',
    shots: { desktop: 'The first screen of the live concept. My render of a coupe stands in for the shop’s photograph.', phone: 'The same opening on a phone.' },
  },
  {
    slug: 'princess-restaurant',
    number: '02',
    name: 'Princess Restaurant',
    place: 'Frostburg, MD',
    category: 'Restaurant',
    live: live('princess-restaurant-concept'),
    available: true,
    line: 'A milkshake is poured, topped and handed over in under four seconds.',
    goal: 'Make someone want a booth and a milkshake, then show them the menu while they still do.',
    tryIt: 'Pour it again.',
    decision: {
      title: 'The last frame is the photograph',
      text: [
        'Most food videos end with a jump: the clip stops, and a slightly different picture replaces it. Here the last frame and the still are the same render, at the same size and crop, so the pour simply comes to rest.',
        'On a slow connection the clip never starts and the finished shake is already there. Nobody waits for dessert.',
      ],
    },
    alt: 'A chocolate milkshake in a tall soda glass, with piped cream and a striped straw, in front of a burgundy booth.',
    accent: '#d8a45a',
    shots: { desktop: 'The first screen of the live concept, with the finished milkshake.', phone: 'The same opening on a phone, with the call button in reach.' },
  },
  {
    slug: 'robs-tires',
    number: '03',
    name: 'Rob’s Tires',
    place: 'Baltimore, MD',
    category: 'Tire shop',
    live: live('robs-tires-baltimore'),
    available: true,
    line: 'A full 3D wheel that changes shape when you change the size.',
    goal: 'Help someone read the numbers on their own tire, so they can ask for the right one.',
    tryIt: 'Drag to spin the wheel.',
    decision: {
      title: 'The numbers change the wheel',
      text: [
        '225/45R17 means nothing until you see it move. Change the width and the tire gets wider. Lower the second number and the sidewall shrinks. The model is rebuilt from the same arithmetic the size describes.',
        'If a phone cannot draw 3D, it gets 73 rendered angles of the same wheel. You can still turn it, and the size controls say plainly that they need the 3D view.',
      ],
    },
    alt: 'A split-spoke alloy wheel with a black tire, seen at an angle.',
    accent: '#d9dce0',
    shots: { desktop: 'The first screen of the live concept. The wheel can be turned here too.', phone: 'The same opening on a phone.' },
  },
  {
    slug: 'klines-restaurant',
    number: '04',
    name: 'Kline’s Restaurant',
    category: 'Restaurant',
    live: live('klines-restaurant-concept'),
    available: true,
    line: 'A double cheeseburger lands one layer at a time.',
    goal: 'Get an appetite going in two seconds, then get out of the way of the menu.',
    tryIt: 'Drop it again.',
    decision: {
      title: 'Every layer has its own weight',
      text: [
        'The patties fall faster than the bread. Each layer gives a little as it lands, casts a shadow on the one below, and never lifts off again. Those small differences are what make it read as food instead of a slideshow.',
        'It plays once per visit. Come back to the page and the burger is already built, because you came back for the menu.',
      ],
    },
    alt: 'A double-decker cheeseburger with a slice of bun in the middle, held together by a steak knife.',
    accent: '#e2a23b',
    shots: { desktop: 'The first screen of the live concept, with the burger built.', phone: 'The same opening on a phone.' },
  },
  {
    slug: 'palma-cutz-studio',
    number: '05',
    name: 'Palma Cutz Studio',
    short: 'Palma Cutz',
    place: 'Frederick, MD',
    category: 'Barber and salon',
    live: live('palma-cutz-studio'),
    available: true,
    line: 'Pick a cut from the wall, then follow it to a booking.',
    goal: 'Take someone from “that one” to the right service and price without a phone call.',
    tryIt: 'Open a cut and move through the gallery.',
    decision: {
      title: 'The picture knows its price',
      text: [
        'People choose a haircut by pointing at a picture. In most galleries that is where it ends, and they have to find the same cut again in a price list. Here each cut carries its service with it.',
        'Choose one, and the booking step already has the name, the time and the starting price filled in.',
      ],
    },
    alt: 'Three haircuts photographed from behind: a high skin fade, long ash blonde waves and a copper updo.',
    accent: '#c5a46d',
    shots: { desktop: 'The first screen of the live concept. A licensed photograph stands in for the studio’s own.', phone: 'The same opening on a phone.' },
  },
  {
    slug: 'k-bar',
    number: '06',
    name: 'K Bar',
    place: 'Cumberland, MD',
    category: 'American diner',
    live: live('k-bar-cumberland'),
    available: true,
    line: 'An order lands on the counter and gets its stamp.',
    goal: 'Sound like the diner on Virginia Avenue: loud, warm and quick.',
    tryIt: 'Build an order, then stamp it.',
    decision: {
      title: 'Type does the shouting',
      text: [
        'K Bar has a personality before you see any food. So the first screen runs on big soft lettering, a red sunburst and a stamp that lands with a small twist.',
        'The strip of facts under it moves slowly enough to read, stops when you ask it to, and is read out only once by a screen reader.',
      ],
    },
    alt: 'The words What’ll it be today? beside a cream order ticket and a round K Bar stamp, on a red sunburst.',
    accent: '#f0b63f',
    shots: { desktop: 'The first screen of the live concept. A licensed photograph stands in for the diner’s own burger.', phone: 'The same opening on a phone.' },
  },
  {
    slug: 'village-store-diner',
    number: '07',
    name: 'The Village Store & Diner',
    short: 'Village Store',
    place: 'Keymar, MD',
    category: 'Diner and neighborhood store',
    live: live('village-store-diner'),
    available: true,
    line: 'Honey on the shelf, and a menu search that stays with you.',
    goal: 'Answer the two questions people drive over with: what is there to eat, and what else can I pick up?',
    tryIt: 'Search for breakfast.',
    decision: {
      title: 'Quiet on purpose',
      text: [
        'The last concept moves the least. The map settles into place once and then stays put. The work went into the search instead: it follows you down a long menu and filters as you type.',
        'The diner and the store share one building, so they share one switch. You are never more than one tap from the other half.',
      ],
    },
    alt: 'Jars of honey with cream and green labels on a wooden shelf, lit from behind.',
    accent: '#b79a62',
    shots: { desktop: 'The first screen of the live concept. My render of honey jars stands in for the store’s photograph.', phone: 'The same opening on a phone.' },
  },
];

export const poster = (slug: Slug) => pick(posters, slug)!;
export const capture = (slug: Slug, kind: 'desktop' | 'phone') => pick(captures, `${slug}-${kind}`);
export const next = (slug: Slug) => projects[(projects.findIndex((project) => project.slug === slug) + 1) % projects.length]!;
export const preview = (slug: Slug, near = false) => (near && pick(previews, `${slug}-near`)) || pick(previews, slug);
