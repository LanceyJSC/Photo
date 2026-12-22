"""T-90M Proryv, built from reference photos to real size (metres): hull 6.86, width 3.78, gun forward 9.53."""
from kit import *
import battlefield as T
GREEN = dict(base=(.058, .070, .038))
def t90(p=GREEN, marks='204', join=True):
    k = T.Piece('SM_T90'); M = paint('T90Paint', rough=.70, wear=.8, dust=(.180, .142, .096), dust_h=1.05, streaks=.55, chip=(.075, .068, .055), **p); S, D, G, B = STEEL(), DARK(), glass(), simple('Bore', (.002, .002, .002), .9); RB = RUBBER(); SK = simple('SkirtRubber', (.050, .049, .044), .88, noise=.4, nscale=9, bump=.4)
    LAMP = simple('Lamp', (.75, .74, .68), .12)
    def tiles(q, nu, nv, th, gap, m=M, bolts=True, skip=()):
        """Armour blocks laid over the flat face with corners q (a-b along u, a-d along v), standing th proud of it."""
        a, b, c, d = map(Vector, q); at = lambda u, v: a.lerp(b, u).lerp(d.lerp(c, u), v); n = (b - a).cross(d - a).normalized(); lu, lv = (b - a).length, (d - a).length; gu, gv = gap / lu, gap / lv
        for i in range(nu):
            for j in range(nv):
                if (i, j) in skip: continue
                u0, u1, v0, v1 = i / nu + gu, (i + 1) / nu - gu, j / nv + gv, (j + 1) / nv - gv; c0 = [at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)]
                k.mesh([tuple(x - n * .02) for x in c0] + [tuple(x + n * th) for x in c0], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, bevel=.007)
                if bolts:
                    for u, v in ((u0 + gu * 2.2, v0 + gv * 2.2), (u1 - gu * 2.2, v1 - gv * 2.2)): x = at(u, v) + n * th; k.rod(x - n * .004, x + n * .011, .012, S, n=6)
    def cage(pts, z0, z1, bars, r=.011, post=.42):
        """Bar armour along a line of (x, y) points."""
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            for i in range(bars): z = z0 + (z1 - z0) * i / (bars - 1); d = Vector((xb - xa, yb - ya, 0)); c = Vector(((xa + xb) / 2, (ya + yb) / 2, z)); k.box((d.length + .02, .035, .012), c, S if i % 4 == 3 else M, rot=(16, 0, math.degrees(math.atan2(d.y, d.x))), bevel=.002)
            n = max(1, round(math.hypot(xb - xa, yb - ya) / post))
            for i in range(n + 1): t = i / n; k.box((.03, .022, z1 - z0 + .05), (xa + (xb - xa) * t, ya + (yb - ya) * t, (z0 + z1) / 2), M, bevel=.003)
    # ---- hull: sharp glacis, boat nose, low engine deck
    k.prism([(3.30, .92), (3.22, 1.00), (1.72, 1.30), (-3.10, 1.30), (-3.42, 1.18), (-3.30, .66), (-2.95, .47), (2.62, .47)], -1.07, 1.07, M, bevel=.02)
    tiles([(3.16, -.98, 1.018), (3.16, .98, 1.018), (2.22, .98, 1.206), (2.22, -.98, 1.206)], 6, 2, .075, .010)   # armour on the glacis
    k.boxes((.018, 1.7, .05), [(2.13 - i * .055, 0, 1.262 + i * .010) for i in range(6)], M, rot=(0, -28, 0), bevel=.004)   # splash ribs ahead of the driver
    k.cyl(.36, .07, (1.72, 0, 1.315), M, n=48, bevel=.02); k.cyl(.30, .03, (1.72, 0, 1.36), M, n=40, bevel=.01); k.box((.10, .30, .10), (2.02, 0, 1.36), M, bevel=.02); k.box((.02, .24, .06), (2.075, 0, 1.37), G, bevel=.005)
    k.boxes((.05, .05, .05), [(3.235, -.95 + i * .19, .955) for i in range(11)], S, bevel=.012); k.box((.04, 2.0, .10), (3.12, 0, .80), M, rot=(0, 28, 0), bevel=.01)
    for y in (-.62, -.30, .30, .62): k.cyl(.055, .05, (2.98, y, .70), S, (0, 118, 0), n=20)
    for sy in (-1, 1):
        # fenders: curved front mudguard, long shelf, stowage boxes on top
        a, b = sorted((sy * 1.08, sy * 1.87)); arc = [(3.42, .86), (3.47, 1.00), (3.38, 1.15), (3.18, 1.27), (2.86, 1.34)]
        k.prism(arc + [(-3.20, 1.34), (-3.34, 1.25), (-3.34, 1.20), (2.80, 1.28), (3.12, 1.21), (3.31, 1.11), (3.40, .99), (3.36, .86)], a, b, M, bevel=.010)
        k.prism([(3.36, 1.16), (3.20, 1.28), (2.55, 1.46), (2.30, 1.46), (2.30, 1.30), (3.0, 1.28)], *sorted((sy * 1.10, sy * 1.84)), M, bevel=.018); k.box((.03, .70, .20), (3.40, sy * 1.47, .78), RB, bevel=.006)
        for i in range(5): x = 1.62 - i * .98; k.box((.93, .66, .17), (x, sy * 1.46, 1.425), M, bevel=.022); k.boxes((.05, .03, .06), [(x + o, sy * 1.80, 1.45) for o in (-.3, .3)], S, bevel=.006); k.box((.80, .02, .012), (x, sy * 1.795, 1.505), S, bevel=.002)
        # running gear: six large road wheels, idler in front, sprocket behind
        k.track(sy * 1.41, .58, [2.13 - i * .845 for i in range(6)], .375, -3.02, 2.92, .74, M, idler=.80, links=94)
        for i in range(13): t = i * math.pi / 6.5; k.box((.09, .05, .07), (-3.02 + .33 * math.cos(t), sy * 1.41 + sy * .22, .74 + .33 * math.sin(t)), S, rot=(0, -math.degrees(t), 0), bevel=.008)
        # side skirts: armour blocks in two rows over scalloped rubber
        y = sy * 1.875; q = [(2.62, y, .76), (-1.18, y, .76), (-1.18, y, 1.335), (2.62, y, 1.335)]; q = q if sy < 0 else [q[1], q[0], q[3], q[2]]; tiles([(v[0], v[1], v[2]) for v in q][::1] if sy > 0 else [q[1], q[0], q[3], q[2]], 6, 2, .055 * 1, .008)
        k.box((3.84, .035, .60), (.72, sy * 1.86, 1.045), M, bevel=.006); k.box((.62, .035, .46), (2.90, sy * 1.86, 1.10), M, rot=(0, 14, 0), bevel=.01)
        for i in range(6): x = 2.30 - i * .634; k.prism([(x + .317, .78), (x + .317, .60), (x + .13, .49), (x - .13, .49), (x - .317, .60), (x - .317, .78)], *sorted((y, y + sy * .022)), SK, bevel=.004); k.boxes((.05, .03, .05), [(x + o, y + sy * .03, .755) for o in (-.2, .2)], S, bevel=.006)
        cage([(-1.24, sy * 1.97), (-3.42, sy * 1.97)], .78, 1.46, 11); [k.rod((x, sy * 1.86, z), (x, sy * 1.97, z), .014, S, n=8) for x in (-1.3, -2.3, -3.3) for z in (.86, 1.36)]
        # headlights in guards, tow hooks, marker lamps
        k.cyl(.105, .16, (2.86, sy * .84, 1.27), D, (0, 90, 0), n=32, bevel=.012); k.cyl(.088, .02, (2.945, sy * .84, 1.27), LAMP if sy < 0 else G, (0, 90, 0), n=32); [k.rod((2.80, sy * .84 + o, 1.10), (3.0, sy * .84 + o, 1.24), .011, S, n=8) or k.rod((3.0, sy * .84 + o, 1.24), (2.94, sy * .84 + o, 1.41), .011, S, n=8) for o in (-.14, .14)]; k.rod((2.94, sy * .84 - .14, 1.41), (2.94, sy * .84 + .14, 1.41), .011, S, n=8)
        k.box((.16, .06, .16), (3.16, sy * .80, .78), S, bevel=.02); [k.rod((3.25 + .06 * math.cos(R(a)), sy * .80, .76 + .075 * math.sin(R(a))), (3.25 + .06 * math.cos(R(a + 40)), sy * .80, .76 + .075 * math.sin(R(a + 40))), .022, S, n=8) for a in range(-120, 120, 40)]
        k.cyl(.035, .06, (2.62, sy * 1.02, 1.42), D, n=16); k.cyl(.030, .03, (2.62, sy * 1.02, 1.46), simple('MarkGreen', (.02, .35, .14), .25), n=16)
        k.box((.05, .16, .10), (-3.38, sy * 1.50, 1.24), M, bevel=.012); k.box((.02, .10, .055), (-3.41, sy * 1.50, 1.24), simple('TailLamp', (.35, .012, .008), .2), bevel=.006); k.box((.04, .60, .42), (-3.40, sy * 1.45, .88), RB, rot=(0, 7, 0), bevel=.008)
    # engine deck: louvres, filler caps, exhaust on the left, fuel drums and the log for getting unstuck
    k.box((1.35, 1.95, .05), (-2.30, 0, 1.325), M, bevel=.012)
    for y in (-.50, .50): k.boxes((.030, .84, .030), [(-1.80 - i * .062, y, 1.360) for i in range(17)], D, bevel=.004)
    k.boxes((.85, .03, .035), [(-2.30, y, 1.365) for y in (-.95, 0, .95)], M, bevel=.005); [k.cyl(.085, .035, (x, y, 1.33), M, n=28, bevel=.008) for x, y in ((-1.45, .8), (-1.45, -.8), (-3.0, 0))]
    k.box((.62, .12, .22), (-1.95, 1.90, 1.20), D, bevel=.025); k.boxes((.05, .02, .15), [(-2.18 + i * .09, 1.965, 1.20) for i in range(6)], S, bevel=.004)
    k.rod((-3.66, -1.35, 1.02), (-3.66, 1.35, 1.02), .125, simple('Log', (.105, .070, .040), .95, noise=.5, nscale=7, bump=1.), n=20, bevel=.012); k.boxes((.30, .035, .30), [(-3.60, y, 1.02) for y in (-.9, .9)], S, bevel=.01)
    for y in (-.62, .62): k.rod((-3.62, y - .47, 1.40), (-3.62, y + .47, 1.40), .235, M, n=36, bevel=.02); [k.rod((-3.62, y + o - .02, 1.40), (-3.62, y + o + .02, 1.40), .245, S, n=36) for o in (-.30, .30)]
    k.boxes((.03, .05, .40), [(-3.36, -.9 + i * .2, .93) for i in range(10)], M, rot=(0, -13, 0), bevel=.006)
    # ---- turret: wedge armour cheeks, slab sides, box on the back
    k.part = 'turret'; k.cyl(1.10, .14, (0, 0, 1.36), D, n=64)
    mid = [(1.44, .34), (.62, 1.44), (-.10, 1.66), (-1.25, 1.62), (-1.52, 1.40), (-2.42, 1.30)]; top = [(.82, .40), (.26, 1.04), (-.25, 1.17), (-1.25, 1.19), (-1.55, 1.15), (-2.38, 1.12)]; low = [(1.12, .32), (.48, 1.22), (-.12, 1.40), (-1.2, 1.36), (-1.48, 1.18), (-2.36, 1.12)]
    zl, zm, zt = [1.44] * 4 + [1.52] * 2, [1.67, 1.67, 1.68, 1.70, 1.72, 1.74], [2.03, 2.04, 2.06, 2.06, 2.04, 2.02]; n = 12
    ring = lambda q, zz: [(x, y, z) for (x, y), z in zip(q, zz)] + [(x, -y, z) for (x, y), z in reversed(list(zip(q, zz)))]
    k.mesh(ring(low, zl) + ring(mid, zm) + ring(top, zt), [tuple(range(n)), tuple(range(2 * n, 3 * n))] + [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in (0, 1) for i in range(n)], M, bevel=.014)
    for sy in (-1, 1):
        P = lambda q, zz, i: (q[i][0], sy * q[i][1], zz[i])
        def face(i, nu, nv, th, lo=(mid, zm), hi=(top, zt), gap=.008):
            q = [P(*lo, i), P(*lo, i + 1), P(*hi, i + 1), P(*hi, i)]; tiles(q if sy > 0 else [q[1], q[0], q[3], q[2]], nu, nv, th, gap)
        face(0, 4, 2, .060); face(1, 2, 2, .055); face(2, 3, 1, .045); q = [P(low, zl, 0), P(low, zl, 1), P(mid, zm, 1), P(mid, zm, 0)]; tiles(q if sy > 0 else [q[1], q[0], q[3], q[2]], 4, 1, .035, .008)
        face(2, 3, 1, .05, (low, zl), (mid, zm))
        # chain netting under the cheeks
        e = [Vector(P(low, zl, i)) + Vector((.10 if i == 0 else .05, sy * .10, -.02)) for i in range(3)] + [Vector((-1.15, sy * 1.45, 1.42))]
        for a, b in zip(e, e[1:]):
            m = max(4, round((b - a).length / .062)); pts = [[a.lerp(b, i / m) + Vector((.012 * math.sin(i * 1.9 + j), sy * .010 * math.cos(i * 2.3 + j), -j * .055 - .010 * math.sin(i * .9))) for j in range(4)] for i in range(m + 1)]
            for i in range(m + 1):
                for j in range(3): k.rod(pts[i][j], pts[i][j + 1], .0055, S, n=5)
                if i < m: [k.rod(pts[i][j], pts[i + 1][j], .0050, S, n=5) for j in range(1, 4)]
                k.sphere(.013, pts[i][3], S) if i % 2 == 0 else None
        # smoke launchers, side bins, bar armour round the back
        for i in range(3):
            for j in range(2): a = Vector((-.52 - i * .135, sy * (1.27 + .012 * i), 2.02 + j * .125)); d = Vector((.20, sy * .17, .075)); k.rod(a, a + d, .054, D, n=18); k.rod(a + d, a + d * 1.05, .046, B, n=16)
        k.box((.46, .10, .30), (-.66, sy * 1.23, 2.07), M, bevel=.015); k.box((.70, .20, .24), (-1.98, sy * 1.30, 1.86), M, bevel=.02); k.boxes((.05, .03, .06), [(-1.98 + o, sy * 1.41, 1.90) for o in (-.22, .22)], S, bevel=.006)
        cage([(-.92, sy * 1.80), (-2.60, sy * 1.66)], 1.50, 2.02, 8); [k.rod((x, sy * 1.30, z), (x, sy * 1.74, z), .013, S, n=8) for x in (-1.3, -2.2) for z in (1.62, 1.95)]
        k.cyl(.045, .10, (.98, sy * .72, 1.93), D, (0, 90, 0), n=20); k.box((.10, .14, .13), (.90, sy * .72, 1.93), M, bevel=.012)
    cage([(-2.72, -1.62), (-2.72, 1.62)], 1.50, 2.02, 8); [k.rod((-2.38, y, z), (-2.72, y, z), .013, S, n=8) for y in (-1.0, 0, 1.0) for z in (1.62, 1.95)]
    k.box((.92, 2.10, .40), (-1.95, 0, 1.86), M, bevel=.03); k.boxes((.80, .60, .025), [(-1.95, y, 2.07) for y in (-.68, 0, .68)], M, bevel=.008)
    # mantlet and the 125 mm gun: segmented sleeve, fume extractor, muzzle sensor
    gz = 1.74; k.prism([(1.62, 1.60), (1.62, 1.88), (1.02, 2.06), (.60, 2.06), (.60, 1.48), (1.35, 1.48)], -.33, .33, M, bevel=.035, seg=3); k.rod((1.50, 0, gz), (1.98, 0, gz), .175, M, r2=.135, n=36, bevel=.015); [k.rod((1.60 + i * .09, 0, gz), (1.625 + i * .09, 0, gz), .180 - i * .009, RB, n=36) for i in range(4)]; k.cyl(.026, .14, (1.66, -.24, 1.80), B, (0, 90, 0), n=12)
    k.part = 'gun'; k.rod((1.90, 0, gz), (3.42, 0, gz), .108, M, r2=.102, n=40, bevel=.006); k.rod((3.36, 0, gz), (3.46, 0, gz), .102, M, r2=.132, n=40); k.rod((3.46, 0, gz), (4.12, 0, gz), .132, M, n=40, bevel=.020); k.rod((4.12, 0, gz), (4.22, 0, gz), .132, M, r2=.098, n=40); k.rod((4.20, 0, gz), (5.98, 0, gz), .098, M, r2=.090, n=40)
    [k.rod((x, 0, gz), (x + .030, 0, gz), r, S, n=40) for x, r in ((2.36, .112), (2.90, .110), (4.62, .102), (5.08, .100), (5.54, .098))]; k.rod((5.90, 0, gz), (6.08, 0, gz), .104, M, n=40, bevel=.012); k.rod((6.066, 0, gz), (6.084, 0, gz), .0625, B, n=32); k.box((.10, .05, .05), (5.98, 0, gz + .12), M, bevel=.010)
    # ---- roof: gunner's sight, commander's hatch, remote machine gun, wind mast, aerials
    k.part = 'turret'; Z = 2.05; k.box((.52, .44, .30), (.18, .60, Z + .13), M, bevel=.025); k.box((.03, .30, .20), (.445, .60, Z + .15), G, bevel=.008); k.box((.12, .46, .04), (.45, .60, Z + .29), M, bevel=.008); k.rod((-.20, .92, Z + .12), (.42, .92, Z + .12), .085, M, n=28, bevel=.012); k.rod((.41, .92, Z + .12), (.43, .92, Z + .12), .068, G, n=24)
    for i in range(3): k.cyl(.050, .24, (-.08 - i * .02, .40 - i * .13, Z + .34), D, (0, 90, 0), n=20)
    k.cyl(.46, .12, (-.38, -.56, Z + .04), M, n=56, bevel=.02); k.cyl(.34, .05, (-.44, -.56, Z + .13), M, n=48, bevel=.015); [k.box((.11, .17, .11), (-.38 + .42 * math.cos(R(a)), -.56 + .42 * math.sin(R(a)), Z + .11), M, rot=(0, 0, a), bevel=.014) or k.box((.02, .13, .06), (-.38 + .48 * math.cos(R(a)), -.56 + .48 * math.sin(R(a)), Z + .12), G, rot=(0, 0, a), bevel=.003) for a in range(0, 360, 45)]
    k.cyl(.30, .05, (-.62, .52, Z + .03), M, n=44, bevel=.014); k.box((.34, .07, .035), (-.62, .52, Z + .07), S, bevel=.008); k.boxes((.52, .34, .03), [(-1.20, y, Z + .02) for y in (-.62, .62, 0)], M, bevel=.008)
    # remote weapon station: turned pedestal, faceted housing, 12.7 mm gun and its ammunition
    X, Y = -1.02, -.42; k.cyl(.27, .20, (X, Y, Z + .11), M, n=40, bevel=.02); k.box((.34, .40, .16), (X, Y, Z + .27), M, bevel=.03)
    k.prism([(X + .34, Z + .36), (X + .40, Z + .58), (X + .28, Z + .82), (X - .30, Z + .82), (X - .36, Z + .62), (X - .24, Z + .34)], Y - .36, Y - .10, M, bevel=.018); k.prism([(X + .26, Z + .38), (X + .30, Z + .60), (X + .18, Z + .76), (X - .24, Z + .76), (X - .28, Z + .40)], Y + .12, Y + .32, M, bevel=.018)
    k.box((.02, .14, .14), (X + .365, Y - .23, Z + .60), G, rot=(0, 12, 0), bevel=.006); k.box((.62, .13, .16), (X + .06, Y + .01, Z + .58), D, bevel=.012); k.rod((X + .34, Y + .01, Z + .60), (X + 1.38, Y + .01, Z + .60), .022, D, n=16); k.rod((X + .36, Y + .01, Z + .60), (X + .74, Y + .01, Z + .60), .036, D, n=16); k.rod((X + 1.34, Y + .01, Z + .60), (X + 1.50, Y + .01, Z + .60), .036, D, n=16); k.box((.30, .18, .22), (X - .08, Y + .20, Z + .56), M, bevel=.015)
    k.cyl(.05, .10, (-1.35, .28, Z + .05), M, n=20); k.rod((-1.35, .28, Z + .1), (-1.35, .28, Z + .62), .024, D, n=14); k.box((.07, .22, .05), (-1.35, .28, Z + .44), D, bevel=.008); k.cyl(.055, .12, (-1.35, .28, Z + .68), D, n=20, bevel=.012); k.cyl(.075, .07, (-1.35, .13, Z + .36), G, (0, 90, 0), n=24)
    for x, y, l in ((-2.22, .92, 2.3), (-2.22, -.92, 1.0)): k.cyl(.055, .14, (x, y, Z + .05), D, n=20, bevel=.014); [k.cyl(.034 - i * .004, .03, (x, y, Z + .14 + i * .034), S, n=14, bevel=0) for i in range(4)]; k.rod((x, y, Z + .24), (x - l * .10, y, Z + l), .010, D, r2=.004, n=8)
    k.box((.46, .62, .16), (-1.86, .30, 2.16), simple('Tarp', (.075, .078, .046), .95, noise=.35, nscale=8, bump=.9), rot=(0, 0, 8), bevel=.06, seg=4); [k.rod((-1.86 + o, -.02, 2.255), (-1.86 + o, .62, 2.255), .010, S, n=6) for o in (-.13, .13)]
    W = simple('Marking', (.55, .55, .50), .8, noise=.25, nscale=30)
    for sy in (-1, 1): t = k.text(marks, .24, (-1.02, sy * 1.715, 1.86), W, depth=.001); t.rotation_euler = (R(90 - 0), 0, R(180) if sy > 0 else 0)
    k.part = 'body'; return k.join() if join else k
