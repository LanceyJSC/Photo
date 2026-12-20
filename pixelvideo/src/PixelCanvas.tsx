import React, { useLayoutEffect, useRef } from 'react';
import { AbsoluteFill } from 'remotion';
import { H, Px, W, bayer } from './px/engine';

export type Out = { fog?: (x: number, y: number, d: number) => number; wetFrom?: number; ambient?: number } | void;
export type Draw = (p: Px, t: number) => Out;
// cam: zoom (1 = whole 640x360 frame) and the art pixel to centre on
export type Cam = { z: number; x: number; y: number };
export type Shot = { t0: number; draw: Draw; cam?: (t: number) => Cam; fade?: number };

// The art is drawn at 640x360, then copied with the camera into a 1920x1080 canvas (3 output pixels per art pixel at
// zoom 1) which the browser doubles to 4K with hard edges. Zooming in makes every art pixel bigger: the look of a
// camera pushing in on a pixel-art scene, without ever smoothing the pixels.
// A Short shows a 9:16 window of the same art (202x360 art pixels at zoom 1), drawn straight at 2160x3840.
type View = { OW: number; OH: number; vw: number; vh: number };
const LAND: View = { OW: W * 3, OH: H * 3, vw: W, vh: H };
const PORT: View = { OW: 2160, OH: 3840, vw: (H * 9) / 16, vh: H };

const draw1 = (shot: Shot, t: number, src: Uint8ClampedArray, dst: Uint8ClampedArray, v: View) => {
  const { OW, OH } = v;
  const sc = OH / v.vh;
  const p = new Px();
  const o = shot.draw(p, t) || {};
  p.resolve(src, { t, ...o });
  const c = shot.cam ? shot.cam(t) : { z: 1, x: W / 2, y: H / 2 };
  const z = Math.max(1, c.z);
  const hw = v.vw / 2 / z, hh = v.vh / 2 / z;
  const cx = Math.min(W - hw, Math.max(hw, c.x)), cy = Math.min(H - hh, Math.max(hh, c.y));
  const x0 = cx - hw, y0 = cy - hh;
  const sx = new Int32Array(OW);
  for (let X = 0; X < OW; X++) sx[X] = Math.min(W - 1, Math.floor(x0 + (X + 0.5) / sc / z));
  for (let Y = 0; Y < OH; Y++) {
    const sy = Math.min(H - 1, Math.floor(y0 + (Y + 0.5) / sc / z));
    const row = sy * W;
    let k = Y * OW * 4;
    for (let X = 0; X < OW; X++, k += 4) {
      const j = (row + sx[X]) * 4;
      dst[k] = src[j]; dst[k + 1] = src[j + 1]; dst[k + 2] = src[j + 2]; dst[k + 3] = 255;
    }
  }
};

export const shotAt = (shots: Shot[], t: number) => {
  let k = 0;
  for (let i = 0; i < shots.length; i++) if (t >= shots[i].t0) k = i;
  return k;
};

// A cut is either hard (fade 0) or a quick dissolve in a 2x2-art-pixel ordered pattern, like old games.
export const PixelCanvas: React.FC<{ t: number; shots: Shot[]; portrait?: boolean }> = ({ t, shots, portrait }) => {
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
    draw1(cur, t - cur.t0, src, img.data, v);
    const fade = cur.fade ?? 0;
    const u = k > 0 && fade > 0 ? (t - cur.t0) / fade : 1;
    if (u < 1) {
      const prev = shots[k - 1];
      const old = new Uint8ClampedArray(OW * OH * 4);
      draw1(prev, t - prev.t0, src, old, v);
      for (let Y = 0; Y < OH; Y++)
        for (let X = 0; X < OW; X++)
          if (bayer((X / (OH / 180)) | 0, (Y / (OH / 180)) | 0) >= u) {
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
