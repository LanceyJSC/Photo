"""Infantry: a MakeHuman body (CC0 assets) dressed in uniform, body armour, helmet, pack and rifle, then posed.
python soldier.py <makehuman data folder> <export nation|bake nation|look nation out.png pose ...>
Each pose is its own mesh and the run is a set of frames, so hundreds can be drawn cheaply. Metres, x forward, y left, z up."""
import sys, os, json, math; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import kit; from kit import *
MH = sys.argv[1] if len(sys.argv) > 1 else ''
CLOTH = dict(us=((.235, .200, .125), [(.120, .128, .066), (.120, .085, .050)]), uk=((.165, .165, .088), [(.055, .078, .030), (.085, .060, .034)]), ru=((.070, .088, .038), [(.026, .040, .018), (.110, .082, .045)]), cn=((.120, .140, .070), [(.050, .070, .034), (.165, .120, .066)]))
GEAR = dict(us=(.150, .125, .078), uk=(.125, .115, .066), ru=(.052, .062, .032), cn=(.095, .105, .055))
SEG = ['pelvis', 'belly', 'chest', 'head', 'uarmL', 'farmL', 'handL', 'fingL', 'uarmR', 'farmR', 'handR', 'fingR', 'thighL', 'shinL', 'footL', 'thighR', 'shinR', 'footR', 'rifle']
def segment(b):
    s = b[-1] if b[-2:] in ('.L', '.R') else ''
    for a, q in (('upperarm', 'uarm'), ('lowerarm', 'farm'), ('wrist', 'hand'), ('metacarpal', 'hand'), ('finger', 'fing'), ('upperleg', 'thigh'), ('lowerleg', 'shin'), ('foot', 'foot'), ('toe', 'foot')):
        if b.startswith(a): return q + s
    if b.startswith(('clavicle', 'shoulder', 'breast', 'spine01', 'spine02', 'spine03')): return 'chest'
    return 'belly' if b.startswith(('spine04',)) else 'pelvis' if b.startswith(('root', 'pelvis', 'spine05')) else 'head'
def body():
    """Vertices, faces by group, one weight per segment and the joints between segments, all at rest."""
    V, F, g = [], {}, None
    for l in open(f'{MH}/3dobjs/base.obj'):
        w = l.split()
        if l.startswith('v '): V.append([float(q) for q in w[1:4]])
        elif l.startswith('g '): g = w[1]
        elif l.startswith('f '): F.setdefault(g, []).append([int(q.split('/')[0]) - 1 for q in w[1:]])
    V = np.array(V)
    for t in ('caucasian-male-young', 'universal-male-young-averagemuscle-averageweight'):
        for l in open(f'{MH}/targets/macrodetails/{t}.target'):
            w = l.split()
            if len(w) == 4 and not l.startswith('#'): V[int(w[0])] += [float(q) for q in w[1:]]
    sk = json.load(open(f'{MH}/rigs/default.mhskel')); J = {b: V[sk['joints'][q['head']]].mean(0) for b, q in sk['bones'].items()}; E = {b: V[sk['joints'][q['tail']]].mean(0) for b, q in sk['bones'].items()}
    W = np.zeros((len(V), len(SEG)))
    for b, L in json.load(open(f'{MH}/rigs/default_weights.mhw'))['weights'].items():
        c = SEG.index(segment(b))
        for i, w in L: W[i, c] += w
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9); low = V[[i for f in F['body'] for i in f]][:, 1].min(); m = lambda p: np.array([p[2], p[0], p[1] - low]) * .1
    V = np.array([m(p) for p in V]); j = lambda b, D=J: m(D[b])
    R0 = dict(pelvis=(j('pelvis.L') + j('pelvis.R')) / 2, belly=j('spine04'), chest=j('spine03'), head=j('neck02'))
    for s in 'LR': R0.update({'uarm' + s: j(f'upperarm01.{s}'), 'farm' + s: j(f'lowerarm01.{s}'), 'hand' + s: j(f'wrist.{s}'), 'fing' + s: j(f'finger3-1.{s}'), 'tip' + s: j(f'finger3-3.{s}', E), 'thigh' + s: j(f'upperleg01.{s}'), 'shin' + s: j(f'lowerleg01.{s}'), 'foot' + s: j(f'foot.{s}'), 'toe' + s: j(f'foot.{s}', E)})
    R0['rifle'] = np.array([0., -.45, 1.0]); return V, F, W, R0

def molle(name, c):
    """Heavy nylon covered in rows of stitched webbing, with frayed, paler edges."""
    m = simple(name, c, .9, noise=.35, nscale=45, bump=.25); nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); X = nt.nodes.new; L = nt.links.new
    def ma(op, *a):
        q = X('ShaderNodeMath'); q.operation = op
        for i, v in enumerate(a): L(v, q.inputs[i]) if hasattr(v, 'is_linked') else setattr(q.inputs[i], 'default_value', v)
        return q.outputs[0]
    sp = X('ShaderNodeSeparateXYZ'); L(X('ShaderNodeTexCoord').outputs['Object'], sp.inputs[0]); z = ma('FRACT', ma('DIVIDE', sp.outputs[2], .050)); y = ma('FRACT', ma('DIVIDE', ma('ADD', sp.outputs[1], ma('MULTIPLY', sp.outputs[0], .6)), .038)); band = ma('MULTIPLY', ma('SMOOTH_MIN', ma('MULTIPLY', z, 12.), ma('MULTIPLY', ma('SUBTRACT', .52, z), 12.), .3), 1.); band = ma('MINIMUM', ma('MAXIMUM', band, 0.), 1.)
    tack = ma('LESS_THAN', ma('ABSOLUTE', ma('SUBTRACT', y, .5)), .07); h = ma('SUBTRACT', band, ma('MULTIPLY', ma('MULTIPLY', tack, band), .8)); bp = X('ShaderNodeBump'); bp.inputs['Strength'].default_value = .9; bp.inputs['Distance'].default_value = .0035; L(h, bp.inputs['Height'])
    if b.inputs['Normal'].is_linked: L(b.inputs['Normal'].links[0].from_socket, bp.inputs['Normal'])
    L(bp.outputs[0], b.inputs['Normal']); src = b.inputs['Base Color']; col = X('ShaderNodeMixRGB'); col.blend_type = 'MULTIPLY'; col.inputs[0].default_value = 1.
    if src.is_linked: L(src.links[0].from_socket, col.inputs[1])
    else: col.inputs[1].default_value = src.default_value
    g = X('ShaderNodeCombineColor'); v = ma('ADD', .72, ma('MULTIPLY', h, .38)); [L(v, g.inputs[i]) for i in range(3)]; L(g.outputs[0], col.inputs[2]); L(col.outputs[0], src); return m
def dressed(nation, at=False):
    """The whole soldier at rest as one mesh, with a vertex group for each segment."""
    V, F, W, J = body(); base, camo = CLOTH[nation]; look = dict(scale=dict(us=13., uk=9., ru=8., cn=9.)[nation], pixel=dict(us=0., uk=0., ru=.022, cn=.016)[nation]); C = paint('Cloth', base, camo, **look, rough=.92, wear=0., dust=(.17, .13, .085), dust_h=.55, streaks=0.); g = GEAR[nation]; web = molle('Webbing', g); web2 = molle('Webbing2', tuple(q * .74 for q in g)); boot = simple('Boot', (.060, .044, .028) if nation in ('us', 'uk') else (.016, .015, .013), .75, noise=.3, nscale=30, bump=.3); skin = simple('Skin', (.40, .235, .155), .55, noise=.12, nscale=18); glove = simple('Glove', (.045, .042, .034), .9, noise=.3, nscale=60, bump=.4); black = simple('GunBlack', (.020, .020, .021), .48, noise=.25, nscale=40); tan = simple('GunTan', (.14, .11, .07), .6) if nation in ('us', 'uk') else simple('GunPlum', (.035, .022, .016), .5); lens = simple('Lens', (.010, .011, .013), .12); obs = []
    def part(faces, push, mat, ratio=1.):
        ids = sorted({i for f in faces for i in f}); at = {v: n for n, v in enumerate(ids)}; me = bpy.data.meshes.new('b'); me.from_pydata([tuple(V[i]) for i in ids], [], [[at[i] for i in f] for f in faces]); me.update(); me.materials.append(mat); me.shade_smooth()
        nr = np.array([v.normal for v in me.vertices]); co = np.array([v.co for v in me.vertices]) + nr * np.array([push(V[i], W[i]) for i in ids])[:, None]; me.vertices.foreach_set('co', co.ravel()); o = bpy.data.objects.new('b', me); bpy.context.collection.objects.link(o)
        for c, s in enumerate(SEG): o.vertex_groups.new(name=s)
        for n, i in enumerate(ids):
            for c in np.nonzero(W[i] > .01)[0]: o.vertex_groups[int(c)].add([n], float(W[i, c]), 'REPLACE')
        if ratio < 1: m = o.modifiers.new('d', 'DECIMATE'); m.ratio = ratio
        obs.append(o); return o
    ix = SEG.index; legs = [ix(q + s) for q in ('thigh', 'shin') for s in 'LR']; arms = [ix(q + s) for q in ('uarm', 'farm') for s in 'LR']; hands = [ix(q + s) for q in ('hand', 'fing') for s in 'LR']
    ank = J['footL'][2]; top = lambda f: min(V[i][2] for i in f)
    wrinkle = lambda p, k: k * (noise.noise(p * 13) + .6 * noise.noise(p * 27 + Vector((5, 1, 2))))
    from mathutils import noise as _n; globals()['noise'] = _n
    def loose(p, w): v = Vector(p); l, a = w[legs].sum(), w[arms].sum(); return .012 + .020 * l + .010 * a + wrinkle(v, .009 + .006 * l) + (.016 * max(0, 1 - abs(p[2] - ank - .13) / .10) if l > .5 else 0)
    # the uniform: draped by uniform.py. The full cloth is kept to bake its folds from; the game model is a lighter copy with the same weights
    d = np.load(os.path.join(HERE, 'uniform.npz')); P, Q = d['rest'].astype(float), d['weights'].astype(float); me = bpy.data.meshes.new('cloth'); me.from_pydata([tuple(p) for p in P], [], [list(map(int, f)) for f in d['faces']]); me.update(); me.materials.append(C); me.shade_smooth(); fine = bpy.data.objects.new('FineCloth', me); bpy.context.collection.objects.link(fine); low = bpy.data.objects.new('b', me.copy()); bpy.context.collection.objects.link(low)
    for c, s in enumerate(SEG):
        low.vertex_groups.new(name=s)
    for i in range(len(P)):
        for c in np.nonzero(Q[i] > .01)[0]: low.vertex_groups[int(c)].add([i], float(Q[i, c]), 'REPLACE')
    m = low.modifiers.new('d', 'DECIMATE'); m.ratio = .10; obs.append(low); fine.hide_render = True
    part([f for f in F['body'] if min(W[i][hands].sum() for i in f) > .30], lambda p, w: .0035 + .0012 * noise.noise(Vector(p) * 90), glove, .30)
    neck = J['head'][2] - .05; part([f for f in F['body'] if min(W[i][ix('head')] for i in f) > .25 and top(f) > neck], lambda p, w: .001, skin, .22)
    # a neck gaiter pulled up over the nose
    ey = max(V[i][2] for f in F['body'] for i in f) - .118; scarf = simple('Gaiter', tuple(q * .8 for q in GEAR[nation]), .95, noise=.3, nscale=70, bump=.6)
    part([f for f in F['body'] if min(W[i][ix('head')] for i in f) > .10 and max(V[i][2] for i in f) < ey - .012 and top(f) > neck - .06], lambda p, w: .006 + (.012 if p[2] < neck + .05 else 0) + .005 * abs(math.sin(p[2] * 150 + 3 * noise.noise(Vector(p) * 14))) * (p[2] < neck + .09), scarf, .45)
    k = Kit('Soldier'); seg = lambda s: setattr(k, 'part', s)
    # boots
    for s in 'LR':
        ids = sorted({i for f in F['body'] for i in f}); sd = 1 if s == 'L' else -1
        for name, lo, hi, m, sg in (('sole', -1, .035, black, 'foot'), ('foot', .012, .125, boot, 'foot'), ('shaft', .085, .235, boot, 'shin')):
            P = [V[i] for i in ids if lo < V[i][2] < hi and V[i][1] * sd > 0]; c = np.mean(P, 0); bm = bmesh.new(); [bm.verts.new(c + (p - c) * np.array([1.07, 1.12, 1.02])) for p in P[::2]]; r = bmesh.ops.convex_hull(bm, input=bm.verts); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); me = bpy.data.meshes.new('h'); bm.to_mesh(me); bm.free(); seg(sg + s); o = k._add(me, m, (0, 0, 0), (0, 0, 0), 0); q = o.modifiers.new('d', 'DECIMATE'); q.ratio = .35
        x, y, z = J['shin' + s]; seg('shin' + s); k.box((.055, .13, .15), (x + .068, y, z - .015), web2, rot=(0, -6, 0), bevel=.022, seg=2)
        if s == 'R': x, y, z = J['thighR']; seg('thighR'); k.box((.15, .035, .20), (x + .005, y - .125, z - .20), web2, rot=(-5, 0, 0), bevel=.012); k.box((.05, .03, .09), (x, y - .150, z - .10), black, bevel=.01)
    # plate carrier with pouches, radio, pack
    cx, _, cz = J['chest']; cz += .16; seg('chest'); hx = lambda z: cx + .01
    k.box((.055, .29, .33), (cx + .150, 0, cz), web, rot=(0, -7, 0), bevel=.022, taper=(1, .80)); k.box((.055, .30, .36), (cx - .115, 0, cz + .01), web, rot=(0, 5, 0), bevel=.022, taper=(1, .82)); [k.box((.24, .045, .15), (cx + .015, y, cz - .105), web, bevel=.016) for y in (-.170, .170)]; [k.box((.26, .055, .024), (cx + .02, y, cz + .205), web, rot=(0, 0, 0), bevel=.01) for y in (-.105, .105)]
    if nation == 'us':
        for i in range(3): k.box((.045, .080, .14), (cx + .196, -.090 + i * .090, cz - .085), web2, bevel=.010); k.box((.050, .078, .045), (cx + .197, -.090 + i * .090, cz - .030), web, bevel=.010)
        k.box((.040, .11, .07), (cx + .185, .05, cz + .075), web2, bevel=.012)
    elif nation == 'uk':
        [k.box((.055, .062, .15), (cx + .200, -.105 + i * .070, cz - .080), web2, bevel=.010) for i in range(4)]; k.box((.045, .15, .08), (cx + .188, 0, cz + .070), web2, bevel=.014); [k.box((.10, .075, .13), (cx + .06, y, cz - .115), web2, bevel=.018) for y in (-.205, .205)]
    elif nation == 'ru':   # chest rig with tall curved-magazine pouches, plates over the shoulders and groin
        [k.box((.070, .068, .19), (cx + .205, -.112 + i * .075, cz - .100), web2, rot=(0, -5, 0), bevel=.012) for i in range(4)]; [k.box((.072, .066, .05), (cx + .210, -.112 + i * .075, cz - .020), web, bevel=.010) for i in range(4)]; k.box((.030, .24, .13), (cx + .165, 0, cz - .235), web, rot=(0, -6, 0), bevel=.016); [k.box((.13, .035, .13), (cx + .015, y, cz + .150), web, rot=(28 if y < 0 else -28, 0, 0), bevel=.016) for y in (-.215, .215)]
    else:
        [k.box((.050, .085, .16), (cx + .198, y, cz - .085), web2, bevel=.012) for y in (-.095, 0, .095)]; k.box((.030, .20, .05), (cx + .182, 0, cz + .055), web2, bevel=.008); k.box((.045, .20, .10), (cx + .165, 0, cz - .225), web2, bevel=.016)
    k.box((.05, .055, .13), (cx + .12, .165, cz - .02), black, bevel=.010); k.rod((cx + .11, .165, cz + .04), (cx + .06, .185, cz + .34), .005, black, n=6); k.box((.045, .07, .10), (cx + .11, -.180, cz - .09), web2, bevel=.016)
    pack = dict(us=(.15, .29, .38), uk=(.18, .31, .46), ru=(.12, .27, .33), cn=(.16, .28, .42))[nation]; k.box(pack, (cx - .14 - pack[0] / 2, 0, cz + .02), web, rot=(0, 4, 0), bevel=.045, seg=3); k.box((.06, .21, .19), (cx - .155 - pack[0], 0, cz - .05), web2, rot=(0, 4, 0), bevel=.026); [k.box((pack[0] + .02, .018, .30), (cx - .14 - pack[0] / 2, y, cz + .02), web2, bevel=.006) for y in (-.085, .085)]
    # belt
    seg('pelvis'); px, _, pz = J['pelvis']; pz += .115; pts = [(px + .155 * math.cos(a) + .005, .188 * math.sin(a)) for a in (i * math.pi / 12 for i in range(24))]; k.slab(pts, pz - .028, pz + .028, web2, bevel=.008); [k.box((.075, .055, .12), (px + .16 * math.cos(R(a)), .195 * math.sin(R(a)), pz - .045), web, rot=(0, 0, a), bevel=.014) for a in (62, 118, 200, 160, 242)]
    # helmet with cover, rails, night-vision mount and strap; glasses and headset
    seg('head'); hd = np.array([V[i] for f in F['body'] for i in f if W[i][ix('head')] > .9 and V[i][2] > J['head'][2] + .10]); lo, hi = hd.min(0), hd.max(0); hc = Vector(((lo[0] + hi[0]) / 2 - .012, 0, hi[2] - .095)); rx, ry = (hi[0] - lo[0]) / 2 * .98 + .012, (hi[1] - lo[1]) / 2 + .022
    v, f = [], []; n, m = 28, 8
    for j in range(m + 1):
        t = j / m * math.pi / 2
        for i in range(n):
            a = 2 * math.pi * i / n; c = math.cos(a); rim = {'us': -.012 if c > .55 else -.030 if abs(c) < .45 else -.052 if c < 0 else -.022, 'uk': -.012 if c > .55 else -.034 if abs(c) < .5 else -.060 if c < 0 else -.024, 'ru': -.016 if c > .6 else -.070 if c < .35 else -.045, 'cn': -.018 if c > .65 else -.058 if c < .2 else -.040}[nation]; v.append((hc.x + rx * math.cos(t) * c * (1.05 if c < 0 else 1.), ry * math.cos(t) * math.sin(a), hc.z + (rim if j == 0 else 0) + .125 * math.sin(t) + (0 if j else 0)))
    for j in range(m): f += [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for i in range(n)]
    o = k.mesh(v, f, paint('HelmetCover', base, camo, **look, rough=.93, wear=0., dust=(.17, .13, .085), dust_h=.1), bevel=0); sd = o.modifiers.new('s', 'SOLIDIFY'); sd.thickness = .010; sd.offset = 1; o.modifiers.move(1, 0)
    if nation in ('us', 'uk'): [k.box((.10, .012, .022), (hc.x + .005, y * (ry + .009), hc.z + .030), black, bevel=.004) for y in (-1, 1)]; k.box((.020, .045, .045), (hc.x + rx + .008, 0, hc.z + .050), black, rot=(0, -14, 0), bevel=.006)
    if nation == 'uk': k.box((.040, .10, .060), (hc.x - rx * 1.05 - .010, 0, hc.z + .015), web2, bevel=.016); [k.box((.022, .010, .055), (hc.x + .02 - i * .045, y * (ry + .006 - i * .006), hc.z + .070 - i * .004), web, rot=(20 * y, 0, 25 * i), bevel=.003) for i in range(3) for y in (-1, 1)]   # scrim tied into the cover
    if nation == 'us': k.box((.035, .08, .05), (hc.x - rx * 1.05 - .004, 0, hc.z + .02), web2, bevel=.014)
    if nation == 'ru':     # goggles pushed up on the brow, and their strap
        k.box((.035, .150, .060), (hc.x + rx * .93, 0, hc.z + .052), black, rot=(0, -28, 0), bevel=.020, seg=3); k.box((.012, .120, .038), (hc.x + rx * .93 + .016, 0, hc.z + .057), lens, rot=(0, -28, 0), bevel=.010); [k.box((.15, .006, .022), (hc.x, y * (ry * .99 + .004), hc.z + .038), black, rot=(0, 0, -5 * y), bevel=.002) for y in (-1, 1)]
    if nation == 'cn': [k.box((.085, .010, .018), (hc.x + .005, y * (ry + .007), hc.z + .012), web2, bevel=.003) for y in (-1, 1)]; k.box((.014, .050, .030), (hc.x + rx + .002, 0, hc.z + .042), web2, rot=(0, -14, 0), bevel=.005)
    ez = hi[2] - .118; [k.box((.012, .062, .036), (hi[0] - .020 - .004, y, ez), lens, rot=(0, -4, 14 * (1 if y > 0 else -1)), bevel=.008) for y in (-.034, .034)]; [k.box((.095, .005, .012), (hc.x + .035, y * (ry - .018), ez + .006), black, bevel=.002) for y in (-1, 1)]; [k.cyl(.036, .026, (hc.x + .005, y * (ry - .004), ez - .022), black, (90, 0, 0), n=20, bevel=.008) for y in (-1, 1)]
    [k.rod((hc.x + .02, y * (ry - .008), hc.z - .02), (hi[0] - .045, y * .022, hi[2] - .235), .0045, web2, n=6) for y in (-1, 1)]; [k.rod((hc.x - .04, y * (ry - .008), hc.z - .02), (hi[0] - .045, y * .022, hi[2] - .235), .0045, web2, n=6) for y in (-1, 1)]
    # carbine: origin at the pistol grip, barrel along x
    seg('rifle'); o = Vector(J['rifle']); B = lambda size, at, mat, **q: k.box(size, tuple(o + Vector(at)), mat, **q); D = lambda a, b, r, mat, **q: k.rod(tuple(o + Vector(a)), tuple(o + Vector(b)), r, mat, **q)
    mag = lambda x, z, n, step, tilt, bend: [B((.055, .025, step + .006), (x + bend * (q / n) ** 2, 0, z - q * step), black, rot=(0, tilt - q * bend * 260, 0), bevel=.004) for q in range(n)]
    dot = lambda x, z: (D((x - .045, 0, z), (x + .045, 0, z), .021, black, n=16), D((x + .044, 0, z), (x + .047, 0, z), .017, lens, n=16), B((.05, .02, .025), (x, 0, z - .026), black, bevel=.003))
    if at:                 # anti-tank weapon in place of the rifle: Javelin, NLAW, Kornet on its tripod, HJ-12
        gr = simple('Tube', dict(us=(.085, .095, .052), uk=(.080, .092, .050), ru=(.060, .078, .038), cn=(.075, .092, .050))[nation], .7, noise=.2, nscale=30, bump=.2); B((.035, .034, .11), (-.02, 0, -.040), black, rot=(0, 14, 0), bevel=.010); y = -.085
        if nation == 'us':   D((-.72, y, .115), (.46, y, .115), .070, gr, n=28); [D((a, y, .115), (b, y, .115), .092, black, n=28) for a, b in ((-.78, -.68), (.42, .52))]; D((.518, y, .115), (.522, y, .115), .075, lens, n=24); B((.26, .19, .20), (.10, .055, .110), gr, bevel=.02); D((.22, .055, .125), (.262, .055, .125), .062, black, n=24); D((.258, .055, .125), (.264, .055, .125), .052, lens, n=24); B((.09, .06, .07), (-.06, .055, .120), black, bevel=.015); B((.05, .05, .10), (.255, .01, .010), black, bevel=.01)
        elif nation == 'uk': B((.86, .150, .150), (-.13, y, .115), gr, bevel=.030); [D((a, y, .115), (b, y, .115), .108, black, n=24) for a, b in ((-.62, -.54), (.29, .37))]; D((.368, y, .115), (.373, y, .115), .085, gr, n=24); B((.20, .06, .09), (.02, .030, .165), black, bevel=.012); D((.10, .030, .175), (.145, .030, .175), .024, black, n=16); D((.144, .030, .175), (.147, .030, .175), .020, lens, n=16); B((.30, .035, .04), (.05, y, .020), black, bevel=.01); B((.04, .04, .10), (.255, .01, .000), black, bevel=.01)
        elif nation == 'ru':   # stands on its own tripod, so the gunner only aims it
            D((-.52, -.02, .20), (.70, -.02, .20), .084, gr, n=28); [D((a, -.02, .20), (b, -.02, .20), .096, black, n=28) for a, b in ((-.54, -.48), (.16, .20), (.66, .72))]; D((.718, -.02, .20), (.722, -.02, .20), .078, gr, n=24); B((.34, .16, .14), (.12, -.02, .035), gr, bevel=.02); B((.30, .13, .19), (.10, .155, .060), gr, bevel=.02); D((.24, .155, .075), (.275, .155, .075), .048, black, n=20); D((.273, .155, .075), (.277, .155, .075), .040, lens, n=20); D((.12, -.02, -.02), (.12, -.02, -.20), .035, black, n=16)
            for a in (0, 130, 230): c, d = math.cos(R(a)), math.sin(R(a)); D((.12, -.02, -.16), (.12 + c * .62, -.02 + d * .62, -.60), .020, black, r2=.016, n=10); D((.12 + c * .62, -.02 + d * .62, -.605), (.12 + c * .62, -.02 + d * .62, -.625), .045, black, n=14)
        else:                D((-.74, y, .120), (.46, y, .120), .074, gr, n=28); [D((a, y, .120), (b, y, .120), .100, black, n=28) for a, b in ((-.80, -.71), (.43, .51))]; D((.508, y, .120), (.512, y, .120), .080, gr, n=24); B((.22, .15, .17), (.12, .045, .125), black, bevel=.02); D((.22, .045, .14), (.252, .045, .14), .050, gr, n=22); D((.25, .045, .14), (.254, .045, .14), .042, lens, n=22); B((.08, .05, .06), (-.02, .045, .13), black, bevel=.012); B((.05, .05, .10), (.255, .01, .010), black, bevel=.01)
    elif nation == 'us':     # M4A1: flat-top receiver, collapsing stock, straight magazine, foregrip
        B((.215, .040, .070), (.045, 0, .045), black, bevel=.006); B((.27, .044, .050), (.285, 0, .055), tan, bevel=.008); D((.42, 0, .055), (.60, 0, .055), .0090, black, n=12); D((.565, 0, .055), (.625, 0, .055), .0135, black, n=12); B((.42, .018, .012), (.20, 0, .089), black, bevel=.002); B((.035, .034, .11), (-.012, 0, -.035), black, rot=(0, 16, 0), bevel=.010)
        D((-.06, 0, .050), (-.20, 0, .050), .015, black, n=12); B((.14, .036, .095), (-.225, 0, .032), tan, bevel=.012, taper=(.9, 1)); mag(.088, .005, 4, .040, -8, .02); dot(.05, .128); B((.030, .030, .075), (.33, 0, .000), black, bevel=.008); B((.07, .018, .022), (.36, .030, .062), black, bevel=.004)
    elif nation == 'uk':   # SA80 A3: bullpup, so the magazine sits behind the grip and the body runs back to the shoulder
        B((.42, .046, .085), (-.095, 0, .045), tan, bevel=.012); B((.03, .044, .135), (-.300, 0, .030), black, bevel=.010); B((.24, .046, .058), (.225, 0, .050), tan, bevel=.008); D((.34, 0, .052), (.50, 0, .052), .0095, black, n=12); D((.47, 0, .052), (.525, 0, .052), .0135, black, n=12); B((.035, .034, .105), (.000, 0, -.040), black, rot=(0, 12, 0), bevel=.010); mag(-.135, -.005, 4, .042, -4, .02)
        B((.34, .018, .012), (.12, 0, .092), black, bevel=.002); D((-.07, 0, .130), (.11, 0, .130), .019, black, n=16); D((.10, 0, .130), (.150, 0, .130), .026, black, n=18); D((.149, 0, .130), (.152, 0, .130), .022, lens, n=18); B((.05, .02, .03), (.02, 0, .105), black, bevel=.003); B((.030, .030, .080), (.29, 0, -.010), black, bevel=.008)
    elif nation == 'ru':   # AK-12: long slab receiver, gas tube over the barrel, deeply curved magazine
        B((.26, .038, .058), (.040, 0, .045), black, bevel=.006); B((.25, .030, .022), (.045, 0, .082), black, bevel=.008); B((.17, .046, .050), (.255, 0, .046), black, bevel=.010); D((.17, 0, .083), (.40, 0, .083), .0115, black, n=12); D((.34, 0, .052), (.60, 0, .052), .0085, black, n=12); B((.022, .018, .060), (.42, 0, .070), black, bevel=.003); D((.575, 0, .052), (.650, 0, .052), .0145, black, n=12); B((.034, .032, .105), (-.030, 0, -.035), black, rot=(0, 18, 0), bevel=.010)
        mag(.095, -.002, 6, .032, -10, .075); D((-.09, 0, .052), (-.21, 0, .045), .014, black, n=12); B((.13, .032, .100), (-.235, 0, .025), black, bevel=.012, taper=(.85, 1)); dot(.06, .124)
    else:                  # QBZ-191: short receiver, slab handguard, gently curved magazine
        B((.22, .040, .072), (.045, 0, .044), tan, bevel=.008); B((.23, .048, .060), (.265, 0, .050), tan, bevel=.012); B((.42, .018, .012), (.18, 0, .088), black, bevel=.002); D((.37, 0, .052), (.56, 0, .052), .0090, black, n=12); D((.52, 0, .052), (.585, 0, .052), .0135, black, n=12); B((.035, .034, .108), (-.016, 0, -.036), black, rot=(0, 15, 0), bevel=.010); mag(.090, .000, 5, .035, -8, .045); D((-.06, 0, .052), (-.19, 0, .050), .016, black, n=12); B((.15, .036, .105), (-.225, 0, .028), tan, bevel=.014, taper=(.8, 1)); D((.0, 0, .130), (.13, 0, .130), .020, black, n=16); D((.129, 0, .130), (.133, 0, .130), .017, lens, n=16); B((.06, .02, .03), (.05, 0, .104), black, bevel=.003)
    soft = bpy.data.textures.new('soft', 'CLOUDS'); soft.noise_scale = .07; soft.noise_depth = 2   # pouches and packs are filled cloth, not boxes: round them and let them sag
    for ob in k.obs:
        if ob.data.materials and ob.data.materials[0].name.startswith(('Webbing', 'HelmetCover')) and len(ob.data.polygons) < 200:
            m = ob.modifiers.new('f', 'SUBSURF'); m.subdivision_type = 'SIMPLE'; m.levels = m.render_levels = 1; m = ob.modifiers.new('w', 'DISPLACE'); m.texture = soft; m.texture_coords = 'GLOBAL'; m.strength = .020; m.mid_level = .52; ob.data.shade_smooth()
    gear = k.join(); lay = gear.data.attributes['part'].data; names = list(kit.PARTS); [gear.vertex_groups.new(name=s) for s in SEG]
    for p in gear.data.polygons: gear.vertex_groups[names[lay[p.index].value]].add(list(p.vertices), 1., 'REPLACE')
    dg = bpy.context.evaluated_depsgraph_get(); keep = []
    for ob in obs: me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); q = bpy.data.objects.new('p', me); bpy.context.collection.objects.link(q); [q.vertex_groups.new(name=s) for s in SEG]; keep.append(q); bpy.data.objects.remove(ob)
    bpy.context.view_layer.update(); [q.select_set(False) for q in bpy.context.view_layer.objects]; [q.select_set(True) for q in keep + [gear]]; bpy.context.view_layer.objects.active = gear; bpy.ops.object.join(); gear.name = 'Soldier'; return gear, J

# ---------- posing ----------
def rot(yaw=0, pitch=0, roll=0): return np.array(Matrix.Rotation(R(yaw), 3, 'Z') @ Matrix.Rotation(R(pitch), 3, 'Y') @ Matrix.Rotation(R(roll), 3, 'X'))   # pitch leans forward
def unit(v): return v / max(1e-9, np.linalg.norm(v))
def frame(d, n): d = unit(d); n = unit(n - d * np.dot(n, d)); return np.stack([d, n, np.cross(d, n)], 1)
def limb(a, b, c, A, C, pole):
    """Bends the two-bone limb a-b-c so it runs from A to C with its middle joint towards pole. Returns both rotations and the new middle and end."""
    l1, l2 = np.linalg.norm(b - a), np.linalg.norm(c - b); d = C - A; L = min(np.linalg.norm(d), (l1 + l2) * .999); u = unit(d); x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = math.sqrt(max(0, l1 * l1 - x * x)); p = unit(pole - u * np.dot(pole, u)); B = A + u * x + p * h; E = A + u * L
    rest = np.cross(b - a, c - b); n = np.cross(B - A, E - B); return frame(B - A, n) @ frame(b - a, rest).T, frame(E - B, n) @ frame(c - b, rest).T, B, E
def pose(J, hip, lean, feet, gun, twist=0., head=(0, 0, 0), pelvis=(0, 0, 0), knees=None, elbows=((.1, .5, -.9), (-.2, -.7, -.7)), belly=.5):
    """hip: pelvis position. feet: for left and right (ankle position, foot pitch). gun: (position from the middle of the shoulders in the chest's own turn, yaw, pitch, roll)."""
    G = {}; P = rot(*pelvis); O = {}
    def put(s, M, at): G[s] = (M, at - M @ J[s]); O[s] = at
    H = np.array(hip, float); put('pelvis', P, H); go = lambda s, p: G[s][0] @ p + G[s][1]
    ch = rot(twist, lean, 0); half = rot(twist * .5, pelvis[1] + (lean - pelvis[1]) * belly, 0); put('belly', half, go('pelvis', J['belly'])); put('chest', ch, go('belly', J['chest'])); hd = rot(*head); put('head', hd, go('chest', J['head']))
    mid = go('chest', (J['uarmL'] + J['uarmR']) / 2); gp, gy, gt, gr = gun; g = rot(gy, gt, gr); gp = mid + rot(twist, 0, 0) @ np.array(gp, float); G['rifle'] = (g, gp - g @ J['rifle'])
    grip = {'R': (gp + g @ np.array([-.055, -.012, -.105]), np.array([.55, .18, .80])), 'L': (gp + g @ np.array([.255, .045, -.045]), np.array([.62, -.45, .62]))}
    for i, s in enumerate('LR'):
        A = go('chest', J['uarm' + s]); C, hdir = grip[s]; Ra, Rb, B, E = limb(J['uarm' + s], J['farm' + s], J['hand' + s], A, C, rot(twist, 0, 0) @ np.array(elbows[i], float)); put('uarm' + s, Ra, A); put('farm' + s, Rb, B); d0 = J['fing' + s] - J['hand' + s]; sd = 1. if s == 'L' else -1.
        palm = np.array([0, -sd, 0]); rn = np.cross(d0, np.array([0., 0, 1.])); h = frame(g @ hdir, g @ (palm * (1 if s == 'L' else 1))) @ frame(d0, np.array([0, -sd * .35, -1.])).T; put('hand' + s, h, E); ax = unit(np.cross(d0, np.array([0, -sd * .35, -1.]))); c = np.array(Matrix.Rotation(R(82), 3, Vector(ax))); put('fing' + s, h @ c, go('hand' + s, J['fing' + s]))
        A = go('pelvis', J['thigh' + s]); at, fp = feet[i]; kn = np.array((knees[i] if knees else (1, sd * .12, .1)), float); Ra, Rb, B, E = limb(J['thigh' + s], J['shin' + s], J['foot' + s], A, np.array(at, float), kn); put('thigh' + s, Ra, A); put('shin' + s, Rb, B); put('foot' + s, rot(sd * 6, fp, 0) if not isinstance(fp, np.ndarray) else fp, E)
    return G
def run(t):
    """One moment of a run with the rifle held across the chest; t goes from 0 to 1 over two steps."""
    def leg(q):
        q %= 1
        if q < .38: s = q / .38; return .30 - .66 * s, .0 + .07 * max(0, s - .6) / .4, -14 * (1 - s * 3) if s < .33 else 38 * max(0, (s - .55) / .45)
        s = (q - .38) / .62; return -.36 + .66 * (s * s * (3 - 2 * s)), .07 * (1 - s) + .36 * math.sin(math.pi * min(1, s * 1.08)) ** 1.2 * (1 - .35 * s), 38 + 30 * math.sin(math.pi * s) * (1 - s) - 52 * s
    a, b = leg(t), leg(t + .5); bob = .030 * math.cos(4 * math.pi * (t - .19)); sw = math.sin(2 * math.pi * t); f = lambda q, sd: ((q[0], sd * .075, .075 + max(0, q[1])), q[2])
    return dict(hip=(0, 0, .865 - bob), lean=17, twist=7 * sw, pelvis=(-6 * sw, 6, 0), head=(0, 3, 0), feet=(f(a, 1), f(b, -1)), gun=((.27, -.03 + .012 * sw, -.27 + .012 * math.cos(4 * math.pi * t)), 38, 14, 12))
FLAT = lambda y=0: rot(y, 0, 0)
POSES = {**{f'Run{i}': run(i / 8) for i in range(8)},
    'Aim': dict(hip=(0, 0, .845), lean=9, twist=-26, pelvis=(-20, 2, 0), head=(-2, 6, 9), feet=(((.27, .13, .075), 0), ((-.22, -.13, .078), 6)), gun=((.29, -.135, .010), 0, 0, 0)),
    'Kneel': dict(hip=(-.08, 0, .475), lean=14, twist=-28, pelvis=(-24, 4, 0), head=(-2, 8, 9), feet=(((.36, .13, .075), 0), ((-.36, -.14, .105), 72)), knees=((1, .1, .9), (1, -.3, -.6)), gun=((.29, -.135, .010), 0, 0, 0)),
    'Crouch': dict(hip=(-.02, 0, .640), lean=36, twist=-10, pelvis=(-8, 14, 0), head=(0, 2, 0), feet=(((.30, .11, .075), 0), ((-.38, -.11, .125), 34)), gun=((.30, -.08, -.17), 8, 6, 0)),
    'Tripod': dict(hip=(-.16, 0, .400), lean=20, twist=-8, pelvis=(-10, 6, 0), head=(0, 4, 0), feet=(((.30, .20, .075), 0), ((-.42, -.16, .105), 72)), knees=((1, .5, .9), (1, -.5, -.6)), gun=((.40, -.06, -.255), 0, 0, 0)),
    'Prone': dict(hip=(-.52, 0, .135), lean=66, twist=0, pelvis=(0, 86, 0), head=(0, 4, 6), feet=(((-1.30, .26, .085), rot(28, 84, 0)), ((-1.32, -.20, .085), rot(-28, 84, 0))), knees=((0, 1, -.1), (0, -1, -.1)), elbows=((-.3, .8, -.8), (-.5, -.8, -.8)), belly=.35, gun=((.30, -.12, .030), 0, 0, 0)),
    'Down': dict(hip=(0, 0, .125), lean=-86, twist=14, pelvis=(0, -90, 0), head=(30, -80, 0), feet=(((.76, .24, .075), rot(30, -80, 0)), ((.62, -.30, .10), rot(-40, -80, 0))), knees=((0, .3, 1), (0, -.9, .5)), elbows=((0, 1, -.2), (0, -1, -.2)), belly=.4, gun=((.05, -.45, -.02), 70, 0, 80))}
def posed(o, J, name):
    G = pose(J, **POSES[name]); me = o.data.copy(); co = np.array([v.co for v in me.vertices]); W = np.zeros((len(co), len(SEG)))
    order = [o.vertex_groups[i].name for i in range(len(o.vertex_groups))]
    for i, v in enumerate(me.vertices):
        for g in v.groups: W[i, SEG.index(order[g.group])] += g.weight
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9); out = np.zeros_like(co)
    for c, s in enumerate(SEG): M, t = G[s]; out += W[:, c:c + 1] * (co @ M.T + t)
    me.vertices.foreach_set('co', out.ravel()); me.update(); q = bpy.data.objects.new('SM_Soldier_' + name, me); bpy.context.collection.objects.link(q); return q
def finish(o, name, res):
    """Textures for the game model: its own paint, then the folds of the fine cloth, shadows in the creases and paler ridges where cloth and gear rub."""
    import export as X; from PIL import Image
    X.bake(o, name, res, samples=4); sc = bpy.context.scene; T = os.path.join(X.OUT, 'Textures', f'T_{name}_'); fine = bpy.data.objects['FineCloth']; mats = list({m.name: m for m in o.data.materials}.values()); keep = []
    img = bpy.data.images.new('tmp', res, res, alpha=False, float_buffer=True); img.colorspace_settings.name = 'Non-Color'
    for m in mats:
        nt = m.node_tree; t = nt.nodes.new('ShaderNodeTexImage'); t.image = img; nt.nodes.active = t; out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); e = nt.nodes.new('ShaderNodeEmission'); g = nt.nodes.new('ShaderNodeNewGeometry'); keep.append((nt, out, b, e, g, m.name.startswith('Cloth')))
    def grab(kind, **k): img.pixels.foreach_set(np.zeros(res * res * 4, np.float32)); bpy.ops.object.bake(type=kind, **k); a = np.empty(res * res * 4, np.float32); img.pixels.foreach_get(a); return a.reshape(res, res, 4)[::-1, :, :3].copy()
    def wire(f): [f(*q) for q in keep]
    X.select(o); wire(lambda nt, out, b, e, g, c: (nt.links.new(e.outputs[0], out.inputs[0]), [nt.links.remove(l) for l in list(e.inputs[0].links)], setattr(e.inputs[0], 'default_value', (1, 1, 1, 1) if c else (0, 0, 0, 1)))); mask = grab('EMIT')[:, :, :1]
    wire(lambda nt, out, b, e, g, c: nt.links.new(b.outputs[0], out.inputs[0])); sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.light_settings.distance = .22; sc.cycles.samples = 24; ao = grab('AO')[:, :, :1]; sc.cycles.samples = 4
    # from the fine cloth on to the game model
    fine.hide_render = False; fm = fine.data.materials[0].copy(); fine.data.materials.clear(); fine.data.materials.append(fm); fine.select_set(True); bpy.context.view_layer.objects.active = o; s2a = dict(use_selected_to_active=True, cage_extrusion=.016, max_ray_distance=.036); nf = grab('NORMAL', normal_space='TANGENT', normal_g='NEG_Y', **s2a)
    nt = fm.node_tree; out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); e = nt.nodes.new('ShaderNodeEmission'); g = nt.nodes.new('ShaderNodeNewGeometry'); nt.links.new(g.outputs['Pointiness'], e.inputs[0]); nt.links.new(e.outputs[0], out.inputs[0]); pt = grab('EMIT', **s2a)[:, :, :1]; fine.hide_render = True; fine.select_set(False)
    has = mask * (nf.sum(2, keepdims=True) > .2); ld = lambda s: np.asarray(Image.open(T + s + '.jpg').convert('RGB'), np.float32) / 255; sv = lambda s, a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(T + s + '.jpg', quality=92)
    N = ld('N'); sv('N', N * (1 - has) + nf * has); ridge = np.clip((pt - .5) * 5.5, -.45, .55) * has; dark = .30 + .70 * np.clip(ao, 0, 1) ** 1.15; sv('BC', ld('BC') * (dark * (1 + ridge * .8)) ** .75)
if __name__ == '__main__':
    kit.reset(); what = sys.argv[2]
    if what == 'look':
        o, J = dressed(sys.argv[3].split(':')[0], ':' in sys.argv[3]); print('INFO faces', len(o.data.polygons), 'height', max(v.co.z for v in o.data.vertices)); L = sys.argv[5:]
        for i, n in enumerate(L): q = posed(o, J, n); q.location = (0, 0, 0); q.location.y = -(i % 6 - (min(6, len(L)) - 1) / 2) * 1.25; q.location.x = -(i // 6) * 2.2; q.rotation_euler.z = R(-40)
        bpy.data.objects.remove(o); f = Kit('floor'); f.box((60, 60, .1), (0, 0, -.05), simple('Floor', (.10, .09, .075), .9), bevel=0); sc = bpy.context.scene; w = bpy.data.worlds.new('w'); sc.world = w; w.node_tree.nodes['Background'].inputs[0].default_value = (.45, .5, .6, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .7
        l = bpy.data.lights.new('s', 'SUN'); l.energy = 4.5; l.angle = .03; l.color = (1, .85, .68); s = bpy.data.objects.new('s', l); sc.collection.objects.link(s); s.rotation_euler = Vector((-6, -4, -7)).to_track_quat('-Z', 'Y').to_euler(); cd = bpy.data.cameras.new('c'); cd.lens = 50; cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam; rows = (len(L) - 1) // 6; cam.location = (9.6 + rows, 0, 1.9 + rows * 1.2); cam.rotation_euler = (Vector((-rows, 0, .85)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        r = sc.render; r.engine = 'CYCLES'; sc.cycles.samples = 12; sc.cycles.use_denoising = True; r.resolution_x, r.resolution_y = 1400, 520 + rows * 180; r.threads_mode = 'FIXED'; r.threads = 4; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; r.filepath = os.path.abspath(sys.argv[4]); bpy.ops.render.render(write_still=True)
    else:
        import export as X; nation = sys.argv[3]; o, J = dressed(nation, what == 'at'); X.unwrap(o)
        if what == 'at': finish(o, 'SoldierAT_' + nation, 1024); X.fbx(posed(o, J, 'Tripod' if nation == 'ru' else 'Kneel'), 'SM_SoldierAT_' + nation)   # one pose: kneeling with the anti-tank weapon
        else:
            if what != 'export': finish(o, 'Soldier_' + nation, 2048)
            for n in POSES:
                if n != 'Tripod': X.fbx(posed(o, J, n), f'SM_Soldier_{nation}_{n}')
