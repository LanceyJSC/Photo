"""The open battlefield, HQs, cards and unit plates. 1 unit = 4 m of battlefield."""
import os, random
from kit import *
from mathutils import noise
import vehicles as V
ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Art')
NAT = {'us': (.03, .075, .22), 'uk': (.20, .012, .035), 'ru': (.055, .085, .13), 'cn': (.30, .02, .012)}
X0, X1, Y0, Y1, LANE, SLOT = -34, 34, -9, 44, 2.45, 2.42   # terrain extent, lane pitch, slot pitch
GOLD = lambda: simple('Gold', (.72, .43, .12), .30, 1., noise=.25, nscale=9, bump=.05)
BRASS = lambda: simple('Brass', (.36, .23, .085), .38, 1., noise=.4, nscale=7, bump=.08)
FRAME = lambda: paint('FrameMetal', (.045, .047, .045), rough=.48, metal=.75, dust_h=0, wear=.9)
IVORY = lambda: simple('Ivory', (.86, .80, .66), .45); INK = lambda: simple('Ink', (.02, .017, .012), .7); PAPER = lambda: simple('Paper', (.50, .42, .29), .85, noise=.15, nscale=5, bump=.05)
def nation(n): return simple('Nation_' + n, NAT[n], .38, .25, noise=.25, nscale=5)

class Piece(Kit):
    fonts = {}
    def text(s, txt, size, loc, mat, width=None, depth=.012, weight='Bold', align='CENTER', wrap=None):
        f = s.fonts.get(weight)
        if not f or f not in list(bpy.data.fonts): f = s.fonts[weight] = bpy.data.fonts.load(os.path.join(ART, 'fonts', f'SairaCondensed-{weight}.ttf'))
        c = bpy.data.curves.new('t', 'FONT'); c.body = txt; c.font = f; c.size = size; c.align_x = align; c.align_y = 'CENTER'; c.extrude = depth; c.bevel_depth = min(.004, depth * .3); c.resolution_u = 3
        if wrap: c.text_boxes[0].width = wrap; c.align_x = 'CENTER'
        o = bpy.data.objects.new('t', c); bpy.context.collection.objects.link(o); bpy.context.view_layer.update()
        k = min(1, width / o.dimensions.x) if width and o.dimensions.x else 1; c.materials.append(mat); me = bpy.data.meshes.new_from_object(o); bpy.data.objects.remove(o)
        ob = bpy.data.objects.new('t', me); bpy.context.collection.objects.link(ob); ob.location = (loc[0] - (wrap / 2 if wrap else 0), loc[1], loc[2]); ob.scale = (k, 1, 1); s.obs.append(ob); return ob
    def photo(s, key, w, h, loc, focus=.5):
        img = bpy.data.images.load(os.path.abspath(os.path.join(ART, 'photos', key + '.webp')), check_existing=True); m = bpy.data.materials.get('Photo_' + key)
        if not m:
            m = bpy.data.materials.new('Photo_' + key); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); t = nt.nodes.new('ShaderNodeTexImage'); t.image = img
            nt.links.new(t.outputs[0], b.inputs['Base Color']); nt.links.new(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = .07; b.inputs['Roughness'].default_value = .62; b.inputs['Specular IOR Level'].default_value = .25
        me = bpy.data.meshes.new('ph'); me.from_pydata([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(name='UVMap'); ia, a = img.size[0] / img.size[1], w / h
        us, vs = (a / ia, 1) if ia > a else (1, ia / a); u0, v0 = (1 - us) * focus, (1 - vs) * .5
        for i, (u, v) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[i].uv = (u0 + u * us, v0 + v * vs)
        me.materials.append(m); o = bpy.data.objects.new('ph', me); bpy.context.collection.objects.link(o); o.location = loc; s.obs.append(o); return o
    def rounded(s, w, h, r, z0, z1, mat, loc=(0, 0), bevel=.012, hole=None, **k):
        def ring(w, h, r): return [(loc[0] + sx * (w / 2 - r) + r * math.cos(R(a + i * 15)), loc[1] + sy * (h / 2 - r) + r * math.sin(R(a + i * 15))) for sx, sy, a in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for i in range(7)]
        o = ring(w, h, r)
        if not hole: return s.slab(o, z0, z1, mat, bevel=bevel, seg=3, **k)
        q = ring(*hole, max(.005, min(r * .5, .05))); n = len(o); v = [(x, y, z) for z in (z0, z1) for L in (o, q) for x, y in L]; f = []
        for i in range(n):
            j = (i + 1) % n; f += [(i, j, 2 * n + j, 2 * n + i), (n + i, n + j, 3 * n + j, 3 * n + i), (2 * n + i, 2 * n + j, 3 * n + j, 3 * n + i), (i, j, n + j, n + i)]
        return s.mesh(v, f, mat, bevel=bevel, seg=3, **k)
    def badge(s, kind, val, loc, r):
        x, y, z = loc; g, m = BRASS(), simple('Enamel_' + kind, {'cost': (.62, .36, .04), 'atk': (.52, .055, .012), 'def': (.10, .16, .24), 'op': (.045, .05, .04)}[kind], .28, .35)
        if kind == 'def': P = [(-1, .85), (0, 1.05), (1, .85), (.95, -.1), (.55, -.75), (0, -1.12), (-.55, -.75), (-.95, -.1)]
        else: n = 6 if kind == 'cost' else 32; P = [(math.cos(2 * math.pi * (i + .5) / n), math.sin(2 * math.pi * (i + .5) / n)) for i in range(n)]
        s.slab([(x + a * r, y + b * r) for a, b in P], z, z + .07, g, inset=.05, bevel=.014, seg=3); s.slab([(x + a * r * .80, y + b * r * .80) for a, b in P], z + .05, z + .088, m, bevel=.01, seg=2)
        s.text(str(val), r * 1.42, (x, y + r * .02, z + .095), IVORY(), width=r * 1.35, depth=.014, weight='ExtraBold')

def card(c):
    """A physical card. c = dict(nat,name,type,cost,op,atk,def,text,art). Faces +Z, 1.5 x 2.1."""
    k = Piece('Card'); F, B, N = FRAME(), BRASS(), nation(c['nat'])
    k.rounded(1.5, 2.1, .10, 0, .05, F); k.rounded(1.5, 2.1, .10, .045, .085, F, hole=(1.36, 1.96)); k.rounded(1.375, 1.975, .05, .05, .078, B, hole=(1.33, 1.93), bevel=.006)
    k.photo(c['art'], 1.34, 1.02, (0, .46, .058)); k.box((1.40, .27, .05), (0, -.165, .085), N, bevel=.012); k.boxes((1.40, .016, .056), [(0, -.022, .086), (0, -.308, .086)], B, bevel=.004)
    k.text(c['name'].upper(), .185, (0, -.168, .112), IVORY(), width=1.24, depth=.007); k.box((1.33, .62, .03), (0, -.64, .055), PAPER(), bevel=.008); k.text(c['type'], .10, (0, -.41, .073), nation(c['nat']), depth=.003, weight='ExtraBold')
    if c.get('text'): k.text(c['text'], .108, (0, -.655, .073), INK(), depth=.002, weight='SemiBold', wrap=1.12)
    for sx in (-1, 1):
        for sy in (-1, 1): k.cyl(.022, .02, (sx * .695, sy * .93, .09), B, n=12, bevel=.004)
    k.badge('cost', c['cost'], (-.60, .90, .08), .215)
    if 'atk' in c: k.badge('op', c['op'], (-.62, .50, .08), .125); k.badge('atk', c['atk'], (-.58, -.90, .08), .20); k.badge('def', c['def'], (.58, -.90, .08), .20)
    return k.join()
def plate(c, w=1.75, h=1.12):
    """The unit's photo plate that sits on the battlefield. Faces +Z."""
    k = Piece('Plate'); F, B, N = FRAME(), BRASS(), nation(c['nat'])
    k.rounded(w, h, .08, 0, .07, F); k.rounded(w, h, .08, .065, .12, F, hole=(w - .15, h - .15)); k.rounded(w - .135, h - .135, .05, .07, .112, B, hole=(w - .18, h - .18), bevel=.006); k.photo(c['art'], w - .17, h - .17, (0, 0, .075))
    k.box((w - .16, .20, .03), (0, -h / 2 + .185, .098), N, bevel=.008); k.text(c['short'].upper(), .19, (0, -h / 2 + .185, .115), IVORY(), width=w - .75, depth=.006)
    k.badge('op', c['op'], (-w / 2 + .10, h / 2 - .10, .11), .115); k.badge('atk', c['atk'], (-w / 2 + .12, -h / 2 + .14, .11), .20); k.badge('def', c['def'], (w / 2 - .12, -h / 2 + .14, .11), .20); return k.join()

# ---------- battlefield ----------
def _craters():
    r = random.Random(5); c = [(r.uniform(-7, 7), r.uniform(-3.8, 3.8), r.uniform(.18, .42)) for _ in range(26)]
    return c + [(r.uniform(-24, 24), r.uniform(4, 34), r.uniform(.4, 1.3)) for _ in range(70)] + [(sg * r.uniform(7, 16), r.uniform(-7, 5), r.uniform(.3, .8)) for sg in (-1, 1) for _ in range(14)]
CRATERS = _craters()
def height(x, y):
    n = noise.fractal((x * .55, y * .55, 3.1), 1., 2., 6) * .10 + noise.fractal((x * 3.1, y * 3.1, 9), 1., 2., 4) * .018
    for cx, cy, r in CRATERS:
        d = math.hypot(x - cx, y - cy) / r
        if d < 1.6: n += r * (.28 * (min(d, 1) ** 2 - 1) if d < 1 else .10 * math.exp(-((d - 1.12) / .18) ** 2))
    for ty in (-LANE / 2, LANE / 2):   # trench on each side of no man's land
        d = abs(y - ty - .10 * math.sin(x * 1.3 + ty) - .05 * math.sin(x * 3.7)); n += -.20 * math.exp(-(d / .11) ** 4) + .055 * math.exp(-((d - .22) / .07) ** 2)
    for ty in (9.5, 17.):   # reserve trenches further back
        d = abs(y - ty - .8 * math.sin(x * .33 + ty) - .3 * math.sin(x * 1.1)); n += -.30 * math.exp(-(d / .22) ** 4) + .10 * math.exp(-((d - .42) / .14) ** 2)
    far = max(0, y - 6) / 38 + max(0, abs(x) - 9) / 40; n += far * (1.6 * noise.fractal((x * .09, y * .09, 20), 1., 2., 5) + .5 * far)
    road = abs(x + 9.2 - .9 * math.sin(y * .22)); n = n * (1 - .75 * math.exp(-(road / .8) ** 4)) - .05 * math.exp(-(road / .7) ** 4)   # supply road
    for w in (-.42, .42): n -= .05 * math.exp(-((abs(road) - .30) / .10) ** 2)
    return n
def ground_mat():
    m = bpy.data.materials.new('Ground'); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); L = nt.links.new
    from kit import _mk, _ramp, _mix; N = lambda t, **k: _mk(nt, t, k); P = N('ShaderNodeTexCoord').outputs['Object']; ns = lambda sc, d=8., r=.62: (lambda n: (L(P, n.inputs['Vector']), n.outputs[0])[1])(N('ShaderNodeTexNoise', i_Scale=sc, i_Detail=d, i_Roughness=r))
    mud = _ramp(nt, ns(3.), [(.3, (.045, .032, .02)), (.55, (.105, .075, .045)), (.75, (.17, .125, .078))]); grass = _ramp(nt, ns(16.), [(.3, (.028, .036, .012)), (.55, (.066, .072, .024)), (.75, (.13, .115, .045))])
    g = N('ShaderNodeNewGeometry'); sx = N('ShaderNodeSeparateXYZ'); L(g.outputs['Normal'], sx.inputs[0]); flat = _ramp(nt, sx.outputs[2], [(.82, (0, 0, 0)), (.95, (1, 1, 1))]); patch = _ramp(nt, ns(1.1, 6.), [(.45, (0, 0, 0)), (.56, (1, 1, 1))])
    f = _mix(nt, 1., flat, patch, 'MULTIPLY'); col = _mix(nt, f, mud, grass); pz = N('ShaderNodeSeparateXYZ'); L(P, pz.inputs[0]); wet = _ramp(nt, pz.outputs[2], [(0., (0, 0, 0)), (1, (0, 0, 0))])
    wm = N('ShaderNodeMapRange'); wm.inputs[1].default_value = -.10; wm.inputs[2].default_value = -.17; L(pz.outputs[2], wm.inputs[0]); col = _mix(nt, wm.outputs[0], col, (.018, .015, .011)); L(col, b.inputs['Base Color'])
    rm = N('ShaderNodeMapRange'); rm.inputs[3].default_value = .92; rm.inputs[4].default_value = .12; L(wm.outputs[0], rm.inputs[0]); L(rm.outputs[0], b.inputs['Roughness'])
    bp = N('ShaderNodeBump', i_Strength=.55, i_Distance=.03); L(ns(28., 10.), bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal']); return m
def scatter(name, proto, places):
    c = bpy.data.objects.new(name, None)
    for loc, rot, sc in places: o = bpy.data.objects.new(name, proto); o.location = loc; o.rotation_euler = rot; o.scale = (sc,) * 3 if not isinstance(sc, tuple) else sc; bpy.context.collection.objects.link(o)
def _axis(a, b, c0, c1, fine, grow):
    """Grid lines: dense between c0 and c1, spreading out towards the edges."""
    v = [c0 + (c1 - c0) * i / round((c1 - c0) / fine) for i in range(round((c1 - c0) / fine) + 1)]; st = fine; q = c1
    while q < b: st *= grow; q += st; v.append(q)
    st = fine; q = c0; L = []
    while q > a: st *= grow; q -= st; L.append(q)
    return L[::-1] + v
def battlefield():
    rnd = random.Random(11); xs, ys = _axis(X0, X1, -8.5, 8.5, .030, 1.012), _axis(Y0, Y1, -5, 5.5, .030, 1.010); nx, ny = len(xs), len(ys); v = [(x, y, height(x, y)) for y in ys for x in xs]
    me = bpy.data.meshes.new('SM_Battlefield'); me.from_pydata(v, [], [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]); me.shade_smooth(); me.materials.append(ground_mat()); print('INFO ground', nx, ny)
    bpy.context.collection.objects.link(bpy.data.objects.new('SM_Battlefield', me))
    # grass tufts
    gm = simple('GrassBlade', (.095, .10, .034), .8, noise=.5, nscale=1.5); gm2 = simple('GrassDry', (.21, .17, .075), .85); protos = []
    for q in range(4):
        vs, fs = [], []
        for i in range(16):
            a, l, d = rnd.uniform(0, 6.28), rnd.uniform(.05, .13), rnd.uniform(0, .05); bx, by = d * math.cos(a), d * math.sin(a); k = len(vs); px, py = -math.sin(a) * .005, math.cos(a) * .005; lean = l * rnd.uniform(.2, .7)
            vs += [(bx - px, by - py, -.01), (bx + px, by + py, -.01), (bx + lean * math.cos(a), by + lean * math.sin(a), l)]; fs.append((k, k + 1, k + 2))
        g = bpy.data.meshes.new('SM_Grass'); g.from_pydata(vs, [], fs); g.materials.append(gm if q < 3 else gm2); protos.append(g)
    for q, g in enumerate(protos):
        pl = []
        while len(pl) < 6500:
            x, y = (rnd.uniform(-8.5, 8.5), rnd.uniform(-5, 5)) if len(pl) < 2600 else (rnd.uniform(-17, 17), rnd.uniform(-7, 19))
            if noise.fractal((x * .9, y * .9, 40), 1., 2., 3) > -.12 and height(x, y) > -.07 and rnd.random() < .9: pl.append(((x, y, height(x, y)), (0, 0, rnd.uniform(0, 6.28)), rnd.uniform(.6, 1.35) * (1 if len(pl) < 2600 else 1.7)))
        scatter('Grass', g, pl)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1); [setattr(w, 'co', w.co * (1 + .35 * noise.noise(w.co * 1.7))) for w in bm.verts]; rk = bpy.data.meshes.new('SM_Rock'); bm.to_mesh(rk); bm.free(); rk.materials.append(simple('Rock', (.16, .145, .125), .9, noise=.4, nscale=3, bump=.6))
    scatter('Rock', rk, [((x, y, height(x, y)), (rnd.random() * 6, rnd.random() * 6, 0), rnd.uniform(.012, .05) if rnd.random() < .93 else rnd.uniform(.08, .2)) for x, y in ((rnd.uniform(-14, 14), rnd.uniform(-6, 14)) for _ in range(2200))])
    # sandbags along both trench lips, wire in front
    s = Kit('bag'); s.sphere(1, (0, 0, 0), simple('Sandbag', (.30, .235, .14), .95, noise=.3, nscale=5, bump=.7), scale=(.105, .058, .036)); bag = s.join().data; bpy.data.objects.remove(bpy.data.objects['bag']); pl = []
    for sg in (-1, 1):
        for sec in range(-4, 13):
            if rnd.random() < .18: continue
            x0 = -6.2 + sec * 1.42
            for row in range(3):
                for i in range(6 - row):
                    x = x0 + (i + row * .5) * .185; y = sg * (LANE / 2 - .23) + .10 * math.sin(x * 1.3 + sg * LANE / 2) + .05 * math.sin(x * 3.7) + rnd.uniform(-.012, .012); pl.append(((x, y, height(x, y) + .03 + row * .058), (rnd.uniform(-.1, .1), 0, rnd.uniform(-.15, .15)), rnd.uniform(.92, 1.08)))
    scatter('Sandbag', bag, pl); k = Kit('SM_Wire'); wd = simple('OldWood', (.10, .065, .038), .9, noise=.4, nscale=8, bump=.5); wire = simple('RustyWire', (.13, .075, .045), .6, .8)
    for sg in (-1, 1):
        for i in range(-5, 14):
            x = -6 + i * 1.7 + rnd.uniform(-.1, .1); y = sg * .74; z = height(x, y)
            for t in (-1, 1): k.rod((x, y - .09 * t, z - .05), (x, y + .09 * t, z + .22), .011, wd, n=6)
        c = bpy.data.curves.new('w', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = .0032; c.bevel_resolution = 0; sp = c.splines.new('POLY'); n = 5200; sp.points.add(n - 1)
        for i, p in enumerate(sp.points): x = -14 + 28 * i / n; a = i * .26; p.co = (x + .02 * math.sin(a * .5), sg * .74 + .085 * math.cos(a), height(x, sg * .74) + .105 + .085 * math.sin(a), 1)
        c.materials.append(wire); bpy.context.collection.objects.link(bpy.data.objects.new('Wire', c))
    k.join(); ruins(rnd); trees(rnd)
def ruins(rnd):
    br = simple('Plaster', (.30, .265, .21), .92, noise=.4, nscale=4, bump=.6); bk = simple('Brick', (.20, .075, .045), .92, noise=.45, nscale=11, bump=.7); wd = simple('OldWood', (.10, .065, .038), .9)
    for cx, cy, rot, mat, sc in ((-7.6, 1.2, 12, br, 2.3), (7.9, .9, -20, bk, 2.5), (-6.9, 6.6, 5, bk, 2.8), (8.6, -3.9, 30, br, 2.2), (1.6, 7.0, -8, br, 2.9), (5.6, 7.9, 14, bk, 3.2), (-2.6, 8.4, 20, br, 3.), (-13, 5, 40, br, 3.4), (13, 6, -35, br, 3.6), (9.5, 13, 10, bk, 3.8), (-4, 14, -12, br, 4.), (3, 13.4, 25, bk, 3.8)):
        k = Kit('SM_Ruin')
        for (ax, ay, bx, by) in ((-.4, -.3, .4, -.3), (-.4, -.3, -.4, .3), (.4, -.3, .4, .3)):
            L = math.hypot(bx - ax, by - ay); n = int(L / .026)
            for i in range(n):
                t = (i + .5) / n; top = .32 + .42 * noise.fractal((cx * 3 + ax * 5 + t * 2.6, cy + ay * 7, 2.), 1., 2., 4) + rnd.uniform(-.008, .008)
                if n > 26 and i % 10 in (4, 5, 6): k.box((.0268, .05, .14) if ay == by else (.05, .0268, .14), (ax + (bx - ax) * t, ay + (by - ay) * t, .07), mat, bevel=0); top = max(top, .42); k.box((.0268, .05, .1) if ay == by else (.05, .0268, .1), (ax + (bx - ax) * t, ay + (by - ay) * t, top - .05), mat, bevel=0); continue
                top = max(.08, top); k.box((.0268, .05, top) if ay == by else (.05, .0268, top), (ax + (bx - ax) * t, ay + (by - ay) * t, top / 2), mat, bevel=0)
        for i in range(34): r = rnd.uniform(.015, .05); k.box((r * 2, r * 1.3, r), (rnd.uniform(-.5, .5), rnd.uniform(-.5, .4), .015), mat, rot=(rnd.uniform(-30, 30), rnd.uniform(-30, 30), rnd.uniform(0, 180)), bevel=.004)
        for i in range(3): k.rod((rnd.uniform(-.3, .3), -.25, .05), (rnd.uniform(-.3, .3), .25, rnd.uniform(.2, .4)), .014, wd, n=6)
        o = k.join(); o.location = (cx, cy, height(cx, cy) - .08); o.rotation_euler.z = R(rot); o.scale = (sc,) * 3
def hq(nat):
    """Concrete command bunker with a flag, antennas and satellite dish. Faces -Y."""
    k = Piece('SM_HQ_' + nat); C = simple('Concrete', (.25, .24, .215), .9, noise=.3, nscale=3.5, bump=.4); S, D = STEEL(), DARK(); N = nation(nat); O = paint('CratePaint', (.10, .11, .055), scale=3)
    k.box((1.9, 1.15, .52), (0, 0, .24), C, taper=(.90, .84), bevel=.03); k.box((1.98, 1.25, .11), (0, 0, .53), C, bevel=.03); k.box((1.0, .72, .30), (-.25, .10, .72), C, taper=(.92, .9), bevel=.025); k.box((1.08, .82, .07), (-.25, .10, .89), C, bevel=.02)
    k.box((.70, .06, .085), (-.25, -.262, .74), simple('Bore', (.002, .002, .002), .9)); k.box((.34, .06, .36), (.42, -.555, .19), S, rot=(-4, 0, 0)); k.box((.42, .1, .05), (.42, -.58, .40), C); k.boxes((.38, .04, .07), [(-.55, -.555, .32), (-.05, -.555, .32)], simple('WarmWindow', (1., .55, .18), .4, emit=9.)); k.box((.9, .02, .12), (-.25, -.36, .60), N, rot=(0, 0, 0))
    for i in range(4): k.box((.09, .02, .36), (-.86 + i * .0, -.6, .18), C) if not i else None
    k.rod((.72, .2, .55), (.72, .2, 1.75), .016, S, n=10); k.sphere(.03, (.72, .2, 1.76), GOLD()); n = 18; vs = [(.735 + .70 * i / n, .2 + .055 * math.sin(i * .62) * (i / n) ** .5, z - .05 * (i / n) ** 2) for i in range(n + 1) for z in (1.22, 1.70)]
    k.mesh(vs, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], FLAG(nat), bevel=0)
    k.rod((-.60, .3, .9), (-.60, .3, 1.55), .012, S, n=8); k.boxes((.30, .008, .008), [(-.60, .3, 1.2 + i * .09) for i in range(4)], S, bevel=0); k.rod((.05, .28, .92), (.05, .28, 1.08), .03, S); d = k.sphere(.22, (.05, .20, 1.17), simple('Dish', (.45, .45, .42), .5), scale=(1, .28, 1), rot=(-25, 0, 0))
    k.box((.30, .22, .20), (-.78, -.66, .10), O, bevel=.012); k.box((.26, .20, .18), (-.76, -.66, .29), O, rot=(0, 0, 14), bevel=.012)
    for i in range(3): k.cyl(.075, .21, (.80 + i * .02, -.60 - i * .16, .10), O, n=20, bevel=.008)
    return k.join()
def FLAG(n):
    m = bpy.data.materials.new('Flag_' + n); m.use_nodes = True; nt = m.node_tree; b = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'); g = bpy.data.images.load(os.path.abspath(os.path.join(ART, 'flags', n + '.png')), check_existing=True); t = nt.nodes.new('ShaderNodeTexImage'); t.image = g
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); nt.links.new(tc.outputs['Object'], mp.inputs[0]); mp.inputs[1].default_value = (-.735 / .70, -1.22 / .48, 0); mp.inputs[3].default_value = (1 / .70, 1, 1 / .48)
    sp = nt.nodes.new('ShaderNodeSeparateXYZ'); cb = nt.nodes.new('ShaderNodeCombineXYZ'); mp.inputs[1].default_value = (-.735 / .70, 0, -1.22 / .48); nt.links.new(mp.outputs[0], sp.inputs[0]); nt.links.new(sp.outputs[0], cb.inputs[0]); nt.links.new(sp.outputs[2], cb.inputs[1]); nt.links.new(cb.outputs[0], t.inputs[0]); nt.links.new(t.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .8; return m
def trees(rnd):
    """Shell-blasted bare trees: scattered near the lines, thickening into woods behind."""
    bark = simple('Bark', (.055, .043, .032), .95, noise=.4, nscale=9, bump=.7); protos = []
    for q in range(5):
        r = random.Random(70 + q); vs, fs = [], []
        def limb(p, d, l, w, dep):
            segs = 4; pts = [p]; dd = d.copy()
            for i in range(segs): dd = (dd + Vector((r.uniform(-.22, .22), r.uniform(-.22, .22), r.uniform(-.05, .14)))).normalized(); pts.append(pts[-1] + dd * l / segs)
            n = 7 if dep == 0 else 4; k = len(vs); ax = dd.orthogonal().normalized(); ay = dd.cross(ax)
            for i, c in enumerate(pts):
                rad = w * (1 - .75 * i / segs)
                for j in range(n): a = 6.283 * j / n; vs.append(tuple(c + (ax * math.cos(a) + ay * math.sin(a)) * rad))
            for i in range(segs):
                for j in range(n): fs.append((k + i * n + j, k + i * n + (j + 1) % n, k + (i + 1) * n + (j + 1) % n, k + (i + 1) * n + j))
            if dep < 3:
                for i in range((9, 5, 4)[dep]): t = r.uniform(.35 if dep == 0 else .2, 1); c = pts[min(segs - 1, int(t * segs))].lerp(pts[min(segs, int(t * segs) + 1)], t * segs % 1); limb(c, (dd * .55 + Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-.1, .7)))).normalized(), l * r.uniform(.32, .55), w * .42 * (1.1 - t * .5), dep + 1)
        limb(Vector((0, 0, -.1)), Vector((0, 0, 1)), 2.3 if q else 1.0, .085, 0); me = bpy.data.meshes.new('SM_Tree'); me.from_pydata(vs, [], fs); me.shade_smooth(); me.materials.append(bark); protos.append(me)
    for q, t in enumerate(protos):
        pl = []
        while len(pl) < 46:
            x, y = rnd.uniform(-26, 26), rnd.uniform(-5, 38)
            if abs(x) < 7.4 and y < 6 or abs(x + 9.2) < 1.1 or rnd.random() > (.25 if y < 14 else .9): continue
            pl.append(((x, y, height(x, y)), (rnd.uniform(-.1, .1), rnd.uniform(-.1, .1), rnd.uniform(0, 6.28)), rnd.uniform(.7, 1.25)))
        scatter('Tree', t, pl)
def smoke(x, y, h, w, seed=0, dark=.05, a=.85, lean=.5):
    """A smoke column: camera-facing sheets with a noise-driven, soft-edged alpha."""
    m = bpy.data.materials.new('Smoke'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); from kit import _mk, _ramp; N = lambda t, **k: _mk(nt, t, k); L = nt.links.new
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs[1].default_value = (seed * 3.7, seed * 1.9, 0); mp.inputs[3].default_value = (2.2, 3.2 * h / w / 2, 1); L(tc.outputs['UV'], mp.inputs[0]); n = N('ShaderNodeTexNoise', i_Scale=1.7, i_Detail=9., i_Roughness=.6, i_Distortion=.7); L(mp.outputs[0], n.inputs['Vector'])
    s = N('ShaderNodeSeparateXYZ'); L(tc.outputs['UV'], s.inputs[0]); f = lambda op, a, b=None, c=None: (lambda q: ([L(v, q.inputs[i]) if hasattr(v, 'is_linked') else setattr(q.inputs[i], 'default_value', v) for i, v in enumerate((a, b, c)) if v is not None], q.outputs[0])[1])(N('ShaderNodeMath', operation=op))
    cx = f('MULTIPLY_ADD', s.outputs[1], lean * .35, .5 - lean * .17); wd = f('MULTIPLY_ADD', f('POWER', s.outputs[1], .6), .30, .05); d = f('DIVIDE', f('ABSOLUTE', f('SUBTRACT', s.outputs[0], cx)), wd)
    e = f('SUBTRACT', 1.25, d); al = f('MULTIPLY', f('SUBTRACT', f('MULTIPLY_ADD', e, .75, n.outputs[0]), .72), 2.6); fade = f('MULTIPLY', f('SUBTRACT', 1., f('POWER', s.outputs[1], 2.2)), a); al = f('MULTIPLY', f('MAXIMUM', f('MINIMUM', al, 1.), 0.), fade)
    df = N('ShaderNodeBsdfDiffuse'); L(_ramp(nt, n.outputs[0], [(.35, (dark * .4,) * 3), (.7, (dark * 2.4, dark * 2.3, dark * 2.2))]), df.inputs[0]); tr = N('ShaderNodeBsdfTransparent'); mx = N('ShaderNodeMixShader'); L(al, mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(df.outputs[0], mx.inputs[2]); o = N('ShaderNodeOutputMaterial'); L(mx.outputs[0], o.inputs[0])
    z = height(x, y); me = bpy.data.meshes.new('Smoke'); me.from_pydata([(x - w, y, z), (x + w, y, z), (x + w, y + h * .1, z + h), (x - w, y + h * .1, z + h)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(name='UVMap'); [setattr(uv.data[i], 'uv', p) for i, p in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; me.materials.append(m); ob = bpy.data.objects.new('Smoke', me); ob.visible_shadow = False; bpy.context.collection.objects.link(ob)
def haze(ys, col=(.60, .52, .44), a=.12):
    for i, y in enumerate(ys):
        m = bpy.data.materials.new('Haze'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); from kit import _mk; e = _mk(nt, 'ShaderNodeEmission', {}); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = .55; t = _mk(nt, 'ShaderNodeBsdfTransparent', {}); x = _mk(nt, 'ShaderNodeMixShader', {}); x.inputs[0].default_value = a; o = _mk(nt, 'ShaderNodeOutputMaterial', {}); nt.links.new(t.outputs[0], x.inputs[1]); nt.links.new(e.outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], o.inputs[0])
        me = bpy.data.meshes.new('Haze'); me.from_pydata([(-80, y, -4), (80, y, -4), (80, y, 60), (-80, y, 60)], [], [(0, 1, 2, 3)]); me.materials.append(m); ob = bpy.data.objects.new('Haze', me); ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False; bpy.context.collection.objects.link(ob)
