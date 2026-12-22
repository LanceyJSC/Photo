"""What the units fire, at real size (metres, nose along +x, middle at the origin), the torn metal thrown out of a destroyed vehicle, and field telephone poles that give the battlefield a sense of size.
python rounds.py <name ...>   or all"""
import random, sys; import export as X; import kit; from kit import *; from aircraft import Air
WHITE, GREY, GREEN, SAND, DARKG = (.60, .60, .58), (.30, .32, .33), (.085, .105, .055), (.30, .25, .16), (.045, .055, .035)
T4 = ((-.86, .16),)
# name: length, radius, colour, tail and middle fins, nose colour
ROUNDS = dict(Aam=(3.66, .089, WHITE, ((-.86, .22), (.05, .20)), GREY), PL15=(3.99, .102, WHITE, ((-.88, .20), (.0, .18)), GREY), R77=(3.71, .100, GREY, ((-.90, .22), (-.05, .15)), WHITE), Jdam=(3.88, .229, DARKG, ((-.82, .26),), DARKG), Gmlrs=(3.94, .114, GREEN, ((-.93, .20),), SAND), Tos220=(3.30, .110, GREEN, ((-.92, .12),), DARKG), PHL370=(8.0, .185, GREEN, ((-.92, .30), (.80, .16)), WHITE), Pac2=(5.30, .205, WHITE, ((-.88, .32),), WHITE),
    Camm=(3.20, .083, WHITE, ((-.88, .14),), GREY), S400Rnd=(7.50, .260, GREEN, ((-.90, .34),), WHITE), HQ9Rnd=(6.80, .235, GREEN, ((-.90, .30),), WHITE), JavelinRnd=(1.08, .064, DARKG, ((-.80, .10), (.05, .12)), GREY), NlawRnd=(.90, .058, DARKG, ((-.80, .08),), GREEN), KornetRnd=(1.16, .076, GREEN, ((-.60, .10), (.62, .08)), DARKG), HJ12Rnd=(1.02, .068, GREEN, ((-.80, .10), (.05, .11)), GREY), Iskander=(7.30, .46, GREEN, ((-.90, .34),), GREEN))
def round_(n):
    l, r, c, fins, nose = ROUNDS[n]; a = Air(n, c); a.missile(0, 0, 0, l, r, body=a.M, fins=fins, nose=simple('Nose', nose, .45, noise=.1)); X.full(a.k.join(), n, 512)
def tomahawk():
    a = Air('Tomahawk', (.36, .38, .39)); a.body([(2.78, 0, .02, .02, 2), (2.6, 0, .17, .17, 2), (2.2, 0, .26, .26, 2), (-2.2, 0, .26, .26, 2), (-2.75, 0, .17, .17, 2)], None, 28); a.foil([(.35, -.05, .22, .10, .03), (.20, -.10, 1.33, .10, .015)]); a.k.prism([(-.9, -.24), (-1.1, -.44), (-1.9, -.44), (-2.1, -.24)], -.12, .12, a.D, bevel=.02)
    for t in (45, 135, 225, 315): c, d = math.cos(R(t)), math.sin(R(t)); a.k.mesh([(-2.0, .2 * c, .2 * d), (-2.5, .18 * c, .18 * d), (-2.55, .62 * c, .62 * d), (-2.3, .62 * c, .62 * d)], [(0, 1, 2, 3)], a.M, bevel=0)
    X.full(a.k.join(), 'Tomahawk', 512)
def storm():
    a = Air('StormShadow', (.145, .165, .150)); a.body([(2.55, .0, .03, .03, 2), (2.2, .0, .16, .14, 2.6), (1.5, .0, .24, .23, 4), (-1.8, .0, .24, .23, 4), (-2.55, .0, .15, .14, 3)], None, 28); a.foil([(.50, -.35, .2, .20, .03), (-.10, -.55, 1.42, .20, .015)])
    for y in (-.26, .26): a.k.prism([(-1.9, -.1), (-2.2, .42), (-2.5, .42), (-2.5, -.1)], y - .012, y + .012, a.M, bevel=0)
    a.k.box((.9, .30, .16), (-1.2, 0, -.28), a.D, bevel=.03); X.full(a.k.join(), 'StormShadow', 512)
def debris():
    """Six pieces sharing one burnt paint: two torn plates, a road wheel, a hatch, a bent pipe and a lump of machinery."""
    obs = []; m = lambda: paint('Burnt', (.060, .052, .044), [(.030, .028, .026), (.10, .050, .026)], scale=5, rough=.82, wear=.5, chip=(.20, .19, .18), dust_h=0); rnd = random.Random(4)
    def plate(seed, w, h):
        q = random.Random(seed); n = 9; v, f = [], []
        for t in (0, 1):
            for i in range(n):
                for j in range(6):
                    x, y = (i / (n - 1) - .5) * w, (j / 5 - .5) * h; e = (i in (0, n - 1)) + (j in (0, 5)); z = .20 * w * math.sin(2.4 * i / n + seed) + .16 * h * math.sin(j * .7 + seed) ** 3 + q.uniform(-.02, .02); v.append((x + e * q.uniform(-.09, .09), y + e * q.uniform(-.09, .09), z + t * .035))
        N = n * 6; I = lambda t, i, j: t * N + i * 6 + j
        for i in range(n - 1):
            for j in range(5): f += [(I(1, i, j), I(1, i + 1, j), I(1, i + 1, j + 1), I(1, i, j + 1)), (I(0, i, j + 1), I(0, i + 1, j + 1), I(0, i + 1, j), I(0, i, j))]
        for i in range(n - 1): f += [(I(0, i, 0), I(0, i + 1, 0), I(1, i + 1, 0), I(1, i, 0)), (I(1, i, 5), I(1, i + 1, 5), I(0, i + 1, 5), I(0, i, 5))]
        for j in range(5): f += [(I(1, 0, j), I(1, 0, j + 1), I(0, 0, j + 1), I(0, 0, j)), (I(0, n - 1, j), I(0, n - 1, j + 1), I(1, n - 1, j + 1), I(1, n - 1, j))]
        return v, f
    k = Kit('d'); M = m(); parts = []
    for i in range(6):
        k.part = f'p{i}'; o = (i * 4., 0, 0)
        if i < 2: v, f = plate(3 + i * 5, 1.5 - .5 * i, .9 - .2 * i); k.mesh([(x + o[0], y, z) for x, y, z in v], f, M, bevel=0)
        elif i == 2: k.cyl(.33, .12, o, M, (90, 0, 0), n=28, bevel=.02); k.cyl(.36, .06, o, DARK(), (90, 0, 0), n=28, bevel=.02); k.cyl(.10, .18, o, M, (90, 0, 0), n=16, bevel=.02)
        elif i == 3: k.cyl(.36, .06, o, M, (8, 4, 0), n=26, bevel=.02); k.box((.16, .22, .10), (o[0] - .38, 0, .02), M, bevel=.02); k.rod((o[0] + .1, -.1, .05), (o[0] + .1, .1, .05), .02, M)
        elif i == 4: P = [(o[0] - .8 + q * .2, .10 * math.sin(q * .9), .14 * math.sin(q * .55)) for q in range(9)]; [k.rod(a, b, .055, M, n=12) for a, b in zip(P, P[1:])]
        else: k.box((.50, .36, .30), o, M, rot=(12, 20, 5), bevel=.03); [k.cyl(.07, .30, (o[0] + q * .16, .05, .16), M, (q * 20, 10, 0), n=12) for q in (-1, 0, 1)]; k.box((.3, .06, .5), (o[0] + .2, .2, -.1), M, rot=(20, 40, 0), bevel=.01)
    whole = k.join(); X.unwrap(whole); X.bake(whole, 'Debris', 512, samples=4)
    for i in range(5, 0, -1): p = X.split(whole, lambda c, i=i: c.x > i * 4 - 2); p.data.transform(Matrix.Translation((-i * 4., 0, 0))); X.fbx(p, f'SM_Debris_{i}')
    X.fbx(whole, 'SM_Debris_0')
def pole():
    """A 7.5 m telephone pole with a cross-arm, leaning slightly. Origin at the ground."""
    k = Kit('p'); w = simple('PoleWood', (.085, .062, .044), .9, noise=.5, nscale=9, bump=.5); q = simple('Insulator', (.10, .16, .14), .2); k.rod((0, 0, -.6), (.10, .06, 7.5), .15, w, r2=.11, n=14)
    for z, b in ((7.0, 1.1), (6.4, .85)): k.box((.10, b * 2, .12), (.09, .05, z), w, rot=(2, 0, 0), bevel=.01); [(k.rod((.09, .05 + y * b * .85, z + .05), (.09, .05 + y * b * .85, z + .22), .016, STEEL(), n=8), k.rod((.09, .05 + y * b * .85, z + .20), (.09, .05 + y * b * .85, z + .33), .045, q, r2=.03, n=10)) for y in (-1, -.5, .5, 1)]
    k.rod((.02, .03, 5.4), (.09, .05 + .8, 6.95), .022, STEEL(), n=8); k.rod((.02, .03, 5.4), (.09, .05 - .8, 6.95), .022, STEEL(), n=8); X.full(k.join(), 'Pole', 512)
JOBS = {**{n: (lambda n=n: round_(n)) for n in ROUNDS}, 'Tomahawk': tomahawk, 'StormShadow': storm, 'Debris': debris, 'Pole': pole}
if __name__ == '__main__':
    for j in sys.argv[1:] if sys.argv[1:] != ['all'] else JOBS: kit.reset(); JOBS[j]()
