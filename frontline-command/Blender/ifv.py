"""The frame every armoured vehicle is built on: hull shells, plates, running gear, wings, lamps, bins and markings, in metres."""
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
