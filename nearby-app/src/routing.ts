import { LatLng, cumulative, sayDistance } from './geo';

export type Mode = 'walk' | 'bike' | 'drive';
export const MODES: { id: Mode; label: string; emoji: string }[] = [
  { id: 'walk', label: 'Walk', emoji: '🚶' },
  { id: 'bike', label: 'Cycle', emoji: '🚲' },
  { id: 'drive', label: 'Drive', emoji: '🚗' },
];

export type Step = {
  /** Distance along the route where this manoeuvre happens, metres. */
  at: number;
  location: LatLng;
  text: string;
  /** Short spoken version, without the distance prefix. */
  speech: string;
  arrow: string;
  road: string;
};

export type Route = {
  line: LatLng[];
  cum: number[];
  distance: number;
  duration: number;
  steps: Step[];
  mode: Mode;
  /** True for the compass fallback: a straight line, not a street route. */
  straight?: boolean;
};

// FOSSGIS runs separate OSRM servers per profile (the openstreetmap.org directions use them).
// The profile is chosen by the routed-* path; OSRM ignores the name after /v1/, and
// openstreetmap.org itself always sends "driving" there, so we do the same.
const SERVERS: Record<Mode, string[]> = {
  walk: ['https://routing.openstreetmap.de/routed-foot/route/v1/driving'],
  bike: ['https://routing.openstreetmap.de/routed-bike/route/v1/driving'],
  drive: [
    'https://routing.openstreetmap.de/routed-car/route/v1/driving',
    'https://router.project-osrm.org/route/v1/driving',
  ],
};
const UA = 'NearbyApp/1.0 (Expo; personal use)';

type OsrmStep = {
  distance: number;
  duration: number;
  name: string;
  ref?: string;
  destinations?: string;
  maneuver: { type: string; modifier?: string; location: [number, number]; exit?: number };
};
type OsrmRoute = {
  distance: number;
  duration: number;
  geometry: { coordinates: [number, number][] };
  legs: { steps: OsrmStep[] }[];
};

export async function fetchRoute(from: LatLng, to: LatLng, mode: Mode, heading?: number | null): Promise<Route> {
  const coords = `${from.longitude},${from.latitude};${to.longitude},${to.latitude}`;
  // Tell the router which way we're facing so the first instruction doesn't start with a U-turn
  // we'd never make. Format: bearing,range per coordinate.
  const bearings = heading != null && isFinite(heading) && mode === 'drive' ? `&bearings=${Math.round(heading)},60;` : '';
  let lastErr: unknown;
  for (const base of SERVERS[mode]) {
    try {
      const ctl = new AbortController();
      const timer = setTimeout(() => ctl.abort(), 20000);
      let res: Response;
      try {
        res = await fetch(
          `${base}/${coords}?overview=full&geometries=geojson&steps=true&alternatives=false${bearings}`,
          { headers: { Accept: 'application/json', 'User-Agent': UA }, signal: ctl.signal },
        );
      } finally {
        clearTimeout(timer);
      }
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const json = (await res.json()) as { code: string; message?: string; routes?: OsrmRoute[] };
      if (json.code !== 'Ok' || !json.routes?.length) throw new Error(json.message || 'No route found');
      return build(json.routes[0], mode);
    } catch (e) {
      lastErr = e;
    }
  }
  throw lastErr instanceof Error ? lastErr : new Error('Could not get directions');
}

function build(r: OsrmRoute, mode: Mode): Route {
  const line = r.geometry.coordinates.map(([lon, lat]) => ({ latitude: lat, longitude: lon }));
  const steps: Step[] = [];
  let at = 0;
  for (const leg of r.legs) {
    for (const s of leg.steps) {
      const { text, speech, arrow } = describe(s, mode);
      steps.push({
        at,
        location: { latitude: s.maneuver.location[1], longitude: s.maneuver.location[0] },
        text,
        speech,
        arrow,
        road: roadName(s),
      });
      at += s.distance;
    }
  }
  // Step distances and the geometry are measured slightly differently; rescale so the
  // manoeuvre positions line up with distances measured along the drawn line.
  const cum = cumulative(line);
  const total = cum[cum.length - 1] || r.distance;
  const scale = at > 0 ? total / at : 1;
  for (const s of steps) s.at *= scale;
  return { line, cum, distance: total, duration: r.duration, steps, mode };
}

function roadName(s: OsrmStep) {
  if (s.name && s.ref) return `${s.name} (${s.ref})`;
  return s.name || s.ref || '';
}

const ARROWS: Record<string, string> = {
  uturn: '⤺', 'sharp right': '↱', right: '→', 'slight right': '↗', straight: '↑',
  'slight left': '↖', left: '←', 'sharp left': '↰',
};

const ordinal = (n: number) => {
  const s = ['th', 'st', 'nd', 'rd'], v = n % 100;
  return n + (s[(v - 20) % 10] || s[v] || s[0]);
};

function describe(s: OsrmStep, mode: Mode): { text: string; speech: string; arrow: string } {
  const { type, modifier, exit } = s.maneuver;
  const road = roadName(s);
  const onto = road ? ` onto ${road}` : '';
  const dir = modifier ?? 'straight';
  const arrow = ARROWS[dir] ?? '↑';
  const turnWord = (m: string) =>
    m === 'uturn' ? 'Make a U-turn'
    : m === 'straight' ? 'Go straight'
    : m.startsWith('slight') ? `Bear ${m.replace('slight ', '')}`
    : m.startsWith('sharp') ? `Turn sharp ${m.replace('sharp ', '')}`
    : `Turn ${m}`;

  let text: string;
  switch (type) {
    case 'depart': {
      const [verb, ing] = mode === 'walk' ? ['Walk', 'walking'] : mode === 'bike' ? ['Ride', 'riding'] : ['Drive', 'driving'];
      text = road ? `${verb} along ${road}` : `Start ${ing}`;
      return { text, speech: text, arrow: '↑' };
    }
    case 'arrive': {
      const side = modifier === 'left' || modifier === 'right' ? `, on the ${modifier}` : '';
      text = `Arrive at your destination${side}`;
      return { text, speech: `You'll arrive at your destination${side}`, arrow: '🏁' };
    }
    case 'roundabout':
    case 'rotary':
      text = exit ? `At the roundabout, take the ${ordinal(exit)} exit${onto}` : `Go around the roundabout${onto}`;
      return { text, speech: text, arrow: '⟳' };
    case 'exit roundabout':
    case 'exit rotary':
      text = `Exit the roundabout${onto}`;
      return { text, speech: text, arrow };
    case 'fork':
      text = `Keep ${dir.includes('left') ? 'left' : dir.includes('right') ? 'right' : 'straight'} at the fork${onto}`;
      return { text, speech: text, arrow };
    case 'merge':
      text = `Merge${dir.includes('left') ? ' left' : dir.includes('right') ? ' right' : ''}${onto}`;
      return { text, speech: text, arrow };
    case 'on ramp':
      text = `Take the ramp${dir.includes('left') ? ' on the left' : dir.includes('right') ? ' on the right' : ''}${onto}`;
      return { text, speech: text, arrow };
    case 'off ramp':
      text = `Take the exit${s.destinations ? ` towards ${s.destinations}` : onto}`;
      return { text, speech: text, arrow };
    case 'end of road':
      text = `At the end of the road, ${turnWord(dir).toLowerCase()}${onto}`;
      return { text, speech: text, arrow };
    case 'continue':
    case 'new name':
      text = dir === 'straight' ? `Continue${onto || ' straight'}` : `${turnWord(dir)} to stay${road ? ` on ${road}` : ' on the route'}`;
      return { text, speech: text, arrow };
    default:
      text = `${turnWord(dir)}${onto}`;
      return { text, speech: text, arrow };
  }
}

/** "In 200 metres, turn left onto High Street" */
export const announce = (step: Step, metres: number) =>
  metres < 15 ? step.speech : `In ${sayDistance(metres)}, ${step.speech.charAt(0).toLowerCase()}${step.speech.slice(1)}`;

/** Fallback when no route can be fetched: a straight line, so the compass still works. */
export function straightLine(from: LatLng, to: LatLng, mode: Mode, metres: number): Route {
  const speed = mode === 'walk' ? 1.35 : mode === 'bike' ? 4.5 : 9; // m/s
  const line = [from, to];
  return {
    line,
    cum: [0, metres],
    distance: metres,
    duration: metres / speed,
    mode,
    straight: true,
    steps: [
      { at: 0, location: from, text: 'Head towards your destination', speech: 'Head towards your destination', arrow: '↑', road: '' },
      { at: metres, location: to, text: 'Arrive at your destination', speech: "You'll arrive at your destination", arrow: '🏁', road: '' },
    ],
  };
}
