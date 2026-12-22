"""Rocket artillery and air defence from reference photos, real size in metres: HIMARS, M270, TOS-1A, PHL-16, Patriot, Sky Sabre, S-400 and HQ-9.
TUBES gives the mouth of every tube with rockets in it, so each round leaves its own tube."""
from armour import *
OLIVE_RU = PARADE; TANCN = dict(base=(.300, .205, .120), camo=[(.150, .085, .045), (.075, .070, .035)], scale=.9, pixel=.15); USGREEN = dict(base=(.085, .092, .055)); USSAND = DESERT; BLUECN = JUNGLE
class Lorry(Build):
    def __init__(s, name, pal, **k): super().__init__(name, pal, **k); s.tubes = []
    def chassis(s, x0, x1, axles, w, r, tw=.42, z=None):
        k = s.k; z = z or r * 1.55; [k.box((x1 - x0, .12, .26), ((x0 + x1) / 2, y, z), s.D, bevel=.02) for y in (-.45, .45)]; k.boxes((.12, .95, .20), [(x0 + (x1 - x0) * i / 7, 0, z) for i in range(8)], s.D, bevel=.01)
        for x in axles:
            k.rod((x, -w + .2, r), (x, w - .2, r), .09, s.D, n=16); [s.k.box((r * 2.15, tw + .06, .03), (x, sy * w, r * 2 + .16), s.M, bevel=.01) for sy in (-1, 1)]; [s.k.box((.42, tw + .06, .03), (x + e * r * 1.20, sy * w, r * 2 + .04), s.M, rot=(0, 38 * e, 0), bevel=.01) for sy in (-1, 1) for e in (-1, 1)]; [k.box((1.1, .09, .035 ), (x, sy * .56, r + .16 + i * .04), s.S, bevel=.006) for sy in (-1, 1) for i in range(4)]; k.sphere(.22, (x, 0, r), s.D)
            for sy in (-1, 1): k.tyre(x, sy * w, r, tw, s.M)
        for sy in (-1, 1): k.rod((x1 - 2.6, sy * .92, z - .12), (x1 - 1.6 - .1, sy * .92, z - .12), .24, s.M, n=28, bevel=.03); s.box((.9, .42, .46), (x0 + 1.3, sy * .90, z + .02)); k.box((.05, .55, .30), (x0 - .02, sy * w, z - .30), s.RB, bevel=.01); k.box((.03, .16, .09), (x0 - .04, sy * (w - .1), z + .02), s.RED, bevel=.008)
    def cab(s, x0, x1, w, z0, z1, rake=.22, screens=2, nose=.0):
        """Armoured cab: bevelled box with split windscreen, doors with windows, steps, mirrors, grille and lamps."""
        k = s.k; zm = z0 + (z1 - z0) * .50; k.prism([(x0, z0), (x1, z0), (x1 + nose, z0 + .35), (x1 + nose * .5, zm), (x1 - rake, z1 - .06), (x1 - rake - .15, z1), (x0, z1)], -w, w, s.M, bevel=.05, seg=3); L = x1 - rake - x0
        for i in range(screens):
            a, b = -w + .13 + (2 * w - .26) * i / screens, -w + .13 + (2 * w - .26) * (i + 1) / screens; f = lambda t: x1 + nose * .5 - (rake + nose * .5) * t; q = [(f(.12), a + .05, zm + (z1 - .06 - zm) * .12), (f(.12), b - .05, zm + (z1 - .06 - zm) * .12), (f(.86), b - .07, zm + (z1 - .06 - zm) * .86), (f(.86), a + .07, zm + (z1 - .06 - zm) * .86)]; k.mesh([(x + .035, y, z) for x, y, z in q] + [(x - .05, y, z) for x, y, z in q], [(0, 1, 2, 3), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], s.G, bevel=.012); k.rod((q[0][0] + .06, (a + b) / 2, q[0][2]), (q[2][0] + .03, (a + b) / 2 + .22, q[2][2] - .12), .010, s.D, n=8)
        for sy in (-1, 1):
            k.box((L * .52, .04, (z1 - z0) * .84), (x0 + L * .62, sy * (w + .012), (z0 + z1) / 2 - .02), s.M, bevel=.015); k.box((L * .36, .03, (z1 - z0) * .30), (x0 + L * .64, sy * (w + .034), z0 + (z1 - z0) * .70), s.G, bevel=.02); k.box((.14, .04, .04), (x0 + L * .42, sy * (w + .045), z0 + (z1 - z0) * .46), s.S, bevel=.01)
            k.rod((x1 - rake * .5, sy * w, zm + .35), (x1 + .05, sy * (w + .26), zm + .42), .016, s.D, n=8); k.box((.07, .17, .36), (x1 + .05, sy * (w + .28), zm + .26), s.D, bevel=.02); k.boxes((.34, .10, .035), [(x0 + L * .62, sy * (w + .03), z0 - .14 - i * .22) for i in range(2)], s.S, bevel=.008); s.lamp(x1 + nose + .02, sy * (w - .22), z0 + .16, .085); k.box((.05, .10, .06), (x1 + nose + .02, sy * (w - .48), z0 + .16), simple('Amber', (.55, .20, .03), .3), bevel=.01)
        [k.box((.03, w * .9, .030), (x1 + nose + .012 - i * .002, 0, z0 + .10 + i * .055), s.D, bevel=.006) for i in range(6)]; k.box((.18, 2 * w + .06, .24), (x1 + nose + .02, 0, z0 - .16), s.M, bevel=.03); [k.box((.12, .06, .12), (x1 + nose + .14, y, z0 - .16), s.S, bevel=.02) for y in (-.6, .6)]; s.hatch(x0 + L * .5, .35, z1, .27, 0) if w > 1 else None; s.aerial(x0 + .15, w - .12, z1, 1.9)
        # what makes a lorry look used and built: seals round the glass, hinges, bolts, handles, guards, roof rack and visor
        f = lambda t: x1 + nose * .5 - (rake + nose * .5) * t; g = lambda t: zm + (z1 - .06 - zm) * t
        for i in range(screens):
            a, b = -w + .13 + (2 * w - .26) * i / screens, -w + .13 + (2 * w - .26) * (i + 1) / screens; c = [(f(.08) + .030, a + .015, g(.08)), (f(.08) + .030, b - .015, g(.08)), (f(.90) + .030, b - .035, g(.90)), (f(.90) + .030, a + .035, g(.90))]; [k.rod(p, q, .020, s.RB, n=8) for p, q in zip(c, c[1:] + c[:1])]; [k.cyl(.014, .03, (p[0] + (q[0] - p[0]) * t + .012, p[1] + (q[1] - p[1]) * t, p[2] + (q[2] - p[2]) * t), s.S, (0, 90, 0), n=6, bevel=0) for p, q in zip(c, c[1:] + c[:1]) for t in (.12, .37, .63, .88)]
        k.box((.24, 2 * w - .10, .025), (x1 - rake - .02, 0, z1 + .015), s.M, rot=(0, 14, 0), bevel=.006)
        for sy in (-1, 1):
            dx0, dx1, dz0, dz1 = x0 + L * .36, x0 + L * .88, (z0 + z1) / 2 - .02 - (z1 - z0) * .42, (z0 + z1) / 2 - .02 + (z1 - z0) * .42; Y = sy * (w + .034); [k.box((.05, .035, .12), (dx1 + .015, Y, z), s.M, bevel=.008) for z in (dz0 + .18, dz1 - .22)]; [k.cyl(.012, .02, (x, Y, z), s.S, (90, 0, 0), n=6, bevel=0) for x, z in [(dx0 + (dx1 - dx0) * i / 6, z) for i in range(7) for z in (dz0 + .035, dz1 - .035)] + [(x, dz0 + (dz1 - dz0) * i / 7) for i in range(1, 7) for x in (dx0 + .035, dx1 - .035)]]
            wx, wz, wl, wh = x0 + L * .64, z0 + (z1 - z0) * .70, L * .18, (z1 - z0) * .15; c = [(wx - wl, wz - wh), (wx + wl, wz - wh), (wx + wl, wz + wh), (wx - wl, wz + wh)]; [k.rod((p[0], sy * (w + .046), p[1]), (q[0], sy * (w + .046), q[1]), .017, s.RB, n=8) for p, q in zip(c, c[1:] + c[:1])]
            hx = dx0 - .07; k.rod((hx, sy * (w + .06), z0 + .30), (hx, sy * (w + .06), z1 - .25), .013, s.S, n=8); [k.rod((hx, sy * w, z), (hx, sy * (w + .06), z), .011, s.S, n=8) for z in (z0 + .30, z1 - .25)]; [k.box((.42, .02, .05), (x0 + L * .62, sy * (w + .09), z0 - .10 - i * .22), s.D, bevel=.004) for i in range(2)]
            k.rod((x1 + nose + .20, sy * (w - .10), z0 - .02), (x1 + nose + .16, sy * (w - .10), z0 + .42), .016, s.D, n=8); k.box((.16, .30, .13), (x1 + nose + .05, sy * (w - .36), z0 - .33), s.S, bevel=.02); k.sphere(.045, (x1 + nose + .15, sy * (w - .36), z0 - .36), s.S)
        [k.rod((x1 + nose + .18, -w + .10, z0 + z), (x1 + nose + .18, w - .10, z0 + z), .015, s.D, n=8) for z in (.02, .40)]; [k.rod((x1 + nose + .18, y, z0 - .02), (x1 + nose + .17, y, z0 + .42), .012, s.D, n=8) for y in (-w * .45, -w * .15, w * .15, w * .45)]
        rx0, rx1, rw, rz = x0 + .06, x0 + L * .46, w - .16, z1 + .15; [k.rod((rx0, y, rz), (rx1, y, rz), .014, s.S, n=8) for y in (-rw, 0, rw)]; [k.rod((x, -rw, rz), (x, rw, rz), .014, s.S, n=8) for x in (rx0, rx1)]; [k.rod((x, y, z1 - .02), (x, y, rz), .012, s.S, n=8) for x in (rx0, rx1) for y in (-rw, rw)]
        m = (rx0 + rx1) / 2; k.rod((m, -rw * .92, rz + .12), (m, -rw * .05, rz + .12), .115, s.TARP, n=20, bevel=.03); [k.rod((m, y, rz + .12), (m, y + .025, rz + .12), .123, s.D, n=20) for y in (-rw * .75, -rw * .25)]
    def deck(s, x0, x1, w, z, t=.10): s.k.box((x1 - x0, 2 * w, t), ((x0 + x1) / 2, 0, z), s.M, bevel=.02); [s.k.box((.06, 2 * w + .02, .05), (x0 + (x1 - x0) * (i + .5) / 8, 0, z + t / 2), s.D, bevel=.006) for i in range(8)]
    def pod(s, x0, x1, y0, y1, z0, z1, ny, nz, r, m=None, ribs=5, caps=()):
        """A box of launch tubes, open at the front; caps lists tubes still covered."""
        k = s.k; m = m or s.M; k.box((x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), m, bevel=.02); [k.box((.06, y1 - y0 + .05, z1 - z0 + .05), (x0 + (x1 - x0) * (i + .5) / ribs, (y0 + y1) / 2, (z0 + z1) / 2), m, bevel=.012) for i in range(ribs)]
        for i in range(ny):
            for j in range(nz):
                y, z = y0 + (y1 - y0) * (i + .5) / ny, z0 + (z1 - z0) * (j + .5) / nz
                for x, sg in ((x1, 1), (x0, -1)): k.rod((x - .02 * sg, y, z), (x + .03 * sg, y, z), r * 1.12, s.S, n=24); k.rod((x + .028 * sg, y, z), (x + .034 * sg, y, z), r * .95, s.B if (i, j) not in caps else s.M, n=24)
                s.tubes.append((x1 + .1, y, z))
    def jacks(s, xs, w, z):
        for x in xs:
            for sy in (-1, 1): s.k.rod((x, sy * w, .10), (x, sy * w, z), .075, s.S, n=18); s.k.cyl(.24, .07, (x, sy * w, .045), s.D, n=28, bevel=.015); s.k.box((.24, .30, .34), (x, sy * w, z), s.M, bevel=.03)
    def raise_(s, n0, piv, deg, t0=0): elevate(s, n0, piv, deg); s.tubes[t0:] = [lifted(q, piv, deg) for q in s.tubes[t0:]]

def himars():
    s = Lorry('Himars', USSAND, dust=(.36, .275, .175)); k = s.k; s.chassis(-3.35, 3.35, (2.35, -1.15, -2.55), 1.02, .585); s.cab(1.45, 3.25, 1.18, 1.10, 2.72, .30, 2); s.box((.75, 2.1, 1.05), (.98, 0, 1.78)); s.grille(.98, 0, 2.33, .6, 1.5, 6); k.rod((.72, 1.0, 1.5), (.72, 1.0, 2.75), .07, s.D, n=18); s.deck(-3.4, .5, 1.12, 1.22); s.jacks((-3.1,), 1.0, .95)
    k.part = 'turret'; k.cyl(.92, .20, (-1.9, 0, 1.38), s.D, n=48); k.box((2.0, 1.7, .22), (-1.9, 0, 1.56), s.M, bevel=.03); [k.box((.5, .12, .62), (-2.9, y, 1.85), s.M, bevel=.03) for y in (-.62, .62)]; n0 = len(k.obs); piv = (-2.95, 1.95); s.pod(-3.35, .75, -.54, .54, 1.78, 2.66, 3, 2, .135, simple('PodGreen', (.065, .072, .042), .8, noise=.15)); k.box((4.15, .10, .16), (-1.3, .62, 1.84), s.M, bevel=.02); k.box((4.15, .10, .16), (-1.3, -.62, 1.84), s.M, bevel=.02); [k.box((.12, 1.34, .10), (x, 0, 2.72), s.M, bevel=.02) for x in (-3.2, .55)]; s.raise_(n0, piv, 34)
    [k.rod((-1.35, y, 1.62), lifted((-.9, y, 1.80), piv, 34), .055, s.S, n=16) for y in (-.45, .45)]; k.part = 'body'; s.marks('HQ 21', 1.9, 1.225, 1.35, .17); return s
def m270():
    s = Lorry('M270', BRITISH); k = s.k; s.shell([(3.35, [(1.05, .80), (1.12, .92), (1.12, 1.10), (1.08, 1.16)]), (3.0, [(1.05, .54), (1.12, .96), (1.44, 1.10), (1.40, 1.30)]), (-3.2, [(1.05, .48), (1.12, .98), (1.48, 1.10), (1.44, 1.34)]), (-3.45, [(1.05, .66), (1.12, 1.0), (1.46, 1.12), (1.40, 1.32)])])
    s.run(1.33, .50, [2.05 - i * .84 for i in range(6)], .305, -2.95, 2.80, .72, 88); s.cab(1.05, 3.05, 1.38, 1.30, 2.45, .55, 3, .10); s.box((.75, 2.6, 1.0), (.62, 0, 1.84)); s.grille(.62, 0, 2.37, .6, 2.0, 6)
    for sy in (-1, 1): s.side(sy, -3.1, .2, 1.08, 1.32, 1.50, 1.50, 5, 1, .02); s.tools(sy, -1.0, 1.55, 1.22); k.box((.02, .12, .07), (-3.50, sy * 1.30, 1.22), s.RED, bevel=.006)
    k.part = 'turret'; k.cyl(1.05, .18, (-1.75, 0, 1.42), s.D, n=48); n0 = len(k.obs); piv = (-2.7, 1.75); [s.pod(-3.35, .75, y - .50, y + .50, 1.72, 2.50, 3, 2, .125, simple('PodGreen', (.065, .072, .042), .8, noise=.15), 4) for y in (-.56, .56)]; k.box((4.2, 2.50, .20), (-1.3, 0, 1.62), s.M, bevel=.03); [k.box((4.2, .10, .98), (-1.3, y, 2.08), s.M, bevel=.03) for y in (-1.20, 1.20)]; k.box((4.0, 2.4, .08), (-1.35, 0, 2.62), s.M, bevel=.02); s.raise_(n0, piv, 32); [k.rod((-1.0, y, 1.50), lifted((-.5, y, 1.62), piv, 32), .06, s.S, n=16) for y in (-.8, .8)]; k.part = 'body'; s.marks('34', 1.6, 1.43, 1.62, .22); return s
def tos():
    s = Lorry('Tos', RUSSIAN); k = s.k; s.shell([(3.45, [(1.0, .84), (1.06, .92), (1.06, 1.02), (1.0, 1.06)]), (3.05, [(1.02, .54), (1.08, .94), (1.62, 1.08), (1.56, 1.16)]), (1.95, [(1.02, .46), (1.10, .98), (1.70, 1.08), (1.64, 1.38)]), (-3.0, [(1.02, .46), (1.10, .98), (1.70, 1.08), (1.64, 1.42)]), (-3.45, [(1.0, .70), (1.08, 1.0), (1.66, 1.10), (1.56, 1.36)])])
    s.run(1.40, .56, [2.45 - i * .96 for i in range(6)], .375, -3.02, 3.04, .76, 94, front=False); s.front(3.40, 1.05, 2.0, 1.37, .98, 1.30, 5, 2, .045); s.hatch(1.75, 0, 1.40, .30, 3, -40, 40); louvres(s, -3.1, -2.2, 1.2, 1.43, 6); drums(s, -3.72, 1.24, .27, .95)
    for sy in (-1, 1): skirt(s, sy, -3.1, 3.0, .86, 1.36, 1.71, 6, .02, ((3.05, 1.14), (1.95, 1.38))); s.lamp(3.10, sy * 1.30, 1.26, .09); k.box((.02, .12, .07), (-3.50, sy * 1.36, 1.24), s.RED, bevel=.006)
    k.part = 'turret'; k.cyl(1.05, .16, (-.6, 0, 1.48), s.D, n=48); k.box((1.7, 1.7, .26), (-.6, 0, 1.66), s.M, bevel=.04); [k.box((.7, .14, .72), (-1.0, y, 1.98), s.M, bevel=.03) for y in (-.86, .86)]; n0 = len(k.obs); piv = (-1.0, 2.10); s.pod(-2.35, 1.55, -1.30, 1.30, 1.92, 2.90, 8, 3, .118, None, 4); k.box((3.4, 2.7, .10), (-.4, 0, 2.97), s.M, bevel=.02); [k.box((.9, .12, .5), (.2, y, 2.4), s.M, bevel=.02) for y in (-1.36, 1.36)]; s.raise_(n0, piv, 24); [k.rod((.0, y, 1.72), lifted((.5, y, 1.95), piv, 24), .06, s.S, n=16) for y in (-.6, .6)]; sight(s, .10, .95, 1.75, .30, .36); k.part = 'body'; s.marks('541', 1.0, 1.745, 1.10, .24); return s
def _eight(name, pal, w=1.18, r=.62, L=(-5.3, 5.0), axles=(3.7, 2.05, -2.2, -3.75), **k): s = Lorry(name, pal, **k); s.chassis(L[0], L[1], axles, w, r); return s
def phl16():
    s = _eight('PHL16', TANCN); k = s.k; s.cab(2.95, 4.95, 1.42, 1.18, 2.98, .28, 2); s.box((1.25, 2.6, 1.35), (2.15, 0, 1.92)); s.grille(2.15, 0, 2.62, 1.0, 1.9, 7); s.deck(-5.3, 1.45, 1.42, 1.32); s.jacks((1.05, -5.0), 1.30, 1.0); [s.box((1.5, .30, .5), (-.6, sy * 1.28, 1.02)) for sy in (-1, 1)]
    k.part = 'turret'; k.cyl(1.2, .22, (-3.0, 0, 1.50), s.D, n=48); k.box((2.4, 1.9, .24), (-3.0, 0, 1.72), s.M, bevel=.03); n0 = len(k.obs); piv = (-4.3, 2.10); [s.pod(-5.1, 1.7, y - .62, y + .62, 1.95, 3.05, 2, 2, .20, None, 8) for y in (-.68, .68)]; k.box((6.6, 2.4, .16), (-1.7, 0, 1.86), s.M, bevel=.03); s.raise_(n0, piv, 30); [k.rod((-2.2, y, 1.84), lifted((-1.4, y, 1.88), piv, 30), .09, s.S, n=18) for y in (-.6, .6)]; k.part = 'body'; s.marks('Z 7341', 3.5, 1.465, 1.45, .20); return s
def patriot():
    s = Lorry('Patriot', dict(base=(.070, .085, .040), camo=[(.085, .055, .030), (.016, .017, .014)], scale=.8)); k = s.k; s.chassis(-3.4, 4.9, (4.0, 1.4, -.1, -2.4), 1.02, .56); s.cab(3.1, 5.0, 1.18, 1.05, 2.60, .34, 2, .25); s.box((.8, 2.1, 1.0), (2.62, 0, 1.60)); s.deck(-3.5, 2.1, 1.22, 1.20); s.box((1.3, 2.1, 1.05), (1.35, 0, 1.78)); s.grille(1.35, 0, 2.33, 1.0, 1.4, 7); s.jacks((.4, -3.2), 1.45, .9)
    k.part = 'turret'; k.cyl(1.05, .20, (-1.9, 0, 1.38), s.D, n=48); k.box((2.4, 2.2, .20), (-1.9, 0, 1.56), s.M, bevel=.03); n0 = len(k.obs); piv = (-2.9, 1.95)
    for y in (-.62, .62):
        for z in (2.45, 3.62): s.pod(-3.2, 2.6, y - .54, y + .54, z - .54, z + .54, 1, 1, .46, None, 6)
    k.box((5.4, 2.3, .16), (-.5, 0, 1.84), s.M, bevel=.03); s.raise_(n0, piv, 38); [k.rod((-1.2, y, 1.66), lifted((-.2, y, 1.86), piv, 38), .08, s.S, n=18) for y in (-.8, .8)]; k.part = 'body'; s.marks('1-7 ADA', 3.95, 1.225, 1.3, .15); return s
def upright(s, x, z0, h, spots, r, ribs=5, y=0., m=None):
    """Launch canisters standing on end."""
    k = s.k; m = m or s.M
    for px, py in spots:
        k.rod((x + px, y + py, z0), (x + px, y + py, z0 + h), r, m, n=36, bevel=.02); k.rod((x + px, y + py, z0 + h - .02), (x + px, y + py, z0 + h + .05), r * 1.06, s.D, n=36, bevel=.01); k.rod((x + px, y + py, z0 + h + .045), (x + px, y + py, z0 + h + .055), r * .92, s.B, n=30); [k.rod((x + px, y + py, z0 + h * (i + .5) / ribs - .035), (x + px, y + py, z0 + h * (i + .5) / ribs + .035), r * 1.07, m, n=36) for i in range(ribs)]; s.tubes.append((x + px, y + py, z0 + h + .15))
def skysabre():
    s = Lorry('SkySabre', BRITISH); k = s.k; s.chassis(-4.1, 4.2, (3.0, -1.5, -2.95), 1.06, .60); s.cab(2.1, 4.1, 1.22, 1.12, 2.85, .24, 2); s.box((.7, 2.2, 1.2), (1.62, 0, 1.85)); s.deck(-4.2, 1.2, 1.24, 1.30); s.jacks((.7, -3.9), 1.22, 1.0); s.box((.9, 2.1, .9), (.55, 0, 1.82))
    k.part = 'turret'; k.box((1.2, 2.2, .5), (-3.2, 0, 1.62), s.M, bevel=.04); k.box((.30, 2.2, 3.5), (-3.0, 0, 3.3), s.M, bevel=.04); s.tubes = []; n0 = len(k.obs)
    for i in range(4):
        for j in range(2):
            y, x = -.78 + i * .52, -3.42 - j * .52; k.box((.46, .46, 3.35), (x, y, 3.52), s.M, bevel=.035); [k.box((.50, .50, .07), (x, y, 2.3 + q * .8), s.D, bevel=.01) for q in range(4)]; k.box((.40, .40, .05), (x, y, 5.21), s.D, bevel=.01); k.box((.32, .32, .02), (x, y, 5.24), s.B, bevel=0); s.tubes.append((x, y, 5.35))
    [k.rod((-1.9, y, 1.5), (-2.85, y, 3.6), .07, s.S, n=18) for y in (-.7, .7)]; k.part = 'body'; s.marks('16 RA', 3.0, 1.265, 1.35, .17); return s
def s400():
    s = Lorry('S400', PARADE, dust_h=.7); k = s.k; s.chassis(-6.4, 6.2, (5.0, 2.9, 1.5, -3.4, -4.75, -6.0), 1.16, .60); s.cab(4.35, 6.25, 1.34, 1.15, 2.80, .26, 2); s.box((1.2, 2.5, 1.2), (3.5, 0, 1.78)); s.grille(3.5, 0, 2.40, .9, 1.8, 6); s.deck(-6.4, 1.9, 1.30, 1.25); s.box((1.6, 2.4, 1.3), (1.6, 0, 1.95)); s.jacks((.4, -2.2, -6.2), 1.45, .95); k.part = 'turret'; k.box((.5, 2.5, 3.6), (-5.3, 0, 3.1), s.M, bevel=.04); k.box((1.3, 2.5, .4), (-5.9, 0, .92), s.M, bevel=.04); upright(s, -6.25, .72, 7.6, [(-.45, -.56), (-.45, .56), (.55, -.56), (.55, .56)], .50, 7); [k.rod((-3.6, y, 1.4), (-5.1, y, 4.2), .09, s.S, n=20) for y in (-.8, .8)]; k.part = 'body'; s.marks('5P85', 5.2, 1.385, 1.4, .20); return s
def hq9():
    s = _eight('HQ9', JUNGLE, r=.62, L=(-5.4, 5.1), axles=(3.9, 2.3, -2.5, -4.05)); k = s.k; s.cab(3.15, 5.05, 1.40, 1.18, 2.90, .22, 2); s.box((1.5, 2.6, 1.5), (2.25, 0, 2.0)); s.grille(2.25, 0, 2.77, 1.1, 1.9, 7); s.deck(-5.4, 1.35, 1.36, 1.32); s.jacks((1.0, -4.9), 1.40, 1.0); k.part = 'turret'; k.box((.5, 2.4, 3.2), (-4.7, 0, 3.0), s.M, bevel=.04); k.box((1.2, 2.4, .4), (-5.4, 0, 1.0), s.M, bevel=.04); upright(s, -5.65, .80, 6.9, [(-.42, -.50), (-.42, .50), (.44, -.50), (.44, .50)], .42, 6); [k.rod((-3.1, y, 1.45), (-4.5, y, 3.9), .085, s.S, n=20) for y in (-.75, .75)]; k.part = 'body'; s.marks('20-19', 4.0, 1.445, 1.42, .24); return s
LAUNCH = dict(himars=(himars, 'Himars', -1.9, 34), m270=(m270, 'M270', -1.75, 32), tos=(tos, 'Tos', -.6, 24), phl16=(phl16, 'PHL16', -3.0, 30), patriot=(patriot, 'Patriot', -1.9, 38), skysabre=(skysabre, 'SkySabre', -3.2, 90), s400=(s400, 'S400', -5.6, 90), hq9=(hq9, 'HQ9', -5.1, 90))
