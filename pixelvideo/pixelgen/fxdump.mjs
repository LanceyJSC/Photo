// dump a pixelfx effect's frames (transparent RGBA) to a raw JSON-free binary + bbox stats
import { loadEffect, renderFrames } from '/tmp/claude-0/s/584133298880/scratchpad/skills/pixelfx/tools/lib/fxlib.mjs';
import fs from 'node:fs';
const [id, out, optsJson] = process.argv.slice(2);
const fx = await loadEffect(id);
const r = renderFrames(fx, { bg: 'none', options: optsJson ? JSON.parse(optsJson) : {} });
let bb = [1e9, 1e9, -1, -1];
for (const f of r.frames) for (let y = 0; y < r.h; y++) for (let x = 0; x < r.w; x++) if (f.clear[(y * r.w + x) * 4 + 3] > 0) { bb[0] = Math.min(bb[0], x); bb[1] = Math.min(bb[1], y); bb[2] = Math.max(bb[2], x); bb[3] = Math.max(bb[3], y); }
const hdr = Buffer.alloc(12); hdr.writeUInt32LE(r.w, 0); hdr.writeUInt32LE(r.h, 4); hdr.writeUInt32LE(r.frames.length, 8);
fs.writeFileSync(out, Buffer.concat([hdr, ...r.frames.map((f) => Buffer.from(f.clear.buffer))]));
console.log(id, r.w, r.h, r.frames.length, 'fps', r.fps, 'bbox', bb, 'origin', fx.meta.origin);
