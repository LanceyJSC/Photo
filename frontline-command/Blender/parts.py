"""Fittings shared by every vehicle, modelled after photographs: hatches, periscopes, machine guns, lamps, racks, bags, cables, welds.
All positions are in metres. yaw turns a fitting about the vertical axis; it is modelled facing +x."""
from kit import *; from mathutils import noise as NZ
CAN = lambda: simple('CanGreen', (.050, .058, .030), .62, noise=.25, nscale=9, bump=.15)
CLOTHS = [('ClothTan', (.150, .125, .078)), ('ClothGreen', (.060, .066, .036)), ('ClothBrown', (.105, .080, .050)), ('ClothGrey', (.085, .085, .070))]
CLOTH = lambda i=0: simple(*CLOTHS[i % 4], .95, noise=.22, nscale=60, bump=.35)
STRAP = lambda: simple('Strap', (.035, .034, .024), .9, noise=.2)
LENS = lambda c=(.42, .43, .44): simple('Lamp%02d' % int(c[0] * 99), c, .12, .6)
CART = lambda: simple('Cartridge', (.55, .33, .10), .3, 1.)
BORE = lambda: simple('Bore', (.002, .002, .002), .9)
def frame(at, yaw=0, pitch=0): return Matrix.Translation(at) @ Matrix.Rotation(R(yaw), 4, 'Z') @ Matrix.Rotation(-R(pitch), 4, 'Y')
class At:
    """Places everything built through it with one matrix, so a whole fitting can be turned and moved."""
    def __init__(s, k, at, yaw=0, pitch=0): M = frame(at, yaw, pitch); s.k, s.M = (k.k, k.M @ M) if isinstance(k, At) else (k, M)
    def __getattr__(s, n):
        f = getattr(s.k, n)
        def run(*a, **q):
            i = len(s.k.obs); r = f(*a, **q)
            for o in s.k.obs[i:]: o.matrix_basis = s.M @ o.matrix_basis
            return r
        return run
def bolt(k, at, n, r=.016, h=.012, mat=None):
    a, d = Vector(at), Vector(n).normalized() * h / 2; return k.rod(a - d, a + d, r, mat or STEEL(), n=6)
def weld(k, pts, mat, r=.010, seed=1):
    """A hand-laid bead: a thin rope of overlapping lumps along the joint."""
    v, f = [], []; m = 6; c = 0
    for a, b in zip(pts, pts[1:]):
        a, b = Vector(a), Vector(b); d = b - a; L = d.length
        if L < 1e-4: continue
        d /= L; s = d.orthogonal().normalized(); t = d.cross(s); n = max(2, int(L / .022)); base = len(v)
        for i in range(n + 1):
            q = r * (1 + .28 * (i % 2) + .25 * NZ.noise((i * .7, seed * 3.1, c)))
            for j in range(m): w = 2 * math.pi * j / m; p = a + d * (L * i / n) + (s * math.cos(w) + t * math.sin(w)) * q; v.append(tuple(p))
        for i in range(n):
            for j in range(m): f.append((base + i * m + j, base + i * m + (j + 1) % m, base + (i + 1) * m + (j + 1) % m, base + (i + 1) * m + j))
        c += 1
    return k.mesh(v, f, mat, bevel=0)
def panel(k, quad, mat, inset=.06, th=.014, bolts=0, at=None, r=.013, bevel=.005, bolt_mat=None, away=None):
    """A plate lying on a flat four-cornered face, held by bolts round its edge. at=(u0,u1,v0,v1) uses only part of the face."""
    A, B, C, D = [Vector(p) for p in quad]
    if away is not None and (B - A).cross(D - A).dot((A + B + C + D) / 4 - Vector(away)) < 0: A, B, C, D = B, A, D, C   # the plate goes on the outside
    P = lambda u, w: A.lerp(B, u).lerp(D.lerp(C, u), w); n = (B - A).cross(D - A).normalized()
    if at: u0, u1, w0, w1 = at
    else: u0 = inset / (B - A).length; u1 = 1 - u0; w0 = inset / (D - A).length; w1 = 1 - w0
    q = [P(u0, w0), P(u1, w0), P(u1, w1), P(u0, w1)]; v = [tuple(p - n * .004) for p in q] + [tuple(p + n * th) for p in q]
    k.mesh(v, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat, bevel=bevel)
    if bolts:
        m = (q[0] + q[1] + q[2] + q[3]) / 4
        for a, b in zip(q, q[1:] + q[:1]):
            c = max(1, round((b - a).length / bolts))
            for i in range(c): p = a.lerp(b, (i + .5) / c); p = p + (m - p).normalized() * r * 2.0; bolt(k, p + n * (th + .004), n, r, .010, bolt_mat or mat)
    return n
def tube(k, pts, r, mat, n=8, closed=False):
    """A bent pipe through the points, one skin without gaps at the corners."""
    P = [Vector(p) for p in pts]; v, f = [], []; N = len(P); up = None
    for i in range(N):
        a, b = P[i - 1] if i or closed else P[0], P[(i + 1) % N] if i < N - 1 or closed else P[-1]; d = (b - a).normalized()
        up = d.orthogonal().normalized() if up is None else (up - d * up.dot(d)).normalized(); t = d.cross(up)
        e1, e2 = (P[i] - a), (b - P[i]); w = 1.
        if e1.length > 1e-5 and e2.length > 1e-5: w = 1 / max(.5, math.cos(e1.angle(e2) / 2))
        v += [tuple(P[i] + (up * math.cos(2 * math.pi * j / n) + t * math.sin(2 * math.pi * j / n)) * r * (w if n < 9 else 1)) for j in range(n)]
    for i in range(N if closed else N - 1):
        for j in range(n): a, b = i * n + j, i * n + (j + 1) % n; c = ((i + 1) % N) * n; f.append((a, b, c + (j + 1) % n, c + j))
    if not closed: f += [tuple(range(n)), tuple(range((N - 1) * n, N * n))]
    return k.mesh(v, f, mat, bevel=0)
def bend(pts, r=.05, n=4):
    """Rounds the corners of a line of points."""
    P = [Vector(p) for p in pts]; out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        q = min(r, (b - a).length * .45, (c - b).length * .45); s, e = b + (a - b).normalized() * q, b + (c - b).normalized() * q
        out += [s.lerp(b, i / n).lerp(b.lerp(e, i / n), i / n) for i in range(n + 1)]
    return out + [P[-1]]
def handle(k, a, b, h, up=(0, 0, 1), r=.009, mat=None): a, b, u = Vector(a), Vector(b), Vector(up) * h; return tube(k, bend([a, a + u, b + u, b], .03), r, mat or STEEL())
def lift_eye(k, at, yaw=0, mat=None, s=1.):
    q = At(k, at, yaw); q.box((.13 * s, .09 * s, .02), (0, 0, .008), mat or STEEL(), bevel=.006); tube(q, [(.045 * s * math.cos(R(a)), 0, .012 + .062 * s * math.sin(R(a))) for a in range(0, 181, 18)], .012 * s, mat or STEEL())
def tow_hook(k, at, yaw=0, mat=None, s=1.):
    q = At(k, at, yaw); m = mat or STEEL(); q.box((.10 * s, .22 * s, .22 * s), (-.03 * s, 0, 0), m, bevel=.018); [q.box((.15 * s, .035 * s, .13 * s), (.06 * s, y * s, 0), m, bevel=.022) for y in (-.055, .055)]
    q.rod((.09 * s, -.10 * s, 0), (.09 * s, .10 * s, 0), .020 * s, STEEL(), n=12); tube(q, [((.10 + .085 * math.sin(R(a))) * s, .062 * s * math.cos(R(a)) * (1.25 if 40 < a < 140 else 1), (-.01 - .10 * math.sin(R(a))) * s) for a in range(0, 181, 15)], .017 * s, STEEL(), 10)
def periscope(k, at, yaw, M, w=.20, h=.10):
    q = At(k, at, yaw); d = h * 1.05; q.prism([(-d * .6, 0), (d * .55, 0), (d * .55, h * .30), (d * .42, h * .90), (d * .30, h), (-d * .6, h * .85)], -w / 2, w / 2, M, bevel=.010); q.box((.012, w * .80, h * .48), (d * .505, 0, h * .60), glass(), rot=(0, -11, 0), bevel=.003); q.box((.05, w * 1.02, .012), (d * .47, 0, h * 1.02), M, bevel=.004)
def hatch(k, at, r, M, yaw=0, th=.045, seat=True):
    """Round armoured lid on its ring, with hinge arms, a grab handle and a latch."""
    q = At(k, at, yaw)
    if seat: q.cyl(r * 1.13, .04, (0, 0, .02), M, n=56, bevel=.010)
    q.cyl(r, th, (0, 0, .045 + th / 2), M, n=56, bevel=.014); q.cyl(r * .70, .012, (0, 0, .050 + th), M, n=48, bevel=.005)
    for y in (-r * .34, r * .34): q.box((r * .62, .055, .034), (-r * .92, y, .058 + th / 2), M, bevel=.010); q.cyl(.030, .09, (-r * 1.20, y, .052), M, (90, 0, 0), n=16)
    q.rod((-r * 1.20, -r * .52, .052), (-r * 1.20, r * .52, .052), .015, STEEL(), n=12); handle(q, (r * .48, -.08, .045 + th), (r * .48, .08, .045 + th), .045); q.box((.09, .035, .03), (r * .82, r * .34, .055 + th), STEEL(), bevel=.008); [bolt(q, (r * .84 * math.cos(R(a)), r * .84 * math.sin(R(a)), .048 + th), (0, 0, 1), .010, .010, M) for a in range(15, 375, 45)]
def lamp(k, at, M, yaw=0, r=.075, c=(.42, .43, .44)):
    """Round headlamp: deep bezel, reflector, a lens standing slightly proud and ribbed blackout slit."""
    q = At(k, at, yaw); q.loft([(-.09, 0, r * .55, r * .55, 2), (-.05, 0, r * .95, r * .95, 2), (.0, 0, r * 1.08, r * 1.08, 2)], M, n=28); q.rod((0, 0, 0), (.022, 0, 0), r * 1.13, M, n=32); q.rod((.018, 0, 0), (.026, 0, 0), r * .98, DARK(), n=32)
    q.sphere(r * .92, (.018, 0, 0), LENS(c), scale=(.22, 1, 1)); [q.box((.008, r * 1.55, .004), (.040, 0, z * r), LENS(c), bevel=0) for z in (-.45, -.15, .15, .45)]
def guard(k, pts, M=None, r=.012): return tube(k, bend(pts, .05), r, M or STEEL())
def wrinkled(k, size, loc, mat, seed=0, rot=(0, 0, 0), sag=.12, folds=.020, sq=3.6, n=34):
    """Soft luggage: a rounded block that sags in the middle and is creased all over."""
    a, b, c = (s / 2 for s in size); v, f = [], []; m = n // 2; e = 2 / sq; S = lambda t, w: math.copysign(abs(t) ** w, t)
    for j in range(m + 1):
        p = -math.pi / 2 + math.pi * j / m
        for i in range(n):
            t = 2 * math.pi * i / n; d = Vector((S(math.cos(p), e) * S(math.cos(t), e), S(math.cos(p), e) * S(math.sin(t), e), S(math.sin(p), e))); q = Vector((d.x * a, d.y * b, d.z * c)); w = q * 5.2 + Vector((seed * 5.1, seed * 2.3, 0))
            crease = (abs(NZ.noise(w * 1.1)) + .55 * abs(NZ.noise(w * 2.7 + Vector((9, 1, 4)))) + .3 * abs(NZ.noise(w * 5.9))) - .45; q += d.normalized() * crease * folds * 2.0; q.z -= sag * c * (1 - (q.x / a) ** 2) * (.5 + .5 * d.z); v.append(tuple(q))
    for j in range(m):
        for i in range(n): f.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
    return k.mesh(v, f, mat, loc=loc, rot=rot, bevel=0)
def pack(k, at, size, i, yaw=0, straps=2):
    """A rucksack or kit bag with straps, buckles and a flap."""
    q = At(k, at, yaw); l, w, h = size; m = CLOTH(i); wrinkled(q, size, (0, 0, h / 2), m, i, folds=.016 * min(1.6, h / .28)); wrinkled(q, (l * .86, w * .92, h * .24), (0, w * .05, h * .90), m, i + 7, folds=.012, sag=0)
    if h > .26: wrinkled(q, (l * .42, w * .34, h * .48), (l * .16, w * .50, h * .36), m, i + 3, folds=.009, sag=0)
    for j in range(straps): x = (j - (straps - 1) / 2) * l * .48; tube(q, bend([(x, -w * .51, .02), (x, -w * .53, h * .98), (x, w * .53, h * .98), (x, w * .55, .03)], .06), .011, STRAP(), 6); q.box((.04, .014, .05), (x, w * .56, h * .62), STEEL(), bevel=.004)
def bedroll(k, a, b, r, i=0):
    """A rolled tarpaulin: spiral ends, ridged cloth, two ties."""
    a, b = Vector(a), Vector(b); d = b - a; L = d.length; d.normalize(); s = d.orthogonal().normalized(); t = d.cross(s); n, m = 28, 30; v, f = [], []
    for j in range(m + 1):
        x = j / m; pinch = 1 - .16 * sum(math.exp(-((x - c) / .022) ** 2) for c in (.24, .76)); e = min(1, .80 + min(x, 1 - x) * 5)
        for q in range(n): w = 2 * math.pi * q / n; rr = r * pinch * e * (1 + .10 * NZ.noise((x * 7 + i * 3, math.cos(w) * 1.8, math.sin(w) * 1.8)) + .05 * NZ.noise((x * 26, math.cos(w) * 4, math.sin(w) * 4 + i))); v.append(tuple(a + d * L * x + (s * math.cos(w) + t * math.sin(w)) * rr))
    for j in range(m):
        for q in range(n): f.append((j * n + q, j * n + (q + 1) % n, (j + 1) * n + (q + 1) % n, (j + 1) * n + q))
    f += [tuple(range(n)), tuple(range(m * n, m * n + n))]; k.mesh(v, f, CLOTH(i), bevel=0)
    for c in (.24, .76): p = a + d * L * c; tube(k, [p + (s * math.cos(w) + t * math.sin(w)) * r * .90 for w in [2 * math.pi * q / 20 for q in range(20)]], .011, STRAP(), 6, closed=True)
    for e, sg in ((a, -1), (b, 1)): tube(k, [e + d * sg * .004 + (s * math.cos(w) + t * math.sin(w)) * r * .76 * (1 - w / 21) for w in [q * .42 for q in range(46)]], .006, STRAP(), 5)
def jerrycan(k, at, yaw=0, mat=None):
    q = At(k, at, yaw); m = mat or CAN(); w, d, h = .34, .16, .46; q.box((w, d, h * .90), (0, 0, h * .45), m, bevel=.034, seg=3); q.prism([(-w * .40, h * .86), (w * .40, h * .86), (w * .30, h * .955), (-w * .34, h * .955)], -d * .42, d * .42, m, bevel=.012)
    for sy in (-1, 1): [q.box((w * .92, .012, .030), (0, sy * d * .505, h * .45), m, rot=(0, g, 0), bevel=.005) for g in (38, -38)]
    [handle(q, (-w * .20, y, h * .93), (w * .16, y, h * .93), .050, r=.010, mat=m) for y in (-.045, 0, .045)]; q.cyl(.030, .05, (w * .34, 0, h * .97), m, (0, 24, 0), n=18)
def ammo_can(k, at, yaw=0, s=1., mat=None):
    q = At(k, at, yaw); m = mat or CAN(); l, w, h = .29 * s, .15 * s, .19 * s; q.box((l, w, h), (0, 0, h / 2), m, bevel=.010); q.box((l * 1.05, w * 1.10, .030 * s), (0, 0, h), m, bevel=.008); handle(q, (-.05 * s, 0, h + .012 * s), (.05 * s, 0, h + .012 * s), .030 * s, r=.006, mat=m); q.box((.014, w * .5, h * .40), (l * .53, 0, h * .82), m, bevel=.004); [q.box((l * .8, .006, .012), (0, y * w * .505, z * h), m, bevel=.002) for y in (-1, 1) for z in (.25, .62)]
def belt(k, pts, n=12, cal=.0065, L=.10):
    """Linked rounds along a line."""
    P = [Vector(p) for p in pts]; D = [0]; [D.append(D[-1] + (b - a).length) for a, b in zip(P, P[1:])]; j = 0
    for i in range(n):
        d = D[-1] * i / (n - 1)
        while j < len(P) - 2 and D[j + 1] < d: j += 1
        p = P[j].lerp(P[j + 1], (d - D[j]) / max(1e-5, D[j + 1] - D[j])); k.rod(p - Vector((L * .5, 0, 0)), p + Vector((L * .2, 0, 0)), cal, CART(), n=8); k.rod(p + Vector((L * .2, 0, 0)), p + Vector((L * .5, 0, 0)), cal * .62, CART(), r2=cal * .15, n=8)
def m2(k, at, yaw=0, pitch=0):
    """Browning .50 calibre, 1.65 m: receiver with rivets, slotted barrel support, long bare barrel with its handle, spade grips."""
    q = At(k, at, yaw, pitch); D, S = DARK(), STEEL(); q.box((.56, .066, .110), (-.10, 0, 0), D, bevel=.005); q.box((.36, .078, .034), (-.06, 0, .066), D, bevel=.008); q.box((.10, .11, .05), (.10, 0, .040), D, bevel=.008); q.box((.12, .024, .024), (-.04, -.048, -.010), S, bevel=.005); q.rod((-.05, -.05, -.01), (-.05, -.105, -.01), .009, S, n=10)
    [bolt(q, (x, sy * .034, z), (0, sy, 0), .006, .006, D) for x in (-.34, -.26, -.18, -.10, 0, .08, .15) for z in (-.040, .034) for sy in (-1, 1)]
    q.rod((.17, 0, .012), (.43, 0, .012), .034, D, n=22); [q.rod((x, y, .012 + z), (x + .035, y, .012 + z), .010, BORE(), n=8) for x in (.20, .255, .31, .365) for y, z in ((.028, 0), (-.028, 0), (0, .028), (.02, .02), (-.02, .02))]; q.rod((.43, 0, .012), (.455, 0, .012), .040, D, n=22)
    q.rod((.45, 0, .012), (1.12, 0, .012), .0195, D, r2=.0165, n=18); q.rod((1.09, 0, .012), (1.13, 0, .012), .021, D, n=18); q.rod((1.128, 0, .012), (1.132, 0, .012), .008, BORE(), n=12); tube(q, bend([(.50, .02, .02), (.50, .08, .03), (.64, .08, .03), (.64, .02, .02)], .03), .008, D)
    q.box((.03, .10, .12), (-.39, 0, 0), D, bevel=.006); [q.rod((-.47, y, -.055), (-.47, y, .055), .015, simple('Grip', (.05, .03, .018), .6), n=14) or tube(q, bend([(-.39, y * .7, -.05), (-.47, y, -.062), (-.47, y, .062), (-.39, y * .7, .05)], .02), .007, D) for y in (-.055, .055)]; q.box((.014, .03, .045), (.12, 0, .095), D, bevel=.003); q.box((.02, .05, .05), (-.24, 0, .10), D, bevel=.004)
def m240(k, at, yaw=0, pitch=0):
    """7.62 mm machine gun, 1.26 m."""
    q = At(k, at, yaw, pitch); D = DARK(); q.box((.38, .050, .085), (-.06, 0, 0), D, bevel=.005); q.box((.20, .062, .030), (0, 0, .052), D, bevel=.006); q.prism([(-.25, -.035), (-.25, .035), (-.46, .045), (-.50, .035), (-.50, -.075), (-.46, -.080)], -.020, .020, D, bevel=.008); q.prism([(-.16, -.04), (-.11, -.04), (-.13, -.15), (-.18, -.15)], -.016, .016, D, bevel=.006)
    q.rod((.13, 0, .015), (.74, 0, .015), .0125, D, r2=.010, n=16); q.rod((.13, 0, -.030), (.46, 0, -.030), .011, D, n=14); [q.rod((x, 0, .015), (x + .008, 0, .015), .019, D, n=16) for x in [.15 + i * .022 for i in range(12)]]; q.rod((.72, 0, .015), (.80, 0, .015), .016, D, n=16); q.box((.012, .010, .05), (.62, 0, .045), D, bevel=.002); tube(q, bend([(.16, .0, .03), (.16, .05, .06), (.30, .05, .06), (.30, 0, .03)], .02), .006, D)
def kord(k, at, yaw=0, pitch=0):
    """Russian 12.7 mm: finned barrel, conical flash hider, boxy receiver."""
    q = At(k, at, yaw, pitch); D = DARK(); q.box((.60, .075, .100), (-.16, 0, 0), D, bevel=.008); q.box((.26, .085, .036), (-.10, 0, .062), D, bevel=.008); q.rod((.14, 0, .012), (1.00, 0, .012), .022, D, r2=.018, n=18); [q.rod((x, 0, .012), (x + .010, 0, .012), .029, D, n=18) for x in [.18 + i * .026 for i in range(14)]]
    q.rod((.98, 0, .012), (1.14, 0, .012), .020, D, r2=.038, n=18); q.rod((1.138, 0, .012), (1.142, 0, .012), .030, BORE(), n=16); q.rod((.14, 0, -.032), (.62, 0, -.032), .013, D, n=12); q.box((.10, .10, .10), (-.42, 0, -.01), D, bevel=.012)
def crows(k, at, M, yaw=0, gun=m2):
    """Remote weapon station: bearing, two-armed cradle, sight housing with its two windows, ammunition box and chute."""
    q = At(k, at, yaw); S = STEEL(); q.cyl(.245, .045, (0, 0, .022), M, n=48, bevel=.010); q.cyl(.20, .075, (0, 0, .080), M, n=44, bevel=.012); [bolt(q, (.222 * math.cos(R(a)), .222 * math.sin(R(a)), .048), (0, 0, 1), .009, .010, M) for a in range(0, 360, 30)]
    q.box((.34, .40, .040), (0, 0, .135), M, bevel=.012)
    for y in (-.175, .155): q.prism([(-.16, .14), (.16, .14), (.11, .30), (.07, .40), (-.07, .40), (-.12, .30)], y - .020, y + .020, M, bevel=.010); q.cyl(.062, .062, (0, y, .345), M, (90, 0, 0), n=28, bevel=.008); [bolt(q, (.042 * math.cos(R(a)), y + (.034 if y > 0 else -.034), .345 + .042 * math.sin(R(a))), (0, 1 if y > 0 else -1, 0), .006, .008, S) for a in range(0, 360, 60)]
    q.box((.62, .13, .040), (.03, -.01, .275), M, bevel=.010); [q.box((.05, .13, .07), (x, -.01, .30), S, bevel=.008) for x in (-.16, .24)]; gun(q, (.10, -.01, .365), 0, 0)
    # sight: a chamfered housing with a sun hood over a day window and a smaller thermal one
    q.prism([(-.17, .20), (.15, .20), (.19, .24), (.19, .40), (.15, .445), (-.13, .445), (-.17, .40)], -.43, -.215, M, bevel=.012); q.box((.10, .235, .012), (.225, -.322, .438), M, bevel=.004); [q.box((.10, .010, .20), (.225, y, .335), M, bevel=.004) for y in (-.435, -.210)]
    q.rod((.180, -.375, .345), (.203, -.375, .345), .052, S, n=28); q.rod((.200, -.375, .345), (.207, -.375, .345), .043, glass(), n=28); q.rod((.180, -.268, .345), (.203, -.268, .345), .036, S, n=24); q.rod((.200, -.268, .345), (.207, -.268, .345), .029, glass(), n=24); q.box((.012, .06, .035), (.196, -.268, .262), glass(), bevel=.003)
    [q.box((.20, .010, .012), (-.02, -.436, .25 + i * .028), M, bevel=.002) for i in range(6)]; tube(q, bend([(-.14, -.32, .22), (-.24, -.30, .16), (-.20, -.14, .10), (-.10, -.05, .10)], .07), .014, simple('Cable', (.012, .012, .012), .6), 8)
    q.box((.36, .17, .235), (-.03, .285, .285), M, bevel=.012); q.box((.38, .19, .024), (-.03, .285, .405), M, bevel=.008); q.box((.05, .02, .07), (.10, .378, .375), S, bevel=.005); [q.box((.30, .008, .014), (-.03, .372, z), M, bevel=.002) for z in (.21, .27, .33)]; belt(q, [(.09, .19, .40), (.10, .12, .425), (.11, .04, .405)], 11, L=.12)
def smoke(k, at, yaw, M, cols=3, rows=2, r=.040, pitch=22, fan=9, gap=.105):
    """Smoke grenade dischargers fanned on their bracket, with capped mouths and cable tails."""
    q = At(k, at, yaw); q.box((.045, gap * cols + .03, gap * rows + .04), (-.05, 0, .0), M, bevel=.010); [bolt(q, (-.024, y * gap * cols * .5, z * gap * rows * .42), (1, 0, 0), .009, .010, STEEL()) for y in (-1, 1) for z in (-1, 1)]
    for i in range(cols):
        for j in range(rows):
            y, z = (i - (cols - 1) / 2) * gap, (j - (rows - 1) / 2) * gap; d = Vector((math.cos(R(pitch)) * math.cos(R(fan * (i - (cols - 1) / 2))), math.cos(R(pitch)) * math.sin(R(fan * (i - (cols - 1) / 2))), math.sin(R(pitch)))); a = Vector((-.045, y, z))
            q.rod(a, a + d * .20, r, M, n=22); q.rod(a + d * .17, a + d * .205, r * 1.10, M, n=22); q.rod(a + d * .203, a + d * .210, r * .90, RUBBER(), n=20); q.rod(a - d * .0, a + d * .03, r * 1.12, M, n=22)
def antenna(k, at, lean=(-.25, 0), h=2.2):
    x, y, z = at; q = At(k, at); q.cyl(.070, .022, (0, 0, .011), STEEL(), n=20); [bolt(q, (.054 * math.cos(R(a)), .054 * math.sin(R(a)), .024), (0, 0, 1), .007, .01) for a in range(0, 360, 60)]; q.cyl(.050, .11, (0, 0, .077), DARK(), r2=.040, n=22, bevel=.006); [q.cyl(.033 - i * .0025, .014, (0, 0, .142 + i * .020), RUBBER(), n=18, bevel=.004) for i in range(6)]
    P = [Vector((lean[0] * t * t, lean[1] * t * t, .25 + h * t)) for t in [i / 12 for i in range(13)]]; [q.rod(a, b, .0095 * (1 - i * .055), DARK(), r2=.0095 * (1 - (i + 1) * .055), n=8) for i, (a, b) in enumerate(zip(P, P[1:]))]
def cable(k, pts, r=.017, eyes=True):
    """Twisted steel tow rope lying along the points, with spliced eyes."""
    P = bend(pts, .16, 7); fine = []
    for a, b in zip(P, P[1:]): n = max(1, int((b - a).length / .030)); fine += [a.lerp(b, i / n) for i in range(n)]
    fine.append(P[-1])
    for s in range(5):
        L = []; turn = 0
        for i, p in enumerate(fine): d = (fine[min(i + 1, len(fine) - 1)] - fine[max(i - 1, 0)]).normalized(); u = Vector((0, 0, 1)) - d * d.z; u = u.normalized() if u.length > .1 else d.orthogonal().normalized(); t = d.cross(u); w = turn + 2 * math.pi * s / 5; L.append(p + (u * math.cos(w) + t * math.sin(w)) * r * .55); turn += .42
        tube(k, L, r * .52, STEEL(), 5)
    if eyes:
        for e, f in ((fine[0], fine[3]), (fine[-1], fine[-4])): d = (e - f).normalized(); s = Vector((0, 0, 1)).cross(d).normalized(); k.rod(f, e, r * 1.5, STEEL(), n=12); tube(k, [e + d * (.055 + .060 * math.cos(w)) + s * .042 * math.sin(w) for w in [2 * math.pi * i / 16 for i in range(16)]], r * .9, STEEL(), 8, closed=True)
def rack(k, line, z0, z1, rails=4, step=.30, r=.0125, feet=.22, inward=None, mat=None):
    """Welded tube basket following a line of (x,y): rails, uprights and floor bars reaching inward."""
    m = mat or STEEL(); L = [Vector((*p, 0)) for p in line]
    for i in range(rails): z = z0 + (z1 - z0) * i / (rails - 1); tube(k, bend([(p.x, p.y, z) for p in L], .06), r * (1.25 if i == rails - 1 else 1), m)
    for a, b in zip(L, L[1:]):
        n = max(1, round((b - a).length / step)); d = (b - a).normalized(); s = Vector((-d.y, d.x, 0)); s = s if inward is None or s.dot(Vector((*inward, 0)) - (a + b) / 2) > 0 else -s
        for i in range(n + 1): p = a.lerp(b, i / n); k.rod((p.x, p.y, z0), (p.x, p.y, z1), r, m, n=8); q = p + s * feet; k.rod((p.x, p.y, z0), (q.x, q.y, z0), r * .9, m, n=8)
def louvres(k, x0, x1, y0, y1, z, M, step=.062, tilt=32, frame=.045, dark=None):
    """An air grille lying in a deck: a dark well, slanted blades and a raised frame."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; k.box((abs(x1 - x0), abs(y1 - y0), .012), (cx, cy, z - .006), dark or BORE(), bevel=0); n = int(abs(x1 - x0) / step); [k.box((step * 1.02, abs(y1 - y0) - frame, .008), (x0 + (x1 - x0) * (i + .5) / n, cy, z + .016), M, rot=(0, tilt, 0), bevel=.002) for i in range(n)]
    [k.box((frame, abs(y1 - y0) + frame, .045), (x, cy, z + .016), M, bevel=.008) for x in (x0, x1)]; [k.box((abs(x1 - x0), frame, .045), (cx, y, z + .016), M, bevel=.008) for y in (y0, y1)]; k.box((abs(x1 - x0), .022, .034), (cx, cy, z + .018), M, bevel=.004)
def tools(k, at, yaw=0):
    """Shovel, pickaxe handle and crowbar strapped to a plate."""
    q = At(k, at, yaw); w = simple('ToolWood', (.16, .095, .045), .7, noise=.4, nscale=12); S = STEEL(); q.rod((-.62, 0, .03), (.28, 0, .03), .017, w, n=12); q.prism([(.26, .018), (.60, .018), (.66, .030), (.60, .040), (.26, .040)], -.105, .105, S, bevel=.008); q.box((.05, .13, .026), (-.64, 0, .03), w, bevel=.010); q.rod((-.60, .16, .03), (.40, .16, .03), .020, w, n=12); q.rod((-.62, .27, .028), (.62, .27, .028), .013, S, n=6); [q.box((.035, .40, .012), (x, .13, .052), STRAP(), bevel=.003) for x in (-.34, .12)]
