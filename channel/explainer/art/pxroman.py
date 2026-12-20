"""Romans for the v3 pixel look: citizens in tunics, senators in togas, the emperor, gladiators, sailors,
and a lion. Built with the same hand-placed painter as pxsprites (figure / stroke / rows_fill), facing right.
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np

from .pxkit import C, Sprite, grid, recolor
from .pxsprites import HEADS, LEGS, UP_NECK, UP_TORSO, figure, foot, rows_fill, shift_px, stroke

SKIN = ("2", "3", "4")
SKINF = ("1", "2", "3")
LINEN = ("a", "b", "c")
WHITE = ("b", "c", "C")
BROWN = ("W", "w", "x")
RED = ("Z", "z", "z")
BLUE = ("d", "U", "u")
GREEN = ("s", "s", "S")
PURPLE = ("6", "7", "8")
GOLD = ("G", "g", "Y")
LEATHER = ("W", "W", "w")
STEEL = ("A", "N", "n")

WALK = ["stepA", "pass1", "stepB", "pass2"]

HAIR = list(HEADS["hair"])
LAUREL = [
    ".oSoSoSo.....",
    "oSshhhhSo....",
    "oshhhhhHSo...",
] + HAIR[3:]
CURLY = [
    "..oooo.......",
    ".ohHhHoo.....",
    "ohhHhhhHo....",
] + HAIR[3:]
MURMILLO = [
    ".....ooo.....",
    "....ozzzo....",
    "...ozzzzzo...",
    "...oGgggYo...",
    "..oGggggggo..",
    ".oGgggggggYo.",
    "ooGGgggggggoo",
    ".oGGgggoAgAo.",
    ".oGgggggAgAo.",
    "..oGgggoAgAo.",
    "...oGggggggo.",
    "....oooooo...",
]
SECUTOR = [
    "....oooo.....",
    "...oGggYo....",
    "..oGgggggo...",
    ".oGggggggYo..",
    ".oGggggggAo..",
    ".oGgggggggo..",
    ".oGggggggAo..",
    ".oGgggggggo..",
    "..oGggggggo..",
    "...ooooooo...",
]
HELMET = {"murmillo": MURMILLO, "secutor": SECUTOR, "laurel": LAUREL, "curly": CURLY, "hair": HAIR}


def _hand(x, y):
    return {(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)}


def _legs(stance, w=3):
    fl, nl = LEGS[stance]
    far_leg = stroke(fl, w) | foot(fl[-1][0], fl[-1][1] + 1, 3)
    near_leg = stroke(nl[:2], w + 1) | stroke(nl[1:], w) | foot(nl[-1][0], nl[-1][1] + 1, 4)
    return far_leg, near_leg


def _head(name):
    rows = HELMET.get(name, None)
    return rows if rows is not None else HEADS[name]


def citizen(phase=0, tunic=BROWN, head="hair", still=False, belt=True, carry=None):
    """A Roman in a belted knee-length tunic, walking (phase 0-3) or standing."""
    sw = 0 if still else [1, 0, -1, 0][phase % 4]
    stance = "stand" if still else WALK[phase % 4]
    far_leg, near_leg = _legs(stance)
    skirt = rows_fill({21: (3, 12), 22: (3, 12), 23: (3, 13), 24: (2, 13), 25: (2, 13), 26: (2, 13), 27: (2, 13),
                       28: (3, 12)})
    sleeve_n = stroke([(8, 12), (8 - sw, 15)], 3)
    near = stroke([(8 - sw, 15), (8 - 2 * sw, 20)], 2)
    far = stroke([(7, 12), (7 + sw, 17), (7 + 2 * sw, 20)], 2)
    hn, hf = _hand(7 - 2 * sw, 21), _hand(6 + 2 * sw, 21)
    parts = [(far, SKINF), (hf, SKINF), (far_leg, SKINF), (UP_NECK, SKIN), (UP_TORSO, tunic), (near_leg, SKIN),
             (skirt, tunic)]
    if belt:
        parts.append((rows_fill({20: (4, 11)}), LEATHER))
    parts.append((None, "HEAD"))
    if carry == "basket":
        near = stroke([(9, 12), (11, 8), (11, 3)], 2)
        hn = _hand(11, 2)
        parts += [(rows_fill({-2: (3, 11), -1: (2, 12), 0: (2, 12), 1: (3, 11)}), BROWN),
                  ({(4, -3), (5, -3), (7, -4), (8, -3), (9, -3), (6, -3)}, ("L", "l", "k"))]
    parts += [(sleeve_n, tunic), (near, SKIN), (hn, SKIN)]
    hrows = _head(head)
    pad = max(0, len(hrows) - 10) + (5 if carry == "basket" else 0)
    return figure(parts, head_at=(0, -max(0, len(hrows) - 10)), w=28, head=hrows, pad=pad)


def toga(phase=0, kind="senator", still=False, wave=0):
    """A man in a toga to the ankles, the sinus draped across the body; kind 'senator' (white with a
    red-purple stripe) or 'emperor' (purple and gold, laurel wreath). wave raises the near arm."""
    sw = 0 if still else [1, 0, -1, 0][phase % 4]
    hem = 0 if still else [1, 0, -1, 0][phase % 4]
    tones = PURPLE if kind == "emperor" else WHITE
    edge = GOLD if kind == "emperor" else PURPLE
    body = {}
    for y in range(10, 39):
        u = (y - 10) / 28
        a, b = int(round(4 - 1.6 * u)), int(round(11 + 2.0 * u))
        if y >= 34:
            a, b = a + hem, b + hem
        body[y] = (a, b)
    body = rows_fill(body)
    feet = {(5 + hem * 2 + k, 39) for k in range(3)} | {(10 - hem * 2 + k, 39) for k in range(3)}
    sinus = stroke([(11, 11), (9, 16), (6, 22), (4, 26)], 3)       # the fold slung across the chest
    stripe = stroke([(12, 11), (10, 16), (7, 22), (5, 26)], 1)
    folds = stroke([(9, 26), (10, 33)], 1) | stroke([(6, 28), (5, 35)], 1)
    if wave:
        near = stroke([(9, 12), (12, 8), (13, 3)], 2)
        hn = _hand(13, 1)
    else:
        near = stroke([(9, 13), (11, 17), (12, 20)], 2)
        hn = _hand(12, 20)
    parts = [(feet, BROWN), (UP_NECK, SKIN), (body, tones), (folds, (tones[0], tones[0], tones[0])),
             (sinus, tones), (stripe, (edge[1], edge[1], edge[2])), (None, "HEAD"), (near, SKIN), (hn, SKIN)]
    hrows = LAUREL if kind == "emperor" else HAIR
    return figure(parts, head_at=(0, 0), w=24, h=40, head=hrows, pad=0)


def murmillo(pose=0):
    """A murmillo: crested helmet, big curved shield on the far arm, short sword in the near hand.
    pose 0 guard, 1 thrust, 2 at rest (shield down, sword lowered)."""
    stance = "stepA" if pose == 1 else "stand"
    far_leg, near_leg = _legs(stance)
    greave = rows_fill({y: (4, 7) for y in range(33, 38)}) if pose != 1 else rows_fill({y: (3, 6) for y in range(33, 38)})
    loin = rows_fill({20: (4, 11), 21: (3, 12), 22: (3, 12), 23: (4, 11), 24: (5, 10)})
    belt = rows_fill({19: (4, 11), 20: (4, 11)})
    if pose == 2:
        shield = rows_fill({y: (10, 17) for y in range(17, 36)})
        boss = {(13, 25), (14, 25), (13, 26), (14, 26)}
        near = stroke([(8, 12), (8, 17), (9, 21)], 3)
        hn = _hand(9, 22)
        sword = stroke([(10, 24), (13, 31)], 1)
    else:
        sx = 12 if pose == 0 else 13
        shield = rows_fill({y: (sx, sx + 7) for y in range(11, 31)})
        boss = {(sx + 3, 20), (sx + 4, 20), (sx + 3, 21), (sx + 4, 21)}
        if pose == 0:
            near = stroke([(8, 12), (11, 16), (14, 14)], 3)
            hn = _hand(14, 13)
            sword = stroke([(16, 13), (21, 10)], 1)
        else:
            near = stroke([(8, 12), (13, 14), (19, 14)], 3)
            hn = _hand(19, 13)
            sword = stroke([(21, 14), (26, 14)], 1)
    manica = stroke([(8, 12), (8, 15)], 4)
    parts = [(far_leg, SKINF), (UP_NECK, SKIN), (UP_TORSO, SKIN), (near_leg, SKIN), (greave, GOLD), (loin, WHITE),
             (belt, GOLD), (None, "HEAD"), (manica, WHITE), (near, SKIN), (hn, SKIN), (sword, STEEL),
             (shield, RED), (boss, GOLD)]
    return figure(parts, head_at=(0, -2), w=30, head=MURMILLO, pad=2)


def retiarius(pose=0):
    """A retiarius: bare head, shoulder guard, trident in both hands (the net is drawn by the scene).
    pose 0 guard, 1 jab, 2 at rest (trident upright)."""
    stance = "stepB" if pose == 1 else "stand"
    far_leg, near_leg = _legs(stance)
    loin = rows_fill({20: (4, 11), 21: (3, 12), 22: (3, 12), 23: (4, 11), 24: (5, 10)})
    belt = rows_fill({19: (4, 11), 20: (4, 11)})
    galerus = rows_fill({9: (3, 6), 10: (2, 6), 11: (2, 7), 12: (3, 7)})
    if pose == 2:
        near = stroke([(8, 12), (9, 17), (11, 19)], 3)
        far = stroke([(7, 12), (9, 15), (11, 16)], 2)
        shaft = stroke([(12, -4), (12, 36)], 1)
        prongs = {(10, -8), (10, -7), (10, -6), (12, -9), (12, -8), (12, -7), (14, -8), (14, -7), (14, -6),
                  (10, -5), (11, -5), (13, -5), (14, -5)}
    else:
        tip = 26 if pose == 1 else 23
        near = stroke([(8, 12), (11, 17), (14, 16)], 3)
        far = stroke([(7, 12), (10, 15), (17, 13)], 2)
        shaft = stroke([(4, 19), (tip, 11)], 1)
        prongs = {(tip, 9), (tip, 10), (tip, 11), (tip, 12), (tip, 13),
                  (tip + 1, 9), (tip + 2, 9), (tip + 3, 9), (tip + 1, 11), (tip + 2, 11), (tip + 3, 11), (tip + 4, 11),
                  (tip + 1, 13), (tip + 2, 13), (tip + 3, 13)}
    parts = [(far, SKINF), (far_leg, SKINF), (UP_NECK, SKIN), (UP_TORSO, SKIN), (near_leg, SKIN), (loin, WHITE),
             (belt, GOLD), (None, "HEAD"), (galerus, GOLD), (shaft, BROWN), (prongs, STEEL), (near, SKIN)]
    return figure(parts, head_at=(0, 0), w=30, head=CURLY, pad=8)


def capstan(phase):
    """Pushing a capstan bar at chest height, leaning in (the bar is drawn by the scene)."""
    torso = rows_fill({10: (8, 13), 11: (7, 14), 12: (7, 14), 13: (6, 14), 14: (6, 13), 15: (6, 13), 16: (5, 12),
                       17: (5, 12), 18: (5, 12), 19: (4, 11), 20: (4, 11)})
    neck = rows_fill({8: (11, 13), 9: (11, 14)})
    skirt = rows_fill({21: (4, 11), 22: (3, 12), 23: (3, 12), 24: (3, 12), 25: (3, 11)})
    strides = [([(6, 25), (4, 31), (1, 38)], [(9, 25), (12, 31), (12, 38)]),
               ([(6, 25), (5, 31), (4, 38)], [(9, 25), (10, 31), (9, 38)]),
               ([(6, 25), (8, 31), (8, 38)], [(9, 25), (7, 31), (5, 38)]),
               ([(6, 25), (9, 30), (11, 37)], [(9, 25), (6, 31), (2, 38)])]
    fl, nl = strides[phase % 4]
    far_leg = stroke(fl, 3) | {(fl[-1][0] + k, 39) for k in range(-1, 3)}
    near_leg = stroke(nl[:2], 4) | stroke(nl[1:], 3) | {(nl[-1][0] + k, 39) for k in range(-1, 4)}
    near = stroke([(12, 12), (15, 15), (19, 15)], 3)
    far = stroke([(11, 12), (14, 14), (19, 14)], 2)
    return figure([(far, SKINF), (far_leg, SKINF), (neck, SKIN), (torso, SKIN), (near_leg, SKIN), (skirt, LINEN),
                   (None, "HEAD"), (near, SKIN), (_hand(19, 14), SKIN)], head_at=(4, -1), w=26, pad=1)


LION = [
    ["..............................",
     "....................oooo......",
     "..................ooMMMMo.....",
     ".................oMMmmmmMo....",
     "................oMMmmBBbbMo...",
     "................oMmmBBbbeboo..",
     "................oMmmbBbbbbbBo.",
     "..ooooooooooooooMMmmbbbbbdoo..",
     ".oBBBBBBBBBBBBBbMMmmmbbdoo....",
     "obbBBBBBBBBBBbbbbMMmmMo.......",
     "obbbbbbbbbbbbbbbbbbMMbo.......",
     "obdbbbbbbbbbbbbbbbbbbbo.......",
     "o.odbbbbbbbbbbbbbbbbbdo.......",
     "o..odbbdoooooooodbbbdo........",
     "o..odbdo.......odbdodbo.......",
     "o.odbdo.......odbdo.odbo......",
     "..obbo........obbo...odbo.....",
     "..oooo........oooo...oooo.....",
     ],
    ["..............................",
     "....................oooo......",
     "..................ooMMMMo.....",
     ".................oMMmmmmMo....",
     "................oMMmmBBbbMo...",
     "................oMmmBBbbeboo..",
     "................oMmmbBbbbbbBo.",
     "..ooooooooooooooMMmmbbbbbdoo..",
     ".oBBBBBBBBBBBBBbMMmmmbbdoo....",
     "obbBBBBBBBBBBbbbbMMmmMo.......",
     "obbbbbbbbbbbbbbbbbbMMbo.......",
     "obdbbbbbbbbbbbbbbbbbbbo.......",
     ".oodbbbbbbbbbbbbbbbbbdo.......",
     "..odbbbdoooooooodbbbbo........",
     "...odbbdo.......odbbdo........",
     "...odbdo........odbdo.........",
     "...obbo.........obbo..........",
     "...oooo.........oooo..........",
     ],
]
LION_KEY = dict(m="w3", M="w2", b="d5", B="d6", d="d4", e="o")


def pale(spr: Sprite) -> Sprite:
    """Lighter, olive skin for the Romans (all ramp shifts at once, so no step is applied twice)."""
    a = spr.a.copy()
    mp = {"k1": "k2", "k2": "k3", "k3": "k4", "k4": "k5"}
    masks = {src: np.all(a[..., :3] == C[src], axis=-1) & (a[..., 3] > 0) for src in mp}
    for src, m in masks.items():
        a[m, :3] = C[mp[src]]
    return Sprite(a)


@lru_cache(maxsize=None)
def rom(name: str, *args) -> Sprite:
    fn = {"citizen": citizen, "toga": toga, "murmillo": murmillo, "retiarius": retiarius,
          "capstan": capstan}.get(name)
    if fn is not None:
        return pale(grid(fn(*args)))
    if name == "lion":
        return grid(LION[args[0] % 2 if args else 0], **LION_KEY)
    if name == "sailor":                  # a navy man hauling on a rope, in a blue tunic
        from .pxsprites import hauler
        return pale(recolor(grid(hauler(*args)), {"n1": "b1", "n2": "b2", "n3": "b3"}))
    if name == "worker":                  # labourers reuse the pyramid poses, tunics in linen
        from .pxsprites import sprite
        return pale(sprite(*args))
    raise KeyError(name)


def silhouette(spr: Sprite, c="o") -> Sprite:
    a = spr.a.copy()
    a[a[..., 3] > 0, :3] = C[c]
    return Sprite(a)


def crowd(F, x0, y0, x1, y1, rng_seed, t=0.0, rows=None, cheer=0.0, cols=None, pitch=4, row_h=6,
          tones=("e1", "b2", "n2", "w2", "y2", "z1", "s2", "n3", "j2", "b1")):
    """Rows of tiny spectators (head + shoulders) between y0 and y1; cheer 0..1 makes arms go up."""
    rng = np.random.default_rng(rng_seed)
    y = y0
    r = 0
    while y + 3 <= y1:
        off = (r % 2) * (pitch // 2)
        for x in range(x0 + off, x1 - 2, pitch):
            if rng.random() < 0.08:
                continue
            c = tones[int(rng.integers(0, len(tones)))]
            sk = "k3" if rng.random() < 0.5 else "k2"
            ph = rng.random() * 6.28
            bob = 1 if np.sin(t * 7 + ph) > 0.6 - cheer * 0.8 and cheer > 0 else 0
            F.px(x + 1, y - bob, sk)
            F.px(x + 1, y - 1 - bob, "h0")
            F.px(x, y + 1, c)
            F.px(x + 1, y + 1, c)
            F.px(x + 2, y + 1, c)
            if cheer > 0 and np.sin(t * 5 + ph * 2) > 1 - cheer * 1.2:
                F.px(x + 2, y - 1 - bob, sk)
                F.px(x + 2, y - 2 - bob, sk)
        y += row_h
        r += 1
