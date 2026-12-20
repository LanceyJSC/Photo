"""Art sets for "How the Pyramids Were Built". Every beat is timed from the narration cues."""
from __future__ import annotations

import math

import numpy as np

from .. import pixelfont as pf
from .core import (ANIM, BY, H, UP, W, C, Layer, Sprite, blit, circle, clamp01, col, curve, darken,
                   dissolve, dither_rect, ease, ease_back, ease_out, ellipse, frame_rect, gradient, line, mix,
                   paste, poly, put, rect, rope, thick_line, tint)
from .engine import Set, Shot, label, lerp_box, register, rgba, text, zoom_box, full_box
from . import kit
from .kit import (BAKER, COW, SHEEP, ufo, CARRY, CASING, CLAP_DOWN, CLAP_UP, GRANITE, HAMMER, JAR_HOLD, JAR_TIP, LEVER, LIME, MASON,
                  POUR_HOLD, POUR_TIP, PULLER, SMALL, STAND_S, WALK, Heave, Pyramid, Stage, big_block, birds,
                  block, boulder, cargo_boat, casing, cloud, dunes, far_pyramid, haul_team, heat_shimmer, moon,
                  palm, puff, river_band, sand, sky, sledge, smoke, sparks, star_field, stars, sun, walker,
                  water_stream)


def fmt_int(n):
    return f"{int(n):,}"


def as_layer(arr):
    L = Layer(arr.shape[1], arr.shape[0])
    L.a[:] = arr
    L.m[:] = True
    return L


def scale2(spr: Sprite, k=2) -> Sprite:
    s = Sprite.__new__(Sprite)
    s.c = np.repeat(np.repeat(spr.c, k, 0), k, 1)
    s.m = np.repeat(np.repeat(spr.m, k, 0), k, 1)
    s.h, s.w = s.m.shape
    return s


def stamp(ov, x, y, s, t, color="red", k=3):
    """A rubber-stamp word that slams in (big then settles)."""
    if t < 0:
        return
    kk = k + (2 if t < 0.06 else 1 if t < 0.12 else 0)
    from PIL import ImageDraw
    w, h = pf.text_width(s, kk), pf.line_height(kk)
    d = ImageDraw.Draw(ov)
    pad = 4
    d.rectangle([x - w / 2 - pad - 2, y - h / 2 - pad - 2, x + w / 2 + pad + 2, y + h / 2 + pad + 2],
                outline=rgba(color), width=2)
    text(ov, x, y, s, color, kk, "mm")


def pop_label(ov, x, y, s, t, **kw):
    if t < 0:
        return
    if t < 0.1:
        y += 2
    label(ov, x, y, s, **kw)


# =================================================================== 1. Intro: the pyramid rises
@register("intro")
class Intro(Set):
    def build(self):
        rng = self.rng
        self.sk = [sky("night"), sky("dawn"), sky("sunset")]
        self.field = star_field(rng, 90, W, 130)
        land = Layer()
        dunes(land, 192, 2.5, "dune", "dune_hi", 204)
        far_pyramid(land, 60, 170, 200, 26, "farlit2", "farsh2")
        sand(land, 200, H, [(200, "sand0"), (222, "sand1"), (250, "sand2"), (270, "sand3")], rng, 1500)
        self.land = land
        self.pyr = Pyramid(240, 236, 16, 150, 9, 8, rng)
        t0, t1 = 0.8, self.cue(0) + self.lens[0] * 0.9
        span = (t1 - t0 - 0.5) / self.pyr.courses
        self.appear = []
        for i, x0, x1, top, idx in self.pyr.blocks:
            hw = self.pyr.course_half(i)
            f = (x0 - (240 - hw)) / (2 * hw)
            self.appear.append(t0 + i * span + 0.5 * f + rng.random() * 0.08)
        self.appear = np.array(self.appear)
        self.built = t1
        self.case = (t1 + 0.1, self.cue(1) + 0.4)
        self.shots = [Shot(0.0, self.draw, self.camera, lambda t: 240.0)]

    def camera(self, t):
        if t < self.cue(1):
            z = 1.3 - 0.3 * ease(t / (self.built - 0.5))
            return zoom_box(240, 196 - 30 * ease(t / self.built), z)
        u = ease((t - self.cue(1)) / (self.dur - self.cue(1)))
        return zoom_box(240, 166 - 20 * u, 1.0 + 0.45 * u)

    def draw(self, t):
        u1 = clamp01((t - 0.5) / 7)
        u2 = clamp01((t - 7.0) / 6)
        a = dissolve(self.sk[0].a, self.sk[1].a, u1)
        a = dissolve(a, self.sk[2].a, u2)
        L = as_layer(a)
        step = int(t * ANIM)
        for i, (x, y, ph) in enumerate(self.field):
            if BY[y, x] > u1 * 1.1 and (step // 3 + ph) % 7:
                put(L, x, y, "sky6" if i % 3 == 0 else "dim")
        if u1 < 0.75:
            ML = Layer()
            moon(ML, 70, 44 + 30 * ease(t / 8), 9)
            m = ML.m & (BY > u1 / 0.75)
            L.a[m] = ML.a[m]
        sy = 236 - 90 * ease((t - 5.5) / 9)
        sun(L, 392, sy, 13)
        paste(L.a, self.land, 0, 0)
        if t > 6:
            birds(L, t - 6, 500, 70)
        # blocks drop into place course by course
        ap = self.appear

        def reveal(k, b):
            if t < ap[k]:
                return None
            u = (t - ap[k]) / 0.22
            return -round(12 * (1 - ease_out(u))) if u < 1 else 0
        self.pyr.draw(L, reveal)
        landed = np.nonzero((t >= ap + 0.22) & (t < ap + 0.7))[0]
        for k in landed[-40:]:
            i, x0, x1, top, idx = self.pyr.blocks[k]
            age = t - ap[k] - 0.22
            puff(L, x0, top + 7, age, 0.48, 3, 5, -5)
            puff(L, x1, top + 7, age, 0.48, 3, 5, 5)
        # workers on the course being laid
        if t < self.case[0]:
            done = int(np.sum(ap <= t))
            if done:
                c = self.pyr.blocks[done - 1][0]
                below = max(0, c - 1)
                y = self.pyr.course_top(below) - 9 if c > 0 else 236 - 9
                hw = self.pyr.course_half(below) - 4
                for j in range(5):
                    span = 2 * hw
                    p = (t * 9 + j * 37) % (2 * span)
                    left = p > span
                    x = 240 - hw + (2 * span - p if left else p)
                    blit(L, SMALL[(step // 2 + j) % 2], x, y, flip=left)
        if t > self.case[0]:
            u = ease((t - self.case[0]) / (self.case[1] - self.case[0]))
            casing(L, 240, 236, 95, 159, 95 + u * (236 - 95), "warm_lit", "warm_sh", "warm_edge", "warm_hi")
            if u > 0.98:
                g = (t - self.case[1]) % 2.5
                if g < 0.4:
                    y = 95 + g / 0.4 * 30
                    for dy in range(6):
                        put(L, 240 + (y + dy - 95) * 159 / 141 - 1, y + dy, "white")
        palm(L, 22, 270, 70, 5, t)
        palm(L, 462, 272, 80, -6, t, 1.7)
        return L.a

    def ui(self, ov, t, portrait):
        cx = ov.width / 2
        if 0.8 < t < self.cue(1) + 0.3:
            n = int(np.sum(self.appear + 0.22 <= t))
            v = 2_300_000 * n / len(self.appear)
            y = 40 if not portrait else 100
            text(ov, cx, y, fmt_int(round(v, -3)), "accent", 3, "mm")
            text(ov, cx, y + 16, "BLOCKS", "white", 1, "mm")
        tq = t - (self.cue(1) + 0.55 * self.lens[1])
        if tq > 0:
            s = 6 if tq > 0.15 else 8
            y = (60 if not portrait else 150) + math.sin(tq * 3) * 2
            text(ov, ov.width * (0.82 if not portrait else 0.5), y, "?", "accent", s, "mm")


# =================================================================== 4. Hauling on wet sand
G = 243
BW, BH = 44, 28


def giza_sunset(rng, width=W + 160):
    """Layers for the sunset building-site backdrop. Returns dict name -> Layer."""
    sk = sky("sunset", width)
    sun(sk, 380, 140, 13)
    cl = Layer(width + 80)
    for x, y, n in [(30, 64, 70), (118, 78, 44), (300, 56, 92), (420, 96, 54), (196, 112, 64), (12, 126, 40),
                    (340, 120, 30), (540, 70, 60)]:
        cloud(cl, x, y, n)
    far = Layer(width)
    dunes(far, 173, 3, "dune", "dune_hi", 190)
    darken(far, 0, 180, far.w, 190, 0.9, 0.5)
    far_pyramid(far, 210, 140, 184, 46, "farlit2", "farsh2")
    far_pyramid(far, 100, 96, 186, 92, "farlit", "farsh", "ridge")
    river = Layer(width)
    river_band(river, 184, rng)
    sand(river, 190, 200, [(190, "sand0"), (200, "sand0")], rng, 120)
    return dict(sky=sk, clouds=cl, far=far, river=river)


def building_site(rng, width=W + 160, cx=360):
    """Mid layer: plain, the half-built pyramid and its mud-brick ramp. Returns (layer, pyramid, ramp)."""
    mid = Layer(width)
    sand(mid, 200, 223, [(190, "sand0"), (206, "sand1"), (223, "sand1")], rng, 400)
    pyr = Pyramid(cx, 216, 9, 114, 9, 5, rng)
    pyr.draw(mid)
    darken(mid, cx - 114, pyr.top_y, cx - 30, 216, 0.88, 0.5)
    darken(mid, cx - 190, 216, cx - 110, 222, 0.8, 0.6)
    ramp = (cx - 190, 216, cx - 56, 216 - 7 * 5)
    x0, y0, x1, y1 = ramp
    for x in range(x0, x1 + 1):
        tt = int(round(y0 + (x - x0) * (y1 - y0) / (x1 - x0)))
        for y in range(tt, y0):
            row = y // 3
            joint = (x + (3 if row % 2 else 0)) % 7 == 0
            c = "brick_lo" if (y % 3 == 0 or joint) else \
                ("brick2" if ((x + 3 * (row % 2)) // 7 + row) % 3 == 0 else "brick")
            put(mid, x, y, c)
        put(mid, x, tt, "brick_hi")
        if mid.by[tt + 1, x] < 0.5:
            put(mid, x, tt + 1, "brick_hi")
    darken(mid, x0, y0 - 1, x1, y0 + 4, 0.78, 0.7)
    for bx, by, bw, bh in [(cx - 232, 210, 12, 7), (cx - 218, 212, 10, 5), (cx + 106, 214, 14, 7),
                           (cx + 92, 217, 10, 5)]:
        darken(mid, bx - 6, by + bh - 1, bx + 2, by + bh + 1, 0.8)
        block(mid, bx, by, bx + bw, by + bh, 1, rng)
    return mid, pyr, ramp


def ramp_y(ramp, x):
    x0, y0, x1, y1 = ramp
    return y0 + (x - x0) * (y1 - y0) / (x1 - x0)


def site_life(L, t, pyr, ramp, hv):
    """Background crews: a team on the ramp, levering and hammering on top, basket carriers."""
    step = int(t * ANIM)
    tt = t + 0.5
    x = ramp[0] + 16 + (hv.progress(tt) * 0.45) % (ramp[2] - ramp[0] - 50)
    bx, by = int(x), int(round(ramp_y(ramp, x)))
    rect(L, bx, by - 7, bx + 8, by - 1, "lime1")
    rect(L, bx, by - 7, bx + 8, by - 6, "lime0")
    rect(L, bx, by - 2, bx + 8, by - 1, "lime3")
    rect(L, bx - 1, by - 1, bx + 9, by, "wood_dk")
    for i in range(3):
        wx = bx + 13 + i * 6
        wy = int(round(ramp_y(ramp, wx)))
        curve(L, bx + 9, by - 3, wx + 3, wy - 5, (1 - hv.heave(tt)) * 1.2, "rope")
        blit(L, SMALL[(step // 2 + i) % 2] if hv.heave(tt) > 0.1 else SMALL[1], wx, wy - 9)
    wx = ramp[2] - 12 - (t * 6) % 110
    blit(L, SMALL[(step // 2) % 2], wx, ramp_y(ramp, wx) - 9, flip=True)
    top = pyr.top_y
    cx = pyr.cx
    pushes = math.floor(t / 1.6)
    push = ((t % 1.6) / 1.6) < 0.3
    bx = cx - 22 + min(6, pushes)
    rect(L, bx, top - 5, bx + 10, top, "lime1")
    rect(L, bx, top - 5, bx + 10, top - 4, "lime0")
    rect(L, bx + 9, top - 5, bx + 10, top, "lime2")
    line(L, bx - 1, top - 1, bx - 9, top - 6 - (2 if push else 0), "wood")
    blit(L, SMALL[0 if push else 1], bx - 14, top - 9)
    blit(L, SMALL[1], bx - 20, top - 9)
    hit = (step // 3) % 2
    blit(L, HAMMER[hit], cx + 28, top - 8)
    if hit and step % 3 == 0:
        sparks(L, cx + 35, top - 4, 0.05)
    blit(L, SMALL[(step // 6) % 2], cx - 44, top - 9)
    for i in range(3):
        x = (cx + 60 - t * 7 + i * 46) % (L.w + 20) - 10
        blit(L, CARRY[(step // 2 + i) % 2], x, 211, flip=True)


def shimmer_water(L, t, y):
    rng = np.random.default_rng(int(t * ANIM))
    for _ in range(40):
        put(L, rng.integers(0, L.w), y + rng.integers(0, 2), "water_hi")


@register("haul")
class Haul(Set):
    def build(self):
        rng = self.rng
        self.stage = Stage()
        bg = giza_sunset(rng)
        self.stage.add("sky", bg["sky"], 0.05)
        self.stage.add("clouds", bg["clouds"], 0.1, 1.5)
        self.stage.add("far", bg["far"], 0.22)
        self.stage.add("river", bg["river"], 0.4)
        mid, self.pyr, self.ramp = building_site(rng)
        self.stage.add("mid", mid, 0.65)
        fg = Layer(W + 160)
        sand(fg, 223, H, [(223, "sand1"), (236, "sand2"), (270, "sand3")], rng, 900)
        for bx, by, bw, bh in [(420, 228, 12, 6), (520, 232, 16, 8)]:
            darken(fg, bx - 8, by + bh - 1, bx + 2, by + bh + 2, 0.8)
            block(fg, bx, by, bx + bw, by + bh, 1, rng)
        self.stage.add("fg", fg, 1.0)
        self.stage.add("front", None, 1.35, w=W + 260)
        self.hv = Heave()
        self.pour_at = self.word_time(1, "poured") - 0.2
        self.zoom_at = self.cue(2)
        self.paint_at = self.cue(3)
        self.n_dry = math.ceil(self.pour_at / self.hv.P)
        self.paint = self.build_painting(rng)
        self.shots = [Shot(0.0, self.draw, self.camera, self.focus),
                      Shot(self.paint_at, self.draw_paint, self.cam_paint, lambda t: 240.0)]
        tt = min(self.pour_at + 2.6, self.zoom_at - 0.2)
        gx = self.sx(tt) - self.pan(tt)
        x0 = min(max(0.0, gx - 150), W - 320)
        self.thumb = (tt, (x0, 84.0, x0 + 320, 264.0), 46)

    # ----- motion
    def dist(self, t):
        hv = self.hv
        n, u = math.floor(t / hv.P), hv.cyc(t)
        dry = min(n, self.n_dry)
        wet = max(0, n - self.n_dry)
        d_now = 3 if n < self.n_dry else 9
        return 3 * dry + 9 * wet + d_now * ease(u / hv.F)

    def sx(self, t):
        return 40 + self.dist(t)

    def pouring(self, t):
        if t < self.pour_at:
            return False
        u = self.hv.cyc(t)
        return u > 0.8 or u < 0.5

    def smooth_x(self, t):
        return 40 + (3 * min(t, self.pour_at) + 9 * max(0.0, t - self.pour_at)) / self.hv.P

    def pan(self, t):
        return 60 * ease(t / 8)

    def camera(self, t):
        z = 1 + ease((t - self.zoom_at) / 1.1)
        if z <= 1.0001:
            return full_box()
        fx = self.smooth_x(t) + BW + 6 - self.pan(t)
        return lerp_box(full_box(), zoom_box(fx, G - 16, 2.0), z - 1)

    def focus(self, t):
        return self.smooth_x(t) + BW - self.pan(t)

    # ----- drawing
    def draw(self, t):
        dyn = {"river": lambda L, t: (shimmer_water(L, t, 188), self.boats(L, t)),
               "sky": lambda L, t: birds(L, t, 470, 66),
               "mid": lambda L, t: site_life(L, t, self.pyr, self.ramp, self.hv),
               "fg": self.group,
               "front": self.front}
        out = self.stage.compose(t, self.pan(t), dyn=dyn)
        heat_shimmer(out, t, 190, 198)
        return out

    def boats(self, L, t):
        from .kit import FELUCCA
        for x0, v in [(60, 2.2), (300, 1.4)]:
            blit(L, FELUCCA, x0 + t * v, 179 + int(t * 2 + x0) % 2, outline=None)

    def front(self, L, t):
        for x, y, w, h in [(18, 270, 40, 12), (46, 270, 22, 7), (560, 270, 36, 10), (596, 270, 26, 14)]:
            kit.boulder(L, x, y, w, h)
        palm(L, 30, 268, 86, 6, t)
        palm(L, 66, 264, 62, -5, t, 1.3)
        palm(L, 580, 270, 94, -8, t, 2.1)

    def group(self, L, t):
        hv = self.hv
        sx = int(round(self.sx(t)))
        h = hv.heave(t)
        wet = t >= self.pour_at
        # wet patch ahead / sand berm when dry
        if wet:
            for y in range(G, G + 4):
                darken(L, sx + BW - 4, y, sx + BW + 22 - (y - G) * 4, y + 1, 0.72, 0.9)
        berm = 4 if not wet else max(0.0, 4 - (t - self.pour_at) * 4)
        if berm > 0.5:
            for i in range(14):
                hh = berm * math.sin(math.pi * i / 14)
                rect(L, sx + BW + 4 + i, G - hh, sx + BW + 5 + i, G + 1, "sand1")
                put(L, sx + BW + 4 + i, G - hh, "sand_hi")
        darken(L, 0, G - 1, sx, G + 1, 0.84 if wet else 0.9, 0.7)
        darken(L, sx - 26, G - 2, sx + 2, G + 3, 0.72)
        bx0, by0 = sx, G - 4 - BH
        big_block(L, bx0, by0, BW, BH)
        sledge(L, sx, G, BW)
        u = hv.cyc(t)
        clap = u < 0.08 or 0.22 < u < 0.3
        blit(L, CLAP_DOWN if clap else CLAP_UP, bx0 + 6, by0 - 20)
        if clap:
            for dx, dy in [(13, -3), (15, -5), (16, -2)]:
                put(L, bx0 + 6 + dx, by0 - 20 + dy, "white")
        tip = self.pouring(t)
        blit(L, POUR_TIP if tip else POUR_HOLD, bx0 + 24, by0 - 20)
        blit(L, JAR_TIP if tip else JAR_HOLD, bx0 + 33, by0 - 14 + (0 if tip else 1))
        water_stream(L, t, lambda te: (self.sx(te) + 37, G - 4 - BH - 12), self.pouring, G)
        # sand sprays at the runner front while it surges
        for k in range(12):
            age = ((t * 2.1) + k * 0.083) % 1.0
            if h < 0.2 and age > 0.4:
                continue
            x = sx + BW + 8 + (k % 4) * 2 - age * 12
            y = G - 1 - age * 10 * (0.5 + h) - (k % 3)
            if BY[int(y) % H, int(x) % W] < (1 - age) * (0.4 + h):
                put(L, x, y, "dust" if k % 2 else "dust2")
        haul_team(L, hv, t, (sx + BW + 6, G - 7), sx + BW + 20, G)

    # ----- the tomb painting
    def build_painting(self, rng):
        P = Layer(W + 240)
        gradient(P, 0, H, [(0, "plaster0"), (H, "plaster0")])
        for _ in range(4000):
            put(P, rng.integers(0, P.w), rng.integers(0, H), "plaster1")
        for _ in range(14):
            x, y = rng.integers(0, P.w), rng.integers(0, H)
            for k in range(rng.integers(10, 40)):
                x += rng.integers(-1, 2)
                y += 1
                put(P, x, y, "plaster2")
        for y0, cs in [(4, ["paint_blu", "paint_wht", "paint_red", "paint_wht", "paint_yel"]),
                       (252, ["paint_yel", "paint_wht", "paint_red", "paint_wht", "paint_blu"])]:
            for j, c in enumerate(cs):
                rect(P, 0, y0 + j * 3, P.w, y0 + j * 3 + 3, c)
        ground = 238
        rect(P, 0, ground, P.w, ground + 2, "paint_blk")
        # the colossus on its sledge (left), facing right
        sx0, sx1 = 30, 250
        rect(P, sx0, ground - 8, sx1, ground, "paint_red")
        frame_rect(P, sx0, ground - 8, sx1, ground, "paint_blk")
        for x in range(sx1, sx1 + 8):
            put(P, x, ground - 8 + (x - sx1), "paint_blk")

        def box(x0, y0, x1, y1, c):
            rect(P, x0, y0, x1, y1, c)
            frame_rect(P, x0, y0, x1, y1, "paint_blk")
        box(60, 150, 200, ground - 8, "paint_wht")          # throne block
        for x in range(70, 190, 14):
            for y in range(160, ground - 14, 8):
                rect(P, x, y, x + 6, y + 2, "paint_blk")
        box(150, 112, 214, 150, "paint_wht")                # thighs / lap
        box(196, 112, 214, ground - 8, "paint_wht")         # shins
        box(110, 56, 160, 150, "paint_wht")                 # torso
        box(156, 100, 200, 112, "paint_wht")                # forearm on lap
        box(118, 18, 158, 58, "paint_yel")                  # nemes headdress
        for y in range(20, 58, 4):
            rect(P, 118, y, 158, y + 2, "paint_blu")
        box(108, 40, 120, 86, "paint_yel")                  # headdress lappet
        box(140, 26, 168, 54, "paint_wht")                  # face
        rect(P, 158, 34, 162, 37, "paint_blk")              # eye
        box(152, 54, 160, 70, "paint_blu")                  # beard
        self.paint_ground = ground
        # men on the statue: a clapper on the knee, a pourer on the sledge front
        paint_map = {"skin": "paint_red", "skin_dk": "paint_red", "hair": "paint_blk", "kilt": "paint_wht",
                     "kilt_dk": "paint_wht", "outline": "paint_blk", "jar": "paint_yel", "jar_dk": "paint_yel"}
        blit(P, scale2(CLAP_UP.recolor(paint_map)), 178, 112 - 40, outline="paint_blk")
        blit(P, scale2(POUR_TIP.recolor(paint_map)), 214, ground - 8 - 40, outline="paint_blk")
        blit(P, scale2(JAR_TIP.recolor(paint_map)), 232, ground - 8 - 28, outline="paint_blk")
        self.pourer_xy = (232, ground - 30)
        for i in range(10):                                  # water: a zigzag of blue
            put(P, 246 + (i % 2), ground - 22 + i * 2, "paint_blu")
            put(P, 247 + (i % 2), ground - 22 + i * 2, "paint_blu")
        # three registers of haulers on the right
        men = scale2(PULLER[("A", 1)].recolor(paint_map))
        for r, gy in enumerate([96, 166, ground - 8]):
            if r < 2:
                rect(P, 270, gy + 2, P.w, gy + 3, "paint_blk")
            for j in range(9):
                blit(P, men, 290 + j * 44 + (r % 2) * 10, gy - 40, outline="paint_blk")
            line(P, 250, ground - 12 if r == 2 else gy - 16, P.w, gy - 16, "paint_blk")
        for j in range(30):                                  # columns of glyphs
            x = 280 + j * 14
            for k in range(4):
                if rng.random() < 0.7:
                    gx, gy = x, 24 + k * 8
                    kind = rng.integers(0, 4)
                    if kind == 0:
                        rect(P, gx, gy, gx + 6, gy + 2, "paint_blk")
                    elif kind == 1:
                        ellipse(P, gx + 3, gy + 2, 3, 2, "paint_blk")
                    elif kind == 2:
                        line(P, gx, gy + 4, gx + 5, gy, "paint_blk")
                    else:
                        rect(P, gx + 2, gy, gx + 4, gy + 5, "paint_red")
        return P

    def cam_paint(self, t):
        return full_box()

    def paint_pan(self, t):
        u = ease((t - self.paint_at) / max(1.0, self.dur - self.paint_at - 1.0))
        return 240 * (1 - u)

    def draw_paint(self, t):
        P = self.paint.copy()
        tl = t - self.paint_at
        hl = tl - 0.45 * self.lens[3] if len(self.lens) > 3 else tl - 3
        if hl > 0:
            x, y = self.pourer_xy
            r = 26 + 2 * math.sin(hl * 6)
            for a in range(0, 360, 4):
                put(P, x + r * math.cos(math.radians(a)), y + r * 0.9 * math.sin(math.radians(a)), "accent")
                put(P, x + (r + 1) * math.cos(math.radians(a)), y + (r + 1) * 0.9 * math.sin(math.radians(a)),
                    "accent_dk")
        out = np.zeros((H, W, 3), np.uint8)
        paste(out, P, int(round(self.paint_pan(t))), 0)
        return out

    def ui(self, ov, t, portrait):
        tz = t - (self.cue(2) + 0.42 * self.lens[2])
        if tz > 0 and t < self.paint_at:
            x0 = ov.width - 170 if not portrait else 20
            y0 = 30 if not portrait else 110
            from PIL import ImageDraw
            d = ImageDraw.Draw(ov)
            d.rectangle([x0 + 2, y0 + 2, x0 + 152, y0 + 50], fill=rgba("cap"))
            d.rectangle([x0, y0, x0 + 150, y0 + 48], fill=rgba("ui"), outline=rgba("accent"))
            text(ov, x0 + 6, y0 + 5, "PULLING FORCE", "accent", 1, "lt", None)
            text(ov, x0 + 6, y0 + 18, "DRY", "white", 1, "lt", None)
            text(ov, x0 + 6, y0 + 32, "WET", "white", 1, "lt", None)
            full = 104
            u = ease(tz / 0.8)
            d.rectangle([x0 + 34, y0 + 17, x0 + 34 + full * u, y0 + 24], fill=rgba("red"))
            u2 = ease((tz - 0.9) / 1.4)
            wet = full * (1 - 0.5 * u2) * ease(tz / 0.8)
            d.rectangle([x0 + 34, y0 + 31, x0 + 34 + wet, y0 + 38], fill=rgba("green"))
            if u2 > 0.95:
                text(ov, x0 + 34 + wet + 4, y0 + 31, "1/2", "accent", 1, "lt", None)
            text(ov, x0 + 75, y0 + 54, "2014 EXPERIMENT", "dim", 1, "mt")
        tp = t - self.paint_at
        if tp > 0.4:
            y = 28 if not portrait else 110
            pop_label(ov, ov.width / 2, y, "TOMB OF DJEHUTIHOTEP  ·  c.1900 BC", tp - 0.4, k=1)


# =================================================================== helpers for in-world text and day scenes
def ltext(L, x, y, s, c="white", k=1, anchor="lt", outline="outline"):
    """Pixel text drawn into a layer (so it moves and zooms with the world)."""
    from PIL import Image
    w, h = pf.text_width(s, k) + 4, pf.line_height(k) + 4
    tmp = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pf.draw_text(tmp, 2, 2, s, rgba(c), k, "lt", rgba(outline) if outline else None)
    arr = np.asarray(tmp)
    ax, ay = anchor[0], anchor[1]
    x0 = int(round(x - (w / 2 if ax == "m" else w - 2 if ax == "r" else 2)))
    y0 = int(round(y - (h / 2 if ay == "m" else h - 2 if ay == "b" else 2)))
    m = arr[..., 3] > 0
    ys, xs = np.nonzero(m)
    ys2, xs2 = ys + y0, xs + x0
    ok = (xs2 >= 0) & (xs2 < L.w) & (ys2 >= 0) & (ys2 < L.h)
    L.a[ys2[ok], xs2[ok]] = arr[ys[ok], xs[ok], :3]
    L.m[ys2[ok], xs2[ok]] = True


def giza_day(rng, width=W + 160, horizon=184):
    sk = sky("day", width, horizon=horizon)
    sun(sk, 400, 46, 10, bands=False)
    cl = Layer(width + 80)
    for x, y, n in [(20, 50, 60), (160, 34, 80), (330, 70, 50), (470, 44, 70), (90, 96, 40), (250, 110, 56)]:
        cloud(cl, x, y, n, day=True)
    far = Layer(width)
    dunes(far, horizon - 8, 2.5, "ddune", "ddune_hi", horizon + 6)
    river = Layer(width)
    river_band(river, horizon, rng)
    sand(river, horizon + 6, horizon + 16, [(horizon + 6, "sand0"), (horizon + 16, "sand0")], rng, 120)
    return dict(sky=sk, clouds=cl, far=far, river=river)


def car(L, x, y):
    """A modern car for scale (x, y = left end of the wheels' ground line)."""
    rect(L, x, y - 12, x + 44, y - 4, "car")
    rect(L, x, y - 12, x + 44, y - 11, "car_hi")
    poly(L, [(x + 10, y - 12), (x + 15, y - 20), (x + 31, y - 20), (x + 37, y - 12)], "car")
    poly(L, [(x + 13, y - 13), (x + 17, y - 18), (x + 22, y - 18), (x + 22, y - 13)], "glass")
    poly(L, [(x + 24, y - 13), (x + 24, y - 18), (x + 30, y - 18), (x + 34, y - 13)], "glass")
    rect(L, x, y - 5, x + 44, y - 4, "car_dk")
    for wx in (x + 9, x + 35):
        circle(L, wx, y - 4, 4, "tyre")
        circle(L, wx, y - 4, 1.5, "metal")
    rect(L, x + 42, y - 10, x + 44, y - 8, "accent")


# =================================================================== 2. The Great Pyramid
@register("great")
class Great(Set):
    CX, BASE, APEX, HALF = 250, 222, 92, 150

    def build(self):
        rng = self.rng
        self.stage = Stage()
        bg = giza_day(rng)
        self.stage.add("sky", bg["sky"], 0.05)
        self.stage.add("clouds", bg["clouds"], 0.1, 2.0)
        self.stage.add("far", bg["far"], 0.22)
        self.stage.add("river", bg["river"], 0.4)
        ground = Layer(W + 160)
        sand(ground, 200, H, [(200, "sand0"), (222, "sand1"), (250, "sand2"), (270, "sand3")], rng, 1600)
        for qx in (440, 470, 500):
            far_pyramid(ground, qx, 196, 222, 14, "case1", "case3", courses=False)
        self.ground = ground
        self.stage.add("ground", ground, 0.8)
        self.stage.add("front", None, 1.2, w=W + 260)
        self.pyr = Pyramid(self.CX, self.BASE, 13, 140, 10.5, 10, rng)
        self.night = sky("night", W + 160, horizon=184)
        self.field = star_field(rng, 70, W, 150)
        a, b, c, d = self.cue(1), self.cue(2), self.cue(3), self.dur
        self.t_car = self.word_time(2, "car") - 0.5
        self.shots = [Shot(0.0, self.draw_main, self.cam_main),
                      Shot(a, self.draw_lapse),
                      Shot(b, self.draw_scale),
                      Shot(c, self.draw_height, self.cam_height)]

    def pan(self, t):
        return 70 * ease(t / 20)

    def pyramid_layer(self, L, t, finished=True, frac=1.0):
        ox = int(round(self.pan(t) * 0.8))
        if finished:
            sub = Layer()
            casing(sub, self.CX, self.BASE, self.APEX, self.HALF + 9, None, "case0", "case2", "case3")
            darken(sub, self.CX - 150, self.BASE, self.CX - 60, self.BASE + 6, 0.8, 0.6)
            self._paste_shift(L, sub, -ox)
        else:
            sub = Layer()
            n = int(len(self.pyr.blocks) * frac)
            self.pyr.draw(sub, lambda k, b: 0 if k < n else None)
            if frac > 0.92:
                u = (frac - 0.92) / 0.08
                casing(sub, self.CX, self.BASE, self.APEX, self.HALF + 9, self.APEX + u * (self.BASE - self.APEX))
            self._paste_shift(L, sub, -ox)

    @staticmethod
    def _paste_shift(L, sub, dx):
        out = L.a
        m = sub.m
        if dx:
            m = np.roll(m, dx, axis=1)
            a = np.roll(sub.a, dx, axis=1)
            if dx < 0:
                m[:, dx:] = False
        else:
            a = sub.a
        out[m] = a[m]

    def life(self, L, t):
        for i in range(4):
            x = (60 + i * 70 + t * 6) % (L.w + 30) - 15
            walker(L, x, 252 + (i % 2) * 8, t, phase=i * 3)

    def front(self, L, t):
        palm(L, 26, 272, 84, 5, t)
        palm(L, 520, 274, 90, -7, t, 1.1)

    def compose_day(self, t, sky_override=None):
        dyn = {"front": self.front, "ground": self.life}
        if sky_override is not None:
            dyn["sky"] = sky_override
        out = self.stage.compose(t, self.pan(t), dyn=dyn)
        return out

    def draw_main(self, t):
        out = self.compose_day(t)
        L = as_layer(out)
        self.pyramid_layer(L, t)
        self._front_again(L, t)
        return L.a

    def _front_again(self, L, t):
        fr = Layer(W + 260)
        self.front(fr, t)
        paste(L.a, fr, int(round(self.pan(t) * 1.2)), 0)

    def cam_main(self, t):
        return zoom_box(240, 150, 1.08 - 0.08 * ease(t / 4))

    def draw_lapse(self, t):
        tl = t - self.cue(1)
        span = max(0.5, self.cue(2) - self.cue(1))
        u = clamp01(tl / (span - 0.3))
        ph = tl * 1.6
        night = 0.5 - 0.5 * math.cos(2 * math.pi * ph)
        night = clamp01((night - 0.25) / 0.5)

        def skyfn(L, t):
            L.a[:] = dissolve(L.a, self.night.a[:, :L.w], night, L.by)
            a = (ph % 1.0)
            x = 40 + 400 * a
            y = 180 - 150 * math.sin(math.pi * a)
            if night < 0.5:
                sun(L, x + self.pan(t) * 0.05, y, 10, bands=False)
            else:
                stars(L, self.field, t)
                moon(L, x + self.pan(t) * 0.05, y, 8)
        out = self.compose_day(t, skyfn)
        if night > 0:
            out = (out.astype(np.float32) * (1 - 0.45 * night)).astype(np.uint8)
        L = as_layer(out)
        self.pyramid_layer(L, t, finished=False, frac=u)
        if night > 0:
            sub = L.a.astype(np.float32)
            L.a[:] = sub.astype(np.uint8)
        return L.a

    # ----- balance: one block vs a car
    def draw_scale(self, t):
        tl = t - self.cue(2)
        L = Layer()
        gradient(L, 0, H, [(0, "day1"), (150, "day3"), (190, "day4"), (H, "day4")])
        sand(L, 214, H, [(214, "sand0"), (240, "sand1"), (270, "sand2")], self.rng, 0)
        rng = np.random.default_rng(3)
        for _ in range(700):
            put(L, rng.integers(0, W), rng.integers(216, H), "sand_lo" if rng.random() < 0.4 else "sand_hi")
        dunes(L, 200, 3, "ddune", "ddune_hi", 214)
        cx, py = 240, 112
        # fulcrum
        poly(L, [(cx - 22, 226), (cx + 22, 226), (cx + 4, py), (cx - 4, py)], "wood")
        poly(L, [(cx - 22, 226), (cx - 10, 226), (cx - 2, py + 4), (cx - 4, py)], "wood_dk")
        darken(L, cx - 60, 226, cx + 30, 232, 0.8, 0.6)
        # beam angle: tips to the block, then the car lands and it rocks but stays down on the block side
        tc = t - self.t_car
        if tc < 0:
            ang = 12 * ease(tl / 0.8)
        else:
            ang = 7 + 5 * math.exp(-tc * 2.5) * math.cos(tc * 9)
        a = math.radians(ang)
        half = 130
        lx, ly = cx - half * math.cos(a), py + half * math.sin(a)
        rx, ry = cx + half * math.cos(a), py - half * math.sin(a)
        thick_line(L, lx, ly, rx, ry, "wood_dk", 4)
        thick_line(L, lx, ly - 1, rx, ry - 1, "wood", 2)
        circle(L, cx, py + 1, 4, "copper")
        for ex, ey, side in ((lx, ly, -1), (rx, ry, 1)):
            pan_y = ey + 44
            line(L, ex, ey, ex - 24, pan_y, "rope_dk")
            line(L, ex, ey, ex + 24, pan_y, "rope_dk")
            rect(L, ex - 30, pan_y, ex + 30, pan_y + 3, "copper")
            rect(L, ex - 30, pan_y + 3, ex + 30, pan_y + 4, "wood_dk")
            if side < 0:
                drop = 0 if tl > 0.5 else -60 * (1 - ease_out(tl / 0.5))
                big_block(L, ex - 22, pan_y - 30 + drop, 44, 30, ropes=False)
                ltext(L, ex, pan_y - 15 + drop, "2.5 T", "white", 2, "mm")
            elif tc > -0.5:
                drop = 0 if tc > 0 else -70 * (1 - ease_out((tc + 0.5) / 0.5))
                car(L, ex - 22, pan_y + drop)
        return L.a

    # ----- how tall
    def cam_height(self, t):
        u = ease((t - self.cue(3)) / 3)
        return lerp_box(full_box(), zoom_box(240, 150, 1.1), u)

    def draw_height(self, t):
        tl = t - self.cue(3)
        out = self.compose_day(t)
        L = as_layer(out)
        self.pyramid_layer(L, t)
        ox = self.pan(t) * 0.8
        rx = self.CX + self.HALF + 22 - ox
        u = ease(tl / 2.2)
        top = self.BASE - (self.BASE - self.APEX) * u
        rect(L, rx, top, rx + 2, self.BASE, "accent")
        for y in range(int(top), self.BASE, 10):
            rect(L, rx - 3, y, rx + 5, y + 1, "accent")
        rect(L, rx - 5, top - 1, rx + 7, top + 1, "white")
        line(L, rx - 2, self.APEX, self.CX - ox, self.APEX, "accent") if u > 0.98 else None
        # a person for scale
        blit(L, STAND_S, self.CX + 160 - ox, self.BASE - 20)
        self._front_again(L, t)
        return L.a

    def ui(self, ov, t, portrait):
        cx = ov.width / 2
        top = 34 if not portrait else 104
        tk = t - (self.cue(0) + 0.72 * self.lens[0])
        if tk > 0 and t < self.cue(1):
            pop_label(ov, cx, top, "PHARAOH KHUFU", tk, k=2, color="accent")
        if self.cue(1) <= t < self.cue(2):
            tl = t - self.cue(1)
            span = max(0.5, self.cue(2) - self.cue(1))
            year = 1 + int(19 * clamp01(tl / (span - 0.3)))
            label(ov, cx, top, f"YEAR {year}", k=2, color="white")
        if self.cue(2) <= t < self.cue(3):
            tl = t - self.cue(2)
            if tl > 0.2:
                text(ov, cx, top, "2,300,000 BLOCKS", "white", 2, "mm")
            if tl > 0.9:
                text(ov, cx, top + 18, "AVERAGE: 2.5 TONNES EACH", "accent", 1, "mm")
            tc = t - self.t_car
            if tc > 0.2:
                pop_label(ov, cx + (110 if not portrait else 60), top + 50, "CAR: ~1.5 T", tc - 0.2, k=1)
        if t >= self.cue(3):
            tl = t - self.cue(3)
            if tl > 0.6:
                v = int(146 * ease((tl - 0.6) / 1.6))
                x = ov.width * (0.86 if not portrait else 0.7)
                text(ov, x, top + 20, f"{v} M", "accent", 3, "mm")
            th = t - (self.cue(3) + 0.42 * self.lens[3])
            if th > 0:
                x0, x1 = (20, 300) if not portrait else (20, ov.width - 20)
                y = top + 70 if portrait else 56
                from PIL import ImageDraw
                d = ImageDraw.Draw(ov)
                u = ease(th / 2.0)
                d.rectangle([x0 + 1, y + 1, x1 + 1, y + 6], fill=rgba("cap"))
                d.rectangle([x0, y, x1, y + 5], fill=rgba("ui"), outline=rgba("dim"))
                d.rectangle([x0, y, x0 + (x1 - x0) * u, y + 5], fill=rgba("accent"))
                text(ov, x0, y - 4, "2560 BC", "white", 1, "lb")
                if u > 0.95:
                    text(ov, x1, y - 4, "AD 1311", "white", 1, "rb")
                    text(ov, (x0 + x1) / 2, y + 10, "TALLEST BUILDING ON EARTH FOR ~3,800 YEARS", "accent", 1, "mt")


# =================================================================== 3. The quarry, then the map
@register("quarry")
class Quarry(Set):
    def build(self):
        rng = self.rng
        bg = Layer(W, H)
        gradient(bg, 0, 120, [(0, "day0"), (60, "day1"), (100, "day3"), (120, "day4")])
        for x, y, n in [(40, 30, 60), (300, 22, 80), (200, 60, 40)]:
            cloud(bg, x, y, n, day=True)
        dunes(bg, 92, 2, "ddune", "ddune_hi", 120)
        site = Pyramid(380, 104, 6, 46, 7, 4, rng)
        site.draw(bg)
        # terraced quarry walls
        rock = ["rock0", "rock1", "rock2", "rock3", "rock4"]
        for lvl, (y0, y1, inset) in enumerate([(100, 132, 0), (132, 160, 30), (160, 200, 60)]):
            gradient(bg, y0, y1, [(y0, rock[1 + lvl % 2]), (y1, rock[2 + lvl % 2])])
            for y in range(y0 + 3, y1, 5):
                darken(bg, 0, y, W, y + 1, 0.9, 0.6)
            for x in range(int(rng.integers(0, 20)), W, int(rng.integers(26, 40))):
                rect(bg, x, y0, x + 1, y1, rock[3])
            rect(bg, 0, y0, W, y0 + 1, rock[0])
            # cut-out notches where blocks were taken
            for _ in range(6):
                nx = rng.integers(0, W - 20)
                nw, nh = rng.integers(10, 22), rng.integers(5, 9)
                rect(bg, nx, y0, nx + nw, y0 + nh, rock[3])
                rect(bg, nx, y0 + nh - 1, nx + nw, y0 + nh, rock[4])
        # quarry floor
        gradient(bg, 200, H, [(200, "rock1"), (230, "rock2"), (H, "rock3")])
        for _ in range(1500):
            put(bg, rng.integers(0, W), rng.integers(200, H), "rock3" if rng.random() < 0.6 else "rock0")
        for lvl_y in (132, 160, 200):
            darken(bg, 0, lvl_y, W, lvl_y + 3, 0.78, 0.7)
        for bx, by, bw, bh in [(392, 212, 22, 12), (418, 214, 18, 10), (402, 202, 18, 10), (60, 206, 16, 9)]:
            darken(bg, bx - 6, by + bh - 1, bx + 2, by + bh + 2, 0.8)
            block(bg, bx, by, bx + bw, by + bh, 1, rng)
        # the bedrock shelf the hero block is cut from
        gradient(bg, 160, 200, [(160, "rock1"), (200, "rock2")])
        for y in range(164, 200, 6):
            darken(bg, 110, y, 370, y + 1, 0.9, 0.5)
        rect(bg, 110, 160, 370, 161, "rock0")
        darken(bg, 110, 200, 370, 204, 0.8, 0.6)
        # chips piled near the masons
        for x0 in (150, 300):
            for _ in range(60):
                x = x0 + rng.normal(0, 8)
                y = 199 - abs(rng.normal(0, 2))
                put(bg, x, y, "rock0" if rng.random() < 0.5 else "rock2")
        self.bg = bg
        self.hv = Heave(1.3, 4)
        self.t_trench = self.cue(1)
        self.t_lever = self.cue(1) + 0.62 * self.lens[1]
        self.map = self.build_map(rng)
        self.shots = [Shot(0.0, self.draw_quarry, self.cam_quarry, lambda t: 236.0),
                      Shot(self.cue(2), self.draw_map, None, self.map_focus)]
        self.thumb = None

    BX0, BX1, BY0, BY1 = 210, 262, 160, 196

    def cam_quarry(self, t):
        u = ease((t - self.cue(1)) / 1.0)
        return lerp_box(full_box(), zoom_box(236, 170, 2.1), u)

    def draw_quarry(self, t):
        L = self.bg.copy()
        step = int(t * ANIM)
        # trench deepens while the masons work
        p = 0.25 + 0.75 * ease((t - self.t_trench) / (self.t_lever - self.t_trench))
        d = int(36 * p)
        rect(L, self.BX0, self.BY0 + 1, self.BX1, self.BY1, "rock0")
        dither_rect(L, self.BX0, self.BY0 + 1, self.BX1, self.BY1, "rock1", 0.5)
        for x0 in (self.BX0 - 7, self.BX1):
            rect(L, x0, self.BY0, x0 + 7, self.BY0 + d, "outline")
            rect(L, x0 + 1, self.BY0, x0 + 6, self.BY0 + d - 1, "rock4")
            rect(L, x0 + 1, self.BY0 + d - 2, x0 + 6, self.BY0 + d, "rock3")
        rect(L, self.BX0 - 7, self.BY0, self.BX1 + 7, self.BY0 + 1, "rock4")
        for x in (self.BX0, self.BX1 - 1):
            rect(L, x, self.BY0 + d, x + 1, self.BY1, "ochre")
        rect(L, self.BX0, self.BY1 - 1, self.BX1, self.BY1, "ochre")
        # lever phase: the block is freed and lifted a little with each push
        tl = t - self.t_lever
        lift = 0.0
        if tl > 0:
            n = math.floor(tl / 1.1)
            u = (tl % 1.1) / 1.1
            lift = min(7.0, n * 1.6 + 1.6 * ease(u / 0.4))
            rect(L, self.BX0, self.BY1 - 2, self.BX1, self.BY1 + 2, "rock4")
            rect(L, self.BX0, self.BY0, self.BX1, self.BY1, "rock4")
            block(L, self.BX0, self.BY0 - lift, self.BX1, self.BY1 - lift, 1, None)
            rect(L, self.BX0, self.BY0 - lift, self.BX1, self.BY0 - lift + 1, "lime0")
            for side, x in ((1, self.BX0 - 24), (-1, self.BX1 + 10)):
                push = u < 0.4
                lx = self.BX0 if side > 0 else self.BX1
                line(L, lx + side * 2, self.BY1 - lift - 1, x + (12 if side > 0 else 0), self.BY0 - 16 + (4 if push else 0),
                     "wood")
                blit(L, LEVER[0 if push else 1], x - (2 if side > 0 else -2), 180, flip=side < 0)
                if push and u < 0.15:
                    puff(L, lx, self.BY1 - 1, u * 2, 0.4, 4, 5, -6 * side)
        else:
            for k, x0 in enumerate((self.BX0 - 6, self.BX1)):
                hit = (step // 2 + k) % 2
                mx = x0 - 11 if k == 0 else x0 + 6
                spr = MASON[hit]
                blit(L, spr, mx, self.BY0 - 14, flip=k == 1)
                if hit and (step // 2) % 2 == k:
                    sparks(L, x0 + 3, self.BY0 + d * 0.3, 0.05 + (step % 2) * 0.1)
        # crews working the terraces
        for k, (x, y) in enumerate([(40, 100), (150, 100), (330, 100), (70, 132), (250, 132), (420, 132),
                                    (30, 160), (400, 160), (440, 160)]):
            hit = (step // 3 + k) % 2
            blit(L, HAMMER[hit], x, y - 8, flip=k % 2 == 1)
            if hit and (step // 3 + k) % 4 == 1:
                sparks(L, x + (7 if k % 2 == 0 else -1), y - 3, 0.08)
        for i in range(2):
            x = (t * 7 + i * 200) % 480
            blit(L, CARRY[(step // 2 + i) % 2], x, 122)
        # background: a freed block leaving on a sledge, basket carriers
        hv = self.hv
        sx = 20 + hv.progress(t)
        block(L, sx, 224, sx + 26, 240, 1, None)
        rect(L, sx, 224, sx + 26, 225, "lime0")
        sledge(L, sx, 244, 26)
        haul_team(L, hv, t, (sx + 32, 237), sx + 40, 244, n=4, gap=15)
        for i in range(2):
            x = 470 - (t * 8 + i * 70) % 260
            blit(L, CARRY[(step // 2 + i) % 2], x, 206, flip=True)
        return L.a

    # ----- the map
    MAP_H = 900
    GIZA_Y, TURA_Y, ASWAN_Y = 70, 92, 830

    def river_x(self, y):
        return 250 + 40 * math.sin(y / 90) + 18 * math.sin(y / 31 + 1)

    def build_map(self, rng):
        M = Layer(W, self.MAP_H)
        M.a[:] = col("map0")
        M.m[:] = True
        noise = rng.random((self.MAP_H, W))
        M.a[noise < 0.25] = col("map1")
        M.a[noise < 0.05] = col("map2")
        for y in range(self.MAP_H):
            x = self.river_x(y)
            rect(M, x - 12, y, x + 13, y + 1, "field")
            dither_rect(M, x - 12, y, x + 13, y + 1, "field2", 0.4)
            rect(M, x - 3, y, x + 3, y + 1, "water")
            if (y // 3) % 5 == 0:
                put(M, x - 1 + (y % 3), y, "water_hi")
        for y in range(self.MAP_H):
            x = self.river_x(y)
            for side in (-1, 1):
                cx = x + side * (64 + 10 * math.sin(y / 47 + side))
                rect(M, cx - 2, y, cx + 2, y + 1, "map2")
                if (y + int(cx)) % 4 == 0:
                    put(M, cx + side * 3, y, "map2")
        for _ in range(80):
            y = rng.integers(0, self.MAP_H)
            x = self.river_x(y) + rng.choice([-1, 1]) * rng.integers(5, 11)
            put(M, x, y, "leaf_dk")
            put(M, x, y - 1, "leaf")
        # grid lines like an old map
        for y in range(0, self.MAP_H, 60):
            dither_rect(M, 0, y, W, y + 1, "map2", 0.5)
        for x in range(0, W, 60):
            dither_rect(M, x, 0, x + 1, self.MAP_H, "map2", 0.5)
        gx = self.river_x(self.GIZA_Y) - 34
        for dx, hh in ((-10, 14), (2, 12), (11, 8)):
            far_pyramid(M, gx + dx, self.GIZA_Y + 4 - hh, self.GIZA_Y + 4, hh * 0.8, "lime1", "lime3", courses=False)
        ltext(M, gx, self.GIZA_Y + 8, "GIZA", "white", 1, "mt")
        tx = self.river_x(self.TURA_Y) + 30
        block(M, tx - 5, self.TURA_Y - 5, tx + 5, self.TURA_Y + 2, 0, None, CASING)
        ltext(M, tx + 9, self.TURA_Y - 2, "TURA", "white", 1, "lm")
        ax = self.river_x(self.ASWAN_Y) + 26
        block(M, ax - 6, self.ASWAN_Y - 5, ax + 6, self.ASWAN_Y + 3, 1, None, GRANITE)
        ltext(M, ax + 10, self.ASWAN_Y - 2, "ASWAN", "white", 1, "lm")
        ltext(M, 30, 440, "UPPER EGYPT", "white", 1, "lt", "map2")
        ltext(M, 30, 30, "LOWER EGYPT", "white", 1, "lt", "map2")
        return M

    def map_pan(self, t):
        a, b = self.cue(3), self.cue(3) + 2.2
        bottom = self.MAP_H - H
        if t < a:
            return 0.0
        if t < b + 1.0:
            return bottom * ease((t - a) / 2.2)
        y = self.boat_y(t)
        return min(bottom, max(0.0, y - H / 2))

    def boat_y(self, t):
        s = clamp01((t - (self.cue(3) + 3.2)) / max(1.0, self.dur - self.cue(3) - 3.6))
        return self.ASWAN_Y - (self.ASWAN_Y - self.GIZA_Y - 10) * ease(s)

    def map_focus(self, t):
        return self.river_x(self.map_pan(t) + H / 2)

    def draw_map(self, t):
        M = self.map.copy()
        tl = t - self.cue(2)
        step = int(t * ANIM)
        # Tura -> Giza across the river
        if tl > 0.8:
            x0, y0 = self.river_x(self.TURA_Y) + 22, self.TURA_Y
            x1, y1 = self.river_x(self.GIZA_Y) - 26, self.GIZA_Y
            u = ease((tl - 0.8) / 1.2)
            n = 24
            for i in range(int(n * u)):
                if i % 2 == 0:
                    a = i / n
                    px, py = x0 + (x1 - x0) * a, y0 + (y1 - y0) * a - 8 * math.sin(math.pi * a)
                    rect(M, px, py, px + 2, py + 2, "accent")
            if u >= 1:
                a = ((tl - 2.0) * 0.4) % 1.0
                bx = x0 + (x1 - x0) * a
                by = y0 + (y1 - y0) * a - 8 * math.sin(math.pi * a)
                rect(M, bx - 3, by, bx + 4, by + 2, "wood")
                rect(M, bx - 1, by - 3, bx + 2, by, "case0")
        # granite boat from Aswan, with a trail
        if t > self.cue(3) + 3.2:
            y = self.boat_y(t)
            for yy in range(int(y), self.ASWAN_Y, 3):
                put(M, self.river_x(yy) + 1, yy, "red")
            bx = self.river_x(y)
            rect(M, bx - 4, y, bx + 5, y + 2, "wood")
            rect(M, bx - 2, y - 3, bx + 3, y, "gran1")
            put(M, bx, y - 4 - step % 2, "white")
        out = np.zeros((H, W, 3), np.uint8)
        paste(out, M, 0, int(round(self.map_pan(t))))
        return out

    def ui(self, ov, t, portrait):
        top = 34 if not portrait else 104
        cx = ov.width / 2
        if t < self.cue(2):
            if t > 1.0:
                pop_label(ov, cx, top, "GIZA PLATEAU QUARRY", t - 1.0, k=1)
            tc = t - (self.cue(1) + 0.2 * self.lens[1])
            if 0 < tc and t < self.t_lever:
                pop_label(ov, cx, top + 18, "COPPER CHISELS + STONE HAMMERS", tc, k=1, color="accent")
            if t > self.t_lever + 0.3:
                pop_label(ov, cx, top + 18, "WOODEN LEVERS", t - self.t_lever - 0.3, k=1, color="accent")
            return
        tl = t - self.cue(2)
        if tl > 1.4 and t < self.cue(3) + 0.3:
            pop_label(ov, cx, top, "TURA: FINE WHITE LIMESTONE", tl - 1.4, k=1, color="accent")
        ta = t - (self.cue(3) + 2.0)
        if ta > 0:
            pop_label(ov, cx, top, "ASWAN: GRANITE", ta, k=1, color="accent")
        if t > self.cue(3) + 3.2:
            s = clamp01((t - (self.cue(3) + 3.2)) / max(1.0, self.dur - self.cue(3) - 3.6))
            km = int(800 * ease(s))
            text(ov, cx, top + 20, f"{km} KM", "white", 2, "mt")
        # compass
        x, y = (ov.width - 20, top + 6) if not portrait else (ov.width - 20, top + 30)
        text(ov, x, y, "N", "white", 1, "mm")
        for i in range(5):
            ov.putpixel((int(x), int(y + 6 + i)), rgba("white"))


# =================================================================== 5. By boat, and Merer's diary
def water_layer(rng, w, y0, y1):
    L = Layer(w)
    gradient(L, y0, y1, [(y0, "water"), (y0 + 40, "water_dk"), (y1, "water_deep")])
    return L


def ripples(L, t, y0, y1, seed=1):
    rng = np.random.default_rng(seed)
    for y in range(y0 + 2, y1, 3):
        depth = (y - y0) / (y1 - y0)
        speed = 3 + 10 * depth
        for k in range(int(4 + 8 * depth)):
            x0 = rng.random() * L.w
            n = int(2 + 6 * depth)
            x = (x0 + t * speed) % (L.w + 20) - 10
            rect(L, x, y, x + n, y + 1, "water_hi" if (k + y) % 3 == 0 else "water")


def far_bank(rng, w, y, with_site=True, site_cx=380, big=False):
    L = Layer(w)
    rect(L, 0, y - 4, w, y + 6, "field")
    dither_rect(L, 0, y - 4, w, y + 6, "field2", 0.4)
    if with_site:
        if big:
            p = Pyramid(site_cx, y - 2, 12, 90, 7, 6, rng)
        else:
            p = Pyramid(site_cx, y - 2, 7, 44, 5, 4, rng)
        p.draw(L)
    for x in range(3, w, 7):
        if rng.random() < 0.7:
            h = int(rng.integers(8, 16))
            rect(L, x, y - h, x + 1, y + 2, "trunk_dk")
            for dx in range(-4, 5):
                put(L, x + dx, y - h + abs(dx) // 2, "leaf_dk" if abs(dx) > 2 else "leaf")
            put(L, x - 1, y - h - 1, "leaf")
            put(L, x + 1, y - h - 1, "leaf")
    # reflection band
    dither_rect(L, 0, y + 6, w, y + 10, "field2", 0.25)
    return L


@register("boats")
class Boats(Set):
    WL = 222   # boat waterline

    def build(self):
        rng = self.rng
        self.horizon = 152
        mk = lambda big, cx: [sky("day", W + 160, horizon=self.horizon), far_bank(rng, W + 160, self.horizon,
                                                                                  True, cx, big)]
        self.sk, self.bank = mk(False, 400)
        self.sk2, self.bank2 = mk(True, 380)
        cl = Layer(W + 240)
        for x, y, n in [(20, 40, 60), (180, 28, 80), (360, 60, 50), (520, 34, 70)]:
            cloud(cl, x, y, n, day=True)
        self.clouds = cl
        self.water = water_layer(rng, W + 160, self.horizon + 6, H)
        self.paper = self.build_papyrus(rng)
        self.shots = [Shot(0.0, self.draw_river, None, lambda t: self.boat_x(t) + 75),
                      Shot(self.cue(1), self.draw_papyrus, self.cam_papyrus, lambda t: 240.0),
                      Shot(self.cue(2), self.draw_harbour, None, lambda t: self.dock_x(t) + 90)]

    def boat_x(self, t):
        return 30 + t * 14

    def dock_x(self, t):
        u = ease_out((t - self.cue(2)) / max(1.0, self.dur - self.cue(2) - 1.0))
        return -60 + 200 * u

    def river(self, t, sk, bank, extra=None):
        out = np.zeros((H, W, 3), np.uint8)
        paste(out, sk, int(t * 1), 0)
        paste(out, self.clouds, int(t * 3), 0)
        paste(out, bank, int(t * 2), 0)
        WL = self.water.copy()
        ripples(WL, t, self.horizon + 6, H)
        paste(out, WL, 0, 0)
        L = as_layer(out)
        if extra:
            extra(L, t)
        return L

    def draw_river(self, t):
        L = self.river(t, self.sk, self.bank)
        birds(L, t, 480, 60)
        x = self.boat_x(t)
        cargo_boat(L, x, self.WL, 150, t, "lime", reflect=True, water_y=self.WL)
        return L.a

    def draw_harbour(self, t):
        def quay(L, t):
            rng = np.random.default_rng(5)
            for row, y in enumerate(range(196, 236, 8)):
                off = 6 if row % 2 else 0
                for x in range(330 - off, 480, 14):
                    block(L, x, y, x + 14, y + 8, 1 + (x // 14 + row) % 2, rng)
            rect(L, 330, 194, 480, 196, "lime0")
            darken(L, 320, 236, 480, 244, 0.7)
            hv = Heave()
            tl = t - self.cue(2)
            sx = 350 + hv.progress(tl) * 0.6
            block(L, sx, 176, sx + 20, 192, 1, None)
            sledge(L, sx, 196, 20)
            haul_team(L, hv, tl, (sx + 26, 190), sx + 32, 196, n=3, gap=15)
        L = self.river(t, self.sk2, self.bank2, quay)
        cargo_boat(L, self.dock_x(t), self.WL, 150, t, "lime", sail=True, reflect=True, water_y=self.WL)
        return L.a

    # ----- the papyrus
    def build_papyrus(self, rng):
        P = Layer()
        gradient(P, 0, H, [(0, "wood_dk"), (H, "outline")])
        for y in range(0, H, 3):
            for x in range(int(rng.integers(0, 40)), W, int(rng.integers(30, 80))):
                rect(P, x, y, x + int(rng.integers(8, 30)), y + 1, "wood")
        self.glyphs = []
        rows = 8
        for r in range(rows):
            y = 82 + r * 14
            x = 430
            while x > 60:
                gw = int(rng.integers(3, 8))
                strokes = []
                for _ in range(int(rng.integers(1, 4))):
                    a = (x - rng.integers(0, gw), y + rng.integers(0, 8))
                    b = (a[0] + rng.integers(-3, 4), a[1] + rng.integers(-4, 5))
                    strokes.append((a, b))
                red = rng.random() < 0.08
                self.glyphs.append((x, y, strokes, red))
                x -= gw + int(rng.integers(2, 5))
                if rng.random() < 0.08:
                    x -= 8
        return P

    def cam_papyrus(self, t):
        u = ease((t - self.cue(1)) / max(1.0, self.cue(2) - self.cue(1)))
        return zoom_box(240, 140, 1.0 + 0.3 * u)

    def draw_papyrus(self, t):
        L = self.paper.copy()
        tl = t - self.cue(1)
        # lamp glow
        yy, xx = np.mgrid[0:H, 0:W]
        fl = 1 + 0.05 * math.sin(t * 13) + 0.03 * math.sin(t * 29)
        d = np.hypot(xx - 40, yy - 240) / (260 * fl)
        m = L.by < np.clip(0.9 - d, 0, 1)
        L.a[m] = (L.a[m].astype(np.float32) * 1.25 + np.array([30, 18, 0])).clip(0, 255).astype(np.uint8)
        u = ease(tl / 1.6)
        x0, x1 = 40, 40 + 400 * u
        y0, y1 = 70, 200
        darken(L, x0 + 4, y1, x1 + 4, y1 + 4, 0.6)
        rect(L, x0, y0, x1, y1, "papyrus0")
        for x in range(int(x0), int(x1), 3):
            dither_rect(L, x, y0, x + 1, y1, "papyrus1", 0.5)
        for y in range(y0, y1, 4):
            dither_rect(L, x0, y, x1, y + 1, "papyrus1", 0.3)
        for x in range(int(x0), int(x1)):
            if (x * 7) % 11 == 0:
                put(L, x, y0, "papyrus2")
                put(L, x, y1 - 1, "papyrus2")
        # the rolled end
        rect(L, x1 - 3, y0 - 3, x1 + 6, y1 + 3, "papyrus1")
        rect(L, x1 + 3, y0 - 3, x1 + 6, y1 + 3, "papyrus2")
        rect(L, x1 - 3, y0 - 3, x1 - 2, y1 + 3, "papyrus0")
        # writing, right to left, line by line
        tw = tl - 1.4
        n = int(max(0.0, tw) * 55) if tw > 0 else 0
        for i, (gx, gy, strokes, red) in enumerate(self.glyphs[:n]):
            if gx > x1 - 8:
                continue
            for a, b in strokes:
                line(L, a[0], a[1], b[0], b[1], "ochre" if red else "ink")
        # lamp
        ellipse(L, 40, 246, 18, 6, "jar")
        ellipse(L, 40, 244, 14, 3, "jar_dk")
        fx = 52 + math.sin(t * 11) * 1
        for k in range(6):
            put(L, fx + (k % 2), 236 - k, "fire_hi" if k < 3 else "fire")
        put(L, fx, 229, "fire")
        return L.a

    def ui(self, ov, t, portrait):
        top = 34 if not portrait else 104
        cx = ov.width / 2
        if self.cue(1) <= t < self.cue(2):
            tl = t - self.cue(1)
            L1 = self.lens[1]
            pop_label(ov, cx, top, "FOUND 2013 · WADI AL-JARF, RED SEA COAST", tl - 0.1 * L1, k=1)
            pop_label(ov, cx, top + 16, "THE OLDEST INSCRIBED PAPYRI EVER FOUND", tl - 0.4 * L1, k=1, color="accent")
            if tl > 0.72 * L1:
                text(ov, cx, ov.height - (66 if not portrait else 150), "THE DIARY OF MERER", "accent", 2, "mm")
        if t >= self.cue(2):
            tl = t - self.cue(2)
            if tl > 0.5:
                pop_label(ov, cx, top, "TURA  >  GIZA, BY BOAT", tl - 0.5, k=2, color="accent")
                pop_label(ov, cx, top + 20, "IN KHUFU'S REIGN", tl - 1.5, k=1)


# =================================================================== 6. Up the ramps
@register("ramps")
class Ramps(Set):
    def build(self):
        rng = self.rng
        # tall tilt-up shot
        T = Layer(W, 540)
        gradient(T, 0, 540, [(0, "day0"), (180, "day2"), (420, "day3"), (520, "day4"), (540, "day4")])
        for x, y, n in [(30, 70, 60), (320, 40, 80), (200, 160, 50), (380, 240, 40)]:
            cloud(T, x, y, n, day=True)
        sand(T, 500, 540, [(500, "sand0"), (540, "sand1")], rng, 300)
        self.tall = Pyramid(240, 520, 30, 210, 6.6, 12, rng)
        self.tall.draw(T)
        self.T = T
        # three ideas
        I = Layer()
        gradient(I, 0, 200, [(0, "day1"), (150, "day3"), (200, "day4")])
        sand(I, 200, H, [(200, "sand0"), (240, "sand1"), (H, "sand2")], rng, 900)
        self.minis = []
        for cx in (105, 245, 385):
            p = Pyramid(cx, 214, 10, 56, 5.4, 8, rng)
            p.draw(I)
            darken(I, cx - 56, 214, cx - 20, 218, 0.8, 0.6)
            self.minis.append(p)
        self.ideas = I
        self.paths = [
            [(0, 214), (90, 152)],
            [(200, 210), (282, 196), (214, 182), (270, 168), (230, 155), (246, 140)],
            [(329, 212), (441, 202), None, (339, 194), (431, 184), None, (349, 176), (421, 168), None,
             (359, 158), (411, 151), None, (369, 141), (399, 136)],
        ]
        # Hatnub
        self.hat = self.build_hatnub(rng)
        self.hv = Heave(1.5, 7)
        self.shots = [Shot(0.0, self.draw_tilt, None, lambda t: 240.0),
                      Shot(self.cue(1), self.draw_ideas, None, self.idea_focus),
                      Shot(self.cue(2), self.draw_hatnub, self.cam_hatnub, self.hat_focus)]

    def draw_tilt(self, t):
        L = self.T.copy()
        step = int(t * ANIM)
        for k in range(14):
            c = (k * 7) % 28
            y = self.tall.course_top(c) - 9
            hw = self.tall.course_half(c) - 4
            p = (t * 8 + k * 31) % (4 * hw)
            left = p > 2 * hw
            x = 240 - hw + (4 * hw - p if left else p)
            blit(L, SMALL[(step // 2 + k) % 2], x, y, flip=left)
        out = np.zeros((H, W, 3), np.uint8)
        pan = 270 - 230 * ease(t / 2.8)
        paste(out, L, 0, int(pan))
        return out

    def idea_times(self):
        return [self.word_time(1, w) - 0.2 for w in ("straight", "zigzag", "wrap")]

    def idea_focus(self, t):
        ts = self.idea_times()
        i = sum(1 for x in ts if t >= x) - 1
        return (105, 245, 385)[max(0, i)]

    def draw_ideas(self, t):
        L = self.ideas.copy()
        for i, (path, t0) in enumerate(zip(self.paths, self.idea_times())):
            u = ease((t - t0) / 1.2)
            if u <= 0:
                continue
            segs = [(a, b) for a, b in zip(path, path[1:]) if a is not None and b is not None]
            total = sum(math.dist(a, b) for a, b in segs)
            want = total * u
            pos = None
            for a, b in segs:
                d = math.dist(a, b)
                f = min(1.0, want / d) if d else 1
                ex, ey = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
                if i == 0:
                    for x in range(int(a[0]), int(ex) + 1):
                        ty = a[1] + (x - a[0]) * (b[1] - a[1]) / (b[0] - a[0])
                        for y in range(int(ty), 214):
                            put(L, x, y, "brick_lo" if y % 3 == 0 or x % 7 == 0 else "brick")
                        put(L, x, ty, "brick_hi")
                else:
                    thick_line(L, a[0], a[1], ex, ey, "brick", 3)
                    line(L, a[0], a[1] - 1, ex, ey - 1, "brick_hi")
                want -= d
                if want <= 0:
                    break
            if u >= 1:
                # a little block climbing the ramp, on a loop
                s = ((t - t0 - 1.2) * 0.25) % 1.0
                want = total * s
                for a, b in segs:
                    d = math.dist(a, b)
                    if want <= d:
                        f = want / d
                        pos = (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
                        break
                    want -= d
                if pos:
                    rect(L, pos[0] - 2, pos[1] - 4, pos[0] + 3, pos[1] - 1, "lime0")
                    blit(L, SMALL[int(t * 6) % 2], pos[0] + 4, pos[1] - 10)
        return L.a

    # ----- Hatnub
    RX0, RY0, RX1, RY1 = 40, 240, 430, 92

    def ramp_y(self, x):
        return self.RY0 + (x - self.RX0) * (self.RY1 - self.RY0) / (self.RX1 - self.RX0)

    def build_hatnub(self, rng):
        L = Layer()
        gradient(L, 0, 60, [(0, "day1"), (60, "day3")])
        alab = ["alab0", "alab1", "alab2", "alab3"]
        gradient(L, 40, H, [(40, "alab1"), (150, "alab2"), (H, "alab3")])
        for y in range(44, H, 4):
            darken(L, 0, y, W, y + 1, 0.93, 0.5)
        for _ in range(40):
            x, y = rng.integers(0, W), rng.integers(50, H)
            line(L, x, y, x + rng.integers(-6, 7), y + rng.integers(6, 20), "alab3")
        # cliff top edge
        for x in range(W):
            top = int(44 + 4 * math.sin(x / 23) + 2 * math.sin(x / 7))
            rect(L, x, 0, x + 1, top, "day3")
            put(L, x, top, "alab0")
        # ramp body (rubble fill) below the ramp line
        for x in range(self.RX0, self.RX1 + 1):
            ty = int(round(self.ramp_y(x)))
            for y in range(ty, H):
                c = "rock2" if (x // 5 + y // 4) % 3 else "rock3"
                put(L, x, y, c)
            put(L, x, ty, "rock0")
            put(L, x, ty + 1, "rock1")
        dither_rect(L, self.RX1, self.RY1, self.RX1 + 30, H, "rock3", 0.5)
        # staircase strip in front of the ramp, with post holes
        self.holes = []
        for x in range(self.RX0 + 6, self.RX1 - 4, 6):
            ty = self.ramp_y(x) + 8
            rect(L, x, ty, x + 6, ty + 2, "alab0")
            rect(L, x, ty + 2, x + 6, ty + 8, "alab2")
            rect(L, x + 5, ty - 2, x + 6, ty + 2, "alab3")
        for x in range(self.RX0 + 30, self.RX1 - 20, 34):
            ty = self.ramp_y(x) + 5
            rect(L, x, ty, x + 4, ty + 3, "outline")
            self.holes.append((x, ty))
        return L

    def sledge_x(self, t):
        return self.RX0 + 20 + self.hv.progress(max(0.0, t - self.cue(3)))

    def hat_focus(self, t):
        return self.sledge_x(t) if t > self.cue(3) else 240.0

    def cam_hatnub(self, t):
        u = ease((t - self.cue(3)) / 1.2)
        if u <= 0:
            return full_box()
        x = self.sledge_x(t) + 10
        return lerp_box(full_box(), zoom_box(x, self.ramp_y(x) - 10, 1.6), u)

    def draw_hatnub(self, t):
        L = self.hat.copy()
        tl = t - self.cue(2)
        step = int(t * ANIM)
        L2 = self.lens[2]
        if self.cue(2) + 0.55 * L2 < t < self.cue(3):
            u = t - (self.cue(2) + 0.55 * L2)
            x, y = self.holes[3]
            ltext(L, x - 4, y + 26, "POST HOLES", "accent", 1, "mt", "outline")
            line(L, x + 2, y + 5, x - 2, y + 22, "accent")
            sx = self.holes[6][0]
            ltext(L, sx + 6, self.ramp_y(sx) + 40, "STAIRCASES", "accent", 1, "mt", "outline")
            line(L, sx + 8, self.ramp_y(sx) + 18, sx + 12, self.ramp_y(sx) + 37, "accent")
        if t > self.cue(3):
            tp = t - self.cue(3)
            for k, (x, y) in enumerate(self.holes):
                g = clamp01((tp - k * 0.12) / 0.3)
                if g > 0:
                    rect(L, x + 1, y + 3 - 12 * g, x + 3, y + 3, "wood")
                    put(L, x + 1, y + 3 - 12 * g, "wood_hi")
            hv = self.hv
            sx = self.sledge_x(t)
            sy = self.ramp_y(sx)
            # block + sledge on the slope (stepped, like pixel art)
            bw, bh = 22, 14
            for x in range(int(sx), int(sx + bw)):
                y = self.ramp_y(x)
                rect(L, x, y - bh - 1, x + 1, y - 2, "lime1")
                put(L, x, y - bh - 1, "lime0")
                put(L, x, y - 2, "wood_dk")
                put(L, x, y - 3, "lime3")
            nxt = next(((x, y) for x, y in self.holes if x > sx + bw + 6), self.holes[-1])
            post_top = (nxt[0] + 2, nxt[1] + 3 - 12)
            rope(L, sx + bw, sy - 9 - 6, post_top[0], post_top[1], (1 - hv.heave(t - self.cue(3))) * 1.5)
            # crew walk down the stairs, pulling the rope around the post
            th = t - self.cue(3)
            prev = post_top
            for i in range(4):
                px = sx - 8 - i * 13 - (hv.progress(th) % 13)
                py = self.ramp_y(px) + 8
                li = int(round(1 + 2 * hv.heave(th - i * 0.05)))
                legs = hv.legs(th - i * 0.05)
                blit(L, PULLER[(legs, li)], px - 12, py - 20, flip=True)
                hand = (px - 9 - round(li * 5 / 13), py - 12)
                rope(L, prev[0], prev[1], hand[0], hand[1], 0.5)
                prev = hand
        return L.a

    def ui(self, ov, t, portrait):
        top = 34 if not portrait else 104
        cx = ov.width / 2
        if self.cue(1) <= t < self.cue(2):
            tl = t - self.cue(1)
            if tl < 0.36 * self.lens[1]:
                text(ov, cx, top + 30 + math.sin(tl * 4) * 2, "?", "accent", 6 if tl > 0.1 else 8, "mm")
            ts = self.idea_times()
            names = ["STRAIGHT", "ZIGZAG", "SPIRAL"]
            for i, (x, t0) in enumerate(zip((105, 245, 385), ts)):
                if t >= t0:
                    if portrait:
                        if self.idea_focus(t) == x:
                            pop_label(ov, cx, 340, names[i], t - t0, k=2, color="accent")
                    else:
                        pop_label(ov, x, 232, names[i], t - t0, k=1, color="accent")
            if not portrait and tl > 0.1:
                pop_label(ov, cx, top, "NOBODY KNOWS FOR SURE", tl - 0.1, k=1)
        if t >= self.cue(2):
            tl = t - self.cue(2)
            if tl > 0.4 and t < self.cue(3) + 0.3:
                pop_label(ov, cx, top, "HATNUB ALABASTER QUARRY · FOUND 2018", tl - 0.4, k=1, color="accent")
                pop_label(ov, cx, top + 16, "A STEEP RAMP FROM KHUFU'S TIME", tl - 1.4, k=1)
            tp = t - self.cue(3)
            if 0.2 < tp < 4.5:
                pop_label(ov, cx, top, "NOT PROVEN FOR THE PYRAMIDS", tp - 0.2, k=1, color="dim")
            if tp > 4.6:
                pop_label(ov, cx, top, "ROPES AROUND POSTS: LIKE A PULLEY", tp - 4.6, k=1, color="accent")


# =================================================================== 7. Who built it
SEPIA = [hx for hx in ("#1e160e", "#4a3824", "#7e6444", "#b09470", "#e2d0a8")]


def sepia(arr, t, seed=0):
    """Old-film look: sepia tones with dithering, flicker, scratches and a vignette."""
    from .core import hx as _hx
    lum = arr.astype(np.float32) @ np.array([0.3, 0.59, 0.11], np.float32) / 255.0
    lum *= 0.92 + 0.08 * math.sin(t * 37) * math.sin(t * 13)
    yy, xx = np.mgrid[0:H, 0:W]
    vig = 1 - 0.55 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    lum = np.clip(lum * vig, 0, 1)
    pal = np.stack([_hx(c) for c in SEPIA])
    v = lum * (len(pal) - 1) + (BY - 0.5) * 0.9
    idx = np.clip(np.round(v), 0, len(pal) - 1).astype(int)
    out = pal[idx]
    rng = np.random.default_rng(int(t * 24) + seed)
    for _ in range(2):
        x = rng.integers(0, W)
        out[:, x] = pal[-1] if rng.random() < 0.5 else pal[0]
    for _ in range(60):
        out[rng.integers(0, H), rng.integers(0, W)] = pal[rng.integers(0, len(pal))]
    return out


def mud_house(L, x, y, w, h, rng):
    """A flat-roofed mud-brick house; (x, y) = bottom-left."""
    rect(L, x, y - h, x + w, y, "mud")
    rect(L, x, y - h, x + w, y - h + 2, "mud_hi")
    rect(L, x + w - 3, y - h + 2, x + w, y, "mud_lo")
    for yy in range(y - h + 4, y, 4):
        dither_rect(L, x, yy, x + w - 3, yy + 1, "mud_lo", 0.4)
    dx = x + int(rng.integers(3, max(4, w - 9)))
    rect(L, dx, y - 9, dx + 5, y, "mud_dk")
    if w > 20:
        rect(L, x + w - 10, y - h + 6, x + w - 6, y - h + 9, "mud_dk")
    darken(L, x - 6, y, x + w - 2, y + 3, 0.8, 0.6)


def oven(L, x, y, t, k):
    ellipse(L, x, y - 6, 9, 7, "mud_lo")
    rect(L, x - 9, y - 6, x + 10, y, "mud_lo")
    ellipse(L, x - 2, y - 9, 4, 2, "mud_hi")
    fl = (int(t * ANIM) + k) % 3
    rect(L, x - 3, y - 5, x + 4, y, "outline")
    rect(L, x - 2, y - 3 - fl % 2, x + 3, y, "fire")
    put(L, x, y - 4 - fl, "fire_hi")


def bread_moulds(L, x, y, n):
    for i in range(n):
        for j in range(i % 2 + 1):
            bx = x + i * 6
            by = y - j * 6
            poly(L, [(bx, by), (bx + 5, by), (bx + 4, by - 6), (bx + 1, by - 6)], "jar")
            put(L, bx + 1, by - 5, "jar_dk")


@register("workers")
class Workers(Set):
    def build(self):
        rng = self.rng
        # myth stage
        M = Layer()
        gradient(M, 0, 190, [(0, "day1"), (190, "day4")])
        sand(M, 190, H, [(190, "sand0"), (H, "sand2")], rng, 800)
        far_pyramid(M, 360, 110, 192, 90, "lime1", "lime3")
        self.myth = M
        # the town
        T = Layer(W + 260)
        gradient(T, 0, 150, [(0, "day0"), (100, "day2"), (150, "day4")])
        for x, y, n in [(30, 40, 60), (220, 30, 80), (420, 54, 60), (600, 36, 70)]:
            cloud(T, x, y, n, day=True)
        dunes(T, 146, 2, "ddune", "ddune_hi", 160)
        far_pyramid(T, 560, 70, 156, 90, "dfarlit", "dfarsh")
        sand(T, 156, H, [(156, "sand0"), (200, "sand1"), (H, "sand2")], rng, 1600)
        for row, (y, hh) in enumerate([(182, 22), (214, 26)]):
            x = 6 + row * 14
            while x < 330:
                w = int(rng.integers(22, 40))
                mud_house(T, x, y, w, hh + int(rng.integers(-3, 4)), rng)
                x += w + int(rng.integers(6, 14))
        # bakery yard
        rect(T, 350, 196, 470, 198, "mud_lo")
        rect(T, 350, 172, 352, 198, "mud_lo")
        self.ovens = [(372, 196), (398, 196), (424, 196)]
        bread_moulds(T, 440, 196, 4)
        # animal pen
        for x in range(500, 700, 8):
            rect(T, x, 226, x + 1, 246, "wood")
        rect(T, 500, 230, 700, 231, "wood")
        rect(T, 500, 238, 700, 239, "wood")
        self.town = T
        # teams
        F = Layer(W + 200)
        gradient(F, 0, 160, [(0, "day1"), (160, "day4")])
        far_pyramid(F, 430, 60, 176, 110, "dfarlit", "dfarsh")
        rect(F, 0, 160, F.w, 176, "field")
        for x in range(0, 200):
            for y in range(162, 176, 3):
                if (x + y) % 5 == 0:
                    put(F, x, y, "field_hi")
        sand(F, 176, H, [(176, "sand0"), (H, "sand2")], rng, 1000)
        rect(F, 0, 176, 210, 200, "field")
        dither_rect(F, 0, 176, 210, 200, "field2", 0.3)
        self.teams = F
        # graffiti chamber
        self.wall = self.build_wall(rng)
        self.shots = [Shot(0.0, self.draw_myth, lambda t: zoom_box(190, 214, 1.9 + 0.1 * ease(t / 4)),
                           lambda t: 190.0),
                      Shot(self.cue(1), self.draw_town, lambda t: zoom_box(240, 196, 1.35), self.town_focus),
                      Shot(self.cue(2), self.draw_teams, None, lambda t: 240.0),
                      Shot(self.cue(3), self.draw_wall, None, self.wall_focus)]

    # ----- the myth
    def draw_myth(self, t):
        L = self.myth.copy()
        step = int(t * ANIM)
        hv = Heave(1.6, 3)
        sx = 60 + hv.progress(t)
        big_block(L, sx, 214, 40, 26)
        sledge(L, sx, 244, 40)
        haul_team(L, hv, t, (sx + 46, 236), sx + 56, 244, n=5, gap=17, dust=False)
        crack = (step // 4) % 2
        blit(L, CLAP_UP if crack else STAND_S, 380, 224, flip=True)
        if crack:
            curve(L, 380, 226, 340, 236, -4, "outline")
        return sepia(L.a, t)

    # ----- the town
    def town_pan(self, t):
        return 240 * ease((t - self.cue(1)) / max(1.0, self.cue(2) - self.cue(1)))

    def town_focus(self, t):
        return 240.0

    def draw_town(self, t):
        L = self.town.copy()
        step = int(t * ANIM)
        for k, (x, y) in enumerate(self.ovens):
            oven(L, x, y, t, k)
            smoke(L, x, y - 14, t, n=8, height=60, seed=k)
        for k in range(2):
            blit(L, BAKER[(step // 3 + k) % 2], 384 + k * 34, 178)
            rect(L, 392 + k * 34, 186, 400 + k * 34, 189, "bread")
        for k, (x, y) in enumerate([(520, 236), (560, 234), (610, 237)]):
            blit(L, COW[(step // 8 + k) % 2], x, y - 8)
        for k, (x, y) in enumerate([(650, 242), (668, 240), (590, 244), (540, 244)]):
            blit(L, SHEEP[(step // 6 + k) % 2], x, y - 5)
        for i in range(5):
            x = (i * 120 + t * (6 + i)) % (L.w + 40) - 20
            y = 248 + (i % 2) * 10
            if i % 2:
                walker(L, L.w - x, y, t, flip=True, phase=i * 5)
            else:
                blit(L, CARRY[(step // 2 + i) % 2], x, y - 10)
        out = np.zeros((H, W, 3), np.uint8)
        paste(out, L, int(self.town_pan(t)), 0)
        return out

    # ----- teams
    def draw_teams(self, t):
        L = self.teams.copy()
        tl = t - self.cue(2)
        step = int(t * ANIM)
        # the skilled crew in formation by the pyramid
        for r in range(3):
            for c in range(6):
                x, y = 260 + c * 26 + r * 6, 214 + r * 16
                hit = (step // 3 + r + c) % 2
                if (r + c) % 3 == 0:
                    blit(L, MASON[hit], x, y - 14)
                else:
                    blit(L, STAND_S, x, y - 20)
        # farmers arriving from the fields, others heading back
        for i in range(6):
            x = -30 + (tl * 14 + i * 26) % 260
            walker(L, x, 246, t, phase=i * 3)
            x2 = 220 - (tl * 12 + i * 30) % 240
            walker(L, x2, 200, t, flip=True, phase=i * 5)
        return L.a

    # ----- graffiti
    def build_wall(self, rng):
        L = Layer(W + 200)
        rect(L, 0, 0, L.w, H, "outline")
        y = 6
        row = 0
        while y < H:
            hh = int(rng.integers(40, 70))
            x = -int(rng.integers(0, 60)) if row % 2 else 0
            while x < L.w:
                w = int(rng.integers(90, 160))
                block(L, x + 1, y + 1, x + w - 1, y + hh - 1, int(rng.choice([1, 2, 2, 3])), rng)
                x += w
            y += hh
            row += 1
        L.a[:] = (L.a.astype(np.float32) * 0.85).astype(np.uint8)
        # graffiti strokes, prepared in reading order for painting on
        self.marks = []
        for gx0, gy0 in ((90, 70), (380, 120)):
            strokes = []
            # a cartouche
            w, h = 70, 26
            pts = []
            for a in range(0, 361, 6):
                r = math.radians(a)
                pts.append((gx0 + w / 2 + (w / 2) * math.cos(r) * 1.0, gy0 + h / 2 + (h / 2) * math.sin(r)))
            strokes.append(pts)
            strokes.append([(gx0 + w + 4, gy0), (gx0 + w + 4, gy0 + h)])
            for k in range(5):
                cx = gx0 + 10 + k * 12
                kind = rng.integers(0, 4)
                if kind == 0:
                    strokes.append([(cx, gy0 + 7), (cx + 6, gy0 + 7), (cx + 6, gy0 + 18), (cx, gy0 + 18)])
                elif kind == 1:
                    strokes.append([(cx + 3, gy0 + 6), (cx + 3, gy0 + 20)])
                    strokes.append([(cx, gy0 + 13), (cx + 6, gy0 + 13)])
                elif kind == 2:
                    strokes.append([(cx, gy0 + 20), (cx + 3, gy0 + 6), (cx + 6, gy0 + 20)])
                else:
                    strokes.append([(cx, gy0 + 10), (cx + 6, gy0 + 16)])
            for k in range(6):
                cx = gx0 - 4 + k * 16
                strokes.append([(cx, gy0 + 40), (cx + 8, gy0 + 34), (cx + 12, gy0 + 44)])
            self.marks.append(strokes)
        return L

    def wall_times(self):
        return [self.word_time(3, "friends") - 1.2, self.word_time(3, "drunkards") - 1.2]

    def wall_pan(self, t):
        a, b = self.wall_times()
        return 200 * ease((t - (b - 1.2)) / 1.2)

    def wall_focus(self, t):
        return 160.0 if t < self.wall_times()[1] - 0.6 else 320.0

    def draw_wall(self, t):
        L = self.wall.copy()
        for strokes, t0 in zip(self.marks, self.wall_times()):
            u = clamp01((t - t0) / 1.6)
            total = sum(len(s) for s in strokes)
            n = int(total * u)
            for s in strokes:
                pts = s[:max(0, n)]
                for a, b in zip(pts, pts[1:]):
                    thick_line(L, a[0], a[1], b[0], b[1], "ochre", 2)
                n -= len(s)
                if n <= 0:
                    break
        out = np.zeros((H, W, 3), np.uint8)
        pan = self.wall_pan(t)
        paste(out, L, int(pan), 0)
        # torchlight: brighter near the torch, flickering
        yy, xx = np.mgrid[0:H, 0:W]
        fl = 1 + 0.06 * math.sin(t * 17) + 0.04 * math.sin(t * 31)
        tx = 30 if pan < 100 else 450
        d = np.hypot(xx - tx, yy - 150) / (300 * fl)
        light = np.clip(1.25 - d, 0.35, 1.2)
        out = (out.astype(np.float32) * light[..., None]).clip(0, 255).astype(np.uint8)
        L2 = as_layer(out)
        rect(L2, tx - 2, 150, tx + 2, 176, "wood")
        for k in range(8):
            fx = tx + math.sin(t * 9 + k) * 2
            put(L2, fx, 148 - k, "fire_hi" if k < 4 else "fire")
            put(L2, fx + 1, 148 - k, "fire")
        return L2.a

    def ui(self, ov, t, portrait):
        top = 34 if not portrait else 104
        cx = ov.width / 2
        if t < self.cue(1):
            if t > 0.3:
                text(ov, cx, top + 20, "SLAVES?", "red", 4, "mm")
            ts = t - (self.cue(0) + 0.5 * self.lens[0])
            if ts > 0:
                stamp(ov, cx, ov.height * 0.5, "MYTH", ts, "red", 4)
            return
        if t < self.cue(2):
            tl = t - self.cue(1)
            L1 = self.lens[1]
            pop_label(ov, cx, top, "THE WORKERS' TOWN", tl - 0.3, k=2, color="accent")
            pop_label(ov, cx, top + 22, "BAKERIES", tl - 0.5 * L1, k=1)
            pop_label(ov, cx, top + 38, "CATTLE + SHEEP BONES", tl - 0.75 * L1, k=1)
            return
        if t < self.cue(3):
            tl = t - self.cue(2)
            L2 = self.lens[2]
            if portrait:
                pop_label(ov, cx, top, "SKILLED CREWS", tl - 0.3 * L2, k=1, color="accent")
                pop_label(ov, cx, top + 16, "+ FARMERS ON ROTATION", tl - 0.55 * L2, k=1)
                pop_label(ov, cx, top + 32, "A KIND OF LABOUR TAX", tl - 0.8 * L2, k=1, color="accent")
            else:
                pop_label(ov, 330, 180, "SKILLED CREWS", tl - 0.3 * L2, k=1, color="accent")
                pop_label(ov, 110, 150, "FARMERS ON ROTATION", tl - 0.55 * L2, k=1)
                pop_label(ov, cx, top, "A KIND OF LABOUR TAX", tl - 0.8 * L2, k=2, color="accent")
            return
        a, b = self.wall_times()
        y = ov.height * (0.62 if not portrait else 0.6)
        if t > a + 1.2 and t < b - 0.6:
            pop_label(ov, cx, y, '"FRIENDS OF KHUFU"', t - a - 1.2, k=2, color="accent")
        if t > b + 1.2:
            pop_label(ov, cx, y, '"DRUNKARDS OF MENKAURE"', t - b - 1.2, k=2, color="accent")
            pop_label(ov, cx, y + 20, "FROM A LATER PYRAMID", t - b - 1.8, k=1)
        if t > self.cue(3) + 0.3:
            pop_label(ov, cx, top, "WORK-GANG GRAFFITI", t - self.cue(3) - 0.3, k=1)


# =================================================================== 8. The takeaway
@register("takeaway")
class Takeaway(Set):
    def build(self):
        rng = self.rng
        self.stage = Stage()
        bg = giza_sunset(rng)
        self.stage.add("sky", bg["sky"], 0.05)
        self.stage.add("clouds", bg["clouds"], 0.1, 1.5)
        self.stage.add("far", bg["far"], 0.22)
        self.stage.add("river", bg["river"], 0.4)
        mid, self.pyr, self.ramp = building_site(rng)
        self.stage.add("mid", mid, 0.65)
        fg = Layer(W + 160)
        sand(fg, 223, H, [(223, "sand1"), (236, "sand2"), (270, "sand3")], rng, 900)
        self.stage.add("fg", fg, 1.0)
        self.hv = Heave()
        L1 = self.lens[1] if len(self.lens) > 1 else 6
        self.t_panels = [self.word_time(1, w) for w in ("copper", "wet", "boats", "ramps")]
        self.t_final = self.word_time(1, "one") - 0.1
        # final shot: sunset, a cased pyramid, the capstone goes on
        fin = giza_sunset(rng)
        self.fin = Stage()
        for k, f in (("sky", 0.0), ("clouds", 0.0), ("far", 0.0), ("river", 0.0)):
            self.fin.add(k, fin[k], f)
        land = Layer(W + 160)
        sand(land, 196, H, [(196, "sand0"), (230, "sand1"), (H, "sand2")], rng, 1200)
        self.fin.add("land", land, 0.0)
        self.shots = [Shot(0.0, self.draw_ufo, None, lambda t: 300.0),
                      Shot(self.cue(1), self.draw_panels, None, self.panel_focus),
                      Shot(self.t_final, self.draw_final, self.cam_final, lambda t: 240.0)]

    # ----- the alien myth, quickly dismissed
    def draw_ufo(self, t):
        L0 = self.stage.compose(t, 0, dyn={"mid": lambda L, t: site_life(L, t, self.pyr, self.ramp, self.hv)})
        L = as_layer(L0)
        L0_ = self.lens[0]
        t_no = self.cue(0) + 0.72 * L0_
        ux = 480 - 180 * ease_out(t / 1.0)
        uy = 50 + 10 * ease_out(t / 1.0) + math.sin(t * 4) * 2
        if t > t_no + 0.3:
            k = (t - t_no - 0.3) / 0.5
            ux += 400 * k * k
            uy -= 200 * k * k
        bx, by = 296, 236
        lift = 0.0
        if 1.0 < t < t_no:
            lift = 70 * ease((t - 1.0) / (t_no - 1.0))
        elif t >= t_no:
            fall = (t - t_no) / 0.3
            lift = max(0.0, 70 * ease((t_no - 1.0) / max(0.1, t_no - 1.0)) * (1 - fall * fall))
        beam = 1.0 if 1.0 < t < t_no else 0.0
        ufo(L, ux, uy, t, beam, (bx + 10, by))
        block(L, bx, by - 14 - lift, bx + 20, by - lift, 1, None)
        if t >= t_no and lift <= 0:
            puff(L, bx, by - 1, t - t_no - 0.3, 0.6, 6, 8, -10)
            puff(L, bx + 20, by - 1, t - t_no - 0.3, 0.6, 6, 8, 10)
        return L.a

    # ----- four reasons, four little panels
    PANELS = [(14, 22), (246, 22), (14, 134), (246, 134)]
    PW_, PH_ = 220, 104

    def panel_focus(self, t):
        i = sum(1 for x in self.t_panels if t >= x) - 1
        x, y = self.PANELS[max(0, i)]
        return x + self.PW_ / 2

    def mini(self, i, t):
        P = Layer(self.PW_, self.PH_)
        step = int(t * ANIM)
        if i == 0:
            gradient(P, 0, self.PH_, [(0, "rock1"), (self.PH_, "rock3")])
            for y in range(4, self.PH_, 6):
                darken(P, 0, y, P.w, y + 1, 0.9, 0.5)
            rect(P, 120, 40, 124, 88, "rock4")
            hit = (step // 2) % 2
            blit(P, scale2(MASON[hit]), 86, 40)
            if hit:
                sparks(P, 118, 62, 0.05 + (step % 3) * 0.05)
            ltext(P, P.w / 2, self.PH_ - 8, "COPPER TOOLS", "accent", 1, "mm")
        elif i == 1:
            gradient(P, 0, 60, [(0, "sky4"), (60, "sky6")])
            sand(P, 60, self.PH_, [(60, "sand0"), (self.PH_, "sand2")], np.random.default_rng(1), 200)
            hv = Heave()
            sx = 10 + hv.progress(t) % 60
            big_block(P, sx, 50, 34, 22)
            sledge(P, sx, 76, 34)
            blit(P, POUR_TIP, sx + 20, 30)
            blit(P, JAR_TIP, sx + 29, 36)
            water_stream(P, t, lambda te: (10 + hv.progress(te) % 60 + 33, 36), lambda te: True, 76)
            for y in range(76, 80):
                darken(P, sx + 30, y, sx + 50, y + 1, 0.75, 0.8)
            ltext(P, P.w / 2, self.PH_ - 8, "WET SAND", "accent", 1, "mm")
        elif i == 2:
            gradient(P, 0, 50, [(0, "day1"), (50, "day4")])
            rect(P, 0, 46, P.w, 50, "field")
            W_ = water_layer(np.random.default_rng(2), P.w, 50, self.PH_)
            ripples(W_, t, 50, self.PH_)
            paste(P.a, W_, 0, 0)
            P.m[:] = True
            cargo_boat(P, 20 + (t * 10) % 120, 80, 100, t, "lime", rowers=3)
            ltext(P, P.w / 2, self.PH_ - 8, "BOATS", "accent", 1, "mm")
        else:
            gradient(P, 0, self.PH_, [(0, "day2"), (self.PH_, "day4")])
            for x in range(0, P.w):
                ty = 96 - x * 0.35
                for y in range(int(ty), self.PH_):
                    put(P, x, y, "brick_lo" if y % 3 == 0 or x % 7 == 0 else "brick")
                put(P, x, ty, "brick_hi")
            hv = Heave(1.25, 6)
            x = 20 + hv.progress(t) % 120
            y = 96 - x * 0.35
            rect(P, x, y - 10, x + 14, y - 1, "lime1")
            rect(P, x, y - 10, x + 14, y - 9, "lime0")
            for j in range(3):
                wx = x + 20 + j * 8
                blit(P, SMALL[(step // 2 + j) % 2], wx, 96 - wx * 0.35 - 9)
            ltext(P, P.w / 2, 14, "RAMPS", "accent", 1, "mm")
        frame_rect(P, 0, 0, P.w, P.h, "accent")
        frame_rect(P, 1, 1, P.w - 1, P.h - 1, "cap")
        return P

    def draw_panels(self, t):
        L = Layer()
        gradient(L, 0, H, [(0, "ui"), (H, "cap")])
        for i, ((x, y), t0) in enumerate(zip(self.PANELS, self.t_panels)):
            u = (t - t0) / 0.25
            if u <= 0:
                continue
            P = self.mini(i, t)
            s = ease_back(u)
            dy = int(round((1 - s) * 20))
            darken(L, x + 3, y + 3 + dy, x + self.PW_ + 3, y + self.PH_ + 3 + dy, 0.5)
            paste(L.a, P, -x, -(y + dy))
        return L.a

    # ----- one block at a time
    def cam_final(self, t):
        u = ease((t - self.t_final) / max(1.0, self.dur - self.t_final - 0.5))
        return lerp_box(zoom_box(240, 110, 2.2), full_box(), u)

    def draw_final(self, t):
        out = self.fin.compose(t, 0)
        L = as_layer(out)
        casing(L, 240, 236, 100, 150, None, "warm_lit", "warm_sh", "warm_edge", "warm_hi")
        darken(L, 60, 236, 220, 242, 0.75, 0.7)
        tl = t - self.t_final
        cap_y = 100 - 22 * (1 - ease_out(tl / 1.2))
        poly(L, [(240, cap_y - 1), (231, cap_y + 9), (249, cap_y + 9)], "accent")
        poly(L, [(240, cap_y - 1), (231, cap_y + 9), (240, cap_y + 9)], "accent_dk")
        step = int(t * ANIM)
        for k, x in enumerate((222, 252)):
            blit(L, SMALL[(step // 3 + k) % 2], x, 103, flip=k == 1)
        if tl > 1.2:
            g = (tl - 1.2) % 2.0
            if g < 0.6:
                r = 4 + g * 20
                for a in range(0, 360, 45):
                    rr = r if a % 90 == 0 else r * 0.6
                    put(L, 240 + rr * math.cos(math.radians(a)), 98 + rr * math.sin(math.radians(a)), "white")
        palm(L, 24, 272, 80, 5, t)
        palm(L, 460, 274, 86, -6, t, 1.5)
        return L.a

    def ui(self, ov, t, portrait):
        top = 34 if not portrait else 104
        cx = ov.width / 2
        if t < self.cue(1):
            if t > 1.0:
                pop_label(ov, cx, top, "MAGIC? ALIENS?", t - 1.0, k=2, color="white")
            t_no = self.cue(0) + 0.72 * self.lens[0]
            stamp(ov, cx, ov.height * 0.48, "NOPE", t - t_no, "red", 4)
        elif t < self.t_final:
            tl = t - self.cue(1)
            if tl < (self.t_panels[0] - self.cue(1)):
                text(ov, cx, ov.height * 0.45, "ORGANISED, WELL-FED TEAMS", "accent", 2, "mm")
        else:
            tl = t - self.t_final
            if tl > 1.0:
                text(ov, cx, top + 6, "ONE BLOCK AT A TIME", "accent", 2, "mm")
