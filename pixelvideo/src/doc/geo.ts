// Georeferencing for the 1890s Ordnance Survey map images in public/doc (stitched from National Library of Scotland tiles).
// A map image is a block of web-mercator tiles: pixel = (tile coordinate - origin tile) * 256.
import G from '../../public/doc/georef.json';

type Ref = { z: number; X0: number; Y0: number; w: number; h: number; xoff?: number };
const REFS = G as Record<string, Ref>;
export type MapKey = 'map_wc18' | 'map_london15' | 'site_mitre' | 'site_bucks' | 'site_hanbury' | 'site_berner' | 'site_dorset' | 'site_goulston' | 'site_lodging';

export const mapSize = (k: MapKey) => ({ w: REFS[k].w, h: REFS[k].h });
export const geo = (k: MapKey, lat: number, lon: number): [number, number] => {
  const r = REFS[k];
  const n = 2 ** r.z;
  const x = ((lon + 180) / 360 * n - r.X0) * 256 - (r.xoff ?? 0);
  const y = ((1 - Math.asinh(Math.tan((lat * Math.PI) / 180)) / Math.PI) / 2 * n - r.Y0) * 256;
  return [x, y];
};
// metres per image pixel at Whitechapel's latitude
export const mPerPx = (k: MapKey) => (156543.03 * Math.cos((51.516 * Math.PI) / 180)) / 2 ** REFS[k].z;
// convert a point measured on the z18 map (map_wc18 pixels) to lat/lon, so points read off the map work on every image
export const fromWc18 = (x: number, y: number): [number, number] => {
  const n = 2 ** 18;
  const lon = ((x / 256 + 131010) / n) * 360 - 180;
  const yy = (y / 256 + 87150) / n;
  const lat = (Math.atan(Math.sinh(Math.PI * (1 - 2 * yy))) * 180) / Math.PI;
  return [lat, lon];
};

// The five sites, checked against the street names printed on the 1890s map.
export type Site = { lat: number; lon: number; who: string; place: string; date: string };
export const SITES: Record<'nichols' | 'chapman' | 'stride' | 'eddowes' | 'kelly', Site> = {
  nichols: { lat: 51.52016, lon: -0.06076, who: 'Mary Ann Nichols', place: "Buck's Row", date: '31 Aug 1888' },
  chapman: { lat: 51.52046, lon: -0.07217, who: 'Annie Chapman', place: '29 Hanbury Street', date: '8 Sep 1888' },
  stride: { lat: 51.51366, lon: -0.06562, who: 'Elizabeth Stride', place: "Dutfield's Yard, Berner Street", date: '30 Sep 1888' },
  eddowes: { lat: 51.51376, lon: -0.07815, who: 'Catherine Eddowes', place: 'Mitre Square', date: '30 Sep 1888' },
  kelly: { lat: 51.5186, lon: -0.07535, who: 'Mary Jane Kelly', place: "Miller's Court, Dorset Street", date: '9 Nov 1888' },
};
export const FIVE = ['nichols', 'chapman', 'stride', 'eddowes', 'kelly'] as const;

// Other places, read off map_wc18 (pixel coordinates on the z18 map).
export const W18 = {
  goulston: [1925, 2281] as [number, number], // Wentworth Model Dwellings doorway, Goulston Street
  bishopsgate: [980, 1905] as [number, number], // Bishopsgate police station (City of London Police)
  flowerDean: [2221, 1842] as [number, number],
  thrawl: [2266, 1968] as [number, number],
  dorset: [1791, 1672] as [number, number],
  christChurch: [2171, 1545] as [number, number],
};
