"""Pompeii's last day, in the hand-made pixel look (see pxkit for the rules).

House rule (channel.yaml): real events, no gore. The eruption, the falling stones and the surges are shown
in full; the people who died are not. Streets are empty when the surge arrives, and the plaster casts are
shown only as plaster filling a hollow in the ash.

Most of the story happens in one place, so most of it is one view, `BayView`: the Bay of Naples seen from
the sea, Vesuvius behind, Herculaneum on the left of the shore, Pompeii on the right. Its state (eruption,
canopy, ash fall, darkness, surge, burial, vines) is a set of numbers each shot animates. Clouds of ash are
built from shaded puffs (`puffs`), drawn only inside their own bounding boxes so a frame stays fast.
"""
from __future__ import annotations

import math

import numpy as np

from . import common
from .engine import Shot, lerp_box, register, zoom_box
from .pxkit import (SKY_KINDS, C, Canvas, Clouds, H, W, birds, checker, clamp01, cloud_specs, col, ease,
                    ease_out, ellipse_mask, moon, poly_mask, shift, sky, stars, sun_disc)
from .pxroman import BLUE, BROWN, GREEN, LINEN, RED, WHITE, rom, silhouette
from .pxvictorian import COAT, vic
from .pxscene import FPS, PxSet, frame_of, outline_of, ptext, text_w, typed_n

SKY_KINDS.setdefault("morning", ["a2", "a3", "a4", "a5", "a6", "s7", "s8"])
SKY_KINDS.setdefault("dusk", ["q1", "q2", "q3", "s2", "s3", "s4", "s5", "s6"])
SKY_KINDS.setdefault("ashsky", ["c0", "c1", "c1", "c2", "c2", "n0", "n1"])
SKY_KINDS.setdefault("ashnight", ["q0", "q0", "c0", "c0", "c1", "z0", "z1"])

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 + 1 / 32
FULL = (0, 0, W, H)


def up(a, k):
    return a if k == 1 else a.repeat(k, 0).repeat(k, 1)


def bayer(h, w):
    return np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]


_BY = bayer(H, W)


def label(F, x, y, s, c="n4", k=1, n=None, anchor="m"):
    ptext(F, x, y, s, c, "o", anchor, k=k, n=n, outline=True)


def pointer(F, x, y, tx, ty, s, c="n4", n=None, line="n4"):
    """A label at (tx, ty) with a leader line down (or up) to (x, y)."""
    F.line(x, y, tx, ty + (8 if ty < y else -2), line)
    F.rect(x - 1, y - 1, x + 2, y + 2, line)
    label(F, tx, ty, s, c, 1, n=n)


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


def dim(F: Canvas, u, max_steps=3):
    """Darken the whole frame by u (0..1) of max_steps palette steps, dithered between whole steps."""
    if u <= 0:
        return
    v = u * max_steps
    k = int(v)
    if k:
        shift(F.a, F.m, -k)
    fr = v - k
    if fr > 0:
        h, w = F.a.shape[:2]
        shift(F.a, F.m & (bayer(h, w) < fr), -1)


# ---------------------------------------------------------------------- fast discs and ash puffs
def disc(F: Canvas, cx, cy, rx, ry, c, keep=None, thresh=None):
    """Fill an ellipse, touching only its bounding box. keep: optional mask to restrict to;
    thresh: optional 0..1 dither density."""
    h, w = F.a.shape[:2]
    x0, x1 = max(0, int(cx - rx)), min(w, int(cx + rx) + 1)
    y0, y1 = max(0, int(cy - ry)), min(h, int(cy + ry) + 1)
    if x0 >= x1 or y0 >= y1:
        return
    ys, xs = np.mgrid[y0:y1, x0:x1]
    m = ((xs - cx) / max(rx, 0.5)) ** 2 + ((ys - cy) / max(ry, 0.5)) ** 2 <= 1.0
    if keep is not None:
        m &= keep[y0:y1, x0:x1]
    if thresh is not None:
        m &= BAYER[ys % 4, xs % 4] < thresh
    F.a[y0:y1, x0:x1][m] = col(c)
    F.m[y0:y1, x0:x1] |= m


ASH = ("c0", "c1", "c2", "c3", "c4")           # shadow .. lit
ASH_DARK = ("q0", "c0", "c0", "c1", "c2")
ASH_WARM = ("x1", "n0", "n1", "n2", "c4")      # lit from below by fire


def puff(F: Canvas, x, y, r, tones=ASH, light=(-0.35, -0.45)):
    """One billow of ash: a dark rim, the body, a lit cap toward the light."""
    lx, ly = light
    disc(F, x, y, r + 1, r * 0.92 + 1, tones[0])
    disc(F, x, y, r, r * 0.9, tones[1])
    disc(F, x + lx * r * 0.25, y + ly * r * 0.25, r * 0.8, r * 0.72, tones[2])
    disc(F, x + lx * r * 0.45, y + ly * r * 0.45, r * 0.55, r * 0.5, tones[3])
    if r > 4:
        disc(F, x + lx * r * 0.6, y + ly * r * 0.62, r * 0.28, r * 0.24, tones[4])


def puffs(F: Canvas, items, tones=ASH):
    """items: (x, y, r) drawn back to front, highest first so lower billows overlap them. Bigger billows
    get two smaller lobes on top, so the outline is lumpy like cauliflower rather than round."""
    for x, y, r in sorted(items, key=lambda p: p[1]):
        if r >= 6:
            s = (int(x * 7 + y * 3) % 5) / 5.0
            puff(F, x - r * (0.45 + 0.2 * s), y - r * 0.55, r * (0.45 + 0.1 * s), tones)
            puff(F, x + r * (0.35 + 0.2 * s), y - r * 0.6, r * (0.4 + 0.12 * s), tones)
        if r >= 1:
            puff(F, x, y, r, tones)


# ---------------------------------------------------------------------- the eruption column
def column_items(vx, vy, t, grow=1.0, top=12, canopy=1.0, drift=1.0, spread=1.0, n=26, seed=1, collapse=0.0):
    """Puffs for a Plinian column from the vent (vx, vy): a trunk rising to `top` (screen y) and an
    umbrella canopy that spreads downwind (to the right). grow 0..1: how far up the trunk has got;
    canopy 0..1: how wide the umbrella is; collapse 0..1: the trunk slumping back down."""
    rng = np.random.default_rng(seed)
    items = []
    reach = vy - (vy - top) * ease_out(clamp01(grow))
    for k in range(n):
        u = (k / n + t * 0.11) % 1.0               # billows climb the trunk
        y = vy - (vy - top) * u
        if y < reach:
            continue
        w = 11 + 22 * u ** 1.2
        if collapse > 0:
            y = y + (vy - y) * collapse * (1 - u) * 0.5
            w *= 1 - 0.5 * collapse
        x = vx + math.sin(u * 7 + k * 2.3) * w * 0.4 + drift * 18 * u ** 2
        items.append((x, y, w * (0.5 + 0.3 * rng.random())))
    if canopy > 0 and grow >= 0.98:
        cw = canopy * spread
        for k in range(int(10 + 24 * canopy)):
            v = (k / (10 + 24 * canopy) + t * 0.03) % 1.0
            x = vx - 40 * cw + v * (40 + 300 * drift) * cw
            sag = 10 * v * drift * cw                     # downwind the canopy sinks as ash rains out
            y = top + rng.normal(0, 5) + sag
            r = 8 + 9 * rng.random() + 6 * cw * (1 - abs(v - 0.3))
            items.append((x, y, r * (1 - 0.6 * collapse)))
    return items


def ash_rain(F: Canvas, t, x0, x1, y0, y1, density=1.0, seed=3, c=("c3", "c4", "n3"), slant=0.35, speed=60):
    """Falling pumice: little stones streaking down at a slant (the wind)."""
    if density <= 0:
        return
    rng = np.random.default_rng(seed)
    n = int(160 * density * (x1 - x0) * (y1 - y0) / (W * H))
    xs = rng.uniform(x0 - (y1 - y0) * slant, x1, n)
    ph = rng.uniform(0, 1, n)
    sp = rng.uniform(0.7, 1.3, n)
    tones = [c[i] for i in rng.integers(0, len(c), n)]
    span = y1 - y0
    for x, p, s, cc in zip(xs, ph, sp, tones):
        d = ((p + t * speed * s / span) % 1.0) * span
        y = y0 + d
        xx = x + d * slant
        if x0 <= xx < x1:
            F.px(xx, y, cc)
            F.px(xx - slant, y - 1, cc)


def ash_veil(F: Canvas, x0, x1, y0, y1, u, c="c1", edge_w=0.25):
    """A dithered curtain of falling ash (u 0..1 density), thinning toward its upwind edge."""
    if u <= 0:
        return
    h, w = F.a.shape[:2]
    x0, x1, y0, y1 = max(0, int(x0)), min(w, int(x1)), max(0, int(y0)), min(h, int(y1))
    if x0 >= x1 or y0 >= y1:
        return
    xs = np.arange(x0, x1)[None, :]
    edge = np.clip((xs - x0) / max(1, (x1 - x0) * edge_w), 0, 1) if edge_w > 0 else 1.0
    m = bayer(h, w)[y0:y1, x0:x1] < (u * 0.55 * edge)
    F.a[y0:y1, x0:x1][m] = col(c)


# ---------------------------------------------------------------------- the land
def vesuvius_mask(w, h, cx, base, half, height, crater=0.0):
    """The mountain as it was in AD 79: one broad cone. crater 0..1 blows the top off."""
    xs = np.arange(w)
    d = np.abs(xs - cx) / half
    prof = height * np.clip(1 - d, 0, 1) ** 1.35
    prof += height * 0.06 * np.sin(xs * 0.21) * np.clip(1 - d, 0, 1)
    if crater > 0:                                     # the summit blown off: a lower, notched top
        cut = height * (1 - 0.1 * crater)
        notch = np.clip(1 - np.abs(xs - cx) / (9 * crater + 1), 0, 1) * 5 * crater
        prof = np.minimum(prof, cut) - notch
    top = base - prof
    return np.arange(h)[:, None] >= top[None, :], top


def modern_vesuvius_mask(w, h, cx, base, half, height):
    """Today's Vesuvius: the cone inside the old broken rim of Monte Somma."""
    xs = np.arange(w)
    d = np.abs(xs - cx) / half
    prof = height * np.clip(1 - d, 0, 1) ** 1.5
    somma = height * 0.92 * np.clip(1 - np.abs(xs - (cx - half * 0.28)) / (half * 0.6), 0, 1) ** 1.2
    cone = height * np.clip(1 - np.abs(xs - (cx + half * 0.12)) / (half * 0.38), 0, 1) ** 1.1
    prof = np.maximum(prof, np.maximum(somma, cone))
    top = base - prof
    return np.arange(h)[:, None] >= top[None, :], top


def paint_mountain(L: Canvas, m, top, cx, base, height, green=True, modern=False):
    ys = np.arange(L.h)[:, None]
    xs = np.arange(L.w)[None, :]
    rel = (base - ys) / max(1, height)                # 0 at the foot, 1 at the top
    lit = xs < cx - (base - ys) * 0.15                # lit from the left
    L.fill(m, "x2")
    L.fill(m & ~lit, "x1")
    if green:                                          # vineyards and woods on the lower slopes
        g = m & (rel < 0.55 + 0.08 * np.sin(xs * 0.13))
        L.fill(g, "v2")
        L.fill(g & ~lit, "v1")
        rows = g & (ys % 3 == 0) & ((xs + ys) % 4 < 2)
        L.fill(rows & lit, "v3")
        L.fill(rows & ~lit, "v2")
        hi = m & (rel >= 0.55 + 0.08 * np.sin(xs * 0.13)) & (rel < 0.8)
        L.fill(hi & lit & (bayer(L.h, L.w) < 0.4), "v2")
    rock = m & (rel > 0.72)
    L.fill(rock & lit, "x3")
    L.fill(rock & ~lit, "x2")
    L.fill(outline_of(m) & ~m & (ys < base), "o")


def town(L: Canvas, x0, x1, base, rng, scale=1.0, walls=True):
    """A small Roman town seen from afar: whitewashed and ochre blocks, red roofs, a temple, a wall."""
    x = x0
    while x < x1 - 4:
        bw = int(rng.integers(5, 12) * scale)
        bh = int(rng.integers(4, 9) * scale)
        top = base - bh - int(rng.integers(0, 3))
        wall = ["n3", "t5", "l5", "n4", "d6"][int(rng.integers(0, 5))]
        L.rect(x, top, x + bw, base, wall)
        L.vline(x + bw - 1, top, base - 1, "l3")
        L.hline(x, x + bw - 1, top - 1, "z2")
        L.hline(x + 1, x + bw - 2, top - 2, "z1")
        if bw > 6:
            L.px(x + 2, top + 2, "w1")
        x += bw
    # the temple of Apollo / forum: a pale front with columns
    tx = x0 + (x1 - x0) // 2
    L.rect(tx - 7, base - 12, tx + 8, base, "n4")
    for k in range(-6, 8, 3):
        L.vline(tx + k, base - 10, base - 1, "l4")
    for k in range(5):
        L.hline(tx - 8 + k * 2, tx + 8 - k * 2, base - 13 - k, "n4" if k else "l5")
    if walls:
        L.rect(x0 - 2, base - 3, x1 + 2, base, "l4")
        L.hline(x0 - 2, x1 + 1, base - 3, "l5")


def sea(L: Canvas, y0, y1, kind="day", t=0.0, seed=1):
    tones = {"day": ("b2", "b3", "b4"), "dusk": ("q2", "s2", "s4"), "ash": ("c0", "c1", "c2"),
             "night": ("q0", "q1", "q2")}[kind]
    L.rect(0, y0, L.w, y1, tones[1])
    rng = np.random.default_rng(seed)
    for _ in range(int(L.w * (y1 - y0) / 40)):
        x = int(rng.integers(0, L.w))
        y = int(rng.integers(y0, y1))
        k = int(rng.integers(2, 6))
        xx = (x + int(t * 6 * (1 + (y - y0) / 20))) % L.w
        L.hline(xx, xx + k, y, tones[2] if rng.random() < 0.5 else tones[0])


# ---------------------------------------------------------------------- the bay
class BayView:
    """The Bay of Naples from the sea: Vesuvius, Herculaneum (left), Pompeii (right), Stabiae far right.

    draw(t, **state) with state numbers (all 0..1 unless said):
      sky: "day" | "morning" | "dusk" | "night" ; erupt (trunk growth) ; canopy ; fall (ash over the
      south side) ; dark ; surge (front position along the slopes, 0 = crater, 1 = past Pompeii) ;
      collapse ; buried ; vines (vineyards over the buried town) ; puff (a little smoke at the top);
      sun (the sun disc on/off).
    """
    VX, VY = 200, 74                     # the summit
    BASE = 182                           # the shore line
    POMPEII = (330, 392)
    HERC = (92, 136)
    STABIAE = 452

    def __init__(self):
        self.cache = {}
        self.vm, self.vtop = vesuvius_mask(W, H, self.VX, self.BASE + 6, 190, 114)
        self.vm_c, self.vtop_c = vesuvius_mask(W, H, self.VX, self.BASE + 6, 190, 114, crater=1.0)

    def land(self, crater=False, buried=0.0, vines=0.0):
        key = (crater, round(buried, 2), round(vines, 2))
        if key in self.cache:
            return self.cache[key]
        L = Canvas(W, H)
        m, top = (self.vm_c, self.vtop_c) if crater else (self.vm, self.vtop)
        # the far ridge of the Lattari mountains behind Stabiae
        ridge = poly_mask(W, H, [(380, 182), (430, 150), (470, 142), (480, 146), (480, 182)])
        L.fill(ridge, "q3")
        L.fill(ridge & (np.arange(H)[:, None] > 160), "q2")
        paint_mountain(L, m, top, self.VX, self.BASE + 6, 114, green=buried < 0.5)
        # the coastal plain
        L.rect(0, self.BASE - 8, W, self.BASE + 2, "v2")
        L.rect(0, self.BASE - 8, W, self.BASE - 6, "v3")
        rng = np.random.default_rng(5)
        if buried < 1:
            town(L, *self.HERC, self.BASE - 2, np.random.default_rng(2), 1.0, walls=False)
            town(L, *self.POMPEII, self.BASE - 3, rng)
            for x in range(self.STABIAE - 10, self.STABIAE + 12, 6):     # a few villas at Stabiae
                L.rect(x, self.BASE - 8, x + 4, self.BASE - 2, "n3")
                L.hline(x, x + 3, self.BASE - 9, "z2")
        if buried > 0:                                                # grey ash laid over everything
            ys = np.arange(H)[:, None]
            xs = np.arange(W)[None, :]
            lvl = self.BASE - 2 - 16 * buried - 2 * np.sin(xs * 0.07)
            ash = (ys >= lvl) & (ys < self.BASE + 2) & (xs > 40)
            on_m = m & (bayer(H, W) < buried * 0.9) & (ys > top[None, :] + 1)
            L.fill(on_m, "c2")
            L.fill(ash, "c2")
            L.fill(ash & (ys < lvl + 1), "c3")
            if vines > 0:
                g = ash & (bayer(H, W) < vines * 0.8)
                L.fill(g, "v2")
                rows = ash & (ys % 3 == 0) & ((xs // 2) % 3 != 0) & (bayer(H, W) < vines)
                L.fill(rows, "v3")
                L.fill(m & (ys > top[None, :] + 1) & (bayer(H, W) < vines * 0.5), "v2")
        # the beach
        L.rect(0, self.BASE + 2, W, self.BASE + 5, "d5")
        L.hline(0, W - 1, self.BASE + 2, "d6")
        self.cache[key] = L
        return L

    def draw(self, t, sky_kind="day", erupt=0.0, canopy=0.0, fall=0.0, dark=0.0, surge=0.0, collapse=0.0,
             buried=0.0, vines=0.0, puff_up=0.0, sun=True, crater=None, glow=0.0, rain=None, labels=()):
        key = ("sky", sky_kind, sun)
        if key not in self.cache:
            sp = {"day": (420, 40), "morning": (440, 150), "dusk": (60, 160), "night": None}.get(sky_kind)
            S = sky(sky_kind if sky_kind != "night" else "night", W, H, horizon=self.BASE,
                    sun=sp if sun else None, sun_r=10)
            if sky_kind == "night":
                stars(S, np.random.default_rng(4), 70, 0.0, y1=150)
            self.cache[key] = S
        F = self.cache[key].copy()
        if sky_kind == "night":
            stars(F, np.random.default_rng(4), 70, t, y1=150)
        crater = erupt > 0 if crater is None else crater
        land = self.land(crater, buried, vines)
        # the column (behind the mountain's silhouette only at its very foot)
        if erupt > 0:
            items = column_items(self.VX, self.VY + 2, t, grow=erupt, top=10, canopy=canopy, collapse=collapse)
            tones = ASH if sky_kind in ("day", "morning") else ASH_DARK
            puffs(F, items, tones)
            if glow > 0:                                  # the vent glows at night
                disc(F, self.VX, self.VY + 2, 10, 6, "f2", thresh=glow * 0.8)
                disc(F, self.VX, self.VY + 2, 5, 3, "f3", thresh=glow)
        elif puff_up > 0:
            for k in range(4):
                u = (k / 4 + t * 0.15) % 1.0
                puff(F, self.VX + 6 * u, self.VY - 4 - 22 * u, (2 + 5 * u) * puff_up, ASH)
        F.paste(land)
        sea(F, self.BASE + 5, H, {"day": "day", "morning": "day", "dusk": "dusk", "night": "night"}[sky_kind],
            t)
        if fall > 0:                                       # the downwind side greys out under the ash
            ash_veil(F, self.VX + 20, W, 20, self.BASE + 4, fall, "c1" if dark < 0.5 else "c0")
            rain_d = fall if rain is None else rain
            ash_rain(F, t, self.VX + 60, W, 30, H, rain_d * 0.8)
        if (max(surge) if isinstance(surge, tuple) else surge) > 0:
            self.draw_surge(F, t, surge, glow=sky_kind == "night")
        for lb in labels:
            lb(F, t)
        dim(F, dark, 3)
        return F

    def draw_surge(self, F, t, s, glow=False):
        """Avalanches of hot ash pouring down both flanks. s: 0..1 for both fronts, or (left, right)."""
        sl, sr = (s, s) if not isinstance(s, tuple) else s
        items = []
        for side, reach, sv in ((-1, 150, sl), (1, 230, sr)):
            front = sv * reach
            if front <= 0:
                continue
            for k in range(int(6 + front / 6)):
                d = front * (k / max(1, int(6 + front / 6)))
                x = self.VX + side * d
                xi = int(np.clip(x, 0, W - 1))
                ground = min(self.vtop_c[xi] + 4, self.BASE)
                r = 5 + 9 * (d / reach) + 2 * math.sin(t * 3 + k)
                items.append((x, ground - r * 0.5, r))
                items.append((x - side * 4, ground - r * 1.2, r * 0.7))
        puffs(F, items, ASH_DARK if glow else ASH)
        if glow:
            for x, y, r in items[::2]:
                disc(F, x, y + r * 0.7, r * 0.8, r * 0.25, "z1", thresh=0.5)


# ---------------------------------------------------------------------- a street in Pompeii
STREET_Y = 212             # top of the pavement
ROAD_Y = 220               # top of the road


def shopfront(L: Canvas, x0, x1, top, base, kind, rng):
    """One house front: a red dado, white or yellow upper plaster, a tiled roof, and a shop opening."""
    upper = ["n4", "y3", "t5", "n3"][int(rng.integers(0, 4))]
    L.rect(x0, top, x1, base, upper)
    L.rect(x0, base - 24, x1, base, "z2")                 # Pompeian red dado
    L.hline(x0, x1 - 1, base - 25, "z1")
    L.vline(x0, top, base - 1, "l3")
    # roof
    for k in range(4):
        L.hline(x0 - 3 + k, x1 + 2 - k, top - 1 - k, "z2" if k % 2 == 0 else "z1")
    L.hline(x0 - 3, x1 + 2, top - 1, "z3")
    # upper window
    for wx in range(x0 + 6, x1 - 8, 16):
        L.rect(wx, top + 8, wx + 5, top + 14, "w0")
        L.hline(wx - 1, wx + 5, top + 15, "l4")
    mid = (x0 + x1) // 2
    if kind == "bar":                                      # a thermopolium: an L-shaped counter with jars
        L.rect(mid - 22, base - 40, mid + 22, base, "w0")
        L.rect(mid - 20, base - 14, mid + 20, base, "l5")
        L.hline(mid - 20, mid + 19, base - 14, "n4")
        for jx in range(mid - 16, mid + 18, 9):
            L.rect(jx, base - 14, jx + 5, base - 12, "w1")
        for k in range(3):                                 # jugs on a shelf
            L.rect(mid - 14 + k * 10, base - 32, mid - 10 + k * 10, base - 26, "j2")
    elif kind == "bakery":                                 # an oven glowing at the back, loaves on a table
        L.rect(mid - 20, base - 40, mid + 20, base, "w0")
        L.fill(ellipse_mask(L.w, L.h, mid, base - 14, 10, 10) & (np.arange(L.h)[:, None] < base - 6), "j1")
        L.fill(ellipse_mask(L.w, L.h, mid, base - 12, 5, 5) & (np.arange(L.h)[:, None] < base - 6), "f2")
        L.rect(mid - 18, base - 8, mid + 18, base - 6, "w2")
        for k in range(5):
            L.rect(mid - 16 + k * 7, base - 11, mid - 12 + k * 7, base - 8, "j2")
    elif kind == "door":
        L.rect(mid - 8, base - 34, mid + 8, base, "w1")
        L.rect(mid - 7, base - 33, mid + 7, base, "w2")
        L.vline(mid, base - 33, base - 1, "w1")
    else:                                                  # an open shop
        L.rect(mid - 16, base - 36, mid + 16, base, "w0")
        for k in range(4):
            L.rect(mid - 14 + k * 8, base - 30, mid - 9 + k * 8, base - 20, ["y2", "z2", "b3", "v3"][k])
    L.vline(x1 - 1, top, base - 1, "l2")


def build_street(seed=4):
    """The background of the street: Vesuvius and sky are drawn per frame; this is the houses and road."""
    rng = np.random.default_rng(seed)
    L = Canvas(W, H)
    kinds = ["shop", "bar", "door", "bakery", "shop", "door"]
    spots = {}
    x = -6
    i = 0
    while x < W + 10:
        bw = int(rng.integers(70, 96))
        top = STREET_Y - int(rng.integers(64, 86))
        k = kinds[i % len(kinds)]
        shopfront(L, x, x + bw, top, STREET_Y, k, rng)
        spots.setdefault(k, []).append(((x + x + bw) // 2, top))
        spots.setdefault("all", []).append((x, x + bw, top))
        x += bw
        i += 1
    # raised pavement and road of big basalt polygons
    L.rect(0, STREET_Y, W, ROAD_Y, "l4")
    L.hline(0, W - 1, STREET_Y, "l5")
    L.rect(0, ROAD_Y - 2, W, ROAD_Y, "l2")
    L.rect(0, ROAD_Y, W, H, "c1")
    for _ in range(260):
        x, y = int(rng.integers(0, W)), int(rng.integers(ROAD_Y + 2, H))
        L.hline(x, x + int(rng.integers(4, 12)), y, "c0")
        L.px(x, y - 1, "c2")
    for y in (ROAD_Y + 12, ROAD_Y + 30):                    # cart ruts
        L.hline(0, W - 1, y, "c0")
    for sx in (200, 224, 248):                              # stepping stones
        L.fill(ellipse_mask(W, H, sx, 240, 9, 6), "l4")
        L.fill(ellipse_mask(W, H, sx - 1, 238, 7, 3), "l5")
        L.fill(outline_of(ellipse_mask(W, H, sx, 240, 9, 6)) & ~ellipse_mask(W, H, sx, 240, 9, 6), "o")
    return L, spots


def street_vesuvius(F: Canvas, t, erupt=0.0, canopy=0.0, puff_up=0.0, tones=ASH):
    """Vesuvius seen between the roofs at the end of the street (its summit at (96, 70))."""
    m, top = vesuvius_mask(W, H, 96, 150, 150, 100, crater=1.0 if erupt > 0 else 0.0)
    if erupt > 0:
        puffs(F, column_items(96, 54, t, grow=erupt, top=-30, canopy=canopy, drift=1.2), tones)
    elif puff_up > 0:
        for k in range(4):
            u = (k / 4 + t * 0.15) % 1.0
            puff(F, 100 + 8 * u, 46 - 26 * u, (2 + 6 * u) * puff_up, ASH)
    F.fill(m, "x2")
    F.fill(m & (np.arange(H)[:, None] > 92), "v2")
    F.fill(m & (np.arange(H)[:, None] > 92) & (np.arange(W)[None, :] > 110), "v1")
    F.fill(m & (np.arange(H)[:, None] <= 92) & (np.arange(W)[None, :] > 100), "x1")


class StreetView:
    """A street in Pompeii, side on: shops and a bar, a raised pavement, the road with stepping stones.
    people: list of (x0, speed, kind, phase_off, flip); kind is a rom() name or "run"."""

    def __init__(self):
        self.L, self.spots = build_street()
        g = np.random.default_rng(8).random((H // 2 + 1, W // 2 + 1))
        self.grit = g.repeat(2, 0).repeat(2, 1)[:H, :W]          # 2x2 pumice stones
        self.roof = next(r for r in self.spots["all"] if r[0] <= 224 < r[1])
        self.skies = {k: sky(k, W, H, horizon=150, sun=(420, 30) if k == "day" else None, sun_r=8)
                      for k in ("day", "ashsky", "ashnight")}

    def draw(self, t, sky_kind="day", erupt=0.0, canopy=0.0, puff_up=0.0, people=(), rain=0.0, pile=0.0,
             dark=0.0, shake=0.0, cracks=0.0, scaffold=0.0, collapse=None, surge=None, labels=()):
        F = self.skies[sky_kind].copy()
        street_vesuvius(F, t, erupt if sky_kind == "day" else 0.0, canopy, puff_up, ASH)
        if rain > 0:
            ash_veil(F, 0, W, 0, STREET_Y - 60, rain, "c1", edge_w=0)
        F.paste(self.L)
        if cracks > 0:                                     # earthquake cracks in the plaster of two houses
            n = int(cracks * 14)
            for (cx, cy) in ((130, 150), (330, 140)):
                x, y = cx, cy
                rng = np.random.default_rng(cx)
                for _ in range(n):
                    nx, ny = x + int(rng.integers(-3, 4)), y + int(rng.integers(2, 5))
                    F.line(x, y, nx, ny, "w0")
                    x, y = nx, ny
        if scaffold > 0:                                   # builders' scaffolding against a wall
            sx = 300
            hgt = int(70 * clamp01(scaffold))
            for x in (sx, sx + 30):
                F.vline(x, STREET_Y - hgt, STREET_Y - 1, "w2")
            for y in range(STREET_Y - hgt, STREET_Y, 18):
                F.hline(sx - 2, sx + 32, y, "w3")
        if collapse is not None and collapse > 0:          # one roof caves in under the weight
            k = clamp01(collapse)
            rx0, rx1, top = self.roof
            sag = int(30 * ease(k))
            F.rect(rx0 - 3, top - 6, rx1 + 3, top + sag, "w0")
            for x in range(rx0 - 3, rx1 + 3):               # the broken roof line, sagging in the middle
                d = 1 - abs((x - rx0) / max(1, rx1 - rx0) * 2 - 1)
                F.rect(x, top - 4 + int(sag * d), x + 1, top - 1 + int(sag * d), "z1")
            F.rect(rx0 - 3, top + sag, rx1 + 3, top + sag + 4, "c3")
            if 0.05 < k < 0.95:
                for j in range(6):
                    puff(F, rx0 + 6 + j * (rx1 - rx0) / 6, top - 6 - 14 * k + 3 * math.sin(j * 2 + t * 4),
                         4 + 9 * k, ASH)
        for (x0, sp, kind, off, flip) in people:
            x = x0 + sp * t
            if -40 < x < W + 10:
                ph = frame_of(t, 4, FPS * (1.6 if kind == "run" else 1.0), off)
                if kind == "run":
                    spr = rom("citizen", ph, BROWN, "hair", False, True, None)
                elif kind == "basket":
                    spr = rom("citizen", ph, LINEN, "hair", False, True, "basket")
                elif kind == "toga":
                    spr = rom("toga", ph, "senator", False)
                else:
                    spr = rom("citizen", ph, kind, "hair", False, True, None)
                F.sprite(spr, x, STREET_Y + 4 - spr.a.shape[0], flip)
        if pile > 0:                                       # pumice piling up in the street and on the sills
            lvl = int(H - (H - STREET_Y + 46) * clamp01(pile))
            ys = np.arange(H)[:, None]
            xs = np.arange(W)[None, :]
            top = lvl - 2 * np.sin(xs * 0.3) - np.sin(xs * 0.11) * 2
            m = ys >= top
            F.fill(m, "c3")
            F.fill(m & (self.grit < 0.22), "c2")
            F.fill(m & (self.grit > 0.86), "c4")
            F.fill(m & (self.grit > 0.97), "n3")
            F.fill(m & (ys < top + 1.5), "c4")
            F.fill(outline_of(m) & ~m, "c2")
        if rain > 0:
            ash_rain(F, t, 0, W, 0, H, rain * 1.6, c=("c3", "c4", "n3", "n4"), speed=80)
        if surge is not None and surge > 0:                # a wall of hot ash rolls in from the left
            front = -60 + (W + 160) * ease(clamp01(surge))
            xs = np.arange(W)[None, :].astype(float)
            ys = np.arange(H)[:, None].astype(float)
            # the front leans forward at the ground (it hugs the road) and churns as it comes
            edge = (front - 0.3 * (H - ys) + 9 * np.sin(ys * 0.07 + t * 4) + 5 * np.sin(ys * 0.19 - t * 7)
                    + 3 * np.sin(ys * 0.5 + t * 3))
            top = 34 + 12 * np.sin(xs * 0.04 + t * 2) + 7 * np.sin(xs * 0.11 - t * 3) + 3 * np.sin(xs * 0.3 + t)
            body = (xs < edge) & (ys >= top)
            g = bayer(H, W)
            swirl = (np.sin(xs * 0.05 + ys * 0.03 - t * 3) + np.sin(ys * 0.09 - xs * 0.02 + t * 2.2)
                     + 0.6 * np.sin((xs + ys) * 0.13 + t * 5))
            F.fill(body, "c1")
            F.fill(body & (swirl < -0.5) & (g < 0.6), "c0")
            F.fill(body & (swirl > 1.1) & (g < 0.5), "c2")
            rim = body & (xs > edge - 5)                    # a paler curling rim on the front
            F.fill(rim & (g < 0.6), "c2")
            F.fill(body & (xs > edge - 2), "c3")
            F.fill(body & (ys < top + 3) & (g < 0.5), "c2")   # and along the top
            hot = H - 46 + 6 * np.sin(xs * 0.08 - t * 4)    # glowing embers along its base
            F.fill(body & (ys > hot) & (g < 0.4), "z1")
            F.fill(body & (ys > hot + 16) & (g < 0.55), "z2")
            F.fill(body & (ys > hot + 30) & (g < 0.3), "f2")
        for lb in labels:
            lb(F, t)
        dim(F, dark, 3)
        if shake > 0:
            dx = int(round(shake * 3 * math.sin(t * 50)))
            dy = int(round(shake * 2 * math.sin(t * 37)))
            F.a[:] = np.roll(np.roll(F.a, dx, 1), dy, 0)
        return F


# ====================================================================== sets: intro and the town
WALKERS = [(-30, 16, BROWN, 0, False), (120, 11, "basket", 1, False), (300, -14, BLUE, 2, True),
           (420, -10, "toga", 3, True), (60, 9, GREEN, 1, False), (520, -18, RED, 0, True)]


def year_counter(F, t, t0, t1, y0, y1, x, y, k=2):
    u = ease(clamp01((t - t0) / max(0.1, t1 - t0)))
    yr = int(round(y0 + (y1 - y0) * u))
    label(F, x, y, f"AD {yr}", "y3", k)


@register("intro")
class Intro(PxSet):
    def build(self):
        self.bay = BayView()
        t1 = self.w(0, "by", lead=0.3)
        t2 = self.w(1, "it", lead=0.3)
        t_title = self.w(1, "this", lead=0.2)
        t_roman = self.w(0, "roman", lead=0.3)
        bay = self.bay

        def calm(t):
            def lbs(F, tt):
                label(F, 64, 14, "AD 79", "y3", 2, n=typed_n(tt, 0.4, 10))
                if tt > t_roman:
                    pointer(F, 362, 172, 362, 128, "POMPEII", "n4", n=typed_n(tt, t_roman, 16))
            return bay.draw(t, "morning", labels=[lbs]).a

        def timelapse(t):
            u = (t - t1) / max(0.5, t2 - t1)              # the whole day and night in a few seconds
            erupt = clamp01(u / 0.15)
            canopy = clamp01((u - 0.12) / 0.2)
            fall = clamp01((u - 0.2) / 0.2)
            dark = 0.25 + 0.55 * clamp01((u - 0.3) / 0.3)
            surge = clamp01((u - 0.6) / 0.25)
            buried = clamp01((u - 0.8) / 0.18)
            kind = "day" if u < 0.55 else "night"
            F = bay.draw(t, kind, erupt=erupt * (1 - buried), canopy=canopy * (1 - buried), fall=fall * (1 - buried),
                         dark=dark * (1 - buried * 0.7), surge=surge * (1 - buried), buried=buried,
                         glow=float(kind == "night"), sun=False)
            return F.a

        def hidden(t):
            tt = t - t2
            vines = clamp01(tt / 3.0)

            def lbs(F, _t):
                year_counter(F, tt, 0.2, 3.6, 79, 1748, 240, 40, 3)
                if t >= t_title:
                    label(F, 240, 96, "POMPEII'S LAST DAY", "n4", 3, n=typed_n(t, t_title, 22))
            return bay.draw(t, "day", buried=1.0, vines=vines, crater=True, labels=[lbs]).a

        self.shots = [Shot(0.0, calm, focus=lambda t: 330.0),
                      Shot(t1, timelapse, focus=lambda t: 260.0),
                      Shot(t2, hidden, focus=lambda t: 240.0),
                      Shot(self.dur + 50, self.thumb_frame)]
        self.thumb = (self.dur + 50, zoom_box(250, 118, 1.35), 40)

    def thumb_frame(self, t):
        F = self.bay.draw(3.0, "dusk", erupt=1.0, canopy=1.0, fall=0.55, dark=0.05, surge=(0.35, 0.55),
                          glow=1.0, sun=False)
        return F.a


@register("town")
class Town(PxSet):
    def build(self):
        st = StreetView()
        bay = BayView()
        self.st, self.bay = st, bay
        t1 = self.w(1, "behind", lead=0.3)
        t2 = self.w(2, "seventeen", lead=0.3)
        cues = {"shops": self.w(0, "shops", lead=0.2), "bars": self.w(0, "bars", lead=0.2),
                "bakeries": self.w(0, "bakeries", lead=0.2), "people": self.w(0, "eleven", lead=0.2)}
        sp = st.spots

        def street(t):
            def lbs(F, tt):
                if tt > cues["people"]:
                    label(F, 240, 8, "ABOUT 11000 PEOPLE", "y3", 2, n=typed_n(tt, cues["people"], 20))
                for key, kind, c in (("shops", "shop", "n4"), ("bars", "bar", "n4"), ("bakeries", "bakery", "n4")):
                    if tt > cues[key]:
                        x, top = sp[kind][0] if sp[kind][0][0] > 20 else sp[kind][-1]
                        pointer(F, x, top + 40, x, top - 16, kind.upper().replace("BAR", "SNACK BAR"), c,
                                n=typed_n(tt, cues[key], 16))
            return st.draw(t, "day", people=WALKERS, labels=[lbs]).a

        tv = self.w(1, "vesuvius", lead=0.2)
        tg = self.w(1, "vineyards", lead=0.2)
        tn = self.w(1, "nobody", lead=0.2)
        tq = self.w(1, "quiet", lead=0.2)

        def mountain(t):
            tt = t - t1

            def lbs(F, _):
                if t > tv:
                    label(F, BayView.VX, 40, "MOUNT VESUVIUS", "n4", 2, n=typed_n(t, tv, 18))
                if t > tg:
                    pointer(F, 150, 150, 92, 118, "VINEYARDS", "v4", n=typed_n(t, tg, 16))
                if t > tn:
                    label(F, BayView.VX, 58, "A VOLCANO? NOBODY KNEW", "y3", 1, n=typed_n(t, tn, 20))
            return bay.draw(t, "day", labels=[lbs]).a

        def mountain_cam(t):
            u = ease(clamp01((t - t1) / 3.0))
            return lerp_box(zoom_box(330, 150, 1.0), zoom_box(BayView.VX, 110, 1.5), u)

        tq62 = self.w(2, "earthquake", lead=0.3)
        trep = self.w(2, "builders", lead=0.3)
        twake = self.w(2, "mountain", lead=0.3)

        def quake(t):
            sh = clamp01(1 - abs(t - tq62 - 0.9) / 0.9) if t > tq62 else 0.0
            cr = clamp01((t - tq62 - 0.3) / 1.0)
            sc = clamp01((t - trep) / 1.2)

            def lbs(F, tt):
                if tt > t2:
                    label(F, 240, 8, "AD 62: AN EARTHQUAKE", "y3", 2, n=typed_n(tt, t2 + 0.2, 20))
                if tt > trep:
                    label(F, 316, 112, "STILL REPAIRING", "n4", 1, n=typed_n(tt, trep, 18))
            walkers = WALKERS[1:4] if t < tq62 else []
            return st.draw(t, "day", people=walkers, shake=sh, cracks=cr, scaffold=sc,
                           puff_up=clamp01((t - twake) / 0.8), labels=[lbs]).a

        self.shots = [Shot(0.0, street, focus=lambda t: 240.0),
                      Shot(t1, mountain, camera=mountain_cam, focus=lambda t: float(BayView.VX)),
                      Shot(t2, quake, focus=lambda t: 260.0)]


# ====================================================================== the eruption
def small_jet():
    from .jet_px import small_jet as sj
    return sj()


class ScaleView:
    """How high the column went: a height scale beside it, an airliner at cruising height for size."""

    def __init__(self, t_jet=2.0, t_top=4.0):
        self.t_jet, self.t_top = t_jet, t_top
        S = sky("day", W, H, horizon=270, sun=None)
        ys = np.arange(H)[:, None] * np.ones((1, W))
        S.a[:] = np.where((ys < 90)[..., None], C["a1"], S.a)       # thinner, darker air up high
        S.a[:] = np.where((ys < 40)[..., None], C["q2"], S.a)
        self.S = S

    def km_y(self, km):
        return 250 - km * 7.0                      # 0 km at y 250, 33 km near the top

    def draw(self, t):
        F = self.S.copy()
        grow = ease_out(clamp01(t / 3.2))
        top = self.km_y(33 * grow)
        m, mt = vesuvius_mask(W, H, 300, 256, 70, 12, crater=1.0)
        items = column_items(300, 244, t, grow=1.0, top=top, canopy=clamp01((grow - 0.9) * 10), drift=0.4,
                             spread=0.5, n=34)
        items = [(x, y, r * 1.2) for x, y, r in items if y > top - 10]
        puffs(F, items, ASH)
        F.fill(m, "x2")
        F.rect(0, 254, W, H, "v2")
        # the scale
        F.vline(60, int(self.km_y(35)), 250, "n4")
        for km in range(0, 36, 5):
            y = int(self.km_y(km))
            F.hline(56, 64, y, "n4")
            label(F, 50, y - 3, f"{km} KM", "n4", 1, anchor="r")
        if t > self.t_jet:
            y = int(self.km_y(11))
            jx = int(120 + 30 * (t - self.t_jet))
            F.sprite(small_jet(), jx, y - 10)
            label(F, jx + 30, y + 10, "AIRLINERS FLY HERE", "n4", 1, n=typed_n(t, self.t_jet, 20))
            F.hline(66, W - 1, y, "a5") if False else None
        if t > self.t_top:
            y = int(self.km_y(32))
            for x in range(66, 250, 4):
                F.px(x, y, "y3")
            label(F, 150, y - 12, "MORE THAN 30 KM UP", "y3", 2, n=typed_n(t, self.t_top, 20))
        label(F, 300, 258, "VESUVIUS", "n4", 1)
        return F


def stone_pine(F: Canvas, x, base, h, c=("v1", "v2", "v3"), trunk="w1"):
    """An Italian stone pine: a tall bare trunk and a flat umbrella crown."""
    F.rect(x - 1, base - h, x + 2, base, trunk)
    F.line(x, base - h * 0.7, x - h * 0.18, base - h * 0.92, trunk)
    F.line(x + 1, base - h * 0.75, x + h * 0.2, base - h * 0.95, trunk)
    w = h * 0.55
    cy = base - h
    disc(F, x, cy - w * 0.12, w * 0.95, w * 0.36, c[0])                  # the dome of the crown
    for dx, dy, r in ((-0.6, 0.05, 0.36), (-0.25, -0.1, 0.42), (0.2, -0.12, 0.44), (0.62, 0.04, 0.34)):
        disc(F, x + dx * w, cy + dy * w, r * w, r * w * 0.55, c[0])
    for dx, dy, r in ((-0.55, -0.02, 0.26), (-0.2, -0.17, 0.32), (0.18, -0.2, 0.32), (0.55, -0.05, 0.24)):
        disc(F, x + dx * w - 2, cy + dy * w - 1, r * w * 0.9, r * w * 0.42, c[1])
    for dx, dy in ((-0.45, -0.12), (-0.1, -0.26), (0.3, -0.25)):
        disc(F, x + dx * w - 3, cy + dy * w - 1, w * 0.12, w * 0.06, c[2])


class PlinyView:
    """Across the bay at Misenum: young Pliny on a villa terrace, the column far away over the water.
    At t_pine a stone pine slides in beside the cloud to show what he meant."""

    def __init__(self, t_name=0.5, t_pine=4.0, t_trunk=6.0, t_top=7.5):
        self.t_name, self.t_pine, self.t_trunk, self.t_top = t_name, t_pine, t_trunk, t_top
        S = sky("day", W, H, horizon=170, sun=None)
        self.S = S
        L = Canvas(W, H)
        # far shore and the mountain, small
        m, top = vesuvius_mask(W, H, 330, 168, 90, 46, crater=1.0)
        paint_mountain(L, m, top, 330, 168, 46)
        L.rect(0, 160, W, 168, "v2")
        sea(L, 168, 210, "day", 0.0, seed=4)
        # the terrace: a balustrade and two columns in the foreground
        L.rect(0, 206, W, H, "l4")
        L.hline(0, W - 1, 206, "l6")
        for k, y in enumerate((212, 220, 231, 246, 264)):          # paving in perspective
            L.hline(0, W - 1, y, "l3")
            step = 18 + k * 10
            for x in range((k * 7) % step, W, step):
                L.vline(x, y + 1, (212, 220, 231, 246, 264, 270)[k + 1] - 1, "l3")
        for x in range(4, 300, 12):
            L.rect(x, 186, x + 6, 206, "l5")
            L.vline(x + 5, 186, 205, "l3")
        L.rect(0, 182, 300, 187, "l6")
        L.hline(0, 299, 187, "l3")
        for cx in (16, 280):
            L.rect(cx - 7, 0, cx + 8, 206, "n4")
            L.vline(cx + 6, 0, 205, "l4")
            for y in range(0, 200, 6):
                L.px(cx - 3, y, "l5")
        self.L = L

    def draw(self, t):
        F = self.S.copy()
        puffs(F, column_items(330, 124, t, grow=1.0, top=40, canopy=0.7, drift=0.5, spread=0.45, n=24), ASH)
        F.paste(self.L)
        # young Pliny at the balustrade, writing
        spr = rom("toga", 0, "senator", True)
        F.sprite(spr, 200, 206 - spr.a.shape[0] + 2, True)
        F.rect(186, 176, 196, 182, "w2")             # his writing tablet on the rail
        F.hline(187, 194, 178, "w0")
        if t > self.t_name:
            label(F, 226, 132, "PLINY, AGE 17", "n4", 1, n=typed_n(t, self.t_name, 16))
            label(F, 262, 12, "MISENUM, ACROSS THE BAY", "y3", 1, n=typed_n(t, self.t_name, 20))
        if t > self.t_pine:
            u = ease_out(clamp01((t - self.t_pine) / 0.8))
            px = int(560 - 130 * u)
            stone_pine(F, px, 168, 90)
            label(F, px, 196, "A STONE PINE", "v4", 1, n=typed_n(t, self.t_pine + 0.6, 16))
            if t > self.t_trunk:
                label(F, 360, 100, "TRUNK", "n4", 1, n=typed_n(t, self.t_trunk, 14))
            if t > self.t_top:
                label(F, 330, 22, "SPREADING TOP", "n4", 1, n=typed_n(t, self.t_top, 16))
        return F


@register("eruption")
class Eruption(PxSet):
    def build(self):
        bay = BayView()
        self.bay = bay
        t_blew = self.w(0, "blew", lead=0.1)
        t_scale = self.w(0, "more", lead=0.4)
        t1 = self.w(1, "across", lead=0.3)
        t2 = self.w(2, "and", lead=0.3)
        t_1pm = self.w(0, "around", lead=0.1)

        def blow(t):
            erupt = clamp01((t - t_blew) / 2.0)
            shake = clamp01(1 - abs(t - t_blew - 0.3) / 0.6) if t > t_blew - 0.3 else 0.0

            def lbs(F, tt):
                label(F, 80, 34, "1 PM", "y3", 2, n=typed_n(tt, t_1pm, 10))
            F = bay.draw(t, "day", erupt=erupt, canopy=clamp01((t - t_blew - 1.6) / 2.0), crater=t > t_blew,
                         puff_up=1.0, labels=[lbs])
            if shake:
                F.a[:] = np.roll(F.a, int(round(shake * 3 * math.sin(t * 60))), 1)
            return F.a

        def blow_cam(t):
            u = ease(clamp01((t - t_blew) / 2.5))
            return lerp_box(zoom_box(BayView.VX, 120, 1.4), FULL, u)

        scale = ScaleView(t_jet=1.6, t_top=3.4)
        sc_t0 = t_scale
        pl = PlinyView(t_name=0.4, t_pine=self.w(1, "pine", lead=0.3) - t1, t_trunk=self.w(1, "trunk", lead=0.2) - t1,
                       t_top=self.w(1, "spreading", lead=0.2) - t1)
        t_wind = self.w(2, "wind", lead=0.2)
        t_pomp = self.w(2, "pompeii", lead=0.3)

        def wind(t):
            def lbs(F, tt):
                if tt > t_wind:
                    k = clamp01((tt - t_wind) / 0.8)
                    x1 = int(230 + 140 * k)
                    for dy in (0, 1, 2):
                        F.hline(230, x1, 40 + dy, "n4")
                    for k2 in range(6):
                        F.vline(x1 + 5 - k2, 41 - k2, 41 + k2, "n4")
                    label(F, 300, 24, "WIND", "n4", 2, n=typed_n(tt, t_wind, 10))
                if tt > t_pomp:
                    pointer(F, 362, 172, 362, 128, "POMPEII", "y3", n=typed_n(tt, t_pomp, 16))
            return bay.draw(t, "day", erupt=1.0, canopy=1.0, fall=clamp01((t - t2) / 2.0), dark=0.1,
                            labels=[lbs]).a

        self.shots = [Shot(0.0, blow, camera=blow_cam, focus=lambda t: float(BayView.VX)),
                      Shot(sc_t0, lambda t: scale.draw(t - sc_t0).a, focus=lambda t: 200.0),
                      Shot(t1, lambda t: pl.draw(t - t1).a,
                           focus=lambda t: 248.0 + 72.0 * ease(clamp01((t - t1 - pl.t_pine + 0.5) / 1.5))),
                      Shot(t2, wind, focus=lambda t: 300.0)]


# ====================================================================== raining stones
@register("pumice")
class Pumice(PxSet):
    def build(self):
        st = StreetView()
        t_rain = self.w(0, "rain", lead=0.2)
        t_night = self.w(0, "night", lead=0.3)
        t1 = self.w(1, "many", lead=0.3)
        t_others = self.w(1, "others", lead=0.2)
        t2 = self.w(2, "but", lead=0.3)
        t_piled = self.w(2, "piled", lead=0.3)
        t_roofs = self.w(2, "roofs", lead=0.2)
        door = st.spots["door"][0] if st.spots["door"][0][0] > 30 else st.spots["door"][1]

        def sky_for(t):
            return "day" if t < t_rain + 2.0 else "ashsky"

        def state(t):
            rain = clamp01((t - t_rain) / 1.0)
            dark = 0.15 * rain + 0.45 * clamp01((t - t_night + 0.5) / 2.0)
            return rain, dark

        def falling(t):
            rain, dark = state(t)

            def lbs(F, tt):
                if tt > t_rain:
                    label(F, 240, 8, "RAINING STONES", "n4", 2, n=typed_n(tt, t_rain, 18))
                if tt > t_night:
                    label(F, 240, 28, "3 PM AND DARK AS NIGHT", "y3", 1, n=typed_n(tt, t_night, 22))
            walkers = [(-30, 16, BROWN, 0, False), (300, -14, BLUE, 2, True)] if t < t_rain + 2 else []
            return st.draw(t, sky_for(t), erupt=1.0, canopy=1.0, people=walkers, rain=rain, dark=dark,
                           pile=0.12 * clamp01((t - t_rain) / 8.0), labels=[lbs]).a

        def running(t):
            rain, dark = state(t)
            people = [(-20 - 60 * k, 50 + 8 * (k % 3), "run" if k % 2 else "basket", k, False) for k in range(6)]
            people = [(x0 - 50 * (t1), sp, kd, off, fl) for (x0, sp, kd, off, fl) in people]

            def lbs(F, tt):
                if tt > t1:
                    label(F, 240, 8, "MANY RAN", "n4", 2, n=typed_n(tt, t1, 14))
                if tt > t_others:
                    x, top = door
                    pointer(F, x, STREET_Y - 30, x, top - 18, "OTHERS SHELTERED INSIDE", "y3",
                            n=typed_n(tt, t_others, 20))
                    if int(tt * 2) % 2 == 0:
                        F.rect(x - 2, STREET_Y - 30, x + 3, STREET_Y - 25, "f3")
            return st.draw(t, "ashsky", erupt=1.0, canopy=1.0, people=people, rain=1.0, dark=dark,
                           pile=0.12 + 0.15 * clamp01((t - t1) / 6.0), labels=[lbs]).a

        def piling(t):
            p = 0.27 + 0.73 * ease(clamp01((t - t_piled) / 3.5))
            coll = clamp01((t - t_roofs) / 1.6) if t > t_roofs else 0.0

            def lbs(F, tt):
                lvl = int(H - (H - STREET_Y + 46) * p)
                F.vline(452, lvl, STREET_Y - 1, "y3")
                F.hline(447, 457, STREET_Y - 1, "y3")
                F.hline(447, 457, lvl, "y3")
                m = 2.0 * clamp01((STREET_Y - lvl) / 46)
                if tt > t_piled and m > 0.1:
                    label(F, 452, lvl - 12, f"{m:.1f} M" if m < 2 else "2 M+", "y3", 1)
                if tt > t_roofs:
                    label(F, 224, 70, "ROOFS CAVE IN", "n4", 2, n=typed_n(tt, t_roofs, 16))
            return st.draw(t, "ashsky", erupt=1.0, canopy=1.0, rain=1.0, dark=0.55, pile=p, collapse=coll,
                           labels=[lbs]).a

        self.shots = [Shot(0.0, falling, focus=lambda t: 240.0),
                      Shot(t1, running, focus=lambda t: 240.0),
                      Shot(t2, piling, focus=lambda t: 230.0)]


# ====================================================================== the rescue
def galley(F: Canvas, x, y, t, s=1.0, row=True, lantern=False, flip=False):
    """A Roman warship side on, bow to the right: a long dark hull, a bronze ram, a row of oars,
    a mast with the sail furled, an eye painted on the bow. (x, y) is the waterline at the stern."""
    L = 96
    pts = [(0, -12), (6, -6), (L - 10, -6), (L, -10), (L + 4, -8), (L - 2, 0), (L + 6, 2), (L - 4, 3), (8, 3), (0, -4)]
    sgn = -1 if flip else 1
    P = [(x + sgn * px * s, y + py * s) for px, py in pts]
    hull = poly_mask(F.w, F.h, P)
    F.fill(hull, "w1")
    F.fill(hull & (np.arange(F.h)[:, None] < y - 3 * s), "w2")
    F.fill(outline_of(hull) & ~hull, "o")
    F.rect(min(x + sgn * (L - 2) * s, x + sgn * (L + 6) * s), y, max(x + sgn * (L - 2) * s, x + sgn * (L + 6) * s) + 1,
           y + 3 * s, "y2")                                            # the ram
    F.px(x + sgn * (L - 7) * s, y - 7 * s, "n4")                       # the eye
    F.px(x + sgn * (L - 7) * s, y - 8 * s, "o")
    mx = x + sgn * 48 * s
    F.vline(mx, y - 34 * s, y - 6 * s, "w2")
    F.hline(mx - 16 * s, mx + 16 * s, y - 32 * s, "w2")
    F.rect(mx - 15 * s, y - 31 * s, mx + 16 * s, y - 29 * s, "n3")       # the furled sail
    ph = (t * 3) % 1.0 if row else 0.25
    for k in range(12):                                                  # oars
        ox = x + sgn * (14 + k * 6) * s
        a = math.sin(ph * 6.283 + k * 0.1)
        F.line(ox, y - 2 * s, ox - sgn * (3 + 4 * a) * s, y + 6 * s, "w3")
    if lantern:
        lx = x + sgn * 4 * s
        F.rect(lx - 1, y - 16 * s, lx + 2, y - 13 * s, "f3" if int(t * 3) % 3 else "f2")


class FleetView:
    """Warships crossing the bay toward the shore under the falling ash; pumice floating on the water."""

    def __init__(self):
        self.S = sky("dusk", W, H, horizon=150, sun=None)

    def draw(self, t, stop=0.0, rafts=0.0, labels=(), dark=0.15):
        F = self.S.copy()
        puffs(F, column_items(120, 112, t, grow=1.0, top=-20, canopy=1.0, drift=1.0, spread=0.9, n=22), ASH_DARK)
        disc(F, 120, 116, 40, 14, "z1", thresh=0.4)          # firelight under the column
        disc(F, 120, 116, 18, 7, "f1", thresh=0.5)
        m, top = vesuvius_mask(W, H, 120, 150, 110, 50, crater=1.0)
        F.fill(m, "x1")
        F.fill(m & (np.arange(H)[:, None] > 128), "g1")
        F.rect(0, 146, W, 152, "g1")
        sea(F, 150, H, "night", t, seed=7)
        ash_veil(F, 140, W, 0, 150, 0.5, "c1")
        if rafts > 0:                                           # a raft of floating pumice near the shore
            rng = np.random.default_rng(2)
            for _ in range(int(900 * rafts)):
                x, y = rng.uniform(0, W), rng.uniform(151, 151 + 40 * rafts)
                F.px(x + 3 * math.sin(t + y), y, ("c3", "c4", "n3")[int(rng.integers(0, 3))])
        adv = 50 * t * (1 - stop) + 50 * min(t, 2.5) * stop
        for k, (x0, y0) in enumerate(((40, 200), (-120, 232), (170, 252))):
            galley(F, x0 + adv * 0.6, y0, t + k * 0.3, 1.4 if k == 0 else 1.1, row=stop < 1)
        ash_rain(F, t, 0, W, 0, H, 1.0, speed=70)
        for lb in labels:
            lb(F, t)
        dim(F, dark, 3)
        return F


@register("rescue")
class Rescue(PxSet):
    def build(self):
        fv = FleetView()
        bay = BayView()
        t_adm = self.w(0, "admiral", lead=0.3)
        t_ships = self.w(0, "warships", lead=0.3)
        t1 = self.w(1, "the", lead=0.3)
        t_ashore = self.w(1, "went", lead=0.3)
        t_stab = self.w(1, "stabiae", lead=0.3)
        t_died = self.w(1, "he", 1, lead=0.3) if True else 0

        def ships(t):
            def lbs(F, tt):
                label(F, 240, 8, "PLINY THE ELDER", "n4", 2, n=typed_n(tt, 0.4, 16))
                if tt > t_adm:
                    label(F, 240, 26, "ADMIRAL OF THE ROMAN FLEET", "y3", 1, n=typed_n(tt, t_adm, 22))
                if tt > t_ships:
                    label(F, 240, 38, "SAILING TO THE RESCUE", "n4", 1, n=typed_n(tt, t_ships, 22))
            return fv.draw(t, labels=[lbs]).a

        def blocked(t):
            tt = t - t1
            rafts = clamp01(tt / 1.5)

            def lbs(F, _):
                if tt > 0.6:
                    label(F, 240, 8, "THE SHORE WAS BLOCKED", "n4", 2, n=typed_n(tt, 0.6, 20))
            return fv.draw(t, stop=1.0, rafts=rafts, labels=[lbs], dark=0.4).a

        def stabiae(t):
            def lbs(F, tt):
                if tt > t_stab:
                    pointer(F, BayView.STABIAE, 176, BayView.STABIAE - 20, 120, "STABIAE", "y3",
                            n=typed_n(tt, t_stab, 14))
                k = clamp01((tt - t_ashore) / 2.0)
                galley(F, int(260 + 150 * k), 214, tt, 0.5, row=k < 1, lantern=True)
                if tt > t_died:
                    label(F, 380, 84, "HE NEVER MADE IT HOME", "n4", 1, n=typed_n(tt, t_died, 18))
            return bay.draw(t, "day", erupt=1.0, canopy=1.0, fall=1.0, dark=0.6, sun=False, labels=[lbs]).a

        def stab_cam(t):
            return zoom_box(380, 150, 1.6)

        self.shots = [Shot(0.0, ships, focus=lambda t: 200.0),
                      Shot(t1, blocked, focus=lambda t: 200.0),
                      Shot(t_ashore, stabiae, camera=stab_cam, focus=lambda t: 400.0)]


# ====================================================================== the surge
@register("surge")
class Surge(PxSet):
    def build(self):
        bay = BayView()
        st = StreetView()
        t_coll = self.w(0, "collapse", lead=0.3)
        t_aval = self.w(0, "avalanches", lead=0.3)
        t_pyro = self.w(0, "pyroclastic", lead=0.2)
        t_fast = self.w(0, "faster", lead=0.2)
        t1 = self.w(1, "the", lead=0.3)
        t_herc = self.w(1, "herculaneum", lead=0.2)
        t_early = self.w(1, "early", lead=0.2)
        t_pomp = self.w(1, "pompeii", lead=0.4)
        t2 = self.w(2, "they", lead=0.3)
        t_hot = self.w(2, "hundreds", lead=0.2)

        def flow(t):
            coll = clamp01((t - t_coll) / 2.5)
            sl = 0.35 * clamp01((t - t_aval) / 3.0) + 0.65 * clamp01((t - t_herc + 0.6) / 1.4)
            sr = 0.3 * clamp01((t - t_aval) / 3.0) + 0.7 * clamp01((t - t_pomp + 0.8) / 1.6)
            dawn = clamp01((t - t_early) / 3.0)

            def lbs(F, tt):
                label(F, 410, 12, "MIDNIGHT" if tt < t_early else "7 AM", "y3", 2,
                      n=typed_n(tt, 0.3 if tt < t_early else t_early, 12))
                if t_pyro < tt < t1:
                    label(F, 240, 34, "PYROCLASTIC SURGES", "n4", 2, n=typed_n(tt, t_pyro, 20))
                if t_fast < tt < t1:
                    label(F, 240, 54, "FASTER THAN ANYONE COULD RUN", "y3", 1, n=typed_n(tt, t_fast, 22))
                if tt > t_herc:
                    pointer(F, 114, 178, 114, 132, "HERCULANEUM", "n4", n=typed_n(tt, t_herc, 16))
                if tt > t_pomp:
                    pointer(F, 362, 178, 362, 132, "POMPEII", "y3", n=typed_n(tt, t_pomp, 14))
            F = bay.draw(t, "night", erupt=1.0, canopy=1.0 - 0.5 * coll, collapse=coll * 0.8, fall=0.8,
                         dark=0.1 - 0.1 * dawn, surge=(sl, sr), glow=1.0, sun=False, labels=[lbs])
            return F.a

        def heat(t):
            sg = clamp01((t - t2 - 0.3) / 3.0)

            def lbs(F, tt):
                if tt > t_hot:
                    label(F, 240, 30, "HUNDREDS OF DEGREES", "n4", 2, n=typed_n(tt, t_hot, 20))
            return st.draw(t, "ashnight", rain=0.6, dark=0.45, pile=1.0, surge=sg, labels=[lbs]).a

        self.shots = [Shot(0.0, flow, focus=lambda t: 230.0),
                      Shot(t2, heat, focus=lambda t: 240.0)]


# ====================================================================== lost, and found again
GROUND = 74        # the modern ground surface in the cut-away
ROMAN = 214        # the Roman street level


class CutView:
    """A slice through the ground: vineyards on top, the layers of ash and pumice, the buried town."""

    def __init__(self):
        L = Canvas(W, H)
        ys = np.arange(H)[:, None] * np.ones((1, W))
        xs = np.arange(W)[None, :] * np.ones((H, 1))
        rng = np.random.default_rng(6)
        g = rng.random((H // 2 + 1, W // 2 + 1)).repeat(2, 0).repeat(2, 1)[:H, :W]
        # Roman ground below the street
        L.rect(0, ROMAN, W, H, "w2")
        L.fill((ys >= ROMAN) & (g > 0.8), "w1")
        L.rect(0, ROMAN, W, ROMAN + 3, "c1")                           # the paved street
        # the buried houses: walls in section, rooms full of pumice
        self.walls = []
        for x0, x1, top in ((20, 120, 138), (150, 270, 126), (300, 380, 146), (395, 470, 132)):
            for wx in (x0, x1 - 10):
                L.rect(wx, top, wx + 10, ROMAN, "n3")
                L.vline(wx + 9, top, ROMAN - 1, "l4")
                L.rect(wx, ROMAN - 24, wx + 10, ROMAN, "z2")
                for k in range(4):                          # broken, jagged tops
                    L.rect(wx + k * 3, top - (k * 5) % 7, wx + k * 3 + 3, top, "n3")
            self.walls.append((x0, x1, top))
        walls = (L.m.copy())
        for x0, x1, top in self.walls:
            L.rect(x0 + 10, ROMAN - 3, x1 - 10, ROMAN, "n4")          # a mosaic floor
            for x in range(x0 + 10, x1 - 10, 4):
                L.rect(x, ROMAN - 3, x + 2, ROMAN - 1, "b3")
        floors = L.m & ~walls
        # pumice fills everything up to the line, then the grey ash beds of the surges, then soil
        pum = (ys >= 150) & (ys < ROMAN) & ~walls & ~floors
        L.fill(pum, "c3")
        L.fill(pum & (g < 0.25), "c2")
        L.fill(pum & (g > 0.88), "c4")
        for x0, x1, top in self.walls:                      # the roofs fell in and lie in the pumice
            y = 176 + (x0 % 3) * 6
            L.line(x0 + 12, y, x1 - 12, y + 8, "z1")
            L.line(x0 + 12, y + 1, x1 - 12, y + 9, "z2")
            L.line(x0 + 12, y + 2, x1 - 12, y + 10, "z1")
        ax = self.walls[2][0] + 30                          # an amphora left standing in a room
        L.fill(ellipse_mask(W, H, ax, ROMAN - 14, 6, 9), "j2")
        L.rect(ax - 2, ROMAN - 28, ax + 3, ROMAN - 22, "j2")
        L.fill(ellipse_mask(W, H, ax - 2, ROMAN - 16, 2, 5), "j3")
        for k, (y0, y1, c) in enumerate(((132, 150, "c1"), (118, 132, "n2"), (104, 118, "c2"), (90, 104, "n1"))):
            band = (ys >= y0 + 2 * np.sin(xs * 0.05 + k)) & (ys < y1 + 2 * np.sin(xs * 0.05 + k + 1)) & ~walls
            L.fill(band, c)
            L.fill(band & (g > 0.9), "c3")
        soil = (ys >= GROUND) & (ys < 92 + 2 * np.sin(xs * 0.05 + 3)) & ~walls
        L.fill(soil, "w2")
        L.fill(soil & (g > 0.8), "w3")
        L.fill(soil & (g < 0.15), "w1")
        self.L = L
        self.S = sky("day", W, H, horizon=GROUND, sun=(420, 26), sun_r=8)

    def draw(self, t, vines=1.0, years=None, ruler=0.0, labels=(), shaft=0.0, sky_kind=None):
        F = self.S.copy()
        F.paste(self.L)
        # the farm on top
        F.rect(0, GROUND - 2, W, GROUND, "v2")
        if vines > 0:
            n = int(vines * 24)
            for k in range(n):
                x = 10 + k * 20
                F.vline(x, GROUND - 12, GROUND - 2, "w1")
                F.hline(x - 6, x + 6, GROUND - 12, "w1")
                for dx in range(-7, 8, 2):
                    F.rect(x + dx, GROUND - 16 + (dx * 3) % 4, x + dx + 2, GROUND - 12, "v3" if dx % 4 else "v2")
                if int(vines * 10) % 2 == 0 and k % 3 == 0:
                    F.rect(x - 2, GROUND - 11, x, GROUND - 8, "p2")       # grapes
        if shaft > 0:                                   # a digging shaft down to the top of a wall
            x0, x1, top = self.walls[1]
            depth = GROUND + (top + 4 - GROUND) * clamp01(shaft)
            F.rect(x0 - 10, GROUND - 1, x0 + 14, depth, "w0")
            F.rect(x0 - 10, GROUND - 1, x0 - 8, depth, "w1")
            F.rect(x0 + 12, GROUND - 1, x0 + 14, depth, "w1")
        if ruler > 0:
            x = 462
            y1 = GROUND + (ROMAN - GROUND) * ease(clamp01(ruler))
            F.vline(x, GROUND, int(y1), "y3")
            F.hline(x - 4, x + 4, GROUND, "y3")
            F.hline(x - 4, x + 4, int(y1), "y3")
            if ruler >= 1:
                label(F, x - 6, (GROUND + ROMAN) // 2, "4 TO 6 M", "y3", 1, anchor="r")
        if years is not None:
            label(F, 240, 10, f"AD {int(years)}", "y3", 2)
        for lb in labels:
            lb(F, t)
        return F


@register("lost")
class Lost(PxSet):
    def build(self):
        bay = BayView()
        cut = CutView()
        t_four = self.w(0, "four", lead=0.4)
        t_tops = self.w(0, "only", lead=0.3)
        t1 = self.w(1, "over", lead=0.3)
        t_forgot = self.w(1, "forgot", lead=0.2)
        t_farm = self.w(1, "farmers", lead=0.2)

        def after(t):
            def lbs(F, tt):
                label(F, 240, 30, "WHEN IT WAS OVER", "n4", 2, n=typed_n(tt, 0.3, 18))
            return bay.draw(t, "morning", buried=1.0, dark=0.35, sun=False, crater=True, labels=[lbs]).a

        def layers(t):
            def lbs(F, tt):
                label(F, 150, 150, "PUMICE", "n4", 1)
                label(F, 150, 106, "ASH FROM THE SURGES", "n4", 1)
                label(F, 330, 196, "POMPEII", "y3", 1)
            return cut.draw(t, vines=0.0, ruler=clamp01((t - t_four) / 1.5), labels=[lbs]).a

        def forgot(t):
            tt = t - t1
            y = 79 + (1748 - 79) * ease(clamp01(tt / 6.0))

            def lbs(F, _):
                if t > t_forgot:
                    label(F, 240, 30, "FORGOTTEN", "n4", 2, n=typed_n(t, t_forgot, 14))
                if t > t_farm:
                    label(F, 240, 48, "VINEYARDS ON TOP", "v4", 1, n=typed_n(t, t_farm, 18))
            return cut.draw(t, vines=clamp01((t - t_farm + 1.0) / 2.0), years=y, labels=[lbs]).a

        self.shots = [Shot(0.0, after, focus=lambda t: 340.0),
                      Shot(t_four, layers, focus=lambda t: 300.0),
                      Shot(t1, forgot, focus=lambda t: 240.0)]


def inscription(F: Canvas, t, x0, y0, w, h, lit=0.0):
    """A marble slab with carved letters; lit 0..1 picks out POMPEIANORVM in gold."""
    F.rect(x0, y0, x0 + w, y0 + h, "l5")
    F.rect(x0 + 2, y0 + 2, x0 + w - 2, y0 + h - 2, "l6")
    F.hline(x0, x0 + w - 1, y0 + h - 1, "l3")
    F.vline(x0 + w - 1, y0, y0 + h - 1, "l3")
    rng = np.random.default_rng(1)
    for _ in range(40):                                  # chips and stains
        F.px(int(rng.integers(x0 + 2, x0 + w - 2)), int(rng.integers(y0 + 2, y0 + h - 2)), "l4")
    ptext(F, x0 + w // 2, y0 + 14, "REI PVBLICAE", "l2", "l4", "m", k=2)
    ptext(F, x0 + w // 2, y0 + 38, "POMPEIANORVM", "y2" if lit > 0 else "l2", "l4", "m", k=2)
    if lit > 0:
        for k in range(3):
            if int(t * 6 + k) % 3 == 0:
                F.px(x0 + w // 2 - 60 + k * 50, y0 + 34, "n4")


@register("found")
class Found(PxSet):
    def build(self):
        cut = CutView()
        t_dig = self.w(0, "diggers", lead=0.3)
        t_insc = self.w(0, "inscription", lead=0.3)
        t1 = self.w(1, "in", lead=0.3)
        t_fio = self.w(1, "giuseppe", lead=0.2)
        t_hollow = self.w(1, "hollow", lead=0.2)
        t_plaster = self.w(1, "plaster", lead=0.2)
        t_casts = self.w(1, "casts", lead=0.2)

        def dig(t):
            def lbs(F, tt):
                label(F, 240, 10, "AD 1748", "y3", 2)
                x0, x1, top = cut.walls[1]
                k = clamp01((tt - t_dig) / 2.5)
                F.sprite(vic("man", frame_of(tt, 4) if k < 1 else 0, "cap", ("w", "W", "x"), k >= 1),
                         x0 - 34, GROUND - 46)
                if k >= 1:
                    pointer(F, x0 + 2, top + 2, x0 + 70, top - 26, "BURIED WALLS", "n4",
                            n=typed_n(tt, t_dig + 2.5, 16))
            return cut.draw(t, vines=1.0, shaft=clamp01((t - t_dig) / 2.5), labels=[lbs]).a

        def stone(t):
            F = Canvas(W, H, fill="w0")
            F.m[:] = True
            inscription(F, t, 90, 70, 300, 60, lit=float(t > t_insc + 1.2))
            label(F, 240, 30, "AN INSCRIPTION", "n4", 2, n=typed_n(t, t_insc, 16))
            if t > t_insc + 1.2:
                label(F, 240, 160, "TOWN COUNCIL OF THE POMPEIANS", "n4", 1, n=typed_n(t, t_insc + 1.2, 22))
                label(F, 240, 190, "IT WAS POMPEII", "y3", 2, n=typed_n(t, t_insc + 2.4, 16))
            return F.a

        def plaster(t):
            tt = t - t1
            pour = clamp01((t - t_plaster) / 3.0)

            def lbs(F, _):
                label(F, 140, 26, "AD 1863", "y3", 2)
                spr = vic("man", 0, "tophat", COAT, True)
                hx, hy = 260, 150                             # the hollow, in the ash
                F.rect(hx - 1, GROUND, hx + 2, hy - 10, "w0")  # the little hole he made down to it
                F.sprite(spr, hx - 30, GROUND - 44)
                if t > t_fio:
                    label(F, 150, 50, "GIUSEPPE FIORELLI", "n4", 1, n=typed_n(t, t_fio, 18))
                hol = ellipse_mask(W, H, hx, hy, 46, 13) | ellipse_mask(W, H, hx - 30, hy + 2, 16, 9)
                F.fill(hol, "w0")
                F.fill(outline_of(hol) & ~hol, "c3")
                if pour > 0:
                    lvl = hy + 13 - 26 * pour
                    F.fill(hol & (np.arange(H)[:, None] >= lvl), "n4")
                    F.rect(hx - 1, GROUND, hx + 2, hy - 10, "n4")
                    F.rect(hx + 4, GROUND - 26, hx + 14, GROUND - 14, "w2")     # the bucket
                if t > t_hollow:
                    pointer(F, hx + 40, hy + 4, 370, hy + 40, "A HOLLOW IN THE ASH", "n4",
                            n=typed_n(t, t_hollow, 18))
                if t > t_plaster:
                    pointer(F, hx + 14, GROUND - 20, 360, GROUND - 46, "PLASTER", "n4", n=typed_n(t, t_plaster, 12))
                if t > t_casts and pour >= 1:
                    label(F, 260, 96, "THE CASTS KEEP THEIR SHAPE", "y3", 1, n=typed_n(t, t_casts, 20))
            return cut.draw(t, vines=1.0, labels=[lbs]).a

        def plaster_cam(t):
            return zoom_box(260, 120, 1.35)

        self.shots = [Shot(0.0, dig, focus=lambda t: 200.0),
                      Shot(t_insc, stone, focus=lambda t: 240.0),
                      Shot(t1, plaster, camera=plaster_cam, focus=lambda t: 260.0)]


# ====================================================================== frozen in time
def loaf(F: Canvas, cx, cy, r, burnt=True):
    """A round Roman loaf, scored into eight wedges (the carbonised ones from Pompeii look just like this)."""
    c = ("w0", "x1", "x2") if burnt else ("w1", "x3", "y2")
    disc(F, cx, cy, r + 1, r * 0.62 + 1, "o")
    disc(F, cx, cy, r, r * 0.62, c[1])
    disc(F, cx - r * 0.25, cy - r * 0.2, r * 0.6, r * 0.35, c[2])
    for k in range(8):
        a = k * math.pi / 4
        F.line(int(cx), int(cy), int(cx + math.cos(a) * r * 0.85), int(cy + math.sin(a) * r * 0.53), c[0])
    disc(F, cx, cy, 1.6, 1.2, c[0])


def millstone(F: Canvas, x, base):
    """A Pompeian donkey mill: an hourglass of grey lava on a round base."""
    F.rect(x - 28, base - 14, x + 28, base, "l3")
    F.hline(x - 28, x + 27, base - 14, "l4")
    for k in range(56):                                # two cones, point to point
        hw = 7 + abs(k - 28) * 0.8
        F.hline(int(x - hw), int(x + hw), base - 14 - k, "l3" if k % 9 else "l2")
        F.hline(int(x - hw), int(x - hw) + 2, base - 14 - k, "l4")
        F.hline(int(x + hw) - 2, int(x + hw), base - 14 - k, "l2")
    F.rect(x - 20, base - 76, x + 20, base - 68, "w1")  # the wooden frame the donkey pulled
    F.hline(x - 40, x + 40, base - 73, "w2")


class BakeryView:
    """Inside a bakery: a brick dome oven, two lava mills, loaves still inside."""
    OX, OY = 240, 196                     # the middle of the oven floor

    def __init__(self):
        L = Canvas(W, H)
        ys = np.arange(H)[:, None]
        xs = np.arange(W)[None, :]
        L.rect(0, 0, W, 196, "n2")                     # plastered wall, worn
        L.fill((ys < 196) & (bayer(H, W) < 0.15), "n1")
        L.rect(0, 150, W, 196, "z1")                   # a dark red dado
        L.rect(0, 196, W, H, "l2")                     # floor of lava stone
        for k in range(160):
            x, y = (k * 97) % W, 198 + (k * 37) % (H - 198)
            L.hline(x, x + 6, y, "l1")
        # the oven: a square brick block with a domed chamber and an arched mouth
        ox, oy = self.OX, self.OY
        L.rect(ox - 110, 64, ox + 110, oy + 10, "z2")
        for y in range(64, oy + 10, 5):                # brick courses
            L.hline(ox - 110, ox + 109, y, "z1")
            for x in range(ox - 110 + (8 if (y // 5) % 2 else 0), ox + 110, 16):
                L.vline(x, y, min(y + 4, oy + 9), "z1")
        L.rect(ox - 116, 58, ox + 116, 64, "l4")       # a stone cornice
        L.rect(ox - 30, 20, ox + 30, 58, "z2")         # the flue
        L.rect(ox - 26, 20, ox + 26, 24, "w0")
        mouth = ellipse_mask(W, H, ox, oy - 34, 62, 58) & (ys < oy)
        L.fill(outline_of(mouth) & ~mouth, "l4")
        L.fill(mouth, "w0")
        L.fill(mouth & (ys > oy - 30) & (bayer(H, W) < 0.35), "x1")     # last embers' glow
        L.rect(ox - 70, oy, ox + 70, oy + 6, "l4")     # the stone sill
        L.hline(ox - 70, ox + 69, oy, "l5")
        self.mouth = mouth
        self.L = L

    def draw(self, t, loaves=1.0, labels=()):
        F = self.L.copy()
        millstone(F, 62, 250)
        millstone(F, 418, 250)
        n = int(8 * clamp01(loaves) + 0.5)
        spots = [(-36, -6), (0, -6), (36, -6), (-50, -2), (-14, -1), (22, -1), (52, -2), (-30, 2)]
        for k, (dx, dy) in enumerate(spots[:n]):
            loaf(F, self.OX + dx, self.OY + dy - 6, 12)
        for lb in labels:
            lb(F, t)
        return F


def duck(F: Canvas, x, y, flip=False):
    """A mallard hanging head down, as painted on the counter of a snack bar in Pompeii."""
    s = -1 if flip else 1
    F.line(x, y - 6, x, y, "w1")                       # the string
    F.line(x - 2, y, x + 2, y, "y2")                   # feet
    F.line(x, y, x, y + 4, "y2")
    disc(F, x, y + 14, 6, 11, "o")
    disc(F, x, y + 14, 5, 10, "w2")
    disc(F, x - 1, y + 12, 3, 6, "x3")                 # paler wing edge
    F.line(x + 2 * s, y + 6, x + 2 * s, y + 18, "n3")
    disc(F, x, y + 26, 2, 2, "n4")                     # white ring
    disc(F, x, y + 30, 4, 4, "o")
    disc(F, x, y + 30, 3, 3, "v2")                     # green head
    F.px(x + s, y + 29, "n4")
    F.rect(x - 1, y + 33, x + 2, y + 38, "y2")         # bill, pointing down


def rooster(F: Canvas, x, base):
    """A rooster standing, side on, facing left."""
    for k, c in enumerate(("v1", "q1", "v1", "q1")):   # the arching tail
        for a in range(0, 30):
            u = a / 30
            px = x + 10 + 14 * u + k * 2
            py = base - 22 - 18 * math.sin(u * math.pi) + k * 3
            F.rect(int(px), int(py), int(px) + 2, int(py) + 2, c)
    disc(F, x + 2, base - 18, 12, 9, "o")
    disc(F, x + 2, base - 18, 11, 8, "z2")
    disc(F, x + 4, base - 16, 7, 5, "x2")              # wing
    F.line(x - 8, base - 22, x - 10, base - 36, "y2")  # neck hackles
    F.line(x - 6, base - 22, x - 8, base - 34, "y3")
    disc(F, x - 9, base - 38, 5, 5, "o")
    disc(F, x - 9, base - 38, 4, 4, "z2")
    F.rect(x - 13, base - 46, x - 6, base - 42, "z3")  # comb
    F.rect(x - 11, base - 34, x - 9, base - 30, "z3")  # wattle
    F.rect(x - 16, base - 39, x - 12, base - 37, "y2") # beak
    F.px(x - 10, base - 40, "o")
    F.line(x, base - 10, x - 2, base, "y2")            # legs
    F.line(x + 5, base - 10, x + 6, base, "y2")
    F.hline(x - 5, x, base, "y2")
    F.hline(x + 3, x + 9, base, "y2")


def big(fn, w, h, k=2):
    """Draw with fn(canvas) on a small canvas, then blow it up k times (chunky pixels on purpose)."""
    c = Canvas(w, h)
    fn(c)
    out = Canvas(w * k, h * k)
    out.a[:] = up(c.a, k)
    out.m[:] = up(c.m, k)
    return out


class BarView:
    """The front of a thermopolium counter: marble top with jars set into it, a painted face."""
    TOP = 92
    BASE = 250

    def __init__(self):
        L = Canvas(W, H)
        L.rect(0, 0, W, self.BASE, "w1")               # the dark room behind
        L.rect(0, 0, W, 60, "w0")
        L.rect(30, 36, 450, 42, "w2")                  # a shelf of jugs
        for k in range(12):
            x = 50 + k * 34
            L.fill(ellipse_mask(W, H, x, 26, 7, 10), "j2" if k % 2 else "j1")
            L.rect(x - 2, 12, x + 3, 18, "j2")
        L.rect(0, self.BASE, W, H, "l2")
        top, base = self.TOP, self.BASE
        L.rect(14, top - 12, 466, top, "l5")           # the marble counter top
        L.hline(14, 465, top - 12, "n4")
        for jx in (110, 240, 370):                     # dolia set into it
            L.fill(ellipse_mask(W, H, jx, top - 6, 26, 5), "o")
            L.fill(ellipse_mask(W, H, jx, top - 6, 24, 4), "w0")
        L.rect(14, top, 466, base, "n4")               # the painted face
        L.rect(14, top, 466, top + 4, "z2")
        L.rect(14, base - 14, 466, base, "z2")
        L.hline(14, 465, base - 15, "y2")
        L.hline(14, 465, top + 4, "y2")
        for x0, x1 in ((22, 170), (178, 320), (328, 458)):     # three framed panels
            L.rect(x0, top + 10, x1, base - 20, "n3")
            L.fill(outline_of(poly_mask(W, H, [(x0, top + 10), (x1, top + 10), (x1, base - 22), (x0, base - 22)])),
                   "z1")
        self.L = L
        self.ducks = big(lambda c: (duck(c, 12, 8), duck(c, 40, 10, flip=True)), 54, 52)
        self.cock = big(lambda c: rooster(c, 22, 62), 56, 64)

    def draw(self, t, ducks=1.0, cock=1.0, labels=()):
        F = self.L.copy()
        if ducks > 0:
            F.paste(self.ducks, -40, -(self.TOP + 22))
        if cock > 0:
            F.paste(self.cock, -194, -(self.TOP + 4))
        # a vine scroll in the last panel
        for k in range(16):
            x = 340 + k * 7
            y = self.TOP + 66 + 14 * math.sin(k * 0.9)
            disc(F, x, y, 4, 3, "v2")
            disc(F, x - 1, y - 1, 2, 1, "v3")
            F.line(int(x), int(y), int(x) + 7, int(self.TOP + 66 + 14 * math.sin((k + 1) * 0.9)), "v1")
        for lb in labels:
            lb(F, t)
        return F


class WallView:
    """A street wall: a white band with a painted election notice, red panels below, graffiti scratched in."""

    def __init__(self):
        L = Canvas(W, H)
        L.rect(0, 0, W, H, "n4")
        L.fill(bayer(H, W) < 0.08, "n3")
        L.rect(0, 120, W, 236, "z2")                   # red panels with yellow frames
        L.fill((np.arange(H)[:, None] >= 120) & (np.arange(H)[:, None] < 236) & (bayer(H, W) < 0.1), "z1")
        for x0 in range(10, W, 118):
            L.fill(outline_of(poly_mask(W, H, [(x0, 130), (x0 + 104, 130), (x0 + 104, 226), (x0, 226)])), "y2")
        L.rect(0, 236, W, H, "w0")                     # black dado
        L.rect(0, 250, W, H, "l2")                     # pavement
        L.hline(0, W - 1, 250, "l4")
        for x, y in ((40, 60), (300, 24), (420, 90), (150, 100)):   # chips in the plaster
            L.fill(ellipse_mask(W, H, x, y, 7, 4), "n2")
        self.L = L

    def draw(self, t, slogan=None, graffiti=None, labels=()):
        F = self.L.copy()
        if slogan is not None:
            ptext(F, 240, 46, "CN HELVIVM SABINVM", "z2", None, "m", k=3, n=slogan)
            ptext(F, 240, 80, "AED  O V F", "z2", None, "m", k=3, n=max(0, slogan - 18))
        if graffiti is not None:                       # scratched into the red paint
            ptext(F, 130, 150, "GAIVS WAS HERE", "z4", None, "m", k=1, n=graffiti)
            n2 = graffiti - 14
            if n2 > 0:                                 # a stick gladiator and a little ship
                gx, gy = 330, 160
                seg = [((gx, gy), (gx, gy + 16)), ((gx, gy + 16), (gx - 5, gy + 28)),
                       ((gx, gy + 16), (gx + 5, gy + 28)), ((gx - 8, gy + 6), (gx + 8, gy + 4)),
                       ((gx + 8, gy + 4), (gx + 16, gy - 6)), ((gx - 8, gy + 2), (gx - 8, gy + 12))]
                for (a, b) in seg[:n2]:
                    F.line(a[0], a[1], b[0], b[1], "z4")
                F.fill(ellipse_mask(W, H, gx, gy - 4, 3, 3) & ~ellipse_mask(W, H, gx, gy - 4, 2, 2), "z4") \
                    if n2 > 2 else None
                if n2 > 6:
                    sx, sy = 200, 196
                    F.line(sx, sy, sx + 30, sy, "z4")
                    F.line(sx, sy, sx + 4, sy + 6, "z4")
                    F.line(sx + 30, sy, sx + 26, sy + 6, "z4")
                    F.line(sx + 4, sy + 6, sx + 26, sy + 6, "z4")
                    F.line(sx + 15, sy, sx + 15, sy - 16, "z4")
                    F.line(sx + 15, sy - 16, sx + 26, sy - 3, "z4")
        for lb in labels:
            lb(F, t)
        return F


@register("frozen")
class Frozen(PxSet):
    def build(self):
        bake = BakeryView()
        wall = WallView()
        bar = BarView()
        t_snap = self.w(0, "snapshot", lead=0.2)
        t_loaves = self.w(0, "loaves", lead=0.3)
        t1 = self.w(1, "there", lead=0.3)
        t_slog = self.w(1, "election", lead=0.3)
        t_graf = self.w(1, "graffiti", lead=0.2)
        t_bar = self.w(1, "snack", lead=0.4)
        t_ducks = self.w(1, "ducks", lead=0.2)
        t_cock = self.w(1, "rooster", lead=0.2)
        t_food = self.w(1, "food", lead=0.2)

        def bakery(t):
            def lbs(F, tt):
                if tt > t_snap and tt < t_loaves:
                    label(F, 240, 30, "A SNAPSHOT OF ROMAN LIFE", "y3", 2, n=typed_n(tt, t_snap, 22))
                if tt > t_loaves + 0.6:
                    label(F, 240, 120, "81 LOAVES, STILL IN THE OVEN", "n4", 1, n=typed_n(tt, t_loaves + 0.6, 20))
            return bake.draw(t, loaves=clamp01((t - t_loaves + 0.4) / 1.2) if t < t_loaves + 2 else 1.0,
                             labels=[lbs]).a

        def bake_cam(t):
            u = ease(clamp01((t - t_loaves + 0.6) / 2.0))
            return lerp_box(FULL, zoom_box(240, 168, 2.0), u)

        def walls(t):
            def lbs(F, tt):
                label(F, 240, 8, "PAINTED WALLS", "y3", 2, n=typed_n(tt, t1, 16))
                if tt > t_slog + 1.2:
                    pointer(F, 120, 64, 110, 108, "VOTE SABINUS FOR AEDILE", "n4", n=typed_n(tt, t_slog + 1.2, 22))
                if tt > t_graf + 0.8:
                    pointer(F, 130, 158, 130, 206, "GRAFFITI", "n4", n=typed_n(tt, t_graf + 0.8, 14))
            return wall.draw(t, slogan=typed_n(t, t_slog, 14) if t > t_slog else None,
                             graffiti=typed_n(t, t_graf, 10) if t > t_graf else None, labels=[lbs]).a

        def counter(t):
            def lbs(F, tt):
                label(F, 240, 52, "A SNACK BAR", "y3", 2, n=typed_n(tt, t_bar, 14))
                if tt > t_ducks:
                    label(F, 96, 222, "DUCKS", "n4", 1, n=typed_n(tt, t_ducks, 14))
                if tt > t_cock:
                    label(F, 249, 222, "A ROOSTER", "n4", 1, n=typed_n(tt, t_cock, 14))
                if tt > t_food:
                    label(F, 240, 256, "ON THE MENU", "y3", 1, n=typed_n(tt, t_food, 14))
            return bar.draw(t, ducks=float(t > t_ducks - 0.3), cock=float(t > t_cock - 0.3), labels=[lbs]).a

        self.shots = [Shot(0.0, bakery, camera=bake_cam, focus=lambda t: 240.0),
                      Shot(t1, walls, focus=lambda t: 240.0),
                      Shot(t_bar, counter, focus=lambda t: 240.0)]


# ====================================================================== which day?
class CalendarCard:
    """A date on a scrap of parchment."""

    def draw(self, F, cx, cy, top, big, strike=0.0, k=3):
        w = max(text_w(big, k), text_w(top, 2)) + 40
        h = 30 + 8 * k + 18
        x0, y0 = int(cx - w / 2), int(cy - h / 2)
        F.rect(x0 + 3, y0 + 3, x0 + w + 3, y0 + h + 3, "w0")
        F.rect(x0, y0, x0 + w, y0 + h, "d6")
        F.fill(poly_mask(F.a.shape[1], F.a.shape[0], [(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)])
               & (bayer(F.a.shape[0], F.a.shape[1]) < 0.12), "d5")
        F.rect(x0, y0, x0 + w, y0 + 14, "z2")
        ptext(F, cx, y0 + 3, top, "n4", None, "m", k=1)
        ptext(F, cx, y0 + 22, big, "w1", None, "m", k=k)
        if strike > 0:
            xa = x0 + 10
            xb = xa + (w - 20) * clamp01(strike)
            yy = y0 + 22 + 4 * k
            F.line(xa, yy + 3, int(xb), yy - 3, "z3")
            F.line(xa, yy + 4, int(xb), yy - 2, "z3")
            F.line(xa, yy + 5, int(xb), yy - 1, "z2")


@register("date")
class DateSet(PxSet):
    def build(self):
        card = CalendarCard()
        t_aug = self.w(0, "twenty", lead=0.2)
        t1 = self.w(1, "but", lead=0.3)
        t_note = self.w(1, "charcoal", lead=0.4)
        t_oct = self.w(1, "seventeenth", lead=0.2)
        t_aut = self.w(1, "autumn", lead=0.3)
        bay = BayView()
        plaster = Canvas(W, H)
        plaster.rect(0, 0, W, H, "n4")
        plaster.fill(bayer(H, W) < 0.1, "n3")
        for x, y in ((40, 120), (430, 60), (380, 190), (90, 200), (250, 18)):
            plaster.fill(ellipse_mask(W, H, x, y, 9, 5), "n2")
        plaster.rect(0, 228, W, H, "z2")
        plaster.hline(0, W - 1, 228, "y2")
        rng = np.random.default_rng(12)
        leaves = [(rng.uniform(0, W), rng.uniform(0, 1), rng.uniform(0.6, 1.4), ["f2", "z2", "y2", "f3"][k % 4])
                  for k in range(40)]

        def summer(t):
            F = bay.draw(t, "day")
            label(F, 240, 12, "FOR CENTURIES", "n4", 2, n=typed_n(t, 0.3, 16))
            if t > t_aug:
                card.draw(F, 240, 226, "AD 79", "24 AUGUST", k=3)
            return F.a

        def note(t):
            F = plaster.copy()
            label(F, 400, 14, "FOUND 2018", "y3", 1, n=typed_n(t, t1 + 0.8, 14))
            card.draw(F, 96, 40, "AD 79", "24 AUGUST", strike=(t - t1) / 0.8, k=2)
            if t > t_note:                             # the charcoal scribble writes itself
                n = typed_n(t, t_note, 6)
                ptext(F, 241, 85, "XVI K NOV", "c2", None, "m", k=4, n=n)
                ptext(F, 240, 84, "XVI K NOV", "c0", None, "m", k=4, n=n)
                rng = np.random.default_rng(3)
                for _ in range(int(60 * clamp01((t - t_note) / 1.5))):   # charcoal dust
                    F.px(int(rng.integers(130, 350)), int(rng.integers(80, 122)), "c2")
                pointer(F, 352, 104, 400, 140, "CHARCOAL", "n4", n=typed_n(t, t_note + 0.8, 14))
            if t > t_oct:
                label(F, 240, 146, "= 17 OCTOBER", "y3", 3, n=typed_n(t, t_oct, 14))
            if t > t_aut:                              # autumn leaves drift down
                u = t - t_aut
                for x, p, s, c in leaves:
                    y = -12 - p * 160 + u * 70 * s
                    xx = x + 12 * math.sin(u * 2 * s + p * 9)
                    if -4 < y < H:
                        F.rect(int(xx), int(y), int(xx) + 4, int(y) + 3, c)
                        F.px(int(xx) + 4, int(y) - 1, c)
                        F.px(int(xx) - 1, int(y) + 3, "w1")
                label(F, 240, 190, "AUTUMN?", "f3", 3, n=typed_n(t, t_aut, 10))
            return F.a

        self.shots = [Shot(0.0, summer, focus=lambda t: 240.0),
                      Shot(t1, note, focus=lambda t: 240.0)]


# ====================================================================== the takeaway
def tourist(F: Canvas, x, base, phase, shirt, hat=None, still=False):
    """A tiny modern visitor: 7 px wide, 17 tall, walking."""
    legs = "q2"
    if still or phase % 2 == 0:
        F.rect(x + 1, base - 6, x + 3, base, legs)
        F.rect(x + 4, base - 6, x + 6, base, legs)
    else:
        F.line(x + 1, base - 1, x + 3, base - 6, legs)
        F.line(x + 2, base - 1, x + 4, base - 6, legs)
        F.line(x + 6, base - 1, x + 4, base - 6, legs)
        F.line(x + 5, base - 1, x + 3, base - 6, legs)
    F.rect(x, base - 12, x + 7, base - 6, shirt)
    F.rect(x + 2, base - 16, x + 5, base - 12, "k3")
    if hat:
        F.rect(x + 1, base - 17, x + 6, base - 15, hat)
    F.rect(x + 5, base - 11, x + 8, base - 7, "q1")    # a backpack


class RuinsView:
    """Pompeii today: roofless walls and columns, today's Vesuvius behind, visitors on the old road."""

    def __init__(self):
        L = Canvas(W, H)
        m, top = modern_vesuvius_mask(W, H, 300, 150, 230, 96)
        paint_mountain(L, m, top, 300, 150, 96, green=True, modern=True)
        L.rect(0, 140, W, 160, "v2")                   # trees and fields in between
        for x in range(0, W, 9):
            L.fill(ellipse_mask(W, H, x, 142 + (x % 5), 6, 5), "v1" if x % 2 else "v2")
        rng = np.random.default_rng(14)
        x = -10
        while x < W:                                   # ruined houses, no roofs, broken wall tops
            bw = int(rng.integers(30, 70))
            ht = int(rng.integers(20, 46))
            c = ["n3", "t5", "z2", "n2"][int(rng.integers(0, 4))]
            for k in range(0, bw, 4):
                h = ht - int(rng.integers(0, 12))
                L.rect(x + k, 206 - h, x + k + 4, 206, c)
            L.vline(x, 206 - ht, 205, "l2")
            for wx in range(x + 8, x + bw - 8, 18):     # empty doorways and windows
                L.rect(wx, 186, wx + 8, 206, "w1")
            x += bw + int(rng.integers(0, 8))
        for k in range(6):                             # a row of forum columns
            cx = 40 + k * 22
            L.rect(cx, 150 + (k % 3) * 6, cx + 8, 206, "l5")
            L.vline(cx + 7, 150 + (k % 3) * 6, 205, "l3")
            L.rect(cx - 2, 150 + (k % 3) * 6, cx + 10, 154 + (k % 3) * 6, "l4")
        L.rect(0, 206, W, 214, "l4")                   # pavement and road
        L.rect(0, 214, W, H, "c2")
        for _ in range(200):
            x, y = int(rng.integers(0, W)), int(rng.integers(216, H))
            L.hline(x, x + int(rng.integers(4, 12)), y, "c1")
        self.L = L
        self.S = sky("day", W, H, horizon=150, sun=(430, 30), sun_r=9)
        self.people = [(int(rng.integers(-40, W)), rng.uniform(8, 16) * (1 if k % 2 else -1),
                        ["z3", "b4", "y3", "v3", "n4", "p3"][k % 6], ["n4", None, "y2", None][k % 4],
                        230 + (k * 7) % 30) for k in range(14)]

    def draw(self, t, labels=()):
        F = self.S.copy()
        F.paste(self.L)
        for x0, v, shirt, hat, base in sorted(self.people, key=lambda p: p[4]):
            x = (x0 + v * t) % (W + 40) - 20
            tourist(F, int(x), base, frame_of(t + x0, 4), shirt, hat)
        for lb in labels:
            lb(F, t)
        return F


class TodayBay:
    """The bay at dusk today: the twin-peaked mountain, towns climbing its slopes, lights coming on."""
    VX, BASE = 220, 182

    def __init__(self):
        L = Canvas(W, H)
        m, top = modern_vesuvius_mask(W, H, self.VX, self.BASE + 6, 210, 110)
        self.top = top
        paint_mountain(L, m, top, self.VX, self.BASE + 6, 110, green=True, modern=True)
        L.rect(0, self.BASE - 10, W, self.BASE + 4, "v1")
        rng = np.random.default_rng(21)
        self.lights = []
        for _ in range(900):                           # buildings cover the plain and the lower slopes
            x = int(rng.integers(0, W))
            y0 = max(top[x] + 40, self.BASE - 46) if abs(x - self.VX) < 200 else self.BASE - 14
            y = int(rng.integers(int(min(y0, self.BASE)), self.BASE + 3))
            L.rect(x, y, x + 3, y + 2, ["c1", "c2", "n1", "x1"][int(rng.integers(0, 4))])
            if rng.random() < 0.35:
                self.lights.append((x + 1, y, rng.random()))
        self.L = L
        self.S = sky("dusk", W, H, horizon=self.BASE, sun=None)

    def draw(self, t, night=0.0, lights=0.0, labels=()):
        F = self.S.copy()
        F.paste(self.L)
        sea(F, self.BASE + 4, H, "dusk", t)
        dim(F, night, 2)
        for x, y, p in self.lights:
            if p < lights:
                F.px(x, y, "y3" if (int(t * 2 + p * 50) % 7) else "y2")
        for lb in labels:
            lb(F, t)
        return F


@register("takeaway")
class Takeaway(PxSet):
    def build(self):
        ruins = RuinsView()
        bay = TodayBay()
        t_two = self.w(0, "two", lead=0.2)
        t_mil = self.w(0, "millions", lead=0.2)
        t1 = self.w(1, "and", lead=0.3)
        t_act = self.w(1, "active", lead=0.2)
        t_hun = self.w(1, "hundreds", lead=0.2)

        def today(t):
            def lbs(F, tt):
                label(F, 330, 10, "POMPEII TODAY", "y3", 2, n=typed_n(tt, 0.3, 16))
                if tt > t_two:
                    label(F, 240, 44, "ABOUT 2/3 UNCOVERED", "n4", 1, n=typed_n(tt, t_two, 20))
                    x0, x1 = 170, 310                  # a bar, two thirds full
                    F.rect(x0 - 1, 57, x1 + 1, 65, "o")
                    F.rect(x0, 58, x1, 64, "c1")
                    F.rect(x0, 58, int(x0 + (x1 - x0) * 0.67 * clamp01((tt - t_two) / 1.2)), 64, "y3")
                if tt > t_mil:
                    label(F, 240, 76, "MILLIONS OF VISITORS A YEAR", "n4", 1, n=typed_n(tt, t_mil, 22))
            return ruins.draw(t, labels=[lbs]).a

        def shadow(t):
            tt = t - t1

            def lbs(F, _):
                if t > t_act:
                    pointer(F, bay.VX + 25, int(bay.top[bay.VX + 25]) + 2, 340, 36, "STILL ACTIVE", "y3",
                            n=typed_n(t, t_act, 14))
                    label(F, 340, 22, "LAST ERUPTED 1944", "n4", 1, n=typed_n(t, t_act + 0.8, 18))
                if t > t_hun:
                    label(F, 240, 214, "HUNDREDS OF THOUSANDS LIVE HERE", "n4", 1, n=typed_n(t, t_hun, 22))
            return bay.draw(t, night=clamp01(tt / 5.0) * 0.6, lights=clamp01((tt - 1.0) / 3.0),
                            labels=[lbs]).a

        def cam(t):
            u = ease(clamp01((t - t1) / max(1.0, self.dur - t1)))
            return lerp_box(zoom_box(240, 130, 1.25), FULL, u)

        self.shots = [Shot(0.0, today, focus=lambda t: 240.0),
                      Shot(t1, shadow, camera=cam, focus=lambda t: 240.0)]


# ====================================================================== the end card
@register("end")
class EndPompeii(common.EndCard):
    """The end card: the bay by night, Vesuvius quiet, the lights of the towns around it."""

    def build(self):
        self.bay = TodayBay()
        self.shots = [Shot(0.0, self.draw)]

    def draw(self, t):
        F = self.bay.draw(t + 20, night=0.75, lights=1.0)
        moon(F, 400, 40, 10)
        return F.a
