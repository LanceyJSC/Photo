"""Pixel-art drawing core: palette, layers, primitives, sprites.

Everything is drawn at 480x270 (the "native" grid) and scaled up with nearest-neighbour, so every
shape stays crisp pixel art. Layers are numpy arrays with a coverage mask, so they can be stacked
with parallax.
"""
from __future__ import annotations

import math

import numpy as np

W, H = 480, 270
UP = 4            # native -> 1920x1080
ANIM = 12         # poses step at 12 per second, like hand-made pixel art


def hx(s: str) -> np.ndarray:
    s = s.lstrip("#")
    return np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], np.uint8)


C = {k: hx(v) for k, v in {
    # skies
    "sky0": "#1d1a3a", "sky1": "#33275a", "sky2": "#5e3570", "sky3": "#9c4a72", "sky4": "#d9696a",
    "sky5": "#f39a62", "sky6": "#fcd08a",
    "day0": "#2b5aa6", "day1": "#3f78c4", "day2": "#64a0da", "day3": "#9cc8ea", "day4": "#d6ecf2",
    "night0": "#08081a", "night1": "#121634", "night2": "#1e2550", "night3": "#33386a",
    "dawn0": "#1e2450", "dawn1": "#3a3c78", "dawn2": "#8a5a8a", "dawn3": "#e08a78", "dawn4": "#ffd29a",
    "sun": "#fff6d0", "glow1": "#ffe2a0", "glow2": "#fbbf7a", "moon": "#e8ecf8", "moon_dk": "#a8b0cc",
    "cloud": "#e98a72", "cloud_hi": "#f7b48a", "cloud_lo": "#b8566c",
    "dcloud": "#f4f8fc", "dcloud_hi": "#ffffff", "dcloud_lo": "#bcd2e6",
    # far land
    "farlit": "#e3a273", "farsh": "#9a5a63", "farlit2": "#d68f72", "farsh2": "#8e5266", "ridge": "#f6c890",
    "dfarlit": "#e6c894", "dfarsh": "#b09078", "dfarlit2": "#d8bc90", "dfarsh2": "#a48a78",
    "dune": "#c97f5e", "dune_hi": "#e09a6b", "ddune": "#e0b07a", "ddune_hi": "#f0c88c",
    "field": "#5a7a3e", "field2": "#3f5a34", "field_hi": "#7fa050",
    "water": "#6fa8c8", "water_hi": "#d8f0ff", "water_dk": "#3f7898", "water_deep": "#2c5a7a",
    # ground
    "sand0": "#e8b276", "sand1": "#d99c5e", "sand2": "#c0844c", "sand3": "#a06a40",
    "sand_hi": "#f4cb90", "sand_lo": "#8f5a36",
    "rock0": "#e6cc98", "rock1": "#d2b07a", "rock2": "#b48e5e", "rock3": "#8e6a44", "rock4": "#664a30",
    "alab0": "#f6f0e2", "alab1": "#e4dac4", "alab2": "#c8bca4", "alab3": "#a09480",
    # stone
    "lime0": "#f4e6c0", "lime1": "#e2c995", "lime2": "#cfb07a", "lime3": "#b39260", "lime4": "#8e7048",
    "mortar": "#6e5236",
    "warm_lit": "#f4c890", "warm_sh": "#a86e6a", "warm_edge": "#7a4a52", "warm_hi": "#fff0c8",
    "case0": "#fbf4e4", "case1": "#eadcc0", "case2": "#cbb89a", "case3": "#a8957a",
    "gran0": "#c87a6a", "gran1": "#a85a50", "gran2": "#80403c", "gran3": "#5a2a2a",
    "brick": "#9a6444", "brick2": "#86543a", "brick_hi": "#c08458", "brick_lo": "#6a4030",
    "mud": "#b88458", "mud_hi": "#d4a070", "mud_lo": "#8a5c3c", "mud_dk": "#5e3c26",
    # people
    "skin": "#a5643d", "skin_dk": "#7a4528", "hair": "#21140f", "kilt": "#f2ead8", "kilt_dk": "#c9bfa8",
    "outline": "#2a1810",
    "rope": "#d0a868", "rope_dk": "#8a6a3a", "wood": "#7a4a2a", "wood_dk": "#4e2e1a", "wood_hi": "#a06a3a",
    "copper": "#d08a4a", "copper_hi": "#f0b878",
    "jar": "#c06a3e", "jar_dk": "#7e3e26", "drop": "#8fd3ef", "drop_hi": "#e8f8ff",
    # plants and things
    "trunk": "#6b4a30", "trunk_dk": "#4a3020", "trunk_hi": "#8c6440",
    "leaf": "#5c8f45", "leaf_dk": "#2f5530", "leaf_hi": "#8cbf5a", "date": "#c0602a",
    "stone": "#6a4030", "stone_hi": "#8a5638", "stone_dk": "#3e2418",
    "bird": "#2a1a2a", "dust": "#f6dcae", "dust2": "#e2b880", "spark": "#fff0a0",
    "basket": "#c8964e", "basket_dk": "#8a6030",
    "smoke": "#cfc4bc", "smoke2": "#a89c96", "fire": "#ff9a3a", "fire_hi": "#ffe070",
    "cow": "#8a5a3a", "cow_hi": "#b07a50", "cow_dk": "#5a3a24", "sheep": "#ece4d4", "sheep_dk": "#b8ac98",
    "bread": "#d49a5a", "bread_dk": "#9a6a3a",
    "papyrus0": "#efe0b0", "papyrus1": "#dcc88e", "papyrus2": "#b8a06a", "ink": "#2a1e16", "ochre": "#b8402a",
    "plaster0": "#e8dcc0", "plaster1": "#d6c6a4", "plaster2": "#b8a684",
    "paint_red": "#a84a2e", "paint_yel": "#d8a840", "paint_blk": "#2a2020", "paint_wht": "#f4eedc",
    "paint_blu": "#4a7a9a", "paint_grn": "#5a8a5a",
    "metal": "#a8b0c0", "metal_hi": "#e8eef8", "metal_dk": "#5a6072", "beam": "#b8f0ff", "ufo_light": "#7cff9a",
    "car": "#c84a4a", "car_hi": "#f07a6a", "car_dk": "#8a2a2a", "glass": "#a8d8f0", "tyre": "#2a2a30",
    "map0": "#e8c890", "map1": "#d8b47c", "map2": "#c49c66",
    "red": "#e0503c", "red_dk": "#9a2a22", "green": "#6ac46a",
    # ui
    "cap": "#140c18", "white": "#fff4e0", "accent": "#ffcc4d", "accent_dk": "#c08a1a", "ui": "#241a2e",
    "ui_hi": "#3e3050", "dim": "#a89cb8", "black": "#000000",
}.items()}

BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16


def bayer_grid(h: int, w: int) -> np.ndarray:
    return BAYER[np.arange(h)[:, None] % 4, np.arange(w)[None, :] % 4]


BY = bayer_grid(H, W)


def ease(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def ease_out(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return 1 - (1 - u) ** 3


def ease_back(u: float) -> float:
    """Overshoots a little, then settles: for things that pop in."""
    u = min(1.0, max(0.0, u))
    c = 1.7
    return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2


def clamp01(u: float) -> float:
    return min(1.0, max(0.0, u))


def col(c):
    return C[c] if isinstance(c, str) else np.asarray(c, np.uint8)


def mix(c1, c2, u):
    a, b = col(c1).astype(float), col(c2).astype(float)
    return (a + (b - a) * u).astype(np.uint8)


# ---------------------------------------------------------------- layers
class Layer:
    """An RGB image with a coverage mask. Drawing functions below write into it."""

    def __init__(self, w: int = W, h: int = H, fill=None):
        self.w, self.h = w, h
        self.a = np.zeros((h, w, 3), np.uint8)
        self.m = np.zeros((h, w), bool)
        self.by = bayer_grid(h, w)
        if fill is not None:
            self.a[:] = col(fill)
            self.m[:] = True

    def copy(self) -> "Layer":
        L = Layer.__new__(Layer)
        L.w, L.h, L.by = self.w, self.h, self.by
        L.a, L.m = self.a.copy(), self.m.copy()
        return L

    def clear(self):
        self.a[:] = 0
        self.m[:] = False


def paste(dst: np.ndarray, L: Layer, ox: int, oy: int = 0) -> None:
    """Composite the window of L starting at (ox, oy) onto dst (same size as the screen)."""
    h, w = dst.shape[:2]
    x0, y0 = max(0, ox), max(0, oy)
    x1, y1 = min(L.w, ox + w), min(L.h, oy + h)
    if x1 <= x0 or y1 <= y0:
        return
    a, m = L.a[y0:y1, x0:x1], L.m[y0:y1, x0:x1]
    sub = dst[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
    sub[m] = a[m]


def put(L: Layer, x, y, c) -> None:
    x, y = int(round(x)), int(round(y))
    if 0 <= x < L.w and 0 <= y < L.h:
        L.a[y, x] = col(c)
        L.m[y, x] = True


def rect(L: Layer, x0, y0, x1, y1, c) -> None:
    """Fill [x0, x1) x [y0, y1)."""
    x0, y0 = max(0, int(round(x0))), max(0, int(round(y0)))
    x1, y1 = min(L.w, int(round(x1))), min(L.h, int(round(y1)))
    if x1 > x0 and y1 > y0:
        L.a[y0:y1, x0:x1] = col(c)
        L.m[y0:y1, x0:x1] = True


def frame_rect(L: Layer, x0, y0, x1, y1, c) -> None:
    rect(L, x0, y0, x1, y0 + 1, c)
    rect(L, x0, y1 - 1, x1, y1, c)
    rect(L, x0, y0, x0 + 1, y1, c)
    rect(L, x1 - 1, y0, x1, y1, c)


def dither_rect(L: Layer, x0, y0, x1, y1, c, amount: float) -> None:
    x0, y0 = max(0, int(round(x0))), max(0, int(round(y0)))
    x1, y1 = min(L.w, int(round(x1))), min(L.h, int(round(y1)))
    if x1 > x0 and y1 > y0:
        m = L.by[y0:y1, x0:x1] < amount
        L.a[y0:y1, x0:x1][m] = col(c)
        L.m[y0:y1, x0:x1][m] = True


def line(L: Layer, x0, y0, x1, y1, c) -> None:
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    for i in range(n + 1):
        u = i / n
        put(L, x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, c)


def thick_line(L: Layer, x0, y0, x1, y1, c, w: int = 2) -> None:
    for d in range(w):
        line(L, x0, y0 + d, x1, y1 + d, c)


def curve(L: Layer, x0, y0, x1, y1, sag, c) -> None:
    """A rope between two points that hangs `sag` px in the middle."""
    n = int(abs(x1 - x0) + abs(y1 - y0)) + 2
    for i in range(n + 1):
        u = i / n
        put(L, x0 + (x1 - x0) * u, y0 + (y1 - y0) * u + 4 * sag * u * (1 - u), c)


def rope(L: Layer, x0, y0, x1, y1, sag=0.0) -> None:
    curve(L, x0, y0 + 1, x1, y1 + 1, sag, "rope_dk")
    curve(L, x0, y0, x1, y1, sag, "rope")


def circle(L: Layer, cx, cy, r, c) -> None:
    r2 = r * r
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r2:
                put(L, x, y, c)


def ellipse(L: Layer, cx, cy, rx, ry, c) -> None:
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        dy = (y - cy) / max(ry, 0.5)
        if abs(dy) > 1:
            continue
        span = rx * math.sqrt(1 - dy * dy)
        rect(L, cx - span, y, cx + span + 1, y + 1, c)


def poly(L: Layer, pts, c) -> None:
    """Fill a polygon (scanline, even-odd)."""
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(L.h, int(max(ys)) + 1)):
        yc = y + 0.5
        xs = []
        for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]):
            if (ya <= yc < yb) or (yb <= yc < ya):
                xs.append(xa + (yc - ya) * (xb - xa) / (yb - ya))
        xs.sort()
        for xa, xb in zip(xs[::2], xs[1::2]):
            rect(L, round(xa), y, round(xb), y + 1, c)


def darken(L: Layer, x0, y0, x1, y1, f=0.72, dither=None) -> None:
    x0, y0 = max(0, int(round(x0))), max(0, int(round(y0)))
    x1, y1 = min(L.w, int(round(x1))), min(L.h, int(round(y1)))
    if x1 <= x0 or y1 <= y0:
        return
    reg = L.a[y0:y1, x0:x1]
    dark = (reg * f).astype(np.uint8)
    if dither is None:
        L.a[y0:y1, x0:x1] = dark
    else:
        m = L.by[y0:y1, x0:x1] < dither
        reg[m] = dark[m]


def tint(L: Layer, x0, y0, x1, y1, c, amount=0.5, dither=None) -> None:
    x0, y0 = max(0, int(round(x0))), max(0, int(round(y0)))
    x1, y1 = min(L.w, int(round(x1))), min(L.h, int(round(y1)))
    if x1 <= x0 or y1 <= y0:
        return
    reg = L.a[y0:y1, x0:x1]
    t = (reg * (1 - amount) + col(c) * amount).astype(np.uint8)
    if dither is None:
        L.a[y0:y1, x0:x1] = t
    else:
        m = L.by[y0:y1, x0:x1] < dither
        reg[m] = t[m]


def gradient(L: Layer, y0, y1, stops) -> None:
    """Dithered vertical gradient. stops: [(y, colour), ...]"""
    for y in range(max(0, int(y0)), min(L.h, int(y1))):
        i = 0
        while i < len(stops) - 2 and y > stops[i + 1][0]:
            i += 1
        (ya, ca), (yb, cb) = stops[i], stops[i + 1]
        t = (y - ya) / max(1, yb - ya)
        L.a[y] = np.where((L.by[y] < t)[:, None], col(cb), col(ca))
        L.m[y] = True


def dissolve(a: np.ndarray, b: np.ndarray, u: float, by=None) -> np.ndarray:
    """Ordered-dither crossfade from a to b (u = 0..1)."""
    by = BY if by is None else by
    m = by[: a.shape[0], : a.shape[1]] < u
    out = a.copy()
    out[m] = b[m]
    return out


# ---------------------------------------------------------------- sprites
PAL = {"h": "hair", "s": "skin", "d": "skin_dk", "k": "kilt", "K": "kilt_dk", "j": "jar", "J": "jar_dk",
       "w": "wood", "W": "wood_dk", "b": "bird", "B": "basket", "N": "basket_dk", "l": "lime1", "L": "lime3",
       "c": "copper", "C": "copper_hi", "r": "rope", "o": "outline", "x": "white", "y": "accent",
       "m": "metal", "M": "metal_dk", "g": "ufo_light", "e": "cow", "E": "cow_dk", "f": "cow_hi",
       "p": "sheep", "P": "sheep_dk", "n": "bread", "a": "red"}


class Sprite:
    def __init__(self, rows, pal=None):
        pal = PAL if pal is None else {**PAL, **pal}
        h, w = len(rows), max(len(r) for r in rows)
        self.c = np.zeros((h, w, 3), np.uint8)
        self.m = np.zeros((h, w), bool)
        for y, r in enumerate(rows):
            for x, ch in enumerate(r):
                if ch in pal:
                    self.c[y, x] = col(pal[ch])
                    self.m[y, x] = True
        self.h, self.w = h, w

    def recolor(self, mapping: dict) -> "Sprite":
        s = Sprite.__new__(Sprite)
        s.h, s.w, s.m = self.h, self.w, self.m
        s.c = self.c.copy()
        for src, dst in mapping.items():
            hit = np.all(self.c == col(src), axis=-1) & self.m
            s.c[hit] = col(dst)
        return s

    def silhouette(self, c) -> "Sprite":
        s = Sprite.__new__(Sprite)
        s.h, s.w, s.m = self.h, self.w, self.m
        s.c = np.zeros_like(self.c)
        s.c[:] = col(c)
        return s


def blit(L: Layer, spr: Sprite, x, y, outline="outline", flip=False) -> None:
    c, m = spr.c, spr.m
    if flip:
        c, m = c[:, ::-1], m[:, ::-1]
    x, y = int(round(x)), int(round(y))
    if outline:
        big = np.pad(m, 1)
        ring = (np.roll(big, 1, 0) | np.roll(big, -1, 0) | np.roll(big, 1, 1) | np.roll(big, -1, 1)) & ~big
        oc = col(outline)
        ys, xs = np.nonzero(ring)
        ys, xs = ys + y - 1, xs + x - 1
        ok = (xs >= 0) & (xs < L.w) & (ys >= 0) & (ys < L.h)
        L.a[ys[ok], xs[ok]] = oc
        L.m[ys[ok], xs[ok]] = True
    ys, xs = np.nonzero(m)
    cs = c[ys, xs]
    ys, xs = ys + y, xs + x
    ok = (xs >= 0) & (xs < L.w) & (ys >= 0) & (ys < L.h)
    L.a[ys[ok], xs[ok]] = cs[ok]
    L.m[ys[ok], xs[ok]] = True


def with_pixels(rows, pix, width=None):
    width = width or max(len(r) for r in rows)
    rows = [list(r.ljust(width, ".")) for r in rows]
    for x, y, ch in pix:
        while y >= len(rows):
            rows.append(list("." * width))
        rows[y][x] = ch
    return ["".join(r) for r in rows]
