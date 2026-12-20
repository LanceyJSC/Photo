"""Hand-placed pixel figures and props for the v3 look.

People are built on a 40-pixel grid. For each pose I place the joints by hand (shoulder, hip, the
bends of each arm and leg, where the head sits); the painter then fills each body part with flat
tones (a lit edge toward the sun at the upper right, a dark edge on the far side), draws a depth
line where a near limb crosses the body, and finishes with a one-pixel outline. Faces, the
standing figure and the props are drawn directly as text grids, one character per pixel.

All figures face right; draw them flipped to face left.
"""
from __future__ import annotations

from functools import lru_cache

from .pxkit import Sprite, grid

# ---------------------------------------------------------------- hand-drawn pieces
STAND = [
    "....oooo.......",
    "...ohhhhoo.....",
    "...ohhhhhHo....",
    "..ohhhhhH44o...",
    "..ohhhhh3445o..",
    "..ohhh2h3o45o..",
    "..ohhh2233445o.",
    "...ohh223344o..",
    "....o1223344o..",
    ".....o12233o...",
    "....oo1223oo...",
    "..oo12222333oo.",
    ".o1222o3344445o",
    ".o1222o334o445o",
    ".o1222o334o44o.",
    "..o122o334o44o.",
    "..o122o334o4o..",
    "..o112o334o4o..",
    "...o12o334oo...",
    "..oabbo344co...",
    "..oabbo3445o...",
    "..oabbbo44bco..",
    "..oabbbboobbco.",
    "..oqaabbbbbbbco",
    "..oqqaaaabbbbo.",
    "...ooo12oo34o..",
    "....o12o.o234o.",
    "....o12o.o234o.",
    "....o12o.o234o.",
    "....o12o.o234o.",
    "...o112o.o2344o",
    "...o112oo123345o",
    "...ooooooooooooo",
]

HEADS = {
    # hair, 13 wide; the eye is the single 'o' inside the face
    "hair": [r[2:] for r in STAND[:10]],
    "cloth": [
        "...ooooo.....",
        "..occccCo....",
        ".occcccCCo...",
        ".obbbcccC4o..",
        ".obbbccc3445o",
        ".oabbbcc3o45o",
        ".oabbbc233445o",
        ".oaabbb23344o",
        "..oaab12233o.",
        "...oo..o12o..",
    ],
    "hat": [              # a wide-brimmed field hat (the archaeologists)
        "...ooooo.....",
        "..oiiiiio....",
        "..oippppio...",
        "ooiiiiiiiioo.",
        "oPPPPPPPPPPo.",
        ".ohhhhh3445o.",
        ".ohhhhh3o45o.",
        ".ohhhh233445o",
        ".ohhhh23344o.",
        "..ohh12233o..",
        "...oo.o12o...",
    ],
    "nemes": [            # the pharaoh's striped headcloth with a gold uraeus
        "...ooooo.Y...",
        "..ogugugoGo..",
        ".oguguguggo..",
        ".ogugugug34o.",
        "ougugugu3445o",
        "ougugugu3o45o",
        "ougugugu233445o",
        "ouguguguu2344o",
        "ouguguguo12gGo",
        "ouguo..o12oGGo",
        "ouo....o1o..oo",
    ],
}


def blank(w, h):
    return [["."] * w for _ in range(h)]


def stroke(pts, width):
    out = set()
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for k in range(n + 1):
            x = round(x0 + (x1 - x0) * k / n)
            y = round(y0 + (y1 - y0) * k / n)
            for dx in range(width):
                out.add((x + dx - width // 2, y))
    return out


def rows_fill(spans):
    return {(x, y) for y, (a, b) in spans.items() for x in range(a, b + 1)}


def shift_px(pix, dx, dy):
    return {(x + dx, y + dy) for x, y in pix}


SK = ("2", "3", "4")
SKF = ("1", "2", "3")
KI = ("a", "b", "c")
GOLD = ("G", "g", "Y")
WOOD = ("W", "w", "x")
JAR = ("J", "j", "m")
ROPE = ("R", "r", "y")
PAPY = ("P", "p", "i")


def figure(parts, head_at=None, w=28, h=41, head="hair", flat=(), pad=0):
    """parts: [(pixels, tones)] back to front; tones (dark, base, lit), or "HEAD" for the head.
    pad: extra rows above y=0 for things held overhead."""
    if pad:
        parts = [(shift_px(p, 0, pad) if p is not None else None, t) for p, t in parts]
        head_at = (head_at[0], head_at[1] + pad) if head_at else head_at
        h += pad
    g = blank(w, h)
    own = [[0] * w for _ in range(h)]
    dark_of = {}
    hrows = HEADS[head] if isinstance(head, str) else head
    for gid, (pix, tones) in enumerate(parts, start=1):
        if tones == "HEAD":
            hx, hy = head_at
            for yy, r in enumerate(hrows):
                for xx, ch in enumerate(r):
                    keep = ch not in ".o" or (ch == "o" and 0 < xx < len(r) - 1 and r[xx - 1] not in ".o"
                                              and r[xx + 1] not in ".o")
                    if keep and 0 <= hy + yy < h and 0 <= hx + xx < w:
                        g[hy + yy][hx + xx] = ch
                        own[hy + yy][hx + xx] = gid
            dark_of[gid] = "1"
            continue
        dark, base, lit = tones
        for (x, y) in pix:
            if not (0 <= y < h and 0 <= x < w):
                continue
            c = base
            if gid not in flat:
                if (x + 1, y) not in pix or (x, y - 1) not in pix:
                    c = lit
                if (x - 1, y) not in pix:
                    c = dark
            g[y][x] = c
            own[y][x] = gid
        dark_of[gid] = {"2": "1", "1": "1", "a": "q", "q": "q"}.get(dark, dark)
    for y in range(h):
        for x in range(w):
            gid = own[y][x]
            if gid <= 0:
                continue
            for dx, dy in ((-1, 0), (0, 1), (0, -1)):
                xx, yy = x + dx, y + dy
                if 0 <= xx < w and 0 <= yy < h and 0 < own[yy][xx] < gid and dx <= 0:
                    g[y][x] = dark_of[gid]
    m = [[g[y][x] != "." for x in range(w)] for y in range(h)]
    for y in range(h):
        for x in range(w):
            if not m[y][x] and any(0 <= x + dx < w and 0 <= y + dy < h and m[y + dy][x + dx]
                                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                g[y][x] = "o"
    rows = ["".join(r) for r in g]
    # trim empty rows at the top, keep the feet on the last row
    while rows and set(rows[0]) == {"."}:
        rows.pop(0)
    while rows and set(rows[-1]) == {"."}:
        rows.pop()
    return rows


# ---------------------------------------------------------------- the upright rig
UP_NECK = rows_fill({8: (6, 9), 9: (6, 9), 10: (6, 9)})
UP_TORSO = rows_fill({10: (5, 10), 11: (4, 11), 12: (3, 12), 13: (3, 12), 14: (3, 12), 15: (4, 12), 16: (4, 11),
                      17: (4, 11), 18: (4, 11), 19: (4, 11), 20: (4, 11), 21: (4, 11)})
UP_KILT = rows_fill({21: (3, 12), 22: (3, 12), 23: (3, 13), 24: (2, 13), 25: (2, 13), 26: (2, 13), 27: (3, 12)})


def foot(x, y, fwd=4):
    return {(xx, y) for xx in range(x - 1, x + fwd)}


LEGS = {
    "stand": ([(5, 27), (5, 33), (5, 38)], [(9, 27), (9, 33), (9, 38)]),
    "stepA": ([(5, 27), (4, 33), (2, 38)], [(9, 27), (11, 33), (12, 38)]),     # near leg forward
    "pass1": ([(6, 27), (5, 32), (6, 37)], [(9, 27), (9, 33), (8, 38)]),       # far leg swinging
    "stepB": ([(6, 27), (8, 33), (10, 38)], [(8, 27), (7, 33), (4, 38)]),      # far leg forward
    "pass2": ([(6, 27), (6, 33), (6, 38)], [(9, 27), (10, 32), (9, 37)]),      # near leg swinging
}


def upright(near_arm, far_arm, legs="stand", head="hair", extra_back=(), extra_front=(), kilt=UP_KILT,
            torso=UP_TORSO, dy=0, skin=SK, kilt_tones=KI, pad=0):
    fl, nl = LEGS[legs] if isinstance(legs, str) else legs
    far_leg = stroke(fl, 3) | foot(fl[-1][0], fl[-1][1] + 1, 3)
    near_leg = stroke(nl[:2], 4) | stroke(nl[1:], 3) | foot(nl[-1][0], nl[-1][1] + 1, 4)
    sh = lambda p: shift_px(p, 0, dy)  # noqa: E731
    parts = list(extra_back) + [(sh(far_arm), SKF), (far_leg, SKF), (sh(UP_NECK), skin), (sh(torso), skin),
                                (near_leg, skin), (sh(kilt), kilt_tones), (None, "HEAD")] + \
        list(extra_front) + [(sh(near_arm), skin)]
    return figure(parts, head_at=(0, dy), w=28, head=head, pad=pad)


def arm(pts, w=3, fist=True):
    p = stroke(pts, w)
    if fist:
        x, y = pts[-1]
        p |= {(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)}
    return p


# ---------------------------------------------------------------- poses
def hauler(phase):
    """Leaning hard into a rope over the near shoulder, fists at the chest."""
    back = {10: (12, 18), 11: (11, 19), 12: (11, 20), 13: (10, 20), 14: (10, 19), 15: (9, 19), 16: (9, 18),
            17: (8, 17), 18: (8, 16), 19: (8, 15), 20: (7, 15), 21: (7, 14), 22: (7, 14), 23: (7, 13)}
    torso = rows_fill(back)
    neck = rows_fill({9: (16, 18), 10: (16, 19)})
    far_arm = {(23, 14), (24, 14), (23, 15), (24, 15)}
    near_arm = stroke([(16, 12), (17, 15), (19, 18)], 3) | stroke([(19, 18), (21, 16), (22, 14)], 2) | \
        {(21, 13), (22, 13), (23, 13), (22, 12), (23, 12)}
    kilt = rows_fill({22: (7, 14), 23: (6, 14), 24: (6, 15), 25: (5, 15), 26: (5, 15), 27: (5, 14), 28: (6, 12)})
    strides = [
        ([(7, 27), (5, 32), (2, 38)], [(11, 27), (14, 32), (13, 38)]),
        ([(7, 27), (6, 32), (5, 38)], [(11, 27), (12, 32), (10, 38)]),
        ([(7, 27), (9, 32), (8, 38)], [(11, 27), (9, 32), (6, 38)]),
        ([(7, 27), (10, 31), (12, 37)], [(11, 27), (8, 32), (3, 38)]),
    ]
    fl, nl = strides[phase % 4]
    far_leg = stroke(fl, 3) | {(fl[-1][0] + k, 39) for k in range(-1, 3)}
    near_leg = stroke(nl[:2], 4) | stroke(nl[1:], 3) | {(nl[-1][0] + k, 39) for k in range(-1, 4)}
    return figure([(far_arm, SKF), (far_leg, SKF), (neck, SK), (torso, SK), (near_leg, SK), (kilt, KI),
                   (None, "HEAD"), (near_arm, SK)], head_at=(13, 0))


WALK_LEGS = ["stepA", "pass1", "stepB", "pass2"]


def walker(phase, head="hair"):
    sw = [1, 0, -1, 0][phase % 4]           # near arm swings opposite the near leg
    near = arm([(8, 12), (8 - sw, 17), (8 - 2 * sw, 21)], 3, fist=True)
    far = arm([(7, 12), (7 + sw, 17), (7 + 2 * sw, 21)], 2, fist=False)
    return upright(near, far, legs=WALK_LEGS[phase % 4], head=head)


def carrier(phase):
    """Walking with a basket of rubble on the head."""
    basket = rows_fill({-2: (3, 11), -1: (2, 12), 0: (2, 12), 1: (3, 11)})
    rubble = {(4, -3), (5, -3), (7, -4), (8, -3), (9, -3), (6, -3)}
    near = arm([(9, 12), (11, 8), (11, 3)], 2, fist=True)
    far = arm([(6, 12), (4, 8), (4, 3)], 2, fist=False)
    return upright(near, far, legs=WALK_LEGS[phase % 4], pad=5,
                   extra_front=[(basket, WOOD), (rubble, ("L", "l", "k"))])


def pourer(tilt):
    import math
    near = arm([(8, 12), (11, 16), (15, 16)], 3) | {(16, 15), (17, 15), (16, 16), (17, 16)}
    far = stroke([(7, 12), (10, 15), (15, 13)], 2)
    jar = set()
    a = 0.6 + tilt * 1.2
    for y in range(-5, 6):
        for x in range(-4, 5):
            u, v = x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)
            if (u / 3.6) ** 2 + (v / 5.0) ** 2 <= 1 or (abs(u) <= 1.6 and -7 <= v <= -4):
                jar.add((18 + x, 14 + y))
    return upright(near, far, extra_front=[(jar, JAR)])


def clapper(apart, head="cloth"):
    if apart:
        near = arm([(8, 12), (10, 16), (14, 13)], 3, False) | {(15, 12), (15, 13)}
        far = stroke([(7, 12), (10, 15), (14, 17)], 2) | {(15, 17), (15, 18)}
    else:
        near = arm([(8, 12), (10, 16), (14, 14)], 3, False) | {(15, 14), (15, 15)}
        far = stroke([(7, 12), (10, 16), (14, 15)], 2)
    return upright(near, far, head=head)


def pointer(head="cloth"):
    near = arm([(8, 12), (12, 13), (17, 11)], 3, False) | {(18, 10), (19, 10)}
    far = arm([(7, 12), (7, 17), (8, 21)], 2, False)
    return upright(near, far, head=head)


def lever(down):
    """Leaning on a long wooden lever (the pole is drawn by the scene)."""
    if down:
        near = arm([(8, 13), (12, 17), (16, 20)], 3)
        far = arm([(7, 13), (11, 18), (15, 21)], 2, False)
        return upright(near, far, legs="stepA", dy=2)
    near = arm([(8, 12), (12, 13), (16, 14)], 3)
    far = arm([(7, 12), (11, 14), (15, 15)], 2, False)
    return upright(near, far, legs="stepA")


def mason(strike):
    """Kneeling stonecutter: chisel in the far hand, mallet in the near hand."""
    torso = shift_px(UP_TORSO, 0, 8)
    neck = shift_px(UP_NECK, 0, 8)
    kilt = shift_px(rows_fill({21: (3, 12), 22: (3, 13), 23: (2, 14), 24: (2, 15)}), 0, 8)
    near_leg = stroke([(10, 33), (15, 35)], 4) | stroke([(15, 35), (14, 39)], 3) | foot(14, 39, 3)
    far_leg = stroke([(5, 33), (3, 37), (8, 39)], 3) | {(1, 39), (2, 39), (3, 39)}
    chisel = stroke([(19, 34), (20, 39)], 1)
    far = arm([(7, 20), (12, 26), (18, 31)], 2)
    if strike:
        near = arm([(9, 20), (14, 25), (18, 29)], 3)
        mallet = stroke([(19, 29), (21, 26)], 1) | rows_fill({24: (20, 23), 25: (20, 23), 26: (20, 23)})
    else:
        near = arm([(9, 20), (12, 17), (14, 12)], 3)
        mallet = stroke([(14, 11), (12, 6)], 1) | rows_fill({3: (10, 13), 4: (10, 13), 5: (10, 13)})
    parts = [(far, SKF), (far_leg, SKF), (neck, SK), (torso, SK), (near_leg, SK), (kilt, KI), (None, "HEAD"),
             (chisel, ("R", "y", "y")), (mallet, WOOD), (near, SK)]
    return figure(parts, head_at=(0, 8), w=28)


def rower(back):
    """Seated rower, upper body only (the hull hides the legs); the oar is drawn by the scene."""
    lean = -2 if back else 2
    torso = shift_px(UP_TORSO, lean // 2, 0)
    neck = shift_px(UP_NECK, lean, 0)
    if back:
        near = arm([(7, 12), (6, 16), (3, 19)], 3)
        far = arm([(6, 12), (5, 16), (2, 18)], 2, False)
    else:
        near = arm([(9, 12), (13, 15), (17, 17)], 3)
        far = arm([(8, 12), (12, 14), (16, 16)], 2, False)
    kilt = rows_fill({21: (3, 13), 22: (3, 13), 23: (3, 14)})
    return figure([(far, SKF), (neck, SK), (torso, SK), (kilt, KI), (None, "HEAD"), (near, SK)],
                  head_at=(lean, 0), w=24, h=26)


def digger(down):
    """Kneeling archaeologist brushing at the sand (the baker's kneel, wearing a field hat)."""
    return baker(down, head="hat")


def baker(down, head="hair"):
    torso = shift_px(UP_TORSO, 0, 8 + (1 if down else 0))
    neck = shift_px(UP_NECK, 0, 8 + (1 if down else 0))
    kilt = shift_px(rows_fill({21: (3, 12), 22: (3, 13), 23: (2, 14), 24: (2, 15)}), 0, 8)
    near_leg = stroke([(10, 33), (15, 35)], 4) | stroke([(15, 35), (14, 39)], 3) | foot(14, 39, 3)
    far_leg = stroke([(5, 33), (3, 37), (8, 39)], 3) | {(1, 39), (2, 39), (3, 39)}
    d = 2 if down else 0
    near = arm([(9, 20 + d), (13, 25 + d), (17, 29 + d)], 3)
    far = arm([(7, 20 + d), (11, 26 + d), (16, 30 + d)], 2, False)
    return figure([(far, SKF), (far_leg, SKF), (neck, SK), (torso, SK), (near_leg, SK), (kilt, KI),
                   (None, "HEAD"), (near, SK)], head_at=(0, 8 + (1 if down else 0)), w=28, head=head)


def scribe(k):
    """Sitting cross-legged with a papyrus on the knees, writing."""
    torso = shift_px(UP_TORSO, 0, 12)
    neck = shift_px(UP_NECK, 0, 12)
    legs = rows_fill({33: (2, 16), 34: (1, 17), 35: (1, 18), 36: (2, 18)})
    kilt = shift_px(rows_fill({21: (3, 12), 22: (3, 14)}), 0, 12)
    papyrus = rows_fill({31: (11, 20), 32: (11, 20)})
    pen = 1 if k else 0
    near = arm([(9, 24), (12, 28), (15 + pen, 30)], 3)
    far = arm([(7, 24), (10, 29), (13, 31)], 2, False)
    return figure([(far, SKF), (neck, SK), (torso, SK), (legs, SK), (kilt, KI), (None, "HEAD"),
                   (papyrus, PAPY), (near, SK)], head_at=(0, 12), w=24)


def pharaoh():
    """Khufu: nemes headcloth, gold collar and belt, crook held to the chest."""
    near = arm([(8, 12), (11, 16), (12, 13)], 3, False) | {(12, 12), (13, 12)}
    far = arm([(7, 12), (7, 17), (8, 21)], 2, False)
    crook = stroke([(13, 7), (13, 24)], 1) | {(14, 6), (15, 6), (16, 7), (16, 8)}
    collar = rows_fill({11: (4, 11), 12: (3, 12)})
    belt = rows_fill({21: (3, 12)})
    tab = rows_fill({22: (7, 9), 23: (7, 9), 24: (7, 9), 25: (7, 9), 26: (7, 9)})
    return upright(near, far, head="nemes", extra_front=[(collar, GOLD), (belt, GOLD), (tab, GOLD),
                                                         (crook, GOLD)])


def fan_bearer():
    near = arm([(8, 12), (10, 8), (11, 3)], 3)
    far = arm([(7, 12), (7, 17), (8, 21)], 2, False)
    pole = stroke([(11, -8), (11, 2)], 1)
    fan = rows_fill({-14: (9, 13), -13: (8, 14), -12: (7, 15), -11: (7, 15), -10: (8, 14), -9: (9, 13)})
    return upright(near, far, extra_front=[(pole, WOOD), (fan, ("Z", "z", "M"))], pad=15)


def painter(k):
    """Painting on a wall to the right with a brush."""
    y = 6 if k else 10
    near = arm([(8, 12), (13, 11), (17, y)], 3, False) | {(18, y), (18, y - 1)}
    far = arm([(7, 12), (8, 17), (10, 20)], 2)
    return upright(near, far)


def slave_driver(k):
    """For the myth shot only: a whip raised (k=0) or cracked (k=1)."""
    if k:
        near = arm([(8, 12), (12, 13), (16, 12)], 3)
    else:
        near = arm([(8, 12), (9, 8), (10, 3)], 3)
    far = arm([(7, 12), (7, 17), (8, 21)], 2, False)
    return upright(near, far, head="cloth")


# ---------------------------------------------------------------- props and animals
COW = [
    "......................o....o..",
    ".....................oxo..oxo.",
    "......................oxooxo..",
    "..oooooooooooooooooooowwwwwo..",
    ".owwwwwxxxxxxwwwwwwwwwwwwwwwo.",
    "owwwwwxxcccccxxwwwwwwwwowwwwwo",
    "owwwwwwxcccccxwwwwwwwwwwwwwwwo",
    "oWwwwwwwxcccxwwwwwwwwwwwowccco",
    "oWWwwwwwwwwwwwwwwwwwwwwwwoWcco",
    ".oWWwwwwwwwwwwwwwwwwwwwWWooooo",
    "..oWWWWwwwwwwwwwwwwwWWWWo.....",
    "..oWo.oWo........oWo.oWo......",
    "..oWo.oWo........oWo.oWo......",
    "..oWo.oWo........oWo.oWo......",
    "..oWo.oWo........oWo.oWo......",
    "..ooo.ooo........ooo.ooo......",
]
COW2 = [r for r in COW[:3]] + [
    "..ooooooooooooooooooooowwwwo..",
    ".owwwwwxxxxxxwwwwwwwwwwwwwwwo.",
    "owwwwwxxcccccxxwwwwwwwwwwwwwwo",
    "owwwwwwxcccccxwwwwwwwwwwowwwwo",
    "oWwwwwwwxcccxwwwwwwwwwwwwwwwwo",
    "oWWwwwwwwwwwwwwwwwwwwwwwwowcco",
    ".oWWwwwwwwwwwwwwwwwwwwwWWoWcco",
    "..oWWWWwwwwwwwwwwwwwWWWWo.ooo.",
] + COW[11:]
SHEEP = [
    "...ooooooo.....",
    "..obcbcbcbo....",
    ".obcbcbcbcbooo.",
    "obcbcbcbcbcoo1o",
    "obbbbbbbbbbo23o",
    ".oabbbbbbbaoo2o",
    "..oaaaaaaao.oo.",
    "..o1o.o1o......",
    "..o1o.o1o......",
    "..ooo.ooo......",
]

CAR = [
    "..........ooooooooooo...........",
    ".........ozzzzzzzzzzzo..........",
    "........ozzVVVVozVVVVzzo........",
    ".......ozzVVBBBozVBBBBzzo.......",
    ".....oooozzzzzzzozzzzzzzzoooo...",
    "...oozzzzzzzzzzzozzzzzzzzzzzzoo.",
    "..ozzzzzzzzzzzzzozzzzzzzzzzzzzzo",
    "..oZZZzzzzzzzzzzozzzzzzzzzzzZZZo",
    "..oZZoooZZZZZZZZZZZZZZZZZoooZZZo",
    "...ooooooo.............ooooooo..",
    "....onnno...............onnno...",
    ".....ooo.................ooo....",
]

UFO = [
    "...........ooooooo............",
    ".........ooBBvvvBBoo..........",
    "........oBBvvvvvvvBBo.........",
    ".....ooooooooooooooooooo......",
    "...oonnnnnnnnnnnnnnnnnnnoo....",
    "..oEEEnnnnnnnnnnnnnnnnnnnnno..",
    ".onnfnnnfnnnnfnnnnfnnnnfnnnno.",
    "..ooNNNNNNNNNNNNNNNNNNNNNNoo..",
    "....ooooNNNNNNNNNNNNNNoooo....",
    "........oooooooooooooo........",
]


@lru_cache(maxsize=None)
def sprite(name: str, *args) -> Sprite:
    """Cached sprite by pose name, e.g. sprite('haul', 2)."""
    fn = {
        "haul": hauler, "walk": walker, "carry": carrier, "pour": pourer, "clap": clapper, "point": pointer,
        "lever": lever, "mason": mason, "rower": rower, "baker": baker, "dig": digger, "scribe": scribe, "pharaoh": pharaoh,
        "fan": fan_bearer, "paint": painter, "whip": slave_driver,
    }.get(name)
    if fn is not None:
        return grid(fn(*args))
    if name == "stand":
        return grid(STAND)
    if name == "cow":
        return grid(COW2 if (args and args[0]) else COW, x="w3", w="w2", W="w1", c="n3")
    if name == "sheep":
        return grid(SHEEP)
    if name == "car":
        return grid(CAR, z="z2", Z="z1", V="b3", B="b4", n="m2")
    if name == "ufo":
        return grid(UFO)
    raise KeyError(name)


# ---------------------------------------------------------------- small figures (about 20 px)
SMALL = {
    "walk0": ["..oooo..", ".ohhh4o.", ".oh334o.", "..o23o..", ".o2333o.", "o22334o.", "o2o34o..", ".obbcco.",
              ".oabbco.", "..o2o3o.", ".o2o.o3o", ".o2o.o3o", "o22o.o33o", "oooo.oooo"],
    "walk1": ["..oooo..", ".ohhh4o.", ".oh334o.", "..o23o..", ".o2333o.", ".o2334o.", ".o2o34o.", ".obbcco.",
              ".oabbco.", "..o23o..", "..o23o..", "..o23o..", "..o233o.", "..ooooo."],
    "haul0": ["....oooo..", "...ohhh4o.", "...oh334o.", "..oo223o..", ".o2333o3o.", "o23334oo..", "o2334o....",
              "obbco.....", "oabbco....", ".o23o.....", "o2o.o3o...", "o2o..o3o..", "o2o..o33o.", "ooo..oooo."],
    "haul1": ["....oooo..", "...ohhh4o.", "...oh334o.", "..oo223o..", ".o2333o3o.", "o23334oo..", "o2334o....",
              "obbco.....", "oabbco....", ".o23o.....", ".o2o3o....", ".o2oo3o...", "o22o.o33o.", "oooo.oooo."],
}


@lru_cache(maxsize=None)
def small(name: str) -> Sprite:
    return grid(SMALL[name])
