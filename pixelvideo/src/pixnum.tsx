// Hand-drawn 5x7 digits used inside on-screen text, because in Pixelify Sans a 5 reads as an S.
import React from 'react';
const G: Record<string, string[]> = {
  '1': ['..#..', '.##..', '..#..', '..#..', '..#..', '..#..', '.###.'],
  '2': ['.###.', '#...#', '....#', '...#.', '..#..', '.#...', '#####'],
  '3': ['####.', '....#', '....#', '.###.', '....#', '....#', '####.'],
  '4': ['...#.', '..##.', '.#.#.', '#..#.', '#####', '...#.', '...#.'],
  '5': ['#####', '#....', '####.', '....#', '....#', '#...#', '.###.'],
  '6': ['.###.', '#....', '#....', '####.', '#...#', '#...#', '.###.'],
  '7': ['#####', '....#', '...#.', '..#..', '.#...', '.#...', '.#...'],
  '8': ['.###.', '#...#', '#...#', '.###.', '#...#', '#...#', '.###.'],
  '9': ['.###.', '#...#', '#...#', '.####', '....#', '....#', '.###.'],
  '0': ['.###.', '#...#', '#..##', '#.#.#', '##..#', '#...#', '.###.'],
};
// a run of digits as one inline pixel image, sized to sit on the text baseline at the given font size
const Run: React.FC<{ s: string; size: number; bold?: boolean }> = ({ s, size, bold = true }) => {
  const b = Math.max(2, size * 0.1);
  const W = s.length * 6 - 1;
  const t = bold ? b * 1.0 : b * 0.8;
  return (
    <svg width={W * b + b * 0.6} height={7 * b} viewBox={`0 0 ${W * b + b * 0.6} ${7 * b}`} shapeRendering="crispEdges"
      style={{ display: 'inline-block', verticalAlign: 'baseline', marginBottom: -size * 0.02, overflow: 'visible', marginLeft: b * 0.15, marginRight: b * 0.15 }}>
      {s.split('').map((c, k) => G[c].map((row, y) => row.split('').map((ch, x) => (ch === '#' ? <rect key={`${k}-${x}-${y}`} x={(k * 6 + x) * b} y={y * b} width={t + 0.5} height={b + 0.5} fill="currentColor" /> : null))))}
    </svg>
  );
};
// text with every run of digits drawn by hand
export const pixText = (text: string, size: number): React.ReactNode => {
  const parts = text.split(/(\d+)/);
  if (parts.length === 1) return text;
  return parts.map((p, i) => (/^\d+$/.test(p) ? <Run key={i} s={p} size={size} /> : <React.Fragment key={i}>{p}</React.Fragment>));
};
