"""Tanks and self-propelled guns from reference photos, real size in metres: Challenger 2, T-14, Type 99A, Type 15, M109A7, AS-90, 2S19 Msta-S and PLZ-05."""
from ifv import *
JUNGLE = dict(base=(.055, .080, .030), camo=[(.190, .115, .045), (.018, .026, .014)], scale=.8, pixel=.16); STEPPE = dict(base=(.250, .200, .110), camo=[(.060, .075, .030), (.120, .080, .042)], scale=.9, pixel=.14); PARADE = dict(base=(.034, .048, .032))
def elevate(s, n0, pivot, deg):
    """Raises everything added since n0 about a cross-wise axis through pivot (x, z)."""
    m = Matrix.Translation((pivot[0], 0, pivot[1])) @ Matrix.Rotation(R(-deg), 4, 'Y') @ Matrix.Translation((-pivot[0], 0, -pivot[1]))
    for o in s.k.obs[n0:]: o.matrix_basis = m @ o.matrix_basis
def lifted(p, pivot, deg): x, z = p[0] - pivot[0], p[2] - pivot[1]; c, d = math.cos(R(deg)), math.sin(R(deg)); return (pivot[0] + x * c - z * d, p[1], pivot[1] + x * d + z * c)
def turned(k, prof, y, z, m, n=48):
    """A barrel section turned about the gun line from (x, radius) points."""
    v = [(x, y + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)) for x, r in prof for i in range(n)]; k.mesh(v, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(prof) - 1) for i in range(n)], m, bevel=0)
def cannon(s, x0, x1, z, r, extractor=.55, brake=None, m=None, y=0., sleeve=5):
    """Main gun: jacketed barrel in clamped sections, a fume extractor, and either a muzzle reference or a brake."""
    k = s.k; m = m or s.M; keep = k.part; k.part = 'gun'; L = x1 - x0; end = x1 - (.88 if brake == 'slots' else .66 if brake == 'double' else .20); P = [(x0, r * 1.78), (x0 + L * .05, r * 1.74), (x0 + L * .115, r * 1.55), (x0 + L * .13, r * 1.36)]; w = lambda x: r * (1.34 - .16 * (x - x0) / L)
    if extractor: q = x0 + L * extractor; P += [(q - .11, w(q)), (q - .09, r * 1.42), (q, r * 1.86), (q + .04, r * 1.92), (q + .50, r * 1.92), (q + .54, r * 1.86), (q + .63, r * 1.42), (q + .65, w(q + .65))]; [turned(k, [(a, r * 1.9), (a, r * 1.99), (a + .022, r * 1.99), (a + .022, r * 1.9)], y, z, m) for a in (q + .035, q + .48)]
    P += [(end, w(end)), (end + .01, r * 1.05)]; turned(k, P, y, z, m); bad = lambda x: extractor and q - .16 < x < q + .70
    for f in (.17 + .74 * i / max(1, sleeve) for i in range(sleeve + 1)):
        x = x0 + L * f
        if x < end - .05 and not bad(x): a = w(x); turned(k, [(x, a), (x, a + .007), (x + .030, a + .007), (x + .030, a)], y, z, m); k.box((.026, .044, .026), (x + .015, y, z - a - .012), s.S, bevel=.004)
    if not brake or brake == 'mrs':
        turned(k, [(x1 - .20, r * 1.26), (x1 - .19, r * 1.40), (x1 - .012, r * 1.40), (x1, r * 1.32), (x1, r * .84), (x1 - .10, r * .80)], y, z, m); k.rod((x1 - .10, y, z), (x1 - .095, y, z), r * .82, s.B, n=32); turned(k, [(x1 - .001, r * 1.12), (x1 + .001, r * 1.10), (x1 + .001, r * .86), (x1 - .02, r * .84)], y, z, s.S)
    if brake == 'mrs': k.box((.12, .070, .045), (x1 - .09, y, z + r * 1.62), s.D, bevel=.010); k.box((.03, .045, .020), (x1 - .135, y, z + r * 1.62 + .030), s.D, bevel=.004)
    if brake == 'double':   # two swept chambers with open sides
        turned(k, [(end, r * 1.2), (end + .02, r * 1.62), (end + .10, r * 1.62), (end + .11, r * 1.25), (x1 - .06, r * 1.25), (x1 - .05, r * 1.66), (x1, r * 1.60), (x1, r * .90), (x1 - .05, r * .84)], y, z, s.D); k.rod((x1 - .06, y, z), (x1 - .055, y, z), r * .86, s.B, n=28)
        for q in (x1 - .34, x1 - .05): k.slab([(q, y - r * 1.6), (q, y + r * 1.6), (q - .05, y + r * 2.7), (q - .11, y + r * 2.95), (q - .13, y + r * 2.85), (q - .055, y + r * 1.4), (q - .055, y - r * 1.4), (q - .13, y - r * 2.85), (q - .11, y - r * 2.95), (q - .05, y - r * 2.7)], z - r * 1.45, z + r * 1.45, s.D, bevel=.010); [k.box((.24, r * 5.2, .020), (q - .12, y, z + e * r * 1.45), s.D, bevel=.008) for e in (-1, 1)]
    if brake == 'slots':
        turned(k, [(end, r * 1.2), (end + .03, r * 1.80), (x1 - .02, r * 1.80), (x1, r * 1.66), (x1, r * .90), (x1 - .05, r * .84)], y, z, s.D); k.rod((x1 - .06, y, z), (x1 - .055, y, z), r * .86, s.B, n=28)
        for i in range(6): [k.box((.050, r * .9, r * 1.35), (x1 - .76 + i * .118, y + e * r * 1.42, z), s.B, bevel=.004) for e in (-1, 1)]; k.box((.018, r * 3.72, r * 1.7), (x1 - .70 + i * .118, y, z), s.D, bevel=.005)
    k.part = keep
EAST = ('T14', 'T90', 'Msta', 'BMP3', 'Type99', 'Type15', 'PLZ05', 'ZBD04', 'Tos')
def mg(s, x, y, z, yaw=0, cal=.018):
    """Roof machine gun on its post, with cradle and ammunition box."""
    q = At(s.k, (x, y, z), yaw); q.cyl(.085, .03, (0, 0, .0), s.M, n=26, bevel=.006); q.cyl(.036, .22, (0, 0, .11), s.S, n=18); q.box((.30, .10, .035), (.02, 0, .225), s.M, bevel=.008); [q.box((.12, .016, .10), (.04, e, .26), s.M, bevel=.006) for e in (-.058, .058)]
    (PT.kord if s.k.name[3:] in EAST else PT.m2)(q, (.10, 0, .30)); PT.ammo_can(q, (.02, -.155, .20), 0, 1.05, s.M); PT.belt(q, [(.02, -.13, .40), (.04, -.09, .425), (.06, -.045, .38)], 9, L=.12)
def rws(s, x, y, z): PT.crows(s.k, (x, y, z), s.M, 0, PT.kord if s.k.name[3:] in EAST else PT.m2)
def sight(s, x, y, z, w=.34, h=.42):
    """Armoured sight head: turning base, chamfered housing, hooded recessed windows, bolted cheeks."""
    q = At(s.k, (x, y, z)); M = s.M; r = w * .60; q.cyl(r * 1.12, .030, (0, 0, .012), M, n=44, bevel=.006); [bolt(q, (r * 1.02 * math.cos(R(a)), r * 1.02 * math.sin(R(a)), .030), (0, 0, 1), .008, .010, M) for a in range(0, 360, 30)]; q.cyl(r * .86, .07, (0, 0, .055), M, n=40, bevel=.008); d = w * .52; c = min(.05, h * .14); t = .08 + h
    q.prism([(-d, .08), (d * .92, .08), (d, .08 + c), (d, t - c * .4), (d * .84, t), (-d * .72, t), (-d, t - c)], -w / 2, w / 2, M, bevel=.010); wy = w * .12; q.box((.014, w * .56, h * .46), (d, -wy, .08 + h * .56), s.B, bevel=0); q.box((.012, w * .50, h * .40), (d + .004, -wy, .08 + h * .56), s.G, bevel=.003); q.rod((d - .01, w * .31, .08 + h * .62), (d + .016, w * .31, .08 + h * .62), w * .105, s.S, n=24); q.rod((d + .014, w * .31, .08 + h * .62), (d + .019, w * .31, .08 + h * .62), w * .085, s.G, n=24)
    q.box((.09, w * .96, .012), (d + .04, 0, t - c * .5), M, bevel=.004); [q.box((.09, .010, h * .56), (d + .04, e * w * .47, .08 + h * .60), M, bevel=.004) for e in (-1, 1)]
    for e in (-1, 1): q.box((d * 1.3, .012, h * .56), (-d * .06, e * w * .505, .08 + h * .50), M, bevel=.005); [bolt(q, (-d * .06 + a * d * .55, e * (w * .505 + .008), .08 + h * (.50 + b * .23)), (0, e, 0), .008, .008, M) for a in (-1, 1) for b in (-1, 1)]
    PT.lift_eye(q, (-d * .3, 0, t), 0, M, .55)
def basket(s, x0, x1, w, z, h):
    """Rack round the back of a turret, loaded the way crews load them."""
    k = s.k; PT.rack(k, [(x1, -w), (x0, -w), (x0, w), (x1, w)], z, z + h, 5, .30, .012, abs(x1 - x0) * .9, ((x0 + x1) / 2, 0)); d = abs(x1 - x0); cx = (x0 + x1) / 2; k.box((d, 2 * w, .008), (cx, 0, z - .004), s.S, bevel=0); rnd = random.Random(int(abs(x0) * 100 + w * 1000)); y = -w + .06; i = rnd.randrange(4)
    while y < w - .18:
        q = rnd.random(); i += 1; room = w - .05 - y
        if q < .46 or room < .5: u = min(room, rnd.uniform(.32, .46)); PT.pack(k, (cx, y + u / 2, z), (d * .88, u, h * rnd.uniform(.80, 1.08)), i, rnd.uniform(-5, 5))
        elif q < .62: u = .19; PT.jerrycan(k, (cx, y + .095, z), rnd.uniform(-4, 4))
        else: u = min(room, rnd.uniform(.60, .95)); [PT.bedroll(k, (cx + e, y, z + f), (cx + e, y + u, z + f + rnd.uniform(-.015, .015)), .112, i + g) for g, (e, f) in enumerate(((-d * .20, .115), (d * .22, .115), (0, .30)))]
        y += u + rnd.uniform(.015, .04)
def slats(s, sy, x0, x1, y, z0, z1, n=9, m=None): k = s.k; [k.box((x1 - x0, .016, .022), ((x0 + x1) / 2, sy * y, z0 + (z1 - z0) * i / (n - 1)), m or s.M, bevel=0) for i in range(n)]; [k.box((.035, .05, z1 - z0 + .04), (x, sy * (y - .03), (z0 + z1) / 2), m or s.M, bevel=0) for x in (x0, (x0 + x1) / 2, x1)]
def drums(s, x, z, r=.29, l=.95): [s.k.rod((x, e * (l / 2 + .06) - l / 2, z), (x, e * (l / 2 + .06) + l / 2, z), r, s.M, n=32, bevel=.03) or s.k.rod((x, e * (l / 2 + .06) + o - .02, z), (x, e * (l / 2 + .06) + o + .02, z), r * 1.03, s.D, n=32) for e in (-1, 1) for o in (-.25, .25)]
def skirt(s, sy, x0, x1, z0, z1, y, n, th, hull):
    """Side skirt whose top follows the hull down towards the nose. hull = (x, z) of the nose end and of the deck end of the slope."""
    (xf, zf), (xb, zb) = hull; top = lambda x: min(z1, zf + (zb - zf) * (xf - x) / (xf - xb)); q = xf - (z1 - zf) / (zb - zf) * (xf - xb); q = max(x0, min(x1, q)); n1 = max(1, round(n * (q - x0) / (x1 - x0)))
    s.side(sy, x0, q, z0, z1, y, y, n1, 1, th); m = max(1, n - n1)
    for i in range(m):
        if x1 - q < .05: break
        a, b = q + (x1 - q) * i / m, q + (x1 - q) * (i + 1) / m; c = [(a, sy * y, z0), (b, sy * y, z0), (b, sy * y, top(b)), (a, sy * y, top(a))]; s.tiles(c if sy < 0 else [c[1], c[0], c[3], c[2]], 1, 1, th)
def louvres(s, x0, x1, w, z, n=8): s.grille((x0 + x1) / 2, 0, z, x1 - x0, 2 * w, n)

def block(s, loops, tail=True, bevel=.010):
    """A turret from horizontal loops, lowest first. Each loop lists (x, y, z) from the nose back along one side; the other side mirrors it."""
    n = len(loops[0]); v = [p for L in loops for p in L]; o = len(v); r = len(loops); f = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(r - 1) for i in range(n - 1)]; f += [tuple(o + i for i in q) for q in f]; v += [(x, -y, z) for x, y, z in v]
    for j in range(r - 1): a, b = j * n, (j + 1) * n; f += [(a, b, o + b, o + a), (a + n - 1, b + n - 1, o + b + n - 1, o + a + n - 1)]
    for a in (0, (r - 1) * n): f += [(a + i, a + i + 1, o + a + i + 1, o + a + i) for i in range(n - 1)]
    s.k.mesh(v, f, s.M, bevel=bevel); L = loops[-1]; m = loops[-2]
    for sy in (-1, 1):
        q = lambda p: (p[0], sy * p[1], p[2]); weld(s.k, [q(p) for p in L], s.M, .010, 2)
        for a, b in list(zip(m, L))[1:-1]: weld(s.k, [q(a), q(b)], s.M, .010, 5)
def face(s, sy, a, b, c, d, mode='panel', **k):
    """A plate or tiles on one side of a turret: a, b along the foot (front to back), c, d the top above b and a."""
    q = [(p[0], sy * p[1], p[2]) for p in (a, b, c, d)]; ctr = (0, 0, sum(p[2] for p in (a, b, c, d)) / 4)
    if mode == 'panel': return PT.panel(s.k, q, s.M, away=ctr, **k)
    A, B, C, D = map(Vector, q); q = q if (B - A).cross(D - A).dot((A + B + C + D) / 4 - Vector(ctr)) > 0 else [q[1], q[0], q[3], q[2]]; s.tiles(q, **k)
def cheek(s, sy, bot, rid, top, cols, th=.03, rows=(1, 1)):
    """Arrowhead armour: tiles running to a ridge that stands further out than the turret behind."""
    k = s.k; m = lambda p: (p[0], sy * p[1], p[2]); n = len(rid); v = [m(p) for L in (bot, rid, top) for p in L]; k.mesh(v, [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in (0, 1) for i in range(n - 1)] + [(0, n, 2 * n), (n - 1, 2 * n - 1, 3 * n - 1)], s.M, bevel=0)
    for i in range(n - 1): face(s, sy, bot[i], bot[i + 1], rid[i + 1], rid[i], 'tiles', nu=cols[i], nv=rows[0], th=th); face(s, sy, rid[i], rid[i + 1], top[i + 1], top[i], 'tiles', nu=cols[i], nv=rows[1], th=th)
def scallops(s, y, x0, x1, n, z0, z1, drop, m=None, th=.022):
    """Skirt whose lower edge waves between the wheels."""
    k = s.k; w = (x1 - x0) / n
    for sy in (-1, 1):
        for i in range(n): a = x0 + i * w; k.prism([(a + .004, z1), (a + w - .004, z1), (a + w - .004, z0)] + [(a + w * (.5 + .5 * math.cos(math.pi * t / 6)), z0 - drop * math.sin(math.pi * t / 6)) for t in range(1, 6)] + [(a + .004, z0)], *sorted((sy * y, sy * (y + th))), m or s.M, bevel=.004); [bolt(k, (a + w * f, sy * (y + th), z1 - .05), (0, sy, 0), .013, .012, s.M) for f in (.15, .5, .85)]; k.rod((a + w * .3, sy * (y + th + .012), z1 - .015), (a + w * .7, sy * (y + th + .012), z1 - .015), .012, s.M, n=8)
def bellows(s, x0, x1, y, z, r0, r1, n=14):
    """The ribbed rubber sleeve that keeps dirt out of a recoiling gun."""
    P = [(x0, r0 * .9)]; [P.extend([(x0 + (x1 - x0) * (i + .15) / n, (r0 + (r1 - r0) * i / n) * .90), (x0 + (x1 - x0) * (i + .5) / n, r0 + (r1 - r0) * i / n), (x0 + (x1 - x0) * (i + .85) / n, (r0 + (r1 - r0) * i / n) * .90)]) for i in range(n)]; turned(s.k, P, y, z, simple('Gaiter', (.028, .027, .026), .85, noise=.3, bump=.3), 40)
def rearlamps(s, x, y, z): [s.k.box((.05, .20, .11), (x, sy * y, z), s.M, bevel=.012) or [s.k.rod((x - .02, sy * y + o, z), (x - .034, sy * y + o, z), .036, s.RED, n=20) for o in (-.05, .05)] for sy in (-1, 1)]
def links(s, at, n, w, yaw=0, tilt=0, gap=.155):
    """Spare track shoes hung in a row as extra armour."""
    q = At(s.k, at, yaw, tilt); t = simple('TrackSteel', (.075, .064, .050), .82, .15, noise=.5, nscale=9, bump=.3); [q.box((.034, w, gap * .86), (.017, 0, i * gap), t, bevel=.010) or [q.box((.030, w * .38, gap * .62), (.045, e * w * .23, i * gap), t, bevel=.014) for e in (-1, 1)] for i in range(n)]
def spg(s, piv, z, deg, x1, r, extra=None, **k):
    n0 = len(s.k.obs); cannon(s, piv + .55, x1, z, r, **k)
    if extra: keep = s.k.part; s.k.part = 'gun'; extra(); s.k.part = keep
    elevate(s, n0, (piv, z), deg)

def challenger():
    s = Build('Challenger', dict(base=(.365, .285, .170)), streaks=.7); k = s.k; D = Vector
    s.shell([(3.92, [(1.02, .80), (1.06, .90), (1.06, 1.00), (1.02, 1.05)]), (3.40, [(1.05, .50), (1.08, .92), (1.08, 1.12), (1.06, 1.24)]), (2.15, [(1.05, .46), (1.12, .98), (1.70, 1.14), (1.66, 1.46)]), (-3.25, [(1.05, .46), (1.12, .98), (1.70, 1.14), (1.66, 1.50)]), (-3.72, [(1.02, .66), (1.10, 1.0), (1.66, 1.16), (1.60, 1.46)])])
    s.run(1.43, .62, [2.62 - i * 1.02 for i in range(6)], .39, -3.28, 3.38, .80, 84, front=False)
    # nose: a stepped pack of armour blocks with a toothed lower edge, lamps standing behind it
    s.tiles([(4.02, -.98, .72), (4.02, .98, .72), (3.55, .98, 1.27), (3.55, -.98, 1.27)], 7, 1, .10); s.tiles([(3.52, -1.0, 1.25), (3.52, 1.0, 1.25), (2.62, 1.0, 1.42), (2.62, -1.0, 1.42)], 6, 2, .035); k.box((.10, 2.06, .05), (3.56, 0, 1.335), s.D, rot=(0, 18, 0), bevel=.008); [k.box((.06, .055, .07), (3.60, -.98 + i * .115, 1.36), s.M, bevel=.010) for i in range(18)]
    s.hatch(2.10, 0, 1.47, .34, 3, -38, 38); s.cable([(3.3, -.95, 1.30), (2.75, -1.05, 1.42), (2.0, -1.25, 1.47), (1.2, -1.35, 1.48)], .020); louvres(s, -3.15, -1.75, 1.25, 1.51, 10); rearlamps(s, -3.76, 1.40, 1.32)
    for sy in (-1, 1):
        # angular boxes over the idlers
        a, b = sorted((sy * 1.10, sy * 1.92)); k.prism([(4.05, .86), (4.05, 1.12), (3.55, 1.38), (2.62, 1.45), (2.62, 1.28), (3.45, 1.20), (3.90, 1.04), (3.90, .86)], a, b, s.M, bevel=.010); k.prism([(4.02, .88), (4.03, .62), (3.99, .62), (3.98, .88)], a + .02, b - .02, s.RB, bevel=.004); k.prism([(3.90, .88), (4.03, .88), (4.03, 1.11), (3.55, 1.36), (2.70, 1.43), (2.70, .98), (3.30, .98)], *sorted((sy * 1.90, sy * 1.93)), s.M, bevel=.004); [bolt(k, (x, sy * 1.935, z), (0, sy, 0), .013, .012, s.M) for x, z in ((3.95, .95), (3.95, 1.08), (3.5, 1.30), (3.0, 1.35), (2.8, 1.05), (3.3, 1.05))]
        # deep ribbed side packs with a fabric apron beneath
        x0, x1 = -2.45, 2.60; k.box((x1 - x0, .20, .74), ((x0 + x1) / 2, sy * 1.88, 1.07), s.M, bevel=.012); n = 13
        for i in range(n + 1): x = x0 + (x1 - x0) * i / n; k.box((.035, .040, .78), (x, sy * 1.99, 1.07), s.M, bevel=.006); [bolt(k, (x, sy * 2.012, z), (0, sy, 0), .010, .010, s.M) for z in (.76, 1.38)]
        for i in range(n): x = x0 + (x1 - x0) * (i + .5) / n; [handle(k, (x - .05, sy * 1.98, z), (x + .05, sy * 1.98, z), .03, (0, sy, 0), .006, s.M) for z in ((1.36,) if i % 2 else ())]; k.box((.30, .012, .030), (x, sy * 1.985, .74), s.M, bevel=.003)
        PT.tube(k, bend([(x0, sy * 1.90, 1.475), (.2, sy * 1.90, 1.475), (.5, sy * 1.84, 1.50), (x1, sy * 1.84, 1.475)], .1), .022, s.D); c = simple('Apron', (.235, .185, .115), .95, noise=.25, nscale=40, bump=.4); v, f = [], []; m = 60
        for i in range(m + 1): x = x0 + (x1 - x0) * i / m; [v.append((x, sy * (1.965 + .022 * math.sin(i * 1.7 + j) * j), .74 - j * .075 - (.02 * math.sin(i * .9) if j == 2 else 0))) for j in range(3)]
        for i in range(m): f += [(i * 3 + j, i * 3 + 3 + j, i * 3 + 4 + j, i * 3 + 1 + j) for j in (0, 1)]
        k.mesh(v, f, c, bevel=0); s.side(sy, -3.62, -2.52, .82, 1.42, 1.78, 1.78, 2, 1, .04); s.lamp(3.38, sy * .74, 1.44, .095); PT.tow_hook(k, (3.98, sy * .60, .62), 0, s.M); [s.box((.62, .34, .24), (x, sy * 1.50, 1.62)) for x in (-1.25, -2.0)]; s.tools(sy, -3.0, 1.70, 1.56)
    [PT.jerrycan(k, (-3.86, y, 1.08), 90, s.M) for y in (-1.3, -1.1, 1.1, 1.3)]; drums(s, -4.0, 1.34, .27, 1.0); k.box((.06, 1.5, .6), (-3.76, 0, 1.0), s.M, bevel=.02)
    k.part = 'turret'; k.cyl(1.22, .14, (0, 0, 1.54), s.D, n=64)
    low = [(1.92, .42, 1.66), (1.00, 1.34, 1.60), (-.60, 1.56, 1.60), (-2.30, 1.40, 1.68)]; mid = [(2.06, .46, 1.76), (1.08, 1.50, 1.70), (-.62, 1.72, 1.72), (-2.36, 1.55, 1.80)]; top = [(1.38, .42, 2.24), (.55, .98, 2.38), (-.70, 1.14, 2.46), (-2.30, 1.10, 2.40)]; block(s, [low, mid, top])
    for sy in (-1, 1):
        face(s, sy, mid[0], mid[1], top[1], top[0], bolts=.30, inset=.05, th=.018); face(s, sy, mid[1], mid[2], top[2], top[1], bolts=.42, inset=.04, th=.018); PT.smoke(k, (1.30, sy * 1.33, 1.95), sy * 38, s.M, 5, 1, .046, 28, 13, .11); PT.panel(k, [(-1.55, sy * 1.66, 1.86), (-2.10, sy * 1.60, 1.88), (-2.08, sy * 1.36, 2.20), (-1.55, sy * 1.40, 2.20)], s.D, .02, .02, away=(-1.8, 0, 2)); s.aerial(-1.9, sy * .85, 2.41, 2.9); [PT.lift_eye(k, (x, sy * y, z), 0, s.M) for x, y, z in ((.6, .85, 2.38), (-2.1, 1.0, 2.41))]
    # the box over the gun that holds the thermal sight, and the panoramic sight behind it
    k.box((.62, .60, .56), (1.62, -.05, 2.46), s.M, bevel=.018); PT.panel(k, [(1.32, .251, 2.20), (1.92, .251, 2.20), (1.92, .251, 2.72), (1.32, .251, 2.72)], s.M, .04, .012, .16, away=(1.6, 0, 2.4)); k.box((.02, .40, .34), (1.935, -.05, 2.50), s.B, bevel=0); k.box((.014, .30, .24), (1.940, -.05, 2.50), s.G, bevel=.004); k.box((.12, .56, .014), (1.98, -.05, 2.715), s.M, bevel=.004); k.box((.52, .80, .42), (1.80, 0, 1.96), s.M, bevel=.05, seg=4)
    s.hatch(-.22, -.50, 2.43, .34, 8, -170, 145); s.hatch(-.35, .52, 2.44, .31, 2, -40, 40); mg(s, .12, .66, 2.42, 8); sight(s, .48, -.52, 2.35, .36, .42); basket(s, -2.98, -2.36, 1.28, 1.82, .46); PT.pack(k, (-1.3, .3, 2.46), (.6, .5, .26), 0, 12); PT.bedroll(k, (-1.75, -.65, 2.53), (-1.75, .45, 2.53), .12, 1); bellows(s, 2.05, 2.50, 0, 1.94, .175, .165, 6)
    cannon(s, 2.10, 7.42, 1.94, .078, .46, 'mrs', sleeve=8); k.part = 'body'; W = s.D
    k.part = 'turret'; t = k.text('< 92', .34, (-1.02, -1.52, 2.02), W, depth=.001); t.rotation_euler = (R(58), 0, R(-1)); t = k.text('92 >', .34, (-1.02, 1.52, 2.02), W, depth=.001); t.rotation_euler = (R(58), 0, R(181)); k.part = 'body'; return k.join()
def t14():
    s = Build('T14', PARADE, dust_h=.6, wear=.6); k = s.k
    s.shell([(4.34, [(1.02, .74), (1.12, .90), (1.84, .96), (1.80, 1.02)]), (3.70, [(1.05, .52), (1.12, .92), (1.93, 1.02), (1.76, 1.22)]), (2.2, [(1.05, .50), (1.14, 1.0), (1.93, 1.16), (1.64, 1.56)]), (-3.6, [(1.05, .50), (1.14, 1.0), (1.90, 1.16), (1.66, 1.62)]), (-4.12, [(1.02, .74), (1.12, 1.02), (1.84, 1.16), (1.58, 1.56)])])
    s.run(1.44, .58, [3.02 - i * .96 for i in range(7)], .36, -3.62, 3.74, .76, 94, front=False); s.front(4.30, 1.03, 2.90, 1.40, 1.70, 1.62, 1, 1, .02); s.front(2.86, 1.41, 2.26, 1.56, 1.60, 1.55, 3, 1, .02); [s.hatch(1.72, y, 1.59, .31, 3, -45, 45) for y in (-.62, .62)]; louvres(s, -3.5, -2.2, 1.25, 1.63, 9); rearlamps(s, -4.16, 1.52, 1.36)
    red, wht = simple('Ribbon', (.42, .055, .020), .7), simple('RibbonDark', (.02, .02, .02), .7)
    for sy in (-1, 1):
        y = 1.95; k.prism([(4.18, .98), (3.65, 1.04), (-1.60, 1.15), (-1.60, .66), (3.10, .66)], *sorted((sy * 1.90, sy * y)), s.M, bevel=.006); xs = [3.10, 2.05, 1.10, .15, -.80, -1.60]; [k.box((.010, .012, .46), (x, sy * y, .90), s.D, bevel=0) for x in xs[1:-1]]; [bolt(k, (x + o, sy * y, z), (0, sy, 0), .016, .012, s.M) for x in xs[1:] for o in (.10,) for z in (.74, 1.04)]
        for a, b in zip(xs, xs[1:]): PT.panel(k, [(a, sy * 1.925, 1.17), (b, sy * 1.925, 1.17), (b, sy * 1.69, 1.53), (a, sy * 1.69, 1.53)], s.M, .015, .035, .45, away=(a, 0, 1.2))
        for j in range(5): k.box((1.55, .004, .042), (1.15, sy * (1.905 - j * .034), 1.24 + j * .050), wht if j % 2 else red, rot=(sy * -34, 0, 0), bevel=0)
        slats(s, sy, -4.05, -1.68, 2.00, .74, 1.56, 13); k.prism([(4.30, .92), (4.30, .66), (4.27, .66), (4.26, .92)], *sorted((sy * 1.14, sy * 1.80)), s.RB, bevel=.004); k.box((.16, .34, .13), (3.86, sy * 1.66, 1.20), s.D, rot=(0, 10, 0), bevel=.02); [k.rod((3.92, sy * 1.66 + o, 1.20), (3.952, sy * 1.66 + o, 1.195), .046, PT.LENS(), n=22) for o in (-.09, .03)]; k.rod((-3.9, sy * 1.80, 1.44), (-4.2, sy * 1.80, 1.44), .10, s.D, n=24); PT.tow_hook(k, (4.24, sy * .62, .78), 0, s.M); [s.box((.9, .28, .18), (x, sy * 1.48, 1.70)) for x in (-1.2, -2.2)]
    k.part = 'turret'; k.cyl(1.12, .16, (0, 0, 1.66), s.D, n=60)
    low = [(1.40, .40, 1.86), (.72, .92, 1.76), (-.80, 1.06, 1.76), (-1.60, 1.02, 1.86), (-2.55, .90, 1.96)]; mid = [(1.72, .48, 2.00), (.82, 1.28, 2.02), (-.70, 1.46, 2.06), (-1.70, 1.42, 2.16), (-2.62, 1.18, 2.18)]; top = [(1.00, .40, 2.42), (.36, .70, 2.62), (-.80, .86, 2.70), (-1.75, .92, 2.68), (-2.50, .80, 2.60)]; block(s, [low, mid, top])
    for sy in (-1, 1):
        face(s, sy, mid[0], mid[1], top[1], top[0], bolts=.4, inset=.05, th=.02); face(s, sy, mid[1], mid[2], top[2], top[1], bolts=.5, inset=.06, th=.02); face(s, sy, mid[2], mid[3], top[3], top[2], bolts=.4, inset=.05, th=.02); q = At(k, (.42, sy * 1.12, 2.34), sy * 72); q.box((.10, .34, .24), (0, 0, 0), s.M, bevel=.012); q.box((.012, .28, .18), (.052, 0, 0), simple('Radar', (.10, .11, .10), .6), bevel=.004)
        for i in range(5): a = Vector((.70 - i * .26, sy * 1.00, 1.80)); d = Vector((.34, sy * .30, .06)); k.rod(a, a + d, .078, s.D, n=26); k.rod(a + d * .98, a + d * 1.02, .066, s.B, n=24); k.rod(a + d * .8, a + d * .9, .084, s.M, n=26)
        s.aerial(-2.2, sy * .62, 2.60, 2.1); PT.smoke(k, (-1.35, sy * .55, 2.80), sy * 90, s.M, 4, 1, .038, 70, 4, .10); face(s, sy, mid[3], mid[4], top[4], top[3], bolts=.3, inset=.08, th=.05)
    sight(s, .18, .30, 2.62, .36, .40); q = At(k, (-1.0, -.38, 2.70)); q.cyl(.30, .10, (0, 0, .05), s.M, n=44, bevel=.012); q.prism([(-.42, .10), (.34, .10), (.42, .22), (.42, .70), (.30, .78), (-.42, .78)], -.34, .12, s.M, bevel=.014); q.box((.014, .22, .18), (.424, -.12, .54), s.G, bevel=.004); q.box((.16, .44, .014), (.48, -.11, .765), s.M, bevel=.004); PT.kord(q, (.30, .26, .46)); q.box((.44, .20, .30), (-.04, .30, .30), s.M, bevel=.014); k.rod((-.35, .55, 2.68), (-.35, .55, 3.10), .028, s.M, n=16); k.cyl(.06, .14, (-.35, .55, 3.14), s.D, n=24, bevel=.012)
    basket(s, -3.05, -2.60, .86, 2.05, .42); k.box((.46, .58, .46), (1.52, 0, 2.10), s.M, bevel=.05, seg=4); cannon(s, 1.72, 7.35, 2.10, .078, None, 'mrs', sleeve=6); k.part = 'body'; return k.join()
def type99():
    s = Build('Type99', JUNGLE); k = s.k
    s.shell([(3.72, [(1.0, .80), (1.06, .90), (1.06, .98), (1.0, 1.02)]), (3.3, [(1.02, .54), (1.08, .94), (1.08, 1.08), (1.06, 1.16)]), (1.85, [(1.02, .46), (1.10, .98), (1.70, 1.12), (1.64, 1.42)]), (-3.2, [(1.02, .46), (1.10, .98), (1.70, 1.12), (1.64, 1.48)]), (-3.75, [(1.0, .70), (1.08, 1.0), (1.66, 1.14), (1.58, 1.42)])])
    s.run(1.40, .60, [2.52 - i * 1.0 for i in range(6)], .37, -3.22, 3.24, .78, 82, front=False)
    s.tiles([(3.82, -.86, .92), (3.82, .86, .92), (3.34, .86, 1.20), (3.34, -.86, 1.20)], 6, 1, .07); s.tiles([(3.26, -1.0, 1.17), (3.26, 1.0, 1.17), (2.42, 1.0, 1.36), (2.42, -1.0, 1.36)], 7, 2, .050); s.hatch(1.72, .0, 1.43, .30, 3, -40, 40); louvres(s, -3.35, -1.95, 1.25, 1.49, 10); rearlamps(s, -3.80, 1.42, 1.28); s.cable([(2.9, -1.25, 1.44), (2.0, -1.42, 1.46), (.9, -1.45, 1.46)], .018)
    s.fender(1.06, 1.78, 3.24, .78, .52, 1.90, 1.40, 0, .10)
    for sy in (-1, 1):
        for j in range(3): y = 1.24 + j * .19; PT.tube(k, [(3.24 + .532 * math.cos(R(a)), sy * y, .78 + .532 * math.sin(R(a))) for a in range(88, 6, -8)], .013, s.M, 6)   # pressed ribs on the round wings
        k.box((.20, .26, .21), (3.12, sy * .92, 1.28), s.M, bevel=.016); k.box((.014, .20, .15), (3.225, sy * .92, 1.28), PT.LENS(), bevel=.02); [k.box((.012, .006, .15), (3.235, sy * .92 + o, 1.28), s.D, bevel=0) for o in (-.05, .05)]; k.rod((3.30, sy * 1.30, 1.34), (3.30, sy * 1.30, 1.37), .035, simple('MarkGreen', (.02, .35, .14), .25), n=18); k.rod((3.30, sy * 1.42, 1.34), (3.30, sy * 1.42, 1.37), .035, simple('MarkAmber', (.55, .26, .02), .25), n=18)
        skirt(s, sy, -3.3, 2.75, .70, 1.38, 1.76, 8, .035, ((3.3, 1.30), (1.85, 1.42))); s.side(sy, .1, 2.7, .84, 1.32, 1.80, 1.80, 5, 1, .05); PT.tow_hook(k, (3.70, sy * .66, .70), 0, s.M); [s.box((.85, .30, .20), (x, sy * 1.52, 1.56)) for x in (-.3, -1.25)]; s.tools(sy, -2.5, 1.80, 1.30)
    k.part = 'turret'; k.cyl(1.15, .14, (0, 0, 1.51), s.D, n=60); low = [(1.10, .50, 1.62), (.60, 1.18, 1.60), (-1.3, 1.24, 1.60), (-2.25, 1.14, 1.70)]; mid = [(1.20, .54, 1.72), (.66, 1.32, 1.70), (-1.35, 1.38, 1.72), (-2.30, 1.28, 1.80)]; top = [(1.00, .50, 2.22), (.50, 1.04, 2.30), (-1.35, 1.14, 2.34), (-2.28, 1.08, 2.28)]; block(s, [low, mid, top]); star = simple('Star', (.50, .02, .012), .6); gold = simple('StarEdge', (.62, .42, .05), .6)
    for sy in (-1, 1):
        cheek(s, sy, [(1.98, .46, 1.68), (1.16, 1.24, 1.64), (.42, 1.44, 1.64)], [(2.34, .48, 1.86), (1.28, 1.46, 1.84), (.40, 1.62, 1.84)], [(1.56, .46, 2.22), (.80, 1.08, 2.32), (.36, 1.16, 2.32)], (3, 2))
        for r, m, d in ((.17, gold, .0), (.13, star, .004)): c = Vector((.84, sy * (1.40 + d), 2.06 + d)); v = [(r * (1 if i % 2 == 0 else .40) * math.sin(i * math.pi / 5), r * (1 if i % 2 == 0 else .40) * math.cos(i * math.pi / 5)) for i in range(10)]; q = At(k, tuple(c), sy * 80, 38); q.mesh([(0, a, b) for a, b in v] + [(.012, a, b) for a, b in v], [tuple(range(10)), tuple(range(10, 20))] + [(i, (i + 1) % 10, 10 + (i + 1) % 10, 10 + i) for i in range(10)], m, bevel=0)
        PT.smoke(k, (.16, sy * 1.46, 2.02), sy * 40, s.M, 2, 3, .046, 26, 10, .125); s.box((1.15, .22, .44), (-.72, sy * 1.42, 2.02)); s.box((.80, .22, .40), (-1.76, sy * 1.36, 2.02)); s.aerial(-1.95, sy * .8, 2.30, 2.6)
    s.hatch(-.40, -.55, 2.33, .33, 7, -150, 150); s.hatch(-.45, .55, 2.33, .30, 4, -90, 90); mg(s, .02, -.76, 2.33, -6, .022); sight(s, .62, -.30, 2.27, .30, .40); s.box((.50, .44, .16), (.55, .78, 2.36)); k.cyl(.17, .20, (.02, .96, 2.40), s.M, n=36, bevel=.010); sight(s, .02, .96, 2.48, .28, .30); k.cyl(.16, .30, (-1.2, .05, 2.46), s.M, n=28, bevel=.03); basket(s, -2.92, -2.32, 1.16, 1.80, .44); k.box((.46, .60, .44), (1.42, 0, 1.92), s.M, bevel=.05, seg=4); bellows(s, 1.62, 2.02, 0, 1.92, .20, .165, 5)
    cannon(s, 1.75, 6.95, 1.92, .080, .46, 'mrs'); k.part = 'body'; return k.join()
def type15():
    s = Build('Type15', dict(base=(.400, .345, .225), camo=[(.215, .200, .105), (.090, .098, .050)], scale=.55, pixel=.16), dust=(.30, .245, .165)); k = s.k
    s.shell([(3.44, [(.96, .60), (1.0, .86), (1.0, .98), (.98, 1.04)]), (3.22, [(.98, .50), (1.0, .92), (1.0, 1.22), (.98, 1.30)]), (1.75, [(.94, .46), (1.0, .96), (1.58, 1.10), (1.50, 1.46)]), (-3.0, [(.94, .46), (1.0, .96), (1.58, 1.10), (1.50, 1.52)]), (-3.40, [(.92, .70), (.98, .98), (1.54, 1.12), (1.44, 1.46)])])
    s.run(1.28, .52, [2.28 - i * .90 for i in range(6)], .335, -2.92, 2.96, .75, 78, front=False)
    s.tiles([(3.48, -.97, .92), (3.48, .97, .92), (3.24, .97, 1.29), (3.24, -.97, 1.29)], 7, 1, .055); s.tiles([(3.20, -.97, 1.30), (3.20, .97, 1.30), (2.0, 1.0, 1.45), (2.0, -1.0, 1.45)], 3, 1, .020); s.tiles([(3.42, -.8, .58), (3.42, .8, .58), (3.45, .8, .90), (3.45, -.8, .90)], 4, 1, .03); s.hatch(1.55, .0, 1.47, .29, 3, -40, 40); louvres(s, -3.0, -1.85, 1.15, 1.53, 8); rearlamps(s, -3.44, 1.28, 1.32); s.fender(.99, 1.60, 2.96, .75, .52, 1.75, 1.44, 16, .16, True)
    for sy in (-1, 1): skirt(s, sy, -3.05, 2.55, .72, 1.40, 1.61, 6, .035, ((3.05, 1.24), (1.75, 1.44))); k.box((.16, .34, .20), (3.02, sy * 1.26, 1.34), s.M, bevel=.014); k.box((.012, .28, .14), (3.106, sy * 1.26, 1.34), s.D, bevel=.004); [k.rod((3.11, sy * 1.26 + a * .055, 1.34 + b * .032), (3.122, sy * 1.26 + a * .055, 1.34 + b * .032), .024, PT.LENS(), n=14) for a in (-2, -1, 0, 1, 2) for b in (-1, 1)]; PT.tow_hook(k, (3.46, sy * .74, .80), 0, s.M); s.tools(sy, -1.4, 1.64, 1.28); [s.box((.75, .26, .18), (x, sy * 1.38, 1.60)) for x in (-1.0, -1.9)]
    k.part = 'turret'; k.cyl(1.0, .14, (-.1, 0, 1.55), s.D, n=56); low = [(.90, .46, 1.68), (.40, 1.00, 1.64), (-1.3, 1.06, 1.64), (-2.35, .98, 1.74)]; mid = [(1.0, .50, 1.78), (.46, 1.12, 1.74), (-1.35, 1.20, 1.76), (-2.40, 1.12, 1.82)]; top = [(.85, .46, 2.18), (.30, .92, 2.26), (-1.3, .98, 2.32), (-2.35, .92, 2.26)]; block(s, [low, mid, top])
    for sy in (-1, 1): cheek(s, sy, [(1.55, .42, 1.70), (.90, 1.02, 1.66), (-.30, 1.16, 1.66)], [(1.92, .46, 1.92), (1.02, 1.26, 1.92), (-.35, 1.42, 1.92)], [(1.30, .42, 2.20), (.62, .92, 2.28), (-.30, 1.02, 2.30)], (3, 4)); s.side(sy, -2.25, -.45, 1.80, 2.20, 1.26, 1.08, 4, 1, .05); PT.smoke(k, (-.62, sy * 1.36, 2.06), sy * 58, s.M, 4, 1, .042, 24, 8, .11); s.aerial(-2.0, sy * .75, 2.28, 2.4)
    s.hatch(-.55, -.46, 2.31, .30, 6, -140, 140); s.hatch(-.55, .46, 2.31, .28, 3, -60, 60); rws(s, -1.10, .02, 2.31); sight(s, .42, -.50, 2.24, .30, .42); s.box((.60, .42, .18), (.10, .50, 2.36)); k.rod((-1.6, .35, 2.30), (-1.6, .35, 2.78), .024, s.M, n=14); k.cyl(.05, .10, (-1.6, .35, 2.82), s.D, n=20); basket(s, -2.90, -2.40, 1.02, 1.82, .40); k.box((.42, .50, .40), (1.34, 0, 1.92), s.M, bevel=.05, seg=4); bellows(s, 1.52, 1.95, 0, 1.92, .165, .14, 6)
    cannon(s, 1.75, 6.35, 1.92, .066, .48, 'slots'); k.part = 'body'; return k.join()
def paladin():
    s = Build('Paladin', dict(base=(.385, .310, .195)), dust=(.30, .235, .155)); k = s.k
    s.shell([(3.05, [(1.0, .74), (1.06, .86), (1.06, 1.00), (1.02, 1.08)]), (2.62, [(1.02, .52), (1.08, .94), (1.40, 1.10), (1.32, 1.28)]), (1.35, [(1.02, .46), (1.10, 1.0), (1.60, 1.12), (1.54, 1.70)]), (-3.0, [(1.02, .46), (1.10, 1.0), (1.60, 1.12), (1.56, 1.76)]), (-3.18, [(1.02, .60), (1.10, 1.0), (1.58, 1.14), (1.50, 1.72)])])
    s.run(1.33, .42, [1.98 - i * .74 for i in range(7)], .305, -2.90, 2.62, .74, 79); s.grille(1.75, -.60, 1.61, .70, .95, 8, 22); s.hatch(1.05, .82, 1.72, .30, 3, -50, 60); PT.panel(k, [(2.98, -.95, 1.12), (2.98, .95, 1.12), (2.25, 1.0, 1.42), (2.25, -1.0, 1.42)], s.M, .06, .02, .22, away=(2, 0, .5)); rearlamps(s, -3.22, 1.32, 1.46)
    for sy in (-1, 1):
        s.box((.30, .30, .22), (2.72, sy * 1.06, 1.36)); s.lamp(2.92, sy * 1.08, 1.36, .095); PT.lamp(k, (2.86, sy * 1.30, 1.24), s.M, 0, .06); PT.tow_hook(k, (3.02, sy * .70, .84), 0, s.M); k.rod((-3.05, sy * 1.602, 1.13), (1.35, sy * 1.602, 1.13), .018, s.M, n=8); [bolt(k, (-2.9 + i * .33, sy * 1.60, 1.19), (0, sy, 0), .012, .012, s.M) for i in range(13)]; s.cable([(-2.6, sy * 1.62, 1.50), (-1.2, sy * 1.62, 1.44), (.4, sy * 1.62, 1.50)], .015); s.tools(sy, -.4, 1.62, 1.34); k.box((.7, .16, .10), (-3.45, sy * .9, .72), s.S, rot=(0, 24, 0), bevel=.02)
        for i in range(9): t = i * 2 * math.pi / 9; k.box((.10, .035, .07), (2.62 + .27 * math.cos(t), sy * 1.52, .74 + .27 * math.sin(t)), s.M, rot=(0, -math.degrees(t), 0), bevel=.012)
    for y in (-.42, .42): k.rod((3.0, y, 1.10), (2.78, y * .45, 1.62), .034, s.M, n=14)
    k.box((.10, .62, .07), (2.78, 0, 1.63), s.M, bevel=.014); [k.box((.05, .05, .24), (3.06, -.5 + i * .2, 1.20), s.M, bevel=.010) for i in range(6)]
    z = 2.36; k.part = 'turret'; k.cyl(1.30, .14, (-1.0, 0, 1.82), s.D, n=60)
    low = [(.52, .60, 1.90), (.30, 1.16, 1.88), (-.35, 1.44, 1.88), (-2.6, 1.46, 1.88), (-3.05, 1.24, 1.90)]; mid = [(.62, .64, 2.02), (.38, 1.26, 2.00), (-.32, 1.56, 2.00), (-2.65, 1.58, 2.00), (-3.15, 1.34, 2.02)]; hi = [(.46, .62, 2.56), (.24, 1.18, 2.58), (-.38, 1.44, 2.60), (-2.65, 1.46, 2.60), (-3.12, 1.24, 2.58)]; top = [(.20, .54, 2.74), (.02, .98, 2.76), (-.50, 1.20, 2.79), (-2.60, 1.22, 2.80), (-2.98, 1.04, 2.76)]; block(s, [low, mid, hi, top], bevel=.045)
    for sy in (-1, 1):
        [PT.wrinkled(k, (.26, .16, .34), (.10 - i * .34, sy * (1.36 + i * .15), 2.28), PT.CLOTH(0), i, (0, 0, sy * -20)) for i in range(2)]; s.box((.85, .24, .44), (-1.15, sy * 1.68, 2.30)); s.box((.80, .24, .50), (-2.10, sy * 1.68, 2.30)); s.aerial(-2.75, sy * .9, 2.78, 2.5); PT.panel(k, [(-.55, sy * 1.53, 2.06), (-.90, sy * 1.53, 2.06), (-.90, sy * 1.47, 2.54), (-.55, sy * 1.47, 2.54)], s.M, .02, .02, .16, away=(-.7, 0, 2.2)); PT.smoke(k, (.50, sy * .98, 2.44), sy * 34, s.M, 4, 1, .040, 26, 8, .10); PT.lift_eye(k, (-.6, sy * 1.12, 2.79), 0, s.M)
    s.hatch(-.85, -.62, 2.79, .34, 7, -150, 150); s.hatch(-1.1, .66, 2.79, .28, 2, -30, 30); mg(s, -.30, -.62, 2.79, 0, .022); k.box((.018, .74, .40), (.02, -.62, 3.02), s.M, rot=(0, -12, 0), bevel=.006); sight(s, -.05, .70, 2.75, .28, .28); PT.bedroll(k, (-2.35, -.5, 2.92), (-2.35, .6, 2.92), .12, 0); PT.pack(k, (-1.95, .1, 2.80), (.5, .6, .26), 1); basket(s, -3.62, -3.12, 1.15, 2.05, .46)
    k.box((.70, .86, .66), (.72, 0, z), s.M, bevel=.12, seg=5); [bolt(k, (1.075, y, z + o), (1, 0, 0), .018, .02, s.M) for y in (-.34, .34) for o in (-.22, 0, .22)]
    def big():   # the open two-sided brake at the muzzle, dark barrel, pale extractor
        x = 6.55; turned(k, [(x - .78, .105), (x - .74, .135), (x - .60, .150), (x - .56, .120)], 0, z, s.D); [k.prism([(x - .62, z - .10), (x - .10, z - .15), (x, z - .13), (x, z + .13), (x - .10, z + .15), (x - .62, z + .10)], y - .028, y + .028, s.D, bevel=.014) for y in (-.235, .235)]; k.box((.10, .50, .28), (x - .05, 0, z), s.D, bevel=.03, seg=3); k.box((.12, .50, .24), (x - .56, 0, z), s.D, bevel=.04, seg=3); k.box((.07, .50, .26), (x - .31, 0, z), s.D, bevel=.02); k.rod((x - .002, 0, z), (x + .003, 0, z), .080, s.B, n=30)
    spg(s, .55, z, 26, 6.55, .098, big, extractor=.42, brake='double', sleeve=2); k.part = 'body'; s.marks('A 12', -1.6, 1.615, 1.56, .18); return k.join()
def as90():
    s = Build('AS90', dict(base=(.055, .066, .040), camo=[(.016, .018, .016)], scale=.5)); k = s.k
    s.shell([(3.72, [(1.10, .62), (1.14, .86), (1.14, 1.06), (1.10, 1.12)]), (3.35, [(1.12, .54), (1.18, .98), (1.18, 1.18), (1.14, 1.26)]), (2.35, [(1.12, .48), (1.18, 1.0), (1.66, 1.14), (1.60, 1.56)]), (-3.35, [(1.12, .48), (1.18, 1.0), (1.66, 1.14), (1.62, 1.64)]), (-3.55, [(1.12, .62), (1.18, 1.0), (1.64, 1.16), (1.58, 1.60)])])
    s.run(1.41, .46, [2.55 - i * 1.02 for i in range(6)], .42, -3.22, 3.18, .80, 82); s.grille(1.35, -.72, 1.62, 1.1, 1.2, 9); s.hatch(1.75, .85, 1.60, .30, 3, -50, 50); rearlamps(s, -3.60, 1.36, 1.44); G = simple('WingRubber', (.020, .020, .020), .55, noise=.3, bump=.2)
    for sy in (-1, 1):
        PT.tube(k, [(3.18 + .50 * math.cos(R(a)), sy * 1.42, .80 + .50 * math.sin(R(a))) for a in range(100, 14, -10)], .012, G); k.prism([(3.18 + .53 * math.cos(R(a)), .80 + .53 * math.sin(R(a))) for a in range(104, 4, -10)] + [(3.18 + .49 * math.cos(R(a)), .80 + .49 * math.sin(R(a))) for a in range(6, 106, 10)], *sorted((sy * 1.16, sy * 1.70)), G, bevel=.006)
        k.box((5.6, .05, .16), (-.55, sy * 1.685, 1.22), s.M, bevel=.010); [bolt(k, (-3.2 + i * .30, sy * 1.71, z), (0, sy, 0), .012, .010, s.M) for i in range(19) for z in (1.17, 1.27)]; s.lamp(3.60, sy * .92, 1.26, .10); k.box((.06, .16, .08), (3.40, sy * 1.12, 1.36), simple('Amber', (.45, .12, .01), .3), bevel=.012); PT.tow_hook(k, (3.68, sy * .84, .74), 0, s.M); s.cable([(-2.4, sy * 1.68, 1.42), (-.8, sy * 1.68, 1.36), (.8, sy * 1.68, 1.44)], .016); s.tools(sy, 1.6, 1.66, 1.38); k.rod((3.0, sy * 1.68, 1.30), (3.04, sy * 1.92, 1.62), .010, s.D, n=8); k.box((.03, .16, .24), (3.04, sy * 1.94, 1.70), s.D, bevel=.02)
    k.box((.05, 1.50, .50), (3.78, 0, .92), s.M, bevel=.010); [k.box((.22, .07, .74), (3.62, y, 1.40), s.M, rot=(0, -8, 0), bevel=.012) for y in (-.24, .24)]; k.box((.24, .62, .09), (3.56, 0, 1.78), s.M, bevel=.014); W = simple('Marking', (.55, .55, .50), .8, noise=.25, nscale=30); t = k.text('23KK83', .13, (3.808, .42, .98), W, depth=.001); t.rotation_euler = (R(90), 0, R(90)); k.rod((3.804, -.40, .98), (3.809, -.40, .98), .105, simple('PlateYellow', (.40, .38, .30), .7), n=30); t = k.text('50', .13, (3.812, -.40, .98), s.D, depth=.001); t.rotation_euler = (R(90), 0, R(90))
    z = 2.36; k.part = 'turret'; k.cyl(1.38, .14, (-1.0, 0, 1.68), s.D, n=64); low = [(.86, .62, 1.76), (.30, 1.46, 1.76), (-3.15, 1.56, 1.76), (-3.45, 1.42, 1.80)]; mid = [(.94, .64, 1.86), (.36, 1.58, 1.86), (-3.20, 1.68, 1.86), (-3.54, 1.52, 1.90)]; top = [(.05, .56, 2.92), (-.25, 1.02, 2.96), (-3.05, 1.12, 2.98), (-3.32, 1.02, 2.94)]; block(s, [low, mid, top])
    for sy in (-1, 1):
        for x in (-.85, -1.95, -3.0 if sy < 0 else -2.95):   # wedge bins whose lids stand level while the wall leans in
            y0, y1 = 1.60, 1.20; w = .62; v = [(x + a * w / 2, sy * y, zz) for a in (-1, 1) for y, zz in ((y0 - .04, 1.98), (y1 - .02, 2.84), (y0 + .06, 2.72), (y0 + .10, 2.30))]; k.mesh(v, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], s.M, bevel=.012); k.box((w + .02, .03, .03), (x, sy * (y0 + .075), 2.735), s.M, bevel=.006); [k.box((.05, .03, .09), (x + o, sy * (y0 + .095), 2.62), s.S, bevel=.006) for o in (-.18, .18)]
        PT.smoke(k, (.36, sy * 1.12, 2.40), sy * 36, s.M, 3, 2, .044, 26, 10, .115); q = At(k, (.12, sy * 1.42, 2.16), sy * 70, 24); q.M = q.M @ Matrix.Rotation(R(90), 4, 'Y'); PT.tools(q, (-.1, -.12, .02)); s.aerial(-3.0, sy * .9, 2.95, 2.7); PT.lift_eye(k, (-.5, sy * .9, 2.97), 0, s.M)
    s.hatch(-.85, -.62, 2.96, .33, 7, -150, 150); s.hatch(-.95, .66, 2.96, .30, 3, -40, 40); mg(s, -.30, -.62, 2.95, 0); sight(s, -.12, .60, 2.92, .28, .30); basket(s, -3.95, -3.48, 1.2, 2.0, .5); PT.bedroll(k, (-2.2, -.6, 3.10), (-2.2, .5, 3.10), .12, 1)
    k.rod((.55, -.62, z), (.55, .62, z), .52, s.D, n=56, bevel=.02); k.box((.90, .84, .62), (1.0, 0, z), s.D, bevel=.06, seg=4)
    def more(): bellows(s, 1.50, 2.55, 0, z, .30, .235, 17); turned(k, [(2.55, .20), (2.56, .225), (2.66, .225), (2.67, .16)], 0, z, s.S)
    spg(s, .95, z, 26, 6.85, .100, more, extractor=.42, brake='double', sleeve=1); k.part = 'body'; return k.join()
def msta():
    s = Build('Msta', dict(base=(.036, .047, .032)), wear=.7); k = s.k
    s.shell([(3.55, [(1.0, .76), (1.06, .88), (1.06, .98), (1.0, 1.02)]), (3.1, [(1.02, .52), (1.08, .94), (1.08, 1.06), (1.04, 1.14)]), (2.0, [(1.02, .46), (1.10, .98), (1.68, 1.10), (1.62, 1.42)]), (-3.0, [(1.02, .46), (1.10, .98), (1.68, 1.10), (1.62, 1.46)]), (-3.50, [(1.0, .70), (1.08, 1.0), (1.64, 1.12), (1.54, 1.40)])])
    s.run(1.40, .56, [2.50 - i * .98 for i in range(6)], .375, -3.05, 3.12, .78, 82, front=False); s.front(3.48, 1.03, 2.05, 1.41, .98, 1.10, 1, 1, .02); s.hatch(1.95, .0, 1.43, .30, 3, -40, 40); louvres(s, -3.2, -2.3, 1.2, 1.47, 6); s.fender(1.07, 1.74, 3.12, .78, .53, 2.0, 1.42, 2, .10); scallops(s, 1.72, -3.2, 2.72, 7, .84, 1.36, .22, simple('SkirtRubber', (.040, .042, .036), .85, noise=.35, nscale=9, bump=.3)); rearlamps(s, -3.56, 1.38, 1.28)
    for sy in (-1, 1):
        PT.panel(k, [(3.0, sy * 1.14, 1.325), (2.45, sy * 1.14, 1.375), (2.45, sy * 1.66, 1.375), (3.0, sy * 1.66, 1.325)], s.M, .02, .03, .2, away=(2.7, sy * 1.4, 0)); s.lamp(3.28, sy * .86, 1.24, .09); PT.tow_hook(k, (3.52, sy * .62, .78), 0, s.M); PT.tow_hook(k, (3.52, sy * .84, .78), 0, s.M, .8); k.prism([(3.10, 1.16), (3.02, 1.16), (2.72, 1.98), (2.80, 1.98)], *sorted((sy * .80, sy * .88)), s.M, bevel=.010); [s.box((.9, .34, .20), (x, sy * 1.46, 1.56)) for x in (-2.0, -2.95 + .1)]
        a, b = Vector((3.06, sy * .84, 1.18)), Vector((2.78, sy * .16, 1.96)); k.rod(a, b, .050, s.M, n=16)
    k.box((.14, .50, .10), (2.76, 0, 1.98), s.M, bevel=.02); k.rod((3.06, -.84, 1.18), (3.06, .84, 1.18), .035, s.M, n=14); drums(s, -3.75, 1.28, .26, .95)
    z = 2.18; k.part = 'turret'; k.cyl(1.34, .14, (-.5, 0, 1.50), s.D, n=64); low = [(1.34, .62, 1.62), (.72, 1.42, 1.60), (-2.4, 1.52, 1.60), (-3.05, 1.24, 1.64)]; mid = [(1.44, .64, 1.72), (.80, 1.54, 1.70), (-2.45, 1.64, 1.70), (-3.15, 1.34, 1.74)]; hi = [(1.24, .62, 2.24), (.66, 1.42, 2.42), (-2.45, 1.52, 2.44), (-3.12, 1.24, 2.40)]; top = [(.92, .56, 2.58), (.42, 1.06, 2.66), (-2.35, 1.16, 2.72), (-2.92, .98, 2.68)]; block(s, [low, mid, hi, top], bevel=.018)
    for sy in (-1, 1):
        yaw = sy * 52; [links(s, (1.06 + .06 * j - .02, sy * (1.08 - .0 * j), 1.78 + j * .19), 1, .74, yaw, 10) for j in range(3)]; PT.panel(k, [(-.15, sy * 1.59, 1.80), (-.95, sy * 1.61, 1.80), (-.95, sy * 1.545, 2.32), (-.15, sy * 1.525, 2.32)], s.M, .02, .035, .15, away=(-.5, 0, 2)); [k.box((.05, .05, .10), (-.22, sy * 1.615, zz), s.M, bevel=.01) for zz in (1.92, 2.20)]
        for x in (-.1, -1.5): PT.panel(k, [(x, sy * 1.475, 2.47), (x - .75, sy * 1.475, 2.47), (x - .75, sy * 1.23, 2.66), (x, sy * 1.23, 2.66)], s.M, .02, .03, away=(x, 0, 2.2)); [k.box((.075, .05, .13), (x - .09 - i * .115, sy * 1.37, 2.575), s.B, rot=(sy * 38, 0, 0), bevel=.004) for i in range(6)]
        PT.smoke(k, (.60, sy * 1.36, 2.46), sy * 44, s.M, 3, 1, .045, 34, 9, .15); s.box((.9, .22, .42), (-1.8, sy * 1.70, 2.08)); s.aerial(-2.6, sy * .8, 2.70, 2.7); PT.lift_eye(k, (.2, sy * 1.0, 2.68), 0, s.M)
    s.hatch(-.45, -.62, 2.70, .33, 6, -140, 140); s.hatch(-.80, .66, 2.70, .30, 2, -30, 30); mg(s, .12, -.66, 2.68, 0, .022); sight(s, .50, .66, 2.62, .30, .30); PT.lamp(k, (.55, -.30, 2.80), s.M, 0, .11); PT.bedroll(k, (-2.2, -.6, 2.84), (-2.2, .6, 2.84), .12, 1); k.rod((1.05, -.56, z), (1.05, .56, z), .46, s.M, n=52, bevel=.02); k.box((.72, .72, .60), (1.42, 0, z), s.M, bevel=.08, seg=4)
    def more(): [k.rod((1.55, y, z + .24), (2.75, y, z + .24), .085, s.M, n=26, bevel=.015) or k.rod((2.75, y, z + .24), (2.80, y, z + .24), .060, s.S, n=22) for y in (-.12, .12)]; turned(k, [(1.75, .19), (2.9, .175), (2.95, .13)], 0, z, s.M)
    spg(s, 1.25, z, 26, 7.55, .100, more, extractor=.58, brake='slots', sleeve=2); k.part = 'body'; s.marks('312', -1.1, 1.80, 1.12, .20) if 0 else None; return k.join()
def plz05():
    s = Build('PLZ05', JUNGLE); k = s.k
    s.shell([(3.46, [(1.06, .70), (1.12, .90), (1.62, .98), (1.58, 1.06)]), (3.0, [(1.08, .52), (1.14, .96), (1.68, 1.06), (1.60, 1.30)]), (1.85, [(1.08, .46), (1.14, 1.0), (1.70, 1.10), (1.60, 1.64)]), (-3.2, [(1.08, .46), (1.14, 1.0), (1.70, 1.12), (1.62, 1.70)]), (-3.42, [(1.08, .60), (1.14, 1.0), (1.66, 1.14), (1.58, 1.66)])])
    s.run(1.39, .48, [2.35 - i * .97 for i in range(6)], .36, -3.08, 2.90, .74, 82); s.front(3.42, 1.08, 2.0, 1.58, 1.48, 1.50, 3, 1, .02); s.grille(1.25, -.7, 1.69, .9, 1.1, 8); s.hatch(1.45, .85, 1.66, .30, 3, -50, 50); rearlamps(s, -3.48, 1.38, 1.44); star = simple('Star', (.50, .02, .012), .6)
    for sy in (-1, 1): s.side(sy, -3.1, 1.8, 1.16, 1.60, 1.70, 1.63, 6, 1, .02); s.lamp(3.26, sy * 1.30, 1.26, .085); PT.tow_hook(k, (3.46, sy * .7, .84), 0, s.M); s.tools(sy, -.2, 1.71, 1.44); s.cable([(-2.8, sy * 1.70, 1.50), (-1.6, sy * 1.70, 1.44), (-.8, sy * 1.70, 1.50)], .015); q = At(k, (2.45, sy * 1.665, 1.24), sy * 88, 14); v = [(.13 * (1 if i % 2 == 0 else .40) * math.sin(i * math.pi / 5), .13 * (1 if i % 2 == 0 else .40) * math.cos(i * math.pi / 5)) for i in range(10)]; q.mesh([(0, a, b) for a, b in v] + [(.010, a, b) for a, b in v], [tuple(range(10)), tuple(range(10, 20))] + [(i, (i + 1) % 10, 10 + (i + 1) % 10, 10 + i) for i in range(10)], star, bevel=0)
    for y in (-.55, .55): k.rod((3.20, y, 1.18), (2.78, y * .5, 1.98), .050, s.M, n=16); k.rod((2.45, y, 1.42), (2.78, y * .5, 1.98), .036, s.M, n=14)
    k.box((.16, .66, .12), (2.78, 0, 2.0), s.M, bevel=.02); z = 2.38; k.part = 'turret'; k.cyl(1.36, .14, (-1.1, 0, 1.75), s.D, n=64); low = [(.45, .66, 1.84), (-.02, 1.44, 1.82), (-3.10, 1.52, 1.82), (-3.45, 1.36, 1.86)]; mid = [(.56, .68, 1.96), (.06, 1.56, 1.94), (-3.15, 1.64, 1.94), (-3.54, 1.46, 1.98)]; top = [(.20, .60, 2.76), (-.25, 1.28, 2.86), (-3.05, 1.36, 2.92), (-3.36, 1.20, 2.86)]; block(s, [low, mid, top])
    for sy in (-1, 1):
        face(s, sy, mid[1], mid[2], top[2], top[1], 'tiles', nu=5, nv=2, th=.03); face(s, sy, mid[0], mid[1], top[1], top[0], bolts=.22, inset=.06, th=.02); PT.smoke(k, (.24, sy * 1.24, 2.52), sy * 40, s.M, 4, 1, .044, 30, 8, .12); s.aerial(-3.0, sy * 1.0, 2.88, 2.5); q = At(k, (-2.35, sy * 1.56, 2.40), sy * 90, 14); q.box((.02, .80, .42), (0, 0, 0), s.B, bevel=0); [q.box((.05, .80, .010), (.02, 0, -.19 + i * .042), s.M, rot=(0, 25, 0), bevel=.002) for i in range(10)]
    s.hatch(-.95, -.66, 2.88, .33, 7, -150, 150); s.hatch(-1.05, .68, 2.88, .30, 3, -40, 40); mg(s, -.35, -.68, 2.86, 0, .022); sight(s, -.12, .72, 2.82, .30, .34); s.box((.8, .5, .20), (-1.9, .2, 3.0)); basket(s, -3.98, -3.48, 1.2, 2.0, .5); k.rod((.35, -.60, z), (.35, .60, z), .46, s.M, n=52, bevel=.02); k.box((.70, .80, .64), (.66, 0, z), s.M, bevel=.08, seg=4)
    def more(): bellows(s, 1.0, 2.0, 0, z, .27, .20, 16); turned(k, [(2.0, .17), (2.02, .215), (2.35, .21), (2.37, .15)], 0, z, s.M)
    spg(s, .55, z, 26, 7.25, .102, more, extractor=.46, brake='double', sleeve=2); k.part = 'body'; return k.join()
ARMOUR = dict(challenger=(challenger, 'Challenger'), t14=(t14, 'T14'), type99=(type99, 'Type99'), type15=(type15, 'Type15'), paladin=(paladin, 'Paladin'), as90=(as90, 'AS90'), msta=(msta, 'Msta'), plz05=(plz05, 'PLZ05'))
_gun = lambda piv, trun, z, x1, deg: ((piv, 0), (math.cos(R(deg)), math.sin(R(deg))), lifted((x1, 0, z), (trun, z), deg))
GUN2 = dict(Challenger=((0, 0), (1, 0), (7.42, 0, 1.94)), T14=((0, 0), (1, 0), (7.35, 0, 2.10)), Type99=((0, 0), (1, 0), (6.95, 0, 1.92)), Type15=((-.1, 0), (1, 0), (6.35, 0, 1.92)), Paladin=_gun(-1.0, .55, 2.36, 6.55, 26), AS90=_gun(-1.0, .95, 2.36, 6.85, 26), Msta=_gun(-.5, 1.25, 2.18, 7.55, 26), PLZ05=_gun(-1.1, .55, 2.38, 7.25, 26))
