"""Pompeii from street level: the forum temple, rooftops and walls, Vesuvius behind, a street of shops in front.
One view, many states (a clear morning, the eruption, raining pumice, the surge). Drawn by hand in code."""
from __future__ import annotations

import math
import random

from .animals import cart as _cart, dog as _dog, mule as _mule, near_shaft as _shaft
from .people import person as roman
from .svg import Doc, H, W, clamp01, mix, ramp, wave

CX, CY = 1150, 440                       # the crater
LIT, MID, SHD, DEEP = "#b8968a", "#867073", "#66565b", "#4f4247"
ROOF, ROOF_D, ROOF_L = "#c45a40", "#9b4231", "#d9775a"
PLAST, PLAST_S, RED = "#f3dcb8", "#d7b48c", "#a8362b"
HAZE = "#d9a27c"
STREET = 944                              # the pavement line


# ---------------------------------------------------------------- sky
def sky(d: Doc, ash=0.0, light="day", sun_on=True):
    """light: day (clear blue), morning (soft gold, low sun), dusk; `ash` blends in the eruption sky."""
    if light == "morning":
        stops = [(0, "#5f86b8", 1), (0.45, "#9fb8cf", 1), (0.75, "#f1cfa6", 1), (1, "#f8dcb4", 1)]
        sun = (300, 610, 26)
    elif light == "dusk":
        stops = [(0, "#2d3556", 1), (0.4, "#6a5a7a", 1), (0.72, "#d98b66", 1), (1, "#f2b27a", 1)]
        sun = None
    else:
        stops = [(0, "#4f86c6", 1), (0.5, "#8fb9e0", 1), (0.8, "#cfe1ee", 1), (1, "#e9eef0", 1)]
        sun = (330, 200, 34)
    d.rect(0, 0, W, H, d.lin(stops))
    if sun:
        x, y, r = sun
        d.circle(x, y, r * 9, d.rad([(0, "#fff4d6", 0.55), (0.5, "#ffe2a8", 0.15), (1, "#ffe2a8", 0)]))
        d.circle(x, y, r, "#fff8e6")
    R = random.Random(5)
    for i in range(7):                                   # fair-weather clouds
        x, y, s = R.uniform(-100, 1900), R.uniform(90, 420), R.uniform(0.6, 1.3)
        with d.g(f"translate({x:.0f},{y:.0f}) scale({s:.2f})", 0.85 * (1 - ash)):
            for dx, dy, r in ((0, 0, 40), (44, -14, 52), (96, 0, 40), (50, 10, 46), (-36, 10, 28), (130, 10, 26)):
                d.circle(dx, dy, r, "#ffffff")
            d.rect(-60, 10, 220, 30, "#ffffff", 'rx="15"')
            d.ellipse(50, 30, 110, 14, "#d9e4ee", 'opacity="0.8"')
    if ash > 0:
        with d.g("", ash):
            d.rect(0, 0, W, H, d.lin([(0, "#2b2830", 1), (0.3, "#4f4245", 1), (0.62, "#a06f58", 1),
                                      (0.85, "#dca37a", 1), (1, "#efc493", 1)]))
            if sun_on:
                d.circle(330, 200, 300, d.rad([(0, "#ffe3b3", 0.45), (0.5, "#f5b67f", 0.14), (1, "#f5b67f", 0)]))
                d.circle(330, 200, 30, "#fff0d2", 'opacity="0.7"')
            d.rect(0, 0, W, 700, d.lin([(0, "#1d1a1f", 0), (0.55, "#1d1a1f", 0.25), (1, "#1d1a1f", 0.55)], 0, 0, 1, 0))
    # far land: the Sorrento peninsula and the Lattari hills
    d.poly([(0, 640), (90, 612), (180, 600), (300, 618), (420, 640), (0, 650)], mix("#8fa0b4", "#8b6a72", ash), 'opacity="0.75"')
    d.poly([(1380, 640), (1500, 590), (1610, 575), (1720, 588), (1840, 560), (1920, 570), (1920, 660), (1380, 660)],
           mix("#90a3b0", "#7a6266", ash), 'opacity="0.6"')


def birds(d: Doc, t, n=11, x0=620, y0=380, flee=0.0):
    R = random.Random(11)
    for i in range(n):
        x, y, s = x0 + R.uniform(-140, 160), y0 + R.uniform(-80, 60), R.uniform(5, 10)
        x -= flee * t * R.uniform(40, 70)
        y -= flee * t * 6
        f = s * (0.4 + 0.6 * abs(wave(t, 3 + R.random(), i)))
        d.add(f'<path d="M{x - s:.0f},{y:.0f} Q{x - s / 2:.0f},{y - f:.0f} {x:.0f},{y:.0f} Q{x + s / 2:.0f},{y - f:.0f} '
              f'{x + s:.0f},{y:.0f}" stroke="#2a2326" stroke-width="2" fill="none" stroke-linecap="round"/>')


# ---------------------------------------------------------------- the eruption column
def billow(d: Doc, x, y, r, light=1.0, cols=(LIT, MID, SHD, DEEP)):
    lit, mid, shd, deep = cols
    cid = d.clip(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}"/>')
    d.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{mix(mid, lit, 0.55 * light)}"/>')
    d.add(f'<g clip-path="{cid}">'
          f'<circle cx="{x + r * 0.16:.1f}" cy="{y + r * 0.2:.1f}" r="{r * 0.95:.1f}" fill="{mix(shd, mid, 0.6 * light)}"/>'
          f'<circle cx="{x + r * 0.32:.1f}" cy="{y + r * 0.55:.1f}" r="{r * 0.8:.1f}" fill="{mix(deep, shd, 0.5 * light)}"/></g>')


def column(d: Doc, t, grow=1.0, cx=CX, cy=CY, scale=1.0, collapse=0.0, night=0.0, fallout=1.0):
    """The Plinian column: a trunk of billows and a canopy spreading downwind (to the right).
    grow 0..1 scales it up from the crater; collapse 0..1 slumps the canopy and fattens the base."""
    if grow <= 0:
        return
    R = random.Random(79)
    cols = tuple(mix(c, "#2a2228", night * 0.6) for c in (LIT, MID, SHD, DEEP))
    # ash falling out of the canopy downwind
    with d.g("", clamp01((grow - 0.3) / 0.5) * fallout):
        for i in range(120):
            x = cx + 30 + R.uniform(0, 800) * scale
            top = cy - R.uniform(120, 200) * scale
            d.line(x, top, x - 70, top + R.uniform(380, 520) * scale, "#4a3d40", R.uniform(2, 7),
                   f'opacity="{R.uniform(0.04, 0.12):.2f}"')
        d.add(f'<path d="M{cx + 50},{cy - 140 * scale} L{cx + 1500},{cy - 180 * scale} L{cx + 1500},{cy + 320} L{cx + 200},{cy + 320} Z" '
              f'fill="{d.lin([(0, "#3a2f33", 0.45), (1, "#3a2f33", 0.05)])}" filter="url(#blur20)"/>')
    s = grow * scale
    with d.g(f"translate({cx},{cy + 10}) scale({s:.4f}) translate({-cx},{-cy - 10})"):
        k = [0]

        def b(x, y, r, light):
            k[0] += 1
            i = k[0]
            x += 7 * math.sin(0.45 * t + i * 1.7) + 4 * t * (y < cy - 140)
            y += 4 * math.sin(0.6 * t + i * 2.3)
            r *= 1 + 0.045 * math.sin(0.8 * t + i * 0.9)
            billow(d, x, y, r, light, cols)
        d.add(f'<path d="M{cx - 40},{cy} C{cx - 60},{cy - 120} {cx - 90},{cy - 200} {cx - 120},{cy - 260} L{cx + 150},{cy - 260} '
              f'C{cx + 100},{cy - 200} {cx + 60},{cy - 120} {cx + 40},{cy} Z" fill="{cols[2]}"/>')
        for j in range(12):
            u = j / 11
            b(cx + R.uniform(-1, 1) * (30 + u * 80) * 0.5 + u * 20, cy - 20 - u * 220 + R.uniform(-6, 6),
              34 + u * 40, 0.5 + 0.35 * u)
        d.ellipse(cx, cy - 18, 60, 40, "#ff9a4a", f'opacity="{0.45 * (1 - night * 0.2):.2f}" filter="url(#blur8)"')
        drop = collapse * 170
        d.ellipse(cx + 90, cy - 225 + drop, 560, 120 - collapse * 30, cols[2], 'filter="url(#blur20)"')
        pts = []
        for i in range(54):
            a = R.uniform(-0.75, 1.0)
            x = cx + 40 + a * 500
            y = cy - 275 + R.uniform(-65, 50) + (a ** 2) * 85 + drop * (0.6 + 0.4 * abs(a))
            r = R.uniform(70, 125) * (1 - 0.32 * abs(a)) * (1 - collapse * 0.25)
            pts.append((y, x, r))
        for y, x, r in sorted(pts, key=lambda p: -p[0]):
            b(x, y, r, max(0.2, min(1.0, 1.15 - (x - cx + 200) / 900)))


def lightning(d: Doc, t, times, cx=CX, s=1.0):
    bolts = ([(cx - 120, 205), (cx - 104, 246), (cx - 132, 268), (cx - 110, 318), (cx - 124, 340)],
             [(cx + 300, 190), (cx + 286, 232), (cx + 314, 252), (cx + 292, 300)],
             [(cx + 80, 150), (cx + 96, 190), (cx + 70, 214), (cx + 88, 262)])
    for k, (a, b) in enumerate(times):
        if a <= t < b:
            pts = bolts[k % 3]
            dd = "M" + " L".join(f"{CX + (x - CX) * s:.0f},{y * s + (1 - s) * CY:.0f}" for x, y in pts)
            d.add(f'<path d="{dd}" stroke="#ffe9b0" stroke-width="9" fill="none" opacity="0.3" filter="url(#blur3)"/>')
            d.add(f'<path d="{dd}" stroke="#fff6da" stroke-width="3" fill="none" stroke-linejoin="round"/>')


# ---------------------------------------------------------------- the mountain
def vesuvius(d: Doc, erupting=1.0, ash=0.0):
    R = random.Random(62)
    d.rect(380, 680, 1000, 110, mix("#7f8f58", "#6f6a5c", erupting * 0.6))        # the coastal plain behind the cone
    g1, g2 = mix("#6f8a55", "#6d7a62", erupting), mix("#4e6a40", "#4c5a49", erupting)
    r1, r2 = mix("#3f5a3a", "#3f4344", erupting), mix("#304a30", "#2e3335", erupting)
    d.poly([(600, 700), (760, 610), (880, 560), (960, 548), (1010, 560), (1060, 590), (1120, 640), (1160, 700)],
           mix("#5e7650", "#56604f", erupting))
    d.poly([(760, 610), (880, 560), (960, 548), (940, 575), (860, 600), (790, 630)], mix("#7a9264", "#6b7560", erupting))
    d.poly([(640, 760), (820, 690), (960, 620), (1060, 540), (1120, 468), (1136, 440), (1166, 440), (1150, 520),
            (1110, 620), (1040, 700), (960, 760)], d.lin([(0, g1, 1), (1, g2, 1)], 0, 0, 1, 1))
    d.poly([(1136, 440), (1166, 440), (1200, 470), (1280, 540), (1420, 610), (1580, 660), (1760, 700), (1920, 718),
            (1920, 780), (960, 780), (1040, 700), (1110, 620), (1150, 520)], d.lin([(0, r1, 1), (1, r2, 1)], 0, 0, 1, 0))
    for k in range(13):
        u = (k + R.uniform(-0.3, 0.3)) / 12
        y0 = R.uniform(480, 540)
        half = 0.18 + (y0 - 440) / 330 * 0.9
        x0 = 1150 + (u - 0.5) * 2 * (y0 - 440) * half * 1.6
        L = R.uniform(60, 170)
        x1, y1 = x0 + (x0 - 1150) * L / max(60, y0 - 440) * 0.9, y0 + L
        lit = x0 < 1150
        q = R.uniform(-12, 12)
        d.add(f'<path d="M{x0:.0f},{y0:.0f} Q{(x0 + x1) / 2 + q:.0f},{(y0 + y1) / 2:.0f} {x1:.0f},{y1:.0f}" '
              f'stroke="{"#3d4a3b" if lit else "#232729"}" stroke-width="{R.uniform(2.5, 4.5):.1f}" fill="none" '
              f'opacity="0.55" stroke-linecap="round"/>')
    if erupting > 0:
        d.add(f'<path d="M1134,442 Q1150,432 1168,442 L1162,450 L1140,450 Z" fill="#ff8f3d" opacity="{erupting:.2f}"/>')
    for cx_, cy_, n in ((760, 705, 26), (900, 700, 22), (1330, 640, 18), (1520, 690, 26), (1700, 716, 20), (1060, 640, 12)):
        for i in range(n):
            x, y, r = cx_ + R.uniform(-80, 80), cy_ + R.uniform(-22, 22), R.uniform(8, 15)
            d.add(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.0f}" fill="#2f4630"/>'
                  f'<circle cx="{x - r * 0.3:.0f}" cy="{y - r * 0.3:.0f}" r="{r * 0.6:.0f}" fill="#4a6a45"/>')
    for px, py, pw, ph, sk in ((930, 676, 100, 34, -22), (800, 724, 130, 30, -16), (1290, 640, 90, 30, 22),
                               (1440, 676, 110, 30, 26), (1010, 610, 70, 26, -18), (1200, 600, 60, 24, 16)):
        d.poly([(px, py + ph), (px + pw, py + ph), (px + pw + sk, py), (px + sk, py)], "#71804c", 'opacity="0.6"')
        for k in range(6):
            yy = py + 6 + k * (ph - 10) / 5
            f = (yy - py) / ph
            d.add(f'<line x1="{px + sk * (1 - f) + 4:.0f}" y1="{yy:.0f}" x2="{px + pw + sk * (1 - f) - 4:.0f}" y2="{yy:.0f}" '
                  f'stroke="#4c6234" stroke-width="2.5" stroke-dasharray="5 4"/>')
    for vx, vy in ((1010, 600), (870, 680), (1290, 590), (1440, 650)):
        d.add(f'<rect x="{vx}" y="{vy}" width="26" height="14" fill="#efdcc0"/><rect x="{vx + 18}" y="{vy}" width="8" height="14" fill="#cdb594"/>'
              f'<path d="M{vx - 3},{vy} L{vx + 13},{vy - 8} L{vx + 29},{vy} Z" fill="#b8553f"/>')
    d.add('<path d="M1040,600 C1000,640 1060,660 1010,700 C970,730 1020,750 980,780" stroke="#c7a57c" stroke-width="5" fill="none" opacity="0.7"/>')
    if ash > 0:                                            # a grey dusting over everything
        d.poly([(600, 700), (760, 610), (960, 548), (1136, 440), (1166, 440), (1420, 610), (1920, 718), (1920, 780), (640, 780)],
               "#8a8180", f'opacity="{0.35 * ash:.2f}"')


def wisp(d: Doc, t, amount=1.0):
    """A thin thread of steam from the summit (a quiet mountain)."""
    for k in range(5):
        u = ((t * 0.12 + k / 5) % 1.0)
        d.circle(1150 + u * 60 + 6 * math.sin(t + k), 436 - u * 120, 8 + u * 22, "#f2efe9",
                 f'opacity="{amount * 0.35 * (1 - u):.2f}"')


# ---------------------------------------------------------------- bay, plain, town
def bay(d: Doc, t, ash=0.0, ships=True):
    R = random.Random(3)
    d.add(f'<path d="M0,646 L640,646 C600,690 570,720 540,780 L0,780 Z" '
          f'fill="{d.lin([(0, mix("#9cc3dc", "#e4a37a", ash), 1), (0.3, mix("#5f93b8", "#a07a82", ash), 1), (1, mix("#2f5f86", "#3a4a68", ash), 1)])}"/>')
    for i in range(26):
        y = 656 + i * 4.6
        x = (R.uniform(0, 480) + 8 * math.sin(t * 0.7 + i)) % 520
        d.add(f'<rect x="{x:.0f}" y="{y:.0f}" width="{R.uniform(30, 160):.0f}" height="1.8" rx="1" fill="#ffe0bb" '
              f'opacity="{0.5 - i * 0.017:.2f}"/>')
    if ships:
        for k, (sx, sy, s) in enumerate(((120, 700, 1.0), (300, 676, 0.6), (420, 690, 0.75))):
            sx += 6 * t * (k + 1) * 0.3
            sy += 1.5 * math.sin(t * 1.2 + k)
            d.add(f'<g transform="translate({sx:.1f},{sy:.1f}) scale({s})">'
                  '<path d="M-48,0 L48,0 C40,12 30,16 20,16 L-30,16 C-40,16 -46,10 -48,0 Z" fill="#3a2c2a"/>'
                  '<path d="M-40,2 L44,2" stroke="#6b4a3a" stroke-width="3"/>'
                  '<line x1="0" y1="0" x2="0" y2="-62" stroke="#3a2c2a" stroke-width="3"/>'
                  '<path d="M-26,-56 L26,-56 L22,-14 L-22,-14 Z" fill="#efe1c8"/><path d="M8,-56 L26,-56 L22,-14 L8,-14 Z" fill="#d6c3a2"/>'
                  + "".join(f'<line x1="{-36 + j * 9}" y1="10" x2="{-44 + j * 9}" y2="26" stroke="#3a2c2a" stroke-width="2"/>'
                            for j in range(8)) + '</g>')


def cypress(d, x, y, h):
    d.add(f'<path d="M{x},{y} C{x - h * 0.16},{y - h * 0.55} {x - h * 0.05},{y - h} {x},{y - h} C{x + h * 0.05},{y - h} '
          f'{x + h * 0.16},{y - h * 0.55} {x},{y} Z" fill="#2a3f2c"/>')
    d.add(f'<path d="M{x},{y} C{x - h * 0.12},{y - h * 0.55} {x - h * 0.04},{y - h * 0.95} {x},{y - h} L{x},{y} Z" fill="#3f5c3c"/>')


def stone_pine(d, x, y, h):
    d.add(f'<path d="M{x - 3},{y} L{x - 2},{y - h * 0.7} L{x + 2},{y - h * 0.7} L{x + 3},{y} Z" fill="#5a3f30"/>')
    d.ellipse(x, y - h * 0.78, h * 0.5, h * 0.2, "#2c432d")
    d.ellipse(x - h * 0.08, y - h * 0.84, h * 0.38, h * 0.12, "#48663f")


def plain(d: Doc, ash=0.0):
    R = random.Random(8)
    fields = ["#a39a5a", "#8d9a55", "#b5a464", "#7d8c4d", "#9aa760", "#c2ae6c"]
    x = 0
    while x < W:
        w = R.uniform(120, 260)
        d.add(f'<path d="M{x:.0f},760 L{x + w:.0f},760 L{x + w + 40:.0f},830 L{x - 30:.0f},830 Z" fill="{R.choice(fields)}"/>')
        x += w
    d.rect(0, 758, W, 6, "#6c7a45", 'opacity="0.6"')
    d.add('<path d="M560,790 C760,770 900,800 1100,782 C1300,766 1500,792 1920,776" stroke="#6f8fa8" stroke-width="9" fill="none"/>'
          '<path d="M560,788 C760,768 900,798 1100,780 C1300,764 1500,790 1920,774" stroke="#a9c3d3" stroke-width="2" fill="none" opacity="0.7"/>')
    for x in (40, 75, 520, 548, 1360, 1395, 1795, 1830, 1880):
        cypress(d, x, 800, R.uniform(70, 100))
    for x in (240, 700, 1500, 1660):
        stone_pine(d, x, 805, R.uniform(80, 100))
    d.rect(0, 560, W, 300, d.lin([(0, HAZE, 0), (1, HAZE, 0.22 * (0.4 + 0.6 * ash))]))
    if ash > 0:
        d.rect(0, 756, W, 80, "#8a8180", f'opacity="{0.3 * ash:.2f}"')


def roof(d, x, y, w, h, hip=True, sag=0.0):
    """A tiled roof. sag 0..1 bows it in; at 1 it has fallen through."""
    if sag >= 1:
        return
    dy = sag * h * 1.4
    mid = y - h + dy
    d.poly([(x - 8, y), (x + w * 0.18, mid), (x + w * 0.82, mid), (x + w + 8, y)] if hip else
           [(x - 8, y), (x + w / 2, mid), (x + w + 8, y)], ROOF)
    d.poly([(x + w * 0.6, mid), (x + w * 0.82, mid), (x + w + 8, y), (x + w * 0.66, y)] if hip else
           [(x + w / 2, mid), (x + w + 8, y), (x + w / 2 + 6, y)], ROOF_D)
    for k in range(1, int(w / 9)):
        tx = x - 6 + k * 9
        d.add(f'<line x1="{tx:.0f}" y1="{y - 1:.0f}" x2="{tx + (x + w / 2 - tx) * 0.25:.0f}" y2="{mid + h * 0.2:.0f}" '
              f'stroke="{ROOF_D}" stroke-width="1.4" opacity="0.6"/>')
    d.line(x - 8, y, x + w + 8, y, ROOF_L, 3)


def temple(d, x, y, w=380, cracks=0.0, scaffold=0.0):
    """The Temple of Jupiter at the end of the forum."""
    d.poly([(x - 30, y + 210), (x + w + 30, y + 210), (x + w + 30, y + 170), (x - 30, y + 170)], PLAST_S)
    for k in range(5):
        d.rect(x - 24 + k * 6, y + 172 + k * 7, w + 48 - k * 12, 7, mix(PLAST, PLAST_S, k / 5))
    d.rect(x - 14, y + 152, w + 28, 20, PLAST)
    n = 6
    for i in range(n):
        cx = x + 22 + i * (w - 44) / (n - 1)
        d.rect(cx - 14, y + 44, 28, 108, PLAST)
        for f in (-8, -2, 4):
            d.line(cx + f, y + 48, cx + f, y + 148, PLAST_S, 1.6)
        d.rect(cx + 6, y + 44, 8, 108, PLAST_S, 'opacity="0.8"')
        d.poly([(cx - 20, y + 44), (cx + 20, y + 44), (cx + 16, y + 34), (cx - 16, y + 34)], PLAST)
        d.rect(cx - 18, y + 150, 36, 6, PLAST_S)
    d.rect(x - 18, y + 8, w + 36, 26, PLAST)
    d.rect(x - 18, y + 28, w + 36, 6, PLAST_S)
    for k in range(int((w + 36) / 14)):
        d.rect(x - 14 + k * 14, y + 12, 7, 8, PLAST_S, 'opacity="0.7"')
    d.poly([(x - 30, y + 8), (x + w / 2, y - 56), (x + w + 30, y + 8)], PLAST)
    d.poly([(x - 6, y + 2), (x + w / 2, y - 42), (x + w + 6, y + 2)], PLAST_S)
    d.poly([(x + w / 2 - 50, y + 2), (x + w / 2, y - 22), (x + w / 2 + 50, y + 2)], "#c9a37b")
    d.rect(x + 30, y + 44, w - 60, 108, "#8c6a52", 'opacity="0.35"')
    if cracks > 0:
        crack(d, [(x + w * 0.42, y - 30), (x + w * 0.46, y - 6), (x + w * 0.41, y + 12), (x + w * 0.47, y + 30)], cracks)
        crack(d, [(x + 22 + (w - 44) * 0.6 - 4, y + 50), (x + 22 + (w - 44) * 0.6 + 6, y + 84), (x + 22 + (w - 44) * 0.6 - 3, y + 120)], cracks)
    if scaffold > 0:
        scaffolding(d, x + w - 70, y + 152, 130, 200, scaffold)


def crack(d, pts, u):
    n = max(2, int(round(len(pts) * min(1.0, u) + 0.5)))
    p = pts[:n]
    dd = "M" + " L".join(f"{a:.0f},{b:.0f}" for a, b in p)
    d.add(f'<path d="{dd}" stroke="#4a3328" stroke-width="3.2" fill="none" stroke-linejoin="round" stroke-linecap="round"/>')
    d.add(f'<path d="{dd}" stroke="#fff3de" stroke-width="1.2" fill="none" transform="translate(2,1)" opacity="0.7"/>')


def scaffolding(d, x, base, w, h, u):
    """Wooden poles and planks, rising as u goes 0..1."""
    hh = h * min(1.0, u)
    col = "#8a5c3a"
    for k in range(3):
        px = x + k * w / 2
        d.rect(px - 3, base - hh, 6, hh, col)
    for j in range(1, 4):
        py = base - j * h / 3.4
        if py > base - hh:
            d.rect(x - 10, py - 5, w + 20, 7, "#a8744c")
            d.line(x, py + 2, x + w / 2, py - h / 3.4 + 4, "#6e4529", 3)
    if u > 0.6:
        d.add(f'<path d="M{x + w * 0.7:.0f},{base - h / 3.4 - 5:.0f} l-10,-30 l16,0 z" fill="#c99a6b"/>')


def far_town(d: Doc, collapse=0.0, pile=0.0):
    R = random.Random(16)
    d.rect(0, 830, W, 60, "#cfa47a")
    for x in range(0, 1920, 22):
        d.rect(x, 824, 14, 10, "#cfa47a")
    for tx in (150, 560, 1350, 1760):
        d.add(f'<rect x="{tx}" y="796" width="54" height="94" fill="#d9b289"/><rect x="{tx + 40}" y="796" width="14" height="94" fill="#bf9670"/>'
              f'<rect x="{tx + 18}" y="816" width="12" height="20" rx="6" fill="#7a5640"/>'
              + "".join(f'<rect x="{tx + k * 14}" y="788" width="9" height="10" fill="#d9b289"/>' for k in range(4)))
    d.add('<path d="M1560,840 Q1700,792 1880,840 L1880,880 L1560,880 Z" fill="#dcb68c"/>')
    for k in range(14):
        ax = 1580 + k * 21
        d.add(f'<path d="M{ax},876 L{ax},858 Q{ax + 7},849 {ax + 14},858 L{ax + 14},876 Z" fill="#9c7556"/>')
    d.rect(1560, 836, 320, 6, "#ecd0aa")
    for i in range(16):
        x = R.uniform(40, 1820)
        w, h, rh = R.uniform(70, 130), R.uniform(30, 50), R.uniform(16, 24)
        sag = clamp01((collapse - (i % 5) * 0.12) / 0.4)
        if 820 < x < 1260:
            continue
        d.rect(x, 868 - h, w, h, PLAST)
        d.rect(x + w - 10, 868 - h, 10, h, PLAST_S)
        roof(d, x, 868 - h, w, rh, sag=sag)
        if 0 < sag < 1:
            d.ellipse(x + w / 2, 868 - h - 6, w * 0.6, 18, "#d9d0c8", f'opacity="{0.6 * math.sin(sag * math.pi):.2f}" filter="url(#blur8)"')


def forum(d: Doc, cracks=0.0, scaffold=0.0, collapse=0.0):
    temple(d, 770, 660, cracks=cracks, scaffold=scaffold)
    for side, x0 in ((-1, 760), (1, 1170)):
        for k in range(7):
            cx = x0 + side * (20 + k * 30)
            d.rect(cx - 6, 804, 12, 62, PLAST)
            d.rect(cx + 2, 804, 4, 62, PLAST_S)
        xa, xb = sorted((x0, x0 + side * 220))
        d.rect(xa, 794, xb - xa, 12, PLAST)
        roof(d, xa, 794, xb - xa, 14, sag=clamp01((collapse - 0.3) / 0.4))
    for sx in (720, 1220):
        d.add(f'<rect x="{sx - 12}" y="836" width="24" height="30" fill="{PLAST_S}"/><rect x="{sx - 6}" y="804" width="12" height="32" rx="5" fill="#8a8a7c"/>'
              f'<circle cx="{sx}" cy="800" r="6" fill="#8a8a7c"/>')
    d.rect(0, 780, W, 110, HAZE, 'opacity="0.10"')


# ---------------------------------------------------------------- the street
def road(d: Doc):
    R = random.Random(30)
    d.rect(0, 890, W, 190, d.lin([(0, "#b38a62", 1), (1, "#8e6a4b", 1)]))
    for row in range(5):
        y = 960 + row * 22
        off = (row % 2) * 30
        for x in range(-60 + off, W, 60):
            d.add(f'<path d="M{x + 3},{y} L{x + 56},{y} L{x + 58},{y + 18} L{x + 1},{y + 18} Z" '
                  f'fill="{R.choice(["#7d6250", "#86695a", "#73594a"])}"/>')
    d.rect(0, 944, W, 16, "#cfae84")
    d.rect(0, 958, W, 4, "#6a4f3e")
    d.rect(0, 1010, W, 3, "#5c4536", 'opacity="0.6"')
    d.rect(0, 1044, W, 3, "#5c4536", 'opacity="0.6"')
    for k in range(3):
        sx = 1040 + k * 70
        d.ellipse(sx, 1030, 26, 11, "#c4a27c")
        d.ellipse(sx, 1026, 26, 9, "#dcbd94")


def shopfront(d: Doc, x, w, h=150, awning=("#c9463a", "#f1e3cc"), kind="shop", t=0.0, sag=0.0, cracks=0.0, open_=1.0):
    y = STREET - h
    # a tiled roof over the front (it caves in under the pumice)
    if sag < 1:
        dy = sag * 40
        d.poly([(x - 10, y + 2), (x + 14, y - 22 + dy), (x + w - 14, y - 22 + dy), (x + w + 10, y + 2)], ROOF)
        d.poly([(x + w * 0.6, y - 22 + dy), (x + w - 14, y - 22 + dy), (x + w + 10, y + 2), (x + w * 0.62, y + 2)], ROOF_D)
        d.line(x - 10, y + 2, x + w + 10, y + 2, ROOF_L, 3)
    d.rect(x, y, w, h, PLAST)
    d.rect(x, STREET - 46, w, 46, RED)
    d.rect(x, STREET - 48, w, 4, "#6e2018")
    d.rect(x + w - 14, y, 14, h, PLAST_S)
    for k in range(int(w / 70)):
        wx = x + 22 + k * 70
        d.add(f'<rect x="{wx}" y="{y + 18}" width="22" height="28" fill="#5b3a2c"/><rect x="{wx - 9}" y="{y + 18}" width="9" height="28" fill="#2f6a73"/>'
              f'<rect x="{wx + 22}" y="{y + 18}" width="9" height="28" fill="#2f6a73"/>')
    d.rect(x - 6, y + 56, w + 12, 6, "#6b4a33")
    for k in range(int(w / 12) + 1):
        d.rect(x - 4 + k * 12, y + 40, 3, 16, "#7c5a3e")
    d.rect(x - 6, y + 38, w + 12, 4, "#7c5a3e")
    for k in range(2):
        px = x + 30 + k * (w - 60)
        d.add(f'<rect x="{px - 7}" y="{y + 28}" width="14" height="12" fill="#b0573d"/><circle cx="{px}" cy="{y + 24}" r="10" fill="#4e7a43"/>'
              f'<circle cx="{px - 4}" cy="{y + 21}" r="5" fill="#6c9a58"/>')
    ox, ow = x + 18, w - 50
    d.rect(ox, STREET - 86, ow, 86, "#3d2a22")
    if kind == "bar":                         # a thermopolium: an L-shaped marble counter with jars sunk in it
        d.rect(ox, STREET - 34, ow, 34, "#e9e1d3")
        d.rect(ox, STREET - 34, ow, 5, "#f8f2e6")
        for k in range(3):
            jx = ox + 30 + k * (ow - 60) / 2
            d.ellipse(jx, STREET - 32, 16, 5, "#5a3a2a")
            d.ellipse(jx, STREET - 33, 13, 3.5, "#2a1a14")
        for k in range(int(ow / 40)):            # painted panels on the counter front
            d.rect(ox + 8 + k * 40, STREET - 24, 30, 16, "#c9463a" if k % 2 else "#e0a64a", 'opacity="0.7"')
    else:
        d.rect(ox, STREET - 30, ow, 30, PLAST_S)
    if open_ < 1:                               # wooden shutters going up
        d.rect(ox, STREET - 86, ow * (1 - open_), 86, "#6b4a33")
        for k in range(int(ow * (1 - open_) / 16)):
            d.line(ox + 8 + k * 16, STREET - 84, ox + 8 + k * 16, STREET - 2, "#5a3d2a", 2)
    stripes = 8
    for k in range(stripes):
        sw = (ow + 24) / stripes
        d.add(f'<path d="M{ox - 12 + k * sw:.1f},{STREET - 104} L{ox - 12 + (k + 1) * sw:.1f},{STREET - 104} L{ox - 6 + (k + 1) * sw:.1f},{STREET - 84} '
              f'L{ox - 6 + k * sw:.1f},{STREET - 84} Z" fill="{awning[k % 2]}"/>')
    flap = 2 * math.sin(t * 2.3 + x)
    d.add(f'<path d="M{ox - 6},{STREET - 84} ' + " ".join(
        f"Q{ox - 6 + (k + 0.5) * (ow + 12) / 6:.0f},{STREET - 76 + flap:.1f} {ox - 6 + (k + 1) * (ow + 12) / 6:.0f},{STREET - 84}"
        for k in range(6)) + f'" fill="{awning[0]}"/>')
    if kind == "shop":
        for k in range(int(ow / 26)):
            axp = ox + 14 + k * 26
            d.add(f'<path d="M{axp - 6},{STREET - 30} C{axp - 10},{STREET - 46} {axp - 6},{STREET - 60} {axp},{STREET - 62} '
                  f'C{axp + 6},{STREET - 60} {axp + 10},{STREET - 46} {axp + 6},{STREET - 30} Z" fill="#c0724a"/>'
                  f'<rect x="{axp - 2}" y="{STREET - 68}" width="4" height="7" fill="#a85f3d"/>')
    elif kind == "bakery":
        for k in range(int(ow / 22)):
            d.add(f'<circle cx="{ox + 14 + k * 22}" cy="{STREET - 34}" r="9" fill="#b9763d"/>'
                  f'<path d="M{ox + 7 + k * 22},{STREET - 36} L{ox + 21 + k * 22},{STREET - 36}" stroke="#8a5328" stroke-width="1.5"/>')
        for k in range(2):
            mx = x + w + 30 + k * 56
            d.add(f'<path d="M{mx - 20},{STREET} L{mx - 14},{STREET - 50} L{mx + 14},{STREET - 50} L{mx + 20},{STREET} Z" fill="#6f6a63"/>'
                  f'<path d="M{mx - 14},{STREET - 50} C{mx - 14},{STREET - 74} {mx + 14},{STREET - 74} {mx + 14},{STREET - 50} Z" fill="#87827a"/>'
                  f'<rect x="{mx + 6}" y="{STREET - 50}" width="8" height="50" fill="#5b5650"/>')
        # smoke from the oven chimney
        for k in range(4):
            u = (t * 0.25 + k / 4) % 1
            d.circle(x + w - 40 + 20 * u + 4 * math.sin(t + k), y - 30 - 90 * u, 10 + 18 * u, "#efe9e2",
                     f'opacity="{0.4 * (1 - u):.2f}"')
    if cracks > 0:
        crack(d, [(x + w * 0.3, y + 4), (x + w * 0.34, y + 40), (x + w * 0.28, y + 62), (x + w * 0.33, y + 96)], cracks)


SHOPS = (dict(x=30, w=290, kind="shop"), dict(x=1470, w=300, awning=("#2f6a73", "#efe2cb"), kind="bakery"),
         dict(x=1790, w=200, awning=("#c9a23a", "#f1e3cc"), kind="bar"))
SPOTS = {"shop": (175, 830), "bakery": (1620, 830), "bar": (1880, 840), "temple": (960, 700), "summit": (1150, 440),
         "door": (175, 900)}


def fountain(d: Doc, t):
    d.add('<rect x="420" y="904" width="96" height="40" fill="#b9b2a6"/><rect x="420" y="904" width="96" height="6" fill="#d3ccc0"/>'
          '<rect x="458" y="862" width="22" height="46" fill="#a9a296"/><circle cx="469" cy="874" r="8" fill="#8f897e"/>')
    w = 1.5 * math.sin(t * 9)
    d.add(f'<path d="M469,880 C476,890 {478 + w:.1f},900 476,906" stroke="#9fd0e0" stroke-width="3" fill="none"/>'
          '<rect x="426" y="910" width="84" height="6" fill="#7fb6cc" opacity="0.8"/>')


# ---------------------------------------------------------------- people
WALKERS = (   # x, y, scale, speed (+ right), clothes ...
    dict(x=250, y=1012, s=0.6, kind="woman", cloth="#4d7a54", cloak="#b8863b", hood=True, carry="child", skin="#f0c8a8"),
    dict(x=280, y=1016, s=0.6, kind="man", child=True, cloth="#c9a23a", skin="#f0c8a8", hair="#6b4a2e"),
    dict(x=380, y=1004, s=0.62, kind="man", cloth="#3f6e8c", carry="bundle", skin="#e8b896"),
    dict(x=860, y=1006, s=0.62, kind="woman", cloth="#8a4f6e", cloak="#d9c9a8", carry="jar", skin="#d9a07a", hair="#4a3022", face=-1),
    dict(x=930, y=1016, s=0.64, kind="man", cloth="#d9cfbf", cloak="#a8553f", pillow=True, skin="#c48760", hair="#1e1816", face=-1),
    dict(x=1300, y=1008, s=0.62, kind="man", cloth="#6e5a8a", pillow=True, skin="#a8704e", face=1),
    dict(x=1360, y=1020, s=0.6, kind="woman", cloth="#a8553f", cloak="#e3d3b4", hood=True, skin="#e8b896", face=1),
)
CALM = (
    dict(x=-60, y=1010, s=0.62, kind="man", cloth="#d9cfbf", cloak="#a8553f", skin="#c48760", hair="#1e1816", v=30),
    dict(x=300, y=1004, s=0.6, kind="woman", cloth="#4d7a54", cloak="#b8863b", carry="jar", skin="#f0c8a8", v=24),
    dict(x=700, y=1016, s=0.62, kind="man", cloth="#3f6e8c", skin="#e8b896", v=-28, face=-1),
    dict(x=1180, y=1006, s=0.6, kind="woman", cloth="#8a4f6e", cloak="#d9c9a8", skin="#d9a07a", hair="#4a3022", v=-22, face=-1),
    dict(x=1550, y=1012, s=0.62, kind="man", cloth="#c9a23a", skin="#a8704e", v=-34, face=-1, carry="bundle"),
    dict(x=1650, y=1020, s=0.58, kind="man", child=True, cloth="#6e5a8a", skin="#f0c8a8", hair="#6b4a2e", v=40),
)


def people(d: Doc, t, mode="calm", cart=True, dog=True, speed=1.0, cart_x=440, dog_x=-120):
    """calm: an ordinary day, people strolling both ways; flee: everyone hurrying, carrying what they can."""
    if mode == "calm":
        for a in CALM:
            a = dict(a)
            v = a.pop("v")
            x, y = a.pop("x"), a.pop("y")
            xx = (x + v * t + 200) % (W + 400) - 200
            d.add(roman(xx, y, phase=math.sin(2 * math.pi * 1.2 * t + x), **a))
    elif mode in ("flee", "run"):
        k = 1.0 if mode == "flee" else 2.2
        for a in WALKERS:
            a = dict(a)
            x, y = a.pop("x"), a.pop("y")
            f = a.get("face", 1)
            if mode == "run":
                f = 1
                a["face"] = 1
            ph = a.pop("phase", 0) if "phase" in a else 0
            xx = x + f * 34 * k * speed * t
            if mode == "run":
                xx = (xx + 200) % (W + 400) - 200
            d.add(roman(xx, y, phase=math.sin(2 * math.pi * 1.5 * k * t + x), **a))
    if cart:
        cx = cart_x + 30 * speed * t
        d.add(_cart(cx, 1008, 0.6, wheel=math.degrees(30 * speed * t / (31 * 0.6))))
        d.add(_mule(cx + 168 * 0.6, 1008, 0.6, step=math.sin(2 * math.pi * 1.3 * t)))
        d.add(_shaft(cx, 1008, 0.6))
        d.add(roman(cx + 168 * 0.6 + 160 * 0.6, 1012, s=0.6, kind="man", cloth="#5a7a8c", cloak="#8a6a4a",
                    phase=math.sin(2 * math.pi * 1.5 * t + 0.6), skin="#c48760"))
    if dog:
        dx = dog_x + 150 * t
        if -200 < dx < W + 200:
            d.add(f'<g transform="translate(0,{-abs(math.sin(math.pi * 2.6 * t)) * 5:.1f})">')
            d.add(_dog(dx, 1024, 0.75, phase=math.sin(2 * math.pi * 2.6 * t)))
            d.add("</g>")


# ---------------------------------------------------------------- pumice
def pumice_rain(d: Doc, t, amount=1.0, x0=0, x1=W, top=-20, ground=1080, n=420, speed=1.0, size=1.0):
    if amount <= 0:
        return
    R = random.Random(7)
    span = ground - top
    for i in range(n):
        x, y0, r = R.uniform(x0, x1), R.uniform(0, span), R.uniform(1.4, 4.4) * size
        op = R.uniform(0.45, 0.9)
        if i > n * amount:
            continue
        v = (130 + r * 40) * speed
        y = top + (y0 + v * t) % span
        xx = x + 14 * ((y0 + v * t) % span) / v
        d.add(f'<line x1="{xx:.0f}" y1="{y:.0f}" x2="{xx + r * 1.2:.0f}" y2="{y - r * 4:.0f}" stroke="#d9cfc6" '
              f'stroke-width="{r * 0.6:.1f}" opacity="0.18"/>'
              f'<circle cx="{xx:.0f}" cy="{y:.0f}" r="{r:.1f}" fill="#e3d8cf" opacity="{op:.2f}"/>')


def pumice_pile(d: Doc, level, x0=-20, x1=W + 20):
    """A heap of grey-white pumice across the street up to `level` (y of its top surface)."""
    if level >= 1080:
        return
    R = random.Random(21)
    pts = [(x0, 1100)]
    x = x0
    while x <= x1:
        pts.append((x, level + 6 * math.sin(x * 0.013) + R.uniform(-4, 4)))
        x += 40
    pts.append((x1, 1100))
    dd = "M" + " L".join(f"{a:.0f},{b:.0f}" for a, b in pts) + " Z"
    d.add(f'<path d="{dd}" fill="{d.lin([(0, "#cfc6bd", 1), (0.2, "#b3aaa1", 1), (1, "#8f877f", 1)])}"/>')
    for i in range(int((x1 - x0) / 9)):
        x = R.uniform(x0, x1)
        y = R.uniform(level + 4, 1080)
        r = R.uniform(2, 6)
        d.circle(x, y, r, R.choice(["#ddd4cb", "#a49b92", "#c4bbb2", "#968e86"]), 'opacity="0.85"')
    d.line(x0, level + 2, x1, level + 2, "#e6ded6", 3, 'opacity="0.6"')


# ---------------------------------------------------------------- the surge
def surge_wall(d: Doc, t, u, night=1.0):
    """A pyroclastic surge rolling in from the left: a churning, ground-hugging cloud with a glowing base.
    u 0..1 carries its front from off-screen left to past the right edge."""
    if u <= 0:
        return
    R = random.Random(99)
    front = -400 + u * 2700
    body = d.lin([(0, "#5a4a4c", 1), (0.55, "#3a2e32", 1), (1, "#2a2024", 1)])
    d.add(f'<path d="M-40,1120 L-40,{-40 if u > 0.3 else 200} L{front - 380:.0f},{-40 if u > 0.3 else 200} '
          f'C{front - 200:.0f},120 {front - 80:.0f},500 {front - 60:.0f},1120 Z" fill="{body}"/>')
    cols = ("#8a7470", "#62524f", "#43373a", "#2e2528")
    for i in range(90):
        a = R.random()
        y = 1080 - a * 1150
        x = front - 120 - R.uniform(0, 520) - (1 - a) * 0 + a * 120 * 0 + 26 * math.sin(t * 1.3 + i)
        x -= max(0.0, (a - 0.35)) * 380                 # the front leans: the base runs ahead of the top
        r = R.uniform(70, 170) * (1 + 0.07 * math.sin(t * 2 + i))
        billow(d, x + 40 * t * 0, y + 12 * math.sin(t * 0.9 + i), r, 0.35 + 0.45 * a, cols)
    for i in range(14):                                 # glowing roots along the ground
        x = front - 80 - R.uniform(0, 1400)
        d.ellipse(x, 1060 + R.uniform(-20, 30), R.uniform(160, 300), 70, "#ff6a2a",
                  f'opacity="{0.3 + 0.15 * math.sin(t * 5 + i):.2f}" filter="url(#blur20)"')
    d.ellipse(front - 140, 1050, 260, 90, "#ffb45a", f'opacity="{0.35 + 0.1 * math.sin(t * 7):.2f}" filter="url(#blur20)"')


# ---------------------------------------------------------------- the whole view
def street(d: Doc, t, *, light="day", ash=0.0, erupt=0.0, col=0.0, collapse_col=0.0, lightning_at=(), flash=None,
           rain=0.0, dark=0.0, pile=0.0, roofs=0.0, mode="calm", cart=True, dog=True, speed=1.0, cart_x=440,
           dog_x=-120, cracks=0.0, scaffold=0.0, shake=0.0, surge=0.0, smoke=0.0, night=0.0, glow=0.0, flee_birds=0.0):
    """ash: eruption sky; erupt: the mountain's state (0 green and quiet, 1 erupting); col: column growth 0..1;
    rain: falling pumice 0..1; pile 0..1: pumice depth (1 = about 2.5 m); roofs 0..1: roofs caving in;
    dark 0..1: daylight blotted out; surge 0..1: the surge rolling over the town."""
    if shake > 0:
        d.add(f'<g transform="translate({shake * 9 * math.sin(t * 53):.1f},{shake * 5 * math.sin(t * 41):.1f})">')
    sky(d, ash, light, sun_on=dark < 0.3)
    birds(d, t, flee=flee_birds)
    if col > 0:
        if ash < 0.5:
            d.ellipse(CX, CY + 20, 300, 220, d.rad([(0, "#ffcf6b", 0.6), (0.3, "#ff7a2f", 0.3), (1, "#ff3d1f", 0)]))
        else:
            d.ellipse(CX, CY + 20, 300, 220, d.rad([(0, "#ffcf6b", 0.9), (0.3, "#ff7a2f", 0.5), (1, "#ff3d1f", 0)]),
                      f'opacity="{0.75 + 0.25 * math.sin(t * 5.3) * math.sin(t * 2.1):.2f}"')
        column(d, t, col, collapse=collapse_col, night=night)
        lightning(d, t, lightning_at)
    if smoke > 0:
        wisp(d, t, smoke)
    vesuvius(d, erupt, ash * 0.5 + pile * 0.5)
    bay(d, t, ash)
    plain(d, ash)
    far_town(d, roofs, pile)
    forum(d, cracks, scaffold, roofs)
    road(d)
    for k, s in enumerate(SHOPS):
        a = dict(s)
        sag = clamp01((roofs - k * 0.15) / 0.5)
        shopfront(d, t=t, sag=sag, cracks=cracks if k == 0 else 0.0, **a)
        if 0 < sag < 1:
            d.ellipse(a["x"] + a["w"] / 2, STREET - 160, a["w"] * 0.7, 40, "#ddd5cc",
                      f'opacity="{0.7 * math.sin(sag * math.pi):.2f}" filter="url(#blur8)"')
    fountain(d, t)
    if mode:
        people(d, t, mode, cart, dog, speed, cart_x, dog_x)
    if pile > 0:
        pumice_pile(d, 1085 - pile * 250)
    pumice_rain(d, t, rain)
    if dark > 0:
        d.rect(-20, -20, W + 40, H + 40, "#0b0910", f'opacity="{0.78 * dark:.3f}"')
    if glow > 0:     # the eruption's glow under the dark sky
        d.ellipse(CX, CY + 40, 420, 260, d.rad([(0, "#ff8a3a", 0.55), (0.4, "#ff5a1f", 0.2), (1, "#ff3d1f", 0)]),
                  f'opacity="{glow:.2f}"')
    surge_wall(d, t, surge)
    if flash is not None and t >= flash:
        d.rect(-20, -20, W + 40, H + 40, "#fff3dc", f'opacity="{0.55 * math.exp(-(t - flash) * 5):.3f}"')
    if shake > 0:
        d.add("</g>")
