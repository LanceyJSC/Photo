import React, { useLayoutEffect, useRef } from 'react';
import { AbsoluteFill } from 'remotion';
import { Frame, H, W, applyLight, toRGBA } from './core';
import { Scene } from './kit';

export type Cam = { z: number; x: number; y: number };
export type HShot = { t0: number; draw: (f: Frame, t: number) => Scene; cam?: (t: number) => Cam; fade?: number; pcam?: (t: number) => Cam };

// Landscape: the 480x270 frame is sampled through the camera into 1920x1080 (4 output pixels per art pixel at zoom 1),
// which the browser doubles to 4K with hard edges. Portrait (Shorts): a 9:16 window of the same art, drawn at 2160x3840.
type View = { OW: number; OH: number; vw: number; vh: number };
const LAND: View = { OW: W * 4, OH: H * 4, vw: W, vh: H };
const PORT: View = { OW: 2160, OH: 3840, vw: (H * 9) / 16, vh: H };

const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map((v) => (v + 0.5) / 16);
const bayer = (x: number, y: number) => BAYER[(y & 3) * 4 + (x & 3)];

function render(shot: HShot, t: number, src: Uint8ClampedArray) {
  const f = new Frame();
  const s = shot.draw(f, t);
  applyLight(f, s.lamps);
  toRGBA(f, src, s.veils);
}
function sample(cam: Cam, src: Uint8ClampedArray, dst: Uint8ClampedArray, v: View) {
  const { OW, OH } = v;
  const sc = OH / v.vh;
  const z = Math.max(1, cam.z);
  const hw = v.vw / 2 / z, hh = v.vh / 2 / z;
  const cx = Math.min(W - hw, Math.max(hw, cam.x)), cy = Math.min(H - hh, Math.max(hh, cam.y));
  const x0 = cx - hw, y0 = cy - hh;
  const sx = new Int32Array(OW);
  for (let X = 0; X < OW; X++) sx[X] = Math.min(W - 1, Math.floor(x0 + (X + 0.5) / sc / z));
  for (let Y = 0; Y < OH; Y++) {
    const row = Math.min(H - 1, Math.floor(y0 + (Y + 0.5) / sc / z)) * W;
    let k = Y * OW * 4;
    for (let X = 0; X < OW; X++, k += 4) {
      const j = (row + sx[X]) * 4;
      dst[k] = src[j]; dst[k + 1] = src[j + 1]; dst[k + 2] = src[j + 2]; dst[k + 3] = 255;
    }
  }
}
export const shotAt = (shots: HShot[], t: number) => {
  let k = 0;
  for (let i = 0; i < shots.length; i++) if (t >= shots[i].t0) k = i;
  return k;
};
const camOf = (s: HShot, t: number, portrait?: boolean): Cam => (portrait && s.pcam ? s.pcam(t) : s.cam ? s.cam(t) : { z: 1, x: W / 2, y: H / 2 });

export const HPShots: React.FC<{ t: number; shots: HShot[]; portrait?: boolean }> = ({ t, shots, portrait }) => {
  const v = portrait ? PORT : LAND;
  const { OW, OH } = v;
  const ref = useRef<HTMLCanvasElement>(null);
  useLayoutEffect(() => {
    const c = ref.current;
    if (!c) return;
    const ctx = c.getContext('2d')!;
    const img = ctx.createImageData(OW, OH);
    const src = new Uint8ClampedArray(W * H * 4);
    const k = shotAt(shots, t);
    const cur = shots[k];
    render(cur, t - cur.t0, src);
    sample(camOf(cur, t - cur.t0, portrait), src, img.data, v);
    const fade = cur.fade ?? 0;
    const u = k > 0 && fade > 0 ? (t - cur.t0) / fade : 1;
    if (u < 1) {
      // a quick dissolve in 2x2-art-pixel ordered blocks, like old games
      const prev = shots[k - 1];
      const old = new Uint8ClampedArray(OW * OH * 4);
      render(prev, t - prev.t0, src);
      sample(camOf(prev, t - prev.t0, portrait), src, old, v);
      const blk = OH / 135;
      for (let Y = 0; Y < OH; Y++)
        for (let X = 0; X < OW; X++)
          if (bayer((X / blk) | 0, (Y / blk) | 0) >= u) {
            const i = (Y * OW + X) * 4;
            img.data[i] = old[i]; img.data[i + 1] = old[i + 1]; img.data[i + 2] = old[i + 2];
          }
    }
    ctx.putImageData(img, 0, 0);
  }, [t, shots, portrait]);
  return (
    <AbsoluteFill>
      <canvas ref={ref} width={OW} height={OH} style={{ width: '100%', height: '100%', imageRendering: 'pixelated' }} />
    </AbsoluteFill>
  );
};
