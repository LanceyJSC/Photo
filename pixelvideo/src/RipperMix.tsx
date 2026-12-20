// Jack the Ripper, the long documentary: the hand-placed pixel art tells the story, and the real 1890s Ordnance
// Survey maps, the real letters and the archive photographs cut in where the exact place, words or face matter.
// Both shot lists run on the same narration clock, so each moment simply takes its picture from one or the other.
import React from 'react';
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { HPShots } from './hp/HPShots';
import { Caption, EndCard, Heading, Notes } from './Overlay';
import { DocShots } from './doc/engine';
import { planL, chunksL, DURATION_L } from './RipperLong';
import { planD } from './RipperDoc';

const l = (i: number) => planL.shots[i].t0;
const d = (i: number) => planD.shots[i].t0;

// [start, end) of each stretch shown from the real sources
export const DOC_WINDOWS: [number, number, string][] = [
  [d(7), d(8), 'Lodging-house streets on the 1890s map'],
  [l(24), d(10), "A constable's beat on the 1890s map"],
  [l(34), l(35), "Thrawl Street to Buck's Row, and the photo"],
  [l(38), l(39), 'Hanbury Street on the map, and the photo'],
  [l(41), l(43), "Dutfield's Yard and Mitre Square on the map"],
  [d(22), l(50), "Miller's Court, Dorset Street photo, the five sites"],
  [l(57), l(57) + 3.5, 'Berner Street to Bishopsgate: about three quarters of a mile'],
  [l(59), l(65), 'Mitre Square minute by minute, the City boundary, Goulston Street'],
  [l(71), l(75), 'The real Dear Boss letter and Saucy Jacky postcard'],
  [l(81), l(82), 'George Lusk'],
  [l(84), l(85), 'The From Hell letter (heading only)'],
  [l(86), l(87), 'Frederick Abberline'],
  [l(97), l(98), 'The Macnaghten memo'],
  [d(57), l(108), 'Francis Tumblety'],
];
const inDoc = (t: number) => DOC_WINDOWS.some(([a, b]) => t >= a && t < b);

export const DURATION_M = DURATION_L;

export const LayersM: React.FC<{ t: number }> = ({ t }) => {
  const doc = inDoc(t);
  const ch = planL.chapters.filter((c) => t >= c.t0 && t < c.t0 + 4).pop();
  const end = planL.cEnd;
  return (
    <>
      {doc ? <DocShots t={t} shots={planD.shots} /> : <HPShots t={t} shots={planL.shots} />}
      {!doc ? <Notes t={t} notes={planL.notes} /> : null}
      {ch ? <Heading t={t - ch.t0} chapter={ch.n} title={ch.title} /> : null}
      {t < end ? <Caption t={t} chunks={chunksL} /> : null}
      {t >= end ? <EndCard t={t - end} line1="Explained in Pixels" line2="The whole world in pixel art" /> : null}
    </>
  );
};

const STYLE: React.CSSProperties = { background: '#000', fontVariantLigatures: 'none', fontFeatureSettings: '"liga" 0, "calt" 0' };
export const RipperMix: React.FC<{ from?: number }> = ({ from = 0 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={STYLE}>
      <LayersM t={from + frame / fps} />
      <Audio src={staticFile('ripper-long-mix.wav')} startFrom={Math.round(from * fps)} />
    </AbsoluteFill>
  );
};
