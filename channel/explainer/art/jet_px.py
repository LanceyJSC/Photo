"""How a jet engine works, in the hand-made pixel look (see pxkit for the rules).

The star is `Turbofan`: a side cutaway of a modern high-bypass engine, drawn column by column from a few
radius profiles (nacelle, bypass duct, core casing, hub). Blade rows spin as moving stripes, air moves as
little dashes coloured by temperature, and any part can be lit while the rest dims. Planes are drawn
once into sprites (`airliner`, `turboprop`), at 1x for wide shots and in half-size scenes shown at 2x.
"""
from __future__ import annotations

import math

import numpy as np

from . import common
from .engine import Shot, lerp_box, register, zoom_box
from .pxkit import (SKY_KINDS, C, Canvas, Clouds, H, W, checker, clamp01, cloud_specs, ease, ease_out,
                    ellipse_mask, grid, micro, moon, poly_mask, puff, shift, sky, smoke, stars, sun_disc)
from .pxscene import FPS, PxSet, frame_of, outline_of, ptext, text_w, typed_n

SKY_KINDS.setdefault("morning", ["a2", "a3", "a4", "a5", "a6", "s7", "s8"])
SKY_KINDS.setdefault("high", ["q2", "a0", "a1", "a2", "a3", "a4", "a5"])

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 + 1 / 32


def up(a, k):
    return a if k == 1 else a.repeat(k, 0).repeat(k, 1)


def label(F, x, y, s, c="n4", k=1, n=None, anchor="m"):
    ptext(F, x, y, s, c, "o", anchor, k=k, n=n, outline=True)


def bayer(h, w):
    return np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]


def mix(a: Canvas, b: Canvas, u):
    """Ordered-dither cross-fade between two canvases of the same size."""
    if u <= 0:
        return a.copy()
    if u >= 1:
        return b.copy()
    out = a.copy()
    m = bayer(a.h, a.w) < u
    out.a[m] = b.a[m]
    out.m |= m & b.m
    return out


def rgba(L: Canvas):
    return np.dstack([L.a, (L.m * 255).astype(np.uint8)])


def pointer(F: Canvas, x, y, tx, ty, s, c="n4", n=None, line="n4"):
    """A label at (tx, ty) with a leader line to (x, y)."""
    F.line(x, y, tx, ty + (8 if ty < y else -2), line)
    F.rect(x - 1, y - 1, x + 2, y + 2, line)
    label(F, tx, ty, s, c, 1, n=n)


def arrow(F: Canvas, x0, y, x1, c="y3", th=3, head=6):
    """A fat horizontal arrow from x0 to x1 (either direction)."""
    d = 1 if x1 > x0 else -1
    xs = x1 - d * head
    a, b = sorted((x0, xs))
    F.rect(a, y - th // 2, b + 1, y - th // 2 + th, c)
    for k in range(head):
        xx = xs + d * k
        hh = head - k
        F.vline(xx, y - hh, y + hh - (1 if th % 2 == 0 else 0), c)
    F.fill(outline_of(_mask_of(F, c, x0, x1, y, head)), "o")


def _mask_of(F, c, x0, x1, y, head):
    m = np.zeros((F.h, F.w), bool)
    a, b = sorted((int(x0), int(x1)))
    y0, y1 = max(0, y - head - 1), min(F.h, y + head + 2)
    sub = np.all(F.a[y0:y1, max(0, a):b + 1] == C[c], axis=-1)
    m[y0:y1, max(0, a):b + 1] = sub
    return m


def varrow(F: Canvas, x, y0, y1, c="y3", th=3, head=6):
    """A fat vertical arrow from y0 to y1."""
    d = 1 if y1 > y0 else -1
    ys = y1 - d * head
    a, b = sorted((y0, ys))
    F.rect(x - th // 2, a, x - th // 2 + th, b + 1, c)
    for k in range(head):
        yy = ys + d * k
        hh = head - k
        F.hline(x - hh, x + hh, yy, c)


# ====================================================================== the turbofan
class Turbofan:
    """Side cutaway of a high-bypass turbofan, nose to the left. (x0, cy): front lip and centre line;
    s: scale (1.0 is about 350 px long). All the parts are radius profiles r(x) sampled per column."""

    PARTS = ("fan", "lpc", "hpc", "comb", "hpt", "lpt", "exh", "bypass", "lp_shaft", "hp_shaft")

    def __init__(self, x0=64, cy=136, s=1.0, bg=None):
        self.x0, self.cy, self.s = x0, cy, s
        n = int(380 * s) + 2
        u = np.arange(n) / s                                  # engine units per column

        def prof(pts):
            xs, rs = zip(*pts)
            return np.interp(u, xs, rs) * s

        self.u = u
        self.n = n
        self.nac_out = prof([(0, 80), (8, 86), (60, 90), (180, 86), (250, 74), (251, 0)])
        self.nac_in = prof([(0, 78), (12, 76), (60, 74), (180, 70), (250, 64), (251, 0)])
        self.cowl = prof([(58, 0), (60, 34), (72, 40), (130, 44), (240, 40), (330, 30), (331, 0)])
        self.rc = prof([(62, 36), (96, 32), (110, 30), (200, 20), (204, 30), (244, 30), (246, 22),
                        (262, 24), (316, 34), (330, 28), (331, 0)])
        self.rh = prof([(62, 22), (96, 24), (110, 16), (200, 14), (204, 10), (244, 10), (246, 14),
                        (262, 16), (316, 18), (330, 14), (350, 0)])
        self.spin = prof([(18, 0), (24, 6), (34, 12), (46, 16), (62, 20), (63, 0)])
        # x ranges (engine units) of each part, for highlighting and the camera
        self.span = {"fan": (30, 56), "lpc": (62, 98), "hpc": (108, 202), "comb": (202, 246),
                     "hpt": (246, 264), "lpt": (264, 318), "exh": (318, 360), "bypass": (56, 252)}
        self.stages = {"lpc": [66, 76, 86], "hpc": [112 + 9 * k for k in range(10)],
                       "hpt": [248, 256], "lpt": [268 + 10 * k for k in range(5)]}
        self.fan_x = 40
        self.bg = bg
        self._static()
        rng = np.random.default_rng(1)
        self.bp = [(float(rng.random()), float(rng.random())) for _ in range(150)]      # bypass air
        self.cp = [(float(rng.random()), float(rng.random())) for _ in range(90)]       # core air
        self.ip = [(float(rng.random()), float(rng.random())) for _ in range(60)]       # intake air

    # -- geometry helpers
    def X(self, u):
        return self.x0 + u * self.s

    def col(self, u):
        return int(round(u * self.s))

    def r(self, name, u):
        a = getattr(self, name)
        i = min(self.n - 1, max(0, self.col(u)))
        return a[i]

    def box(self, part, z=None, pad=10):
        """A camera box framing a part."""
        a, b = self.span[part]
        cx = self.X((a + b) / 2)
        w = (b - a) * self.s + 2 * pad
        z = z or max(1.0, min(2.6, W / (w * 1.6)))
        return zoom_box(cx, self.cy - (8 if part != "bypass" else 0) * self.s, z)

    def _band(self, r0, r1, xs=None):
        """Mask of the region between radius profiles r0 and r1 (both halves)."""
        m = np.zeros((H, W), bool)
        ys = np.arange(H)[:, None]
        cols = range(self.n) if xs is None else range(max(0, self.col(xs[0])), min(self.n, self.col(xs[1])))
        for i in cols:
            x = self.x0 + i
            if not 0 <= x < W:
                continue
            a, b = r0[i] if np.ndim(r0) else r0, r1[i] if np.ndim(r1) else r1
            if b <= a:
                continue
            col = ((ys[:, 0] > self.cy - b) & (ys[:, 0] <= self.cy - a)) | \
                  ((ys[:, 0] >= self.cy + a) & (ys[:, 0] < self.cy + b))
            m[:, x] = col
        return m

    def _static(self):
        L = Canvas(W, H)
        s = self.s
        zero = np.zeros(self.n)
        ys = np.arange(H)[:, None]
        # bypass duct and core path, coloured by what the air is doing there
        self.m_intake = self._band(self.spin, self.nac_in, (2, 62)) & ~self._band(self.cowl, self.nac_in, (58, 62))
        L.fill(self.m_intake, "b4")
        self.m_bypass = self._band(self.cowl, self.nac_in, (52, 252))
        L.fill(self.m_bypass, "b3")
        self.m_core = self._band(self.rh, self.rc, (60, 352))
        core_col = np.zeros((H, W), object)
        for part, c in (("lpc", "b3"), ("hpc", "b4"), ("comb", "f2"), ("hpt", "f2"), ("lpt", "f1"), ("exh", "z2")):
            a, b = self.span[part]
            L.fill(self.m_core & self._xmask(a, b), c)
        # gradient: the compressor gets lighter (hotter) toward the back
        hp = self.m_core & self._xmask(150, 202)
        L.fill(hp & checker(H, W), "b5")
        # walls: nacelle, core casing (between core path and cowl), hub drum
        self.m_nac = self._band(self.nac_in, self.nac_out)
        L.fill(self.m_nac, "c4")
        top = self.m_nac & (ys < self.cy)
        L.fill(top & ~np.roll(self.m_nac, 1, 0), "c6")
        L.fill(self.m_nac & ~top & ~np.roll(self.m_nac, -1, 0), "c2")
        self.m_case = self._band(self.rc, self.cowl, (60, 332))
        L.fill(self.m_case, "m3")
        L.fill(self.m_case & ~np.roll(self.m_case, 1, 0) & (ys < self.cy), "m4")
        L.fill(self.m_case & ~np.roll(self.m_case, -1, 0) & (ys > self.cy), "m2")
        self.m_hub = self._band(zero, self.rh, (60, 352))
        L.fill(self.m_hub, "m2")
        for part in ("lpc", "hpc", "hpt", "lpt"):                 # rotor discs
            for u in self.stages[part]:
                i = self.col(u + 1)
                x = int(self.X(u + 1))
                L.vline(x, self.cy - self.rh[i], self.cy + self.rh[i], "m1")
                L.vline(x + 1, self.cy - self.rh[i], self.cy + self.rh[i], "m3")
        L.fill(self._band(zero, np.full(self.n, 10 * s), (60, 330)), "m0")
        # spinner
        self.m_spin = self._band(zero, self.spin, (16, 64))
        L.fill(self.m_spin, "m3")
        L.fill(self.m_spin & (ys < self.cy - 3 * s), "m4")
        # shafts: the LP shaft runs the whole length; the HP shaft is a tube around it
        self.m_lps = self._band(zero, np.full(self.n, 3 * s), (46, 318))
        self.m_hps = self._band(np.full(self.n, 4 * s), np.full(self.n, 8 * s), (108, 264))
        L.fill(self.m_lps, "m4")
        L.fill(self.m_hps, "m3")
        L.fill(self.m_hps & ~np.roll(self.m_hps, 1, 0) & (ys < self.cy), "m4")
        # combustor liner and fuel nozzles
        a, b = self.span["comb"]
        for side in (-1, 1):
            for uu in range(a + 2, b - 2):
                i = self.col(uu)
                rr0, rr1 = self.rh[i] + 3 * s, self.rc[i] - 3 * s
                for rr in (rr0, rr1):
                    L.px(self.x0 + i, self.cy + side * rr, "m3")
            i = self.col(a + 3)
            L.rect(self.x0 + i - 2, self.cy + side * (self.rh[i] + self.rc[i]) / 2 - 1,
                   self.x0 + i + 2, self.cy + side * (self.rh[i] + self.rc[i]) / 2 + 2, "m4")
        # outlines
        solid = self.m_nac | self.m_case | self.m_hub | self.m_spin
        self.m_bypass |= self.m_intake
        L.fill(outline_of(solid) & ~solid & ~self.m_core & ~self.m_bypass, "o")
        self.L = L
        self.regions = {p: self._xmask(*self.span[p]) & (self.m_core | self.m_hub | self.m_case)
                        for p in ("lpc", "hpc", "comb", "hpt", "lpt", "exh")}
        self.regions["bypass"] = self.m_bypass
        self.regions["fan"] = self._xmask(*self.span["fan"]) & (ys > self.cy - 80 * s) & (ys < self.cy + 80 * s)
        self.regions["lp_shaft"] = self.m_lps
        self.regions["hp_shaft"] = self.m_hps
        self.m_all = solid | self.m_core | self.m_bypass

    def _xmask(self, a, b):
        m = np.zeros((H, W), bool)
        x0, x1 = int(self.X(a)), int(self.X(b))
        m[:, max(0, x0):max(0, min(W, x1))] = True
        return m

    # -- moving parts
    def _blade_row(self, F, u, r0, r1, phase, w=2, c=("m4", "m2")):
        x = int(self.X(u))
        for side in (-1, 1):
            for rr in range(int(r0), int(r1)):
                k = int(rr + side * phase * 6) // 3 % 2
                y = self.cy + side * rr
                for dx in range(w):
                    F.px(x + dx, y, c[k])

    def draw_parts(self, F, t, lp=1.0, hp=1.0, lit=None, fan_c=("m4", "m1")):
        s = self.s
        lp_ph, hp_ph = t * 3.0 * lp, t * 6.0 * hp
        # fan blades: wide and chunky
        fx = int(self.X(self.fan_x))
        for side in (-1, 1):
            for rr in range(int(14 * s), int(self.r("nac_in", self.fan_x) - 1)):
                k = int(rr + side * lp_ph * 6) // 4 % 2
                y = self.cy + side * rr
                tw = int(14 * s * (1 - 0.5 * rr / (74 * s)))          # blades taper toward the tip
                F.hline(fx - tw // 2, fx + tw // 2, y, fan_c[k])
        # spinner swirl
        for k in range(2):
            a = (lp_ph * 1.3 + k * math.pi) % (2 * math.pi)
            yy = self.cy + int(math.sin(a) * 10 * s)
            if math.cos(a) > 0:
                F.hline(int(self.X(36)), int(self.X(48)), yy, "c6")
        for part, ph in (("lpc", lp_ph), ("hpc", hp_ph), ("hpt", hp_ph), ("lpt", lp_ph)):
            for u in self.stages[part]:
                i = self.col(u + 1)
                self._blade_row(F, u, self.rh[i] + 1, self.rc[i], ph, w=max(1, int(2 * s)))
                if part in ("lpc", "hpc"):                         # fixed vanes behind each rotor
                    j = self.col(u + 5)
                    xv = int(self.X(u + 5))
                    for side in (-1, 1):
                        F.vline(xv, self.cy + side * (self.rh[j] + 1), self.cy + side * (self.rc[j] - 1), "m3")

    def draw_flame(self, F, t, k=1.0, start=None):
        """The steady flame in the combustor. k scales it; start: lighting-up time (spark, then flame)."""
        a, b = self.span["comb"]
        s = self.s
        rng = np.random.default_rng(int(t * 12))
        for side in (-1, 1):
            i = self.col(a + 4)
            ym = self.cy + side * (self.rh[i] + self.rc[i]) / 2
            ln = int((b - a - 8) * s * k)
            for d in range(ln):
                spread = 1 + int(d * 0.35)
                for yy in range(-spread, spread + 1):
                    if rng.random() < 0.25:
                        continue
                    hot = d / max(1, ln)
                    c = "f4" if hot < 0.25 and abs(yy) < 2 else ("f3" if hot < 0.6 else "f2")
                    F.px(self.X(a + 5) + d, ym + yy, c)

    def draw_air(self, F, t, bypass=1.0, core=1.0, intake=1.0, speed=1.0, out_to=W + 20, hot=True,
                 reverse=0.0):
        s = self.s
        T = t * speed
        # intake: dashes converging into the fan face
        for k, (u, ph) in enumerate(self.ip[:int(60 * intake)]):
            p = (T * 0.6 + ph) % 1.0
            x = self.X(-60 + 96 * p)
            rr = (u * 1.6 - 0.8) * 90 * s * (1 - 0.15 * p)
            F.hline(int(x), int(x) + 2, int(self.cy + rr), "b5")
        # bypass: around the core, out the back and beyond
        nb = int(len(self.bp) * bypass)
        for u, ph in self.bp[:nb]:
            p = (T * 0.5 + ph) % 1.0
            uu = 44 + p * 300
            x = self.X(uu)
            if x > out_to:
                continue
            i = min(self.n - 1, self.col(min(uu, 251)))
            side = 1 if u > 0.5 else -1
            v = (u * 2) % 1.0
            if uu < 252:
                rr = self.cowl[i] + 1 + v * (self.nac_in[i] - self.cowl[i] - 2)
            else:
                rr = self.cowl[min(self.n - 1, self.col(uu))] + 1 + v * 22 * s
            if reverse > 0 and uu > 200:
                # the cascades: air turns out and forward through the side of the nacelle
                k2 = (uu - 200) / 100
                x = self.X(200 - 120 * k2 * reverse + (1 - reverse) * (uu - 200))
                rr = self.nac_out[self.col(200)] + 40 * k2 * reverse + (1 - reverse) * (rr - self.nac_out[self.col(200)])
            F.hline(int(x), int(x) + 3, int(self.cy + side * rr), "b5" if uu < 252 else "b4")
        # core: slower through the compressor, quick after the flame
        nc = int(len(self.cp) * core)
        for u, ph in self.cp[:nc]:
            p = (T * 0.35 + ph) % 1.0
            # time spent: compressor 55%, combustor 15%, turbine+exhaust 30%
            if p < 0.55:
                uu = 62 + (202 - 62) * (p / 0.55)
            elif p < 0.7:
                uu = 202 + 44 * ((p - 0.55) / 0.15)
            else:
                uu = 246 + 160 * ((p - 0.7) / 0.3)
            x = self.X(uu)
            if x > out_to:
                continue
            side = 1 if u > 0.5 else -1
            v = (u * 2) % 1.0
            if uu < 340:
                i = self.col(uu)
                rr = self.rh[i] + 1 + v * max(1, self.rc[i] - self.rh[i] - 2)
            else:
                rr = (4 + v * 22) * s
            if not hot:
                c = "b5"
            elif uu < 150:
                c = "n4"
            elif uu < 202:
                c = "n3"
            elif uu < 262:
                c = "f4"
            elif uu < 320:
                c = "f3"
            else:
                c = "f2"
            F.hline(int(x), int(x) + (1 if uu < 202 else 3), int(self.cy + side * rr), c)

    def draw(self, t, F=None, lit=None, lp=1.0, hp=1.0, flame=1.0, air=1.0, bypass=1.0, core=1.0,
             intake=1.0, speed=1.0, dim=2, shafts=None, hot=True, reverse=0.0):
        F = (self.bg.copy() if self.bg is not None else Canvas(W, H, fill="q1")) if F is None else F
        F.paste(self.L)
        if shafts:
            for name, c in shafts.items():
                F.fill(self.m_lps if name == "lp" else self.m_hps, c)
        self.draw_parts(F, t, lp, hp)
        if flame > 0:
            self.draw_flame(F, t, flame)
        if air > 0:
            self.draw_air(F, t, bypass * air, core * air, intake * air, speed, hot=hot, reverse=reverse)
        if lit:
            keep = np.zeros((H, W), bool)
            for p in lit:
                keep |= self.regions[p]
            F.darken(~keep, dim)
        return F

    # -- the outside: a white cowling over the whole thing
    def exterior(self):
        if getattr(self, "_ext", None) is not None:
            return self._ext
        L = Canvas(W, H)
        zero = np.zeros(self.n)
        ys = np.arange(H)[:, None]
        nac = self._band(zero, self.nac_out, (0, 251))
        core = self._band(zero, self.cowl, (240, 332))
        plug = self._band(zero, self.rh, (320, 352))
        L.fill(plug, "m2")
        L.fill(plug & (ys < self.cy - 2), "m3")
        L.fill(core, "m3")
        L.fill(core & (ys < self.cy - 10 * self.s), "m4")
        L.fill(core & (ys > self.cy + 18 * self.s), "m2")
        L.fill(nac, "c4")
        L.fill(nac & (ys < self.cy - 40 * self.s), "c5")
        L.fill(nac & (ys < self.cy - 70 * self.s), "c6")
        L.fill(nac & (ys > self.cy + 50 * self.s), "c3")
        L.fill(nac & (ys > self.cy + 76 * self.s), "c2")
        stripe = nac & (np.abs(ys - (self.cy + 20 * self.s)) < 4 * self.s)
        L.fill(stripe, "b2")
        # the intake lip seen edge-on
        x = int(self.X(0))
        L.rect(x, self.cy - self.nac_out[0], x + max(2, int(3 * self.s)), self.cy + self.nac_out[0], "m1")
        L.fill(outline_of(nac | core | plug) & ~(nac | core | plug), "o")
        self._ext = L
        return L


# ====================================================================== people and planes
def crew(phase=0, still=False):
    """Ground crew in a hi-vis jacket and cap."""
    from .pxvictorian import vic
    return vic("man", phase, "cap", ("f", "F", "Y"), still)


def _airliner_canvas(gear=True, rev=0, light=False):
    L = Canvas(180, 60)
    m_fus = poly_mask(180, 60, [(14, 21), (160, 21), (166, 22), (170, 25), (172, 29), (171, 33), (167, 37),
                               (160, 39), (60, 39), (30, 36), (14, 28), (10, 23)])
    m_fin = poly_mask(180, 60, [(14, 22), (38, 22), (22, 1), (12, 1)])
    m_stab = poly_mask(180, 60, [(6, 25), (34, 25), (32, 28), (8, 28)])
    m_wing = poly_mask(180, 60, [(80, 33), (120, 35), (110, 38), (74, 37)])
    m_pyl = poly_mask(180, 60, [(104, 36), (124, 36), (120, 40), (108, 40)])
    m_nac = poly_mask(180, 60, [(100, 39), (128, 38), (131, 41), (131, 48), (128, 51), (100, 50), (96, 46),
                               (96, 43)])
    ys = np.arange(60)[:, None]
    L.fill(m_stab, "c4")
    L.fill(m_fin, "b2")
    L.fill(m_fin & (ys < 6), "b3")
    L.fill(m_fin & poly_mask(180, 60, [(20, 22), (30, 22), (18, 8)]), "b4")
    L.fill(m_fus, "c5")
    L.fill(m_fus & (ys < 23), "c6")
    L.fill(m_fus & (ys > 34), "c3")
    L.fill(m_fus & ((ys == 31) | (ys == 32)), "b2")
    for x in range(30, 156, 4):                                # cabin windows
        L.px(x, 26, "b0")
        L.px(x, 27, "b1")
    L.rect(158, 25, 165, 28, "b0")                            # cockpit
    L.hline(158, 164, 25, "b3")
    for dx in (36, 150):                                       # doors
        L.vline(dx, 23, 33, "c3")
        L.vline(dx + 5, 23, 33, "c3")
    L.fill(m_wing, "m3")
    L.fill(m_wing & (ys < 35), "c4")
    L.fill(m_pyl, "c4")
    L.fill(m_nac, "c5")
    L.fill(m_nac & (ys > 46), "c3")
    L.fill(m_nac & (ys == 44), "b2")
    L.rect(129, 40, 131, 50, "m1")                            # intake lip
    L.rect(94, 42, 97, 48, "m2")                               # exhaust cone
    if rev > 0:                                                # reverser sleeve slid back: cascades show
        L.rect(108, 39, 108 + rev, 51, "m1")
        for y in range(40, 51, 2):
            L.hline(108, 107 + rev, y, "m3")
    solid = m_fus | m_fin | m_stab | m_wing | m_nac | m_pyl
    L.fill(outline_of(solid) & ~solid, "o")
    if gear:
        for gx, gw in ((90, 4), (160, 3)):
            L.vline(gx, 39 if gx > 150 else 38, 53, "m2")
            L.fill(ellipse_mask(180, 60, gx, 55, gw, gw), "m0")
            L.fill(ellipse_mask(180, 60, gx, 55, 1, 1), "m3")
    if light:
        L.fill(m_fus & (ys < 30), "c6")
    return L


_PLANES = {}


def airliner(gear=True, rev=0):
    """A generic twin-engine airliner, side on, nose right; 180x60, wheels touch y=58."""
    k = (gear, rev)
    if k not in _PLANES:
        _PLANES[k] = rgba(_airliner_canvas(gear, rev))
    return _PLANES[k]


def nav_lights(F: Canvas, x, y, t):
    """Beacon on the belly and the strobe on the tail of an airliner drawn at (x, y)."""
    if int(t * 2) % 2 == 0:
        F.px(x + 80, y + 40, "z3")
        F.px(x + 22, y + 1, "z3")
    if int(t * 3) % 3 == 0:
        F.px(x + 9, y + 24, "n4")


def turboprop(t, gear=False):
    """A high-wing turboprop, side on, nose right; 160x56, props spinning."""
    L = Canvas(160, 56)
    m_fus = poly_mask(160, 56, [(16, 20), (140, 18), (148, 20), (153, 24), (155, 29), (152, 33), (146, 35),
                               (40, 36), (22, 31), (12, 24)])
    m_fin = poly_mask(160, 56, [(14, 21), (36, 20), (26, 2), (16, 2)])
    m_tee = poly_mask(160, 56, [(8, 2), (34, 2), (32, 5), (10, 5)])
    m_wing = poly_mask(160, 56, [(70, 15), (112, 14), (110, 18), (72, 19)])
    m_nac = poly_mask(160, 56, [(96, 17), (124, 18), (128, 21), (126, 26), (100, 25), (94, 21)])
    ys = np.arange(56)[:, None]
    L.fill(m_fin, "z2")
    L.fill(m_fin & (ys < 8), "z1")
    L.fill(m_tee, "c4")
    L.fill(m_fus, "c5")
    L.fill(m_fus & (ys < 22), "c6")
    L.fill(m_fus & (ys > 31), "c3")
    L.fill(m_fus & (ys == 28), "z2")
    for x in range(36, 132, 5):
        L.px(x, 24, "b0")
        L.px(x, 25, "b1")
    L.rect(140, 22, 148, 25, "b0")
    L.fill(m_wing, "c4")
    L.fill(m_nac, "c5")
    L.fill(m_nac & (ys > 23), "c3")
    L.rect(127, 20, 132, 25, "m3")                             # spinner
    solid = m_fus | m_fin | m_tee | m_wing | m_nac
    L.fill(outline_of(solid) & ~solid, "o")
    # the propeller: a blurred disc with one blade caught by the eye
    ck = checker(56, 160)
    for y in range(4, 42):
        for x in (132, 133, 134):
            if ck[y, x] and (x == 133 or 8 < y < 38):
                L.px(x, y, "m4" if (y + int(t * 40)) % 7 > 1 else "m2")
    ph = t * 9
    yb = 22 + int(18 * math.sin(ph))
    L.vline(133, min(22, yb), max(22, yb), "m1")
    if gear:
        L.vline(70, 35, 46, "m2")
        L.fill(ellipse_mask(160, 56, 70, 48, 3, 3), "m0")
        L.vline(140, 35, 46, "m2")
        L.fill(ellipse_mask(160, 56, 140, 48, 2, 2), "m0")
    return rgba(L)


def puff_trail(F, x, y, t, n=8, c=("a6", "a5")):
    """Shimmer of hot exhaust behind an engine at (x, y)."""
    for k in range(n):
        u = ((t * 2 + k / n) % 1.0)
        xx = x - u * 40
        yy = y + math.sin(u * 9 + k) * 2
        if checker(H, W)[int(yy) % H, int(xx) % W]:
            F.px(xx, yy, c[0] if u < 0.5 else c[1])


# ====================================================================== shared views
def fan_face(F: Canvas, cx, cy, r, ang, n=18, blur=0.0, spinner=0.22, lip=0.08, twist=0.55):
    """The fan seen head-on: n swept blades, a spinner with a swirl, the white intake lip round it.
    blur 0..1 fades the blades into a dithered disc, as they do when spinning fast."""
    x0, x1 = int(cx - r * (1 + lip) - 2), int(cx + r * (1 + lip) + 3)
    y0, y1 = int(cy - r * (1 + lip) - 2), int(cy + r * (1 + lip) + 3)
    ys, xs = np.mgrid[max(0, y0):min(F.h, y1), max(0, x0):min(F.w, x1)]
    if ys.size == 0:
        return
    dx, dy = xs - cx, ys - cy
    rho = np.hypot(dx, dy)
    th = np.arctan2(dy, dx)
    loc = ((th - ang - twist * rho / r) * n / (2 * math.pi)) % 1.0
    disc = rho <= r
    blade = disc & (loc < 0.62)
    if blur > 0:
        th_ = bayer(F.h, F.w)[ys, xs]
        blur_zone = disc & (rho > r * spinner)
        blade = np.where(blur_zone & (th_ < blur), th_ < 0.55, blade)
    sub = F.a[max(0, y0):min(F.h, y1), max(0, x0):min(F.w, x1)]
    msub = F.m[max(0, y0):min(F.h, y1), max(0, x0):min(F.w, x1)]
    def put(mask, c):
        sub[mask] = C[c]
        msub[mask] = True
    put(disc, "m0")
    put(disc & (rho > r * 0.5) & ~blade, "m1")
    put(blade, "m3")
    put(blade & (loc < 0.2), "m4")
    put(blade & (loc > 0.48), "m2")
    put(disc & (rho > r - 1.5), "m1")
    ring = (rho > r) & (rho <= r * (1 + lip))
    put(ring, "c5")
    put(ring & (dy < -r * 0.3), "c6")
    put(ring & (dy > r * 0.5), "c3")
    put((rho > r * (1 + lip)) & (rho <= r * (1 + lip) + 1.2), "o")
    sp = rho <= r * spinner
    put(sp, "m4")
    put(sp & (dx + dy > r * spinner * 0.3), "m3")
    swirl = sp & (np.abs(((th - ang * 1.0 + rho / (r * spinner) * 2.2) % math.pi) - 0.3) < 0.22)
    put(swirl, "c6")
    put(sp & (rho > r * spinner - 1), "m2")


class TakeoffView:
    """A morning runway: the airliner rolls, lifts off and climbs away, the camera keeping up."""

    def __init__(self, secs, t_lift=2.5):
        self.secs, self.t_lift = secs, t_lift
        self.S = sky("morning", W, H, horizon=200, sun=(400, 150), sun_r=14)
        rng = np.random.default_rng(3)
        self.clouds = Clouds(cloud_specs(rng, 6, W * 2, 30, 120), w=W * 2)
        far = Canvas(W * 2, H)
        x = 0
        while x < W * 2:                                        # terminal, hangars and a tower, far off
            w = int(rng.integers(30, 90))
            h = int(rng.integers(8, 22))
            far.rect(x, 196 - h, x + w, 197, "a4" if rng.random() < 0.5 else "a5")
            far.hline(x, x + w - 1, 196 - h, "a6")
            x += w + int(rng.integers(4, 30))
        for tx in (140, 700):
            far.rect(tx, 150, tx + 6, 197, "a4")
            far.rect(tx - 5, 142, tx + 11, 152, "a3")
            far.hline(tx - 5, tx + 10, 146, "a6")
        self.far = far
        G = Canvas(W * 2, H)
        G.rect(0, 196, W * 2, H, "v3")
        for y in range(198, H, 5):
            G.hline(0, W * 2 - 1, y, "v2")
        G.rect(0, 212, W * 2, 238, "m2")
        G.hline(0, W * 2 - 1, 212, "c4")
        G.hline(0, W * 2 - 1, 237, "c3")
        for x in range(0, W * 2, 40):
            G.rect(x, 224, x + 20, 226, "c5")
        for x in range(0, W * 2, 24):
            G.px(x, 210, "y3")
            G.px(x, 240, "y3")
        self.G = G

    def draw(self, t):
        F = self.S.copy()
        tl = self.t_lift
        dist = 30 * t + 40 * t * t                                # how far the ground has moved
        self.clouds.draw(F, int(dist * 0.05))
        F.paste(self.far, int(dist * 0.15) % W)
        climb = max(0.0, t - tl)
        dy = 18 * climb * climb + 10 * climb
        F.paste(self.G, int(dist) % W, int(-dy * 0.4))
        gear = climb < 1.2
        spr = airliner(gear)
        x, y = 140, int(226 - 57 - dy * 0.6)
        if climb == 0:
            for k in range(3):                                   # rumble of the wheels
                puff(F, x + 86 - k * 9, 226, (t * 3 + k * 0.3) % 0.6, 0.6, ("c5", "c4", "c3"), 2)
        puff_trail(F, x + 96, y + 45, t)
        F.sprite(spr, x, y)
        return F.a


class NoseView:
    """Half size, at 2x: the airliner nose-on at the gate, two engines under the wings, and a member of
    the ground crew for scale beside the right-hand one."""

    def __init__(self, secs, t_walk=0.2, t_measure=1.5, text=None, t_text=0.3, zoom=False):
        self.secs, self.t_walk, self.t_measure, self.text, self.t_text = secs, t_walk, t_measure, text, t_text
        w, h = W // 2, H // 2
        self.w, self.h = w, h
        L = Canvas(w, h)
        S = sky("day", w, h, horizon=110, sun=None)
        L.paste(S)
        rng = np.random.default_rng(2)
        for x in range(0, w, 3):                              # far terminal glass
            L.vline(x, 70, 100, "a5" if (x // 3) % 2 else "a4")
        L.rect(0, 64, w, 70, "m3")
        L.rect(0, 100, w, h, "m3")                            # the apron
        L.hline(0, w - 1, 100, "m4")
        for y in range(104, h, 6):
            L.hline(0, w - 1, y, "m2")
        L.rect(118, 100, 122, h, "y2")                         # lead-in line
        self.gy = 128
        cx = 120
        # wings with a little dihedral
        for side in (-1, 1):
            m = poly_mask(w, h, [(cx + side * 30, 66), (cx + side * 130, 54), (cx + side * 130, 59),
                                 (cx + side * 30, 73)])
            L.fill(m, "c4")
            L.fill(m & (np.arange(h)[:, None] > 68), "c3")
            L.fill(outline_of(m) & ~m, "o")
        # fuselage, nose on
        m = ellipse_mask(w, h, cx, 40, 42, 44)
        L.fill(m, "c5")
        L.fill(m & (np.arange(h)[:, None] > 60), "c4")
        L.fill(ellipse_mask(w, h, cx - 8, 26, 14, 12) & m, "c6")
        L.fill(outline_of(m) & ~m, "o")
        for side in (-1, 1):                                  # windscreen
            q = poly_mask(w, h, [(cx + side * 4, 12), (cx + side * 26, 16), (cx + side * 28, 24),
                                 (cx + side * 6, 22)])
            L.fill(q, "b0")
            L.fill(q & (np.arange(h)[:, None] < 15), "b2")
        L.vline(cx, 60, self.gy - 6, "m2")                     # nose gear
        L.vline(cx + 1, 60, self.gy - 6, "m3")
        for side in (-1, 1):
            L.rect(cx + side * 3 - (3 if side < 0 else 0), self.gy - 8, cx + side * 3 + (3 if side > 0 else 0),
                   self.gy, "m0")
        self.engines = [(cx - 88, 92), (cx + 88, 92)]
        for ex, ey in self.engines:                           # pylons
            L.rect(ex - 4, 58, ex + 4, ey - 26, "c4")
            L.vline(ex - 4, 58, ey - 27, "o")
            L.vline(ex + 4, 58, ey - 27, "o")
        self.L = L

    def draw(self, t, zoom=0.0):
        F = self.L.copy()
        for ex, ey in self.engines:
            F.fill(ellipse_mask(self.w, self.h, ex, ey + 2, 28, 26), "c3")      # nacelle body below the lip
            fan_face(F, ex, ey, 23, t * 0.6, n=18, lip=0.16)
        # the crew member walks in and stops
        gy = self.gy
        u = clamp01((t - self.t_walk) / 1.6)
        x = int(250 - (250 - 142) * ease_out(u))
        walking = 0 < u < 1
        spr = crew(frame_of(t, 4, 6) if walking else 0, not walking)
        F.sprite(spr, x, gy - spr.h + 1, True)
        if t > self.t_measure:
            ex, ey = self.engines[1]
            k = ease(clamp01((t - self.t_measure) / 0.6))
            top, bot = ey - 23, ey + 23
            ym = int(bot - (bot - top) * k)
            F.vline(ex - 30, ym, bot, "y3")
            F.hline(ex - 33, ex - 27, bot, "y3")
            if k >= 1:
                F.hline(ex - 33, ex - 27, top, "y3")
                label(F, ex - 30, top - 10, "2 M", "y3", 1)
                F.vline(x + 26, gy - spr.h + 1, gy, "n4")
                label(F, x + 26, gy - spr.h - 9, "1.8 M", "n4", 1)
        if self.text:
            label(F, self.w // 2, 3, self.text, "n4", 1, n=typed_n(t, self.t_text, 20))
        return up(F.a, 2)


class RevealView:
    """The cowling dissolves to show the inside; the words light up their parts."""

    def __init__(self, secs, t_open=0.3, cues=(), title=None, t_title=None, bg="high", dim=1):
        self.secs, self.t_open, self.cues, self.title, self.t_title = secs, t_open, cues, title, t_title
        self.dim = dim
        self.E = Turbofan(bg=sky(bg, W, H, horizon=300, sun=None))

    def draw(self, t):
        E = self.E
        lit = None
        txt = []
        for tt, parts, s, x, y in self.cues:
            if t >= tt:
                lit = parts
                txt = [(tt, s, x, y)]
        F = E.draw(t, lit=lit, dim=self.dim)
        u = ease(clamp01((t - self.t_open) / 1.2))
        if u < 1:
            ext = Canvas(W, H)
            ext.a[:] = F.a
            ext.m[:] = True
            ext.paste(E.exterior())
            F = mix(ext, F, u)
        for tt, s, x, y in txt:
            label(F, x, y, s, "y3", 2, n=typed_n(t, tt, 18))
        if self.title and t > self.t_title:
            label(F, W // 2, 12, self.title, "n4", 2, n=typed_n(t, self.t_title, 16))
        return F.a


@register("intro")
class Intro(PxSet):
    def build(self):
        t1 = self.w(0, "two", lead=0.4)
        t2 = self.w(1, "inside", lead=0.3)
        take = TakeoffView(t1 + 0.6, t_lift=1.8)
        nose = NoseView(t2 - t1 + 0.6, t_walk=0.1, t_measure=self.w(0, "wider", lead=0.2) - t1,
                        text="WIDER THAN A PERSON", t_text=self.w(0, "wider", lead=0.2) - t1)
        E = Turbofan()
        cues = [(self.w(1, "squeezed", lead=0.2) - t2, ["lpc", "hpc"], "SQUEEZED", 154, 16),
                (self.w(1, "fire", lead=0.2) - t2, ["comb"], "SET ON FIRE", 254, 16),
                (self.w(1, "blasted", lead=0.2) - t2, ["exh", "lpt"], "BLASTED OUT", 360, 16),
                (self.w(1, "spins", lead=0.2) - t2, ["fan", "lpc", "hpc", "hpt", "lpt", "lp_shaft", "hp_shaft"],
                 "IT ALL SPINS", 240, 16)]
        rev = RevealView(self.dur - t2, t_open=0.2, cues=cues, title=None)
        self.rev = rev
        self.shots = [
            Shot(0.0, take.draw, focus=lambda t: 230.0),
            Shot(t1, lambda t: nose.draw(t - t1), focus=lambda t: 330.0),
            Shot(t2, lambda t: rev.draw(t - t2), focus=lambda t: 250.0),
            Shot(self.dur + 50, lambda t: self.thumb_draw()),
        ]
        self.thumb = (self.dur + 50, (0, 0, 480, 270), 40)

    def thumb_draw(self):
        E = self.rev.E
        F = E.draw(2.0, lit=["comb", "hpt", "lpt"], dim=2)
        return F.a


# ====================================================================== the fan
class FanView:
    """The fan head-on, big: it turns slowly, then winds up; an RPM counter, and shock marks at the tips."""

    def __init__(self, secs, t_name=0.3, t_size=2.0, spin=None, t_rpm=None, t_sound=None):
        self.secs, self.t_name, self.t_size = secs, t_name, t_size
        self.spin, self.t_rpm, self.t_sound = spin, t_rpm, t_sound
        S = sky("day", W, H, horizon=300, sun=None)
        L = Canvas(W, H)
        L.paste(S)
        self.cx, self.cy, self.r = 240, 146, 104
        # the nacelle round the lip, and the wing above
        L.fill(ellipse_mask(W, H, self.cx, self.cy + 6, 128, 124), "c3")
        L.fill(ellipse_mask(W, H, self.cx, self.cy, 126, 122), "c4")
        L.fill(ellipse_mask(W, H, self.cx - 20, self.cy - 40, 80, 60) & ellipse_mask(W, H, self.cx, self.cy, 126, 122),
               "c5")
        self.L = L

    def rpm(self, t):
        if self.spin is None:
            return 40.0
        a, b = self.spin
        return 40 + 3860 * ease(clamp01((t - a) / (b - a)))

    def draw(self, t):
        F = self.L.copy()
        rpm = self.rpm(t)
        # visual turning rate: honest at low speed, then blurred
        ang = getattr(self, "_ang", 0.0)
        ang = t * 0.5 + 3.0 * max(0.0, t - (self.spin[0] if self.spin else 1e9)) ** 2 * 0.2
        blur = clamp01((rpm - 600) / 1800)
        fan_face(F, self.cx, self.cy, self.r, ang, n=18, blur=blur, lip=0.06)
        if self.t_name is not None and t > self.t_name:
            label(F, W // 2, 10, "THE FAN", "n4", 2, n=typed_n(t, self.t_name, 16))
        if self.t_size is not None and t > self.t_size:
            k = ease(clamp01((t - self.t_size) / 0.7))
            x0, x1 = self.cx - self.r, self.cx + self.r
            xm = int(x0 + (x1 - x0) * k)
            y = self.cy
            F.rect(x0, y - 1, xm, y + 2, "y3")
            F.rect(x0, y - 6, x0 + 2, y + 7, "y3")
            if k >= 1:
                F.rect(x1 - 2, y - 6, x1, y + 7, "y3")
            label(F, 420, 120, "ABOUT", "y3", 1, n=typed_n(t, self.t_size, 18))
            label(F, 420, 132, "2 M", "y3", 2, n=typed_n(t, self.t_size + 0.3, 18))
            label(F, 420, 152, "ACROSS", "y3", 1, n=typed_n(t, self.t_size + 0.5, 18))
        if self.t_rpm is not None and t > self.t_rpm:
            label(F, 60, 120, f"{int(rpm)}", "n4", 2)
            label(F, 60, 142, "RPM", "n4", 1)
        if self.t_sound is not None and t > self.t_sound:
            # little shock marks running round the rim
            for k in range(12):
                a = t * 3 + k * math.pi / 6
                for d in range(3):
                    x = self.cx + (self.r + 4 + d * 3) * math.cos(a - d * 0.06)
                    y = self.cy + (self.r + 4 + d * 3) * math.sin(a - d * 0.06)
                    F.px(x, y, "n4" if d == 0 else "b5")
            label(F, W // 2, 10, "TIPS: FASTER THAN SOUND", "y3", 2, n=typed_n(t, self.t_sound, 20))
        return F.a


class BladeView:
    """Half size, at 2x: one fan blade up close, its woven carbon skin, a metal leading edge."""

    def __init__(self, secs, t_text=0.3):
        self.secs, self.t_text = secs, t_text
        w, h = W // 2, H // 2
        self.w, self.h = w, h
        L = Canvas(w, h, fill="m1")
        for y in range(h):                                    # a soft dark backdrop
            if y % 2 == 0:
                L.hline(0, w - 1, y, "m0")
        pts = [(96, 128), (128, 128), (146, 100), (170, 62), (194, 24), (204, 2), (140, 2), (118, 28), (100, 66),
               (90, 100)]
        m = poly_mask(w, h, pts)
        ys, xs = np.mgrid[0:h, 0:w]
        weave = ((xs + ys) // 3 % 2 == 0) ^ ((xs - ys) // 3 % 2 == 0)
        L.fill(m, "m2")
        L.fill(m & weave, "m1")
        L.fill(m & ((xs + ys) % 6 == 0), "m3")
        edge = poly_mask(w, h, [(90, 100), (100, 66), (118, 28), (140, 2), (146, 2), (124, 30), (106, 68),
                                (96, 102), (97, 128), (92, 128)])
        L.fill(edge & m, "m4")
        L.fill(outline_of(m) & ~m, "o")
        L.rect(70, 128, 156, h, "m3")                          # the root in the hub
        L.hline(70, 155, 128, "m4")
        self.L, self.m = L, m

    def draw(self, t):
        F = self.L.copy()
        # a glint running along the blade
        g = (t * 0.6) % 1.6
        ys, xs = np.mgrid[0:self.h, 0:self.w]
        band = self.m & (np.abs((xs - ys * 0.8) - (g * 260 - 60)) < 3)
        F.fill(band, "m4")
        label(F, self.w // 2, 6, "WOVEN CARBON FIBRE", "n4", 1, n=typed_n(t, self.t_text, 18))
        return up(F.a, 2)


@register("fan")
class Fan(PxSet):
    def build(self):
        t1 = self.w(0, "woven", lead=0.6)
        t2 = self.w(1, "at", lead=0.3)
        t3 = self.w(2, "but", lead=0.3)
        face = FanView(t1 + 0.6, t_name=self.w(0, "fan", lead=0.2), t_size=self.w(0, "two", lead=0.2))
        blade = BladeView(t2 - t1 + 0.6, t_text=0.2)
        fast = FanView(t3 - t2 + 0.6, t_name=None, t_size=None, spin=(0.2, self.w(1, "four", lead=0.0) - t2 + 1.0),
                       t_rpm=0.2, t_sound=self.w(1, "tips", lead=0.2) - t2)
        cut = RevealView(self.dur - t3, t_open=-5, cues=[(0.2, ["lpc", "hpc", "comb", "hpt", "lpt", "exh"],
                                                         "ONLY A LITTLE GOES IN", 240, 16)], dim=2)
        self.shots = [
            Shot(0.0, face.draw, focus=lambda t: 240.0),
            Shot(t1, lambda t: blade.draw(t - t1), focus=lambda t: 260.0),
            Shot(t2, lambda t: fast.draw(t - t2), focus=lambda t: 240.0),
            Shot(t3, lambda t: cut.draw(t - t3), focus=lambda t: 250.0),
        ]


# ====================================================================== suck, squeeze, bang, blow
FULL = (0.0, 0.0, float(W), float(H))


class Tour:
    """A cutaway with a moving camera: cues are (t, camera box, lit parts) and the camera eases from one
    box to the next."""

    def __init__(self, E, cues, ease_t=0.7):
        self.E, self.cues, self.ease_t = E, sorted(cues, key=lambda c: c[0]), ease_t

    def state(self, t):
        prev, cur = (0.0, FULL, None), None
        for c in self.cues:
            if t >= c[0]:
                prev, cur = (cur or prev), c
        if cur is None:
            return FULL, None
        u = ease(clamp01((t - cur[0]) / self.ease_t))
        return lerp_box(prev[1], cur[1], u), cur[2]

    def camera(self, t):
        return self.state(t)[0]


class CoreView:
    def __init__(self, secs, words, t_suck, t_squeeze, t_x40, t_bang, t_fuel, t_steady, t_blow):
        self.secs = secs
        self.words = words
        self.E = E = Turbofan(bg=sky("high", W, H, horizon=300, sun=None))
        X, cy = E.X, E.cy
        self.T = Tour(E, [
            (t_suck, zoom_box(X(30), cy, 1.5), ["fan", "bypass"]),
            (t_squeeze, zoom_box(X(150), cy - 6, 1.8), ["lpc", "hpc"]),
            (t_bang, zoom_box(X(226), cy - 6, 2.1), ["comb"]),
            (t_blow, zoom_box(X(330), cy, 1.6), ["hpt", "lpt", "exh"]),
        ])
        self.t = dict(suck=t_suck, squeeze=t_squeeze, x40=t_x40, bang=t_bang, fuel=t_fuel, steady=t_steady,
                      blow=t_blow)

    def camera(self, t):
        return self.T.camera(t)

    def draw(self, t):
        E, T = self.E, self.t
        box, lit = self.T.state(t)
        F = E.draw(t, lit=lit, dim=2, speed=1.0 + (1.0 if t > T["blow"] else 0.0))
        X, cy = E.X, E.cy
        # the four words, before the tour starts
        if t < T["suck"] + 0.4:
            for i, (tw, s, c) in enumerate(zip(self.words, ("SUCK", "SQUEEZE", "BANG", "BLOW"),
                                               ("b5", "n4", "f3", "z3"))):
                if t > tw:
                    label(F, 60 + i * 120, 22, s, c, 2)
        if t > T["suck"]:
            if t < T["squeeze"]:
                label(F, X(30), cy - 64, "SUCK", "b5", 2, n=typed_n(t, T["suck"] + 0.3, 14))
        if T["squeeze"] < t < T["bang"]:
            label(F, X(150), cy - 60, "SQUEEZE", "n4", 2, n=typed_n(t, T["squeeze"] + 0.3, 14))
            if t > T["x40"]:
                k = int(1 + 39 * ease(clamp01((t - T["x40"]) / 1.6)))
                label(F, X(150), cy + 46, f"{k} x THE PRESSURE", "y3", 1)
        if T["bang"] < t < T["blow"]:
            label(F, X(226), cy - 52, "BANG", "f3", 2, n=typed_n(t, T["bang"] + 0.3, 14))
            if t > T["fuel"]:                                  # fuel sprays from the nozzles
                rng = np.random.default_rng(int(t * 20))
                for side in (-1, 1):
                    i = E.col(205)
                    ym = cy + side * (E.rh[i] + E.rc[i]) / 2
                    for _ in range(14):
                        d = rng.random() * 10
                        F.px(X(206) + d, ym + (rng.random() - 0.5) * d * 0.8, "p4")
            if t > T["steady"]:
                label(F, X(226), cy + 38, "A STEADY FLAME", "y3", 1, n=typed_n(t, T["steady"], 18))
        if t > T["blow"]:
            label(F, X(330), cy - 60, "BLOW", "z3", 2, n=typed_n(t, T["blow"] + 0.3, 14))
        return F.a


@register("core")
class Core(PxSet):
    def build(self):
        words = [self.w(0, k, lead=0.1) for k in ("suck", "squeeze", "bang", "blow")]
        v = CoreView(self.dur, words, t_suck=self.w(1, "suck", lead=0.3), t_squeeze=self.w(1, "squeeze", lead=0.3),
                     t_x40=self.w(1, "forty", lead=0.4), t_bang=self.w(2, "bang", lead=0.3),
                     t_fuel=self.w(2, "fuel", lead=0.2), t_steady=self.w(2, "steadily", lead=0.3),
                     t_blow=self.w(3, "blow", lead=0.3))
        self.shots = [Shot(0.0, v.draw, v.camera, focus=lambda t: v.camera(t)[0] / 2 + v.camera(t)[2] / 2)]


# ====================================================================== the turbine and the shafts
def rings(F: Canvas, cx, cy, t, lp=1.0, hp=5.0):
    """The shafts end-on: a slow inner one (blue) inside a fast outer one (orange)."""
    F.fill(ellipse_mask(W, H, cx, cy, 30, 30), "o")
    F.fill(ellipse_mask(W, H, cx, cy, 28, 28), "f2")
    F.fill(ellipse_mask(W, H, cx, cy, 20, 20), "o")
    F.fill(ellipse_mask(W, H, cx, cy, 18, 18), "b3")
    F.fill(ellipse_mask(W, H, cx, cy, 6, 6), "o")
    for r0, r1, a, c in ((20, 28, t * hp, "f4"), (6, 18, t * lp, "b5")):
        for k in range(3):
            aa = a + k * 2 * math.pi / 3
            F.line(cx + r0 * math.cos(aa), cy + r0 * math.sin(aa), cx + r1 * math.cos(aa), cy + r1 * math.sin(aa), c)


class TurbineView:
    def __init__(self, secs, t_turb, t_shaft, t_fan, t_two, t_inner, t_outer):
        self.secs = secs
        self.E = E = Turbofan(bg=sky("high", W, H, horizon=300, sun=None))
        X, cy = E.X, E.cy
        self.T = Tour(E, [(t_turb, zoom_box(X(290), cy - 4, 2.0), ["hpt", "lpt"]),
                          (t_shaft, FULL, ["hpt", "lpt", "lp_shaft"]),
                          (t_fan, FULL, ["hpt", "lpt", "lp_shaft", "fan", "lpc"]),
                          (t_two, FULL, ["hpt", "lpt", "lp_shaft", "fan", "lpc", "hpc", "hp_shaft"])])
        self.tt = dict(turb=t_turb, shaft=t_shaft, fan=t_fan, two=t_two, inner=t_inner, outer=t_outer)

    def camera(self, t):
        return self.T.camera(t)

    def draw(self, t):
        E, T = self.E, self.tt
        box, lit = self.T.state(t)
        shafts = None
        if t > T["two"]:
            shafts = {"lp": "b5", "hp": "f3"}
        F = E.draw(t, lit=lit, dim=2, shafts=shafts)
        X, cy = E.X, E.cy
        if T["shaft"] <= t < T["two"]:                          # the shaft lights up from the back
            k = ease(clamp01((t - T["shaft"]) / 1.4))
            xa = X(318) - (X(318) - X(46)) * k
            F.fill(E.m_lps & E._xmask((xa - E.x0) / E.s, 318), "y3")
        if T["turb"] < t < T["shaft"]:
            label(F, X(290), cy - 58, "TURBINE", "f3", 2, n=typed_n(t, T["turb"] + 0.3, 14))
            label(F, X(290), cy + 46, "SPUN BY THE HOT GAS", "n4", 1, n=typed_n(t, T["turb"] + 1.0, 18))
        if T["fan"] < t < T["two"]:
            label(F, W // 2, 12, "THE EXHAUST TURNS THE FAN", "y3", 2, n=typed_n(t, T["fan"], 20))
        if t > T["two"]:
            label(F, W // 2, 12, "TWO SHAFTS", "n4", 2, n=typed_n(t, T["two"], 16))
            if t > T["inner"]:
                label(F, X(40), 236, "SLOW: FAN", "b5", 1, n=typed_n(t, T["inner"], 18))
                F.hline(X(30), X(98), 228, "b5")
                F.hline(X(264), X(318), 228, "b5")
            if t > T["outer"]:
                label(F, X(150), 40, "FAST: COMPRESSOR", "f3", 1, n=typed_n(t, T["outer"], 18))
                label(F, X(150), 52, "OVER 10000 RPM", "f3", 1, n=typed_n(t, T["outer"] + 0.6, 18))
                F.hline(X(108), X(202), 62, "f3")
                F.hline(X(246), X(264), 62, "f3")
                rings(F, 440, 60, t)
        return F.a


@register("turbine")
class Turbine(PxSet):
    def build(self):
        v = TurbineView(self.dur, t_turb=0.2, t_shaft=self.w(1, "shaft", lead=0.2),
                        t_fan=self.w(1, "fan", lead=0.2), t_two=self.w(2, "two", lead=0.3),
                        t_inner=self.w(2, "inner", lead=0.2), t_outer=self.w(2, "outer", lead=0.2))
        self.shots = [Shot(0.0, v.draw, v.camera, focus=lambda t: (v.camera(t)[0] + v.camera(t)[2]) / 2)]


# ====================================================================== hotter than metal
class HeatView:
    """Half size, at 2x: one turbine blade in a stream of burning gas, a thermometer beside it; then
    what keeps it alive: one crystal, a ceramic coat, and cooling air breathing out of tiny holes."""

    def __init__(self, secs, t_gas=0.4, t_melt=2.0, t_crystal=7.0, t_ceramic=9.0, t_holes=11.0, t_film=13.0):
        self.secs = secs
        self.tt = dict(gas=t_gas, melt=t_melt, crystal=t_crystal, ceramic=t_ceramic, holes=t_holes, film=t_film)
        w, h = W // 2, H // 2
        self.w, self.h = w, h
        L = Canvas(w, h, fill="x0")
        for y in range(0, h, 2):
            L.hline(0, w - 1, y, "x1")
        L.rect(0, 112, w, h, "m1")                             # the disc rim the blade stands on
        L.hline(0, w - 1, 112, "m2")
        self.L = L
        cx = 88
        self.blade = poly_mask(w, h, [(cx - 20, 104), (cx - 23, 62), (cx - 19, 32), (cx - 8, 20), (cx + 8, 18),
                                      (cx + 19, 26), (cx + 22, 56), (cx + 20, 104)])
        self.plat = np.zeros((h, w), bool)
        self.plat[104:112, cx - 30:cx + 31] = True
        self.cx = cx
        rng = np.random.default_rng(3)
        self.holes = [(cx - 18 + 9 * (k % 5), 40 + 14 * (k // 5)) for k in range(25)]
        self.gas = [(float(rng.random()), float(rng.random())) for _ in range(70)]

    def draw(self, t):
        T = self.tt
        F = self.L.copy()
        w, h, cx = self.w, self.h, self.cx
        # hot gas streaming past, bending round the blade
        for u, ph in self.gas:
            x = ((t * 0.9 + ph) % 1.0) * (w + 40) - 20
            y = 8 + u * 100
            if abs(x - cx) < 34 and 18 < y < 112:
                y = y - 10 if y < 60 else y
                if abs(x - cx) < 28:
                    continue
            c = "f4" if u < 0.3 else ("f3" if u < 0.7 else "f2")
            F.hline(int(x), int(x) + 4, int(y), c)
        # the blade, glowing at its edges, shaded as a curved aerofoil
        ys, xs = np.mgrid[0:h, 0:w]
        F.fill(self.plat, "x3")
        F.hline(cx - 30, cx + 30, 104, "x4")
        F.fill(self.blade, "j3")
        F.fill(self.blade & (xs > cx + 6), "j2")
        F.fill(self.blade & (xs < cx - 8) & (xs > cx - 14), "d6")
        F.fill(self.blade & ~np.roll(self.blade, 3, 1), "f3")
        F.fill(self.blade & ~np.roll(self.blade, -2, 1), "f1")
        F.fill(outline_of(self.plat) & ~self.plat & ~self.blade & (ys < 113), "o")
        if t > T["crystal"]:                                   # one crystal: a single, regular lattice
            k = clamp01((t - T["crystal"]) / 0.6)
            lat = self.blade & ((xs + ys) % 6 == 0) & ((xs - ys) % 6 == 0) & (ys < 112 - 90 * (1 - k))
            F.fill(lat, "y3")
        if t > T["ceramic"]:                                    # the ceramic coat thickens round it
            k = int(1 + 2 * clamp01((t - T["ceramic"]) / 0.6))
            coat = np.zeros_like(self.blade)
            for d in range(1, k + 1):
                for dx, dy in ((d, 0), (-d, 0), (0, -d)):
                    coat |= np.roll(np.roll(self.blade, dx, 1), dy, 0)
            coat &= ~self.blade & (ys < 112)
            F.fill(coat, "c5")
        if t > T["holes"]:
            n = int(len(self.holes) * clamp01((t - T["holes"]) / 0.8))
            for hx, hy in self.holes[:n]:
                F.rect(hx, hy, hx + 2, hy + 2, "x0")
                if t > T["film"]:                              # cool air breathes out and runs over the skin
                    for k in range(3):
                        d = ((t * 2 + k / 3 + hx * 0.07) % 1.0) * 10
                        F.hline(hx + 2 + d, hx + 4 + d, hy + 1 - d * 0.2, "b5")
        F.fill(outline_of(self.blade) & ~self.blade & (ys < 112), "o")
        if t > T["film"]:                                      # the film: a cool blue skin round the blade
            k = clamp01((t - T["film"]) / 0.8)
            film = np.zeros_like(self.blade)
            for d in (4, 5):
                for dx, dy in ((d, 0), (-d, 0), (0, -d)):
                    film |= np.roll(np.roll(self.blade, dx, 1), dy, 0)
            film &= ~self.blade & (ys < 104) & ~outline_of(self.blade)
            film &= bayer(h, w) < k * 0.8
            F.fill(film, "b5")
        # the thermometer
        tx, ty0, ty1 = 196, 14, 104
        F.rect(tx - 5, ty0 - 2, tx + 6, ty1 + 2, "o")
        F.rect(tx - 4, ty0 - 1, tx + 5, ty1 + 1, "c5")
        F.fill(ellipse_mask(w, h, tx, ty1 + 6, 9, 9), "o")
        F.fill(ellipse_mask(w, h, tx, ty1 + 6, 8, 8), "z2")
        melt_y = 46
        lvl = ty1 - (ty1 - 26) * ease(clamp01((t - T["gas"]) / 2.0))
        F.rect(tx - 2, int(lvl), tx + 3, ty1 + 1, "z2")
        if t > T["melt"]:
            F.hline(tx - 12, tx + 12, melt_y, "y3")
            label(F, tx - 14, melt_y - 4, "METAL MELTS", "y3", 1, anchor="r")
        if t > T["gas"] + 0.4:
            label(F, tx - 14, int(lvl) - 4, "GAS", "z3", 1, anchor="r")
        steps = [("crystal", "ONE CRYSTAL"), ("ceramic", "CERAMIC COAT"), ("holes", "COOLING HOLES"),
                 ("film", "A FILM OF COOL AIR")]
        cur = None
        for key, s in steps:
            if t > T[key]:
                cur = (key, s)
        if cur:
            label(F, w // 2, 2, cur[1], "n4", 1, n=typed_n(t, T[cur[0]], 18))
        elif t > T["melt"]:
            label(F, w // 2, 2, "HOTTER THAN ITS MELTING POINT", "y3", 1, n=typed_n(t, T["melt"], 22))
        return up(F.a, 2)


@register("heat")
class Heat(PxSet):
    def build(self):
        v = HeatView(self.dur, t_gas=0.3, t_melt=self.w(0, "melting", lead=0.5),
                     t_crystal=self.w(1, "single", lead=0.3), t_ceramic=self.w(1, "ceramic", lead=0.3),
                     t_holes=self.w(1, "holes", lead=0.4), t_film=self.w(1, "wrapping", lead=0.3))
        self.shots = [Shot(0.0, v.draw, focus=lambda t: 200.0)]


# ====================================================================== bypass
class BypassView:
    def __init__(self, secs, t_most, t_ratio, t_thrust, t_core):
        self.secs = secs
        self.E = Turbofan(bg=sky("high", W, H, horizon=300, sun=None))
        self.tt = dict(most=t_most, ratio=t_ratio, thrust=t_thrust, core=t_core)

    def draw(self, t):
        E, T = self.E, self.tt
        X, cy = E.X, E.cy
        if t < T["thrust"]:
            lit = ["bypass", "fan"]
        elif t < T["core"]:
            lit = None
        else:
            lit = ["lpc", "hpc", "comb", "hpt", "lpt", "exh", "lp_shaft", "hp_shaft", "fan"]
        F = E.draw(t, lit=lit, dim=2, core=0.4)
        if T["most"] < t < T["thrust"]:
            label(F, W // 2, 12, "MOST AIR GOES AROUND", "b5", 2, n=typed_n(t, T["most"], 18))
        if T["ratio"] < t < T["thrust"]:
            n = int(clamp01((t - T["ratio"]) / 2.4) * 12)
            for i in range(n):                                # 1 kilo through, 11 around
                x = 240 - 6 * 14 + i * 14
                c = "f3" if i == 0 else "b5"
                F.rect(x, 232, x + 10, 242, "o")
                F.rect(x + 1, 233, x + 9, 241, c)
            if n >= 12:
                label(F, W // 2, 218, "1 THROUGH : 11 AROUND", "n4", 1)
        if t > T["thrust"]:
            k = ease(clamp01((t - T["thrust"]) / 0.8))
            xe = X(252)
            for side in (-1, 1):
                arrow(F, xe + 4, cy + side * 52, xe + 4 + int(110 * k), "b5", th=9, head=10)
            arrow(F, X(352), cy, X(352) + int(36 * k), "f3", th=3, head=5)
            if t < T["core"]:
                label(F, W // 2, 12, "MOST OF THE THRUST", "b5", 2, n=typed_n(t, T["thrust"] + 0.3, 18))
        if t > T["core"]:
            label(F, W // 2, 12, "THE CORE TURNS THE FAN", "f3", 2, n=typed_n(t, T["core"], 18))
        return F.a


class GentleView:
    """An old turbojet (a little air, very fast, very loud) above a modern turbofan (lots of air, gently)."""

    def __init__(self, secs, t_old=0.3, t_new=2.0, t_wide=5.0):
        self.secs, self.t_old, self.t_new, self.t_wide = secs, t_old, t_new, t_wide
        self.S = sky("high", W, H, horizon=300, sun=None)
        self.E = Turbofan(x0=60, cy=192, s=0.46)

    def turbojet(self, F, t, x0=70, cy=74):
        m = poly_mask(W, H, [(x0, cy - 14), (x0 + 160, cy - 16), (x0 + 200, cy - 10), (x0 + 200, cy + 10),
                             (x0 + 160, cy + 16), (x0, cy + 14)])
        F.fill(m, "m3")
        F.fill(m & (np.arange(H)[:, None] < cy - 6), "m4")
        F.fill(m & (np.arange(H)[:, None] > cy + 8), "m2")
        F.rect(x0, cy - 14, x0 + 3, cy + 15, "m1")
        F.fill(outline_of(m) & ~m, "o")
        rng = np.random.default_rng(int(t * 30))
        for k in range(40):                                   # a thin, screaming jet of hot gas
            u = ((t * 2.2 + k / 40) % 1.0)
            x = x0 + 200 + u * 260
            y = cy + (rng.random() - 0.5) * (6 + u * 10)
            F.hline(int(x), int(x) + 6, int(y), "f4" if u < 0.3 else "f3")
        for k in range(4):                                    # noise
            r = ((t * 40 + k * 18) % 72) + 8
            for a in np.linspace(-0.9, 0.9, 16):
                F.px(x0 + 200 + r * math.cos(a) * 1.4, cy + r * math.sin(a), "n4" if k % 2 else "n3")

    def draw(self, t):
        F = self.S.copy()
        if t > self.t_old:
            self.turbojet(F, t)
            label(F, 150, 36, "A LITTLE AIR, VERY FAST", "f3", 1, n=typed_n(t, self.t_old, 20))
            label(F, 420, 48, "LOUD", "n4", 2, n=typed_n(t, self.t_old + 0.8, 12))
        if t > self.t_new:
            self.E.draw(t, F=F, speed=0.6, intake=0.5)
            label(F, 150, 132, "LOTS OF AIR, GENTLY", "b5", 1, n=typed_n(t, self.t_new, 20))
            label(F, 400, 160, "QUIETER", "n4", 1, n=typed_n(t, self.t_new + 0.8, 14))
            label(F, 400, 174, "LESS FUEL", "n4", 1, n=typed_n(t, self.t_new + 1.2, 14))
        if t > self.t_wide:
            label(F, W // 2, 8, "SO THE FANS GOT WIDER", "y3", 2, n=typed_n(t, self.t_wide, 18))
        return F.a


@register("bypass")
class Bypass(PxSet):
    def build(self):
        t2 = self.w(2, "pushing", lead=0.3)
        v = BypassView(t2 + 0.6, t_most=self.w(0, "most", lead=0.3), t_ratio=self.w(0, "every", lead=0.3),
                       t_thrust=self.w(1, "that", lead=0.3), t_core=self.w(1, "core", lead=0.3))
        g = GentleView(self.dur - t2, t_old=self.w(2, "little", lead=0.6) - t2, t_new=self.w(2, "pushing", lead=0.0) - t2 - 0.0 + 0.4,
                       t_wide=self.w(2, "wide", lead=0.6) - t2)
        self.shots = [Shot(0.0, v.draw, focus=lambda t: 240.0), Shot(t2, lambda t: g.draw(t - t2), focus=lambda t: 230.0)]


# ====================================================================== thrust
def cloud_floor(F: Canvas, y, t, seed=1, c=("c6", "c5", "c4")):
    """A sea of cloud tops below a cruising plane, drifting left."""
    h, w = F.a.shape[:2]
    rng = np.random.default_rng(seed)
    bumps = [(float(rng.uniform(0, w * 2)), float(rng.uniform(10, 26)) * w / W) for _ in range(24)]
    off = (t * 30 * w / W) % (w * 2)
    top = np.full(w, float(y))
    xs = np.arange(w)
    for bx, r in bumps:
        cx = (bx - off) % (w * 2) - 40 * w / W
        d = np.clip(r * r - (xs - cx) ** 2, 0, None)
        top = np.minimum(top, y - np.sqrt(d) * 0.5)
    ys = np.arange(h)[:, None]
    m = ys >= top[None, :]
    F.fill(m, c[1])
    F.fill(m & (ys < top[None, :] + 2), c[0])
    F.fill(m & (ys > y + 20), c[2])


class NewtonView:
    def __init__(self, secs, t_back=0.6, t_fwd=2.4):
        self.secs, self.t_back, self.t_fwd = secs, t_back, t_fwd
        self.S = sky("day", W, H, horizon=200, sun=None)

    def draw(self, t):
        F = self.S.copy()
        cloud_floor(F, 210, t)
        x, y = 170, 96 + int(2 * math.sin(t * 1.3))
        ex, ey = x + 96, y + 45
        rng = np.random.default_rng(4)
        for k in range(60):                                  # air thrown back out of the engine
            u = ((t * 1.1 + k / 60) % 1.0)
            spread = (rng.random() - 0.5) * (4 + u * 30)
            F.hline(int(ex - u * 220), int(ex - u * 220) + 4, int(ey + spread), "a7" if u < 0.5 else "a6")
        F.sprite(airliner(False), x, y)
        if t > self.t_back:
            k = ease(clamp01((t - self.t_back) / 0.6))
            arrow(F, ex - 40, ey + 34, ex - 40 - int(120 * k), "b5", th=5, head=8)
            label(F, ex - 110, ey + 46, "AIR THROWN BACK", "b5", 1, n=typed_n(t, self.t_back, 18))
        if t > self.t_fwd:
            k = ease(clamp01((t - self.t_fwd) / 0.6))
            arrow(F, x + 186, y + 30, x + 186 + int(90 * k), "y3", th=5, head=8)
            label(F, x + 230, y + 4, "PLANE PUSHED FORWARD", "y3", 1, n=typed_n(t, self.t_fwd, 18))
        label(F, W // 2, 10, "NEWTON'S THIRD LAW", "n4", 2, n=typed_n(t, 0.2, 18))
        return F.a


class TonnesView:
    """The thrust of one engine as a stack of one-tonne blocks."""

    def __init__(self, secs, t_count=0.6, t_total=6.0):
        self.secs, self.t_count, self.t_total = secs, t_count, t_total
        self.S = sky("high", W, H, horizon=300, sun=None)
        self.E = Turbofan(x0=262, cy=150, s=0.42)

    def draw(self, t):
        F = self.S.copy()
        F.rect(0, 206, W, H, "m2")
        F.hline(0, W - 1, 206, "m3")
        self.E.draw(t, F=F, intake=0.4, speed=1.4)
        F.paste(self.E.exterior())
        F.rect(300, 188, 340, 206, "m1")                        # test stand
        arrow(F, 254, 150, 196, "y3", th=7, head=10)
        label(F, 226, 128, "THRUST", "y3", 1)
        n = int(12 * ease(clamp01((t - self.t_count) / max(0.5, self.t_total - self.t_count))))
        for i in range(n):
            row, colm = divmod(i, 4)
            x = 14 + colm * 44 + (row % 2) * 4
            y = 206 - (row + 1) * 30
            F.rect(x, y, x + 40, y + 28, "o")
            F.rect(x + 1, y + 1, x + 39, y + 27, "m3")
            F.hline(x + 1, x + 38, y + 1, "m4")
            label(F, x + 20, y + 10, "1 T", "n4", 1)
        if n:
            label(F, 104, 70, f"{n} TONNES", "n4", 2)
        label(F, W // 2, 10, "ONE ENGINE AT FULL POWER", "n4", 1, n=typed_n(t, 0.2, 20))
        return F.a


class ReverseView:
    """Half size, at 2x: just after touchdown, the reverser sleeves slide back and blow air forward."""

    def __init__(self, secs, t_open=1.0, t_text=1.2):
        self.secs, self.t_open, self.t_text = secs, t_open, t_text
        w, h = W // 2, H // 2
        self.w, self.h = w, h
        self.S = sky("day", w, h, horizon=120, sun=None)

    def draw(self, t):
        F = self.S.copy()
        w, h = self.w, self.h
        v = 60 * (1 - 0.6 * clamp01((t - self.t_open) / 4.0))
        off = (t * v) % 40
        F.rect(0, 96, w, h, "v3")
        F.rect(0, 112, w, h, "m2")
        F.hline(0, w - 1, 112, "c4")
        for x in range(-40, w + 40, 40):
            F.rect(int(x - off), 122, int(x - off) + 20, 124, "c5")
        rev = int(4 * ease(clamp01((t - self.t_open) / 0.6)))
        spr = airliner(True, rev)
        px, py = 30, 112 - 57
        F.sprite(spr, px, py)
        if rev >= 3:
            rng = np.random.default_rng(int(t * 20))
            for k in range(30):                               # air blown out and forward
                u = ((t * 1.6 + k / 30) % 1.0)
                for side in (-1, 1):
                    x = px + 110 + u * 50
                    y = py + 45 + side * (6 + u * 14) + (rng.random() - 0.5) * 3
                    F.hline(int(x), int(x) + 2, int(y), "c6" if u < 0.4 else "a6")
        if t > self.t_text:
            label(F, w // 2, 4, "THRUST REVERSERS", "n4", 1, n=typed_n(t, self.t_text, 18))
        return up(F.a, 2)


@register("thrust")
class Thrust(PxSet):
    def build(self):
        t1 = self.w(1, "at", lead=0.3)
        t2 = self.w(2, "and", lead=0.3)
        newton = NewtonView(t1 + 0.6, t_back=self.w(0, "backwards", lead=0.6), t_fwd=self.w(0, "forwards", lead=0.6))
        tonnes = TonnesView(t2 - t1 + 0.6, t_count=0.8, t_total=self.w(1, "tonnes", lead=0.0) - t1)
        rev = ReverseView(self.dur - t2, t_open=self.w(2, "doors", lead=0.2) - t2, t_text=self.w(2, "doors", lead=0.3) - t2)
        self.shots = [Shot(0.0, newton.draw, focus=lambda t: 300.0),
                      Shot(t1, lambda t: tonnes.draw(t - t1), focus=lambda t: 330.0),
                      Shot(t2, lambda t: rev.draw(t - t2), focus=lambda t: 300.0)]


# ====================================================================== starting up
class GateView:
    """Half size, at 2x: the airliner at the gate; the little engine in its tail blows air through a duct
    to the starter on the main engine."""

    def __init__(self, secs, t_apu=0.5, t_air=2.5, t_starter=5.0):
        self.secs, self.t_apu, self.t_air, self.t_starter = secs, t_apu, t_air, t_starter
        w, h = W // 2, H // 2
        self.w, self.h = w, h
        S = sky("morning", w, h, horizon=100, sun=None)
        L = Canvas(w, h)
        L.paste(S)
        L.rect(0, 70, w, 106, "a4")                            # terminal behind
        for x in range(0, w, 6):
            L.rect(x, 76, x + 4, 100, "a5")
        L.rect(0, 106, w, h, "m3")
        L.hline(0, w - 1, 106, "m4")
        self.L = L
        self.px, self.py = 24, 120 - 57
        sx, sy = self.px, self.py
        self.path = [(sx + 9, sy + 24), (sx + 40, sy + 34), (sx + 84, sy + 36), (sx + 108, sy + 38),
                     (sx + 112, sy + 42)]

    def draw(self, t):
        F = self.L.copy()
        px, py = self.px, self.py
        F.sprite(airliner(True), px, py)
        if t > self.t_apu:                                      # APU exhaust shimmer at the tail
            for k in range(6):
                u = ((t * 1.5 + k / 6) % 1.0)
                F.px(px + 6 - u * 14, py + 24 + math.sin(u * 8 + k) * 2, "a6")
            label(F, px + 10, py - 12, "APU", "y3", 1, n=typed_n(t, self.t_apu, 14))
        if t > self.t_air + 0.4:
            label(F, px + 60, py + 2, "AIR", "b5", 1, n=typed_n(t, self.t_air + 0.4, 14))
        if t > self.t_air:                                      # compressed air along the duct
            pts = self.path
            segs = list(zip(pts, pts[1:]))
            lens = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in segs]
            tot = sum(lens)
            reach = tot * clamp01((t - self.t_air) / 1.5)
            for j in range(0, int(reach)):
                d = j
                for (a, b), ln in zip(segs, lens):
                    if d <= ln:
                        x = a[0] + (b[0] - a[0]) * d / ln
                        y = a[1] + (b[1] - a[1]) * d / ln
                        break
                    d -= ln
                on = (j - int(t * 30)) % 6 < 3
                F.rect(x - 1, y - 1, x + 1, y + 1, "b5" if on else "b2")
        if t > self.t_starter:
            ex, ey = px + 112, py + 44
            F.rect(ex - 6, ey - 6, ex + 7, ey + 7, "y3")
            F.rect(ex - 5, ey - 5, ex + 6, ey + 6, "c5")
            label(F, ex + 4, py + 62, "STARTER", "y3", 1, n=typed_n(t, self.t_starter, 14))
        label(F, self.w // 2, 3, "A SMALL ENGINE IN THE TAIL", "n4", 1, n=typed_n(t, self.t_apu, 20))
        return up(F.a, 2)


class LightUpView:
    def __init__(self, secs, t_fuel=0.5, t_self=3.0):
        self.secs, self.t_fuel, self.t_self = secs, t_fuel, t_self
        self.E = Turbofan(bg=sky("high", W, H, horizon=300, sun=None))

    def draw(self, t):
        E = self.E
        hp = 0.3 + 0.7 * ease(clamp01((t - self.t_fuel) / 2.5))
        lp = 0.1 + 0.9 * ease(clamp01((t - self.t_fuel - 0.6) / 2.5))
        fl = ease(clamp01((t - self.t_fuel - 0.4) / 0.8))
        air = 0.3 + 0.7 * lp
        F = E.draw(t, lp=lp, hp=hp, flame=fl, air=air, speed=0.3 + 0.7 * lp)
        X, cy = E.X, E.cy
        if self.t_fuel < t < self.t_fuel + 0.6:                 # the igniter's spark
            for side in (-1, 1):
                i = E.col(214)
                y = cy + side * (E.rh[i] + E.rc[i]) / 2
                F.rect(X(212) - 2, y - 2, X(212) + 3, y + 3, "n4" if int(t * 20) % 2 else "y3")
        if t > self.t_fuel:
            label(F, X(224), 16, "FUEL + SPARK", "f3", 2, n=typed_n(t, self.t_fuel, 16))
        if t > self.t_self:
            label(F, W // 2, 236, "NOW IT RUNS ITSELF", "y3", 2, n=typed_n(t, self.t_self, 18))
        return F.a


@register("start")
class Start(PxSet):
    def build(self):
        t1 = self.w(1, "once", lead=0.3)
        gate = GateView(t1 + 0.6, t_apu=self.w(0, "small", lead=0.3), t_air=self.w(0, "blown", lead=0.4),
                        t_starter=self.w(0, "starter", lead=0.3))
        light = LightUpView(self.dur - t1, t_fuel=self.w(1, "fuel", lead=0.2) - t1,
                            t_self=self.w(1, "keeps", lead=0.4) - t1)
        self.shots = [Shot(0.0, gate.draw, focus=lambda t: 200.0),
                      Shot(t1, lambda t: light.draw(t - t1), focus=lambda t: 250.0)]


# ====================================================================== propellers
def fields(L: Canvas, y0, y1, rng, w=W * 2):
    """Patchwork farmland seen from the air."""
    tones = ("v2", "v3", "v4", "y2", "v3", "d5")
    x = 0
    while x < w:
        fw = int(rng.integers(20, 70))
        y = y0
        while y < y1:
            fh = int(rng.integers(6, 16))
            L.rect(x, y, x + fw, y + fh, tones[int(rng.integers(0, len(tones)))])
            L.hline(x, x + fw - 1, y, "v1")
            y += fh
        L.vline(x, y0, y1, "v1")
        x += fw


class PropFlyView:
    def __init__(self, secs, t_text=0.4):
        self.secs, self.t_text = secs, t_text
        self.S = sky("day", W, H, horizon=170, sun=None)
        G = Canvas(W * 2, H)
        fields(G, 176, H, np.random.default_rng(6))
        G.rect(0, 170, W * 2, 176, "v1")
        self.G = G
        self.clouds = Clouds(cloud_specs(np.random.default_rng(8), 6, W * 2, 30, 140), w=W * 2)

    def draw(self, t):
        F = self.S.copy()
        self.clouds.draw(F, int(t * 20))
        F.paste(self.G, int(t * 40) % W)
        y = 90 + int(3 * math.sin(t * 1.2))
        F.sprite(turboprop(t), 150, y)
        label(F, W // 2, 12, "TURBOPROP", "n4", 2, n=typed_n(t, self.t_text, 16))
        return F.a


class PropCutView:
    """A turboprop cut open: propeller, gearbox, then the same compressor, flame and turbine."""

    def __init__(self, secs, t_prop=0.5, t_gear=2.0, t_same=4.0):
        self.secs, self.t_prop, self.t_gear, self.t_same = secs, t_prop, t_gear, t_same
        self.S = sky("high", W, H, horizon=300, sun=None)

    def draw(self, t):
        F = self.S.copy()
        cy = 140
        ys = np.arange(H)[:, None]
        # nacelle (cut away), core path, hub
        nac = poly_mask(W, H, [(110, cy - 44), (380, cy - 36), (420, cy - 20), (420, cy + 20), (380, cy + 36),
                               (110, cy + 44)])
        F.fill(nac, "c4")
        inner = poly_mask(W, H, [(116, cy - 38), (378, cy - 30), (416, cy - 16), (416, cy + 16), (378, cy + 30),
                                 (116, cy + 38)])
        F.fill(inner, "m1")
        core = poly_mask(W, H, [(200, cy - 30), (300, cy - 14), (330, cy - 24), (416, cy - 14), (416, cy + 14),
                                (330, cy + 24), (300, cy + 14), (200, cy + 30)])
        F.fill(core, "b3")
        F.fill(core & (np.arange(W)[None, :] > 300), "f2")
        F.fill(core & (np.arange(W)[None, :] > 340), "f1")
        F.rect(200, cy - 8, 416, cy + 9, "m2")                  # hub and shaft
        F.rect(60, cy - 3, 200, cy + 4, "m4")
        # compressor and turbine rows
        for x in range(208, 300, 10):
            for side in (-1, 1):
                for r in range(9, 28 - (x - 200) // 8):
                    k = (r + side * int(t * 30)) // 3 % 2
                    F.px(x, cy + side * r, "m4" if k else "m2")
                    F.px(x + 1, cy + side * r, "m4" if k else "m2")
        for x in range(336, 400, 12):
            for side in (-1, 1):
                for r in range(9, 22):
                    k = (r + side * int(t * 30)) // 3 % 2
                    F.px(x, cy + side * r, "m4" if k else "m2")
        rng = np.random.default_rng(int(t * 12))
        for side in (-1, 1):                                    # flame
            for d in range(26):
                for yy in range(-2 - d // 6, 3 + d // 6):
                    if rng.random() < 0.7:
                        F.px(304 + d, cy + side * 17 + yy, "f4" if d < 8 else "f3")
        # gearbox: a box of gears between the core and the propeller
        F.rect(130, cy - 26, 190, cy + 27, "m3")
        F.rect(130, cy - 26, 190, cy - 24, "m4")
        for gx, gy, gr, sp in ((150, cy - 10, 12, 1.0), (172, cy + 8, 9, -1.4), (150, cy + 14, 7, 1.8)):
            F.fill(ellipse_mask(W, H, gx, gy, gr, gr), "y1")
            F.fill(ellipse_mask(W, H, gx, gy, gr - 3, gr - 3), "y2")
            a = t * 3 * sp
            for k in range(6):
                aa = a + k * math.pi / 3
                F.rect(gx + (gr) * math.cos(aa) - 1, gy + gr * math.sin(aa) - 1, gx + gr * math.cos(aa) + 2,
                       gy + gr * math.sin(aa) + 2, "y2")
        # propeller and spinner
        F.fill(poly_mask(W, H, [(40, cy - 10), (60, cy - 14), (62, cy + 14), (40, cy + 10), (32, cy)]), "m3")
        disc = ellipse_mask(W, H, 53, cy, 12, 114)
        F.fill(disc & (bayer(H, W) < 0.25), "m5")
        F.fill(outline_of(disc) & ~disc & (bayer(H, W) < 0.5), "m4")
        for k in range(4):                                     # four blades, turning: their length swings
            a = t * 9 + k * math.pi / 2
            L = 112 * math.cos(a)
            y0, y1 = sorted((cy - 12 * np.sign(L), cy - L))
            F.rect(50, y0, 56, y1, "m2")
            F.rect(51, y0, 55, y1, "m4" if math.sin(a) > 0 else "m3")
        F.fill(outline_of(nac) & ~nac, "o")
        if t > self.t_prop:
            label(F, 72, 18, "PROPELLER", "n4", 2, n=typed_n(t, self.t_prop, 16), anchor="l")
        if t > self.t_gear:
            label(F, 160, 196, "GEARBOX", "y3", 2, n=typed_n(t, self.t_gear, 16))
        if t > self.t_same:
            label(F, 310, 196, "SAME KIND OF ENGINE", "n4", 1, n=typed_n(t, self.t_same, 20))
            F.rect(204, 186, 418, 188, "n4")
        return F.a


_SMALL = {}


def small_jet():
    """The airliner at a third of the size, for distant shots."""
    if "j" not in _SMALL:
        big = airliner(False)
        _SMALL["j"] = big[1::3, 1::3].copy()
    return _SMALL["j"]


class AltView:
    """Two flights between the same towns: the jet climbs high and fast, the turboprop stays low."""

    def __init__(self, secs, t_low=0.3, t_fuel=3.0):
        self.secs, self.t_low, self.t_fuel = secs, t_low, t_fuel
        self.S = sky("day", W, H, horizon=230, sun=None)

    def draw(self, t):
        F = self.S.copy()
        F.rect(0, 226, W, H, "v3")
        F.hline(0, W - 1, 226, "v4")
        for tx in (40, 440):                                   # two towns
            for k in range(6):
                F.rect(tx - 18 + k * 6, 214 - (k * 7) % 12, tx - 13 + k * 6, 226, "l4" if k % 2 else "j2")
        # flight paths
        for x in range(40, 441, 3):
            u = (x - 40) / 400
            yj = 226 - 190 * math.sin(math.pi * u) ** 0.35
            yp = 226 - 110 * math.sin(math.pi * u) ** 0.5
            F.px(x, yj, "n3")
            F.px(x, yp, "y3")
        uj = clamp01(t / max(1.0, self.secs * 0.55))
        xj = 40 + 400 * uj
        yj = 226 - 190 * math.sin(math.pi * uj) ** 0.35
        F.sprite(small_jet(), int(xj) - 30, int(yj) - 10)
        u = 0.94 * clamp01(t / max(1.0, self.secs - 0.5))
        x = 40 + 400 * u
        yp = 226 - 110 * math.sin(math.pi * u) ** 0.5
        F.sprite(turboprop(t), int(x) - 80, int(yp) - 28)
        label(F, 360, 24, "JET: HIGH AND FAST", "n4", 1, n=typed_n(t, 0.2, 18))
        if t > self.t_low:
            label(F, 120, 92, "TURBOPROP: LOWER AND SLOWER", "y3", 1, n=typed_n(t, self.t_low, 18))
        if t > self.t_fuel:
            label(F, 200, 196, "LESS FUEL ON SHORT HOPS", "y3", 2, n=typed_n(t, self.t_fuel, 18))
        return F.a


@register("props")
class Props(PxSet):
    def build(self):
        t1 = self.w(0, "inside", lead=0.3)
        t2 = self.w(1, "at", lead=0.3)
        fly = PropFlyView(t1 + 0.6, t_text=self.w(0, "propellers", lead=0.3))
        cut = PropCutView(t2 - t1 + 0.6, t_prop=self.w(0, "propeller", lead=0.3) - t1,
                          t_gear=self.w(0, "gearbox", lead=0.3) - t1, t_same=self.w(0, "same", lead=0.3) - t1)
        alt = AltView(self.dur - t2, t_low=self.w(1, "lower", lead=0.3) - t2, t_fuel=self.w(1, "fuel", lead=0.3) - t2)
        self.shots = [Shot(0.0, fly.draw, focus=lambda t: 230.0),
                      Shot(t1, lambda t: cut.draw(t - t1), focus=lambda t: 160.0),
                      Shot(t2, lambda t: alt.draw(t - t2), focus=lambda t: 240.0)]


# ====================================================================== takeaway and end
class WindowView:
    """Half size, at 2x: a cabin window; outside, the wing and the engine, clouds rushing past."""

    def __init__(self, secs, text=None, t_text=0.3, glow=None):
        self.secs, self.text, self.t_text, self.glow = secs, text, t_text, glow
        w, h = W // 2, H // 2
        self.w, self.h = w, h
        self.win = ellipse_mask(w, h, 120, 66, 70, 62) & (np.abs(np.arange(h)[:, None] - 66) < 56)
        self.S = sky("day", w, h, horizon=96, sun=None)

    def draw(self, t):
        w, h = self.w, self.h
        F = self.S.copy()
        cloud_floor(F, 104, t * 8, seed=3)
        ys = np.arange(h)[:, None]
        # the wing reaching out from the lower left, the engine hanging under it, intake facing forward (right)
        wing = poly_mask(w, h, [(40, 100), (230, 70), (236, 74), (40, 118)])
        F.fill(wing, "c4")
        F.fill(wing & (ys < np.interp(np.arange(w), [40, 236], [106, 72])[None, :]), "c5")
        F.fill(outline_of(wing) & ~wing, "o")
        F.rect(108, 88, 124, 98, "c3")                          # pylon
        nac = poly_mask(w, h, [(84, 98), (150, 94), (156, 98), (156, 122), (150, 126), (84, 122), (74, 114),
                               (74, 106)])
        F.fill(nac, "c5")
        F.fill(nac & (ys > 116), "c3")
        F.fill(nac & (ys < 100), "c6")
        F.fill(nac & (np.abs(ys - 110) < 1) & (np.arange(w)[None, :] < 140), "b2")
        F.fill(poly_mask(w, h, [(66, 106), (76, 104), (76, 116), (66, 113)]), "m3")   # exhaust cone
        lip = ellipse_mask(w, h, 156, 110, 5, 15)
        F.fill(lip, "c6")
        F.fill(ellipse_mask(w, h, 157, 110, 3, 12), "m1")         # the dark fan face just visible
        F.fill(outline_of(nac | lip) & ~(nac | lip), "o")
        if self.glow is not None and t > self.glow:
            ring = outline_of(ellipse_mask(w, h, 156, 110, 7, 17)) & ~ellipse_mask(w, h, 156, 110, 7, 17)
            F.fill(ring, "y3" if int(t * 3) % 2 == 0 else "f3")
        # the cabin wall round the window
        out = Canvas(w, h, fill="c4")
        out.rect(0, 129, w, h, "c3")
        out.a[self.win] = F.a[self.win]
        ring = outline_of(self.win) & ~self.win
        out.fill(ring, "c2")
        out.fill(outline_of(ring | self.win) & ~(ring | self.win), "c3")
        if self.text and t > self.t_text:
            label(out, w // 2, 3, self.text, "n4", 1, n=typed_n(t, self.t_text, 20))
        return up(out.a, 2)


@register("takeaway")
class Takeaway(PxSet):
    def build(self):
        t1 = self.w(0, "air", lead=0.3)
        t2 = self.w(1, "the", lead=0.3)
        win = WindowView(t1 + 0.6, text="NEXT TIME YOU FLY", t_text=0.3)
        cues = [(self.w(0, "in", lead=0.2) - t1, ["fan"], "IN", 120, 16),
                (self.w(0, "squeezed", lead=0.2) - t1, ["lpc", "hpc"], "SQUEEZED", 160, 16),
                (self.w(0, "burned", lead=0.2) - t1, ["comb"], "BURNED", 250, 16),
                (self.w(0, "out", lead=0.2) - t1, ["hpt", "lpt", "exh"], "BLOWN OUT", 350, 16),
                (self.w(0, "around", lead=0.2) - t1, ["bypass", "fan"], "AND MOSTLY AROUND", 240, 16)]
        rev = RevealView(t2 - t1 + 0.6, t_open=-5, cues=cues, dim=2)
        win2 = WindowView(self.dur - t2, text="THE FAN DOES MOST OF THE WORK", t_text=0.3, glow=0.3)
        self.shots = [Shot(0.0, win.draw, focus=lambda t: 240.0),
                      Shot(t1, lambda t: rev.draw(t - t1), focus=lambda t: 250.0),
                      Shot(t2, lambda t: win2.draw(t - t2), focus=lambda t: 220.0)]


@register("end")
class EndJet(common.EndCard):
    """The end card: an airliner crossing a moonlit sky above the clouds, lights blinking."""

    def build(self):
        self.S = sky("night", W, H, horizon=230, sun=None)
        moon(self.S, 400, 50, 12)
        self.shots = [Shot(0.0, self.draw)]

    def draw(self, t):
        F = self.S.copy()
        stars(F, np.random.default_rng(9), 90, t, y1=150)
        cloud_floor(F, 214, t * 0.5, seed=5, c=("q5", "q4", "q3"))
        x = int(-180 + t * 60)
        y = 150
        spr = airliner(False).copy()
        rgb = spr[..., :3]
        a = spr[..., 3] > 0
        tmp = Canvas(180, 60)
        tmp.a[:] = rgb
        tmp.m[:] = a
        shift(tmp.a, tmp.m, -2)
        F.sprite(rgba(tmp), x, y)
        nav_lights(F, x, y, t)
        return F.a
