"""How the pyramids were built, in the hand-made pixel-art look (v3).

Every shot draws a native 480x270 frame from one palette (see pxkit). The camera never zooms:
moves are whole-pixel pans of layers, each layer at its own integer parallax offset. Sprites step
at about 8 frames a second; haulers step with the distance they have pulled.

Each scene is a Set made of Views. A View builds its layers once and draws a frame for a time t;
the closing montage reuses the views of the earlier scenes.
"""
from __future__ import annotations

import math

import numpy as np

from .. import pixelfont as pf
from . import common  # noqa: F401  (imported first so the end card below replaces the generic one)
from . import pxsprites as S
from .engine import Shot, register
from .pxscene import (FPS, SPF, Heave, PxSet, blit_mask, frame_of, light_pool, mask_rect, outline_of, ptext,  # noqa: F401
                      text_mask, text_w, typed_n)
from .pxkit import (C, H, W, Canvas, Clouds, birds, block_sprite, cast_shadow, checker, clamp01, dune_shade, ease,
                    ease_out, far_palms, far_pyramid, flame, glints, grid, micro, moon, palm_near, plateau,
                    poly_mask, puff, pyramid_core, pyramid_smooth, recolor, river, rocks, rope, sand, shadow_box,
                    shift, sky, sledge, smoke, stars, sun_disc)

def sprite_rgba(spr, flip=False):
    return spr.flipped if flip else spr.a


PAINT = {"k1": "e0", "k2": "e1", "k3": "e2", "k4": "e2", "k5": "e3", "k0": "e0",
         "n0": "n2", "n1": "n2", "n2": "n3", "n3": "n3", "n4": "n3", "h1": "h0"}


def painted(spr):
    """A figure recoloured in the flat tones of a tomb painting."""
    return recolor(spr, PAINT)


def team_dust(F, heave, t, x_of, k_count, gy, cam=0):
    for k in range(k_count):
        for back in range(1, 4):
            te = t - back * 0.1
            if te < 1 / FPS:
                continue
            a = int(heave(te) / 3.2 + k * 1.3) % 2
            b = int(heave(te - 1 / FPS) / 3.2 + k * 1.3) % 2
            if a == 0 and b == 1:
                age = t - te
                fx = x_of(k, te) - cam
                for j in range(3):
                    F.px(fx - j * 2 - int(age * 14), gy - 1 - j % 2 - int(age * 8), "d6" if age < 0.15 else "d5")


# ====================================================================== the sunset haul (approved test)
HOR, GY = 186, 236
SUN = (380, 124)
BASE, PCX, HALF, CH, NC = 194, 400, 112, 3, 22
RAMP0, RAMP1 = 270, 338
RTOP = BASE - 40
TOP = BASE - NC * CH
CLOUDS = [(14, 56, [(22, 50, -9, 4), (10, 72, -6, 5), (0, 104, -2, 6), (24, 130, 3, 6), (60, 112, 8, 4)], False),
          (150, 34, [(10, 34, -5, 4), (0, 56, -2, 5), (16, 72, 2, 4)], False),
          (226, 78, [(30, 64, -10, 4), (18, 90, -6, 5), (0, 126, -2, 6), (34, 168, 3, 6), (80, 140, 8, 4)], False),
          (300, 136, [(0, 70, 0, 4), (20, 130, 3, 4), (30, 60, -3, 4)], True),
          (-20, 120, [(0, 58, 0, 4), (16, 94, 3, 4)], True),
          (392, 46, [(14, 50, -6, 4), (0, 74, -2, 5), (30, 90, 3, 4)], False),
          (168, 150, [(0, 60, 0, 3), (12, 96, 2, 4)], True),
          (520, 100, [(0, 60, 0, 4), (10, 90, 3, 4)], False),
          (700, 60, [(0, 80, 0, 5), (20, 110, 4, 4)], False)]
FLOCK = ((60, 100, 9), (70, 104, 9), (80, 97, 9), (-40, 62, 7), (-32, 66, 7))


def rampy(x):
    return int(BASE - (x - RAMP0) * (BASE - RTOP) / (RAMP1 - RAMP0))


def far_land(w, kind="sunset", seed=7, palms=True):
    rng = np.random.default_rng(seed)
    L = Canvas(w)
    body, rim, water, leaf, trunk = {"sunset": ("s3", "s5", "b2", "g1", "w0"),
                                     "day": ("t4", "t5", "b3", "v2", "w1"),
                                     "dusk": ("s2", "s4", "b1", "g0", "w0"),
                                     "night": ("q2", "q3", "b0", "g0", "o")}[kind]
    plateau(L, HOR, 24, body, rim, seed=seed % 5, bumps=((120, 200, 6), (560, 640, 5)))
    L.rect(0, HOR - 4, w, HOR, water)
    L.hline(0, w - 1, HOR - 5, leaf)
    if palms:
        xs = list(range(8, w, 1))
        pick, x = [], 8
        while x < w - 12:
            pick.append(x)
            x += int(rng.integers(8, 40))
        far_palms(L, pick, HOR - 4, leaf, trunk, rng)
        for px0 in pick:
            L.hline(px0 - 2, px0 + 12, HOR - 4, leaf)
    return L


def build_site_pyramid(w=W + 120, courses=NC):
    L = Canvas(w)
    top = pyramid_core(L, PCX, BASE, HALF, courses, CH, ridge_dx=18)
    for bx in (346, 360, 408, 436):
        L.rect(bx, top - 4, bx + 9, top, "l4")
        L.hline(bx, bx + 8, top - 4, "l6")
        L.px(bx, top - 3, "l2")
    for x in range(RAMP0, RAMP1 + 1):
        ytop = rampy(x)
        for y in range(ytop, BASE + 1):
            if y == ytop:
                c = "d4"
            elif y == ytop + 1:
                c = "d3"
            else:
                c = "d1" if (y % 4 == 0 or (x + (y // 4) * 3) % 8 == 0) else "d2"
            L.px(x, y, c)
    L.vline(RAMP1 + 1, RTOP, BASE, "d0")
    return L


def haul_ground(w, seed=7):
    L = sand(w, H, HOR, np.random.default_rng(seed), "d", track=(229, 237))
    dune_shade(L, ((60, 262, 90, 10), (300, 256, 120, 8), (520, 262, 100, 9), (440, 214, 60, 5),
                   (150, 214, 70, 4), (820, 258, 110, 9)))
    for bx, by in ((6, 197), (20, 197), (13, 191)):
        L.rect(bx, by - 6, bx + 13, by, "l4")
        L.hline(bx, bx + 12, by - 6, "l6")
        L.rect(bx, by - 5, bx + 1, by, "l2")
    return L


class HaulView:
    """The hero shot: a team of five drags a block on a sledge while a man pours water ahead of it."""

    def __init__(self, secs, pour_t=0.0, cam_frac=0.9, team=(148, 172, 196, 220, 244), bx0=56, seed=7,
                 overseer=True):
        self.secs = secs
        self.pour_t = pour_t
        slow = (lambda tt: np.where(tt < pour_t, 0.55, 1.0)) if pour_t > 0 else None
        self.heave = Heave(secs + 1, factor=slow)
        self.cam_end = int(self.heave(secs) * cam_frac)
        self.team = list(team)
        self.bx0 = bx0
        self.overseer = overseer
        self.over_x = team[-1] + int(self.heave(secs)) + 56
        self.sky = sky("sunset", sun=SUN)
        self.clouds = Clouds(CLOUDS, w=W * 2)
        self.far = far_land(W + 60 + self.cam_end // 4, "sunset", seed)
        self.pyr = build_site_pyramid(W + 120 + self.cam_end // 2)
        self.ground = haul_ground(W + self.cam_end + 60, seed)
        fore = Canvas(W + 80 + int(self.cam_end * 1.3))
        rocks(fore, [(-4, 256), (14, 262), (428, 258), (452, 254), (466, 262), (520, 256), (540, 262),
                     (620, 258), (700, 262)])
        self.fore = fore
        self.block = block_sprite(50, 32, 7)
        self.front_at_pour = bx0 + 66 + int(self.heave(pour_t)) if pour_t > 0 else -999

    def cam(self, t):
        return round(self.cam_end * ease(t / self.secs))

    def focus(self, t):
        return float(self.bx0 + self.heave(t) - self.cam(t) + 90)

    def draw(self, t):
        c = self.cam(t)
        F = self.sky.copy()
        self.clouds.draw(F, int(t * 0.8) + int(c * 0.05))
        birds(F, t, FLOCK)
        F.paste(self.far, int(c * 0.2))
        po = int(c * 0.45)
        F.paste(self.pyr, po)
        step = int(t * 2)
        for k in range(4):
            x = 300 + k * 5 + step // 2
            micro(F, x - po, rampy(x + 1), (step + k) % 2)
        bxr = 290 + step // 2
        F.rect(bxr - po, rampy(bxr + 2) - 3, bxr + 5 - po, rampy(bxr + 2), "l5")
        F.hline(bxr + 5 - po, bxr + 10 - po, rampy(bxr + 7) - 2, "r1")
        for i, x in enumerate((352, 360, 379, 412, 420, 438)):
            micro(F, x + ((int(t * 1.5) + i) % 4 == 0) - po, TOP, (int(t * 3) + i) % 2)
        F.paste(self.ground, c)
        for i, (x0, sp) in enumerate(((150, -4.0), (162, -4.0), (60, 3.0), (250, -3.5))):
            x = int(x0 + sp * t) - po
            micro(F, x, HOR + 4, (int(t * 4) + i) % 2)
            F.rect(x, HOR - 4, x + 3, HOR - 2, "r1")
        self.draw_team(F, t, c)
        F.paste(self.fore, int(c * 1.3))
        return F.a

    def draw_team(self, F, t, c):
        hv = self.heave
        d = int(hv(t))
        pulse = hv.pulse(t)
        sx0 = self.bx0 + d - c
        pouring = t >= self.pour_t
        # damp sand: everything passed since the pour began, plus the patch being wetted ahead
        if pouring:
            wx0 = max(0, self.front_at_pour - 60 - c) if self.pour_t > 0 else 0
            wx1 = min(W, sx0 + 84)
            if wx1 > wx0:
                ys, xs = np.mgrid[GY - 3:GY + 3, wx0:wx1]
                k = np.where(xs < sx0 + 50, -1, -2)
                on = ((xs + ys) % 2 == 0) | (xs < sx0 + 78)
                sub = np.zeros((F.h, F.w), np.int32)
                sub[GY - 3:GY + 3, wx0:wx1] = np.where(on, k, 0)
                shift(F.a, sub != 0, sub)
                for x in range(sx0 + 51, min(W, sx0 + 84)):
                    if (x + int(t * 4)) % 7 == 0:
                        F.px(x, GY - 1, "b3")
        else:
            # dry sand piles up in front of the runner
            bh = min(4, 1 + int(t * 0.8))
            fx = sx0 + 66
            for y in range(bh):
                F.hline(fx - y, fx + 2 * (bh - y) + 2, GY - 1 - y, "d5" if y < bh - 1 else "d6")
            F.px(fx + 2 * bh + 3, GY - 1, "d4")
        shadow_box(F, sx0 - 4, GY - 32 - 7 - 5, sx0 + 50 + 12, GY)
        SY = sledge(F, sx0, GY, 50)
        F.sprite(self.block, sx0, SY - 32 - 7 + 1)
        # the pourer: holds the jar, tips it on the word, then keeps it rocking gently
        if not pouring:
            tilt = 1.0 if t > self.pour_t - 0.35 else 0.0
        else:
            tilt = 2.0 if frame_of(t, 6, 4) else 1.9
        pr = S.sprite("pour", tilt)
        PX, PY = sx0 + 28, SY - 32 - 7 + 3
        py0 = PY - pr.h + 1
        F.sprite(pr, PX, py0)
        if pouring:
            a = 0.6 + tilt * 1.2
            spx, spy = PX + 18 + 7 * math.sin(a), py0 + 14 - 7 * math.cos(a) + 1
            from .pxkit import water_stream
            water_stream(F, spx, spy, sx0 + 64, GY - 2, t, seed=int(t * 30))
        # haulers
        pts = [(sx0 + 65, SY - 5)]
        figs = []
        for k, x0 in enumerate(self.team):
            ph = int(hv(t) / 3.2 + k * 1.3) % 4
            a = S.sprite("haul", ph)
            x = x0 + d - c - 11
            y = GY - a.h + 1
            cast_shadow(F, a, x, y, GY)
            figs.append((a, x, y))
            pts.append((x + 22, y + 13))
        rope(F, pts, sag=0.5 + 1.8 * (1 - pulse))
        for a, x, y in figs:
            F.sprite(a, x, y)
        team_dust(F, hv, t, lambda k, te: self.team[k] + int(hv(te)) - 10, len(self.team), GY, c)
        if self.overseer:
            a = S.sprite("clap", 0 if pulse > 0.5 else 1)
            ox = self.over_x - c - (a.w - 8)
            cast_shadow(F, a, ox, GY - a.h + 1, GY, flip=True)
            F.sprite(a, ox, GY - a.h + 1, flip=True)


# ---------------------------------------------------------------- dry vs wet, in close-up
class DryWetView:
    """Two lanes, cut away: on dry sand the runner digs in and shoves a heap; on damp sand it glides."""

    LANES = ((0, 134, "DRY"), (136, 270, "WET"))

    def __init__(self, secs):
        self.secs = secs
        self.sky = sky("sunset", sun=None, h=140, horizon=110)
        plateau(self.sky, 92, 22, "s3", "s4", seed=2, bumps=((300, 380, 8),))
        far_pyramid(self.sky, 380, 92, 40, 36, "s4", "s3")
        rng = np.random.default_rng(4)
        self.tex = {}
        for wet in (False, True):
            w = W + 400
            L = Canvas(w, 80)
            v = np.clip(np.arange(80) / 70, 0, 1)[:, None] * np.ones((1, w))
            names = ["d5", "d4", "d3", "d2"] if not wet else ["d3", "d2", "d1", "d1"]
            from .pxkit import banded
            L.a[:] = banded(v, names, 0.45, 0.55)
            L.m[:] = True
            for _ in range(900):
                x, y = int(rng.integers(0, w)), int(rng.integers(1, 80))
                L.px(x, y, ("d6" if y < 20 else "d4") if not wet else ("d4" if y < 10 else "d2"))
                if rng.random() < 0.3:
                    L.px(x + 1, y, "d1" if wet else "d3")
            L.hline(0, w - 1, 0, "d7" if not wet else "d4")
            if wet:
                for _ in range(60):
                    x = int(rng.integers(0, w))
                    L.hline(x, x + int(rng.integers(1, 4)), 0, "b4")
            self.tex[wet] = L
        self.block = block_sprite(170, 70, 8, ropes=True, seed=8, marks=40)

    def draw(self, t):
        F = Canvas(W, H, fill="o")
        for i, (y0, y1, name) in enumerate(self.LANES):
            wet = name == "WET"
            lane = self.sky.copy()
            gy = y1 - y0 - 44
            # how far the ground has scrolled past (camera rides with the sledge)
            if wet:
                dist = t * 22
                sink, jit = 0, 0
            else:
                dist = t * 7 + 2 * math.sin(t * 9) * 0.5
                sink, jit = 5, (1 if frame_of(t, 4, 12) == 0 else 0)
            off = int(dist)
            lane.paste(self.tex[wet], off, -gy)
            # the rut behind the runner (dry only)
            rx0, rx1 = 110, 330
            if not wet:
                for x in range(0, rx0):
                    for y in range(gy, gy + sink):
                        lane.px(x, y, "d2" if y < gy + sink - 1 else "d1")
            # sledge: runner, crossbars, the block's lower part
            ry = gy - 12 + sink + jit
            lane.sprite(self.block, rx0 + 20, ry - self.block.h + 1)
            lane.rect(rx0, ry, rx1, ry + 12, "w2")
            lane.hline(rx0, rx1 - 1, ry, "w4")
            lane.hline(rx0, rx1 - 1, ry + 1, "w3")
            lane.hline(rx0, rx1 - 1, ry + 11, "w1")
            for x in range(rx0 + 8, rx1, 34):
                lane.vline(x, ry + 3, ry + 9, "w1")
            for k in range(12):
                lane.rect(rx1 + k, ry - k // 2, rx1 + k + 1, ry + 12 - k, "w2")
                lane.px(rx1 + k, ry - k // 2, "w4")
            lane.hline(rx1 + 12, rx1 + 60, ry + 2, "r1")
            lane.hline(rx1 + 12, rx1 + 60, ry + 3, "r0")
            rope(lane, [(rx1 + 60, ry + 2), (W + 4, ry - 6)], sag=0.3 if wet else 0.0)
            if not wet:
                # the runner is buried a few pixels; a heap builds in front of it and slumps forward
                tex = self.tex[wet]
                for x in range(rx0, rx1 + 13):
                    sx = x + off
                    if 0 <= sx < tex.w:
                        lane.a[gy:gy + sink, x] = tex.a[0:sink, sx]
                lane.hline(rx0, rx1 + 12, gy, "d6")
                u = (t * 0.45) % 1.0
                hh = 10 + int(12 * u)
                fx = rx1 + 8
                for y in range(hh):
                    yy = gy + 1 - y
                    ext = int((hh - y) * 1.5)
                    lane.hline(fx - 2, fx + ext, yy, "d5" if y < hh - 3 else "d6")
                    lane.px(fx + ext + 1, yy, "d3")
                    lane.px(fx + ext, yy, "d4")
                lane.hline(fx - 2, fx + 1, gy + 1 - hh, "d7")
                lane.hline(fx - 1, fx + 2, gy - hh, "d3")
                rng = np.random.default_rng(int(t * 12))
                for _ in range(7):
                    gx = fx + int(rng.integers(0, hh * 2 + 4))
                    gyy = gy - int(rng.integers(0, hh))
                    lane.px(gx, gyy, "d7")
                    lane.px(gx + 1, gyy + 1, "d3")
                if frame_of(t, 2, 10):
                    lane.px(rx1 + 70, ry, "r2")
                    lane.px(rx1 + 90, ry - 1, "r2")
            else:
                # water poured from above the front of the runner, a sheen along the damp surface
                wx = rx1 + 26
                for y in range(0, gy):
                    lane.px(wx + (1 if (y // 7) % 2 else 0), y, "b4" if (y + int(t * 30)) % 4 else "b5")
                rng = np.random.default_rng(int(t * 20))
                for _ in range(5):
                    lane.px(wx + int(rng.integers(-6, 7)), gy - 1 - int(rng.integers(0, 3)), "b5")
                for k in range(3):
                    x = (rx1 + 14 + int(t * 40) + k * 23) % 60 + rx1 + 12
                    lane.px(x, gy - 1, "b5")
                    lane.px(x + 1, gy - 1, "b4")
                lane.hline(rx0, rx1, gy, "b3")
            ptext(lane, 10, 10, name, "n4" if not wet else "b5", "o", outline=True, k=2)
            F.a[y0:y1] = lane.a[:y1 - y0]
        F.hline(0, W - 1, 134, "p2")
        F.hline(0, W - 1, 135, "o")
        return F.a


# ---------------------------------------------------------------- the 2014 lab test
class LabView:
    """A model sledge pulled across a tray of sand by a winch; a gauge shows the pull halve once the
    sand is wetted."""

    def __init__(self, secs, t_water, t_half):
        self.secs, self.tw, self.th = secs, t_water, t_half
        L = Canvas(W, H, fill="c3")
        from .pxkit import banded
        v = np.clip(np.arange(H) / 190, 0, 1)[:, None] * np.ones((1, W))
        L.a[:] = banded(v, ["c4", "c3", "c2"], 0.45, 0.55)
        # wall panels and a shelf with glassware
        for x in range(0, W, 96):
            L.vline(x, 0, 160, "c2")
            L.vline(x + 1, 0, 160, "c5")
        L.rect(30, 70, 200, 74, "w3")
        L.hline(30, 199, 70, "w4")
        L.rect(30, 74, 200, 76, "w1")
        for bx, bh, c in ((44, 18, "b3"), (64, 12, "v3"), (84, 22, "b4"), (118, 14, "f2"), (150, 20, "b3")):
            L.rect(bx, 70 - bh, bx + 10, 70, "m4")
            L.rect(bx + 1, 70 - bh // 2, bx + 9, 70, c)
            L.vline(bx, 70 - bh, 69, "m2")
            L.hline(bx - 1, bx + 10, 70 - bh, "m3")
        # a chalk diagram of the sledge on a board
        L.rect(250, 26, 420, 120, "w1")
        L.rect(254, 30, 416, 116, "g1")
        for x in range(270, 400):
            L.px(x, 96, "n2" if x % 3 else "g2")
        L.rect(300, 80, 340, 96, "n2")
        L.rect(302, 82, 338, 94, "g1")
        L.line(340, 88, 395, 88, "n2")
        L.line(390, 85, 395, 88, "n2")
        L.line(390, 91, 395, 88, "n2")
        ptext(L, 270, 40, "F = ?", "n3", None)
        # table
        L.rect(0, 196, W, 204, "w3")
        L.hline(0, W - 1, 196, "w4")
        L.rect(0, 204, W, H, "w1")
        for x in (30, 440):
            L.rect(x, 204, x + 12, H, "w2")
        # tray
        L.rect(30, 176, 372, 196, "m2")
        L.hline(30, 371, 176, "m4")
        L.rect(34, 180, 368, 194, "d5")
        L.hline(34, 367, 180, "d6")
        rng = np.random.default_rng(2)
        for _ in range(200):
            L.px(int(rng.integers(34, 368)), int(rng.integers(181, 194)), "d4" if rng.random() < 0.6 else "d7")
        # winch
        L.rect(400, 150, 452, 196, "m1")
        L.hline(400, 451, 150, "m3")
        L.vline(451, 150, 195, "m0")
        L.rect(406, 156, 446, 166, "m0")
        self.base = L
        self.wet_x0 = None

    def sx(self, t):
        return 60 + t * 5.2

    def draw(self, t):
        F = self.base.copy()
        sx = int(self.sx(t))
        wet_x0 = int(self.sx(self.tw - 0.2)) + 42
        # wetting: spreads from where the water lands
        if t > self.tw:
            spread = int(min(1.0, (t - self.tw) / 1.4) * 260)
            m = mask_rect(F.h, F.w, max(wet_x0, 200 - spread), 180, min(368, 200 + spread), 194)
            F.darken(m, 2)
            glints(F, t, 180, 181, max(wet_x0, 200 - spread), min(368, 200 + spread), seed=3, c="b4", density=0.08)
        # beaker pouring water
        if self.tw - 1.0 < t < self.tw + 2.0:
            u = clamp01((t - (self.tw - 1.0)) / 0.6) - clamp01((t - (self.tw + 1.4)) / 0.6)
            bx, by = 196, int(120 + 20 * (1 - u))
            tilt = u > 0.95
            g = ["oooooo", "om44mo", "om44mo", "obb3bo", "ob33bo", "ob33bo", "oooooo"] if not tilt else \
                ["ooooooo.", "om44mmoo", "o4bbbbbo", "oooobbbo", "...ooooo"]
            F.sprite(grid(g, m="m3", **{"4": "m4", "b": "b3", "3": "b4"}), bx, by)
            if tilt and t > self.tw:
                for y in range(by + 4, 180):
                    F.px(bx + 8 + (y // 3) % 2 * 0, y, "b4" if y % 3 else "b5")
                for k in range(4):
                    F.px(bx + 6 + ((k * 5 + int(t * 20)) % 7), 179 - k % 2, "b5")
        # sledge model + weight
        F.rect(sx, 174, sx + 40, 180, "w2")
        F.hline(sx, sx + 39, 174, "w4")
        for k in range(4):
            F.px(sx + 40 + k, 177 - k, "w3")
        F.rect(sx + 8, 156, sx + 32, 174, "m2")
        F.hline(sx + 8, sx + 31, 156, "m4")
        F.vline(sx + 31, 157, 173, "m3")
        ptext(F, sx + 14, 162, "5", "m4", "m1")
        # string to the gauge
        gx = 380
        F.hline(sx + 44, gx - 30, 172, "n3")
        # force
        if t < self.tw + 0.5 or sx + 40 < wet_x0:
            base = 0.88
            ent = None
        else:
            base = None
        ent_t = self.tw + 0.6
        u = clamp01((t - ent_t) / max(0.5, self.th - ent_t))
        force = 0.88 + (0.45 - 0.88) * ease(u)
        stick = 0.06 * ((t * 1.7) % 1.0) * (1 - u) + 0.015 * math.sin(t * 23)
        f = force + stick
        # spring gauge: the spring stretches with the pull
        stretch = int(10 + 24 * f)
        x_hook = gx - 30
        F.rect(x_hook, 166, x_hook + 4, 178, "m3")
        for k in range(stretch):
            F.px(x_hook + 4 + k, 168 + (2 if (k // 2) % 2 else 0), "m4")
            F.px(x_hook + 4 + k, 172 - (2 if (k // 2) % 2 else 0), "m2")
        F.rect(x_hook + 4 + stretch, 164, 400, 180, "m3")
        F.hline(x_hook + 4 + stretch, 399, 164, "m5")
        F.hline(x_hook + 4 + stretch, 399, 179, "m1")
        # winch wheel spins
        cxw, cyw = 426, 174
        a0 = t * 4
        F.fill(np.hypot(*np.ogrid[-cyw:F.h - cyw, -cxw:F.w - cxw]) <= 13, "m2")
        F.fill(np.hypot(*np.ogrid[-cyw:F.h - cyw, -cxw:F.w - cxw]) <= 10, "m1")
        for k in range(4):
            a = a0 + k * math.pi / 2
            F.line(cxw, cyw, cxw + 10 * math.cos(a), cyw + 10 * math.sin(a), "m4")
        F.px(cxw, cyw, "m5")
        flick = frame_of(t, 2, 6)
        F.px(410, 160, "z3" if flick else "z1")
        F.px(414, 160, "v4")
        # the pull meter
        mx0, my0 = 300, 18
        F.rect(mx0, my0, mx0 + 160, my0 + 44, "o")
        F.rect(mx0 + 2, my0 + 2, mx0 + 158, my0 + 42, "m1")
        ptext(F, mx0 + 8, my0 + 6, "PULL", "m4", None)
        nseg = 20
        lit = int(round(f * nseg))
        for i in range(nseg):
            x = mx0 + 8 + i * 7
            col = ("v4" if i < 8 else "y2" if i < 14 else "z3") if i < lit else "m0"
            F.rect(x, my0 + 20, x + 5, my0 + 34, col)
            if i < lit:
                F.hline(x, x + 4, my0 + 20, {"v4": "v5", "y2": "y3", "z3": "z4"}[col])
        if u > 0.05:
            # where the dry pull was, so the drop to half reads at a glance
            x = mx0 + 8 + int(round(0.9 * nseg)) * 7 - 2
            for y in range(my0 + 16, my0 + 38, 2):
                F.px(x, y, "n4")
        return F.a


# ---------------------------------------------------------------- the tomb painting
class TombView:
    """The wall painting from the tomb of Djehutihotep, seen by torchlight: a colossal statue on a
    sledge, a man pouring water in front of the runner, and rows of men hauling on ropes."""

    def __init__(self, secs, t_pan0, t_pan1):
        self.secs, self.t0, self.t1 = secs, t_pan0, t_pan1
        w = 820
        L = Canvas(w, H, fill="p3")
        rng = np.random.default_rng(11)
        # aged plaster: blotches in the next tones, edges dithered
        for _ in range(70):
            cx, cy = int(rng.integers(0, w)), int(rng.integers(0, H))
            rx, ry = int(rng.integers(8, 40)), int(rng.integers(4, 16))
            ys, xs = np.ogrid[0:H, 0:w]
            e = ((xs - cx) / rx) ** 2 + ((ys - cy) / ry) ** 2
            m = (e <= 1) & ((e < 0.7) | checker(H, w))
            shift(L.a, m, -1 if rng.random() < 0.7 else 1)
        # border bands
        for y0, cs in ((0, ("e1", "p4", "b2", "p4", "e1")), (238, ("e1", "p4", "b2", "p4", "e1"))):
            for i, c in enumerate(cs):
                L.rect(0, y0 + i * 3, w, y0 + i * 3 + 3, c)
        for x in range(0, w, 12):
            L.rect(x, 6, x + 6, 9, "y2")
            L.rect(x + 6, 244, x + 12, 247, "y2")
        # register lines for the hauling teams
        regs = (34, 86, 138, 190)
        for ry in regs:
            L.hline(300, w - 1, ry + 46, "e1")
        # the colossus on its sledge
        self.paint_statue(L, 40, 222)
        # pourer on the front of the sledge, and the man on the knee clapping time
        pour = painted(S.sprite("pour", 2.0))
        L.sprite(pour, 224, 222 - 8 - pour.h + 1)
        for y in range(202, 216):
            L.px(244 + (y - 202) // 5, y, "b3")
            L.px(245 + (y - 202) // 5, y, "b4")
        clap = painted(S.sprite("clap", 1))
        L.sprite(clap, 168, 96 - clap.h + 1)
        # haulers, four registers, ropes to the sledge
        haul = [painted(S.sprite("haul", k)) for k in range(4)]
        for ri, ry in enumerate(regs):
            xs = [312 + i * 31 + (ri % 2) * 10 for i in range(15)]
            gy = ry + 45
            rope_pts = [(250, 212 - ri * 2)] + [(x + 22, gy - 41 + 14) for x in xs]
            for (x0, y0), (x1, y1) in zip(rope_pts, rope_pts[1:]):
                L.line(x0, y0, x1, y1, "e0")
            for i, x in enumerate(xs):
                L.sprite(haul[(i + ri) % 4], x, gy - 41 + 1)
        # columns of signs above the scene
        glyphs = [["o.o", "ooo", "o.o"], [".o.", "ooo", ".o."], ["oo.", "o.o", "oo."], ["ooo", "...", "ooo"],
                  [".oo", "o..", ".oo"], ["o..", "ooo", "..o"]]
        for x in range(20, 290, 9):
            for y in range(16, 30, 5):
                g = glyphs[int(rng.integers(0, len(glyphs)))]
                c = ("b1", "e0", "o")[int(rng.integers(0, 3))]
                for yy, r in enumerate(g):
                    for xx, ch in enumerate(r):
                        if ch == "o":
                            L.px(x + xx, y + yy, c)
        # flaking: little chips where the plaster has fallen away
        for _ in range(120):
            x, y = int(rng.integers(0, w)), int(rng.integers(12, 236))
            L.rect(x, y, x + int(rng.integers(1, 4)), y + int(rng.integers(1, 3)), "p1")
        self.wall = L
        self.pan0, self.pan1 = 330, 0

    @staticmethod
    def paint_statue(L, x0, gy):
        def part(pts, c="c4"):
            m = poly_mask(L.w, L.h, pts)
            L.fill(outline_of(m), "o")
            L.fill(m, c)
            return m
        # sledge
        L.rect(x0 - 6, gy - 8, x0 + 196, gy, "w2")
        L.hline(x0 - 6, x0 + 195, gy - 8, "w4")
        L.hline(x0 - 6, x0 + 195, gy - 1, "w0")
        for k in range(10):
            L.rect(x0 + 196 + k, gy - 8 - k, x0 + 197 + k, gy - 2 - k // 2, "w2")
        # throne block
        part([(x0, gy - 8), (x0, gy - 120), (x0 + 60, gy - 120), (x0 + 60, gy - 8)], "c3")
        L.rect(x0 + 8, gy - 110, x0 + 52, gy - 16, "c2")
        # legs and feet
        part([(x0 + 60, gy - 70), (x0 + 150, gy - 70), (x0 + 150, gy - 58), (x0 + 60, gy - 56)], "c4")
        part([(x0 + 130, gy - 70), (x0 + 150, gy - 70), (x0 + 152, gy - 14), (x0 + 128, gy - 14)], "c4")
        part([(x0 + 126, gy - 14), (x0 + 166, gy - 14), (x0 + 166, gy - 8), (x0 + 126, gy - 8)], "c5")
        # body
        part([(x0 + 56, gy - 70), (x0 + 50, gy - 150), (x0 + 62, gy - 160), (x0 + 108, gy - 160),
              (x0 + 108, gy - 120), (x0 + 96, gy - 70)], "c4")
        # arm resting on the knee
        part([(x0 + 92, gy - 150), (x0 + 104, gy - 150), (x0 + 112, gy - 104), (x0 + 142, gy - 78),
              (x0 + 138, gy - 70), (x0 + 100, gy - 92)], "c5")
        # head with headcloth and beard
        part([(x0 + 64, gy - 160), (x0 + 60, gy - 196), (x0 + 74, gy - 206), (x0 + 100, gy - 206),
              (x0 + 110, gy - 190), (x0 + 112, gy - 160)], "y2")
        for y in range(gy - 200, gy - 160, 4):
            L.hline(x0 + 64, x0 + 108, y, "b2")
        part([(x0 + 86, gy - 194), (x0 + 108, gy - 194), (x0 + 112, gy - 172), (x0 + 104, gy - 166),
              (x0 + 88, gy - 168)], "c5")
        L.rect(x0 + 100, gy - 186, x0 + 106, gy - 184, "o")
        part([(x0 + 98, gy - 166), (x0 + 104, gy - 166), (x0 + 104, gy - 152), (x0 + 99, gy - 152)], "b1")
        # ropes lashing the statue to the sledge
        for xx in (x0 + 20, x0 + 44, x0 + 140):
            L.rect(xx, gy - 120 if xx < x0 + 60 else gy - 70, xx + 3, gy - 8, "e0")

    def pan(self, t):
        return int(self.pan0 + (self.pan1 - self.pan0) * ease((t - self.t0) / max(0.1, self.t1 - self.t0)))

    def draw(self, t):
        F = Canvas(W, H)
        ox = self.pan(t)
        F.paste(self.wall, ox)
        # torchlight from the bottom right, flickering a pixel or two
        fl = int(2 * math.sin(t * 11) + 1.5 * math.sin(t * 17.3))
        light_pool(F, 330, 230, 250 + fl, steps=2, ring=60, sy=1.1)
        # the torch itself in the foreground
        tx, ty = 430, 208
        for y in range(ty, H):
            F.hline(tx - 1 + (y - ty) // 6, tx + 2 + (y - ty) // 6, y, "w1")
        F.rect(tx - 3, ty - 2, tx + 5, ty + 2, "w0")
        flame(F, tx + 1, ty - 3, t)
        flame(F, tx + 3, ty - 6, t + 0.13)
        rng = np.random.default_rng(int(t * 10))
        for _ in range(3):
            F.px(tx + int(rng.integers(-6, 8)), ty - 12 - int(rng.integers(0, 14)), "f3")
        return F.a


# ====================================================================== scene sets
@register("haul")
class Haul(PxSet):
    def build(self):
        t_damp = self.w(2, "damp", lead=0.3)
        t_lab = self.w(2, "in", lead=0.3)
        t_tomb = self.cue(3) - 0.3
        t_pour = self.w(1, "poured", lead=0.1)
        hv = HaulView(t_damp + 0.6, pour_t=t_pour)
        self.hero = hv
        dw = DryWetView(t_lab - t_damp + 0.6)
        lab = LabView(t_tomb - t_lab + 0.6, self.w(2, "water", lead=0.4) - t_lab, self.w(2, "half") - t_lab)
        tomb = TombView(self.dur - t_tomb, self.w(3, "tomb", lead=0.0) - t_tomb,
                        self.w(3, "pouring", lead=0.2) - t_tomb)
        self.shots = [
            Shot(0.0, hv.draw, focus=hv.focus),
            Shot(t_damp, lambda t: dw.draw(t - t_damp), focus=lambda t: 260.0),
            Shot(t_lab, lambda t: lab.draw(t - t_lab), focus=lambda t: 300.0),
            Shot(t_tomb, lambda t: tomb.draw(t - t_tomb), focus=lambda t: 240.0),
        ]
        tt = t_damp - 0.8
        gx = hv.focus(tt)
        x0 = min(max(0.0, gx - 170), W - 320)
        self.thumb = (tt, (x0, 84.0, x0 + 320, 264.0), 46)


# ====================================================================== views for intro and great
LAND_SHIFT = {"dawn": -1, "day": 0, "sunset": 0, "night": -3}
FAR_KIND = {"dawn": "dusk", "day": "day", "sunset": "sunset", "night": "night"}


def site_life(F, t, po):
    """Small workers on the ramp and the top course of the half-built site pyramid (layer offset po)."""
    step = int(t * 2)
    for k in range(4):
        x = 300 + k * 5 + step // 2
        micro(F, x - po, rampy(x + 1), (step + k) % 2)
    bxr = 290 + step // 2
    F.rect(bxr - po, rampy(bxr + 2) - 3, bxr + 5 - po, rampy(bxr + 2), "l5")
    F.hline(bxr + 5 - po, bxr + 10 - po, rampy(bxr + 7) - 2, "r1")
    for i, x in enumerate((352, 360, 379, 412, 420, 438)):
        micro(F, x + ((int(t * 1.5) + i) % 4 == 0) - po, TOP, (int(t * 3) + i) % 2)


def small_team(F, x, gy, t, n=4, flip=False, stone="l5"):
    """A distant team of small haulers dragging a block; x is the block's left edge."""
    f = frame_of(t, 2, 6)
    F.rect(x, gy - 9, x + 14, gy - 1, stone)
    F.hline(x, x + 13, gy - 9, "l6")
    F.hline(x - 1, x + 16, gy - 1, "w2")
    pts = [(x + 15, gy - 5)]
    for k in range(n):
        hx = x + 22 + k * 11
        F.sprite(S.small(f"haul{(f + k) % 2}"), hx, gy - 14 + 1)
        pts.append((hx + 8, gy - 9))
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        F.hline(min(x0, x1), max(x0, x1), y0, "r1")


class SiteView:
    """The construction site, wide: the half-built pyramid with its ramp, teams on the plain."""

    def __init__(self, secs, kind="dawn", pan=(0, 40), sun=(110, 150)):
        self.secs, self.kind, self.pan = secs, kind, pan
        self.sky = sky(kind if kind != "night" else "night", sun=sun if kind != "night" else None, sun_r=15)
        if kind == "night":
            stars(self.sky, np.random.default_rng(5), 90)
            moon(self.sky, 110, 50, 9)
        self.clouds = Clouds(CLOUDS, w=W * 2)
        self.far = far_land(W + 80, FAR_KIND[kind], 9)
        self.pyr = build_site_pyramid(W + 140)
        self.ground = haul_ground(W + 120, 9)
        fore = Canvas(W + 160)
        palm_near(fore, 24, 274, day=kind == "day")
        palm_near(fore, 500, 280, flip=True, day=kind == "day")
        rocks(fore, [(120, 258), (300, 262), (560, 256)])
        self.fore = fore
        k = LAND_SHIFT[kind]
        for L in (self.far, self.pyr, self.ground, self.fore):
            if k:
                shift(L.a, L.m, k)

    def ox(self, t):
        return self.pan[0] + (self.pan[1] - self.pan[0]) * ease(t / self.secs)

    def draw(self, t):
        c = self.ox(t)
        F = self.sky.copy()
        if self.kind != "night":
            self.clouds.draw(F, int(t * 1.5) + int(c * 0.05))
            birds(F, t, FLOCK)
        F.paste(self.far, int(c * 0.3))
        po = int(c * 0.6)
        F.paste(self.pyr, po)
        site_life(F, t, po)
        F.paste(self.ground, int(c))
        for i, (x0, sp, gy) in enumerate(((-40, 7, 208), (120, 6, 222), (-200, 7, 244))):
            small_team(F, int(x0 + sp * t - c), gy, t + i * 0.3)
        F.paste(self.fore, int(c * 1.4))
        return F.a


class CloseWorkView:
    """Ground level in the morning: a mason cuts a block while a team drags another past behind."""

    def __init__(self, secs, t_rope=1.0):
        self.secs, self.t_rope = secs, t_rope
        self.sky = sky("day", sun=None)
        self.clouds = Clouds(cloud_specs_fixed(3), w=W * 2)
        self.far = far_land(W + 60, "day", 4)
        top = pyramid_core(self.far, 380, 184, 70, 14, 3, ridge_dx=10, lit=("t5", "t6"), sh=("t3", "t4"),
                           joint=("t4", "t2"))
        g = sand(W + 200, H, HOR, np.random.default_rng(5), "t", track=(212, 218))
        self.ground = g
        self.heave = Heave(secs + 1, v=10)
        self.block = block_sprite(64, 40, 8, ropes=False, seed=5)
        self.small_block = block_sprite(40, 24, 6)

    def draw(self, t):
        F = self.sky.copy()
        self.clouds.draw(F, int(t * 2))
        F.paste(self.far, int(t * 2))
        F.paste(self.ground, int(t * 4))
        # team crossing behind, on the track
        d = int(self.heave(t))
        bx = -60 + d
        sy = sledge(F, bx, 218, 40)
        F.sprite(self.small_block, bx, sy - self.small_block.h + 1)
        pts = [(bx + 55, sy - 4)]
        figs = []
        for k in range(3):
            a = S.sprite("haul", int(self.heave(t) / 3.2 + k * 1.3) % 4)
            x = bx + 70 + k * 24
            figs.append((a, x, 218 - a.h + 1))
            pts.append((x + 22, 218 - a.h + 14))
        rope(F, pts, sag=1.0)
        for a, x, y in figs:
            cast_shadow(F, a, x, y, 218, k=-0.5, s=0.15, steps=1)
            F.sprite(a, x, y)
        # mason and his block in the foreground
        gy = 252
        for bx, by in ((380, 244), (424, 244), (402, 220)):
            F.sprite(self.small_block, bx, by - self.small_block.h + 1)
        F.sprite(self.block, 200, gy - self.block.h + 1)
        cast_shadow(F, self.block, 200, gy - self.block.h + 1, gy, k=-0.5, s=0.15, steps=1)
        strike = frame_of(t, 4, 6) == 0
        m = S.sprite("mason", 1 if strike else 0)
        F.sprite(m, 166, gy - m.h + 1)
        if strike:
            for j in range(4):
                F.px(186 + j * 2, gy - 10 - j % 2 * 2, "y3" if j % 2 else "n4")
        # chips that fly off the block face after each blow
        ph = (t * 6 / 4) % 1.0
        for j in range(3):
            F.px(190 - int(ph * 18) - j * 3, gy - 12 - int(ph * 10 * (1 - ph)) - j, "l5")
        # a coil of rope on the ground
        coil = grid(["..oooooo..", ".oryryryo.", "orRooooRyo", "oyo....ory", "orRooooRro", ".oryryryo.",
                     "..oooooo.."])
        F.sprite(coil, 300, gy - 7)
        return F.a


def cloud_specs_fixed(seed):
    from .pxkit import cloud_specs
    return cloud_specs(np.random.default_rng(seed), 6, W * 2, 30, 120)


def day_cycle(t, period):
    """Phase of a fast day: (sky kind, sun or moon position, land shift)."""
    p = (t / period) % 1.0
    if p < 0.7:
        u = p / 0.7
        pos = (30 + 420 * u, 186 - 150 * math.sin(math.pi * u))
        kind = "dawn" if u < 0.12 else ("sunset" if u > 0.85 else "day")
        return kind, pos, {"dawn": -1, "day": 0, "sunset": -1}[kind], p
    u = (p - 0.7) / 0.3
    return "night", (60 + 360 * u, 150 - 100 * math.sin(math.pi * u)), -3, p


class TimelapseView:
    """Days flash past while the pyramid rises course by course, then gets its white casing."""

    CX, BASE, HALF = 240, 206, 132

    def __init__(self, secs, t_done, counter, period=1.1, t_case=None):
        self.secs, self.t_done, self.counter, self.period = secs, t_done, counter, period
        self.t_case = t_case
        self.skies = {k: sky(k, sun=None) for k in ("dawn", "day", "sunset", "night")}
        stars(self.skies["night"], np.random.default_rng(3), 90)
        self.far = far_land(W, "day", 3)
        self.ground = sand(W, H, HOR, np.random.default_rng(8), "d", ripples=200)
        self.total = int(self.HALF / 3.15)
        self.cache = {}
        self.cased = Canvas(W)
        pyramid_smooth(self.cased, self.CX, self.BASE, self.HALF, int(self.total * 3), ridge_dx=20)

    def core(self, n):
        if n not in self.cache:
            L = Canvas(W)
            top = pyramid_core(L, self.CX, self.BASE, self.HALF, n, 3, ridge_dx=20)
            if 0 < n < self.total:
                # a ramp that runs straight toward us down the middle of the face
                cx, b0 = self.CX - 4, self.BASE + 34
                m = poly_mask(W, H, [(cx - 5, top), (cx + 5, top), (cx + 24, b0), (cx - 24, b0)])
                L.fill(m, "d4")
                rows = (np.arange(H)[:, None] % 5 == 0) * np.ones((1, W), bool)
                L.fill(m & rows, "d3")
                L.fill(outline_of(m) & ~poly_mask(W, H, [(cx - 5, top), (cx + 5, top), (cx + 24, b0)]), "d1")
            self.cache[n] = (L, top)
        return self.cache[n]

    def draw(self, t):
        kind, pos, k, p = day_cycle(t, self.period)
        F = self.skies[kind].copy()
        if kind == "night":
            moon(F, pos[0], pos[1], 7)
        else:
            sun_disc(F, pos[0], pos[1], 10, "day" if kind == "day" else "sunset")
        u = clamp01(t / self.t_done)
        n = max(1, int(round(self.total * ease_out(u))))
        L = Canvas(W)
        L.paste(self.far)
        L.paste(self.ground)
        core, top = self.core(n)
        L.paste(core)
        if self.t_case is not None and t > self.t_case:
            v = clamp01((t - self.t_case) / 1.2)
            reveal = int(self.BASE - self.total * 3 + (self.total * 3 + 2) * v)
            m = self.cased.m.copy()
            m[reveal:] = False
            L.a[m] = self.cased.a[m]
        else:
            # workers swarm up the ramp and over the top course
            hw = self.HALF - n * 3.15
            for j in range(8):
                v = ((j / 8) + t * 0.5) % 1.0
                fy = int(self.BASE + 34 + (top - self.BASE - 34) * v)
                micro(L, self.CX - 8 + (j % 3) * 4, fy, (int(t * 8) + j) % 2)
            for j in range(6):
                micro(L, int(self.CX - hw + 6 + j * (2 * hw - 12) / 6), top, (int(t * 8) + j) % 2)
        if k:
            shift(L.a, L.m, k)
        F.paste(L)
        if self.t_case is not None and t > self.t_case + 1.2:
            g = frame_of(t, 4, 8)
            ax, ay = self.CX, self.BASE - self.total * 3
            for dx, dy in ((0, -3), (0, -4), (3, 0), (4, 0), (-3, 0), (-4, 0), (0, 3)):
                if g % 2 == 0 or abs(dx) + abs(dy) < 4:
                    F.px(ax + dx, ay + dy, "y3")
        lab = self.counter(t)
        if lab:
            top_s, big = lab
            ptext(F, W - 12, 12, top_s, "n4", "o", anchor="r", outline=True)
            ptext(F, W - 12, 24, big, "y3", "o", anchor="r", k=2, outline=True)
        return F.a


def case_texture(L, mask, seed=1, top=0):
    """Weathering on the white casing: faint joints and a few worn patches, all as ramp shifts."""
    rng = np.random.default_rng(seed)
    k = np.zeros(mask.shape, np.int32)
    ys = np.nonzero(mask.any(axis=1))[0]
    for y in ys[::6]:
        xs = np.nonzero(mask[y])[0]
        if len(xs) < 4:
            continue
        for x in range(xs[0] + int(rng.integers(0, 12)), xs[-1], int(rng.integers(10, 18))):
            k[y + 1:y + 5, x] = -1
    for _ in range(int(mask.sum() / 900)):
        y, x = int(rng.integers(ys[0], ys[-1] + 1)), int(rng.integers(0, mask.shape[1]))
        rx, ry = int(rng.integers(4, 14)), int(rng.integers(2, 5))
        yy, xx = np.ogrid[0:mask.shape[0], 0:mask.shape[1]]
        e = ((xx - x) / rx) ** 2 + ((yy - y) / ry) ** 2
        k[(e <= 1) & ((e < 0.6) | checker(*mask.shape))] = -1
    k[~mask] = 0
    shift(L.a, k != 0, k)


class CasedView:
    """The finished pyramid in its white casing, from the ground, the camera tilting up its face."""

    HT = 400

    def __init__(self, secs, kind="sunset", tilt=(130, 10), person="stand", measure=False, t_measure=0.0):
        self.secs, self.tilt, self.person, self.measure, self.tm = secs, tilt, person, measure, t_measure
        hb = 372
        L = sky(kind, h=self.HT, horizon=hb, sun=(420, 300) if kind != "day" else (60, 60), sun_r=16)
        self.clouds = Clouds(cloud_specs_fixed(11), w=W * 2, h=self.HT)
        self.sky = L
        land = far_land(W, FAR_KIND[kind], 12, palms=True)
        G = Canvas(W, self.HT)
        G.paste(land, 0, HOR - hb)
        self.apex_y = hb - 262
        pm = pyramid_smooth(G, 230, hb + 4, 206, 266, ridge_dx=40)
        case_texture(G, pm, 3)
        gr = sand(W, self.HT, hb + 2, np.random.default_rng(4), "d", ripples=100)
        G.paste(gr)
        palm_near(G, 470, self.HT - 2, flip=True)
        self.land = G
        self.hb = hb

    def oy(self, t):
        a, b = self.tilt
        return int(round(a + (b - a) * ease(t / self.secs)))

    def draw(self, t):
        oy = self.oy(t)
        F = Canvas(W, H)
        F.paste(self.sky, 0, oy)
        win = np.roll(self.clouds.k, -int(t * 2), axis=1)[oy:oy + H, :W]
        shift(F.a, win != 0, win.astype(np.int32))
        F.paste(self.land, 0, oy)
        gy = self.hb + 12 - oy
        if self.person == "stand":
            a = S.sprite("stand")
            cast_shadow(F, a, 330, gy - a.h + 1, gy)
            F.sprite(a, 330, gy - a.h + 1, flip=True)
        elif self.person == "micro":
            for j, x in enumerate((300, 306)):
                micro(F, x, self.hb + 5 - oy, frame_of(t, 2, 3, j))
                F.px(x - 2, self.hb + 5 - oy, "d2")
                F.px(x - 3, self.hb + 5 - oy, "d2")
        if self.measure and t > self.tm:
            u = clamp01((t - self.tm) / 1.6)
            x = 452
            y0 = self.hb + 4 - oy
            y1 = int(y0 + (self.apex_y - self.hb - 4) * ease(u))
            for y in range(y1, y0 + 1):
                F.px(x, y, "n4")
                F.px(x + 1, y, "o")
            for y in range(y0, y1 - 1, -20):
                F.hline(x - 3, x - 1, y, "n4")
            F.hline(x - 6, x + 4, y0, "n4")
            if u >= 1:
                F.hline(x - 6, x + 4, y1, "n4")
                ptext(F, x - 8, y1 + 4, "146 M", "y3", "o", anchor="r", k=2, outline=True)
                for y in range(y1, y1 + 1):
                    for xx in range(240, x - 6, 3):
                        F.px(xx, y, "n3")
        return F.a


class KhufuView:
    """Khufu on a terrace with his fan-bearer, looking out at the works. Drawn at half size and shown
    at 2x, so the figures are big in frame (the whole frame shares the larger pixel)."""

    w, h = 240, 135

    def __init__(self, secs):
        self.secs = secs
        w, h = self.w, self.h
        self.sky = sky("sunset", w=w + 20, h=h, horizon=100, sun=(190, 74), sun_r=9, glow=0.7)
        L = Canvas(w + 40, h)
        plateau(L, 100, 14, "s3", "s5", seed=1)
        L.rect(0, 97, w + 40, 100, "b2")
        far_palms(L, [10, 40, 130, 200, 232], 97, "g1", "w0", np.random.default_rng(2))
        top = pyramid_core(L, 180, 104, 54, 12, 2, ridge_dx=8)
        for i in range(5):
            micro(L, 150 + i * 12, top, i % 2)
        L.paste(sand(w + 40, h, 100, np.random.default_rng(3), "d", ripples=80, stones=10))
        self.far = L
        T = Canvas(w + 20, h)
        T.rect(0, 104, 130, h, "l3")
        T.hline(0, 129, 104, "l6")
        T.hline(0, 129, 105, "l5")
        for y in range(110, h, 7):
            T.hline(0, 129, y, "l2")
            for x in range((y // 7) % 2 * 9, 130, 18):
                T.vline(x, y + 1, y + 6, "l2")
        T.vline(130, 104, h, "l1")
        for cx in (16, 118):
            T.rect(cx - 6, 14, cx + 7, 104, "l4")
            T.vline(cx - 6, 14, 103, "l2")
            T.vline(cx + 6, 14, 103, "l6")
            for y in range(24, 100, 16):
                T.hline(cx - 6, cx + 6, y, "e1")
                T.hline(cx - 6, cx + 6, y + 1, "b2")
            T.rect(cx - 10, 6, cx + 11, 14, "v2")
            T.hline(cx - 10, cx + 10, 6, "v4")
            T.rect(cx - 12, 0, cx + 13, 6, "l4")
        self.terrace = T

    def draw(self, t):
        c = int(8 * ease(t / self.secs))
        F = self.sky.copy()
        F.paste(self.far, int(c * 0.6))
        for i, (x0, gy) in enumerate(((150, 112), (40, 124))):
            small_team(F, int(x0 + 4 * t - c), gy, t + i * 0.4)
        F.paste(self.terrace, c)
        gy = 104
        ph = S.sprite("pharaoh")
        fan = S.sprite("fan")
        fx = 40 - c + (1 if frame_of(t, 4, 3) in (1, 2) else 0)
        cast_shadow(F, fan, 40 - c, gy - fan.h + 1, gy, k=0.8, s=0.1)
        cast_shadow(F, ph, 66 - c, gy - ph.h + 1, gy, k=0.8, s=0.1)
        F.sprite(fan, fx, gy - fan.h + 1)
        F.sprite(ph, 66 - c, gy - ph.h + 1)
        return F.a[:, :240].repeat(2, 0).repeat(2, 1)


class GizaView:
    """The three pyramids of Giza across the Nile, the Great Pyramid gleaming in its casing."""

    def __init__(self, secs):
        self.secs = secs
        self.sky = sky("day", sun=(80, 50), sun_r=12)
        self.clouds = Clouds(cloud_specs_fixed(21), w=W * 2)
        L = Canvas(W + 60)
        plateau(L, 176, 18, "t3", "t4", seed=4)
        for cx, base, half, hgt, cap in ((90, 178, 46, 58, False), (215, 172, 96, 124, False),
                                         (360, 176, 104, 132, True)):
            m = pyramid_smooth(L, cx, base, half, hgt, ridge_dx=half * 0.2, cap=cap,
                               lit=("l5", "l6", "l7") if not cap else ("c4", "c5", "c6"),
                               sh=("l2", "l3", "l4") if not cap else ("c1", "c2", "c3"))
            case_texture(L, m, cx)
        for x in (40, 60, 290, 470):
            far_pyramid(L, x, 178, 10, 11, "l5", "l3")
        L.rect(0, 176, W + 60, 186, "t4")
        self.far = L
        G = Canvas(W + 60)
        river(G, 190, 236, "day")
        G.rect(0, 184, W + 60, 190, "v2")
        G.hline(0, W + 59, 184, "v3")
        far_palms(G, list(range(4, W + 60, 23)), 184, "v2", "w1", np.random.default_rng(6))
        G.rect(0, 236, W + 60, H, "v1")
        G.hline(0, W + 59, 236, "v3")
        palm_near(G, 30, 276, day=True)
        palm_near(G, 430, 280, flip=True, day=True)
        self.ground = G

    def draw(self, t):
        c = int(30 * ease(t / self.secs))
        F = self.sky.copy()
        self.clouds.draw(F, int(t * 2))
        birds(F, t, ((100, 60, 8), (110, 64, 8), (120, 58, 8)), c="a1")
        F.paste(self.far, int(c * 0.5))
        G = self.ground
        F.paste(G, c)
        glints(F, t, 192, 234, seed=2, c="b4", density=0.01)
        # a sailing boat drifts upriver
        bx = int(60 + 14 * t) - c
        F.rect(bx, 222, bx + 40, 227, "w2")
        F.hline(bx - 2, bx + 42, 221, "w3")
        F.vline(bx + 20, 190, 221, "w1")
        F.fill(poly_mask(W, H, [(bx + 21, 190), (bx + 21, 218), (bx + 38, 216)]), "n3")
        F.line(bx + 21, 190, bx + 38, 216, "n2")
        F.hline(bx + 2, bx + 38, 228, "b1")
        return F.a


class BlocksView:
    """A close look up the stepped face: course after course of blocks, the count ticking up."""

    def __init__(self, secs, t_count=0.3):
        self.secs, self.tc = secs, t_count
        w, h = W + 260, H + 300
        L = Canvas(w, h, fill="s5")
        from .pxkit import banded
        v = np.clip(np.arange(h) / h, 0, 1)[:, None] * np.ones((1, w))
        L.a[:] = banded(v * 0.9, ["s4", "s5", "s6", "s7", "s8"])
        rng = np.random.default_rng(6)
        blocks = [block_sprite(38, 22, 5, ropes=False, seed=int(s), marks=6) for s in rng.integers(0, 99, 6)]
        for i in range(30):
            y = h - 10 - i * 22
            x0 = -40 + i * 14
            for j in range(30):
                x = x0 + j * 39 + (i % 2) * 19
                if x > w:
                    break
                L.sprite(blocks[(i * 7 + j * 3) % 6], x, y - 27)
        self.wall = L
        self.w, self.h = w, h

    def draw(self, t):
        u = ease(t / self.secs)
        ox = int(0 + 200 * u)
        oy = int((self.h - H) * (1 - u))
        F = Canvas(W, H)
        F.paste(self.wall, ox, oy)
        n = int(2_300_000 * ease_out(clamp01((t - self.tc) / 1.4)))
        ptext(F, W // 2, 104, f"{n:,}", "y3", "o", anchor="m", k=4, outline=True)
        ptext(F, W // 2, 140, "BLOCKS", "n4", "o", anchor="m", k=2, outline=True)
        return F.a


class ScaleView:
    """A balance: one average block on the left, a car dropped on the right. The block wins."""

    def __init__(self, secs, t_label, t_car):
        self.secs, self.tl, self.tcar = secs, t_label, t_car
        w, h = 240, 135
        self.bg = sky("day", w=w, h=h, horizon=100, sun=None)
        far = far_land(w, "day", 2)
        self.bg.paste(far, 0, HOR - 100)
        g = sand(w, h, 100, np.random.default_rng(2), "t", ripples=60, stones=10)
        self.bg.paste(g)
        far_pyramid(self.bg, 190, 96, 22, 22, "t5", "t3")
        far_pyramid(self.bg, 222, 98, 12, 12, "t5", "t3")
        self.block = block_sprite(14, 12, 4, ropes=False, seed=2, marks=3)
        self.car = S.sprite("car")

    def angle(self, t):
        if t < self.tcar:
            return 0.32                       # block side down, nothing on the right
        u = t - self.tcar - 0.35
        if u < 0:
            return 0.32
        return 0.14 + 0.18 * math.exp(-u * 2.5) * math.cos(u * 9)

    def draw(self, t):
        F = self.bg.copy()
        cx, cy, half = 120, 52, 70
        a = self.angle(t)
        ex, ey = math.cos(a) * half, -math.sin(a) * half
        lx, ly = cx - ex, cy - ey
        rx, ry = cx + ex, cy + ey
        # post and base
        F.rect(cx - 2, cy, cx + 3, 118, "w2")
        F.vline(cx + 2, cy, 117, "w1")
        F.rect(cx - 12, 114, cx + 13, 120, "w3")
        F.hline(cx - 12, cx + 12, 114, "w4")
        F.line(lx, ly, rx, ry, "w3")
        F.line(lx, ly + 1, rx, ry + 1, "w1")
        F.rect(cx - 1, cy - 2, cx + 2, cy + 2, "y2")
        for (px, py), load in (((lx, ly), "block"), ((rx, ry), "car")):
            pan_y = int(py + 34)
            F.line(px, py, px - 16, pan_y, "r1")
            F.line(px, py, px + 16, pan_y, "r1")
            F.rect(int(px) - 20, pan_y, int(px) + 21, pan_y + 3, "w2")
            F.hline(int(px) - 20, int(px) + 20, pan_y, "w4")
            if load == "block":
                F.sprite(self.block, int(px) - 9, pan_y - self.block.h + 1)
                if t > self.tl:
                    ptext(F, int(px), pan_y - 30, "2.5 T", "n4", "o", anchor="m", outline=True)
            elif t > self.tcar - 0.5:
                drop = clamp01((t - (self.tcar - 0.5)) / 0.5)
                cy0 = int(-20 + (pan_y - 11 + 20) * drop ** 2)
                F.sprite(self.car, int(px) - 16, cy0)
                if drop >= 1:
                    if t < self.tcar + 0.4:
                        puff(F, int(px), pan_y - 1, t - self.tcar, 0.4, ("t6", "t5", "t4"), 2)
                    ptext(F, int(px), pan_y - 30, "1.5 T", "n4", "o", anchor="m", outline=True)
        return F.a.repeat(2, 0).repeat(2, 1)


class TallestView:
    """Thirty-eight centuries pass. Other buildings rise and fall; none tops the pyramid until a
    cathedral spire in about AD 1311."""

    def __init__(self, secs, y0=-2560, y1=1311, period=0.9):
        self.secs, self.y0, self.y1, self.period = secs, y0, y1, period
        self.skies = {k: sky(k, sun=None) for k in ("dawn", "day", "sunset", "night")}
        stars(self.skies["night"], np.random.default_rng(13), 90)
        L = Canvas(W)
        L.paste(far_land(W, "day", 13, palms=False))
        L.paste(sand(W, H, HOR, np.random.default_rng(13), "d", ripples=150))
        pyramid_smooth(L, 170, 200, 100, 126, ridge_dx=16)
        self.land = L
        # (name, x, width, height, appear, vanish) in fractions of the shot
        self.others = [("temple", 330, 60, 34, 0.05, 0.40), ("zigg", 60, 50, 60, 0.15, 0.55),
                       ("dome", 380, 46, 52, 0.40, 0.95), ("arena", 300, 80, 44, 0.48, 0.85),
                       ("pagoda", 60, 26, 80, 0.62, 1.1)]

    def building(self, L, kind, x, w, h, gy=196):
        c, d = "c3", "c2"
        if kind == "temple":
            L.rect(x, gy - h + 8, x + w, gy, c)
            for cx in range(x + 4, x + w - 2, 8):
                L.vline(cx, gy - h + 10, gy - 1, d)
            L.fill(poly_mask(W, H, [(x - 3, gy - h + 8), (x + w // 2, gy - h), (x + w + 3, gy - h + 8)]), c)
        elif kind == "zigg":
            for i in range(4):
                L.rect(x + i * 6, gy - (i + 1) * h // 4, x + w - i * 6, gy - i * h // 4, c if i % 2 else d)
        elif kind == "dome":
            L.rect(x, gy - h // 2, x + w, gy, c)
            L.fill(poly_mask(W, H, [(x + 4 + k, gy - h // 2 - int(math.sin(k / (w - 8) * math.pi) * h / 2))
                                    for k in range(0, w - 7)]), d)
        elif kind == "arena":
            L.rect(x, gy - h, x + w, gy, c)
            for yy in range(gy - h + 4, gy - 2, 10):
                for xx in range(x + 3, x + w - 3, 7):
                    L.rect(xx, yy, xx + 3, yy + 6, d)
        elif kind == "pagoda":
            for i in range(5):
                yy = gy - i * h // 5
                L.rect(x + i * 2, yy - h // 5 + 3, x + w - i * 2, yy, c)
                L.hline(x - 3 + i * 2, x + w + 2 - i * 2, yy - h // 5 + 3, d)
        elif kind == "spire":
            L.rect(x, gy - 60, x + w, gy, c)
            for xx in range(x + 4, x + w - 2, 8):
                L.rect(xx, gy - 52, xx + 3, gy - 40, d)
            L.rect(x + w // 2 - 6, gy - 96, x + w // 2 + 7, gy - 60, c)
            L.fill(poly_mask(W, H, [(x + w // 2 - 6, gy - 96), (x + w // 2, gy - h), (x + w // 2 + 7, gy - 96)]), c)
            L.vline(x + w // 2, gy - h - 6, gy - h, d)
            L.hline(x + w // 2 - 2, x + w // 2 + 2, gy - h - 4, d)

    def draw(self, t):
        kind, pos, k, p = day_cycle(t, self.period)
        F = self.skies[kind].copy()
        if kind == "night":
            moon(F, pos[0], pos[1], 7)
        else:
            sun_disc(F, pos[0], pos[1], 10, "day" if kind == "day" else "sunset")
        u = clamp01(t / (self.secs - 1.2))
        L = self.land.copy()
        for name, x, w, h, a, b in self.others:
            if a < u < b:
                g = min(1.0, (u - a) / 0.06, (b - u) / 0.06)
                hh = int(h * g)
                if hh > 2:
                    self.building(L, name, x, w, hh)
        if u > 0.82:
            g = clamp01((u - 0.82) / 0.12)
            self.building(L, "spire", 380, 56, int(150 * ease(g)))
        if k:
            shift(L.a, L.m, k)
        F.paste(L)
        yr = int(self.y0 + (self.y1 - self.y0) * u)
        s = f"{-yr} BC" if yr < 0 else f"AD {max(1, yr)}"
        ptext(F, W - 12, 14, s, "y3", "o", anchor="r", k=2, outline=True)
        if u >= 1:
            ptext(F, 410, 30, "TALLER", "n4", "o", anchor="m", outline=True)
        return F.a


@register("intro")
class Intro(PxSet):
    def build(self):
        t1 = self.w(0, "copper", lead=0.3)
        t2 = self.w(0, "people", lead=0.3)
        t3 = self.w(1, "so", lead=0.3)
        site = SiteView(t1 + 0.6, "dawn", pan=(0, 36))
        close = CloseWorkView(t2 - t1 + 0.6, self.w(0, "rope") - t1)
        tl = TimelapseView(t3 - t2 + 0.6, self.w(0, "biggest") - t2 - 0.6,
                           lambda t: ("BLOCKS", f"{min(2_000_000, int(2_000_000 * ease_out(clamp01(t / 3.2)))):,}"
                                      + ("+" if t > 3.2 else "")),
                           period=1.0, t_case=self.w(0, "biggest") - t2 - 0.5)
        cased = CasedView(self.dur - t3, "sunset", tilt=(132, 20))
        self.shots = [
            Shot(0.0, site.draw, focus=lambda t: 300.0),
            Shot(t1, lambda t: close.draw(t - t1), focus=lambda t: 200.0),
            Shot(t2, lambda t: tl.draw(t - t2), focus=lambda t: 240.0),
            Shot(t3, lambda t: cased.draw(t - t3), focus=lambda t: 250.0),
        ]


@register("great")
class Great(PxSet):
    def build(self):
        t1 = self.w(0, "pharaoh", lead=0.4)
        t2 = self.w(1, "twenty", lead=0.5)
        t3 = self.w(2, "2.3", lead=0.6)
        t4 = self.w(2, "average", lead=0.4)
        t5 = self.w(3, "at", lead=0.3)
        t6 = self.w(3, "tallest", lead=0.4)
        wide = GizaView(t1 + 0.6)
        khufu = KhufuView(t2 - t1 + 0.6)
        tl = TimelapseView(t3 - t2 + 0.6, t3 - t2 - 0.5,
                           lambda t: ("YEAR", str(1 + min(19, int(19 * clamp01(t / (t3 - t2 - 0.4)))))),
                           period=0.45)
        blocks = BlocksView(t4 - t3 + 0.6)
        scale = ScaleView(t5 - t4 + 0.6, self.w(2, "tonnes", lead=0.3) - t4, self.w(2, "heavier", lead=0.1) - t4)
        tall = CasedView(t6 - t5 + 0.6, "day", tilt=(130, 4), person="micro", measure=True,
                         t_measure=self.w(3, "146", lead=0.6) - t5)
        tallest = TallestView(self.dur - t6)
        self.shots = [
            Shot(0.0, wide.draw, focus=lambda t: 230.0),
            Shot(t1, lambda t: khufu.draw(t - t1), focus=lambda t: 140.0),
            Shot(t2, lambda t: tl.draw(t - t2), focus=lambda t: 240.0),
            Shot(t3, lambda t: blocks.draw(t - t3), focus=lambda t: 240.0),
            Shot(t4, lambda t: scale.draw(t - t4), focus=lambda t: 240.0),
            Shot(t5, lambda t: tall.draw(t - t5), focus=lambda t: 300.0),
            Shot(t6, lambda t: tallest.draw(t - t6), focus=lambda t: 240.0),
        ]


# ====================================================================== quarry
def strata(L, x0, y0, x1, y1, seed=0, lit="l4", base="l3", dark="l2", joint="l1"):
    """A cut limestone face: horizontal beds, tool marks, a lit top edge."""
    rng = np.random.default_rng(seed)
    L.rect(x0, y0, x1, y1, base)
    y = y0 + 3
    while y < y1:
        L.hline(x0, x1 - 1, y, dark)
        y += int(rng.integers(5, 9))
    for _ in range(int((x1 - x0) * (y1 - y0) / 60)):
        x, yy = int(rng.integers(x0, x1)), int(rng.integers(y0 + 1, y1))
        L.hline(x, min(x1 - 1, x + int(rng.integers(1, 4))), yy, lit if rng.random() < 0.4 else dark)
    L.hline(x0, x1 - 1, y0, lit)
    L.vline(x0, y0, y1 - 1, joint)


class QuarryWideView:
    """From the half-built pyramid, the camera tilts down into the stepped quarry beside it."""

    HT = 420

    def __init__(self, secs, tilt=(0, 150)):
        self.secs, self.tilt = secs, tilt
        HT = self.HT
        self.sky = sky("day", h=HT, sun=(400, 40), sun_r=12)
        self.clouds = Clouds(cloud_specs_fixed(31), w=W * 2, h=HT)
        L = Canvas(W, HT)
        L.paste(far_land(W, "day", 31))
        L.paste(build_site_pyramid(W + 120), 40, 0)
        g = sand(W, HT, HOR, np.random.default_rng(31), "t", ripples=200)
        L.paste(g)
        # the pit: terraces stepping down, each a cut face and a ledge
        self.ledges = []
        x0, x1, y = 20, 460, 236
        for i in range(4):
            face_h = 34
            strata(L, x0, y, x1, y + face_h, seed=i, lit="l6", base="l5", dark="l4", joint="l3")
            y += face_h
            L.rect(x0, y, x1, y + 8, "l5")
            L.hline(x0, x1 - 1, y, "l6")
            self.ledges.append((x0, x1, y + 4))
            x0, x1 = x0 + 34, x1 - 34
            y += 8
        L.rect(x0, y, x1, HT, "l4")
        # blocks half-cut on the floor: a grid of trenches
        for bx in range(x0 + 10, x1 - 40, 46):
            L.rect(bx, y + 6, bx + 40, y + 30, "l5")
            L.hline(bx, bx + 39, y + 6, "l6")
            L.rect(bx + 40, y + 6, bx + 44, y + 34, "l1")
            L.rect(bx, y + 30, bx + 44, y + 34, "l1")
        self.floor = y
        self.L = L
        self.blk = block_sprite(30, 18, 5, ropes=False)

    def oy(self, t):
        a, b = self.tilt
        return int(round(a + (b - a) * ease((t - 0.4) / (self.secs - 1.4))))

    def draw(self, t):
        oy = self.oy(t)
        F = Canvas(W, H)
        F.paste(self.sky, 0, oy)
        win = np.roll(self.clouds.k, -int(t * 2), axis=1)[oy:oy + H, :W]
        shift(F.a, win != 0, win.astype(np.int32))
        F.paste(self.L, 0, oy)
        site_life(F, t, -40)
        # masons on the ledges, carriers on the rim
        for i, (x0, x1, gy) in enumerate(self.ledges):
            for j in range(3):
                x = x0 + 30 + j * (x1 - x0 - 60) // 2
                m = S.sprite("mason", frame_of(t, 2, 4, i + j))
                F.sprite(m, x, gy - m.h + 1 - oy, flip=(i + j) % 2 == 1)
                if frame_of(t, 2, 4, i + j) == 1:
                    F.px(x + (20 if (i + j) % 2 == 0 else 6), gy - 6 - oy, "n4")
        for k in range(4):
            x = int((40 + k * 120 + t * 14) % 520) - 30
            a = S.sprite("carry", frame_of(t, 4, 8, k))
            F.sprite(a, x, 236 - a.h + 1 - oy)
        # a team drags a freed block across the floor
        bx = int(60 + t * 9)
        gy = self.floor + 4
        F.sprite(self.blk, bx, gy - self.blk.h + 1 - oy)
        for k in range(3):
            a = S.sprite("haul", frame_of(t, 4, 6, k))
            F.sprite(a, bx + 44 + k * 22, gy - a.h + 1 - oy)
        rope(F, [(bx + 35, gy - 10 - oy), (bx + 66, gy - 28 - oy), (bx + 88, gy - 28 - oy),
                 (bx + 110, gy - 28 - oy)], sag=1.0)
        for k in range(5):
            puff(F, 80 + k * 80, self.ledges[k % 4][2] - 6 - oy, (t + k * 0.37) % 1.2, 0.8, ("l6", "l5", "l4"), 2)
        return F.a


class CutView:
    """Close in the quarry: two masons chisel trenches down either side of a block; then levers in
    the trenches pry it off its bed. Half size, shown at 2x."""

    w, h = 240, 135

    def __init__(self, secs, t_lever):
        self.secs, self.tl = secs, t_lever
        w, h = self.w, self.h
        L = sky("day", w=w, h=h, horizon=40, sun=None)
        strata(L, 0, 10, w, 64, seed=4, lit="l6", base="l5", dark="l4", joint="l4")   # back wall of the pit
        for x in range(w):
            top = int(10 + 3 * math.sin(x * 0.09) + 2 * math.sin(x * 0.23))
            L.rect(x, 0, x + 1, top, None) if False else None
            sky_part = L.a[:top, x]
        L.rect(0, 64, w, 88, "l6")
        L.fill(mask_rect(h, w, 0, 64, w, 76) & checker(h, w), "l5")
        L.hline(0, w - 1, 64, "l3")
        strata(L, 0, 88, w, h, seed=9, lit="l7", base="l5", dark="l4", joint="l4")
        rocks(L, [(10, 80), (200, 81)], dark="l3", mid="l4")
        self.bg = L
        self.bx0, self.bx1, self.by = 90, 150, 88

    def depth(self, t):
        return int(3 + 30 * clamp01(t / max(0.5, self.tl - 0.3)))

    def draw(self, t):
        F = self.bg.copy()
        d = self.depth(t)
        lift = 0
        if t > self.tl:
            u = t - self.tl
            lift = int(min(4, u * 8)) if u < 1.2 else 4 - (1 if frame_of(t, 2, 3) else 0)
        x0, x1, y0 = self.bx0, self.bx1, self.by
        for tx in (x0 - 4, x1):
            F.rect(tx, y0, tx + 4, y0 + d, "l2")
            F.vline(tx, y0, y0 + d - 1, "l1")
            F.hline(tx, tx + 3, y0 + d, "l1")
        if lift:
            blockpix = F.a[y0:y0 + d, x0:x1].copy()
            F.rect(x0, y0 + d - lift, x1, y0 + d, "l1")
            F.a[y0 - lift:y0 + d - lift, x0:x1] = blockpix
        F.hline(x0, x1 - 1, y0 - lift, "l7")
        n = min(14, int(t * 2))
        for k in range(n):
            F.px(x0 - 10 - (k % 5), y0 - 1 - k // 5, "l7" if k % 2 else "l4")
            F.px(x1 + 8 + (k % 5), y0 - 1 - k // 5, "l7" if k % 2 else "l4")
        if t < self.tl:
            for side, (mx, flip) in enumerate(((x0 - 26, False), (x1 - 1, True))):
                strike = frame_of(t, 2, 4, side)
                m = S.sprite("mason", strike)
                F.sprite(m, mx, y0 - m.h + 1, flip=flip)
                cx = mx + (20 if not flip else 7)
                if strike:
                    for j in range(3):
                        F.px(cx + (j - 1) * 2, y0 - 3 - j, "y3" if j == 1 else "n4")
                ph = (t * 4 + side * 0.5) % 1.0
                F.px(cx + (-1 if not flip else 1) * int(ph * 12), y0 - 2 - int(ph * (1 - ph) * 20), "l7")
        else:
            down = frame_of(t, 2, 3) == 0
            for side, (mx, flip) in enumerate(((x0 - 30, False), (x1 + 2, True))):
                a = S.sprite("lever", 1 if down else 0)
                F.sprite(a, mx, y0 - a.h + 1, flip=flip)
                hx = mx + (17 if not flip else 10)
                hy = y0 - 18 + (4 if down else 0)
                tx = x0 - 2 if not flip else x1 + 2
                F.line(hx, hy, tx, y0 + d - 3, "w3")
                F.line(hx + 1, hy, tx + 1, y0 + d - 3, "w1")
            puff(F, x0 + 6, y0 + d - lift, t - self.tl, 1.0, ("l7", "l6", "l5"), 3)
            puff(F, x1 - 6, y0 + d - lift, t - self.tl - 0.1, 1.0, ("l7", "l6", "l5"), 3)
        return F.a.repeat(2, 0).repeat(2, 1)


class NileMapView:
    """A painted map of the Nile: Giza and Tura facing each other near the top, the camera then
    travelling 800 km south to Aswan."""

    HT = 1000

    def __init__(self, secs, t_tura, t_granite, t_aswan):
        self.secs, self.tt, self.tg, self.ta = secs, t_tura, t_granite, t_aswan
        HT = self.HT
        rng = np.random.default_rng(41)
        L = Canvas(W, HT, fill="t5")
        from .pxkit import banded
        ys, xs = np.mgrid[0:HT, 0:W].astype(np.float32)
        v = np.zeros_like(xs) + 0.5
        for k in range(5):
            a = rng.random() * math.pi
            f = 0.004 + 0.012 * rng.random()
            v += 0.12 * np.sin((xs * math.cos(a) + ys * math.sin(a)) * f + rng.random() * 6)
        L.a[:] = banded(np.clip(v, 0, 0.999), ["t4", "t5", "t5", "t6"], 0.45, 0.55)
        for _ in range(900):
            x, y = int(rng.integers(0, W)), int(rng.integers(0, HT))
            L.hline(x, x + int(rng.integers(2, 5)), y, "t3")
            L.hline(x + 1, x + 3, y - 1, "t6")
        self.rx = lambda y: 250 + 50 * math.sin(y / 170) + 24 * math.sin(y / 61 + 1)
        for y in range(HT):
            cx = int(self.rx(y))
            L.hline(cx - 34, cx + 34, y, "v3" if (y // 3 + cx) % 5 else "v4")
            L.hline(cx - 34, cx - 30, y, "v2")
            L.hline(cx + 30, cx + 34, y, "v2")
            L.hline(cx - 8, cx + 8, y, "b2")
            L.hline(cx - 6, cx + 6, y, "b3")
            if y % 9 == 0:
                L.hline(cx - 3, cx + 1, y, "b4")
        for _ in range(240):
            y = int(rng.integers(0, HT))
            side = 1 if rng.random() < 0.5 else -1
            x = int(self.rx(y)) + side * int(rng.integers(12, 30))
            for yy, row in enumerate(["vvv", "wvw", ".w."]):
                for xx, ch in enumerate(row):
                    if ch != ".":
                        L.px(x + xx - 1, y + yy, "v1" if ch == "v" else "w1")
        # Giza (west bank): three small pyramids; Tura (east bank): white quarry cliffs
        gy, gx = 170, int(self.rx(170)) - 80
        for dx, s in ((0, 18), (30, 14), (52, 9)):
            far_pyramid(L, gx + dx, gy + 10 - s // 3, s, s, "l5", "l3")
        tx = int(self.rx(190)) + 50
        for k in range(4):
            L.rect(tx + k * 10, 178 + k * 3, tx + 40, 200, "c4" if k % 2 else "c5")
            L.hline(tx + k * 10, tx + 39, 178 + k * 3, "c6")
        # Aswan: red granite boulders, the first cataract
        ay = 900
        ax = int(self.rx(ay)) + 44
        for k, (dx, dy) in enumerate(((0, 0), (14, 6), (28, -2), (6, 14), (22, 16))):
            r = 6 + k % 3
            m = (xs - ax - dx) ** 2 + ((ys - ay - dy) * 1.3) ** 2 <= r * r
            L.fill(m, "x3")
            L.fill(m & ((xs - ax - dx) + (ys - ay - dy) > 2), "x2")
        for k in range(8):
            y = ay - 30 + k * 9
            L.rect(int(self.rx(y)) - 5 + (k % 3) * 3, y, int(self.rx(y)) - 2 + (k % 3) * 3, y + 3, "x2")
        # compass
        cx, cy = 440, 40
        L.vline(cx, cy - 12, cy + 12, "o")
        L.fill(poly_mask(W, HT, [(cx, cy - 16), (cx - 4, cy - 8), (cx + 4, cy - 8)]), "o")
        ptext(L, cx, cy + 16, "N", "o", None, anchor="m")
        self.L = L
        self.towns = [("GIZA", gx + 20, gy + 16, 0.0), ("TURA", tx + 20, 206, t_tura),
                      ("ASWAN", ax + 12, ay + 26, t_aswan)]

    def oy(self, t):
        u = ease((t - self.tg) / max(0.5, self.ta - self.tg))
        return int(20 + (self.HT - H - 20) * u)

    def boat(self, F, x, y, cargo, oy, flip=False):
        y = y - oy
        F.rect(x - 5, y, x + 6, y + 3, "w2")
        F.hline(x - 6, x + 6, y, "w3")
        F.rect(x - 2, y - 3, x + 3, y, cargo)
        F.vline(x + (2 if not flip else -2), y - 9, y - 1, "w1")
        F.rect(x - 2 + (2 if not flip else -2), y - 9, x + 3 + (2 if not flip else -2), y - 5, "n4")

    def draw(self, t):
        oy = self.oy(t)
        F = Canvas(W, H)
        F.paste(self.L, 0, oy)
        glints(F, t, 0, H, int(self.rx(oy + 135)) - 40, int(self.rx(oy + 135)) + 40, seed=5, c="b4", density=0.002)
        for name, x, y, t0 in self.towns:
            if t >= t0:
                F.rect(x - 2 + 0, y - 14 - oy, x + 3, y - 9 - oy, "z2")
                ptext(F, x, y - oy, name, "n4", "o", anchor="m", outline=True, n=typed_n(t, t0, 14))
        # white casing stone ferried from Tura across to Giza
        if t > self.tt:
            u = clamp01((t - self.tt) / 3.0)
            x0, y0 = int(self.rx(195)) + 6, 194
            x1, y1 = int(self.rx(180)) - 6, 180
            self.boat(F, int(x0 + (x1 - x0) * u), int(y0 + (y1 - y0) * u), "c6", oy, flip=True)
        # granite sails north from Aswan
        if t > self.ta - 0.6:
            yb = 890 - (t - self.ta + 0.6) * 22
            self.boat(F, int(self.rx(yb)), int(yb), "x3", oy)
        # the 800 km bracket
        if t > self.tg:
            x = 30
            ya, yb = 176 - oy, 900 - oy
            for y in range(max(0, ya), min(H, yb)):
                F.px(x, y, "o")
            for y in (ya, yb):
                F.hline(x, x + 6, y, "o")
            ym = int((ya + yb) / 2)
            ptext(F, x + 6, min(max(ym, 20), H - 30), "800 KM", "y3", "o", outline=True, k=2)
        return F.a


@register("quarry")
class Quarry(PxSet):
    def build(self):
        t1 = self.w(1, "workers", lead=0.3)
        t_lev = self.w(1, "levered", lead=0.3)
        t2 = self.w(2, "finer", lead=0.4)
        wide = QuarryWideView(t1 + 0.6)
        cut = CutView(t2 - t1 + 0.6, t_lev - t1)
        nile = NileMapView(self.dur - t2, self.w(2, "tura", lead=0.2) - t2, self.w(3, "granite", lead=0.2) - t2,
                           self.w(3, "aswan", lead=0.2) - t2)
        self.shots = [
            Shot(0.0, wide.draw, focus=lambda t: 240.0),
            Shot(t1, lambda t: cut.draw(t - t1), focus=lambda t: 240.0),
            Shot(t2, lambda t: nile.draw(t - t2), focus=lambda t: 250.0),
        ]


# ====================================================================== boats
def boat_sprite(t, cargo="c", rowing=True, sail=True):
    """A Nile cargo boat facing right: papyrus-bound ends, blocks on deck, a square sail, rowers."""
    B = Canvas(160, 96)
    wl = 84
    if sail:
        B.vline(76, 4, 70, "w1")
        B.vline(77, 4, 70, "w2")
        B.hline(44, 110, 6, "w3")
        B.hline(48, 106, 42, "w2")
        m = poly_mask(160, 96, [(46, 7), (108, 7), (104, 41), (50, 41)])
        B.fill(m, "n3")
        B.fill(m & (np.arange(160)[None, :] < 62) * np.ones((96, 1), bool), "n2")
        B.fill(m & ((np.arange(96)[:, None] % 8) == 0) * np.ones((1, 160), bool), "n2")
        B.line(77, 4, 150, 54, "r0")
        B.line(76, 4, 6, 58, "r0")
    blk = block_sprite(24, 15, 4, stone=cargo, ropes=True, seed=7, marks=4)
    for bx in (40, 92):
        B.sprite(blk, bx, 70 - blk.h + 1)
    if rowing:
        back = frame_of(t, 2, 2) == 1
        for rx in (14, 64, 118):
            r = S.sprite("rower", 1 if back else 0)
            B.sprite(r, rx, 74 - r.h + 1)
            hx, hy = (rx + 3, 74 - r.h + 20) if back else (rx + 18, 74 - r.h + 18)
            B.line(hx, hy, hx + (-10 if back else 6), wl + 4, "w3")
    hull = poly_mask(160, 96, [(2, 58), (16, 72), (134, 72), (156, 52), (150, 70), (132, wl), (24, wl), (8, 70)])
    B.fill(hull, "w2")
    B.fill(hull & (np.arange(96)[:, None] >= wl - 3) * np.ones((1, 160), bool), "w1")
    B.hline(16, 133, 72, "w4")
    B.hline(16, 133, 73, "w3")
    for x in list(range(4, 16, 3)) + list(range(136, 154, 3)):
        B.vline(x, 54, 80, "r1")
    B.fill(outline_of(hull) & ~B.m, "o")
    B.line(10, 50, 0, wl + 6, "w1")
    a = np.zeros((96, 160, 4), np.uint8)
    a[..., :3] = B.a
    a[..., 3] = B.m * 255
    return a


def reflect(F, spr_a, x, wl, flip=False, steps=-1):
    """A broken reflection of a sprite in water below the waterline wl."""
    a = spr_a[:, ::-1] if flip else spr_a
    m = a[..., 3] > 0
    ys, xs = np.nonzero(m)
    h = a.shape[0]
    for k in range(0, 30):
        row = wl - 1 - k            # sprite rows above the water line, mirrored below it
        sy = row - (wl - h)
        if sy < 0:
            break
        yy = wl + k
        if not 0 <= yy < F.h or k % 3 == 2:
            continue
        cols = np.nonzero(m[sy])[0]
        if len(cols) == 0:
            continue
        xx = x + cols + (1 if (k // 2) % 2 else -1)
        ok = (xx >= 0) & (xx < F.w)
        mm = np.zeros((F.h, F.w), bool)
        mm[yy, xx[ok]] = True
        shift(F.a, mm, steps)


class RiverView:
    """Tracking alongside a cargo boat sailing down the Nile."""

    def __init__(self, secs, cargo="c"):
        self.secs, self.cargo = secs, cargo
        self.sky = sky("day", sun=(420, 46), sun_r=12)
        self.clouds = Clouds(cloud_specs_fixed(51), w=W * 2)
        far = Canvas(W * 2)
        plateau(far, 150, 20, "t3", "t4", seed=3)
        for x in (300, 820):
            far_pyramid(far, x, 152, 26, 30, "l5", "l3")
        far.rect(0, 150, W * 2, 160, "v2")
        far.hline(0, W * 2 - 1, 150, "v3")
        far_palms(far, list(range(5, W * 2, 17)), 150, "v2", "w1", np.random.default_rng(5))
        self.far = far
        near = Canvas(W * 3)
        near.rect(0, 254, W * 3, H, "v2")
        near.hline(0, W * 3 - 1, 254, "v3")
        for x in range(10, W * 3, 140):
            palm_near(near, x, 290, day=True, flip=(x // 140) % 2 == 1)
        for x in range(60, W * 3, 37):
            near.rect(x, 246, x + 2, 256, "v3")
            near.px(x + 1, 244, "v4")
        self.near = near
        w = river(Canvas(W, H), 160, 254, "day")

    def draw(self, t):
        F = self.sky.copy()
        self.clouds.draw(F, int(t * 3))
        F.paste(self.far, int(t * 4) % W)
        river(F, 160, 254, "day")
        glints(F, t, 162, 252, seed=9, c="b4", density=0.006)
        for k in range(30):
            x = (k * 53 - int(t * 30)) % W
            y = 166 + (k * 31) % 84
            F.hline(x, x + 4, y, "b4")
        bob = 1 if frame_of(t, 2, 1) else 0
        a = boat_sprite(t, self.cargo)
        bx, wl = 160, 228
        reflect(F, a, bx, wl + 1)
        F.sprite(a, bx, wl - 84 + bob)
        for k in range(6):
            x = bx + 156 + ((k * 7 + int(t * 20)) % 30)
            F.px(x, wl + 1 + k % 3, "b5")
        F.paste(self.near, int(t * 40) % (W * 2))
        return F.a


class DigView:
    """Wadi al-Jarf: storage galleries cut into a cliff; an archaeologist brushes away the sand and
    a roll of papyrus comes to light. Half size, shown at 2x."""

    def __init__(self, secs, t_found):
        self.secs, self.tf = secs, t_found
        w, h = 240, 135
        L = sky("day", w=w, h=h, horizon=95, sun=(30, 20), sun_r=7)
        c = Canvas(w, h)
        strata(c, 96, 10, w, 96, seed=12, lit="l6", base="l5", dark="l4", joint="l3")
        for x in range(96, w):
            top = int(14 + 4 * math.sin(x * 0.07) + 3 * math.sin(x * 0.19))
            c.m[:top, x] = False
            c.px(x, top, "l7")
        for gx in (112, 150, 188):
            c.rect(gx, 54, gx + 22, 96, "o")
            c.rect(gx + 1, 55, gx + 21, 96, "l0")
            c.rect(gx + 1, 55, gx + 4, 96, "l1")
            c.hline(gx - 1, gx + 22, 53, "l7")
        L.paste(c)
        L.paste(sand(w, h, 94, np.random.default_rng(12), "t", ripples=70, stones=12))
        rocks(L, [(80, 88), (220, 92)], dark="l2", mid="l3")
        for x in range(20, 100, 20):
            L.vline(x, 104, 126, "n2")
        L.hline(20, 99, 104, "n2")
        L.hline(20, 99, 126, "n2")
        self.bg = L

    def draw(self, t):
        F = self.bg.copy()
        u = clamp01(t / max(0.5, self.tf))
        mx, my = 60, 118
        r = int(10 * (1 - u))
        if u > 0.3:
            F.rect(mx - 9, my - 3, mx + 9, my, "p2")
            F.hline(mx - 9, mx + 8, my - 3, "p3")
            F.vline(mx - 9, my - 3, my - 1, "p1")
            F.vline(mx + 8, my - 3, my - 1, "p1")
            F.px(mx - 4, my - 2, "e0")
            F.px(mx + 2, my - 2, "e0")
        if r > 0:
            m = poly_mask(F.w, F.h, [(mx - r * 2, my + 1), (mx, my - r), (mx + r * 2, my + 1)])
            F.fill(m, "t5")
            F.fill(outline_of(m), "t4")
        d = S.sprite("dig", frame_of(t, 2, 4))
        F.sprite(d, mx - 30, my + 3 - d.h + 1)
        if frame_of(t, 2, 4):
            for k in range(3):
                F.px(mx - 10 + k * 3, my - 3 - k, "t6")
        if t > self.tf:
            g = frame_of(t, 4, 8)
            for dx, dy in ((0, -7), (0, -8), (-2, -6), (2, -6)):
                if g % 2 == 0 or dy == -6:
                    F.px(mx + dx, my + dy, "y3")
        p = S.sprite("point", "hat")
        F.sprite(p, 100, 128 - p.h + 1, flip=True)
        cast_shadow(F, p, 100, 128 - p.h + 1, 128, k=-0.6, s=0.15, steps=1, flip=True)
        return F.a.repeat(2, 0).repeat(2, 1)


class LampView:
    """Merer the inspector, writing up his logbook by lamplight. Drawn at a third size, shown at 3x."""

    def __init__(self, secs):
        self.secs = secs
        w, h = 160, 90
        L = Canvas(w, h, fill="j1")
        for y in range(0, 68, 5):
            L.hline(0, w - 1, y, "j0")
            for x in range((y // 5) % 2 * 6, w, 12):
                L.vline(x, y + 1, y + 4, "j0")
        L.rect(0, 68, w, h, "w1")
        L.hline(0, w - 1, 68, "w2")
        L.rect(118, 14, 146, 68, "q1")
        for k in range(5):
            L.px(121 + k * 5, 18 + (k * 13) % 22, "m4")
        far_pyramid(L, 132, 60, 10, 12, "q3", "q2")
        L.rect(118, 60, 146, 68, "q2")
        L.vline(117, 14, 67, "j2")
        # jars and a bundle of rolls against the wall
        for jx in (14, 24):
            L.rect(jx, 56, jx + 7, 68, "j2")
            L.hline(jx + 1, jx + 5, 55, "j3")
            L.vline(jx, 57, 67, "j0")
        self.bg = L

    def draw(self, t):
        F = self.bg.copy()
        k = frame_of(t, 2, 3)
        sc = S.sprite("scribe", k)
        sx, gy = 44, 76
        F.sprite(sc, sx, gy - sc.h + 1)
        n = int(min(44, 8 + t * 7))
        px0 = sx + 20
        F.rect(px0, gy - 2, px0 + n, gy + 1, "p3")
        F.hline(px0, px0 + n - 1, gy - 2, "p4")
        F.rect(px0 + n, gy - 4, px0 + n + 3, gy + 2, "p2")
        rng = np.random.default_rng(1)
        for i in range(n // 2):
            if rng.random() < 0.7:
                F.px(px0 + 1 + i * 2, gy - 1 + int(rng.integers(0, 2)), "o")
        lx = 94
        F.rect(lx - 3, gy - 2, lx + 4, gy + 1, "j2")
        F.hline(lx - 3, lx + 3, gy - 2, "j3")
        flame(F, lx, gy - 4, t)
        fl = int(1.5 * math.sin(t * 13) + math.sin(t * 7.1))
        light_pool(F, lx - 18, gy - 14, 42 + fl, steps=3, ring=16, sy=1.1)
        return F.a.repeat(3, 0).repeat(3, 1)


class CrossingView:
    """A boat loaded with white Tura limestone crosses the river to the harbour below Giza."""

    def __init__(self, secs, t_giza):
        self.secs, self.tg = secs, t_giza
        w = W + 300
        self.sky = sky("day", w=w, sun=(600, 50), sun_r=12)
        L = Canvas(w)
        plateau(L, 160, 16, "t3", "t4", seed=8)
        pyramid_smooth(L, 120, 160, 60, 76, ridge_dx=12)
        pyramid_smooth(L, 220, 162, 50, 62, ridge_dx=10, cap=False, lit=("l5", "l6", "l7"), sh=("l2", "l3", "l4"))
        # Tura's white cliffs on the far right
        for k in range(5):
            x0 = 560 + k * 30
            L.rect(x0, 108 + k * 6, w, 164, "c4" if k % 2 else "c5")
            L.hline(x0, w - 1, 108 + k * 6, "c6")
            L.vline(x0, 108 + k * 6, 163, "c2")
        L.rect(0, 160, w, 168, "v2")
        L.hline(0, w - 1, 160, "v3")
        far_palms(L, list(range(8, 520, 21)), 160, "v2", "w1", np.random.default_rng(8))
        self.far = L
        Q = Canvas(w)
        # the harbour: a stone quay at left with a sledge waiting
        Q.fill(poly_mask(w, H, [(0, 160), (40, 160), (120, 200), (120, 236), (0, 236)]), "t4")
        Q.rect(0, 200, 120, 236, "l4")
        Q.hline(0, 119, 200, "l6")
        for y in range(206, 236, 8):
            Q.hline(0, 119, y, "l2")
            for x in range((y // 8) % 2 * 10, 120, 20):
                Q.vline(x, y + 1, y + 7, "l2")
        Q.vline(120, 200, 235, "l1")
        Q.fill(poly_mask(w, H, [(0, 236), (120, 236), (124, 242), (0, 242)]), "b1")
        self.quay = Q
        self.w = w

    def cam(self, t):
        return int(300 * (1 - ease(t / (self.tg + 0.5))))

    def draw(self, t):
        c = self.cam(t)
        F = Canvas(W, H)
        F.paste(self.sky, c)
        F.paste(self.far, c)
        river(F, 168, H, "day")
        glints(F, t, 170, H, seed=4, c="b4", density=0.006)
        F.paste(self.quay, c)
        u = ease(t / (self.tg + 0.6))
        bx = int(560 - 430 * u) - c
        a = boat_sprite(t, "c", rowing=u < 1)
        wl = 238
        reflect(F, a, bx, wl + 1, flip=True)
        F.sprite(a, bx, wl - 84, flip=True)
        # workers on the quay waiting, then hauling the first block ashore
        pts = []
        for k in range(4):
            x = 14 + k * 22 - c
            if u < 1:
                s = S.sprite("stand")
                F.sprite(s, x + 6, 200 - s.h + 1)
            else:
                s = S.sprite("haul", frame_of(t, 4, 6, k))
                F.sprite(s, x, 200 - s.h + 1, flip=True)
                pts.append((x + 5, 200 - s.h + 14))
        if pts:
            pts.append((bx + 160 - 52, wl - 84 + 62))
            rope(F, sorted(pts), sag=1.0)
        return F.a


@register("boats")
class Boats(PxSet):
    def build(self):
        t1 = self.w(1, "in", lead=0.3)
        t2 = self.w(1, "logbook", lead=0.4)
        t3 = self.w(2, "it", lead=0.3)
        rv = RiverView(t1 + 0.6)
        dig = DigView(t2 - t1 + 0.6, self.w(1, "papyri", lead=0.3) - t1)
        lamp = LampView(t3 - t2 + 0.6)
        cross = CrossingView(self.dur - t3, self.w(2, "giza", lead=0.0) - t3)
        self.shots = [
            Shot(0.0, rv.draw, focus=lambda t: 240.0),
            Shot(t1, lambda t: dig.draw(t - t1), focus=lambda t: 150.0),
            Shot(t2, lambda t: lamp.draw(t - t2), focus=lambda t: 200.0),
            Shot(t3, lambda t: cross.draw(t - t3), focus=lambda t: 200.0),
        ]


# ====================================================================== ramps
class RampClimbView:
    """Low and close: a team drags a block up a mudbrick ramp, the camera rising with them."""

    SLOPE = 0.3

    def __init__(self, secs):
        self.secs = secs
        self.sky = sky("sunset", sun=(420, 70), sun_r=14)
        self.clouds = Clouds(CLOUDS, w=W * 2)
        w, h = 900, 560
        L = Canvas(w, h)
        # the pyramid's stepped flank behind
        pyramid_core(L, 700, 520, 420, 60, 4, ridge_dx=-200, lit=("l4", "l5"), sh=("l3", "l4"))
        # the ramp: a mudbrick body with timber cross-beams on its surface
        top = lambda x: int(520 - x * self.SLOPE)  # noqa: E731
        for x in range(w):
            y0 = top(x)
            L.rect(x, y0, x + 1, h, "j2")
            L.px(x, y0, "j3")
            L.px(x, y0 + 1, "d4")
            for y in range(y0 + 6, h, 6):
                L.px(x, y, "j1")
            if x % 14 == 0:
                for y in range(y0 + 7, h, 12):
                    L.vline(x + (y // 6) % 2 * 7, y, y + 5, "j1")
            if x % 26 == 0:
                L.rect(x, y0 - 1, x + 3, y0 + 1, "w2")
        self.top = top
        self.L = L
        self.heave = Heave(secs + 1, v=9)
        self.blk = block_sprite(40, 26, 6)

    def draw(self, t):
        d = self.heave(t)
        bx = 120 + d
        ox = int(bx - 110)
        oy = int(self.top(ox + 240) - 200)
        F = self.sky.copy()
        self.clouds.draw(F, int(t * 2))
        F.paste(self.L, ox, oy)
        gy = self.top(int(bx)) - oy
        sx = int(bx) - ox
        F.rect(sx - 4, gy - 4, sx + 50, gy, "w2")
        F.hline(sx - 4, sx + 49, gy - 4, "w3")
        F.sprite(self.blk, sx, gy - 4 - self.blk.h + 1)
        pts = [(sx + 46, gy - 12)]
        for k in range(4):
            x = int(bx) + 64 + k * 24
            gyk = self.top(x + 12) - oy
            a = S.sprite("haul", int(d / 3.2 + k * 1.3) % 4)
            F.sprite(a, x - ox, gyk - a.h + 1)
            pts.append((x - ox + 22, gyk - a.h + 14))
        rope(F, pts, sag=0.5)
        return F.a


class RampIdeaView:
    """The half-built pyramid and the three leading ideas for its ramps, each drawn in turn."""

    CX, BASE, HALF, CH = 240, 230, 160, 3

    def __init__(self, secs, mode, t_build=0.0):
        self.secs, self.mode, self.tb = secs, mode, t_build
        self.sky = sky("day", sun=(70, 50), sun_r=11)
        self.clouds = Clouds(cloud_specs_fixed(61), w=W * 2)
        L = Canvas(W)
        L.paste(far_land(W, "day", 61))
        L.paste(sand(W, H, HOR, np.random.default_rng(61), "t", ripples=150))
        self.n = 26
        self.top = pyramid_core(L, self.CX, self.BASE, self.HALF, self.n, self.CH, ridge_dx=26)
        self.hw = self.HALF - self.n * 1.05 * self.CH
        for bx in (40, 56, 48, 400, 416):
            L.rect(bx, 222 - (8 if bx == 48 else 0), bx + 14, 230 - (8 if bx == 48 else 0), "l5")
            L.hline(bx, bx + 13, 222 - (8 if bx == 48 else 0), "l6")
        self.base = L
        self.pyr = poly_mask(W, H, [(self.CX - self.HALF, self.BASE), (self.CX - self.hw, self.top),
                                    (self.CX + self.hw, self.top), (self.CX + self.HALF, self.BASE)])
        self.path = self.ramp_path()

    def ramp_path(self):
        cx, b, t, hw, H0 = self.CX, self.BASE, self.top, self.hw, self.HALF
        if self.mode == "straight":
            return [(20, b), (cx - hw + 4, t)]
        if self.mode == "zigzag":
            pts, n = [], 4
            for i in range(n + 1):
                y = b - (b - t) * i / n
                half = H0 - (H0 - hw) * i / n
                x = cx - half * 0.8 if i % 2 == 0 else cx + 12
                pts.append((x, y))
            return pts
        if self.mode == "spiral":
            pts, n = [], 4
            for i in range(n + 1):
                y = b - (b - t) * i / n
                half = H0 - (H0 - hw) * i / n
                x = cx - half if i % 2 == 0 else cx + half
                pts.append((x, y))
            return pts
        return []

    def draw_ramp(self, F, u):
        pts = self.path
        if not pts:
            return
        segs = list(zip(pts, pts[1:]))
        total = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in segs)
        left = total * u
        m = np.zeros((H, W), bool)
        for (x0, y0), (x1, y1) in segs:
            ln = math.hypot(x1 - x0, y1 - y0)
            if left <= 0:
                break
            f = min(1.0, left / ln)
            xe, ye = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
            if self.mode == "straight":
                m |= poly_mask(W, H, [(x0, y0), (xe, ye), (xe, self.BASE), (x0, self.BASE)])
            else:
                m |= poly_mask(W, H, [(x0, y0 - 5), (xe, ye - 5), (xe, ye + 1), (x0, y0 + 1)])
                if self.mode == "spiral" and f >= 1:
                    # the ramp wraps out of sight round the corner: a lip at the silhouette
                    m |= poly_mask(W, H, [(x1 - 3, y1 - 6), (x1 + (4 if x1 > self.CX else -4), y1 - 4),
                                          (x1 + (4 if x1 > self.CX else -4), y1 + 1), (x1, y1 + 1)])
            left -= ln
        F.fill(m, "j2")
        rows = (np.arange(H)[:, None] % 4 == 0) * np.ones((1, W), bool)
        F.fill(m & rows, "j1")
        edge = m & ~np.roll(m, 1, axis=0)
        F.fill(edge, "d5")
        F.fill(outline_of(m) & ~np.roll(m, -1, axis=0) & np.roll(m, 1, axis=0) | (outline_of(m) & np.roll(m, -1, 0)), "j0")
        return m

    def point_on(self, v):
        pts = self.path
        segs = list(zip(pts, pts[1:]))
        lens = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in segs]
        tot = sum(lens)
        d = (v % 1.0) * tot
        for (a, b), ln in zip(segs, lens):
            if d <= ln:
                f = d / ln
                return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
            d -= ln
        return pts[-1]

    def draw(self, t):
        F = self.sky.copy()
        self.clouds.draw(F, int(t * 2))
        F.paste(self.base)
        if self.mode == "none":
            # ghost outlines of the possibilities blink in turn
            k = int(t * 1.6) % 3
            for mode_i, mode in enumerate(("straight", "zigzag", "spiral")):
                if mode_i != k:
                    continue
                self.mode = mode
                self.path = self.ramp_path()
                pts = self.path
                for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                    n = int(max(abs(x1 - x0), abs(y1 - y0)))
                    for j in range(0, n, 4):
                        xx, yy = x0 + (x1 - x0) * j / n, y0 - 2 + (y1 - y0) * j / n
                        F.rect(int(xx), int(yy), int(xx) + 2, int(yy) + 2, "y3")
                self.mode = "none"
            ptext(F, self.CX, self.top - 34, "?", "n4", "o", anchor="m", k=3, outline=True)
        else:
            u = ease(clamp01((t - self.tb) / 0.9))
            self.draw_ramp(F, u)
            if u >= 1:
                for j in range(6):
                    x, y = self.point_on(j / 6 + t * 0.05)
                    micro(F, int(x), int(y) - 4, (int(t * 6) + j) % 2)
                    if j % 2 == 0:
                        F.rect(int(x) + 4, int(y) - 8, int(x) + 8, int(y) - 4, "l5")
        for j, x in enumerate((self.CX - 30, self.CX - 10, self.CX + 14, self.CX + 30)):
            micro(F, x, self.top, (int(t * 3) + j) % 2)
        return F.a


class HatnubView:
    """The steep ramp found in 2018 at the Hatnub alabaster quarry: a ramp climbing a gully, with a
    staircase alongside and rows of post holes. Later, in use: posts in the holes and ropes run round
    them, the team walking down the stairs as the block goes up."""

    WW, WH = 900, 620

    def __init__(self, secs, t_stairs=None, t_posts=None, in_use=False):
        self.secs, self.ts, self.tp, self.use = secs, t_stairs, t_posts, in_use
        w, h = self.WW, self.WH
        self.sky = sky("sunset", sun=(400, 60), sun_r=13, glow=0.7)
        L = Canvas(w, h)
        rng = np.random.default_rng(71)
        # the far wall of the gully: pale travertine in beds, darker than the ramp
        for x in range(w):
            top = int(150 - x * 0.14 + 12 * math.sin(x * 0.027) + 5 * math.sin(x * 0.09))
            L.rect(x, top, x + 1, h, "c2")
            L.px(x, top, "c4")
            L.px(x, top + 1, "c3")
        for y in range(40, h, 9):
            for x in range(0, w, 3):
                if rng.random() < 0.5 and L.m[y, x]:
                    L.hline(x, x + 2, y, "c1")
        for _ in range(260):
            x, y = int(rng.integers(0, w)), int(rng.integers(60, h))
            if L.m[y, x]:
                L.hline(x, x + int(rng.integers(2, 7)), y, "c3")
        self.y_of = lambda x: 580 - (x - 60) * 0.62  # noqa: E731   ramp surface
        # ramp body: rubble and stone, its surface lit
        for x in range(40, 860):
            y0 = int(self.y_of(x))
            L.rect(x, y0, x + 1, h, "l4")
            L.px(x, y0, "l7")
            L.px(x, y0 + 1, "l6")
            for y in range(y0 + 8, h, 8):
                L.px(x, y + (x // 11) % 2 * 3, "l3")
        for _ in range(500):
            x = int(rng.integers(40, 860))
            y = int(rng.integers(int(self.y_of(x)) + 4, h))
            L.rect(x, y, x + 3, y + 2, "l3" if rng.random() < 0.6 else "l5")
        # the staircase alongside, in front: treads and risers as a saw-tooth along the slope
        self.steps = []
        for x in range(40, 860, 8):
            y0 = int(self.y_of(x)) + 10
            L.rect(x, y0, x + 8, y0 + 12, "c4")
            L.hline(x, x + 7, y0, "c6")
            L.vline(x, y0, y0 + 11, "c2")
            L.rect(x, y0 + 12, x + 8, h, "l3")
            self.steps.append((x, y0))
        # post holes along the stair flank
        self.holes = []
        for x in range(80, 840, 46):
            y0 = int(self.y_of(x)) + 3
            L.rect(x, y0, x + 5, y0 + 4, "o")
            L.hline(x, x + 4, y0 + 4, "l1")
            self.holes.append((x, y0))
        self.L = L
        self.blk = block_sprite(34, 22, 5, stone="c")
        self.heave = Heave(secs + 1, v=7)

    def cam(self, t):
        if self.use:
            return 360, 150
        u = ease(t / self.secs)
        return int(20 + 400 * u), int(330 - 300 * u)

    def draw(self, t):
        ox, oy = self.cam(t)
        F = self.sky.copy()
        F.paste(self.L, ox, oy)
        if self.ts is not None and t > self.ts and not self.use:
            if frame_of(t, 2, 4) == 0:
                for x, y in self.steps:
                    F.hline(x - ox, x + 9 - ox, y - oy, "y3")
        if self.tp is not None and t > self.tp and not self.use:
            if frame_of(t, 2, 4) == 0:
                for x, y in self.holes:
                    F.rect(x - 1 - ox, y - 1 - oy, x + 6 - ox, y - oy, "y3")
        if self.use:
            # posts standing in the holes
            for x, y in self.holes:
                F.rect(x - ox, y - 12 - oy, x + 5 - ox, y + 3 - oy, "w2")
                F.vline(x + 4 - ox, y - 12 - oy, y + 2 - oy, "w1")
                F.hline(x - ox, x + 4 - ox, y - 12 - oy, "w4")
            d = self.heave(t)
            bxw = 420 + d * 0.85
            byw = self.y_of(bxw)
            sx, sy = int(bxw) - ox, int(byw) - oy
            F.rect(sx - 3, sy - 4, sx + 40, sy, "w2")
            F.sprite(self.blk, sx, sy - 4 - self.blk.h + 1)
            post = next((p for p in self.holes if p[0] > bxw + 80), self.holes[-1])
            px, py = post[0] + 2 - ox, post[1] - 10 - oy
            pts = [(sx + 38, sy - 14), (px, py)]
            figs = []
            for k in range(4):
                hx = int(post[0] - 40 - k * 26 - d * 0.85 * 0.6 + 60)
                hy = int(self.y_of(hx)) + 14
                a = S.sprite("haul", int(d / 3.2 + k * 1.3) % 4)
                figs.append((a, hx - ox, hy - a.h + 1 - oy))
                pts.append((hx - ox + 5, hy - a.h + 14 - oy))
            rope(F, pts[:2], sag=0.0)
            rope(F, [pts[1]] + pts[2:], sag=0.6)
            for a, x, y in figs:
                F.sprite(a, x, y, flip=True)
        return F.a


# ====================================================================== workers
def tint(a, ramp=("e0", "e1", "j2", "j3", "p2", "p3", "p4")):
    """Recolour a frame into one warm ramp by brightness (an old-postcard look for the myth)."""
    lum = a[..., 0] * 0.3 + a[..., 1] * 0.59 + a[..., 2] * 0.11
    cols = np.array([C[c] for c in ramp], np.uint8)
    idx = np.clip((lum / 256 * len(ramp)).astype(int), 0, len(ramp) - 1)
    return cols[idx]


class MythView:
    """The old story: slaves under the whip, in a faded tint, stamped MYTH on the word."""

    def __init__(self, secs, t_stamp):
        self.secs, self.ts = secs, t_stamp
        self.hv = HaulView(secs + 2, pour_t=0.0, overseer=False)

    def draw(self, t):
        hv = self.hv
        a = hv.draw(t + 1.0)
        F = Canvas(W, H)
        F.a[:] = a
        c = hv.cam(t + 1.0)
        d = int(hv.heave(t + 1.0))
        k = frame_of(t, 2, 3)
        wp = S.sprite("whip", k)
        x = hv.team[-1] + d - c + 40
        F.sprite(wp, x, GY - wp.h + 1, flip=True)
        hx, hy = x + 28 - (16 if k else 10), GY - wp.h + (12 if k else 3)
        if k:
            F.line(hx, hy, hx - 22, hy + 6, "w1")
            F.line(hx - 22, hy + 6, hx - 30, hy + 14, "w1")
        else:
            F.line(hx, hy, hx + 6, hy - 14, "w1")
            F.line(hx + 6, hy - 14, hx + 16, hy - 10, "w1")
        out = Canvas(W, H)
        out.a[:] = tint(F.a)
        if t > self.ts:
            kk = 5 if t - self.ts < 0.08 else 4
            s = "MYTH"
            m = text_mask(s, kk)
            mw, mh = m.shape[1], m.shape[0]
            x0, y0 = W // 2 - mw // 2, 70 - mh // 2
            ink = ~checker(mh, mw) | (np.random.default_rng(3).random((mh, mw)) < 0.8)
            for dx in range(-8, mw + 8):
                for b in (0, 1):
                    out.px(x0 + dx, y0 - 8 + b, "z2")
                    out.px(x0 + dx, y0 + mh + 7 - b, "z2")
            for dy in range(-8, mh + 8):
                for b in (0, 1):
                    out.px(x0 - 8 + b, y0 + dy, "z2")
                    out.px(x0 + mw + 7 - b, y0 + dy, "z2")
            blit_mask(out, m & ink, x0, y0, "z2")
        return out.a


class TownView:
    """The workers' town: mudbrick houses, bakeries with their ovens going, a pen of cattle and sheep."""

    WW = 980

    def __init__(self, secs, t_bake, t_cattle):
        self.secs, self.tb, self.tc = secs, t_bake, t_cattle
        w = self.WW
        self.sky = sky("day", sun=(400, 40), sun_r=12)
        self.clouds = Clouds(cloud_specs_fixed(81), w=W * 2)
        far = Canvas(W + 200)
        far.paste(far_land(W + 200, "day", 81))
        far_pyramid(far, 150, 186, 70, 88, "l6", "l4")
        far_pyramid(far, 290, 186, 60, 74, "l6", "l4")
        self.far = far
        L = sand(w, H, 196, np.random.default_rng(81), "t", ripples=200)
        # houses along a street
        rng = np.random.default_rng(82)
        x = 0
        while x < 440:
            hw = int(rng.integers(40, 70))
            hh = int(rng.integers(30, 48))
            y1 = 206
            L.rect(x, y1 - hh, x + hw, y1, "j2")
            L.hline(x, x + hw - 1, y1 - hh, "j3")
            L.hline(x, x + hw - 1, y1 - hh + 1, "d5")
            L.vline(x, y1 - hh, y1 - 1, "j1")
            for yy in range(y1 - hh + 5, y1, 5):
                L.hline(x + 1, x + hw - 1, yy, "j1")
            dx = x + hw // 2 - 4
            L.rect(dx, y1 - 18, dx + 9, y1, "o")
            L.rect(dx + 1, y1 - 17, dx + 8, y1, "j0")
            L.rect(x + 6, y1 - hh + 8, x + 11, y1 - hh + 12, "o")
            x += hw + int(rng.integers(2, 10))
        # bakery yard: low wall, ovens
        L.rect(450, 196, 700, 200, "j2")
        L.hline(450, 699, 196, "j3")
        self.ovens = [480, 540, 600, 660]
        for ox in self.ovens:
            m = poly_mask(w, H, [(ox - 14, 232), (ox - 12, 218), (ox - 6, 212), (ox + 6, 212), (ox + 12, 218),
                                 (ox + 14, 232)])
            L.fill(m, "j2")
            L.fill(m & (np.arange(w)[None, :] < ox - 4) * np.ones((H, 1), bool), "j1")
            L.fill(outline_of(m), "j0")
            L.rect(ox - 4, 224, ox + 5, 232, "o")
        # bread moulds stacked
        for k in range(6):
            bx = 700 + k * 7
            L.fill(poly_mask(w, H, [(bx, 236), (bx + 3, 226), (bx + 6, 236)]), "j3")
        # animal pen
        L.rect(760, 214, 975, 216, "w2")
        for fx in range(760, 976, 14):
            L.rect(fx, 206, fx + 2, 238, "w2")
            L.px(fx, 206, "w4")
        L.rect(760, 230, 975, 232, "w2")
        self.L = L

    def cam(self, t):
        u = ease(clamp01((t - 0.3) / max(0.5, self.tc + 0.6)))
        return int((self.WW - W) * u)

    def draw(self, t):
        c = self.cam(t)
        F = self.sky.copy()
        self.clouds.draw(F, int(t * 2))
        F.paste(self.far, int(c * 0.3))
        F.paste(self.L, c)
        for i, ox in enumerate(self.ovens):
            sx = ox - c
            if -40 < sx < W + 40:
                fr = frame_of(t, 2, 6, i)
                F.px(sx - 1 + fr, 228, "f3")
                F.px(sx + 1, 229, "f2")
                F.px(sx, 230, "f4" if fr else "f3")
                smoke(F, sx + 2, 210, t + i * 0.7, n=5)
                b = S.sprite("baker", frame_of(t, 2, 3, i))
                F.sprite(b, sx + 14, 240 - b.h + 1)
        # people in the street
        for k in range(5):
            x = int((k * 130 + t * 16 * (1 if k % 2 else -1)) % 520) - 40 - c % 520
            x = (int(k * 130 + t * 16 * (1 if k % 2 else -1)) % (self.WW + 80)) - 40 - c
            a = S.sprite("walk" if k % 3 else "carry", frame_of(t, 4, 8, k))
            F.sprite(a, x, 222 - a.h + 1, flip=k % 2 == 0)
        # cattle and sheep in the pen
        for k, (ax, ay, kind) in enumerate(((780, 226, "cow"), (830, 236, "cow"), (880, 224, "sheep"),
                                             (900, 234, "sheep"), (930, 226, "cow"), (850, 222, "sheep"))):
            wob = int(2 * math.sin(t * 0.8 + k))
            if kind == "cow":
                a = S.sprite("cow", frame_of(t, 2, 1, k))
            else:
                a = S.sprite("sheep")
            F.sprite(a, ax + wob - c, ay - a.h + 1, flip=k % 2 == 1)
        return F.a


class TeamsView:
    """Organised gangs marching out to the site in step, each behind its standard."""

    def __init__(self, secs):
        self.secs = secs
        self.sky = sky("day", sun=(80, 40), sun_r=11)
        self.clouds = Clouds(cloud_specs_fixed(91), w=W * 2)
        self.far = far_land(W * 2, "day", 91)
        far_pyramid(self.far, 600, 186, 80, 76, "l6", "l4")
        self.ground = sand(W * 3, H, HOR, np.random.default_rng(91), "t", ripples=300)

    def draw(self, t):
        F = self.sky.copy()
        self.clouds.draw(F, int(t * 2))
        F.paste(self.far, int(t * 4) % W)
        F.paste(self.ground, int(t * 22) % (W * 2))
        for r, gy in enumerate((214, 244)):
            x0 = 30 + r * 40
            # standard bearer
            a = S.sprite("walk", frame_of(t, 4, 8, r))
            sx = x0 + 6 * 30
            F.vline(sx + 12, gy - 60, gy - 20, "w1")
            F.rect(sx + 13, gy - 60, sx + 27, gy - 50, ("z2", "b3", "y2")[r])
            F.hline(sx + 13, sx + 26, gy - 60, ("z3", "b4", "y3")[r])
            F.sprite(a, sx, gy - a.h + 1)
            for k in range(6):
                a = S.sprite("walk", frame_of(t, 4, 8, 0))
                F.sprite(a, x0 + k * 30, gy - a.h + 1)
        return F.a


class FieldsView:
    """Farmers come in from the fields for their shift while others head home; a scribe tallies them."""

    def __init__(self, secs):
        self.secs = secs
        self.sky = sky("day", sun=(420, 40), sun_r=11)
        self.clouds = Clouds(cloud_specs_fixed(101), w=W * 2)
        L = Canvas(W)
        L.paste(far_land(W, "day", 101))
        L.paste(sand(W, H, HOR, np.random.default_rng(101), "t", ripples=150))
        # green fields on the left, crop rows; the site on the right
        m = poly_mask(W, H, [(0, 186), (200, 186), (150, 270), (0, 270)])
        L.fill(m, "v3")
        rows = (np.arange(H)[:, None] % 4 == 0) * np.ones((1, W), bool)
        L.fill(m & rows, "v2")
        L.fill(m & ((np.arange(H)[:, None] % 4) == 1) * np.ones((1, W), bool) & checker(H, W), "v4")
        far_palms(L, [10, 60, 120, 170], 186, "v2", "w1", np.random.default_rng(1))
        L.paste(build_site_pyramid(W + 120), 60, 30)
        L.rect(0, 212, W, 230, "t4")
        L.hline(0, W - 1, 212, "t3")
        self.L = L

    def draw(self, t):
        F = self.sky.copy()
        self.clouds.draw(F, int(t * 2))
        F.paste(self.L)
        count = 0
        for k in range(8):
            x = int((k * 70 + t * 18) % 560) - 60
            a = S.sprite("walk", frame_of(t, 4, 8, k))
            F.sprite(a, x, 228 - a.h + 1)
            count += 1 if (k * 70 + t * 18) // 560 >= 0 and x > 300 else 0
        for k in range(5):
            x = W + 40 - int((k * 100 + t * 14) % 560)
            a = S.sprite("walk", frame_of(t, 4, 8, k + 2))
            F.sprite(a, x, 214 - a.h + 1, flip=True)
        # scribe tallying at his board
        sc = S.sprite("scribe", frame_of(t, 2, 3))
        F.sprite(sc, 330, 252 - sc.h + 1)
        F.rect(356, 222, 410, 246, "w1")
        F.rect(358, 224, 408, 244, "p3")
        n = min(25, int(t * 2.2))
        for i in range(n):
            g, j = divmod(i, 5)
            x = 362 + g * 9 + j * 2
            if j < 4:
                F.vline(x, 228, 234, "o")
            else:
                F.line(x - 8, 233, x, 229, "e1")
        return F.a


class GraffitiView:
    """Inside the pyramid by torchlight: the gangs' names daubed in red on the blocks."""

    WW = 900

    def __init__(self, secs, t1, t2):
        self.secs, self.t1, self.t2 = secs, t1, t2
        w = self.WW
        L = Canvas(w, H, fill="x2")
        rng = np.random.default_rng(111)
        for row, y in enumerate(range(0, H, 54)):
            x = -int(rng.integers(0, 60))
            while x < w:
                bw = int(rng.integers(90, 150))
                strata(L, x, y, x + bw, y + 54, seed=int(rng.integers(0, 999)), lit="x4", base="x3", dark="x2",
                       joint="x0")
                L.hline(x, x + bw - 1, y + 53, "x0")
                x += bw
        self.L = L
        self.g1 = (150, 186)
        self.g2 = (640, 170)

    def graffito(self, F, x, y, u, rng_seed, c="e2"):
        rng = np.random.default_rng(rng_seed)
        n = int(26 * u)
        # a cartouche ring and signs inside, then a line of signs after it
        ring = [(x + int(14 * math.cos(a)), y + int(30 * math.sin(a))) for a in np.linspace(0, 2 * math.pi, 40)]
        for i, (px, py) in enumerate(ring):
            if i < n * 2:
                F.rect(px, py, px + 2, py + 2, c)
        if u > 0.5:
            for k in range(4):
                gy = y - 20 + k * 10
                F.rect(x - 5, gy, x + 6, gy + 3, c)
                F.px(x - 5 + (k * 3) % 10, gy + 5, c)
        for k in range(int(10 * u)):
            gx = x + 26 + k * 12
            for j in range(int(rng.integers(3, 6))):
                F.rect(gx + int(rng.integers(0, 8)), y - 14 + int(rng.integers(0, 28)), gx + 2 + int(rng.integers(0, 8)),
                       y - 12 + int(rng.integers(0, 28)), c)

    def cam(self, t):
        u = ease(clamp01((t - (self.t2 - 1.4)) / 1.2))
        return int(40 + (self.WW - W - 40) * u)

    def draw(self, t):
        c = self.cam(t)
        F = Canvas(W, H)
        F.paste(self.L, c)
        u1 = clamp01(t / max(0.5, self.t1))
        self.graffito(F, self.g1[0] - c, self.g1[1], u1, 1)
        self.graffito(F, self.g2[0] - c, self.g2[1], 1.0, 2)
        # the painter working on the first name
        if c < 200:
            pk = frame_of(t, 2, 4) if u1 < 1 else 0
            p = S.sprite("paint", pk)
            F.sprite(p, self.g1[0] - 24 - c, 244 - p.h + 1)
            F.rect(self.g1[0] - 50 - c, 236, self.g1[0] - 42 - c, 244, "j2")
            F.hline(self.g1[0] - 50 - c, self.g1[0] - 43 - c, 236, "e2")
        # torch on the wall
        tx = 380 - c
        F.rect(tx - 1, 140, tx + 2, 160, "w1")
        flame(F, tx, 136, t)
        fl = int(2 * math.sin(t * 11) + 1.5 * math.sin(t * 17.3))
        light_pool(F, max(-60, tx), 150, 230 + fl, steps=2, ring=80, sy=1.3)
        if t > self.t1:
            ptext(F, self.g1[0] + 70 - c, 120, "FRIENDS OF KHUFU", "n4", "o", anchor="m", outline=True, k=2,
                  n=typed_n(t, self.t1, 24))
        if t > self.t2:
            ptext(F, self.g2[0] + 70 - c, 104, "DRUNKARDS OF MENKAURE", "n4", "o", anchor="m", outline=True, k=2,
                  n=typed_n(t, self.t2, 24))
        return F.a


# ====================================================================== takeaway and end
class MagicView:
    """Night at the site. A block twitches with 'magic' and drops; a flying saucer tries its beam,
    fails, and leaves."""

    def __init__(self, secs, t_magic, t_alien):
        self.secs, self.tm, self.ta = secs, t_magic, t_alien
        self.site = SiteView(secs, "night", pan=(20, 20))
        self.blk = block_sprite(30, 20, 5)

    def draw(self, t):
        F = Canvas(W, H)
        F.a[:] = self.site.draw(t)
        bx, gy = 200, 232
        lift = 0
        if self.tm < t < self.tm + 0.9:
            u = (t - self.tm) / 0.9
            lift = int(6 * math.sin(u * math.pi)) if u < 0.8 else 0
            rng = np.random.default_rng(int(t * 12))
            for _ in range(6):
                F.px(bx + int(rng.integers(-6, 40)), gy - int(rng.integers(0, 34)), "y3")
        if self.ta < t:
            u = t - self.ta
            if u < 1.4:
                lift = (1 if frame_of(t, 2, 12) else 0) if 0.5 < u < 1.3 else 0
        if self.tm + 0.7 < t < self.tm + 1.3:
            puff(F, bx + 15, gy, t - self.tm - 0.72, 0.6, ("l5", "l4", "l3"), 4)
        F.sprite(self.blk, bx, gy - self.blk.h + 1 - lift)
        if self.ta < t:
            u = t - self.ta
            ufo = S.sprite("ufo")
            if u < 0.5:
                x = int(520 - (520 - bx) * ease(u / 0.5))
                y = int(-20 + 110 * ease(u / 0.5))
            elif u < 1.4:
                x, y = bx, 90 + (1 if frame_of(t, 2, 6) else 0)
            else:
                v = (u - 1.4) / 0.6
                x, y = int(bx - 300 * v * v), int(90 - 140 * v * v)
            if 0.5 <= u < 1.3:
                beam = poly_mask(W, H, [(x + 10, y + 10), (x + 20, y + 10), (bx + 42, gy), (bx - 12, gy)])
                fl = frame_of(t, 2, 10)
                shift(F.a, beam & (checker(H, W) if fl else ~checker(H, W)), 2)
                F.fill(beam & outline_of(~beam) & checker(H, W), "u1")
            F.sprite(ufo, x, y)
            for k in range(3):
                F.px(x + 7 + k * 8, y + 7, "u2" if frame_of(t, 3, 10, k) == 0 else "u0")
        return F.a


class FinalView:
    """Sunset. The gilded capstone goes on, and the Great Pyramid is finished."""

    def __init__(self, secs, t_cap):
        self.secs, self.tc = secs, t_cap
        self.sky = sky("sunset", sun=(100, 150), sun_r=16)
        self.clouds = Clouds(CLOUDS, w=W * 2)
        L = Canvas(W)
        L.paste(far_land(W, "sunset", 121))
        m = pyramid_smooth(L, 280, 214, 150, 180, ridge_dx=30, cap=False)
        case_texture(L, m, 5)
        far_pyramid(L, 80, 208, 40, 48, "l5", "l3")
        L.paste(sand(W, H, 210, np.random.default_rng(121), "d", ripples=150))
        self.L = L
        self.apex = (280, 214 - 180)

    def draw(self, t):
        F = self.sky.copy()
        self.clouds.draw(F, int(t * 1.5))
        birds(F, t, FLOCK)
        F.paste(self.L)
        ax, ay = self.apex
        u = ease(clamp01(t / max(0.3, self.tc)))
        cy = int(ay - 60 + 60 * u)
        cap = poly_mask(W, H, [(ax, cy), (ax - 9, cy + 11), (ax + 9, cy + 11)])
        F.fill(cap, "y2")
        F.fill(cap & (np.arange(W)[None, :] < ax) * np.ones((H, 1), bool), "y1")
        F.px(ax, cy, "y3")
        if u < 1:
            # ropes and a little gang on the top platform guide it down
            F.vline(ax, max(0, cy - 40), cy - 1, "r1")
        else:
            g = t - self.tc
            r = int(min(14, 4 + g * 20))
            if g < 1.6:
                for dx, dy in ((0, -1), (1, 0), (-1, 0), (1, -1), (-1, -1)):
                    for k in range(4, r, 2):
                        F.px(ax + dx * k, cy + 3 + dy * k, "y3" if k < r - 2 else "s9")
        for j in range(12):
            x = 150 + j * 22
            jump = 1 if (u >= 1 and frame_of(t, 2, 6, j)) else 0
            micro(F, x, 226 - jump, frame_of(t, 2, 4, j))
        return F.a


@register("ramps")
class Ramps(PxSet):
    def build(self):
        t1 = self.w(1, "nobody", lead=0.3)
        t2 = self.w(1, "straight", lead=0.5)
        t3 = self.w(1, "or", 0, lead=0.2)
        t4 = self.w(1, "or", 1, lead=0.2)
        t5 = self.w(2, "in", lead=0.3)
        t6 = self.w(3, "there's", lead=0.3)
        climb = RampClimbView(t1 + 0.6)
        none = RampIdeaView(t2 - t1 + 0.6, "none")
        straight = RampIdeaView(t3 - t2 + 0.6, "straight", 0.1)
        zig = RampIdeaView(t4 - t3 + 0.6, "zigzag", 0.1)
        spiral = RampIdeaView(t5 - t4 + 0.6, "spiral", 0.1)
        hat = HatnubView(t6 - t5 + 0.6, self.w(2, "staircases", lead=0.1) - t5, self.w(2, "post", lead=0.1) - t5)
        use = HatnubView(self.dur - t6, in_use=True)
        self.shots = [Shot(0.0, climb.draw, focus=lambda t: 200.0)]
        for t0, v, fx in ((t1, none, 240.0), (t2, straight, 200.0), (t3, zig, 240.0), (t4, spiral, 240.0),
                          (t5, hat, 240.0), (t6, use, 240.0)):
            self.shots.append(Shot(t0, (lambda v, t0: lambda t: v.draw(t - t0))(v, t0), focus=(lambda f: lambda t: f)(fx)))


@register("workers")
class Workers(PxSet):
    def build(self):
        t1 = self.w(0, "not", lead=0.3)
        t2 = self.w(1, "near", lead=0.3)
        t3 = self.w(2, "they", lead=0.3)
        t4 = self.w(2, "farmers", lead=0.6)
        t5 = self.w(3, "the", lead=0.3)
        crew = HaulView(t1 + 0.6, pour_t=0.0)
        myth = MythView(t2 - t1 + 0.6, self.w(0, "story", lead=0.1) - t1)
        town = TownView(t3 - t2 + 0.6, self.w(1, "bakeries") - t2, self.w(1, "cattle", lead=0.6) - t2)
        teams = TeamsView(t4 - t3 + 0.6)
        fields = FieldsView(t5 - t4 + 0.6)
        graf = GraffitiView(self.dur - t5, self.w(3, "friends", lead=0.1) - t5, self.w(3, "drunkards", lead=0.1) - t5)
        self.shots = [Shot(0.0, lambda t: crew.draw(t + 4.0), focus=lambda t: 250.0)]
        for t0, v, fx in ((t1, myth, 260.0), (t2, town, 240.0), (t3, teams, 200.0), (t4, fields, 300.0),
                          (t5, graf, 200.0)):
            self.shots.append(Shot(t0, (lambda v, t0: lambda t: v.draw(t - t0))(v, t0), focus=(lambda f: lambda t: f)(fx)))


@register("takeaway")
class Takeaway(PxSet):
    def build(self):
        t1 = self.w(1, "organised", lead=0.5)
        t2 = self.w(1, "copper", lead=0.2)
        t3 = self.w(1, "wet", lead=0.2)
        t4 = self.w(1, "boats", lead=0.2)
        t5 = self.w(1, "ramps", lead=0.2)
        t6 = self.w(1, "one", lead=0.3)
        magic = MagicView(t1 + 0.6, self.w(0, "magic", lead=0.2), self.w(0, "aliens", lead=0.3))
        teams = TeamsView(3.0)
        cut = CutView(4.0, 99.0)
        haul = HaulView(12.0, pour_t=0.0)
        river = RiverView(3.0)
        ramp = RampIdeaView(3.0, "straight", -1.0)
        final = FinalView(self.dur - t6, self.w(1, "time", lead=0.0) - t6)
        self.shots = [Shot(0.0, magic.draw, focus=lambda t: 220.0)]
        for t0, fn, fx in ((t1, lambda t: teams.draw(t - t1 + 0.5), 200.0),
                           (t2, lambda t: cut.draw(t - t2 + 1.0), 240.0),
                           (t3, lambda t: haul.draw(t - t3 + 8.0), 250.0),
                           (t4, lambda t: river.draw(t - t4 + 1.0), 240.0),
                           (t5, lambda t: ramp.draw(t - t5 + 1.0), 200.0),
                           (t6, lambda t: final.draw(t - t6), 280.0)):
            self.shots.append(Shot(t0, fn, focus=(lambda f: lambda t: f)(fx)))


@register("end")
class EndPx(common.EndCard):
    """The end card in the hand-made look: a starry night over the three pyramids."""

    def build(self):
        L = sky("night", sun=None)
        stars(L, np.random.default_rng(9), 0)
        moon(L, 380, 60, 12)
        land = Canvas(W)
        far_pyramid(land, 150, 214, 120, 140, "q2", "q0", rim="q4")
        far_pyramid(land, 300, 214, 80, 90, "q2", "q0", rim="q4")
        far_pyramid(land, 410, 214, 40, 44, "q2", "q0")
        land.paste(sand(W, H, 210, np.random.default_rng(9), "d", ripples=100))
        shift(land.a, land.m & (np.arange(H)[:, None] >= 210) * np.ones((1, W), bool), -4)
        self.bg = L
        self.land = land
        self.rng_seed = 9
        self.shots = [Shot(0.0, self.draw)]

    def draw(self, t):
        F = self.bg.copy()
        stars(F, np.random.default_rng(self.rng_seed), 110, t)
        F.paste(self.land)
        return F.a
