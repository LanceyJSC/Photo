"""The Colosseum, in the hand-made pixel look (see pxkit for the rules).

Tone: the games were violent, but nothing here is: crowds, animals and gladiators sparring, never wounds.

The amphitheatre itself is drawn by `facade`: an elevation of the outer wall bent round an oval, so the
bays shrink toward the edges the way they do in a photograph. Each bay is a pier with a half column and an
arch; the top storey is a solid attic with small windows, pilasters and the corbels that held the masts.
The same drawing does the half-built timelapse, the masts of the awning, and the ruin with its clamp holes.
"""
from __future__ import annotations

import math

import numpy as np

from . import common
from .engine import Shot, register, zoom_box
from .pxkit import (SKY_KINDS, C, Canvas, Clouds, H, W, birds, checker, clamp01, cloud_specs, ease, ease_out,
                    ellipse_mask, grid, micro, moon, poly_mask, puff, rope, shift, sky, smoke, stars, sun_disc)
from .pxroman import BLUE, BROWN, GREEN, LINEN, RED, WHITE, crowd, rom, silhouette
from .pxscene import FPS, PxSet, frame_of, outline_of, ptext, text_w, typed_n

SKY_KINDS.setdefault("dusk", ["q1", "q2", "q3", "s2", "s3", "s4", "s5", "s6"])
SKY_KINDS.setdefault("morning", ["a2", "a3", "a4", "a5", "a6", "s7", "s8"])
SKY_KINDS.setdefault("grey", ["q2", "q3", "m1", "m2", "m3", "c3", "c4"])

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 + 1 / 32
NUMS = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV", "XV", "XVI", "XVII",
        "XVIII", "XIX", "XX", "XXI", "XXII", "XXIII", "XXIV", "XXV", "XXVI", "XXVII", "XXVIII", "XXIX", "XXX",
        "XXXI", "XXXII", "XXXIII", "XXXIV", "XXXV", "XXXVI", "XXXVII", "XXXVIII", "XXXIX", "XL"]


def up(a, k):
    return a if k == 1 else a.repeat(k, 0).repeat(k, 1)


def roman(n):
    vals = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
            (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]
    out = ""
    for v, s in vals:
        while n >= v:
            out += s
            n -= v
    return out


def dither_sprite(F: Canvas, spr, x, y, u, flip=False):
    if u <= 0:
        return
    a = (spr.flipped if flip else spr.a).copy()
    if u < 1:
        hh, ww = a.shape[:2]
        th = np.tile(BAYER, (hh // 4 + 1, ww // 4 + 1))[:hh, :ww]
        a[..., 3] = np.where(th < u, a[..., 3], 0)
    F.sprite(a, x, y)


def label(F, x, y, s, c="n4", k=1, n=None, anchor="m"):
    ptext(F, x, y, s, c, "o", anchor, k=k, n=n, outline=True)


# ====================================================================== landscape
PINE = ["....ooooooo.....", "..ooSSSsSSSoo...", ".oSSssSSSssSSo..", "oSsssssssssssSo.", ".ooossssssssooo.",
        "....ooooWooo....", ".......oWo......", ".......oWo......", ".......oWo......", "......oWWo......"]
CYPRESS = ["..o..", ".oSo.", ".oSo.", "oSso.", "oSso.", "oSsSo", "oSsso", "oSsso", "oSsso", "oSsso", ".oso.", "..W..",
           "..W.."]


def hills(L: Canvas, base, rng, c=("v1", "v2"), amp=18, x0=0, x1=None, trees=True):
    x1 = L.w if x1 is None else x1
    ph = rng.random() * 6
    for x in range(x0, x1):
        h = amp * (0.55 + 0.25 * math.sin(x * 0.011 + ph) + 0.2 * math.sin(x * 0.037 + ph * 2))
        y = int(base - h)
        L.vline(x, y, base + 40, c[0])
        L.px(x, y, c[1])
    if trees:
        pine = grid(PINE)
        cyp = grid(CYPRESS)
        for _ in range((x1 - x0) // 60):
            x = int(rng.integers(x0, x1))
            h = amp * (0.55 + 0.25 * math.sin(x * 0.011 + ph) + 0.2 * math.sin(x * 0.037 + ph * 2))
            y = int(base - h)
            if rng.random() < 0.5:
                L.sprite(pine, x - 8, y - pine.h + 3)
            else:
                L.sprite(cyp, x - 2, y - cyp.h + 2)


def pine(L: Canvas, x, base, big=False):
    spr = grid(PINE)
    if big:
        a = spr.a.repeat(2, 0).repeat(2, 1)
        L.sprite(a, x - 16, base - a.shape[0])
    else:
        L.sprite(spr, x - 8, base - spr.h)


def cypress(L: Canvas, x, base):
    spr = grid(CYPRESS)
    L.sprite(spr, x - 2, base - spr.h)


def house(L: Canvas, x0, x1, top, base, rng, wall=None, roof="j2"):
    """A Roman house or block of flats: ochre walls, small dark windows, a terracotta roof."""
    wall = wall or ["t4", "t3", "l4", "d5", "t5"][int(rng.integers(0, 5))]
    L.rect(x0, top, x1, base, wall)
    L.vline(x0, top, base - 1, "l2")
    for y in range(top + 5, base - 6, 9):
        for x in range(x0 + 3, x1 - 4, 7):
            if rng.random() < 0.75:
                L.rect(x, y, x + 3, y + 4, "w1")
                L.hline(x, x + 2, y + 4, "l5")
    # roof: a low gable of tiles
    rh = max(3, (x1 - x0) // 8)
    for k in range(rh):
        L.hline(x0 - 2 + k, x1 + 1 - k, top - 1 - k, roof if k % 2 == 0 else "j1")
    L.hline(x0 - 2, x1 + 1, top - 1, "j3")


def temple(L: Canvas, x0, base, w=60, h=44, c=("l3", "l5", "l6")):
    """A temple front: steps, columns, a pediment."""
    L.rect(x0 - 4, base - 4, x0 + w + 4, base, c[1])
    L.hline(x0 - 4, x0 + w + 3, base - 4, c[2])
    L.rect(x0 - 2, base - 7, x0 + w + 2, base - 4, c[1])
    top = base - h
    L.rect(x0, top, x0 + w, top + 5, c[1])
    L.hline(x0, x0 + w - 1, top + 5, c[0])
    for x in range(x0 + 2, x0 + w - 2, 8):
        L.rect(x, top + 6, x + 4, base - 7, c[2])
        L.vline(x + 3, top + 6, base - 8, c[1])
    for k in range(10):
        L.hline(x0 + k * 3, x0 + w - k * 3, top - k, c[1] if k else c[2])
    L.hline(x0, x0 + w, top, c[2])


def city(L: Canvas, base, x0, x1, rng, far=True):
    x = x0
    while x < x1:
        bw = int(rng.integers(18, 40))
        top = base - int(rng.integers(14, 40))
        house(L, x, x + bw, top, base, rng)
        x += bw + int(rng.integers(-2, 3))
    if far:
        shift(L.a, L.m & (np.arange(L.h)[:, None] < base + 1), -1)


def paving(L: Canvas, y0, y1, x0=0, x1=None, c=("l3", "l4", "l5")):
    """Big travertine paving slabs in perspective: rows get taller toward the viewer."""
    x1 = L.w if x1 is None else x1
    L.rect(x0, y0, x1, y1, c[1])
    rng = np.random.default_rng(3)
    y = y0
    r = 0
    while y < y1:
        hgt = 2 + r
        L.hline(x0, x1 - 1, y, c[0])
        wd = 10 + r * 5
        off = int(rng.integers(0, wd))
        for x in range(x0 - off, x1, wd):
            L.vline(x, y + 1, y + hgt, c[0])
            L.hline(x + 1, x + wd - 2, y + 1, c[2])
        y += hgt + 1
        r += 1
    for _ in range((x1 - x0) * (y1 - y0) // 90):
        L.px(int(rng.integers(x0, x1)), int(rng.integers(y0, y1)), c[0])


# ====================================================================== the amphitheatre
STONE = {"lit": "l6", "mid": "l5", "shade": "l4", "deep": "l3", "dark": "l2", "void": "l1", "black": "w0"}


def facade(L: Canvas, cx, base, R, Ht, theta=(-80, 80), curve=10, storeys=4.0, start=0.0, masts=False,
           ruin=None, holes=False, numbers=False, sun=-1, bays=80, inner=True, mast_t=0.0, flag_t=None):
    """The outer wall of the Colosseum.

    cx, base: centre and ground line; R: half-width on screen; Ht: full height (four storeys);
    theta: visible arc in degrees; curve: how much the bands bow downward at the centre (a view from a
    little below the middle); storeys: how much is built (3.4 = three arcades and 40% of the attic);
    ruin: angle in degrees beyond which the outer ring is gone (the inner ring is shown instead);
    numbers: roman numerals over the ground-floor arches; sun: -1 lit from the left.
    """
    hs = [0.0, 0.24, 0.46, 0.67, 1.0]                     # storey bands as a fraction of Ht
    step = 360.0 / bays
    k0 = int(math.floor(theta[0] / step)) - 1
    k1 = int(math.ceil(theta[1] / step)) + 1

    eye = Ht * 0.08                                       # eye height above the ground line

    def S(a):
        return 1.0 / (1.0 + curve * 0.03 * (1 - math.cos(math.radians(a))))

    def X(a):
        return cx + R * math.sin(math.radians(a))

    def Y(a, f):
        return base - eye - (f * Ht - eye) * S(a)

    tones = []
    for k in range(k0, k1):
        a0, a1 = k * step, (k + 1) * step
        if a1 < theta[0] or a0 > theta[1]:
            continue
        a0c, a1c = max(a0, theta[0]), min(a1, theta[1])
        xa, xb = X(a0c), X(a1c)
        if xb - xa < 0.5:
            continue
        am = (a0c + a1c) / 2
        lightk = -math.sin(math.radians(am)) * sun        # >0 facing the sun
        lit = "lit" if lightk > 0.5 else ("mid" if lightk > -0.45 else "shade")
        lit_c = STONE[lit]
        side_c = STONE["shade" if lit in ("lit", "mid") else "deep"]
        ruined = ruin is not None and am > ruin
        top_f = storeys
        if ruined:
            # the outer ring stops in a broken, stepped slope; beyond it only the inner ring stands
            d = am - ruin
            top_f = min(storeys, max(0.0, 4.0 - d * 0.2 - 0.15 * ((k * 7) % 3)))
        xi0, xi1 = int(round(xa)), int(round(xb))
        if xi1 <= xi0:
            continue
        bw = xi1 - xi0
        for s in range(4):
            f0, f1 = hs[s], hs[s + 1]
            built = clamp01((top_f - s))
            if built <= 0:
                break
            if s < start - 1e-6:
                continue
            fs = f0 + (f1 - f0) * built
            ya, yb = Y(am, fs), Y(am, f0)
            y_top, y_bot = int(round(ya)), int(round(yb))
            L.rect(xi0, y_top, xi1, y_bot, lit_c)
            if s < 3:
                # arch opening and pier with half column
                ow = max(1, int(round(bw * 0.58)))
                ox = xi0 + (bw - ow) // 2
                full_top = int(round(Y(am, f1)))
                cap = int(round(Y(am, f0 + (f1 - f0) * 0.8)))
                spring = int(round(Y(am, f0 + (f1 - f0) * 0.62)))
                if ow >= 2:
                    rr = ow / 2
                    ys0 = max(y_top, cap)
                    for yy in range(ys0, y_bot - (1 if s == 0 else 2)):
                        if yy < spring:
                            dy = (spring - yy) / max(1.0, spring - cap)
                            half = rr * math.sqrt(max(0.0, 1 - dy * dy))
                            xa2, xb2 = int(round(ox + rr - half)), int(round(ox + rr + half)) - 1
                        else:
                            xa2, xb2 = ox, ox + ow - 1
                        if xb2 >= xa2:
                            L.hline(xa2, xb2, yy, STONE["void"])
                            # the inner ring seen through the arch: a lighter pier further in
                            if inner and ow >= 5 and yy > spring - 1:
                                ix = xa2 + int((xb2 - xa2) * (0.15 if sun < 0 else 0.55))
                                L.hline(ix, min(xb2, ix + max(1, ow // 4)), yy, STONE["dark"])
                            L.px(xa2, yy, STONE["dark"] if sun < 0 else STONE["void"])
                    # half column on the pier (at the bay edge)
                    if bw >= 6:
                        L.vline(xi0, max(y_top, full_top), y_bot - 1, side_c)
                        L.vline(xi0 + 1, max(y_top, full_top), y_bot - 1, STONE["lit"] if lit != "deep" else lit_c)
                if numbers and s == 0 and bw >= 9 and built >= 1:
                    n = (k % 80) + 1
                    num = roman(n)
                    if text_w(num) <= bw - 1:
                        ptext(L, (xi0 + xi1) // 2, cap - 9, num, STONE["void"], None, "m")
            else:
                # the attic: pilasters, small windows in every other bay, corbels near the top
                if bw >= 4:
                    L.vline(xi0, y_top, y_bot - 1, side_c)
                    L.vline(xi0 + 1, y_top, y_bot - 1, STONE["lit"] if lit != "deep" else lit_c)
                if k % 2 == 0 and bw >= 5:
                    wy = int(round(Y(am, f0 + (f1 - f0) * 0.42)))
                    if wy > y_top + 2:
                        ww = max(2, bw // 3)
                        wx = xi0 + (bw - ww) // 2
                        L.rect(wx, wy, wx + ww, wy + max(3, int(Ht * 0.05)), STONE["void"])
                if built >= 1:
                    cy = int(round(Y(am, f0 + (f1 - f0) * 0.85)))
                    for xx in (xi0 + bw // 3, xi0 + 2 * bw // 3):
                        L.px(xx, cy, STONE["dark"])
                        L.px(xx, cy + 1, STONE["void"])
                    if masts:
                        mx = xi0 + bw // 2
                        mh = int(Ht * 0.12 * mast_t)
                        if mh > 0:
                            L.vline(mx, y_top - mh, y_top - 1, "w2")
                            L.px(mx, y_top - mh, "w3")
                            if flag_t is not None and k % 2 == 0 and bw >= 4:
                                fl = int(flag_t * 6 + k) % 2
                                L.rect(mx + 1, y_top - mh, mx + 6 + fl, y_top - mh + 4,
                                       "z2" if (k // 2) % 2 else "y2")
                                L.px(mx + 5 + fl, y_top - mh + 4, "z1" if (k // 2) % 2 else "y1")
            # cornice / string course at the top of each storey
            if built >= 1:
                L.hline(xi0, xi1 - 1, y_top, STONE["lit"] if lit in ("lit", "mid") else STONE["mid"])
                L.hline(xi0, xi1 - 1, y_top + 1, STONE["shade"] if lit != "deep" else STONE["dark"])
            elif built > 0:                                # rough top of a storey still being built
                for xx in range(xi0, xi1):
                    if (xx * 7 + s) % 5 == 0:
                        L.px(xx, y_top - 1, STONE["mid"])
        if ruined and top_f < storeys:
            # broken top edge
            yb = int(round(Y(am, top_f)))
            for xx in range(xi0, xi1):
                if (xx * 13) % 7 < 3:
                    L.px(xx, yb, STONE["void"])
                    L.px(xx, yb + 1, STONE["dark"])
        tones.append((xi0, xi1, am))
    # clamp holes: small dark pocks scattered over the stone
    if holes:
        rng = np.random.default_rng(11)
        x_lo, x_hi = int(X(theta[0])), int(X(theta[1]))
        for _ in range(int((x_hi - x_lo) * Ht / 55)):
            x = int(rng.integers(x_lo, x_hi))
            a = math.degrees(math.asin(max(-1, min(1, (x - cx) / R))))
            f = rng.random()
            y = int(Y(a, f))
            if 0 <= x < L.w and 0 <= y < L.h and L.m[y, x]:
                c = tuple(L.a[y, x])
                if c not in (tuple(C["l1"]), tuple(C["w0"])):
                    L.px(x, y, "l2")
                    if rng.random() < 0.5:
                        L.px(x + 1, y, "l3")
    return tones


def inner_ring(L: Canvas, cx, base, R, Ht, theta, curve=8, sun=-1, holes=True):
    """The lower inner ring exposed where the outer wall fell: two storeys of brick-and-tufa arches."""
    rng = np.random.default_rng(4)
    step = 360 / 80
    for k in range(int(theta[0] // step), int(theta[1] // step) + 1):
        a0, a1 = max(theta[0], k * step), min(theta[1], (k + 1) * step)
        if a1 <= a0:
            continue
        xa, xb = cx + R * math.sin(math.radians(a0)), cx + R * math.sin(math.radians(a1))
        xi0, xi1 = int(round(xa)), int(round(xb))
        if xi1 <= xi0:
            continue
        am = (a0 + a1) / 2
        top = base - Ht * (0.48 - 0.1 * abs(math.sin(k * 1.7))) + curve * math.cos(math.radians(am))
        bot = base + curve * math.cos(math.radians(am))
        lt = -math.sin(math.radians(am)) * sun
        c = "l4" if lt > 0.3 else ("l3" if lt > -0.3 else "l2")
        L.rect(xi0, int(top), xi1, int(bot), c)
        bw = xi1 - xi0
        for s, (f0, f1) in enumerate(((0.0, 0.5), (0.5, 0.95))):
            y0 = bot - (bot - top) * f1
            y1 = bot - (bot - top) * f0
            ow = int(bw * 0.55)
            if ow >= 2:
                ox = xi0 + (bw - ow) // 2
                L.rect(ox, int(y0 + (y1 - y0) * 0.3), ox + ow, int(y1) - 1, "l1")
            L.hline(xi0, xi1 - 1, int(y0), "l5")
        for xx in range(xi0, xi1):
            if rng.random() < 0.5:
                L.px(xx, int(top), "l2")
        for _ in range(bw):                       # patches of exposed brick
            x, y = int(rng.integers(xi0, xi1)), int(rng.integers(int(top) + 2, int(bot) - 2))
            L.hline(x, x + 2, y, "x3")


# ====================================================================== shared views
def rome_sky(kind="day", w=W, h=H, horizon=196, sun=(390, 60), clouds=True, seed=3):
    S = sky(kind, w, h, horizon=horizon, sun=sun if kind != "day" else None, sun_r=13)
    return S


class Panorama:
    """The Colosseum in its city: sky, hills with pines, roofs, the amphitheatre, a paved square, people.
    Used by several sets with different light, builds and states."""

    def __init__(self, width=W + 160, kind="day", cx=None, base=206, R=200, Ht=118, storeys=4.0, masts=False,
                 ruin=None, holes=False, seed=5, people=True, modern=False, sun=(380, 46), numbers=False, curve=10,
                 theta=(-80, 80), city_y=None, hills_y=None):
        rng = np.random.default_rng(seed)
        self.width, self.kind, self.base = width, kind, base
        cx = width // 2 if cx is None else cx
        self.cx, self.R, self.Ht = cx, R, Ht
        S = sky(kind, width, H, horizon=base - 10, sun=sun if kind not in ("day",) else None, sun_r=12)
        self.sky = S
        self.clouds = Clouds(cloud_specs(np.random.default_rng(seed + 1), 7, width * 2, 20, 110), w=width * 2)
        back = Canvas(width, H)
        hills(back, (hills_y or base - Ht + 16), rng, ("v1", "v2") if kind == "day" else ("q2", "q3"), amp=22)
        city(back, city_y or base + 2, -10, width + 10, rng)
        if kind != "day":
            shift(back.a, back.m, -1)
        self.back = back
        self.args = dict(cx=cx, base=base, R=R, Ht=Ht, storeys=storeys, masts=masts, ruin=ruin, holes=holes,
                         numbers=numbers, curve=curve, theta=theta)
        L = Canvas(width, H)
        if ruin is not None:
            inner_ring(L, cx, base - 3, R * 0.88, Ht, (ruin + 2, theta[1] - 4))
        facade(L, **self.args)
        if kind in ("dawn", "dusk", "sunset"):
            shift(L.a, L.m, -1)
        self.amph = L
        G = Canvas(width, H)
        paving(G, base + 2, H)
        self.ground = G
        self.people = people
        self.rng = rng
        self.walkers = []
        if people:
            for i in range(14):
                x0 = float(rng.integers(-40, width + 40))
                sp = float(rng.choice([-1, 1]) * (4 + rng.random() * 6))
                y = int(base + 8 + rng.integers(0, 40))
                self.walkers.append((x0, sp, y, i))

    def draw(self, t, ox=0, F=None, drift=True, extra=None, storeys=None, masts_t=None, flags=False):
        F = self.sky.copy() if F is None else F
        if self.kind == "day" and drift:
            self.clouds.draw(F, int(t * 2) + int(ox * 0.1))
        out = Canvas(W, H)
        out.a[:] = F.a[:, int(ox * 0.3):int(ox * 0.3) + W] if F.w > W else F.a
        out.m[:] = True
        out.paste(self.back, int(ox * 0.5))
        if storeys is not None or masts_t is not None:
            L = Canvas(self.width, H)
            a = dict(self.args)
            if storeys is not None:
                a["storeys"] = storeys
            if masts_t is not None:
                a["masts"] = True
                a["mast_t"] = masts_t
                if flags:
                    a["flag_t"] = t
            facade(L, **a)
            out.paste(L, int(ox))
        else:
            out.paste(self.amph, int(ox))
        out.paste(self.ground, int(ox))
        if extra:
            extra(out, t, ox)
        for x0, sp, y, i in sorted(self.walkers, key=lambda w: w[2]):
            x = (x0 + sp * t) % (self.width + 80) - 40 - ox
            ph = frame_of(t, 2, 6, i)
            micro(out, int(x), y, ph, sp < 0)
        return out


# ====================================================================== stands and arena pieces
def stands(L: Canvas, x0, x1, y_top, y_bot, seed=1, rows=None, t=0.0, cheer=0.0, arc=0, pitch=4, row_h=6,
           wall=("l3", "l4", "l5"), crowd_on=True):
    """Tiers of stone seating seen from across the arena, packed with spectators. arc bows the rows up
    toward the middle (the far side of the oval)."""
    L.rect(x0, y_top, x1, y_bot, wall[0])
    y = y_top
    while y < y_bot:
        L.hline(x0, x1 - 1, y, wall[2])
        L.hline(x0, x1 - 1, y + 1, wall[1])
        y += row_h
    if crowd_on:
        crowd(L, x0, y_top + 2, x1, y_bot - 2, seed, t=t, cheer=cheer, pitch=pitch, row_h=row_h)
    # gangway stairs cutting the tiers into wedges
    for x in range(x0 + 30, x1, 64):
        L.rect(x, y_top, x + 3, y_bot, wall[1])
        for yy in range(y_top, y_bot, 2):
            L.hline(x, x + 2, yy, wall[2])


def podium(L: Canvas, x0, x1, y0, y1):
    """The marble-faced wall round the arena, with a painted band."""
    L.rect(x0, y0, x1, y1, "c4")
    L.hline(x0, x1 - 1, y0, "c5")
    L.hline(x0, x1 - 1, y0 + 2, "e1")
    L.hline(x0, x1 - 1, y0 + 3, "e2")
    L.hline(x0, x1 - 1, y1 - 1, "c2")
    for x in range(x0 + 10, x1, 24):
        L.vline(x, y0 + 4, y1 - 2, "c3")


def sand(L: Canvas, x0, x1, y0, y1, seed=2):
    rng = np.random.default_rng(seed)
    L.rect(x0, y0, x1, y1, "d5")
    L.hline(x0, x1 - 1, y0, "d6")
    for _ in range((x1 - x0) * (y1 - y0) // 14):
        x, y = int(rng.integers(x0, x1)), int(rng.integers(y0, y1))
        L.px(x, y, "d4" if rng.random() < 0.6 else "d6")


def bars(F: Canvas, x0, y0, x1, y1, c="m1", gap=4):
    for x in range(x0, x1 + 1, gap):
        F.vline(x, y0, y1, c)
    F.hline(x0, x1, y0, c)
    F.hline(x0, x1, y1, c)


def brickwall(L: Canvas, x0, y0, x1, y1, seed=0, tone=("x1", "x2", "x3")):
    """Roman brick-faced wall: long thin bricks, wide mortar joints."""
    rng = np.random.default_rng(seed)
    L.rect(x0, y0, x1, y1, tone[1])
    for y in range(y0 + 2, y1, 3):
        L.hline(x0, x1 - 1, y, tone[0])
        off = 0 if (y // 3) % 2 else 6
        for x in range(x0 + off, x1, 12):
            L.px(x, y - 1, tone[0])
    for _ in range((x1 - x0) * (y1 - y0) // 50):
        x, y = int(rng.integers(x0, x1)), int(rng.integers(y0, y1))
        if (y - y0) % 3 != 2:
            L.hline(x, x + int(rng.integers(1, 4)), y, tone[2])


def arch_void(L: Canvas, cx, top, w, bot, c="x0"):
    r = w / 2
    for y in range(int(top), int(bot)):
        if y < top + r:
            dy = (top + r - y) / r
            half = r * math.sqrt(max(0, 1 - dy * dy))
        else:
            half = r
        L.hline(int(round(cx - half)), int(round(cx + half)) - 1, y, c)


class UnderView:
    """Cross-section of the arena and the hypogeum beneath it: cages, workshops, and a lift worked by a
    capstan that raises a lion in a cage up to a trapdoor in the sand.

    The canvas is taller than the screen; `oy` scrolls from the stands down into the tunnels."""
    AY = 150           # top of the sand
    L1 = 272           # floor of the upper level
    L2 = 392           # floor of the lower level
    SX = 300           # left edge of the lift shaft

    def __init__(self, seed=3):
        h = 400
        self.h = h
        S = sky("day", W, h, horizon=120, sun=None)
        L = Canvas(W, h)
        stands(L, 0, W, 60, 132, seed=seed)
        podium(L, 0, W, 132, 147)
        sand(L, 0, W, self.AY - 3, self.AY + 1)
        L.rect(0, self.AY + 1, W, self.AY + 6, "w2")              # floor planks
        for x in range(0, W, 14):
            L.vline(x, self.AY + 1, self.AY + 5, "w1")
        L.hline(0, W - 1, self.AY + 6, "w1")
        # the hypogeum: brick walls, two levels, arched corridors
        brickwall(L, 0, self.AY + 7, W, self.L2 + 8, seed=2)
        for x in range(30, W, 70):
            L.rect(x - 3, self.AY + 7, x + 3, self.AY + 14, "w1")      # beams under the floor
        for lvl_top, lvl_bot in ((self.AY + 14, self.L1), (self.L1 + 6, self.L2)):
            for cx in (40, 120, 200, 390, 450):
                arch_void(L, cx, lvl_top + 22, 34, lvl_bot, "x0")
                L.vline(int(cx - 17), lvl_top + 30, lvl_bot - 1, "x1")
        L.rect(0, self.L1, W, self.L1 + 6, "l3")                     # the floor between levels
        L.hline(0, W - 1, self.L1, "l5")
        L.rect(0, self.L2, W, 400, "l2")
        L.hline(0, W - 1, self.L2, "l4")
        # cages with bars on the upper level and the lower level
        for cx, lvl in ((40, self.L1), (120, self.L1), (390, self.L2), (450, self.L2)):
            bars(L, cx - 16, lvl - 26, cx + 16, lvl - 1, "m1")
        # the shaft: timber guides
        sx = self.SX
        L.rect(sx, self.AY - 3, sx + 32, self.L2, "x0")
        L.vline(sx - 1, self.AY + 7, self.L2 - 1, "w2")
        L.vline(sx + 32, self.AY + 7, self.L2 - 1, "w2")
        for y in range(self.AY + 12, self.L2, 20):
            L.hline(sx - 2, sx - 1, y, "w3")
            L.hline(sx + 32, sx + 33, y, "w3")
        # pulley at the top of the shaft
        L.fill(ellipse_mask(W, h, sx + 16, self.AY + 12, 4, 4), "w3")
        L.px(sx + 16, self.AY + 12, "w0")
        # underground it is dim: darker everywhere except round the torches, with a dithered edge
        self.torches = [(80, self.AY + 40), (215, self.L1 - 60), (420, self.AY + 40), (110, self.L1 + 40),
                        (300 - 20, self.L1 + 50), (440, self.L1 + 44)]
        ys, xs = np.mgrid[0:h, 0:W]
        lv = np.zeros((h, W), np.float32)
        for tx, ty in self.torches:
            lv = np.maximum(lv, np.clip(1 - np.hypot(xs - tx, (ys - ty) * 1.2) / 60, 0, 1))
        th = np.tile(BAYER, (h // 4 + 1, W // 4 + 1))[:h, :W]
        k = np.where(lv * 2 > th + 0.6, 0, -1) + np.where(lv * 2 > th + 1.3, 1, 0)
        under = (ys > self.AY + 6) & (ys < self.L2 + 8)
        shift(L.a, under & (k != 0), k)
        self.sky, self.L = S, L
        self.animals = [(40, self.L1, 0), (120, self.L1, 1), (450, self.L2, 0)]

    def frame(self, t, oy=0, u=0.0, t_out=None, cheer=0.0, labels=None):
        """u: how far the lift has risen (0 bottom, 1 at the sand). t_out: time since the lion stepped out."""
        h = self.h
        F = self.sky.copy()
        F.paste(self.L, 0, 0)
        # crowd animation on the stands
        if cheer > 0:
            crowd(F, 0, 62, W, 130, 3, t=t, cheer=cheer)
        # animals pacing in their cages
        for cx, lvl, k in self.animals:
            spr = rom("lion", frame_of(t, 2, 4, k))
            x = cx - 15 + int(3 * math.sin(t * 0.8 + k))
            F.sprite(spr, x, lvl - spr.h, k % 2 == 1)
            bars(F, cx - 16, lvl - 26, cx + 16, lvl - 1, "m1")
        for i, (tx, ty) in enumerate(self.torches):
            F.vline(tx, ty + 2, ty + 7, "w2")
            fl = grid([["..f..", ".fFf.", ".fYf."], [".f...", ".fFf.", ".fYf."], ["...f.", ".fFf.", ".fYf."]][
                frame_of(t, 3, 8, i)], f="f2", F="f3", Y="f4")
            F.sprite(fl, tx - 2, ty - 1)
        # workers on the levels
        f = frame_of(t, 2, 3)
        F.sprite(rom("worker", "mason", f), 168, self.L2 - 40)
        F.sprite(rom("worker", "carry", frame_of(t, 4, 6)), int(60 + (t * 12) % 120), self.L2 - 46)
        # capstan on the upper level, left of the shaft
        px = 250
        F.rect(px - 2, self.L1 - 70, px + 3, self.L1, "w2")
        F.vline(px - 2, self.L1 - 70, self.L1 - 1, "w1")
        drum_y0, drum_y1 = self.L1 - 44, self.L1 - 30
        F.rect(px - 6, drum_y0, px + 7, drum_y1, "w2")
        turn = int(u * 60) if u < 1 else 60
        for y in range(drum_y0, drum_y1):
            if (y + turn) % 3 == 0:
                F.hline(px - 6, px + 6, y, "r1")
        bar_y = self.L1 - 26
        F.hline(px - 30, px + 31, bar_y, "w3")
        F.hline(px - 30, px + 31, bar_y + 1, "w1")
        moving = 0 < u < 1
        ph = frame_of(t, 4, 8) if moving else 1
        F.sprite(rom("capstan", ph), px - 50, self.L1 - 40)
        F.sprite(rom("capstan", (ph + 2) % 4), px + 24, self.L1 - 40, True)
        # rope: drum -> pulley -> cage
        sx = self.SX
        cage_h = 34
        y_cage_bot = int(self.L2 - (self.L2 - self.AY) * ease(u))
        y_cage_top = y_cage_bot - cage_h
        F.line(px + 7, drum_y0 + 4, sx + 12, self.AY + 10, "r1")
        F.vline(sx + 16, self.AY + 16, max(self.AY + 16, y_cage_top - 1), "r1")
        # the cage on its platform
        F.rect(sx + 1, y_cage_bot - 2, sx + 32, y_cage_bot + 1, "w2")
        F.hline(sx + 1, sx + 31, y_cage_bot + 1, "w1")
        if t_out is None:
            lion = rom("lion", 0)
            F.sprite(lion, sx + 2, y_cage_bot - 2 - lion.h)
        bars(F, sx + 1, y_cage_top, sx + 31, y_cage_bot - 2, "w1", gap=5)
        # trapdoor: a hinged plank that swings up as the cage arrives
        door = clamp01((u - 0.82) / 0.15)
        ang = door * math.pi * 0.45
        hx, hy = sx + 32, self.AY - 2
        ln = 32
        F.line(hx, hy, hx - ln * math.cos(ang), hy - ln * math.sin(ang), "w3")
        F.line(hx, hy + 1, hx - ln * math.cos(ang), hy + 1 - ln * math.sin(ang), "w1")
        if door < 0.05:
            F.rect(sx, self.AY - 3, sx + 32, self.AY + 1, "d5")
            F.hline(sx, sx + 31, self.AY - 3, "d6")
        # the lion steps out onto the sand
        if t_out is not None:
            lion = rom("lion", frame_of(t_out, 2, 6))
            lx = sx + 2 - int(18 * t_out)
            F.sprite(lion, lx, self.AY - lion.h + 1, True)
        if labels:
            labels(F)
        out = Canvas(W, H)
        y0 = int(oy)
        out.a[:] = F.a[y0:y0 + H]
        out.m[:] = True
        return out


class LiftView:
    """The lift rising: a fixed crop on the shaft with the capstan crew, the trapdoor and the sand above."""

    def __init__(self, secs, t_rise=0.6, rise=4.0, oy=70, text=None, t_text=0.3, cheer=True):
        self.secs, self.t_rise, self.rise, self.oy = secs, t_rise, rise, oy
        self.text, self.t_text, self.cheer = text, t_text, cheer
        self.v = UnderView()

    def draw(self, t):
        u = clamp01((t - self.t_rise) / self.rise)
        t_arr = self.t_rise + self.rise
        t_out = (t - t_arr - 0.3) if t > t_arr + 0.3 else None
        cheer = clamp01((t - t_arr) / 0.6) if self.cheer and t > t_arr else 0.0
        F = self.v.frame(t, self.oy, u, t_out, cheer)
        if self.text:
            label(F, W // 2, 14, self.text, "n4", 2, n=typed_n(t, self.t_text, 20))
        return F.a


# ====================================================================== tickets, roof, timelapse
def tablet(F: Canvas, x0, y0, w, h, lines, lit=None, c=("n1", "n2", "n3", "n4"), ink="w1", hi="z2"):
    """A bone ticket (tessera) with incised lines of text; lit: indices of lines highlighted."""
    F.rect(x0 + 2, y0 + 2, x0 + w + 2, y0 + h + 2, "o")
    F.rect(x0, y0, x0 + w, y0 + h, c[2])
    F.hline(x0, x0 + w - 1, y0, c[3])
    F.vline(x0, y0, y0 + h - 1, c[3])
    F.hline(x0, x0 + w - 1, y0 + h - 1, c[1])
    F.vline(x0 + w - 1, y0, y0 + h - 1, c[1])
    for corner in ((x0, y0), (x0 + w - 1, y0), (x0, y0 + h - 1), (x0 + w - 1, y0 + h - 1)):
        F.px(*corner, "o")
    F.px(x0 + w // 2, y0 + 4, c[0])
    F.px(x0 + w // 2 + 1, y0 + 4, c[0])
    n = len(lines)
    lh = (h - 10) / max(1, n)
    for i, ln in enumerate(lines):
        y = int(y0 + 8 + i * lh + (lh - 7) / 2)
        col = hi if (lit is not None and i in lit) else ink
        ptext(F, x0 + w // 2, y, ln, col, c[3], "m")


def hand_holding(F: Canvas, x, y, flip=False):
    """A hand coming up from the bottom, pinching an object whose lower edge is at (x, y)."""
    pts = [(x - 7, y - 4), (x + 9, y - 4), (x + 12, y + 8), (x + 30, F.h + 2), (x + 13, F.h + 2), (x - 6, y + 9)]
    m = poly_mask(F.w, F.h, pts)
    F.fill(m, "k3")
    F.fill(outline_of(m), "o")
    shade = m & (np.arange(F.w)[None, :] > x + 6)
    F.fill(shade, "k2")
    for fx in (x - 5, x - 1, x + 3):
        F.rect(fx, y - 7, fx + 3, y - 2, "k4")
        F.hline(fx, fx + 2, y - 7, "k5")
        F.vline(fx + 3, y - 7, y - 2, "o")
    F.rect(x + 8, y - 9, x + 12, y - 3, "k4")
    F.vline(x + 12, y - 9, y - 3, "o")
    F.hline(x + 8, x + 12, y - 10, "o")


class TicketView:
    """Close-up of a bone ticket held up in front of a numbered arch. Half size, shown at 2x.
    steps: [(t, line_index)] when each line lights up."""

    def __init__(self, secs, lines, steps=(), title=None, t_title=0.2, arch="XXIII"):
        self.secs, self.lines, self.steps, self.title, self.t_title = secs, lines, steps, title, t_title
        w, h = W // 2, H // 2
        L = Canvas(w, h, fill="l4")
        # travertine blocks
        for y in range(0, h, 12):
            L.hline(0, w - 1, y, "l3")
            off = 0 if (y // 12) % 2 else 14
            for x in range(off, w, 28):
                L.vline(x, y, y + 11, "l3")
                L.hline(x + 1, x + 26, y + 1, "l5")
        # the arch on the left with its number
        arch_void(L, 60, 40, 64, h, "l1")
        for k in range(9):                      # voussoirs
            a = math.pi * (k + 0.5) / 9
            x0, y0 = 60 - 34 * math.cos(a), 72 - 34 * math.sin(a)
            x1, y1 = 60 - 40 * math.cos(a), 72 - 40 * math.sin(a)
            L.line(x0, y0, x1, y1, "l3")
        ptext(L, 60, 22, arch, "l1", "l5", "m", k=2)
        # people walking through, far inside
        self.bg = L
        self.w, self.h = w, h

    def draw(self, t):
        F = self.bg.copy()
        for i in range(3):
            x = int((t * 10 + i * 22) % 70) + 25
            F.sprite(silhouette(rom("citizen", frame_of(t, 4, 6, i)), "l1" if i % 2 else "w0"), x, self.h - 40)
        lit = {i for tt, i in self.steps if t >= tt}
        bob = int(round(math.sin(t * 2) * 1))
        tw = max(76, max(text_w(s) for s in self.lines) + 22)
        th = max(40, 16 + 12 * len(self.lines))
        x0, y0 = 160 - tw // 2, 50 - th // 2 + bob
        tablet(F, x0, y0, tw, th, self.lines, lit)
        hand_holding(F, x0 + tw - 14, y0 + th + 1)
        if self.title:
            label(F, self.w // 2, 4, self.title, "n4", 1, n=typed_n(t, self.t_title, 20))
        return up(F.a, 2)


class VelumView:
    """Inside the bowl, looking across the arena: the far stands packed with people, the masts on the rim,
    and the great awning drawn out over the seats, throwing them into shade."""

    def __init__(self, secs, t_pull=0.5, pull=4.0, text=None, t_text=0.3, hot=False, pre=None, t_pre=0.2):
        self.secs, self.t_pull, self.pull, self.text, self.t_text = secs, t_pull, pull, text, t_text
        self.hot, self.pre, self.t_pre = hot, pre, t_pre
        S = sky("day", W, H, horizon=120, sun=None)
        L = Canvas(W, H)
        self.rim = lambda x: 62 + int(22 * ((x - 240) / 240) ** 2)
        for x in range(W):
            r = self.rim(x)
            L.vline(x, r - 6, r - 1, "l5")                 # attic top seen from inside
            L.px(x, r - 6, "l6")
        for x in range(6, W, 12):                          # masts
            r = self.rim(x)
            L.vline(x, r - 26, r - 6, "w2")
            L.px(x, r - 26, "w3")
        # tiers following the curve of the oval
        for x in range(W):
            r = self.rim(x)
            L.vline(x, r, 214, "l3")
        for row in range(0, 24):
            for x in range(W):
                y = self.rim(x) + row * 6
                if y < 210:
                    L.px(x, y, "l5")
                    L.px(x, y + 1, "l4")
        self.sky, self.L = S, L
        self.masts = [(x, self.rim(x) - 26) for x in range(6, W, 12)]

    def draw(self, t):
        F = self.sky.copy()
        if self.hot:                                       # a blazing sun, rays pulsing
            ys, xs = np.mgrid[0:H, 0:W]
            d = np.hypot(xs - 400, ys - 30)
            ang = np.arctan2(ys - 30, xs - 400)
            ray = (np.sin(ang * 12 + t * 1.5) > 0.55) & (d < 34 + 3 * math.sin(t * 4)) & (d > 16)
            F.fill(ray & checker(H, W), "f3")
            F.fill(d < 26, "y3")
            F.fill(d < 14, "f4")
            F.fill(d < 10, "p4")
        F.paste(self.L)
        # the crowd, row by row along the curve
        rng = np.random.default_rng(7)
        tones = ("e1", "b2", "n2", "w2", "y2", "z1", "s2", "n3", "j2", "b1")
        for row in range(0, 23):
            for x in range(2 + (row % 2) * 2, W - 2, 4):
                y = self.rim(x) + row * 6 + 3
                if y > 206 or rng.random() < 0.06:
                    continue
                c = tones[int(rng.integers(0, len(tones)))]
                ph = rng.random() * 6.28
                bob = 1 if math.sin(t * 3 + ph) > 0.85 else 0
                F.px(x + 1, y - bob, "k3")
                F.px(x + 1, y - 1 - bob, "h0")
                F.hline(x, x + 2, y + 1, c)
        podium(F, 0, W, 206, 220)
        sand(F, 0, W, 220, H)
        # the awning: radial panels from the masts up toward a point high above the arena
        c = ease(clamp01((t - self.t_pull) / self.pull))
        if c > 0:
            vx, vy = 240, -260
            m = np.zeros((H, W), bool)
            ys, xs = np.mgrid[0:H, 0:W]
            for x in range(W):
                r = self.rim(x) - 26
                top = r - c * 150
                if top < r:
                    m[max(0, int(top)):max(0, r), x] = True
            ang = np.arctan2(xs - vx, ys - vy)
            stripe = (np.floor(ang * 40) % 2) == 0
            F.fill(m & stripe, "n3")
            F.fill(m & ~stripe, "n2")
            seam = m & (np.abs((ang * 40) % 1 - 0.5) > 0.46)
            F.fill(seam, "n1")
            edge = m & ~np.roll(m, -1, 0)
            F.fill(edge, "n1")
            # ropes from the mast heads into the cloth
            for mx, my in self.masts[::2]:
                F.line(mx, my, mx + (vx - mx) * 0.12 * c, my - 40 * c, "r0")
            # shade creeping down the seats
            sh = (ys > np.array([self.rim(x) for x in range(W)])[None, :]) & (ys < 206)
            sh &= ys < (np.array([self.rim(x) for x in range(W)])[None, :] + c * 150)
            F.darken(sh, 1)
            F.darken(sh & checker(H, W) & (ys < np.array([self.rim(x) for x in range(W)])[None, :] + c * 90), 1)
        if self.pre and t < self.t_text:
            label(F, W // 2, 16, self.pre, "y3", 2, n=typed_n(t, self.t_pre, 20))
        if self.text and t >= self.t_text:
            label(F, W // 2, 16, self.text, "n4", 2, n=typed_n(t, self.t_text, 20))
        return F.a


class RiseView:
    """Timelapse: the amphitheatre goes up storey by storey, with a year counter."""

    def __init__(self, secs, t0=0.3, dur=None, years=(70, 80), text=None, t_text=0.4, labels=False, ox=60,
                 measure=None):
        self.secs, self.t0 = secs, t0
        self.dur = dur or max(1.0, secs - 1.2)
        self.years, self.text, self.t_text, self.labels, self.ox = years, text, t_text, labels, ox
        self.measure = measure
        self.P = Panorama(seed=9, people=True)

    def draw(self, t):
        u = clamp01((t - self.t0) / self.dur)
        st = 4.0 * ease(u)
        P = self.P

        def extra(F, tt, ox):
            # cranes and scaffold at the working edge
            if st < 4.0:
                top_y = int(P.base - P.Ht * (st / 4.0) * 0.98)
                for k, cx in enumerate((150, 290, 430)):
                    x = cx - int(ox)
                    F.line(x, top_y, x + 14, top_y - 40, "w1")
                    F.line(x + 4, top_y, x + 16, top_y - 38, "w2")
                    yy = top_y - 30 + int(10 * abs(math.sin(tt * 1.5 + k)))
                    F.vline(x + 15, top_y - 38, yy, "r0")
                    F.rect(x + 12, yy, x + 19, yy + 4, "l5")
            if self.labels:
                hs = [0.0, 0.24, 0.46, 0.67, 1.0]
                x = P.cx - P.R - int(ox) - 6
                for s_ in range(4):
                    if st > s_ + 0.6:
                        ym = int(P.base - 8 - (P.Ht * (hs[s_] + hs[s_ + 1]) / 2 - 8) * 0.8)
                        label(F, x, ym - 3, NUMS[s_], "y3", 1, anchor="r")
        F = P.draw(t, self.ox, extra=extra, storeys=st)
        if self.measure and u >= 1:
            k = clamp01((t - self.t0 - self.dur) / 0.8)
            x = P.cx + P.R - self.ox + 10
            ytop = int(P.base - P.Ht * 0.99)
            yb = P.base
            yk = int(yb - (yb - ytop) * k)
            F.vline(x, yk, yb, "n4")
            F.hline(x - 3, x + 3, yb, "n4")
            if k >= 1:
                F.hline(x - 3, x + 3, ytop, "n4")
                label(F, x - 4, ytop - 12, self.measure, "n4", 1, anchor="r")
        if self.years:
            y0, y1 = self.years
            yr = int(round(y0 + (y1 - y0) * u))
            label(F, W - 12, 12, f"AD {yr}", "y3", 2, anchor="r")
        if self.text:
            label(F, W // 2, 34, self.text, "n4", 2, n=typed_n(t, self.t_text, 20))
        return F.a


class WideView:
    """The finished amphitheatre in the morning sun; crowds crossing the square; a title typed in."""

    def __init__(self, secs, title="ROME, AD 80", t_title=0.5, t_count=None, count=(0, 50000), count_label="PEOPLE",
                 pan=(20, 140), **kw):
        self.secs, self.title, self.t_title, self.t_count, self.count, self.count_label = (
            secs, title, t_title, t_count, count, count_label)
        self.pan = pan
        self.P = Panorama(**kw)

    def ox(self, t):
        return self.pan[0] + (self.pan[1] - self.pan[0]) * ease(t / max(0.1, self.secs))

    def draw(self, t):
        F = self.P.draw(t, self.ox(t))
        if self.title:
            label(F, W // 2, 14, self.title, "n4", 2, n=typed_n(t, self.t_title, 14))
        if self.t_count is not None and t > self.t_count:
            u = ease_out(clamp01((t - self.t_count) / 1.2))
            n = int(self.count[0] + (self.count[1] - self.count[0]) * u)
            n = round(n, -2) if u < 1 else self.count[1]
            label(F, W // 2, 34, f"~{n:,} {self.count_label}", "y3", 1)
        return F.a

    def focus(self, t):
        return 240.0


# ====================================================================== set: intro
@register("intro")
class Intro(PxSet):
    def build(self):
        t_fifty = self.w(0, "fifty", lead=0.1)
        t1 = self.w(1, "numbered", lead=0.35)
        t2 = self.w(1, "giant", lead=0.3)
        t3 = self.w(1, "lifts", lead=0.3)
        t4 = self.w(1, "and", nth=1, lead=0.3)
        wide = WideView(t1 + 0.6, t_count=t_fifty, numbers=True)
        tick = TicketView(t2 - t1 + 0.6, ["XXIII"], title="NUMBERED TICKETS")
        roof = VelumView(t3 - t2 + 0.6, t_pull=0.2, pull=2.2, text="A ROOF OF CLOTH")
        lift = LiftView(t4 - t3 + 0.6, t_rise=0.0, rise=max(0.8, t4 - t3 - 0.9), text="LIFTS UNDER THE FLOOR")
        rise = RiseView(self.dur - t4, t0=0.2, dur=self.dur - t4 - 1.2, text="ABOUT 10 YEARS")
        thumb_lift = LiftView(10, t_rise=0.0, rise=0.1, text=None, cheer=True)
        self.shots = [
            Shot(0.0, wide.draw, focus=lambda t: 240.0),
            Shot(t1, lambda t: tick.draw(t - t1), focus=lambda t: 300.0),
            Shot(t2, lambda t: roof.draw(t - t2), focus=lambda t: 240.0),
            Shot(t3, lambda t: lift.draw(t - t3), focus=lambda t: 316.0),
            Shot(t4, lambda t: rise.draw(t - t4), focus=lambda t: 240.0),
            Shot(self.dur + 50, lambda t: thumb_lift.draw(1.2)),       # thumbnail only, never on screen
        ]
        self.thumb = (self.dur + 50, (150.0, 20.0, 470.0, 200.0), 60)


# ====================================================================== views: the lake
def colonnade(L: Canvas, x0, x1, base, h, floors=2, seed=0):
    """A long palace front of white columns and gilded roofs (the Golden House)."""
    fh = h // floors
    for f in range(floors):
        yb = base - f * fh
        yt = yb - fh
        L.rect(x0, yt, x1, yb, "c2")
        for x in range(x0 + 2, x1 - 2, 7):
            L.rect(x, yt + 4, x + 3, yb - 1, "c5")
            L.vline(x + 2, yt + 4, yb - 2, "c4")
            L.px(x, yt + 4, "c6")
        L.rect(x0 - 1, yt, x1 + 1, yt + 4, "c4")
        L.hline(x0 - 1, x1, yt, "y3")
        L.hline(x0 - 1, x1, yt + 3, "c3")
    top = base - floors * fh
    for k in range(6):
        L.hline(x0 + k * 2, x1 - k * 2, top - 1 - k, "j2" if k % 2 else "j1")
    L.hline(x0, x1, top - 1, "y2")


def statue(L: Canvas, x, base, scale=3, tone=("y1", "y2", "y3")):
    """The Colossus: a giant gilded figure in a toga, with a crown of sun rays."""
    spr = rom("toga", 0, "emperor", True, 1)
    a = spr.a.copy()
    m = a[..., 3] > 0
    lum = a[..., :3].astype(int).sum(-1)
    q = np.where(lum < 200, 0, np.where(lum < 420, 1, 2))
    for i, c in enumerate(tone):
        a[m & (q == i), :3] = C[c]
    o = np.all(spr.a[..., :3] == C["o"], -1) & m
    a[o, :3] = C["o"]
    a = a.repeat(scale, 0).repeat(scale, 1)
    hgt = a.shape[0]
    L.rect(x - 14, base - 16, x + a.shape[1] + 14, base, "c4")       # the plinth
    L.hline(x - 14, x + a.shape[1] + 13, base - 16, "c5")
    L.rect(x - 10, base - 22, x + a.shape[1] + 10, base - 16, "c3")
    L.sprite(a, x, base - 22 - hgt)
    hx, hy = x + 6 * scale, base - 22 - hgt + 4 * scale
    for k in range(7):                                                  # the radiate crown
        ang = math.pi * (0.15 + 0.7 * k / 6)
        L.line(hx - math.cos(ang) * 4 * scale, hy - math.sin(ang) * 4 * scale,
               hx - math.cos(ang) * 7 * scale, hy - math.sin(ang) * 7 * scale, tone[2])


def water(L: Canvas, x0, y0, x1, y1, t=0.0, seed=1):
    L.rect(x0, y0, x1, y1, "b2")
    rng = np.random.default_rng(seed)
    for y in range(y0, y1, 3):
        L.hline(x0, x1 - 1, y, "b3" if (y // 3) % 2 else "b2")
    for _ in range((x1 - x0) * (y1 - y0) // 120):
        x, y = int(rng.integers(x0, x1)), int(rng.integers(y0, y1))
        ph = rng.random() * 6
        if math.sin(t * 2 + ph) > 0.3:
            L.hline(x, x + 3, y, "b4" if math.sin(t * 2 + ph) > 0.8 else "b3")


class LakeView:
    """Nero's palace and its lake with the Colossus; later the lake drains, Vespasian points, and the
    outline of the new amphitheatre is pegged out on the mud."""

    def __init__(self, secs, t_palace=1.0, t_lake=2.0, t_drain=None, t_vesp=None, t_people=None, t_built=None):
        self.secs = secs
        self.t_palace, self.t_lake = t_palace, t_lake
        self.t_drain, self.t_vesp, self.t_people, self.t_built = t_drain, t_vesp, t_people, t_built
        rng = np.random.default_rng(12)
        S = sky("day", W, H, horizon=150, sun=None)
        L = Canvas(W, H)
        hills(L, 120, rng, amp=26)
        city(L, 150, -10, W + 10, rng)
        L.rect(0, 146, W, 164, "v3")                       # gardens behind the palace
        for x in range(0, W, 9):
            L.px(x, 146, "v4")
        colonnade(L, 60, 420, 160, 38)
        for x in (30, 44, 440, 456):
            cypress(L, x, 160)
        statue(L, 18, 162, 2)
        self.sky, self.L = S, L
        self.lake = (0, 168, W, 236)
        G = Canvas(W, H)
        G.rect(0, 160, W, 168, "v2")                       # near bank
        G.hline(0, W - 1, 160, "v4")
        G.rect(0, 236, W, H, "v2")
        for x in range(0, W, 5):
            G.px(x, 236, "v4")
            G.px(x + 2, 237, "v3")
        pine(G, 470, 262, big=True)
        self.G = G

    def draw(self, t):
        F = self.sky.copy()
        F.paste(self.L)
        x0, y0, x1, y1 = self.lake
        drain = 0.0 if self.t_drain is None else ease(clamp01((t - self.t_drain) / 3.0))
        wl = int(y0 + (y1 - y0 - 4) * drain)
        if drain > 0:
            F.rect(x0, y0, x1, y1, "t2")
            mud = np.random.default_rng(3)
            for _ in range(700):
                F.px(int(mud.integers(x0, x1)), int(mud.integers(y0, y1)), "t1" if mud.random() < 0.5 else "t3")
            for k in range(6):                             # puddles left behind
                px, py = int(mud.integers(20, W - 60)), int(mud.integers(y0 + 6, y1 - 8))
                F.fill(ellipse_mask(W, H, px, py, 14, 2) & (np.arange(H)[:, None] < wl), "b2")
        if wl < y1:
            water(F, x0, wl, x1, y1, t)
            if drain < 0.3:
                # the palace's reflection: pale broken dashes just below the far bank
                rr = np.random.default_rng(int(t * 6))
                for y in range(wl + 1, min(y1, wl + 22), 2):
                    for x in range(64, 420, 7):
                        if rr.random() < 0.55:
                            ln = int(rr.integers(2, 5))
                            F.hline(x, x + ln, y, "c3" if y < wl + 12 else "b4")
                # a pleasure boat
                bx = int(200 + 30 * math.sin(t * 0.3))
                F.rect(bx, wl + 14, bx + 36, wl + 18, "w2")
                F.hline(bx - 2, bx + 38, wl + 14, "y2")
                F.vline(bx + 18, wl + 2, wl + 13, "w1")
                F.rect(bx + 12, wl + 3, bx + 24, wl + 9, "z1")
        F.paste(self.G)
        if self.t_built is not None and t > self.t_built:
            # the new amphitheatre's oval pegged out on the lake bed
            u = clamp01((t - self.t_built) / 1.5)
            for k in range(int(120 * u)):
                a = 2 * math.pi * k / 120
                xx = 240 + 150 * math.cos(a)
                yy = 202 + 26 * math.sin(a)
                F.px(xx, yy, "n4" if k % 2 == 0 else "d1")
            if u >= 1:
                for k in range(0, 120, 8):
                    a = 2 * math.pi * k / 120
                    F.vline(int(240 + 150 * math.cos(a)), int(202 + 26 * math.sin(a)) - 3,
                            int(202 + 26 * math.sin(a)), "w3")
        # Nero on his terrace, then Vespasian on the bank
        if self.t_drain is None or t < self.t_drain:
            spr = rom("toga", 0, "emperor", True)
            F.sprite(spr, 400, 254 - spr.h + 1)
            if t > self.t_palace:
                label(F, 412, 254 - spr.h - 12, "NERO", "n4")
        if self.t_vesp is not None and t > self.t_vesp:
            pointing = frame_of(t, 2, 1)
            spr = rom("toga", 0, "emperor", True, 1)
            F.sprite(spr, 60, 236 - spr.h + 1)
            label(F, 72, 236 - spr.h - 12, "VESPASIAN", "n4")
        if self.t_people is not None and t > self.t_people:
            for i in range(9):
                x = int(-30 + (t - self.t_people) * 22 + i * 18) % (W + 60) - 30
                spr = rom("citizen", frame_of(t, 4, 7, i), (BROWN, BLUE, LINEN, RED, GREEN)[i % 5])
                F.sprite(spr, x + 100, 262 - spr.h)
        if self.t_drain is not None and t > self.t_drain:
            for i in range(4):
                x = int((t - self.t_drain) * 9 + i * 70) % 380 + 60
                spr = rom("worker", "carry", frame_of(t, 4, 6, i))
                F.sprite(spr, x, 228 - spr.h + 4)
        if t > self.t_palace and (self.t_drain is None or t < self.t_drain):
            label(F, W // 2, 14, "NERO'S GOLDEN HOUSE", "y3", 2, n=typed_n(t, self.t_palace, 18))
        if t > self.t_lake and (self.t_drain is None or t < self.t_drain):
            label(F, W // 2, 200, "A PRIVATE LAKE", "n4", 1, n=typed_n(t, self.t_lake, 18))
        if self.t_drain is not None and t > self.t_drain:
            label(F, W // 2, 14, "DRAINED", "n4", 2, n=typed_n(t, self.t_drain + 0.6, 14))
        if self.t_people is not None and t > self.t_people:
            label(F, W // 2, 34, "A PLACE FOR THE PEOPLE", "y3", 1, n=typed_n(t, self.t_people, 18))
        return F.a


def menorah(F: Canvas, cx, base, s=1):
    """The seven-branched lampstand carried in the triumph, as carved on the Arch of Titus."""
    g = ("y1", "y2", "y3")
    F.rect(cx - 9 * s, base - 4 * s, cx + 10 * s, base, g[1])
    F.rect(cx - 6 * s, base - 8 * s, cx + 7 * s, base - 4 * s, g[1])
    F.hline(cx - 9 * s, cx + 9 * s, base - 4 * s, g[2])
    F.rect(cx, base - 30 * s, cx + s + 1, base - 8 * s, g[1])
    for r in (4, 8, 12):
        rr = r * s
        for k in range(0, 19):
            a = math.pi * k / 18
            F.px(cx + rr * math.cos(a), base - 18 * s + rr * math.sin(a) * 0.9, g[1])
            F.px(cx + rr * math.cos(a), base - 18 * s + rr * math.sin(a) * 0.9 + 1, g[0])
        F.vline(cx - rr, base - 30 * s, base - 18 * s, g[2])
        F.vline(cx + rr, base - 30 * s, base - 18 * s, g[1])
    for xx in (-12, -8, -4, 0, 4, 8, 12):
        F.rect(cx + xx * s - 1, base - 32 * s, cx + xx * s + 2, base - 30 * s, g[2])


class SpoilsView:
    """A triumphal procession: bearers carry the treasure of Jerusalem past a triumphal arch."""

    def __init__(self, secs, t_label=0.3):
        self.secs, self.t_label = secs, t_label
        rng = np.random.default_rng(21)
        S = sky("day", W, H, horizon=170, sun=None)
        L = Canvas(W, H)
        hills(L, 140, rng, amp=20)
        city(L, 196, -10, W + 10, rng)
        # a triumphal arch
        ax = 300
        L.rect(ax, 90, ax + 120, 200, "l5")
        L.rect(ax - 4, 84, ax + 124, 100, "l6")
        L.hline(ax - 4, ax + 123, 100, "l3")
        arch_void(L, ax + 60, 116, 44, 200, "l1")
        for x in (ax + 10, ax + 24, ax + 92, ax + 106):
            L.rect(x, 100, x + 5, 200, "l6")
            L.vline(x + 4, 100, 199, "l4")
        ptext(L, ax + 60, 89, "SPQR", "l2", None, "m")
        paving(L, 200, H)
        self.sky, self.L = S, L

    def draw(self, t):
        F = self.sky.copy()
        F.paste(self.L)
        gy = 262
        x0 = 20 + t * 20
        items = ["menorah", "chest", "table", "chest"]
        for i, kind in enumerate(items):
            bx = int(x0 + i * 130)
            if bx < -120 or bx > W + 40:
                continue
            ph = frame_of(t, 4, 7, i)
            bob = 1 if ph in (0, 2) else 0
            plat_y = gy - 30 - bob
            for j, dx in enumerate((-4, 30, 64)):
                spr = rom("citizen", (ph + j) % 4, LINEN if j % 2 else RED)
                F.sprite(spr, bx + dx, gy - spr.h)
            F.rect(bx - 6, plat_y, bx + 88, plat_y + 4, "w2")
            F.hline(bx - 6, bx + 87, plat_y, "w3")
            F.hline(bx - 12, bx + 94, plat_y + 6, "w1")
            if kind == "menorah":
                menorah(F, bx + 40, plat_y, 2)
            elif kind == "chest":
                F.rect(bx + 20, plat_y - 16, bx + 64, plat_y, "w2")
                F.rect(bx + 22, plat_y - 20, bx + 62, plat_y - 15, "y2")
                for k in range(14):
                    F.px(bx + 24 + k * 3, plat_y - 21 - (k % 2), "y3")
                F.hline(bx + 20, bx + 63, plat_y - 8, "y1")
            else:
                F.rect(bx + 16, plat_y - 14, bx + 68, plat_y - 11, "y2")
                F.hline(bx + 16, bx + 67, plat_y - 14, "y3")
                for lx in (bx + 20, bx + 62):
                    F.rect(lx, plat_y - 11, lx + 3, plat_y, "y1")
                for k in range(3):
                    F.rect(bx + 26 + k * 12, plat_y - 18, bx + 32 + k * 12, plat_y - 14, "y3")
        label(F, W // 2, 14, "TREASURE FROM JUDAEA", "y3", 2, n=typed_n(t, self.t_label, 18))
        return F.a


class HaulView:
    """Teams dragging travertine blocks on sledges toward the rising walls."""

    def __init__(self, secs, text=None, t_text=0.4, kind="day"):
        self.secs, self.text, self.t_text = secs, text, t_text
        self.P = Panorama(storeys=1.6, people=False, seed=14, R=260, Ht=170, base=200)
        G = Canvas(W, H)
        G.rect(0, 200, W, H, "d4")
        rng = np.random.default_rng(2)
        for _ in range(900):
            G.px(int(rng.integers(0, W)), int(rng.integers(200, H)), "d3" if rng.random() < 0.6 else "d5")
        self.G = G

    def draw(self, t):
        P = self.P

        def extra(F, tt, ox):
            F.paste(self.G)
        F = P.draw(t, 60, extra=extra, storeys=1.6)
        for row, (gy, sp, x0) in enumerate(((226, 8, 60), (262, 10, -40))):
            x = int(x0 + sp * t)
            # the block on its sledge
            F.rect(x, gy - 18, x + 30, gy - 3, "l5")
            F.hline(x, x + 29, gy - 18, "l6")
            F.vline(x + 29, gy - 18, gy - 4, "l4")
            F.rect(x - 4, gy - 3, x + 36, gy, "w2")
            F.hline(x - 4, x + 35, gy - 1, "w1")
            pts = [(x + 34, gy - 10)]
            for k in range(4):
                hx = x + 44 + k * 22
                spr = rom("worker", "haul", frame_of(t, 4, 6, k + row))
                F.sprite(spr, hx, gy - spr.h)
                pts.append((hx + 20, gy - 26))
            for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
                F.line(xa, ya, xb, yb, "r1")
            for j in range(3):
                puff(F, x - 6 - j * 5, gy - 2, (t * 1.3 + j * 0.3) % 0.8, size=2)
        if self.text:
            label(F, W // 2, 14, self.text, "n4", 2, n=typed_n(t, self.t_text, 18))
        return F.a


class OpeningView:
    """Opening day, AD 80: banners on the masts, crowds pouring in, Titus waving, a day counter."""

    def __init__(self, secs, t_titus=0.3, t_days=2.0):
        self.secs, self.t_titus, self.t_days = secs, t_titus, t_days
        self.P = Panorama(seed=5, numbers=True, masts=True)

    def draw(self, t):
        P = self.P

        F = P.draw(t, 80, masts_t=1.0, flags=True)
        crowd(F, 0, 214, W, 246, 4, t=t, cheer=0.6, pitch=5, row_h=7)
        spr = rom("toga", 0, "emperor", True, frame_of(t, 2, 2))
        F.rect(206, 224, 262, 248, "l5")
        F.hline(206, 261, 224, "l6")
        F.sprite(spr, 222, 224 - spr.h + 1)
        label(F, 234, 224 - spr.h - 12, "TITUS", "n4")
        label(F, W // 2, 14, "AD 80", "y3", 2, n=typed_n(t, self.t_titus, 14))
        if t > self.t_days:
            d = 1 + int(99 * ease_out(clamp01((t - self.t_days) / 2.0)))
            label(F, W // 2, 34, f"DAY {d} OF 100", "n4", 1)
        return F.a


@register("lake")
class Lake(PxSet):
    def build(self):
        t_pal = self.w(0, "palace", lead=0.3)
        t_lake = self.w(0, "lake", lead=0.2)
        t1 = self.w(1, "after", lead=0.3)
        t_v = self.w(1, "vespasian", lead=0.3)
        t_dr = self.w(1, "drained", lead=0.2)
        t_bu = self.w(1, "built", lead=0.1)
        t_pe = self.w(1, "people", lead=0.2)
        t2 = self.w(1, "paid", lead=0.4)
        t3 = self.w(1, "very", lead=0.4)
        t4 = self.w(2, "it", lead=0.3)
        lake = LakeView(t1 + 0.6, t_pal, t_lake)
        drain = LakeView(t2 - t1 + 0.6, 99, 99, t_drain=t_dr - t1, t_vesp=t_v - t1, t_people=t_pe - t1,
                         t_built=t_bu - t1)
        spoils = SpoilsView(t3 - t2 + 0.6)
        haul = HaulView(t4 - t3 + 0.6, "PRISONERS OF WAR", t_text=self.w(1, "prisoners", lead=0.1) - t3)
        opening = OpeningView(self.dur - t4, 0.2, self.w(2, "hundred", lead=0.2) - t4)
        self.shots = [
            Shot(0.0, lake.draw, focus=lambda t: 240.0),
            Shot(t1, lambda t: drain.draw(t - t1), focus=lambda t: 200.0),
            Shot(t2, lambda t: spoils.draw(t - t2), focus=lambda t: 240.0),
            Shot(t3, lambda t: haul.draw(t - t3), focus=lambda t: 240.0),
            Shot(t4, lambda t: opening.draw(t - t4), focus=lambda t: 240.0),
        ]


# ====================================================================== views: the build
def treadwheel(F: Canvas, cx, cy, r, t, turning=True):
    """A Roman treadwheel crane's wheel, seen side-on, with a man walking inside it."""
    rot = t * 1.2 if turning else 0.0
    m_out = ellipse_mask(F.w, F.h, cx, cy, r, r)
    m_in = ellipse_mask(F.w, F.h, cx, cy, r - 3, r - 3)
    F.fill(m_out & ~m_in, "w2")
    F.fill(outline_of(m_out), "w0")
    F.fill(m_in & ~ellipse_mask(F.w, F.h, cx, cy, r - 4, r - 4), "w1")
    for k in range(8):
        a = rot + k * math.pi / 4
        F.line(cx, cy, cx + (r - 2) * math.cos(a), cy + (r - 2) * math.sin(a), "w1")
    for k in range(24):                                   # treads
        a = rot * 1.0 + k * 2 * math.pi / 24
        F.px(cx + (r - 3) * math.cos(a), cy + (r - 3) * math.sin(a), "w3")
    F.fill(ellipse_mask(F.w, F.h, cx, cy, 3, 3), "w3")
    spr = rom("citizen", frame_of(t, 4, 7) if turning else 0, LINEN)
    F.sprite(spr, cx - 12, cy + r - 3 - spr.h)


class CraneView:
    """Building the outer wall: a treadwheel crane lifts travertine blocks; masons dress the next ones."""

    def __init__(self, secs, t_trav=1.0, t_count=None, t_nomortar=None):
        self.secs, self.t_trav, self.t_count, self.t_nomortar = secs, t_trav, t_count, t_nomortar
        S = sky("day", W, H, horizon=150, sun=None)
        L = Canvas(W, H)
        facade(L, cx=200, base=246, R=1100, Ht=430, storeys=1.42, theta=(-14, 3), curve=2, numbers=True)
        # scaffold poles and planks in front of the unfinished storey
        for x in range(10, 300, 46):
            L.vline(x, 40, 246, "w2")
            L.vline(x + 1, 40, 246, "w1")
        for y in (60, 122, 184):
            L.hline(0, 300, y, "w3")
            L.hline(0, 300, y + 1, "w1")
        G = Canvas(W, H)
        G.rect(0, 246, W, H, "d4")
        rng = np.random.default_rng(5)
        for _ in range(500):
            G.px(int(rng.integers(0, W)), int(rng.integers(246, H)), "d3" if rng.random() < 0.6 else "d5")
        for bx, by in ((330, 252), (380, 258), (430, 250)):        # dressed blocks waiting
            G.rect(bx, by - 14, bx + 26, by, "l5")
            G.hline(bx, bx + 25, by - 14, "l6")
            G.vline(bx + 25, by - 14, by - 1, "l4")
            G.hline(bx, bx + 25, by - 1, "l3")
        self.sky, self.L, self.G = S, L, G

    def draw(self, t):
        F = self.sky.copy()
        F.paste(self.L)
        F.paste(self.G)
        # the crane: an A-frame jib leaning over the wall, the wheel at its foot
        bx, by = 400, 246
        top = (250, 24)
        for d, c in ((-1, "w0"), (0, "w1"), (1, "w2"), (2, "w2"), (3, "w0")):
            F.line(bx - 10 + d, by, top[0] + d, top[1], c)
            F.line(bx + 20 + d, by, top[0] + 6 + d, top[1] + 2, c)
        for k in range(1, 4):                                          # cross braces
            u = k / 4
            xa, ya = bx - 10 + (top[0] - bx + 10) * u, by + (top[1] - by) * u
            xb, yb = bx + 20 + (top[0] + 6 - bx - 20) * u, by + (top[1] + 2 - by) * u
            F.line(xa, ya, xb, yb, "w1")
        F.line(top[0] + 4, top[1], 470, 120, "r0")                    # stay rope
        treadwheel(F, 420, 200, 40, t)
        per = 6.0
        u = (t % per) / per
        lift = ease(clamp01(u / 0.85))
        yb = int(250 - (250 - 74) * lift)
        F.line(top[0] + 4, top[1] + 2, 420, 200, "r1")
        F.vline(top[0] + 4, top[1] + 2, yb - 16, "r1")
        F.line(top[0] + 4, yb - 16, top[0] - 8, yb - 12, "r0")
        F.line(top[0] + 4, yb - 16, top[0] + 16, yb - 12, "r0")
        F.rect(top[0] - 12, yb - 12, top[0] + 20, yb, "l5")
        F.hline(top[0] - 12, top[0] + 19, yb - 12, "l6")
        F.vline(top[0] + 19, yb - 12, yb - 1, "l4")
        F.hline(top[0] - 12, top[0] + 19, yb - 1, "l3")
        # masons dressing blocks, a mortar-free joint
        f = frame_of(t, 2, 3)
        F.sprite(rom("worker", "mason", f), 300, 262 - 40)
        F.sprite(rom("worker", "mason", 1 - f), 360, 268 - 40)
        for i in range(2):
            spr = rom("citizen", 0, LINEN, "hair", True)
            F.sprite(spr, 40 + i * 120, 61 - spr.h, i == 1)
        if t > self.t_trav:
            label(F, W // 2, 14, "TRAVERTINE", "n4", 2, n=typed_n(t, self.t_trav, 16))
        if self.t_count is not None and t > self.t_count:
            u2 = ease_out(clamp01((t - self.t_count) / 1.4))
            n = int(100000 * u2)
            label(F, W // 2, 34, f"~{(round(n, -3) if u2 < 1 else 100000):,} CUBIC METRES", "y3", 1)
        if self.t_nomortar is not None and t > self.t_nomortar:
            label(F, W // 2, 48, "NO MORTAR", "z2", 1, n=typed_n(t, self.t_nomortar, 16))
        return F.a


class ClampView:
    """Two travertine blocks from above and in front; an iron clamp drops into the slot across the joint.
    Half size, shown at 2x."""

    def __init__(self, secs, t_drop=0.6, t_label=0.4):
        self.secs, self.t_drop, self.t_label = secs, t_drop, t_label
        w, h = W // 2, H // 2
        L = Canvas(w, h, fill="l3")
        for y in range(0, h, 2):
            L.hline(0, w - 1, y, "l2" if y % 4 == 0 else "l3")
        # two blocks: a top face (lighter) over a front face, meeting at a joint
        self.top_y, self.front_y, self.bot = 44, 70, 120
        for bx0, bx1, seed in ((24, 119, 1), (120, 216, 2)):
            L.rect(bx0, self.top_y, bx1, self.front_y, "l6")
            L.rect(bx0, self.front_y, bx1, self.bot, "l5")
            L.hline(bx0, bx1 - 1, self.front_y, "l4")
            L.hline(bx0, bx1 - 1, self.top_y, "l7")
            rng = np.random.default_rng(seed)
            for _ in range(160):                     # travertine pores
                x, y = int(rng.integers(bx0 + 1, bx1 - 1)), int(rng.integers(self.top_y + 1, self.bot - 1))
                L.hline(x, x + int(rng.integers(0, 3)), y, "l4" if y > self.front_y else "l5")
        L.vline(119, self.top_y, self.bot - 1, "l2")
        L.vline(120, self.top_y, self.bot - 1, "l4")
        # the slot cut across the joint: a bar with deeper ends
        self.slot = (98, 142, 55, 59)
        x0, x1, y0, y1 = self.slot
        L.rect(x0, y0, x1, y1, "l1")
        L.rect(x0, y0 - 2, x0 + 5, y1 + 2, "l1")
        L.rect(x1 - 5, y0 - 2, x1, y1 + 2, "l1")
        self.bg = L
        self.w, self.h = w, h

    def draw(self, t):
        F = self.bg.copy()
        x0, x1, y0, y1 = self.slot
        u = ease(clamp01((t - self.t_drop) / 0.9))
        dy = int(-40 * (1 - u))
        F.rect(x0 + 1, y0 + dy, x1 - 1, y1 + dy, "m2")
        F.rect(x0 + 1, y0 - 2 + dy, x0 + 5, y1 + 2 + dy, "m2")
        F.rect(x1 - 5, y0 - 2 + dy, x1 - 1, y1 + 2 + dy, "m2")
        F.hline(x0 + 1, x1 - 2, y0 + dy, "m3")
        F.hline(x0 + 1, x1 - 2, y1 - 1 + dy, "m1")
        if u >= 1:
            # a little ring of shock when it seats
            k = t - self.t_drop - 0.9
            if 0 < k < 0.4:
                for dx in (-3, x1 - x0 + 3):
                    F.px(x0 + dx, y0 - 3 - int(k * 10), "n4")
        label(F, self.w // 2, 6, "IRON CLAMPS", "n4", 1, n=typed_n(t, self.t_label, 16))
        if u >= 1:
            ptext(F, 120, self.bot + 4, "NO MORTAR IN THE JOINT", "n3", "o", "m")
        return up(F.a, 2)


class CoreView:
    """A slice through the seating: the travertine outer wall, then brick-faced walls and concrete vaults
    carrying the tiers of seats down to the arena."""

    def __init__(self, secs, t_brick=0.5, t_conc=2.0):
        self.secs, self.t_brick, self.t_conc = secs, t_brick, t_conc
        S = sky("day", W, H, horizon=150, sun=None)
        L = Canvas(W, H)
        gy = 238
        L.rect(0, gy, W, H, "d3")
        L.hline(0, W - 1, gy, "d4")
        # the section outline: outer wall at the left, seats stepping down to the arena on the right
        prof = [(40, 40), (64, 40), (64, 70)]
        x, y = 64, 70
        while x < 400:
            x += 12
            y += 4 + (2 if x > 250 else 0)
            prof += [(x - 12, y), (x, y)]
        prof += [(400, 200), (420, 200), (420, gy), (40, gy)]
        self.body = poly_mask(W, H, prof)
        # concrete core
        conc = self.body.copy()
        L.fill(conc, "m1")
        rng = np.random.default_rng(3)
        ys, xs = np.nonzero(conc)
        pick = rng.choice(len(ys), len(ys) // 9, replace=False)
        for i in pick:
            L.px(xs[i], ys[i], "m2" if rng.random() < 0.6 else "m0")
        self.conc = conc
        # radial walls faced with brick, with arched passages; vaulted corridors between them
        self.brick = np.zeros((H, W), bool)
        for wx in (96, 150, 210, 270, 330):
            m = self.body & (np.arange(W)[None, :] >= wx) & (np.arange(W)[None, :] < wx + 16)
            self.brick |= m
        tmp = Canvas(W, H)
        brickwall(tmp, 0, 0, W, H, seed=4)
        L.a[self.brick] = tmp.a[self.brick]
        for cx, top in ((123, 120), (180, 140), (240, 160), (300, 176), (123, 180), (180, 196)):
            arch_void(L, cx, top, 30, min(gy, top + 40), "w0")
        # travertine outer wall
        wall = self.body & (np.arange(W)[None, :] < 66)
        L.fill(wall, "l5")
        for yy in range(40, gy, 10):
            L.hline(40, 65, yy, "l4")
        for yy in range(48, gy, 50):
            arch_void(L, 52, yy, 12, yy + 26, "l1")
        self.wall = wall
        # seats in marble along the top
        edge = self.body & ~np.roll(self.body, 1, 0)
        L.fill(edge, "c5")
        L.fill(np.roll(edge, 1, 0) & self.body, "c4")
        sand(L, 420, W, gy - 4, gy)
        self.sky, self.L = S, L

    def draw(self, t):
        F = self.sky.copy()
        F.paste(self.L)
        if t > self.t_brick:
            label(F, 226, 22, "BRICK", "x4", 2, n=typed_n(t, self.t_brick, 14))
            F.line(226, 36, 218, 110, "n4")
            F.line(232, 36, 280, 130, "n4")
        if t > self.t_conc:
            label(F, 330, 214, "ROMAN CONCRETE", "n4", 1, n=typed_n(t, self.t_conc, 18))
            F.line(330, 212, 360, 196, "n4")
        label(F, 52, 26, "TRAVERTINE", "l6", 1)
        return F.a


class PlanView:
    """The plan: an oval drawn ring by ring, with its dimensions."""

    def __init__(self, secs, t_draw=0.2, t_dims=1.6):
        self.secs, self.t_draw, self.t_dims = secs, t_draw, t_dims
        self.rx, self.ry = 160, 98
        self.cx, self.cy = 240, 140

    def draw(self, t):
        F = Canvas(W, H, fill="p3")
        for x in range(0, W, 12):
            F.vline(x, 0, H - 1, "p2")
        for y in range(0, H, 12):
            F.hline(0, W - 1, y, "p2")
        u = ease(clamp01((t - self.t_draw) / 1.4))
        ys, xs = np.mgrid[0:H, 0:W]
        cx, cy, rx, ry = self.cx, self.cy, self.rx, self.ry
        rr = ((xs - cx) / rx) ** 2 + ((ys - cy) / ry) ** 2
        ang = (np.arctan2(ys - cy, xs - cx) + math.pi) / (2 * math.pi)
        shown = ang < u
        F.fill((rr <= 1) & shown, "l5")
        for k, f in enumerate((1.0, 0.86, 0.72, 0.58)):
            ring = np.abs(np.sqrt(((xs - cx) / (rx * f)) ** 2 + ((ys - cy) / (ry * f)) ** 2) - 1) < 0.012 / f
            F.fill(ring & shown, "l2")
        arena = (((xs - cx) / (rx * 0.44)) ** 2 + ((ys - cy) / (ry * 0.33)) ** 2) <= 1
        F.fill(arena & shown & (rr <= 1), "d5")
        for k in range(80):                         # radial walls
            a = 2 * math.pi * k / 80
            if k / 80 > u:
                continue
            for s_ in np.linspace(0.5, 0.98, 18):
                F.px(cx + rx * s_ * math.cos(a - math.pi), cy + ry * s_ * math.sin(a - math.pi), "l3")
        F.fill(outline_of(rr <= 1) & shown, "w1")
        if t > self.t_dims:
            k = clamp01((t - self.t_dims) / 0.8)
            L = int(rx * k)
            F.hline(cx - L, cx + L, cy + ry + 14, "z2")
            for xx in (cx - L, cx + L):
                F.vline(xx, cy + ry + 11, cy + ry + 17, "z2")
            if k >= 1:
                label(F, cx, cy + ry + 18, "189 M", "z2", 1)
            L2 = int(ry * k)
            F.vline(cx + rx + 18, cy - L2, cy + L2, "z2")
            if k >= 1:
                label(F, cx + rx + 22, cy - 3, "156 M", "z2", 1, anchor="l")
        return F.a


@register("build")
class Build(PxSet):
    def build(self):
        t_tr = self.w(0, "travertine", lead=0.2)
        t_hu = self.w(0, "hundred", lead=0.2)
        t_wo = self.w(0, "without", lead=0.2)
        t1 = self.w(1, "instead", lead=0.3)
        t2 = self.w(1, "inside", lead=0.3)
        t3 = self.w(2, "four", lead=0.3)
        t4 = self.w(2, "around", lead=0.3)
        crane = CraneView(t1 + 0.6, t_tr, t_hu, t_wo)
        clamp = ClampView(t2 - t1 + 0.6, t_drop=self.w(1, "iron", lead=0.3) - t1)
        core = CoreView(t3 - t2 + 0.6, self.w(1, "brick", lead=0.2) - t2, self.w(1, "concrete", lead=0.3) - t2)
        rise = RiseView(t4 - t3 + 0.6, t0=0.0, dur=max(1.0, self.w(2, "fifty", lead=0.4) - t3), years=(80, 80),
                        labels=True, measure="48 M")
        plan = PlanView(self.dur - t4, 0.1, self.w(2, "hundred", lead=0.3) - t4)
        rise.years = None
        self.shots = [
            Shot(0.0, crane.draw, focus=lambda t: 250.0),
            Shot(t1, lambda t: clamp.draw(t - t1), focus=lambda t: 240.0),
            Shot(t2, lambda t: core.draw(t - t2), focus=lambda t: 200.0),
            Shot(t3, lambda t: rise.draw(t - t3), focus=lambda t: 240.0),
            Shot(t4, lambda t: plan.draw(t - t4), focus=lambda t: 240.0),
        ]


# ====================================================================== views: getting in
class ArchesView:
    """Ground level, close: three great numbered arches, and people streaming in under them."""

    def __init__(self, secs, text=None, t_text=0.4, first=22, seed=4):
        self.secs, self.text, self.t_text = secs, text, t_text
        S = sky("day", W, H, horizon=80, sun=None)
        L = Canvas(W, H)
        self.base = 236
        facade(L, cx=240, base=self.base, R=1500, Ht=560, storeys=2.0, theta=(-9.5, 9.5), curve=1, inner=True)
        # find the arch centres along the ground storey
        step = 4.5
        self.arches = []
        for k in range(-3, 3):
            a = (k + 0.5) * step
            x = 240 + 1500 * math.sin(math.radians(a))
            if 20 < x < W - 20:
                self.arches.append(int(x))
        for i, x in enumerate(self.arches):
            ptext(L, x, 110, NUMS[first - 1 + i] if first - 1 + i < 40 else roman(first + i), "l2", "l6", "m", k=2)
        paving(L, self.base, H)
        self.sky, self.L = S, L
        rng = np.random.default_rng(seed)
        self.walkers = []
        for i in range(40):
            tgt = int(rng.integers(0, len(self.arches)))
            t0 = i * 0.45 + rng.random() * 0.3 - 2.0
            side = -1 if rng.random() < 0.5 else 1
            x_start = self.arches[tgt] - side * (60 + rng.random() * 120)
            kind = rng.choice(["citizen", "citizen", "toga", "woman"])
            tone = (BROWN, BLUE, LINEN, RED, GREEN)[int(rng.integers(0, 5))]
            y = self.base + 6 + int(rng.integers(0, 22))
            self.walkers.append((t0, x_start, tgt, side, kind, tone, y, i))

    def draw(self, t):
        F = self.sky.copy()
        F.paste(self.L)
        from .pxvictorian import woman as vwoman
        for t0, x_start, tgt, side, kind, tone, y, i in sorted(self.walkers, key=lambda w: w[6]):
            if t < t0:
                continue
            ax = self.arches[tgt]
            dist = abs(ax - x_start)
            sp = 22.0
            d = (t - t0) * sp
            if d > dist + 20:
                continue
            x = x_start + side * min(d, dist)
            ph = frame_of(t, 4, 7, i)
            if kind == "citizen":
                spr = rom("citizen", ph, tone)
            elif kind == "toga":
                spr = rom("toga", ph)
            else:
                spr = grid(vwoman(ph, "blue" if i % 2 else "green", True, "bun"))
            # after reaching the arch, walk in (up the frame) and fade into the dark
            yy = y
            u = 1.0
            if d > dist:
                k = (d - dist) / 20
                yy = y - int(k * 10)
                u = 1 - k
            dither_sprite(F, spr, int(x) - spr.w // 2, yy - spr.h, u, side < 0)
        if self.text:
            label(F, W // 2, 14, self.text, "n4", 2, n=typed_n(t, self.t_text, 18))
        return F.a


class CountView:
    """The whole outer ring, panning, with the arches counted off and the numbered ones lit."""

    def __init__(self, secs, t_count=0.3, t_num=2.0):
        self.secs, self.t_count, self.t_num = secs, t_count, t_num
        self.P = Panorama(seed=5, numbers=False, people=True)

    def draw(self, t):
        ox = 40 + 80 * ease(t / max(0.1, self.secs))
        F = self.P.draw(t, ox)
        P = self.P
        # tick marks over the ground-floor arches, appearing one by one
        n = int(clamp01((t - self.t_count) / 1.6) * 40)
        step = 4.5
        for k in range(-18, 18):
            a = (k + 0.5) * step
            if a < -80 or a > 80:
                continue
            idx = k + 18
            if idx >= n:
                continue
            x = int(P.cx + P.R * math.sin(math.radians(a)) - ox)
            S = 1.0 / (1.0 + 10 * 0.03 * (1 - math.cos(math.radians(a))))
            y = int(P.base - P.Ht * 0.08 - (P.Ht * 0.17 - P.Ht * 0.08) * S)
            lit = t > self.t_num and (k % 20) not in (0, 10)
            F.rect(x - 1, y - 5, x + 2, y - 2, "o")
            F.px(x, y - 4, "y3" if lit else "n4")
        label(F, W // 2, 14, "80 ARCHES", "n4", 2, n=typed_n(t, self.t_count, 16))
        if t > self.t_num:
            label(F, W // 2, 34, "76 NUMBERED", "y3", 1, n=typed_n(t, self.t_num, 16))
        return F.a


def section(L: Canvas, gy=238):
    """The profile of the seating in section: outer wall at the left, tiers stepping down to the arena."""
    prof = [(36, 36), (70, 36), (70, 62)]
    x, y = 70, 62
    steps = []
    while x < 404:
        x += 18
        y += 8
        prof += [(x - 18, y), (x, y)]
        steps.append((x - 18, x, y))
    prof += [(x, 214), (424, 214), (424, gy), (36, gy)]
    return poly_mask(W, H, prof), steps


def passage(a, b, w=5):
    """A sloping tunnel (mask) from point a to point b, w pixels tall."""
    m = np.zeros((H, W), bool)
    (x0, y0), (x1, y1) = a, b
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    for i in range(n + 1):
        x = int(round(x0 + (x1 - x0) * i / n))
        y = int(round(y0 + (y1 - y0) * i / n))
        m[y - w + 1:y + 1, x:x + 2] = True
    return m


def seated(F, x, y, c, hair, bob=0):
    """A tiny seated spectator, feet at y: head 2x2 on a 3x3 body."""
    F.rect(x, y - 4 - bob, x + 3, y - bob, c)
    F.rect(x, y - 6 - bob, x + 2, y - 4 - bob, "k4")
    F.hline(x, x + 1, y - 7 - bob, hair)


class SeatingView:
    """The stands in section: people come in at the outer arches, climb inside, and pour out of the
    vomitoria onto their tiers; then the tiers light up by rank."""

    def __init__(self, secs, t_vom=0.3, t_rank=3.0, t_sen=4.0, t_cit=6.0, t_top=8.0):
        self.secs, self.t_vom, self.t_rank = secs, t_vom, t_rank
        self.t_sen, self.t_cit, self.t_top = t_sen, t_cit, t_top
        S = sky("day", W, H, horizon=150, sun=None)
        L = Canvas(W, H)
        gy = 238
        L.rect(0, gy, W, H, "d3")
        L.hline(0, W - 1, gy, "d4")
        body, steps = section(L, gy)
        Y = np.arange(H)[:, None]
        X = np.arange(W)[None, :]
        L.fill(body, "l4")
        for x0, x1, y in steps:                          # each tier: a pale tread, a shaded riser
            L.fill(body & (Y >= y) & (Y < y + 2) & (X >= x0) & (X < x1), "l6")
            L.fill(body & (Y >= y + 2) & (Y < y + 4) & (X >= x0) & (X < x1), "l5")
            L.fill(body & (Y >= y) & (Y < y + 8) & (X >= x1 - 1) & (X < x1), "l3")
        L.fill(body & (X < 70), "l5")
        for yy in range(40, gy, 10):
            L.hline(36, 69, yy, "l4")
        # internal passages: dark tunnels rising from the outer wall to a mouth under the seats
        self.paths, self.mouths = [], []
        for k, si in enumerate((3, 8, 13)):
            x0, x1, vy = steps[si]
            vx = (x0 + x1) // 2
            a, b = (70, 226 - k * 4), (vx - 6, vy + 18)
            L.fill(passage(a, b, 7) & body, "l2")
            L.fill(passage((a[0], a[1] - 6), (b[0], b[1] - 6), 1) & body, "l1")
            L.rect(vx - 6, vy + 8, vx + 4, vy + 19, "l1")      # the vomitorium: a stair up to the seats
            for j in range(4):
                L.hline(vx - 6 + j * 2, vx + 3, vy + 18 - j * 3, "l3")
            L.rect(vx - 5, vy + 4, vx + 4, vy + 8, "w0")
            self.paths.append([(36, 230), (70, a[1]), (b[0], b[1]), (vx, vy + 6), (vx + 2, vy)])
            self.mouths.append((vx, vy))
        for yy in range(52, gy, 46):
            arch_void(L, 52, yy, 12, yy + 26, "l1")
        edge = body & ~np.roll(body, 1, 0)
        L.fill(edge, "c5")
        sand(L, 424, W, gy - 4, gy)
        self.steps = steps
        self.sky, self.L, self.gy = S, L, gy

    def draw(self, t):
        F = self.sky.copy()
        F.paste(self.L)
        zones = [(self.t_sen, 290, 410, "SENATORS", "n4", ("n4", "n4", "n3", "z2")),
                 (self.t_cit, 160, 290, "CITIZENS", "y3", ("e1", "b2", "w2", "y2", "s2")),
                 (self.t_top, 70, 160, "WOMEN AND THE POOR", "z2", ("j2", "w2", "p2", "z1", "b1"))]
        rng = np.random.default_rng(9)
        fill = clamp01((t - self.t_vom - 0.5) / 4.0)
        for si, (x0, x1, y) in enumerate(self.steps):
            for x in range(x0 + 1, x1 - 3, 4):
                r = rng.random()
                c = ("e1", "b2", "n2", "w2", "y2", "z1", "s2", "n3")[int(rng.integers(0, 8))]
                hair = ("h0", "h0", "w0", "w1")[int(rng.integers(0, 4))]
                ph = rng.random() * 6.28
                if r > fill:
                    continue
                for zt, za, zb, _, _, tones in zones:
                    if za <= x < zb and t > zt:
                        c = tones[int(rng.integers(0, len(tones)))]
                bob = 1 if math.sin(t * 5 + ph) > 0.85 else 0
                seated(F, x, y, c, hair, bob)
        # streams of people climbing the passages and coming up through the vomitoria
        if t > self.t_vom:
            for pi, path in enumerate(self.paths):
                segs = list(zip(path, path[1:]))
                lens = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in segs]
                tot = sum(lens)
                for j in range(10):
                    d = ((t - self.t_vom) * 30 + j * tot / 10 + pi * 17) % tot
                    for (a, b), ln in zip(segs, lens):
                        if d <= ln:
                            x = a[0] + (b[0] - a[0]) * d / ln
                            y = a[1] + (b[1] - a[1]) * d / ln
                            break
                        d -= ln
                    c = ("e1", "b3", "n3", "y2", "z1")[j % 5]
                    x, y = int(x), int(y)
                    F.rect(x, y - 3, x + 2, y, c)
                    F.rect(x, y - 5, x + 2, y - 3, "k4")
            if t < self.t_rank:
                label(F, 250, 116, "VOMITORIA", "n4", 1, n=typed_n(t, self.t_vom + 0.4, 16))
                if int(t * 4) % 2 == 0:
                    for vx, vy in self.mouths:
                        F.rect(vx - 6, vy + 3, vx + 5, vy + 4, "y3")
                        F.rect(vx - 6, vy + 8, vx + 5, vy + 9, "y3")
                        F.rect(vx - 6, vy + 3, vx - 5, vy + 9, "y3")
                        F.rect(vx + 4, vy + 3, vx + 5, vy + 9, "y3")
        for zt, za, zb, name, col, _ in zones:
            if t > zt:
                ym = next(y for x0, x1, y in self.steps if x0 <= (za + zb) // 2 < x1)
                label(F, (za + zb) // 2 + 16, ym - 26, name, col, 1, n=typed_n(t, zt, 18))
        if t > self.t_rank:
            label(F, W // 2, 14, "SEATED BY RANK", "n4", 2, n=typed_n(t, self.t_rank, 18))
        return F.a


@register("gates")
class Gates(PxSet):
    def build(self):
        t1 = self.w(1, "there", lead=0.3)
        t2 = self.w(1, "your", lead=0.3)
        t3 = self.w(2, "passages", lead=0.3)
        arches = ArchesView(t1 + 0.6, text="IN AND OUT", t_text=self.w(0, "in", lead=0.1))
        count = CountView(t2 - t1 + 0.6, 0.2, self.w(1, "seventy", lead=0.2) - t1)
        steps = [(self.w(1, "gate") - t2, 0), (self.w(1, "stairway") - t2, 1), (self.w(1, "row") - t2, 2)]
        tick = TicketView(t3 - t2 + 0.6, ["GATE XXIII", "STAIR IV", "ROW IX"], steps, title="YOUR TICKET")
        seat = SeatingView(self.dur - t3, 0.2, self.w(2, "rank", lead=0.4) - t3, self.w(2, "senators", lead=0.2) - t3,
                           self.w(2, "ordinary", lead=0.2) - t3, self.w(2, "women", lead=0.2) - t3)
        self.shots = [
            Shot(0.0, arches.draw, focus=lambda t: 240.0),
            Shot(t1, lambda t: count.draw(t - t1), focus=lambda t: 240.0),
            Shot(t2, lambda t: tick.draw(t - t2), focus=lambda t: 320.0),
            Shot(t3, lambda t: seat.draw(t - t3), focus=lambda t: 230.0),
        ]


# ====================================================================== the roof
class MastView:
    """Outside, high up: the attic storey with its pilasters, windows and stone corbels. Masts slide up
    through the cornice, three to a bay, while a counter runs to 240."""

    def __init__(self, secs, t0=0.3, t_count=0.5, count_dur=4.0):
        self.secs, self.t0, self.t_count, self.count_dur = secs, t0, t_count, count_dur
        S = rome_sky("day", horizon=200, sun=(70, 40), seed=5)
        L = Canvas(W, H)
        self.rim = lambda x: 112 + int(16 * ((x - 240) / 240) ** 2)
        ys = np.arange(H)[:, None]
        for x in range(W):
            r = self.rim(x)
            d = abs(x - 300) / 300
            L.vline(x, r, H - 1, "l5" if d < 0.55 else "l4")
        for x in range(W):                                   # block courses
            r = self.rim(x)
            for k, y in enumerate(range(r + 16, H, 9)):
                L.px(x, y, "l3")
                if (x + (k % 2) * 17) % 34 == 0:
                    L.vline(x, y + 1, y + 8, "l3")
        self.masts = []
        for bx in range(-24, W + 48, 72):                    # bays: pilaster, window, three corbels
            r = self.rim(bx)
            L.rect(bx - 5, r + 6, bx + 5, H, "l6")
            L.rect(bx + 3, r + 6, bx + 5, H, "l4")
            L.vline(bx - 5, r + 6, H - 1, "l3")
            if (bx // 72) % 2 == 0:
                wx = bx + 36
                wr = self.rim(wx)
                L.rect(wx - 6, wr + 60, wx + 7, wr + 76, "l1")
                L.rect(wx - 6, wr + 60, wx + 7, wr + 62, "l0")
                L.hline(wx - 7, wx + 7, wr + 76, "l6")
            for k in (18, 36, 54):
                cx = bx + k
                cr = self.rim(cx)
                L.rect(cx - 3, cr + 40, cx + 4, cr + 46, "l6")     # corbel
                L.rect(cx - 2, cr + 46, cx + 3, cr + 49, "l5")
                L.hline(cx - 3, cx + 3, cr + 49, "l2")
                L.rect(cx - 2, cr + 47, cx + 3, cr + 52, "l3")      # its shadow
                self.masts.append(cx)
        for x in range(W):                                   # the cornice along the top
            r = self.rim(x)
            L.vline(x, r, r + 5, "l6")
            L.px(x, r, "l7")
            L.px(x, r + 5, "l2")
            L.px(x, r + 6, "l3")
        self.masts = sorted(m for m in self.masts if 0 <= m < W)
        self.sky, self.L = S, L

    def draw(self, t):
        F = self.sky.copy()
        F.paste(self.L)
        n = len(self.masts)
        for i, x in enumerate(self.masts):
            p = ease_out(clamp01((t - self.t0 - i * (self.count_dur - 0.4) / n) / 0.7))
            if p <= 0:
                continue
            r = self.rim(x)
            top = int(r + 40 - p * 140)
            F.rect(x - 1, top, x + 2, r + 40, "w2")
            F.vline(x - 1, top, r + 39, "w3")
            F.vline(x + 1, top, r + 39, "w1")
            F.rect(x - 2, r - 1, x + 3, r + 1, "w0")            # the socket in the cornice
            if p >= 1:
                F.rect(x - 2, top - 3, x + 3, top, "w1")         # pulley block
                F.px(x, top - 2, "r2")
                sway = math.sin(t * 1.4 + i) * 2
                for k in range(0, 40):                           # a rope running in over the wall
                    yy = top + k * 2
                    xx = x + 2 + k * 0.6 + sway * k / 40
                    if yy < r:
                        F.px(int(xx), yy, "r1")
        cnt = int(240 * ease(clamp01((t - self.t_count) / self.count_dur)))
        if t > self.t_count:
            label(F, W // 2, 16, f"{cnt} MASTS", "n4", 2)
        if cnt >= 240:
            label(F, W // 2, 44, "3 PER BAY x 80 BAYS", "y3", 1, n=typed_n(t, self.t_count + self.count_dur + 0.2, 20))
        return F.a


class SailorView:
    """Close up on top of the wall, shown at 2x: sailors from the fleet haul on a rope that runs over a
    pulley at the masthead, and the striped cloth creeps out overhead."""

    def __init__(self, secs, text=None, t_text=0.3):
        self.secs, self.text, self.t_text = secs, text, t_text
        w, h = W // 2, H // 2
        self.w, self.h = w, h
        S = sky("day", w, h, horizon=110, sun=None)
        L = Canvas(w, h)
        rng = np.random.default_rng(4)
        hills(L, 100, rng, amp=5, trees=False)
        for x in range(0, w, 3):                          # the city, far below, as a band of roofs
            hh = int(rng.integers(1, 4))
            L.rect(x, 104 - hh, x + 3, 108, ("j2", "l4", "j1", "l3")[int(rng.integers(0, 4))])
        L.rect(0, 108, w, h, "l4")                           # the top of the attic: a walkway
        L.hline(0, w - 1, 108, "l6")
        L.hline(0, w - 1, 109, "l5")
        for x in range(0, w, 22):
            L.vline(x, 110, h - 1, "l3")
        L.hline(0, w - 1, 120, "l3")
        L.rect(0, 121, w, h, "l3")
        self.sky, self.L = S, L
        self.mx = 30

    def draw(self, t):
        F = self.sky.copy()
        F.paste(self.L)
        mx, h = self.mx, self.h
        # the awning overhead, inching out as they haul
        c = clamp01(t / max(1.0, self.secs - 0.5))
        edge = int(40 + c * 150)
        for x in range(0, edge):
            y1 = 22 - x // 12
            stripe = ((x + int(t * 0)) // 8) % 2
            F.vline(x, 0, max(0, y1), "n3" if stripe else "z2")
            F.px(x, max(0, y1), "n1")
        # the mast through the walkway, a pulley at the top
        F.rect(mx - 2, 4, mx + 3, 122, "w2")
        F.vline(mx - 2, 4, 121, "w3")
        F.vline(mx + 2, 4, 121, "w1")
        F.rect(mx - 4, 26, mx + 5, 33, "w1")
        F.rect(mx - 3, 27, mx + 4, 32, "w3")
        F.px(mx, 29, "r2")
        F.line(mx, 26, edge - 4, max(0, 22 - (edge - 4) // 12), "r0")     # up to the cloth
        # three sailors leaning into the rope
        phase = int(t * 6)
        xs = [64, 104, 144]
        gy = 112
        surge = int(round(math.sin(t * 6 * math.pi / 2) * 1))
        pts = [(mx + 3, 30)] + [(x + 22 + surge, gy - 41 + 14) for x in xs] + [(xs[-1] + 40, gy - 20)]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            F.line(x0, y0, x1, y1, "r0")
            F.line(x0, y0 + 1, x1, y1 + 1, "r1")
        F.line(xs[-1] + 40, gy - 20, xs[-1] + 52, gy - 2, "r1")       # the tail coiled on the stone
        F.rect(xs[-1] + 46, gy - 3, xs[-1] + 62, gy, "r1")
        F.hline(xs[-1] + 47, xs[-1] + 61, gy - 3, "r2")
        for i, x in enumerate(xs):
            F.sprite(rom("sailor", phase + i), x + surge, gy - 41 + 1)
        if self.text:
            label(F, self.w // 2, 4, self.text, "n4", 1, n=typed_n(t, self.t_text, 20))
        return up(F.a, 2)


@register("roof")
class Roof(PxSet):
    def build(self):
        t1 = self.w(1, "two", lead=0.3)
        t2 = self.w(1, "sailors", lead=0.3)
        vel = VelumView(t1 + 0.6, t_pull=self.w(0, "stretched", lead=0.2), pull=3.0, text="THE VELARIUM",
                        t_text=self.w(0, "velarium", lead=0.2), hot=True, pre="HOT DAYS", t_pre=self.w(0, "hot", lead=0.1))
        masts = MastView(t2 - t1 + 0.6, t0=0.3, t_count=0.4, count_dur=self.w(1, "masts") - t1 - 0.2)
        sail = SailorView(self.dur - t2, text="SAILORS FROM THE NAVY", t_text=0.3)
        self.shots = [
            Shot(0.0, vel.draw, focus=lambda t: 240.0),
            Shot(t1, lambda t: masts.draw(t - t1), focus=lambda t: 240.0),
            Shot(t2, lambda t: sail.draw(t - t2), focus=lambda t: 200.0),
        ]


# ====================================================================== under the floor
class FloorView:
    """The arena floor in section: posts and beams, then planks laid across them, then sand spread over
    the top by a worker with a basket."""

    def __init__(self, secs, t_wood=0.3, t_sand=2.5, sand_dur=1.4):
        self.secs, self.t_wood, self.t_sand, self.sand_dur = secs, t_wood, t_sand, sand_dur
        S = sky("day", W, H, horizon=40, sun=None)
        L = Canvas(W, H)
        stands(L, 0, W, 0, 70, seed=4)
        podium(L, 0, W, 70, 88)
        sand(L, 0, W, 88, 150, seed=6)                       # the far side, already sanded
        L.rect(0, 186, W, H, "x0")                            # the dark space underneath
        for x in range(20, W, 76):                            # posts
            L.rect(x, 186, x + 12, H, "w1")
            L.vline(x, 186, H - 1, "w2")
            L.vline(x + 11, 186, H - 1, "w0")
        L.rect(0, 186, W, 194, "w1")                          # the beam the planks rest on
        L.hline(0, W - 1, 186, "w2")
        L.hline(0, W - 1, 193, "w0")
        L.rect(0, 150, W, 174, "t2")
        L.hline(0, W - 1, 150, "t3")
        L.rect(0, 174, W, 186, "x0")
        self.sky, self.L = S, L

    def draw(self, t):
        F = self.sky.copy()
        F.paste(self.L)
        pw = int(W * ease(clamp01((t - self.t_wood) / 1.2)))
        for x in range(0, pw, 24):                            # planks, laid left to right
            x1 = min(pw, x + 24)
            F.rect(x, 174, x1, 186, "w3")
            F.hline(x, x1 - 1, 174, "w4")
            F.hline(x, x1 - 1, 185, "w1")
            F.vline(x, 174, 185, "w1")
            F.px(x + 3, 177, "w1")
            F.px(x + 20, 182, "w1")
        u = ease(clamp01((t - self.t_sand) / self.sand_dur))
        sx = int(W * u)
        if u > 0:                                             # sand piles over the planks
            for x in range(0, sx):
                hh = 12 if x < sx - 12 else max(1, (sx - x))
                F.vline(x, 174 - hh, 173, "t4")
                F.px(x, 174 - hh, "t5")
            rng = np.random.default_rng(5)
            for _ in range(sx // 2):
                F.px(int(rng.integers(0, max(1, sx - 10))), int(rng.integers(164, 174)), "t3")
        gy = 162 if u >= 1 else 174
        if 0 < u < 1:
            wk = rom("worker", "carry", frame_of(t, 4, 6))
            F.sprite(wk, sx - 6, 174 - wk.h + 1)
        elif u >= 1:
            for i, x in enumerate((140, 300)):
                wk = rom("worker", "mason", frame_of(t, 2, 3, i))
                F.sprite(wk, x, gy - wk.h + 1, i == 1)
        if t > self.t_wood + 0.3:
            label(F, 240, 206, "WOOD", "n4", 2, n=typed_n(t, self.t_wood + 0.3, 16))
        if t > self.t_sand + 0.4:
            label(F, 240, 118, "SAND", "y3", 2, n=typed_n(t, self.t_sand + 0.4, 16))
        return F.a


class WordView:
    """HARENA, Latin for sand: the H drops away and ARENA slides into place."""

    def __init__(self, secs, t_word=0.2, t_drop=2.0):
        self.secs, self.t_word, self.t_drop = secs, t_word, t_drop
        L = Canvas(W, H)
        sand(L, 0, W, 0, H, seed=8)
        ys, xs = np.mgrid[0:H, 0:W]
        d = np.hypot((xs - 240) / 240, (ys - 135) / 135)
        th = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]
        L.a[:] = L.a
        shift(L.a, (d > 0.75) & (th < (d - 0.75) * 3), -1)
        shift(L.a, (d > 1.05), -1)
        rng = np.random.default_rng(3)
        for _ in range(14):                                  # footprints in the sand
            x, y = int(rng.integers(20, 460)), int(rng.integers(200, 260))
            L.rect(x, y, x + 3, y + 2, "t2")
        self.L = L

    def draw(self, t):
        F = self.L.copy()
        k = 4
        full = "HARENA"
        x_full = 240 - text_w(full, k) // 2
        x_arena = 240 - text_w("ARENA", k) // 2
        x_rest0 = x_full + text_w("HA", k) - text_w("A", k)
        u = ease(clamp01((t - self.t_drop - 0.5) / 0.7))
        y = 100
        if t < self.t_drop:
            ptext(F, x_full, y, full, "l1", "o", "l", k=k, n=typed_n(t, self.t_word, 10), outline=True)
            if t > self.t_word + 0.8:
                label(F, 240, 150, "LATIN FOR SAND", "y3", 2, n=typed_n(t, self.t_word + 0.8, 18))
        else:
            td = t - self.t_drop
            hy = y + int(140 * td * td)                    # the H falls away
            if hy < H:
                ptext(F, x_full, hy, "H", "z2", "o", "l", k=k, outline=True)
            xr = int(x_rest0 + (x_arena - x_rest0) * u)
            ptext(F, xr, y, "ARENA", "l1", "o", "l", k=k, outline=True)
            label(F, 240, 150, "ENGLISH: ARENA" if u >= 1 else "LATIN FOR SAND", "y3" if u < 1 else "n4", 2)
        return F.a


class HypoView:
    """Pan down from the arena into the hypogeum, with labels for its parts."""

    def __init__(self, secs, t_pan=0.3, pan=4.0, t_name=0.5, t_lvls=3.0):
        self.secs, self.t_pan, self.pan, self.t_name, self.t_lvls = secs, t_pan, pan, t_name, t_lvls
        self.v = UnderView()

    def oy(self, t):
        return 130 * ease(clamp01((t - self.t_pan) / self.pan))

    def draw(self, t):
        oy = self.oy(t)
        F = self.v.frame(t, oy, 0.0)
        if t > self.t_name:
            label(F, 240, 10, "THE HYPOGEUM", "n4", 2, n=typed_n(t, self.t_name, 18))
        if t > self.t_lvls:
            n = typed_n(t, self.t_lvls, 18)
            yA = int(UnderView.AY + 60 - oy)
            yB = int(UnderView.L1 + 54 - oy)
            label(F, 240, yA, "LEVEL 1", "y3", 1, n=n)
            label(F, 240, yB, "LEVEL 2", "y3", 1, n=n)
            if t > self.t_lvls + 1.2:
                m = typed_n(t, self.t_lvls + 1.2, 18)
                label(F, 80, int(UnderView.L1 - 36 - oy), "CAGES", "n4", 1, n=m)
                label(F, 168, int(UnderView.L2 - 52 - oy), "WORKSHOPS", "n4", 1, n=m)
        return F.a


class LiftSeq:
    """The lift going up: capstan crew, rope, cage, trapdoor, and the lion appearing out of the sand.
    The camera eases in on the cage and rides up with it, then pulls back as the lion steps out."""

    def camera(self, t):
        u = clamp01((t - self.t_rise) / self.rise)
        y_cage = UnderView.L2 - (UnderView.L2 - UnderView.AY) * ease(u) - 17 - self.oy
        zin = ease(clamp01((t - self.t_rise + 0.6) / 1.5))
        t_arr = self.t_rise + self.rise
        zout = ease(clamp01((t - t_arr - 0.6) / 1.4))
        z = 1 + 0.5 * zin - 0.1 * zout
        cx = 300 + (285 - 300) * zout
        cy = y_cage + (72 - y_cage) * zout
        return zoom_box(cx, cy, z)

    def __init__(self, secs, t_rise, rise, t_cap, t_door, oy=70):
        self.secs, self.t_rise, self.rise, self.t_cap, self.t_door, self.oy = secs, t_rise, rise, t_cap, t_door, oy
        self.v = UnderView()

    def draw(self, t):
        u = clamp01((t - self.t_rise) / self.rise)
        t_arr = self.t_rise + self.rise
        t_out = (t - t_arr - 0.3) if t > t_arr + 0.3 else None
        cheer = clamp01((t - t_arr) / 0.6) if t > t_arr else 0.0
        oy = self.oy
        F = self.v.frame(t, oy, u, t_out, cheer)
        label(F, 290, 10, "LIFTS", "n4", 2, n=typed_n(t, 0.1, 14))
        if t > 0.7:
            label(F, 290, 30, "DOZENS OF THEM", "y3", 1, n=typed_n(t, 0.7, 18))
        if self.t_cap < t < self.t_door + 1.5:
            label(F, 250, int(UnderView.L1 - 80 - oy), "CAPSTAN", "n4", 1, n=typed_n(t, self.t_cap, 18))
        if self.t_door < t < t_arr + 0.3:
            label(F, 316, int(UnderView.AY - 16 - oy), "TRAPDOOR", "n4", 1, n=typed_n(t, self.t_door, 18))
        return F.a


@register("under")
class Under(PxSet):
    def build(self):
        t1 = self.w(0, "sand", nth=1, lead=0.5)
        t2 = self.w(1, "under", lead=0.3)
        t3 = self.w(2, "dozens", lead=0.3)
        floor = FloorView(t1 + 0.6, t_wood=self.w(0, "wood", lead=0.4), t_sand=self.w(0, "sand", lead=0.5),
                          sand_dur=0.9)
        word = WordView(t2 - t1 + 0.6, t_word=0.3, t_drop=self.w(0, "arena", nth=1, lead=0.3) - t1)
        hypo = HypoView(t3 - t2 + 0.6, t_pan=0.2, pan=3.0, t_name=self.w(1, "hypogeum", lead=0.3) - t2,
                        t_lvls=self.w(1, "two", lead=0.2) - t2)
        t_rise = self.w(2, "turning", lead=0.2) - t3
        t_door = self.w(2, "trapdoors", lead=0.6) - t3
        lift = LiftSeq(self.dur - t3, t_rise=t_rise, rise=t_door + 0.8 - t_rise,
                       t_cap=self.w(2, "capstans", lead=0.3) - t3, t_door=t_door)
        self.shots = [
            Shot(0.0, floor.draw, focus=lambda t: 240.0),
            Shot(t1, lambda t: word.draw(t - t1), focus=lambda t: 240.0),
            Shot(t2, lambda t: hypo.draw(t - t2), focus=lambda t: 240.0),
            Shot(t3, lambda t: lift.draw(t - t3), lambda t: lift.camera(t - t3), focus=lambda t: 300.0),
        ]


# ====================================================================== the games
def mix(a: Canvas, b: Canvas, u):
    """Ordered-dither cross-fade between two canvases of the same size."""
    if u <= 0:
        return a.copy()
    if u >= 1:
        return b.copy()
    out = a.copy()
    th = np.tile(BAYER, (a.h // 4 + 1, a.w // 4 + 1))[:a.h, :a.w]
    m = th < u
    out.a[m] = b.a[m]
    return out


def shadow(F: Canvas, x, y, w, dx=0):
    F.darken(ellipse_mask(W, H, x + dx, y, w, 2), 1)


def spear(F: Canvas, x, y, up=True, flip=False):
    """A hunting spear held by a figure whose sprite's top-left is (x, y)."""
    if flip:
        F.line(x + 2, y + 24, x + 26, y + 6 if up else y + 18, "w2")
        F.px(x + 1, y + 25, "m3")
    else:
        F.line(x + 4, y + 24, x + 30, y + 8 if up else y + 18, "w2")
        F.rect(x + 30, y + 6 if up else y + 16, x + 33, y + 9 if up else y + 19, "m3")


class ScheduleView:
    """Inside the arena through one day: the sun climbs and sets, and the programme changes with it."""

    def __init__(self, secs, t_morn, t_mid, t_aft):
        self.secs, self.t_morn, self.t_mid, self.t_aft = secs, t_morn, t_mid, t_aft
        self.skies = [sky(k, W, H, horizon=150, sun=None) for k in ("morning", "day", "sunset")]
        L = Canvas(W, H)
        stands(L, 0, W, 76, 150, seed=5, crowd_on=False)
        for x in range(W):                                    # the attic and its masts above the seats
            L.vline(x, 66, 75, "l4")
            L.px(x, 66, "l6")
        for x in range(4, W, 16):
            L.vline(x, 50, 65, "w2")
        podium(L, 0, W, 150, 166)
        sand(L, 0, W, 166, H, seed=4)
        for x in (60, 420):                                   # gates in the podium
            arch_void(L, x, 152, 18, 166, "x0")
        self.L = L

    def seg(self, t):
        return 0 if t < self.t_mid else (1 if t < self.t_aft else 2)

    def draw(self, t):
        sg = self.seg(t)
        prev = max(0, sg - 1)
        t_start = (self.t_morn, self.t_mid, self.t_aft)[sg]
        u = clamp01((t - t_start) / 0.6) if sg > 0 else 1.0
        F = mix(self.skies[prev], self.skies[sg], u)
        # the sun travels across the day
        frac = clamp01(t / self.secs)
        a = math.pi * (0.92 - 0.84 * frac)
        sx, sy = 240 + 220 * math.cos(a), 74 - 56 * math.sin(a)
        sun_disc(F, int(sx), int(sy), 10, "day" if sg == 1 else "sunset")
        F.paste(self.L)
        cheer = 0.0
        if sg == 1:                                           # midday: half the seats empty
            crowd(F, 0, 78, 150, 148, 5, t=t)
            crowd(F, 330, 78, W, 148, 6, t=t)
            crowd(F, 150, 124, 330, 148, 7, t=t)
        else:
            cheer = 0.7 if sg == 2 else 0.4
            crowd(F, 0, 78, W, 148, 5, t=t, cheer=cheer)
        sdx = int((240 - sx) / 20)                            # shadows fall away from the sun
        if t >= self.t_morn and sg == 0:                     # a hunter keeps his distance from a lion
            tt = t - self.t_morn
            for k, (x0, gy, sp) in enumerate(((440, 200, 46), (120, 226, -40))):
                lx = int(x0 - sp * tt)
                lion = rom("lion", frame_of(tt, 2, 6, k))
                shadow(F, lx + 16, gy, 14, sdx)
                F.sprite(lion, lx, gy - lion.h, sp > 0)
                hx = lx + (90 if sp > 0 else -70) + int(6 * math.sin(tt * 3 + k))
                hun = rom("citizen", frame_of(tt, 4, 6, k), RED if k == 0 else BLUE, "curly")
                shadow(F, hx + 12, gy + 10, 9, sdx)
                F.sprite(hun, hx, gy + 10 - hun.h + 1, sp > 0)
                spear(F, hx, gy + 10 - hun.h + 1, up=False, flip=sp > 0)
        elif sg == 1:                                         # attendants rake the sand
            for i, (x, gy) in enumerate(((150, 206), (300, 214), (70, 236), (380, 240))):
                wk = rom("worker", "mason", frame_of(t, 2, 3, i))
                shadow(F, x + 14, gy, 10, 0)
                F.sprite(wk, x, gy - wk.h + 1, i % 2 == 1)
        elif sg == 2:                                         # two gladiators sparring
            tt = t - self.t_aft
            for k, (x0, gy) in enumerate(((190, 214), (60, 240), (330, 236))):
                p = frame_of(tt, 2, 2, k)
                mx = x0 + (4 if p else 0)
                m = rom("murmillo", p)
                r = rom("retiarius", 1 - p)
                shadow(F, mx + 14, gy, 10, sdx)
                shadow(F, x0 + 66 + 14, gy, 10, sdx)
                F.sprite(m, mx, gy - m.h + 1)
                F.sprite(r, x0 + 66 - (4 if not p else 0), gy - r.h + 1, True)
        heads = [("A DAY AT THE GAMES", "", 0.2), ("MORNING", "ANIMAL HUNTS", self.t_morn),
                 ("MIDDAY", "EXECUTIONS", self.t_mid), ("AFTERNOON", "GLADIATORS", self.t_aft)]
        i = 0 if t < self.t_morn else sg + 1
        h1, h2, ht = heads[i]
        label(F, W // 2, 10, h1, "n4", 2, n=typed_n(t, ht, 20))
        if h2:
            label(F, W // 2, 32, h2, "y3", 1, n=typed_n(t, ht + 0.3, 20))
        return F.a


class EmperorView:
    """The imperial box: the emperor waves, tokens are thrown out to the crowd, and the stands roar."""

    def __init__(self, secs, t_free=0.2, t_gift=2.0, t_crowd=4.0):
        self.secs, self.t_free, self.t_gift, self.t_crowd = secs, t_free, t_gift, t_crowd
        L = Canvas(W, H)
        stands(L, 0, W, 0, 196, seed=8, crowd_on=False)
        podium(L, 0, W, 196, 214)
        sand(L, 0, W, 214, H, seed=9)
        # the box: back wall, columns, a purple canopy with a gold fringe, a marble parapet
        x0, x1 = 168, 312
        L.rect(x0, 92, x1, 196, "x1")
        L.rect(x0 + 4, 96, x1 - 4, 160, "x0")
        for x in (x0, x0 + 46, x1 - 54, x1 - 8):
            L.rect(x, 92, x + 8, 196, "c4")
            L.vline(x, 92, 195, "c5")
            L.vline(x + 7, 92, 195, "c2")
            L.rect(x - 1, 92, x + 9, 96, "c5")
        for x in range(x0 - 8, x1 + 8):
            sag = int(3 * math.sin(math.pi * ((x - x0 + 8) % 36) / 36))
            L.vline(x, 74, 88 + sag, "z1" if ((x - x0) // 9) % 2 else "z2")
            L.px(x, 89 + sag, "y2")
            if x % 3 == 0:
                L.px(x, 90 + sag, "y3")
        L.rect(x0 - 4, 160, x1 + 4, 196, "c4")
        L.hline(x0 - 4, x1 + 3, 160, "c5")
        L.hline(x0 - 4, x1 + 3, 195, "c2")
        L.rect(x0 + 20, 170, x1 - 20, 186, "c3")
        ptext(L, 240, 174, "SPQR", "y2", "y1", "m")
        self.L = L
        self.box = (x0, x1)

    def draw(self, t):
        F = Canvas(W, H, fill="a5")
        F.paste(self.L)
        cheer = 0.35 + 0.65 * clamp01((t - self.t_crowd) / 0.8)
        crowd(F, 0, 2, W, 72, 11, t=t, cheer=cheer)
        crowd(F, 0, 74, 160, 194, 12, t=t, cheer=cheer)
        crowd(F, 320, 74, W, 194, 13, t=t, cheer=cheer)
        # senators either side, the emperor in the middle, waving
        for x, ph in ((196, 0), (262, 2)):
            s = rom("toga", ph, "senator", True)
            F.sprite(s, x, 161 - s.h, x > 240)
        wave = 1 if (t > self.t_free and int(t * 3) % 2 == 0) else 0
        e = rom("toga", 0, "emperor", True, wave)
        F.sprite(e, 226, 161 - e.h)
        F.rect(168 - 4, 160, 312 + 4, 162, "c4")                  # parapet over their feet
        F.hline(168 - 4, 312 + 3, 160, "c5")
        # tokens thrown out to the stands
        if t > self.t_gift:
            rng = np.random.default_rng(1)
            for k in range(40):
                t0 = self.t_gift + k * 0.18
                tt = t - t0
                if tt < 0 or tt > 1.2:
                    continue
                tx = float(rng.choice([rng.uniform(10, 150), rng.uniform(330, 470)]))
                ty = float(rng.uniform(90, 180))
                u = tt / 1.2
                x = 244 + (tx - 244) * u
                y = 128 + (ty - 128) * u - 70 * math.sin(math.pi * u)
                F.rect(int(x), int(y), int(x) + 2, int(y) + 2, "y3" if k % 3 else "n4")
                F.px(int(x), int(y), "y2")
        if t > self.t_free:
            label(F, W // 2, 16, "ENTRY: FREE", "n4", 2, n=typed_n(t, self.t_free, 18))
        if t > self.t_gift:
            label(F, W // 2, 40, "A GIFT FROM THE EMPEROR", "y3", 1, n=typed_n(t, self.t_gift, 20))
        if t > self.t_crowd:
            label(F, W // 2, 54, "AND THE CROWD ON HIS SIDE", "y3", 1, n=typed_n(t, self.t_crowd, 20))
        return F.a


class DuelView:
    """Close on the sand, shown at 2x: a murmillo and a retiarius spar under a referee; then the referee
    stops it and both walk out through the gate."""

    def __init__(self, secs, t_cost=3.0, t_stop=6.0):
        self.secs, self.t_cost, self.t_stop = secs, t_cost, t_stop
        w, h = W // 2, H // 2
        self.w, self.h = w, h
        L = Canvas(w, h)
        stands(L, 0, w, 0, 62, seed=14, crowd_on=False)
        podium(L, 0, w, 62, 76)
        arch_void(L, 214, 63, 22, 76, "x0")                    # the gate out
        sand(L, 0, w, 76, h, seed=15)
        self.L = L

    def draw(self, t):
        F = Canvas(self.w, self.h, fill="a5")
        F.paste(self.L)
        stopped = t > self.t_stop
        crowd(F, 0, 2, self.w, 60, 16, t=t, cheer=0.4 if not stopped else 0.9)
        gy = 118
        if not stopped:
            p = frame_of(t, 2, 2)
            lunge = int(3 * math.sin(t * 2.2))
            mx, rx = 72 + lunge + (3 if p else 0), 134 + lunge - (3 if not p else 0)
            mp, rp = p, 1 - p
            m_flip = r_flip = None
        else:
            tw = t - self.t_stop
            walk = max(0.0, tw - 0.5)
            mx = int(72 + walk * 34)
            rx = int(134 + walk * 34)
            mp, rp = 2, 2
        # the referee with his staff, behind them
        ref = rom("citizen", 0, WHITE, "hair", True)
        rx0 = 100
        F.sprite(ref, rx0, gy - 10 - ref.h + 1)
        raise_ = stopped
        if raise_:
            F.line(rx0 + 20, gy - 10 - 26, rx0 + 30, gy - 10 - 44, "w3")
        else:
            F.line(rx0 + 20, gy - 10 - 20, rx0 + 30, gy - 10 - 6, "w3")
        for x, spr, flip in ((mx, rom("murmillo", mp), False), (rx, rom("retiarius", rp), not stopped)):
            F.darken(ellipse_mask(self.w, self.h, x + 14, gy, 10, 2), 1)
            bob = 1 if stopped and t - self.t_stop > 0.5 and int(t * 6) % 2 else 0
            F.sprite(spr, x, gy - spr.h + 1 - bob, flip)
        label(F, self.w // 2, 4, "MOST DID NOT END IN DEATH", "n4", 1, n=typed_n(t, 0.3, 20))
        if self.t_cost < t < self.t_stop + 0.2:
            label(F, self.w // 2, 16, "EXPENSIVE TO TRAIN", "y3", 1, n=typed_n(t, self.t_cost, 20))
            for i in range(5):                                # a little stack of gold coins
                F.rect(178, 26 - i * 2, 188, 28 - i * 2, "y2")
                F.hline(178, 187, 26 - i * 2, "y3")
        if stopped:
            label(F, self.w // 2, 16, "MANY WALKED OUT ALIVE", "y3", 1, n=typed_n(t, self.t_stop + 0.2, 20))
        return up(F.a, 2)


@register("games")
class Games(PxSet):
    def build(self):
        t1 = self.w(1, "entry", lead=0.3)
        t2 = self.w(2, "and", lead=0.3)
        sched = ScheduleView(t1 + 0.6, self.w(0, "animal", lead=0.2), self.w(0, "executions", lead=0.2),
                             self.w(0, "gladiators", nth=0, lead=0.2))
        emp = EmperorView(t2 - t1 + 0.6, t_free=self.w(1, "free", lead=0.3) - t1,
                          t_gift=self.w(1, "gift", lead=0.3) - t1, t_crowd=self.w(1, "crowd", lead=0.3) - t1)
        duel = DuelView(self.dur - t2, t_cost=self.w(2, "expensive", lead=0.3) - t2,
                        t_stop=self.w(2, "walked", lead=0.4) - t2)
        self.shots = [
            Shot(0.0, sched.draw, focus=lambda t: 240.0),
            Shot(t1, lambda t: emp.draw(t - t1), focus=lambda t: 240.0),
            Shot(t2, lambda t: duel.draw(t - t2), focus=lambda t: 240.0),
        ]


# ====================================================================== after Rome
def dust(F: Canvas, cx, cy, age, r0=10, r1=60, life=3.0, seed=0, c=("l6", "l5", "l4")):
    """A billowing cloud of stone dust that swells and thins out."""
    if not 0 <= age < life:
        return
    u = age / life
    rng = np.random.default_rng(seed)
    th = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]
    ys, xs = np.mgrid[0:H, 0:W]
    m = np.zeros((H, W), bool)
    for k in range(9):
        ox = float(rng.uniform(-1, 1)) * r1 * 0.8 * u
        oy = -float(rng.uniform(0, 1)) * r1 * 0.5 * u
        r = r0 + (r1 * 0.6) * u * float(rng.uniform(0.6, 1.0))
        m |= np.hypot(xs - (cx + ox), (ys - (cy + oy)) * 1.3) < r
    dens = 1 - u
    F.fill(m & (th < dens * 0.9), c[min(2, int(u * 3))])
    F.fill(m & (th < dens * 0.45), c[0])


class OvergrownView:
    """The empty arena after the last games: dusk, empty stands, grass creeping over the sand."""

    def __init__(self, secs, t_label=0.4):
        self.secs, self.t_label = secs, t_label
        self.S = sky("sunset", W, H, horizon=150, sun=(390, 74), sun_r=12)
        L = Canvas(W, H)
        stands(L, 0, W, 76, 150, seed=5, crowd_on=False)
        for x in range(W):
            L.vline(x, 66, 75, "l4")
            L.px(x, 66, "l6")
        podium(L, 0, W, 150, 166)
        sand(L, 0, W, 166, H, seed=4)
        for x in (60, 420):
            arch_void(L, x, 152, 18, 166, "x0")
        shift(L.a, L.m, -1)
        self.L = L
        rng = np.random.default_rng(12)
        self.tufts = [(int(rng.integers(0, W)), int(rng.integers(140, H)), float(rng.random())) for _ in range(260)]

    def draw(self, t):
        F = self.S.copy()
        F.paste(self.L)
        g = clamp01(t / max(1.0, self.secs - 0.5))
        for x, y, k in self.tufts:                              # grass, more of it as time passes
            if k > g * 1.1:
                continue
            if y < 166 and (x * 7 + y) % 3:                     # a few plants in the cracks of the podium
                continue
            F.px(x, y, "v3")
            F.px(x - 1, y - 1, "v2")
            F.px(x + 1, y - 1, "v4")
            F.px(x, y - 2, "v3")
        birds(F, t, [(-20, 40, 14), (-40, 48, 14), (-30, 34, 15)])
        label(F, W // 2, 12, "THE LAST FIGHTS", "n4", 2, n=typed_n(t, self.t_label, 18))
        if t > self.t_label + 1.0:
            label(F, W // 2, 34, "5TH CENTURY AD", "y3", 1, n=typed_n(t, self.t_label + 1.0, 18))
        return F.a


class QuakeView:
    """The amphitheatre shakes; part of the outer wall comes down in a cloud of dust."""

    def __init__(self, secs, t_shake=0.3, t_fall=1.6, text="EARTHQUAKES", t_text=0.3):
        self.secs, self.t_shake, self.t_fall, self.text, self.t_text = secs, t_shake, t_fall, text, t_text
        self.P0 = Panorama(seed=21, people=False, holes=False)
        self.P1 = Panorama(seed=21, people=False, holes=False, ruin=18)

    def draw(self, t):
        P = self.P1 if t >= self.t_fall + 0.3 else self.P0
        amp = 3 * clamp01((t - self.t_shake) / 0.3) * (1 - clamp01((t - self.t_fall - 1.2) / 0.8))
        dx = int(round(amp * math.sin(t * 47)))
        dy = int(round(amp * 0.6 * math.sin(t * 31 + 1)))
        F = P.draw(t, 80 + dx)
        if dy:
            F.a[:] = np.roll(F.a, dy, 0)
        if t > self.t_fall:
            for k, (cx, cy) in enumerate(((330, 150), (380, 170), (290, 175), (420, 190))):
                dust(F, cx, cy, t - self.t_fall - k * 0.15, r0=8, r1=70, life=3.5, seed=k)
            rng = np.random.default_rng(int(t * 8))
            age = t - self.t_fall
            if age < 1.2:                                       # falling blocks
                for k in range(14):
                    x = 300 + (k * 37) % 130
                    y = int(100 + (k * 13) % 40 + 160 * age * age)
                    if y < 206:
                        F.rect(x, y, x + 4, y + 3, "l5")
                        F.hline(x, x + 3, y + 2, "l3")
        label(F, W // 2, 12, self.text, "n4", 2, n=typed_n(t, self.t_text, 18))
        return F.a


def cart(F: Canvas, x, gy, t, load=True):
    """A two-wheeled cart, facing left, with a travertine block on it."""
    F.rect(x, gy - 14, x + 34, gy - 8, "w2")
    F.hline(x, x + 33, gy - 14, "w3")
    F.hline(x, x + 33, gy - 9, "w0")
    F.line(x - 18, gy - 12, x, gy - 11, "w1")
    if load:
        F.rect(x + 4, gy - 26, x + 30, gy - 14, "l5")
        F.hline(x + 4, x + 29, gy - 26, "l6")
        F.vline(x + 29, gy - 26, gy - 15, "l3")
    cx, cy = x + 17, gy - 6
    F.fill(ellipse_mask(W, H, cx, cy, 6, 6), "w1")
    F.fill(ellipse_mask(W, H, cx, cy, 4, 4), "w0")
    a = t * 4
    for k in range(4):
        F.px(int(cx + 4 * math.cos(a + k * 1.57)), int(cy + 4 * math.sin(a + k * 1.57)), "w3")
    F.px(cx, cy, "w3")


class QuarryView:
    """Medieval Rome takes the ruin apart: men prise blocks off the broken end, and carts haul them away."""

    def __init__(self, secs, t_text=0.3):
        self.secs, self.t_text = secs, t_text
        self.P = Panorama(seed=21, people=False, holes=True, ruin=18, R=330, Ht=190, base=212, cx=None,
                          theta=(-40, 60))

    def extra(self, F, t, ox):
        gy = 236
        # stonecutters at the foot of the broken wall
        for i, (x, y) in enumerate(((300, 222), (348, 226), (396, 220))):
            wk = rom("worker", "mason", frame_of(t, 2, 3, i))
            F.sprite(wk, x, y - wk.h + 1, i % 2 == 1)
            if frame_of(t, 2, 3, i) == 1:
                puff(F, x + (4 if i % 2 else 26), y - 4, (t * 3 + i) % 0.8, 0.8, ("l6", "l5", "l4"), 2)
        # blocks lying about
        for x, y in ((250, 230), (268, 234), (430, 236)):
            F.rect(x, y - 8, x + 14, y, "l5")
            F.hline(x, x + 13, y - 8, "l6")
        # carts hauled away to the left by teams
        for k in range(2):
            x = int(260 - ((t * 26 + k * 150) % 330))
            hx = x - 18
            for j in range(3):
                h = rom("worker", "haul", frame_of(t, 4, 6, j + k))
                F.sprite(h, hx - 22 - j * 20, gy - h.h + 1, True)
            cart(F, x, gy + 1, t)

    def draw(self, t):
        F = self.P.draw(t, 80, extra=self.extra)
        label(F, W // 2, 12, "A QUARRY", "n4", 2, n=typed_n(t, self.t_text, 16))
        if t > self.t_text + 0.8:
            label(F, W // 2, 34, "FOR CENTURIES", "y3", 1, n=typed_n(t, self.t_text + 0.8, 18))
        return F.a


def church(L: Canvas, x0, base, u):
    """A brick basilica with a bell tower; u: how much of it is built (0..1, bottom up)."""
    m = poly_mask(W, H, [(x0, base), (x0, base - 40), (x0 + 50, base - 62), (x0 + 100, base - 40), (x0 + 100, base)])
    tower = np.zeros((H, W), bool)
    tower[base - 110:base, x0 + 104:x0 + 128] = True
    tower |= poly_mask(W, H, [(x0 + 102, base - 110), (x0 + 116, base - 124), (x0 + 130, base - 110)])
    ys = np.arange(H)[:, None]
    top = base - u * 126
    built = ys >= top
    L.fill(m & built, "x3")
    L.fill(tower & built, "x2")
    roof = m & (ys < base - 40) & built
    L.fill(roof, "j2")
    for k in range(4):                                          # windows
        x = x0 + 14 + k * 22
        if top < base - 30:
            arch_void(L, x, base - 30, 6, base - 18, "x0")
    for y in range(base - 100, base - 10, 22):                  # belfry openings
        if top < y:
            arch_void(L, x0 + 116, y, 8, y + 12, "x0")
    L.fill(outline_of(m & built) | outline_of(tower & built), "o")


def palace(L: Canvas, x0, base, u):
    """A crenellated palace block with rows of windows, built up from the ground."""
    top = int(base - u * 86)
    if u <= 0:
        return
    L.rect(x0, max(top, base - 80), x0 + 120, base, "l4")
    L.rect(x0 + 84, max(top, base - 86 - 0), x0 + 112, base, "l5")
    for k in range(0, 120, 8):                                 # merlons
        if top <= base - 84:
            L.rect(x0 + k, base - 84, x0 + k + 4, base - 80, "l4")
    for row in range(3):
        y = base - 70 + row * 22
        if top < y:
            for k in range(6):
                L.rect(x0 + 8 + k * 13, y, x0 + 14 + k * 13, y + 10, "x0")
                L.hline(x0 + 7 + k * 13, x0 + 14 + k * 13, y - 1, "l6")
    m = np.zeros((H, W), bool)
    m[max(top, base - 86):base, x0:x0 + 120] = True
    L.fill(outline_of(m), "o")


class ReuseView:
    """Stone flies from the ruin (right) into the new churches and palaces of Rome (left), which rise."""

    def __init__(self, secs, t_church=0.4, t_palace=2.0):
        self.secs, self.t_church, self.t_palace = secs, t_church, t_palace
        self.P = Panorama(seed=23, people=True, holes=True, ruin=18, R=120, Ht=80, base=214, cx=460,
                          theta=(-80, 80), width=W + 160)

    def draw(self, t):
        uc = ease(clamp01((t - self.t_church) / 1.8))
        up_ = ease(clamp01((t - self.t_palace) / 1.8))

        def extra(F, tt, ox):
            church(F, 30, 214, uc)
            palace(F, 170, 214, up_)

        F = self.P.draw(t, 80, extra=extra)
        # blocks arcing over from the ruin to whatever is being built
        for k in range(12):
            t0 = k * 0.35
            age = (t - t0) % 4.2
            if age > 1.1 or t < self.t_church:
                continue
            u = age / 1.1
            tx, ty = (80 if (k % 2 == 0 or t < self.t_palace) else 230), 160
            x = 390 + (tx - 390) * u
            y = 150 + (ty - 150) * u - 70 * math.sin(math.pi * u)
            F.rect(int(x), int(y), int(x) + 5, int(y) + 4, "l6")
            F.hline(int(x), int(x) + 4, int(y) + 3, "l4")
        if t > self.t_church:
            label(F, 80, 222, "CHURCHES", "n4", 1, n=typed_n(t, self.t_church, 18))
        if t > self.t_palace:
            label(F, 230, 222, "PALACES", "n4", 1, n=typed_n(t, self.t_palace, 18))
        label(F, W // 2, 12, "STONE FOR ROME", "n4", 2, n=typed_n(t, 0.2, 18))
        return F.a


class HoleView:
    """Close on the wall today, shown at 2x: the pock-marked joints. A man chisels into one and pulls out
    the iron clamp; it goes to the fire to be melted down."""

    def __init__(self, secs, t_label=0.3, t_pull=2.5, t_melt=4.5):
        self.secs, self.t_label, self.t_pull, self.t_melt = secs, t_label, t_pull, t_melt
        w, h = W // 2, H // 2
        self.w, self.h = w, h
        L = Canvas(w, h, fill="l5")
        rng = np.random.default_rng(7)
        joints = []
        for r, y in enumerate(range(0, h, 24)):
            L.hline(0, w - 1, y, "l3")
            off = 0 if r % 2 else 30
            for x in range(off, w, 60):
                L.vline(x, y, y + 23, "l3")
                joints.append((x, y))
        for _ in range(500):                                    # travertine pores
            x, y = int(rng.integers(0, w)), int(rng.integers(0, h))
            L.hline(x, x + int(rng.integers(0, 3)), y, "l4")
        for x, y in joints:                                     # the holes where clamps were dug out
            if rng.random() < 0.75:
                hx, hy = x + int(rng.integers(-3, 4)), y + int(rng.integers(-2, 3))
                L.fill(ellipse_mask(w, h, hx, hy, 4, 3), "l2")
                L.fill(ellipse_mask(w, h, hx, hy - 1, 3, 2), "l1")
                L.hline(hx - 3, hx + 3, hy + 3, "l6")
        L.rect(0, 108, w, h, "t3")                              # the ground
        L.hline(0, w - 1, 108, "t4")
        self.bg = L
        self.joint = (120, 72)

    def draw(self, t):
        F = self.bg.copy()
        jx, jy = self.joint
        dug = clamp01((t - self.t_label) / (self.t_pull - self.t_label))
        F.fill(ellipse_mask(self.w, self.h, jx, jy, 1 + int(4 * dug), 1 + int(3 * dug)), "l1")
        # the man with hammer and chisel, kneeling on a scaffold plank
        F.rect(jx - 10, jy + 28, jx + 44, jy + 31, "w3")
        F.hline(jx - 10, jx + 43, jy + 30, "w1")
        for px in (jx - 6, jx + 38):
            F.rect(px, jy + 31, px + 3, 108, "w1")
            F.vline(px, jy + 31, 107, "w2")
        wk = rom("worker", "mason", frame_of(t, 2, 4) if t < self.t_pull else 0)
        F.sprite(wk, jx + 6, jy + 28 - wk.h, True)
        if t < self.t_pull:
            if frame_of(t, 2, 4) == 1:
                puff(F, jx + 2, jy, (t * 4) % 0.5, 0.5, ("l6", "l5", "l4"), 2)
        else:
            # the clamp comes out and is carried to the fire
            k = clamp01((t - self.t_pull) / max(0.5, self.t_melt - self.t_pull))
            cx = int(jx + (196 - jx) * ease(k))
            cy = int(jy - 6 - 40 * math.sin(math.pi * k) + (88 - jy) * k)
            if t < self.t_melt + 0.3:
                F.rect(cx - 7, cy, cx + 7, cy + 3, "m2")
                F.rect(cx - 7, cy - 2, cx - 4, cy + 5, "m2")
                F.rect(cx + 4, cy - 2, cx + 7, cy + 5, "m2")
                F.hline(cx - 7, cx + 6, cy, "m3")
        # a little furnace on the right, glowing
        F.rect(180, 82, 214, 108, "x2")
        F.hline(180, 213, 82, "x3")
        F.rect(186, 92, 208, 104, "f1")
        fl = frame_of(t, 3, 8)
        for i in range(5):
            F.vline(188 + i * 4, 98 - ((i + fl) % 3) * 2, 103, "f2" if i % 2 else "f3")
        if t > self.t_melt:
            g = clamp01((t - self.t_melt) / 0.6)
            F.rect(188, 100, 206, 104, "f4" if g > 0.5 else "f3")
        smoke(F, 198, 80, t, n=5)
        label(F, self.w // 2, 4, "CLAMP HOLES", "n4", 1, n=typed_n(t, self.t_label, 16))
        if t > self.t_melt:
            label(F, 196, 66, "MELTED DOWN", "y3", 1, n=typed_n(t, self.t_melt, 18))
        return up(F.a, 2)


@register("after")
class After(PxSet):
    def build(self):
        t1 = self.w(0, "then", lead=0.3)
        t2 = self.w(1, "for", lead=0.3)
        t3 = self.w(1, "its", lead=0.3)
        t4 = self.w(2, "those", lead=0.3)
        grass = OvergrownView(t1 + 0.6, t_label=0.3)
        quake = QuakeView(t2 - t1 + 0.6, t_shake=0.2, t_fall=self.w(0, "brought", lead=0.2) - t1,
                          t_text=self.w(0, "earthquakes", lead=0.2) - t1)
        quarry = QuarryView(t3 - t2 + 0.6, t_text=self.w(1, "quarry", lead=0.3) - t2)
        reuse = ReuseView(t4 - t3 + 0.6, t_church=self.w(1, "churches", lead=0.3) - t3,
                          t_palace=self.w(1, "palaces", lead=0.3) - t3)
        holes = HoleView(self.dur - t4, t_label=self.w(2, "holes", lead=0.3) - t4,
                         t_pull=self.w(2, "dug", lead=0.2) - t4, t_melt=self.w(2, "melt", lead=0.3) - t4)
        self.shots = [
            Shot(0.0, grass.draw, focus=lambda t: 240.0),
            Shot(t1, lambda t: quake.draw(t - t1), focus=lambda t: 330.0),
            Shot(t2, lambda t: quarry.draw(t - t2), focus=lambda t: 340.0),
            Shot(t3, lambda t: reuse.draw(t - t3), focus=lambda t: 160.0),
            Shot(t4, lambda t: holes.draw(t - t4), focus=lambda t: 260.0),
        ]


# ====================================================================== takeaway and end
class TodayView:
    """The ruin today, crowded with visitors, the old clamp holes all over it."""

    def __init__(self, secs, t_text=0.3):
        self.secs, self.t_text = secs, t_text
        self.P = Panorama(seed=31, people=True, holes=True, ruin=18, sun=(380, 46))
        rng = np.random.default_rng(32)
        self.tourists = [(float(rng.uniform(-40, W + 200)), float(rng.choice([-1, 1]) * rng.uniform(5, 12)),
                          int(rng.integers(214, 262)), i) for i in range(70)]
        self.groups = [(int(rng.integers(10, W - 30)), int(rng.integers(220, 262))) for _ in range(8)]

    def extra(self, F, t, ox):
        for gx, gy in self.groups:                              # little knots of people stopping to look
            for k in range(5):
                micro(F, gx + k * 4 - (k % 2) * 2, gy + (k % 2), 0, k % 2 == 0)
        for x0, sp, y, i in sorted(self.tourists, key=lambda w: w[2]):
            x = (x0 + sp * t) % (W + 240) - 40
            micro(F, int(x), y, frame_of(t, 2, 6, i), sp < 0)

    def draw(self, t):
        F = self.P.draw(t, 80, extra=self.extra)
        label(F, W // 2, 12, "TODAY", "n4", 2, n=typed_n(t, self.t_text, 16))
        if t > self.t_text + 0.5:
            label(F, W // 2, 34, "MILLIONS OF VISITORS A YEAR", "y3", 1, n=typed_n(t, self.t_text + 0.5, 24))
        return F.a


def paper_ticket(F: Canvas, x0, y0, w, h, lines, lit):
    """A modern stadium ticket: white card, coloured band, barcode, a perforated stub."""
    F.rect(x0 + 2, y0 + 2, x0 + w + 2, y0 + h + 2, "o")
    F.rect(x0, y0, x0 + w, y0 + h, "c5")
    F.rect(x0, y0, x0 + w, y0 + 8, "b2")
    ptext(F, x0 + 4, y0 + 1, "STADIUM", "c6", None, "l")
    for y in range(y0 + 2, y0 + h - 1, 3):                    # perforation
        F.px(x0 + w - 18, y, "c2")
    for k in range(14):                                        # barcode on the stub
        if (k * 7) % 3:
            F.vline(x0 + w - 15 + k, y0 + h - 16, y0 + h - 4, "o")
    for i, s in enumerate(lines):
        y = y0 + 12 + i * 11
        if i in lit:
            F.rect(x0 + 2, y - 1, x0 + w - 20, y + 9, "y3")
        ptext(F, x0 + 5, y, s, "b1", None, "l")


class CompareView:
    """A modern ticket next to a Roman one: gate, stairway and row light up on both. Half size, at 2x."""

    def __init__(self, secs, steps=(), t_first=6.0):
        self.secs, self.steps, self.t_first = secs, steps, t_first
        w, h = W // 2, H // 2
        self.w, self.h = w, h
        L = Canvas(w, h)
        # left: a modern stadium at night, floodlights; right: the travertine of an arch
        S = sky("night", w // 2, h, horizon=120, sun=None)
        L.paste(S)
        rng = np.random.default_rng(4)
        for _ in range(30):
            L.px(int(rng.integers(0, w // 2)), int(rng.integers(0, 60)), "m4")
        bowl = poly_mask(w, h, [(0, 100), (12, 76), (108, 76), (120, 100), (120, h), (0, h)])
        L.fill(bowl, "q2")
        for y in range(80, 100, 4):
            L.hline(10, 110, y, "q3")
        for x in (14, 106):                                     # floodlight masts
            L.vline(x, 34, 76, "m1")
            L.rect(x - 5, 28, x + 6, 34, "m4")
            L.hline(x - 5, x + 5, 28, "n4")
        L.rect(w // 2, 0, w, h, "l4")
        for y in range(0, h, 12):
            L.hline(w // 2, w - 1, y, "l3")
            off = 0 if (y // 12) % 2 else 14
            for x in range(w // 2 + off, w, 28):
                L.vline(x, y, y + 11, "l3")
        arch_void(L, 180, 60, 50, h, "l1")
        ptext(L, 180, 33, "XXIII", "l1", "l5", "m")
        L.vline(w // 2, 0, h - 1, "o")
        self.L = L

    def draw(self, t):
        F = self.L.copy()
        lit = {i for tt, i in self.steps if t >= tt}
        bob = int(round(math.sin(t * 2)))
        paper_ticket(F, 14, 46 + bob, 92, 44, ["GATE 23", "BLOCK 4", "ROW 9"], lit)
        tablet(F, 140, 46 - bob, 80, 44, ["GATE XXIII", "STAIR IV", "ROW IX"], lit)
        label(F, 60, 108, "TODAY", "n4", 1)
        label(F, 180, 108, "AD 80", "n4", 1)
        if t > self.t_first:
            label(F, self.w // 2, 6, "THE ROMANS GOT", "y3", 2, n=typed_n(t, self.t_first, 16))
            label(F, self.w // 2, 22, "THERE FIRST", "y3", 2, n=max(0, typed_n(t, self.t_first, 16) - 14))
        return up(F.a, 2)


@register("takeaway")
class Takeaway(PxSet):
    def build(self):
        t1 = self.w(1, "and", lead=0.3)
        today = TodayView(t1 + 0.6, t_text=0.2)
        steps = [(self.w(1, "gate") - t1, 0), (self.w(1, "stairway") - t1, 1), (self.w(1, "row") - t1, 2)]
        comp = CompareView(self.dur - t1, steps, t_first=self.w(1, "romans", lead=0.4) - t1)
        self.shots = [
            Shot(0.0, today.draw, focus=lambda t: 240.0),
            Shot(t1, lambda t: comp.draw(t - t1), focus=lambda t: 240.0),
        ]


@register("end")
class EndRoman(common.EndCard):
    """The end card: the Colosseum by moonlight, with stars."""

    def build(self):
        self.P = Panorama(kind="night", seed=41, people=False, holes=True, ruin=18, sun=None)
        P = self.P
        shift(P.amph.a, P.amph.m, -1)               # floodlit, but night
        shift(P.ground.a, P.ground.m, -2)
        shift(P.back.a, P.back.m, -1)
        self.shots = [Shot(0.0, self.draw)]

    def draw(self, t):
        bg = self.P.sky.copy()
        moon(bg, 400, 50, 12)
        stars(bg, np.random.default_rng(9), 90, t, y1=120)
        F = self.P.draw(t, 80, F=bg, drift=False)
        F.darken(np.arange(H)[:, None].repeat(W, 1) > 220, 1)
        return F.a
