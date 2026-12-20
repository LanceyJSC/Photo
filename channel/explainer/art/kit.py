"""Reusable pieces for the art sets: skies, land, palms, stone, people, boats, particles, motion."""
from __future__ import annotations

import math

import numpy as np

from .core import (ANIM, BY, H, W, Layer, Sprite, blit, circle, col, darken, dither_rect, ease, ellipse,
                   gradient, line, put, rect, rope, with_pixels)

# ---------------------------------------------------------------- skies
SKY_STOPS = {
    "sunset": [(0, "sky0"), (45, "sky1"), (85, "sky2"), (118, "sky3"), (142, "sky4"), (160, "sky5"), (178, "sky6")],
    "day": [(0, "day0"), (55, "day1"), (110, "day2"), (150, "day3"), (178, "day4")],
    "night": [(0, "night0"), (70, "night1"), (140, "night2"), (178, "night3")],
    "dawn": [(0, "dawn0"), (60, "dawn1"), (115, "dawn2"), (150, "dawn3"), (178, "dawn4")],
}


def sky(kind: str, w: int = W, h: int = H, horizon: int = 178) -> Layer:
    L = Layer(w, h)
    stops = [(int(y * horizon / 178), c) for y, c in SKY_STOPS[kind]]
    gradient(L, 0, h, stops + [(h, stops[-1][1])])
    return L


def sun(L: Layer, cx, cy, r=13, bands=True, glow=True):
    yy, xx = np.mgrid[0:L.h, 0:L.w]
    d = np.hypot(xx - cx, yy - cy)
    if glow:
        m = (d < r + 18) & (L.by < np.clip(1 - (d - r) / 18, 0, 1) * 0.85)
        L.a[m] = col("glow2")
        m = (d < r + 7) & (L.by < np.clip(1 - (d - r) / 7, 0, 1))
        L.a[m] = col("glow1")
    L.a[d <= r] = col("sun")
    if bands:
        for by in (cy + 4, cy + 7, cy + 9):
            if 0 <= by < L.h:
                row = L.a[int(by)]
                row[d[int(by)] <= r] = col("glow2")


def moon(L: Layer, cx, cy, r=10):
    circle(L, cx, cy, r, "moon")
    for dx, dy, rr in [(-3, -2, 2), (3, 3, 1.5), (2, -4, 1)]:
        circle(L, cx + dx, cy + dy, rr, "moon_dk")
    yy, xx = np.mgrid[0:L.h, 0:L.w]
    d = np.hypot(xx - cx, yy - cy)
    m = (d > r) & (d < r + 9) & (L.by < np.clip(1 - (d - r) / 9, 0, 1) * 0.35)
    L.a[m] = col("night3")


def star_field(rng, n, w, ymax):
    return [(int(rng.integers(0, w)), int(rng.integers(0, ymax)), int(rng.integers(0, 7))) for _ in range(n)]


def stars(L: Layer, field, t, colors=("sky6", "dim")):
    step = int(t * ANIM)
    for i, (x, y, ph) in enumerate(field):
        if (step // 3 + ph) % 7:
            put(L, x, y, colors[i % 3 == 0])


def cloud(L: Layer, x, y, n, day=False):
    c, hi, lo = ("dcloud", "dcloud_hi", "dcloud_lo") if day else ("cloud", "cloud_hi", "cloud_lo")
    rect(L, x + 2, y + 1, x + n - 1, y + 2, lo)
    rect(L, x, y, x + n, y + 1, c)
    rect(L, x + 4, y - 1, x + n - 6, y, hi if not day else c)
    rect(L, x + 8, y - 2, x + n // 2 + 2, y - 1, hi)
    if day:
        rect(L, x + n // 3, y - 3, x + n // 3 + n // 4, y - 2, hi)


# ---------------------------------------------------------------- land
def far_pyramid(L: Layer, ax, ay, base, half, lit="farlit", sh="farsh", ridge=None, courses=True):
    for y in range(int(ay), int(base)):
        hw = (y - ay) * half / (base - ay)
        x0, x1 = int(round(ax - hw)), int(round(ax + hw))
        rect(L, x0, y, ax, y + 1, sh)
        rect(L, ax, y, x1 + 1, y + 1, lit)
        if courses and (y - ay) % 3 == 2:
            darken(L, x0, y, x1 + 1, y + 1, 0.9, 0.5)
        if ridge:
            put(L, ax, y, ridge)
            put(L, x1, y, ridge)


def dunes(L: Layer, y, amp, c, chi, bottom, phase=0.0):
    for x in range(L.w):
        top = int(y + amp * math.sin(x / 41 + phase) + amp * 0.6 * math.sin(x / 17 + 1 + phase))
        rect(L, x, top, x + 1, bottom, c)
        put(L, x, top, chi)


def river_band(L: Layer, y, rng, palms=True):
    """Green fields with little palms, then the Nile (2 px of water) at y+4."""
    rect(L, 0, y, L.w, y + 4, "field")
    m = L.by[y:y + 4] < 0.4
    L.a[y:y + 4][m] = col("field2")
    if palms:
        for x in range(4, L.w, 9):
            if rng.random() < 0.6:
                h = int(rng.integers(4, 8))
                rect(L, x, y - h, x + 1, y, "field2")
                rect(L, x - 2, y - h - 1, x + 3, y - h + 1, "field2")
                put(L, x - 3, y - h + 1, "field2")
                put(L, x + 3, y - h + 1, "field2")
                put(L, x, y - h - 1, "leaf")
    rect(L, 0, y + 4, L.w, y + 6, "water")


def sand(L: Layer, y0, y1, stops, rng, n):
    gradient(L, y0, y1, stops)
    for _ in range(n):
        x, y = rng.integers(0, L.w), rng.integers(y0, y1)
        put(L, x, y, "sand_lo" if rng.random() < 0.25 + (y - y0) / 220 else "sand_hi")
    for _ in range(n // 20):
        x, y, k = rng.integers(0, L.w), rng.integers(y0, max(y0 + 1, y1 - 1)), rng.integers(4, 10)
        rect(L, x, y, x + k, y + 1, "sand_hi")
        rect(L, x + 1, y + 1, x + k + 1, y + 2, "sand_lo")


def palm(L: Layer, bx, by, h, lean, t, phase=0.0):
    x = y = 0
    for i in range(h):
        u = i / h
        x, y = bx + lean * u * u, by - i
        rect(L, x - 1, y, x + 2, y + 1, "trunk_dk" if i % 3 == 0 else "trunk")
        put(L, x - 1, y, "trunk_dk")
        if i % 3:
            put(L, x + 1, y, "trunk_hi")
    cx, cy = x, y
    gust = 0.6 + 0.4 * math.sin(t * 0.7 + phase)
    for k, ang in enumerate([-170, -140, -110, -70, -35, -5, 25, 160]):
        n = 15 + (k * 7) % 6
        a0 = math.radians(ang)
        sway = math.sin(t * 2.2 + phase + k * 0.6) * 1.5 * gust
        for s in range(n):
            u = s / n
            x = cx + math.cos(a0) * s + sway * u * u
            y = cy - math.sin(a0) * s * 0.6 - 3 * u + (9 + sway * 0.6) * u * u
            put(L, x, y, "leaf")
            put(L, x, y - 1, "leaf_hi" if u < 0.7 else "leaf")
            if s % 2 == 0:
                put(L, x, y + 1, "leaf_dk")
                put(L, x, y + 2, "leaf_dk")
                if u > 0.3:
                    put(L, x + (1 if math.cos(a0) > 0 else -1), y + 3, "leaf_dk")
    for dx, dy in [(-1, 2), (1, 2), (0, 3), (2, 3)]:
        put(L, cx + dx, cy + dy, "date")


def boulder(L: Layer, x, y, w, h, c="stone", hi="stone_hi", dk="stone_dk"):
    for yy in range(h):
        span = w * math.sqrt(max(0.0, 1 - ((yy - h) / h) ** 2))
        rect(L, x - span / 2, y - yy, x + span / 2, y - yy + 1, c)
        put(L, x + span / 2 - 1, y - yy, hi)
        put(L, x - span / 2, y - yy, dk)
    rect(L, x - w / 4, y - h, x + w / 4, y - h + 1, hi)


LIME = ["lime0", "lime1", "lime2", "lime3", "lime4"]
GRANITE = ["gran0", "gran0", "gran1", "gran2", "gran3"]
CASING = ["case0", "case0", "case1", "case2", "case3"]


def block(L: Layer, x0, y0, x1, y1, idx=1, rng=None, tones=LIME, specks=True):
    rect(L, x0, y0, x1, y1, tones[idx])
    rect(L, x0, y0, x1, y0 + 1, tones[max(0, idx - 1)])
    rect(L, x0, y1 - 1, x1, y1, tones[min(4, idx + 1)])
    rect(L, x1 - 1, y0, x1, y1, tones[min(4, idx + 1)])
    if specks and rng is not None:
        for _ in range(max(1, int((x1 - x0) * (y1 - y0) // 18))):
            put(L, rng.integers(int(x0) + 1, max(int(x0) + 2, int(x1) - 1)),
                rng.integers(int(y0) + 1, max(int(y0) + 2, int(y1) - 1)), tones[min(4, idx + 1)])


def big_block(L: Layer, x0, y0, w, h, tones=LIME, ropes=True):
    """A large hero block, lit from the upper right."""
    x1, y1 = x0 + w, y0 + h
    rect(L, x0, y0, x1, y1, tones[1])
    rect(L, x0, y0, x1, y0 + 3, tones[0])
    rect(L, x0, y0 + 3, x0 + 4, y1, tones[3])
    rect(L, x0, y1 - 3, x1, y1, tones[2])
    rect(L, x1 - 2, y0 + 3, x1, y1, tones[2])
    rect(L, x0, y0, x1, y0 + 1, "white" if tones is LIME else tones[0])
    for i, (fx, fy) in enumerate([(.18, .25), (.34, .43), (.61, .21), (.77, .61), (.45, .71), (.25, .75),
                                  (.68, .82), (.86, .36), (.55, .5), (.14, .54)]):
        put(L, x0 + fx * w, y0 + fy * h, tones[3] if i % 2 else tones[2])
        put(L, x0 + fx * w + 1, y0 + fy * h, tones[2])
    if ropes:
        for rx in (x0 + int(w * 0.2), x0 + int(w * 0.75)):
            for y in range(int(y0), int(y1)):
                put(L, rx, y, "rope_dk" if y % 2 else "rope")
                put(L, rx + 1, y, "rope" if y % 2 else "rope_dk")


class Pyramid:
    """A stepped pyramid of individual blocks. Each block can be shown, hidden or dropped in."""

    def __init__(self, cx, base, courses, half, inset, bh, rng, tones=LIME):
        self.cx, self.base, self.courses, self.half, self.inset, self.bh = cx, base, courses, half, inset, bh
        self.blocks = []  # (course, x0, x1, top, idx)
        for i in range(courses):
            top = base - (i + 1) * bh
            hw = half - i * inset
            x = cx - hw
            while x < cx + hw - 1:
                x1 = int(min(x + rng.integers(8, 14), cx + hw))
                idx = int(rng.choice([1, 1, 2, 2, 3]))
                if (x + x1) / 2 < cx - hw + 10:
                    idx = min(4, idx + 1)
                self.blocks.append((i, int(x), x1, top, idx))
                x = x1
        self.tones = tones
        self.seed = int(rng.integers(0, 1 << 30))

    @property
    def top_y(self):
        return self.base - self.courses * self.bh

    def course_top(self, i):
        return self.base - (i + 1) * self.bh

    def course_half(self, i):
        return self.half - i * self.inset

    def draw(self, L: Layer, reveal=None, shade=True):
        """reveal(k, block) -> None to hide, else a y offset (for dropping in)."""
        rng = np.random.default_rng(self.seed)
        for k, (i, x0, x1, top, idx) in enumerate(self.blocks):
            dy = 0 if reveal is None else reveal(k, (i, x0, x1, top, idx))
            if dy is None:
                rng.random(4)
                continue
            block(L, x0, top + dy, x1 - 1, top + dy + self.bh - 1, idx, rng, self.tones)
            rect(L, x1 - 1, top + dy, x1, top + dy + self.bh, "mortar")
            rect(L, x0, top + dy + self.bh - 1, x1, top + dy + self.bh, "mortar")
        if shade:
            for i in range(self.courses):
                hw = self.course_half(i)
                top = self.course_top(i)
                darken(L, self.cx - hw, top, self.cx - hw + 3, top + self.bh, 0.8)


def casing(L: Layer, cx, base, apex, half, cut=None, lit="case0", sh="case2", edge="case3", hi="white"):
    """Smooth white casing over a pyramid, drawn from the apex down to y=cut."""
    cut = base if cut is None else cut
    for y in range(int(apex), int(min(base, cut))):
        hw = (y - apex) * half / (base - apex)
        x0, x1 = int(round(cx - hw)), int(round(cx + hw))
        rect(L, x0, y, cx, y + 1, sh)
        rect(L, cx, y, x1 + 1, y + 1, lit)
        if (y - apex) % 4 == 3:
            darken(L, x0, y, x1 + 1, y + 1, 0.95, 0.5)
        u = (y - apex) / (base - apex)
        dither_rect(L, cx + 1, y, x1 + 1, y + 1, hi, 0.35 * (1 - u))
        put(L, x0, y, edge)
        put(L, cx, y, hi)
    if cut < base:
        hw = (cut - apex) * half / (base - apex)
        rect(L, cx - hw, cut, cx + hw + 1, cut + 1, "white")


# ---------------------------------------------------------------- people
BODY = [
    ".....hhh....", "....hhhhh...", "....hhhhss..", "....hhhsss..", ".....hssss..", "......sss...",
    "......ss....", "....dddsss..", "...ddsssssss", "...dddsssss.", "...ddssss...", "....dsss....",
    "....ddss....", "....kkkkk...", "....kkkKk...", "...kkkKkk...",
]
LEGS = {
    "A": ["...dd..ss...", "..dd....ss..", "..d......s..", ".dd......ss."],
    "pass": [".....dss....", ".....dss....", ".....ds.....", "....dds....."],
    "B": ["...ss..dd...", "..ss....dd..", "..s......d..", ".ss......dd."],
    "rest": ["....dd.s....", "....d..s....", "...d...s....", "..dd...ss..."],
}


def _sheared(rows, lean, top_rows=13):
    out = []
    for r, row in enumerate(rows):
        s = round(lean * (top_rows - r) / top_rows) if r < top_rows else 0
        out.append("." * s + row + "." * (3 - s))
    return out


PULLER = {(leg, lean): Sprite(_sheared(BODY, lean) + [lr + "..." for lr in LEGS[leg]])
          for leg in LEGS for lean in range(4)}

STAND = [
    "....hhh.....", "...hhhhh....", "...hhhhss...", "...hhhsss...", "....hssss...", ".....sss....",
    ".....ss.....", "...dddsss...", "..ddssss....", "..dddsss....", "..ddssss....", "...dsss.....",
    "...ddss.....", "...kkkkk....", "...kkkKk....", "...kkKkk....", "....s..s....", "....s..s....",
    "....s..s....", "...ss.ss....",
]
STAND_S = Sprite(STAND)
POUR_HOLD = Sprite(with_pixels(STAND, [(8, 8, "s"), (9, 8, "s")]))
POUR_TIP = Sprite(with_pixels(STAND, [(8, 8, "s"), (9, 8, "s"), (10, 9, "s")]))
JAR_HOLD = Sprite([".jjj.", "jjjjj", "jjjjJ", ".jJJ."])
JAR_TIP = Sprite(["..jj..", ".jjjjj", "jjjjjJ", "jjjJJ.", ".JJ..."])
CLAP_UP = Sprite(with_pixels(STAND, [(8, 0, "s"), (8, 1, "s"), (7, 2, "s"), (7, 3, "d"), (7, 4, "d"),
                                     (7, 5, "d"), (7, 6, "d")]))
CLAP_DOWN = Sprite(with_pixels(STAND, [(8, 8, "s"), (9, 8, "s"), (10, 7, "s"), (10, 8, "s")]))
POINT = Sprite(with_pixels(STAND, [(8, 7, "s"), (9, 6, "s"), (10, 5, "s"), (11, 4, "s")]))

UPPER = STAND[:16]
WALK = [Sprite([r.ljust(12, ".") for r in UPPER] + [lr for lr in LEGS[k]]) for k in ("A", "pass", "B", "pass")]

SMALL = [
    Sprite([".hh.", "hhs.", ".ss.", "dsss", "dss.", ".kk.", ".kK.", ".s.s", "s..s"]),
    Sprite([".hh.", "hhs.", ".ss.", "dsss", "dss.", ".kk.", ".kK.", ".ss.", ".ss."]),
]
CARRY = [
    Sprite([".BB.", "BNNB", ".hh.", "shs.", ".ss.", "dss.", ".kk.", ".kK.", ".s.s", "s..s"]),
    Sprite([".BB.", "BNNB", ".hh.", "shs.", ".ss.", "dss.", ".kk.", ".kK.", ".ss.", ".ss."]),
]
HAMMER = [
    Sprite([".hh..WW", "hhs.sW.", ".sss...", "dss....", ".kk....", ".kK....", ".s.s...", "s..s..."]),
    Sprite([".hh....", "hhs....", ".ssss..", "dss.sWW", ".kk..W.", ".kK....", ".s.s...", "s..s..."]),
]
MASON = [
    Sprite(["....hhh....W", "...hhhhh..WW", "...hhhhss.s.", "...hhhsss.s.", "....hssss.s.", ".....sss..s.",
            "...dddsssss.", "..ddsssss...", "..dddsss.sc.", "..ddssss.sc.", "...kkkkk..c.", "..kkkKkk....",
            ".ssssskk....", ".ss..ssss..."]),
    Sprite(["....hhh.....", "...hhhhh....", "...hhhhss...", "...hhhsss...", "....hssss...", ".....sss....",
            "...dddsss...", "..ddssssss..", "..dddsssssWW", "..ddssss.sc.", "...kkkkk..c.", "..kkkKkk..c.",
            ".ssssskk....", ".ss..ssss..."]),
]
LEVER = [  # a man pushing down on a lever (lever drawn separately)
    Sprite(_sheared(BODY, 2) + [lr + "..." for lr in LEGS["A"]]),
    Sprite(_sheared(BODY, 3) + [lr + "..." for lr in LEGS["B"]]),
]
ROWER = [
    Sprite([".hh...", "hhhs..", ".sss..", "..s...", ".dsss.", "dssss.", ".ss...", "kkkk.."]),
    Sprite(["..hh..", ".hhhs.", "..sss.", "...s..", "..dss.", ".dsss.", "..ss..", ".kkkk."]),
]
BAKER = [
    Sprite(with_pixels(STAND, [(8, 9, "s"), (9, 10, "s"), (10, 10, "s")])),
    Sprite(with_pixels(STAND, [(8, 10, "s"), (9, 11, "s"), (10, 11, "s")])),
]
COW = [
    Sprite(["...........EE..", "..eeeeeeeeEee..", ".efeeeeeeeeeeE.", "efeeeeeeeeeeeeE", "eeeeeeeeeeeE...",
            ".eeeeeeeeeeE...", ".E.e.....E.e...", ".E.e.....E.e..."]),
    Sprite(["...............", "..eeeeeeeeE....", ".efeeeeeeeeeE..", "efeeeeeeeeeeeE.", "eeeeeeeeeeeeeeE",
            ".eeeeeeeeeeE.EE", ".E.e.....E.e...", ".E.e.....E.e..."]),
]
SHEEP = [
    Sprite([".pppp...", "ppppppPo", "pppppPPP", ".pppppP.", ".P.P.P.."]),
    Sprite([".pppp...", "pppppp..", "ppppppPo", ".pppppPP", ".P.P.P.."]),
]
BIRD = [Sprite(["b...b", ".b.b.", "..b.."]), Sprite([".....", "bb.bb", "..b.."]),
        Sprite([".....", ".....", "bbbbb"])]
FELUCCA = Sprite(["....W.....", "....Wk....", "....Wkk...", "....Wkkk..", "....WkkkK.", "....WkkKKk",
                  "....W.....", "wwwwwwwwww", ".wWWWWWWw."])


# ---------------------------------------------------------------- motion
class Heave:
    """Team hauling rhythm: a pull (the load surges forward), then a pause to re-grip."""

    def __init__(self, period=1.25, dist=9.0, frac=0.45):
        self.P, self.D, self.F = period, dist, frac

    def cyc(self, t):
        return (t % self.P) / self.P

    def heave(self, t):
        u = self.cyc(t)
        return math.sin(math.pi * u / self.F) if u < self.F else 0.0

    def progress(self, t):
        n, u = math.floor(t / self.P), self.cyc(t)
        return (n + ease(u / self.F)) * self.D

    def legs(self, t):
        u = self.cyc(t)
        if u < 0.12:
            return "A"
        if u < 0.26:
            return "pass"
        if u < self.F:
            return "B"
        return "rest"


def haul_team(L: Layer, hv: Heave, t, anchor, x0, ground, n=5, gap=17, dust=True):
    """Draw n pullers from x0 rightwards with a rope back to anchor=(x, y)."""
    hands = []
    h = hv.heave(t)
    for i in range(n):
        px = x0 + i * gap
        ti = t - i * 0.04
        li = int(round(1 + 2 * hv.heave(ti)))
        legs = hv.legs(ti)
        bob = 1 if legs == "pass" else 0
        darken(L, px - 9, ground, px + 6, ground + 3, 0.74)
        blit(L, PULLER[(legs, li)], px, ground - 20 - bob)
        hands.append((px + 11 + round(li * 5 / 13), ground - 12 - bob))
        if dust:
            k = math.floor(ti / hv.P)
            for kk in range(2):
                age = ti - k * hv.P - 0.12 * kk
                if 0 < age < 0.55:
                    for j in range(3):
                        x = px + 2 + j * 3 - age * 10
                        y = ground - 1 - age * 8 - j
                        if BY[int(y) % H, int(x) % W] < 1 - age / 0.55:
                            put(L, x, y, "dust")
    slack = (1 - h) * 2.5
    prev = anchor
    for hx_, hy_ in hands:
        rope(L, prev[0], prev[1], hx_, hy_, slack)
        prev = (hx_, hy_)
    line(L, prev[0], prev[1], prev[0] + 3, prev[1] + 2, "rope")
    return hands


def sledge(L: Layer, x, ground, w):
    rect(L, x - 3, ground - 4, x + w + 4, ground - 1, "wood")
    rect(L, x - 3, ground - 1, x + w + 4, ground, "wood_dk")
    rect(L, x - 3, ground - 4, x + w + 4, ground - 3, "wood_hi")
    for dx, dy in [(4, -3), (5, -4), (6, -5), (6, -6), (6, -7), (5, -8)]:
        put(L, x + w + dx, ground + dy, "wood")
        put(L, x + w + dx + 1, ground + dy, "wood_dk")
    for cx in (x + 3, x + w - 6):
        rect(L, cx, ground - 6, cx + 4, ground - 4, "wood_dk")


def water_stream(L: Layer, t, spout_at, pouring, ground, vx=14.0, g=320.0, n=60):
    """Water poured from a moving spout: particles fall in arcs and splash."""
    for k in range(n):
        te = t - k / n
        if te < 0 or not pouring(te):
            continue
        age = t - te
        x0, y0 = spout_at(te)
        x = x0 + vx * age + (k % 3) * 0.4
        y = y0 + 0.5 * g * age * age
        if y < ground - 1:
            put(L, x, y, "drop_hi" if k % 4 == 0 else "drop")
            put(L, x + 1, y, "drop")
        elif y < ground + 18:
            spread = (y - ground) / 6
            put(L, x + spread, ground - 1 - (k % 2), "drop")
            put(L, x - spread, ground - 1, "drop_hi" if k % 3 == 0 else "drop")


def puff(L: Layer, x, y, age, life=0.6, n=4, rise=8, drift=-8, colors=("dust", "dust2")):
    if not 0 <= age < life:
        return
    u = age / life
    for j in range(n):
        px = x + j * 2 - n + drift * u + (j % 2)
        py = y - rise * u - (j % 3)
        if BY[int(py) % H, int(px) % W] < 1 - u:
            put(L, px, py, colors[j % len(colors)])


def smoke(L: Layer, x, y, t, n=10, height=40, seed=0):
    rng = np.random.default_rng(seed)
    offs = rng.random(n)
    for k in range(n):
        u = (t * 0.35 + offs[k]) % 1.0
        px = x + math.sin(u * 6 + k) * (2 + u * 5) + u * 6
        py = y - u * height
        r = 1 + u * 3
        if BY[int(py) % H, int(px) % W] < 1 - u * 0.8:
            ellipse(L, px, py, r, r * 0.7, "smoke" if k % 2 else "smoke2")


def sparks(L: Layer, x, y, age, life=0.25):
    if 0 <= age < life:
        u = age / life
        for dx, dy in [(2, -3), (4, -2), (3, -5), (5, -4), (-2, -3)]:
            put(L, x + dx * (0.5 + u), y + dy * (0.5 + u), "spark" if u < 0.6 else "dust")


def birds(L: Layer, t, x0, y0, n=5, speed=18):
    step = int(t * ANIM)
    for i in range(n):
        x = x0 + i * 12 - t * speed
        y = y0 + (i % 2) * 6 - abs(i - n // 2) * 2 + math.sin(t * 1.5 + i) * 3
        blit(L, BIRD[(step // 2 + i) % 3], x, y, outline=None)


def walker(L: Layer, x, ground, t, flip=False, phase=0.0, carry=None):
    step = int(t * ANIM + phase)
    f = WALK[(step // 2) % 4]
    blit(L, f, x, ground - 20 - ((step // 2) % 2), flip=flip)


# ---------------------------------------------------------------- boats
def cargo_boat(L: Layer, x, y, n_len, t, cargo="lime", sail=True, rowers=4, reflect=True, water_y=None):
    """A Nile cargo boat. (x, y) is the left end of the waterline."""
    step = int(t * ANIM)
    hull_top = []
    for i in range(n_len):
        u = i / (n_len - 1)
        e = abs(2 * u - 1)
        top = y - 3 - 9 * e ** 5
        bot = y + 5 - 5 * e ** 2
        hull_top.append(top)
        rect(L, x + i, top, x + i + 1, bot + 1, "wood")
        put(L, x + i, top, "wood_hi")
        if (i // 6) % 2 == 0:
            put(L, x + i, (top + bot) / 2 + 1, "wood_dk")
        put(L, x + i, bot, "wood_dk")
    deck = y - 3
    # cargo
    if cargo:
        tones = ["lime0", "lime1", "lime2", "lime3", "lime4"] if cargo == "lime" else \
            ["gran0", "gran0", "gran1", "gran2", "gran3"]
        for j, (bx, bw, bh) in enumerate([(0.18, 16, 9), (0.36, 14, 8), (0.62, 16, 9)]):
            x0 = x + int(bx * n_len)
            rect(L, x0, deck - bh, x0 + bw, deck, tones[1])
            rect(L, x0, deck - bh, x0 + bw, deck - bh + 1, tones[0])
            rect(L, x0 + bw - 1, deck - bh, x0 + bw, deck, tones[2])
            rect(L, x0, deck - 1, x0 + bw, deck, tones[3])
    # mast and sail
    mx = x + int(n_len * 0.52)
    if sail:
        rect(L, mx, deck - 52, mx + 2, deck, "wood_dk")
        billow = math.sin(t * 1.3) * 1.5
        for yy in range(deck - 50, deck - 14):
            u = (yy - (deck - 50)) / 36
            bulge = int(round((3 + billow) * math.sin(math.pi * u)))
            x0, x1 = mx - 13 + bulge // 2, mx + 15 + bulge
            rect(L, x0, yy, x1, yy + 1, "kilt")
            put(L, x1 - 1, yy, "kilt_dk")
            put(L, x0, yy, "kilt_dk")
            if yy % 6 == 0:
                rect(L, x0, yy, x1, yy + 1, "kilt_dk")
        rect(L, mx - 15, deck - 51, mx + 18, deck - 50, "wood")
        rect(L, mx - 15, deck - 14, mx + 18, deck - 13, "wood")
        line(L, mx + 1, deck - 52, x + n_len - 2, hull_top[-1], "rope_dk")
        line(L, mx + 1, deck - 52, x + 2, hull_top[0], "rope_dk")
    # rowers with oars
    for r in range(rowers):
        rx = x + int(n_len * (0.12 + 0.17 * r))
        if abs(rx - mx) < 8:
            rx += 10
        f = (step // 3 + r) % 2
        blit(L, ROWER[f], rx, deck - 8)
        tip_x = rx + (10 if f else -4)
        line(L, rx + 4, deck - 3, tip_x, y + 9, "wood_dk")
    # steering oar at the stern
    line(L, x + 6, hull_top[0] + 2, x - 6, y + 8, "wood_dk")
    if reflect and water_y is not None:
        for i in range(0, n_len, 1):
            if (i + step) % 3:
                put(L, x + i + (1 if (i // 4 + step) % 2 else 0), y + 7 + (i % 2), "water_dk")


def ufo(L: Layer, x, y, t, beam=0.0, beam_to=None):
    step = int(t * ANIM)
    if beam > 0 and beam_to is not None:
        bx, by = beam_to
        for yy in range(int(y + 4), int(by)):
            u = (yy - y) / max(1, by - y)
            hw = 4 + u * 12
            dither_rect(L, x - hw, yy, x + hw, yy + 1, "beam", beam * (0.5 - 0.25 * u))
    ellipse(L, x, y - 3, 7, 5, "glass")
    put(L, x - 2, y - 5, "white")
    ellipse(L, x, y + 1, 18, 4, "metal")
    rect(L, x - 17, y + 2, x + 18, y + 4, "metal_dk")
    rect(L, x - 16, y, x + 17, y + 1, "metal_hi")
    for i in range(5):
        lx = x - 12 + i * 6
        put(L, lx, y + 2, "ufo_light" if (step // 2 + i) % 3 == 0 else "accent")


# ---------------------------------------------------------------- stage: parallax layers
class Stage:
    """Layers that scroll at different speeds. Dynamic drawers add moving things each frame."""

    def __init__(self):
        self.layers = []   # (name, Layer|None, factor, drift_px_per_s)

    def add(self, name, layer, factor=1.0, drift=0.0, w=None, h=None):
        if layer is None:
            layer = Layer(w or W + 160, h or H)
            layer.empty = True
        self.layers.append((name, layer, factor, drift))
        return layer

    def compose(self, t, pan=0.0, pan_y=0.0, dyn=None, h=H):
        from .core import paste
        dyn = dyn or {}
        out = np.zeros((h, W, 3), np.uint8)
        for name, L, f, drift in self.layers:
            if name in dyn:
                if getattr(L, "empty", False):
                    L2 = Layer(L.w, L.h)
                else:
                    L2 = L.copy()
                dyn[name](L2, t)
            else:
                L2 = L
            paste(out, L2, int(round(pan * f + drift * t)), int(round(pan_y * f)))
        return out


def heat_shimmer(out, t, y0, y1, amp=0.6):
    for y in range(y0, y1):
        s = int(round(amp * math.sin(t * 9 + y * 1.7)))
        if s:
            out[y] = np.roll(out[y], s, axis=0)
