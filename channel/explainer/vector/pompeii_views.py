"""The other Pompeii views: the column's height, Pliny at Misenum, the fleet, a cut through the buried town,
the inscription, the bakery, painted walls, the snack bar, the charcoal note, and Pompeii today.
Every shape is drawn by hand in code."""
from __future__ import annotations

import math
import random

from .figures import figure, tourist
from .people import person as roman
from .pompeii_bay import bay as bay_view, galley
from .pompeii_street import billow, column, pumice_rain, stone_pine as small_pine, cypress, PLAST, PLAST_S, RED
from .svg import Doc, H, W, clamp01, ease, esc, mix, smooth, wave

ASH = ("#b8968a", "#867073", "#66565b", "#4f4247")


# ====================================================================== how high: the column and a scale
def km_y(km):
    return 978 - km * 24.5


def scale_view(d: Doc, t, grow=1.0, jet_t=None, top_line=0.0):
    d.rect(0, 0, W, H, d.lin([(0, "#0b1430", 1), (0.35, "#1f3a6a", 1), (0.7, "#5f8fc0", 1), (0.9, "#a9c8e2", 1), (1, "#d6e4ee", 1)]))
    for k in (10, 20, 30):                    # faint bands of altitude
        d.rect(0, km_y(k) - 1, W, 2, "#ffffff", 'opacity="0.05"')
    R = random.Random(3)
    for i in range(60):
        d.circle(R.uniform(0, W), R.uniform(0, km_y(28)), R.uniform(0.6, 1.4), "#fff", f'opacity="{R.uniform(0.2, 0.6):.2f}"')
    for i in range(5):                        # low cumulus, for scale
        x, y = R.uniform(100, 1800), km_y(R.uniform(1.5, 2.5))
        with d.g(f"translate({x:.0f},{y:.0f}) scale(0.45)", 0.9):
            for dx, dy, r in ((0, 0, 40), (44, -14, 52), (96, 0, 40), (50, 10, 46)):
                d.circle(dx, dy, r, "#ffffff")
    # ground: the plain, a strip of sea, the little mountain
    d.rect(0, 955, W, 130, d.lin([(0, "#7d8f58", 1), (1, "#4f6338", 1)]))
    d.rect(0, 952, 700, 10, "#4f8fbf")
    mx = 1350
    d.add(f'<path d="{smooth([(1080, 962), (1230, 945), (1320, 930), (1380, 930), (1470, 945), (1620, 962)], False, 0.4)} Z" fill="#5a6a48"/>')
    # the column: a trunk widening upwards, then the canopy
    top = km_y(33 * grow)
    h = 930 - top
    cols = ASH
    if grow > 0:
        n = max(2, int(h / 26))
        for k in range(n):
            u = k / max(1, n - 1)
            y = 930 - u * h
            w = 22 + 0.28 * (930 - y)
            for j in (-1, 0, 1):
                x = mx + j * w * 0.45 + 6 * math.sin(t * 0.8 + k + j)
                billow(d, x, y + 4 * math.sin(t + k * 0.7 + j), w * 0.55 * (1 + 0.04 * math.sin(t * 1.3 + k)), 0.45 + 0.3 * (j < 0), cols)
        can = clamp01((grow - 0.85) / 0.15)
        if can > 0:
            for k in range(18):
                a = k / 17
                x = mx - 220 + a * 760 * can + 10 * math.sin(t * 0.5 + k)
                y = top + 30 + (a - 0.3) ** 2 * 80 + 6 * math.sin(t * 0.7 + k)
                billow(d, x, y, (70 + 40 * math.sin(k * 1.7) ** 2) * (0.6 + 0.4 * can), 0.75 - 0.4 * a, cols)
        d.ellipse(mx, 930, 50, 20, "#ff8a3d", 'opacity="0.6" filter="url(#blur8)"')
    # the scale
    rx = 1010
    d.line(rx, km_y(35), rx, km_y(0), "#ffffff", 3)
    for km in range(0, 36, 5):
        y = km_y(km)
        d.line(rx - 14, y, rx + 14, y, "#ffffff", 3)
        d.text(rx - 26, y + 9, f"{km} km", 26, "#ffffff", 700, "end", 'opacity="0.9"')
    if top_line > 0:
        y = km_y(32)
        d.line(rx + 20, y, rx + 20 + 900 * ease(top_line), y, "#ffd27a", 3, 'stroke-dasharray="14 10"')
    if jet_t is not None and t > jet_t:
        jx = -200 + (t - jet_t) * 260
        y = km_y(11)
        d.line(0, y, W, y, "#ffffff", 2, 'stroke-dasharray="6 10" opacity="0.4"')
        jet(d, jx, y, 1.0)


def jet(d, x, y, s=1.0):
    d.add(f'<g transform="translate({x:.0f},{y:.0f}) scale({s})">'
          '<path d="M-90,0 C-80,-10 60,-12 84,-6 C96,-3 98,4 86,7 C60,12 -80,10 -90,0 Z" fill="#f2f4f6"/>'
          '<path d="M-60,4 C-20,8 40,9 84,6 C80,9 60,11 -70,9 Z" fill="#c9d0d6"/>'
          '<path d="M-78,-4 L-96,-40 L-80,-40 L-58,-6 Z" fill="#d23a3a"/>'
          '<path d="M-10,2 L-44,34 L-26,34 L22,4 Z" fill="#c9d0d6"/>'
          '<rect x="-20" y="10" width="26" height="9" rx="4" fill="#9aa4ac"/>'
          + "".join(f'<circle cx="{-50 + k * 12}" cy="-2" r="2" fill="#4a6a8a"/>' for k in range(10))
          + '<path d="M78,-5 L88,-2 L80,0 Z" fill="#2a3a4a"/></g>')
    d.add(f'<path d="M{x - 96:.0f},{y + 2:.0f} L{x - 420:.0f},{y + 2:.0f}" stroke="#ffffff" stroke-width="5" opacity="0.35" stroke-linecap="round"/>')


# ====================================================================== Pliny at Misenum
def pliny_view(d: Doc, t, pine=0.0, write=True):
    d.rect(0, 0, W, H, d.lin([(0, "#6d93c6", 1), (0.55, "#b9cfe0", 1), (0.8, "#ead7bc", 1), (1, "#efd9b8", 1)]))
    # far shore across the bay: the mountain and its column, small with distance
    vx, vy = 1080, 560
    d.add(f'<path d="{smooth([(620, 640), (800, 610), (960, 560), (1050, 536), (1110, 536), (1200, 566), (1360, 612), (1620, 640)], False, 0.4)} Z" fill="#8c9a8a"/>')
    d.rect(0, 632, W, 14, "#9aa58a")
    column(d, t, 1.0, cx=vx, cy=vy - 6, scale=0.5, fallout=0.6)
    d.add(f'<path d="{smooth([(980, 640), (1050, 548), (1110, 548), (1180, 640)], False, 0.4)} Z" fill="#7a8878"/>')
    d.rect(0, 640, W, 170, d.lin([(0, "#a9bfcc", 1), (1, "#5f8fb0", 1)]))
    R = random.Random(5)
    for i in range(40):
        y = 646 + (i / 40) ** 1.5 * 150
        d.rect((R.uniform(0, W) + 10 * math.sin(t * 0.5 + i)) % W, y, R.uniform(40, 160), 2, "#ffffff", f'opacity="{0.4 - i * 0.007:.2f}"')
    # the terrace: paving, a balustrade, two columns and a pergola of vines
    d.rect(0, 800, W, 280, d.lin([(0, "#e6d4b6", 1), (1, "#c9b190", 1)]))
    for k, y in enumerate((812, 830, 856, 892, 940, 1004)):
        d.line(0, y, W, y, "#b49a78", 2)
    for k in range(-12, 13):
        d.line(960 + k * 40, 800, 960 + k * 150, 1080, "#b49a78", 2)
    d.rect(0, 708, W, 20, "#efe2c8")
    d.rect(0, 724, W, 6, "#cdb894")
    for x in range(10, W, 46):
        d.add(f'<path d="M{x},780 C{x - 8},770 {x - 10},756 {x - 4},746 C{x - 10},740 {x - 8},732 {x},730 L{x + 20},730 '
              f'C{x + 28},732 {x + 30},740 {x + 24},746 C{x + 30},756 {x + 28},770 {x + 20},780 Z" fill="#efe2c8"/>'
              f'<path d="M{x + 14},730 L{x + 20},730 C{x + 28},732 {x + 30},740 {x + 24},746 C{x + 30},756 {x + 28},770 {x + 20},780 L{x + 14},780 Z" fill="#d3c09c"/>')
    d.rect(0, 780, W, 22, "#e2d2b4")
    d.rect(0, 800, W, 4, "#b49a78")
    for cx in (70, 1850):
        d.rect(cx - 40, 0, 80, 820, "#f1e6d0")
        d.rect(cx + 18, 0, 22, 820, "#d6c4a2")
        for f in (-22, -6, 10):
            d.line(cx + f, 0, cx + f, 800, "#d6c4a2", 2)
        d.rect(cx - 52, 800, 104, 30, "#e2d2b4")
    d.rect(0, 0, W, 40, "#8a5c3a")
    for k in range(14):
        d.rect(k * 150 - 20, 30, 24, 40, "#7a4c2e")
    for i in range(70):                                  # vine leaves on the pergola
        x, y = R.uniform(0, W), R.uniform(40, 120)
        d.ellipse(x, y + 3 * math.sin(t + i), R.uniform(14, 26), R.uniform(9, 14), R.choice(["#4e7a3c", "#6a9a4a", "#3c6230"]),
                  f'transform="rotate({R.uniform(-30, 30):.0f} {x:.0f} {y:.0f})"')
    for i in range(8):
        x, y = R.uniform(100, 1800), R.uniform(80, 130)
        for j in range(6):
            d.circle(x + (j % 3) * 7 - 7, y + (j // 3) * 7, 5, "#5a2a4a")
    # young Pliny at the rail with a wax tablet
    px = 560
    d.add(roman(px, 1010, s=1.65, kind="man", cloth="#efe8da", cloak="#f6f1e6", skin="#e8b896", hair="#3a2a1e", phase=0.0))
    tab = 2 * math.sin(t * 6) if write else 0
    d.add(f'<g transform="translate({px + 50},{780}) rotate(-18)"><rect x="-26" y="-18" width="52" height="36" rx="3" fill="#8a5c3a"/>'
          f'<rect x="-21" y="-13" width="42" height="26" fill="#4a3a2a"/>'
          + "".join(f'<line x1="-17" y1="{-8 + k * 7}" x2="{-17 + (30 if k < 2 else 18)}" y2="{-8 + k * 7}" stroke="#c9b48a" stroke-width="1.5"/>' for k in range(3))
          + f'<line x1="{8 + tab:.1f}" y1="-30" x2="{2 + tab:.1f}" y2="2" stroke="#d6c08a" stroke-width="3"/></g>')
    # the stone pine he compared it to, sliding in at the right
    if pine > 0:
        x = 2300 - 640 * ease(pine)
        big_pine(d, x, 800, 640)


def big_pine(d: Doc, x, base, h):
    trunk = "#6a4632"
    d.add(f'<path d="M{x - 16},{base} C{x - 12},{base - h * 0.4} {x - 8},{base - h * 0.6} {x - 4},{base - h * 0.74} L{x + 8},{base - h * 0.74} '
          f'C{x + 6},{base - h * 0.6} {x + 12},{base - h * 0.4} {x + 18},{base} Z" fill="{trunk}"/>')
    d.add(f'<path d="M{x + 4},{base - h * 0.74} C{x + 6},{base - h * 0.6} {x + 12},{base - h * 0.4} {x + 18},{base} L{x + 6},{base} Z" fill="#4e3424"/>')
    for a, b in ((-1, 0.72), (1, 0.76), (-1, 0.82), (1, 0.84)):
        d.add(f'<path d="M{x},{base - h * b} Q{x + a * h * 0.12},{base - h * (b + 0.08)} {x + a * h * 0.24},{base - h * (b + 0.1)}" '
              f'stroke="{trunk}" stroke-width="7" fill="none" stroke-linecap="round"/>')
    cy = base - h * 0.9
    w = h * 0.5
    for dx, dy, rx, ry, c in ((0, 0, 1.0, 0.24, "#2c4a2c"), (-0.5, 0.02, 0.42, 0.16, "#2c4a2c"), (0.5, 0.03, 0.42, 0.15, "#2c4a2c"),
                              (-0.2, -0.08, 0.5, 0.14, "#3f6a3a"), (0.25, -0.07, 0.48, 0.13, "#3f6a3a"),
                              (-0.35, -0.12, 0.26, 0.07, "#5a8a4a"), (0.15, -0.14, 0.3, 0.07, "#5a8a4a")):
        d.ellipse(x + dx * w, cy + dy * w, rx * w, ry * w, c)


# ====================================================================== the fleet
def fleet_view(d: Doc, t, stop=0.0, rafts=0.0, dark=0.2, rain=1.0):
    d.rect(0, 0, W, H, d.lin([(0, "#1c1820", 1), (0.4, "#3a2c30", 1), (0.7, "#8a5a48", 1), (1, "#c98a5a", 1)]))
    # the far coast and the mountain with its column, a long way off to the left
    column(d, t, 1.0, cx=420, cy=430, scale=0.75, fallout=1.0)
    d.ellipse(420, 450, 160, 70, "#ff8a3d", 'opacity="0.35" filter="url(#blur20)"')
    d.add(f'<path d="{smooth([(0, 560), (200, 520), (360, 450), (480, 450), (640, 520), (900, 552), (1300, 556), (1600, 540), (1920, 552)], False, 0.4)} L1920,580 L0,580 Z" fill="#3a3436"/>')
    d.rect(0, 556, W, 530, d.lin([(0, "#6a5050", 1), (0.3, "#3a3444", 1), (1, "#141824", 1)]))
    R = random.Random(8)
    for i in range(80):
        y = 562 + (i / 80) ** 1.4 * 520
        x = (R.uniform(-100, W) + 30 * math.sin(t * 0.8 + i)) % (W + 200) - 100
        d.rect(x, y, R.uniform(40, 200) * (1 + (y - 560) / 300), 2 + (y - 560) / 200, "#e9a070", f'opacity="{0.28 - i * 0.002:.2f}"')
    if rafts > 0:                         # floating rafts of pumice
        for i in range(int(700 * rafts)):
            x = R.uniform(0, W)
            y = 566 + R.uniform(0, 120) * rafts
            d.circle(x + 4 * math.sin(t + y), y, R.uniform(1.5, 4), R.choice(["#cfc6bd", "#a49b92", "#e3dad1"]), 'opacity="0.85"')
    adv = 60 * t * (1 - stop) + 60 * min(t, 2.0) * stop
    for k, (x0, y0, s) in enumerate(((300, 760, 1.6), (-200, 690, 1.1), (900, 930, 2.1))):
        bob = 4 * math.sin(t * 1.3 + k)
        galley(d, x0 + adv * (0.6 + 0.2 * k), y0 + bob, t + k * 0.3, s, stop < 1, 1, False)
        d.ellipse(x0 + adv * (0.6 + 0.2 * k), y0 + 26 * s, 130 * s, 6 * s, "#000", 'opacity="0.25"')
    pumice_rain(d, t, rain, n=260, size=0.8)
    if dark > 0:
        d.rect(-20, -20, W + 40, H + 40, "#0b0910", f'opacity="{0.75 * dark:.2f}"')


# ====================================================================== the cut through the ground
GROUND, ROMAN = 270, 900


def cut_view(d: Doc, t, vines=1.0, shaft=0.0, ruler=0.0, hollow=0.0, plaster=0.0, digger=None, fiorelli=False,
             farmer=False, glow_walls=0.0):
    R = random.Random(6)
    d.rect(0, 0, W, GROUND + 4, d.lin([(0, "#5f90c8", 1), (1, "#cfe0ea", 1)]))
    d.circle(1500, 150, 40, "#fff8e6")
    d.add(f'<path d="{smooth([(0, 220), (300, 190), (700, 205), (1100, 180), (1500, 200), (1920, 186)], False, 0.4)} L1920,{GROUND} L0,{GROUND} Z" fill="#9ab07a" opacity="0.7"/>')
    # earth below Roman street level
    d.rect(0, ROMAN, W, H - ROMAN, d.lin([(0, "#6e4a34", 1), (1, "#4a3022", 1)]))
    # the layers, bottom up: pumice, then grey surge beds, then soil
    d.rect(0, 560, W, ROMAN - 560, d.lin([(0, "#d8d0c4", 1), (1, "#bdb3a8", 1)]))
    for i in range(1300):
        x, y = R.uniform(0, W), R.uniform(566, ROMAN - 4)
        d.circle(x, y, R.uniform(1.5, 5), R.choice(["#eee7de", "#a59c92", "#c9c0b6", "#8f877f"]), 'opacity="0.8"')
    beds = [(560, 520, "#8f8890"), (520, 470, "#a39ca2"), (470, 430, "#7a747c"), (430, 390, "#9a939a"), (390, 350, "#6e6870")]
    for k, (y0, y1, c) in reversed(list(enumerate(beds))):
        top = [(x, y1 + 6 * math.sin(x * 0.006 + k * 1.3)) for x in range(-40, W + 80, 80)]
        bot = [(x, 566) for x in range(W + 40, -80, -80)]
        d.add(f'<path d="M{" L".join(f"{a:.0f},{b:.0f}" for a, b in top + bot)} Z" fill="{c}"/>')
    soil = [(x, 350 + 5 * math.sin(x * 0.01)) for x in range(-40, W + 80, 80)]
    d.add(f'<path d="M-40,{GROUND} L{W + 40},{GROUND} L{W + 40},{soil[-1][1]:.0f} ' + " ".join(f"L{a:.0f},{b:.0f}" for a, b in soil[::-1]) +
          f' Z" fill="{d.lin([(0, "#7a5a3c", 1), (1, "#5e4430", 1)])}"/>')
    for i in range(160):
        d.circle(R.uniform(0, W), R.uniform(GROUND + 8, 345), R.uniform(1, 3), "#4a3424", 'opacity="0.6"')
    # buried houses in section: frescoed rooms, broken wall tops, fallen roofs lying in the pumice
    walls = ((80, 420, 640), (520, 900, 610), (1010, 1330, 660), (1440, 1860, 630))
    for k, (x0, x1, top) in enumerate(walls):
        d.rect(x0 + 18, top + 30, x1 - x0 - 36, ROMAN - top - 30, mix(RED, "#d8d0c4", 0.0), f'opacity="{0.9:.2f}"')
        d.rect(x0 + 18, ROMAN - 90, x1 - x0 - 36, 90, "#2a2226", 'opacity="0.85"')
        d.rect(x0 + 18, top + 30, x1 - x0 - 36, 30, "#e0b24a", 'opacity="0.8"')
        for j in range(int((x1 - x0 - 60) / 90)):          # fresco panels
            px = x0 + 40 + j * 90
            d.rect(px, top + 80, 64, ROMAN - top - 190, "none", 'stroke="#e0b24a" stroke-width="3"')
            d.circle(px + 32, (top + 80 + ROMAN - 110) / 2, 10, "#e9dcc4", 'opacity="0.7"')
        # the pumice that filled the room (in front of the fresco)
        d.add(f'<path d="M{x0 + 18},{ROMAN} L{x0 + 18},{ROMAN - 220 - (k % 2) * 40} C{(x0 + x1) / 2 - 60},{ROMAN - 250} {(x0 + x1) / 2 + 60},{ROMAN - 200} {x1 - 18},{ROMAN - 230} L{x1 - 18},{ROMAN} Z" fill="#cdc4b9" opacity="0.6"/>')
        for i in range(70):
            d.circle(R.uniform(x0 + 22, x1 - 22), R.uniform(ROMAN - 200, ROMAN - 6), R.uniform(1.5, 4), R.choice(["#eee7de", "#a59c92"]), 'opacity="0.8"')
        ry = ROMAN - 230 - (k % 3) * 20
        d.add(f'<path d="M{x0 + 30},{ry} L{x1 - 40},{ry + 40}" stroke="#a8553f" stroke-width="10"/><path d="M{x0 + 30},{ry - 6} L{x1 - 40},{ry + 34}" stroke="#c45a40" stroke-width="4"/>')
        for wx in (x0, x1 - 18):
            jag = " ".join(f"L{wx + j * 3:.0f},{top - (j * 11) % 17:.0f}" for j in range(7))
            d.add(f'<path d="M{wx},{ROMAN} L{wx},{top} {jag} L{wx + 18},{top} L{wx + 18},{ROMAN} Z" fill="#e9dcc4"/>')
            d.rect(wx + 12, top, 6, ROMAN - top, "#c9b894")
            d.rect(wx, ROMAN - 60, 18, 60, RED)
        d.rect(x0 + 18, ROMAN - 8, x1 - x0 - 36, 8, "#e8e0d0")
        for j in range(int((x1 - x0 - 36) / 12)):
            d.rect(x0 + 20 + j * 12, ROMAN - 7, 8, 5, R.choice(["#2a2a2a", "#e8e0d0", "#a8553f"]))
        if glow_walls > 0:
            d.add(f'<path d="M{x0},{ROMAN} L{x0},{top} L{x1},{top} L{x1},{ROMAN}" stroke="#ffd27a" stroke-width="5" fill="none" opacity="{glow_walls:.2f}"/>')
    ax = 1150
    d.add(f'<path d="M{ax - 14},{ROMAN - 8} C{ax - 30},{ROMAN - 40} {ax - 22},{ROMAN - 80} {ax},{ROMAN - 90} C{ax + 22},{ROMAN - 80} {ax + 30},{ROMAN - 40} {ax + 14},{ROMAN - 8} Z" fill="#c0724a"/>'
          f'<rect x="{ax - 6}" y="{ROMAN - 108}" width="12" height="20" fill="#a85f3d"/>')
    # the street between the houses
    d.rect(0, ROMAN, W, 16, "#6a6460")
    # the farm on top: grass, vine rows on posts, a farmhouse
    d.rect(0, GROUND - 6, W, 10, "#6f8f44")
    if vines > 0:
        with d.g("", vines):
            for x in range(30, W, 70):
                d.line(x, GROUND - 2, x, GROUND - 46, "#6a4a32", 4)
                d.line(x - 30, GROUND - 40, x + 30, GROUND - 40, "#6a4a32", 2)
                for j in range(7):
                    lx = x - 30 + j * 10
                    d.ellipse(lx, GROUND - 46 + 3 * math.sin(t * 1.5 + x + j), 9, 7, R.choice(["#4e7a3c", "#6a9a4a", "#3c6230"]))
                if (x // 70) % 2 == 0:
                    d.add(f'<path d="M{x - 8},{GROUND - 38} l6,14 l6,-14 z" fill="#5a2a4a"/>')
            d.add(f'<rect x="1560" y="{GROUND - 70}" width="110" height="64" fill="#efdcc0"/><rect x="1640" y="{GROUND - 70}" width="30" height="64" fill="#cdb594"/>'
                  f'<path d="M1550,{GROUND - 70} L1615,{GROUND - 104} L1680,{GROUND - 70} Z" fill="#b8553f"/><rect x="1580" y="{GROUND - 46}" width="20" height="40" fill="#6a4a32"/>')
    if farmer:
        d.add(roman(300 + 20 * t, GROUND - 2, s=0.5, kind="man", cloth="#8a6a4a", phase=math.sin(t * 6), skin="#c48760"))
    if shaft > 0:
        x0, x1, top = walls[1]
        depth = GROUND + (top + 10 - GROUND) * clamp01(shaft)
        d.rect(x0 - 40, GROUND - 2, 90, depth - GROUND, "#2a1e18")
        d.rect(x0 - 40, GROUND - 2, 8, depth - GROUND, "#4a3426")
        d.rect(x0 + 42, GROUND - 2, 8, depth - GROUND, "#4a3426")
        for j in range(int((depth - GROUND) / 40)):          # a ladder
            d.line(x0 - 20, GROUND + j * 40 + 20, x0 + 30, GROUND + j * 40 + 20, "#8a5c3a", 4)
        d.line(x0 - 20, GROUND - 30, x0 - 20, depth, "#8a5c3a", 5)
        d.line(x0 + 30, GROUND - 30, x0 + 30, depth, "#8a5c3a", 5)
        d.add(f'<path d="M{x0 - 90},{GROUND - 6} C{x0 - 80},{GROUND - 40} {x0 - 50},{GROUND - 46} {x0 - 44},{GROUND - 6} Z" fill="#7a5a3c"/>')   # spoil heap
    if digger is not None:
        x0 = walls[1][0]
        d.add(figure(x0 - 120, GROUND - 2, s=0.8, face=1, phase=0, shirt="#e8e2d6", coat="#5a4a3a", coat_len=-110,
                     legs="#6a5a48", hat="tricorn", hat_col="#2a2228", tool="spade", dig=0.5 + 0.5 * math.sin(t * 4) if digger else 0.0))
    if hollow > 0 or plaster > 0:
        hx, hy = 1220, 470
        blob = [(hx - 120, hy + 4), (hx - 90, hy - 22), (hx - 20, hy - 28), (hx + 60, hy - 20), (hx + 120, hy - 4), (hx + 110, hy + 16),
                (hx + 40, hy + 24), (hx - 40, hy + 22), (hx - 100, hy + 18)]
        path = smooth(blob, True, 0.5)
        d.add(f'<path d="{path}" fill="#1e1816" opacity="{clamp01(hollow):.2f}"/>')
        d.add(f'<path d="{path}" fill="none" stroke="#e8e0d4" stroke-width="3" opacity="{clamp01(hollow):.2f}"/>')
        d.rect(hx - 4, GROUND, 8, hy - 24 - GROUND, "#1e1816", f'opacity="{clamp01(hollow):.2f}"')
        if plaster > 0:
            lvl = hy + 30 - 60 * clamp01(plaster)
            cid = d.clip(f'<path d="{path}"/><rect x="{hx - 4}" y="{GROUND}" width="8" height="{hy - GROUND}"/>')
            d.add(f'<g clip-path="{cid}"><rect x="{hx - 130}" y="{lvl:.0f}" width="260" height="{hy + 40 - lvl:.0f}" fill="#f4f0e8"/>'
                  f'<rect x="{hx - 4}" y="{GROUND}" width="8" height="{(hy - GROUND) * clamp01(plaster * 1.5):.0f}" fill="#f4f0e8"/></g>')
    if fiorelli:
        hx = 1220
        d.add(figure(hx - 80, GROUND - 2, s=0.8, face=1, phase=0, shirt="#f2efe8", coat="#2a2a34", coat_len=-70,
                     legs="#3a3a44", hat="tophat", hat_col="#1e1e24", tool="bucket", hair="#2a2020", skin="#e2ad85"))
        if plaster > 0:
            d.add(f'<path d="M{hx - 40},{GROUND - 60} Q{hx - 10},{GROUND - 58} {hx},{GROUND}" stroke="#f4f0e8" stroke-width="5" fill="none" opacity="{1 - clamp01((plaster - 0.9) * 10):.2f}"/>')
    if ruler > 0:
        x = 1880
        y1 = GROUND + (ROMAN - GROUND) * ease(clamp01(ruler))
        d.line(x, GROUND, x, y1, "#ffd27a", 5)
        d.line(x - 16, GROUND, x + 16, GROUND, "#ffd27a", 5)
        if ruler >= 1:
            d.line(x - 16, ROMAN, x + 16, ROMAN, "#ffd27a", 5)


# ====================================================================== the inscription
def inscription_view(d: Doc, t, lit=0.0):
    d.rect(0, 0, W, H, d.rad([(0, "#5a4434", 1), (0.7, "#2e2219", 1), (1, "#1a120d", 1)], 0.5, 0.45, 0.8))
    R = random.Random(2)
    for i in range(400):
        d.circle(R.uniform(0, W), R.uniform(0, H), R.uniform(1, 4), R.choice(["#6a5040", "#3a2a20", "#7a6050"]), 'opacity="0.6"')
    x0, y0, w, h = 360, 340, 1200, 420
    d.rect(x0 + 18, y0 + 22, w, h, "#000", 'opacity="0.4" filter="url(#blur8)"')
    d.rect(x0, y0, w, h, d.lin([(0, "#f0ebe2", 1), (1, "#d8d0c2", 1)], 0, 0, 1, 1), 'rx="6"')
    d.rect(x0 + 24, y0 + 24, w - 48, h - 48, "none", 'stroke="#c9bfae" stroke-width="4"')
    for i in range(30):                                  # stains and chips
        d.ellipse(R.uniform(x0, x0 + w), R.uniform(y0, y0 + h), R.uniform(6, 40), R.uniform(4, 16), "#b8ad9a", 'opacity="0.25"')
    d.add(f'<path d="M{x0 + w - 160},{y0} L{x0 + w},{y0} L{x0 + w},{y0 + 120} Z" fill="#3a2a20"/>')     # a broken corner
    for line, y, gold in (("REI · PVBLICAE", y0 + 160, False), ("POMPEIANORVM", y0 + 300, True)):
        col = mix("#6a6052", "#c99a2a", lit if gold else 0)
        d.text(960 + 3, y + 3, line, 96, "#fffaf0", 800, "middle", 'letter-spacing="18" opacity="0.8"')
        d.text(960, y, line, 96, col, 800, "middle", 'letter-spacing="18"')
    if lit > 0:
        d.ellipse(960, y0 + 270, 520, 90, "#ffd27a", f'opacity="{0.25 * lit:.2f}" filter="url(#blur40)"')
    d.ellipse(960, 380, 900, 420, "#ffcf8a", f'opacity="{0.10 + 0.03 * math.sin(t * 7):.2f}" filter="url(#blur40)"')   # torchlight


# ====================================================================== frozen in time: the bakery
def loaf(d: Doc, cx, cy, r, burnt=True):
    c = ("#2a1a12", "#4a2e1c", "#6a4428") if burnt else ("#8a5328", "#b9763d", "#d9a05a")
    d.ellipse(cx, cy + 3, r * 1.05, r * 0.5, "#000", 'opacity="0.3"')
    d.ellipse(cx, cy, r, r * 0.55, c[1])
    d.ellipse(cx - r * 0.2, cy - r * 0.12, r * 0.6, r * 0.28, c[2])
    for k in range(8):
        a = k * math.pi / 4
        d.line(cx, cy, cx + math.cos(a) * r * 0.85, cy + math.sin(a) * r * 0.47, c[0], 2.5)
    d.ellipse(cx, cy, r * 0.16, r * 0.1, c[0])


def mill(d: Doc, x, base, s=1.0):
    """A Pompeian donkey mill: an hourglass of grey lava on a round base."""
    g = "#6f6a63"
    d.ellipse(x, base, 110 * s, 22 * s, "#5b5650")
    d.rect(x - 110 * s, base - 30 * s, 220 * s, 30 * s, "#6f6a63")
    d.ellipse(x, base - 30 * s, 110 * s, 22 * s, "#87827a")
    d.add(f'<path d="M{x - 40 * s},{base - 36 * s} L{x - 70 * s},{base - 150 * s} L{x - 18 * s},{base - 170 * s} L{x - 70 * s},{base - 300 * s} '
          f'L{x + 70 * s},{base - 300 * s} L{x + 18 * s},{base - 170 * s} L{x + 70 * s},{base - 150 * s} L{x + 40 * s},{base - 36 * s} Z" fill="{g}"/>')
    d.add(f'<path d="M{x + 10 * s},{base - 36 * s} L{x + 40 * s},{base - 36 * s} L{x + 70 * s},{base - 150 * s} L{x + 18 * s},{base - 170 * s} '
          f'L{x + 70 * s},{base - 300 * s} L{x + 30 * s},{base - 300 * s} L{x - 2 * s},{base - 170 * s} L{x + 40 * s},{base - 150 * s} Z" fill="#57534d"/>')
    d.rect(x - 90 * s, base - 196 * s, 180 * s, 18 * s, "#6e4529")
    d.rect(x - 120 * s, base - 192 * s, 30 * s, 10 * s, "#5a3a24")


def bakery_view(d: Doc, t, loaves=0.0):
    d.rect(0, 0, W, H, "#e3cfac")
    d.rect(0, 0, W, 120, "#cdb894")
    R = random.Random(4)
    for i in range(30):
        d.ellipse(R.uniform(0, W), R.uniform(120, 700), R.uniform(30, 120), R.uniform(10, 40), "#c9b38c", 'opacity="0.35"')
    d.rect(0, 700, W, 120, RED)
    d.rect(0, 696, W, 8, "#6e2018")
    d.rect(0, 820, W, 260, d.lin([(0, "#9a8a78", 1), (1, "#6e6052", 1)]))
    for k in range(-10, 12):
        d.line(960 + k * 90, 820, 960 + k * 260, 1080, "#8a7a68", 2)
    # the oven: a brick dome with an arched mouth
    ox, oy = 960, 700
    d.add(f'<path d="M{ox - 360},{oy + 120} L{ox - 360},{oy - 180} C{ox - 360},{oy - 460} {ox + 360},{oy - 460} {ox + 360},{oy - 180} L{ox + 360},{oy + 120} Z" fill="#b5654a"/>')
    for row in range(14):
        y = oy + 110 - row * 34
        off = (row % 2) * 30
        half = 360 if y > oy - 180 else 360 * math.sqrt(max(0.0, 1 - ((oy - 180 - y) / 280) ** 2))
        for x in range(int(ox - half) + off, int(ox + half) - 40, 60):
            d.rect(x + 2, y - 30, 56, 30, R.choice(["#c26f50", "#a85a40", "#b8684a"]), 'rx="2"')
    d.rect(ox - 400, oy + 110, 800, 30, "#8a7a68")
    d.add(f'<path d="M{ox - 170},{oy + 110} L{ox - 170},{oy - 70} C{ox - 170},{oy - 220} {ox + 170},{oy - 220} {ox + 170},{oy - 70} L{ox + 170},{oy + 110} Z" fill="#1c1210"/>')
    d.add(f'<path d="M{ox - 190},{oy + 110} L{ox - 190},{oy - 70} C{ox - 190},{oy - 240} {ox + 190},{oy - 240} {ox + 190},{oy - 70} L{ox + 190},{oy + 110}" stroke="#7a3a2a" stroke-width="22" fill="none"/>')
    d.rect(ox - 170, oy + 70, 340, 40, "#2a1e18")
    n = int(81 * clamp01(loaves))
    spots = []
    for row in range(4):
        for j in range(7 - (row % 2)):
            spots.append((ox - 130 + j * 44 + (row % 2) * 22, oy + 92 - row * 26))
    for k, (x, y) in enumerate(spots[: max(0, min(len(spots), int(len(spots) * clamp01(loaves) + 0.99)) if loaves > 0 else 0)]):
        loaf(d, x, y, 20)
    # two mills and a kneading table
    mill(d, 300, 940, 1.0)
    mill(d, 1640, 940, 1.0)
    d.rect(560, 860, 220, 18, "#8a5c3a")
    d.rect(570, 878, 14, 70, "#6e4529")
    d.rect(756, 878, 14, 70, "#6e4529")
    for k in range(3):
        loaf(d, 600 + k * 60, 850, 22, burnt=False)
    d.add(f'<path d="M1180,930 C1160,880 1170,840 1200,830 C1230,840 1240,880 1220,930 Z" fill="#c0724a"/><rect x="1192" y="812" width="16" height="22" fill="#a85f3d"/>')


# ====================================================================== painted walls
def wall_view(d: Doc, t, slogan=0.0, graffiti=0.0):
    d.rect(0, 0, W, H, "#8a2a22")
    # fourth-style panels: red fields framed in yellow, a black dado, a white band of plaster at the top
    d.rect(0, 0, W, 320, "#efe6d4")
    d.rect(0, 320, W, 14, "#2a2020")
    for k, x in enumerate((60, 690, 1320)):
        d.rect(x, 360, 540, 430, RED)
        d.rect(x + 16, 376, 508, 398, "none", 'stroke="#e0b24a" stroke-width="6"')
        d.rect(x + 34, 394, 472, 362, "none", 'stroke="#e9dcc4" stroke-width="2" opacity="0.6"')
    d.rect(0, 800, W, 280, "#1e1a1c")
    for x in range(0, W, 120):
        d.add(f'<path d="M{x + 20},{860} C{x + 40},{830} {x + 80},{830} {x + 100},{860}" stroke="#4e7a3c" stroke-width="4" fill="none"/>')
    # a vignette in the middle panel: a bird on a garland
    cx, cy = 960, 560
    d.ellipse(cx, cy, 150, 110, "#e9dcc4", 'opacity="0.9"')
    d.add(f'<path d="M{cx - 120},{cy + 40} C{cx - 60},{cy + 80} {cx + 60},{cy + 80} {cx + 120},{cy + 40}" stroke="#4e7a3c" stroke-width="10" fill="none"/>')
    for k in range(9):
        a = -1 + k / 4
        d.ellipse(cx + a * 110, cy + 40 + 40 * (1 - a * a), 14, 8, "#6a9a4a")
    d.add(f'<path d="M{cx - 30},{cy + 10} C{cx - 30},{cy - 30} {cx + 20},{cy - 40} {cx + 40},{cy - 20} L{cx + 60},{cy - 24} L{cx + 44},{cy - 10} '
          f'C{cx + 40},{cy + 14} {cx + 10},{cy + 24} {cx - 30},{cy + 10} Z" fill="#3f6e8c"/><circle cx="{cx + 34}" cy="{cy - 22}" r="3" fill="#1a1010"/>'
          f'<path d="M{cx - 30},{cy + 6} L{cx - 70},{cy + 24} L{cx - 26},{cy + 18} Z" fill="#2f5a72"/>')
    # the election slogan, painted in red letters on the white band
    words = "SABINVM · AED · O · V · F"
    n = int(len(words) * clamp01(slogan))
    if n:
        d.text(960, 245, words[:n], 96, "#b8241c", 800, "middle", 'letter-spacing="10"')
    # graffiti scratched into the lower panel
    if graffiti > 0:
        s = "VALE"
        k = int(len(s) * clamp01(graffiti * 1.4))
        d.text(330, 690, s[:k], 56, "#f2e2d0", 400, "middle", 'opacity="0.75" font-style="italic" letter-spacing="4"')
        if graffiti > 0.5:      # a little scratched ship
            u = clamp01((graffiti - 0.5) * 2)
            d.add(f'<path d="M230,600 L430,600 L400,630 L260,630 Z M330,600 L330,520 M330,524 L380,580 L330,580" stroke="#f2e2d0" stroke-width="3" fill="none" '
                  f'opacity="0.75" stroke-dasharray="900" stroke-dashoffset="{900 * (1 - u):.0f}"/>')


# ====================================================================== the snack bar
def duck(d: Doc, x, y, s=1.0, k=0):
    """A mallard hanging head-down, as painted on the counter."""
    with d.g(f"translate({x},{y}) scale({s})"):
        d.line(0, -110, 0, -76, "#4a3a2a", 3)
        d.add('<path d="M-22,-76 C-30,-30 -24,20 0,40 C24,20 30,-30 22,-76 Z" fill="#8a6a4a"/>'
              '<path d="M-14,-70 C-20,-30 -16,10 0,30 C-4,0 -6,-40 -2,-72 Z" fill="#c9a07a"/>'
              '<path d="M-10,30 C-14,50 -8,66 0,70 C8,66 14,50 10,30 Z" fill="#2f7a4a"/>'
              '<rect x="-10" y="26" width="20" height="5" fill="#f2efe8"/>'
              '<path d="M-6,68 L0,96 L6,68 Z" fill="#e0a030"/><circle cx="-4" cy="54" r="2" fill="#1a1010"/>'
              '<path d="M-22,-76 L-30,-96 L-20,-90 Z M22,-76 L30,-96 L20,-90 Z" fill="#e0a030"/>')


def rooster(d: Doc, x, y, s=1.0):
    with d.g(f"translate({x},{y}) scale({s})"):
        d.add('<path d="M-60,-20 C-90,-60 -80,-120 -40,-130 C-60,-100 -50,-70 -30,-60 Z" fill="#2f5a3a"/>'
              '<path d="M-56,-30 C-100,-50 -96,-100 -70,-110 C-76,-80 -64,-56 -40,-46 Z" fill="#c43a2a"/>'
              '<path d="M-50,-30 C-50,-70 20,-80 40,-50 C50,-30 30,0 0,4 C-30,6 -50,-10 -50,-30 Z" fill="#c9692a"/>'
              '<path d="M20,-60 C20,-90 34,-110 50,-110 C62,-110 66,-96 62,-80 C58,-66 40,-56 20,-60 Z" fill="#e08a3a"/>'
              '<path d="M44,-116 C46,-130 54,-132 56,-122 C60,-132 68,-128 64,-116 Z" fill="#d2281c"/>'
              '<path d="M62,-96 L78,-90 L62,-86 Z" fill="#e8b030"/><path d="M58,-82 C60,-74 56,-70 52,-74 Z" fill="#d2281c"/>'
              '<circle cx="54" cy="-98" r="3" fill="#1a1010"/>'
              '<path d="M-10,0 L-16,40 L-26,44 M10,0 L14,40 L24,44" stroke="#e0a030" stroke-width="5" fill="none" stroke-linecap="round"/>')


def bar_view(d: Doc, t, ducks=0.0, cock=0.0):
    d.rect(0, 0, W, H, "#3a2a22")
    R = random.Random(9)
    for k in range(3):                                  # shelves of jars on the back wall
        y = 150 + k * 140
        d.rect(100, y, 1720, 14, "#6e4529")
        for j in range(16):
            x = 140 + j * 108 + (k % 2) * 30
            d.add(f'<path d="M{x - 16},{y} C{x - 24},{y - 40} {x - 14},{y - 70} {x},{y - 76} C{x + 14},{y - 70} {x + 24},{y - 40} {x + 16},{y} Z" fill="{R.choice(["#c0724a", "#a85f3d", "#d08a5a"])}"/>')
    # the counter: a marble top with big jars sunk into it, the front painted
    d.rect(0, 600, W, 60, d.lin([(0, "#f4efe6", 1), (1, "#d8d0c2", 1)]))
    for k in range(4):
        jx = 340 + k * 420
        d.ellipse(jx, 620, 80, 22, "#6a4a36")
        d.ellipse(jx, 622, 64, 16, "#2a1a14")
    d.rect(0, 660, W, 420, "#ead9b4")
    for i in range(40):                                 # marble crazy-paving facing at the ends
        x, y = R.uniform(0, 200), R.uniform(670, 1070)
        d.rect(x, y, R.uniform(20, 60), R.uniform(16, 40), R.choice(["#cfc6b6", "#e8e0d0", "#b8ae9e"]), f'transform="rotate({R.uniform(-20, 20):.0f} {x:.0f} {y:.0f})"')
        x = R.uniform(1720, 1900)
        d.rect(x, y, R.uniform(20, 60), R.uniform(16, 40), R.choice(["#cfc6b6", "#e8e0d0", "#b8ae9e"]), f'transform="rotate({R.uniform(-20, 20):.0f} {x:.0f} {y:.0f})"')
    d.rect(220, 690, 1480, 360, "#e9d6a6")
    d.rect(220, 690, 1480, 360, "none", 'stroke="#b8241c" stroke-width="10"')
    if ducks > 0:
        with d.g("", clamp01(ducks)):
            duck(d, 520, 860, 2.0)
            duck(d, 700, 880, 1.9)
    if cock > 0:
        with d.g("", clamp01(cock)):
            rooster(d, 1280, 930, 2.2)
    d.add('<path d="M960,700 C940,760 980,800 960,860 C940,920 980,960 960,1040" stroke="#b8241c" stroke-width="3" fill="none" opacity="0.25"/>')


# ====================================================================== the charcoal note
def note_view(d: Doc, t, strike=0.0, writing=0.0, leaves=0.0, decode=0.0):
    d.rect(0, 0, W, H, d.lin([(0, "#efe4cc", 1), (1, "#dccaa8", 1)], 0, 0, 1, 1))
    R = random.Random(12)
    for i in range(40):
        d.ellipse(R.uniform(0, W), R.uniform(0, H), R.uniform(20, 140), R.uniform(10, 50), "#c9b38c", 'opacity="0.3"')
    d.rect(0, 900, W, 180, RED)
    d.rect(0, 896, W, 8, "#6e2018")
    # the old date on a card, struck through
    with d.g("translate(340,250) rotate(-4)"):
        d.rect(-170, -90, 340, 180, "#000", 'opacity="0.25" filter="url(#blur8)"')
        d.rect(-170, -96, 340, 180, "#f6ecd6")
        d.rect(-170, -96, 340, 40, "#a8553f")
        d.text(0, -66, "AD 79", 26, "#fff", 700)
        d.text(0, 36, "24 AUGUST", 52, "#3a2a20", 800)
        if strike > 0:
            d.line(-140, 40, -140 + 280 * ease(strike), 0, "#c4281c", 9, 'stroke-linecap="round"')
    # the charcoal scribble writes itself
    s = "XVI K NOV"
    n = int(len(s) * clamp01(writing))
    if n:
        fid = d.nid("rough")
        d.defs.append(f'<filter id="{fid}"><feTurbulence type="fractalNoise" baseFrequency="0.06" numOctaves="2" seed="3"/>'
                      f'<feDisplacementMap in="SourceGraphic" scale="6"/></filter>')
        d.text(960, 560, s[:n], 190, "#2a2626", 600, "middle", f'filter="url(#{fid})" letter-spacing="14" opacity="0.88"')
        for i in range(int(90 * clamp01(writing))):
            d.circle(R.uniform(560, 1360), R.uniform(420, 600), R.uniform(1, 3), "#3a3434", 'opacity="0.35"')
    if decode > 0:                                      # what the Roman date means, part by part
        from .engine import text_w
        parts, gap = ["XVI", " ", "K", " ", "NOV"], 14
        widths = [text_w(x, 190, 600) + gap * len(x) for x in parts]
        x = 960 - sum(widths) / 2
        centres = []
        for x_, w_ in zip(parts, widths):
            centres.append(x + w_ / 2 - gap / 2)
            x += w_
        labels = [(centres[0], ["16 DAYS"]), (centres[2], ["BEFORE THE 1ST", "(THE KALENDS)"]), (centres[4], ["OF NOVEMBER"])]
        for k, (cx, rows) in enumerate(labels):
            a = ease(clamp01((decode - k * 0.25) / 0.4))
            if a <= 0:
                continue
            half = widths[k * 2] / 2 - 14
            with d.g(f"translate(0,{8 * (1 - a):.1f})", a):
                d.add(f'<path d="M{cx - half:.0f},612 L{cx - half:.0f},626 L{cx + half:.0f},626 L{cx + half:.0f},612" '
                      f'stroke="#c4281c" stroke-width="5" fill="none" stroke-linecap="round"/>')
                d.line(cx, 626, cx, 646, "#c4281c", 5, 'stroke-linecap="round"')
                for r, txt in enumerate(rows):
                    d.text(cx, 690 + r * 42, txt, 36 if r == 0 else 28, "#7a1e16" if r == 0 else "#8a5a48", 800 if r == 0 else 700)
    if leaves > 0:                                      # autumn leaves drift down
        for i in range(36):
            x0 = R.uniform(0, W)
            p = R.random()
            sp = R.uniform(0.6, 1.4)
            y = -40 - p * 600 + leaves * 160 * sp
            x = x0 + 30 * math.sin(leaves * 2 * sp + p * 9)
            if -40 < y < H + 40:
                c = R.choice(["#d9692a", "#c43a2a", "#e0a030", "#a8553f"])
                rot = (leaves * 90 * sp + p * 360) % 360
                d.add(f'<path d="M0,-14 C10,-8 12,6 0,14 C-12,6 -10,-8 0,-14 Z" fill="{c}" transform="translate({x:.0f},{y:.0f}) rotate({rot:.0f})"/>')


# ====================================================================== Pompeii today
def ruins_view(d: Doc, t, people=True):
    d.rect(0, 0, W, H, d.lin([(0, "#4f86c6", 1), (0.6, "#a9cbe6", 1), (1, "#e9eef0", 1)]))
    d.circle(1450, 180, 36, "#fffaf0")
    R = random.Random(14)
    for i in range(5):
        x, y, s = R.uniform(-100, 1900), R.uniform(60, 300), R.uniform(0.5, 1.0)
        with d.g(f"translate({x:.0f},{y:.0f}) scale({s:.2f})", 0.85):
            for dx, dy, r in ((0, 0, 40), (44, -14, 52), (96, 0, 40), (50, 10, 46)):
                d.circle(dx, dy, r, "#ffffff")
    # today's Vesuvius: the Somma ridge and the cone
    d.add(f'<path d="{smooth([(200, 640), (420, 470), (560, 380), (660, 360), (760, 400), (840, 470), (980, 560), (1100, 640)], False, 0.4)} Z" fill="#6a7a66"/>')
    d.poly([(560, 640), (760, 440), (850, 300), (930, 300), (1010, 420), (1200, 560), (1420, 640)], d.lin([(0, "#7d8a70", 1), (0.5, "#7d8a70", 1), (0.51, "#5a6654", 1), (1, "#5a6654", 1)], 0, 0, 1, 0))
    d.poly([(850, 300), (930, 300), (920, 312), (860, 312)], "#5a4a44")
    d.rect(0, 630, W, 60, "#7d9a5a")
    for i in range(60):
        x = R.uniform(0, W)
        d.circle(x, 640 + R.uniform(-6, 10), R.uniform(12, 24), R.choice(["#3f6a3a", "#4e7a44", "#5a8a4a"]))
    for x in (120, 160, 1500, 1540, 1800):
        cypress(d, x, 700, R.uniform(110, 150))
    # roofless houses: walls with broken tops, empty doorways
    x = -20
    while x < W:
        bw = R.uniform(120, 260)
        ht = R.uniform(90, 170)
        c = R.choice(["#e8d6b6", "#d9b48a", "#c98a6a", "#e2c8a0"])
        tops = [(x, 880)]
        for k in range(int(bw / 16) + 1):
            tops.append((x + k * 16, 880 - ht + R.uniform(0, 30) * (k % 3 == 0)))
        tops.append((x + bw, 880))
        d.add(f'<path d="M{" L".join(f"{a:.0f},{b:.0f}" for a, b in tops)} Z" fill="{c}"/>')
        d.rect(x + bw - 12, 880 - ht + 20, 12, ht - 20, mix(c, "#000000", 0.15))
        for wx in range(int(x + 24), int(x + bw - 40), 70):
            d.rect(wx, 880 - 90, 36, 90, "#4a3a30")
        if R.random() < 0.5:
            d.rect(x, 880 - 46, bw, 46, RED, 'opacity="0.7"')
        x += bw + R.uniform(-10, 20)
    # forum columns, some broken
    for k in range(8):
        cx = 700 + k * 64
        ht = 230 - (k % 3) * 50 - (60 if k in (2, 6) else 0)
        d.rect(cx - 16, 880 - ht, 32, ht, "#f1e6d0")
        d.rect(cx + 6, 880 - ht, 10, ht, "#d6c4a2")
        if k not in (2, 6):
            d.rect(cx - 22, 880 - ht - 10, 44, 12, "#e2d2b4")
    # the street, its paving and stepping stones
    d.rect(0, 880, W, 200, "#8e7a66")
    for row in range(6):
        y = 896 + row * 30
        for xx in range(-60 + (row % 2) * 40, W, 80):
            d.add(f'<path d="M{xx + 3},{y} L{xx + 76},{y} L{xx + 78},{y + 26} L{xx + 1},{y + 26} Z" fill="{R.choice(["#7a6858", "#867464", "#6e5e50"])}"/>')
    d.rect(0, 872, W, 16, "#cdb894")
    for k in range(3):
        d.ellipse(860 + k * 90, 980, 34, 14, "#cdb894")
    if people:
        crowd = []
        for k in range(12):
            v = R.uniform(26, 40) * (1 if k % 2 else -1)
            y = 900 + R.uniform(10, 160)
            x0 = R.uniform(0, W)
            crowd.append((y, k, v, x0))
        for y, k, v, x0 in sorted(crowd):
            x = (x0 + v * t + 200) % (W + 400) - 200
            d.add(tourist(x, y, 0.55 + (y - 900) / 900, 1 if v > 0 else -1, math.sin(t * 7 + k), k))
