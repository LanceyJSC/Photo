// Draws one chunky 320x180 scene into a canvas, scaled to 4K with hard pixel edges (each art pixel 12x12).
// The camera zooms only by whole steps of output pixels per art pixel (12, 18, 24...), so pixels stay square.
import React, { useLayoutEffect, useRef } from 'react';
import { AbsoluteFill } from 'remotion';
import { PH, PImg, PW } from './px';

export type PCam = { z: number; x: number; y: number };
export type PDraw = (img: PImg, t: number) => void;
export const PXShot: React.FC<{ draw: PDraw; t: number; cam?: PCam; W?: number; H?: number }> = ({ draw, t, cam, W = 3840, H = 2160 }) => {
  const ref = useRef<HTMLCanvasElement>(null);
  useLayoutEffect(() => {
    const c = ref.current;
    if (!c) return;
    const img = new PImg();
    draw(img, t);
    const ctx = c.getContext('2d')!;
    const id = ctx.createImageData(PW, PH);
    const d = id.data, px = img.px;
    for (let i = 0; i < PW * PH; i++) { const v = px[i]; d[i * 4] = (v >> 16) & 255; d[i * 4 + 1] = (v >> 8) & 255; d[i * 4 + 2] = v & 255; d[i * 4 + 3] = 255; }
    ctx.putImageData(id, 0, 0);
  }, [draw, t]);
  const base = W / PW;
  const s = Math.round(base * Math.max(1, cam?.z ?? 1)); // whole output pixels per art pixel
  const z = s / base;
  const cx = Math.min(PW - PW / 2 / z, Math.max(PW / 2 / z, cam?.x ?? PW / 2));
  const cy = Math.min(PH - PH / 2 / z, Math.max(PH / 2 / z, cam?.y ?? PH / 2));
  return (
    <AbsoluteFill style={{ overflow: 'hidden', background: '#000' }}>
      <canvas ref={ref} width={PW} height={PH} style={{ position: 'absolute', left: Math.round(W / 2 - cx * s), top: Math.round(H / 2 - cy * s), width: PW * s, height: PH * s, imageRendering: 'pixelated' }} />
    </AbsoluteFill>
  );
};
