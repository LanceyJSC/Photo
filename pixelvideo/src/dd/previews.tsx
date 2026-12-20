// Stills for checking D-Day sets one at a time: npx remotion still DDPreview out.jpg --frame=N
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { Frame } from '../hp/core';
import { Scene } from '../hp/kit';
import { HPShots, Cam } from '../hp/HPShots';
import { GeoCam } from '../doc/geomap';
import { degCam, drawMap, proj4k } from './map';
import { PixLabel } from '../doc/geomap';
import { bunkerView, obstacleBeach, tideDiagram } from './sets1';

type P = { name: string; draw: (f: Frame, t: number) => Scene; cam?: Cam; over?: () => React.ReactNode };
const none: Scene = { lamps: [], veils: [] };
const mapP = (name: string, c: GeoCam, occ = 0, over?: (p: ReturnType<typeof proj4k>) => React.ReactNode): P =>
  ({ name, draw: (f) => { drawMap(f, c, { occ }); return none; }, over: over ? () => over(proj4k(c)) : undefined });
const EU = degCam(52.5, 5, 34), CH = degCam(50.2, -1.0, 8.5), NM = degCam(49.33, -0.75, 1.6);
export const DD_PREVIEWS: P[] = [
  { name: 'bunker', draw: (f, t) => bunkerView(f, t, { light: 0.6, fleet: 1, fire: true }) },
  { name: 'bunkerDark', draw: (f, t) => bunkerView(f, t + 0.3, { light: 0.2, fleet: 0.6 }) },
  { name: 'obst', draw: (f, t) => obstacleBeach(f, t, { party: 0.6 }) },
  { name: 'obstTide', draw: (f, t) => obstacleBeach(f, t, { tide: 0.8 }) },
  { name: 'tide', draw: (f, t) => tideDiagram(f, t, { tide: 0.7, craft: 0.7 }) },
  mapP('eu', EU, 1),
  mapP('ch', CH, 0),
  mapP('nm', NM, 0, (p) => <PixLabel {...((([x, y]) => ({ x, y }))(p(49.3397, -0.6214)))} a={1} text="ARROMANCHES" side="u" size={56} />),
];
export const DDPreview: React.FC = () => {
  const k = useCurrentFrame();
  const p = DD_PREVIEWS[k];
  return (
    <AbsoluteFill>
      <HPShots t={2} shots={[{ t0: 0, draw: p.draw, cam: p.cam ? () => p.cam! : undefined }]} />
      {p.over ? p.over() : null}
    </AbsoluteFill>
  );
};
