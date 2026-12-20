// Sprites written out pixel by pixel. '.' is transparent. Each sprite has its own key from letters to palette colours.
import { Col, Frame, Sprite, draw, hash, spr } from './core';

// ---------------------------------------------------------------- sash window, 15 x 22, lit from inside
export const WINDOW_LIT = spr([
  'LLLLLLLLLLLLLLL',
  'DDDDDDDDDDDDDDD',
  '.kFFFFFFFFFFFk.',
  '.kFCCggFggCCFk.',
  '.kFCcGGFGGcCFk.',
  '.kFcGHHFHHGcFk.',
  '.kFcGHHFHHGcFk.',
  '.kFcGHHFHHGcFk.',
  '.kFcGGHFHGGcFk.',
  '.kFcGGGFGGGcFk.',
  '.kFcGGGFGGGcFk.',
  '.kFFFFFFFFFFFk.',
  '.kFcGGGFGGGcFk.',
  '.kFcgGGFGGgcFk.',
  '.kFcgGGFGGgcFk.',
  '.kFCggGFGggCFk.',
  '.kFCgggFgggCFk.',
  '.kFCgggFgggCFk.',
  '.kFCgggFgggCFk.',
  '.kFFFFFFFFFFFk.',
  'sssssssssssssss',
  'SSSSSSSSSSSSSSS',
], { L: 'stn3', D: 'stn1', k: 'gl0', F: 'stn2', C: 'cur1', c: 'cur2', G: 'wm3', H: 'wm4', g: 'wm2', s: 'stn3', S: 'stn0' }, 'CcGHg');

// the same window, dark: glass reflects the sky in two short streaks
export const WINDOW_DARK = spr([
  'LLLLLLLLLLLLLLL',
  'DDDDDDDDDDDDDDD',
  '.kFFFFFFFFFFFk.',
  '.kFnnnnFnnnnFk.',
  '.kFnnnrFnnnnFk.',
  '.kFnnrnFnnnrFk.',
  '.kFnrnnFnnrnFk.',
  '.kFrnnnFnrnnFk.',
  '.kFnnnnFrnnnFk.',
  '.kFmmmmFmmmmFk.',
  '.kFmmmmFmmmmFk.',
  '.kFFFFFFFFFFFk.',
  '.kFmmmmFmmmmFk.',
  '.kFmmmmFmmmmFk.',
  '.kFmmmnFmmmmFk.',
  '.kFmmnmFmmmnFk.',
  '.kFmnmmFmmnmFk.',
  '.kFnmmmFmnmmFk.',
  '.kFmmmmFnmmmFk.',
  '.kFFFFFFFFFFFk.',
  'sssssssssssssss',
  'SSSSSSSSSSSSSSS',
], { L: 'stn2', D: 'stn0', k: 'gl0', F: 'stn1', n: 'gl1', r: 'gl3', m: 'gl0', s: 'stn2', S: 'stn0' });

// a dark window with a figure's shadow on a drawn blind
export const WINDOW_BLIND = spr([
  'LLLLLLLLLLLLLLL',
  'DDDDDDDDDDDDDDD',
  '.kFFFFFFFFFFFk.',
  '.kFggggFggggFk.',
  '.kFggggFggggFk.',
  '.kFgggoFoggggk.',
  '.kFggoooogggFk.',
  '.kFggoooogggFk.',
  '.kFgggooogggFk.',
  '.kFggoooooggFk.',
  '.kFgooooooogFk.',
  '.kFFFFFFFFFFFk.',
  '.kFgooooooogFk.',
  '.kFgooooooogFk.',
  '.kFggggFggggFk.',
  '.kFggggFggggFk.',
  '.kFggggFggggFk.',
  '.kFggggFggggFk.',
  '.kFggggFggggFk.',
  '.kFFFFFFFFFFFk.',
  'sssssssssssssss',
  'SSSSSSSSSSSSSSS',
], { L: 'stn3', D: 'stn1', k: 'gl0', F: 'stn2', g: 'wm2', o: 'wm0', s: 'stn3', S: 'stn0' }, 'go');

// ---------------------------------------------------------------- front door with fanlight, 15 x 32
export const DOOR = spr([
  'LLLLLLLLLLLLLLL',
  'DDDDDDDDDDDDDDD',
  '.kkkkkkkkkkkkk.',
  '.kFFFFFFFFFFFk.',
  '.kFgGgFgFgGgFk.',
  '.kFggGFgFGggFk.',
  '.kFFFFFFFFFFFk.',
  '.kPPPPPPPPPPPk.',
  '.kPpppPPPpppPk.',
  '.kPpqpPPPpqpPk.',
  '.kPpqpPPPpqpPk.',
  '.kPpqpPPPpqpPk.',
  '.kPpqpPPPpqpPk.',
  '.kPpqpPPPpqpPk.',
  '.kPpqpPPPpqpPk.',
  '.kPpqpPPPpqpPk.',
  '.kPpqpPPPpqpPk.',
  '.kPpqpPPPpqpPk.',
  '.kPpqpPPPpqpPk.',
  '.kPpqpPPPpqpPk.',
  '.kPpppPPPpppPk.',
  '.kPPPPPPPPPPPk.',
  '.kPPPPPPPPPuPk.',
  '.kPPPPPPPPPPPk.',
  '.kPpppPPPpppPk.',
  '.kPpqpPPPpqpPk.',
  '.kPpqpPPPpqpPk.',
  '.kPpqpPPPpqpPk.',
  '.kPpqpPPPpqpPk.',
  '.kPpqpPPPpqpPk.',
  '.kPpqpPPPpqpPk.',
  '.kPpqpPPPpqpPk.',
  '.kPpqpPPPpqpPk.',
  '.kPpqpPPPpqpPk.',
  '.kPpqpPPPpqpPk.',
  '.kPpqpPPPpqpPk.',
  '.kPpppPPPpppPk.',
  '.kPPPPPPPPPPPk.',
  'sssssssssssssss',
  'SSSSSSSSSSSSSSS',
], { L: 'stn3', D: 'stn1', k: 'wd0', F: 'stn2', g: 'gl1', G: 'gl2', P: 'grn2', p: 'grn1', q: 'grn3', u: 'gold', s: 'stn3', S: 'stn1' });

// ---------------------------------------------------------------- gas lamp on a post, 9 x 50
const LAMP_ROWS = [
  '....o....',
  '...ooo...',
  '..ooOoo..',
  '.ooooooo.',
  '.oWWWWWo.',
  '.oWYYYWo.',
  '.oWYZYWo.',
  '.oWWYWWo.',
  '.oWWWWWo.',
  '..ooooo..',
  '...oOo...',
  '...oOo...',
  'ooooOoooo',
  '...oOo...',
];
for (let i = 0; i < 24; i++) LAMP_ROWS.push(i === 8 ? '..ooOoo..' : '...oOo...');
LAMP_ROWS.push('..ooOoo..', '..ooOoo..', '..oOOOo..', '.ooOOOoo.', '.ooOOOoo.', '.ooooooo.', 'ooooooooo', 'ooooooooo', 'ooooooooo', 'ooooooooo', 'ooooooooo', 'ooooooooo');
export const LAMP = spr(LAMP_ROWS, { o: 'ir1', O: 'ir3', W: 'wm4', Y: 'wm5', Z: 'wm6' }, 'WYZ');

// ---------------------------------------------------------------- people, 14 wide, about 35 tall, facing right
// A man in a bowler and a long coat. Upper body and four leg frames.
const MAN_TOP = [
  '.....oooo.....',
  '....okkkko....',
  '....okkkKo....',
  '...oooooooo...',
  '....oxsssso...',
  '....oxssseso..',
  '....oxsssso...',
  '.....oSssSo...',
  '......oSSo....',
  '....oowwwoo...',
  '...odcccccCo..',
  '...odcccccCo..',
  '...odccccuCo..',
  '...odcccccCo..',
  '...odcccccCo..',
  '...odccccuCo..',
  '...odcccccCo..',
  '...odcccccCo..',
  '...odccccuCo..',
  '...odcccccCo..',
  '...oddccccCo..',
  '...oddccccCo..',
  '...oddcccCCo..',
  '....oooooooo..',
];
const MAN_LEGS = [
  [ // contact
    '....ottTTo....',
    '...ottooTTo...',
    '...otto.oTTo..',
    '..otto...oTTo.',
    '..otto...oTTo.',
    '.otto....oTTo.',
    '.otto....oTTo.',
    '.obbo...obbbbo',
    '.oooo...oooooo',
  ],
  [ // passing
    '....ottTTo....',
    '....ottTTo....',
    '....ottTTo....',
    '...ottooTTo...',
    '..otto.oTTo...',
    '.otto..oTTo...',
    'obbo...oTTo...',
    'ooo....obbbbo.',
    '.......oooooo.',
  ],
];
const MAN_STAND = [
  '....ottTTo....',
  '....ottTTo....',
  '....ottTTo....',
  '....ottTTo....',
  '....ottTTo....',
  '....ottTTo....',
  '....ottTTo....',
  '...obbbobbbo..',
  '...oooooooo...',
];
const manFrame = (legs: string[], swapLegs: boolean) => MAN_TOP.concat(swapLegs ? legs.map((r) => r.replace(/t/g, '#').replace(/T/g, 't').replace(/#/g, 'T')) : legs);
const MAN_KEY: Record<string, Col> = { o: 'out', k: 'ir1', K: 'ir3', x: 'hair0', s: 'skin2', S: 'skin1', e: 'out', w: 'wh1', c: 'nv1', C: 'nv2', d: 'nv0', u: 'stn4', t: 'tw0', T: 'tw2', b: 'ir1' };
export const MAN = [manFrame(MAN_LEGS[0], false), manFrame(MAN_LEGS[1], false), manFrame(MAN_LEGS[0], true), manFrame(MAN_LEGS[1], true)].map((r) => spr(r, MAN_KEY));

// A woman in a bonnet, a shawl over a long skirt; the hem sways and a boot shows with each step.
const WOMAN_TOP = [
  '......oooo....',
  '.....obbbBo...',
  '....obbbbbBo..',
  '....obbxsssBo.',
  '....obxssseso.',
  '....obxssssso.',
  '....obbxSsSo..',
  '.....oboSSo...',
  '....ooWWWWWoo.',
  '...oWwwwwwWWo.',
  '..oWwwwwwwwWWo',
  '..owwwwwwwwwWo',
  '..owwwwwwwhhWo',
  '..ofwfwfwfwffo',
  '...ffffffffo..',
  '...odkkkkKKo..',
  '...odkkkkKKo..',
  '..odkkkkkKKo..',
];
const WOMAN_SKIRT = [
  [
    '..odkkkkkKKKo.',
    '..odkkkkkkKKo.',
    '..odkdkkkdKKo.',
    '.odkkdkkkdkKKo',
    '.odkkdkkkdkKKo',
    '.odkkdkkkdkKKo',
    '.odkkdkkkdkkKo',
    'odkkkdkkkdkkKo',
    'odkkkdkkkdkkKo',
    'odkkkdkkkdkkKo',
    'odkkkdkkkdkkKo',
    'odkkkdkkkdkkKo',
    'oooooooooooooo',
    '..obbo...obbo.',
    '..oooo...oooo.',
  ],
  [
    '..odkkkkkKKKo.',
    '..odkkkkkkKKo.',
    '..odkdkkkdKKo.',
    '..odkdkkkdkKKo',
    '.odkkdkkkdkKKo',
    '.odkkdkkkdkKKo',
    '.odkkdkkkdkkKo',
    '.odkkdkkkdkkKo',
    'odkkkdkkkdkkKo',
    'odkkkdkkkdkkKo',
    'odkkkdkkkdkkKo',
    'odkkkdkkkdkkKo',
    'oooooooooooooo',
    '....obbbo.....',
    '....ooooo.....',
  ],
];
const WOMAN_KEY: Record<string, Col> = { o: 'out', b: 'nv1', B: 'nv2', x: 'hair1', s: 'skin2', S: 'skin1', e: 'out', W: 'sh2', w: 'sh1', h: 'skin1', f: 'sh0', d: 'mr0', k: 'mr1', K: 'mr2' };
export const WOMAN = [WOMAN_TOP.concat(WOMAN_SKIRT[0]), WOMAN_TOP.concat(WOMAN_SKIRT[1])].map((r) => spr(r, WOMAN_KEY));

// a constable: the man's frames with a helmet and a dark tunic
const PC_HELMET = [
  '......oo......',
  '.....okko.....',
  '....okkKko....',
  '....okkkKo....',
  '...okkkuKKo...',
];
export const MAN_STILL = spr(MAN_TOP.concat(MAN_STAND), MAN_KEY);
export const CONSTABLE = [0, 1, 2, 3, 4].map((i) => {
  const rows = (i === 4 ? MAN_STILL : MAN[i]).rows.slice();
  return spr(PC_HELMET.concat(rows.slice(3)), { ...MAN_KEY, k: 'nv0', K: 'nv2', u: 'stn4', c: 'nv0', C: 'nv1', d: 'out', w: 'nv1' });
});

// ---------------------------------------------------------------- tiny 3x5 sign-writing letters
const F3: Record<string, string> = {
  A: '010101111101101', B: '110101110101110', C: '011100100100011', D: '110101101101110', E: '111100110100111',
  F: '111100110100100', G: '011100101101011', H: '101101111101101', I: '111010010010111', J: '001001001101010',
  K: '101101110101101', L: '100100100100111', M: '101111111101101', N: '110101101101101', O: '010101101101010',
  P: '110101110100100', Q: '010101101110011', R: '110101110101101', S: '011100010001110', T: '111010010010010',
  U: '101101101101111', V: '101101101101010', W: '101101111111101', X: '101101010101101', Y: '101101010010010',
  Z: '111001010100111', '0': '111101101101111', '1': '010110010010111', '2': '110001010100111', '3': '110001010001110',
  '4': '101101111001001', '5': '111100110001110', '6': '011100111101111', '7': '111001010010010', '8': '111101111101111',
  '9': '111101111001110', ' ': '000000000000000', '.': '000000000000010', d: '001001011101011', '&': '010101010101011',
  ',': '000000000010100', ':': '000010000010000', "'": '010010000000000', '?': '110001010000010', '-': '000000111000000',
  '/': '001001010100100', '!': '010010010000010', '(': '010100100100010', ')': '010001001001010', '+': '000010111010000',
  '~': '000011110000000', '#': '101111101111101', '"': '101101000000000', '=': '000111000111000', '%': '101001010100101',
};
export const textW = (s: string) => s.length * 4 - 1;
export function text(f: Frame, x: number, y: number, s: string, k: Col, emissive = false) {
  let cx = Math.round(x);
  for (const ch of s) {
    const g = F3[ch] ?? F3[ch.toUpperCase()] ?? F3[' '];
    for (let j = 0; j < 5; j++) for (let i = 0; i < 3; i++) if (g[j * 3 + i] === '1') f.set(cx + i, y + j, k, emissive);
    cx += 4;
  }
}

export { draw, hash };
export type { Sprite };
