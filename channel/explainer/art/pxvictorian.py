"""Victorian Londoners for the v3 pixel look: men in coats and hats, women in long dresses and shawls,
constables with bull's-eye lanterns, a newsboy, a bloodhound.

Built with the same hand-placed painter as pxsprites (figure / stroke / rows_fill), facing right.
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np

from .pxkit import C, Sprite, grid
from .pxsprites import LEGS, UP_NECK, UP_TORSO, figure, foot, rows_fill, shift_px, stroke

FACE = [  # rows 3..9 of the bare head: hair at the back, eye, nose, chin
    "ohhhhhH44o...",
    "ohhhhh3445o..",
    "ohhh2h3o45o..",
    "ohhh2233445o.",
    ".ohh223344o..",
    "..o1223344o..",
    "...o12233o...",
]

HEADS = {
    "tophat": ["..oooooo.....", "..oNNNNo.....", "..onNNNo.....", "..onNNNo.....", "..onNNNo.....",
               "..onAAAo.....", "ooooooooooo.."] + FACE,
    "bowler": ["...ooooo.....", "..oNNNNNo....", ".onNNNNNNo...", "oooooooooooo."] + FACE,
    "cap": ["..ooooooo....", ".oxwwwwwwo...", "oxwwwwwwwwoo."] + FACE,
    "helmet": [".....oo......", "....oUUo.....", "...ouUUUo....", "..ouUUUUUo...", "..ouUgUUUo...",
               "..oUUUUUUo...", ".oooooooooo.."] + FACE[1:],
    "bonnet": ["..oooooo.....", ".oippppPo....", "oipppppppo...", "oiphhhH44o...", "oiphhh3445o..",
               "oiph2h3o45o..", "oPph2233445o.", ".oohh223344o.", "..o1223344o..", "...o12233o..."],
    "bun": ["..oooo.......", ".ohhhhoo.....", "ohhhhhhHo....", "ohhhhhH44o...", "ohhhhh3445o..",
            "ohhh2h3o45o..", "ohhh2233445o.", "oohh223344o..", "ohoo1223344o.", "oo..o12233o.."],
}

# tones (dark, base, lit)
COAT = ("A", "N", "n")
BROWN = ("W", "w", "x")
POLICE = ("d", "U", "u")
TROUSER = ("A", "A", "N")
SKIN = ("2", "3", "4")
SKINF = ("1", "2", "3")
DRESSES = {"plum": ("6", "7", "8"), "green": ("s", "s", "S"), "blue": ("d", "U", "u"), "brown": BROWN,
           "grey": ("A", "N", "n")}
SHAWL = ("P", "p", "i")
APRON = ("a", "b", "c")
GOLD = ("G", "g", "Y")

WALK = ["stepA", "pass1", "stepB", "pass2"]


def _legs(stance, tones):
    fl, nl = LEGS[stance]
    far_leg = stroke(fl, 3) | foot(fl[-1][0], fl[-1][1] + 1, 3)
    near_leg = stroke(nl[:2], 4) | stroke(nl[1:], 3) | foot(nl[-1][0], nl[-1][1] + 1, 4)
    return far_leg, near_leg


def _hand(x, y):
    return {(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)}


def man(phase=0, hat="tophat", coat=COAT, still=False, extra_front=(), arm_pose=None):
    """A man in a long coat and hat, walking (phase 0-3) or standing."""
    sw = 0 if still else [1, 0, -1, 0][phase % 4]
    stance = "stand" if still else WALK[phase % 4]
    far_leg, near_leg = _legs(stance, TROUSER)
    tails = rows_fill({21: (3, 12), 22: (3, 12), 23: (3, 13), 24: (2, 13), 25: (2, 13), 26: (2, 13), 27: (2, 14),
                       28: (2, 14), 29: (3, 13)})
    if arm_pose is None:
        near = stroke([(8, 12), (8 - sw, 17), (8 - 2 * sw, 21)], 3)
        far = stroke([(7, 12), (7 + sw, 17), (7 + 2 * sw, 21)], 2)
        hn = _hand(7 - 2 * sw, 22)
        hf = _hand(6 + 2 * sw, 22)
    else:
        near, far, hn, hf = arm_pose
    collar = rows_fill({10: (5, 10), 11: (5, 9)})
    parts = [(far, ("A", "A", "N")), (hf, SKINF), (far_leg, TROUSER), (UP_NECK, SKIN), (UP_TORSO, coat),
             (collar, APRON), (near_leg, TROUSER), (tails, coat), (None, "HEAD")] + list(extra_front) + \
        [(near, coat), (hn, SKIN)]
    head = HEADS[hat]
    pad = max(0, len(head) - 10)
    return figure(parts, head_at=(0, -pad), w=28, head=head, pad=pad)


def woman(phase=0, dress="plum", shawl=True, hat="bun", still=False, apron=False):
    """A woman in a long skirt with a shawl round her shoulders."""
    sw = 0 if still else [1, 0, -1, 0][phase % 4]
    hem = 0 if still else [1, 0, -1, 0][phase % 4]
    tones = DRESSES[dress]
    skirt = {}
    for y in range(21, 40):
        u = (y - 21) / 18
        a, b = int(4 - 2.5 * u), int(11 + 3 * u)
        if y >= 34:
            a, b = a + (hem if y >= 37 else 0), b + (hem if y >= 37 else 0)
        skirt[y] = (a, b)
    skirt = rows_fill(skirt)
    feet = {(5 + hem * 2 + k, 40) for k in range(3)} | {(10 - hem * 2 + k, 40) for k in range(3)}
    near = stroke([(8, 12), (9 - sw, 17), (10 - sw, 20)], 3)
    far = stroke([(7, 12), (7 + sw, 17), (8 + sw, 21)], 2)
    parts = [(far, tones), (_hand(8 + sw, 21), SKINF), (feet, ("o", "o", "o")), (UP_NECK, SKIN), (UP_TORSO, tones),
             (skirt, tones)]
    if apron:
        parts.append((rows_fill({y: (8, 13) for y in range(22, 34)}), APRON))
    parts.append((None, "HEAD"))
    if shawl:
        parts.append((rows_fill({11: (4, 11), 12: (3, 12), 13: (2, 13), 14: (2, 13), 15: (3, 12), 16: (4, 11),
                                 17: (6, 10)}), SHAWL))
    parts += [(near, tones), (_hand(9 - sw, 20), SKIN)]
    return figure(parts, head_at=(0, 0), w=28, h=42, head=HEADS[hat])


def constable(phase=0, still=False, lantern=True):
    """A Metropolitan Police constable: helmet, belted tunic, bull's-eye lantern held out in front."""
    sw = 0 if still else [1, 0, -1, 0][phase % 4]
    stance = "stand" if still else WALK[phase % 4]
    far_leg, near_leg = _legs(stance, POLICE)
    tunic = rows_fill({21: (3, 12), 22: (3, 12), 23: (3, 12), 24: (3, 13), 25: (3, 13), 26: (3, 13)})
    belt = rows_fill({21: (4, 11)})
    buttons = {(10, y) for y in (13, 16, 19, 23)}
    far = stroke([(7, 12), (7 + sw, 17), (7 + 2 * sw, 21)], 2)
    hf = _hand(6 + 2 * sw, 22)
    if lantern:
        near = stroke([(8, 12), (11, 16), (15, 17)], 3)
        hn = _hand(16, 16)
        lamp = rows_fill({14: (17, 20), 15: (17, 21), 16: (17, 21), 17: (17, 21), 18: (17, 20)})
        lens = {(21, 15), (21, 16), (21, 17), (22, 16)}
        extra = [(lamp, ("A", "N", "9")), (lens, ("Y", "Y", "Y"))]
    else:
        near = stroke([(8, 12), (8 - sw, 17), (8 - 2 * sw, 21)], 3)
        hn = _hand(7 - 2 * sw, 22)
        extra = []
    parts = [(far, POLICE), (hf, SKINF), (far_leg, POLICE), (UP_NECK, SKIN), (UP_TORSO, POLICE), (near_leg, POLICE),
             (tunic, POLICE), (belt, ("A", "A", "N")), (buttons, GOLD), (None, "HEAD"), (near, POLICE), (hn, SKIN)] + extra
    return figure(parts, head_at=(0, -3), w=28, head=HEADS["helmet"], pad=3)


def _newsboy(k):
    up = (11, 2) if k else (13, 5)
    near = stroke([(8, 12), (10, 8), up], 3)
    paper = rows_fill({up[1] - 5 + i: (up[0] - 2, up[0] + 6) for i in range(5)})
    far_leg, near_leg = _legs("stand", BROWN)
    jacket = rows_fill({y: (3, 12) for y in range(21, 28)})
    parts = [(stroke([(7, 12), (7, 17), (7, 21)], 2), BROWN), (_hand(6, 22), SKINF), (far_leg, ("A", "A", "N")),
             (UP_NECK, SKIN), (UP_TORSO, BROWN), (near_leg, ("A", "A", "N")), (jacket, BROWN), (None, "HEAD"),
             (near, BROWN), (_hand(up[0], up[1]), SKIN), (paper, APRON)]
    return figure(parts, head_at=(0, 0), w=28, head=HEADS["cap"], pad=4)


def desk_writer(k=0, hat=None):
    """Upper body of a man writing at a desk (the desk is drawn by the scene)."""
    pen = (16 + k, 24)
    near = stroke([(8, 12), (11, 18), pen], 3)
    far = stroke([(7, 12), (10, 19), (14, 23)], 2)
    parts = [(far, COAT), (UP_NECK, SKIN), (rows_fill({y: (3, 12) for y in range(10, 26)}), COAT),
             (rows_fill({10: (5, 10), 11: (5, 9)}), APRON), (None, "HEAD"), (near, COAT), (_hand(*pen), SKIN)]
    return figure(parts, head_at=(0, 0), w=24, h=27, head="hair" if hat is None else HEADS[hat])


# hand-drawn grids
HUDDLED = [  # a woman sitting on a doorstep, knees up, shawl pulled round her
    "....oooo.....",
    "...ohhhhoo...",
    "..ohhhhhhHo..",
    "..ohhhhhH4o..",
    "..ohhh2h34o..",
    "..oohh2334o..",
    ".opPooo223o..",
    "opppPPPoooo..",
    "oppppPPPPPo..",
    "opppppPPPPPo.",
    "oppppppPPPPo.",
    "o77ppppppPo..",
    "o777oooooo...",
    "o7777777o....",
    "o77777777o...",
    "o777777777o..",
    "o6777777777o.",
    "o66777777777o",
    ".ooooooo3ooo.",
]
SLEEPER = [  # someone asleep under a blanket, head on the left
    "..oooo....................",
    ".ohhh3o...................",
    "oh3o34oooooooooooooooooo..",
    "oh23344NNNNNNNNNnNNNNNNNo.",
    ".o2234NnNNNNNNnNNNNNNNNNNo",
    "..ooooANNNNNNNNNNNNNNNNNNo",
    "......oAAAAAAAAAAAAAAAAAo.",
    ".......oooooooooooooooooo.",
]
HOUND = [
    ["..........oo....", ".........oWWo...", "oo......oWwwWoo.", "oWo....oWwwwwWWo", ".oWWWWWWwwwwWo.o",
     ".oWwwwwwwwwWWo..", ".oWwwwwwwwWo....", ".oWWWWWWWWo.....", ".oWo.oWo.oWo....", ".oWo.oWo..oWo...",
     ".ooo.ooo..ooo..."],
    ["................", "..........oo....", "oo.......oWWo...", "oWo.....oWwwWoo.", ".oWWWWWWWwwwwWWo",
     ".oWwwwwwwwwwWo.o", ".oWwwwwwwwWWo...", ".oWWWWWWWWo.....", "..oWooWo.oWo....", ".oWo..oWo.oWo...",
     ".ooo..ooo.ooo..."],
]
CANDLE = ["..o..", ".oFo.", ".oYo.", "..o..", ".occo", ".occo", ".occo", ".occo", ".occo", "oooooo"]


def pale(spr: Sprite) -> Sprite:
    """Lighter skin for the Londoners (all ramp shifts at once, so no step is applied twice)."""
    a = spr.a.copy()
    mp = {"k1": "k2", "k2": "k3", "k3": "k4", "k4": "k5"}
    masks = {src: np.all(a[..., :3] == C[src], axis=-1) & (a[..., 3] > 0) for src in mp}
    for src, m in masks.items():
        a[m, :3] = C[mp[src]]
    return Sprite(a)


def silhouette(spr: Sprite, c="o") -> Sprite:
    a = spr.a.copy()
    a[a[..., 3] > 0, :3] = C[c]
    return Sprite(a)


@lru_cache(maxsize=None)
def vic(name: str, *args) -> Sprite:
    fn = {"man": man, "woman": woman, "pc": constable, "newsboy": _newsboy, "writer": desk_writer}.get(name)
    if fn is not None:
        return pale(grid(fn(*args)))
    if name == "shadow":            # the figure in the fog: top hat and long coat, all one tone
        return silhouette(grid(man(*args)), "o")
    if name == "huddled":
        return pale(grid(HUDDLED))
    if name == "sleeper":
        return pale(grid(SLEEPER))
    if name == "hound":
        return grid(HOUND[args[0] % 2] if args else HOUND[0])
    if name == "candle":
        return grid(CANDLE, F="f3", Y="f4")
    raise KeyError(name)
