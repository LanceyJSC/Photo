"""Jack the Ripper, in the hand-made pixel look (see pxkit for the rules).

Tone: no blood, no bodies, no re-enactments. The killer is only ever a black shape in the fog; the five
women are shown as cameo portraits with candles, and named.

Night scenes are painted in their daytime colours and then lit: every pixel is moved down its own colour
ramp by a light map (dark far from the gas lamps, full colour in the pools of light), so a figure walking
out of a pool goes dark the pixel-art way. Lit windows and flames are marked as emitting and are not
darkened. Fog is a drifting ramp-shift field laid over the top.
"""
from __future__ import annotations

import math

import numpy as np

from . import common
from .engine import Shot, register
from .pxkit import (SKY_KINDS, C, Canvas, H, W, checker, clamp01, ease, ease_out, ellipse_mask, grid, moon,
                    poly_mask, puff, shift, sky, smoke, stars)
from .pxscene import PxSet, frame_of, outline_of, ptext, text_w, typed_n
from .pxvictorian import vic, woman

SKY_KINDS.setdefault("smog", ["q0", "q1", "q1", "q2", "q2", "q3", "m1"])
SKY_KINDS.setdefault("dusk", ["q1", "q2", "q3", "s2", "s3", "s4", "s5", "s6"])
SKY_KINDS.setdefault("grey", ["q2", "q3", "m1", "m2", "m3", "c3", "c4"])
SKY_KINDS.setdefault("dawnlon", ["q2", "q3", "s3", "s4", "s5", "s6", "s7", "s8", "s9"])

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 + 1 / 32


def up(a, k):
    return a if k == 1 else a.repeat(k, 0).repeat(k, 1)


# ====================================================================== light and fog
def light_map(h, w, lamps, base=-3, top=1, sy=1.0):
    """Ramp-shift map: `base` far from every lamp, rising band by band to `top` at a lamp.
    lamps: [(x, y, r)]; r is the radius at which the light has died away."""
    ys, xs = np.ogrid[0:h, 0:w]
    lvl = np.zeros((h, w), np.float32)
    for x, y, r in lamps:
        d = np.sqrt((xs - x) ** 2 + ((ys - y) * sy) ** 2)
        lvl = np.maximum(lvl, np.clip(1 - d / r, 0, 1) ** 0.8)
    n = top - base
    f = lvl * n
    i = np.floor(f)
    fr = f - i
    th = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]
    i = np.where(np.clip((fr - 0.3) / 0.45, 0, 1) > th, i + 1, i)
    return (base + i).astype(np.int32)


class Fog:
    """A drifting fog bank: long horizontal swathes of smooth noise, painted as an ordered dither of one
    cool colour (two densities). Where a lamp lights the fog, the fog itself glows paler."""

    def __init__(self, w, h, seed=0, low=0.55, scale=1.0):
        rng = np.random.default_rng(seed)
        self.w2 = w * 2
        ys, xs = np.mgrid[0:h, 0:self.w2].astype(np.float32)
        v = np.zeros((h, self.w2), np.float32)
        for k in range(4):
            fx = 2 * math.pi * int(rng.integers(1, 4 + k * 2)) / self.w2
            fy = 2 * math.pi / ((18 + 30 * rng.random()) * scale * h / 270)
            v += (0.8 ** k) * np.sin(ys * fy + rng.random() * 6 + (1.2 + k * 0.5) * np.sin(xs * fx + rng.random() * 6))
        v = (v - v.min()) / (np.ptp(v) + 1e-6)
        prof = np.clip((ys / h - (1 - low)) / low, 0, 1) if low < 1 else np.ones_like(ys)
        self.v = v * (0.35 + 0.65 * prof)
        hh, ww = h, w
        self.th = np.tile(BAYER, (hh // 4 + 1, ww // 4 + 1))[:hh, :ww]
        self.h, self.w = h, w

    def level(self, drift, dens):
        d = int(drift) % self.w2
        v = np.roll(self.v, -d, axis=1)[:, :self.w]
        return np.clip((v - (0.72 - 0.55 * dens)) / 0.25, 0, 1)

    def apply(self, F, drift, dens, kmap=None):
        if dens <= 0:
            return
        lv = self.level(drift, dens) * (0.25 + 0.4 * min(1.0, dens))
        m = self.th < lv
        if not m.any():
            return
        if kmap is None:
            F.a[m] = C["q4"]
        else:
            F.a[m & (kmap < -1)] = C["q4"]
            F.a[m & (kmap >= -1) & (kmap < 1)] = C["m2"]
            F.a[m & (kmap >= 1)] = C["m3"]


def lit(F: Canvas, kmap, emit=None, spr_m=None):
    """Apply a light map to a finished frame; emitting pixels (unless covered by a sprite) keep their colour."""
    k = kmap.copy()
    if emit is not None:
        e = emit if spr_m is None else (emit & ~spr_m)
        k[e] = np.maximum(k[e], 0)
    shift(F.a, k != 0, k)


def dither_sprite(F: Canvas, spr, x, y, u, flip=False):
    """Draw a sprite with only a fraction u of its pixels (Bayer order), for fading in and out."""
    if u <= 0:
        return
    a = (spr.flipped if flip else spr.a).copy()
    if u < 1:
        hh, ww = a.shape[:2]
        th = np.tile(BAYER, (hh // 4 + 1, ww // 4 + 1))[:hh, :ww]
        a[..., 3] = np.where(th < u, a[..., 3], 0)
    F.sprite(a, x, y)


# ====================================================================== the East End
BRICK = {"j": ("j1", "j0", "j2"), "t": ("t1", "t0", "t2"), "l": ("l1", "l0", "l2"), "x": ("x1", "x0", "x2")}


def brick(L, x0, y0, x1, y1, kind="j", seed=0, soot=True):
    base, dark, hi = BRICK[kind]
    rng = np.random.default_rng(seed)
    L.rect(x0, y0, x1, y1, base)
    for y in range(y0 + 3, y1, 4):
        L.hline(x0, x1 - 1, y, dark)
        off = 0 if (y // 4) % 2 else 4
        for x in range(x0 + off, x1, 8):
            L.vline(x, y - 3, y - 1, dark)
    for _ in range(int((x1 - x0) * (y1 - y0) / 90)):
        x, y = int(rng.integers(x0, x1)), int(rng.integers(y0, y1))
        if (y - y0) % 4 != 3:
            L.hline(x, min(x1 - 1, x + int(rng.integers(1, 4))), y, hi if rng.random() < 0.5 else dark)
    if soot:   # soot streaks running down the wall
        for _ in range(max(1, (x1 - x0) // 25)):
            sx = int(rng.integers(x0, x1))
            n = int(rng.integers(10, 40))
            m = np.zeros((L.h, L.w), bool)
            m[max(0, y0):min(L.h, y0 + n), max(0, sx):min(L.w, sx + int(rng.integers(2, 6)))] = True
            shift(L.a, m & checker(L.h, L.w, sx), -1)


def window(L, x, y, w=8, h=12, on=False, emit=None, curtain=False):
    L.rect(x - 1, y - 2, x + w + 1, y, "c2")
    L.hline(x - 1, x + w, y - 2, "c3")
    if on:
        L.rect(x, y, x + w, y + h, "f2")
        L.rect(x + 1, y + 1, x + w // 2, y + h // 2, "f3")
        if curtain:
            L.rect(x, y, x + 2, y + h, "e1")
            L.rect(x + w - 2, y, x + w, y + h, "e1")
        if emit is not None:
            emit[max(0, y):y + h, max(0, x):x + w] = True
    else:
        L.rect(x, y, x + w, y + h, "q1")
        L.px(x + 1, y + 1, "q3")
        L.px(x + 2, y + 2, "q2")
    L.vline(x + w // 2, y, y + h - 1, "w0")
    L.hline(x, x + w - 1, y + h // 2, "w0")
    L.rect(x - 1, y + h, x + w + 1, y + h + 1, "c2")


def gas_lamp(L, x, gy, h=56, emit=None):
    """A cast-iron street lamp; returns the centre of its flame."""
    L.rect(x - 3, gy - 7, x + 4, gy, "o")
    L.rect(x - 2, gy - 6, x + 3, gy, "m1")
    L.vline(x - 2, gy - 6, gy - 1, "m2")
    L.rect(x - 1, gy - h, x + 2, gy - 6, "o")
    L.vline(x, gy - h, gy - 7, "m1")
    L.hline(x - 5, x + 6, gy - h + 4, "o")
    L.px(x - 5, gy - h + 5, "o")
    L.px(x + 6, gy - h + 5, "o")
    ty = gy - h - 13
    L.hline(x, x + 1, ty - 2, "o")
    L.hline(x - 2, x + 3, ty - 1, "o")
    L.hline(x - 4, x + 5, ty, "o")
    L.rect(x - 3, ty + 1, x + 5, ty + 11, "f3")
    L.rect(x - 1, ty + 3, x + 3, ty + 9, "f4")
    for xx in (x - 4, x + 5):
        L.vline(xx, ty + 1, ty + 10, "o")
    L.vline(x + 0, ty + 1, ty + 10, "o")
    L.hline(x - 3, x + 4, ty + 11, "o")
    L.hline(x - 2, x + 3, ty + 12, "o")
    if emit is not None:
        emit[max(0, ty + 1):ty + 11, max(0, x - 3):x + 5] = True
    return x, ty + 6


def wall_lamp(L, x, y, emit=None, flip=False):
    """A lamp on an iron bracket fixed to a wall; returns the flame centre."""
    s = -1 if flip else 1
    L.line(x, y + 4, x + 6 * s, y, "o")
    L.line(x, y + 8, x + 6 * s, y + 1, "o")
    cx = x + 8 * s
    L.hline(cx - 3, cx + 3, y - 1, "o")
    L.rect(cx - 2, y, cx + 3, y + 8, "f3")
    L.rect(cx - 1, y + 2, cx + 2, y + 6, "f4")
    L.vline(cx - 3, y, y + 7, "o")
    L.vline(cx + 3, y, y + 7, "o")
    L.hline(cx - 2, cx + 2, y + 8, "o")
    if emit is not None:
        emit[y:y + 8, cx - 2:cx + 3] = True
    return cx, y + 4


SIGNS = ["LODGINGS", "PAWN", "COFFEE", "TAILOR", "OYSTERS", "GIN", "BUTCHER", "BAKER", "TOBACCO", "CHANDLER"]


def shopfront(L, x0, x1, gy, rng, sign, on=False, emit=None):
    L.rect(x0, gy - 40, x1, gy, "w1")
    fc = ["w1", "g1", "e0", "b1", "x1"][int(rng.integers(0, 5))]
    L.rect(x0, gy - 40, x1, gy - 30, fc)
    L.hline(x0, x1 - 1, gy - 41, "c2")
    L.hline(x0, x1 - 1, gy - 30, "o")
    if sign:
        ptext(L, (x0 + x1) // 2, gy - 38, sign, "y2", "o", "m")
    L.rect(x0, gy - 30, x0 + 3, gy, "c1")
    L.rect(x1 - 3, gy - 30, x1, gy, "c1")
    dx = x1 - 15
    L.rect(x0 + 5, gy - 27, dx - 2, gy - 6, "f2" if on else "q1")
    if on and emit is not None:
        emit[gy - 27:gy - 6, x0 + 5:dx - 2] = True
        L.rect(x0 + 5, gy - 27, dx - 2, gy - 22, "f3")
    for x in range(x0 + 12, dx - 3, 8):
        L.vline(x, gy - 27, gy - 7, "w0")
    L.hline(x0 + 5, dx - 3, gy - 6, "w2")
    L.rect(x0 + 4, gy - 5, dx - 1, gy, "w2")
    L.rect(dx, gy - 28, x1 - 4, gy, "w0")
    L.rect(dx + 1, gy - 27, x1 - 5, gy, "w1")
    L.rect(dx + 2, gy - 24, x1 - 6, gy - 15, "w0")
    L.px(x1 - 7, gy - 12, "y2")
    if sign == "PAWN":
        for i, (bx, by) in enumerate(((x1 + 1, gy - 50), (x1 - 3, gy - 46), (x1 + 5, gy - 46))):
            L.rect(bx - 2, by - 2, bx + 2, by + 2, "y2")
            L.px(bx - 1, by - 1, "y3")
        L.hline(x1 - 4, x1 + 5, gy - 54, "o")


def poster(L, x, y, w, h, rng, title=None):
    """A paper bill pasted to a wall, a corner torn away."""
    L.rect(x, y, x + w, y + h, "p2")
    L.rect(x + 1, y + 1, x + w - 1, y + h - 1, "p3")
    if title:
        ptext(L, x + w // 2, y + 2, title, "o", None, "m")
    for r in range(y + (11 if title else 3), y + h - 2, 3):
        L.hline(x + 2, x + 2 + int(rng.integers(w // 3, w - 4)), r, "p1")
    for k in range(4):                     # the torn corner
        L.hline(x + w - 4 + k, x + w - 1, y + h - 4 + k, "q1")


def terrace(L, x0, x1, top, gy, rng, kind="j", shop=None, lit_p=0.25, emit=None, chimneys=True, info=None,
            shabby=0.15):
    """One Victorian house front: brick, sash windows, cornice, slate roof, chimney stacks, a drainpipe,
    bills pasted on the wall, now and then a broken or boarded window."""
    brick(L, x0, top, x1, gy, kind, seed=int(rng.integers(0, 1 << 30)))
    L.rect(x0, top - 9, x1, top - 3, "q1")
    for y in range(top - 8, top - 3, 2):
        L.hline(x0, x1 - 1, y, "q2")
    L.hline(x0, x1 - 1, top - 9, "q3")
    L.rect(x0 - 1, top - 3, x1 + 1, top, "c1")
    L.hline(x0 - 1, x1, top - 3, "c3")
    if chimneys:
        for cx in (x0 + 5, x1 - 17):
            if cx + 12 > x1 + 2 or rng.random() < 0.2:
                continue
            brick(L, cx, top - 25, cx + 12, top - 9, kind, seed=int(rng.integers(0, 99)), soot=False)
            L.rect(cx - 1, top - 27, cx + 13, top - 24, "c1")
            for px in range(cx + 1, cx + 12, 4):
                L.rect(px, top - 31, px + 3, top - 27, "j2")
                L.vline(px, top - 31, top - 28, "j1")
                if info is not None and rng.random() < 0.5:
                    info.setdefault("chimneys", []).append((px + 1, top - 32))
    floor_top = gy - 44 if shop is not None else gy - 2
    bays = max(1, (x1 - x0 - 6) // 20)
    bw = (x1 - x0) / bays
    y = top + 8
    while y + 14 < floor_top - 6:
        for b in range(bays):
            wx = int(x0 + bw * b + bw / 2 - 4)
            on = rng.random() < lit_p
            window(L, wx, y, 8, 14, on=on, emit=emit, curtain=rng.random() < 0.5)
            if on and info is not None:
                info.setdefault("lit", []).append((wx, y, 8, 14))
            elif not on and rng.random() < shabby:
                if rng.random() < 0.5:      # boarded up
                    L.rect(wx, y, wx + 8, y + 14, "w1")
                    for k in range(3):
                        L.line(wx, y + 2 + k * 5, wx + 7, y + 4 + k * 4, "w0")
                        L.hline(wx, wx + 7, y + 1 + k * 5, "w2")
                else:                       # a broken pane
                    L.rect(wx + 1, y + 1, wx + 4, y + 7, "q0")
                    L.line(wx + 1, y + 1, wx + 3, y + 5, "q3")
        y += 26
    # a cast-iron drainpipe down one side, with its brackets
    dpx = x1 - 3 if rng.random() < 0.5 else x0 + 2
    L.vline(dpx, top - 3, gy - 1, "o")
    L.vline(dpx + 1, top - 3, gy - 1, "m1")
    L.rect(dpx - 1, top - 3, dpx + 3, top, "o")
    for by in range(top + 10, gy, 22):
        L.hline(dpx - 1, dpx + 2, by, "o")
    L.hline(dpx - 1, dpx + 3, gy - 1, "o")
    if shop is not None:
        shopfront(L, x0, x1, gy, rng, shop, on=rng.random() < lit_p * 2, emit=emit)
    else:
        dx = x0 + 6
        L.rect(dx - 2, gy - 30, dx + 13, gy, "c2")
        L.rect(dx, gy - 28, dx + 11, gy, "w0")
        L.rect(dx + 1, gy - 22, dx + 10, gy, "w1")
        L.rect(dx + 1, gy - 27, dx + 10, gy - 24, "q2")
        L.px(dx + 9, gy - 11, "y2")
        L.rect(dx - 3, gy - 2, dx + 14, gy, "c1")         # the doorstep
        L.hline(dx - 3, dx + 13, gy - 2, "c3")
        if x1 - x0 > 50 and rng.random() < 0.75:
            px = dx + 18 + int(rng.integers(0, max(1, x1 - x0 - 60)))
            titles = [None, None, "NOTICE", "WANTED", "LOST"]
            tt = titles[int(rng.integers(0, len(titles)))]
            pw = max(16, text_w(tt) + 6) if tt else 16
            poster(L, px, gy - 30, pw, 20, rng, tt)
            if rng.random() < 0.5:
                poster(L, px + pw + 2, gy - 26, 12, 16, rng)


def street(L, gy, x0=0, x1=None, cobbles=True):
    x1 = L.w if x1 is None else x1
    L.rect(x0, gy, x1, gy + 12, "c1")
    L.hline(x0, x1 - 1, gy, "c2")
    for y in (gy + 6,):
        L.hline(x0, x1 - 1, y, "c0")
    for x in range(x0, x1, 18):
        L.vline(x, gy + 1, gy + 5, "c0")
        L.vline(x + 9, gy + 7, gy + 11, "c0")
    L.rect(x0, gy + 12, x1, gy + 15, "c2")
    L.hline(x0, x1 - 1, gy + 12, "c3")
    L.hline(x0, x1 - 1, gy + 15, "o")
    if cobbles:
        L.rect(x0, gy + 16, x1, L.h, "m1")
        for row, y in enumerate(range(gy + 16, L.h, 4)):
            off = 3 if row % 2 else 0
            L.hline(x0, x1 - 1, y + 3, "m0")
            for x in range(x0 + off, x1, 6):
                L.vline(x, y, y + 2, "m0")
                L.px(x + 1, y, "m2")


def skyline(L, gy, x0, x1, rng, c="q2", rim=None, dome_at=None):
    """Far-off London: roofs, chimneys, church spires and (if asked) the dome of St Paul's."""
    x = x0
    while x < x1:
        w = int(rng.integers(14, 40))
        h = int(rng.integers(8, 26))
        L.rect(x, gy - h, x + w, gy, c)
        if rng.random() < 0.6:
            cx = x + int(rng.integers(2, max(3, w - 4)))
            L.rect(cx, gy - h - 6, cx + 3, gy - h, c)
        if rng.random() < 0.12:
            sx = x + w // 2
            for k in range(30):
                L.hline(sx - k // 10, sx + k // 10, gy - h - 30 + k, c)
        x += w
    if dome_at is not None:
        dx, dh = dome_at
        L.rect(dx - 26, gy - dh + 22, dx + 27, gy, c)
        L.rect(dx - 15, gy - dh + 14, dx + 16, gy - dh + 22, c)
        L.fill(ellipse_mask(L.w, L.h, dx, gy - dh + 14, 16, 14) & (np.arange(L.h)[:, None] <= gy - dh + 14), c)
        L.rect(dx - 2, gy - dh - 8, dx + 3, gy - dh + 2, c)
        L.px(dx, gy - dh - 10, c)
        L.px(dx, gy - dh - 9, c)
        for tx in (dx - 32, dx + 32):
            L.rect(tx - 4, gy - dh + 8, tx + 5, gy, c)
            L.rect(tx - 2, gy - dh, tx + 3, gy - dh + 8, c)
        if rim:
            L.fill(ellipse_mask(L.w, L.h, dx - 2, gy - dh + 13, 13, 12) & (np.arange(L.h)[:, None] <= gy - dh + 5)
                   & ~ellipse_mask(L.w, L.h, dx - 1, gy - dh + 15, 13, 13), rim)


def barrow(F, x, gy, t, moving=True, flip=False):
    """A costermonger's barrow: a box of fruit on two wheels."""
    s = -1 if flip else 1
    bx = x
    F.rect(bx, gy - 14, bx + 26, gy - 7, "w2")
    F.hline(bx, bx + 25, gy - 14, "w3")
    F.hline(bx, bx + 25, gy - 8, "w1")
    rng = np.random.default_rng(3)
    for i in range(16):
        F.px(bx + 1 + i * 3 // 2, gy - 15 - (i % 2), ["e2", "e3", "v4", "y2"][int(rng.integers(0, 4))])
    wx = bx + 13
    a = (t * 4 if moving else 0)
    for dy in range(-4, 5):
        for dx in range(-4, 5):
            r2 = dx * dx + dy * dy
            if 9 <= r2 <= 18:
                F.px(wx + dx, gy - 4 + dy, "w0")
    for k in range(2):
        ang = a + k * math.pi / 2
        F.line(wx - 3 * math.cos(ang), gy - 4 - 3 * math.sin(ang), wx + 3 * math.cos(ang), gy - 4 + 3 * math.sin(ang),
               "w1")
    hx_ = bx - 8 if s > 0 else bx + 34
    F.line(bx if s > 0 else bx + 26, gy - 9, hx_, gy - 12, "w1")


def cab(F, x, gy, t, flip=False, lamp=True):
    """A hansom cab: a trotting horse, the cab on its one pair of big wheels, the driver up behind.
    (x, gy) is the left end and the ground line; it faces right unless flipped."""
    T = Canvas(96, 60)
    g = 59
    # the wheel (rolls with the distance travelled)
    wx, wy, r = 30, g - 12, 12
    ang = (x if not flip else -x) / r
    ys, xs = np.mgrid[0:60, 0:96]
    d = np.sqrt((xs - wx) ** 2 + (ys - wy) ** 2)
    T.fill((d <= r) & (d > r - 2), "w0")
    T.fill((d <= r - 2) & (d > r - 3), "w1")
    for k in range(6):
        a = ang + k * math.pi / 3
        T.line(wx, wy, wx + (r - 2) * math.cos(a), wy + (r - 2) * math.sin(a), "w1")
    T.rect(wx - 1, wy - 1, wx + 2, wy + 2, "y1")
    # the cab body and roof
    T.fill(poly_mask(96, 60, [(14, 22), (44, 22), (46, 44), (18, 46), (12, 34)]), "q2")
    T.fill(poly_mask(96, 60, [(15, 24), (43, 24), (44, 30), (14, 30)]), "q3")
    T.rect(12, 18, 46, 23, "q1")
    T.hline(12, 45, 18, "q3")
    T.rect(38, 25, 44, 33, "b2")                  # the front window
    T.px(39, 26, "b4")
    T.line(44, 38, 72, 30, "w2")                  # the shafts
    T.line(44, 39, 72, 31, "w1")
    if lamp:
        T.rect(46, 24, 49, 29, "f3")
        T.px(47, 25, "f4")
    # the driver, perched up behind
    drv = vic("man", 0, "tophat", ("A", "N", "n"), True)
    da = drv.a[:26]
    dm = da[..., 3] > 0
    sub = T.a[0:26, 0:28]
    sub[dm] = da[..., :3][dm]
    T.m[0:26, 0:28] |= dm
    T.line(20, 16, 58, 26, "o")                   # the reins
    # the horse
    ph = t * 8 * 0.9
    T.fill(ellipse_mask(96, 60, 66, 31, 14, 7), "w1")
    T.fill(ellipse_mask(96, 60, 66, 29, 12, 4), "w2")
    T.fill(poly_mask(96, 60, [(74, 28), (80, 12), (86, 12), (82, 31)]), "w1")
    T.fill(poly_mask(96, 60, [(80, 11), (91, 17), (90, 21), (81, 16)]), "w1")
    T.line(80, 12, 74, 27, "w0")                  # mane
    T.px(82, 9, "w1")
    T.px(83, 10, "w1")
    T.px(86, 14, "o")                             # eye
    T.rect(76, 22, 82, 25, "q2")                  # collar
    T.line(53, 28, 50, 40, "w0")                  # tail
    T.line(52, 28, 49, 39, "w0")
    for i, (hx, off) in enumerate(((56, 0.0), (59, 2.0), (75, 1.0), (78, 3.0))):
        a = 0.45 * math.sin(ph + off * math.pi / 2)
        kx, ky = hx + 7 * math.sin(a), 35 + 9 * math.cos(a) * 0.9
        bend = max(0.0, math.sin(ph + off * math.pi / 2 + 1.2)) * 4
        fx, fy = kx + 1 - bend, g - max(0.0, bend * 0.7)
        c = "w0" if i in (0, 2) else "w1"
        for dx in (0, 1):
            T.line(hx + dx, 34, kx + dx, ky, c)
            T.line(kx + dx, ky, fx + dx, fy, c)
        T.hline(fx - 1, fx + 2, fy, "o")
    edge = outline_of(T.m)
    T.fill(edge, "o")
    a = np.zeros((60, 96, 4), np.uint8)
    a[..., :3] = T.a
    a[..., 3] = T.m * 255
    if flip:
        a = a[:, ::-1]
    F.sprite(a, x, gy - 59)


# ---------------------------------------------------------------------- the people of the street
class Walker:
    def __init__(self, kind, x, speed, args=(), gy_off=0, span=None):
        self.kind, self.x0, self.v, self.args, self.gy_off, self.span = kind, x, speed, args, gy_off, span

    def pos(self, t):
        x = self.x0 + self.v * t
        if self.span:
            a, b = self.span
            x = a + (x - a) % (b - a)
        return x

    def draw(self, F, t, gy, ox=0):
        x = self.pos(t) - ox
        if self.kind == "cab":
            cab(F, x, gy + self.gy_off, t, flip=self.v < 0)
            return
        if self.kind == "barrow":
            barrow(F, x, gy + self.gy_off, t, flip=self.v < 0)
            spr = vic("man", frame_of(t, 4, off=int(self.x0)), "cap", ("W", "w", "x"))
            F.sprite(spr, x - 20 if self.v > 0 else x + 22, gy + self.gy_off - spr.h + 1, self.v < 0)
            return
        still = abs(self.v) < 1
        ph = 0 if still else frame_of(t, 4, off=int(self.x0) % 4)
        if self.kind in ("man", "shadow"):
            hat = self.args[0] if self.args else "tophat"
            coat = self.args[1] if len(self.args) > 1 else ("A", "N", "n")
            spr = vic(self.kind, ph, hat, coat, still)
        elif self.kind == "woman":
            dress = self.args[0] if self.args else "plum"
            hat = self.args[1] if len(self.args) > 1 else "bun"
            spr = vic("woman", ph, dress, True, hat, still)
        elif self.kind == "pc":
            spr = vic("pc", ph, still, True)
        elif self.kind == "hound":
            spr = vic("hound", frame_of(t, 2, 6))
        else:
            spr = vic(self.kind)
        F.sprite(spr, x, gy + self.gy_off - spr.h + 1, self.v < 0)


# ====================================================================== night street (the frame for many shots)
class NightStreet:
    """A wide strip of terraces at night: gas lamps, a few lit windows, fog. Full or half resolution."""

    def __init__(self, width=W * 2, seed=1, gy=208, res=1, lamps=(90, 330, 620, 860), kind="smog", lit_p=0.18,
                 fog=0.5, base=-3, shops=0.4, moon_at=None, signs=None):
        self.res = res
        w, h = W // res, H // res
        self.w, self.h = w, h
        self.width = width
        rng = np.random.default_rng(seed)
        S = sky(kind, width, h, horizon=int(h * 0.75), sun=None)
        if moon_at:
            moon(S, moon_at[0], moon_at[1], moon_at[2])
        stars(S, np.random.default_rng(seed), width // 12, 0.0, y1=h // 2)
        self.sky = S
        L = Canvas(width, h)
        emit = np.zeros((h, width), bool)
        self.info = {}
        x = -int(rng.integers(0, 20))
        signs = list(signs or SIGNS)
        while x < width:
            bw = int(rng.integers(60, 120))
            top = int(rng.integers(int(gy * 0.25), int(gy * 0.48)))
            kd = ["j", "t", "t", "l"][int(rng.integers(0, 4))]
            shop = None
            if rng.random() < shops:
                shop = signs.pop(0) if signs else ""
                signs.append(shop)
            terrace(L, x, x + bw, top, gy, rng, kd, shop, lit_p, emit, info=self.info)
            x += bw
        street(L, gy, 0, width)
        self.lamp_xy = [gas_lamp(L, lx, gy + 4, emit=emit) for lx in lamps]
        self.land = L
        self.emit = emit
        self.gy = gy
        self.kmap = light_map(h, width, [(x_, y_, 78) for x_, y_ in self.lamp_xy], base=base, top=1, sy=0.85)
        self.fog = Fog(w, h, seed + 7) if fog else None
        self.fog_d = fog
        lit_w = self.info.get("lit", [])
        r2 = np.random.default_rng(seed + 3)
        self.shadows = [lit_w[i] + (r2.random() * 6.28, 0.25 + 0.3 * r2.random())
                        for i in r2.permutation(len(lit_w))[:max(1, len(lit_w) // 4)]] if lit_w else []

    def frame(self, t, ox=0, people=(), extra=None, fog=None, drift=6.0, light=True):
        ox = int(ox)
        F = Canvas(self.w, self.h)
        F.paste(self.sky, ox // 4, 0)
        for cx, cy in self.info.get("chimneys", []):
            if -20 < cx - ox < self.w + 20:
                smoke(F, cx - ox, cy, t + cx * 0.13, n=5, c=("q3", "q2", "q2"))
        F.paste(self.land, ox, 0)
        # people moving about behind the lit windows: a dark head and shoulders crossing the glass
        for wx, wy, ww, wh, ph, sp in self.shadows:
            x = wx - ox
            if not -10 < x < self.w + 10:
                continue
            u = (t * sp + ph) % 2.0
            if u > 1:
                continue
            cx = int(x - 4 + u * (ww + 8))
            for yy in range(wy + 3, wy + wh):
                half = 2 if yy < wy + 7 else 4
                for xx in range(cx - half, cx + half + 1):
                    if x <= xx < x + ww and xx != x + ww // 2 and yy != wy + wh // 2:
                        F.px(xx, yy, "f0" if yy > wy + 6 or abs(xx - cx) < 2 else "f1")
        Sp = Canvas(self.w, self.h)
        for p in people:
            p.draw(Sp, t, self.gy, ox)
        if extra:
            extra(Sp, t, ox)
        F.a[Sp.m] = Sp.a[Sp.m]
        if light:
            lit(F, self.kmap[:, ox:ox + self.w], self.emit[:, ox:ox + self.w], Sp.m)
            self.reflections(F, t, ox)
        d = self.fog_d if fog is None else fog
        if self.fog is not None and d > 0:
            self.fog.apply(F, ox + t * drift, d, self.kmap[:, ox:ox + self.w])
        return F


def _reflections(self, F, t, ox):
    """Each gas lamp laid on the wet cobbles as a column of shivering horizontal dashes."""
    y0 = self.gy + 17
    rng = np.random.default_rng(7)
    for lx, ly in self.lamp_xy:
        x = lx - ox
        if not -12 < x < self.w + 12:
            continue
        n = F.h - y0
        jit = rng.random(64)
        for k in range(0, n, 2):
            yy = y0 + k + (1 if (k // 2) % 3 == 1 else 0)
            u = k / max(1, n)
            ph = int(t * 8)
            if (k // 2 + ph) % 5 == 0 and u > 0.15:
                continue
            half = max(0, int(round((3.2 - 2.4 * u) * (0.6 + 0.6 * jit[(k // 2 + ph) % 64]))))
            wob = int(round(1.0 * math.sin(yy * 0.7 + t * 3)))
            cx = x + wob
            core = "f4" if u < 0.3 else "f3"
            edge = "f3" if u < 0.3 else "f2"
            for dx in range(-half, half + 1):
                if abs(dx) == half and half > 0:
                    F.px(cx + dx, yy, edge)
                else:
                    F.px(cx + dx, yy, core if abs(dx) <= max(0, half - 2) else edge)


NightStreet.reflections = _reflections


# ====================================================================== views: intro
class IntroStreetView:
    """London at night, 1888: a slow pan along a foggy street; a few late walkers; the year typed in."""

    def __init__(self, secs):
        self.secs = secs
        self.st = NightStreet(W * 2, seed=4, lamps=(70, 300, 540, 800), moon_at=(300, 40, 9), fog=0.55)
        self.people = [Walker("woman", 120, 9, ("plum", "bun")), Walker("man", 460, -11, ("bowler",)),
                       Walker("pc", 20, 13), Walker("woman", 700, -8, ("green", "bonnet")),
                       Walker("man", 300, 12, ("cap", ("W", "w", "x"))), Walker("cab", 560, -34, gy_off=26)]

    def draw(self, t):
        ox = 30 + t * 12
        F = self.st.frame(t, ox, self.people)
        n = typed_n(t, 0.6, 12)
        ptext(F, W // 2, 22, "LONDON, 1888", "n3", "o", "m", k=2, n=n)
        return F.a

    def focus(self, t):
        return 250.0


class CandleRow:
    """Five candles in the dark, lit one at a time; optionally five cameo portraits with names."""

    NAMES = [("MARY ANN", "NICHOLS", "31 AUG"), ("ANNIE", "CHAPMAN", "8 SEP"), ("ELIZABETH", "STRIDE", "30 SEP"),
             ("CATHERINE", "EDDOWES", "30 SEP"), ("MARY JANE", "KELLY", "9 NOV")]
    HATS = ["bun", "bonnet", "bun", "bonnet", "bun"]

    def __init__(self, t_light, cameos=False, t_names=None, label=None, t_label=0.0, dates=False):
        self.t_light = t_light
        self.cameos = cameos
        self.t_names = t_names
        self.label, self.t_label = label, t_label
        self.dates = dates
        L = Canvas(W, H, fill="l2")
        for y in range(0, 196, 12):           # dressed stone blocks
            L.hline(0, W - 1, y, "l1")
            for x in range((y // 12) % 2 * 20, W, 40):
                L.vline(x, y + 1, y + 11, "l1")
                L.hline(x + 1, x + 38, y + 1, "l3")
        # a stone ledge
        L.rect(0, 196, W, 204, "c1")
        L.hline(0, W - 1, 196, "c2")
        L.rect(0, 204, W, H, "q1")
        for x in range(0, W, 40):
            L.vline(x, 197, 203, "c0")
        if cameos:
            for i in range(5):
                cx = 48 + i * 96
                self._cameo(L, cx, 86, i)
        self.bg = L
        self.xs = [48 + i * 96 for i in range(5)]

    def _cameo(self, L, cx, cy, i):
        rx, ry = 26, 33
        o = ellipse_mask(W, H, cx, cy, rx + 3, ry + 3)
        L.fill(o, "y1")
        L.fill(ellipse_mask(W, H, cx, cy, rx + 2, ry + 2) & checker(H, W), "y2")
        L.fill(ellipse_mask(W, H, cx, cy, rx + 1, ry + 1), "y0")
        L.fill(ellipse_mask(W, H, cx, cy, rx, ry), "p3")
        L.fill(ellipse_mask(W, H, cx - 4, cy - 6, rx - 8, ry - 10) & checker(H, W), "p4")
        spr = grid(woman(0, "grey", True, self.HATS[i], True))
        a = spr.a[:24]
        big = a.repeat(2, 0).repeat(2, 1)
        sil = np.zeros_like(big)
        sil[..., :3] = C["w0"]
        sil[..., 3] = big[..., 3]
        m = ellipse_mask(W, H, cx, cy, rx, ry)
        tmp = Canvas(W, H)
        tmp.sprite(sil, cx - 14, cy + ry - big.shape[0] + 1)
        sel = tmp.m & m
        L.a[sel] = tmp.a[sel]

    def draw(self, t, names_all=False):
        F = self.bg.copy()
        lamps = []
        emit = np.zeros((H, W), bool)
        for i, x in enumerate(self.xs):
            on = t >= self.t_light[i]
            self._candle(F, x, 196, t + i * 0.37, on, emit)
            if on:
                grow = clamp01((t - self.t_light[i]) / 0.5)
                lamps.append((x, 168, 30 + 58 * ease_out(grow)))
                if self.cameos:
                    lamps.append((x, 92, 20 + 40 * ease_out(grow)))
        k = light_map(H, W, lamps, base=-4, top=0, sy=0.9) if lamps else np.full((H, W), -4, np.int32)
        lit(F, k, emit)
        if self.t_names is not None:
            for i, x in enumerate(self.xs):
                tn = self.t_names[i]
                if names_all or t >= tn:
                    a, b, d = self.NAMES[i]
                    n = 99 if names_all else typed_n(t, tn, 24)
                    ptext(F, x, 214, a, "p4", "o", "m", n=n)
                    ptext(F, x, 224, b, "p4", "o", "m", n=max(0, n - len(a)))
                    if self.dates:
                        ptext(F, x, 236, d, "p2", "o", "m", n=max(0, n - len(a) - len(b)))
        if self.label and t >= self.t_label:
            ptext(F, W // 2, 26, self.label, "p3", "o", "m", n=typed_n(t, self.t_label, 22))
        return F.a

    @staticmethod
    def _candle(F, x, gy, t, on, emit):
        F.rect(x - 7, gy - 3, x + 8, gy, "m1")
        F.hline(x - 7, x + 7, gy - 3, "m2")
        F.rect(x - 4, gy - 27, x + 4, gy - 3, "n2")
        F.vline(x - 4, gy - 27, gy - 4, "n3")
        F.vline(x - 3, gy - 27, gy - 4, "n3")
        F.vline(x + 3, gy - 27, gy - 4, "n1")
        F.rect(x - 4, gy - 28, x + 4, gy - 26, "n3")
        F.vline(x + 2, gy - 27, gy - 21, "n3")
        F.vline(x, gy - 31, gy - 28, "o")
        for dx, n in ((-4, 5), (-1, 3), (3, 7)):      # wax runs
            F.vline(x + dx, gy - 27, gy - 27 + n, "n4" if dx < 0 else "n3")
        if on:
            for dy in range(-9, 10):
                for dx in range(-7, 8):
                    rr = math.hypot(dx, dy * 0.8)
                    if 4 < rr < 8 and BAYER[(gy + dy) % 4, (x + dx) % 4] < 0.32 * (8 - rr) / 4:
                        F.px(x + dx, gy - 34 + dy, "f2")
                        emit[gy - 34 + dy, x + dx] = True
            fl = [0, 1, 0, -1][int(t * 9) % 4]
            sh = ["..f..", ".fff.", ".fFf.", "fFYFf", "fFYFf", ".fFf.", "..f.."]
            spr = grid(sh, f="f2", F="f3", Y="f4")
            F.sprite(spr, x - 2 + (1 if fl > 0 else 0), gy - 38 + (1 if fl < 0 else 0))
            emit[gy - 39:gy - 30, x - 3:x + 4] = True


class FogFigureView:
    """The killer: only ever a black shape. He stands under a gas lamp in the fog, then walks away into it.
    Drawn at half size, shown at 2x."""

    def __init__(self, secs, t_walk, t_q=None, figure_x=84):
        self.secs, self.t_walk, self.t_q = secs, t_walk, t_q
        w, h = W // 2, H // 2
        self.w, self.h = w, h
        gy = 112
        S = sky("smog", w, h, horizon=100, sun=None)
        L = Canvas(w, h)
        L.paste(S)
        rng = np.random.default_rng(12)
        emit = np.zeros((h, w), bool)
        brick(L, 0, 26, 112, gy, "t", 3)
        L.rect(0, 18, 112, 26, "q1")
        L.hline(0, 111, 18, "q3")
        L.rect(0, 23, 113, 26, "c1")
        window(L, 20, 40, 10, 16, on=True, emit=emit, curtain=True)
        window(L, 66, 40, 10, 16, on=False)
        L.rect(36, gy - 34, 54, gy, "c2")
        L.rect(38, gy - 32, 52, gy, "w0")
        L.rect(39, gy - 30, 51, gy, "w1")
        L.rect(112, 0, 124, gy, "t0")       # a corner, then a passage into darkness
        brick(L, 124, 40, w, gy, "j", 5)
        L.rect(124, 32, w, 40, "q1")
        L.rect(150, gy - 46, 196, gy, "q0")    # archway
        L.fill(ellipse_mask(w, h, 173, gy - 46, 23, 12) & (np.arange(h)[:, None] < gy - 46), "q0")
        street(L, gy, 0, w)
        self.lamp = gas_lamp(L, 128, gy + 3, h=50, emit=emit)
        self.bg, self.emit, self.gy = L, emit, gy
        self.k = light_map(h, w, [(self.lamp[0], self.lamp[1], 92)], base=-3, top=1, sy=0.8)
        self.fog = Fog(w, h, 21, low=0.8)
        self.fx = figure_x

    def draw(self, t):
        F = self.bg.copy()
        Sp = Canvas(self.w, self.h)
        tw = t - self.t_walk
        if tw < 0:
            spr = vic("shadow", 0, "tophat", ("A", "N", "n"), True)
            x = self.fx
            u = 1.0
        else:
            spr = vic("shadow", frame_of(tw, 4), "tophat", ("A", "N", "n"), False)
            x = self.fx + tw * 9
            u = 1 - clamp01((tw - 1.2) / 2.2)
        dither_sprite(Sp, spr, x, self.gy - spr.h + 2, u)
        F.a[Sp.m] = Sp.a[Sp.m]
        lit(F, self.k, self.emit, Sp.m)
        dens = 0.45 + 0.25 * clamp01(tw / 3) if tw > 0 else 0.45
        self.fog.apply(F, t * 5, dens, self.k)
        if self.t_q is not None and t >= self.t_q:
            n = typed_n(t, self.t_q, 3)
            for i in range(min(3, n)):
                ptext(F, 186 + i * 14, 50 + (i % 2) * 8, "?", "q4", None, "m", k=2)
        return up(F.a, 2)

    def focus(self, t):
        return 2.0 * (self.fx + 14 + max(0.0, t - self.t_walk) * 9 * 0.5)


@register("intro")
class Intro(PxSet):
    def build(self):
        t1 = self.w(0, "five", lead=0.6)
        t2 = self.w(1, "killer", lead=0.5)
        street_v = IntroStreetView(t1 + 0.6)
        tl = [0.5 + 0.42 * i for i in range(5)]
        candles = CandleRow(tl, label="31 AUG - 9 NOV 1888", t_label=2.0)
        fig = FogFigureView(self.dur - t2, self.w(1, "century", lead=0.4) - t2, self.w(1, "arguing", lead=0.2) - t2)
        self.shots = [
            Shot(0.0, street_v.draw, focus=street_v.focus),
            Shot(t1, lambda t: candles.draw(t - t1), focus=lambda t: 240.0),
            Shot(t2, lambda t: fig.draw(t - t2), focus=lambda t: fig.focus(t - t2)),
        ]
        tt = t2 + 1.6
        self.thumb = (tt, (0.0, 48.0, 320.0, 228.0), 52)


# ====================================================================== views: streets
class HighStreetView:
    """Whitechapel High Street at dusk: crowds and barrows, and far off, the dome of St Paul's."""

    def __init__(self, secs, t_city):
        self.secs, self.t_city = secs, t_city
        width = W + 260
        rng = np.random.default_rng(31)
        S = sky("dusk", width, H, horizon=200, sun=None)
        skyline(S, 150, 0, width, rng, "q2", dome_at=(600, 70))
        skyline(S, 162, 0, width, np.random.default_rng(5), "q1")
        self.sky = S
        L = Canvas(width, H)
        emit = np.zeros((H, width), bool)
        x = -10
        signs = ["PAWN", "LODGINGS", "OYSTERS", "COFFEE", "TAILOR", "GIN"]
        while x < 470:
            bw = int(rng.integers(70, 110))
            top = int(rng.integers(56, 92))
            terrace(L, x, x + bw, top, 206, rng, ["j", "t", "l"][int(rng.integers(0, 3))], signs.pop(0), 0.3, emit)
            x += bw
        street(L, 206, 0, width)
        gas_lamp(L, 230, 210, emit=emit)
        gas_lamp(L, 520, 210, emit=emit)
        self.land = L
        self.emit = emit
        self.k = np.full((H, width), -1, np.int32)
        self.k[:, :] = -1
        span = (-80, width + 40)
        self.people = [Walker("woman", 40, 10, ("plum",), span=span), Walker("man", 200, -12, ("cap", ("W", "w", "x")), span=span),
                       Walker("barrow", 330, 8, span=span, gy_off=10), Walker("woman", 520, -9, ("green", "bonnet"), span=span),
                       Walker("man", 120, 14, ("bowler",), span=span), Walker("woman", 300, 7, ("brown",), span=span),
                       Walker("man", 640, -10, ("tophat",), span=span), Walker("woman", 0, -11, ("blue", "bonnet"), span=span),
                       Walker("man", 420, 9, ("cap", ("A", "N", "n")), span=span, gy_off=1),
                       Walker("cab", 700, -30, span=(-120, width + 60), gy_off=30)]

    def draw(self, t):
        pan = ease(clamp01((t - self.t_city + 2.4) / 2.6))
        ox = int(20 + 200 * pan)
        F = Canvas(W, H)
        F.paste(self.sky, ox // 2, 0)
        F.paste(self.land, ox, 0)
        for i in range(6):
            smoke(F, 40 + i * 90 - ox % 90, 40 + (i * 13) % 30, t + i, n=4, c=("q3", "q2", "q2"))
        Sp = Canvas(W, H)
        for p in self.people:
            p.draw(Sp, t, 206, ox)
        F.a[Sp.m] = Sp.a[Sp.m]
        lit(F, self.k[:, ox:ox + W], self.emit[:, ox:ox + W], Sp.m)
        if t > 0.8:
            ptext(F, 120 - ox // 2, 20, "WHITECHAPEL", "p4", "o", "m", k=2, n=typed_n(t, 0.8, 18))
        if t > self.t_city:
            n = typed_n(t, self.t_city, 18)
            dx = 600 - ox // 2
            ptext(F, dx, 40, "THE CITY", "y3", "o", "m", n=n)
            if n > 6:
                F.vline(dx, 50, 62, "y3")
                F.hline(dx - 2, dx + 2, 60, "y3")
                F.hline(dx - 1, dx + 1, 61, "y3")
        return F.a

    def focus(self, t):
        return 200.0 + 100 * ease(clamp01((t - self.t_city + 2.4) / 2.6))


class LodgingView:
    """A common lodging house: rows of narrow beds under one lamp. Half size, shown at 2x."""

    def __init__(self, secs, t_price):
        self.secs, self.t_price = secs, t_price
        w, h = W // 2, H // 2
        L = Canvas(w, h, fill="l2")
        for y in range(0, 92, 6):
            L.hline(0, w - 1, y, "l1")
        L.rect(0, 92, w, h, "w1")
        for y in range(94, h, 5):
            L.hline(0, w - 1, y, "w0")
        L.rect(0, 88, w, 92, "w0")
        emit = np.zeros((h, w), bool)
        # a sign on the wall
        L.rect(70, 12, 170, 34, "p2")
        L.rect(71, 13, 169, 33, "p3")
        ptext(L, 120, 16, "BEDS", "o", None, "m")
        ptext(L, 120, 25, "4D A NIGHT", "e1", None, "m")
        # a window high up
        window(L, 200, 16, 16, 22, on=False)
        # two rows of narrow box beds
        self.beds = []
        for row, (gy, x0, sc) in enumerate(((104, 6, 1), (128, -14, 1))):
            for i in range(7):
                bx = x0 + i * 36
                L.rect(bx, gy - 10, bx + 32, gy, "w2")
                L.hline(bx, bx + 31, gy - 10, "w3")
                L.rect(bx + 1, gy - 9, bx + 31, gy - 6, "n1")
                L.vline(bx, gy - 14, gy, "w1")
                L.vline(bx + 31, gy - 14, gy, "w1")
                L.rect(bx, gy, bx + 3, gy + 3, "w0")
                L.rect(bx + 29, gy, bx + 32, gy + 3, "w0")
                self.beds.append((bx + 3, gy - 16))
        lx, ly = 40, 50
        L.vline(lx, 0, ly - 6, "o")
        L.hline(lx - 3, lx + 3, ly - 6, "o")
        L.rect(lx - 2, ly - 5, lx + 3, ly + 1, "f3")
        L.vline(lx - 3, ly - 5, ly, "o")
        L.vline(lx + 3, ly - 5, ly, "o")
        emit[ly - 5:ly + 1, lx - 2:lx + 3] = True
        self.bg, self.emit = L, emit
        self.k = light_map(h, w, [(lx, ly, 150)], base=-3, top=0, sy=1.0)
        self.w, self.h = w, h

    def draw(self, t):
        F = self.bg.copy()
        sl = vic("sleeper")
        for i, (bx, by) in enumerate(self.beds):
            if i % 5 == 3:
                continue
            breath = 1 if math.sin(t * 2 + i * 1.7) > 0.6 else 0
            F.sprite(sl, bx, by + 1 - breath * 0)
            if breath:
                F.hline(bx + 9, bx + 20, by + 3, "m2")
        lit(F, self.k, self.emit)
        if t >= self.t_price:
            u = ease_out(clamp01((t - self.t_price) / 0.4))
            cx, cy = 120, 64 - int(6 * (1 - u))
            m = ellipse_mask(self.w, self.h, cx, cy, 13, 13)
            F.fill(m, "y1")
            F.fill(ellipse_mask(self.w, self.h, cx, cy, 11, 11), "y2")
            F.fill(ellipse_mask(self.w, self.h, cx - 3, cy - 3, 5, 5) & checker(self.h, self.w), "y3")
            ptext(F, cx, cy - 3, "4D", "y0", None, "m")
        return up(F.a, 2)


class NightPavementView:
    """Midnight: those with no bed money keep walking; one sits in a doorway; a constable passes.
    Half size, shown at 2x, so the people are big enough to read."""

    def __init__(self, secs):
        self.st = NightStreet(W // 2 + 110, seed=9, gy=104, res=2, lamps=(48, 200, 318), fog=0.3, lit_p=0.12,
                              base=-3, signs=["LODGINGS", "PAWN", "COFFEE"])
        self.people = [Walker("woman", 14, 5, ("brown", "bun")), Walker("pc", 290, -7),
                       Walker("huddled", 132, 0)]

    def draw(self, t):
        ox = int(6 + t * 4)
        F = self.st.frame(t, ox, self.people)
        return up(F.a, 2)


def _edges(idx):
    """Pixels where an integer index field changes from the pixel above or to the left."""
    e = np.zeros(idx.shape, bool)
    e[1:] |= idx[1:] != idx[:-1]
    e[:, 1:] |= idx[:, 1:] != idx[:, :-1]
    return e


class Court:
    """A narrow court seen end-on, in true perspective. World units: the court is 2 wide (walls at X=+-1),
    the eye is 1 above the ground, the walls are `top` high, the far wall is at depth `zfar`.
    Screen: x - vx = f X / Z, y - vy = f Y / Z (Y down)."""

    def __init__(self, vx=240, vy=150, f=240.0, eye=1.0, top=3.2, zfar=6.0):
        self.vx, self.vy, self.f, self.eye, self.top, self.zfar = vx, vy, f, eye, top, zfar

    def at(self, X, Y, Z):
        return self.vx + self.f * X / Z, self.vy + self.f * Y / Z

    def paint(self, L, walls=("j", "t"), seed=0):
        vx, vy, f = self.vx, self.vy, self.f
        ys, xs = np.mgrid[0:L.h, 0:L.w].astype(np.float32)
        rng = np.random.default_rng(seed)
        noise = rng.random((L.h, L.w))
        masks = {}
        # ground (Y = eye)
        with np.errstate(divide="ignore"):
            Zg = f * self.eye / np.maximum(ys - vy, 0.01)
        Xg = (xs - vx) * Zg / f
        gm = (ys > vy) & (np.abs(Xg) <= 1) & (Zg <= self.zfar)
        fx, fz = np.floor(Xg / 0.5 + 0.5 * (np.floor(Zg / 0.6) % 2)), np.floor(Zg / 0.6)
        img = np.where((fx + fz) % 2 == 0, 0, 1)
        img[_edges(fx.astype(np.int64) * 1000 + fz.astype(np.int64))] = 2
        img[noise < 0.04] = 3
        cols = np.array([C["c1"], C["c2"], C["c0"], C["c3"]], np.uint8)
        L.a[gm] = cols[img][gm]
        L.m[gm] = True
        masks["ground"] = gm
        # side walls (X = -1 left, +1 right)
        for side, kind in zip((-1, 1), walls):
            base, dark, hi = BRICK[kind]
            dx = (xs - vx) * side
            Z = f / np.maximum(dx, 0.01)
            Y = (ys - vy) * Z / f
            m = (dx > 0) & (Z <= self.zfar) & (Y <= self.eye) & (Y >= self.eye - self.top)
            row = np.floor(Y / 0.05)
            colz = np.floor(Z / 0.11 + 0.5 * (row % 2))
            course_px = f * 0.05 / Z
            joint_px = f * 0.11 / (Z * Z)
            img = np.zeros(m.shape, np.int64)
            img[_edges(row.astype(np.int64)) & (course_px >= 2.5)] = 1
            img[_edges(colz.astype(np.int64)) & (joint_px >= 3) & (course_px >= 2.5)] = 1
            img[(noise < 0.05) & (img == 0)] = 2
            img[(course_px < 2.5) & ((ys.astype(int) + xs.astype(int)) % 3 == 0)] = 1
            cols = np.array([C[base], C[dark], C[hi]], np.uint8)
            L.a[m] = cols[img][m]
            L.m[m] = True
            masks[side] = (m, Y, Z)
        # far wall
        x0, y0 = self.at(-1, self.eye - self.top, self.zfar)
        x1, y1 = self.at(1, self.eye, self.zfar)
        brick(L, int(x0), int(y0), int(x1) + 1, int(y1) + 1, "t", seed + 3)
        self.far = (int(x0), int(y0), int(x1) + 1, int(y1) + 1)
        self.masks = masks
        return masks

    def window(self, L, side, z0, z1, y0, y1, on=False, emit=None):
        m, Y, Z = self.masks[side]
        wm = m & (Z >= z0) & (Z <= z1) & (Y >= y0) & (Y <= y1)
        L.fill(wm, "f2" if on else "q1")
        if on and emit is not None:
            emit |= wm
        zm, ym = (z0 + z1) / 2, (y0 + y1) / 2
        xa, _ = self.at(side, 0, zm)
        L.fill(wm & (np.abs(np.arange(L.w)[None, :] - xa) < 0.6), "w0")
        _, ya = self.at(side, ym, zm)
        L.fill(wm & (np.abs(Y - ym) < 0.012 * zm), "w0")
        L.fill(m & (Z >= z0 - 0.02) & (Z <= z1 + 0.02) & (Y > y1) & (Y <= y1 + 0.06), "c2")
        L.fill(m & (Z >= z0 - 0.02) & (Z <= z1 + 0.02) & (Y < y0) & (Y >= y0 - 0.06), "c1")


class AlleyView:
    """A narrow court seen end-on: walls closing in, one lamp on a bracket, the fog rolling in."""

    def __init__(self, secs, t_fog):
        self.secs, self.t_fog = secs, t_fog
        L = sky("smog", W, H, horizon=60, sun=None)
        emit = np.zeros((H, W), bool)
        ct = Court()
        ct.paint(L, ("j", "t"), seed=4)
        for side, ws in ((-1, ((1.3, 1.7, -1.3, -0.5), (2.4, 2.9, -1.3, -0.5), (3.8, 4.3, -1.3, -0.5))),
                         (1, ((1.1, 1.5, -1.8, -0.8), (2.0, 2.4, -1.8, -0.8), (3.3, 3.7, -1.8, -0.8)))):
            for i, (z0, z1, y0, y1) in enumerate(ws):
                ct.window(L, side, z0, z1, y0, y1, on=(side == 1 and i == 2), emit=emit)
        x0, y0, x1, y1 = ct.far
        L.rect(x0 + 30, y1 - 26, x0 + 44, y1, "q0")
        window(L, x0 + 10, y0 + 30, 8, 12)
        window(L, x0 + 58, y0 + 30, 8, 12)
        lx, ly = ct.at(-1, -0.5, 2.0)
        self.lamp = wall_lamp(L, int(lx), int(ly), emit=emit)
        rx, ry = ct.at(1, -0.6, 4.2)
        lamp2 = wall_lamp(L, int(rx), int(ry), emit=emit, flip=True)
        self.bg, self.emit = L, emit
        self.k = light_map(H, W, [(self.lamp[0], self.lamp[1], 170), (lamp2[0], lamp2[1], 90)], base=-3, top=1, sy=0.7)
        self.fog = Fog(W, H, 33, low=0.9, scale=1.4)

    def draw(self, t):
        F = self.bg.copy()
        lit(F, self.k, self.emit)
        d = 0.15 + 0.85 * ease(clamp01((t - self.t_fog + 1.0) / 3.5))
        self.fog.apply(F, t * 10, d, self.k)
        return F.a


@register("streets")
class Streets(PxSet):
    def build(self):
        t1 = self.w(1, "thousands", lead=0.5)
        t2 = self.w(1, "those", lead=0.3)
        t3 = self.w(2, "the", lead=0.3)
        hs = HighStreetView(t1 + 0.6, self.w(0, "richest", lead=0.3))
        lod = LodgingView(t2 - t1 + 0.6, self.w(1, "fourpence", lead=0.2) - t1)
        pav = NightPavementView(t3 - t2 + 0.6)
        al = AlleyView(self.dur - t3, self.w(2, "fog") - t3)
        self.shots = [
            Shot(0.0, hs.draw, focus=hs.focus),
            Shot(t1, lambda t: lod.draw(t - t1), focus=lambda t: 240.0),
            Shot(t2, lambda t: pav.draw(t - t2), focus=lambda t: 200.0),
            Shot(t3, lambda t: al.draw(t - t3), focus=lambda t: 240.0),
        ]


# ====================================================================== paper, ink and desks
def paper(F, x0, y0, x1, y1, seed=0, tone=("p2", "p3", "p4"), shadow=True):
    rng = np.random.default_rng(seed)
    if shadow:
        F.rect(x0 + 2, y0 + 2, x1 + 2, y1 + 2, "o")
    F.rect(x0, y0, x1, y1, tone[1])
    F.hline(x0, x1 - 1, y0, tone[2])
    F.vline(x0, y0, y1 - 1, tone[2])
    F.hline(x0, x1 - 1, y1 - 1, tone[0])
    F.vline(x1 - 1, y0, y1 - 1, tone[0])
    my = (y0 + y1) // 2
    for x in range(x0 + 1, x1 - 1):
        if (x + my) % 2 == 0:
            F.px(x, my, tone[0])
    for _ in range((x1 - x0) * (y1 - y0) // 160):
        F.px(int(rng.integers(x0 + 1, x1 - 1)), int(rng.integers(y0 + 1, y1 - 1)), tone[0])


def hand(F, x0, y0, width, nlines, n, c="o", seed=0, lh=8, indent=0):
    """Joined-up handwriting, illegible at this size: n characters revealed so far."""
    rng = np.random.default_rng(seed)
    per = max(1, width // 4)
    k = 0
    for li in range(nlines):
        y = y0 + li * lh
        start = indent if li == 0 else 0
        end = per - int(rng.integers(0, 6)) if li < nlines - 1 else per // 2
        for i in range(start, end):
            hts = [int(v) for v in rng.integers(1, 4, 3)]
            asc = rng.random() < 0.18
            space = rng.random() < 0.16
            if k >= n:
                return
            k += 1
            if space:
                continue
            x = x0 + i * 4
            for j in range(3):
                hh = hts[j] + (2 if asc and j == 1 else 0)
                F.vline(x + j, y - hh + 1, y, c)
            F.px(x + 3, y, c)


def envelope(F, x, y, w=16, h=10, seed=0, stamp=True):
    F.rect(x + 1, y + 1, x + w + 1, y + h + 1, "o")
    F.rect(x, y, x + w, y + h, "p3")
    F.hline(x, x + w - 1, y, "p4")
    for i in range(w // 2):
        F.px(x + i, y + min(h - 1, i * h // w), "p2")
        F.px(x + w - 1 - i, y + min(h - 1, i * h // w), "p2")
    if stamp:
        F.rect(x + w - 4, y + 1, x + w - 1, y + 4, "z2")
    rng = np.random.default_rng(seed)
    for r in range(2):
        F.hline(x + 3, x + 3 + int(rng.integers(4, w - 6)), y + h - 4 + r * 2, "w1")


def desk(F, x0, x1, y, w=None):
    F.rect(x0, y, x1, F.h, "w2")
    F.hline(x0, x1 - 1, y, "w3")
    F.hline(x0, x1 - 1, y + 1, "w4")
    for x in range(x0 + 5, x1, 23):
        F.hline(x, x + 12, y + 6, "w1")


def oil_lamp(F, x, y, t, emit=None):
    """A desk oil lamp: brass foot, glass chimney, flame. (x, y) is the foot."""
    F.rect(x - 4, y - 2, x + 5, y, "y1")
    F.hline(x - 4, x + 4, y - 2, "y2")
    F.rect(x - 2, y - 7, x + 3, y - 2, "y1")
    F.rect(x - 3, y - 11, x + 4, y - 7, "y2")
    F.px(x - 2, y - 10, "y3")
    F.rect(x - 2, y - 21, x + 3, y - 11, "b4")
    F.vline(x - 2, y - 21, y - 12, "b5")
    fl = [0, 1, 0, -1][int(t * 9) % 4]
    F.rect(x - 1, y - 18 + (1 if fl < 0 else 0), x + 2, y - 12, "f3")
    F.vline(x, y - 17, y - 13, "f4")
    if emit is not None:
        emit[y - 21:y - 11, x - 2:x + 3] = True
    return x, y - 15


def stamp_text(F, cx, cy, s, c="z2", k=1, u=1.0):
    """A rubber-stamp label: a box with text, thumped down (u: 0->1 drop)."""
    if u <= 0:
        return
    tw = text_w(s, k)
    k2 = k
    x0, y0 = cx - tw // 2 - 3 * k2, cy - 3 * k2 - 3
    x1, y1 = cx + tw // 2 + 3 * k2 + 1, cy + 4 * k2 + 3
    for r in range(k2):
        F.hline(x0 + r, x1 - r, y0 + r, c)
        F.hline(x0 + r, x1 - r, y1 - r, c)
        F.vline(x0 + r, y0 + r, y1 - r, c)
        F.vline(x1 - r, y0 + r, y1 - r, c)
    ptext(F, cx, cy - 3 * k2 + (1 if k2 == 1 else 0), s, c, None, "m", k=k2)


# ====================================================================== views: the five
class PapersView:
    """A century of newspapers dropping onto a pile, one per decade or two. Half size, shown at 2x."""

    YEARS = ["1888", "1908", "1938", "1959", "1988", "2008"]

    def __init__(self, secs):
        self.secs = secs
        w, h = W // 2, H // 2
        self.w, self.h = w, h
        L = Canvas(w, h, fill="w1")
        for y in range(0, h, 9):
            L.hline(0, w - 1, y, "w0")
        self.bg = L

    def _page(self, F, x, y, yr, i):
        pw, ph = 112, 80
        paper(F, x, y, x + pw, y + ph, seed=i, tone=("p1", "p2", "p3"))
        F.rect(x + 4, y + 3, x + pw - 4, y + 13, "p3")
        ptext(F, x + pw // 2, y + 5, "EAST LONDON " + ("POST" if i % 2 else "NEWS"), "o", None, "m")
        F.hline(x + 4, x + pw - 5, y + 14, "o")
        ptext(F, x + 6, y + 16, yr, "o", None)
        F.hline(x + 4, x + pw - 5, y + 24, "o")
        F.rect(x + 6, y + 27, x + pw - 6, y + 33, "o")
        for c in range(3):
            hand(F, x + 6 + c * 34, y + 41, 30, 4, 999, "p0", seed=i * 7 + c, lh=9)

    def draw(self, t):
        F = self.bg.copy()
        for i, yr in enumerate(self.YEARS):
            t0 = i * 0.65
            if t < t0:
                break
            u = ease_out(clamp01((t - t0) / 0.35))
            x = 60 + [0, 8, -6, 10, -3, 5][i]
            y = int(28 + [0, 3, -2, 4, 1, 0][i] - 110 * (1 - u))
            self._page(F, x, y, yr, i)
        return up(F.a, 2)


class HistorianView:
    """A historian among the records: registers, census sheets, and in time a book.
    Painted at half size and framed at a third (160x90 window shown at 3x)."""

    def __init__(self, secs, t_book):
        self.secs, self.t_book = secs, t_book
        w, h = W // 2, H // 2
        self.w, self.h = w, h
        L = Canvas(w, h, fill="x1")
        rng = np.random.default_rng(5)
        for sy in range(30, 100, 16):
            L.rect(0, sy + 12, w, sy + 14, "w1")
            L.hline(0, w - 1, sy + 12, "w3")
            x = 2
            while x < w:
                bw = int(rng.integers(2, 5))
                bh = int(rng.integers(8, 12))
                c = ["e0", "w2", "g2", "b1", "x2", "e1", "w3"][int(rng.integers(0, 7))]
                L.rect(x, sy + 12 - bh, x + bw, sy + 12, c)
                L.vline(x, sy + 12 - bh, sy + 11, "o")
                if bw > 2:
                    L.hline(x + 1, x + bw - 1, sy + 14 - bh, "y2")
                x += bw + (2 if rng.random() < 0.1 else 0)
        desk(L, 0, w, 104)
        self.bg = L
        self.emit = np.zeros((h, w), bool)

    def draw(self, t):
        F = self.bg.copy()
        emit = self.emit.copy()
        lx, ly = oil_lamp(F, 176, 104, t, emit)
        wr = vic("writer", frame_of(t, 2, 4), "bun")
        F.sprite(wr, 64, 104 - wr.h + 6)
        paper(F, 86, 97, 130, 106, seed=3)
        F.vline(108, 97, 105, "p1")
        hand(F, 88, 100, 18, 2, 999, "w0", seed=2, lh=3)
        hand(F, 110, 100, 18, 2, 999, "w0", seed=4, lh=3)
        for i, c in enumerate(("e0", "g1", "b1", "w2")):
            y = 104 - i * 5
            F.rect(136 - i, y - 4, 164 + i, y, c)
            F.hline(136 - i, 163 + i, y - 4, "y1")
            F.vline(160 + i, y - 4, y - 1, "p3")
        if t >= self.t_book:
            u = ease_out(clamp01((t - self.t_book) / 0.4))
            bx, by = 34, int(104 - 34 * u)
            F.rect(bx, by, bx + 27, 104, "o")
            F.rect(bx + 1, by + 1, bx + 26, 104, "q1")
            ptext(F, bx + 14, by + 4, "THE", "p4", None, "m")
            ptext(F, bx + 14, by + 13, "FIVE", "p4", None, "m")
            for j in range(5):
                F.px(bx + 4 + j * 5, by + 25, "f3")
        k = light_map(self.h, self.w, [(lx, ly, 140)], base=-2, top=0, sy=1.0)
        lit(F, k, emit)
        if t > 0.6:
            ptext(F, 110, 33, "RECORDS", "p3", "o", "m", n=typed_n(t, 0.6, 16))
        return up(F.a[30:120, 30:190], 3)


class ColdNightView:
    """Rain, a shut door, someone with nowhere to go. Half size, shown at 2x."""

    def __init__(self, secs, t_pov, t_sleep):
        self.secs, self.t_pov, self.t_sleep = secs, t_pov, t_sleep
        w, h = W // 2, H // 2
        self.w, self.h = w, h
        L = Canvas(w, h)
        brick(L, 0, 0, w, 116, "t", 41)
        emit = np.zeros((h, w), bool)
        L.rect(92, 30, 140, 110, "c2")
        L.rect(96, 34, 136, 110, "w0")
        L.rect(98, 50, 134, 110, "w1")
        for y in (60, 80):
            L.rect(101, y, 115, y + 14, "w0")
            L.rect(119, y, 131, y + 14, "w0")
        L.rect(98, 36, 134, 48, "q1")
        ptext(L, 116, 38, "FULL", "e3", None, "m")
        emit[36:48, 98:134] = False
        window(L, 30, 30, 12, 20, on=True, emit=emit, curtain=True)
        window(L, 190, 30, 12, 20)
        L.rect(86, 110, 146, 116, "c2")
        L.hline(86, 145, 110, "c3")
        street(L, 116, 0, w)
        lamp = wall_lamp(L, 146, 16, emit=emit)
        self.bg, self.emit = L, emit
        self.k = light_map(h, w, [(36, 40, 60), (lamp[0], lamp[1], 80)], base=-3, top=0, sy=1.0)
        rng = np.random.default_rng(2)
        self.drops = [(int(rng.integers(0, w + 40)), int(rng.integers(0, h)), 60 + int(rng.integers(0, 30)))
                      for _ in range(90)]

    def draw(self, t):
        F = self.bg.copy()
        Sp = Canvas(self.w, self.h)
        hd = vic("huddled")
        Sp.sprite(hd, 104, 111 - hd.h + 1)
        F.a[Sp.m] = Sp.a[Sp.m]
        lit(F, self.k, self.emit, Sp.m)
        for x0, y0, v in self.drops:
            y = (y0 + t * v * 2) % (self.h + 10) - 5
            x = (x0 - (y - y0) * 0.25) % (self.w + 40) - 20
            F.line(x, y, x - 1, y + 3, "m2")
        if t >= self.t_pov:
            ptext(F, 60, 8, "POVERTY", "p4", "o", "m", n=typed_n(t, self.t_pov, 18))
        if t >= self.t_sleep:
            ptext(F, 170, 8, "NO SAFE BED", "p4", "o", "m", n=typed_n(t, self.t_sleep, 18))
        return up(F.a, 2)


@register("five")
class Five(PxSet):
    def build(self):
        names = [self.w(0, "mary"), self.w(0, "annie"), self.w(0, "elizabeth"), self.w(0, "catherine"),
                 self.w(0, "mary", nth=1)]
        t1 = self.w(1, "for", lead=0.4)
        t2 = self.w(2, "but", lead=0.3)
        t3 = self.w(2, "what", lead=0.3)
        row = CandleRow(names, cameos=True, t_names=names, dates=True)
        pap = PapersView(t2 - t1 + 0.6)
        hist = HistorianView(t3 - t2 + 0.6, self.w(2, "rubenhold", lead=0.3) - t2)
        cold = ColdNightView(self.dur - t3, self.w(2, "poverty") - t3, self.w(2, "nowhere") - t3)
        self.row = row
        self.shots = [
            Shot(0.0, row.draw, focus=lambda t: 240.0),
            Shot(t1, lambda t: pap.draw(t - t1), focus=lambda t: 240.0),
            Shot(t2, lambda t: hist.draw(t - t2), focus=lambda t: 200.0),
            Shot(t3, lambda t: cold.draw(t - t3), focus=lambda t: 240.0),
        ]


# ====================================================================== views: the letters
class LetterboxView:
    """Letters dropping through a door's letterbox onto the mat. Half size, shown at 2x."""

    def __init__(self, secs):
        w, h = W // 2, H // 2
        self.w, self.h = w, h
        L = Canvas(w, h, fill="w1")
        for x in range(0, w, 16):
            L.vline(x, 0, 104, "w0")
            L.vline(x + 1, 0, 104, "w2")
        L.rect(90, 40, 150, 50, "y1")
        L.rect(92, 42, 148, 48, "o")
        L.hline(90, 149, 40, "y2")
        L.rect(0, 104, w, h, "x1")
        for y in range(106, h, 3):
            L.hline(0, w - 1, y, "x0")
        self.bg = L

    def draw(self, t):
        F = self.bg.copy()
        for i in range(7):
            t0 = 0.15 + i * 0.28
            if t < t0:
                break
            u = clamp01((t - t0) / 0.45)
            x = 104 + [0, -20, 14, -8, 22, -30, 6][i]
            y = int(44 + (100 - 44) * ease(u) + [0, 2, 1, 3, 0, 2, 1][i])
            envelope(F, x, y, 22, 13, seed=i)
        lit(F, light_map(self.h, self.w, [(120, 0, 200)], base=-2, top=0))
        return up(F.a, 2)


class AgencyView:
    """The Central News Agency, 27 September 1888: a clerk opens the post. Half size, shown at 2x."""

    def __init__(self, secs):
        w, h = W // 2, H // 2
        self.w, self.h = w, h
        L = Canvas(w, h, fill="g2")
        for x in range(0, w, 6):
            L.vline(x, 0, 90, "g1")
        L.rect(0, 0, w, 6, "w1")
        L.rect(0, 84, w, 90, "w1")
        L.rect(70, 30, 170, 44, "w0")
        L.rect(71, 31, 169, 43, "o")
        ptext(L, 120, 34, "CENTRAL NEWS", "y2", None, "m")
        L.rect(170, 52, 196, 90, "p3")
        L.rect(170, 52, 196, 60, "z2")
        ptext(L, 183, 63, "27", "o", None, "m")
        ptext(L, 183, 72, "SEP", "o", None, "m")
        ptext(L, 183, 81, "1888", "o", None, "m")
        desk(L, 0, w, 100)
        self.bg = L

    def draw(self, t):
        F = self.bg.copy()
        wr = vic("writer", 0, "bowler")
        F.sprite(wr, 82, 100 - wr.h + 6)
        u = clamp01((t - 0.6) / 0.8)
        envelope(F, 104, 92, 22, 12, seed=4)
        if u > 0:
            paper(F, 108, int(92 - 16 * ease(u)), 128, 94, seed=2)
            hand(F, 110, int(96 - 16 * ease(u)), 16, 2, 999, "z2", seed=5, lh=4)
        for i in range(5):
            envelope(F, 136 + i * 3, 92 - i * 3, 22, 12, seed=i + 10)
        lit(F, light_map(self.h, self.w, [(120, 60, 150)], base=-2, top=0))
        return up(F.a[26:116, 40:200], 3)


class LetterView:
    """A letter close up. Lines of writing appear; then a heading or signature is typed out in the ink.
    Half size, shown at 2x."""

    def __init__(self, secs, ink, head, t_head, sign=None, t_sign=None, rate=20, box=False, date=None):
        self.secs, self.ink, self.head, self.t_head = secs, ink, head, t_head
        self.sign, self.t_sign, self.rate, self.box, self.date = sign, t_sign, rate, box, date
        w, h = W // 2, H // 2
        self.w, self.h = w, h
        L = Canvas(w, h, fill="w1")
        for y in range(0, h, 7):
            L.hline(0, w - 1, y, "w0")
        x0 = 40 if not box else 20
        paper(L, x0, 6, x0 + 150, 134, seed=8, tone=("p2", "p3", "p4"))
        self.x0 = x0
        if box:
            bx, by = 186, 82
            L.rect(bx + 3, by + 3, bx + 47, by + 41, "o")
            L.rect(bx, by, bx + 44, by + 38, "p1")
            L.rect(bx, by, bx + 44, by + 6, "p2")
            L.hline(bx, bx + 43, by, "p3")
            L.vline(bx + 22, by, by + 37, "r0")
            L.hline(bx, bx + 43, by + 20, "r0")
            L.rect(bx + 20, by + 18, bx + 25, by + 23, "r1")
        self.bg = L

    def draw(self, t):
        F = self.bg.copy()
        x0 = self.x0
        if self.head and t >= self.t_head:
            ptext(F, x0 + 10, 14, self.head, self.ink, None, n=typed_n(t, self.t_head, 14))
        n = int(max(0.0, t - self.t_head - 0.5) * 34)
        hand(F, x0 + 10, 34, 130, 9, n, self.ink, seed=3, lh=8, indent=4)
        if self.sign and t >= self.t_sign:
            ptext(F, x0 + 75, 110, self.sign, self.ink, None, "m", k=1, n=typed_n(t, self.t_sign, 12))
            if typed_n(t, self.t_sign, 12) > len(self.sign):
                F.line(x0 + 30, 120, x0 + 122, 119, self.ink)
        return up(F.a, 2)


class PressView:
    """The papers print the letter; a newsboy shouts it; then copycat letters pour in. Half size, shown at 2x."""

    def __init__(self, secs, t_copy):
        self.secs, self.t_copy = secs, t_copy
        w, h = W // 2, H // 2
        self.w, self.h = w, h
        self.st = NightStreet(w + 40, seed=17, gy=104, res=2, lamps=(150,), fog=0, base=-1, lit_p=0.4, shops=1.0,
                              kind="dusk", signs=["NEWS", "COFFEE"])

    def draw(self, t):
        F = self.st.frame(t, 10, [], fog=0)
        Sp = Canvas(self.w, self.h)
        nb = vic("newsboy", frame_of(t, 2, 4))
        Sp.sprite(nb, 70, 104 - nb.h + 1)
        # a placard by his feet
        Sp.rect(98, 74, 132, 104, "o")
        Sp.rect(99, 75, 131, 103, "p4")
        ptext(Sp, 115, 77, "JACK", "z1", None, "m")
        ptext(Sp, 115, 86, "THE", "o", None, "m")
        ptext(Sp, 115, 95, "RIPPER", "z1", None, "m")
        F.a[Sp.m] = Sp.a[Sp.m]
        if t >= self.t_copy:
            tc = t - self.t_copy
            rng = np.random.default_rng(4)
            for i in range(int(min(70, tc * 30))):
                x0 = int(rng.integers(-10, self.w))
                v = 50 + int(rng.integers(0, 40))
                td = tc - i / 30
                y = int(-14 + td * v)
                if y > 112:
                    y = 112 - (i % 6) * 3
                envelope(F, x0, y, 14, 9, seed=i % 9)
            n = min(999, int(tc * 160))
            ptext(F, 120, 10, "HUNDREDS OF COPYCATS", "p4", "o", "m", n=typed_n(t, self.t_copy + 0.3, 20),
                  outline=True)
        return up(F.a, 2)


class JournalistView:
    """Late at night, a newspaperman writing in red ink. Framed at a third (shown at 3x)."""

    def __init__(self, secs, t_hoax):
        self.secs, self.t_hoax = secs, t_hoax
        w, h = W // 2, H // 2
        self.w, self.h = w, h
        L = Canvas(w, h, fill="b1")
        for y in range(0, 96, 8):
            L.hline(0, w - 1, y, "b0")
        window(L, 158, 34, 26, 34)
        desk(L, 0, w, 100)
        for i in range(4):
            paper(L, 42 + i * 2, 95 - i * 2, 62 + i * 2, 100 - i * 2, seed=i, shadow=False)
        self.bg = L

    def draw(self, t):
        F = self.bg.copy()
        emit = np.zeros((self.h, self.w), bool)
        lx, ly = oil_lamp(F, 140, 100, t, emit)
        wr = vic("writer", frame_of(t, 2, 6), "bowler")
        F.sprite(wr, 66, 100 - wr.h + 6)
        paper(F, 84, 95, 114, 101, seed=1)
        hand(F, 86, 98, 26, 1, int(t * 6) % 7 + 1, "z2", seed=int(t * 6) // 7, lh=3)
        F.rect(118, 94, 122, 100, "z1")       # the red ink bottle
        F.rect(119, 92, 121, 94, "o")
        lit(F, light_map(self.h, self.w, [(lx, ly, 110)], base=-3, top=0), emit)
        if t >= self.t_hoax:
            u = ease_out(clamp01((t - self.t_hoax) / 0.25))
            stamp_text(F, 104, 48, "HOAX?", "z3", k=1, u=u)
        return up(F.a[28:118, 30:190], 3)


class LuskView:
    """George Lusk, of the Mile End Vigilance Committee, takes in a small parcel. Half size, shown at 2x."""

    def __init__(self, secs, t_name, t_box):
        self.secs, self.t_name, self.t_box = secs, t_name, t_box
        w, h = W // 2, H // 2
        self.w, self.h = w, h
        L = sky("dusk", w, h, horizon=90, sun=None)
        brick(L, 0, 10, w, 104, "j", 61)
        L.rect(0, 4, w, 10, "c1")
        emit = np.zeros((h, w), bool)
        L.rect(118, 36, 154, 104, "c2")
        L.rect(122, 40, 150, 104, "o")
        L.rect(123, 41, 149, 104, "f2")       # the lit hallway behind the open door
        L.rect(123, 41, 149, 50, "f3")
        emit[41:104, 123:149] = True
        L.rect(150, 41, 158, 104, "w1")       # the door, swung open
        window(L, 40, 30, 16, 24, on=True, emit=emit, curtain=True)
        window(L, 190, 30, 16, 24)
        street(L, 104, 0, w)
        self.bg, self.emit = L, emit
        self.k = light_map(h, w, [(136, 70, 120)], base=-2, top=0)

    def draw(self, t):
        F = self.bg.copy()
        Sp = Canvas(self.w, self.h)
        lusk = vic("man", 0, "bowler", ("W", "w", "x"), True)
        Sp.sprite(lusk, 118, 104 - lusk.h + 1, True)
        u = clamp01(t / 2.2)
        px = int(30 + 62 * ease_out(u))
        post = vic("man", 0 if u >= 1 else frame_of(t, 4), "cap", ("d", "U", "u"), u >= 1)
        Sp.sprite(post, px, 104 - post.h + 1)
        hand_x = px + 18 if t < self.t_box else 112
        Sp.rect(hand_x, 84, hand_x + 8, 90, "p1")
        Sp.hline(hand_x, hand_x + 7, 84, "p2")
        Sp.vline(hand_x + 4, 84, 89, "r0")
        F.a[Sp.m] = Sp.a[Sp.m]
        lit(F, self.k, self.emit, Sp.m)
        if t >= self.t_name:
            ptext(F, 136, 12, "GEORGE LUSK", "p4", "o", "m", n=typed_n(t, self.t_name, 20))
            ptext(F, 136, 22, "16 OCTOBER 1888", "p3", "o", "m", n=typed_n(t, self.t_name + 0.6, 20))
        return up(F.a, 2)


@register("letters")
class Letters(PxSet):
    def build(self):
        t1 = self.w(1, "in", lead=0.3)
        t2 = self.w(1, "letter", lead=0.3)
        t3 = self.w(2, "newspapers", lead=0.4)
        t4 = self.w(2, "many", lead=0.3)
        t5 = self.w(3, "in", lead=0.3)
        t6 = self.w(3, "inside", lead=0.4)
        box = LetterboxView(t1 + 0.6)
        ag = AgencyView(t2 - t1 + 0.6)
        boss = LetterView(t3 - t2 + 0.6, "z2", "DEAR BOSS,", 0.4, "JACK THE RIPPER", self.w(1, "jack", lead=0.1) - t2)
        press = PressView(t4 - t3 + 0.6, self.w(2, "copycat", lead=0.3) - t3)
        jour = JournalistView(t5 - t4 + 0.6, self.w(2, "hoax", lead=0.1) - t4)
        lusk = LuskView(t6 - t5 + 0.6, self.w(3, "lusk", lead=0.3) - t5, self.w(3, "box", lead=0.2) - t5)
        hell = LetterView(self.dur - t6, "o", "FROM HELL.", self.w(3, "from", lead=0.1) - t6, box=True)
        self.shots = [
            Shot(0.0, box.draw, focus=lambda t: 240.0),
            Shot(t1, lambda t: ag.draw(t - t1), focus=lambda t: 230.0),
            Shot(t2, lambda t: boss.draw(t - t2), focus=lambda t: 230.0),
            Shot(t3, lambda t: press.draw(t - t3), focus=lambda t: 200.0),
            Shot(t4, lambda t: jour.draw(t - t4), focus=lambda t: 200.0),
            Shot(t5, lambda t: lusk.draw(t - t5), focus=lambda t: 260.0),
            Shot(t6, lambda t: hell.draw(t - t6), focus=lambda t: 220.0),
        ]


# ====================================================================== views: the hunt
def lantern_beams(F, people, t, gy, ox, reach=70):
    """Bull's-eye lantern beams: a cone in front of each constable, lifted along its ramps."""
    k = np.zeros((F.h, F.w), np.int32)
    ck = checker(F.h, F.w)
    for p in people:
        if p.kind != "pc":
            continue
        x = p.pos(t) - ox
        d = -1 if p.v < 0 else 1
        lx = x + (21 if d > 0 else 28 - 22)
        ly = gy - 44 + 1 + 16
        far = lx + reach * d
        m = poly_mask(F.w, F.h, [(lx, ly - 1), (far, ly - 10), (far, gy + 14), (lx, ly + 2)])
        m2 = poly_mask(F.w, F.h, [(lx, ly), (far, ly - 4), (far, gy + 4), (lx, ly + 1)])
        k += (m & (ck | m2)).astype(np.int32) + m2.astype(np.int32)
    shift(F.a, k != 0, np.minimum(k, 3))


class PatrolView:
    """Constables everywhere, lanterns out; the numbers; then the bloodhounds."""

    def __init__(self, secs, t_q, t_held, t_hound):
        self.secs, self.t_q, self.t_held, self.t_hound = secs, t_q, t_held, t_hound
        self.st = NightStreet(W + 300, seed=23, lamps=(60, 360, 620), fog=0.35, lit_p=0.12, base=-3)
        span = (-60, W + 340)
        self.people = [Walker("pc", 40, 13, span=span), Walker("pc", 300, -12, span=span),
                       Walker("pc", 520, 11, span=span), Walker("pc", 200, -14, span=span),
                       Walker("man", 420, -9, ("bowler",), span=span)]
        self.hounds = [Walker("hound", -40, 80, gy_off=10), Walker("hound", -64, 80, gy_off=14),
                       Walker("pc", -110, 72, gy_off=12)]

    def draw(self, t):
        ox = int(40 + t * 10)
        people = list(self.people)
        if t >= self.t_hound:
            th = t - self.t_hound
            for h_ in self.hounds:
                people.append(Walker(h_.kind, h_.x0 + ox + th * h_.v - t * h_.v, h_.v, gy_off=h_.gy_off))
        F = self.st.frame(t, ox, people, fog=0)
        lantern_beams(F, people, t, self.st.gy, ox)
        self.st.fog.apply(F, ox + t * 6, 0.35, self.st.kmap[:, ox:ox + W])
        if t >= self.t_q:
            u = clamp01((t - self.t_q) / 1.0)
            n = int(2000 * ease_out(u))
            s_ = f"{n:,}" + ("+" if u >= 1 else "")
            ptext(F, 130, 22, s_, "p4", "o", "m", k=2, outline=True)
            ptext(F, 130, 42, "QUESTIONED", "p3", "o", "m", outline=True)
        if t >= self.t_held:
            u = clamp01((t - self.t_held) / 0.6)
            ptext(F, 350, 22, str(int(80 * ease_out(u))), "p4", "o", "m", k=2, outline=True)
            ptext(F, 350, 42, "HELD", "p3", "o", "m", outline=True)
        return F.a


class ChalkView:
    """A chalked message above a doorway, a torn scrap of cloth below it. It is washed off before
    the photographer arrives."""

    def __init__(self, secs, t_wash, t_photo, t_riot):
        self.secs, self.t_wash, self.t_photo, self.t_riot = secs, t_wash, t_photo, t_riot
        L = sky("smog", W, H, horizon=120, sun=None)
        emit = np.zeros((H, W), bool)
        rng = np.random.default_rng(71)
        terrace(L, -10, 150, 60, 200, rng, "t", None, 0.15, emit)
        brick(L, 150, 40, 330, 200, "j", 72)
        L.rect(150, 32, 330, 40, "q1")
        L.rect(148, 38, 332, 41, "c1")
        L.rect(206, 128, 254, 200, "c2")         # the doorway
        L.rect(210, 132, 250, 200, "q0")
        L.rect(204, 196, 256, 200, "c1")
        window(L, 170, 60, 10, 16)
        window(L, 290, 60, 10, 16, on=True, emit=emit)
        terrace(L, 330, 490, 70, 200, rng, "l", "COFFEE", 0.1, emit)
        street(L, 200, 0, W)
        small = Canvas(50, 26)
        hand(small, 2, 6, 46, 3, 999, "n3", seed=5, lh=8)
        ch = Canvas(W, H)
        ch.a[90:142, 180:280] = up(small.a, 2)
        ch.m[90:142, 180:280] = up(small.m, 2)
        self.chalk = ch
        self.lamp = gas_lamp(L, 178, 204, emit=emit)
        self.bg, self.emit = L, emit
        self.k = light_map(H, W, [(self.lamp[0], self.lamp[1], 190)], base=-3, top=1, sy=0.8)
        self.fog = Fog(W, H, 5)

    def draw(self, t):
        F = self.bg.copy()
        u = clamp01((t - self.t_wash - 0.8) / 3.4)
        m = self.chalk.m.copy()
        if u > 0:
            m[:, :int(180 + 100 * u)] = False
        F.a[m] = self.chalk.a[m]
        # the scrap of cloth on the step
        F.rect(222, 196, 232, 199, "n1")
        F.px(224, 195, "n1")
        F.px(231, 196, "n0")
        Sp = Canvas(W, H)
        pc1 = vic("pc", 0, True, True)
        Sp.sprite(pc1, 150, 200 - pc1.h + 1)
        if t < self.t_wash:
            pc2 = vic("pc", 0, True, False)
            Sp.sprite(pc2, 280, 200 - pc2.h + 1, True)
        else:
            sx = int(180 + 100 * u)
            pc2 = vic("pc", frame_of(t, 4) if u < 1 else 0, u >= 1, False)
            px = int(min(sx - 4, 280 - (280 - 190) * clamp01((t - self.t_wash) / 0.8)))
            Sp.sprite(pc2, px, 200 - pc2.h + 1)
            wob = int(3 * math.sin(t * 14))
            if 0 < u < 1:
                Sp.line(px + 12, 170, sx, 104 + wob, "b1")
                Sp.rect(sx - 1, 102 + wob, sx + 3, 107 + wob, "y1")
            Sp.rect(px + 20, 191, px + 28, 200, "m1")
            Sp.hline(px + 20, px + 27, 191, "m3")
        if t >= self.t_photo:
            v = clamp01((t - self.t_photo) / 2.2)
            x = int(W + 10 - 190 * ease_out(v))
            ph = vic("man", 0 if v >= 1 else frame_of(t, 4), "bowler", ("A", "N", "n"), v >= 1)
            Sp.sprite(ph, x, 200 - ph.h + 1, True)
            cx = x - 14
            Sp.rect(cx, 160, cx + 12, 170, "w1")
            Sp.rect(cx - 3, 162, cx, 168, "m1")
            Sp.px(cx - 4, 165, "m3")
            for dx in (-4, 6, 14):
                Sp.line(cx + 6, 170, cx + dx, 200, "w2")
        F.a[Sp.m] = Sp.a[Sp.m]
        lit(F, self.k, self.emit, Sp.m)
        self.fog.apply(F, t * 6, 0.25, self.k)
        if t >= self.t_riot:
            ptext(F, W // 2, 18, "FEARED A RIOT", "p4", "o", "m", k=2, n=typed_n(t, self.t_riot, 18), outline=True)
        return F.a


class ToolsView:
    """Everything a modern detective would reach for, crossed off one by one. Half size, shown at 2x."""

    LABELS = ["PRINTS", "BLOOD", "DNA", "CCTV"]

    def __init__(self, secs, t_x, t_1901):
        self.secs, self.t_x, self.t_1901 = secs, t_x, t_1901
        w, h = W // 2, H // 2
        self.w, self.h = w, h
        L = Canvas(w, h, fill="g2")
        rng = np.random.default_rng(3)
        for _ in range(500):
            L.px(int(rng.integers(0, w)), int(rng.integers(0, h)), "g1")
        L.rect(0, 0, w, 4, "w2")
        L.hline(0, w - 1, 4, "w1")
        self.xs = [12 + i * 56 for i in range(4)]
        for i, x in enumerate(self.xs):
            paper(L, x, 24, x + 48, 84, seed=i, tone=("p2", "p3", "p4"))
            ptext(L, x + 24, 74, self.LABELS[i], "o", None, "m")
            self._icon(L, i, x + 24, 48)
        self.bg = L

    @staticmethod
    def _icon(L, i, cx, cy):
        if i == 0:      # a fingerprint: whorls
            for r in range(2, 16, 3):
                for a in np.linspace(0, 2 * math.pi, 60):
                    if 0.5 < a < 1.0 and r > 6:
                        continue
                    L.px(cx + r * 0.75 * math.cos(a), cy + r * math.sin(a), "o")
        elif i == 1:    # a test tube in a rack
            for dx in (-10, 0, 10):
                L.rect(cx + dx - 2, cy - 14, cx + dx + 3, cy + 8, "b4")
                L.vline(cx + dx - 2, cy - 14, cy + 7, "b5")
            L.rect(cx - 2, cy - 2, cx + 3, cy + 8, "z1")
            L.rect(cx - 16, cy + 4, cx + 17, cy + 8, "w2")
            L.hline(cx - 16, cx + 16, cy + 4, "w3")
        elif i == 2:    # the double helix
            for y in range(-16, 15):
                a = y * 0.35
                x1, x2 = cx + 8 * math.sin(a), cx - 8 * math.sin(a)
                L.px(x1, cy + y, "b2")
                L.px(x2, cy + y, "e1")
                if y % 4 == 0:
                    L.hline(min(x1, x2) + 1, max(x1, x2) - 1, cy + y, "p1")
        else:           # a security camera on its bracket
            L.rect(cx - 12, cy - 6, cx + 8, cy + 3, "m2")
            L.hline(cx - 12, cx + 7, cy - 6, "m3")
            L.rect(cx - 15, cy - 4, cx - 12, cy + 2, "o")
            L.rect(cx + 8, cy - 8, cx + 12, cy + 6, "m1")
            L.vline(cx + 12, cy - 12, cy + 12, "o")
            L.px(cx + 2, cy - 2, "z3")

    def draw(self, t):
        F = self.bg.copy()
        for i, x in enumerate(self.xs):
            tx = self.t_x[i]
            if t >= tx:
                u = clamp01((t - tx) / 0.25)
                n = int(40 * u)
                for j in range(n):
                    for w_ in range(3):
                        F.px(x + 4 + j + w_, 28 + j * 1.2, "z3")
                        F.px(x + 44 - j - w_, 28 + j * 1.2, "z3")
        if t >= self.t_1901:
            ptext(F, self.xs[0] + 24, 92, "NOT UNTIL", "p4", "o", "m", n=typed_n(t, self.t_1901, 20))
            ptext(F, self.xs[0] + 24, 102, "1901", "y3", "o", "m", k=2, n=typed_n(t, self.t_1901 + 0.4, 10))
        ptext(F, 120, 9, "1888 DETECTIVE TOOLKIT", "p4", "o", "m", n=typed_n(t, 0.2, 26))
        return up(F.a, 2)


class GlimpseView:
    """A witness at a corner; a man glimpsed for a moment under a failing lamp, then gone.
    Half size, shown at 2x."""

    def __init__(self, secs, t_glimpse, t_dark):
        self.secs, self.t_glimpse, self.t_dark = secs, t_glimpse, t_dark
        self.st = NightStreet(W // 2 + 40, seed=29, gy=104, res=2, lamps=(40, 168), fog=0.5, lit_p=0.08, base=-3)
        st = self.st
        self.k_on = st.kmap
        lamp2 = st.lamp_xy[1]
        self.k_dim = light_map(st.h, st.width, [(st.lamp_xy[0][0], st.lamp_xy[0][1], 78), (lamp2[0], lamp2[1], 30)],
                               base=-3, top=1, sy=0.85)
        self.wit = Walker("woman", 30, 0, ("green", "bonnet"))

    def draw(self, t):
        st = self.st
        flick = math.sin(t * 23) + math.sin(t * 37) > 0.9 or t > self.t_dark
        st.kmap = self.k_dim if flick else self.k_on
        tg = t - self.t_glimpse
        extra = None
        if tg > -1.0:
            x = 120 + (tg + 1.0) * 14
            u = 1 - clamp01((tg - 1.6) / 1.2)

            def extra(Sp, tt, ox, x=x, u=u):
                spr = vic("shadow", frame_of(tt, 4), "tophat", ("A", "N", "n"), False)
                dither_sprite(Sp, spr, x - ox, st.gy - spr.h + 1, u)
        F = st.frame(t, 10, [self.wit], extra=extra)
        st.kmap = self.k_on
        return up(F.a, 2)


@register("hunt")
class Hunt(PxSet):
    def build(self):
        t1 = self.w(1, "one", lead=0.4)
        t2 = self.w(2, "and", lead=0.3)
        t3 = self.w(2, "just", lead=0.3)
        pat = PatrolView(t1 + 0.6, self.w(0, "questioned", lead=0.6), self.w(0, "eighty", lead=0.3),
                         self.w(0, "bloodhounds", lead=0.4))
        chalk = ChalkView(t2 - t1 + 0.6, self.w(1, "washed") - t1, self.w(1, "photographed", lead=0.6) - t1,
                          self.w(1, "riot", lead=0.6) - t1)
        tools = ToolsView(t3 - t2 + 0.6, [self.w(2, "fingerprints") - t2, self.w(2, "blood") - t2,
                                          self.w(2, "dna") - t2, self.w(2, "cameras") - t2],
                          self.w(2, "1901", lead=0.3) - t2)
        gl = GlimpseView(self.dur - t3, self.w(2, "glimpsed", lead=0.6) - t3, self.w(2, "dark", lead=0.1) - t3)
        self.shots = [
            Shot(0.0, pat.draw, focus=lambda t: 240.0),
            Shot(t1, lambda t: chalk.draw(t - t1), focus=lambda t: 240.0),
            Shot(t2, lambda t: tools.draw(t - t2), focus=lambda t: 140.0),
            Shot(t3, lambda t: gl.draw(t - t3), focus=lambda t: 220.0),
        ]


# ====================================================================== views: the suspects
class BoardView:
    """A corkboard of suspects, pinned and strung together; two of them pulled out for a closer look."""

    def __init__(self, secs, t_count, t_barber, t_painter):
        self.secs, self.t_count, self.t_barber, self.t_painter = secs, t_count, t_barber, t_painter
        L = Canvas(W, H, fill="w3")
        rng = np.random.default_rng(13)
        for _ in range(4000):
            L.px(int(rng.integers(0, W)), int(rng.integers(0, H)), ["w2", "w4"][int(rng.integers(0, 2))])
        L.rect(0, 0, W, 6, "w1")
        L.rect(0, H - 6, W, H, "w1")
        self.bg = L
        self.cards = []
        for r in range(5):
            for c in range(10):
                x = 14 + c * 46 + int(rng.integers(-5, 6))
                y = 14 + r * 46 + int(rng.integers(-5, 6))
                self.cards.append((x, y))
        order = rng.permutation(len(self.cards))
        self.cards = [self.cards[i] for i in order]
        self.strings = [(int(rng.integers(0, 50)), int(rng.integers(0, 50))) for _ in range(16)]

    def _card(self, F, x, y, k=1, icon=None, label=None):
        w, h = 26 * k, 18 * k
        F.rect(x + 2, y + 2, x + w + 2, y + h + 2, "w1")
        F.rect(x, y, x + w, y + h, "p3")
        F.hline(x, x + w - 1, y, "p4")
        F.px(x + w // 2, y + 1, "z2")
        F.px(x + w // 2, y + 2, "z1")
        if icon is None:
            ptext(F, x + w // 2, y + h // 2 - 3, "?", "o", None, "m")
        elif icon == "scissors":
            cx, cy = x + w // 2, y + h // 2 - 4
            for dx in (-6, 6):
                for a in np.linspace(0, 2 * math.pi, 24):
                    F.px(cx + dx + 4 * math.cos(a), cy + 10 + 3 * math.sin(a), "o")
            F.line(cx - 4, cy + 7, cx + 6, cy - 10, "m1")
            F.line(cx + 4, cy + 7, cx - 6, cy - 10, "m2")
        elif icon == "palette":
            cx, cy = x + w // 2, y + h // 2 - 2
            F.fill(ellipse_mask(F.w, F.h, cx, cy, 16, 10) & ~ellipse_mask(F.w, F.h, cx + 9, cy + 5, 3, 3), "w3")
            for i, c in enumerate(("z2", "y2", "b3", "v3", "n4")):
                F.fill(ellipse_mask(F.w, F.h, cx - 9 + i * 4, cy - 4 + (i % 2) * 3, 1.5, 1.5), c)
        if label:
            ptext(F, x + w // 2, y + h - 10, label, "o", None, "m")

    def draw(self, t):
        F = self.bg.copy()
        n = int(min(len(self.cards), 6 + t * 18))
        for i in range(n):
            self._card(F, *self.cards[i])
        if n >= len(self.cards):
            for a, b in self.strings:
                (x1, y1), (x2, y2) = self.cards[a], self.cards[b]
                F.line(x1 + 13, y1 + 1, x2 + 13, y2 + 1, "z1")
        if t >= self.t_count:
            u = clamp01((t - self.t_count) / 0.8)
            F.rect(170, 106, 310, 152, "o")
            F.rect(172, 108, 308, 150, "p4")
            ptext(F, 240, 112, f"{int(100 * ease_out(u))}+", "z1", None, "m", k=2)
            ptext(F, 240, 134, "SUSPECTS", "o", None, "m")
        for tt, icon, lab, x in ((self.t_barber, "scissors", "BARBER", 40), (self.t_painter, "palette", "PAINTER", 340)):
            if t >= tt:
                u = ease_out(clamp01((t - tt) / 0.3))
                self._card(F, x, int(60 + 40 * (1 - u)), 4, icon, lab)
        return F.a


class MemoView:
    """The 1894 police memo and its three names. Half size, shown at 2x."""

    NAMES = ["1. M. J. DRUITT", "2. KOSMINSKI", "3. M. OSTROG"]

    def __init__(self, secs, t_names, t_kos):
        self.secs, self.t_names, self.t_kos = secs, t_names, t_kos
        w, h = W // 2, H // 2
        self.w, self.h = w, h
        L = Canvas(w, h, fill="w1")
        for y in range(0, h, 7):
            L.hline(0, w - 1, y, "w0")
        paper(L, 40, 6, 200, 134, seed=11, tone=("p2", "p3", "p4"))
        ptext(L, 50, 14, "METROPOLITAN POLICE", "o", None)
        ptext(L, 50, 24, "23 FEB 1894", "w1", None)
        self.bg = L

    def draw(self, t):
        F = self.bg.copy()
        hand(F, 50, 44, 140, 3, int(t * 40), "w0", seed=7, lh=8)
        if t >= self.t_names:
            for i, nm in enumerate(self.NAMES):
                n = typed_n(t, self.t_names + i * 0.7, 18)
                ptext(F, 64, 76 + i * 14, nm, "o", None, n=n)
        if t >= self.t_kos:
            u = clamp01((t - self.t_kos) / 0.5)
            cx, cy = 64 + text_w("2. KOSMINSKI") // 2, 93
            for a in np.linspace(0, 2 * math.pi * u, 120):
                for d in (0, 1):
                    F.px(cx + (46 + d) * math.cos(a - 2.2), cy + (9 + d) * math.sin(a - 2.2), "z2")
            if u >= 1:
                ptext(F, 160, 112, "BARBER", "z2", None, "m", n=typed_n(t, self.t_kos + 0.5, 16))
        return up(F.a, 2)


class LabView:
    """2019: a shawl on a lab bench and a DNA result on the screen. Then the doubts. Half size, shown at 2x."""

    def __init__(self, secs, t_match, t_doubt, t_trust):
        self.secs, self.t_match, self.t_doubt, self.t_trust = secs, t_match, t_doubt, t_trust
        w, h = W // 2, H // 2
        self.w, self.h = w, h
        L = Canvas(w, h, fill="a5")
        for x in range(0, w, 24):
            L.vline(x, 0, 92, "a4")
        L.rect(0, 92, w, h, "c3")
        L.hline(0, w - 1, 92, "c5")
        L.rect(0, 96, w, h, "m2")
        L.rect(130, 14, 220, 70, "m0")         # the screen
        L.rect(132, 16, 218, 68, "q1")
        L.rect(170, 70, 180, 82, "m1")
        L.rect(160, 82, 190, 85, "m1")
        # the shawl, draped over the front of the bench: brown wool with a pattern of daisies and a fringe
        rng = np.random.default_rng(6)
        hem = [(118 - k * 4, 122 + int(3 * math.sin(k * 1.3))) for k in range(26)]
        sm = poly_mask(w, h, [(16, 88), (120, 88)] + hem)
        L.fill(sm, "w1")
        cols = np.arange(w)[None, :]
        rows = np.arange(h)[:, None]
        fold = ((cols + rows // 6) % 14 < 3) & sm
        L.fill(fold & checker(h, w), "w0")
        L.fill(sm & (rows < 92), "w2")
        for fy in range(94, 120, 9):
            for fx in range(22 + (fy // 9) % 2 * 5, 116, 10):
                fx2 = fx + int(rng.integers(-1, 2))
                if not sm[min(h - 1, fy + 2), fx2]:
                    continue
                for dx, dy in ((0, -2), (0, 2), (-2, 0), (2, 0), (-1, -1), (1, 1), (1, -1), (-1, 1)):
                    L.px(fx2 + dx, fy + dy, "p4" if abs(dx) + abs(dy) == 2 else "b4")
                L.px(fx2, fy, "y2")
                L.px(fx2 + 3, fy + 2, "v2")
        for k, (hx, hy) in enumerate(hem):
            for j in range(0, 4, 2):
                L.vline(hx - j, hy, hy + 3 + (k + j) % 2, "w2")
        L.hline(16, 119, 88, "w3")
        self.bg = L

    def draw(self, t):
        F = self.bg.copy()
        for y in range(18, 66):
            a = y * 0.25 + t * 3
            x1, x2 = 154 + 9 * math.sin(a), 154 - 9 * math.sin(a)
            F.px(x1, y, "u1")
            F.px(x2, y, "b4")
            if y % 3 == 0:
                F.hline(min(x1, x2) + 1, max(x1, x2) - 1, y, "u0")
        ptext(F, 30, 10, "2019", "p4", "o", k=2, n=typed_n(t, 0.2, 10))
        if t >= self.t_match:
            ptext(F, 196, 30, "MATCH", "u2", None, "m", n=typed_n(t, self.t_match, 14))
            if t < self.t_doubt or int(t * 4) % 2:
                ptext(F, 196, 40, "?", "u2", None, "m")
        if t >= self.t_doubt:
            u = ease_out(clamp01((t - self.t_doubt) / 0.25))
            stamp_text(F, 175, 104, "DISPUTED", "z3", k=1, u=u)
        if t >= self.t_trust:
            for i in range(min(4, typed_n(t, self.t_trust, 6))):
                ptext(F, 80 + i * 30, 40 + (i % 2) * 10, "?", "z3", "o", "m", k=2)
        return up(F.a, 2)


@register("suspects")
class Suspects(PxSet):
    def build(self):
        t1 = self.w(1, "in", lead=0.3)
        t2 = self.w(2, "in", lead=0.3)
        board = BoardView(t1 + 0.6, self.w(0, "hundred", lead=0.4), self.w(0, "barber", lead=0.3),
                          self.w(0, "painter", lead=0.3))
        memo = MemoView(t2 - t1 + 0.6, self.w(1, "three", lead=0.3) - t1, self.w(1, "aaron", lead=0.2) - t1)
        lab = LabView(self.dur - t2, self.w(2, "linked", lead=0.3) - t2, self.w(2, "experts", lead=0.3) - t2,
                      self.w(2, "trusted", lead=0.3) - t2)
        self.shots = [
            Shot(0.0, board.draw, focus=lambda t: 240.0),
            Shot(t1, lambda t: memo.draw(t - t1), focus=lambda t: 220.0),
            Shot(t2, lambda t: lab.draw(t - t2), focus=lambda t: 260.0),
        ]


# ====================================================================== views: the legacy
class DawnView:
    """Dawn over the East End rooftops: the chimneys start to smoke, the sun comes up."""

    def __init__(self, secs):
        self.secs = secs
        rng = np.random.default_rng(41)
        L = Canvas(W, H)
        skyline(L, 200, -10, W + 10, rng, "q1", dome_at=(380, 74))
        skyline(L, 236, -10, W + 10, np.random.default_rng(42), "q0")
        L.rect(0, 236, W, H, "q0")
        self.land = L
        self.chims = [(int(rng.integers(10, W)), int(rng.integers(196, 230))) for _ in range(8)]

    def draw(self, t):
        u = clamp01(t / max(1.0, self.secs))
        F = sky("dawnlon", W, H, horizon=200, sun=(130, int(214 - 40 * u)), glow=1.0, sun_r=16)
        F.paste(self.land)
        for i, (x, y) in enumerate(self.chims):
            smoke(F, x, y - 20, t + i * 0.7, n=5, c=("s3", "s2", "q3"))
        return F.a


class GlobeView:
    """The story goes round the world: a turning globe throwing off newspapers. Half size, shown at 2x."""

    def __init__(self, secs):
        self.secs = secs
        w, h = W // 2, H // 2
        self.w, self.h = w, h
        L = Canvas(w, h, fill="q0")
        stars(L, np.random.default_rng(3), 60, 0.0, y1=h)
        self.bg = L
        lon = np.linspace(0, 2 * math.pi, 360, endpoint=False)
        lat = np.linspace(-math.pi / 2, math.pi / 2, 180)
        LO, LA = np.meshgrid(lon, lat)
        rng = np.random.default_rng(8)
        v = np.zeros_like(LO)
        for k in range(6):
            v += math.pow(0.7, k) * np.sin(LO * int(rng.integers(1, 4 + k)) + rng.random() * 6) * \
                np.cos(LA * int(rng.integers(1, 4 + k)) + rng.random() * 6)
        self.land = v > 0.35
        self.r, self.cx, self.cy = 44, 120, 68

    def draw(self, t):
        F = self.bg.copy()
        r, cx, cy = self.r, self.cx, self.cy
        ys, xs = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        dx, dy = (xs - cx) / r, (ys - cy) / r
        inside = dx * dx + dy * dy <= 1
        la = np.arcsin(np.clip(dy, -1, 1))
        lo = np.arcsin(np.clip(dx / np.maximum(np.cos(la), 1e-3), -1, 1)) + t * 0.8
        li = ((lo % (2 * math.pi)) / (2 * math.pi) * 360).astype(int) % 360
        ai = ((la + math.pi / 2) / math.pi * 179).astype(int).clip(0, 179)
        land = self.land[ai, li]
        img = np.where(land, 0, 1)
        cols = np.array([C["v3"], C["b3"]], np.uint8)
        F.a[inside] = cols[img][inside]
        shade = inside & (dx + dy * 0.4 > 0.35)
        shift(F.a, shade, -1)
        shift(F.a, inside & (dx + dy * 0.4 > 0.75) & checker(self.h, self.w), -1)
        shift(F.a, inside & (dx + dy * 0.4 < -0.6), 1)
        rng = np.random.default_rng(2)
        for i in range(12):
            a0 = rng.random() * 2 * math.pi
            ph = (t * 0.5 + i / 12) % 1.0
            d = r + 4 + ph * 90
            a = a0 + ph * 1.2
            x, y = cx + d * math.cos(a), cy + d * 0.7 * math.sin(a)
            paper(F, int(x) - 6, int(y) - 4, int(x) + 6, int(y) + 4, seed=i, tone=("p1", "p2", "p3"), shadow=False)
            F.hline(int(x) - 4, int(x) + 3, int(y) - 2, "o")
        ptext(F, 120, 6, "AROUND THE WORLD", "p4", "o", "m", n=typed_n(t, 0.5, 20))
        return up(F.a, 2)


class SlumView:
    """A crooked rookery of the worst slums, washing strung between the windows; it comes down in dust, and
    new model dwellings rise in its place."""

    def __init__(self, secs, t_clear, t_rise):
        self.secs, self.t_clear, self.t_rise = secs, t_clear, t_rise
        self.sky = sky("grey", W, H, horizon=210, sun=None)
        skyline(self.sky, 214, -10, W + 10, np.random.default_rng(4), "m1")
        rng = np.random.default_rng(55)
        self.houses = []
        x = 14
        while x < 466:
            bw = int(rng.integers(40, 66))
            hc = Canvas(bw + 10, 150)
            top = int(rng.integers(44, 86))
            kd = ["j", "t", "x", "t"][int(rng.integers(0, 4))]
            brick(hc, 5, top, bw + 5, 150, kd, int(rng.integers(0, 99)))
            # a sagging roof, patched
            pts = [(3, top), (bw + 7, top), (bw + 5, top - 9 - int(rng.integers(0, 4))), (bw // 2 + 5, top - 11),
                   (7, top - 8)]
            hc.fill(poly_mask(hc.w, 150, pts), "q2")
            for k in range(3):
                px = int(rng.integers(8, bw))
                hc.rect(px, top - 7, px + 6, top - 4, "q3")
            if rng.random() < 0.7:
                cx = int(rng.integers(8, bw - 6))
                brick(hc, cx, top - 22, cx + 9, top - 6, kd, 3, soot=False)
                hc.rect(cx + 2, top - 26, cx + 6, top - 22, "j2")
            for wy in range(top + 10, 118, 24):
                for wx in range(9, bw - 6, 17):
                    ox_ = wx + int(rng.integers(-2, 3))
                    r = rng.random()
                    if r < 0.25:
                        hc.rect(ox_, wy, ox_ + 7, wy + 11, "w1")
                        for k in range(3):
                            hc.hline(ox_, ox_ + 6, wy + 1 + k * 4, "w2")
                            hc.line(ox_, wy + 3 + k * 4, ox_ + 6, wy + 1 + k * 4, "w0")
                    else:
                        window(hc, ox_, wy, 7, 11, on=False)
                        if r < 0.5:
                            hc.rect(ox_ + 1, wy + 1, ox_ + 3, wy + 5, "q0")
                            hc.line(ox_ + 1, wy + 1, ox_ + 3, wy + 4, "q3")
            dx = bw // 2 + 1
            hc.rect(dx - 1, 122, dx + 10, 150, "c1")
            hc.rect(dx, 124, dx + 9, 150, "w0")
            # lean the whole house a little
            lean = rng.uniform(-3.5, 3.5)
            for y in range(150):
                k = int(round(lean * (150 - y) / 150))
                hc.a[y] = np.roll(hc.a[y], k, axis=0)
                hc.m[y] = np.roll(hc.m[y], k)
            self.houses.append((x - 5, hc, rng.random() * 0.8, top))
            x += bw
        self.lines = []
        for i in range(len(self.houses) - 1):
            if rng.random() < 0.7:
                xa = self.houses[i][0] + self.houses[i][1].w - 18
                xb = self.houses[i + 1][0] + 18
                y = max(self.houses[i][3], self.houses[i + 1][3]) + 24 + int(rng.integers(0, 20))
                self.lines.append((xa, xb, y, i, int(rng.integers(0, 99))))
        blk = Canvas(380, 180)
        brick(blk, 0, 20, 380, 180, "t", 9)
        blk.rect(0, 12, 380, 20, "c2")
        blk.hline(0, 379, 12, "c4")
        for fl in range(7):
            blk.hline(0, 379, 27 + fl * 21, "c1")
            for wx in range(10, 370, 22):
                window(blk, wx, 30 + fl * 21, 8, 12, on=False)
        for ax in (90, 280):                         # arched entrances
            blk.rect(ax - 10, 150, ax + 10, 180, "c2")
            blk.fill(ellipse_mask(380, 180, ax, 152, 8, 8), "q0")
            blk.rect(ax - 8, 152, ax + 9, 180, "q0")
        blk.rect(170, 0, 210, 12, "c2")
        ptext(blk, 190, 3, "1890", "q1", None, "m")
        self.block = blk
        self.people = [Walker("woman", 130, 0, ("brown", "bun")), Walker("man", 316, 0, ("cap", ("W", "w", "x")))]

    def draw(self, t):
        F = self.sky.copy()
        gy = 214
        tc = t - self.t_clear
        F.rect(0, gy, W, H, "c1")
        F.hline(0, W - 1, gy, "c2")
        for x, hc, dl, top in self.houses:
            u = clamp01((tc - dl) / 1.2) if tc > 0 else 0
            if u >= 1:
                continue
            sink = int(150 * ease(u) * ease(u))
            sub = Canvas(hc.w, 150 - sink)
            sub.a[:] = hc.a[:150 - sink]
            sub.m[:] = hc.m[:150 - sink]
            F.paste(sub, -x, -(gy - 150 + sink))
        # washing, strung between the houses, while they stand
        if tc < 0.2:
            for xa, xb, y, i, sd in self.lines:
                rng = np.random.default_rng(sd)
                for k in range(xb - xa):
                    yy = gy - 150 + y + int(3 * math.sin(math.pi * k / max(1, xb - xa)))
                    F.px(xa + k, yy, "o")
                n = (xb - xa) // 9
                for k in range(n):
                    gx = xa + 4 + k * 9 + int(rng.integers(0, 3))
                    yy = gy - 150 + y + int(3 * math.sin(math.pi * (gx - xa) / max(1, xb - xa))) + 1
                    sw = int(round(math.sin(t * 2.3 + k) * 1))
                    c = ["n3", "b3", "e2", "p3", "n2"][int(rng.integers(0, 5))]
                    hgt = int(rng.integers(5, 9))
                    F.rect(gx + sw, yy, gx + 5 + sw, yy + hgt, c)
                    F.px(gx + 1, yy, "o")
                    F.px(gx + 4, yy, "o")
        for x, hc, dl, top in self.houses:
            if tc > dl:
                age = (tc - dl) % 1.0
                for j in range(4):
                    puff(F, x + 8 + j * hc.w // 4, gy - 4 - (j % 2) * 8, age, life=1.0, size=7,
                         c=("c4", "c3", "c2"))
        # the people living there walk away before the clearance
        Sp = F
        for i, p in enumerate(self.people):
            lv = clamp01((t - self.t_clear + 1.4) / 1.5)
            if lv <= 0:
                spr = vic(p.kind, 0, *(p.args + (True,))) if p.kind == "man" else vic("woman", 0, p.args[0], True,
                                                                                       p.args[1], True)
                Sp.sprite(spr, p.x0, gy - spr.h + 1, i == 1)
            else:
                d = -1 if i == 0 else 1
                xx = p.x0 + d * 30 * (t - self.t_clear + 1.4)
                ph = frame_of(t, 4)
                spr = vic("man", ph, *p.args) if p.kind == "man" else vic("woman", ph, p.args[0], True, p.args[1])
                Sp.sprite(spr, xx, gy - spr.h + 1, d < 0)
        tr = t - self.t_rise
        if tr > 0:
            u = ease_out(clamp01(tr / 2.0))
            hh = int(180 * u)
            sub = Canvas(380, hh)
            sub.a[:] = self.block.a[:hh]
            sub.m[:] = self.block.m[:hh]
            F.paste(sub, -50, -(gy - hh))
            ptext(F, 240, 20, "MODEL DWELLINGS", "p4", "o", "m", k=2, n=typed_n(t, self.t_rise + 0.5, 18), outline=True)
        if 0 < tc and tr <= 0:
            ptext(F, 240, 20, "SLUMS CLEARED", "p4", "o", "m", k=2, n=typed_n(t, self.t_clear + 0.3, 18), outline=True)
        return F.a


@register("legacy")
class Legacy(PxSet):
    def build(self):
        t1 = self.w(1, "newspapers", lead=0.4)
        t2 = self.w(2, "and", lead=0.3)
        dawn = DawnView(t1 + 0.6)
        globe = GlobeView(t2 - t1 + 0.6)
        slum = SlumView(self.dur - t2, self.w(2, "cleared", lead=0.6) - t2, self.w(2, "followed", lead=0.8) - t2)
        self.shots = [
            Shot(0.0, dawn.draw, focus=lambda t: 200.0),
            Shot(t1, lambda t: globe.draw(t - t1), focus=lambda t: 240.0),
            Shot(t2, lambda t: slum.draw(t - t2), focus=lambda t: 240.0),
        ]


# ====================================================================== takeaway
@register("takeaway")
class Takeaway(PxSet):
    def build(self):
        t1 = self.w(1, "but", lead=0.3)
        fig = FogFigureView(t1 + 0.6, 0.4)
        row = CandleRow([-1.0] * 5, cameos=True, t_names=[0.0] * 5, dates=True)
        self.shots = [
            Shot(0.0, fig.draw, focus=lambda t: fig.focus(t)),
            Shot(t1, lambda t: row.draw(t - t1, names_all=True), focus=lambda t: 240.0),
        ]


# ====================================================================== end card
@register("end")
class EndRipper(common.EndCard):
    """The end card: London rooftops and chimneys under the moon."""

    def build(self):
        S = sky("smog", W, H, horizon=200, sun=None)
        moon(S, 380, 60, 12)
        L = Canvas(W, H)
        skyline(L, 214, -10, W + 10, np.random.default_rng(3), "q1", dome_at=(150, 80))
        skyline(L, 240, -10, W + 10, np.random.default_rng(8), "q0")
        L.rect(0, 240, W, H, "q0")
        self.bg = S
        self.land = L
        self.shots = [Shot(0.0, self.draw)]

    def draw(self, t):
        F = self.bg.copy()
        stars(F, np.random.default_rng(9), 90, t, y1=150)
        F.paste(self.land)
        for i, x in enumerate((60, 240, 420)):
            smoke(F, x, 200 - i * 6, t + i, n=4, c=("q2", "q1", "q1"))
        return F.a
