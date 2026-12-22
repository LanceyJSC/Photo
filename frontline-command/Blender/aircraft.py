"""Aircraft built from reference photos to real size (metres, nose along +x): F-16C, F-35A/B, Typhoon, Su-35S, Su-57, J-10C, J-20, B-1B, H-6K, MQ-9, Lancet, Wing Loong II.
What they fire is modelled too. Stores on pylons are the parts store0, store1 ...; aircraft with bays have an open bay as the part doors. export.py saves both apart,
so a missile that is fired really leaves the aircraft."""
from kit import *
from mathutils.bvhtree import BVHTree
FOIL = [(0, 0), (.03, .42), (.12, .78), (.30, 1.), (.55, .84), (.80, .42), (1, .03), (.80, -.30), (.55, -.62), (.30, -.76), (.12, -.62), (.03, -.36)]
SKIN = dict(us=(.215, .235, .255), f35=(.120, .124, .128), uk=(.300, .325, .345), su35=(.330, .455, .530), su57=(.500, .555, .590), j10=(.205, .225, .240), j20=(.115, .130, .145), b1=(.095, .110, .118), h6=(.560, .575, .575), drone=(.330, .365, .385), lancet=(.62, .62, .60), wl=(.290, .320, .345))

class Air:
    def __init__(s, name, base, camo=None, panel=.95, bay=False, **k):
        s.k = Kit('SM_' + name); s.stores = []; s.bays = []; s.prop = None; s.M = paint(name + 'Skin', base, camo, **{**dict(rough=.46, wear=.12, dust_h=0, scale=.30, chip=(.40, .40, .39)), **k}); s.panels(s.M, panel)
        s.S, s.D, s.G = STEEL(), DARK(), glass(); s.B = simple('Bore', (.003, .003, .003), .95); s.F = simple('Burner', (1., .30, .06), .6, emit=5.); s.R = simple('Radome', tuple(q * .62 for q in base), .5, noise=.10, nscale=3); s.W = simple('MissileWhite', (.60, .60, .58), .45, noise=.10); s.H = simple('HotMetal', (.105, .088, .072), .42, .85, noise=.5, nscale=9)
    def panels(s, m, size):
        """Panel lines on top and on the sides, panels that do not quite match, rivets along the seams, small access covers, and grime swept back by the airflow."""
        nt = m.node_tree; b = next(q for q in nt.nodes if q.type == 'BSDF_PRINCIPLED'); L = nt.links.new; X = nt.nodes.new; src = b.inputs['Base Color'].links[0].from_socket; P = X('ShaderNodeTexCoord').outputs['Object']
        def ma(op, *a):
            q = X('ShaderNodeMath'); q.operation = op
            for i, v in enumerate(a): L(v, q.inputs[i]) if hasattr(v, 'is_linked') else setattr(q.inputs[i], 'default_value', v)
            return q.outputs[0]
        def mul_(a, c, f=1.): q = X('ShaderNodeMix'); q.data_type = 'RGBA'; q.blend_type = 'MULTIPLY'; q.inputs[0].default_value = f; L(a, q.inputs[6]); L(c, q.inputs[7]); return q.outputs[2]
        sp = X('ShaderNodeSeparateXYZ'); L(P, sp.inputs[0]); nn = X('ShaderNodeSeparateXYZ'); L(X('ShaderNodeNewGeometry').outputs['Normal'], nn.inputs[0]); top = ma('GREATER_THAN', ma('ABSOLUTE', nn.outputs[2]), .62); across = ma('ADD', ma('MULTIPLY', ma('ABSOLUTE', sp.outputs[1]), top), ma('MULTIPLY', ma('ADD', sp.outputs[2], 7.3), ma('SUBTRACT', 1., top))); uv = X('ShaderNodeCombineXYZ'); L(sp.outputs[0], uv.inputs[0]); L(across, uv.inputs[1])
        def bricks(w, h, line, c2, dark, off, shift):
            q = X('ShaderNodeTexBrick'); q.inputs['Scale'].default_value = 1.; q.inputs['Mortar Size'].default_value = line; q.inputs['Mortar Smooth'].default_value = .1; q.inputs['Brick Width'].default_value = w; q.inputs['Row Height'].default_value = h; q.offset = off; q.squash = 1.35; q.squash_frequency = 3; q.inputs['Color1'].default_value = (1, 1, 1, 1); q.inputs['Color2'].default_value = (*c2, 1); q.inputs['Mortar'].default_value = (dark,) * 3 + (1,); mp = X('ShaderNodeMapping'); mp.inputs[1].default_value = shift; L(uv.outputs[0], mp.inputs[0]); L(mp.outputs[0], q.inputs['Vector']); return q
        big = bricks(size * 2.4, size * .86, .0050, (.93, .935, .945), .56, .37, (0, 0, 0)); seam = bricks(size * 2.4, size * .86, .026, (1, 1, 1), 1, .37, (0, 0, 0)); small = bricks(size * .48, size * .27, .004, (.955, .955, .965), .68, .5, (.31, .17, 0))
        pick = X('ShaderNodeTexNoise'); pick.inputs['Scale'].default_value = .9 / size; L(P, pick.inputs['Vector']); some = ma('GREATER_THAN', pick.outputs[0], .56); cov = X('ShaderNodeMix'); cov.data_type = 'RGBA'; L(some, cov.inputs[0]); cov.inputs[6].default_value = (1, 1, 1, 1); L(small.outputs[0], cov.inputs[7])
        dot = lambda v: ma('ABSOLUTE', ma('SUBTRACT', ma('FRACT', ma('DIVIDE', v, .055)), .5)); riv = ma('MULTIPLY', seam.outputs['Fac'], ma('LESS_THAN', ma('ADD', ma('POWER', dot(sp.outputs[0]), 2.), ma('POWER', dot(across), 2.)), .030)); rc = X('ShaderNodeCombineColor'); rv = ma('SUBTRACT', 1., ma('MULTIPLY', riv, .20)); [L(rv, rc.inputs[i]) for i in range(3)]
        mp = X('ShaderNodeMapping'); mp.inputs[3].default_value = (.22, 1.5, 1.5); L(P, mp.inputs[0]); n = X('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.7; n.inputs['Detail'].default_value = 7; L(mp.outputs[0], n.inputs['Vector'])
        col = mul_(mul_(mul_(mul_(src, big.outputs[0]), cov.outputs[2]), rc.outputs[0]), _r(nt, n.outputs[0]), .55); L(col, b.inputs['Base Color'])
        h = ma('ADD', big.outputs['Fac'], ma('MULTIPLY', ma('MULTIPLY', small.outputs['Fac'], some), .6)); bp = X('ShaderNodeBump'); bp.invert = True; bp.inputs['Strength'].default_value = .45; bp.inputs['Distance'].default_value = .008; L(h, bp.inputs['Height']); b.inputs['Normal'].is_linked and L(b.inputs['Normal'].links[0].from_socket, bp.inputs['Normal']); L(bp.outputs[0], b.inputs['Normal'])
    def body(s, secs, m=None, n=48, at=(0, 0, 0), both=False):
        """Smooth body: the given sections with rounded steps put in between."""
        out = []; S = [np_(q) for q in secs]
        for i in range(len(S) - 1):
            p0, p1, p2, p3 = S[max(0, i - 1)], S[i], S[i + 1], S[min(len(S) - 1, i + 2)]
            for t in (0, .25, .5, .75):
                q = []
                for a, b, c, d, xa, xb, xc, xd in zip(p0, p1, p2, p3, [p0[0]] * 5, [p1[0]] * 5, [p2[0]] * 5, [p3[0]] * 5):
                    m1 = (c - a) / ((xc - xa) or 1e-9) * (xc - xb); m2 = (d - b) / ((xd - xb) or 1e-9) * (xc - xb); lim = lambda v: 0. if (c - b) == 0 or v * (c - b) < 0 else math.copysign(min(abs(v), 3 * abs(c - b)), v); m1, m2 = lim(m1), lim(m2); q.append((2 * t**3 - 3 * t**2 + 1) * b + (t**3 - 2 * t**2 + t) * m1 + (-2 * t**3 + 3 * t**2) * c + (t**3 - t**2) * m2)
                q[0] = p1[0] + (p2[0] - p1[0]) * t; out.append(tuple(q))
        out.append(tuple(S[-1]))
        for sy in ((1, -1) if both else (1,)): s.k.loft(out, m or s.M, n=n, loc=(at[0], at[1] * sy, at[2]))
    def foil(s, secs, n=(0, 1), both=True, m=None):
        """A wing or fin through sections (leading x, trailing x, y, z, half thickness). n is the (y, z) direction its thickness runs in."""
        for sy in ((1, -1) if both else (1,)):
            v = [(xl + (xt - xl) * c, sy * (y + n[0] * h * t), z + n[1] * h * t) for xl, xt, y, z, t in secs for c, h in FOIL]; N = len(FOIL); f = [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i) for j in range(len(secs) - 1) for i in range(N)] + [tuple(range(N)), tuple(range((len(secs) - 1) * N, len(secs) * N))]; s.k.mesh(v, f, m or s.M, bevel=0)
    def fin(s, x0, x1, x2, x3, z0, z1, y=0., cant=0., t=.09, both=True, m=None): c = math.tan(R(cant)); s.foil([(x0, x1, y, z0, t), (x2, x3, y + (z1 - z0) * c, z1, t * .45)], (math.cos(R(cant)), -math.sin(R(cant))), both, m)   # root lead and trail, tip lead and trail
    def nozzle(s, x, y, z, r, l=.95, hot=True, taper=.74):
        k = s.k; n = 16; k.cyl(r * 1.03, .10, (x, y, z), s.D, (0, 90, 0), n=40, bevel=.01)
        for i in range(n):
            a0, a1 = 2 * math.pi * (i + .06) / n, 2 * math.pi * (i + .94) / n; P = lambda q, a, xx: (xx, y + q * math.cos(a), z + q * math.sin(a)); q = r * taper; v = [P(r, a0, x), P(r, a1, x), P(q, a1, x - l), P(q, a0, x - l), P(r - .04, a0, x), P(r - .04, a1, x), P(q - .025, a1, x - l), P(q - .025, a0, x - l)]; k.mesh(v, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], s.H, bevel=0)
        k.cyl(r * .93, .04, (x - .10, y, z), s.B, (0, 90, 0), n=32); k.cyl(r * .60, .03, (x - .16, y, z), s.F if hot else s.B, (0, 90, 0), n=32)
    def canopy(s, secs, frames=()):
        s.body(secs, s.G, 40)
        for x in frames:
            i = next(i for i in range(len(secs) - 1) if secs[i][0] >= x >= secs[i + 1][0]); a, b = secs[i], secs[i + 1]; t = (a[0] - x) / (a[0] - b[0]); _, zc, w, h, q = [p + (o - p) * t for p, o in zip(a, b)]; pts = [Vector((x, w * 1.012 * math.cos(R(d)), zc + h * 1.012 * math.sin(R(d)))) for d in range(0, 181, 15)]; [s.k.rod(p, o, .026, s.M, n=8) for p, o in zip(pts, pts[1:])]
    def missile(s, x, y, z, l, r, body=None, fins=((-.9, .22),), nose=None, canards=None):
        """A finned missile lying along x with its middle at (x, y, z)."""
        k = s.k; m = body or s.W; k.rod((x - l / 2, y, z), (x + l * .40, y, z), r, m, n=20); k.rod((x + l * .40, y, z), (x + l / 2, y, z), r, nose or s.D, r2=r * .18, n=20); k.rod((x - l / 2 - .01, y, z), (x - l / 2 + .02, y, z), r * .7, s.B, n=14); [k.rod((x + l * q, y, z), (x + l * q + .05, y, z), r * 1.02, s.D, n=20) for q in (.1, .28)]
        for at, sp in fins:
            for a in range(4): t = R(45 + 90 * a); c, d = math.cos(t), math.sin(t); X = x + at * l / 2; k.mesh([(X + .20, y + r * c, z + r * d), (X - .14, y + r * c, z + r * d), (X - .16, y + (r + sp) * c, z + (r + sp) * d), (X + .02, y + (r + sp) * c, z + (r + sp) * d)], [(0, 1, 2, 3)], s.D, bevel=0)
    def store(s, x, y, z, l, r, pylon=.30, rail=1.3, shoe=.0, **q):
        """A missile under its pylon, on both sides. z is the missile's middle."""
        for sy in (1, -1):
            keep = s.k.part
            if pylon: s.k.prism([(x + rail * .42, z + r + .03), (x + rail * .30, z + r + pylon), (x - rail * .52, z + r + pylon), (x - rail * .50, z + r + .03)], sy * y - .045, sy * y + .045, s.M, bevel=.012)
            s.k.box((rail, .085, .07), (x - .05, sy * y, z + r + .035), s.D, bevel=.012); s.k.part = f'store{len(s.stores)}'; s.missile(x, sy * y, z, l, r, **q); s.stores.append((x, sy * y, z)); s.k.part = keep
    def bay(s, x0, x1, w, z, drop=.45, y=0., n=1):
        """An open weapon bay: a dark recess with two doors hanging down. Shown only while firing."""
        s.k.part = 'doors'; s.k.box((x0 - x1, w, .03), ((x0 + x1) / 2, y, z - .012), s.B, bevel=0); [s.k.box((x0 - x1, .03, drop), ((x0 + x1) / 2, y + sy * (w / 2 + .05), z - drop * .48), s.M, rot=(sy * -12, 0, 0), bevel=.01) for sy in (-1, 1)]; [s.k.rod((x, y + sy * w * .38, z - .05), (x, y + sy * (w / 2 + .02), z - drop * .5), .015, s.S, n=8) for x in (x0 - .3, x1 + .3) for sy in (-1, 1)]; s.k.part = 'body'; s.bays += [((x0 + x1) / 2, y + (i - (n - 1) / 2) * w * .5, z - .12) for i in range(n)]
    def aerials(s, *pts): [s.k.prism([(x + .14, z), (x - .10, z), (x - .16, z + h), (x - .02, z + h)], y - .012, y + .012, s.D, bevel=0) for x, y, z, h in pts]
    def tank(s, x, y, z, l=4.6, r=.30):
        s.body([(l / 2, 0, .01, .01, 2), (l * .36, 0, r * .72, r * .72, 2), (l * .15, 0, r, r, 2), (-l * .18, 0, r, r, 2), (-l * .38, 0, r * .55, r * .55, 2), (-l / 2, 0, .02, .02, 2)], None, 28, (x, y, z), True); [s.k.prism([(x + .7, z + r * .8), (x + .5, z + r + .34), (x - 1.0, z + r + .34), (x - .9, z + r * .8)], sy * y - .05, sy * y + .05, s.M, bevel=.012) for sy in (-1, 1)]
    def decal(s, polys, x, y, size, axis='top', turn=0., near=30.):
        """Paints flat shapes [(points, colour)] on to the skin, dropping each corner on to the surface below."""
        dg = bpy.context.evaluated_depsgraph_get(); bpy.context.view_layer.update()
        if not hasattr(s, 'tree') or s.count != len(s.k.obs):
            V, F = [], []
            for o in s.k.obs:
                if o.get('part', 'body') != 'body': continue
                me = o.evaluated_get(dg).to_mesh(); b = len(V); V += [o.matrix_world @ v.co for v in me.vertices]; F += [[i + b for i in p.vertices] for p in me.polygons]
            s.tree = BVHTree.FromPolygons(V, F)
        c, d = math.cos(R(turn)), math.sin(R(turn)); lift = .010
        for pts, col in polys:
            lift += .004; v = []
            for u, w in pts:
                u, w = (u * c - w * d) * size, (u * d + w * c) * size
                if axis == 'top': h = s.tree.ray_cast(Vector((x + u, y + w, 30)), Vector((0, 0, -1)))[0]; v.append((x + u, y + w, (h.z if h else 0) + lift))
                else: sg = 1 if axis == 'left' else -1; ray = lambda X, Z, Y: s.tree.ray_cast(Vector((X, Y, Z)), Vector((0, -sg, 0)))[0]; c0 = ray(x, y, sg * near); h = ray(x + u, y + w, c0.y + sg * size * .6) if c0 else None; v.append((x + u, (h if h else c0 or Vector()).y + sg * lift, y + w))
            s.k.part = 'mark'; s.k.mesh(v, [tuple(range(len(v)))], simple('Mk%d%d%d' % tuple(int(q * 99) for q in col), col, .6), bevel=0); s.k.part = 'body'
        s.count = len(s.k.obs)
    def roundel(s, nation, x, y, size, axis='top', turn=0., near=30.):
        disc = lambda r: [(r * math.cos(i * math.pi / 14), r * math.sin(i * math.pi / 14)) for i in range(28)]; star = lambda r: [((r if i % 2 == 0 else r * .40) * math.cos(i * math.pi / 5), (r if i % 2 == 0 else r * .40) * math.sin(i * math.pi / 5)) for i in range(10)]; bar = lambda a, b, w: [(-w, a), (w, a), (w, b), (-w, b)]
        up = lambda q: [(w, u) for u, w in q] if axis != 'top' else q; g = (.055, .060, .068); L = dict(us=[(star(1.), g), (bar(1.05, 2.0, .28), g), (bar(-2.0, -1.05, .28), g)], uk=[(disc(1.), (.10, .16, .28)), (disc(.42), (.50, .16, .16))], ru=[(star(1.12), (.62, .62, .60)), (star(.88), (.46, .018, .014))], cn=[(bar(-1.9, 1.9, .34), (.55, .40, .05)), (bar(-1.8, 1.8, .26), (.46, .020, .014)), (star(1.12), (.55, .40, .05)), (star(.92), (.46, .020, .014))])[nation]; s.decal([(up(p), c) for p, c in L], x, y, size, axis, turn, near)
    def number(s, text, x, y, z, size, col=(.055, .06, .068)):
        for sy in (-1, 1):
            cu = bpy.data.curves.new('t', 'FONT'); cu.body = text; cu.size = size; cu.align_x = 'CENTER'; cu.extrude = .002; o = bpy.data.objects.new('t', cu); bpy.context.collection.objects.link(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); q = s.k._add(me, None, (x, sy * y, z), (90, 0, 180 if sy > 0 else 0), 0); me.materials.clear(); me.materials.append(simple('Num', col, .6))
def np_(q): return [float(v) for v in q]
def _r(nt, src):
    r = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(src, r.inputs[0]); e = r.color_ramp.elements; e[0].position, e[1].position = .34, .62; e[0].color, e[1].color = (.70, .69, .67, 1), (1.05, 1.05, 1.05, 1); return r.outputs[0]

def f16():
    s = Air('F16', SKIN['us'], [(.125, .140, .158)]); k = s.k
    s.body([(7.55, .02, .02, .02, 2), (7.0, .05, .19, .17, 2), (6.0, .10, .38, .34, 2), (5.0, .16, .50, .46, 2.1), (3.6, .18, .58, .56, 2.3), (1.6, .14, .80, .62, 2.6), (-1.0, .10, .98, .64, 2.8), (-3.6, .10, .86, .62, 2.5), (-5.4, .10, .66, .58, 2.1), (-6.2, .10, .58, .56, 2)]); s.body([(7.56, .02, .024, .024, 2), (7.0, .05, .195, .175, 2), (6.1, .097, .372, .332, 2)], s.R)
    s.body([(2.95, -.62, .52, .22, 2.6), (2.4, -.60, .58, .32, 2.6), (.6, -.50, .66, .44, 2.6), (-2.6, -.30, .60, .42, 2.4), (-4.8, -.05, .30, .30, 2)]); k.loft([(3.0, -.62, .46, .165, 2.4), (2.94, -.62, .46, .165, 2.4)], s.B, n=36)
    s.foil([(4.4, 1.0, .46, .20, .02), (2.6, -1.0, .80, .17, .07), (1.35, -2.45, 1.05, .15, .11), (-1.35, -2.55, 4.55, .10, .035)]); s.foil([(-4.05, -6.55, .72, .02, .07), (-5.5, -6.65, 2.75, -.12, .03)]); s.fin(-2.9, -6.1, -5.55, -6.75, .62, 3.55, 0, 0, .13, False); s.fin(-3.9, -5.1, -4.5, -5.3, -.35, -1.10, .42, -18, .04); k.box((2.3, .16, .30), (-4.9, 0, .78), s.M, bevel=.07)
    s.canopy([(5.35, .50, .04, .02, 2), (4.9, .52, .30, .26, 2), (4.0, .56, .42, .52, 2), (3.2, .58, .43, .50, 2), (2.3, .58, .36, .30, 2), (1.6, .60, .10, .10, 2)], (2.75,)); s.nozzle(-6.15, 0, .10, .56, 1.1); k.rod((7.5, 0, .02), (8.15, 0, .02), .014, s.S, n=8)
    for sy in (-1, 1): k.box((2.2, .07, .07), (-1.95, sy * 4.62, .10), s.D, bevel=.01); k.box((.5, .24, .10), (-6.3, sy * .82, .12), s.M, bevel=.03)
    s.store(-1.7, 4.62, -.02, 3.0, .064, 0, 2.2, fins=((-.88, .24), (.55, .16))); s.store(-.9, 3.35, -.42, 3.65, .089, .36, fins=((-.90, .17), (-.05, .20))); s.tank(-.5, 2.1, -.62); s.aerials((1.2, 0, .74, .22), (2.7, 0, -.92, -.20)); s.roundel('us', -1.0, 3.2, .34); s.roundel('us', 1.9, .16, .20, 'left'); s.roundel('us', 1.9, .16, .20, 'right'); s.number('AF 87', -5.7, .10, 2.05, .42); return s
def f35(name='F35'):
    s = Air(name, SKIN['f35'], [(.150, .154, .158)], panel=1.15); k = s.k; uk = name == 'F35B'
    s.body([(7.85, -.02, .02, .02, 2), (7.3, .0, .22, .16, 2.2), (6.2, .06, .55, .38, 2.4), (5.0, .12, .84, .58, 2.6), (3.4, .12, 1.18, .74, 3.0), (1.2, .06, 1.58, .82, 3.6), (-1.6, .06, 1.62, .80, 3.6), (-4.0, .10, 1.24, .68, 3.0), (-5.8, .12, .82, .58, 2.3), (-6.6, .12, .64, .56, 2)])
    for sy in (-1, 1): k.mesh([(3.95, sy * 1.00, .40), (3.60, sy * 1.62, .10), (3.25, sy * 1.42, -.62), (3.75, sy * .98, -.55), (1.2, sy * 1.30, .60), (1.0, sy * 1.78, .15), (1.0, sy * 1.55, -.62), (1.2, sy * 1.1, -.6)], [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], s.M, bevel=.03); k.mesh([(3.86, sy * 1.02, .36), (3.54, sy * 1.55, .09), (3.22, sy * 1.38, -.55), (3.67, sy * 1.00, -.50)], [(0, 1, 2, 3)], s.B, bevel=0)
    s.foil([(3.0, -3.2, 1.35, .16, .10), (1.75, -3.35, 1.75, .15, .16), (-2.05, -3.75, 5.35, .08, .04)]); s.foil([(-4.4, -7.2, 1.0, .08, .08), (-6.2, -7.65, 3.45, .02, .03)]); s.fin(-2.7, -5.9, -5.0, -6.75, .55, 2.95, 1.02, 25, .11)
    s.canopy([(6.15, .30, .05, .02, 2), (5.6, .34, .40, .30, 2), (4.7, .42, .56, .52, 2), (3.8, .46, .56, .52, 2), (3.0, .52, .48, .32, 2)], (4.95,)); s.nozzle(-6.55, 0, .12, .62, 1.0, taper=.82); k.box((.16, .16, .14), (6.65, 0, -.36), s.G, bevel=.03)
    if uk: k.sphere(1, (1.45, 0, .60), s.M, scale=(2.1, .74, .37))   # the B's humped back over the lift fan; its door is shut in fast flight
    s.bay(1.6, -2.1, 1.7, -.74, .55, n=2); s.aerials((-1.0, 0, .86, .10)); nat = 'uk' if uk else 'us'; s.roundel(nat, -1.7, 3.6, .30); s.roundel(nat, 4.5, .02, .17, 'left'); s.roundel(nat, 4.5, .02, .17, 'right'); s.number('ZM152' if uk else 'AF 18', -5.6, 1.58, 1.75, .26); return s
def f35b(): return f35('F35B')
def typhoon():
    s = Air('Typhoon', SKIN['uk'], None); k = s.k
    s.body([(7.9, .10, .02, .02, 2), (7.3, .12, .20, .18, 2), (6.2, .16, .40, .37, 2), (5.0, .20, .52, .50, 2.1), (3.4, .20, .62, .60, 2.3), (1.0, .14, .88, .64, 2.8), (-2.0, .10, 1.02, .62, 3.0), (-5.0, .08, 1.00, .54, 2.8), (-6.6, .08, .92, .48, 2.6)]); s.body([(7.91, .10, .024, .024, 2), (7.3, .12, .205, .185, 2), (6.5, .152, .358, .33, 2)], s.R)
    s.body([(3.4, -.72, .74, .25, 3.4), (2.6, -.68, .82, .34, 3.4), (.4, -.50, .88, .46, 3.0), (-3.4, -.28, .88, .40, 2.8)]); k.loft([(3.46, -.72, .67, .195, 3.2), (3.39, -.72, .67, .195, 3.2)], s.B, n=36); k.box((.9, .05, .42), (3.05, 0, -.72), s.M, bevel=.01)
    s.foil([(2.6, -4.75, .78, -.10, .13), (-3.75, -5.35, 5.35, -.14, .03)]); s.foil([(5.35, 4.05, .52, .22, .05), (4.15, 3.55, 1.95, .02, .02)]); s.fin(-1.7, -6.3, -5.6, -7.15, .58, 3.75, 0, 0, .12, False); k.box((1.5, .26, .24), (-.6, 0, .82), s.M, bevel=.09)
    s.canopy([(6.0, .56, .04, .02, 2), (5.5, .58, .30, .28, 2), (4.6, .64, .42, .56, 2), (3.7, .66, .42, .54, 2), (2.6, .64, .34, .34, 2), (1.6, .62, .10, .12, 2)], (5.05, 3.0)); [s.nozzle(-6.55, sy * .48, .08, .44, .95) for sy in (-1, 1)]; [s.body([(.4, 0, .02, .02, 2), (-.2, 0, .13, .13, 2), (-2.2, 0, .13, .13, 2), (-2.7, 0, .03, .03, 2)], None, 20, (-3.0, sy * 5.42, -.14)) for sy in (-1, 1)]
    s.store(-2.2, 4.0, -.50, 2.9, .083, .26, fins=((-.85, .20),)); s.store(-1.4, 2.85, -.56, 3.65, .089, .32, fins=((-.90, .17), (-.05, .20))); s.tank(-.6, 1.75, -.92); s.aerials((1.6, 0, .76, .18)); s.roundel('uk', -2.6, 3.6, .40); s.roundel('uk', 2.2, .28, .24, 'left'); s.roundel('uk', 2.2, .28, .24, 'right'); s.number('ZK344', -4.6, .66, .30, .34); return s
def su35():
    s = Air('Su35', SKIN['su35'], [(.145, .255, .315), (.42, .52, .57)]); k = s.k
    s.body([(10.8, -.10, .02, .02, 2), (10.0, -.06, .26, .24, 2), (8.6, .04, .50, .48, 2), (7.2, .14, .62, .64, 2.1), (5.4, .22, .72, .72, 2.3), (3.2, .22, .92, .62, 2.6), (.5, .18, 1.10, .50, 2.8), (-3.5, .12, .95, .38, 2.6), (-7.2, .10, .42, .24, 2.2), (-9.6, .10, .22, .20, 2), (-10.4, .10, .05, .05, 2)]); s.body([(10.81, -.10, .024, .024, 2), (10.0, -.06, .265, .245, 2), (8.9, .02, .47, .45, 2)], s.W)
    for sy in (-1, 1):
        s.body([(2.9, -.62, .52, .46, 5), (1.5, -.58, .58, .52, 4.5), (-2.5, -.40, .62, .56, 3), (-6.4, -.22, .60, .58, 2.2), (-7.6, -.18, .58, .56, 2)], None, 44, (0, sy * 1.30, 0)); k.mesh([(3.05, sy * .86, -.20), (3.05, sy * 1.74, -.20), (2.75, sy * 1.74, -1.0), (2.75, sy * .86, -1.0)], [(0, 1, 2, 3)], s.B, bevel=0); s.nozzle(-7.55, sy * 1.30, -.18, .57, 1.35, taper=.70)
        k.box((.5, .04, .4), (-6.0, sy * 2.05, -.2), s.M, bevel=.01); k.rod((-3.0, sy * 7.45, .02), (-5.3, sy * 7.45, .02), .10, s.M, n=16, bevel=.02)
    s.foil([(6.2, 1.0, .60, .30, .04), (4.0, -4.6, 1.35, .22, .16), (2.0, -4.9, 2.05, .18, .20), (-2.75, -5.1, 7.35, .04, .05)]); s.foil([(-5.0, -8.0, 2.15, -.06, .08), (-7.6, -9.3, 4.85, -.08, .03)]); s.fin(-3.2, -7.2, -6.5, -8.4, .20, 3.95, 2.08, 0, .10); s.fin(-4.4, -6.6, -5.3, -6.9, -.35, -1.35, 2.05, 0, .05)
    s.canopy([(8.3, .52, .05, .02, 2), (7.8, .56, .34, .28, 2), (6.9, .66, .47, .58, 2), (6.0, .74, .46, .54, 2), (4.9, .80, .34, .30, 2), (4.0, .82, .10, .10, 2)], (7.35,)); k.sphere(.14, (8.35, .16, .58), s.G); k.rod((10.75, 0, -.10), (11.4, 0, -.10), .018, s.S, n=8)
    s.store(-2.7, 5.9, -.42, 2.95, .085, .28, fins=((-.85, .24), (.62, .16))); s.store(-1.5, 4.3, -.55, 3.7, .10, .38, fins=((-.86, .28), (.05, .16))); s.store(-1.0, 1.30, -1.42, 3.7, .10, .26, fins=((-.86, .28), (.05, .16))); s.roundel('ru', -2.6, 4.8, .55); s.roundel('ru', -6.9, 2.55, .42, 'left'); s.roundel('ru', -6.9, 2.55, .42, 'right'); s.number('05', 6.6, .70, .10, .50, (.42, .03, .02)); return s
def su57():
    s = Air('Su57', SKIN['su57'], [(.085, .135, .155)], pixel=.34, scale=.16); k = s.k
    s.body([(9.9, -.06, .02, .02, 2), (9.2, -.04, .24, .17, 2.4), (7.8, .02, .54, .40, 2.5), (6.2, .12, .76, .58, 2.6), (4.2, .18, 1.02, .60, 2.8), (1.5, .14, 1.35, .50, 3), (-3.0, .10, 1.10, .36, 2.8), (-6.8, .08, .46, .22, 2.4), (-8.9, .06, .10, .10, 2)])
    for sy in (-1, 1): s.body([(3.1, -.50, .56, .42, 4.5), (1.6, -.48, .62, .50, 4), (-2.5, -.30, .66, .56, 3), (-6.0, -.10, .62, .58, 2.2), (-7.2, -.06, .60, .57, 2)], None, 44, (0, sy * 1.62, 0)); k.mesh([(3.35, sy * 1.10, -.12), (3.05, sy * 2.10, -.16), (2.85, sy * 2.02, -.86), (3.15, sy * 1.14, -.86)], [(0, 1, 2, 3)], s.B, bevel=0); s.nozzle(-7.15, sy * 1.62, -.06, .58, 1.3, taper=.72)
    s.foil([(5.6, 0, .85, .22, .05), (3.6, -4.8, 1.9, .16, .22), (1.6, -5.2, 2.7, .12, .20), (-3.4, -5.6, 6.95, -.02, .05)]); s.foil([(-5.4, -8.1, 2.45, 0, .08), (-7.6, -9.4, 4.65, -.02, .03)]); s.fin(-4.2, -6.9, -6.3, -7.7, .28, 2.55, 2.45, 26, .10)
    s.canopy([(7.7, .40, .05, .02, 2), (7.2, .44, .34, .24, 2), (6.3, .56, .48, .52, 2), (5.4, .62, .47, .48, 2), (4.2, .66, .32, .24, 2), (3.4, .70, .10, .08, 2)], (6.7,)); k.sphere(.14, (7.75, .16, .46), s.G); s.bay(3.6, -.2, .95, -.52, .50, n=2); s.roundel('ru', -3.2, 4.6, .50); s.roundel('ru', -6.7, 1.55, .32, 'left'); s.roundel('ru', -6.7, 1.55, .32, 'right'); s.number('054', 5.4, .86, .02, .42, (.05, .07, .08)); return s
def j10():
    s = Air('J10', SKIN['j10'], None); k = s.k
    s.body([(8.3, .06, .02, .02, 2), (7.6, .08, .21, .19, 2), (6.4, .14, .42, .38, 2), (5.1, .20, .54, .52, 2.1), (3.4, .20, .62, .62, 2.3), (1.0, .14, .84, .66, 2.6), (-2.4, .08, .90, .64, 2.6), (-5.4, .06, .72, .60, 2.2), (-6.7, .06, .62, .60, 2)]); s.body([(8.31, .06, .024, .024, 2), (7.6, .08, .215, .195, 2), (6.6, .13, .392, .355, 2)], s.R)
    s.body([(3.5, -.62, .56, .28, 3), (2.8, -.60, .62, .36, 3), (.6, -.46, .72, .44, 2.8), (-3.0, -.24, .66, .40, 2.4)]); k.loft([(3.56, -.62, .50, .225, 2.8), (3.49, -.62, .50, .225, 2.8)], s.B, n=36)
    s.foil([(1.9, -5.4, .80, -.06, .13), (-1.8, -5.75, 2.9, -.12, .08), (-4.15, -5.85, 4.80, -.16, .03)]); s.foil([(4.95, 2.6, .58, .30, .05), (2.85, 2.15, 2.65, .36, .02)]); s.fin(-1.9, -6.2, -5.6, -7.3, .62, 3.75, 0, 0, .12, False); s.fin(-4.6, -6.3, -5.5, -6.5, -.40, -1.25, .55, -22, .04)
    s.canopy([(6.1, .52, .04, .02, 2), (5.6, .54, .30, .26, 2), (4.7, .62, .43, .54, 2), (3.8, .66, .43, .50, 2), (2.6, .70, .30, .26, 2), (1.8, .74, .08, .08, 2)], (5.1,)); s.nozzle(-6.65, 0, .06, .60, 1.2); k.rod((8.25, 0, .06), (8.9, 0, .06), .014, s.S, n=8)
    s.store(-3.2, 3.9, -.50, 2.9, .083, .26, body=simple('CnMissile', (.10, .30, .36), .5), fins=((-.85, .20), (.60, .14))); s.store(-2.0, 2.75, -.56, 3.85, .10, .34, fins=((-.88, .22), (.0, .18))); s.tank(-.9, 1.75, -.86); s.roundel('cn', -3.7, 3.2, .34); s.roundel('cn', .9, .22, .24, 'left'); s.roundel('cn', .9, .22, .24, 'right'); s.number('76', -5.9, .11, 2.0, .60, (.45, .33, .05)); return s
def j20():
    s = Air('J20', SKIN['j20'], [(.060, .070, .084)], scale=.13); k = s.k
    s.body([(10.3, .0, .02, .02, 2), (9.6, .02, .26, .18, 2.4), (8.2, .06, .58, .40, 2.6), (6.6, .14, .82, .60, 2.7), (4.6, .16, 1.12, .70, 3.0), (2.0, .08, 1.50, .74, 3.6), (-2.5, .04, 1.62, .70, 3.6), (-6.5, .04, 1.36, .56, 3.0), (-8.6, .04, 1.10, .50, 2.6)])
    for sy in (-1, 1): k.mesh([(5.3, sy * .98, .48), (4.95, sy * 1.70, .20), (4.55, sy * 1.52, -.60), (5.05, sy * .98, -.52), (1.8, sy * 1.30, .66), (1.5, sy * 1.90, .22), (1.5, sy * 1.68, -.60), (1.8, sy * 1.1, -.62)], [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], s.M, bevel=.03); k.mesh([(5.21, sy * 1.0, .43), (4.89, sy * 1.62, .19), (4.52, sy * 1.47, -.52), (4.96, sy * 1.0, -.46)], [(0, 1, 2, 3)], s.B, bevel=0); s.nozzle(-8.45, sy * .62, .04, .54, 1.2)
    s.foil([(2.4, -6.2, 1.55, .10, .16), (-3.9, -7.1, 6.45, .0, .04)]); s.foil([(5.9, 3.7, 1.45, .28, .06), (3.6, 2.75, 3.75, .55, .02)]); s.fin(-5.4, -8.5, -7.6, -9.5, .40, 2.65, 1.35, 24, .10); s.fin(-6.0, -8.0, -7.0, -8.3, -.40, -1.25, 1.30, -24, .05)
    s.canopy([(8.2, .36, .05, .02, 2), (7.6, .40, .40, .28, 2), (6.6, .52, .54, .56, 2), (5.6, .58, .52, .52, 2), (4.5, .64, .34, .26, 2)], (6.0,)); k.box((.20, .24, .16), (8.4, 0, -.40), s.G, bevel=.04); s.bay(2.6, -1.4, 1.7, -.68, .58, n=2); s.roundel('cn', -4.6, 4.4, .36); s.roundel('cn', 6.35, -.02, .17, 'left'); s.roundel('cn', 6.35, -.02, .17, 'right'); s.number('78231', 7.5, .74, -.08, .30, (.42, .33, .10)); return s
def b1b():
    s = Air('B1B', SKIN['b1'], None, panel=2.2); k = s.k
    s.body([(22.0, -.4, .03, .03, 2), (20.8, -.3, .55, .50, 2), (18.5, .0, 1.05, 1.05, 2), (16.0, .15, 1.30, 1.40, 2.1), (12.0, .15, 1.60, 1.45, 2.3), (7.0, .10, 2.30, 1.35, 2.7), (1.0, .05, 3.10, 1.30, 3.0), (-5.0, .05, 2.80, 1.25, 2.8), (-10.0, .15, 1.70, 1.20, 2.3), (-15.0, .45, .95, .95, 2), (-20.0, .8, .35, .45, 2), (-21.6, .9, .05, .10, 2)])
    s.foil([(9.5, -9.0, 2.4, .10, .55), (3.0, -8.4, 5.2, .05, .60)]); s.foil([(1.6, -3.7, 5.0, .05, .45), (-4.6, -7.4, 20.6, -.10, .12)]); s.fin(-12.0, -19.6, -18.0, -21.6, 1.1, 8.4, 0, 0, .34, False); s.foil([(-16.4, -20.6, .30, 3.4, .22), (-19.9, -21.9, 6.6, 3.4, .06)])
    for sy in (-1, 1):
        s.body([(-1.4, -1.55, 1.28, .78, 5), (-3.5, -1.55, 1.36, .85, 4.5), (-8.0, -1.35, 1.30, .85, 3.5), (-10.2, -1.2, 1.18, .72, 3)], None, 44, (0, sy * 3.55, 0)); [k.box((.06, 1.05, 1.25), (-1.38, sy * (3.55 + o), -1.55), s.B, bevel=.12) for o in (-.62, .62)]; [s.nozzle(-10.1, sy * (3.55 + o), -1.2, .56, 1.5, taper=.8) for o in (-.62, .62)]; k.mesh([(18.6, sy * 1.0, -.55), (17.4, sy * 1.15, -.5), (17.3, sy * 2.6, -.95), (17.9, sy * 2.6, -.95)], [(0, 1, 2, 3)], s.M, bevel=0)
        k.mesh([(18.75, sy * .06, 1.02), (18.70, sy * .62, .86), (17.45, sy * .74, 1.32), (17.45, sy * .06, 1.52)], [(0, 1, 2, 3)], s.G, bevel=0, loc=(0, 0, .05)); k.mesh([(18.60, sy * .70, .80), (18.4, sy * .98, .40), (17.2, sy * 1.12, .60), (17.35, sy * .82, 1.25)], [(0, 1, 2, 3)], s.G, bevel=0, loc=(0, sy * .05, .04))
    s.bay(8.0, 3.2, 2.1, -1.24, 1.1, n=2); s.bay(1.6, -3.2, 2.1, -1.24, 1.1, n=2); s.roundel('us', -3.0, 12.5, .8); s.roundel('us', 10.0, .5, .6, 'left'); s.roundel('us', 10.0, .5, .6, 'right'); s.number('DYESS', -18.4, .30, 3.9, 1.0); return s
def h6k():
    s = Air('H6K', SKIN['h6'], None, panel=1.9); k = s.k; blue = simple('CnCruise', (.52, .53, .52), .5, noise=.1)
    s.body([(17.4, .0, .04, .04, 2), (16.7, .0, .70, .72, 2), (15.2, .06, 1.10, 1.15, 2), (12.0, .10, 1.28, 1.35, 2), (0, .10, 1.32, 1.38, 2), (-7.0, .16, 1.22, 1.25, 2), (-13.0, .45, .75, .85, 2), (-16.6, .75, .28, .38, 2), (-17.2, .8, .05, .08, 2)]); s.body([(17.42, .0, .045, .045, 2), (16.7, .0, .71, .73, 2), (15.9, .034, .955, 1.0, 2)], s.R)
    s.foil([(4.4, -3.4, 1.1, .30, .60), (1.2, -4.0, 5.2, .10, .40), (-6.2, -9.4, 16.4, -.45, .12)]); s.foil([(-12.6, -15.8, .5, 1.0, .20), (-15.6, -17.3, 5.8, 1.1, .06)]); s.fin(-9.8, -15.4, -15.4, -18.0, 1.2, 7.4, 0, 0, .30, False)
    for sy in (-1, 1):
        s.body([(4.2, 0, .88, 1.00, 2.4), (2.5, 0, .98, 1.10, 2.4), (-3.0, .02, .95, 1.02, 2.2), (-6.6, .08, .66, .70, 2)], None, 44, (0, sy * 2.05, .02)); k.loft([(4.28, .0, .72, .85, 2.3), (4.20, .0, .72, .85, 2.3)], s.B, n=36, loc=(0, sy * 2.05, .02)); s.nozzle(-6.5, sy * 2.05, .10, .62, .9, hot=False, taper=.86); s.body([(-3.2, 0, .02, .02, 2), (-4.6, 0, .55, .55, 2), (-9.0, 0, .55, .55, 2), (-11.2, 0, .03, .03, 2)], None, 30, (0, sy * 6.4, -.35))
        k.mesh([(15.55, sy * .06, 1.08), (15.45, sy * .55, .96), (14.6, sy * .66, 1.24), (14.6, sy * .06, 1.42)], [(0, 1, 2, 3)], s.G, bevel=0, loc=(0, 0, .05)); k.mesh([(15.4, sy * .62, .92), (15.25, sy * .92, .52), (14.3, sy * 1.06, .62), (14.5, sy * .74, 1.18)], [(0, 1, 2, 3)], s.G, bevel=0, loc=(0, sy * .05, .04))
    k.sphere(.62, (13.6, 0, -1.15), s.R, scale=(1.3, 1, .55)); [s.store(-1.6 - i * .9, 4.9 + i * 2.6, -1.35 + i * -.10, 6.2, .34, .62, 3.0, body=blue, fins=((-.86, .55),)) for i in range(2)]; s.roundel('cn', -5.6, 12.2, .8); s.roundel('cn', -8.6, .45, .55, 'left', near=3.); s.roundel('cn', -8.6, .45, .55, 'right', near=3.); s.number('20211', 10.6, 1.32, -.15, .95, (.42, .03, .02)); return s
def reaper():
    s = Air('Reaper', SKIN['drone'], None, panel=.8); k = s.k; hf = simple('Hellfire', (.055, .060, .045), .5)
    s.body([(5.5, .12, .03, .03, 2), (5.2, .12, .34, .32, 2.1), (4.5, .16, .52, .56, 2.2), (3.4, .10, .52, .52, 2.4), (1.0, .0, .50, .42, 2.8), (-2.5, .0, .46, .40, 2.8), (-4.2, .06, .40, .38, 2.4), (-5.1, .08, .24, .24, 2)]); s.foil([(.75, -.75, .42, .20, .12), (.25, -.55, 10.0, .42, .04)]); s.fin(-3.5, -4.9, -4.5, -5.1, .22, 2.0, .30, 58, .05); s.fin(-3.9, -4.9, -4.6, -5.0, -.30, -1.30, 0, 0, .05, False); s.body([(-1.9, .56, .06, .03, 2), (-2.3, .58, .22, .15, 2.4), (-3.3, .52, .24, .15, 2.4), (-4.2, .36, .10, .06, 2)]); k.box((.03, .32, .16), (-2.04, 0, .56), s.B, bevel=.03)
    k.sphere(.24, (4.1, 0, -.52), s.D); k.cyl(.10, .04, (4.32, 0, -.54), s.G, (0, 90, 0), n=20); k.cyl(.16, .10, (4.1, 0, -.36), s.M, n=24); s.prop = (-5.20, .08); k.part = 'prop'; [k.box((.03, .17, 1.35), (-5.20, .68 * -math.sin(R(120 * i)), .08 + .68 * math.cos(R(120 * i))), s.D, rot=(120 * i, 22, 0), bevel=.01) for i in range(3)]; k.cyl(.13, .25, (-5.22, 0, .08), s.D, (0, 90, 0), r2=.05, n=20); k.part = 'body'
    for y in (1.75, 2.10): s.store(.10, y, -.18, 1.63, .089, .28 if y < 2 else .30, .8, body=hf, fins=((-.86, .07), (-.05, .05)))
    [s.missile(.0, sy * 3.1, -.22, 3.2, .137, body=s.M, fins=((-.85, .16), (.55, .12))) or k.box((1.0, .08, .34), (0, sy * 3.1, .05), s.M, bevel=.02) for sy in (-1, 1)]; s.roundel('us', -.05, 5.6, .30); s.roundel('us', -2.0, .05, .17, 'left'); s.roundel('us', -2.0, .05, .17, 'right'); return s
def lancet():
    s = Air('Lancet', SKIN['lancet'], None, panel=.25); k = s.k
    s.body([(.82, .0, .01, .01, 2), (.76, .0, .062, .062, 2), (.62, .0, .080, .080, 2.4), (-.10, .0, .080, .085, 3), (-.55, .0, .070, .075, 2.6), (-.74, .0, .045, .045, 2)]); k.sphere(.050, (.79, 0, 0), s.G)
    for x0, x1, l, t in ((.38, .20, .52, .010), (-.42, -.58, .42, .009)):
        for a in (35, 145, 215, 325): c, d = math.cos(R(a)), math.sin(R(a)); s.foil([(x0, x1, .07 * c, .07 * d, t), (x0 - .03, x1 - .01, (.07 + l) * c, (.07 + l) * d, t * .5)], (-d, c), False)
    s.prop = (-.77, 0); k.part = 'prop'; [k.box((.010, .030, .19), (-.77, 0, sg * .10), s.D, rot=(0, 14 * sg, 0), bevel=.003) for sg in (-1, 1)]; k.cyl(.022, .05, (-.765, 0, 0), s.D, (0, 90, 0), n=14); k.part = 'body'; k.cyl(.020, .03, (.10, 0, .09), s.D, n=12); k.box((.10, .05, .012), (-.2, 0, .086), s.D, bevel=.003); return s
def wingloong():
    s = Air('WingLoong', SKIN['wl'], None, panel=.8); k = s.k; bl = simple('CnAgm', (.12, .22, .26), .5)
    s.body([(5.5, .06, .03, .03, 2), (5.15, .08, .30, .27, 2.1), (4.3, .18, .46, .52, 2.1), (3.2, .14, .46, .50, 2.2), (.8, .02, .44, .40, 2.4), (-2.6, .02, .40, .38, 2.4), (-4.4, .06, .30, .30, 2.1), (-5.0, .06, .20, .20, 2)]); s.foil([(.80, -.85, .38, .26, .13), (.10, -.70, 9.6, .52, .04), (-.25, -.65, 10.2, 1.05, .02)]); s.fin(-3.2, -4.9, -4.6, -5.3, .20, 1.95, .24, 48, .05); s.fin(-3.9, -4.7, -4.4, -4.8, -.26, -.85, 0, 0, .04, False); k.box((.9, .30, .22), (-3.2, 0, .46), s.M, bevel=.09); k.box((.03, .24, .15), (-2.74, 0, .46), s.B, bevel=.03)
    k.sphere(.21, (4.5, 0, -.42), s.D); k.cyl(.09, .04, (4.70, 0, -.44), s.G, (0, 90, 0), n=20); s.prop = (-5.12, .06); k.part = 'prop'; [k.box((.03, .16, 1.25), (-5.12, .63 * -math.sin(R(120 * i)), .06 + .63 * math.cos(R(120 * i))), s.D, rot=(120 * i, 22, 0), bevel=.01) for i in range(3)]; k.cyl(.12, .25, (-5.14, 0, .06), s.D, (0, 90, 0), r2=.05, n=20); k.part = 'body'
    for y in (1.5, 2.6): s.store(.05, y, -.20, 1.95, .085, .36, .9, body=bl, fins=((-.86, .09), (.30, .06)))
    s.roundel('cn', -.05, 5.4, .26); s.roundel('cn', -1.9, .06, .15, 'left'); s.roundel('cn', -1.9, .06, .15, 'right'); return s
AIR = dict(f16=f16, f35=f35, f35b=f35b, typhoon=typhoon, su35=su35, su57=su57, j10=j10, j20=j20, b1b=b1b, h6k=h6k, reaper=reaper, lancet=lancet, wingloong=wingloong)
