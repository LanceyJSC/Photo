import { LatLng } from './geo';

export type CategoryId =
  | 'food' | 'cafe' | 'drinks' | 'grocery' | 'shop' | 'sights'
  | 'parks' | 'fun' | 'health' | 'money' | 'stay' | 'services';

export type Category = { id: CategoryId; label: string; emoji: string; color: string };

export const CATEGORIES: Category[] = [
  { id: 'food', label: 'Food', emoji: '🍽️', color: '#F2711C' },
  { id: 'cafe', label: 'Cafés', emoji: '☕', color: '#A0673B' },
  { id: 'drinks', label: 'Bars', emoji: '🍸', color: '#8E44AD' },
  { id: 'grocery', label: 'Groceries', emoji: '🛒', color: '#21A453' },
  { id: 'shop', label: 'Shops', emoji: '🛍️', color: '#2F80ED' },
  { id: 'sights', label: 'Sights', emoji: '🏛️', color: '#E0457B' },
  { id: 'parks', label: 'Parks', emoji: '🌳', color: '#3C9A3C' },
  { id: 'fun', label: 'Fun', emoji: '🎭', color: '#D64545' },
  { id: 'health', label: 'Health', emoji: '💊', color: '#E5484D' },
  { id: 'money', label: 'Cash', emoji: '🏧', color: '#0E9F9A' },
  { id: 'stay', label: 'Hotels', emoji: '🛏️', color: '#5B5BD6' },
  { id: 'services', label: 'Services', emoji: '📮', color: '#6B7280' },
];
export const CATEGORY: Record<CategoryId, Category> = Object.fromEntries(
  CATEGORIES.map((c) => [c.id, c]),
) as Record<CategoryId, Category>;

export type Place = {
  id: string;
  name: string;
  coord: LatLng;
  category: CategoryId;
  /** Human label for what it is, e.g. "Italian restaurant", "Pharmacy". */
  kind: string;
  emoji: string;
  tags: Record<string, string>;
};

const AMENITY: Record<string, [CategoryId, string, string?]> = {
  restaurant: ['food', 'Restaurant'],
  fast_food: ['food', 'Fast food', '🍔'],
  food_court: ['food', 'Food court'],
  bbq: ['food', 'BBQ'],
  cafe: ['cafe', 'Café'],
  ice_cream: ['cafe', 'Ice cream', '🍦'],
  bar: ['drinks', 'Bar'],
  pub: ['drinks', 'Pub', '🍺'],
  biergarten: ['drinks', 'Beer garden', '🍺'],
  nightclub: ['drinks', 'Nightclub', '🪩'],
  pharmacy: ['health', 'Pharmacy'],
  hospital: ['health', 'Hospital', '🏥'],
  clinic: ['health', 'Clinic', '🩺'],
  doctors: ['health', 'Doctor', '🩺'],
  dentist: ['health', 'Dentist', '🦷'],
  veterinary: ['health', 'Vet', '🐾'],
  atm: ['money', 'ATM'],
  bank: ['money', 'Bank', '🏦'],
  bureau_de_change: ['money', 'Currency exchange', '💱'],
  cinema: ['fun', 'Cinema', '🎬'],
  theatre: ['fun', 'Theatre'],
  arts_centre: ['fun', 'Arts centre', '🎨'],
  music_venue: ['fun', 'Music venue', '🎵'],
  library: ['services', 'Library', '📚'],
  post_office: ['services', 'Post office'],
  fuel: ['services', 'Petrol station', '⛽'],
  charging_station: ['services', 'EV charging', '🔌'],
  toilets: ['services', 'Toilets', '🚻'],
  police: ['services', 'Police', '🚓'],
  marketplace: ['grocery', 'Market', '🧺'],
  place_of_worship: ['sights', 'Place of worship', '⛪'],
};

const SHOP_GROCERY: Record<string, string> = {
  supermarket: 'Supermarket', convenience: 'Convenience store', greengrocer: 'Greengrocer',
  butcher: 'Butcher', deli: 'Deli', alcohol: 'Off-licence', beverages: 'Drinks shop',
  cheese: 'Cheese shop', seafood: 'Fishmonger', organic: 'Organic shop', health_food: 'Health food',
};
const SHOP_CAFE: Record<string, string> = { bakery: 'Bakery', pastry: 'Patisserie', coffee: 'Coffee shop', confectionery: 'Sweet shop' };
const SHOP_EMOJI: Record<string, string> = {
  bakery: '🥐', pastry: '🧁', clothes: '👕', shoes: '👟', books: '📚', florist: '💐', hairdresser: '💇',
  beauty: '💅', electronics: '📱', mobile_phone: '📱', hardware: '🔧', doityourself: '🔧', bicycle: '🚲',
  jewelry: '💍', optician: '👓', chemist: '🧴', gift: '🎁', toys: '🧸', sports: '⚽', furniture: '🛋️',
  pet: '🐾', car_repair: '🔧', laundry: '🧺', dry_cleaning: '🧺', alcohol: '🍷', butcher: '🥩',
  greengrocer: '🥦', convenience: '🏪', newsagent: '📰', department_store: '🏬', mall: '🏬',
};
const TOURISM: Record<string, [CategoryId, string, string?]> = {
  attraction: ['sights', 'Attraction', '⭐'],
  museum: ['sights', 'Museum'],
  gallery: ['sights', 'Gallery', '🖼️'],
  viewpoint: ['sights', 'Viewpoint', '🔭'],
  artwork: ['sights', 'Artwork', '🗿'],
  zoo: ['fun', 'Zoo', '🦁'],
  aquarium: ['fun', 'Aquarium', '🐠'],
  theme_park: ['fun', 'Theme park', '🎢'],
  hotel: ['stay', 'Hotel'],
  hostel: ['stay', 'Hostel'],
  guest_house: ['stay', 'Guest house'],
  motel: ['stay', 'Motel'],
  apartment: ['stay', 'Apartment'],
  information: ['services', 'Tourist info', 'ℹ️'],
};
const LEISURE: Record<string, [CategoryId, string, string?]> = {
  park: ['parks', 'Park'],
  garden: ['parks', 'Garden', '🌷'],
  nature_reserve: ['parks', 'Nature reserve', '🌲'],
  playground: ['parks', 'Playground', '🛝'],
  fitness_centre: ['fun', 'Gym', '🏋️'],
  sports_centre: ['fun', 'Sports centre', '🏟️'],
  swimming_pool: ['fun', 'Swimming pool', '🏊'],
  bowling_alley: ['fun', 'Bowling', '🎳'],
  escape_game: ['fun', 'Escape room', '🔐'],
  amusement_arcade: ['fun', 'Arcade', '🕹️'],
};

const pretty = (v: string) => (v.charAt(0).toUpperCase() + v.slice(1)).replace(/_/g, ' ');

/** Cuisine tag ("italian;pizza") → "Italian restaurant". */
function withCuisine(kind: string, tags: Record<string, string>) {
  const c = tags.cuisine?.split(/[;,]/)[0]?.trim();
  if (!c || kind !== 'Restaurant') return kind;
  return `${pretty(c)} restaurant`;
}

function classify(tags: Record<string, string>): Omit<Place, 'id' | 'name' | 'coord' | 'tags'> | null {
  const a = tags.amenity, s = tags.shop, t = tags.tourism, l = tags.leisure;
  if (a && AMENITY[a]) {
    const [cat, kind, emoji] = AMENITY[a];
    return { category: cat, kind: withCuisine(kind, tags), emoji: emoji ?? CATEGORY[cat].emoji };
  }
  if (s && s !== 'vacant' && s !== 'yes') {
    if (SHOP_GROCERY[s]) return { category: 'grocery', kind: SHOP_GROCERY[s], emoji: SHOP_EMOJI[s] ?? '🛒' };
    if (SHOP_CAFE[s]) return { category: 'cafe', kind: SHOP_CAFE[s], emoji: SHOP_EMOJI[s] ?? '☕' };
    if (s === 'chemist') return { category: 'health', kind: 'Chemist', emoji: '🧴' };
    return { category: 'shop', kind: pretty(s), emoji: SHOP_EMOJI[s] ?? '🛍️' };
  }
  if (t && TOURISM[t]) {
    const [cat, kind, emoji] = TOURISM[t];
    return { category: cat, kind, emoji: emoji ?? CATEGORY[cat].emoji };
  }
  if (l && LEISURE[l]) {
    const [cat, kind, emoji] = LEISURE[l];
    return { category: cat, kind, emoji: emoji ?? CATEGORY[cat].emoji };
  }
  if (tags.historic && tags.historic !== 'yes') return { category: 'sights', kind: pretty(tags.historic), emoji: '🏰' };
  return null;
}

/** Things worth showing even without a name (an unnamed ATM is still an ATM). */
const UNNAMED_OK = new Set(['atm', 'toilets', 'pharmacy', 'charging_station', 'fuel']);

// Several public Overpass servers: if one is busy or down we try the next.
const SERVERS = [
  'https://overpass-api.de/api/interpreter',
  'https://overpass.private.coffee/api/interpreter',
  'https://maps.mail.ru/osm/tools/overpass/api/interpreter',
];
const UA = 'NearbyApp/1.0 (Expo; personal use)';

function query(c: LatLng, radius: number) {
  const around = `(around:${Math.round(radius)},${c.latitude.toFixed(6)},${c.longitude.toFixed(6)})`;
  return `[out:json][timeout:20];
(
  nwr${around}[name][~"^(amenity|shop|tourism|leisure|historic)$"~"."];
  nwr${around}[amenity~"^(${[...UNNAMED_OK].join('|')})$"];
);
out tags center qt 600;`;
}

async function fetchWithTimeout(url: string, init: RequestInit, ms: number) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), ms);
  try {
    return await fetch(url, { ...init, signal: ctl.signal });
  } finally {
    clearTimeout(timer);
  }
}

type OsmElement = {
  type: 'node' | 'way' | 'relation';
  id: number;
  lat?: number;
  lon?: number;
  center?: { lat: number; lon: number };
  tags?: Record<string, string>;
};

/** Fetch places within `radius` metres of `center`. Throws if every server fails. */
export async function fetchPlaces(center: LatLng, radius: number): Promise<Place[]> {
  const body = 'data=' + encodeURIComponent(query(center, radius));
  let lastErr: unknown;
  for (const url of SERVERS) {
    try {
      const res = await fetchWithTimeout(
        url,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/x-www-form-urlencoded', Accept: 'application/json', 'User-Agent': UA },
          body,
        },
        25000,
      );
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const json = (await res.json()) as { elements?: OsmElement[] };
      return parse(json.elements ?? []);
    } catch (e) {
      lastErr = e;
    }
  }
  throw lastErr instanceof Error ? lastErr : new Error('Could not reach the map data servers');
}

function parse(elements: OsmElement[]): Place[] {
  const out: Place[] = [];
  const seen = new Set<string>();
  for (const el of elements) {
    const tags = el.tags ?? {};
    const lat = el.lat ?? el.center?.lat, lon = el.lon ?? el.center?.lon;
    if (lat == null || lon == null) continue;
    const cls = classify(tags);
    if (!cls) continue;
    const name = tags.name || tags.brand || (tags.amenity && UNNAMED_OK.has(tags.amenity) ? cls.kind : '');
    if (!name) continue;
    // The same shop is often mapped as a node and a building outline: keep one.
    const key = `${name.toLowerCase()}|${lat.toFixed(4)}|${lon.toFixed(4)}`;
    if (seen.has(key)) continue;
    seen.add(key);
    out.push({ id: `${el.type[0]}${el.id}`, name, coord: { latitude: lat, longitude: lon }, tags, ...cls });
  }
  return out;
}

export function addressOf(p: Place): string | null {
  const t = p.tags;
  const street = [t['addr:housenumber'], t['addr:street']].filter(Boolean).join(' ');
  const parts = [street, t['addr:city'] || t['addr:suburb']].filter(Boolean);
  return parts.length ? parts.join(', ') : null;
}

export const websiteOf = (p: Place) => p.tags.website || p.tags['contact:website'] || null;
export const phoneOf = (p: Place) => p.tags.phone || p.tags['contact:phone'] || null;
