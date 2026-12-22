"""M1A2 SEP Abrams, built from reference photos to real size (metres): hull 7.93, width 3.66, gun forward 9.77."""
from kit import *
import battlefield as T
TAN = dict(base=(.36, .262, .142))
def abrams(p=TAN, marks='21', join=True):
    k = T.Piece('SM_Abrams'); M = paint('AbramsPaint', rough=.72, wear=1.2, dust=(.190, .148, .100), dust_h=1.1, streaks=.6, chip=(.085, .07, .055), **p); S, D, G, B = STEEL(), DARK(), glass(), simple('Bore', (.002, .002, .002), .9); RB = RUBBER(); W = simple('MarkBlack', (.03, .028, .024), .8)
    def strip(a, b, y, r=.012, m=S): k.rod((a[0], y, a[1]), (b[0], y, b[1]), r, m, n=8)
    # ---- hull: long shallow glacis, undercut nose, flat deck, raised engine bay
    k.prism([(3.96, 1.00), (3.90, 1.14), (1.95, 1.50), (-3.55, 1.50), (-3.93, 1.40), (-3.80, .62), (-3.35, .48), (3.05, .48)], -1.06, 1.06, M, bevel=.02)
    for sy in (-1, 1):
        a, b = sorted((sy * 1.05, sy * 1.78)); k.prism([(3.68, 1.08), (3.60, 1.20), (1.95, 1.50), (-3.62, 1.50), (-3.62, 1.12)], a, b, M, bevel=.02)
        k.prism([(4.02, .98), (3.66, 1.17), (3.60, 1.12), (3.96, .93)], *sorted((sy * 1.12, sy * 1.80)), M, bevel=.012); k.box((.03, .62, .40), (3.99, sy * 1.47, .76), RB, rot=(0, 8, 0), bevel=.008)
        # running gear: 7 road wheels, front idler, rear sprocket
        k.track(sy * 1.47, .635, [2.42 - i * .765 for i in range(7)], .318, -3.32, 3.28, .74, M, idler=.94, links=96)
        out = sy * 1.80
        for i in range(12): t = i * math.pi / 6; k.box((.10, .05, .075), (-3.32 + .335 * math.cos(t), sy * 1.47 + sy * .24, .74 + .335 * math.sin(t)), S, rot=(0, -math.degrees(t), 0), bevel=.008)
        for x in (1.65, .10, -1.45): k.cyl(.10, .56, (x, sy * 1.40, 1.10), S, (90, 0, 0), n=20)
        # skirts: heavy front panels, thin rear ones, scalloped at the sprocket
        xs = [3.42, 2.62, 1.72, .72, -.28, -1.28, -2.28, -2.92]
        for i, (x1, x0) in enumerate(zip(xs, xs[1:])):
            th = .085 if i < 3 else .032; zb = .70 if i < 6 else .98; y0, y1 = sorted((out, out + sy * th)); P = [(x1 - .012, zb if i else .86), (x1 - .012, 1.40 if i else 1.24), (x0 + .012, 1.44), (x0 + .012, zb)]; k.prism(P, y0, y1, M, bevel=.010)
            for hx in (x1 - .16, x0 + .16): k.box((.10, .035, .05), (hx, out + sy * (th + .012), 1.36), M, bevel=.008); k.cyl(.022, .03, (hx, out + sy * (th + .03), 1.36), S, (90, 0, 0), n=8, bevel=0)
            for hx in (x1 - .10, x0 + .10): k.cyl(.018, .02, (hx, out + sy * (th + .006), zb + .07), S, (90, 0, 0), n=6, bevel=0)
            if i in (1, 4): k.box((.26, .03, .025), ((x0 + x1) / 2, out + sy * (th + .03), 1.05), S, bevel=.006)
        # lights, tow eyes and lift rings
        k.box((.20, .34, .16), (3.62, sy * 1.36, 1.26), M, bevel=.02); [k.cyl(r, .07, (3.71, sy * (1.36 + o), 1.27), D, (0, 90, 0), n=24) or k.cyl(r * .82, .02, (3.745, sy * (1.36 + o), 1.27), simple('Lamp', (.40, .41, .42), .10, .85), (0, 90, 0), n=24) for r, o in ((.062, -.08), (.045, .08))]
        for q in (-.22, .22): k.rod((3.78, sy * 1.36 + q, 1.16), (3.80, sy * 1.36 + q, 1.42), .012, S, n=8)
        k.rod((3.80, sy * 1.36 - .22, 1.42), (3.80, sy * 1.36 + .22, 1.42), .012, S, n=8); k.box((.20, .07, .15), (3.80, sy * .72, .80), S, bevel=.02)
        for t in range(9): a, b = R(-120 + t * 30), R(-90 + t * 30); k.rod((3.93 + .075 * math.cos(a), sy * .72, .78 + .085 * math.sin(a)), (3.93 + .075 * math.cos(b), sy * .72, .78 + .085 * math.sin(b)), .024, S, n=8)
        for x in (3.2, -3.4): k.rod((x - .07, sy * .98, 1.30 if x > 0 else 1.52), (x, sy * .98, 1.40 if x > 0 else 1.62), .016, S, n=8); k.rod((x + .07, sy * .98, 1.27 if x > 0 else 1.52), (x, sy * .98, 1.40 if x > 0 else 1.62), .016, S, n=8)
        k.boxes((.52, .50, .03), [(1.35, sy * 1.42, 1.52), (-2.9, sy * 1.42, 1.52)], M, bevel=.012); k.cyl(.085, .03, (.62, sy * 1.58, 1.52), M, n=24)
    # driver: hatch in the glacis with three periscopes
    k.box((.70, .82, .05), (2.42, 0, 1.435), M, rot=(0, 10.5, 0), bevel=.02); k.box((.16, .78, .13), (2.72, 0, 1.43), M, rot=(0, 10, 0), bevel=.02); k.boxes((.05, .19, .07), [(2.80, y, 1.45) for y in (-.25, 0, .25)], G, bevel=.01); k.rod((2.2, -.30, 1.50), (2.2, .30, 1.50), .02, S, n=10)
    strip((3.55, 1.24), (2.05, 1.52), .62, .012); [k.box((.05, .05, .05), (x, .62, z), S, bevel=.006) for x, z in ((3.5, 1.235), (2.8, 1.36), (2.1, 1.49))]
    cab = [(-2.0 + i * .26, -1.62 + .03 * math.sin(i * 1.7), 1.545) for i in range(14)]; [k.rod(a, b, .020, S, n=8) for a, b in zip(cab, cab[1:])]
    # engine deck louvres and the big rear grille doors
    k.box((1.62, 2.05, .055), (-2.62, 0, 1.52), M, bevel=.015)
    for y in (-.52, .52): k.boxes((.030, .86, .035), [(-1.98 - i * .062, y, 1.56) for i in range(21)], D, bevel=.004); k.box((.05, .9, .04), (-1.92, y, 1.56), M, bevel=.006)
    k.box((.05, 2.05, .62), (-3.86, 0, 1.06), D, rot=(0, -9, 0), bevel=.01); k.boxes((.05, .025, .60), [(-3.90, y, 1.06) for y in (-1.0, -.42, .42, 1.0)], M, rot=(0, -9, 0), bevel=.006)
    for j in range(11): z = .80 + j * .052; k.box((.045, 2.0, .014), (-3.955 + (z - .8) * .02 + .03, 0, z), S if j % 3 else M, rot=(0, 28, 0), bevel=.003)
    for sy in (-1, 1): k.box((.07, .26, .13), (-3.70, sy * 1.42, 1.36), M, bevel=.015); k.boxes((.02, .09, .06), [(-3.745, sy * (1.42 + o), 1.36) for o in (-.06, .06)], simple('TailLamp', (.35, .012, .008), .2), bevel=.006); k.box((.05, .60, .36), (-3.80, sy * 1.47, .98), RB, bevel=.008); k.box((.16, .10, .16), (-3.90, sy * .72, .66), S, bevel=.02)
    k.box((.10, .30, .24), (-3.98, -.62, 1.24), M, bevel=.015); k.cyl(.10, .16, (-3.90, 0, .60), S, bevel=.02)
    # ---- turret: swept cheeks, slab sides, long bustle
    k.part = 'turret'; k.cyl(1.12, .12, (.35, 0, 1.55), D, n=64); Z0, Z1 = 1.60, 2.36
    plan = [(1.98, .46), (1.02, 1.66), (.70, 1.74), (-2.18, 1.62), (-2.30, 1.52)]; top = [(1.30, .52), (.62, 1.34), (.36, 1.42), (-2.18, 1.38), (-2.30, 1.30)]; low = [(1.62, .44), (.95, 1.42), (.62, 1.50), (-.70, 1.48), (-2.24, 1.42)]; zl = [1.62, 1.62, 1.62, 1.62, 1.86]; zm = [1.88, 1.86, 1.86, 1.90, 1.94]
    ring = lambda q, zz: [(x, y, z) for (x, y), z in zip(q, zz)] + [(x, -y, z) for (x, y), z in reversed(list(zip(q, zz)))]
    zt = [2.30, 2.36, 2.37, 2.40, 2.40]; v = ring(low, zl) + ring(plan, zm) + ring(top, zt); n = 10
    k.mesh(v, [tuple(range(n)), tuple(range(2 * n, 3 * n))] + [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in (0, 1) for i in range(n)], M, bevel=.016)
    for sy in (-1, 1):   # weld seams on the cheek armour
        for a, b in (((1.93, .50, 1.90), (1.29, .56, 2.312)), ((1.04, 1.64, 1.885), (.64, 1.33, 2.368)), ((1.50, 1.06, 1.905), (.98, .92, 2.342))): k.rod((a[0], sy * a[1], a[2]), (b[0], sy * b[1], b[2]), .011, M, n=8)
    # mantlet and 120 mm gun: thermal sleeve, bore evacuator, muzzle reference sensor
    gz = 1.98; k.prism([(2.28, 1.80), (2.28, 2.12), (1.42, 2.36), (1.35, 1.68), (2.0, 1.66)], -.44, .44, M, bevel=.05, seg=4); k.box((.30, .13, .13), (2.10, -.52, 2.02), M, bevel=.02); k.cyl(.028, .10, (2.27, -.32, 2.03), B, (0, 90, 0), n=12); k.rod((2.20, 0, gz), (2.46, 0, gz), .185, M, n=40, bevel=.02)
    k.part = 'gun'; k.rod((2.40, 0, gz), (3.02, 0, gz), .150, M, r2=.118, n=40); k.rod((3.0, 0, gz), (5.74, 0, gz), .100, M, r2=.088, n=40); k.rod((3.72, 0, gz), (4.42, 0, gz), .148, M, n=40, bevel=.035); k.rod((3.62, 0, gz), (3.72, 0, gz), .108, M, r2=.148, n=40); k.rod((4.42, 0, gz), (4.54, 0, gz), .148, M, r2=.104, n=40)
    [k.rod((x, 0, gz), (x + .035, 0, gz), r, S, n=40) for x, r in ((3.02, .124), (3.34, .112), (3.60, .112), (4.60, .108), (4.98, .104), (5.36, .100))]; k.rod((5.70, 0, gz), (5.81, 0, gz), .102, M, n=40, bevel=.01); k.rod((5.795, 0, gz), (5.814, 0, gz), .061, B, n=32); k.box((.10, .06, .055), (5.72, 0, gz + .115), D, bevel=.01)
    k.part = 'turret'   # smoke launchers, storage rails and baskets along the sides
    for sy in (-1, 1):
        k.box((.42, .10, .34), (.40, sy * 1.76, 2.02), M, rot=(0, 0, sy * 3), bevel=.015)
        for i in range(3):
            for j in range(2): a = Vector((.30 + i * .125, sy * (1.80 + .012 * i), 1.93 + j * .15)); k.rod(a, a + Vector((.13, sy * .15, .10)), .046, D, n=16); q = a + Vector((.13, sy * .15, .10)); k.rod(q, q + Vector((.013, sy * .015, .01)), .040, B, n=14)
        yo = lambda x: sy * (1.76 - (0.02 - x) * .045)
        for z in (1.92, 2.05, 2.18, 2.32): k.rod((.02, yo(.02) + sy * .20, z), (-2.15, yo(-2.15) + sy * .20, z), .0125, S, n=8)
        for i in range(8): x = .02 - i * .31; k.rod((x, yo(x) + sy * .20, 1.90), (x, yo(x) + sy * .20, 2.34), .0125, S, n=8); k.rod((x, yo(x) + sy * .20, 1.90), (x, yo(x) - sy * .06, 1.90), .0125, S, n=8); (k.rod((x, yo(x) + sy * .20, 2.32), (x, yo(x) - sy * .30, 2.32), .010, S, n=8) if i in (0, 7) else None)
        for i, (l, c, h) in enumerate(((.62, (.105, .10, .062), .30), (.50, (.17, .14, .09), .36), (.68, (.085, .088, .055), .28))): k.box((l, .22, h), (-.36 - i * .68, yo(-.36 - i * .68) + sy * .08, 1.92 + h / 2), simple(f'Pack{i}', c, .95, noise=.35, nscale=7, bump=.8), rot=(0, 0, (i - 1) * 3), bevel=.075, seg=4)
        for i in range(3): k.box((.045, .235, .32), (-.30 - i * .68, yo(-.3 - i * .68) + sy * .085, 2.07), simple('Strap', (.04, .038, .028), .9), bevel=.008)
        k.box((.30, .24, .34), (-2.02, sy * 1.70, 2.08), simple('CanGreen', (.055, .065, .032), .6, noise=.2), bevel=.03)
    for z in (1.98, 2.12, 2.26, 2.38):   # bustle rack
        for a, b in (((-2.28, -1.45), (-2.92, -1.40)), ((-2.92, -1.40), (-2.92, 1.40)), ((-2.92, 1.40), (-2.28, 1.45))): k.rod((*a, z), (*b, z), .0135, S, n=8)
    for i in range(11): y = -1.40 + i * .28; k.rod((-2.92, y, 1.96), (-2.92, y, 2.40), .0125, S, n=8); k.rod((-2.92, y, 1.96), (-2.26, y, 1.96), .011, S, n=8)
    for i, (y, r, c) in enumerate(((-1.10, .17, (.13, .115, .075)), (-.72, .15, (.08, .085, .05)), (-.36, .18, (.16, .135, .085)))): k.rod((-2.62, y - .02, 2.0 + r), (-2.62, y + .34, 2.0 + r), r, simple(f'Roll{i}', c, .95, noise=.3, nscale=8, bump=.8), n=24, bevel=.04)
    k.box((.46, .95, .44), (-2.60, .72, 2.20), M, bevel=.02); k.boxes((.03, .78, .03), [(-2.85, .72, 2.08 + i * .06) for i in range(5)], D, bevel=.004)
    # roof: gunner's sight, commander's viewer, hatches, blow-off panels, weapons, masts
    R0 = 2.38; k.box((.62, .52, .36), (.62, -.70, R0 + .14), M, bevel=.03, taper=(.9, .95)); k.box((.03, .20, .20), (.93, -.80, R0 + .16), G, bevel=.008); k.box((.05, .20, .24), (.945, -.57, R0 + .16), M, bevel=.012)
    k.cyl(.20, .22, (.66, .62, R0 + .09), M, n=40, bevel=.02); k.cyl(.225, .30, (.66, .62, R0 + .35), M, n=40, bevel=.05, seg=4); k.box((.05, .22, .17), (.875, .62, R0 + .37), G, bevel=.015); k.box((.10, .30, .05), (.84, .62, R0 + .49), M, bevel=.012)
    k.cyl(.47, .10, (-.28, -.66, R0 + .05), M, n=56, bevel=.02); k.cyl(.36, .07, (-.28, -.66, R0 + .15), M, n=48, bevel=.02); [k.box((.12, .20, .12), (-.28 + .44 * math.cos(R(a)), -.66 + .44 * math.sin(R(a)), R0 + .13), M, rot=(0, 0, a), bevel=.018) or k.box((.02, .16, .07), (-.28 + .505 * math.cos(R(a)), -.66 + .505 * math.sin(R(a)), R0 + .14), G, rot=(0, 0, a), bevel=.006) for a in range(0, 360, 45)]
    k.cyl(.43, .06, (-.22, .68, R0 + .03), M, n=56, bevel=.015); k.cyl(.36, .05, (-.30, .68, R0 + .08), M, n=48, bevel=.015); k.box((.14, .22, .10), (.16, .68, R0 + .08), M, bevel=.015); k.box((.02, .18, .06), (.235, .68, R0 + .09), G, bevel=.005)
    k.box((1.05, 1.05, .035), (-1.55, .62, R0 + .035), M, bevel=.012); k.box((1.05, 1.05, .035), (-1.55, -.62, R0 + .035), M, bevel=.012); [k.cyl(.022, .025, (-1.55 + a, sy * .62 + b, R0 + .06), S, n=6, bevel=0) for sy in (-1, 1) for a in (-.45, 0, .45) for b in (-.45, .45)]; k.box((.8, .10, .03), (-1.5, 0, R0 + .03), M, bevel=.008)
    def gun(o, h, l, heavy):   # machine gun on a pintle: receiver, feed, barrel, grips, ammo box
        x, y = o; z = R0 + h; c = .055 if heavy else .04; k.box((.62 if heavy else .48, c * 1.7, c * 2.6), (x, y, z), D, bevel=.01); k.rod((x + .25, y, z + .02), (x + l, y, z + .02), .021 if heavy else .015, D, n=14); k.rod((x + .28, y, z + .02), (x + (.72 if heavy else .5), y, z + .02), .038 if heavy else .024, D, n=16); k.rod((x + l - .09, y, z + .02), (x + l, y, z + .02), .032 if heavy else .02, D, n=14)
        [k.box((.05, c * 2.2, .012), (x + .33 + i * .075, y, z + .055), S, bevel=0) for i in range(5)]; [k.rod((x - .30, y + q, z + .07), (x - .34, y + q, z - .07), .014, D, n=8) for q in (-.05, .05)]; k.box((.28, .16, .20), (x + .04, y + .15, z - .02), simple('CanGreen', (.055, .065, .032), .6), bevel=.014); [k.rod((x + .05 + i * .012, y + .06 + i * .012, z + .035), (x + .05 + i * .012, y + .075 + i * .012, z + .035), .012, BRASS_(), n=8) for i in range(6)]
    k.cyl(.17, .14, (.30, -.10, R0 + .06), M, n=36, bevel=.02); k.box((.24, .30, .26), (.30, -.10, R0 + .26), M, bevel=.025); k.box((.30, .18, .22), (.42, -.33, R0 + .42), M, bevel=.025); k.cyl(.065, .03, (.58, -.33, R0 + .44), G, (0, 90, 0), n=24); gun((.38, -.02), .50, 1.42, True); k.box((.06, .46, .34), (.02, -.10, R0 + .42), M, bevel=.012)
    k.rod((.22, .92, R0 + .06), (.22, .92, R0 + .24), .028, S); gun((.30, .92), .30, .98, False); k.box((.025, .50, .30), (.24, 1.05, R0 + .30), M, rot=(0, -8, 0), bevel=.008); k.box((.02, .22, .12), (.255, 1.10, R0 + .36), G, bevel=.004)
    k.cyl(.05, .10, (-2.12, 0, R0 + .06), M, n=20); k.rod((-2.12, 0, R0 + .1), (-2.12, 0, R0 + .52), .022, D, n=12); k.cyl(.05, .11, (-2.12, 0, R0 + .56), D, n=20, bevel=.012)
    for y in (-1.12, 1.12): k.cyl(.065, .16, (-2.05, y, R0 + .09), D, n=24, bevel=.02); [k.cyl(.036 - i * .004, .03, (-2.05, y, R0 + .20 + i * .034), S, n=16, bevel=0) for i in range(4)]; k.rod((-2.05, y, R0 + .3), (-2.32, y * 1.02, R0 + 2.35), .010, D, r2=.0035, n=8)
    [k.rod((x, y, R0 - .02), (x, y, R0 + .07), .014, S, n=8) or k.rod((x - .07, y, R0 + .07), (x + .07, y, R0 + .07), .014, S, n=8) for x, y in ((.15, 1.28), (.15, -1.28), (-1.98, 1.25), (-1.98, -1.25))]
    # markings
    k.part = 'body'; t = k.text('B' + marks, .30, (.22, -1.834, 1.02), W, depth=.001); t.rotation_euler = (R(90), 0, 0); t = k.text('B' + marks, .30, (.22, 1.834, 1.02), W, depth=.001); t.rotation_euler = (R(90), 0, R(180))
    return k.join() if join else k
BRASS_ = lambda: simple('Cartridge', (.55, .33, .10), .3, 1.)
