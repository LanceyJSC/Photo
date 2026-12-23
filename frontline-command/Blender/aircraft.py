"""The making of aircraft: skin, wings, nozzles, weapons and markings. The jets, bombers and drones themselves are in jets.py, helicopters in helicopters.py.
What they fire is modelled too. Stores on pylons are the parts store0, store1 ...; aircraft with bays have an open bay as the part doors. export.py saves both apart,
so a missile that is fired really leaves the aircraft."""
from kit import *
from mathutils.bvhtree import BVHTree
from airparts import *
FOIL = [(0, 0), (.03, .42), (.12, .78), (.30, 1.), (.55, .84), (.80, .42), (1, .03), (.80, -.30), (.55, -.62), (.30, -.76), (.12, -.62), (.03, -.36)]
SKIN = dict(us=(.215, .235, .255), f35=(.120, .124, .128), uk=(.300, .325, .345), su35=(.330, .455, .530), su57=(.500, .555, .590), j10=(.205, .225, .240), j20=(.115, .130, .145), b1=(.095, .110, .118), h6=(.560, .575, .575), drone=(.330, .365, .385), lancet=(.62, .62, .60), wl=(.290, .320, .345))

class Air(Fit):
    def __init__(s, name, base, camo=None, panel=.95, bay=False, second=None, over=None, **k):
        s.k = Kit('SM_' + name); s.stores = []; s.bays = []; s.prop = None; s.M = paint(name + 'Skin', base, camo, **{**dict(rough=.46, wear=.12, dust_h=0, scale=.30, chip=(.40, .40, .39)), **k}); over and s.over(s.M, *over); s.panels(s.M, panel); s.M2 = s.M
        if second: s.M2 = paint(name + 'Skin2', second[0], second[1] if len(second) > 1 else None, **{**dict(rough=.50, wear=.12, dust_h=0, scale=.30, chip=(.40, .40, .39)), **k}); s.panels(s.M2, panel)
        s.S, s.D, s.G = STEEL(), DARK(), glass(); s.B = simple("Bore", (.003, .003, .003), .95); s.RB = simple("Seal", (.012, .012, .012), .8); s.F = simple('Burner', (1., .30, .06), .6, emit=5.); s.R = simple('Radome', tuple(q * .62 for q in base), .5, noise=.10, nscale=3); s.W = simple('MissileWhite', (.60, .60, .58), .45, noise=.10); s.H = simple('HotMetal', (.105, .088, .072), .42, .85, noise=.5, nscale=9)
    def over(s, m, col, kind, *a):
        """A second colour with a place of its own. 'back': the upper side behind x = a[0]. 'spine': square patches along the middle, a[0] wide at the nose, growing by a[1] a metre."""
        nt = m.node_tree; b = next(q for q in nt.nodes if q.type == 'BSDF_PRINCIPLED'); L = nt.links.new; X = nt.nodes.new; src = b.inputs['Base Color'].links[0].from_socket; P = X('ShaderNodeTexCoord').outputs['Object']
        def ma(op, *z):
            q = X('ShaderNodeMath'); q.operation = op
            for i, v in enumerate(z): L(v, q.inputs[i]) if hasattr(v, 'is_linked') else setattr(q.inputs[i], 'default_value', v)
            return q.outputs[0]
        if kind == 'spine': v = X('ShaderNodeVectorMath'); v.operation = 'SNAP'; v.inputs[1].default_value = (a[2],) * 3; L(P, v.inputs[0]); P = v.outputs[0]
        p = X('ShaderNodeSeparateXYZ'); L(P, p.inputs[0]); no = X('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = .55 if kind == 'back' else 1.1; L(P, no.inputs['Vector']); w = ma('MULTIPLY', ma('SUBTRACT', no.outputs[0], .5), a[3] if len(a) > 3 else 1.2)
        if kind == 'back': g = X('ShaderNodeSeparateXYZ'); L(X('ShaderNodeNewGeometry').outputs['Normal'], g.inputs[0]); f = ma('MULTIPLY', ma('GREATER_THAN', ma('ADD', g.outputs[2], ma('MULTIPLY', w, .15)), a[1] if len(a) > 1 else .30), ma('GREATER_THAN', a[0], ma('ADD', p.outputs[0], w)))
        else: f = ma('GREATER_THAN', ma('ADD', a[0], ma('MULTIPLY', ma('SUBTRACT', 10., p.outputs[0]), a[1])), ma('ADD', ma('ABSOLUTE', p.outputs[1]), ma('MULTIPLY', w, 2.2)))
        q = X('ShaderNodeMix'); q.data_type = 'RGBA'; L(f, q.inputs[0]); L(src, q.inputs[6]); q.inputs[7].default_value = (*col, 1); L(q.outputs[2], b.inputs['Base Color'])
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
        big = bricks(size * 2.4, size * .86, .0050, (.86, .87, .89), .50, .37, (0, 0, 0)); seam = bricks(size * 2.4, size * .86, .026, (1, 1, 1), 1, .37, (0, 0, 0)); small = bricks(size * .48, size * .27, .004, (.955, .955, .965), .68, .5, (.31, .17, 0))
        pick = X('ShaderNodeTexNoise'); pick.inputs['Scale'].default_value = .9 / size; L(P, pick.inputs['Vector']); some = ma('GREATER_THAN', pick.outputs[0], .56); cov = X('ShaderNodeMix'); cov.data_type = 'RGBA'; L(some, cov.inputs[0]); cov.inputs[6].default_value = (1, 1, 1, 1); L(small.outputs[0], cov.inputs[7])
        dot = lambda v: ma('ABSOLUTE', ma('SUBTRACT', ma('FRACT', ma('DIVIDE', v, .055)), .5)); riv = ma('MULTIPLY', seam.outputs['Fac'], ma('LESS_THAN', ma('ADD', ma('POWER', dot(sp.outputs[0]), 2.), ma('POWER', dot(across), 2.)), .030)); rc = X('ShaderNodeCombineColor'); rv = ma('SUBTRACT', 1., ma('MULTIPLY', riv, .20)); [L(rv, rc.inputs[i]) for i in range(3)]
        mp = X('ShaderNodeMapping'); mp.inputs[3].default_value = (.22, 1.5, 1.5); L(P, mp.inputs[0]); n = X('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.7; n.inputs['Detail'].default_value = 7; L(mp.outputs[0], n.inputs['Vector'])
        def tone(v, *stops):   # shades of grey laid over a value from 0 to 1
            q = X('ShaderNodeValToRGB'); e = q.color_ramp.elements
            for i, (at, c) in enumerate(stops): p = e[i] if i < 2 else e.new(at); p.position = at; p.color = (*(c if isinstance(c, tuple) else (c,) * 3), 1)
            L(v, q.inputs[0]); return q.outputs[0]
        def noise(sc, det, stretch=(1, 1, 1), at=(0, 0, 0)): mp = X('ShaderNodeMapping'); mp.inputs[1].default_value = at; mp.inputs[3].default_value = stretch; L(P, mp.inputs[0]); q = X('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = sc; q.inputs['Detail'].default_value = det; L(mp.outputs[0], q.inputs['Vector']); return q.outputs[0]
        # years of weather: whole areas bleached by the sun, dirt gathered along the seams, fresh paint over repairs, oil and hydraulic streaks drawn back by the wind
        dirt = bricks(size * 2.4, size * .86, .085, (1, 1, 1), 1, .37, (0, 0, 0)); dirt.inputs['Mortar Smooth'].default_value = 1.; seams = tone(ma('MULTIPLY', dirt.outputs['Fac'], noise(1.1, 5, at=(3, 1, 0))), (.15, 1.), (.62, .60))
        fresh = bricks(size * .80, size * .43, .0, (.60, .63, .67), 1, .5, (.13, .41, 0)); patch = X('ShaderNodeMix'); patch.data_type = 'RGBA'; L(ma('GREATER_THAN', noise(1.5 / size, 1, at=(7, 2, 5)), .60), patch.inputs[0]); patch.inputs[6].default_value = (1, 1, 1, 1); L(fresh.outputs[0], patch.inputs[7])
        fade = tone(noise(.42, 6, at=(1, 9, 4)), (.30, (.74, .75, .78)), (.50, .98), (.70, (1.20, 1.19, 1.15))); oil = tone(noise(2.6, 6, (.09, 1.7, 1.7)), (.36, .52), (.50, 1.)); spots = tone(noise(16., 3), (.27, .55), (.36, 1.))
        col = mul_(mul_(mul_(src, big.outputs[0]), cov.outputs[2]), rc.outputs[0])
        for q, f in ((_r(nt, n.outputs[0]), .55), (fade, 1.), (seams, .9), (patch.outputs[2], .75), (oil, .65), (spots, .5)): col = mul_(col, q, f)
        L(col, b.inputs['Base Color']); ro = ma('ADD', .50, ma('MULTIPLY', noise(3.1, 6, (.5, 1, 1)), .30)); L(ro, b.inputs['Roughness'])   # matt, dull paint with greasy places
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
    def foil(s, secs, n=(0, 1), both=True, m=None, edge=None, tail=False):
        """A wing or fin through sections (leading x, trailing x, y, z, half thickness). n is the (y, z) direction its thickness runs in."""
        for sy in ((1, -1) if both else (1,)):
            v = [(xl + (xt - xl) * c, sy * (y + n[0] * h * t), z + n[1] * h * t) for xl, xt, y, z, t in secs for c, h in FOIL]; N = len(FOIL); f = [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i) for j in range(len(secs) - 1) for i in range(N)] + [tuple(range(N)), tuple(range((len(secs) - 1) * N, len(secs) * N))]; s.k.mesh(v, f, m or s.M, bevel=0); edge and s.k.mesh([(x, y + (n[0] * g), z + (n[1] * g)) for (x, y, z), g in zip(v, [(.004 if h > 0 else -.004 if h < 0 else 0) for _ in secs for c, h in FOIL])], [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i) for j in range(len(secs) - 1) for i in ((0, 1, 10, 11) if not tail else (0, 1, 10, 11, 5, 6))], edge, bevel=0)
    def fin(s, x0, x1, x2, x3, z0, z1, y=0., cant=0., t=.09, both=True, m=None, **q): c = math.tan(R(cant)); s.foil([(x0, x1, y, z0, t), (x2, x3, y + (z1 - z0) * c, z1, t * .45)], (math.cos(R(cant)), -math.sin(R(cant))), both, m, **q)   # root lead and trail, tip lead and trail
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
    r = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(src, r.inputs[0]); e = r.color_ramp.elements; e[0].position, e[1].position = .34, .62; e[0].color, e[1].color = (.58, .57, .55, 1), (1.06, 1.06, 1.06, 1); return r.outputs[0]
