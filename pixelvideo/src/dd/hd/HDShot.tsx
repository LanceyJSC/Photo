// Draws one detailed 960x540 scene into a canvas and scales it to 4K with hard pixel edges. The camera zooms by
// whole output pixels on the art (z >= 1), so pixels stay square and sharp.
import React, { useLayoutEffect, useRef } from 'react';
import { AbsoluteFill } from 'remotion';
import { HH, HW, Img } from './engine';

export type HCam = { z: number; x: number; y: number };
export type HDraw = (img: Img, t: number) => void;

export const HDShot: React.FC<{ draw: HDraw; t: number; cam?: HCam; W?: number; H?: number }> = ({ draw, t, cam, W = 3840, H = 2160 }) => {
  const ref = useRef<HTMLCanvasElement>(null);
  useLayoutEffect(() => {
    const c = ref.current;
    if (!c) return;
    const img = new Img();
    draw(img, t);
    const ctx = c.getContext('2d')!;
    const id = ctx.createImageData(HW, HH);
    const d = id.data, px = img.px;
    for (let i = 0; i < HW * HH; i++) { const v = px[i]; d[i * 4] = (v >> 16) & 255; d[i * 4 + 1] = (v >> 8) & 255; d[i * 4 + 2] = v & 255; d[i * 4 + 3] = 255; }
    ctx.putImageData(id, 0, 0);
  }, [draw, t]);
  const z = Math.max(1, cam?.z ?? 1);
  const s = (W / HW) * z;
  const cx = Math.min(HW - HW / 2 / z, Math.max(HW / 2 / z, cam?.x ?? HW / 2));
  const cy = Math.min(HH - HH / 2 / z, Math.max(HH / 2 / z, cam?.y ?? HH / 2));
  return (
    <AbsoluteFill style={{ overflow: 'hidden', background: '#000' }}>
      <canvas ref={ref} width={HW} height={HH} style={{ position: 'absolute', left: W / 2 - cx * s, top: H / 2 - cy * s, width: HW * s, height: HH * s, imageRendering: 'pixelated' }} />
    </AbsoluteFill>
  );
};
