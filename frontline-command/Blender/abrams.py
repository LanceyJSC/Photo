"""M1A2 SEP v2 Abrams, rebuilt from photographs. Hull 7.93 m long, 3.66 m wide, 2.44 m to the turret roof, 9.83 m with the gun forward."""
from kit import *; import battlefield as T; from parts import *
TAN = dict(base=(.410, .318, .172))
def hull(k, M, side_marks='21'):
    S, D, RB = STEEL(), DARK(), RUBBER(); W = simple('MarkBlack', (.03, .028, .024), .8)
    # the box between the tracks: long shallow glacis, thin nose, sloping belly, raised engine bay
    k.prism([(3.80, 1.165), (3.74, 1.205), (1.62, 1.385), (-1.60, 1.385), (-2.05, 1.640), (-3.70, 1.640), (-3.93, 1.47), (-3.80, .66), (-3.40, .47), (3.02, .47), (3.36, .60)], -1.075, 1.075, M, bevel=.014)
    weld(k, [(3.775, -1.07, 1.19), (3.775, 1.07, 1.19)], M, .011); weld(k, [(1.62, -1.75, 1.390), (1.62, 1.75, 1.390)], M, .010, 3)
    # lower front plate: tow lugs with shackles, the bolts for a dozer blade
    for sy in (-1, 1): tow_hook(k, (3.63, sy * .82, 1.00), 0, M, 1.05); [bolt(k, (3.655, sy * y, .985), (.8, 0, -.6), .018, .02, M) for y in (.22, .34, .46)]
    for sy in (-1, 1):
        a, b = sorted((sy * 1.06, sy * 1.755))
        # sponsons over the tracks, and front wings whose nose curves down like bent sheet
        k.prism([(1.70, 1.380), (-1.60, 1.385), (-2.05, 1.640), (-3.66, 1.640), (-3.72, 1.58), (-3.72, 1.16), (-3.10, 1.02), (1.70, 1.02)], a, b, M, bevel=.012)
        k.prism([(1.70, 1.383), (3.10, 1.290), (3.50, 1.262), (3.72, 1.225), (3.85, 1.165), (3.905, 1.090), (3.880, 1.082), (3.825, 1.145), (3.70, 1.200), (3.48, 1.235), (3.10, 1.25), (1.70, 1.25)], a, b, M, bevel=.006)
        k.prism([(3.915, 1.115), (3.945, 1.00), (3.935, .90), (3.920, .90), (3.925, 1.00), (3.885, 1.115)], a + .02, b - .02, RB, bevel=.004); k.box((.020, .62, .045), (3.918, sy * 1.41, 1.085), M, rot=(0, 14, 0), bevel=.004); [bolt(k, (3.934, sy * (1.14 + i * .134), 1.085), (1, 0, .2), .009, .008, M) for i in range(5)]
        weld(k, [(3.70, sy * 1.068, 1.232), (3.10, sy * 1.068, 1.292), (1.72, sy * 1.068, 1.386)], M, .009, 5)
        # running gear: seven big dished wheels, high idler at the front, sprocket at the back
        k.track(sy * 1.44, .635, [2.42 - i * .765 for i in range(7)], .318, -3.32, 3.24, .72, M, idler=.94, links=80)
        for i in range(11): t = i * 2 * math.pi / 11; [k.box((.095, .036, .070), (-3.32 + .335 * math.cos(t), sy * (1.44 + o), .72 + .335 * math.sin(t)), S, rot=(0, -math.degrees(t), 0), bevel=.012) for o in (-.27, .27)]
        for x in (1.65, .10, -1.45): k.cyl(.10, .56, (x, sy * 1.36, 1.06), S, (90, 0, 0), n=24)
        for i in range(7): x = 2.42 - i * .765; k.rod((x + .42, sy * 1.10, .62), (x, sy * 1.10, .36), .070, S, r2=.055, n=16); k.cyl(.11, .10, (x + .42, sy * 1.11, .62), S, (90, 0, 0), n=20)
        # skirts: three thick front plates, four thin ones, cut away over the sprocket
        out = sy * 1.758; xs = [3.60, 1.36, .22, -.34, -1.08, -1.84, -2.98, -3.10]
        for i, (x1, x0) in enumerate(zip(xs[:-1], xs[1:-1])):
            th = .070 if i < 3 else .022; y0, y1 = sorted((out, out + sy * th)); zb = .635; top = 1.335
            P = [(x1 - .007, zb), (x1 - .007, top), (x0 + .007, top), (x0 + .007, zb)] if i else [(3.04, zb), (3.60, 1.185), (3.56, 1.235), (x0 + .90, top - .025), (x0 + .007, top), (x0 + .007, zb)]
            k.prism(P, y0, y1, M, bevel=.005); f = out + sy * th
            for hx in ((x1 - .15, x0 + .15) if i in (1, 4, 5) else (x0 + .12,) if i else (x0 + .16, x0 + 1.30)):   # hinges along the top edge
                hz = top - .035 if hx < 2.3 else 1.265; k.box((.13, .020, .060), (hx, f + sy * .008, hz), M, bevel=.005); k.rod((hx - .055, f + sy * .010, hz + .030), (hx + .055, f + sy * .010, hz + .030), .011, M, n=10); [bolt(k, (hx + o, f + sy * .018, hz - .008), (0, sy, 0), .009, .010, M) for o in (-.04, .04)]
            [bolt(k, (hx, f, zb + .055), (0, sy, 0), .015, .012, M) for hx in (x1 - .10 if i else 3.00, x0 + .10)]
            if i < 3: weld(k, [(x0 + .02, f - sy * .004, zb + .012), ((x1 if i else 3.08) - .02, f - sy * .004, zb + .012)], M, .006, i)
            if i in (0, 5): k.box((.14, .012, .075), ((x0 + x1) / 2, f, .965), BORE(), bevel=.004); tube(k, bend([((x0 + x1) / 2 - .09, f, .925), ((x0 + x1) / 2 - .09, f + sy * .030, .925), ((x0 + x1) / 2 + .09, f + sy * .030, .925), ((x0 + x1) / 2 + .09, f, .925)], .02), .010, M)
        # lamps in their armoured box behind a guard
        k.box((.17, .36, .035), (3.36, sy * 1.34, 1.275), M, rot=(0, 4, 0), bevel=.008); q = At(k, (3.40, sy * 1.34, 1.355)); q.box((.10, .32, .13), (-.06, 0, .0), M, bevel=.020); lamp(k, (3.405, sy * 1.27, 1.360), M, 0, .054); lamp(k, (3.405, sy * 1.41, 1.355), M, 0, .040, (.30, .22, .06))
        guard(k, [(3.50, sy * 1.15, 1.26), (3.49, sy * 1.15, 1.445), (3.49, sy * 1.53, 1.445), (3.50, sy * 1.53, 1.26)], M); guard(k, [(3.49, sy * 1.34, 1.445), (3.30, sy * 1.34, 1.45), (3.24, sy * 1.34, 1.28)], M)
        lift_eye(k, (3.05, sy * .86, 1.262), 0, M); lift_eye(k, (-3.45, sy * .92, 1.645), 0, M)
        # fuel fillers and access plates in the deck
        for x in (1.18, -2.52): k.box((.52, .44, .020), (x, sy * 1.42, 1.390 if x > 0 else 1.645), M, bevel=.006); [bolt(k, (x + a, sy * 1.42 + b, 1.402 if x > 0 else 1.657), (0, 0, 1), .012, .010, M) for a in (-.22, 0, .22) for b in (-.18, .18)]
        k.cyl(.105, .030, (.42, sy * 1.55, 1.397), M, n=32); handle(k, (.38, sy * 1.55, 1.410), (.46, sy * 1.55, 1.410), .03, mat=M)
        # tail: lamp cluster, flap, tow eye
        k.box((.09, .30, .15), (-3.76, sy * 1.46, 1.40), M, bevel=.016); [k.rod((-3.80, sy * (1.46 + o), 1.40), (-3.822, sy * (1.46 + o), 1.40), .043, LENS((.30, .012, .008)), n=22) for o in (-.075, .075)]; guard(k, [(-3.74, sy * 1.28, 1.33), (-3.88, sy * 1.28, 1.33), (-3.88, sy * 1.28, 1.49), (-3.74, sy * 1.28, 1.49)], M, .009)
        k.prism([(-3.72, 1.20), (-3.76, .92), (-3.75, .72), (-3.735, .72), (-3.742, .92), (-3.70, 1.20)], a + .03, b - .03, RB, bevel=.004); tow_hook(k, (-3.88, sy * .74, .76), 180, M, 1.05)
    # driver: a wide lens-shaped lid sunk in the glacis, three periscopes across its front edge
    q = At(k, (2.02, 0, 1.352), 0, -4.8); q.cyl(.45, .035, (0, 0, .010), M, n=64, bevel=.008).scale = (.84, 1.12, 1); q.cyl(.40, .055, (0, 0, .040), M, n=64, bevel=.014).scale = (.80, 1.12, 1); [periscope(q, (.300 - abs(y) * .16, y, .015), y * 36, M, .21, .105) for y in (-.30, 0, .30)]; handle(q, (-.16, -.10, .066), (-.16, .10, .066), .04); q.rod((-.37, -.24, .045), (-.37, .24, .045), .020, S, n=12)
    cable(k, [(3.42, .54, 1.255), (2.72, .60, 1.315), (2.10, .76, 1.367), (1.30, .96, 1.412), (.80, 1.10, 1.412)]); [k.box((.05, .075, .035), (x, y, z), S, bevel=.008) for x, y, z in ((3.05, .57, 1.285), (2.30, .70, 1.355), (1.55, .90, 1.412))]
    # spare links across the nose
    for i in range(3): q = At(k, (3.02 - i * .172, -.62, 1.268 + i * .0146), 0, -4.8); q.box((.15, .60, .035), (0, 0, .018), simple('TrackSteel', (.075, .064, .050), .82, .15, noise=.5, nscale=9, bump=.3), bevel=.008); [q.box((.115, .245, .030), (0, y, .046), RB, bevel=.018) for y in (-.15, .15)]
    # engine deck: two grilles, bolted covers, fillers
    for y0, y1 in ((.08, .98), (-.98, -.08)): louvres(k, -2.12, -3.02, y0, y1, 1.643, M); quad = [(-3.08, y0, 1.641), (-3.08, y1, 1.641), (-3.62, y1, 1.641), (-3.62, y0, 1.641)]; panel(k, quad, M, .02, .016, .17, away=(-3.3, 0, 1.))
    for y in (-.53, .53): handle(k, (-3.30, y - .09, 1.657), (-3.30, y + .09, 1.657), .04, mat=M); [k.box((.10, .06, .022), (-3.07, y + o, 1.663), M, bevel=.006) for o in (-.30, .30)]
    # the back wall: two grilles of flat bars with the exhaust between, framed and hinged
    tilt = lambda z: -3.93 + (1.40 - z) * .176
    k.box((.03, 2.04, .56), (tilt(1.10) - .000, 0, 1.10), BORE(), rot=(0, 10, 0), bevel=0)
    for y0, y1, hot in ((-1.00, -.36, 0), (-.33, .33, 1), (.36, 1.00, 0)):
        m = simple('HotSteel', (.030, .025, .022), .75, .4, noise=.5, nscale=8) if hot else M; cy = (y0 + y1) / 2
        for z in [.845 + i * .043 for i in range(13)]: k.box((.052, y1 - y0, .012), (tilt(z) - .030, cy, z), m, rot=(0, -28, 0), bevel=.002)
        [k.box((.050, .032, .58), (tilt(1.10) - .032, y, 1.10), m, rot=(0, 10, 0), bevel=.006) for y in (y0, y1, cy)]; [k.box((.050, y1 - y0 + .03, .034), (tilt(z) - .032, cy, z), m, rot=(0, 10, 0), bevel=.006) for z in (.815, 1.392)]; [k.cyl(.020, .09, (tilt(z) - .062, y0 if cy < 0 else y1, z), S, n=12) for z in (.92, 1.28)]
    k.prism([(-3.70, 1.650), (-3.93, 1.480), (-3.965, 1.490), (-3.74, 1.670)], -1.05, 1.05, M, bevel=.006); k.cyl(.10, .16, (-3.90, 0, .62), S, (0, 90, 0), n=24); k.box((.10, .30, .20), (-3.98, .82, 1.28), M, bevel=.012); k.cyl(.018, .05, (-4.035, .82, 1.30), S, (0, 90, 0), n=10)
    for sy in (-1, 1): t = k.text('B' + side_marks, .24, (-.80, sy * 1.782, 1.10), W, depth=.001); t.rotation_euler = (R(90), 0, 0 if sy < 0 else R(180))
def turret(k, M):
    S, D, G = STEEL(), DARK(), glass(); k.part = 'turret'; k.cyl(1.10, .20, (.35, 0, 1.47), D, n=72)
    # slab-sided armour: a narrow undercut, then faces leaning in from a low sharp edge to the roof
    low = [(1.80, .47, 1.585), (1.02, 1.42, 1.585), (.20, 1.52, 1.585), (-.95, 1.48, 1.60), (-2.26, 1.32, 1.83)]
    mid = [(2.06, .47, 1.700), (1.20, 1.60, 1.690), (.30, 1.755, 1.690), (-1.00, 1.70, 1.720), (-2.32, 1.55, 1.915)]
    top = [(1.52, .47, 2.285), (.83, 1.27, 2.335), (.12, 1.405, 2.365), (-1.00, 1.395, 2.375), (-2.32, 1.33, 2.375)]
    n = len(low); v = low + mid + top; f = [(r * n + i, r * n + i + 1, (r + 1) * n + i + 1, (r + 1) * n + i) for r in (0, 1) for i in range(n - 1)]; o = 3 * n
    v += [(x, -y, z) for x, y, z in v]; f += [tuple(o + i for i in reversed(q)) for q in f]
    for r in (0, 1): a, b = r * n, (r + 1) * n; f += [(a + n - 1, o + a + n - 1, o + b + n - 1, b + n - 1), (o + a, a, b, o + b)]
    t = 2 * n; f += [(t, t + 1, o + t + 1, o + t), (t + 1, t + 2, o + t + 2, o + t + 1), (t + 2, t + 3, o + t + 3, o + t + 2), (t + 3, t + 4, o + t + 4, o + t + 3)] + [(i, i + 1, o + i + 1, o + i) for i in range(n - 1)]
    k.mesh(v, f, M, bevel=.010)
    for sy in (-1, 1):
        m = lambda p: (p[0], sy * p[1], p[2])
        for i in range(n - 1): weld(k, [m(top[i]), m(top[i + 1])], M, .010, i); weld(k, [m(mid[i]), m(mid[i + 1])], M, .008, i + 9)
        for i in (0, 1, 2): weld(k, [m(mid[i]), m(top[i])], M, .012, i + 20)
        # the bolted armour covers on the cheek, and the recognition panel mount
        q = [m(mid[0]), m(mid[1]), m(top[1]), m(top[0])]; q = q if sy < 0 else [q[1], q[0], q[3], q[2]]; panel(k, q, M, .07, .016, .24, away=(.4, 0, 1.9))
        [panel(k, q, M, 0, .040 + .022 * j, at=(.16, .84, .12 + .055 * j, .80), away=(.4, 0, 1.9), bevel=.008) for j in range(4)]; q = [m(mid[1]), m(mid[2]), m(top[2]), m(top[1])]; panel(k, q, M, .08, .020, .20, away=(.4, 0, 1.9)); panel(k, q, M, 0, .11, at=(.20, .74, .34, .72), away=(.4, 0, 1.9), bevel=.012); panel(k, q, M, 0, .125, .11, at=(.17, .77, .66, .76), away=(.4, 0, 1.9), bevel=.006, r=.009)
        lift_eye(k, (.95, sy * 1.05, 2.33), 30 * sy, M, 1.1); lift_eye(k, (-2.05, sy * 1.20, 2.378), 0, M, 1.1)
    # gun shield: a rounded block standing in the notch, with the coaxial port and the sleeve collar
    gz = 1.93; k.prism([(2.05, 1.66), (2.18, 1.74), (2.20, 2.02), (2.10, 2.14), (1.70, 2.275), (1.30, 2.30), (1.30, 1.62)], -.455, .455, M, bevel=.035, seg=4); k.box((.16, .30, .30), (2.20, 0, gz), M, bevel=.045, seg=4); [bolt(k, (2.196, sy * .39, z), (1, 0, 0), .020, .016, M) for sy in (-1, 1) for z in (1.80, 1.90, 2.0)]
    k.rod((2.16, -.31, 2.00), (2.24, -.31, 2.00), .038, M, n=22); k.rod((2.225, -.31, 2.00), (2.245, -.31, 2.00), .022, BORE(), n=16); weld(k, [(1.52, -.46, 2.29), (1.52, .46, 2.29)], M, .010)
    k.rod((2.20, 0, gz), (2.42, 0, gz), .182, M, n=48, bevel=.014); [bolt(k, (2.42, .155 * math.cos(R(a)), gz + .155 * math.sin(R(a))), (1, 0, 0), .013, .012, S) for a in range(0, 360, 30)]
    # gun: thermal sleeve in clamped sections, fat bore evacuator, muzzle reference sensor
    k.part = 'gun'
    prof = [(2.38, .158), (2.72, .152), (2.98, .128), (3.03, .118), (3.62, .110), (3.70, .118), (3.80, .150), (3.86, .154), (4.42, .154), (4.48, .150), (4.60, .112), (4.66, .104), (5.18, .098), (5.62, .092), (5.69, .092)]; m = 48
    v = [(x, r * math.cos(2 * math.pi * i / m), gz + r * math.sin(2 * math.pi * i / m)) for x, r in prof for i in range(m)]; k.mesh(v, [(j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i) for j in range(len(prof) - 1) for i in range(m)], M, bevel=0)
    for x, r in ((3.34, .115), (5.02, .101)): k.rod((x, 0, gz), (x + .026, 0, gz), r + .003, M, n=48)
    
    k.rod((5.66, 0, gz), (5.85, 0, gz), .098, M, n=48, bevel=.008); k.rod((5.70, 0, gz), (5.72, 0, gz), .103, M, n=48); [k.rod((5.8505, 0, gz), (5.853, 0, gz), .0605, BORE(), n=36), k.rod((5.848, 0, gz), (5.8515, 0, gz), .078, S, n=40)]
    k.box((.13, .085, .050), (5.755, 0, gz + .112), D, bevel=.012); k.box((.03, .05, .022), (5.70, 0, gz + .145), D, bevel=.005); [bolt(k, (5.755 + o, sy * .052, gz + .092), (0, sy, 0), .008) for o in (-.04, .04) for sy in (-1, 1)]
    k.part = 'turret'
    # sides: smoke dischargers, long baskets full of kit, a rack round the back
    for sy in (-1, 1):
        smoke(k, (.06, sy * 1.735, 2.06), sy * 62, M); k.box((.36, .06, .28), (.06, sy * 1.66, 2.05), M, rot=(sy * -28, 0, 0), bevel=.012)
        e = lambda x: 1.80 - max(0, -.95 - x) * .115; line = [(-.32, sy * 1.55), (-.32, sy * 1.80), (-.95, sy * 1.80), (-2.30, sy * e(-2.30))]; rack(k, line, 1.92, 2.37, 5, .33, .011, .26, (0, 0))
        k.box((1.92, .26, .012), (-1.30, sy * 1.62, 1.905), M, rot=(0, 0, sy * 3.2), bevel=.003)
        for i, (x, l, h) in enumerate(((-.60, .46, .34), (-1.10, .48, .40), (-1.62, .50, .33))): pack(k, (x, sy * (e(x) - .155), 1.915), (l, .25, h), i + (sy > 0), 0 if sy > 0 else 180)
        jerrycan(k, (-2.08, sy * (e(-2.08) - .13), 1.915), 3 * sy)
    rack(k, [(-2.34, -1.46), (-2.98, -1.44), (-2.98, 1.44), (-2.34, 1.46)], 1.95, 2.42, 5, .32, .012, .30, (-2.3, 0)); k.box((.62, 2.84, .010), (-2.65, 0, 1.945), S, bevel=0); [k.box((.62, .010, .014), (-2.65, -1.35 + i * .15, 1.956), S, bevel=0) for i in range(19)]
    bedroll(k, (-2.56, -1.34, 2.10), (-2.56, -.18, 2.10), .135, 0); bedroll(k, (-2.83, -1.30, 2.08), (-2.83, -.10, 2.08), .115, 1); bedroll(k, (-2.69, -1.26, 2.31), (-2.69, -.24, 2.31), .115, 2); pack(k, (-2.66, .98, 1.96), (.56, .60, .42), 3, 90)
    k.box((.52, .66, .40), (-2.63, .24, 2.16), M, bevel=.014); [k.box((.012, .56, .016), (-2.895, .24, 2.03 + i * .042), D, bevel=.002) for i in range(7)]; k.cyl(.13, .02, (-2.63, .24, 2.368), D, n=32); k.box((.54, .68, .018), (-2.63, .24, 2.356), M, bevel=.005); ammo_can(k, (-2.58, .70, 1.96), 90)
    # roof
    R0 = 2.372
    for sy in (-1, 1):   # blow-out panels over the ammunition
        y = sy * .66; k.box((1.12, 1.20, .026), (-1.64, y, R0 + .014), M, bevel=.006); k.box((.98, 1.06, .012), (-1.64, y, R0 + .032), M, bevel=.004); [bolt(k, (-1.64 + a, y + b, R0 + .030), (0, 0, 1), .015, .014) for a in (-.52, -.26, 0, .26, .52) for b in (-.565, .565)] + [bolt(k, (-1.64 + a, y + b, R0 + .030), (0, 0, 1), .015, .014) for a in (-.52, .52) for b in (-.28, 0, .28)]
    # gunner's sight in its armoured house, doors open on two windows
    k.prism([(1.24, 2.31), (1.24, 2.60), (1.18, 2.655), (.62, 2.655), (.50, 2.60), (.50, 2.34)], -1.00, -.44, M, bevel=.012); k.box((.03, .24, .19), (1.238, -.84, 2.49), BORE(), bevel=0); k.box((.014, .21, .16), (1.240, -.84, 2.49), G, bevel=.004); k.box((.014, .11, .12), (1.242, -.585, 2.49), G, bevel=.004); [k.box((.14, .014, .22), (1.30, y, 2.49), M, rot=(0, 0, a), bevel=.005) for y, a in ((-.985, -14), (-.700, 4), (-.505, 14))]; k.box((.12, .56, .014), (1.29, -.72, 2.640), M, rot=(0, 6, 0), bevel=.004)
    [bolt(k, (x, y, 2.657), (0, 0, 1), .012, .010, M) for x in (.68, .90, 1.12) for y in (-.95, -.49)]; [weld(k, [(.50, y, 2.350), (1.24, y, 2.318)], M, .009) for y in (-1.0, -.44)]
    # commander's independent viewer: a turning drum with a flat armoured window
    k.cyl(.225, .06, (.55, .66, R0 + .010), M, n=48, bevel=.010); [bolt(k, (.55 + .205 * math.cos(R(a)), .66 + .205 * math.sin(R(a)), R0 + .04), (0, 0, 1), .010, .010, M) for a in range(0, 360, 36)]; k.cyl(.165, .12, (.55, .66, R0 + .09), M, n=44, bevel=.006); k.cyl(.205, .29, (.55, .66, R0 + .285), M, n=48, bevel=.030, seg=4); k.prism([(.70, R0 + .165), (.785, R0 + .165), (.785, R0 + .405), (.70, R0 + .415)], .52, .80, M, bevel=.010); k.box((.012, .20, .17), (.784, .66, R0 + .285), G, bevel=.004); k.box((.11, .29, .012), (.82, .66, R0 + .412), M, bevel=.004); [bolt(k, (.788, .66 + a, R0 + .285 + b), (1, 0, 0), .009, .01, M) for a in (-.12, .12) for b in (-.10, .10)]; k.cyl(.06, .03, (.55, .66, R0 + .44), M, n=24)
    # commander's cupola: eight vision blocks round a low lid; the weapon station stands before it
    cx, cy = -.36, -.68; k.cyl(.52, .05, (cx, cy, R0 + .02), M, n=64, bevel=.010); k.cyl(.45, .10, (cx, cy, R0 + .08), M, n=64, r2=.40, bevel=.008); [periscope(k, (cx + .435 * math.cos(R(a)), cy + .435 * math.sin(R(a)), R0 + .045), a, M, .215, .125) for a in range(0, 360, 45)]; hatch(k, (cx, cy, R0 + .115), .335, M, 0)
    crows(k, (.34, -.36, R0 + .008), M, 0)
    # loader: lid, skate ring, machine gun behind its shield
    cx, cy = -.42, .70; k.cyl(.50, .035, (cx, cy, R0 + .015), M, n=64, bevel=.008); hatch(k, (cx, cy, R0 + .02), .375, M, 0); periscope(k, (cx + .10, cy, R0 + .115), 0, M, .20, .10); tube(k, [(cx + .47 * math.cos(R(a)), cy + .47 * math.sin(R(a)), R0 + .055) for a in range(-100, 101, 10)], .018, S)
    px, py = cx + .44, cy + .16; k.cyl(.040, .16, (px, py, R0 + .12), S, n=20); k.box((.12, .07, .07), (px, py, R0 + .215), D, bevel=.010); m240(k, (px + .04, py, R0 + .285)); ammo_can(k, (px + .02, py + .115, R0 + .195), 0, .85); belt(k, [(px + .02, py + .10, R0 + .345), (px + .03, py + .06, R0 + .362), (px + .03, py + .028, R0 + .325)], 8, .0045, .065)
    for y, w in ((py - .22, .26), (py + .27, .26)): k.box((.022, w, .34), (px + .13, y, R0 + .33), M, rot=(0, -10, 0), bevel=.004); k.box((.026, w * .62, .13), (px + .145, y, R0 + .40), G, rot=(0, -10, 0), bevel=.003); [bolt(k, (px + .145 + (.33 - z) * -.17, y + s * w * .40, R0 + z), (1, 0, .17), .009) for s in (-1, 1) for z in (.20, .46)]
    # masts and small things
    k.cyl(.055, .10, (-2.16, 0, R0 + .05), M, n=22, bevel=.008); k.rod((-2.16, 0, R0 + .1), (-2.16, 0, R0 + .55), .024, M, n=16); k.cyl(.052, .10, (-2.16, 0, R0 + .60), D, n=24, bevel=.012); k.cyl(.075, .012, (-2.16, 0, R0 + .545), D, n=24)
    antenna(k, (-2.10, -1.14, R0), (-.30, -.03)); antenna(k, (-2.10, 1.14, R0), (-.26, .05)); [handle(k, (x, y - .10, R0 + .0), (x, y + .10, R0 + .0), .05, mat=M) for x, y in ((-.98, -1.16), (-.98, 1.16), (.30, 1.10))]; k.cyl(.13, .11, (-.96, .10, R0 + .04), M, n=32, bevel=.020); k.cyl(.15, .016, (-.96, .10, R0 + .10), M, n=32, bevel=.004)
    tube(k, bend([(.40, .46, R0 + .012), (.10, .20, R0 + .012), (-.60, .12, R0 + .012), (-1.02, .02, R0 + .016), (-2.10, .03, R0 + .016)], .12, 6), .012, simple('Cable', (.012, .012, .012), .6), 8); k.part = 'body'
def abrams(p=TAN, marks='21', join=True):
    k = T.Piece('SM_Abrams'); M = paint('AbramsPaint', rough=.76, wear=.85, dust=(.255, .200, .130), dust_h=.85, streaks=.7, chip=(.085, .070, .056), **p); hull(k, M, marks); turret(k, M); return k.join() if join else k
