"""Fittings shared by the helicopters, jets and drones: shaped hulls, doors that follow the skin, vents, lights, framed glass, rotor heads."""
from kit import *
import parts as PT
from mathutils.bvhtree import BVHTree
def ease(xs, ys, x):
    """Smooth curve through the points that never overshoots them (xs falling)."""
    n = len(xs); i = next((i for i in range(n - 1) if xs[i] >= x >= xs[i + 1]), 0 if x > xs[0] else n - 2); h = xs[i + 1] - xs[i]; t = min(1, max(0, (x - xs[i]) / h)); sl = [(ys[j + 1] - ys[j]) / (xs[j + 1] - xs[j]) for j in range(n - 1)]
    def m(j):
        if j == 0: return sl[0]
        if j == n - 1: return sl[-1]
        a, b = sl[j - 1], sl[j]; return 0. if a * b <= 0 else 2 * a * b / (a + b)
    a, b = m(i) * h, m(i + 1) * h; return (2 * t**3 - 3 * t**2 + 1) * ys[i] + (t**3 - 2 * t**2 + t) * a + (-2 * t**3 + 3 * t**2) * ys[i + 1] + (t**3 - t**2) * b
class Fit:
    def hull(s, st, m=None, sub=4, y=0., both=False, bevel=.05, seg=3, rake=None):
        """A fuselage of flat faces with rounded corners. Each station: x, then half-outline points (y, z) from the belly line up to the spine."""
        xs = [q[0] for q in st]; n = len(st[0]) - 1; X = [xs[i] + (xs[i + 1] - xs[i]) * j / sub for i in range(len(xs) - 1) for j in range(sub)] + [xs[-1]]; row = [[(ease(xs, [q[1 + p][0] for q in st], x), ease(xs, [q[1 + p][1] for q in st], x)) for p in range(n)] for x in X]
        for sy in ((1, -1) if both else (1,)):
            v, f = [], []; N = 2 * n
            for x, r in zip(X, row): v += [(x, sy * y + a, z) for a, z in r] + [(x, sy * y - a, z) for a, z in reversed(r)]
            if rake: L, ky, kz, z0 = rake; v = [(x + (ky * abs(b - sy * y) * (1 if (b - sy * y) * sy > 0 else -1) + kz * (z - z0)) * max(0, (x - X[0] + L) / L), b, z) for x, b, z in v]   # a mouth cut back at a slant
            f = [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i) for j in range(len(X) - 1) for i in range(N)] + [tuple(range(N)), tuple(range((len(X) - 1) * N, len(X) * N))]
            me = bpy.data.meshes.new('h'); me.from_pydata(v, [], f); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0005); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); o = s.k._add(me, m or s.M, (0, 0, 0), (0, 0, 0), bevel, seg=seg); o.modifiers['b'].angle_limit = R(16)
    def cut(s, V, F, mat, depth=0):
        """Hollows the skin out with a closed shape; the new walls take mat."""
        me = bpy.data.meshes.new('cut'); me.from_pydata(V, [], F); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.materials.append(mat); c = bpy.data.objects.new('cut', me); bpy.context.collection.objects.link(c); lo, hi = [[g(v[i] for v in V) for i in range(3)] for g in (min, max)]; bpy.context.view_layer.update()
        for o in s.k.obs:
            if o.get('part', 'body') != 'body' or not o.data.materials or o.data.materials[0] not in (s.M, s.R, s.M2): continue
            q = [o.matrix_world @ Vector(b) for b in o.bound_box]
            if any(max(p[i] for p in q) < lo[i] or min(p[i] for p in q) > hi[i] for i in range(3)): continue
            for m in o.modifiers: m.show_viewport = m.type != 'EDGE_SPLIT'
            b = o.modifiers.new('cut', 'BOOLEAN'); b.object = c; b.operation = 'DIFFERENCE'; b.solver = 'EXACT'; b.material_mode = 'TRANSFER'; bpy.context.view_layer.update(); new = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            if not len(new.polygons): o.modifiers.remove(b); continue
            o.modifiers.clear(); o.data = new; new.polygons.foreach_set('use_smooth', [True] * len(new.polygons)); e = o.modifiers.new('e', 'EDGE_SPLIT'); e.split_angle = R(30)
        bpy.data.objects.remove(c)
    def duct(s, lip, depth=1.6, shrink=.93, end=.80, fan=None):
        """Hollows an air intake back from its lip (a ring of points) and puts the engine's first fan at the far end."""
        c = sum((Vector(p) for p in lip), Vector()) / len(lip); P = [c + (Vector(p) - c) * shrink for p in lip]; n = len(P); back = [Vector((c.x - depth, c.y + (p.y - c.y) * end, c.z + (p.z - c.z) * end)) for p in P]; V = [tuple(p + Vector((.6, 0, 0))) for p in P] + [tuple(p) for p in P] + [tuple(p) for p in back]
        s.cut(V, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in (0, 1) for i in range(n)] + [tuple(range(n)), tuple(range(2 * n, 3 * n))], simple('Duct', (.045, .047, .048), .5)); r = min(max(p.y for p in back) - c.y, max(p.z for p in back) - c.z) * .98; x = c.x - depth + .03; s.k.rod((x, c.y, c.z), (x + .02, c.y, c.z), r, s.B, n=36); [s.k.box((.02, r * .80, .05), (x + .05, c.y + r * .55 * math.cos(a), c.z + r * .55 * math.sin(a)), s.S, rot=(math.degrees(a), 25, 0), bevel=0) for a in (i * math.pi / 9 for i in range(18))]; s.k.sphere(r * .22, (x + .06, c.y, c.z), s.D)
    def cockpit_(s, secs, seats, frames=(), floor=.62, tint=(.30, .30, .28), suit=(.050, .055, .036), hud=True, helmet=(.40, .40, .38), rim=.035):
        """A clear canopy over a real cockpit: hollowed tub, seat, pilot, instrument hood and head-up display."""
        k = s.k; cab = simple('Cabin', (.020, .021, .022), .75); mid = secs[1:-1]; v = []
        for x, zc, w, h, q in mid: a = max(.05, w - .065); v += [(x, -a, zc - floor), (x, a, zc - floor), (x, a, zc + h + .4), (x, -a, zc + h + .4)]
        n = len(mid); s.cut(v, [(j * 4 + i, j * 4 + (i + 1) % 4, j * 4 + 4 + (i + 1) % 4, j * 4 + 4 + i) for j in range(n - 1) for i in range(4)] + [(0, 1, 2, 3), tuple(range(4 * n - 4, 4 * n))], cab)
        xs = [q[0] for q in secs]; at = lambda x: [ease(xs, [q[i] for q in secs], x) for i in range(1, 5)]; N = 26; X = [xs[i] + (xs[i + 1] - xs[i]) * j / 5 for i in range(len(xs) - 1) for j in range(5)] + [xs[-1]]
        def ring(x, g=1.): zc, w, h, q = at(x); return [Vector((x, w * g * math.copysign(abs(math.cos(t)) ** (2 / q), math.cos(t)), zc + h * g * math.copysign(abs(math.sin(t)) ** (2 / q), math.sin(t)))) for t in (R(-6 + 192 * i / N) for i in range(N + 1))]
        V = [tuple(p) for x in X for p in ring(x)]; k.part = 'glass'; k.mesh(V, [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(len(X) - 1) for i in range(N)], clear(tint), bevel=0); k.part = 'body'
        for i in (1, N - 1): PT.tube(k, [ring(x, 1.004)[i] for x in X[1:-1]], rim * .7, s.M, 8)
        for x in frames: PT.tube(k, ring(x, 1.002)[1:-1], rim, s.M, 8); PT.tube(k, ring(x + .05, 1.004)[1:-1], .010, s.RB, 6)
        for i, x in enumerate(seats): s.crew(x, at(x)[0], at(x)[2], suit, helmet, hud and i == 0, at(x + .75)[1])
    def crew(s, x, z, h, suit, helmet, hud, w):
        """Pilot in an ejection seat, head just under the glass: x is the seat back, z the sill, h the height of glass above it."""
        k = s.k; F = simple('FlightSuit', suit, .9, noise=.3, nscale=30); H = simple('Helmet', helmet, .35); V = simple('Visor', (.010, .010, .012), .05); ST = simple('Seat', (.030, .032, .032), .7); g = simple('Harness', (.10, .095, .075), .9); t = z + h - .20   # t: middle of the helmet
        k.box((.13, .46, .74), (x - .16, 0, t - .24), ST, rot=(0, -14, 0), bevel=.03); k.box((.15, .30, .22), (x - .24, 0, t + .02), ST, rot=(0, -14, 0), bevel=.03); [k.rod((x - .30, y, t + .13), (x - .12, y, t - .60), .022, s.S, n=10) for y in (-.19, .19)]; [k.box((.05, .05, .05), (x - .20, y, t + .13), simple('SeatMark', (.45, .32, .02), .6), bevel=.008) for y in (-.12, .12)]
        k.sphere(.135, (x, 0, t), H, scale=(1.12, .98, 1.06)); k.sphere(.128, (x + .030, 0, t + .010), V, scale=(1.08, .98, .72)); k.sphere(.062, (x + .125, 0, t - .085), ST, scale=(1.1, 1.0, 1.1)); PT.tube(k, [(x + .17, 0, t - .11), (x + .18, .05, t - .22), (x + .10, .14, t - .34)], .020, ST, 8)
        k.sphere(.20, (x - .02, 0, t - .36), F, scale=(.80, 1.12, 1.15)); [k.sphere(.085, (x - .02, y, t - .24), F, scale=(1, 1, .95)) for y in (-.21, .21)]; [k.rod((x - .01, y, t - .25), (x + .17, y * 1.05, t - .48), .058, F, n=14) for y in (-.235, .235)]; [k.rod((x + .17, y * 1.05, t - .48), (x + .42, y * .75, t - .46), .046, F, n=14) for y in (-.235, .235)]; [k.sphere(.05, (x + .44, y * .72, t - .455), ST) for y in (-.235, .235)]; [PT.tube(k, [(x - .10, y, t - .15), (x + .06, y * .95, t - .22), (x + .145, y * .7, t - .36), (x + .13, y * .4, t - .5)], .016, g, 6) for y in (-.12, .12)]
        k.sphere(.10, (x - .01, 0, t - .15), F, scale=(1, 1, .8)); c = x + .62; ww = min(.40, w * .80); k.prism([(c - .05, t - .60), (c - .05, t - .19), (c + .05, t - .15), (c + .42, t - .22), (c + .42, t - .60)], -ww, ww, simple('Hood', (.012, .012, .013), .9), bevel=.05, seg=3); [k.box((.006, .11, .10), (c - .054, y, t - .33), simple('Screen', (.02, .07, .05), .2, emit=.6), bevel=.004) for y in (-.13, .13)]; [k.box((.70, .09, .06), (x + .28, y, t - .50), ST, bevel=.01) for y in (-ww * .98, ww * .98)]
        if hud: k.box((.10, .15, .07), (c + .06, 0, t - .13), s.D, bevel=.01); [k.rod((c + .02, y, t - .11), (c + .12, y, t + .07), .008, s.D, n=8) for y in (-.085, .085)]; kp = k.part; k.part = 'glass'; k.box((.004, .16, .20), (c + .075, 0, t - .015), clear((.30, .42, .32)), rot=(0, 29, 0), bevel=0); k.part = kp
    def groove(s, pts, side, w=.012, m=None, near=40., lift=.003):
        """The gap round a flap, rudder or panel: a thin dark line on the skin."""
        H = []
        for a, b in zip(pts, pts[1:]):
            n = max(1, int(math.dist(a, b) / .2)); H += [s.on(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, side, near) for i in range(n)]
        H.append(s.on(*pts[-1], side, near)); H = [h for h in H if h]
        if len(H) < 2: return
        v = []
        for i, (p, n) in enumerate(H): d = (H[min(i + 1, len(H) - 1)][0] - H[max(0, i - 1)][0]).normalized(); o = d.cross(n).normalized() * w; v += [tuple(p + n * lift + o), tuple(p + n * lift - o)]
        s.k.mesh(v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(H) - 1)], m or s.D, bevel=0)
    def flap(s, pts, w=.014, both=True, faces=('top', 'under')):
        """Cut lines round a moving surface, on both wings and both faces, with its hinge covers."""
        for f in faces: [s.groove([(x, g * y) for x, y in pts], f, w) for g in ((1, -1) if both else (1,))]
    def wicks(s, a, b, n):
        """Static dischargers trailing from an edge between two points (mirrored)."""
        for i in range(n):
            p = Vector(a).lerp(Vector(b), (i + .5) / n)
            for g in (1, -1): s.k.rod((p.x + .02, g * p.y, p.z), (p.x - .16, g * p.y, p.z - .01), .005, s.D, n=6)
    def strip(s, u0, u1, w0, w1, side): s.door(u0, u1, w0, w1, side, .005, simple('FormLight', (.36, .38, .20), .4), 0, False)
    def skin(s):
        """Freezes the shapes made so far as the surface that doors and fittings are laid on."""
        dg = bpy.context.evaluated_depsgraph_get(); bpy.context.view_layer.update(); V, F = [], []
        for o in s.k.obs:
            if o.get('part', 'body') != 'body': continue
            me = o.evaluated_get(dg).to_mesh(); b = len(V); V += [o.matrix_world @ v.co for v in me.vertices]; F += [[i + b for i in p.vertices] for p in me.polygons]
        s.sk = BVHTree.FromPolygons(V, F)
    def on(s, u, w, side, near=40.):
        """The point of the skin seen from one side: 1 left, -1 right (u, w = x, z); 'top' or 'under' (u, w = x, y)."""
        if side in ('top', 'under'): g = 1 if side == 'top' else -1; h = s.sk.ray_cast(Vector((u, w, g * near)), Vector((0, 0, -g)))
        else: h = s.sk.ray_cast(Vector((u, side * near, w)), Vector((0, -side, 0)))
        if h[0] is None: return None
        n = h[1]; d = Vector((0, 0, g)) if side in ('top', 'under') else Vector((0, side, 0)); return h[0], (n if n.dot(d) > 0 else -n)
    def door(s, u0, u1, w0, w1, side, th=.012, m=None, latch=2, hinge=True, cut=.0, near=40.):
        """A cover plate lying on the skin with a gap round it, latches on one edge and hinges on the other."""
        nu, nw = max(2, int(abs(u1 - u0) / .16) + 1), max(2, int(abs(w1 - w0) / .16) + 1); G = {}
        for i in range(nu):
            for j in range(nw):
                a, b = i / (nu - 1), j / (nw - 1); u, w = u0 + (u1 - u0) * a, w0 + (w1 - w0) * b
                if cut and i in (0, nu - 1) and j in (0, nw - 1): u += cut * (1 if i == 0 else -1) * (1 if u1 > u0 else -1)
                h = s.on(u, w, side, near)
                if not h: return
                G[i, j] = h
        ys = [G[q][0] for q in G]; d = max(p.y for p in ys) - min(p.y for p in ys) if side in (1, -1) else max(p.z for p in ys) - min(p.z for p in ys)
        if d > .5: return
        ix = {q: i for i, q in enumerate(G)}; N = len(G); v = [p + n * th for p, n in G.values()] + [p - n * .01 for p, n in G.values()]; f = [(ix[i, j], ix[i + 1, j], ix[i + 1, j + 1], ix[i, j + 1]) for i in range(nu - 1) for j in range(nw - 1)]
        rim = [(i, 0) for i in range(nu)] + [(nu - 1, j) for j in range(1, nw)] + [(i, nw - 1) for i in range(nu - 2, -1, -1)] + [(0, j) for j in range(nw - 2, 0, -1)]; f += [(ix[a], ix[b], ix[b] + N, ix[a] + N) for a, b in zip(rim, rim[1:] + rim[:1])]; s.k.mesh([tuple(q) for q in v], f, m or s.M, bevel=.004)
        P = [G[q][0] + G[q][1] * .001 for q in rim]; s.k.mesh(*s.ribbon([G[q] for q in rim], .012), s.D, bevel=0)
        def dot(u, w, r=.014, h=.006):
            q = s.on(u, w, side, near)
            if q: s.k.rod(q[0] + q[1] * th * .8, q[0] + q[1] * (th + h), r, s.S, n=8)
        for i in range(latch): dot(u0 + (u1 - u0) * (i + .5) / latch, w0 + (w1 - w0) * .10)
        if hinge:
            for i in (.2, .8):
                q = s.on(u0 + (u1 - u0) * i, w1, side, near)
                if q: s.k.box((.07, .03, .03), q[0] + q[1] * .008, s.M, bevel=.006)
    def ribbon(s, hits, w):
        """A thin dark line lying on the skin round a closed row of points."""
        v = []; n = len(hits); c = sum((h[0] for h in hits), Vector()) / n
        for p, nn in hits: out = (p - c) - nn * (p - c).dot(nn); out = out.normalized() if out.length else Vector((1, 0, 0)); v += [tuple(p + nn * .003 - out * .004), tuple(p + nn * .003 + out * w)]
        return v, [(2 * i, 2 * i + 1, 2 * ((i + 1) % n) + 1, 2 * ((i + 1) % n)) for i in range(n)]
    def seam(s, pts, side, r=.006, m=None, near=40.):
        """A raised joint or strip running over the skin through the points."""
        out = []
        for a, b in zip(pts, pts[1:]):
            L = math.dist(a, b); k = max(1, int(L / .15))
            for i in range(k): h = s.on(a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k, side, near); h and out.append(h[0] + h[1] * r * .4)
        h = s.on(*pts[-1], side, near); h and out.append(h[0] + h[1] * r * .4); len(out) > 1 and PT.tube(s.k, out, r, m or s.M, 6)
    def grille(s, u0, u1, w0, w1, side, n=6, near=40.):
        """A dark opening with slats across it."""
        s.door(u0, u1, w0, w1, side, .004, s.B, 0, False, near=near)
        for i in range(n + 1): s.seam([(u0, w0 + (w1 - w0) * i / n), (u1, w0 + (w1 - w0) * i / n)], side, .011, s.M, near)
        for u in (u0, u1): s.seam([(u, w0), (u, w1)], side, .014, s.M, near)
    def pod(s, x, y, z, r, m, h=.03): return s.k.rod((x, y, z), (x, y + (h if y > 0 else -h), z), r, m, n=20, bevel=h * .3)
    def light(s, x, y, z, c, r=.035): s.k.sphere(r, (x, y, z), simple('L%d%d%d' % tuple(int(q * 9) for q in c), c, .15), scale=(1.5, 1, .8))
    def glazed(s, pts, fr=.030, m=None, bulge=.012):
        """One pane in its painted frame; a wiper-thin rubber seal runs inside the frame."""
        P = [Vector(p) for p in pts]; c = sum(P, Vector()) / len(P); n = sum(((P[i] - c).cross(P[(i + 1) % len(P)] - c) for i in range(len(P))), Vector()).normalized(); n = n if n.dot(c - Vector((c.x, 0, c.z - .6))) > 0 else -n
        s.k.mesh([tuple(p) for p in P] + [tuple(c + n * bulge)], [(i, (i + 1) % len(P), len(P)) for i in range(len(P))], m or s.G, bevel=0)
        for a, b in zip(P, P[1:] + P[:1]): d = (b - a).normalized(); o = d.cross(n); o = o if o.dot(c - a) > 0 else -o; w = [a - o * fr * .6, b - o * fr * .6, b + o * fr, a + o * fr]; s.k.mesh([tuple(p + n * .022) for p in w] + [tuple(p - n * .02) for p in w], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], s.M, bevel=.008); s.k.rod(a + o * (fr + .006) + n * .010, b + o * (fr + .006) + n * .010, .008, s.RB, n=6)
        k = max(2, int((P[1] - P[0]).length / .16)); [PT.bolt(s.k, tuple(P[0].lerp(P[1], (i + .5) / k) + n * .020), tuple(n), .009, .006, s.S) for i in range(k)]
def blade(s, x, y, z, a, r0, r1, c, rev=1, droop=.006, sweep=.34, tip='yellow'):
    """One rotor blade: aerofoil section, twist, droop, metal leading edge, trim tab, weights and swept tip."""
    k = s.k; ca, sa = math.cos(a), math.sin(a); W = lambda u, v, w: (x + u * ca - v * sa, y + u * sa + v * ca, z + w); BL = simple('Blade', (.034, .036, .036), .6, noise=.3, nscale=6); F = [(0, 0), (.04, .055), (.16, .085), (.38, .075), (.72, .035), (1, .004), (.72, -.012), (.38, -.032), (.16, -.040), (.04, -.026)]
    us = [r0, r0 + .30, r0 + .55, r0 + (r1 - r0) * .25, r0 + (r1 - r0) * .5, r0 + (r1 - r0) * .75, r1 * .93, r1 * .97, r1]; v = []
    for u in us:
        t = (u - r0) / (r1 - r0); w = c * (.34 if u == r0 else .55 if u < r0 + .4 else 1. if u < r1 * .95 else .86 if u < r1 else .62); off = -sweep * max(0, (u - r1 * .93) / (r1 * .07)) ** 1.3; tw = R(9 - 10 * t); dz = -droop * (u - r0) ** 2
        for e, h in F: p, q = (.25 - e) * w, h * w; v.append(W(u, rev * (p * math.cos(tw) - q * math.sin(tw) + off), p * math.sin(tw) + q * math.cos(tw) + dz))
    n = len(F); mk = lambda i0, i1, js, m: k.mesh(v, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in js for i in range(i0, i1)], m, bevel=0)
    J = len(us) - 1; mk(1, n - 1, range(J - 1), BL); mk(0, 1, range(J), s.S); mk(n - 1, n, range(J), s.S); mk(1, n - 1, (J - 1,), simple('BladeTip', (.42, .33, .05) if tip == 'yellow' else (.40, .07, .03), .6)); k.mesh(v[:n], [tuple(range(n))], BL, bevel=0); k.mesh(v[-n:], [tuple(range(n))], BL, bevel=0)
    u = r1 * .72; dz = -droop * (u - r0) ** 2; k.box((.6, .07, .006), W(u, -rev * c * .78, dz + .002), s.S, rot=(0, 0, math.degrees(a)), bevel=0); return W
def rotorhead(s, x, y, z, n, r0, r1, c, turn=0., rev=1, plate=-.42, kind='strap', **q):
    """Hub, pitch housings, lag dampers, droop stops, pitch links down to a swash plate, then the blades."""
    k = s.k; k.cyl(.23, .16, (x, y, z), s.M, n=40, bevel=.02); k.cyl(.30, .035, (x, y, z + .07), s.S, n=40, bevel=.008); k.cyl(.30, .035, (x, y, z - .07), s.S, n=40, bevel=.008); k.cyl(.15, .16, (x, y, z + .15), s.M, r2=.10, n=32, bevel=.02); [k.cyl(.018, .03, (x + .24 * math.cos(i * math.pi / 6), y + .24 * math.sin(i * math.pi / 6), z + .095), s.S, n=6, bevel=0) for i in range(12)]
    k.cyl(.34, .05, (x, y, z + plate), s.S, n=44, bevel=.012); k.cyl(.29, .05, (x, y, z + plate - .07), s.M, n=44, bevel=.012); [k.rod((x + .30 * math.cos(t), y + .30 * math.sin(t), z + plate - .07), (x + .24 * math.cos(t + .15), y + .24 * math.sin(t + .15), z + plate - .55), .020, s.S, n=10) for t in (.4, 2.5, 4.6)]
    for i in range(n):
        a = R(turn) + 2 * math.pi * i / n; ca, sa = math.cos(a), math.sin(a); W = lambda u, v, w: (x + u * ca - v * sa, y + u * sa + v * ca, z + w); dg = math.degrees(a)
        k.box((r0 - .16, .15, .030), W((r0 + .16) / 2 - .04, 0, .030), s.S, rot=(0, 0, dg), bevel=.006); k.box((r0 - .16, .15, .030), W((r0 + .16) / 2 - .04, 0, -.030), s.S, rot=(0, 0, dg), bevel=.006); k.rod(W(.34, 0, 0), W(r0 * .84, 0, 0), .085, s.M, n=20, bevel=.02); k.rod(W(.40, 0, 0), W(.45, 0, 0), .102, s.S, n=20, bevel=.01); k.box((.22, .24, .13), W(r0 * .92, 0, 0), s.M, rot=(0, 0, dg), bevel=.025)
        [k.rod(W(r0 * .90 + e, g, -.09), W(r0 * .90 + e, g, .09), .026, s.S, n=12) for e in (-.04, .08) for g in (-.075, .075)]; [k.rod(W(.24, g * .17, .02), W(r0 * .84, g * .13, .02), .030, s.D, n=14, bevel=.006) for g in (-1, 1)]; [k.rod(W(.30, g * .165, .02), W(.42, g * .155, .02), .042, s.S, n=14, bevel=.006) for g in (-1, 1)]
        h = W(.50, rev * .22, -.02); k.rod(W(.50, 0, -.02), h, .032, s.S, n=12); b = W(.30, rev * .20, plate + .02); k.rod(h, b, .018, s.S, n=10); [k.sphere(.034, p, s.D) for p in (h, b)]; PT.tube(k, [W(.10, .06, .10), W(.35, .10, .16), W(r0 * .8, .06, .10), W(r0 + .1, .03, .04)], .010, s.D, 6); blade(s, x, y, z, a, r0 - .06, r1, c, rev, **q)
def wheel(s, x, y, r, w, m=None):
    k = s.k; k.lathe([(r * .56, -.42 * w), (r * .80, -.50 * w), (r * .95, -.40 * w), (r, -.18 * w), (r, .18 * w), (r * .95, .40 * w), (r * .80, .50 * w), (r * .56, .42 * w)], (x, y, r), 1, RUBBER(), n=48); k.rod((x, y - w * .40, r), (x, y + w * .40, r), r * .57, m or s.M, n=36, bevel=.012); g = 1 if y >= 0 else -1; k.rod((x, y + g * w * .40, r), (x, y + g * w * .50, r), r * .20, s.S, n=20, bevel=.01); [k.rod((x + r * .38 * math.cos(i * math.pi / 4), y + g * w * .39, r + r * .38 * math.sin(i * math.pi / 4)), (x + r * .38 * math.cos(i * math.pi / 4), y + g * w * .43, r + r * .38 * math.sin(i * math.pi / 4)), .014, s.S, n=8) for i in range(8)]; [k.rod((x, y + o * w, r), (x, y + (o + .035) * w, r), r * 1.004, s.D, n=48) for o in (-.12, .09)]
