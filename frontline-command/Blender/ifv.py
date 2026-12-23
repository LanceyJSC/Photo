"""Infantry fighting vehicles, built from reference photos to real size (metres): Bradley, Warrior, Ajax, BMP-3 and ZBD-04A.
They share small parts such as skirts, hatches, sights and stowage, but each has its own hull, running gear and turret."""
from kit import *; import battlefield as T; import parts as PT; from parts import At, bolt, weld, tube, bend, handle
DESERT = dict(base=(.325, .258, .170)); BRITISH = dict(base=(.060, .072, .036), camo=[(.016, .017, .014)], scale=.75); NATO = dict(base=(.070, .085, .040), camo=[(.085, .055, .030), (.016, .017, .014)], scale=.85); RUSSIAN = dict(base=(.045, .062, .036)); CHINESE = dict(base=(.055, .080, .030), camo=[(.190, .115, .045), (.018, .026, .014)], scale=.9, pixel=.10)

class Build:
    def __init__(s, name, pal, **k):
        s.k = T.Piece('SM_' + name); s.M = paint(name + 'Paint', **{**dict(rough=.70, wear=.9, streaks=.55, chip=(.09, .082, .068), dust=(.190, .150, .102), dust_h=1.1), **k}, **pal)
        s.S, s.D, s.G, s.RB, s.B = STEEL(), DARK(), glass(), RUBBER(), simple('Bore', (.002, .002, .002), .9); s.LAMP = simple('Lamp', (.40, .41, .42), .10, .85); s.TARP = simple('Tarp', (.080, .078, .046), .95, noise=.35, nscale=8, bump=.9); s.RED = simple('TailLamp', (.35, .012, .008), .2); s.WOOD = simple('Haft', (.17, .10, .05), .85, noise=.4, nscale=12)
    def tiles(s, q, nu, nv, th, gap=.007, m=None, bolts=True, skip=()):
        """Plates laid over the flat face with corners q (a-b along u, a-d along v), standing th proud of it."""
        k = s.k; m = m or s.M; a, b, c, d = map(Vector, q); at = lambda u, v: a.lerp(b, u).lerp(d.lerp(c, u), v); n = (b - a).cross(d - a).normalized(); lu, lv = max(.01, (b - a).length), max(.01, (d - a).length); gu, gv = gap / lu, gap / lv
        for i in range(nu):
            for j in range(nv):
                if (i, j) in skip: continue
                u0, u1, v0, v1 = i / nu + gu, (i + 1) / nu - gu, j / nv + gv, (j + 1) / nv - gv; c0 = [at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)]
                k.mesh([tuple(x - n * .02) for x in c0] + [tuple(x + n * th) for x in c0], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, bevel=.007)
                if bolts:
                    bu, bv = .055 / lu, .055 / lv
                    for u, v in ((u0 + bu, v0 + bv), (u1 - bu, v0 + bv), (u1 - bu, v1 - bv), (u0 + bu, v1 - bv)): x = at(u, v) + n * th; k.rod(x - n * .004, x + n * .010, .013, m, n=6)
    def side(s, sy, x0, x1, z0, z1, y0, y1, nu, nv, th, **k):
        """Plates on a side wall from x0 (rear) to x1 (front); y0 and y1 are the wall's distance out at its foot and top."""
        a, b, c, d = (x0, sy * y0, z0), (x1, sy * y0, z0), (x1, sy * y1, z1), (x0, sy * y1, z1); s.tiles([a, b, c, d] if sy < 0 else [b, a, d, c], nu, nv, th, **k)
    def front(s, x0, z0, x1, z1, y0, y1, nu, nv, th, **k): s.tiles([(x0, -y0, z0), (x0, y0, z0), (x1, y1, z1), (x1, -y1, z1)], nu, nv, th, **k)   # plates on a sloping bow, from its foot to its top
    def shell(s, st, **k):
        """Hull or turret from stations (x, [(half width, z), ...] from the keel up), all with the same number of points."""
        n = len(st[0][1]); v, f = [], []
        for x, q in st: v += [(x, -w, z) for w, z in q] + [(x, w, z) for w, z in reversed(q)]
        N = 2 * n
        for j in range(len(st) - 1): f += [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i) for i in range(N)]
        s.k.mesh(v, f + [tuple(range(N)), tuple(range((len(st) - 1) * N, len(st) * N))], s.M, **{**dict(bevel=.010), **k})
        for (xa, qa), (xb, qb) in zip(st, st[1:]):
            for i in range(1, n):
                (wa, za), (wb, zb) = qa[i], qb[i]
                if min(za, zb) > .75 and math.dist((xa, wa, za), (xb, wb, zb)) > .3: [weld(s.k, [(xa, sy * wa, za), (xb, sy * wb, zb)], s.M, .009, i) for sy in (-1, 1)]
        for x, q in st[1:-1]: [weld(s.k, [(x, sy * a[0], a[1]), (x, sy * b[0], b[1])], s.M, .008, 3) for a, b in zip(q[1:], q[2:]) for sy in (-1, 1) if a[1] > .9]
    def run(s, y, w, wheels, r, x0, x1, zt, links, front=True, idler=.78):
        """Tracks, wheels, toothed sprockets (at the front on most of these), shock absorbers and return rollers."""
        for sy in (-1, 1):
            s.k.track(sy * y, w, wheels, r, x0, x1, zt, s.M, idler=idler, links=links); cx = x1 if front else x0; R0 = r * idler + .02
            for i in range(12): t = i * math.pi / 6; s.k.box((.08, .05, .06), (cx + R0 * math.cos(t), sy * (y + w * .36), zt + R0 * math.sin(t)), s.S, rot=(0, -math.degrees(t), 0), bevel=.008)
            for x in wheels: s.k.rod((x, sy * (y - w * .55), r + .03), (x + .34, sy * (y - w * .55), r + .27), .055, s.D, n=12)
            for x in ((wheels[0] + wheels[1]) / 2, (wheels[-1] + wheels[-2]) / 2): s.k.rod((x, sy * (y - w * .2), zt + r * idler - .09), (x, sy * (y + w * .2), zt + r * idler - .09), .10, s.RB, n=20)
    def fender(s, y0, y1, x1, zt, rad, xb, zb, a1=12, flap=.24, square=False, web=.10):
        """Front wings: sheet steel that follows the track down over the idler, a rolled edge, a side web and a rubber flap."""
        k = s.k; A = [R(a) for a in ((78, 40, a1) if square else range(92, a1 - 1, -8))]; C = lambda q: [(x1 + q * math.cos(a), zt + q * math.sin(a)) for a in A]; o, i = C(rad), C(rad - .016)
        if square: d = lambda q, f: (q[0] + f * .05, q[1] + f * .03); o = [o[0], d(o[1], 1), o[2]]; i = [i[0], d(i[1], 1), i[2]]
        for sy in (-1, 1):
            a, b = sorted((sy * y0, sy * y1)); P = [(xb, zb)] + o; k.prism(P + [(x, z) for x, z in reversed(i)] + [(xb, zb - .03)], a, b, s.M, bevel=.004); out = sy * y1
            W = [(x, z) for x, z in P if x > x1 - .55] or P[-3:]; W = [(x1 - .55, max(z for _, z in P[1:]))] + [q for q in W if q[0] > x1 - .5]; n = len(W); inner = [(x1 + (x - x1) * (1 - web / rad), zt + (z - zt) * (1 - web / rad)) for x, z in W]
            for (p, q), (u, v) in zip(zip(W, W[1:]), zip(inner, inner[1:])): k.mesh([(p[0], out - sy * .012, p[1]), (q[0], out - sy * .012, q[1]), (v[0], out - sy * .012, v[1]), (u[0], out - sy * .012, u[1]), (p[0], out, p[1]), (q[0], out, q[1]), (v[0], out, v[1]), (u[0], out, u[1])], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], s.M, bevel=0)
            tube(k, [(x, out, z) for x, z in P[1:]], .012, s.M, 8); ex, ez = P[-1]; k.rod((ex, a, ez), (ex, b, ez), .013, s.M, n=8)
            if flap: k.prism([(ex + .006, ez + .03), (ex + .020, ez - flap * .5), (ex - .02, ez - flap), (ex - .034, ez - flap), (ex + .006, ez - flap * .5), (ex - .010, ez + .03)], a + .02, b - .02, s.RB, bevel=.004); [bolt(k, (ex + .012, a + (b - a) * (j + .5) / 5, ez), (1, 0, 0), .010, .010, s.M) for j in range(5)]
            [bolt(k, (xb + (P[1][0] - xb) * f, out - sy * .035, zb + (P[1][1] - zb) * f + .002), (0, 0, 1), .010, .010, s.M) for f in (.1, .35, .6, .85)]
    def hatch(s, x, y, z, r, scopes=5, a0=-90, a1=90, domed=True):
        k = s.k; k.cyl(r * 1.52, .045, (x, y, z + .008), s.M, n=60, bevel=.010); k.cyl(r * 1.24, .075, (x, y, z + .045), s.M, r2=r * 1.14, n=56, bevel=.008); PT.hatch(k, (x, y, z + .066), r, s.M, 0, seat=False); [bolt(k, (x + r * 1.44 * math.cos(R(a)), y + r * 1.44 * math.sin(R(a)), z + .034), (0, 0, 1), .010, .010, s.M) for a in range(0, 360, 24)]
        for i in range(scopes): a = a0 + (a1 - a0) * i / max(1, scopes - 1); q = r * 1.36; PT.periscope(k, (x + q * math.cos(R(a)), y + q * math.sin(R(a)), z + .022), a, s.M, min(.21, r * .62), .115)
    def lamp(s, x, y, z, r=.085):
        k = s.k; PT.lamp(k, (x + .02, y, z), s.M, 0, r * .84); k.box((.10, .05, .05), (x - .05, y, z - r * 1.15), s.M, bevel=.010); g = r * 1.45; [PT.guard(k, [(x - .10, y + o, z - g), (x + .13, y + o, z - g * .7), (x + .13, y + o, z + g * .9), (x - .10, y + o, z + g)], s.M, .010) for o in (-g, g)]; k.rod((x + .13, y - g, z + g * .75), (x + .13, y + g, z + g * .75), .010, s.M, n=8); k.rod((x + .13, y - g, z - g * .5), (x + .13, y + g, z - g * .5), .010, s.M, n=8)
    def smoke(s, x, y, z, sy, n=4, rows=1, step=.13):
        c = (n - 1) / 2; PT.smoke(s.k, (x - c * step * .55 + .03, y + sy * (c * step * .72 + .02), z + .05 * rows), sy * 52, s.M, n, rows, .040, 24, 7, .102)
    def aerial(s, x, y, z, l): PT.antenna(s.k, (x, y, z), (-l * .13, .02 * l * (1 if y > 0 else -1)), l * .85)
    def cable(s, pts, r=.016): PT.cable(s.k, [(x, y, z + .018) for x, y, z in pts], r)
    def kit(s, sy, x, y, z, seed=0):
        """Things crews tie on: a rolled tarpaulin, rucksacks, a jerrycan, an ammunition box."""
        k = s.k; PT.bedroll(k, (x - .52, sy * y, z + .115), (x + .30, sy * y, z + .115), .115, seed); PT.pack(k, (x + .55, sy * y, z), (.34, .26, .34), seed + 1, 8 + seed); PT.jerrycan(k, (x - .74, sy * y, z), 86, s.M)
    def tools(s, sy, x, y, z): q = At(s.k, (x, sy * (y - .01), z - .12), 0); q.M = q.M @ Matrix.Rotation(R(-90 * sy), 4, 'X'); PT.tools(q, (0, -.12, 0))
    def grille(s, x, y, z, lx, ly, n, tilt=0): q = At(s.k, (x, y, z), 0, -tilt); PT.louvres(q, lx / 2, -lx / 2, -ly / 2, ly / 2, .004, s.M, step=max(.045, lx / n * .5)); [bolt(q, (e * (lx / 2 + .002), ly * f, .040), (0, 0, 1), .011, .010, s.M) for e in (-1, 1) for f in (-.45, -.15, .15, .45)]
    def barrel(s, x0, x1, z, r, y=0, brake='slot', sleeve=0):
        k = s.k; L = x1 - x0; keep = k.part; k.part = 'gun'; k.rod((x0, y, z), (x0 + L * .30, y, z), r * 1.7, s.D, r2=r * 1.35, n=28, bevel=.006); k.rod((x0 + L * .29, y, z), (x1, y, z), r * 1.12, s.D, r2=r * .92, n=28)
        for i in range(sleeve): q = x0 + L * (.36 + .5 * i / max(1, sleeve)); k.rod((q, y, z), (q + .025, y, z), r * 1.35, s.S, n=24)
        k.rod((x1 - .24, y, z), (x1, y, z), r * 1.65, s.D, n=24, bevel=.008)
        if brake == 'slot': [k.box((.035, r * 3.6, r * 1.5), (x1 - .20 + i * .06, y, z), s.B, bevel=0) for i in range(3)]
        k.rod((x1 - .01, y, z), (x1 + .002, y, z), r * .8, s.B, n=20); k.part = keep
    def box(s, size, loc, rot=(0, 0, 0), **k):
        """Stowage bin: pressed sides, overhanging lid, hinges, two latches and a handle."""
        lx, ly, lz = size; sg = 1 if loc[1] >= 0 else -1; q = At(s.k, loc); q.M = q.M @ Matrix.Rotation(R(rot[2]), 4, 'Z') @ Matrix.Rotation(R(rot[1]), 4, 'Y') @ Matrix.Rotation(R(rot[0]), 4, 'X'); M = s.M; q.box((lx, ly, lz), (0, 0, 0), M, bevel=.014); f = sg * ly / 2
        if min(lx, lz) < .14: return
        q.box((lx + .024, ly + .024, .030), (0, 0, lz / 2 + .004), M, bevel=.007); q.box((lx * .86, .012, lz * .52), (0, f, -lz * .10), M, bevel=.006)
        for u in ((-.32, .32) if lx > .4 else (0,)): q.box((.045, .018, .085), (u * lx, f + sg * .010, lz / 2 - .045), s.S, bevel=.005); q.rod((u * lx - .035, f + sg * .022, lz / 2 - .075), (u * lx + .035, f + sg * .022, lz / 2 - .075), .007, s.S, n=8); q.rod((u * lx - .05, -f, lz / 2 + .008), (u * lx + .05, -f, lz / 2 + .008), .012, M, n=10)
        handle(q, (-.07, f, -lz * .02), (.07, f, -lz * .02), .035, (0, sg, 0), .008, M)
    def marks(s, text, x, y, z, size=.22):
        W = simple('Marking', (.55, .55, .50), .8, noise=.25, nscale=30)
        for sy in (-1, 1): t = s.k.text(text, size, (x, sy * y, z), W, depth=.001); t.rotation_euler = (R(90), 0, R(180) if sy > 0 else 0)

def bradley():
    s = Build('Bradley', DESERT, dust=(.36, .275, .175)); k = s.k
    # hull: long shallow bow, straight armoured sides that lean in above the skirts, flat roof
    s.shell([(3.22, [(1.02, .86), (1.50, 1.02), (1.50, 1.14), (1.44, 1.20)]), (2.90, [(1.02, .56), (1.60, .98), (1.62, 1.32), (1.50, 1.38)]), (1.42, [(1.02, .46), (1.62, .98), (1.64, 1.52), (1.30, 1.96)]), (-3.05, [(1.02, .46), (1.62, .98), (1.64, 1.52), (1.30, 2.00)]), (-3.22, [(1.02, .62), (1.58, 1.0), (1.60, 1.50), (1.28, 1.96)])])
    s.run(1.33, .53, [2.02 - i * .78 for i in range(6)], .305, -2.78, 2.78, .70, 84)
    s.front(2.86, 1.375, 1.50, 1.93, 1.36, 1.20, 3, 2, .022); s.front(3.235, .90, 3.215, 1.18, 1.35, 1.35, 1, 1, .015); k.boxes((.30, .035, .06), [(2.30 - .10 * (i % 2), -1.05 + i * .16, 1.66) for i in range(8)], s.M, rot=(0, 22, 0), bevel=.01)
    s.grille(1.98, -.62, 1.775, .62, .92, 9, 22.4); s.hatch(1.30, .78, 1.965, .30, 4, -60, 80); s.lamp(3.10, 1.12, 1.38); s.lamp(3.10, -1.12, 1.38); s.cable([(3.0, -.9, 1.40), (2.72, -.5, 1.52), (2.66, .1, 1.55), (2.82, .55, 1.48), (3.05, .82, 1.38)], .019)
    for sy in (-1, 1):
        s.side(sy, -3.02, 2.72, .80, 1.50, 1.655, 1.665, 6, 1, .040); s.side(sy, -3.0, 1.35, 1.56, 1.95, 1.62, 1.33, 5, 1, .025); s.side(sy, 1.45, 2.85, 1.02, 1.30, 1.64, 1.64, 1, 1, .02)
        k.box((.30, .06, .16), (3.28, sy * .72, .98), s.S, bevel=.03); k.rod((3.30, sy * .72, .90), (3.42, sy * .72, .90), .05, s.S, n=16); k.box((.04, .52, .30), (3.18, sy * 1.33, .80), s.RB, bevel=.008); k.box((.04, .52, .34), (-3.20, sy * 1.33, .72), s.RB, bevel=.008)
        k.box((.05, .18, .11), (-3.25, sy * 1.30, 1.52), s.M, bevel=.012); k.box((.02, .10, .06), (-3.28, sy * 1.30, 1.52), s.RED, bevel=.006); s.box((.75, .26, .34), (-2.72, sy * 1.18, 2.13)); s.tools(sy, .3, 1.70, 1.62)
    # rear ramp and its door, cargo hatch
    k.box((.09, 2.10, 1.12), (-3.27, 0, 1.36), s.M, bevel=.03); k.box((.05, .68, .92), (-3.33, .30, 1.38), s.M, bevel=.02); k.boxes((.05, .06, .10), [(-3.36, .58, z) for z in (1.10, 1.66)], s.S, bevel=.01); s.tiles([(-2.75, -.72, 2.0), (-1.62, -.72, 2.0), (-1.62, .72, 2.0), (-2.75, .72, 2.0)], 1, 2, .045); s.kit(1, -1.3, 1.05, 2.0); s.kit(-1, -2.0, 1.0, 2.05, 6)
    # two-man turret, right of centre, with the TOW box folded on its left cheek
    cy = -.28; k.part = 'turret'; k.cyl(.98, .12, (.10, cy, 2.02), s.D, n=60); st = [(1.02, [(.34, 2.14), (.52, 2.20), (.50, 2.44), (.34, 2.50)]), (.66, [(.72, 2.10), (.86, 2.16), (.80, 2.56), (.62, 2.70)]), (-.50, [(.92, 2.10), (1.06, 2.16), (.98, 2.60), (.80, 2.74)]), (-.98, [(.86, 2.12), (.98, 2.18), (.92, 2.58), (.76, 2.70)])]
    n0 = len(k.obs); s.shell(st); s.side(-1, -.92, -.48, 2.20, 2.54, 1.02, .95, 1, 1, .022); s.side(-1, -.46, .60, 2.20, 2.54, 1.06, .86, 2, 1, .022); s.side(1, -.46, .60, 2.20, 2.54, 1.06, .86, 2, 1, .022)
    s.hatch(-.12, .36, 2.74, .30, 6, -100, 160); s.hatch(-.10, -.42, 2.73, .27, 4, -90, 60); s.box((.44, .40, .30), (.40, -.38, 2.80)); k.box((.03, .28, .18), (.625, -.38, 2.83), s.G, bevel=.008); s.box((.34, .30, .34), (.36, .26, 2.86)); k.box((.03, .20, .20), (.535, .26, 2.90), s.G, bevel=.008)
    k.box((1.34, .40, .52), (-.12, 1.28, 2.46), s.M, bevel=.03); k.box((.05, .36, .48), (.57, 1.28, 2.46), s.M, bevel=.02); [k.cyl(.105, .03, (.605, 1.28, z), s.D, (0, 90, 0), n=28) for z in (2.33, 2.59)]; k.rod((-.10, .95, 2.42), (-.10, 1.12, 2.42), .10, s.S, n=20); s.smoke(.86, -.56, 2.20, -1, 4); s.smoke(.86, .56, 2.20, 1, 4)
    k.box((.50, 1.50, .30), (-1.22, 0, 2.34), s.M, bevel=.03); k.boxes((.42, .44, .025), [(-1.22, y, 2.50) for y in (-.5, 0, .5)], s.M, bevel=.008); [k.rod((-1.50, y, 2.22), (-1.50, y, 2.62), .014, s.S, n=8) for y in (-.7, -.35, 0, .35, .7)]; k.rod((-1.50, -.72, 2.62), (-1.50, .72, 2.62), .014, s.S, n=8); s.kit(1, -1.28, .30, 2.50); s.aerial(-.86, .80, 2.68, 2.1); s.aerial(-.86, -.80, 2.68, 1.8)
    k.box((.40, .56, .34), (1.08, 0, 2.33), s.M, bevel=.05); k.rod((1.10, -.20, 2.33), (1.50, -.20, 2.33), .030, s.D, n=16); s.barrel(1.22, 3.02, 2.33, .036, 0, 'slot', 2); [setattr(o, 'location', o.location + Vector((0, cy, 0))) for o in k.obs[n0:]]
    k.part = 'body'; s.marks('B23', -1.0, 1.712, 1.12, .24); return k.join()

def warrior():
    s = Build('Warrior', BRITISH); k = s.k
    s.shell([(3.12, [(.98, .82), (1.30, .98), (1.30, 1.12), (1.20, 1.18)]), (2.78, [(.98, .52), (1.44, .94), (1.46, 1.34), (1.40, 1.40)]), (1.55, [(.98, .44), (1.46, .94), (1.48, 1.66), (1.40, 1.88)]), (-2.98, [(.98, .44), (1.46, .94), (1.48, 1.66), (1.42, 1.94)]), (-3.14, [(.98, .60), (1.42, .96), (1.44, 1.64), (1.36, 1.90)])])
    s.run(1.24, .46, [1.98 - i * .76 for i in range(6)], .325, -2.68, 2.72, .74, 82)
    s.front(2.74, 1.395, 1.66, 1.85, 1.28, 1.28, 4, 2, .022); s.grille(2.10, -.55, 1.70, .60, .80, 9, 22); s.hatch(1.36, .72, 1.90, .29, 3, -50, 60); s.lamp(3.0, 1.02, 1.36, .075); s.lamp(3.0, -1.02, 1.36, .075); s.lamp(3.0, .80, 1.36, .055); s.lamp(3.0, -.80, 1.36, .055); s.cable([(2.95, -.72, 1.38), (2.60, -.55, 1.52), (2.50, .15, 1.56), (2.68, .62, 1.49)], .019)
    for sy in (-1, 1):
        s.side(sy, -2.92, 2.62, .98, 1.32, 1.475, 1.485, 7, 1, .030); s.box((1.10, .24, .52), (-.55, sy * 1.60, 1.62)); s.box((.95, .24, .52), (-1.65, sy * 1.60, 1.62)); s.box((.60, .24, .44), (-2.56, sy * 1.60, 1.60)); k.boxes((.06, .03, .08), [(x, sy * 1.735, 1.76) for x in (-.9, -.2, -1.95, -1.35, -2.56)], s.S, bevel=.008); s.tools(sy, 1.0, 1.52, 1.52)
        k.box((.28, .06, .15), (3.16, sy * .62, .94), s.S, bevel=.03); k.box((.04, .46, .30), (3.08, sy * 1.24, .78), s.RB, bevel=.008); k.box((.04, .46, .36), (-3.12, sy * 1.24, .72), s.RB, bevel=.008); k.box((.02, .10, .06), (-3.19, sy * 1.22, 1.46), s.RED, bevel=.006)
        [k.rod((3.10, sy * y, 1.20), (3.10, sy * y, 1.62), .014, s.S, n=8) for y in (1.16, .66)]; k.rod((3.10, sy * 1.16, 1.62), (3.10, sy * .66, 1.62), .014, s.S, n=8)
    k.box((.08, 1.10, 1.08), (-3.20, 0, 1.30), s.M, bevel=.03); k.box((.05, .16, .30), (-3.26, .30, 1.42), s.G, bevel=.01); [s.box((.34, .52, .60), (-3.30, y, 1.50)) for y in (-.92, .92)]; s.tiles([(-2.70, -.60, 1.93), (-1.55, -.60, 1.92), (-1.55, .60, 1.92), (-2.70, .60, 1.93)], 2, 1, .05); s.kit(1, -2.0, 1.05, 1.94); s.kit(-1, -1.6, 1.0, 1.94, 12)
    # small faceted turret, left of centre, with the long thin Rarden cannon
    cy = .18; k.part = 'turret'; k.cyl(.86, .12, (0, cy, 1.96), s.D, n=56); n0 = len(k.obs)
    pts = [(.96, -.36), (.96, .36), (.62, .74), (-.42, .82), (-.86, .52), (-.86, -.52), (-.42, -.82), (.62, -.74)]; k.slab(pts, 2.02, 2.24, s.M, inset=-.04, bevel=.02); k.slab([(x * 1.04, y * 1.04) for x, y in pts], 2.23, 2.56, s.M, inset=.20, bevel=.02)
    s.hatch(-.22, .36, 2.55, .27, 6, -120, 120); s.hatch(-.22, -.36, 2.55, .27, 6, -120, 120); [s.box((.26, .26, .26), (.36, y, 2.64)) or k.box((.02, .18, .13), (.50, y, 2.67), s.G, bevel=.006) for y in (-.40, .40)]; s.smoke(.70, .62, 2.22, 1, 4); s.smoke(.70, -.62, 2.22, -1, 4)
    s.box((.40, 1.10, .28), (-1.06, 0, 2.30)); s.kit(1, -1.02, 0, 2.45); s.aerial(-.72, .66, 2.42, 2.5); s.aerial(-.72, -.66, 2.42, 2.3); s.aerial(-.60, .20, 2.55, 1.9); k.box((.36, .44, .30), (.98, 0, 2.29), s.M, bevel=.05); k.rod((1.0, .16, 2.32), (1.55, .16, 2.32), .026, s.D, n=16); s.barrel(1.12, 3.36, 2.29, .034, 0, 'slot', 0); k.part = 'gun'; k.rod((3.22, 0, 2.29), (3.40, 0, 2.29), .062, s.D, r2=.074, n=24); k.rod((3.395, 0, 2.29), (3.405, 0, 2.29), .055, s.B, n=20)
    [setattr(o, 'location', o.location + Vector((0, cy, 0))) for o in k.obs[n0:]]; k.part = 'body'; s.marks('22', 2.0, 1.50, 1.16, .20); return k.join()

def ajax():
    s = Build('Ajax', NATO); k = s.k
    s.shell([(3.60, [(1.0, .84), (1.40, 1.02), (1.44, 1.20), (1.30, 1.30)]), (3.20, [(1.0, .54), (1.56, 1.0), (1.60, 1.48), (1.48, 1.56)]), (1.90, [(1.0, .48), (1.58, 1.0), (1.62, 1.72), (1.42, 2.00)]), (-3.40, [(1.0, .48), (1.58, 1.0), (1.62, 1.72), (1.44, 2.06)]), (-3.60, [(1.0, .66), (1.52, 1.0), (1.56, 1.70), (1.38, 2.0)])])
    s.run(1.28, .50, [2.42 - i * .76 for i in range(7)], .335, -3.02, 3.14, .78, 92)
    s.front(3.17, 1.555, 1.98, 1.975, 1.38, 1.30, 4, 2, .040); s.front(3.62, .88, 3.60, 1.28, 1.20, 1.28, 3, 1, .035); s.hatch(1.62, .74, 2.02, .30, 3, -50, 50); s.grille(1.55, -.68, 2.03, .90, .80, 10); s.lamp(3.40, 1.18, 1.52, .070); s.lamp(3.40, -1.18, 1.52, .070)
    for sy in (-1, 1):
        # thick bolt-on side armour in tall blocks, with a rubber fringe
        s.side(sy, -3.40, 3.10, .86, 1.66, 1.62, 1.66, 7, 1, .115, gap=.010); s.side(sy, -3.30, 1.80, 1.72, 2.02, 1.64, 1.47, 6, 1, .045); [k.box((.88, .025, .24), (-2.94 + i * .93, sy * 1.70, .76), s.RB, bevel=.004) for i in range(7)]
        k.box((.30, .07, .17), (3.66, sy * .60, .94), s.S, bevel=.03); k.box((.04, .50, .42), (3.52, sy * 1.28, .84), s.RB, bevel=.008); k.box((.02, .11, .07), (-3.66, sy * 1.30, 1.60), s.RED, bevel=.006); s.box((.80, .34, .30), (-3.0, sy * 1.20, 2.22)); s.box((.60, .30, .24), (-2.20, sy * 1.22, 2.18))
    k.box((.10, 1.20, 1.16), (-3.66, 0, 1.36), s.M, bevel=.035); k.box((.05, .20, .24), (-3.73, 0, 1.62), s.G, bevel=.01); [s.box((.36, .55, .70), (-3.76, y, 1.44)) for y in (-.95, .95)]; s.tiles([(-2.85, -.62, 2.06), (-1.75, -.62, 2.05), (-1.75, .62, 2.05), (-2.85, .62, 2.06)], 1, 2, .05)
    # big angular turret with a 40 mm cannon, spaced armour, panoramic sight and remote machine gun
    k.part = 'turret'; k.cyl(1.05, .12, (0, 0, 2.08), s.D, n=60)
    s.shell([(1.36, [(.30, 2.18), (.50, 2.26), (.48, 2.56), (.32, 2.62)]), (.80, [(.95, 2.16), (1.18, 2.30), (1.06, 2.62), (.84, 2.80)]), (-1.05, [(1.05, 2.16), (1.32, 2.32), (1.22, 2.66), (.98, 2.86)]), (-1.75, [(.92, 2.20), (1.12, 2.36), (1.04, 2.64), (.88, 2.80)])], bevel=.022)
    for sy in (-1, 1): s.side(sy, -1.0, .74, 2.34, 2.62, 1.30, 1.13, 3, 1, .070); s.smoke(.66, sy * .98, 2.62, sy, 4, 2, .11); k.boxes((.20, .14, .22), [(1.14, sy * .62, 2.42)], s.M, bevel=.02); k.cyl(.06, .03, (1.25, sy * .62, 2.46), s.G, (0, 90, 0), n=20)
    s.hatch(-.55, .48, 2.84, .29, 6, -120, 120); s.hatch(-.55, -.48, 2.84, .27, 5, -100, 100); s.box((.46, .42, .34), (.48, -.52, 2.92)); k.box((.03, .30, .22), (.715, -.52, 2.95), s.G, bevel=.008); k.cyl(.20, .20, (.30, .46, 2.92), s.M, n=36, bevel=.02); s.box((.34, .38, .40), (.30, .46, 3.20)); k.box((.03, .26, .22), (.475, .46, 3.24), s.G, bevel=.008)
    X, Y, Z = -1.18, 0, 2.86; k.cyl(.22, .18, (X, Y, Z + .09), s.M, n=36, bevel=.02); s.box((.40, .26, .34), (X, Y + .20, Z + .38)); k.box((.02, .16, .14), (X + .21, Y + .20, Z + .42), s.G, bevel=.006); k.box((.60, .12, .15), (X + .06, Y - .06, Z + .38), s.D, bevel=.012); k.rod((X + .34, Y - .06, Z + .40), (X + 1.20, Y - .06, Z + .40), .024, s.D, n=16); s.box((.28, .20, .24), (X - .05, Y - .26, Z + .36))
    s.box((.46, 1.70, .34), (-1.98, 0, 2.48)); s.kit(1, -1.98, .10, 2.66); s.aerial(-1.60, .82, 2.76, 2.2); s.aerial(-1.60, -.82, 2.76, 2.0); k.box((.42, .60, .40), (1.38, 0, 2.42), s.M, bevel=.05); s.barrel(1.55, 4.05, 2.42, .052, 0, 'slot', 3)
    k.part = 'body'; s.marks('01', -2.9, 1.80, 1.30, .24); return k.join()

def lowgun(s, z, x0, x1, y30=-.20):
    """The Russian 100 mm gun with a 30 mm cannon clamped beside it, as on the BMP-3 and ZBD-04A."""
    k = s.k; k.part = 'gun'; k.rod((x0, 0, z), (x1, 0, z), .074, s.M, r2=.068, n=32); k.rod((x0 + .9, 0, z), (x0 + .96, 0, z), .086, s.S, n=28); k.rod((x1 - .5, 0, z), (x1 - .44, 0, z), .080, s.S, n=28); k.rod((x1 - .06, 0, z), (x1 + .01, 0, z), .080, s.M, n=28, bevel=.008); k.rod((x1 + .004, 0, z), (x1 + .014, 0, z), .050, s.B, n=24)
    k.rod((x0, y30, z + .02), (x1 - .35, y30, z + .02), .034, s.D, r2=.026, n=20); k.rod((x1 - .52, y30, z + .02), (x1 - .30, y30, z + .02), .046, s.D, n=18, bevel=.006); [k.box((.05, abs(y30) + .10, .10), (x, y30 / 2, z + .01), s.S, bevel=.015) for x in (x0 + .85, x1 - .85)]; k.part = 'turret'

def bmp3():
    s = Build('BMP3', RUSSIAN); k = s.k
    # low, flat and boat-shaped: long deck, sharp prow, engine at the back
    s.shell([(3.52, [(.96, 1.02), (1.42, 1.06), (1.46, 1.16), (1.42, 1.22)]), (2.70, [(.96, .46), (1.52, 1.00), (1.60, 1.30), (1.46, 1.42)]), (1.20, [(.96, .42), (1.54, 1.00), (1.62, 1.36), (1.40, 1.62)]), (-2.60, [(.96, .42), (1.54, 1.00), (1.62, 1.40), (1.40, 1.72)]), (-3.44, [(.96, .62), (1.54, 1.00), (1.60, 1.40), (1.38, 1.66)])])
    s.run(1.33, .40, [2.12 - i * .80 for i in range(6)], .330, -2.98, 2.92, .72, 88, front=False)
    s.front(3.50, 1.225, 2.74, 1.425, 1.36, 1.40, 2, 1, .016); s.front(2.70, 1.425, 1.26, 1.625, 1.36, 1.32, 3, 2, .014, bolts=False); k.box((.05, 2.70, .30), (3.02, 0, 1.44), s.M, rot=(0, -64, 0), bevel=.012)   # wave board folded on the bow
    s.hatch(1.85, 0, 1.56, .28, 3, -45, 45); s.hatch(1.72, -.86, 1.56, .25, 2, -30, 30); s.hatch(1.72, .86, 1.56, .25, 2, -30, 30); s.lamp(3.10, 1.12, 1.46, .080); s.lamp(3.10, -1.12, 1.46, .080)
    for sy in (-1, 1):
        k.prism([(3.10, 1.02), (3.20, 1.12), (2.90, 1.24), (-3.36, 1.24), (-3.40, 1.02), (-3.10, .96), (-3.0, 1.08), (2.70, 1.08)], *sorted((sy * 1.52, sy * 1.64)), s.M, bevel=.012); s.side(sy, -3.30, 2.60, 1.24, 1.38, 1.625, 1.635, 6, 1, .014); k.rod((-2.2, sy * 1.66, 1.50), (.9, sy * 1.66, 1.50), .085, s.RB, n=20, bevel=.02); [k.rod((x - .02, sy * 1.66, 1.50), (x + .02, sy * 1.66, 1.50), .092, s.S, n=20) for x in (-1.9, -1.0, -.1, .6)]
        k.box((.16, .06, .14), (3.36, sy * .80, 1.00), s.S, bevel=.02); k.box((.02, .10, .06), (-3.46, sy * 1.42, 1.44), s.RED, bevel=.006); k.box((.04, .40, .34), (-3.42, sy * 1.33, .78), s.RB, bevel=.008); k.cyl(.20, .10, (-3.48, sy * .92, .80), s.D, (0, 90, 0), n=32, bevel=.02)   # water jets
        s.box((.90, .22, .16), (-1.9, sy * 1.36, 1.80)); s.tools(sy, 1.7, 1.63, 1.42)
    s.grille(-2.55, -.50, 1.73, 1.10, .74, 14); s.grille(-2.55, .50, 1.73, 1.10, .74, 14); s.tiles([(-1.95, -.90, 1.71), (-1.05, -.90, 1.70), (-1.05, .90, 1.70), (-1.95, .90, 1.71)], 1, 2, .035); k.boxes((.06, .62, .62), [(-3.48, y, 1.28) for y in (-.45, .45)], s.M, bevel=.02); k.rod((-3.56, -.95, 1.62), (-3.56, .95, 1.62), .10, s.WOOD, n=18, bevel=.01); s.cable([(-3.0, 1.15, 1.72), (-2.4, 1.22, 1.75), (-1.6, 1.20, 1.74), (-1.2, 1.0, 1.72)], .018)
    # low round turret
    k.part = 'turret'; n = 40; k.cyl(1.24, .10, (.05, 0, 1.70), s.D, n=64); k.cyl(1.20, .22, (.05, 0, 1.84), s.M, r2=1.08, n=n, bevel=.02); k.cyl(1.08, .26, (.05, 0, 2.08), s.M, r2=.74, n=n, bevel=.03); k.cyl(.74, .05, (.05, 0, 2.23), s.M, n=n, bevel=.02)
    for i in range(7): a = R(28 + i * 11); [k.box((.05, .20, .24), (.05 + 1.20 * math.cos(a), sy * 1.20 * math.sin(a), 1.93), s.M, rot=(0, -20, math.degrees(a) * sy), bevel=.012) for sy in (-1, 1)]
    s.hatch(-.16, .38, 2.25, .27, 5, -100, 100); s.hatch(-.16, -.38, 2.25, .27, 5, -100, 100); s.box((.34, .28, .24), (.46, .44, 2.26)); k.box((.02, .20, .14), (.64, .44, 2.29), s.G, bevel=.006); s.box((.28, .24, .20), (.48, -.42, 2.24)); k.box((.02, .16, .11), (.63, -.42, 2.26), s.G, bevel=.006); k.cyl(.13, .16, (.36, .02, 2.36), s.M, (0, 90, 0), n=28, bevel=.015); k.cyl(.11, .02, (.45, .02, 2.36), s.G, (0, 90, 0), n=28)
    s.smoke(.62, .98, 1.96, 1, 3); s.smoke(.62, -.98, 1.96, -1, 3); s.aerial(-.78, .50, 2.14, 2.2); s.aerial(-.78, -.50, 2.14, 2.0); k.box((.40, .62, .30), (1.08, -.05, 1.98), s.M, rot=(0, 8, 0), bevel=.05); lowgun(s, 1.99, 1.15, 3.86); k.part = 'body'; s.marks('317', -.6, 1.66, 1.30, .20); return k.join()

def zbd04():
    s = Build('ZBD04', CHINESE); k = s.k
    s.shell([(3.46, [(.98, .90), (1.40, 1.02), (1.46, 1.18), (1.40, 1.26)]), (2.75, [(.98, .50), (1.52, 1.00), (1.60, 1.42), (1.48, 1.52)]), (1.45, [(.98, .44), (1.54, 1.00), (1.62, 1.54), (1.42, 1.84)]), (-3.20, [(.98, .44), (1.54, 1.00), (1.62, 1.54), (1.42, 1.90)]), (-3.42, [(.98, .62), (1.50, 1.00), (1.58, 1.52), (1.38, 1.86)])])
    s.run(1.31, .42, [2.06 - i * .79 for i in range(6)], .325, -2.92, 2.84, .72, 86)
    s.front(3.42, 1.275, 2.80, 1.515, 1.34, 1.40, 3, 1, .020); s.front(2.72, 1.53, 1.52, 1.825, 1.40, 1.32, 4, 2, .030); s.hatch(1.30, .78, 1.86, .28, 3, -50, 50); s.grille(1.92, -.66, 1.77, .70, .74, 9, 13.8); s.lamp(3.08, 1.16, 1.50, .080); s.lamp(3.08, -1.16, 1.50, .080)
    for sy in (-1, 1):
        s.side(sy, -3.18, 2.72, .98, 1.54, 1.62, 1.655, 7, 2, .032); s.side(sy, -3.10, 1.38, 1.58, 1.86, 1.60, 1.44, 5, 1, .022)
        for i in range(7): x = 2.30 - i * .843; k.prism([(x + .42, .99), (x + .42, .86), (x + .20, .74), (x - .20, .74), (x - .42, .86), (x - .42, .99)], *sorted((sy * 1.615, sy * 1.650)), s.M, bevel=.006)   # scalloped lower edge
        k.box((.20, .06, .16), (3.44, sy * .74, .94), s.S, bevel=.02); k.box((.04, .42, .32), (3.30, sy * 1.31, .80), s.RB, bevel=.008); k.box((.02, .10, .06), (-3.46, sy * 1.30, 1.54), s.RED, bevel=.006); s.box((.85, .28, .24), (-2.62, sy * 1.22, 2.02)); s.tools(sy, .5, 1.70, 1.62)
    k.box((.08, 1.24, 1.02), (-3.46, 0, 1.30), s.M, bevel=.03); k.box((.05, .18, .20), (-3.52, .2, 1.56), s.G, bevel=.01); s.tiles([(-2.30, -.66, 1.90), (-1.45, -.66, 1.89), (-1.45, .66, 1.89), (-2.30, .66, 1.90)], 1, 2, .045); s.cable([(3.0, -.8, 1.50), (2.55, -.4, 1.62), (2.50, .3, 1.63), (2.80, .8, 1.55)], .018)
    # angular welded turret with bar baskets, spaced cheeks, hunter-killer sight
    k.part = 'turret'; k.cyl(1.12, .12, (0, 0, 1.92), s.D, n=60); s.shell([(1.30, [(.34, 2.02), (.46, 2.08), (.44, 2.32), (.32, 2.38)]), (.70, [(.98, 2.00), (1.14, 2.10), (.98, 2.38), (.78, 2.50)]), (-.80, [(1.02, 2.00), (1.20, 2.12), (1.08, 2.42), (.88, 2.56)]), (-1.25, [(.88, 2.04), (1.02, 2.14), (.94, 2.40), (.78, 2.52)])], bevel=.02)
    for sy in (-1, 1):
        s.side(sy, -.74, .64, 2.13, 2.38, 1.17, 1.02, 3, 1, .045); s.smoke(.52, sy * .92, 2.44, sy, 4)
        for i in range(6): z = 2.10 + i * .085; k.box((1.0, .02, .016), (-1.05, sy * 1.32, z), s.S, bevel=.002)
        [k.box((.025, .025, .48), (x, sy * 1.32, 2.31), s.M, bevel=.003) for x in (-1.54, -1.05, -.56)]; [k.rod((x, sy * 1.0, 2.2), (x, sy * 1.32, 2.2), .012, s.S, n=8) for x in (-1.2, -.7)]
    for i in range(6): k.box((.02, 2.64, .016), (-1.55, 0, 2.10 + i * .085), s.S, bevel=.002)
    s.kit(1, -1.38, .30, 2.10); s.hatch(-.35, .42, 2.54, .28, 6, -120, 120); s.hatch(-.35, -.42, 2.54, .28, 5, -100, 100); s.box((.36, .34, .28), (.34, -.44, 2.58)); k.box((.02, .24, .17), (.53, -.44, 2.61), s.G, bevel=.006); k.cyl(.17, .16, (.22, .40, 2.60), s.M, n=32, bevel=.02); s.box((.28, .32, .32), (.22, .40, 2.82)); k.box((.02, .22, .18), (.37, .40, 2.85), s.G, bevel=.006)
    k.cyl(.04, .34, (-.98, 0, 2.70), s.D, n=16); k.cyl(.06, .10, (-.98, 0, 2.90), s.D, n=20, bevel=.012); s.aerial(-1.10, .74, 2.48, 2.1); s.aerial(-1.10, -.74, 2.48, 1.9); k.box((.40, .64, .32), (1.32, -.04, 2.21), s.M, bevel=.05); lowgun(s, 2.22, 1.42, 4.0); k.part = 'body'
    t = simple('RedStar', (.45, .02, .012), .7)
    for sy in (-1, 1): pts = [(1.95 + (.17 if i % 2 == 0 else .068) * math.sin(i * math.pi / 5), 1.27 + (.17 if i % 2 == 0 else .068) * math.cos(i * math.pi / 5)) for i in range(10)]; k.prism(pts, *sorted((sy * 1.685, sy * 1.693)), t, bevel=0)
    s.marks('4116', -1.4, 1.700, 1.40, .20); return k.join()
IFV = dict(bradley=bradley, warrior=warrior, ajax=ajax, bmp3=bmp3, zbd04=zbd04)
GUN = dict(Bradley=((.10, -.28), (1, 0), (3.02, -.28, 2.33)), Warrior=((0, .18), (1, 0), (3.40, .18, 2.29)), Ajax=((0, 0), (1, 0), (4.05, 0, 2.42)), BMP3=((.05, 0), (1, 0), (3.60, -.20, 2.01)), ZBD04=((0, 0), (1, 0), (3.70, -.20, 2.24)))
