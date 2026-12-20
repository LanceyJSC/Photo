// D-Day, armada line 2 (dday.json 387.9-396.5 s): "In the dark, more than two thousand bombers had already struck
// the coast. At first light, the warships opened fire."
// Pixel frames from scratchpad bomb/bomb.mjs (640x270 world, public/dday/bomb): Omaha bluffs seen from the sea after
// US Navy photo 80-G-352818, a Gleaves-class destroyer traced from USS Satterlee (19-N-51146), shell bursts from
// pixelfx's dirt-explosion, fire smoke from the night bombing rising behind the bluffs (the bombs fell inland).
// Note: "At 05:50 the planned naval bombardment began" (Omaha Beach, Wikipedia; Harrison, Cross-Channel Attack).
import React from 'react';
import { AbsoluteFill, Audio, Img, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { useFrame } from './doc/engine';
import data from '../public/dday.json';
import { Caption, NoteT, Notes, Word } from './Overlay';

const chunks = data.chunks as Word[][];
export const BOMB_T0 = 387.9, BOMB_T1 = 396.5;
const FR = 258, WW = 640;
const word = (w: string, after: number) => (chunks.flat().find((x) => x.s >= after && x.t.toLowerCase().replace(/[^a-z]/g, '') === w)!.s);
const ease = (u: number) => (u <= 0 ? 0 : u >= 1 ? 1 : u * u * (3 - 2 * u));
type WCam = { x: number; y: number; z: number };
const keys = (ks: [number, WCam][], t: number): WCam => {
  if (t <= ks[0][0]) return ks[0][1];
  for (let i = 1; i < ks.length; i++) if (t <= ks[i][0]) {
    const [ta, a] = ks[i - 1], [tb, b] = ks[i], e = ease((t - ta) / (tb - ta));
    return { x: a.x + (b.x - a.x) * e, y: a.y + (b.y - a.y) * e, z: Math.exp(Math.log(a.z) + (Math.log(b.z) - Math.log(a.z)) * e) };
  }
  return ks[ks.length - 1][1];
};

export const BombardShot: React.FC<{ t: number }> = ({ t }) => {
  const { width: OW, height: OH } = useFrame();
  const tW = word('warships', BOMB_T0) - BOMB_T0;
  // wide along the smoke of the night bombing, then in on the destroyer as the warships open fire
  const c = keys([
    [0, { x: 250, y: 124, z: 1.06 }],
    [tW - 1.6, { x: 330, y: 124, z: 1.06 }],
    [tW + 0.4, { x: 322, y: 120, z: 1.5 }],
    [BOMB_T1 - BOMB_T0, { x: 316, y: 120, z: 1.56 }],
  ], t);
  const s = (OW / 480) * c.z;
  const f = Math.min(FR - 1, Math.max(0, Math.floor(t * 30)));
  const x = Math.min(WW - 480 / c.z / 2, Math.max(480 / c.z / 2, c.x)), y = Math.min(270 - 270 / c.z / 2, Math.max(270 / c.z / 2, c.y));
  return (
    <AbsoluteFill style={{ background: '#000', overflow: 'hidden' }}>
      <Img src={staticFile(`dday/bomb/f${String(f).padStart(4, '0')}.png`)} style={{
        position: 'absolute', left: Math.round(OW / 2 - x * s), top: Math.round(OH / 2 - y * s), width: WW * s, height: 270 * s,
        maxWidth: 'none', imageRendering: 'pixelated',
      }} />
    </AbsoluteFill>
  );
};

export const DDayBombardLayers: React.FC<{ t: number }> = ({ t }) => {
  const g = t + BOMB_T0;
  const notes: NoteT[] = [
    { text: '05:50 · NAVAL GUNS OPEN FIRE ON OMAHA', t0: word('warships', BOMB_T0) - 0.2, t1: BOMB_T1 + 1, kind: 'pill' },
  ];
  return (
    <>
      <BombardShot t={t} />
      <Notes t={g} notes={notes} />
      <Caption t={g} chunks={chunks} />
    </>
  );
};

export const DDayBombard: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ background: '#000', fontVariantLigatures: 'none', fontFeatureSettings: '"liga" 0, "calt" 0' }}>
      <DDayBombardLayers t={frame / fps} />
      <Audio src={staticFile('dday-mix.wav')} startFrom={Math.round(BOMB_T0 * fps)} />
    </AbsoluteFill>
  );
};
