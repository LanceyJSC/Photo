"""Frontline Command unit models. +X is forward, Z is up, units are metres."""
import math, random
from kit import *
OLIVE = dict(base=(.105, .115, .058), camo=[(.055, .042, .026), (.018, .02, .016)])
SAND = dict(base=(.42, .33, .20), camo=[(.30, .21, .12)])
GREY = dict(base=(.20, .215, .225), camo=[(.135, .15, .165)])

def tank(p):
    k = Kit('SM_Tank'); M = paint('TankPaint', **p); S, D, G = STEEL(), DARK(), glass()
    # hull: glacis, sponsons, engine deck
    k.prism([(3.75, .95), (3.45, 1.32), (1.9, 1.56), (-3.55, 1.60), (-3.85, 1.35), (-3.6, .55), (3.1, .42)], -1.02, 1.02, M, bevel=.03)
    k.prism([(3.3, 1.08), (3.12, 1.38), (1.9, 1.56), (-3.7, 1.58), (-3.7, 1.12)], -1.80, 1.80, M, bevel=.03)
    for sy in (-1, 1):
        k.track(sy * 1.47, .60, [2.35 - i * .80 for i in range(7)], .33, -3.30, 3.12, .82, M, idler=.92, links=92)
        for i in range(7):   # skirt armour panels
            x = 2.62 - i * .92; k.box((.89, .07 if i > 2 else .13, .60), (x, sy * 1.84, 1.17), M, bevel=.02); k.boxes((.05, .03, .05), [(x + o, sy * 1.90, 1.38) for o in (-.3, .3)], S, bevel=.008)
        k.box((.50, .55, .05), (3.45, sy * 1.47, 1.20), M, rot=(0, 35, 0)); k.box((.06, .60, .45), (-3.92, sy * 1.47, .95), RUBBER(), bevel=.01)
        k.cyl(.10, .08, (3.42, sy * 1.15, 1.42), D, (0, 90, 0)); k.cyl(.08, .02, (3.47, sy * 1.15, 1.42), G, (0, 90, 0)); k.rod((3.52, sy * 1.0, 1.36), (3.52, sy * 1.3, 1.36), .015, S)
        k.rod((3.6, sy * .7, .85), (3.86, sy * .7, .85), .05, S); k.cyl(.10, .05, (3.86, sy * .7, .85), S, (90, 0, 0))
    k.boxes((.05, 1.5, .03), [(-2.0 - i * .11, 0, 1.63) for i in range(13)], D, bevel=.006)
    k.boxes((.03, .07, .42), [(-3.80, -.85 + i * .13, 1.05) for i in range(14)], D, bevel=.004, rot=(0, -12, 0))
    k.box((.62, .55, .06), (2.35, 0, 1.55), M, rot=(0, 9, 0)); k.boxes((.05, .16, .07), [(2.68, y, 1.55) for y in (-.18, 0, .18)], G, bevel=.01)
    # turret
    T = [(1.75, -.62), (1.95, -.30), (1.95, .30), (1.75, .62), (1.15, 1.52), (-1.55, 1.42), (-2.05, 1.25), (-2.05, -1.25), (-1.55, -1.42), (1.15, -1.52)]
    k.part = 'turret'; k.cyl(1.10, .10, (0, 0, 1.63), D, n=48); k.slab(T, 1.68, 2.36, M, inset=.075, bevel=.035)
    k.box((.55, .62, .52), (1.98, 0, 2.02), M, taper=(.75, .8), bevel=.05); k.rod((2.2, 0, 2.02), (2.62, 0, 2.02), .19, M, r2=.14, n=32)
    k.part = 'gun'; k.rod((2.5, 0, 2.02), (6.35, 0, 2.02), .095, M, r2=.085, n=32); k.rod((4.1, 0, 2.02), (4.75, 0, 2.02), .145, M, n=32, bevel=.02)
    k.rod((6.28, 0, 2.02), (6.42, 0, 2.02), .105, S, n=32); k.rod((6.41, 0, 2.02), (6.435, 0, 2.02), .062, simple('Bore', (.002, .002, .002), .9), n=24)
    for x in (2.95, 3.5, 5.3, 5.9): k.rod((x, 0, 2.02), (x + .05, 0, 2.02), .105, S, n=32)
    k.part = 'turret'
    for sy in (-1, 1):   # smoke launchers, side bins, cheek modules
        for i in range(4):
            for j in range(2): a = (.85 - i * .19, sy * (1.50 - .015 * i), 1.92 + j * .17); k.rod(a, (a[0] + .20, a[1] + sy * .16, a[2] + .10), .055, D, n=14)
        k.box((1.35, .20, .40), (-.85, sy * 1.50, 2.02), M, rot=(0, 0, sy * -2), bevel=.02); k.boxes((.05, .03, .08), [(-.85 + o, sy * 1.61, 2.14) for o in (-.45, 0, .45)], S, bevel=.006)
        k.box((.85, .08, .48), (1.42, sy * 1.10, 2.02), M, rot=(0, 0, sy * 124), bevel=.02)
    z = 2.36
    for a, b in (((-2.0, -1.2), (-2.55, -1.2)), ((-2.0, 1.2), (-2.55, 1.2)), ((-2.55, -1.2), (-2.55, 1.2)), ((-2.0, -.4), (-2.55, -.4)), ((-2.0, .4), (-2.55, .4))):
        for zz in (1.80, 2.0, 2.22): k.rod((*a, zz), (*b, zz), .016, S, n=8)
    for y, r, c in ((-.75, .30, (.12, .105, .07)), (.05, .24, (.08, .085, .05)), (.72, .27, (.14, .115, .075))): k.box((r * 1.5, .62, r * 1.5), (-2.30, y, 2.02), simple(f'Stow{r}', c, .95, noise=.35, nscale=9, bump=.6), bevel=.09, seg=4)
    k.cyl(.42, .12, (-.25, -.62, z + .05), M, n=40, bevel=.02); k.cyl(.33, .07, (-.25, -.62, z + .14), M, n=40, bevel=.02)
    for i in range(8): a = i * math.pi / 4; k.box((.10, .17, .11), (-.25 + .41 * math.cos(a), -.62 + .41 * math.sin(a), z + .12), G, rot=(0, 0, math.degrees(a)), bevel=.015)
    k.cyl(.34, .08, (-.30, .62, z + .04), M, n=36, bevel=.02); k.box((.40, .34, .34), (.72, -.62, z + .15), M, bevel=.03); k.box((.02, .24, .20), (.925, -.62, z + .17), G, bevel=.01)
    k.cyl(.14, .30, (.50, .52, z + .15), M, n=28, bevel=.02); k.cyl(.17, .24, (.50, .52, z + .40), M, n=28, bevel=.03); k.box((.03, .20, .13), (.665, .52, z + .41), G, bevel=.01)
    def mg(x, y, z, l=1.25):
        k.rod((x, y, z - .20), (x, y, z), .035, S); k.box((.55, .10, .14), (x, y, z + .04), D); k.rod((x + .25, y, z + .06), (x + l, y, z + .06), .022, D); k.rod((x + .28, y, z + .06), (x + .65, y, z + .06), .037, D); k.box((.26, .18, .20), (x, y + .18, z), M, bevel=.015)
    mg(.10, -.62, z + .42); mg(.05, .62, z + .26, 1.05); k.box((.05, .60, .30), (.36, .62, z + .30), M, bevel=.01)
    k.rod((-1.75, 1.0, z), (-1.85, 1.02, z + 1.9), .010, D, r2=.004, n=8); k.rod((-1.75, -1.0, z), (-1.86, -1.02, z + 1.6), .010, D, r2=.004, n=8); k.boxes((.09, .09, .10), [(-1.75, s, z + .04) for s in (-1., 1.)], D)
    k.box((.55, .42, .22), (-1.25, 0, z + .10), M, bevel=.02); k.rod((-1.25, 0, z + .2), (-1.25, 0, z + .45), .025, D); k.cyl(.06, .12, (-1.25, 0, z + .5), D)
    return k.join()

def howitzer(p):
    k = Kit('SM_Howitzer'); M = paint('HowitzerPaint', **p); S, D, G = STEEL(), DARK(), glass()
    k.prism([(3.35, .75), (3.1, 1.25), (1.6, 1.85), (-3.05, 1.88), (-3.15, .6), (2.7, .42)], -1.05, 1.05, M, bevel=.03); k.prism([(2.75, 1.10), (1.55, 1.83), (-3.05, 1.86), (-3.05, 1.10)], -1.62, 1.62, M, bevel=.03)
    for sy in (-1, 1):
        k.track(sy * 1.32, .50, [2.05 - i * .72 for i in range(7)], .31, -2.95, 2.75, .74, M, idler=.85, links=84); k.box((5.1, .05, .22), (-.35, sy * 1.62, 1.04), M, bevel=.012)
        k.cyl(.09, .08, (2.95, sy * 1.1, 1.36), D, (0, 60, 0)); k.boxes((.7, .06, .34), [(-1.9 + i * .82, sy * 1.65, 1.42) for i in range(3)], M, bevel=.015)
    k.boxes((.05, 1.0, .03), [(2.05 - i * .1, -.6, 1.70 + i * .035) for i in range(7)], D, bevel=.005, rot=(0, 25, 0)); k.cyl(.30, .06, (1.35, .62, 1.90), M, n=32)
    T = [(1.35, -.95), (1.35, .95), (1.05, 1.52), (-2.65, 1.52), (-2.85, 1.25), (-2.85, -1.25), (-2.65, -1.52), (1.05, -1.52)]
    k.part = 'turret'; k.cyl(1.25, .10, (-.6, 0, 1.92), D, n=48); k.slab(T, 1.96, 3.05, M, inset=.06, bevel=.04); E = R(24); c, s = math.cos(E), math.sin(E); P = lambda d: (1.15 + d * c, 0, 2.42 + d * s)
    k.box((.65, .75, .80), (1.25, 0, 2.48), M, rot=(0, -24, 0), bevel=.06, taper=(.8, .85)); k.rod(P(.2), P(1.2), .23, M, r2=.17, n=32, bevel=.015); k.part = 'gun'; k.rod(P(1.1), P(6.3), .115, M, r2=.10, n=32); k.rod(P(3.0), P(3.6), .165, M, n=32, bevel=.02)
    k.part = 'gun'; k.rod(P(6.25), P(6.95), .165, S, n=28, bevel=.02); k.rod(P(6.94), P(6.965), .085, simple('Bore', (.002, .002, .002), .9), n=24)
    for d in (6.42, 6.62, 6.80): k.rod(P(d), P(d + .055), .17, D, n=28)
    k.part = 'turret'
    for y in (-.22, .22): q, r = P(.4), P(1.9); k.rod((q[0], y, q[2] + .13), (r[0], y, r[2] + .13), .05, S)
    for sy in (-1, 1):
        k.boxes((.85, .16, .55), [(-2.0 + i * .95, sy * 1.55, 2.42) for i in range(3)], M, bevel=.02); k.boxes((.04, .03, .10), [(-2.0 + i * .95, sy * 1.645, 2.58) for i in range(3)], S, bevel=.006)
        for i in range(3): k.rod((1.12, sy * (1.25 + .06 * i), 2.75 + .05 * i), (1.36, sy * (1.35 + .06 * i), 2.85 + .05 * i), .05, D, n=14)
        k.rod((-2.7, sy * 1.2, 3.03), (-2.8, sy * 1.25, 4.6), .010, D, r2=.004, n=8)
    k.cyl(.38, .12, (-.5, -.75, 3.08), M, n=36, bevel=.02); k.box((.30, .28, .28), (.45, -.72, 3.14), M); k.box((.02, .2, .16), (.605, -.72, 3.16), G); k.cyl(.33, .07, (-1.0, .75, 3.07), M, n=36)
    k.rod((-.1, -.75, 3.1), (-.1, -.75, 3.42), .035, S); k.box((.55, .10, .14), (-.1, -.75, 3.46), D); k.rod((.15, -.75, 3.48), (1.15, -.75, 3.48), .024, D); k.box((.05, .62, .36), (.18, -.75, 3.40), M, bevel=.01)
    k.boxes((.4, .55, .35), [(-3.05, y, 2.35) for y in (-.7, 0, .7)], simple('Stow.x', (.12, .105, .07), .95, noise=.35, nscale=9, bump=.6), bevel=.08, seg=4)
    return k.join()

def _lorry(k, M, S, D, G):
    """Six wheeled army lorry chassis and cab, shared by the rocket launcher and the cargo truck."""
    for y in (-.45, .45): k.box((7.0, .14, .26), (-.1, y, .92), D)
    for sy in (-1, 1):
        for x in (2.45, -1.30, -2.55): k.tyre(x, sy * 1.05, .56, .38, M)
        k.prism([(3.2, 1.02), (3.1, 1.25), (1.8, 1.25), (1.72, .95), (1.85, .95), (1.95, 1.15), (2.95, 1.15), (3.05, 1.02)], sy * 1.02 - .2, sy * 1.02 + .2, M, bevel=.015)
        k.boxes((.95, .42, .48), [(.75, sy * .98, .88), (-.25, sy * .98, .88)], M, bevel=.03); k.box((2.7, .5, .06), (-1.95, sy * 1.02, 1.22), M)
    for x in (2.45, -1.30, -2.55): k.rod((x, -.95, .56), (x, .95, .56), .09, S); k.sphere(.2, (x, 0, .56), S)
    k.prism([(3.42, .95), (3.42, 1.55), (3.02, 2.45), (1.42, 2.50), (1.42, .98)], -1.12, 1.12, M, bevel=.05)
    for y in (-.54, .54): k.mesh([(3.40, y - .44, 1.62), (3.40, y + .44, 1.62), (3.09, y + .40, 2.32), (3.09, y - .40, 2.32), (3.36, y - .44, 1.60), (3.36, y + .44, 1.60), (3.05, y + .4, 2.30), (3.05, y - .4, 2.30)], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], G, bevel=.01)
    for sy in (-1, 1):
        k.box((.95, .06, 1.25), (2.12, sy * 1.12, 1.72), M, bevel=.03); k.mesh([(2.95, sy * 1.135, 1.75), (2.75, sy * 1.135, 2.28), (1.78, sy * 1.135, 2.28), (1.78, sy * 1.135, 1.75), (2.95, sy * 1.16, 1.75), (2.75, sy * 1.16, 2.28), (1.78, sy * 1.16, 2.28), (1.78, sy * 1.16, 1.75)], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], G, bevel=.008)
        k.box((.16, .04, .04), (1.85, sy * 1.165, 1.62), S); k.rod((3.2, sy * 1.1, 1.9), (3.35, sy * 1.36, 1.95), .018, D, n=8); k.box((.08, .16, .34), (3.35, sy * 1.40, 1.98), D, bevel=.02)
        k.cyl(.12, .05, (3.45, sy * .82, 1.25), D, (0, 90, 0)); k.cyl(.10, .03, (3.47, sy * .82, 1.25), simple('Lamp', (.8, .78, .7), .1), (0, 90, 0)); k.box((.10, .16, .12), (-3.62, sy * .9, 1.0), simple('TailLamp', (.4, .02, .01), .25))
    k.box((.22, 2.35, .34), (3.52, 0, .90), M, bevel=.03); k.boxes((.03, .9, .035), [(3.435, 0, 1.12 + i * .065) for i in range(6)], D, bevel=.005); k.cyl(.36, .05, (2.1, .35, 2.52), M, n=32)
    k.rod((1.5, -.95, 2.5), (1.4, -.97, 4.0), .010, D, r2=.004, n=8); k.cyl(.30, 1.0, (1.0, .75, 1.72), M, bevel=.03); k.box((.45, 1.0, .9), (1.05, -.4, 1.65), M, bevel=.03)

def launcher(p):
    k = Kit('SM_RocketLauncher'); M = paint('LauncherPaint', **p); S, D, G = STEEL(), DARK(), glass(); _lorry(k, M, S, D, G)
    # launcher pod, raised to fire
    k.cyl(.85, .16, (-2.0, 0, 1.33), S, n=40, bevel=.02); k.box((1.2, 1.5, .5), (-2.35, 0, 1.62), M, bevel=.04); A = 32; c, s = math.cos(R(A)), math.sin(R(A))
    def Q(d, y, h): return (-2.9 + d * c - h * s, y, 1.75 + d * s + h * c)
    k.box((4.0, 2.05, 1.05), Q(1.75, 0, .62), M, rot=(0, -A, 0), bevel=.03); k.boxes((.09, 2.12, 1.12), [Q(d, 0, .62) for d in (.1, 1.15, 2.2, 3.45)], M, rot=(0, -A, 0), bevel=.015)
    B = simple('Bore', (.002, .002, .002), .9)
    for i in range(6):
        for j in range(2): y, h = -.80 + i * .32, .38 + j * .48; k.rod(Q(3.70, y, h), Q(3.80, y, h), .145, S, n=24); k.rod(Q(3.79, y, h), Q(3.808, y, h), .115, simple('RocketNose', (.32, .10, .04), .5), n=20); k.rod(Q(3.80, y, h), Q(3.86, y, h), .07, simple('RocketNose', (.32, .10, .04), .5), r2=.012, n=16)
    for y in (-.55, .55): k.rod((-1.6, y, 1.6), Q(2.1, y, .1), .07, S); k.rod((-1.6, y, 1.6), Q(1.1, y, .1), .10, M)
    return k.join()

def jet(p):
    k = Kit('SM_Fighter'); M = paint('JetPaint', dust_h=0, wear=.35, rough=.5, **p); S, D, G = STEEL(), DARK(), glass()
    k.loft([(7.9, .02, .015, .015, 2), (7.3, .02, .17, .13, 2), (6.5, .04, .36, .27, 2), (5.4, .08, .56, .43, 2.2), (4.3, .10, .72, .54, 2.5), (3.0, .08, .95, .58, 3), (1.5, .04, 1.25, .58, 3.4), (-.5, .02, 1.40, .56, 3.6), (-3.0, .03, 1.38, .50, 3.4), (-4.8, .05, 1.22, .42, 3), (-5.6, .06, 1.08, .34, 2.8)], M, n=40)
    k.mesh([(4.6, .60, .35), (7.0, .27, .05), (4.6, 1.05, .02), (3.2, 1.52, .02), (3.2, .9, .5), (3.2, 1.0, -.3), (4.6, .7, -.25)], [(0, 1, 2), (0, 2, 3, 4), (1, 6, 2), (2, 6, 5, 3), (3, 5, 4), (0, 4, 5, 6), (0, 6, 1)], M, bevel=0); k.mesh([(4.6, -.60, .35), (7.0, -.27, .05), (4.6, -1.05, .02), (3.2, -1.52, .02), (3.2, -.9, .5), (3.2, -1.0, -.3), (4.6, -.7, -.25)], [(0, 1, 2), (0, 2, 3, 4), (1, 6, 2), (2, 6, 5, 3), (3, 5, 4), (0, 4, 5, 6), (0, 6, 1)], M, bevel=0)
    for sy in (-1, 1):
        k.prism([(3.75, -.55), (3.10, .32), (-1.0, .30), (-1.0, -.60)], sy * .86, sy * 1.42, M, bevel=.04); k.mesh([(3.74, sy * .92, -.48), (3.74, sy * 1.36, -.48), (3.17, sy * 1.36, .25), (3.17, sy * .92, .25), (3.4, sy * .92, -.48), (3.4, sy * 1.36, -.48), (2.9, sy * 1.36, .25), (2.9, sy * .92, .25)], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], simple('Bore', (.002, .002, .002), .9), bevel=0)
        for i in range(4): k.cyl(.50 - i * .035, .36, (-5.55 - i * .33, sy * .56, .06), S if i % 2 else D, (0, 90, 0), n=36, bevel=.02)
        k.cyl(.36, .04, (-6.72, sy * .56, .06), simple('Burner', (1., .30, .06), .6, emit=5.), (0, 90, 0), n=32)
        for y in (2.2, 3.4):
            k.box((1.5, .07, .22), (-1.2, sy * y, -.20), M, bevel=.02); x = -.9; k.rod((x + 1.35, sy * y, -.40), (x - 1.45, sy * y, -.40), .085, simple('Missile', (.62, .62, .60), .45, noise=.1), n=20); k.rod((x + 1.34, sy * y, -.40), (x + 1.72, sy * y, -.40), .085, D, r2=.01, n=20)
            for fx in (.75, -1.25):
                for a in range(4): t = R(45 + 90 * a); k.mesh([(x + fx + .16, sy * y + .07 * math.cos(t), -.4 + .07 * math.sin(t)), (x + fx - .14, sy * y + .07 * math.cos(t), -.4 + .07 * math.sin(t)), (x + fx - .14, sy * y + .30 * math.cos(t), -.4 + .30 * math.sin(t)), (x + fx - .04, sy * y + .30 * math.cos(t), -.4 + .30 * math.sin(t))], [(0, 1, 2, 3)], D, bevel=0)
    k.wing(((2.4, -4.1), 1.15, .06), ((-2.4, -3.75), 5.3, .0), .16, .03, M); k.wing(((-4.2, -6.4), 1.05, .05), ((-6.0, -7.0), 3.0, .03), .08, .02, M)
    k.fin([(-2.7, .38), (-5.6, .38), (-6.05, 2.35), (-5.05, 2.35)], .98, .09, M, cant=26)
    k.loft([(5.75, .42, .10, .05, 2), (5.2, .56, .33, .26, 2), (4.5, .66, .43, .42, 2), (3.7, .66, .43, .42, 2), (2.7, .60, .30, .24, 2), (2.0, .56, .12, .08, 2)], G, n=32); k.rod((3.95, -.44, .62), (3.95, 0, 1.09), .022, M, n=8); k.rod((3.95, .44, .62), (3.95, 0, 1.09), .022, M, n=8)
    k.rod((7.85, 0, .02), (8.5, 0, .02), .018, S, r2=.006, n=10)
    for x in (2.0, .3, -1.6, -3.4): k.boxes((.018, 1.9, .012), [(x, 0, .59 if x > -2 else .535)], D, bevel=0)
    return k.join()

def helicopter(p):
    k = Kit('SM_Helicopter'); M = paint('HeliPaint', dust_h=0, wear=.5, **p); S, D, G = STEEL(), DARK(), glass()
    k.loft([(5.0, 1.30, .10, .10, 2.5), (4.75, 1.32, .30, .28, 2.8), (4.0, 1.42, .48, .50, 3.2), (2.6, 1.62, .58, .74, 3.4), (1.0, 1.85, .68, .92, 3.6), (-.8, 1.95, .66, .86, 3.4), (-2.0, 2.10, .48, .58, 3), (-3.6, 2.25, .30, .36, 2.6), (-7.2, 2.45, .17, .22, 2.4)], M, n=36)
    for x0, x1, z0, z1, zb in ((4.25, 2.95, 1.75, 2.38, 1.7), (2.85, 1.35, 2.28, 2.98, 2.2)):
        k.mesh([(x0, -.38, z0), (x0, .38, z0), (x1 + .45, .36, z1), (x1 + .45, -.36, z1), (x1, -.36, z1), (x1, .36, z1), (x1, .60, zb), (x1, -.60, zb), (x0 - .1, .50, zb), (x0 - .1, -.50, zb)], [(0, 1, 2, 3), (3, 2, 5, 4), (1, 8, 6, 5, 2), (0, 3, 4, 7, 9), (4, 5, 6, 7), (0, 9, 8, 1), (9, 7, 6, 8)], G, bevel=.02)
        for y in (-.37, .37): k.rod((x0, y, z0), (x1 + .45, y, z1), .03, M, n=8); k.rod((x1 + .45, y, z1), (x1, y, z1), .03, M, n=8); k.rod((x1 + .45, y, z1), (x1 + .5, y * 1.5, zb), .025, M, n=8)
    for sy in (-1, 1):
        k.loft([(1.3, 2.62, .22, .26, 3), (1.0, 2.62, .33, .36, 3), (-1.0, 2.62, .33, .34, 3), (-1.7, 2.62, .20, .22, 2.6)], M, n=24, loc=(0, sy * .82, 0)); k.cyl(.23, .05, (1.32, sy * .82, 2.62), simple('Bore', (.002, .002, .002), .9), (0, 90, 0)); k.rod((-1.6, sy * .84, 2.62), (-2.0, sy * 1.05, 2.72), .19, D, n=24)
        k.wing(((.75, -.45), .55, 1.72), ((.55, -.35), 2.65, 1.68), .09, .07, M, both=False) if sy > 0 else k.mesh([(a, -b, c) for a, b, c in [(.75, .55, 1.72), (.45, .55, 1.81), (.03, .55, 1.79), (-.45, .55, 1.72), (.03, .55, 1.67), (.45, .55, 1.66), (.55, 2.65, 1.68), (.325, 2.65, 1.75), (.01, 2.65, 1.736), (-.35, 2.65, 1.68), (.01, 2.65, 1.638), (.325, 2.65, 1.631)]], [tuple(range(6)), tuple(range(6, 12))] + [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)], M, bevel=0)
        y = sy * 2.25; k.box((.5, .06, .25), (.1, y, 1.55), M)   # missile rack
        for i in (-1, 1):
            for j in (0, 1): q = (y + i * .14, 1.36 - j * .26); k.rod((-.75, *q), (.85, *q), .085, simple('Hellfire', (.07, .075, .05), .5), n=18); k.sphere(.085, (.85, *q), D, scale=(1.3, 1, 1))
        y = sy * 1.45; k.box((.5, .06, .2), (.1, y, 1.56), M); k.rod((-.85, y, 1.25), (.95, y, 1.25), .22, M, n=28, bevel=.02); k.rod((.94, y, 1.25), (.98, y, 1.25), .20, D, n=28)
        for i in range(7): a = i * math.pi / 3; r = .13 if i < 6 else 0; k.rod((.97, y + r * math.cos(a), 1.25 + r * math.sin(a)), (1.01, y + r * math.cos(a), 1.25 + r * math.sin(a)), .045, simple('Bore', (.002, .002, .002), .9), n=12)
        k.rod((1.75, sy * .55, 1.30), (1.35, sy * 1.08, .52), .06, M); k.rod((1.75, sy * .55, 1.75), (1.35, sy * 1.02, .62), .04, S); k.cyl(.34, .22, (1.35, sy * 1.18, .34), RUBBER(), (90, 0, 0), bevel=.05, seg=3); k.cyl(.17, .24, (1.35, sy * 1.18, .34), S, (90, 0, 0))
    k.cyl(.26, .34, (4.55, 0, .95), M, bevel=.04); k.sphere(.23, (4.75, 0, .92), D); k.cyl(.10, .04, (4.96, 0, .95), G, (0, 90, 0)); k.box((.35, .30, .28), (2.55, 0, .80), D, bevel=.03); k.rod((2.7, 0, .72), (4.0, 0, .60), .04, D, n=14); k.rod((3.9, 0, .61), (4.05, 0, .595), .055, D)
    k.prism([(1.2, 2.7), (.9, 3.12), (-.6, 3.15), (-1.8, 2.55), (-1.8, 2.3), (1.2, 2.3)], -.40, .40, M, bevel=.08, seg=3); k.rod((0, 0, 3.1), (0, 0, 3.72), .10, S, n=20); k.cyl(.26, .20, (0, 0, 3.62), D, bevel=.03); k.sphere(.26, (0, 0, 4.0), M, scale=(1.3, 1.3, .75)); k.rod((0, 0, 3.7), (0, 0, 3.95), .08, S)
    B = simple('Blade', (.028, .03, .03), .55, noise=.3, nscale=6)
    for i in range(4):
        a = R(33 + 90 * i); c, s = math.cos(a), math.sin(a); W = lambda x, y, z: (x * c - y * s, x * s + y * c, z)
        k.rod(W(.2, 0, 3.62), W(.85, 0, 3.62), .055, S); v = [W(x, y, z - .012 * (x - .8) ** 1.6 + dz) for x in (.8, 1.3, 3.5, 6.4, 6.9) for y, z, dz in ((.22, 3.62, .012), (.06, 3.62, .035), (-.30 if x < 6.5 else -.44, 3.62, 0), (.06, 3.62, -.015))]
        k.mesh(v, [tuple(range(4)), tuple(range(16, 20))] + [(j * 4 + n, j * 4 + (n + 1) % 4, j * 4 + 4 + (n + 1) % 4, j * 4 + 4 + n) for j in range(4) for n in range(4)], B, bevel=0)
    k.fin([(-6.6, 2.4), (-7.7, 2.4), (-8.4, 4.1), (-7.75, 4.1)], 0, .16, M, both=False); k.fin([(-6.9, 2.4), (-7.5, 2.4), (-7.5, 1.7), (-7.2, 1.7)], 0, .12, M, both=False); k.wing(((-7.1, -7.9), 0, 2.45), ((-7.3, -7.85), 1.6, 2.45), .05, .03, M)
    k.rod((-7.85, 0, 3.55), (-7.85, .42, 3.55), .06, S)
    for i in range(4): a = R(25 + 90 * i + (15 if i % 2 else 0)); k.box((1.35, .025, .17), (-7.85 + .68 * math.cos(a), .36, 3.55 + .68 * math.sin(a)), B, rot=(0, -math.degrees(a), 0), bevel=.005)
    k.rod((-6.7, 0, 2.3), (-6.95, 0, 1.75), .04, S); k.cyl(.19, .12, (-7.0, 0, 1.68), RUBBER(), (90, 0, 0), bevel=.03)
    return k.join()

def drone(p):
    k = Kit('SM_Drone'); M = paint('DronePaint', dust_h=0, wear=.2, rough=.5, **p); S, D, G = STEEL(), DARK(), glass()
    k.loft([(4.3, .22, .10, .10, 2), (4.05, .26, .36, .34, 2), (3.3, .32, .50, .52, 2.1), (2.3, .26, .46, .46, 2.3), (.5, .10, .42, .36, 2.6), (-2.5, .08, .40, .34, 2.6), (-3.8, .10, .34, .30, 2.3), (-4.2, .10, .22, .20, 2)], M, n=32)
    k.wing(((.75, -.75), .35, .12), ((.20, -.40), 8.6, .30), .12, .035, M); k.fin([(-3.0, .20), (-3.9, .20), (-4.7, 1.75), (-4.15, 1.75)], .28, .07, M, cant=48); k.fin([(-3.1, -.10), (-3.8, -.10), (-4.0, -1.0), (-3.5, -1.0)], 0, .06, M, both=False)
    k.rod((-4.15, 0, .1), (-4.45, 0, .1), .12, S, r2=.05); B = simple('Blade', (.028, .03, .03), .55, noise=.3, nscale=6)
    for a in (20, 140, 260): k.box((.03, .16, 1.25), (-4.34, .62 * -math.sin(R(a)), .1 + .62 * math.cos(R(a))), B, rot=(a, 0, 0), bevel=.006)
    k.cyl(.20, .16, (3.25, 0, -.24), M); k.sphere(.23, (3.25, 0, -.40), D); k.cyl(.09, .04, (3.46, 0, -.42), G, (0, 80, 0)); k.prism([(-1.2, .40), (-2.0, .75), (-3.2, .70), (-3.6, .38)], -.2, .2, M, bevel=.06, seg=3)
    for sy in (-1, 1):
        for y in (1.4, 2.4):
            k.box((.7, .06, .2), (.05, sy * y, .0), M)
            for o in (-.13, .13): k.rod((-.75, sy * y + o, -.17), (.8, sy * y + o, -.17), .085, simple('Hellfire', (.07, .075, .05), .5), n=18); k.sphere(.085, (.8, sy * y + o, -.17), G, scale=(1.3, 1, 1))
    return k.join()

def bomber(p):
    k = Kit('SM_Bomber'); M = paint('BomberPaint', dust_h=0, wear=.25, rough=.5, scale=.6, **p); S, D, G = STEEL(), DARK(), glass()
    k.loft([(11.5, .0, .04, .03, 2), (10.8, .02, .32, .26, 2), (9.4, .08, .75, .62, 2.1), (7.5, .12, 1.05, .88, 2.3), (4.5, .08, 1.3, .95, 2.6), (1.0, .03, 1.55, .95, 3), (-3.5, .03, 1.45, .90, 3), (-7.5, .10, .95, .72, 2.4), (-10.0, .2, .45, .42, 2.1), (-11.0, .25, .12, .12, 2)], M, n=40)
    k.wing(((5.2, -4.6), 1.1, .05), ((1.2, -4.9), 3.4, .02), .45, .30, M); k.wing(((1.2, -2.8), 3.3, .02), ((-4.6, -6.0), 11.2, .0), .28, .04, M); k.wing(((-8.0, -10.4), .1, 1.9), ((-9.9, -10.9), 4.0, 1.9), .12, .03, M); k.fin([(-6.0, .5), (-10.4, .5), (-11.2, 4.6), (-9.6, 4.6)], 0, .22, M, both=False)
    for sy in (-1, 1):
        for y in (1.7, 2.75):
            k.loft([(-.6, -.72, .48, .46, 4), (-2.5, -.72, .52, .50, 3.5), (-5.2, -.62, .50, .48, 2.4)], M, n=28, loc=(0, sy * y, 0)); k.box((.05, .80, .76), (-.58, sy * y, -.72), simple('Bore', (.002, .002, .002), .9), bevel=.05)
            for i in range(3): k.cyl(.46 - i * .04, .4, (-5.35 - i * .36, sy * y, -.62), S if i % 2 else D, (0, 90, 0), n=32, bevel=.02)
            k.cyl(.34, .04, (-6.27, sy * y, -.62), simple('Burner', (1., .30, .06), .6, emit=5.), (0, 90, 0), n=32)
        k.wing(((8.9, 8.2), .6, -.1), ((8.4, 8.0), 1.75, -.35), .05, .02, M, both=False) if sy > 0 else None
        k.mesh([(9.05, sy * .16, .74), (9.05, sy * .58, .60), (8.35, sy * .72, .80), (8.35, sy * .16, 1.0)], [(0, 1, 2, 3)], G, bevel=0, loc=(0, 0, .02)); k.mesh([(8.28, sy * .74, .78), (8.28, sy * .86, .52), (7.75, sy * .92, .58), (7.75, sy * .80, .86)], [(0, 1, 2, 3)], G, bevel=0, loc=(0, sy * .03, .02))
    return k.join()
def nest(p, missile=False):
    """Infantry position behind sandbags: a tripod machine gun, or an anti-tank missile launcher."""
    k = Kit('SM_AtNest' if missile else 'SM_Nest'); S, D, M = STEEL(), DARK(), paint('NestPaint', **p); rnd = random.Random(4); bags = [simple(f'Bag{i}', c, .96, noise=.5, nscale=26, bump=1.) for i, c in enumerate(((.125, .098, .055), (.10, .082, .047), (.088, .080, .046)))]
    for row in range(5):   # horseshoe of filled bags, open at the back
        n = 17 - row; rad = 1.34 - row * .022
        for i in range(n):
            t = R(-118 + (i + (row % 2) * .5) * 236 / n); x, y = rad * math.cos(t) * .92 + .15, rad * math.sin(t)
            if row >= 4 and abs(math.degrees(t)) < 26: continue   # gap to fire through
            o = k.box((.33, .50, .165), (x + rnd.uniform(-.03, .03), y + rnd.uniform(-.03, .03), .075 + row * .122 + rnd.uniform(-.012, .012)), bags[rnd.randrange(3)], rot=(rnd.uniform(-9, 9), rnd.uniform(-9, 9), math.degrees(t) + rnd.uniform(-13, 13)), bevel=.080, seg=5, taper=(.80, .84))
    z = .74; piv = Vector((.28, 0, z - .12))
    for a in (0, 128, -128): k.rod(piv, (piv.x + .62 * math.cos(R(a)), .62 * math.sin(R(a)), .03), .022, D, n=12); k.box((.10, .07, .03), (piv.x + .62 * math.cos(R(a)), .62 * math.sin(R(a)), .02), D, rot=(0, 0, a))
    k.cyl(.045, .12, (piv.x, 0, z - .08), S, n=20)
    if missile:
        T = simple('TubeGreen', (.062, .070, .036), .6, noise=.25, nscale=12, bump=.15); q = z + .10; k.part = 'gun'; k.rod((-.62, 0, q), (.78, 0, q), .078, T, n=36, bevel=.006)
        for x in (-.62, -.30, .34, .74): k.rod((x, 0, q), (x + .045, 0, q), .088, D, n=36, bevel=.006)
        k.rod((.772, 0, q), (.79, 0, q), .070, simple('Bore', (.002, .002, .002), .9), n=32); k.rod((-.632, 0, q), (-.618, 0, q), .070, D, n=32); k.box((.46, .10, .10), (.10, 0, z - .03), D, bevel=.015)
        k.box((.30, .15, .21), (.12, .20, z + .10), T, bevel=.02); k.box((.02, .10, .10), (.275, .20, z + .13), glass(), bevel=.006); k.rod((-.03, .20, z + .10), (-.12, .20, z + .10), .032, D, n=20); k.box((.05, .20, .06), (.10, .10, z + .02), S, bevel=.01); k.rod((-.10, -.10, z - .02), (-.24, -.12, z - .10), .014, D, n=10)
        for i in range(2): k.part = 'body'; k.rod((-.95 + .02 * i, -.05 + i * .20, .09), (.12 + .02 * i, .66 + i * .20, .09), .078, T, n=30, bevel=.006); k.rod((-.97 + .02 * i, -.063 + i * .20, .09), (-.91 + .02 * i, -.023 + i * .20, .09), .088, D, n=30)
    else:
        k.part = 'gun'; k.box((.62, .075, .12), (.18, 0, z), D, bevel=.012); k.box((.30, .085, .035), (.24, 0, z + .072), D, bevel=.008); k.rod((.48, 0, z + .015), (1.18, 0, z + .015), .017, D, n=16); k.rod((.50, 0, z + .015), (.78, 0, z + .015), .030, S, n=16); k.rod((1.16, 0, z + .015), (1.25, 0, z + .015), .025, D, n=16); k.rod((.50, 0, z - .04), (1.0, 0, z - .04), .011, D, n=10)
        k.box((.26, .045, .13), (-.24, 0, z - .02), D, bevel=.02, taper=(1, .9)); k.box((.05, .035, .13), (-.04, 0, z - .11), D, rot=(0, 14, 0), bevel=.01); k.box((.02, .03, .05), (1.10, 0, z + .05), D, bevel=0); k.box((.03, .05, .05), (.30, 0, z + .11), D, bevel=.004)
        for i in range(16): t = i / 15; k.rod((.26, .07 + .20 * t, z + .03 - .30 * t * t), (.26 + .055, .07 + .20 * t, z + .03 - .30 * t * t), .0075, simple('Cartridge', (.55, .33, .10), .3, 1.), n=8)
    k.part = 'body'
    G = simple('CanGreen', (.055, .065, .032), .6, noise=.2)
    for x, y, r in ((.26, .36, 4), (-.35, .62, 30), (-.42, .84, 24), (-.30, -.70, -15)): k.box((.30, .16, .20), (x, y, .10 if x < 0 else .33), G, rot=(0, 0, r), bevel=.012); k.box((.10, .02, .02), (x, y, .215 if x < 0 else .445), S, rot=(0, 0, r), bevel=0)
    k.box((.34, .30, .52), (-.72, -.30, .27), simple('Pack', (.11, .105, .06), .95, noise=.35, nscale=9, bump=.7), rot=(0, -12, 20), bevel=.09, seg=4); k.box((.60, .36, .22), (-.05, -.74, .11), simple('Crate', (.16, .105, .05), .8, noise=.4, nscale=6), rot=(0, 0, 12), bevel=.012)
    return k.join()

def missile(p):
    k = Kit('SM_Missile'); W, D = simple('MissileBody', (.42, .43, .42), .4, noise=.1), DARK(); k.rod((-1.5, 0, 0), (1.1, 0, 0), .09, W, n=28); k.rod((1.1, 0, 0), (1.55, 0, 0), .09, D, r2=.012, n=28); k.rod((.55, 0, 0), (.63, 0, 0), .093, simple('Band', (.45, .30, .02), .5), n=28); k.rod((-1.56, 0, 0), (-1.5, 0, 0), .07, D, n=24)
    for a in range(0, 360, 90): k.box((.30, .34, .014), (-1.30, .22 * math.cos(R(a + 45)), .22 * math.sin(R(a + 45))), W, rot=(a + 45, 0, 0), bevel=.004); k.box((.24, .20, .012), (.35, .15 * math.cos(R(a + 45)), .15 * math.sin(R(a + 45))), W, rot=(a + 45, 0, 0), bevel=.004)
    return k.join()

def bomb(p):
    k = Kit('SM_Bomb'); G = simple('BombBody', (.075, .085, .045), .55, noise=.2); k.loft([(1.1, 0, .02, .02, 2), (.95, 0, .10, .10, 2), (.6, 0, .19, .19, 2), (.1, 0, .22, .22, 2), (-.5, 0, .19, .19, 2), (-1.0, 0, .11, .11, 2)], G); k.rod((.70, 0, 0), (.78, 0, 0), .172, simple('Band', (.45, .30, .02), .5), r2=.150, n=28)
    for a in range(0, 360, 90): k.box((.42, .30, .014), (-.98, .20 * math.cos(R(a + 45)), .20 * math.sin(R(a + 45))), G, rot=(a + 45, 0, 0), bevel=.004)
    return k.join()

def truck(p):
    """Covered cargo truck for supplies and reinforcements."""
    k = Kit('SM_CargoTruck'); M = paint('TruckPaint', **p); S, D, G = STEEL(), DARK(), glass(); _lorry(k, M, S, D, G); C = simple('Canvas', (.088, .090, .052), .95, noise=.35, nscale=5, bump=.7); W = simple('Planks', (.16, .115, .07), .9, noise=.45, nscale=10, bump=.6)
    k.box((4.15, 2.36, .12), (-1.55, 0, 1.36), M, bevel=.015); k.boxes((.10, 2.30, .10), [(x, 0, 1.26) for x in (.2, -.9, -2.0, -3.1)], D, bevel=.01)
    for sy in (-1, 1):
        k.boxes((4.10, .05, .17), [(-1.55, sy * 1.17, 1.52 + i * .19) for i in range(3)], W, bevel=.012); k.boxes((.07, .07, .62), [(.45 - i * 1.0, sy * 1.21, 1.70) for i in range(5)], S, bevel=.01)
        k.boxes((.03, .02, .16), [(.30 - i * .42, sy * 1.225, 1.98) for i in range(10)], D, bevel=.004)
    k.boxes((.05, 2.30, .17), [(-3.62, 0, 1.52 + i * .19) for i in range(3)], W, bevel=.012)
    # canvas over hoops: sagging between them
    n = 33; arc = [(-1.20, 1.95), (-1.20, 2.75), (-1.12, 3.02), (-.90, 3.17), (-.45, 3.25), (0, 3.27), (.45, 3.25), (.90, 3.17), (1.12, 3.02), (1.20, 2.75), (1.20, 1.95)]; v, f = [], []
    for i in range(n):
        x = .50 - i * 4.10 / (n - 1); sag = .055 * abs(math.sin(i * math.pi / 8))
        for j, (y, z) in enumerate(arc): t = 1 - sag * (.5 if j in (0, 10) else 1); v.append((x, y * t + .012 * math.sin(i * 1.7 + j), z - sag * (1.1 if 2 < j < 8 else 0)))
    m = len(arc)
    for i in range(n - 1): f += [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for j in range(m - 1)]
    k.mesh(v, f, C, bevel=0); k.mesh(v[:m], [tuple(range(m))], C, bevel=0); dark = simple('Inside', (.010, .010, .008), .95); q = [(-3.56, y * .97, z - .03) for y, z in arc]; k.mesh(q, [tuple(range(m))], dark, bevel=0)
    for y in (-1.02, 1.02): k.box((.05, .34, 1.0), (-3.61, y, 2.45), C, bevel=.03, seg=3)
    k.boxes((.55, .5, .42), [(-3.35, y, 1.68) for y in (-.6, 0, .6)], simple('Crates', (.12, .10, .05), .9, noise=.4, nscale=9, bump=.5), bevel=.02); return k.join()

def crate(p):
    """Air-dropped pallet hanging under its parachute. The origin is under the pallet."""
    k = Kit('SM_AirDrop'); W = simple('Planks', (.17, .125, .075), .9, noise=.45, nscale=9, bump=.6); O = simple('CrateGreen', (.085, .092, .05), .85, noise=.35, nscale=7, bump=.35); S = STEEL(); T = simple('Strap', (.035, .035, .03), .9); H = simple('Chute', (.135, .140, .085), .92, noise=.18, nscale=4, bump=.2)
    k.boxes((1.5, .16, .04), [(0, -.62 + i * .205, .16) for i in range(7)], W, bevel=.008); k.boxes((.12, 1.4, .12), [(x, 0, .08) for x in (-.62, 0, .62)], W, bevel=.01)
    for x in (-.37, .37): k.box((.70, 1.25, .62), (x, 0, .50), O, bevel=.015); k.box((.70, 1.25, .46), (x, 0, 1.05), O, bevel=.015); k.boxes((.05, 1.28, .05), [(x + o, 0, z) for o in (-.28, .28) for z in (.24, .78, 1.26)], S, bevel=.006)
    k.boxes((1.52, .06, 1.15), [(0, y, .72) for y in (-.3, .3)], T, bevel=.01); k.boxes((.06, 1.32, 1.15), [(0, 0, .725)], T, bevel=.01); top = (0, 0, 2.5); [k.rod((x, y, 1.28), top, .014, T, n=6) for x in (-.7, .7) for y in (-.6, .6)]
    g, r = 24, 8; v, f = [], []   # canopy with scalloped gores
    for i in range(r + 1):
        a = R(100 * i / r); 
        for j in range(g * 2): b = math.pi * j / g; q = 3.3 * math.sin(a) * (1 if j % 2 else .955) + (.12 if i == 0 else 0); v.append((q * math.cos(b), q * math.sin(b), 6.6 + 2.5 * math.cos(a) + (0 if j % 2 or i < r else .10)))
    n = g * 2
    for i in range(r): f += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    f += [tuple(reversed(q)) for q in f]; v2 = v + [(x * .995, y * .995, z - .015) for x, y, z in v]; h = len(f) // 2; f = f[:h] + [tuple(i + len(v) for i in q) for q in f[h:]]; k.mesh(v2, f, H, bevel=0)
    for j in range(0, n, 4): x, y, z = v[r * n + j + 1]; k.rod((x, y, z), top, .010, T, n=5)
    return k.join()

def barrier(p):
    """Four earth-filled wire baskets with a row of sandbags on top."""
    k = Kit('SM_EarthBarrier'); F = simple('Felt', (.27, .225, .155), .97, noise=.35, nscale=6, bump=.8); S = STEEL(); E = simple('Fill', (.13, .10, .065), .98, noise=.5, nscale=9, bump=1.); B = simple('SandbagCloth', (.24, .195, .13), .95, noise=.3, nscale=16, bump=.6); random.seed(5)
    for i in range(4):
        x = -1.65 + i * 1.10; k.box((1.08, 1.05, 1.36), (x, 0, .68), F, bevel=.11, seg=4); k.box((.92, .90, .10), (x, 0, 1.36), E, bevel=.05, seg=3)
        for sy in (-1, 1): [k.rod((x - .54, sy * .545, z), (x + .54, sy * .545, z), .007, S, n=5) for z in [.06 + q * .16 for q in range(9)]]; [k.rod((x + o, sy * .545, .03), (x + o, sy * .545, 1.38), .007, S, n=5) for o in [-.54 + q * .18 for q in range(7)]]
    for sx in (-1, 1): [k.rod((sx * 2.21, y, .03), (sx * 2.21, y, 1.38), .007, S, n=5) for y in [-.5 + q * .2 for q in range(6)]]; [k.rod((sx * 2.21, -.52, z), (sx * 2.21, .52, z), .007, S, n=5) for z in [.06 + q * .16 for q in range(9)]]
    for r, z in ((0, 1.47), (1, 1.63)):
        for i in range(8 - r): k.box((.60, .36, .19), (-1.93 + i * .55 + r * .27, random.uniform(-.05, .05) - .1, z), B, rot=(random.uniform(-4, 4), random.uniform(-4, 4), random.uniform(-9, 9)), bevel=.085, seg=4)
    return k.join()

ALL = dict(tank=tank, howitzer=howitzer, launcher=launcher, jet=jet, helicopter=helicopter, drone=drone, bomber=bomber, nest=nest, atnest=lambda p: nest(p, True), missile=missile, bomb=bomb, truck=truck, crate=crate, barrier=barrier)
