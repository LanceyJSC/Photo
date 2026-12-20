"""The Bay of Naples from the west: Vesuvius in the middle, Herculaneum on the shore below it, Pompeii on the
plain to the right, Stabiae under the Lattari hills, the sea in front. Many states: an ordinary morning, the
eruption, the surges, the buried land, the vineyards on top, and the bay today. Drawn by hand in code."""
from __future__ import annotations

import math
import random

from .pompeii_street import billow, column, lightning, cypress, stone_pine
from .svg import Doc, H, W, clamp01, mix, smooth, wave

SUMMIT = (780, 300)
COAST = 716
SPOT = {"herculaneum": (470, 704), "pompeii": (1185, 688), "stabiae": (1612, 706), "vesuvius": (780, 292),
        "vineyards": (640, 600), "misenum": (150, 860), "sarno": (1330, 700)}

SKIES = {
    "morning": [(0, "#6f95c4", 1), (0.5, "#b4c7d8", 1), (0.8, "#f2d6b0", 1), (1, "#f8e2bf", 1)],
    "day": [(0, "#4c84c6", 1), (0.55, "#90bbe2", 1), (0.85, "#d2e3ee", 1), (1, "#e6eef2", 1)],
    "dusk": [(0, "#29304f", 1), (0.4, "#5e4d70", 1), (0.72, "#d0805e", 1), (1, "#f3b277", 1)],
    "night": [(0, "#080a16", 1), (0.5, "#141a30", 1), (0.85, "#2a2a40", 1), (1, "#3a3046", 1)],
}
SEAS = {
    "morning": ("#c9d6dc", "#6e98b8", "#2f5f86"), "day": ("#9cc8e0", "#4f8fbf", "#1f5a8a"),
    "dusk": ("#e3a27a", "#7a6a8a", "#2e3a5e"), "night": ("#2a2a3e", "#161b30", "#0a0e1e"),
}


def _sky(d: Doc, tod, stars=0.0):
    d.rect(0, 0, W, H, d.lin(SKIES[tod]))
    if tod == "morning":
        d.circle(1500, 560, 260, d.rad([(0, "#fff3d0", 0.7), (0.4, "#ffd9a0", 0.25), (1, "#ffd9a0", 0)]))
        d.circle(1500, 560, 30, "#fff8e8")
    elif tod == "day":
        d.circle(1560, 170, 240, d.rad([(0, "#fff6d8", 0.6), (0.4, "#fff0c0", 0.15), (1, "#fff0c0", 0)]))
        d.circle(1560, 170, 32, "#fffaf0")
    elif tod == "dusk":
        d.circle(200, 600, 340, d.rad([(0, "#ffd08a", 0.6), (0.5, "#ff9a5a", 0.2), (1, "#ff9a5a", 0)]))
    if stars > 0:
        R = random.Random(4)
        for i in range(160):
            x, y = R.uniform(0, W), R.uniform(0, 560)
            d.circle(x, y, R.uniform(0.8, 2.0), "#fff", f'opacity="{stars * R.uniform(0.3, 0.9):.2f}"')
    if tod in ("day", "morning"):
        R = random.Random(9)
        for i in range(6):
            x, y, s = R.uniform(-100, 1900), R.uniform(80, 360), R.uniform(0.5, 1.1)
            with d.g(f"translate({x:.0f},{y:.0f}) scale({s:.2f})", 0.8):
                for dx, dy, r in ((0, 0, 40), (44, -14, 52), (96, 0, 40), (50, 10, 46), (-36, 10, 28), (130, 10, 26)):
                    d.circle(dx, dy, r, "#ffffff")
                d.rect(-60, 10, 220, 30, "#ffffff", 'rx="15"')


def _hills(d: Doc, tod, ash):
    far = {"morning": "#9aa9bd", "day": "#8ea7bd", "dusk": "#6c5a78", "night": "#1a1d2e"}[tod]
    near = {"morning": "#7d9078", "day": "#6f8a63", "dusk": "#4d4a5c", "night": "#151a24"}[tod]
    far, near = mix(far, "#7a6a6a", ash * 0.5), mix(near, "#5e5a55", ash * 0.5)
    # the Lattari hills and the Sorrento peninsula to the right
    d.add(f'<path d="{smooth([(1260, 720), (1340, 600), (1460, 520), (1560, 470), (1660, 440), (1760, 470), (1860, 430), (1960, 470), (1960, 720)], True, 0.35)}" fill="{far}"/>')
    d.add(f'<path d="{smooth([(1440, 730), (1520, 640), (1620, 600), (1720, 590), (1820, 560), (1960, 600), (1960, 740)], True, 0.35)}" fill="{near}"/>')
    # the far hills behind the mountain to the left
    d.add(f'<path d="{smooth([(-40, 700), (60, 590), (200, 560), (340, 580), (460, 640), (520, 700)], True, 0.4)}" fill="{far}" opacity="0.8"/>')


def mountain(d: Doc, tod="day", erupted=0.0, crater=False, modern=False, ash=0.0, vines=0.0, buried=0.0):
    """Vesuvius. Before AD 79 one broad green summit; `crater` cuts the top off; `modern` draws today's
    two summits (the Somma ridge and the cone inside it)."""
    sx, sy = SUMMIT
    night = tod == "night"
    lit = {"morning": "#7d9a62", "day": "#6f9256", "dusk": "#6a6a58", "night": "#1f2a24"}[tod]
    shd = {"morning": "#4e6a48", "day": "#43663c", "dusk": "#3c3d40", "night": "#121a18"}[tod]
    lit = mix(lit, "#7b7168", max(ash, buried) * (0.85 - 0.6 * vines))
    shd = mix(shd, "#4e4844", max(ash, buried) * (0.85 - 0.6 * vines))
    if modern:
        # Monte Somma: a broken ring to the left; the Gran Cono rising inside it
        d.add(f'<path d="{smooth([(250, 720), (420, 560), (540, 430), (640, 380), (720, 400), (760, 470), (820, 520), (900, 560), (1000, 640), (1150, 720)], False, 0.4)} Z" fill="{mix(shd, lit, 0.4)}"/>')
        d.poly([(560, 720), (700, 540), (790, 380), (812, 330), (870, 330), (900, 390), (1000, 520), (1200, 660), (1320, 720)],
               d.lin([(0, lit, 1), (0.55, lit, 1), (0.56, shd, 1), (1, shd, 1)], 0, 0, 1, 0))
        d.poly([(812, 330), (870, 330), (862, 340), (820, 340)], "#5a4a44")
        R = random.Random(14)
        for k in range(16):                     # gullies down the cone
            u = R.uniform(0.1, 0.9)
            x0 = 812 + 58 * u
            x1 = x0 + (u - 0.5) * 420
            d.add(f'<path d="M{x0:.0f},345 Q{(x0 + x1) / 2 + R.uniform(-15, 15):.0f},450 {x1:.0f},{R.uniform(520, 640):.0f}" '
                  f'stroke="{shd}" stroke-width="{R.uniform(2, 4):.1f}" fill="none" opacity="0.6"/>')
        return
    top = [(sx - 60, sy + 22), (sx - 30, sy + 4), (sx + 10, sy), (sx + 50, sy + 8), (sx + 80, sy + 26)]
    if crater or erupted > 0.5:
        top = [(sx - 70, sy + 34), (sx - 52, sy + 18), (sx - 30, sy + 30), (sx + 40, sy + 30), (sx + 62, sy + 20), (sx + 84, sy + 38)]
    left = [(180, 734), (300, 690), (420, 620), (520, 540), (600, 470), (670, 400)]
    right = [(900, 390), (980, 440), (1080, 510), (1180, 590), (1290, 670), (1400, 734)]
    pts = left + top + right
    sil = smooth(pts, True, 0.3)
    d.add(f'<path d="{sil}" fill="{shd}"/>')
    d.add(f'<g clip-path="{d.clip(f'<path d="{sil}"/>')}">')
    lpts = left + top[:3] + [(sx - 10, sy + 140), (sx - 30, sy + 300), (sx - 40, 734)]
    d.add(f'<path d="{smooth(lpts, True, 0.3)}" fill="{lit}"/>')
    R = random.Random(79)
    # spurs: long ridges running from the top down to the foot, lit on the west, shaded on the east
    for k in range(13):
        u = (k + 0.5 + R.uniform(-0.25, 0.25)) / 13
        x0, y0 = sx + (u - 0.5) * 130, sy + 26 + R.uniform(0, 20)
        x1, y1 = 240 + u * 1100, 736
        xm, ym = x0 + (x1 - x0) * 0.45 + R.uniform(-24, 24), y0 + (y1 - y0) * 0.5
        west = x1 < sx - 40
        side = lit if west else shd
        hi = mix(side, "#ffffff", 0.14 if west else 0.06)
        lo = mix(side, "#000000", 0.25)
        wdt = 10 + 26 * R.random()
        d.add(f'<path d="M{x0:.0f},{y0:.0f} Q{xm - wdt:.0f},{ym:.0f} {x1 - wdt * 2:.0f},{y1:.0f} L{x1:.0f},{y1:.0f} Q{xm:.0f},{ym:.0f} {x0:.0f},{y0:.0f} Z" fill="{hi}" opacity="0.45"/>')
        d.add(f'<path d="M{x0:.0f},{y0:.0f} Q{xm + 3:.0f},{ym:.0f} {x1 + 3:.0f},{y1:.0f}" stroke="{lo}" stroke-width="3" fill="none" opacity="0.45"/>')
    # bare rock near the top
    rock = mix("#8a7a68", "#5a4a44", erupted)
    d.add(f'<path d="{smooth([(sx - 70, sy + 40), (sx - 30, sy + 10), (sx + 40, sy + 12), (sx + 92, sy + 44), (sx + 40, sy + 70), (sx - 20, sy + 64)], True, 0.4)}" fill="{rock}" opacity="0.55"/>')
    d.add("</g>")
    if crater or erupted > 0.5:
        d.poly([(sx - 52, sy + 18), (sx - 30, sy + 30), (sx + 40, sy + 30), (sx + 62, sy + 20), (sx + 46, sy + 38), (sx - 40, sy + 38)],
               mix("#3a2e2c", "#ff8a3d", erupted * 0.8))
    green = (1 - max(ash, buried)) + vines * 0.9
    if green > 0.05 and not night:
        with d.g("", min(1.0, green)):
            for cx_, cy_, n in ((420, 650, 30), (560, 600, 24), (1000, 600, 22), (1150, 660, 28), (690, 520, 14), (880, 520, 14)):
                for i in range(n):
                    x, y, r = cx_ + R.uniform(-90, 90), cy_ + R.uniform(-26, 26), R.uniform(7, 13)
                    d.add(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.0f}" fill="#2f4a2e"/>'
                          f'<circle cx="{x - r * 0.3:.0f}" cy="{y - r * 0.3:.0f}" r="{r * 0.6:.0f}" fill="#4f7244"/>')
            for px, py, pw, ph, sk in ((600, 560, 120, 40, -26), (470, 640, 140, 36, -20), (930, 560, 110, 36, 26),
                                       (1060, 630, 130, 34, 24), (720, 470, 70, 30, -14), (840, 470, 70, 30, 14)):
                d.poly([(px, py + ph), (px + pw, py + ph), (px + pw + sk, py), (px + sk, py)], "#7c8c50", 'opacity="0.7"')
                for k in range(6):
                    yy = py + 6 + k * (ph - 10) / 5
                    f = (yy - py) / ph
                    d.add(f'<line x1="{px + sk * (1 - f) + 4:.0f}" y1="{yy:.0f}" x2="{px + pw + sk * (1 - f) - 4:.0f}" '
                          f'y2="{yy:.0f}" stroke="#4c6234" stroke-width="2.5" stroke-dasharray="5 4"/>')
            for vx, vy in ((640, 520), (520, 610), (980, 520), (1120, 610)):
                d.add(f'<rect x="{vx}" y="{vy}" width="22" height="12" fill="#efdcc0"/><path d="M{vx - 3},{vy} L{vx + 11},{vy - 7} L{vx + 25},{vy} Z" fill="#b8553f"/>')


def _plain(d: Doc, tod, ash, buried, vines):
    base = {"morning": "#9aa266", "day": "#8fa35a", "dusk": "#7a6a58", "night": "#1a2018"}[tod]
    base = mix(base, "#8c847c", max(ash * 0.6, buried) * (1 - 0.7 * vines))
    d.add(f'<path d="M180,{COAST + 6} L180,700 C400,690 700,700 1000,690 C1250,684 1500,704 1960,700 L1960,{COAST + 8} Z" fill="{base}"/>')
    R = random.Random(12)
    if tod != "night":
        x = 900
        while x < 1500:
            w = R.uniform(40, 90)
            c = R.choice(["#a39a5a", "#8d9a55", "#b5a464", "#7d8c4d"])
            c = mix(c, "#8c847c", max(ash * 0.6, buried) * (1 - 0.8 * vines))
            d.poly([(x, 704), (x + w, 704), (x + w + 10, 714), (x - 6, 714)], c, 'opacity="0.8"')
            x += w + 4
    # the river Sarno winding to the sea past Pompeii
    river = mix("#7fa8c8", "#2a3550", tod == "night")
    d.add(f'<path d="M1500,694 C1420,700 1380,690 1330,700 C1290,708 1260,712 1240,720" stroke="{river}" stroke-width="4" fill="none" opacity="{1 - buried * 0.8:.2f}"/>')


def town(d: Doc, x, y, n=14, walls=False, scale=1.0, tod="day", seed=1, amph=False):
    R = random.Random(seed)
    night = tod == "night"
    wall_c = "#2c2a30" if night else "#e9d3b0"
    roof_c = "#3a2a2a" if night else "#c45a40"
    shade_c = "#222026" if night else "#cdb08a"
    if walls:
        d.rect(x - 90 * scale, y - 6 * scale, 180 * scale, 10 * scale, "#cfb08a" if not night else "#2a2830")
        for k in range(5):
            d.rect(x - 90 * scale + k * 44 * scale, y - 16 * scale, 8 * scale, 14 * scale, "#d9bc94" if not night else "#2a2830")
    for i in range(n):
        hx = x + R.uniform(-80, 80) * scale
        hy = y + R.uniform(-14, 4) * scale
        w = R.uniform(14, 24) * scale
        h = R.uniform(8, 14) * scale
        d.rect(hx, hy - h, w, h, wall_c)
        d.rect(hx + w * 0.7, hy - h, w * 0.3, h, shade_c)
        d.poly([(hx - 2, hy - h), (hx + w / 2, hy - h - 6 * scale), (hx + w + 2, hy - h)], roof_c)
    if amph:
        d.ellipse(x + 70 * scale, y - 2 * scale, 22 * scale, 7 * scale, "#d9bc94" if not night else "#2a2830")
        d.ellipse(x + 70 * scale, y - 3 * scale, 14 * scale, 4 * scale, "#b89870" if not night else "#1e1c22")


def _sea(d: Doc, t, tod, ash, dark):
    a, b, c = SEAS[tod]
    a, b = mix(a, "#a88a80", ash * 0.6), mix(b, "#5a5260", ash * 0.6)
    d.add(f'<path d="M-20,{COAST} C300,{COAST - 8} 600,{COAST + 6} 900,{COAST + 2} C1200,{COAST - 4} 1500,{COAST + 8} 1960,{COAST} L1960,1100 L-20,1100 Z" '
          f'fill="{d.lin([(0, a, 1), (0.25, b, 1), (1, c, 1)])}"/>')
    # the mountain's reflection and a line of surf along the shore
    d.add(f'<path d="M260,{COAST + 2} L780,{COAST + 150} L1330,{COAST + 2} Z" fill="#000" opacity="0.08" filter="url(#blur8)"/>')
    d.add(f'<path d="M-20,{COAST + 1} C300,{COAST - 7} 600,{COAST + 7} 900,{COAST + 3} C1200,{COAST - 3} 1500,{COAST + 9} 1960,{COAST + 1}" '
          f'stroke="#ffffff" stroke-width="2.5" fill="none" opacity="{0.45 * (1 - dark) * (0.3 if tod == "night" else 1):.2f}" stroke-dasharray="40 12 8 12"/>')
    R = random.Random(2)
    glint = "#ffffff" if tod in ("day", "morning") else ("#ffcf9a" if tod == "dusk" else "#ffb070")
    for i in range(70):
        y = COAST + 10 + (i / 70) ** 1.6 * 360
        w = R.uniform(30, 160) * (1 + (y - COAST) / 300)
        x = (R.uniform(-100, W) + 14 * math.sin(t * 0.6 + i)) % (W + 200) - 100
        op = (0.35 - 0.2 * i / 70) * (1 - dark * 0.8) * (0.5 if tod == "night" else 1)
        d.rect(x, y, w, 1.6 + (y - COAST) / 160, glint, f'rx="1" opacity="{op:.2f}"')


def headland(d: Doc, tod):
    """Misenum's shore in the near left corner: a rocky point with a stone pine (it frames the bay)."""
    c1 = {"morning": "#4a5a40", "day": "#3e5634", "dusk": "#2f2c34", "night": "#0c0f14"}[tod]
    c2 = {"morning": "#6a7a52", "day": "#5d7a48", "dusk": "#45404a", "night": "#141820"}[tod]
    d.add(f'<path d="{smooth([(-40, 1100), (-40, 840), (60, 820), (180, 850), (300, 910), (380, 980), (420, 1100)], True, 0.4)}" fill="{c1}"/>')
    d.add(f'<path d="{smooth([(-40, 870), (60, 850), (170, 870), (260, 912), (200, 930), (60, 900), (-40, 910)], True, 0.4)}" fill="{c2}"/>')
    pine = "#1d2a1c" if tod != "night" else "#06080a"
    d.add(f'<path d="M118,860 L122,700 L128,700 L132,860 Z" fill="{pine}"/>')
    d.ellipse(126, 690, 110, 34, pine)
    d.ellipse(110, 676, 80, 22, mix(pine, "#4a6a40", 0.5 if tod != "night" else 0.1))


def galley(d: Doc, x, y, t, s=1.0, row=True, face=1, lantern=False, night=False):
    """A Roman warship side on, bow to the right: dark hull, bronze ram, a bank of oars, furled sail."""
    hull = "#2a1e1c" if not night else "#0e0a0c"
    g = [f'<g transform="translate({x:.1f},{y:.1f}) scale({s * face:.3f},{s:.3f})">']
    g.append(f'<path d="M-110,-14 C-104,-2 -90,6 -70,8 L80,8 C96,6 104,0 112,-8 L118,-6 L108,4 L124,8 L104,12 L-80,12 C-100,10 -112,0 -118,-20 Z" fill="{hull}"/>')
    g.append('<path d="M-104,-12 L106,-12 L104,-4 L-100,-4 Z" fill="#6b3a2a"/>')
    g.append('<path d="M108,4 L128,6 L108,10 Z" fill="#c99a3a"/>')                         # the bronze ram
    g.append('<circle cx="96" cy="-2" r="3" fill="#f0e6d0"/><circle cx="97" cy="-2" r="1.5" fill="#1a1010"/>')
    g.append('<path d="M-118,-20 C-124,-34 -116,-44 -106,-40" stroke="#2a1e1c" stroke-width="5" fill="none"/>')   # stern post
    g.append('<line x1="0" y1="-12" x2="0" y2="-96" stroke="#3a2a24" stroke-width="4"/>')
    g.append('<line x1="-46" y1="-88" x2="46" y2="-88" stroke="#3a2a24" stroke-width="3"/>')
    g.append('<path d="M-44,-86 L44,-86 L40,-74 L-40,-74 Z" fill="#e8dcc4"/>')
    ph = t * 3.0 if row else 0.25
    for k in range(14):
        ox = -86 + k * 13
        a = math.sin(ph * 6.283 + k * 0.15)
        g.append(f'<line x1="{ox}" y1="4" x2="{ox - 6 - 8 * a:.1f}" y2="{26 + 3 * a:.1f}" stroke="#4a3228" stroke-width="2.5"/>')
    if lantern:
        g.append(f'<circle cx="-112" cy="-44" r="5" fill="#ffd27a" opacity="{0.7 + 0.3 * math.sin(t * 9):.2f}"/>'
                 '<circle cx="-112" cy="-44" r="16" fill="#ffb84a" opacity="0.25"/>')
    g.append("</g>")
    d.add("".join(g))


def surge_tongue(d: Doc, t, path_pts, p, night=True):
    """A pyroclastic surge pouring down a flank along path_pts; p 0..1 how far it has run."""
    if p <= 0:
        return
    R = random.Random(int(path_pts[-1][0]))
    n = 40
    segs = [(a, b) for a, b in zip(path_pts, path_pts[1:])]
    total = sum(math.dist(a, b) for a, b in segs)

    def at(u):
        s = u * total
        for a, b in segs:
            L = math.dist(a, b)
            if s <= L:
                f = s / L
                return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
            s -= L
        return segs[-1][1]
    cols = ("#b8a49a", "#8a7672", "#5e504e", "#43393a")
    L, Rr = [], []
    m = 30
    for i in range(m + 1):
        u = (i / m) * p
        x, y = at(u)
        x2, y2 = at(min(1.0, u + 0.01))
        dx, dy = x2 - x, y2 - y
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln, dx / ln
        w = (10 + 80 * u) * (1 + 0.1 * math.sin(t * 2 + i))
        L.append((x + nx * w, y + ny * w))
        Rr.append((x - nx * w, y - ny * w))
    fx, fy = at(p)
    body = L + [(fx + 30, fy + 10)] + Rr[::-1]
    d.add(f'<path d="{smooth(body, True, 0.4)}" fill="{d.lin([(0, "#8a7670", 1), (1, "#4e4244", 1)])}" filter="url(#blur3)"/>')
    for i in range(n // 2, n, 2):
        u = (i / n) * p
        x, y = at(u)
        r = (14 + 40 * u) * (1 + 0.08 * math.sin(t * 3 + i))
        billow(d, x + R.uniform(-20, 20) * u, y - r * 0.55 + 3 * math.sin(t * 2 + i), r, 0.55, cols)
    d.ellipse(fx, fy, 90, 34, "#ff7a2f", f'opacity="{0.45 + 0.15 * math.sin(t * 6):.2f}" filter="url(#blur8)"')
    d.ellipse(fx, fy + 6, 50, 14, "#ffc06a", f'opacity="{0.5 + 0.2 * math.sin(t * 9):.2f}" filter="url(#blur3)"')


def bay(d: Doc, t, *, tod="day", col=0.0, canopy=1.0, collapse=0.0, fall=0.0, dark=0.0, surge=(0.0, 0.0),
        buried=0.0, vines=0.0, crater=False, modern=False, glow=0.0, ships=(), lights=0.0, lightning_at=(),
        ash=None, smoke=0.0, shake=0.0, flash=None, headland_on=True, sun=True, plain_towns=True):
    """col: the eruption column (0..1 grows it); fall: ash raining on the plain downwind; dark: the ash cloud's
    gloom; surge: (to Herculaneum, to Pompeii) progress 0..1; buried: the land under ash; vines: farms back on
    top; ships: [(x, y, scale, rowing, lantern)]; lights: modern town lights at night 0..1."""
    night = tod == "night"
    ash = col * 0.8 if ash is None else ash
    if shake > 0:
        d.add(f'<g transform="translate({shake * 8 * math.sin(t * 53):.1f},{shake * 4 * math.sin(t * 41):.1f})">')
    _sky(d, tod, stars=1.0 if night else 0.0)
    _hills(d, tod, ash)
    sx, sy = SUMMIT
    if col > 0:
        d.ellipse(sx, sy + 30, 240, 170, d.rad([(0, "#ffcf6b", 0.8), (0.3, "#ff7a2f", 0.4), (1, "#ff3d1f", 0)]),
                  f'opacity="{0.6 + 0.3 * math.sin(t * 5.3) * math.sin(t * 2.1) + 0.3 * night:.2f}"')
        column(d, t, col, cx=sx, cy=sy + 20, scale=0.7, collapse=collapse, night=1.0 if night else 0.0, fallout=fall)
        lightning(d, t, lightning_at, cx=sx)
    if smoke > 0:
        for k in range(5):
            u = ((t * 0.12 + k / 5) % 1.0)
            d.circle(sx + u * 60 + 6 * math.sin(t + k), sy - 4 - u * 120, 8 + u * 22, "#f2efe9", f'opacity="{smoke * 0.35 * (1 - u):.2f}"')
    mountain(d, tod, col, crater or col > 0.3, modern, ash, vines, buried)
    _plain(d, tod, ash, buried, vines)
    if modern:
        R = random.Random(21)
        for i in range(520):
            x = R.uniform(200, 1900)
            yb = 712 if x > 1240 or x < 300 else 712 - 140 * clamp01(1 - abs(x - 780) / 520) * R.random()
            y = R.uniform(yb - 30, 714)
            if 700 < x < 880 and y < 560:
                continue
            c = mix(R.choice(["#e9e1d4", "#d8c8b0", "#c9b9a8", "#efe6d8"]), "#5a5060", 0.45 if tod == "dusk" else 0.0) if not night else "#2a2a34"
            d.rect(x, y, 4, 3, c)
            if night and R.random() < lights:
                d.rect(x, y, 3, 2, "#ffd27a", f'opacity="{0.7 + 0.3 * math.sin(t * 2 + i):.2f}"')
    elif plain_towns:
        with d.g("", 1 - buried):
            town(d, *SPOT["herculaneum"], n=14, tod=tod, seed=3, scale=1.1)
            town(d, *SPOT["pompeii"], n=26, walls=True, tod=tod, seed=4, amph=True, scale=1.35)
            town(d, *SPOT["stabiae"], n=12, tod=tod, seed=5, scale=1.0)
        if buried > 0:
            for k, (x, y) in enumerate((SPOT["herculaneum"], SPOT["pompeii"], SPOT["stabiae"])):
                d.ellipse(x, y - 4, 100, 16, mix("#9a918a", "#7f8f58", vines), f'opacity="{buried:.2f}"')
    if vines > 0 and not modern:
        with d.g("", vines):
            for x0 in range(1060, 1320, 40):
                for k in range(4):
                    d.line(x0, 684 + k * 5, x0 + 32, 684 + k * 5, "#3e5a2c", 2.5, 'stroke-dasharray="4 3"')
            for x0 in range(380, 560, 40):
                for k in range(3):
                    d.line(x0, 692 + k * 5, x0 + 32, 692 + k * 5, "#3e5a2c", 2.5, 'stroke-dasharray="4 3"')
            d.add('<rect x="1240" y="664" width="22" height="14" fill="#efdcc0"/><path d="M1236,664 L1251,654 L1266,664 Z" fill="#b8553f"/>')
    surge_tongue(d, t, [(sx - 30, sy + 30), (660, 450), (560, 600), (SPOT["herculaneum"][0], SPOT["herculaneum"][1] + 4)], surge[0])
    surge_tongue(d, t, [(sx + 30, sy + 30), (930, 450), (1070, 600), (SPOT["pompeii"][0], SPOT["pompeii"][1] + 6)], surge[1])
    if fall > 0:                                  # the ash curtain falling on Pompeii
        d.add(f'<path d="M860,170 L1990,130 L1990,712 L980,712 Z" fill="{d.lin([(0, "#3a2f33", 0.0), (0.3, "#3a2f33", 0.4 * fall), (1, "#3a2f33", 0.55 * fall)])}" filter="url(#blur20)"/>')
        R = random.Random(31)
        for i in range(int(160 * fall)):
            x = R.uniform(900, 1920)
            y0 = R.uniform(150, 650)
            y = 150 + (y0 - 150 + 180 * t) % 560
            d.line(x, y, x - 4, y + 14, "#d9cfc6", 1.6, 'opacity="0.5"')
    _sea(d, t, tod, ash, dark)
    if night:
        for (x, y) in (SPOT["herculaneum"], SPOT["pompeii"]):
            if col > 0:
                d.ellipse(x, COAST + 30, 40, 70, "#ff8a3a", 'opacity="0.12" filter="url(#blur20)"')
    if tod in ("day", "morning") and col == 0 and not modern:      # fishing boats on a calm sea
        for k, (bx, by, bs) in enumerate(((620, 790, 0.5), (1040, 760, 0.38), (1460, 820, 0.55), (300, 760, 0.35))):
            bx += 10 * t * (1 if k % 2 else -1)
            bob = 2 * math.sin(t * 1.4 + k)
            d.add(f'<g transform="translate({bx:.1f},{by + bob:.1f}) scale({bs})">'
                  '<path d="M-40,0 L40,0 C34,10 24,14 14,14 L-22,14 C-32,14 -38,8 -40,0 Z" fill="#5a3a2a"/>'
                  '<line x1="0" y1="0" x2="0" y2="-58" stroke="#3a2a24" stroke-width="3"/>'
                  '<path d="M2,-56 C30,-40 32,-16 2,-6 Z" fill="#f4ead6"/><path d="M2,-56 C14,-40 16,-18 2,-6 Z" fill="#e2d4b8"/></g>')
            d.ellipse(bx, by + 16 * bs + 2, 40 * bs, 3, "#ffffff", 'opacity="0.35"')
    for sh in ships:
        x, y, s, row, lan = sh
        galley(d, x, y, t, s, row, 1, lan, night)
    if headland_on:
        headland(d, tod)
    if dark > 0:
        d.rect(-20, -20, W + 40, H + 40, d.lin([(0, "#0d0a0e", 0.45 * dark), (0.45, "#0d0a0e", 0.7 * dark), (1, "#0d0a0e", 0.85 * dark)], 0, 0, 1, 0))
    if glow > 0 and col > 0:
        d.ellipse(sx, sy + 20, 300, 200, d.rad([(0, "#ff9a4a", 0.7), (0.4, "#ff5a1f", 0.25), (1, "#ff3d1f", 0)]), f'opacity="{glow:.2f}"')
    if surge[0] > 0 or surge[1] > 0:     # the surges glow through the gloom
        for k, (x, y) in enumerate((SPOT["herculaneum"], SPOT["pompeii"])):
            p = surge[k]
            if p > 0.6:
                d.ellipse(x, y - 10, 120 * p, 40, "#ff7a2f", f'opacity="{0.35 * p:.2f}" filter="url(#blur20)"')
    if flash is not None and t >= flash:
        d.rect(-20, -20, W + 40, H + 40, "#fff3dc", f'opacity="{0.5 * math.exp(-(t - flash) * 5):.3f}"')
    if shake > 0:
        d.add("</g>")
