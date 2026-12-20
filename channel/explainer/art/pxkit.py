"""Hand-made pixel-art toolkit (the v3 look).

Rules this module keeps: 480x270 native pixels, scaled 4x with nearest-neighbour; every colour
comes from one palette of hue-shifted ramps (shadows lean violet, lights lean gold); no blur, glow
or smooth gradients (skies are colour bands with a narrow checkerboard where two bands meet);
everything sits on whole pixels.

Lighting is done the pixel-art way: shadows and cloud shading move a pixel one or more steps
along its own colour ramp (see `shift`), so a shadow on sand is darker sand, not grey.
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

W, H = 480, 270


def hx(s):
    s = s.lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


# ---------------------------------------------------------------- the palette (ramps dark -> light)
RAMPS = {
    "s": ["#1b1532", "#2b1e4a", "#47295f", "#6e3468", "#9b406b", "#c7546a", "#e8735f", "#f69b5e", "#fdc270",
          "#ffe6a3", "#fff8dd"],                                   # sunset sky s0..s9, sA
    "a": ["#1c2a5a", "#23396b", "#2e5394", "#3f73b4", "#5c97cc", "#86bcdf", "#b9dcec", "#e3f1f0"],  # day sky
    "q": ["#07071a", "#0e0f28", "#171b3e", "#222b58", "#344476", "#4e6298"],                     # night
    "d": ["#3a1f35", "#5e2f40", "#8a4447", "#b5604c", "#d68055", "#eda462", "#f8c77a", "#ffe3a6"],  # sand
    "t": ["#3c2a2e", "#5c4038", "#80583e", "#a87a4e", "#c89a62", "#e2bc80", "#f4dca6"],  # day sand
    "l": ["#352237", "#563447", "#7e4d52", "#a86e5f", "#cc9270", "#e8b787", "#f8dcaa", "#fff4d6"],  # limestone
    "c": ["#3a3440", "#5e5664", "#8a8088", "#b4aaa8", "#d8d0c4", "#f0eadc", "#fffcf2"],  # white casing
    "k": ["#2a1520", "#4e2528", "#783b2f", "#a05a3a", "#c77c4b", "#e6a465"],             # skin
    "n": ["#6e5a6e", "#a8949a", "#d8cbc0", "#f4ecdc", "#fffbf0"],                        # linen
    "h": ["#160d16", "#2e1c26"],                                                         # hair
    "w": ["#2e1a1e", "#4c2b25", "#704030", "#965a3c", "#ba7a4e"],                        # wood
    "r": ["#7a5232", "#b4864e", "#e0b874"],                                              # rope
    "g": ["#1a1c24", "#263228", "#3b4a2e", "#5a6a34", "#86883e", "#b4a650"],             # dusk foliage
    "v": ["#1f3326", "#2a4a2a", "#3e6a32", "#5c8a3a", "#86ac48", "#b8cc66"],             # day foliage
    "b": ["#1d2346", "#2b3d68", "#3c6488", "#5c94a8", "#93c8c8", "#e2f6ee"],             # water
    "j": ["#4a1e22", "#7a3226", "#a84c30", "#d0703e"],                                   # clay
    "x": ["#2e1a22", "#5a2a30", "#8a3e3a", "#b45a4a", "#d8846a", "#f0b090"],             # granite
    "y": ["#5a3010", "#a0661a", "#e0a82c", "#fff070"],                                   # gold
    "e": ["#5a1a16", "#9a3022", "#c85030", "#e8804a"],                                   # red ochre
    "p": ["#5e4428", "#9a7c48", "#c8b074", "#ecdca4", "#fff4cc"],                        # papyrus
    "m": ["#22263a", "#454c66", "#737c9a", "#a8b2cc", "#dce4f4", "#ffffff"],             # metal
    "u": ["#1e8a5a", "#4ee08e", "#b8ffd4"],                                              # tractor beam
    "f": ["#7a1e14", "#c8401c", "#f08a24", "#ffd040", "#fff4b0"],                        # fire
    "z": ["#3a0e1a", "#7a1626", "#b82a30", "#e85844", "#ff9a7a"],                        # red (car, stamp)
    "o": ["#1e1220"],                                                                    # outline
}
P = {}
for _r, _cs in RAMPS.items():
    for _i, _c in enumerate(_cs):
        P[f"{_r}{_i}" if not (_r == "s" and _i == 10) else "sA"] = _c
P["o"] = RAMPS["o"][0]
C = {k: np.array(hx(v), np.uint8) for k, v in P.items()}

# palette index tables for ramp steps
_NAMES = list(P.keys())
_PALC = np.array([hx(P[n]) for n in _NAMES], np.uint8)
_KEY = (_PALC[:, 0].astype(np.int64) << 16) | (_PALC[:, 1].astype(np.int64) << 8) | _PALC[:, 2]
_ORDER = np.argsort(_KEY)
_SKEY = _KEY[_ORDER]


def _ramp_of(name):
    if name in ("o",):
        return ["o"]
    if name == "sA":
        return [f"s{i}" for i in range(10)] + ["sA"]
    r = name[0]
    return [f"{r}{i}" if not (r == "s" and i == 10) else "sA" for i in range(len(RAMPS[r]))]


_STEP = {}
for _k in range(-6, 7):
    tbl = np.zeros(len(_NAMES), np.int32)
    for i, n in enumerate(_NAMES):
        rr = _ramp_of(n)
        j = rr.index(n)
        tbl[i] = _NAMES.index(rr[max(0, min(len(rr) - 1, j + _k))])
    _STEP[_k] = tbl


def pal_index(rgb: np.ndarray) -> np.ndarray:
    """Palette index of each pixel (-1 if the colour is not in the palette)."""
    key = (rgb[..., 0].astype(np.int64) << 16) | (rgb[..., 1].astype(np.int64) << 8) | rgb[..., 2]
    pos = np.clip(np.searchsorted(_SKEY, key), 0, len(_SKEY) - 1)
    ok = _SKEY[pos] == key
    return np.where(ok, _ORDER[pos], -1)


def shift(a: np.ndarray, mask: np.ndarray, k) -> None:
    """Move masked pixels k steps along their own colour ramp (k < 0 darker). k may be an int map."""
    if not mask.any():
        return
    sub = a[mask]
    idx = pal_index(sub)
    ks = np.broadcast_to(k, mask.shape)[mask] if np.ndim(k) else np.full(len(sub), k)
    out = sub.copy()
    for kk in np.unique(ks):
        sel = (ks == kk) & (idx >= 0)
        if kk == 0 or not sel.any():
            continue
        out[sel] = _PALC[_STEP[int(max(-6, min(6, kk)))][idx[sel]]]
    a[mask] = out


def col(c):
    return C[c] if isinstance(c, str) else np.asarray(c, np.uint8)


# ---------------------------------------------------------------- canvas
def checker(h, w, ox=0, oy=0):
    return (np.add.outer(np.arange(h) + oy, np.arange(w) + ox) % 2) == 0


class Canvas:
    """RGB + coverage mask, any size."""

    def __init__(self, w=W, h=H, fill=None):
        self.w, self.h = w, h
        self.a = np.zeros((h, w, 3), np.uint8)
        self.m = np.zeros((h, w), bool)
        if fill is not None:
            self.a[:] = col(fill)
            self.m[:] = True

    def copy(self):
        c = Canvas.__new__(Canvas)
        c.w, c.h, c.a, c.m = self.w, self.h, self.a.copy(), self.m.copy()
        return c

    def px(self, x, y, c):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y, x] = col(c)
            self.m[y, x] = True

    def hline(self, x0, x1, y, c):
        y = int(y)
        if not 0 <= y < self.h:
            return
        x0, x1 = max(0, int(x0)), min(self.w - 1, int(x1))
        if x1 >= x0:
            self.a[y, x0:x1 + 1] = col(c)
            self.m[y, x0:x1 + 1] = True

    def vline(self, x, y0, y1, c):
        x = int(x)
        if not 0 <= x < self.w:
            return
        y0, y1 = max(0, int(y0)), min(self.h - 1, int(y1))
        if y1 >= y0:
            self.a[y0:y1 + 1, x] = col(c)
            self.m[y0:y1 + 1, x] = True

    def rect(self, x0, y0, x1, y1, c):
        """Filled, x1/y1 exclusive."""
        x0, y0 = max(0, int(x0)), max(0, int(y0))
        x1, y1 = min(self.w, int(x1)), min(self.h, int(y1))
        if x1 > x0 and y1 > y0:
            self.a[y0:y1, x0:x1] = col(c)
            self.m[y0:y1, x0:x1] = True

    def line(self, x0, y0, x1, y1, c):
        n = int(max(abs(x1 - x0), abs(y1 - y0), 1))
        for k in range(n + 1):
            self.px(round(x0 + (x1 - x0) * k / n), round(y0 + (y1 - y0) * k / n), c)

    def fill(self, mask, c):
        self.a[mask] = col(c) if np.ndim(c) < 3 else c[mask]
        self.m[mask] = True

    def sprite(self, spr, x, y, flip=False):
        """Blit a sprite (Sprite or RGBA array) with its top-left at (x, y)."""
        a = spr.flipped if (flip and isinstance(spr, Sprite)) else (spr.a if isinstance(spr, Sprite) else spr)
        if flip and not isinstance(spr, Sprite):
            a = a[:, ::-1]
        x, y = int(x), int(y)
        h, w = a.shape[:2]
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        sub = a[y0 - y:y1 - y, x0 - x:x1 - x]
        m = sub[..., 3] > 0
        self.a[y0:y1, x0:x1][m] = sub[..., :3][m]
        self.m[y0:y1, x0:x1][m] = True

    def paste(self, L: "Canvas", ox=0, oy=0):
        """Draw layer L so that L's pixel (ox, oy) lands at this canvas's (0, 0)."""
        ox, oy = int(ox), int(oy)
        x0, x1 = max(0, ox), min(L.w, ox + self.w)
        y0, y1 = max(0, oy), min(L.h, oy + self.h)
        if x1 <= x0 or y1 <= y0:
            return
        sub, m = L.a[y0:y1, x0:x1], L.m[y0:y1, x0:x1]
        dst = self.a[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
        dst[m] = sub[m]
        self.m[y0 - oy:y1 - oy, x0 - ox:x1 - ox] |= m

    def darken(self, mask, steps=1):
        shift(self.a, mask & self.m, -steps)


def banded(v, names, lo=0.42, hi=0.58, ox=0, oy=0):
    """Value field 0..1 -> colour bands, with a checkerboard only near each boundary."""
    n = len(names)
    f = np.clip(v, 0, 0.9999) * n
    i = np.floor(f).astype(int)
    fr = f - i
    ck = checker(*v.shape, ox, oy)
    i2 = np.clip(i + 1, 0, n - 1)
    idx = np.where(((fr > lo) & ck) | (fr > hi), i2, i)
    cols = np.array([C[c] for c in names], np.uint8)
    return cols[idx]


# ---------------------------------------------------------------- sprites
class Sprite:
    def __init__(self, a: np.ndarray):
        self.a = a
        self.h, self.w = a.shape[:2]
        self.flipped = a[:, ::-1].copy()


# character -> palette name, for text-grid sprites
KEY = {'o': 'o', 'h': 'h0', 'H': 'h1', '0': 'k0', '1': 'k1', '2': 'k2', '3': 'k3', '4': 'k4', '5': 'k5',
       'q': 'n0', 'a': 'n1', 'b': 'n2', 'c': 'n3', 'C': 'n4', 'r': 'r1', 'R': 'r0', 'y': 'r2',
       'j': 'j1', 'J': 'j0', 'm': 'j2', 'M': 'j3', 'w': 'w2', 'W': 'w1', 'x': 'w3', 'X': 'w4', 'B': 'b4',
       'v': 'b5', 'V': 'b3', 'g': 'y2', 'G': 'y1', 'Y': 'y3', 'u': 'b2', 'U': 'b1', 'z': 'e1', 'Z': 'e0',
       'l': 'l3', 'L': 'l1', 'k': 'l5', 'K': 'l6', 'p': 'p2', 'P': 'p1', 'i': 'p3', 'f': 'f2', 'F': 'f3',
       't': 'd2', 'T': 'd4', 's': 'g2', 'S': 'g3', 'e': 'o', 'n': 'm2', 'N': 'm1', 'E': 'm4',
       'A': 'm0', '9': 'm3', 'd': 'b0', '6': 'z0', '7': 'z1', '8': 'z2', 'D': 'q2', 'I': 'q3'}


@lru_cache(maxsize=None)
def _grid(rows: tuple, extra: tuple = ()) -> Sprite:
    key = dict(KEY)
    key.update(dict(extra))
    h = len(rows)
    w = max(len(r) for r in rows)
    a = np.zeros((h, w, 4), np.uint8)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch in ". ":
                continue
            a[y, x, :3] = C[key[ch]]
            a[y, x, 3] = 255
    return Sprite(a)


def grid(rows, **extra) -> Sprite:
    """Text grid -> Sprite. Each character is one pixel ('.' transparent)."""
    return _grid(tuple(rows), tuple(sorted(extra.items())))


def recolor(spr: Sprite, mapping: dict) -> Sprite:
    a = spr.a.copy()
    for src, dst in mapping.items():
        m = np.all(a[..., :3] == C[src], axis=-1) & (a[..., 3] > 0)
        a[m, :3] = C[dst]
    return Sprite(a)


# ---------------------------------------------------------------- light and shade
def cast_shadow(F: Canvas, spr, x, y, gy, k=0.9, s=0.2, steps=2, flip=False):
    """Long low-sun shadow: every pixel of the sprite projected onto the ground line gy."""
    a = spr.flipped if (flip and isinstance(spr, Sprite)) else (spr.a if isinstance(spr, Sprite) else spr)
    ys, xs = np.nonzero(a[..., 3])
    if len(ys) == 0:
        return
    hgt = gy - (y + ys)
    sx = (x + xs - hgt * k).astype(int)
    sy = (gy + hgt * s).astype(int)
    m = np.zeros((F.h, F.w), bool)
    for dx, dy in ((0, 0), (-1, 0), (0, 1)):
        xx, yy = sx + dx, sy + dy
        ok = (xx >= 0) & (xx < F.w) & (yy >= 0) & (yy < F.h) & (yy >= gy - 1)
        m[yy[ok], xx[ok]] = True
    F.darken(m, steps)


def shadow_box(F: Canvas, x0, y0, x1, gy, k=0.9, s=0.2, steps=2):
    """Shadow of a box-shaped thing standing on gy (x0..x1, top at y0)."""
    a = np.zeros((gy - y0 + 1, x1 - x0, 4), np.uint8)
    a[..., 3] = 255
    cast_shadow(F, a, x0, y0, gy, k, s, steps)


def ellipse_mask(w, h, cx, cy, rx, ry):
    ys, xs = np.ogrid[0:h, 0:w]
    return ((xs - cx) / max(rx, 0.5)) ** 2 + ((ys - cy) / max(ry, 0.5)) ** 2 <= 1


def poly_mask(w, h, pts):
    from PIL import Image, ImageDraw
    im = Image.new("L", (w, h), 0)
    ImageDraw.Draw(im).polygon([(float(x), float(y)) for x, y in pts], fill=255)
    return np.asarray(im) > 0


# ---------------------------------------------------------------- skies
SKY_KINDS = {
    "sunset": ["s1", "s2", "s3", "s4", "s5", "s6", "s7", "s8", "s9"],
    "day": ["a1", "a2", "a3", "a4", "a5", "a6"],
    "night": ["q0", "q1", "q2", "q3", "q4"],
    "dawn": ["q2", "q3", "s3", "s4", "s5", "s6", "s7", "s8"],
}


def sky(kind="sunset", w=W, h=H, horizon=186, sun=(380, 124), glow=1.0, sun_r=19):
    """Banded sky. The sun glow is concentric bands of the same ramp."""
    L = Canvas(w, h)
    names = SKY_KINDS[kind]
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    v = np.clip(ys / horizon, 0, 1.3) ** 1.3 * 0.72
    if sun is not None and glow > 0:
        d = np.sqrt((xs - sun[0]) ** 2 + ((ys - sun[1]) * 1.35) ** 2)
        v = v + glow * (0.34 * np.exp(-(d / 70) ** 2) + 0.16 * np.exp(-d / 200))
    if kind == "day":
        v = np.clip(ys / horizon, 0, 1.3) ** 1.1 * 0.95
    L.a[:] = banded(v / 1.02, names)
    L.m[:] = True
    if sun is not None and sun_r > 0:
        sun_disc(L, sun[0], sun[1], sun_r, kind)
    return L


def sun_disc(L: Canvas, cx, cy, r, kind="sunset"):
    ys, xs = np.mgrid[0:L.h, 0:L.w]
    d2 = (xs - cx) ** 2 + (ys - cy) ** 2
    ring = (d2 <= r * r) & (checker(L.h, L.w) | (d2 <= (r - 2) ** 2))
    L.fill(ring, "s9" if kind != "day" else "a7")
    L.fill(d2 <= (r - 4) ** 2, "sA" if kind != "day" else "n4")


def moon(L: Canvas, cx, cy, r):
    ys, xs = np.mgrid[0:L.h, 0:L.w]
    d2 = (xs - cx) ** 2 + (ys - cy) ** 2
    L.fill(d2 <= r * r, "m4")
    L.fill((d2 <= r * r) & ((xs - cx + r * 0.45) ** 2 + (ys - cy + r * 0.2) ** 2 <= (r * 0.95) ** 2), "m3")
    for ox, oy, rr in ((-3, -2, 2), (3, 3, 1.5), (-1, 4, 1)):
        L.fill((xs - cx - ox) ** 2 + (ys - cy - oy) ** 2 <= rr * rr, "m2")


def stars(L: Canvas, rng, n, t=0.0, y1=170):
    """Twinkling stars: each blinks on its own phase."""
    for i in range(n):
        x = int(rng.integers(0, L.w))
        y = int(rng.integers(0, y1))
        ph = rng.random() * 6.28
        b = math.sin(t * (1.5 + (i % 5) * 0.4) + ph)
        if b > -0.6:
            L.px(x, y, "m5" if b > 0.6 else "m3")
            if b > 0.9 and i % 4 == 0:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    L.px(x + dx, y + dy, "q4")


class Clouds:
    """Cloud bars stored as a ramp-shift map over a strip wider than the screen; drift is a slice."""

    def __init__(self, specs, w=W * 2, h=H, near_y=None):
        self.w = w
        self.k = np.zeros((h, w), np.int8)
        for cx, cy, bars, near in specs:
            for dx0, dx1, dy, th in bars:
                x0, x1, y = cx + dx0, cx + dx1, cy + dy
                for k in range(th):
                    cut = (2 if k in (0, th - 1) else 0) + (1 if k in (1, th - 2) else 0)
                    xa, xb = int(x0 + cut), int(x1 - cut)
                    yy = y + k
                    if not 0 <= yy < h or xb < xa:
                        continue
                    xa, xb = max(0, xa), min(w - 1, xb)
                    if k == th - 1:
                        self.k[yy, xa:xb + 1] = 3 if near else 2
                    elif k == th - 2:
                        cks = ((np.arange(xa, xb + 1) + yy) % 2 == 0)
                        self.k[yy, xa:xb + 1] = np.where(cks, 1, -1)
                    elif k == 0:
                        self.k[yy, xa:xb + 1] = -2
                    else:
                        self.k[yy, xa:xb + 1] = -1

    def draw(self, F: Canvas, drift):
        d = int(drift) % self.w
        win = np.roll(self.k, -d, axis=1)[:, :F.w]
        m = win != 0
        shift(F.a, m, win.astype(np.int32))


def cloud_specs(rng, n, w, y0, y1, near_below=130):
    out = []
    for _ in range(n):
        cx = int(rng.integers(-40, w))
        cy = int(rng.integers(y0, y1))
        L = int(rng.integers(50, 150))
        bars = [(int(L * 0.2), int(L * 0.6), -6, 4), (0, L, -2, 5), (int(L * 0.25), int(L * 1.15), 3, 4)]
        if rng.random() < 0.5:
            bars = bars[1:]
        out.append((cx, cy, bars, cy > near_below))
    return out


BIRD = [["o.o", ".o."], ["...", "ooo"], [".o.", "o.o"]]


def birds(F: Canvas, t, flock, c="s1"):
    """flock: [(x0, y0, speed)]"""
    for i, (x0, y0, sp) in enumerate(flock):
        x = int(x0 + sp * t)
        y = int(y0 + 2 * math.sin(t * 1.3 + i))
        fr = BIRD[(int(t * 6) + i) % 3]
        for yy, row in enumerate(fr):
            for xx, ch in enumerate(row):
                if ch == "o":
                    F.px(x + xx, y + yy, c)


# ---------------------------------------------------------------- land
def plateau(L: Canvas, base, height, c_body, c_rim, seed=0, bumps=()):
    for x in range(L.w):
        t = base - height * (0.5 + 0.3 * math.sin(x * 0.03 + seed) + 0.2 * math.sin(x * 0.11 + 1 + seed))
        for bx0, bx1, bh in bumps:
            if bx0 < x < bx1:
                t -= bh * min(1, (x - bx0) / 8, (bx1 - x) / 8)
        t = int(t)
        L.rect(x, t, x + 1, base, c_body)
        L.px(x, t, c_rim)


PALM_FAR = ["..gg.g.gg..", ".ggggggggg.", "ggg.ggg.ggg", "g...ttt...g", ".....t.....", ".....t.....",
            "....t......", "....t......", "....t......"]


def far_palms(L: Canvas, xs, base, c_leaf="g1", c_trunk="w0", rng=None):
    for px0 in xs:
        sc = 0 if rng is None else int(rng.integers(0, 2))
        for y, row in enumerate(PALM_FAR):
            for x, ch in enumerate(row):
                if ch != ".":
                    L.px(px0 + x, base - 9 + y - sc, c_leaf if ch == "g" else c_trunk)


PALM_NEAR = [
    "...........SS.......SS..........",
    ".........SSsS.....SSsSS.........",
    "...SSS..SSs.SS...SSs..SSS...SS..",
    ".SSssSSSSs...S..SSs.....SSSsSSS.",
    "SSs...SSsSSSSSSSSSSSSSssSSs..sSS",
    "Ss..SSSssSSSsSSSSsSSSSSsssSSS..s",
    "s..SSs..SSsSS.xwxSSsSS.SSs..SS..",
    "..SSs..SSs.SS.wxwSS.sSS..SSs.SS.",
    ".SSs..SSs...S.xwx.S..sSS...SS.s.",
    ".Ss..SSs....s.wxw.s...SSs...S...",
    ".s..SS......s.xwx.....s.SS..s...",
    "...SS...........wx........SS....",
    "..SS............xw.........S....",
    "..S.............wx..............",
    "................xw..............",
    "...............wx...............",
    "...............xw...............",
    "...............wx...............",
    "...............xw...............",
    "..............wx................",
    "..............xw................",
    "..............wx................",
    "..............xw................",
    ".............wwxw...............",
]


def palm_near(L: Canvas, x, base, flip=False, day=False):
    spr = grid(PALM_NEAR, S="v3" if day else "g3", s="v2" if day else "g2")
    L.sprite(spr, x - 16, base - spr.h + 1, flip)


def sand(w, h=H, horizon=186, rng=None, ramp="d", bands=None, track=None, ripples=240, stones=60):
    """Desert floor below the horizon: bands lighter toward the horizon, ripples, pebbles."""
    rng = rng or np.random.default_rng(1)
    L = Canvas(w, h)
    names = bands or ([f"{ramp}2", f"{ramp}3", f"{ramp}4", f"{ramp}5", f"{ramp}6"])
    ys = np.arange(h, dtype=np.float32)[:, None] * np.ones((1, w), np.float32)
    gv = np.clip((ys - horizon) / max(1, h - horizon), 0, 1)
    g = banded(1 - gv ** 0.8, names, 0.45, 0.55)
    gm = ys >= horizon
    L.a[gm] = g[gm]
    L.m[gm] = True
    if track:
        ty0, ty1 = track
        L.rect(0, ty0, w, ty1 + 1, f"{ramp}4")
        L.hline(0, w - 1, ty0, f"{ramp}3")
        L.hline(0, w - 1, ty1, f"{ramp}3")
        for x in range(0, w, 5):
            L.px(x, ty0 + 4 + (x // 5) % 2 * 2, f"{ramp}3")
    for _ in range(int(ripples * w / W)):
        x = int(rng.integers(0, w))
        y = int(rng.integers(horizon + 4, h))
        if track and track[0] - 3 < y < track[1] + 3:
            continue
        ln = int(2 + (y - horizon) / 14 + rng.integers(0, 4))
        dark = f"{ramp}3" if y < horizon + 34 else f"{ramp}2"
        lit = f"{ramp}6" if y < horizon + 34 else f"{ramp}5"
        L.hline(x, x + ln, y, dark)
        L.hline(x + 1, x + ln - 1, y - 1, lit)
    for _ in range(int(stones * w / W)):
        x = int(rng.integers(0, w))
        y = int(rng.integers(horizon + 6, h))
        if track and track[0] - 3 < y < track[1] + 3:
            continue
        s = 1 if y < horizon + 30 else 2
        L.darken(_hmask(L, x - s * 2, x, y + 1), 1)
        L.rect(x, y - s, x + s + 1, y + 1, "l3")
        L.px(x + s, y - s, "l6")
    return L


def _hmask(L, x0, x1, y):
    m = np.zeros((L.h, L.w), bool)
    if 0 <= y < L.h:
        m[y, max(0, x0):max(0, min(L.w, x1 + 1))] = True
    return m


def dune_shade(L: Canvas, specs):
    """Soft darker swaths on the ground: (cx, cy, rx, ry). Edges are checkerboarded."""
    for cx, cy, rx, ry in specs:
        ys, xs = np.ogrid[0:L.h, 0:L.w]
        e = ((xs - cx) / rx) ** 2 + ((ys - cy) / ry) ** 2
        m = (e <= 1) & ((e <= 0.75) | checker(L.h, L.w))
        L.darken(m & L.m, 1)


ROCK = ["......oooo..........", "....oo0001oo........", "...o000001111o......", "..o0000011111oo.....",
        ".o000000011111o.oo..", "o00000000011111o10o.", "o000000000011110001o", "oooooooooooooooooooo"]


def rocks(L: Canvas, spots, dark="d0", mid="d1"):
    spr = grid(ROCK, **{"0": dark, "1": mid, "o": dark})
    for x, y in spots:
        L.sprite(spr, x, y)


def river(L: Canvas, y0, y1, kind="sunset", x0=0, x1=None):
    x1 = L.w if x1 is None else x1
    names = {"sunset": ["b2", "b1"], "day": ["b3", "b2"], "night": ["b1", "b0"]}[kind]
    v = np.linspace(0, 1, y1 - y0)[:, None] * np.ones((1, x1 - x0))
    L.a[y0:y1, x0:x1] = banded(v, names, 0.4, 0.6)
    L.m[y0:y1, x0:x1] = True


def glints(F: Canvas, t, y0, y1, x0=0, x1=W, seed=0, c="b4", density=0.02):
    rng = np.random.default_rng(seed + int(t * 4))
    n = int((x1 - x0) * (y1 - y0) * density)
    for _ in range(n):
        x = int(rng.integers(x0, x1))
        y = int(rng.integers(y0, y1))
        ln = int(rng.integers(1, 4))
        F.hline(x, x + ln, y, c)


# ---------------------------------------------------------------- stone and wood
def pyramid_core(L: Canvas, cx, base, half, courses_done, ch=3, ridge_dx=18, total=None,
                 lit=("l4", "l5"), sh=("l1", "l2"), joint=("l3", "l0"), stagger=9):
    """A stepped pyramid core seen from the front-left: shadowed left face, sunlit right face,
    block joints staggered course by course. Returns the y of the current top."""
    slope = 1.05 * ch
    for i in range(courses_done):
        y1 = base - i * ch
        hw = half - i * slope
        if hw <= 1:
            break
        x0, x1 = int(cx - hw), int(cx + hw)
        rx = int(cx + ridge_dx - i * 0.6)
        for yy in range(y1 - ch, y1):
            top = yy == y1 - ch
            L.hline(x0, rx - 1, yy, sh[1] if top else sh[0])
            L.hline(rx, x1 - 1, yy, lit[1] if top else lit[0])
        off = (i * 5) % stagger
        for x in range(x0 + off, x1, stagger + (i % 3)):
            c = joint[0] if x >= rx else joint[1]
            L.vline(x, y1 - 2, y1 - 1, c)
        L.px(x0, y1 - 1, joint[1])
    return base - courses_done * ch


def pyramid_smooth(L: Canvas, cx, base, half, height, ridge_dx=None, lit=("c4", "c5", "c6"),
                   sh=("c1", "c2", "c3"), cap=True, lines=True):
    """The finished pyramid in its white casing: two smooth faces, a fine course texture,
    a bright ridge, and a gilded capstone."""
    apex = (cx, base - height)
    rdx = half * 0.16 if ridge_dx is None else ridge_dx
    ridge_base = (cx + rdx, base)
    left = poly_mask(L.w, L.h, [apex, (cx - half, base), ridge_base])
    right = poly_mask(L.w, L.h, [apex, ridge_base, (cx + half, base)])
    ys = np.arange(L.h)[:, None] * np.ones((1, L.w))
    v = np.clip((ys - apex[1]) / max(1, height), 0, 1)
    L.fill(left, banded(1 - v * 0.9, list(sh), 0.45, 0.55))
    L.fill(right, banded(1 - v * 0.7, list(lit), 0.45, 0.55))
    if lines:
        for y in range(int(apex[1]) + 6, base, 6):
            m = np.zeros((L.h, L.w), bool)
            m[y] = True
            L.darken(m & (left | right) & checker(L.h, L.w), 1)
    L.line(apex[0], apex[1], ridge_base[0], ridge_base[1], lit[2])
    if cap:
        cw = max(2, int(half * 0.06))
        L.fill(poly_mask(L.w, L.h, [apex, (apex[0] - cw, apex[1] + cw * 1.3), (apex[0] + cw * 0.5, apex[1] + cw * 1.3)]),
               "y2")
        L.px(apex[0], apex[1], "y3")
    return left | right


def far_pyramid(L: Canvas, cx, base, half, height, lit, sh, rim=None):
    apex = (cx, base - height)
    L.fill(poly_mask(L.w, L.h, [apex, (cx - half, base), (cx + half * 0.2, base)]), sh)
    L.fill(poly_mask(L.w, L.h, [apex, (cx + half * 0.2, base), (cx + half, base)]), lit)
    if rim:
        L.line(apex[0], apex[1], cx + half * 0.2, base, rim)


def block_sprite(w, h, dep, stone="l", ropes=True, seed=3, marks=14):
    """A dressed stone block: front face, lit top, lit right side, chisel marks, lashing ropes."""
    L = Canvas(w + dep + 1, h + dep + 1)
    r = RAMPS[stone]
    n = len(r)
    base, top, side, edge_d, edge_l = (f"{stone}{min(n - 1, 3)}", f"{stone}{min(n - 1, 5)}",
                                       f"{stone}{min(n - 1, 4)}", f"{stone}{min(n - 1, 1)}",
                                       f"{stone}{min(n - 1, 6)}")
    y0 = dep
    L.rect(0, y0, w, y0 + h, base)
    for k in range(dep):
        L.hline(k + 1, w + k, y0 - k - 1, top if k else edge_l)
        L.vline(w + k, y0 - k, y0 + h - k - 1, side)
    L.hline(0, w - 1, y0, top)
    L.vline(0, y0, y0 + h - 1, f"{stone}2")
    L.hline(0, w - 1, y0 + h - 1, edge_d)
    rng = np.random.default_rng(seed)
    for _ in range(marks):
        x = int(rng.integers(2, max(3, w - 3)))
        y = int(rng.integers(y0 + 2, max(y0 + 3, y0 + h - 3)))
        L.hline(x, x + int(rng.integers(1, 4)), y, f"{stone}2" if rng.random() < 0.6 else side)
    if ropes:
        for fx in (0.25, 0.75):
            x = int(w * fx)
            for y in range(y0, y0 + h):
                L.px(x, y, "r0" if y % 3 == 0 else "r1")
                L.px(x + 1, y, "r2" if y % 3 == 1 else "r1")
    a = np.zeros((L.h, L.w, 4), np.uint8)
    a[..., :3] = L.a
    a[..., 3] = L.m * 255
    return Sprite(a)


def sledge(F: Canvas, x, gy, w):
    """Wooden sledge with an upturned runner, its top at gy - 5."""
    sy = gy - 5
    F.hline(x - 4, x + w + 9, sy, "w3")
    F.rect(x - 4, sy + 1, x + w + 10, gy - 1, "w2")
    F.hline(x - 4, x + w + 9, gy - 1, "w1")
    for k in range(6):
        F.px(x + w + 10 + k, sy - k, "w3")
        F.px(x + w + 10 + k, sy - k + 1, "w2")
        F.px(x + w + 10 + k, sy - k + 2, "w1")
    for xx in range(x, x + w, 9):
        F.rect(xx, sy - 2, xx + 3, sy + 1, "w3")
    return sy


def rope(F: Canvas, pts, sag=1.0, t=0):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = int(max(abs(x1 - x0), abs(y1 - y0), 1))
        for k in range(n + 1):
            u = k / n
            x = x0 + (x1 - x0) * u
            y = y0 + (y1 - y0) * u + sag * math.sin(math.pi * u)
            F.px(x, y, "r1")
            F.px(x, y + 1, "r0")
            if (k + int(x0)) % 3 == 0:
                F.px(x, y, "r2")


def water_stream(F: Canvas, sx, sy, tx, ty, t, seed=0):
    for k in range(40):
        u = k / 39
        x = sx + (tx - sx) * u
        y = sy + (ty - sy) * u ** 1.6
        F.px(x, y, "b4")
        if (k + int(t * 20)) % 5 == 0:
            F.px(x + 1, y, "b5")
    rng = np.random.default_rng(seed + int(t * 30))
    for _ in range(6):
        F.px(tx + int(rng.integers(-6, 7)), ty - int(rng.integers(0, 5)), "b5" if rng.random() < 0.5 else "b4")


def dust(F: Canvas, x, y, age, n=3, c=("d6", "d5")):
    for j in range(n):
        F.px(x - j * 2 - int(age * 14), y - j % 2 - int(age * 8), c[0] if age < 0.15 else c[1])


def puff(F: Canvas, x, y, age, life=0.8, c=("d7", "d6", "d5"), size=3):
    """A small dust cloud that grows and thins out."""
    if not 0 <= age < life:
        return
    u = age / life
    r = 1 + size * u
    ci = c[min(len(c) - 1, int(u * len(c)))]
    for dy in range(-int(r), int(r) + 1):
        for dx in range(-int(r * 1.5), int(r * 1.5) + 1):
            if (dx / (r * 1.5)) ** 2 + (dy / r) ** 2 <= 1 and ((dx + dy + int(age * 10)) % 2 == 0 or u < 0.4):
                F.px(x + dx, y + dy - u * 4, ci)


def smoke(F: Canvas, x, y, t, n=6, c=("n2", "n1", "n0")):
    for i in range(n):
        u = ((t * 0.35 + i / n) % 1.0)
        yy = y - u * 30
        xx = x + math.sin(u * 5 + i) * 3 + u * 8
        r = 1 + u * 3
        ci = c[min(len(c) - 1, int(u * len(c)))]
        for dy in range(-int(r), int(r) + 1):
            for dx in range(-int(r), int(r) + 1):
                if dx * dx + dy * dy <= r * r and (u < 0.6 or (dx + dy) % 2 == 0):
                    F.px(xx + dx, yy + dy, ci)


def flame(F: Canvas, x, y, t, size=1.0):
    fr = int(t * 10) % 3
    shapes = [["..f..", ".fFf.", "fFYFf", ".fFf.", "..o.."], [".f...", "..fF.", ".fYFf", ".fFf.", "..o.."],
              ["...f.", ".fF..", "fFYf.", ".fFf.", "..o.."]]
    spr = grid(shapes[fr], f="f2", F="f3", Y="f4", o="w1")
    F.sprite(spr, x - 2, y - 4)


MICRO = [".h.", ".3.", "333", ".b.", "3.3"]
MICRO2 = [".h.", ".3.", "333", ".b.", ".3."]


def micro(F: Canvas, x, y, f=0, flip=False, skin="3"):
    """A 3x5 distant worker; feet at y."""
    rows = MICRO if f % 2 == 0 else MICRO2
    F.sprite(grid(rows), x, y - 5, flip)


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def ease_out(u):
    u = min(1.0, max(0.0, u))
    return 1 - (1 - u) ** 3


def clamp01(u):
    return min(1.0, max(0.0, u))
