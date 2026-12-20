"""Whitechapel, 1888, in the flat vector look: the streets, the lodging houses, the letters, the police and the
suspects. Drawn by hand in code. House rule: no blood, no bodies, no re-enactment of the killings."""
from __future__ import annotations

import math
import random

from .svg import Doc, H, W, clamp01, ease, esc, mix, shade, smooth, wave
from .victorian import constable, man, woman
from .animals import dog

STREET = 800           # top of the pavement in the street view
NIGHT_SKY = [(0, "#0b1020", 1), (0.55, "#1c2238", 1), (1, "#3a3a52", 1)]
DAWN_SKY = [(0, "#4a5878", 1), (0.6, "#a59aa8", 1), (1, "#e2c0a8", 1)]
GLOW = "#ffcf7a"


# ---------------------------------------------------------------- helpers
def bricks(d: Doc, col="#6a3a2e", line="#4a2820", w=44, h=18):
    """A brick-bond pattern fill (one per document and colour)."""
    key = f"_bricks_{col}"
    if not hasattr(d, key):
        i = d.nid("brk")
        d.defs.append(f'<pattern id="{i}" width="{w}" height="{h * 2}" patternUnits="userSpaceOnUse">'
                      f'<rect width="{w}" height="{h * 2}" fill="{col}"/>'
                      f'<path d="M0,{h} L{w},{h} M0,{h * 2} L{w},{h * 2} M{w / 2},0 L{w / 2},{h} M0,{h} L0,{h * 2} M{w},{h} L{w},{h * 2}" '
                      f'stroke="{line}" stroke-width="2" opacity="0.55"/></pattern>')
        setattr(d, key, f"url(#{i})")
    return getattr(d, key)


def hand(d: Doc, x, y, s, size, fill, anchor="start", extra=""):
    """Victorian handwriting: a serif italic, slightly roughened."""
    d.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="FreeSerif, DejaVu Serif, serif" font-style="italic" '
          f'font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{esc(s)}</text>')


def serif(d: Doc, x, y, s, size, fill, anchor="middle", weight=700, extra=""):
    d.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="DejaVu Serif, FreeSerif, serif" font-weight="{weight}" '
          f'font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{esc(s)}</text>')


def fog(d: Doc, t, amount=0.5, y0=520, y1=1000, col="#9aa2b4", n=9, seed=3, speed=14.0):
    """Banks of fog drifting in from the right (off the river)."""
    if amount <= 0:
        return
    R = random.Random(seed)
    with d.g("", clamp01(amount)):
        for i in range(n):
            w = R.uniform(500, 900)
            y = R.uniform(y0, y1)
            x = (R.uniform(0, W + w) - t * speed * R.uniform(0.6, 1.4)) % (W + w * 2) - w
            d.ellipse(x, y, w, R.uniform(50, 110), col, f'opacity="{R.uniform(0.25, 0.5):.2f}" filter="url(#blur40)"')


def gas_lamp(d: Doc, x, y, s=1.0, lit=1.0, t=0.0):
    """A cast-iron gas lamp; y is the foot of the post."""
    if lit > 0:
        fl = 1 + 0.03 * math.sin(t * 9 + x)
        d.circle(x, y - 250 * s, 170 * s * fl, d.rad([(0, GLOW, 0.42 * lit), (0.35, GLOW, 0.14 * lit), (1, GLOW, 0)]))
        d.ellipse(x, y + 4, 150 * s, 26 * s, d.rad([(0, GLOW, 0.35 * lit), (1, GLOW, 0)]))
    d.rect(x - 4 * s, y - 230 * s, 8 * s, 230 * s, "#1a1c22")
    d.rect(x - 9 * s, y - 24 * s, 18 * s, 24 * s, "#1a1c22")
    d.rect(x - 7 * s, y - 120 * s, 14 * s, 6 * s, "#1a1c22")
    d.poly([(x - 18 * s, y - 232 * s), (x + 18 * s, y - 232 * s), (x + 13 * s, y - 280 * s), (x - 13 * s, y - 280 * s)],
           mix("#2a2a2e", GLOW, 0.75 * lit))
    d.poly([(x - 22 * s, y - 280 * s), (x + 22 * s, y - 280 * s), (x, y - 298 * s)], "#1a1c22")
    d.rect(x - 22 * s, y - 234 * s, 44 * s, 5 * s, "#1a1c22")
    d.line(x - 26 * s, y - 214 * s, x + 26 * s, y - 214 * s, "#1a1c22", 4 * s)


def window(d: Doc, x, y, w=46, h=70, lit=False, night=1.0, curtain=None, R=None):
    d.rect(x - 4, y - 4, w + 8, h + 10, "#d8cfbe" if night < 0.5 else mix("#d8cfbe", "#3a3a48", night * 0.8))
    if lit:
        glass = mix("#f4d08a", "#9aa4b0", 1 - night)
        d.rect(x, y, w, h, glass)
        if night > 0.3:
            d.rect(x - 30, y - 30, w + 60, h + 60, d.rad([(0, GLOW, 0.25 * night), (1, GLOW, 0)]))
        if curtain:
            d.poly([(x, y), (x + w * 0.32, y), (x + w * 0.18, y + h)], curtain, 'opacity="0.85"')
            d.poly([(x + w, y), (x + w * 0.68, y), (x + w * 0.82, y + h)], curtain, 'opacity="0.85"')
    else:
        d.rect(x, y, w, h, mix("#7a8aa0", "#1a2030", night))
        d.poly([(x + w * 0.2, y + h), (x + w * 0.7, y), (x + w, y), (x + w, y + h * 0.2), (x + w * 0.45, y + h)], "#fff",
               f'opacity="{0.06 + 0.06 * (1 - night):.2f}"')
    d.line(x, y + h / 2, x + w, y + h / 2, "#2a2a30", 3)
    d.line(x + w / 2, y, x + w / 2, y + h, "#2a2a30", 2)
    d.rect(x - 6, y + h + 4, w + 12, 6, "#bfb6a6" if night < 0.5 else "#4a4a52")


def terrace(d: Doc, x, w, top, base, *, night=1.0, seed=0, sign=None, shop=False, door=True, brick="#6a3a2e",
            lit_p=0.4, t=0.0, smoke=True):
    """One brick house front from x to x+w, roof line at `top`, ground at `base`."""
    R = random.Random(seed)
    b = brick if night < 0.5 else mix(brick, "#22202c", 0.45 * night)
    d.rect(x, top, w, base - top, bricks(d, b, mix(b, "#000000", 0.35)))
    d.rect(x, top - 14, w, 16, mix("#3a3a44", "#1a1a22", night))               # parapet
    # chimney stack with pots and a curl of smoke
    cx = x + R.uniform(0.15, 0.7) * w
    d.rect(cx, top - 70, 52, 58, bricks(d, b, mix(b, "#000000", 0.35)))
    d.rect(cx - 4, top - 74, 60, 8, mix("#4a4a50", "#22222a", night))
    for k in range(3):
        d.rect(cx + 6 + k * 16, top - 92, 10, 18, mix("#b0704a", "#3a2a2a", night * 0.6))
    if smoke:
        for k in range(5):
            u = ((t * 0.15 + k / 5 + seed * 0.37) % 1.0)
            d.circle(cx + 20 + u * 90 + 10 * math.sin(u * 6 + seed), top - 100 - u * 170, 14 + u * 30,
                     mix("#5a5a68", "#2a2a36", night), f'opacity="{0.35 * (1 - u):.2f}" filter="url(#blur8)"')
    floors = max(1, int((base - top - 170) // 120))
    cols = max(1, int((w - 30) // 90))
    sx = (w - cols * 46) / (cols + 1)
    for f in range(floors):
        y = top + 40 + f * 120
        for c in range(cols):
            wx = x + sx + c * (46 + sx)
            window(d, wx, y, lit=R.random() < lit_p and night > 0.2, night=night,
                   curtain=R.choice(["#7a3a3a", "#3a5a4a", "#6a5a3a", None]))
    gy = base - 150
    if shop:
        d.rect(x + 12, gy, w - 24, 150, mix("#2e3a34", "#14181c", night))
        d.rect(x + 26, gy + 34, w - 120, 96, mix("#f2d394", "#8a96a0", 1 - night) if night > 0.3 else "#8a96a0")
        d.rect(x + w - 82, gy + 34, 48, 116, mix("#4a3424", "#1e1814", night))
        d.rect(x + 12, gy - 6, w - 24, 34, mix("#1e2a24", "#0e1410", night))
    elif door:
        dx = x + w * 0.62
        d.rect(dx, gy + 20, 56, 130, mix("#3a2a22", "#16120e", night))
        d.add(f'<path d="M{dx},{gy + 20} A28,28 0 0 1 {dx + 56},{gy + 20} Z" fill="{mix("#f4d08a", "#2a3040", 1 - night * 0.8)}"/>')
        d.circle(dx + 46, gy + 90, 3, "#c9b27a")
        d.rect(dx - 8, base - 8, 72, 8, mix("#8a8478", "#3a3a40", night))
        window(d, x + w * 0.16, gy + 40, 60, 80, lit=R.random() < lit_p and night > 0.2, night=night, curtain="#6a3a3a")
    if sign:
        sw = max(len(sign) * 15 + 40, 150)
        sx_ = x + w / 2 - sw / 2
        d.rect(sx_, gy - 50, sw, 40, mix("#e8dcc0", "#8a8270", night * 0.6), 'rx="3"')
        d.rect(sx_ + 4, gy - 46, sw - 8, 32, "none", f'stroke="{mix("#3a2a22", "#1a1210", night)}" stroke-width="2"')
        d.text(x + w / 2, gy - 22, sign, 20, mix("#3a2a22", "#1a1210", night), 800, "middle", 'letter-spacing="2"')


def cobbles(d: Doc, y0, y1, night=1.0, seed=4, wet=True):
    d.rect(0, y0, W, y1 - y0, mix("#5a5650", "#1c1c22", night))
    R = random.Random(seed)
    y = y0 + 8
    row = 0
    while y < y1:
        h = 10 + (y - y0) * 0.05
        x = -R.uniform(0, 40) - (row % 2) * 20
        while x < W:
            w = h * R.uniform(2.2, 2.8)
            d.ellipse(x + w / 2, y + h / 2, w / 2 - 2, h / 2 - 1.5, mix("#6e6a62", "#2a2a32", night),
                      f'opacity="{R.uniform(0.6, 1):.2f}"')
            x += w
        y += h + 2
        row += 1
    if wet:
        d.rect(0, y0, W, y1 - y0, d.lin([(0, "#8a96b0", 0.0), (1, "#8a96b0", 0.10 * night)]))


def sky(d: Doc, t, night=1.0, moon=True, stars=True):
    d.rect(0, 0, W, H, d.lin([(o, mix(c2, c1, night), 1) for (o, c1, _), (_, c2, _) in zip(NIGHT_SKY, DAWN_SKY)]))
    if stars and night > 0.4:
        R = random.Random(9)
        for i in range(70):
            d.circle(R.uniform(0, W), R.uniform(0, 420), R.uniform(0.8, 2.0), "#e8ecf4",
                     f'opacity="{(night - 0.4) * R.uniform(0.3, 0.9) * (0.7 + 0.3 * math.sin(t * 2 + i)):.2f}"')
    if moon and night > 0.2:
        a = clamp01((night - 0.2) / 0.5)
        d.circle(1250, 200, 150, d.rad([(0, "#e8e4d8", 0.25 * a), (1, "#e8e4d8", 0)]))
        d.circle(1250, 200, 40, "#ece6d6", f'opacity="{a:.2f}"')
        d.circle(1236, 190, 7, "#d6d0c0", f'opacity="{a:.2f}"')
        d.circle(1262, 212, 5, "#d6d0c0", f'opacity="{a:.2f}"')


def church(d: Doc, x, base, s=1.0, night=1.0):
    """Christ Church, Spitalfields: a tall stone spire over the roofs."""
    c = mix("#c8c2b4", "#3a3e50", night * 0.85)
    cd = shade(c, 0.8)
    d.rect(x - 70 * s, base - 300 * s, 140 * s, 300 * s, c)
    d.rect(x - 50 * s, base - 420 * s, 100 * s, 130 * s, c)
    d.rect(x - 36 * s, base - 500 * s, 72 * s, 84 * s, c)
    d.poly([(x - 30 * s, base - 500 * s), (x + 30 * s, base - 500 * s), (x, base - 760 * s)], c)
    d.poly([(x, base - 500 * s), (x + 30 * s, base - 500 * s), (x, base - 760 * s)], cd)
    d.rect(x - 2 * s, base - 800 * s, 4 * s, 44 * s, c)
    d.add(f'<path d="M{x - 22 * s},{base - 380 * s} A22,22 0 0 1 {x + 22 * s},{base - 380 * s} L{x + 22 * s},{base - 330 * s} '
          f'L{x - 22 * s},{base - 330 * s} Z" fill="{mix("#1a1e2a", "#0a0c12", night)}"/>')
    d.circle(x, base - 450 * s, 18 * s, mix("#e8e0c8", "#c8b890", night * 0.4))
    d.line(x, base - 450 * s, x, base - 462 * s, "#2a2a30", 2 * s)
    d.line(x, base - 450 * s, x + 9 * s, base - 450 * s, "#2a2a30", 2 * s)


def far_roofs(d: Doc, y, night=1.0, seed=2, col=None):
    R = random.Random(seed)
    c = col or mix("#7a7480", "#1c1e2c", night)
    pts = [(0, H)]
    x = 0
    while x < W + 60:
        h = R.uniform(40, 120)
        w = R.uniform(60, 160)
        pts += [(x, y - h), (x + w, y - h)]
        if R.random() < 0.6:
            cx = x + R.uniform(10, w - 30)
            pts[-1:-1] = []
            d.rect(cx, y - h - 30, 18, 32, c)
        x += w
    pts.append((W, H))
    d.poly(pts, c)


# ---------------------------------------------------------------- walkers
def walkers(d: Doc, t, people, y=STREET + 120, s=1.0):
    """people: list of (kind, k, x0, speed, face). Positions wrap so the street never empties."""
    for kind, k, x0, sp, face in sorted(people, key=lambda p: p[1] % 3):
        x = (x0 + sp * face * t * 60) % (W + 300) - 150
        ph = math.sin(t * 6 * abs(sp) + k)
        yy = y + (k % 3) * 14
        if kind == "w":
            d.add(woman(x, yy, s * 1.55, face, ph, k))
        elif kind == "m":
            d.add(man(x, yy, s * 1.55, face, ph, k))
        elif kind == "c":
            d.add(constable(x, yy, s * 1.6, face, ph, k=k))
        elif kind == "d":
            d.add(dog(x, yy, s * 0.9, face, ph))


CROWD = [("w", 0, 200, 0.9, 1), ("m", 1, 760, 1.0, -1), ("w", 2, 1300, 0.8, 1), ("m", 3, 1700, 1.1, -1),
         ("w", 4, 520, 0.7, -1), ("m", 0, 1050, 0.95, 1)]


# ---------------------------------------------------------------- the street at night
def street(d: Doc, t, *, night=1.0, fog_amt=0.5, people=CROWD, lamps=1.0, church_on=True, signs=True,
           leaves=0.0, cops=0, dogs=0, empty=False, silhouette=0.0, crowd_scale=1.0):
    sky(d, t, night)
    if church_on:
        far_roofs(d, 560, night, 5)
        church(d, 1240, 600, 1.0, night)
    far_roofs(d, 600, night, 2, mix("#5a5462", "#141624", night))
    houses = [(-20, 290, 250, "#6a3a2e"), (270, 260, 220, "#5e4032"), (530, 300, 270, "#704436"),
              (830, 240, 230, "#5a3a30"), (1060, 300, 250, "#6e4636"), (1360, 250, 230, "#62382c"),
              (1590, 280, 260, "#6a4032"), (1870, 240, 100, "#5e3a2e")]
    sign_for = {1: "LODGINGS  4d", 3: "COFFEE ROOMS", 5: "GOOD BEDS"} if signs else {}
    for i, (x, w, top, b) in enumerate(houses):
        terrace(d, x, w, top, STREET, night=night, seed=i, brick=b, sign=sign_for.get(i), shop=i in (3,), t=t,
                lit_p=0.35)
    # pavement and kerb
    d.rect(0, STREET, W, 40, mix("#8a8478", "#30303a", night))
    d.rect(0, STREET + 40, W, 10, mix("#6a665e", "#22222a", night))
    cobbles(d, STREET + 50, H, night)
    for x in (300, 980, 1660):
        gas_lamp(d, x, STREET + 30, 1.0, lamps, t)
    if silhouette > 0:            # a man seen only as a shape in the fog: no face, no weapon
        with d.g("", silhouette):
            d.add(man(1450, STREET + 40, 1.7, -1, 0.0, 1, coat="#0c0c10", legs="#0c0c10", shirt="#0c0c10",
                      hat_col="#0a0a0c", skin="#0c0c10", hair="#0c0c10", shoes="#0c0c10", coat_len=-40))
    fog(d, t, fog_amt * 0.6, 560, 820, seed=3)
    if not empty:
        ppl = list(people)
        ppl += [("c", 7 + k, 400 + 700 * k, 0.6, (-1) ** k) for k in range(cops)]
        ppl += [("d", 9 + k, 600 + 500 * k, 1.2, 1) for k in range(dogs)]
        walkers(d, t, ppl, s=crowd_scale)
    if leaves > 0:
        R = random.Random(21)
        for i in range(28):
            x0, p, sp = R.uniform(0, W), R.random(), R.uniform(0.6, 1.4)
            y = -40 - p * 700 + (t * 70 * sp) % (H + 800)
            x = x0 + 40 * math.sin(t * sp + p * 9)
            if -40 < y < H + 40:
                c = R.choice(["#b8642a", "#8a3a22", "#c99030", "#7a5a2a"])
                d.add(f'<path d="M0,-12 C9,-7 10,5 0,12 C-10,5 -9,-7 0,-12 Z" fill="{mix(c, "#1a1a22", night * 0.4)}" '
                      f'transform="translate({x:.0f},{y:.0f}) rotate({(t * 80 * sp + p * 360) % 360:.0f})" opacity="{leaves:.2f}"/>')
    fog(d, t, fog_amt, 760, 1080, seed=7, speed=20)


# ---------------------------------------------------------------- London: the City and the East End
def london(d: Doc, t, *, glow_city=1.0, gloom_east=1.0, split=0.0):
    """A panorama from the river: the rich City (St Paul's) on the left, the crowded East End on the right."""
    d.rect(0, 0, W, H, d.lin([(0, "#7a8fb0", 1), (0.6, "#c9c4c0", 1), (1, "#e6d2b8", 1)]))
    # smog over the east
    d.rect(900, 0, W - 900, 760, d.lin([(0, "#3a3640", 0), (1, "#3a3640", 0.55 * gloom_east)], 0, 0, 1, 0))
    # far hills
    d.add(f'<path d="{smooth([(0, 640), (300, 610), (700, 630), (1100, 600), (1500, 625), (1920, 610), (1920, 700), (0, 700)])}" fill="#9aa0b0"/>')
    # the City: stone buildings, church spires and St Paul's dome
    R = random.Random(3)
    x = 0
    while x < 900:
        w, h = R.uniform(60, 120), R.uniform(80, 180)
        c = R.choice(["#e4dccb", "#d8cfbc", "#cfc6b2", "#e8e0d0"])
        d.rect(x, 720 - h, w, h, c)
        for wy in range(int(720 - h + 20), 700, 34):
            for wx in range(int(x + 10), int(x + w - 14), 22):
                d.rect(wx, wy, 10, 16, "#8a8e9a", 'opacity="0.7"')
        x += w + 2
    for sx in (120, 700, 820):
        d.poly([(sx - 14, 580), (sx + 14, 580), (sx, 470)], "#d8d0c0")
        d.rect(sx - 18, 580, 36, 140, "#d8d0c0")
    cx = 420                                                        # St Paul's
    d.rect(cx - 150, 520, 300, 200, "#e8e2d4")
    d.rect(cx - 100, 440, 200, 90, "#e2dccc")
    d.add(f'<path d="M{cx - 92},440 C{cx - 92},330 {cx + 92},330 {cx + 92},440 Z" fill="#d6d2c8"/>')
    d.add(f'<path d="M{cx},335 C{cx + 40},340 {cx + 80},380 {cx + 92},440 L{cx + 40},440 Z" fill="#c2beb4"/>')
    d.rect(cx - 14, 300, 28, 40, "#e2dccc")
    d.poly([(cx - 8, 300), (cx + 8, 300), (cx, 270)], "#d8b860")
    for k in range(-2, 3):
        d.rect(cx + k * 50 - 6, 560, 12, 160, "#f2ece0")
    for k in (-1, 1):
        d.rect(cx + k * 190 - 26, 470, 52, 250, "#e8e2d4")
        d.poly([(cx + k * 190 - 26, 470), (cx + k * 190 + 26, 470), (cx + k * 190, 420)], "#d6d2c8")
    if glow_city > 0:
        d.rect(0, 280, 900, 460, d.lin([(0, "#fff2c8", 0), (1, "#fff2c8", 0.25 * glow_city)]))
    # the East End: low, crowded, smoky roofs
    R = random.Random(8)
    x = 900
    while x < W:
        w, h = R.uniform(40, 80), R.uniform(60, 130)
        c = R.choice(["#5a3a32", "#4a3430", "#62443a", "#3e302e"])
        d.rect(x, 720 - h, w, h, c)
        d.poly([(x - 4, 720 - h), (x + w + 4, 720 - h), (x + w / 2, 720 - h - R.uniform(14, 30))], shade(c, 0.7))
        if R.random() < 0.7:
            d.rect(x + w * 0.6, 720 - h - 40, 12, 40, shade(c, 0.8))
            for k in range(4):
                u = (t * 0.12 + k / 4 + x * 0.01) % 1
                d.circle(x + w * 0.6 + 6 + u * 60, 720 - h - 50 - u * 120, 10 + u * 22, "#3a3640",
                         f'opacity="{0.35 * (1 - u):.2f}" filter="url(#blur8)"')
        for wy in range(int(720 - h + 18), 700, 30):
            d.rect(x + 8, wy, 8, 12, "#2a2228")
        x += w
    church(d, 1460, 720, 0.38, 0.4)
    # river
    d.rect(0, 720, W, 360, d.lin([(0, "#6a7488", 1), (1, "#3a4252", 1)]))
    for i in range(40):
        R2 = random.Random(i)
        y = R2.uniform(740, 1060)
        x = (R2.uniform(0, W) + t * 18) % (W + 200) - 100
        d.line(x, y, x + R2.uniform(40, 140), y, "#c8d0dc", 2, 'opacity="0.35"')
    for bx in (300, 1200):                                          # Thames barges
        x = (bx + t * 10) % (W + 300) - 150
        d.poly([(x - 80, 820), (x + 90, 820), (x + 70, 846), (x - 70, 846)], "#3a2a22")
        d.poly([(x - 10, 818), (x + 10, 818), (x + 4, 720), (x - 2, 720)], "#2a2020")
        d.poly([(x + 6, 726), (x + 70, 800), (x + 6, 800)], "#8a4a2a")
    if split > 0:
        d.line(900, 240, 900, 240 + 500 * ease(split), "#ffffff", 4, 'stroke-dasharray="14 10" opacity="0.8"')


# ---------------------------------------------------------------- a common lodging house
def lodging(d: Doc, t, *, beds=1.0, coins=0.0, door_open=0.0, night=1.0):
    """Inside a doss house: rows of narrow beds under a low ceiling, a candle, a deputy taking pennies."""
    d.rect(0, 0, W, H, "#3a3028")
    d.rect(0, 0, W, 760, bricks(d, "#5a4a3c", "#3a2e26", 52, 20))
    d.rect(0, 0, W, 760, d.lin([(0, "#000000", 0.5), (1, "#000000", 0.1)]))
    d.rect(0, 0, W, 70, "#2a221c")
    for x in range(-40, W, 260):                                    # ceiling beams
        d.rect(x, 0, 36, 90, "#221a14")
    d.rect(0, 760, W, 320, d.lin([(0, "#5a4a3a", 1), (1, "#3a2e24", 1)]))
    for y in range(780, H, 46):
        d.line(0, y, W, y, "#2a2018", 2, 'opacity="0.5"')
    # candle light
    d.circle(1500, 640, 520, d.rad([(0, GLOW, 0.32), (0.5, GLOW, 0.1), (1, GLOW, 0)]))
    # rows of beds, each a narrow box with a sleeper's shape under a grey blanket
    R = random.Random(4)
    n = 0
    for row, (y, s, x0, gap) in enumerate(((640, 1.0, 120, 250), (790, 1.25, 60, 300), (980, 1.55, -20, 370))):
        for k in range(6 if row < 2 else 4):
            x = x0 + k * gap
            if x > 1300:
                continue
            n += 1
            show = clamp01(beds * 14 - (n - 1))
            if show <= 0:
                continue
            with d.g(f"translate({x:.0f},{y:.0f}) scale({s:.2f})", show):
                d.rect(-100, -40, 200, 46, "#6a5038")
                d.rect(-100, 6, 200, 14, "#4a3626")
                d.rect(-100, -56, 18, 66, "#4a3626")
                d.rect(-94, -50, 44, 22, "#d8d0c0", 'rx="8"')
                if R.random() < 0.85:
                    d.circle(-70, -52, 13, R.choice(["#e8b48e", "#c98e68", "#d9a07a"]))
                    d.add(f'<path d="M-84,-60 C-84,-70 -56,-70 -56,-60 Z" fill="{R.choice(["#3a2a20", "#5a3a26", "#7a5a3a"])}"/>')
                    d.add(f'<path d="M-62,-44 C-30,-62 40,-58 96,-44 L96,-30 L-62,-30 Z" fill="{R.choice(["#7a7e86", "#6a6458", "#5a6470"])}"/>')
                else:
                    d.rect(-62, -44, 158, 14, "#7a7e86")
                d.line(-100, -44, 100, -44, "#2a1c14", 2, 'opacity="0.4"')
    # a painted board on the wall
    d.rect(560, 170, 520, 120, "#e8dcc0", 'rx="4"')
    d.rect(572, 182, 496, 96, "none", 'stroke="#3a2a22" stroke-width="3"')
    serif(d, 820, 228, "BEDS", 40, "#3a2a22")
    serif(d, 820, 266, "4d  A  NIGHT", 30, "#8a2a1e")
    # the deputy at a little table by the door, with a candle and a dish of pennies
    d.rect(1640, 400, 220, 470, "#1a120e")
    d.rect(1650, 410, 200, 460, mix("#2a2a3a", "#7a8090", 1 - night) if door_open > 0 else "#2a1c14")
    d.rect(1400, 700, 230, 18, "#5a3e2a")
    d.rect(1412, 718, 16, 152, "#4a3222")
    d.rect(1602, 718, 16, 152, "#4a3222")
    d.rect(1494, 664, 14, 36, "#efe6d0")
    d.ellipse(1501, 656, 6, 11, "#ffd27a")
    d.ellipse(1570, 696, 40, 7, "#8a7a6a")
    for k in range(int(coins * 6)):
        d.circle(1554 + (k % 3) * 14, 692 - (k // 3) * 5, 8, "#b8743a", 'stroke="#7a4a20" stroke-width="1.5"')
    d.add(man(1360, 900, 2.0, 1, 0.0, 4, coat="#3a3028", hat="bowler"))
    d.rect(0, 860, W, 220, d.lin([(0, "#000000", 0), (1, "#000000", 0.35)]))


# ---------------------------------------------------------------- a narrow alley
def alley(d: Doc, t, *, fog_amt=0.0, lamp=1.0, night=1.0, walker=0.0):
    """One-point perspective down a narrow court: brick walls close in, one lamp, fog rolling in."""
    vx, vy = 980, 560
    sky(d, t, night, moon=False)
    d.rect(0, 0, W, H, "#0e1018", 'opacity="0.3"')
    # far opening
    d.rect(vx - 70, vy - 220, 140, 260, mix("#2a3048", "#5a6478", 1 - night))
    # walls
    for side in (-1, 1):
        x_out = 0 if side < 0 else W
        pts = [(x_out, -40), (vx + side * 70, vy - 220), (vx + side * 70, vy + 40), (x_out, H + 40)]
        d.poly(pts, bricks(d, "#4a2e28", "#2e1c18", 40, 16))
        d.poly(pts, d.lin([(0, "#000000", 0.0), (1, "#000000", 0.55)], 0 if side > 0 else 1, 0, 1 if side > 0 else 0, 0))
        for k in range(4):                                   # doors and windows receding
            u = 0.18 + k * 0.2
            x = x_out + (vx + side * 70 - x_out) * u
            sc = 1 - u * 0.85
            d.rect(x - (60 * sc if side > 0 else 0), vy + 40 - 250 * sc * (1 - u * 0.1) - 40 * (1 - u), 60 * sc, 200 * sc,
                   "#1a1410", 'opacity="0.9"')
    # ground: worn flagstones with a gutter down the middle
    d.poly([(0, H), (vx - 70, vy + 40), (vx + 70, vy + 40), (W, H)], mix("#4a4640", "#1a1a20", night))
    for k in range(12):
        u = (k / 12) ** 1.6
        y = vy + 40 + (H - vy - 40) * u
        half = 70 + (W / 2 - 70) * u
        d.line(vx - half, y, vx + half, y, "#000000", 2, 'opacity="0.35"')
    d.poly([(vx - 4, vy + 40), (vx + 4, vy + 40), (vx + 40, H), (vx - 40, H)], "#14161c", 'opacity="0.6"')
    # one bracket lamp on the left wall
    lx, ly = 520, 330
    if lamp > 0:
        d.circle(lx + 40, ly, 260, d.rad([(0, GLOW, 0.38 * lamp), (0.4, GLOW, 0.12 * lamp), (1, GLOW, 0)]))
    d.line(lx - 20, ly - 30, lx + 40, ly - 30, "#141414", 6)
    d.poly([(lx + 24, ly - 30), (lx + 56, ly - 30), (lx + 50, ly + 20), (lx + 30, ly + 20)], mix("#2a2a2e", GLOW, 0.8 * lamp))
    if walker > 0:
        u = walker
        sc = 0.5 + 0.9 * u
        d.add(woman(vx + 20 - 120 * u, vy + 40 + (H - vy - 40) * u * 0.55, sc, -1, math.sin(t * 5), 1))
    fog(d, t, fog_amt, 380, 1000, n=12, seed=5, speed=30)


# ---------------------------------------------------------------- autumn 1888 on a calendar
MONTHS = [("AUGUST", 31, 2), ("SEPTEMBER", 30, 5), ("OCTOBER", 31, 0), ("NOVEMBER", 30, 3)]   # first weekday, Mon=0
DATES = [(0, 31), (1, 8), (1, 30), (1, 30), (3, 9)]      # the five dates (two on 30 September)


def _cell(m, day):
    name, n, first = MONTHS[m]
    i = first + day - 1
    x0 = 90 + m * 450
    return x0 + 40 + (i % 7) * 50, 420 + (i // 7) * 54


def calendar(d: Doc, t, *, marks=0.0, span=0.0, after=0.0):
    """Four months of 1888. `marks` circles the five dates one by one; `span` draws the ten-week bracket;
    `after` greys out the weeks after 9 November (the killings stopped)."""
    d.rect(0, 0, W, H, d.lin([(0, "#2a2630", 1), (1, "#16141c", 1)]))
    for m, (name, n, first) in enumerate(MONTHS):
        x0 = 90 + m * 450
        d.rect(x0 + 6, 296, 400, 470, "#000000", 'opacity="0.35" filter="url(#blur8)"')
        d.rect(x0, 290, 400, 470, "#efe7d4")
        d.rect(x0, 290, 400, 70, "#7a2a22")
        serif(d, x0 + 200, 338, f"{name} 1888", 30, "#f4ecd8")
        for k, dn in enumerate("MTWTFSS"):
            d.text(x0 + 40 + k * 50, 392, dn, 18, "#8a7a6a", 700)
        for day in range(1, n + 1):
            x, y = _cell(m, day)
            d.text(x, y + 8, str(day), 24, "#3a2e26", 600)
        for r in range(2):
            d.circle(x0 + 120 + r * 160, 290, 9, "#3a3036")
    if after > 0:
        with d.g("", after):
            x, y = _cell(3, 10)
            d.rect(x - 24, y - 22, 3 * 50 - 2, 26, "#1a1820", 'opacity="0.35"')
            d.rect(90 + 3 * 450 + 16, y + 30, 368, 4 * 54 - 30, "#1a1820", 'opacity="0.35"')
    done = []
    for k, (m, day) in enumerate(DATES):
        u = clamp01(marks * 5 - k)
        if u <= 0:
            continue
        x, y = _cell(m, day)
        dup = DATES[:k].count((m, day))
        r = 24 + dup * 6
        L = 2 * math.pi * r
        d.add(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="none" stroke="#c4281c" stroke-width="{5 - dup}" '
              f'stroke-dasharray="{L:.0f}" stroke-dashoffset="{L * (1 - ease(u)):.0f}" transform="rotate(-80 {x:.0f} {y:.0f})"/>')
        done.append((x, y))
    if span > 0:
        (xa, ya), (xb, yb) = _cell(0, 31), _cell(3, 9)
        y = 830
        u = ease(span)
        xe = xa + (xb - xa) * u
        d.line(xa, y, xe, y, "#ffb347", 5, 'stroke-linecap="round"')
        d.line(xa, y - 16, xa, y + 16, "#ffb347", 5)
        if u > 0.98:
            d.line(xb, y - 16, xb, y + 16, "#ffb347", 5)
        d.text((xa + xb) / 2, y + 58, "ABOUT 10 WEEKS", 36, "#ffb347", 800, "middle", f'opacity="{clamp01(span * 2 - 1):.2f}"')


# ---------------------------------------------------------------- the five women, remembered
FIVE = [("Mary Ann", "Nichols"), ("Annie", "Chapman"), ("Elizabeth", "Stride"), ("Catherine", "Eddowes"),
        ("Mary Jane", "Kelly")]


def names(d: Doc, t, *, shown=5.0, candles=1.0, warm=1.0, highlight=-1):
    """Five name cards on a dark wall, each with a candle beneath it."""
    d.rect(0, 0, W, H, d.lin([(0, "#1c1a22", 1), (1, "#0e0c12", 1)]))
    d.rect(0, 0, W, H, bricks(d, "#241e24", "#16121a", 60, 22), 'opacity="0.6"')
    d.rect(0, 760, W, 40, "#2e2620")
    d.rect(0, 800, W, 280, "#16120e")
    for k, (first, last) in enumerate(FIVE):
        u = clamp01(shown - k)
        if u <= 0:
            continue
        x = 220 + k * 370
        lit = candles * u
        fl = 1 + 0.06 * math.sin(t * 8 + k * 2) + 0.03 * math.sin(t * 13 + k)
        d.circle(x, 600, 260 * fl, d.rad([(0, GLOW, 0.30 * lit * warm), (0.5, GLOW, 0.08 * lit * warm), (1, GLOW, 0)]))
        with d.g(f"translate(0,{14 * (1 - ease(u)):.1f})", ease(u)):
            hl = 1.0 if highlight in (-1, k) else 0.45
            with d.g("", hl):
                d.rect(x - 150, 330, 300, 190, "#000000", 'opacity="0.4" filter="url(#blur8)"')
                d.rect(x - 150, 320, 300, 190, mix("#d8ccb0", "#f2e8d2", lit))
                d.rect(x - 140, 330, 280, 170, "none", 'stroke="#8a7458" stroke-width="2"')
                serif(d, x, 400, first, 36, "#2e241c", "middle", 700)
                serif(d, x, 452, last.upper(), 40, "#2e241c", "middle", 700, 'letter-spacing="2"')
                d.line(x - 40, 474, x + 40, 474, "#8a7458", 2)
            # the candle
            d.rect(x - 14, 690, 28, 72, "#efe6d0")
            d.rect(x - 14, 690, 8, 72, "#ffffff", 'opacity="0.3"')
            d.line(x, 690, x, 678, "#2a2420", 2)
            if lit > 0:
                d.add(f'<path d="M{x},{640 - 6 * fl:.1f} C{x + 9},{660} {x + 8},{676} {x},{680} C{x - 8},{676} {x - 9},{660} {x},{640 - 6 * fl:.1f} Z" '
                      f'fill="#ffd27a" opacity="{lit:.2f}"/>')
                d.ellipse(x, 668, 4, 8, "#fff6dc", f'opacity="{lit:.2f}"')


def label_view(d: Doc, t, *, stamp=0.0, strike=0.0, book=0.0, icons=0.0):
    """How the women were remembered: an old newspaper's label, then the historian's book, then what was true."""
    d.rect(0, 0, W, H, d.lin([(0, "#3a3028", 1), (1, "#221c16", 1)]))
    # an old newspaper, slightly turned
    with d.g("translate(560,620) rotate(-4) scale(0.82)"):
        d.rect(-380, -420, 760, 860, "#000000", 'opacity="0.4" filter="url(#blur20)"')
        d.rect(-380, -430, 760, 860, "#e6dcc2")
        serif(d, 0, -360, "THE EAST END NEWS", 54, "#2a2420", "middle", 800)
        d.line(-340, -336, 340, -336, "#2a2420", 3)
        serif(d, 0, -308, "LONDON, 1888                ONE PENNY", 18, "#4a4036", "middle", 600)
        d.line(-340, -296, 340, -296, "#2a2420", 1.5)
        R = random.Random(2)
        for col in range(3):
            for row in range(26):
                x = -340 + col * 232
                y = -260 + row * 26
                d.rect(x, y, 212 * R.uniform(0.6, 1.0), 8, "#9a8e78", 'opacity="0.6"')
    if stamp > 0:
        a = ease(clamp01(stamp * 1.5))
        k = 1.4 - 0.4 * a
        with d.g(f"translate(560,620) rotate(-12) scale({0.82 * k:.2f})", a):
            d.rect(-340, -70, 680, 140, "none", 'stroke="#b8281c" stroke-width="10" rx="12"')
            d.text(0, 22, "“PROSTITUTES”", 62, "#b8281c", 900, "middle", 'letter-spacing="2"')
            if strike > 0:
                d.line(-320, 0, -320 + 640 * ease(strike), -10, "#1a1814", 16, 'stroke-linecap="round"')
    if book > 0:
        a = ease(book)
        with d.g(f"translate({1420 + 200 * (1 - a):.0f},520) rotate(5)", a):
            d.rect(-230, -330, 460, 660, "#000000", 'opacity="0.45" filter="url(#blur20)"')
            d.rect(-230, -340, 460, 660, "#2a3a4a")
            d.rect(-230, -340, 30, 660, "#1e2a36")
            d.rect(-180, -280, 380, 2, "#d8b860")
            d.text(10, -170, "THE", 60, "#f2e8d2", 800, "middle", 'letter-spacing="8"')
            d.text(10, -60, "FIVE", 150, "#f2e8d2", 900, "middle", 'letter-spacing="6"')
            d.rect(-180, 10, 380, 2, "#d8b860")
            d.text(10, 90, "the untold lives of", 28, "#c8c0b0", 500, "middle")
            d.text(10, 126, "the women", 28, "#c8c0b0", 500, "middle")
            d.text(10, 260, "HALLIE RUBENHOLD", 30, "#d8b860", 800, "middle", 'letter-spacing="3"')
    if icons > 0:
        for k, (label, kind) in enumerate((("POVERTY", "purse"), ("NOWHERE SAFE TO SLEEP", "door"))):
            u = ease(clamp01(icons * 2 - k))
            if u <= 0:
                continue
            x, y = 560 + (k * 2 - 1) * 200, 620
            with d.g(f"translate({x},{y + 20 * (1 - u):.0f})", u):
                d.rect(-180, -200, 360, 400, "#f4ecd8", 'rx="18" filter="url(#shadow)"')
                if kind == "purse":
                    d.add('<path d="M-70,10 C-80,-60 80,-60 70,10 C66,60 -66,60 -70,10 Z" fill="#7a5a3a"/>'
                          '<path d="M-40,-46 C-40,-80 40,-80 40,-46" stroke="#5a3e26" stroke-width="8" fill="none"/>')
                    d.circle(0, -10, 8, "#c9b27a")
                    d.circle(70, 74, 12, "#b8743a")
                else:
                    d.rect(-70, -110, 140, 200, "#4a3a2e")
                    d.rect(-56, -96, 112, 186, "#2a1e18")
                    d.rect(-90, 90, 180, 14, "#8a8478")
                    d.add(woman(-30, 92, 0.62, 1, 0.0, 2))
                d.text(0, 156, label, 26 if len(label) < 12 else 22, "#3a2a22", 800, "middle")


# ---------------------------------------------------------------- the 'Dear Boss' letter
def letter(d: Doc, t, *, write=0.0, sign=0.0, envelope=1.0, stamp=0.0, zoom_sig=False):
    """On the desk of a London news agency: a letter in red ink, writing itself, signed with a name."""
    d.rect(0, 0, W, H, d.lin([(0, "#5a3a26", 1), (1, "#3a2416", 1)]))
    R = random.Random(3)
    for i in range(30):                                    # wood grain
        y = R.uniform(0, H)
        d.add(f'<path d="M0,{y:.0f} C600,{y + R.uniform(-30, 30):.0f} 1300,{y + R.uniform(-30, 30):.0f} 1920,{y:.0f}" '
              f'stroke="#2a1a10" stroke-width="{R.uniform(1, 4):.1f}" fill="none" opacity="0.35"/>')
    d.circle(300, 200, 700, d.rad([(0, GLOW, 0.22), (1, GLOW, 0)]))
    if envelope > 0:
        with d.g("translate(1480,330) rotate(8)", envelope):
            d.rect(-260, -150, 520, 300, "#000000", 'opacity="0.35" filter="url(#blur8)"')
            d.rect(-260, -160, 520, 300, "#e8dcc0")
            d.poly([(-260, -160), (0, 10), (260, -160)], "#dccfb0")
            hand(d, -150, 40, "Central News Office", 38, "#2a2a3a")
            hand(d, -110, 90, "London City", 34, "#2a2a3a")
            d.rect(160, -130, 70, 84, "#b8443a")
            d.circle(150, -90, 52, "none", 'stroke="#3a3a4a" stroke-width="3" opacity="0.7"')
    # the letter
    with d.g("translate(760,560) rotate(-2)"):
        d.rect(-420, -470, 840, 960, "#000000", 'opacity="0.4" filter="url(#blur20)"')
        d.rect(-420, -480, 840, 960, "#f2ead6")
        for k in range(18):
            d.line(-380, -380 + k * 46, 380, -380 + k * 46, "#9ab0c8", 1.5, 'opacity="0.5"')
        if write > 0:
            hand(d, -360, -400, "25 Sept. 1888", 30, "#a8201a", "start", f'opacity="{clamp01(write * 8):.2f}"')
            hand(d, -360, -330, "Dear Boss,", 54, "#a8201a", "start", f'opacity="{clamp01(write * 6 - 0.2):.2f}"')
            # the rest is shown only as lines of red handwriting, never readable
            rows = 11
            for k in range(rows):
                u = clamp01(write * (rows + 2) - 1.5 - k)
                if u <= 0:
                    break
                y = -270 + k * 46
                R2 = random.Random(40 + k)
                pts = []
                x = -360
                w = 700 if k < rows - 1 else 380
                while x < -360 + w:
                    pts.append(f"{x:.0f},{y + R2.uniform(-10, 4):.0f}")
                    x += R2.uniform(10, 22)
                path = "M" + " L".join(pts)
                L = w * 2.2
                d.add(f'<path d="{path}" stroke="#a8201a" stroke-width="3.5" fill="none" stroke-linejoin="round" '
                      f'stroke-dasharray="{L:.0f}" stroke-dashoffset="{L * (1 - u):.0f}"/>')
        if sign > 0:
            cid = d.nid("sig")
            d.defs.append(f'<clipPath id="{cid}"><rect x="-360" y="260" width="{740 * ease(sign):.0f}" height="140"/></clipPath>')
            d.add(f'<g clip-path="url(#{cid})">')
            hand(d, -20, 350, "Jack the Ripper", 84, "#a8201a", "middle")
            d.add("</g>")
            d.add(f'<path d="M-300,372 C-100,392 100,382 260,368" stroke="#a8201a" stroke-width="3" fill="none" '
                  f'opacity="{clamp01(sign * 3 - 2):.2f}"/>')
    # inkwell and pen
    d.ellipse(260, 900, 80, 20, "#000000", 'opacity="0.3"')
    d.rect(200, 820, 120, 80, "#2a2a30", 'rx="12"')
    d.ellipse(260, 822, 44, 12, "#8a1a14")
    d.add('<path d="M290,800 L380,560" stroke="#3a2a22" stroke-width="8" stroke-linecap="round"/>')


def press(d: Doc, t, *, spin=0.0, copies=0.0, hoax=0.0):
    """A newspaper spins in; then copycat letters pile up; then the suspicion that a journalist wrote it."""
    d.rect(0, 0, W, H, d.lin([(0, "#2e2a30", 1), (1, "#18161c", 1)]))
    if copies > 0:
        R = random.Random(8)
        n = int(220 * copies)
        for i in range(n):
            x, y = R.uniform(-60, W + 60), R.uniform(-40, H + 40)
            a = R.uniform(-40, 40)
            fall = clamp01(copies * 220 - i) if i > n - 12 else 1.0
            with d.g(f"translate({x:.0f},{y - 60 * (1 - fall):.0f}) rotate({a:.0f})", 0.9 * fall):
                d.rect(-70, -90, 140, 180, R.choice(["#efe6d2", "#e6dcc6", "#f4ecdc", "#e2d6bc"]))
                for k in range(6):
                    d.line(-54, -60 + k * 22, 54 * R.uniform(0.4, 1), -60 + k * 22, R.choice(["#a8201a", "#2a2a3a", "#3a3a7a"]), 3)
    if spin > 0:
        u = ease(clamp01(spin))
        rot = (1 - u) * 720
        sc = 0.1 + 0.9 * u
        with d.g(f"translate({960 - 400 * ease(hoax):.0f},600) rotate({rot:.0f}) scale({(0.66 if getattr(d, 'portrait', False) else 0.9) * sc:.3f})"):
            d.rect(-480, -330, 960, 660, "#000000", 'opacity="0.45" filter="url(#blur20)"')
            d.rect(-480, -340, 960, 660, "#ebe2cc")
            serif(d, 0, -250, "THE LONDON STAR", 66, "#1e1a16", "middle", 800)
            d.line(-440, -222, 440, -222, "#1e1a16", 4)
            serif(d, 0, -196, "OCTOBER 1888                    LATE EDITION", 20, "#4a4036", "middle", 600)
            d.line(-440, -184, 440, -184, "#1e1a16", 1.5)
            serif(d, 0, -110, "THE LETTER FROM", 60, "#1e1a16", "middle", 900)
            serif(d, 0, -30, "“JACK THE RIPPER”", 76, "#9a1a12", "middle", 900)
            R = random.Random(5)
            for col in range(3):
                for row in range(9):
                    x = -440 + col * 300
                    d.rect(x, 30 + row * 30, 270 * R.uniform(0.6, 1.0), 10, "#9a8e78", 'opacity="0.6"')
    if hoax > 0:
        u = ease(hoax)
        d.rect(0, 0, W, H, "#0c0a10", f'opacity="{0.55 * u:.2f}"')
        with d.g(f"translate({200 * (1 - u):.0f},0)", u):
            d.circle(1480, 520, 420, d.rad([(0, GLOW, 0.28), (1, GLOW, 0)]))
            d.rect(1200, 760, 560, 26, "#5a3e2a")
            d.rect(1220, 786, 20, 200, "#4a3222")
            d.rect(1720, 786, 20, 200, "#4a3222")
            d.rect(1380, 730, 220, 34, "#f2ead6")
            d.add(man(1300, 990, 2.4, 1, 0.0, 1, tool="pen", coat="#2e3440"))
            d.rect(1600, 640, 16, 120, "#2a2a2e")
            d.poly([(1570, 640), (1650, 640), (1630, 600), (1590, 600)], "#2a5a3a")
            d.circle(1610, 660, 70, d.rad([(0, GLOW, 0.5), (1, GLOW, 0)]))


def parcel(d: Doc, t, *, box=1.0, note=0.0, lusk=0.0):
    """The small parcel George Lusk received, and the letter headed 'From hell'. The box stays closed."""
    d.rect(0, 0, W, H, d.lin([(0, "#4a3a2c", 1), (1, "#2a2018", 1)]))
    d.circle(960, 300, 900, d.rad([(0, GLOW, 0.2), (1, GLOW, 0)]))
    if lusk > 0:
        with d.g("", ease(lusk)):
            d.add(man(1420, 1130, 3.6, -1, 0.0, 1, coat="#2e3440"))
    d.rect(0, 760, W, 320, "#3a2a1e")
    d.rect(0, 750, W, 14, "#5a4030")
    if box > 0:
        u = ease(box)
        with d.g(f"translate(560,{750 - 40 * (1 - u):.0f}) scale(1.6)", u):
            d.ellipse(0, 20, 260, 30, "#000000", 'opacity="0.35"')
            d.poly([(-220, 0), (180, 0), (240, -60), (-160, -60)], "#c4a47a")       # top
            d.rect(-220, 0, 400, 160, "#b08c5e")                                   # front
            d.poly([(180, 0), (240, -60), (240, 100), (180, 160)], "#8a6a44")      # side
            d.line(-20, 0, -20, 160, "#e8dcc0", 6)
            d.line(-220, 80, 180, 80, "#e8dcc0", 6)
            d.line(-20, 0, 40, -60, "#e8dcc0", 6)
            d.add('<path d="M-20,0 C-50,-30 -70,-10 -40,6 M-20,0 C10,-30 30,-10 0,6" stroke="#e8dcc0" stroke-width="5" fill="none"/>')
            d.rect(-190, 20, 150, 50, "#f2ead6", 'transform="rotate(-3 -115 45)"')
            hand(d, -180, 54, "Mr Lusk", 28, "#2a2a3a")
    if note > 0:
        u = ease(note)
        with d.g(f"translate({1320 + 160 * (1 - u):.0f},590) rotate(4) scale(0.85)", u):
            d.rect(-300, -360, 600, 720, "#000000", 'opacity="0.4" filter="url(#blur20)"')
            d.rect(-300, -370, 600, 720, "#efe6d2")
            hand(d, -250, -280, "From hell", 70, "#2a2226")
            for k in range(10):
                R2 = random.Random(70 + k)
                y = -190 + k * 44
                pts, x = [], -250
                w = 500 if k < 9 else 240
                while x < -250 + w:
                    pts.append(f"{x:.0f},{y + R2.uniform(-9, 4):.0f}")
                    x += R2.uniform(10, 22)
                d.add(f'<path d="M{" L".join(pts)}" stroke="#2a2226" stroke-width="3" fill="none"/>')


# ---------------------------------------------------------------- the hunt
def hound(x, y, s=1.0, face=1, phase=0.0, col="#8a5a34"):
    """A bloodhound on a lead: long ears, loose jowls, nose to the ground."""
    dk = shade(col, 0.7)
    e = 0.5 + 0.5 * phase
    g = [f'<g transform="translate({x:.1f},{y:.1f}) scale({s * face:.3f},{s:.3f})">',
         '<ellipse cx="0" cy="0" rx="60" ry="6" fill="#000" opacity="0.22"/>']
    for lx, sw in ((-40, 1), (30, -1), (-30, -1), (40, 1)):
        k = 12 * sw * (e - 0.5)
        g.append(f'<path d="M{lx},-44 L{lx + k:.1f},-4" stroke="{dk if lx in (-30, 30) else col}" stroke-width="11" stroke-linecap="round"/>')
    g.append(f'<path d="M-62,-62 C-60,-80 40,-84 54,-64 C60,-52 56,-40 44,-38 L-48,-38 C-60,-40 -64,-50 -62,-62 Z" fill="{col}"/>')
    g.append(f'<path d="M-62,-64 C-78,-70 -84,-84 -80,-92" stroke="{col}" stroke-width="7" fill="none" stroke-linecap="round"/>')
    g.append(f'<path d="M46,-66 C64,-70 82,-58 90,-36 C94,-24 86,-18 78,-22 C70,-30 60,-40 48,-46 Z" fill="{col}"/>')
    g.append(f'<path d="M58,-64 C50,-56 48,-30 56,-18 C62,-14 66,-24 64,-40 Z" fill="{dk}"/>')
    g.append(f'<circle cx="74" cy="-50" r="3" fill="#1a1210"/><circle cx="91" cy="-30" r="5" fill="#2a1a14"/>')
    g.append(f'<path d="M40,-60 L58,-62" stroke="#b8281c" stroke-width="5"/>')
    g.append("</g>")
    return "".join(g)


def poster(d: Doc, x, y, s=1.0):
    """The police leaflet pushed through Whitechapel letterboxes."""
    with d.g(f"translate({x},{y}) scale({s})"):
        d.rect(-90, -120, 180, 240, "#ebe2c8")
        serif(d, 0, -80, "POLICE", 34, "#1e1a16", "middle", 800)
        serif(d, 0, -46, "NOTICE", 34, "#1e1a16", "middle", 800)
        d.line(-70, -30, 70, -30, "#1e1a16", 2)
        serif(d, 0, -6, "TO THE OCCUPIER", 16, "#1e1a16", "middle", 700)
        for k in range(7):
            d.rect(-70, 14 + k * 14, 140 - (k % 3) * 20, 5, "#7a7060")


def hunt(d: Doc, t, *, cops=3, hounds=0.0, poster_on=0.0, night=1.0, fog_amt=0.35):
    street(d, t, night=night, fog_amt=fog_amt, people=CROWD[:3], cops=cops)
    if poster_on > 0:
        with d.g("", ease(poster_on)):
            poster(d, 700, 640, 0.9)
            poster(d, 1500, 660, 0.8)
    if hounds > 0:
        u = ease(hounds)
        x = -200 + (W + 400) * ((t * 0.06) % 1.0)
        with d.g("", u):
            d.add(hound(x, STREET + 200, 1.3, 1, math.sin(t * 7)))
            d.add(hound(x - 190, STREET + 220, 1.35, 1, math.sin(t * 7 + 2), "#7a4a2a"))
            d.add(f'<path d="M{x - 300},{STREET + 60} C{x - 200},{STREET + 140} {x - 60},{STREET + 120} {x + 40},{STREET + 140}" '
                  f'stroke="#2a1e18" stroke-width="3" fill="none"/>')
            d.add(constable(x - 330, STREET + 230, 1.7, 1, math.sin(t * 6), lantern=True, k=2))


def chalk(d: Doc, t, *, write=1.0, cloth=1.0, wash=0.0, camera=0.0, night=1.0):
    """A dark doorway with a chalk message on the brickwork (never legible) and a scrap of plain cloth below.
    `wash` wipes the chalk away; `camera` arrives, too late."""
    d.rect(0, 0, W, H, bricks(d, "#4a2e28", "#2a1a16", 56, 22))
    d.rect(0, 0, W, H, d.rad([(0, GLOW, 0.22), (0.6, "#000000", 0.25), (1, "#000000", 0.6)], 0.45, 0.4, 0.7))
    d.rect(0, 760, W, 320, "#1e1a18")
    d.rect(0, 740, W, 30, "#2a2420")
    # the doorway: a black dado and the jamb of an open door
    d.rect(1180, 120, 520, 640, "#0e0c0e")
    d.rect(1150, 100, 40, 670, "#3a2a22")
    d.rect(1690, 100, 40, 670, "#3a2a22")
    d.rect(1150, 90, 580, 30, "#3a2a22")
    d.rect(1190, 460, 490, 300, "#1a1414")
    d.rect(1140, 760, 600, 24, "#5a5248")
    # chalk lines on the jamb wall to the left of the door
    if write > 0:
        cid = d.nid("wipe")
        left = 260 + 760 * ease(wash)
        d.defs.append(f'<clipPath id="{cid}"><rect x="{left:.0f}" y="0" width="{W}" height="{H}"/></clipPath>')
        d.add(f'<g clip-path="url(#{cid})">')
        for k in range(5):
            u = clamp01(write * 6 - k)
            if u <= 0:
                break
            R2 = random.Random(90 + k)
            y = 320 + k * 70
            pts, x = [], 300
            w = 640 - k * 40
            while x < 300 + w:
                pts.append(f"{x:.0f},{y + R2.uniform(-14, 8):.0f}")
                x += R2.uniform(14, 30)
            L = w * 2.4
            d.add(f'<path d="M{" L".join(pts)}" stroke="#ece6da" stroke-width="7" fill="none" stroke-linejoin="round" '
                  f'stroke-linecap="round" opacity="0.85" stroke-dasharray="{L:.0f}" stroke-dashoffset="{L * (1 - u):.0f}"/>')
        d.add("</g>")
        if 0 < wash < 1:                                    # the wet sponge
            x = left
            d.rect(x - 70, 300, 50, 330, "#3a3228", 'opacity="0.5"')
            d.add(f'<path d="M{x - 40},{460 + 40 * math.sin(t * 10):.0f} m-40,0 a40,28 0 1,0 80,0 a40,28 0 1,0 -80,0" fill="#d8c070"/>')
            d.add(f'<path d="M{x - 40},{440 + 40 * math.sin(t * 10):.0f} L{x + 80},{360 + 40 * math.sin(t * 10):.0f}" '
                  f'stroke="#1e2638" stroke-width="22" stroke-linecap="round"/>')
    if cloth > 0:                                          # a scrap of plain, torn cloth on the step
        with d.g("", cloth):
            d.add('<path d="M1280,770 L1420,758 L1450,772 L1436,790 L1390,786 L1350,796 L1300,790 Z" fill="#c8c0ae"/>'
                  '<path d="M1300,778 L1430,768" stroke="#a8a090" stroke-width="2"/>')
    d.add(woman(-400, 0, 1))                                # (keeps the figure import used; drawn off-screen)
    if camera > 0:                                         # a plate camera on a tripod arrives, too late
        u = ease(camera)
        with d.g(f"translate({-260 + 520 * u:.0f},0)", u):
            d.add('<path d="M300,1040 L360,700 L420,1040 M360,700 L360,1040" stroke="#3a2a1e" stroke-width="10"/>')
            d.rect(290, 600, 150, 110, "#2a2420", 'rx="6"')
            d.rect(430, 625, 60, 60, "#4a3a2a")
            d.circle(500, 655, 26, "#1a1616")
            d.circle(500, 655, 14, "#5a6a7a")
            d.rect(250, 610, 40, 90, "#1a1414")


def evidence(d: Doc, t, *, cards=4.0, crosses=0.0):
    """What a detective in 1888 did not have."""
    d.rect(0, 0, W, H, d.lin([(0, "#262230", 1), (1, "#14121a", 1)]))
    items = [("FINGERPRINTS", "used from 1901"), ("BLOOD TYPES", "found in 1901"), ("DNA", "1980s"), ("CAMERAS", "")]
    for k, (name, sub) in enumerate(items):
        u = ease(clamp01(cards - k))
        if u <= 0:
            continue
        x = 300 + k * 440
        with d.g(f"translate({x},{560 + 30 * (1 - u):.0f})", u):
            d.rect(-180, -240, 360, 460, "#f2ead8", 'rx="20" filter="url(#shadow)"')
            if k == 0:
                for r in range(7):
                    d.add(f'<ellipse cx="0" cy="-60" rx="{20 + r * 13}" ry="{28 + r * 15}" fill="none" stroke="#5a4a40" stroke-width="5"/>')
            elif k == 1:
                d.rect(-24, -170, 48, 180, "#d8dce4", 'rx="20"')
                d.rect(-24, -80, 48, 90, "#7a3a5a", 'rx="20"')
                d.rect(-34, -176, 68, 16, "#5a5a6a", 'rx="4"')
                d.text(80, -80, "A B O", 30, "#5a4a40", 800)
            elif k == 2:
                for i in range(14):
                    y = -170 + i * 16
                    ph = t * 2 + i * 0.5
                    xa, xb = 60 * math.sin(ph), -60 * math.sin(ph)
                    d.line(xa, y, xb, y, "#8a7a6a", 3)
                    d.circle(xa, y, 7, "#3a6ab0")
                    d.circle(xb, y, 7, "#c45a3a")
            else:
                d.rect(-90, -120, 150, 70, "#4a4a52", 'rx="10"')
                d.circle(70, -85, 26, "#2a2a30")
                d.circle(70, -85, 14, "#5a7aa0")
                d.rect(-20, -50, 20, 90, "#4a4a52")
                d.rect(-70, 40, 120, 20, "#4a4a52")
            d.text(0, 120, name, 36, "#2a2226", 900)
            if sub:
                d.text(0, 166, sub, 24, "#7a6a5a", 600)
            v = ease(clamp01(crosses - k))
            if v > 0:
                L = 300
                for a, b in (((-120, -200), (120, 70)), ((120, -200), (-120, 70))):
                    d.add(f'<path d="M{a[0]},{a[1]} L{b[0]},{b[1]}" stroke="#c4281c" stroke-width="18" stroke-linecap="round" '
                          f'stroke-dasharray="{L}" stroke-dashoffset="{L * (1 - v):.0f}" opacity="0.9"/>')


def glimpse(d: Doc, t, *, shape=1.0, witness=1.0):
    """A witness in a lit doorway, and far off in the fog, a man she only glimpsed."""
    alley(d, t, fog_amt=0.55, lamp=0.8)
    if shape > 0:
        with d.g("", 0.75 * shape):
            d.add(man(980, 600, 0.75, -1, 0.0, 1, coat="#0a0a0e", legs="#0a0a0e", shirt="#0a0a0e", hat_col="#08080a",
                      skin="#0a0a0e", hair="#0a0a0e", shoes="#0a0a0e", coat_len=-40))
        fog(d, t, 0.5 * shape, 520, 700, n=6, seed=11, speed=18)
    if witness > 0:
        with d.g("", witness):
            d.rect(1440, 300, 330, 780, "#1a120e")
            d.rect(1460, 320, 290, 760, d.lin([(0, "#f4c87a", 1), (1, "#c88a4a", 1)]))
            d.circle(1600, 600, 420, d.rad([(0, GLOW, 0.3), (1, GLOW, 0)]))
            d.add(woman(1560, 1080, 2.6, -1, 0.0, 0))


# ---------------------------------------------------------------- suspects
def board(d: Doc, t, *, cards=1.0, barber=0.0, painter=0.0, strings=1.0):
    """A cork board filling up with more than a hundred suspects."""
    d.rect(0, 0, W, H, "#3a2a1e")
    d.rect(60, 60, W - 120, H - 120, "#b48a5a")
    R = random.Random(12)
    for i in range(400):
        d.circle(R.uniform(60, W - 60), R.uniform(60, H - 60), R.uniform(1, 3), "#8a6a44", 'opacity="0.5"')
    R = random.Random(3)
    spots = []
    for i in range(108):
        spots.append((R.uniform(130, W - 130), R.uniform(130, H - 130), R.uniform(-10, 10), R.random()))
    n = int(108 * cards)
    if strings > 0 and n > 10:
        for i in range(0, n - 7, 7):
            a, b = spots[i], spots[i + 7]
            d.line(a[0], a[1] - 40, b[0], b[1] - 40, "#b8281c", 2, f'opacity="{0.6 * strings:.2f}"')
    for i in range(n):
        x, y, a, r = spots[i]
        with d.g(f"translate({x:.0f},{y:.0f}) rotate({a:.0f})"):
            d.rect(-46, -58, 92, 116, "#efe6d2")
            d.circle(0, -18, 18, "#3a3236")
            d.add('<path d="M-28,30 C-28,0 28,0 28,30 Z" fill="#3a3236"/>')
            d.text(0, 48, "?", 22, "#b8281c", 900)
            d.circle(0, -52, 6, "#c4281c")
    for k, (u, label) in enumerate(((barber, "A BARBER"), (painter, "A PAINTER"))):
        if u <= 0:
            continue
        a = ease(u)
        x, y = (560, 560) if k == 0 else (1360, 560)
        with d.g(f"translate({x},{y}) scale({0.6 + 0.4 * a:.2f}) rotate({-4 + 8 * k})", a):
            d.rect(-170, -220, 340, 440, "#000000", 'opacity="0.4" filter="url(#blur8)"')
            d.rect(-170, -230, 340, 440, "#f4ecd8")
            d.circle(0, -214, 12, "#c4281c")
            if k == 0:                                         # a barber's pole
                cid = d.nid("pole")
                d.defs.append(f'<clipPath id="{cid}"><rect x="-30" y="-170" width="60" height="230" rx="30"/></clipPath>')
                d.add(f'<g clip-path="url(#{cid})"><rect x="-30" y="-170" width="60" height="230" fill="#f4f4f4"/>')
                for s_ in range(-6, 8):
                    yy = -170 + s_ * 40 + (t * 40) % 40
                    d.add(f'<path d="M-30,{yy:.0f} L30,{yy - 30:.0f} L30,{yy - 12:.0f} L-30,{yy + 18:.0f} Z" fill="#c4281c"/>')
                d.add("</g>")
                d.rect(-38, -184, 76, 18, "#c9b27a", 'rx="6"')
                d.rect(-38, 56, 76, 18, "#c9b27a", 'rx="6"')
            else:                                              # a painter's easel
                d.add('<path d="M-70,80 L0,-180 L70,80 M0,-180 L0,80" stroke="#7a5a3a" stroke-width="10" fill="none"/>')
                d.rect(-90, -140, 180, 140, "#e8dcc0", 'stroke="#5a4030" stroke-width="4"')
                d.add('<path d="M-80,-20 C-40,-80 10,-60 40,-100 C60,-110 70,-90 80,-80 L80,-6 L-80,-6 Z" fill="#6a8aa0"/>')
                d.circle(40, -110, 14, "#e8b84a")
            d.text(0, 150, label, 40, "#2a2226", 900)


def memo(d: Doc, t, *, lines=3.0, ring=0.0):
    """A senior officer's memo of 1894 naming three men. Kosminski is circled."""
    d.rect(0, 0, W, H, d.lin([(0, "#3a3438", 1), (1, "#1e1a1e", 1)]))
    with d.g("translate(960,690) rotate(-1.5) scale(0.8)"):
        d.rect(-520, -470, 1040, 960, "#000000", 'opacity="0.45" filter="url(#blur20)"')
        d.rect(-520, -480, 1040, 960, "#ede4cc")
        serif(d, 0, -390, "MEMORANDUM", 56, "#2a2420", "middle", 800, 'letter-spacing="6"')
        hand(d, 0, -330, "23 February 1894", 36, "#3a3440", "middle")
        d.line(-440, -300, 440, -300, "#5a5048", 2)
        R = random.Random(30)
        for k in range(5):
            d.rect(-440, -260 + k * 30, 880 * R.uniform(0.7, 1), 8, "#a89c84", 'opacity="0.7"')
        rows = [("1.", "Mr M. J. Druitt"), ("2.", "Aaron Kosminski"), ("3.", "Michael Ostrog")]
        for k, (num, name) in enumerate(rows):
            u = clamp01(lines - k)
            if u <= 0:
                continue
            y = -50 + k * 150
            with d.g("", ease(u)):
                hand(d, -400, y, num, 52, "#2a2a3a")
                hand(d, -320, y, name, 52, "#2a2a3a")
                for j in range(2):
                    d.rect(-320, y + 30 + j * 24, 700 * R.uniform(0.5, 0.9), 7, "#a89c84", 'opacity="0.6"')
        if ring > 0:
            y = 100
            L = 1900
            d.add(f'<ellipse cx="-20" cy="{y - 18}" rx="400" ry="62" fill="none" stroke="#c4281c" stroke-width="7" '
                  f'stroke-dasharray="{L}" stroke-dashoffset="{L * (1 - ease(ring)):.0f}" transform="rotate(-2 -20 {y - 18})"/>')


def shawl(d: Doc, t, *, helix=0.0, doubt=0.0):
    """The shawl said to come from the 1888 case, a 2019 DNA claim, and the experts' doubts."""
    d.rect(0, 0, W, H, d.lin([(0, "#e8eef2", 1), (1, "#c8d2da", 1)]))
    d.rect(0, 760, W, 320, "#d8dee4")
    with d.g("translate(620,560) rotate(-6)"):
        d.rect(-420, -300, 840, 560, "#000000", 'opacity="0.25" filter="url(#blur20)"')
        d.add('<path d="M-420,-300 L420,-300 L420,260 L-420,260 Z" fill="#5a3a2a"/>')
        R = random.Random(6)
        for i in range(60):                                # a printed pattern of daisies
            x, y = R.uniform(-390, 390), R.uniform(-270, 230)
            for a in range(8):
                ang = a * math.pi / 4
                d.ellipse(x + 12 * math.cos(ang), y + 12 * math.sin(ang), 9, 4, "#c8a8d8",
                          f'transform="rotate({a * 45} {x + 12 * math.cos(ang):.0f} {y + 12 * math.sin(ang):.0f})" opacity="0.8"')
            d.circle(x, y, 6, "#e8c84a")
        for k in range(-420, 421, 30):
            d.line(k, 260, k + 6, 290, "#5a3a2a", 4)
    if helix > 0:
        u = ease(helix)
        with d.g(f"translate(1460,540)", u):
            d.circle(0, 0, 330, "#ffffff", 'opacity="0.6"')
            for i in range(26):
                y = -300 + i * 24
                ph = t * 1.6 + i * 0.45
                xa, xb = 110 * math.sin(ph), -110 * math.sin(ph)
                front = math.cos(ph) > 0
                d.line(xa, y, xb, y, "#9aa6b4", 4)
                d.circle(xa, y, 11, "#3a6ab0" if front else "#7a9ac8")
                d.circle(xb, y, 11, "#c45a3a" if not front else "#d89a7a")
            d.text(0, 360, "DNA, 2019", 36, "#2a3442", 900)
    if doubt > 0:
        a = ease(clamp01(doubt * 1.5))
        with d.g(f"translate(960,520) rotate(-8) scale({1.3 - 0.3 * a:.2f})", a):
            d.rect(-340, -80, 680, 160, "#ffffff", 'opacity="0.6" rx="14"')
            d.rect(-340, -80, 680, 160, "none", 'stroke="#c4281c" stroke-width="12" rx="14"')
            d.text(0, 30, "DISPUTED", 96, "#c4281c", 900, "middle", 'letter-spacing="8"')


# ---------------------------------------------------------------- legacy
def world(d: Doc, t, *, spread=0.0):
    """Newspapers carry the story out from London, around the world."""
    d.rect(0, 0, W, H, d.lin([(0, "#1a2236", 1), (1, "#0c1020", 1)]))
    R = random.Random(2)
    for i in range(80):
        d.circle(R.uniform(0, W), R.uniform(0, H), R.uniform(0.8, 2), "#dfe6f2", f'opacity="{R.uniform(0.2, 0.7):.2f}"')
    cx, cy, r = 960, 560, 380
    d.circle(cx, cy, r + 30, d.rad([(0.8, "#6aa0d0", 0.35), (1, "#6aa0d0", 0)]))
    d.circle(cx, cy, r, "#2e5a8a")
    cid = d.nid("globe")
    d.defs.append(f'<clipPath id="{cid}"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>')
    d.add(f'<g clip-path="url(#{cid})">')
    off = (t * 12) % 760
    for dx in (-760, 0, 760):
        x0 = cx - 380 - off + dx
        for blob in ([(40, -180), (180, -230), (300, -150), (260, -20), (150, 40), (60, -40)],        # the Americas, north
                     [(170, 60), (250, 80), (240, 220), (180, 300), (150, 180)],                   # south
                     [(380, -220), (470, -250), (520, -170), (450, -120), (390, -140)],            # Europe
                     [(420, -100), (530, -90), (560, 60), (480, 200), (420, 80)],                   # Africa
                     [(520, -260), (720, -230), (760, -100), (640, -40), (540, -120)],              # Asia
                     [(640, 120), (740, 110), (760, 200), (660, 220)]):                             # Australia
            pts = [(x0 + bx, cy + by) for bx, by in blob]
            d.add(f'<path d="{smooth(pts)}" fill="#6a9a5a"/>')
    d.add("</g>")
    d.circle(cx, cy, r, d.rad([(0.6, "#000000", 0), (1, "#000000", 0.45)], 0.4, 0.4, 0.7))
    lon = (cx - 60, cy - 250)
    d.circle(*lon, 9, "#ffb347")
    cities = [(-560, -260), (-640, 40), (560, -300), (620, 120), (-420, 330), (420, 360), (0, -440)]
    for k, (dx, dy) in enumerate(cities):
        u = ease(clamp01(spread * len(cities) - k))
        if u <= 0:
            continue
        ex, ey = cx + dx, cy + dy
        mx, my = (lon[0] + ex) / 2, min(lon[1], ey) - 160
        L = 1400
        d.add(f'<path d="M{lon[0]},{lon[1]} Q{mx:.0f},{my:.0f} {ex:.0f},{ey:.0f}" stroke="#ffb347" stroke-width="3" fill="none" '
              f'stroke-dasharray="{L}" stroke-dashoffset="{L * (1 - u):.0f}" opacity="0.8"/>')
        if u > 0.9:
            with d.g(f"translate({ex:.0f},{ey:.0f}) rotate({(k * 37) % 30 - 15})"):
                d.rect(-70, -50, 140, 100, "#ebe2cc", 'filter="url(#shadow)"')
                d.rect(-58, -38, 116, 12, "#2a2420")
                d.rect(-58, -18, 116, 8, "#9a1a12")
                for j in range(3):
                    d.rect(-58, 0 + j * 12, 116, 5, "#9a8e78")


def slums(d: Doc, t, *, clear=0.0):
    """Old crowded courts come down; tall new model dwellings go up in their place."""
    day = clear
    d.rect(0, 0, W, H, d.lin([(0, mix("#4a4a58", "#7aa0c8", day), 1), (1, mix("#8a8078", "#e8dcc8", day), 1)]))
    d.rect(0, 860, W, 220, mix("#4a4440", "#8a8478", day))
    # the old slum: low, crooked, patched houses; they sink away as the clearance proceeds
    cid0 = d.nid("ground")
    d.defs.append(f'<clipPath id="{cid0}"><rect x="0" y="0" width="{W}" height="862"/></clipPath>')
    d.add(f'<g clip-path="url(#{cid0})">')
    R = random.Random(5)
    x = 0
    k = 0
    while x < W:
        w, h = R.uniform(120, 200), R.uniform(180, 300)
        u = clamp01(clear * 2.2 - (k % 5) * 0.15)
        if u < 1:
            with d.g(f"translate(0,{h * ease(u):.0f})", 1 - u):
                lean = R.uniform(-8, 8)
                c = R.choice(["#5a4038", "#4a3a34", "#62483e", "#544036"])
                d.poly([(x, 860), (x + lean, 860 - h), (x + w + lean, 860 - h), (x + w, 860)], c)
                d.poly([(x - 10 + lean, 860 - h), (x + w + 10 + lean, 860 - h), (x + w / 2 + lean, 860 - h - 50)], shade(c, 0.6))
                for wy in range(int(860 - h + 30), 800, 70):
                    for wx in (x + 24, x + w - 60):
                        d.rect(wx + lean * 0.5, wy, 34, 44, "#1e1a1c")
                        d.line(wx + lean * 0.5, wy + 22, wx + 34 + lean * 0.5, wy + 22, "#4a3a34", 3)
                d.rect(x + w * 0.4, 860 - 110, 46, 110, "#2a201c")
        x += w
        k += 1
    d.add("</g>")
    # the new blocks rise
    for k in range(4):
        u = ease(clamp01(clear * 2.0 - 0.8 - k * 0.12))
        if u <= 0:
            continue
        x, w, h = 80 + k * 460, 400, 560
        top = 860 - h * u
        cid = d.nid("rise")
        d.defs.append(f'<clipPath id="{cid}"><rect x="{x - 20}" y="{top:.0f}" width="{w + 40}" height="{h + 40}"/></clipPath>')
        d.add(f'<g clip-path="url(#{cid})">')
        y0 = 860 - h
        d.rect(x, y0, w, h, bricks(d, "#9a4a36", "#6a3022", 40, 16))
        for b in range(6):
            d.rect(x, y0 + 20 + b * 92, w, 10, "#e8dcc4")
        for fl in range(5):
            for c in range(5):
                d.rect(x + 30 + c * 74, y0 + 46 + fl * 92, 40, 56, "#cfdce8" if clear > 0.9 else "#3a4a5a")
                d.rect(x + 30 + c * 74, y0 + 46 + fl * 92, 40, 56, "none", 'stroke="#e8dcc4" stroke-width="4"')
        d.poly([(x - 10, y0), (x + w + 10, y0), (x + w - 30, y0 - 70), (x + 30, y0 - 70)], "#4a4a52")
        for c in range(3):
            d.rect(x + 60 + c * 130, y0 - 110, 34, 50, bricks(d, "#9a4a36", "#6a3022", 40, 16))
        d.add("</g>")
    if clear > 0.85:
        with d.g("", clamp01((clear - 0.85) / 0.15)):
            walkers(d, t, [("w", 1, 300, 0.6, 1), ("m", 2, 1100, 0.7, -1), ("w", 3, 1500, 0.5, 1)], y=1000, s=1.0)
