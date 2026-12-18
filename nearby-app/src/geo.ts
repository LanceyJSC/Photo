export type LatLng = { latitude: number; longitude: number };

const R = 6371008.8; // mean Earth radius, metres
const rad = (d: number) => (d * Math.PI) / 180;
const deg = (r: number) => (r * 180) / Math.PI;

/** Great-circle distance in metres. */
export function distance(a: LatLng, b: LatLng): number {
  const dLat = rad(b.latitude - a.latitude);
  const dLon = rad(b.longitude - a.longitude);
  const h =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(rad(a.latitude)) * Math.cos(rad(b.latitude)) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.min(1, Math.sqrt(h)));
}

/** Initial bearing from a to b, degrees clockwise from north (0–360). */
export function bearing(a: LatLng, b: LatLng): number {
  const φ1 = rad(a.latitude), φ2 = rad(b.latitude), Δλ = rad(b.longitude - a.longitude);
  const y = Math.sin(Δλ) * Math.cos(φ2);
  const x = Math.cos(φ1) * Math.sin(φ2) - Math.sin(φ1) * Math.cos(φ2) * Math.cos(Δλ);
  return (deg(Math.atan2(y, x)) + 360) % 360;
}

export const compassWord = (b: number) =>
  ['north', 'northeast', 'east', 'southeast', 'south', 'southwest', 'west', 'northwest'][Math.round(b / 45) % 8];

/**
 * Local flat projection around `origin` (metres east/north). Accurate to well under a metre
 * over the few kilometres a route covers, and much cheaper than spherical maths per segment.
 */
function toXY(p: LatLng, origin: LatLng) {
  return {
    x: rad(p.longitude - origin.longitude) * R * Math.cos(rad(origin.latitude)),
    y: rad(p.latitude - origin.latitude) * R,
  };
}

export type Snap = {
  /** Index of the route segment (i → i+1) the point is closest to. */
  index: number;
  /** Fraction along that segment, 0–1. */
  t: number;
  /** Distance from the point to the route, metres. */
  offRoute: number;
  /** Distance travelled along the route to the snapped point, metres. */
  along: number;
  snapped: LatLng;
};

/** Cumulative distance at each vertex of a polyline. */
export function cumulative(line: LatLng[]): number[] {
  const out = [0];
  for (let i = 1; i < line.length; i++) out.push(out[i - 1] + distance(line[i - 1], line[i]));
  return out;
}

/**
 * Snap a position onto a polyline. Searches forward from `fromIndex` (where we were last time)
 * a limited window first, so a route that doubles back on itself doesn't make us jump ahead,
 * then falls back to the whole line if nothing nearby fits.
 */
export function snapToLine(p: LatLng, line: LatLng[], cum: number[], fromIndex = 0): Snap {
  const best = (start: number, end: number): Snap => {
    let res: Snap = { index: 0, t: 0, offRoute: Infinity, along: 0, snapped: line[0] };
    for (let i = Math.max(0, start); i < Math.min(line.length - 1, end); i++) {
      const a = toXY(line[i], p), b = toXY(line[i + 1], p);
      const dx = b.x - a.x, dy = b.y - a.y;
      const len2 = dx * dx + dy * dy;
      // point is the origin (0,0) in this projection
      const t = len2 === 0 ? 0 : Math.max(0, Math.min(1, -(a.x * dx + a.y * dy) / len2));
      const cx = a.x + t * dx, cy = a.y + t * dy;
      const d = Math.hypot(cx, cy);
      if (d < res.offRoute) {
        res = {
          index: i,
          t,
          offRoute: d,
          along: cum[i] + t * (cum[i + 1] - cum[i]),
          snapped: {
            latitude: line[i].latitude + t * (line[i + 1].latitude - line[i].latitude),
            longitude: line[i].longitude + t * (line[i + 1].longitude - line[i].longitude),
          },
        };
      }
    }
    return res;
  };
  if (line.length < 2) return { index: 0, t: 0, offRoute: line.length ? distance(p, line[0]) : Infinity, along: 0, snapped: line[0] ?? p };
  const local = best(fromIndex - 2, fromIndex + 60);
  if (local.offRoute < 40) return local;
  const global = best(0, line.length);
  return global.offRoute < local.offRoute ? global : local;
}

/** Point a given distance along a polyline (used to look ahead for camera heading). */
export function pointAlong(line: LatLng[], cum: number[], along: number): LatLng {
  if (along <= 0) return line[0];
  for (let i = 1; i < line.length; i++) {
    if (cum[i] >= along) {
      const seg = cum[i] - cum[i - 1];
      const t = seg === 0 ? 0 : (along - cum[i - 1]) / seg;
      return {
        latitude: line[i - 1].latitude + t * (line[i].latitude - line[i - 1].latitude),
        longitude: line[i - 1].longitude + t * (line[i].longitude - line[i - 1].longitude),
      };
    }
  }
  return line[line.length - 1];
}

// ---------- formatting ----------

/** Imperial for the few countries that use it day to day; metric everywhere else. */
export const IMPERIAL = (() => {
  try {
    const loc = Intl.DateTimeFormat().resolvedOptions().locale || '';
    return /[-_](US|GB|LR|MM)\b/i.test(loc);
  } catch {
    return false;
  }
})();

export function fmtDistance(m: number): string {
  if (!isFinite(m)) return '–';
  if (IMPERIAL) {
    const ft = m * 3.28084;
    if (ft < 1000) return `${Math.max(10, Math.round(ft / 10) * 10)} ft`;
    const mi = m / 1609.344;
    return `${mi < 10 ? mi.toFixed(1) : Math.round(mi)} mi`;
  }
  if (m < 1000) return `${Math.max(5, Math.round(m / 5) * 5)} m`;
  return `${(m / 1000).toFixed(m < 10000 ? 1 : 0)} km`;
}

/** Spoken form ("200 metres", "half a mile"…) so the voice doesn't read "m" as a letter. */
export function sayDistance(m: number): string {
  if (IMPERIAL) {
    const ft = m * 3.28084;
    if (ft < 1000) return `${Math.max(50, Math.round(ft / 50) * 50)} feet`;
    const mi = m / 1609.344;
    if (mi < 0.35) return 'a quarter of a mile';
    if (mi < 0.65) return 'half a mile';
    return `${mi.toFixed(1).replace(/\.0$/, '')} miles`;
  }
  if (m < 1000) return `${Math.max(10, Math.round(m / 10) * 10)} metres`;
  return `${(m / 1000).toFixed(1).replace(/\.0$/, '')} kilometres`;
}

export function fmtDuration(s: number): string {
  if (!isFinite(s)) return '–';
  const min = Math.max(1, Math.round(s / 60));
  if (min < 60) return `${min} min`;
  const h = Math.floor(min / 60), m = min % 60;
  return m ? `${h} h ${m} min` : `${h} h`;
}

export function fmtClock(date: Date): string {
  try {
    return date.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
  } catch {
    return `${date.getHours()}:${String(date.getMinutes()).padStart(2, '0')}`;
  }
}
