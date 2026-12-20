// The opening of the Jack the Ripper video, redrawn as a test of the new pixel look. Every cut and label is placed on
// a spoken word (cue), taken from the narration timings exported by the Python pipeline.
import React, { useMemo } from 'react';
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import data from '../public/ripper.json';
import { PixelCanvas, Shot } from './PixelCanvas';
import { Caption, Notes, NoteT, Word } from './Overlay';
import { street, streetFog, GROUND } from './px/whitechapel';
import { calendar } from './px/calendar';
import { alley } from './px/alley';

const chunks = data.chunks as Word[][];
const words = chunks.flat();
const clean = (s: string) => s.toLowerCase().replace(/^[^a-z0-9']+|[^a-z0-9']+$/g, '');

// time a word starts within a line of a scene, minus a small lead so the picture lands with the word
export function cue(scene: number, line: number, word: string, nth = 0, lead = 0.15) {
  const L = data.scenes[scene].lines[line];
  const hits = words.filter((w) => w.s >= L.start - 0.01 && w.s < L.end && clean(w.t) === word);
  if (!hits[nth]) throw new Error(`cue: "${word}" not in scene ${scene} line ${line}`);
  return hits[nth].s - lead;
}
const ramp = (t: number, t0: number, d: number) => Math.max(0, Math.min(1, (t - t0) / d));

export const RIPPER_INTRO_END = data.scenes[0].end;

export const RipperIntro: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const plan = useMemo(() => {
    const tAut = cue(0, 0, 'autumn', 0, 0.3), tEast = cue(0, 0, "london's", 0, 0.2);
    const tFive = cue(0, 0, 'five', 0, 0.25), tMur = cue(0, 0, 'murdered'), tTen = cue(0, 0, 'ten');
    const t1 = data.scenes[0].lines[1].start - 0.15;
    const tNever = cue(0, 1, 'never'), tCent = cue(0, 1, 'century'), tArg = cue(0, 1, 'arguing'), tWho = cue(0, 1, 'who', 0, 0.05);
    const shots: Shot[] = [
      { t0: 0, draw: (p, s) => { street(p, s, 30 + s * 21, { leaves: 0 }); return { fog: streetFog(s) }; } },
      { t0: tFive, draw: (p, s) => { calendar(p, s + tFive, { marks: ramp(s + tFive, tFive + 0.3, tMur + 0.9 - tFive), span: ramp(s + tFive, tTen, 1.0) }); } },
      { t0: t1, draw: (p, s) => alley(p, s + t1, 40 + s * 4, { shadow: ramp(s + t1, t1 + 0.4, 1.8) * (1 - 0.6 * ramp(s + t1, tArg, 2)), fog: 1 + 0.4 * ramp(s + t1, tArg, 3) }) },
    ];
    const notes: NoteT[] = [
      { text: 'AUTUMN 1888', t0: tAut, t1: tFive, kind: 'pill' },
      { text: "London's East End", t0: tEast, t1: tFive, kind: 'title' },
      { text: 'Five women', t0: tFive + 0.3, t1: t1, kind: 'title' },
      { text: 'in about ten weeks', t0: tTen, t1: t1, kind: 'sub' },
      { text: 'Never caught', t0: tNever, t1: tWho, kind: 'title' },
      { text: '130+ years of argument', t0: tCent, t1: tWho, kind: 'sub' },
      { text: 'JACK THE RIPPER', t0: tWho, kind: 'big' },
    ];
    return { shots, notes };
  }, []);
  return (
    <AbsoluteFill style={{ background: '#000' }}>
      <PixelCanvas t={t} shots={plan.shots} />
      <Notes t={t} notes={plan.notes} />
      <Caption t={t} chunks={chunks} />
      <Audio src={staticFile('ripper-mix.wav')} endAt={Math.round(RIPPER_INTRO_END * fps)} />
    </AbsoluteFill>
  );
};
