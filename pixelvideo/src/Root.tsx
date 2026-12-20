import React from 'react';
import { DDayOpen, OPEN_END as OPEN_END_DD } from './DDayOpen';
import { DDayBombard, BOMB_T0, BOMB_T1 } from './DDayBombard';
import { DDaySec1, S1_T0, S1_T1 } from './DDaySec1';
import { DDayFull, DDayPart, DDAY_LEN, DDayThumb } from './DDayFull';
import { DDayShort, DDAY_SHORT_LEN } from './DDayShort';
import { S2_T0, S2_T1 } from './DDaySec2';
import { S3_T0, S3_T1 } from './DDaySec3';
import { S4_T0, S4_T1 } from './DDaySec4';
import { S5_T0, S5_T1 } from './DDaySec5';
import { Composition } from 'remotion';
import { RipperMix, DURATION_M } from './RipperMix';
import { RipperOpen, OPEN_END } from './RipperOpen';
import { RipperFinal, RipperFinalSheet, RipperFinalShort, ThumbFinal, planF, DURATION_F, SHORT_DURATION_F } from './RipperFinal';
import { RipperIntro, RIPPER_INTRO_END } from './RipperIntro';
import { Preview } from './Preview';
import { Ripper, DURATION, plan } from './Ripper';
import { RipperSheet } from './RipperSheet';
import { RipperShort, SHORT_DURATION } from './RipperShort';
import { Thumb } from './Thumb';
import { PREVIEWS } from './previews';
import { HPTest } from './hp/HPTest';
import { RipperHP, RipperHPSheet, planHP, DURATION_HP } from './RipperHP';
import { RipperHPShort, SHORT_DURATION_HP } from './RipperHPShort';
import { ThumbHP } from './ThumbHP';
import { RipperDocShort, SHORT_DURATION_D, ThumbDoc } from './RipperDocShort';
import { RipperDoc, RipperDocSheet, planD, DURATION_D } from './RipperDoc';
import { RipperLong, RipperLongSheet, RipperLongShort, ThumbLong, planL, DURATION_L, SHORT_DURATION_L } from './RipperLong';
import { HPPreview } from './hp/HPPreview';
import { HP_PREVIEWS } from './hp/hpPreviews';
import { DDPreview, DD_PREVIEWS } from './dd/previews';
import { HDClip, HDPreview, HD_PREVIEWS } from './dd/hd/previews';
import { PXClip, PXPreview, PX_PREVIEWS } from './dd/px/previews';

export const Root: React.FC = () => (
  <>
    <Composition id="RipperIntro" component={RipperIntro} durationInFrames={Math.ceil(RIPPER_INTRO_END * 30)} fps={30} width={3840} height={2160} />
    <Composition id="Ripper" component={Ripper} durationInFrames={Math.ceil(DURATION * 30)} fps={30} width={3840} height={2160} />
    <Composition id="RipperSheet" component={RipperSheet} durationInFrames={plan.shots.length} fps={30} width={3840} height={2160} />
    <Composition id="RipperShort" component={RipperShort} durationInFrames={Math.ceil(SHORT_DURATION * 30)} fps={30} width={2160} height={3840} />
    <Composition id="Thumb" component={Thumb} durationInFrames={1} fps={30} width={3840} height={2160} />
    <Composition id="Preview" component={Preview} durationInFrames={PREVIEWS.length} fps={30} width={3840} height={2160} />
    <Composition id="HDPreview" component={HDPreview} durationInFrames={HD_PREVIEWS.length} fps={30} width={3840} height={2160} />
    <Composition id="HDClip" component={HDClip} durationInFrames={240} fps={30} width={3840} height={2160} />
    <Composition id="PXPreview" component={PXPreview} durationInFrames={PX_PREVIEWS.length} fps={30} width={3840} height={2160} />
    <Composition id="PXClip" component={PXClip} durationInFrames={390} fps={30} width={3840} height={2160} />
    <Composition id="DDPreview" component={DDPreview} durationInFrames={DD_PREVIEWS.length} fps={30} width={3840} height={2160} />
    <Composition id="HPPreview" component={HPPreview} durationInFrames={HP_PREVIEWS.length} fps={30} width={3840} height={2160} />
    <Composition id="RipperHP" component={RipperHP} durationInFrames={Math.ceil(DURATION_HP * 30)} fps={30} width={3840} height={2160} />
    <Composition id="RipperHPSheet" component={RipperHPSheet} durationInFrames={planHP.shots.length} fps={30} width={3840} height={2160} />
    <Composition id="RipperHPShort" component={RipperHPShort} durationInFrames={Math.ceil(SHORT_DURATION_HP * 30)} fps={30} width={2160} height={3840} />
    <Composition id="ThumbHP" component={ThumbHP} durationInFrames={1} fps={30} width={3840} height={2160} />
    <Composition id="RipperFinal" component={RipperFinal} durationInFrames={Math.ceil(DURATION_F * 30)} fps={30} width={3840} height={2160} />
    <Composition id="RipperFinalSheet" component={RipperFinalSheet} durationInFrames={planF.shots.length} fps={30} width={3840} height={2160} />
    <Composition id="RipperFinalShort" component={RipperFinalShort} durationInFrames={Math.ceil(SHORT_DURATION_F * 30)} fps={30} width={2160} height={3840} />
    <Composition id="ThumbFinal" component={ThumbFinal} durationInFrames={1} fps={30} width={3840} height={2160} />
    <Composition id="RipperOpen" component={RipperOpen} durationInFrames={Math.ceil(OPEN_END * 30)} fps={30} width={3840} height={2160} />
    <Composition id="RipperMix" component={RipperMix} durationInFrames={Math.ceil(DURATION_M * 30)} fps={30} width={3840} height={2160} />
    <Composition id="RipperMixSample" component={RipperMix} defaultProps={{ from: 86 }} durationInFrames={110 * 30} fps={30} width={3840} height={2160} />
    <Composition id="RipperDoc" component={RipperDoc} durationInFrames={Math.ceil(DURATION_D * 30)} fps={30} width={3840} height={2160} />
    <Composition id="RipperDocSheet" component={RipperDocSheet} durationInFrames={planD.shots.length} fps={30} width={3840} height={2160} />
    <Composition id="RipperDocShort" component={RipperDocShort} durationInFrames={Math.ceil(SHORT_DURATION_D * 30)} fps={30} width={2160} height={3840} />
    <Composition id="ThumbDoc" component={ThumbDoc} durationInFrames={1} fps={30} width={3840} height={2160} />
    <Composition id="RipperLong" component={RipperLong} durationInFrames={Math.ceil(DURATION_L * 30)} fps={30} width={3840} height={2160} />
    <Composition id="RipperLongSheet" component={RipperLongSheet} durationInFrames={planL.shots.length} fps={30} width={3840} height={2160} />
    <Composition id="RipperLongShort" component={RipperLongShort} durationInFrames={Math.ceil(SHORT_DURATION_L * 30)} fps={30} width={2160} height={3840} />
    <Composition id="ThumbLong" component={ThumbLong} durationInFrames={1} fps={30} width={3840} height={2160} />
    <Composition id="DDaySec1" component={DDaySec1} durationInFrames={Math.round((S1_T1 - S1_T0) * 30)} fps={30} width={3840} height={2160} />
    <Composition id="DDayBombard" component={DDayBombard} durationInFrames={Math.round((BOMB_T1 - BOMB_T0) * 30)} fps={30} width={3840} height={2160} />
      <Composition id="DDayOpen" component={DDayOpen} durationInFrames={Math.ceil(OPEN_END_DD * 30)} fps={30} width={3840} height={2160} />
    <Composition id="DDayShort" component={DDayShort} durationInFrames={Math.ceil(DDAY_SHORT_LEN * 30)} fps={30} width={2160} height={3840} />
    <Composition id="DDayThumb" component={DDayThumb} durationInFrames={1} fps={30} width={3840} height={2160} />
    <Composition id="DDayFull" component={DDayFull} durationInFrames={Math.round(DDAY_LEN * 30)} fps={30} width={3840} height={2160} />
    {([[2, S2_T0, S2_T1], [3, S3_T0, S3_T1], [4, S4_T0, S4_T1], [5, S5_T0, S5_T1]] as const).map(([n, a, b]) => (
      <Composition key={n} id={`DDayS${n}`} component={DDayPart} defaultProps={{ t0: a }} durationInFrames={Math.round((b - a) * 30)} fps={30} width={3840} height={2160} />
    ))}
    <Composition id="HPTest" component={HPTest} durationInFrames={390} fps={30} width={3840} height={2160} />
  </>
);
