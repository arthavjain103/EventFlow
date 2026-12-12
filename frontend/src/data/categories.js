/**
 * Canonical categories and imagery.
 *
 * The backend stores event.image_url optionally; when absent the UI falls
 * back to these category images (Unsplash, cropped). EventCard also swaps
 * to a seeded placeholder on image error so cards never render broken.
 */

const img = (id, w = 1200) =>
  `https://images.unsplash.com/${id}?auto=format&fit=crop&w=${w}&q=80`;

export const CATEGORY_IMAGES = {
  Concerts: img('photo-1470229722913-7c0e2dbbafd3'),
  Conferences: img('photo-1540575467063-178a50c2df87'),
  Sports: img('photo-1461896836934-ffe607ba8211'),
  Theatre: img('photo-1507924538820-ede94a04019d'),
  Workshops: img('photo-1517245386807-bb43f82c33c4'),
};

export const CATEGORIES = [
  {
    name: 'Concerts',
    tagline: 'Live music, loud crowds, unforgettable nights.',
    tile: 'bg-tile-sky',
    textOnTile: 'text-white',
  },
  {
    name: 'Conferences',
    tagline: 'Ideas, industries and the people shaping them.',
    tile: 'bg-tile-gold',
    textOnTile: 'text-ink-900',
  },
  {
    name: 'Sports',
    tagline: 'Match days, marathons and medal moments.',
    tile: 'bg-tile-tangerine',
    textOnTile: 'text-white',
  },
  {
    name: 'Theatre',
    tagline: 'Stories told live, under stage lights.',
    tile: 'bg-tile-rose',
    textOnTile: 'text-white',
  },
  {
    name: 'Workshops',
    tagline: 'Hands-on learning, small rooms, real skills.',
    tile: 'bg-tile-leaf',
    textOnTile: 'text-ink-900',
  },
];

export const CATEGORY_NAMES = CATEGORIES.map((c) => c.name);

export function categoryMeta(name) {
  return CATEGORIES.find((c) => c.name?.toLowerCase() === String(name || '').toLowerCase()) || null;
}

export function eventImage(event) {
  if (!event) return CATEGORY_IMAGES.Concerts;
  if (event.image_url) return event.image_url;
  return CATEGORY_IMAGES[event.category] || CATEGORY_IMAGES.Concerts;
}

export function imageFallback(seed) {
  return `https://picsum.photos/seed/eventflow-${encodeURIComponent(seed || 'event')}/1200/800`;
}

const BLURBS = {
  Concerts:
    'An evening of live performance with a full production setup — expect a packed room, a loud crowd and a setlist that keeps everyone on their feet. Doors open 45 minutes before showtime; carry a valid ID for entry.',
  Conferences:
    'A full-day gathering of practitioners and speakers: keynote sessions in the morning, focused breakouts after lunch, and plenty of room to meet people between sessions. Registration opens 30 minutes prior.',
  Sports:
    'Game-day energy from the first whistle. Arrive early to soak in the atmosphere, find your seat, and cheer your side on. Bag checks apply at the gate, so pack light.',
  Theatre:
    'A live stage performance with reserved-style seating zones and a short intermission. Latecomers are seated at the house manager\u2019s discretion — please arrive 20 minutes early.',
  Workshops:
    'A small-group, hands-on session led by a practitioner. Materials are provided; bring a notebook and an open mind. Seats are limited so the instructor can work with everyone.',
};

export function eventBlurb(event) {
  if (!event) return BLURBS.Concerts;
  if (event.description?.trim()) return event.description;
  return BLURBS[event.category] || BLURBS.Concerts;
}

export const HERO_IMAGES = {
  left: img('photo-1492684223066-81342ee5ff30', 900),
  center: CATEGORY_IMAGES.Concerts,
  right: CATEGORY_IMAGES.Sports,
};

export const AUTH_PANEL_IMAGE = img('photo-1533174072545-7a4b6ad7a6c3', 1400);
