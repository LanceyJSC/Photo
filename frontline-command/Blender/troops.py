"""The soldiers: one jointed body for each man, dressed and equipped as his own army is. Metres, x forward, y left, z up.
A MakeHuman body and head (CC0) shaped into different faces; the uniform is draped by uniform.py; helmets, vests, packs, boots and weapons are built here from photographs.
python troops.py <makehuman data folder> look <out.png> <drill.json> [nation+face ...]     a picture of them doing what the game's own movement code tells them
python troops.py <makehuman data folder> make <nation+face> | arm <nation>                 game model with its skeleton and pictures | rifle, launcher"""
import sys, os, json, math; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, soldier as S, kit; from kit import *; from soldier import SEG, cap, molle, MH; from mathutils import noise; from mathutils.bvhtree import BVHTree
S.noise = noise; srgb = lambda h: tuple((lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4)(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)); ix = SEG.index
# gloves, boots, vest webbing, pouches, shemagh or balaclava, sling
KIT = dict(us=dict(glove='6E5C42', boot='6A5238', gear='6F6249', pouch='7B6E53', scarf='6B6046', sling='5C4E38'), uk=dict(glove='4A4632', boot='3E2E22', gear='6A6A48', pouch='74704C', scarf='5D6844', sling='3C3A2C'), ru=dict(glove='17181A', boot='141414', gear='4F5A3A', pouch='56603E', scarf='20241C', sling='8C7440'), cn=dict(glove='2E3428', boot='5E4C36', gear='8A8A72', pouch='7C806A', scarf='4C6340', sling='3A3F2E'))
# who he is: head shape, extra shaping, skin, hair, stubble, face paint, and what he wears
WHO = dict(us0=dict(race='caucasian', shape={'chin/chin-width-incr': .5, 'head/head-square': .4, 'nose/nose-hump-incr': .3}, skin='C08E70', hair='3A2A1C', stubble=.25, paint=0, glasses=1, nvg=1, pack=.6, pads=1), us1=dict(race='african', shape={'chin/chin-prominent-incr': .4, 'head/head-oval': .5}, skin='6B4630', hair='120E0C', stubble=.12, paint=0, glasses=0, nvg=0, pack=0, pads=1),
    uk0=dict(race='caucasian', shape={'head/head-rectangular': .6, 'cheek/l-cheek-bones-incr': .5, 'cheek/r-cheek-bones-incr': .5}, skin='C79578', hair='5A3E24', stubble=.45, paint=.8, glasses=0, scarf='neck', pack=1.15, pads=0), uk1=dict(race='caucasian', shape={'head/head-round': .5, 'nose/nose-width2-incr': .4, 'chin/chin-height-incr': .4}, skin='B98468', hair='2A1C14', stubble=.7, paint=0, glasses=1, scarf='neck', pack=.75, pads=1),
    ru0=dict(race='caucasian', shape={'cheek/l-cheek-bones-incr': .7, 'cheek/r-cheek-bones-incr': .7, 'head/head-square': .5}, skin='C4937A', hair='4A3420', stubble=.2, paint=0, glasses=0, goggles=1, scarf='mask', pack=.7, pads=1), ru1=dict(race='caucasian', shape={'chin/chin-width-incr': .7, 'head/head-rectangular': .4, 'nose/nose-hump-incr': .6}, skin='BC8A70', hair='1E1610', stubble=.55, paint=0, glasses=0, goggles=0, pack=0, pads=1),
    cn0=dict(race='asian', shape={'head/head-oval': .5}, skin='C2946C', hair='100C0A', stubble=0, paint=0, glasses=0, pack=.9, pads=0), cn1=dict(race='asian', shape={'head/head-square': .5, 'cheek/l-cheek-bones-incr': .5, 'cheek/r-cheek-bones-incr': .5}, skin='AE7F58', hair='100C0A', stubble=.08, paint=.9, glasses=1, pack=0, pads=1))
def target(name):
    I, D = [], []
    for l in open(f'{MH}/targets/{name}.target'):
        w = l.split()
        if len(w) == 4 and not l.startswith('#'): I.append(int(w[0])); D.append([float(q) for q in w[1:]])
    D = np.array(D); return np.array(I, int), D[:, [2, 0, 1]] * .1
def cloth(name, nation, scale=.75, mud=.45, tint=(1, 1, 1)):
    """Printed cotton: the nation's pattern wrapped round the body, a fine weave, dust and mud from the ground up."""
    m, nt, b, N = kit._nodes(name)
    if not nt: return m
    L = nt.links.new; P = N('ShaderNodeTexCoord').outputs['Object']; mp = N('ShaderNodeMapping'); mp.inputs[3].default_value = (1 / scale,) * 3; L(P, mp.inputs[0]); t = N('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{HERE}/camo_{nation}.jpg', check_existing=True); t.projection = 'BOX'; t.projection_blend = .06; t.interpolation = 'Closest' if nation in ('ru', 'cn') else 'Linear'; L(mp.outputs[0], t.inputs[0])
    n = N('ShaderNodeTexNoise', i_Scale=5., i_Detail=8., i_Roughness=.65); L(P, n.inputs['Vector']); col = kit._mix(nt, 1., t.outputs[0], (*tint, 1), 'MULTIPLY'); col = kit._mix(nt, 1., col, kit._ramp(nt, n.outputs[0], [(.3, (.80, .79, .77)), (.7, (1.06, 1.05, 1.03))]), 'MULTIPLY')
    if mud: s = N('ShaderNodeSeparateXYZ'); L(P, s.inputs[0]); q = N('ShaderNodeMath', operation='MULTIPLY_ADD', i_1=.55, i_2=-.28); L(n.outputs[0], q.inputs[0]); z = N('ShaderNodeMath', operation='ADD'); L(s.outputs[2], z.inputs[0]); L(q.outputs[0], z.inputs[1]); col = kit._mix(nt, kit._ramp(nt, z.outputs[0], [(.05, (.75,) * 3), (mud, (.12,) * 3), (mud + .25, (.0,) * 3)]), col, (.155, .115, .070))
    L(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .93; w = N('ShaderNodeTexNoise', i_Scale=420., i_Detail=2.); L(P, w.inputs['Vector']); bp = N('ShaderNodeBump', i_Strength=.25, i_Distance=.0015); L(w.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal']); return m
def flesh(name, rough, bump):
    m, nt, b, N = kit._nodes(name)
    if nt: L = nt.links.new; a = N('ShaderNodeAttribute', attribute_name='col'); n = N('ShaderNodeTexNoise', i_Scale=320., i_Detail=4.); L(N('ShaderNodeTexCoord').outputs['Object'], n.inputs['Vector']); L(kit._mix(nt, 1., a.outputs['Color'], kit._ramp(nt, n.outputs[0], [(.3, (.90,) * 3), (.7, (1.08,) * 3)]), 'MULTIPLY'), b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough; bp = N('ShaderNodeBump', i_Strength=bump, i_Distance=.0012); L(n.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
    return m
def flag(nation):
    m, nt, b, N = kit._nodes('Flag_' + nation)
    if nt: t = N('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{HERE}/flag_{nation}.jpg', check_existing=True); u = N('ShaderNodeUVMap'); u.uv_map = 'flag'; nt.links.new(u.outputs[0], t.inputs[0]); nt.links.new(kit._mix(nt, 1., t.outputs[0], (.8, .78, .74, 1), 'MULTIPLY'), b.inputs['Base Color']); b.inputs['Roughness'].default_value = .9
    return m
def face(P, w, J, who, eyes, rest):
    """The colour of the skin at every point of the head: brows, lips, stubble, redder where the blood shows, darker round the eyes."""
    base = np.array(srgb(who['skin'])); hair = np.array(srgb(who['hair'])); dark = base.mean() < .12; C = np.repeat(base[None], len(P), 0); nz = lambda p, s, o=0.: noise.noise(Vector(p) * s + Vector((o, 0, 0))); mouth = rest['mouth']; nose = rest['nose']; g = lambda d, r: math.exp(-(d / r) ** 2)
    for i, p in enumerate(P):
        c = C[i].copy(); front = p[0] > J['head'][0] + .04; ey = eyes['L' if p[1] > 0 else 'R']; dy, dz = abs(p[1]) - abs(ey[1]), p[2] - ey[2]
        red = .5 * g(np.linalg.norm(p - nose), .018) + .38 * g(math.hypot(abs(p[1]) - .040, dz + .038), .022) * front + .25 * (abs(p[1]) > .066); c = c * (1 - red * .4) + base * np.array([1.25, .70, .66]) * red * .4 if not dark else c * (1 + .12 * red)
        if front: c *= 1 - .38 * g(math.hypot(dy, (dz + .002) * 1.4), .015)     # sockets
        if front: k = max(0, 1 - (max(0, abs(p[1]) - .019) / .007) ** 2) * max(0, 1 - abs((p[2] - mouth[2] - .001 + .05 * abs(p[1])) / .0088) ** 3); lip = base * np.array([.80, .44, .42] if not dark else [.80, .60, .60]); c = c * (1 - .85 * k) + lip * .85 * k
        if front and who['stubble']: k = who['stubble'] * min(1, max(0, (mouth[2] + .016 - p[2]) / .008)) * (.8 + .5 * nz(p, 160)) * (1 - max(0, 1 - abs((p[2] - mouth[2]) / .009)) * (abs(p[1]) < .024)); c = c * (1 - .55 * k) + hair * .55 * k
        b = max(0, 1 - ((dz - .0205 - .06 * (.004 - abs(dy))) / .0052) ** 2) * max(0, 1 - (dy / .0225) ** 4); c = c * (1 - min(1, b * (.9 + .8 * nz(p, 420)))) + hair * min(1, b * (.9 + .8 * nz(p, 420))) if front and b > 0 else c
        if p[2] > ey[2] + .062 or (p[0] < ey[0] - .075 and p[2] > ey[2] - .035): k = .80; c = c * (1 - k) + hair * k                                     # cropped hair, mostly under the helmet
        if who['paint'] and front: v = nz(p * np.array([1, .8, 2.2]), 24, 3.); k = who['paint'] * min(1, max(0, (v - .02) * 9)) * .85; t = np.array(srgb('3E4A2A') if nz(p, 15, 9.) > 0 else srgb('2B2119')); c = c * (1 - k) + t * k
        C[i] = np.clip(c * (1 + .10 * nz(p, 30)), 0, 1)
    return C
def dress(code):
    """One whole man at rest as a single mesh, with a vertex group for every part of the body."""
    nation, who = code[:2], WHO[code]; V, F, W, J = S.body(); K = KIT[nation]; V0 = V.copy(); hw = np.clip((W[:, ix('head')] - .15) / .5, 0, 1)[:, None]
    D = np.zeros_like(V)
    for n, k in [(f"macrodetails/{who['race']}-male-young", 1.), ('macrodetails/caucasian-male-young', -1.)] + list(who['shape'].items()): i, d = target(n); np.add.at(D, i, d * k)
    ring_ = (W[:, ix('head')] > .2) & (W[:, ix('head')] < .7); V = V0 + hw * (D - D[ring_].mean(0))      # a taller or shorter people's head still sits on this neck
    lens = glass(); black = simple('Black', (.018, .018, .019), .55, noise=.3, nscale=60, bump=.12); boot = simple('Boot_' + nation, srgb(K['boot']), .72, noise=.35, nscale=40, bump=.25); glove = simple('Glove_' + nation, srgb(K['glove']), .9, noise=.4, nscale=70, bump=.4); print_ = cloth('Cloth_' + nation, nation); same = nation in ('ru', 'cn')
    web = molle('Webbing_' + nation, None, cloth('WebbingCamo_' + nation, nation, .75, 0, (.92, .92, .90))) if same else molle('Webbing_' + nation, srgb(K['gear'])); web2 = molle('Webbing2_' + nation, None, cloth('WebbingCamo2_' + nation, nation, .62, 0, (.84, .84, .82))) if same else molle('Webbing2_' + nation, srgb(K['pouch'])); plain = simple('WebbingPlain_' + nation, srgb(K['pouch']), .92, noise=.35, nscale=60, bump=.35); cover = cloth('HelmetCover_' + nation, nation, .60, 0); scarfm = simple('Gaiter_' + nation, srgb(K['scarf']), .96, noise=.35, nscale=80, bump=.6); obs = []
    def part(faces, push, mat, ratio=1., colour=None, weigh=None, sharp=False):
        ids = sorted({i for f in faces for i in f}); at = {v: n for n, v in enumerate(ids)}; me = bpy.data.meshes.new('b'); me.from_pydata([tuple(V[i]) for i in ids], [], [[at[i] for i in f] for f in faces]); me.update(); me.materials.append(mat); me.shade_smooth()
        nr = np.array([v.normal for v in me.vertices]); co = np.array([v.co for v in me.vertices]) + nr * np.array([push(V[i], W[i]) for i in ids])[:, None]; me.vertices.foreach_set('co', co.ravel()); o = bpy.data.objects.new('b', me); bpy.context.collection.objects.link(o)
        if colour is not None: q = me.attributes.new('col', 'FLOAT_COLOR', 'POINT'); c = colour(co, W[ids]); q.data.foreach_set('color', np.c_[c, np.ones(len(c))].astype(np.float32).ravel())
        for s in SEG: o.vertex_groups.new(name=s)
        for n, i in enumerate(ids):
            ww = W[i] if weigh is None else weigh(W[i])
            for c in np.nonzero(ww > .01)[0]: o.vertex_groups[int(c)].add([n], float(ww[c]), 'REPLACE')
        if ratio < 1: m = o.modifiers.new('d', 'DECIMATE'); m.ratio = ratio
        obs.append(o); return o
    legs = [ix(q + s) for q in ('thigh', 'shin') for s in 'LR']; arms = [ix(q + s) for q in ('uarm', 'farm') for s in 'LR']; hands = [ix(q + s) for q in ('hand', 'fing') for s in 'LR']; ank = J['footL'][2]; hi, lo = (lambda f: max(V[i][2] for i in f)), (lambda f: min(V[i][2] for i in f))
    # the draped uniform; the fine cloth is kept to bake its folds from
    d = np.load(os.path.join(HERE, 'uniform.npz')); P, Q = d['rest'].astype(float), d['weights'].astype(float); me = bpy.data.meshes.new('cloth'); me.from_pydata([tuple(p) for p in P], [], [list(map(int, f)) for f in d['faces']]); me.update(); me.materials.append(print_); me.shade_smooth(); fine = bpy.data.objects.new('FineCloth', me); bpy.context.collection.objects.link(fine); low = bpy.data.objects.new('cloth', me.copy()); bpy.context.collection.objects.link(low)
    for s in SEG: low.vertex_groups.new(name=s)
    for i in range(len(P)):
        for c in np.nonzero(Q[i] > .01)[0]: low.vertex_groups[int(c)].add([i], float(Q[i, c]), 'REPLACE')
    m = low.modifiers.new('d', 'DECIMATE'); m.ratio = .16; obs.append(low); fine.hide_render = True
    part([f for f in F['body'] if min(W[i][hands].sum() for i in f) > .30], lambda p, w: .0035 + .0012 * noise.noise(Vector(p) * 90), glove, .40)
    # head
    cen = lambda g: np.mean([V[i] for f in F[g] for i in f], 0); eyes = dict(L=cen('helper-l-eye'), R=cen('helper-r-eye')); shift = V - V0; near = lambda p: shift[np.argmin(np.linalg.norm(V0 - p, axis=1))]
    head = sorted({i for f in F['body'] for i in f if W[i][ix('head')] > .8}); mid = [i for i in head if abs(V[i][1]) < .012 and V[i][2] < eyes['L'][2] + .01 and V[i][2] > eyes['L'][2] - .09]; tip = V[max(mid, key=lambda i: V[i][0])]; below = sorted([i for i in mid if V[i][2] < tip[2] - .018 and V[i][0] > tip[0] - .045], key=lambda i: V[i][2]); prof = [V[i] for i in below]
    teeth = cen('helper-upper-teeth') * .5 + cen('helper-lower-teeth') * .5; rest = dict(nose=tip, mouth=np.array([tip[0] - .015, 0, teeth[2]])); neck = J['head'][2] - .05
    part([f for f in F['body'] if min(W[i][ix('head')] for i in f) > .25 and lo(f) > neck], lambda p, w: 0., flesh('Skin', .52, .30), .55, lambda P_, w: face(P_, w, J, who, eyes, rest))
    for s in 'LR':
        pts = np.array([V[i] for f in F[f"helper-{s.lower()}-eye"] for i in f]); c = pts.mean(0); r = np.linalg.norm(pts - c, axis=1).max() * .985; n, m = 28, 22; v = [c + r * np.array([math.cos(math.pi * j / m), math.sin(math.pi * j / m) * math.cos(2 * math.pi * i / n), math.sin(math.pi * j / m) * math.sin(2 * math.pi * i / n)]) for j in range(m // 2 + 1) for i in range(n)]
        me = bpy.data.meshes.new('eye'); me.from_pydata([tuple(p) for p in v], [], [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m // 2) for i in range(n)]); me.materials.append(flesh('Eye', .12, 0.)); me.shade_smooth(); q = me.attributes.new('col', 'FLOAT_COLOR', 'POINT'); iris = srgb('5A4632' if who['race'] != 'caucasian' else '5C7486')
        q.data.foreach_set('color', np.array([(*((.004,) * 3 if j < 2 else iris if j < 4 else (.45, .42, .39)), 1.) for j in range(m // 2 + 1) for i in range(n)], np.float32).ravel()); o = bpy.data.objects.new('eye', me); bpy.context.collection.objects.link(o); [o.vertex_groups.new(name=z) for z in SEG]; o.vertex_groups['head'].add(list(range(len(v))), 1., 'REPLACE'); obs.append(o)
        part([f for q in ('eyelashes-1', 'eyelashes-2') for f in F.get(f'helper-{s.lower()}-{q}', [])], lambda p, w: 0., black, 1., None, lambda w: np.eye(len(SEG))[ix('head')])
    collar = lambda f: neck - .055 < lo(f) and hi(f) < neck + .045 and max(W[i][arms].sum() for i in f) < .3 and max(W[i][ix('head')] for i in f) < .75
    part([f for f in F['body'] if collar(f)], lambda p, w: .013 + .004 * math.sin(p[1] * 60), print_, .8)        # the uniform's collar
    if who.get('scarf'):
        up = eyes['L'][2] - .020 if who['scarf'] == 'mask' else neck + .060
        part([f for f in F['body'] if min(W[i][ix('head')] for i in f) > .10 and hi(f) < up and lo(f) > neck - .05], lambda p, w: (.004 if who['scarf'] == 'mask' and p[2] > neck + .06 else .020) + (.007 if p[2] < neck + .09 else .0015) * abs(math.sin(p[2] * 130 + 3 * noise.noise(Vector(p) * 14))), scarfm, .55)
        if who['scarf'] == 'mask': part([f for f in F['body'] if min(W[i][ix('head')] for i in f) > .6 and lo(f) > eyes['L'][2] + .030], lambda p, w: .004, scarfm, .45)
    k = Kit('Soldier'); seg = lambda s: setattr(k, 'part', s); body_ids = sorted({i for f in F['body'] for i in f})
    # boots
    for s in 'LR':
        sd = 1 if s == 'L' else -1; tall = .275 if nation == 'ru' else .235
        for name, a, b_, m, sg in (('foot', .012, .125, boot, 'foot'), ('shaft', .085, tall, boot, 'shin')):
            P = [V[i] for i in body_ids if a < V[i][2] < b_ and V[i][1] * sd > 0]; c = np.mean(P, 0); bm = bmesh.new(); [bm.verts.new(c + (p - c) * np.array([1.07, 1.12, 1.02])) for p in P[::2]]; bmesh.ops.convex_hull(bm, input=bm.verts); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); seg(sg + s); o = k._add(me, m, (0, 0, 0), (0, 0, 0), .006); q = o.modifiers.new('sm', 'SUBSURF'); q.levels = q.render_levels = 1
        P = np.array([V[i] for i in body_ids if -1 < V[i][2] < .07 and V[i][1] * sd > 0]); x0, x1 = P[:, 0].min() - .010, P[:, 0].max() + .012; seg('foot' + s); L_ = x1 - x0; row = []
        for t in (.0, .05, .15, .30, .45, .60, .72, .84, .93, .985):
            x = x0 + L_ * t; q = P[np.abs(P[:, 0] - x) < L_ * .07]; q = q if len(q) else P[np.abs(P[:, 0] - x) < L_ * .14]; e = .35 if t in (.0, .985) else .75 if t in (.05, .93) else 1; row.append((x, (q[:, 1].max() + q[:, 1].min()) / 2, ((q[:, 1].max() - q[:, 1].min()) / 2 + .010) * e))
        k.slab([(x, a + b) for x, a, b in row] + [(x, a - b) for x, a, b in row[::-1]], -.004, .024, black, bevel=.004); k.slab([(x, a + b * .96) for x, a, b in row[:4]] + [(x, a - b * .96) for x, a, b in row[:4][::-1]], -.016, .0, black, bevel=.003); [k.box((.012, b * 1.9, .012), (x, a, -.008), black, bevel=.002) for x, a, b in row[4:9]]
        for j in range(7):
            t = j / 6; q = [V[i] for i in body_ids if V[i][1] * sd > 0 and abs(V[i][2] - (.082 + .125 * t)) < .012]
            if q: f_ = max(v[0] for v in q); m_ = np.mean([v[1] for v in q if v[0] > f_ - .02]); seg(('foot' if t < .35 else 'shin') + s); z_ = .082 + .125 * t; [k.rod((f_ + .004, m_ - g * .024, z_ - .004), (f_ + .010, m_ + g * .024, z_ + .010), .0030, plain, n=6) for g in (-1, 1)]
        if who['pads']: x, y, z = J['shin' + s]; seg('shin' + s); cap(k, (x + .006, y, z - .012), .092, .088, 56, black if nation == 'ru' else simple('Pad_' + nation, srgb(K['gear']), .8, noise=.35, nscale=40, bump=.35)); [k.slab([(x - .004 + .096 * math.cos(a * math.pi / 9), y + .092 * math.sin(a * math.pi / 9)) for a in range(18)], z + h - .010, z + h + .010, plain, bevel=.002) for h in (-.060, .045)]
    # armoured vest, cut to the body so it wraps the chest instead of sitting on it like a box
    cx, _, cz = J['chest']; cz += .16; sh = J['uarmL'][2]; bot, top = cz - (.215 if nation == 'ru' else .185), sh + .035; vest = part([f for f in F['helper-tights'] if lo(f) > bot and hi(f) < top and max(W[i][arms].sum() for i in f) < (.34 if nation == 'ru' else .22)], lambda p, w: .034 + .005 * noise.noise(Vector(p) * 7), web, 1., None, lambda w: np.eye(len(SEG))[ix('chest')]); q = vest.modifiers.new('s', 'SOLIDIFY'); q.thickness = .016; q.offset = -.6; q = vest.modifiers.new('u', 'SUBSURF'); q.levels = q.render_levels = 1
    shell = BVHTree.FromPolygons([tuple(p.co) for p in vest.data.vertices], [tuple(p.vertices) for p in vest.data.polygons]); axis = Vector((cx + .01, 0, 0))
    def on(deg, z, out=0.):      # a place on the vest: round from the front, at height z
        a = R(deg); d_ = Vector((math.cos(a), math.sin(a), 0)); h = shell.ray_cast(axis + Vector((0, 0, z)) + d_ * .6, -d_, .6); p = h[0] if h[0] else axis + Vector((0, 0, z)) + d_ * .17; return p + d_ * out, deg
    def pouch(deg, z, size, mat, lift=0., lid=True, seg_='chest', lean=0.):
        """A filled fabric pouch with a flap, sitting on the vest."""
        seg(seg_); p, a = on(deg, z, size[0] * .42 + lift); k.box(size, tuple(p), mat, rot=(0, lean, a), bevel=min(size) * .30, seg=3)
        if lid: q = p + Vector((math.cos(R(a)), math.sin(R(a)), 0)) * .004 + Vector((0, 0, size[2] * .36)); k.box((size[0] * 1.10, size[1] * 1.04, size[2] * .36), tuple(q), mat, rot=(0, lean, a), bevel=min(size) * .24, seg=3)
    seg('chest'); p, _ = on(0, cz + .02); k.box((.030, .235, .275), (p.x + .006, 0, cz + .01), web, rot=(0, -6, 0), bevel=.030, seg=4, taper=(1, .84)); p, _ = on(180, cz + .02); k.box((.030, .250, .300), (p.x - .006, 0, cz + .02), web, rot=(0, 5, 0), bevel=.030, seg=4, taper=(1, .84)); [k.box((.115, .052, .026), (cx + .015, y, sh + .040), web, rot=(0, 0, 0), bevel=.012, seg=3) for y in (-.098, .098)]
    if nation == 'us': [pouch(a, cz - .075, (.036, .078, .135), web2, .014) for a in (-31, 0, 31)]; pouch(16, cz + .075, (.026, .125, .060), web2, .014, False); pouch(-62, cz - .10, (.060, .095, .120), web2); pouch(70, cz - .095, (.052, .070, .150), plain, 0, False); pouch(108, cz - .10, (.070, .090, .150), web2)
    elif nation == 'uk': [pouch(a, cz - .080, (.048, .060, .150), web2, .012) for a in (-40, -14, 14, 40)]; pouch(0, cz + .075, (.036, .150, .075), web2, .012); [pouch(a, cz - .115, (.090, .085, .145), web2) for a in (-78, 78)]; pouch(-52, cz + .070, (.040, .055, .120), black, 0, False)
    elif nation == 'ru': [pouch(a, cz - .090, (.058, .066, .190), web2, .012, True, 'chest', -4) for a in (-44, -15, 15, 44)]; pouch(0, cz - .245, (.028, .230, .150), web, -.004, False, 'pelvis'); [pouch(a, cz - .12, (.085, .100, .130), web2) for a in (-84, 84)]; pouch(34, cz + .085, (.040, .058, .110), black, 0, False); [k.box((.012, .036, .30), tuple(on(a, cz + .05, .016)[0]), simple('Strap_' + nation, srgb(K['sling']), .9, noise=.3, nscale=60, bump=.3), rot=(0, -5, a), bevel=.003) for a in (-24, 24)]
    else: [pouch(a, cz - .080, (.044, .082, .155), web2, .012) for a in (-33, 0, 33)]; pouch(0, cz - .230, (.034, .200, .110), web, 0, False, 'pelvis'); pouch(-30, cz + .080, (.038, .056, .100), web2); [pouch(a, cz - .11, (.070, .085, .120), web2) for a in (-80, 80)]
    seg('chest'); r, a = on(52, cz + .055, .022); k.box((.042, .060, .125), tuple(r), black, rot=(0, 0, a), bevel=.010); k.rod(tuple(r + Vector((0, .01, .06))), tuple(r + Vector((-.06, .035, .40 if nation != 'uk' else .60))), .0042, black, n=6, r2=.0022); k.rod(tuple(r + Vector((0, -.01, .06))), tuple(on(20, cz + .150, .02)[0]), .0035, black, n=6)
    for y in (-1, 1):   # drag strap, hydration tube
        k.rod((cx - .02, y * .10, sh + .055), tuple(on(180 - y * 22, cz + .12, .012)[0]), .010, plain, n=8)
    if who['pack']:
        z_ = who['pack']; w_, d_, h_ = .30 * (.75 + .25 * z_), .17 * z_ + .02, .42 * (.62 + .38 * z_); bx = on(180, cz)[0].x - d_ / 2 - .012; k.box((d_, w_, h_), (bx, 0, cz + .03), web, rot=(0, 4, 0), bevel=min(d_, .13) * .42, seg=4); k.box((d_ * .45, w_ * .74, h_ * .48), (bx - d_ * .55, 0, cz - .05), web2, rot=(0, 5, 0), bevel=.030, seg=3); k.box((d_ * 1.02, w_ * .92, h_ * .18), (bx, 0, cz + .03 + h_ * .45), web2, rot=(0, 5, 0), bevel=.030, seg=3); [k.box((d_ + .016, .018, h_ * .9), (bx, y * w_ * .30, cz + .04), plain, rot=(0, 4, 0), bevel=.004) for y in (-1, 1)]
        if nation in ('uk', 'us') and z_ > .7: [k.box((d_ * .62, .085, h_ * .66), (bx + .01, y * (w_ / 2 + .032), cz - .02), web2, rot=(0, 4, 0), bevel=.032, seg=3) for y in (-1, 1)]
        if nation in ('ru', 'cn'): k.rod((bx, -w_ * .60, cz + .03 - h_ * .56), (bx, w_ * .60, cz + .03 - h_ * .56), .058, simple('Roll_' + nation, srgb('5C5A40' if nation == 'ru' else '76806A'), .95, noise=.35, nscale=30, bump=.5), n=20, bevel=.016)   # sleeping mat
    # belt kit: pouches, bottle, dump pouch, holster
    seg('pelvis'); px, _, pz = J['pelvis']; pz += .100; tree = BVHTree.FromPolygons([tuple(q) for q in d['rest'].astype(float)], [tuple(map(int, f)) for f in d['faces']]); ax = Vector((px, 0, 0))
    def waist(deg, z, out): a = R(deg); u = Vector((math.cos(a), math.sin(a), 0)); h = tree.ray_cast(ax + Vector((0, 0, z)), u, .24); return (h[0] if h[0] else ax + Vector((0, 0, z)) + u * .17) + u * out
    ring = [waist(i * 15, pz, .006) for i in range(24)]; k.slab([(q.x, q.y) for q in ring], pz - .026, pz + .026, plain, bevel=.006)
    for deg, size in dict(us=((-75, (.050, .085, .120)), (120, (.075, .120, .150)), (62, (.045, .070, .110)), (165, (.050, .130, .100))), uk=((-70, (.080, .100, .150)), (70, (.080, .100, .150)), (125, (.085, .110, .140)), (-125, (.085, .110, .140)), (180, (.070, .150, .110))), ru=((95, (.085, .095, .190)), (-100, (.060, .090, .130)), (150, (.065, .110, .120))), cn=((-85, (.060, .090, .130)), (88, (.075, .085, .170)), (180, (.060, .160, .110))))[nation]: k.box(size, tuple(waist(deg, pz - size[2] * .36, size[0] * .45) - Vector((0, 0, size[2] * .36))), web2, rot=(0, 0, deg), bevel=min(size) * .32, seg=3)
    if nation in ('us', 'ru'): x, y, z = J['thighR']; seg('thighR'); k.box((.120, .030, .16), (x + .005, y - .118, z - .19), black, bevel=.010); k.box((.045, .030, .085), (x - .005, y - .136, z - .10), black, bevel=.009); [k.slab([(x + .005 + .112 * math.cos(a * math.pi / 9), y + .108 * math.sin(a * math.pi / 9)) for a in range(18)], z - h - .012, z - h + .012, plain, bevel=.002) for h in (.16, .24)]
    # flag on the upper arm
    s = 'R' if nation == 'us' else 'L'; sd = -1 if s == 'R' else 1; a, b_ = Vector(J['uarm' + s]), Vector(J['farm' + s]); u = (b_ - a).normalized(); side = (Vector((0, sd, 0)) - u * u.y * sd); side = (Vector((0, sd, .55)) - u * u.dot(Vector((0, sd, .55)))).normalized(); fw = u.cross(side).normalized() * (1 if u.cross(side).x > 0 else -1); c = a + u * .115; h = tree.ray_cast(c + side * .3, -side, .3); c = (h[0] if h[0] else c + side * .07) + side * .0045
    v = [tuple(c + fw * x - u * z - side * (.55 * x * x / .06)) for z in (-.026, .026) for x in np.linspace(-.041, .041, 7)]; me = bpy.data.meshes.new('flag'); me.from_pydata(v, [], [(i, i + 1, i + 8, i + 7) for i in range(6)]); me.materials.append(flag(nation)); uv = me.uv_layers.new(name='flag'); lead = -1 if nation == 'us' else -1
    for l in me.loops: n_ = l.vertex_index; t = (n_ % 7) / 6; uv.data[l.index].uv = (1 - t, float(n_ // 7))
    me.update(); o = bpy.data.objects.new('flag', me); bpy.context.collection.objects.link(o); [o.vertex_groups.new(name=z) for z in SEG]; o.vertex_groups['uarm' + s].add(list(range(14)), 1., 'REPLACE'); q = o.modifiers.new('s', 'SOLIDIFY'); q.thickness = .004; q.offset = 0; obs.append(o)
    # helmets
    seg('head'); hd = np.array([V[i] for i in head if V[i][2] > J['head'][2] + .10]); lo_, hi_ = hd.min(0), hd.max(0); hc = Vector(((lo_[0] + hi_[0]) / 2 - .012, 0, hi_[2] - .095)); rx, ry = (hi_[0] - lo_[0]) / 2 * .98 + .014, (hi_[1] - lo_[1]) / 2 + .022; v, f = [], []; n, m = 40, 12
    def rim(c, a):   # how far down the edge comes, from brow (c 1) round to the nape (c -1)
        if nation == 'us': return -.010 if c > .60 else -.010 - .034 * S_(c, .60, .30) if c > -.25 else -.044 - .016 * S_(-c, .25, .7)
        if nation == 'uk': return -.012 if c > .60 else -.012 - .016 * S_(c, .60, .35) if c > -.30 else -.028 - .036 * S_(-c, .30, .65)
        if nation == 'ru': return -.016 if c > .62 else -.016 - .056 * S_(c, .62, .30)
        return -.008 if c > .66 else -.008 - .058 * S_(c, .66, .28)
    S_ = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, abs(x - a) / abs(b - a)) if (b - a) * (x - a) > 0 else 0))
    for j in range(m + 1):
        t = j / m * math.pi / 2
        for i in range(n):
            a = 2 * math.pi * i / n; c = math.cos(a); e = rim(c, a); bulge = 1 + (.050 if nation in ('ru', 'cn') else .028) * max(0, 1 - abs(c) / .45) * (1 - j / m) ** 2 + (.05 * max(0, c - .5) * (j < 2) if nation == 'cn' else .02 * max(0, c - .5) * (j < 2)); z = e + (.118 - e) * math.sin(t); q = math.cos(t) ** .82; v.append((hc.x + rx * 1.06 * q * c * bulge, ry * 1.04 * q * math.sin(a) * bulge, hc.z + z + .0022 * noise.noise(Vector((c * 4, math.sin(a) * 4, j * .7)))))
    for j in range(m): f += [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for i in range(n)]
    o = k.mesh(v, f, cover, bevel=0); q = o.modifiers.new('s', 'SOLIDIFY'); q.thickness = .011; q.offset = 1; o.modifiers.move(len(o.modifiers) - 1, 0); X_ = lambda y, z: hc.x + rx * 1.06 * math.sqrt(max(.05, 1 - (y / (ry * 1.04)) ** 2 - (z / .125) ** 2)); Y_ = lambda x, z: ry * 1.04 * math.sqrt(max(.05, 1 - ((x - hc.x) / (rx * 1.06)) ** 2 - (z / .125) ** 2)) + .012
    if nation in ('us', 'uk'):   # side rails and the bracket for night vision
        for y in (-1, 1): [k.box((.030, .010, .020), (hc.x + x, y * (Y_(hc.x + x, .028) + .002), hc.z + .024 - abs(x) * .10), black, rot=(0, 0, -y * x * 420), bevel=.003) for x in (-.045, -.012, .021, .052)]
        k.box((.014, .040, .046), (X_(0, .045) + .012, 0, hc.z + .044), black, rot=(0, -16, 0), bevel=.005)
    if nation in ('ru', 'cn'): [k.box((.055, .008, .014), (hc.x + .010, y * (Y_(hc.x + .01, .005) + .006), hc.z + .004), plain, bevel=.003) for y in (-1, 1)]
    if who.get('nvg'): x = X_(0, .05) + .030; k.box((.050, .020, .014), (x, 0, hc.z + .070), black, rot=(0, -34, 0), bevel=.003); [k.rod((x + .012, y, hc.z + .078), (x + .080, y, hc.z + .118), .0185, black, r2=.0165, n=18, bevel=.003) for y in (-.024, .024)]; [k.rod((x + .078, y, hc.z + .1168), (x + .084, y, hc.z + .1203), .0140, lens, n=16) for y in (-.024, .024)]; k.box((.034, .070, .040), (hc.x - rx * 1.06 - .014, 0, hc.z + .025), plain, rot=(0, 10, 0), bevel=.012, seg=3)
    if nation == 'us': [k.box((.030, .034, .003), (hc.x + .02 + x, y * Y_(hc.x + .02 + x, .080) * .80, hc.z + .098), plain, rot=(-38 * y, 0, 0), bevel=0) for x in (-.04,) for y in (-1, 1)]
    if nation == 'uk':           # strips of cloth tied into the cover, and the elastic band
        rnd = np.random.default_rng(4); sc_ = [cloth('Scrim%d' % i, nation, .30, 0, t) for i, t in enumerate(((.8, .8, .75), (1.1, 1.05, .9)))]
        for i in range(46): a, t = rnd.uniform(0, 2 * math.pi), rnd.uniform(.12, 1.25); q = math.cos(t) ** .82; z = -.02 + .138 * math.sin(t); k.box((rnd.uniform(.004, .008), rnd.uniform(.012, .022), rnd.uniform(.030, .052)), (hc.x + (rx * 1.06 + .013) * q * math.cos(a), (ry * 1.04 + .013) * q * math.sin(a), hc.z + z), sc_[i % 2], rot=(rnd.uniform(-25, 25), -math.degrees(t) * .9 + rnd.uniform(-22, 22), math.degrees(a)), bevel=.002)
    if who.get('goggles'): x = X_(0, .05); k.box((.034, .160, .064), (x + .006, 0, hc.z + .050), black, rot=(0, -26, 0), bevel=.024, seg=4); k.box((.012, .134, .044), (x + .026, 0, hc.z + .059), lens, rot=(0, -26, 0), bevel=.016, seg=3); [k.box((.030, .005, .022), (hc.x + x_, y * (Y_(hc.x + x_, .035) + .002), hc.z + .034), black, rot=(0, 0, -y * x_ * 430), bevel=.001) for x_ in np.linspace(-.075, .062, 7) for y in (-1, 1)]
    if who['glasses']: ez = eyes['L'][2]; cap(k, (tip[0] - .098, 0, ez - .002), .083, .022, 54, lens, 0); k.box((.006, .128, .004), (tip[0] - .016, 0, ez + .020), black, bevel=.001); [k.rod((tip[0] - .048, y * .069, ez + .012), (tip[0] - .135, y * .078, ez + .006), .0026, black, n=6) for y in (-1, 1)]
    if nation in ('us', 'uk') or code == 'ru1': [k.cyl(.034, .024, (hc.x + .004, y * (ry - .002), hc.z - .058), black, rot=(90, 0, 0), n=24, bevel=.008) for y in (-1, 1)]; k.rod((hc.x + .03, ry * .98, hc.z - .070), (tip[0] - .012, .030, teeth[2]), .0024, black, n=6); k.sphere(.0055, (tip[0] - .010, .028, teeth[2]), black, scale=(1, 1.4, 1))
    jaw = Vector((tip[0] - .040, 0, teeth[2] - .050)); cp = [i for i in head if V[i][2] < teeth[2] - .030]; under = min((V[i][2] for i in cp if V[i][0] > tip[0] - .06 and abs(V[i][1]) < .02), default=jaw.z)
    for y in (-1, 1):   # chin strap following the cheek
        ear, chin = Vector((hc.x + .012, y * (ry - .006), hc.z - .045)), Vector((tip[0] - .030, y * .016, under - .002)); mid_ = [i for i in head if V[i][1] * y > .03 and abs(V[i][2] - teeth[2]) < .012]; out = max((abs(V[i][1]) for i in mid_ if V[i][0] > tip[0] - .085), default=.060); md = Vector((tip[0] - .072, y * (out + .004), teeth[2] - .012)); prev = ear
        for t in np.linspace(.1, 1, 10): p = ear * (1 - t) ** 2 + md * 2 * t * (1 - t) * 1. + chin * t * t; k.rod(tuple(prev), tuple(p), .0042, plain, n=6); prev = p
    seg('head'); k.box((.030, .040, .012), (tip[0] - .034, 0, under - .004), plain, bevel=.004)
    for ob in k.obs:   # filled cloth sags and creases, it is never a perfect block
        if ob.data.materials and ob.data.materials[0].name.startswith('Webbing') and len(ob.data.polygons) < 400: m = ob.modifiers.new('f', 'SUBSURF'); m.subdivision_type = 'SIMPLE'; m.levels = m.render_levels = 1; tx = bpy.data.textures.get('soft') or bpy.data.textures.new('soft', 'CLOUDS'); tx.noise_scale = .06; tx.noise_depth = 2; m = ob.modifiers.new('w', 'DISPLACE'); m.texture = tx; m.texture_coords = 'GLOBAL'; m.strength = .016; m.mid_level = .52; ob.data.shade_smooth()
    gear = k.join(); lay = gear.data.attributes['part'].data; names = list(kit.PARTS); [gear.vertex_groups.new(name=s) for s in SEG]
    for p in gear.data.polygons: gear.vertex_groups[names[lay[p.index].value]].add(list(p.vertices), 1., 'REPLACE')
    dg = bpy.context.evaluated_depsgraph_get(); keep = []
    for ob in obs: me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); q = bpy.data.objects.new('p', me); bpy.context.collection.objects.link(q); [q.vertex_groups.new(name=s) for s in SEG]; keep.append(q); bpy.data.objects.remove(ob)
    bpy.context.view_layer.update(); [q.select_set(False) for q in bpy.context.view_layer.objects]; [q.select_set(True) for q in keep + [gear]]; bpy.context.view_layer.objects.active = gear; bpy.ops.object.join(); gear.name = 'Soldier'; return gear, J
def arm(nation, at):
    """His rifle, or his army's anti-tank weapon, alone, with its origin at the pistol grip."""
    k = Kit('Arm'); K = KIT[nation]; black = simple('Black', (.018, .018, .019), .55, noise=.3, nscale=60, bump=.12); lens = glass(); web2 = simple('Sling_' + nation, srgb(K['sling']), .92, noise=.3, nscale=60, bump=.3); o = Vector((0, 0, 0)); B = lambda size, a, mat, **q: k.box(size, tuple(o + Vector(a)), mat, **q); D = lambda a, b, r, mat, **q: k.rod(tuple(o + Vector(a)), tuple(o + Vector(b)), r, mat, **q); dot = lambda x, z: (D((x - .045, 0, z), (x + .045, 0, z), .021, black, n=16), D((x + .044, 0, z), (x + .047, 0, z), .017, lens, n=16)); mag = None
    if not at: S.guns(k, nation, o, black, None, web2, lens, mag); return k.join()
    gr = simple('Tube_' + nation, dict(us=(.085, .095, .052), uk=(.080, .092, .050), ru=(.060, .078, .038), cn=(.075, .092, .050))[nation], .7, noise=.2, nscale=30, bump=.2); B((.035, .034, .11), (-.02, 0, -.040), black, rot=(0, 14, 0), bevel=.010); y = -.085
    if nation == 'us':   D((-.72, y, .115), (.46, y, .115), .070, gr, n=28); [D((a, y, .115), (b, y, .115), .092, black, n=28) for a, b in ((-.78, -.68), (.42, .52))]; D((.518, y, .115), (.522, y, .115), .075, lens, n=24); B((.26, .19, .20), (.10, .055, .110), gr, bevel=.02); D((.22, .055, .125), (.262, .055, .125), .062, black, n=24); D((.258, .055, .125), (.264, .055, .125), .052, lens, n=24); B((.09, .06, .07), (-.06, .055, .120), black, bevel=.015); B((.05, .05, .10), (.255, .01, .010), black, bevel=.01)
    elif nation == 'uk': B((.86, .150, .150), (-.13, y, .115), gr, bevel=.030); [D((a, y, .115), (b, y, .115), .108, black, n=24) for a, b in ((-.62, -.54), (.29, .37))]; D((.368, y, .115), (.373, y, .115), .085, gr, n=24); B((.20, .06, .09), (.02, .030, .165), black, bevel=.012); D((.10, .030, .175), (.145, .030, .175), .024, black, n=16); D((.144, .030, .175), (.147, .030, .175), .020, lens, n=16); B((.30, .035, .04), (.05, y, .020), black, bevel=.01); B((.04, .04, .10), (.255, .01, .000), black, bevel=.01)
    elif nation == 'ru':   # stands on its own tripod, so the gunner only aims it
        D((-.52, -.02, .20), (.70, -.02, .20), .084, gr, n=28); [D((a, -.02, .20), (b, -.02, .20), .096, black, n=28) for a, b in ((-.54, -.48), (.16, .20), (.66, .72))]; D((.718, -.02, .20), (.722, -.02, .20), .078, gr, n=24); B((.34, .16, .14), (.12, -.02, .035), gr, bevel=.02); B((.30, .13, .19), (.10, .155, .060), gr, bevel=.02); D((.24, .155, .075), (.275, .155, .075), .048, black, n=20); D((.273, .155, .075), (.277, .155, .075), .040, lens, n=20); D((.12, -.02, -.02), (.12, -.02, -.20), .035, black, n=16)
        for a in (0, 130, 230): c, d = math.cos(R(a)), math.sin(R(a)); D((.12, -.02, -.16), (.12 + c * .62, -.02 + d * .62, -.60), .020, black, r2=.016, n=10); D((.12 + c * .62, -.02 + d * .62, -.605), (.12 + c * .62, -.02 + d * .62, -.625), .045, black, n=14)
    else:                D((-.74, y, .120), (.46, y, .120), .074, gr, n=28); [D((a, y, .120), (b, y, .120), .100, black, n=28) for a, b in ((-.80, -.71), (.43, .51))]; D((.508, y, .120), (.512, y, .120), .080, gr, n=24); B((.22, .15, .17), (.12, .045, .125), black, bevel=.02); D((.22, .045, .14), (.252, .045, .14), .050, gr, n=22); D((.25, .045, .14), (.254, .045, .14), .042, lens, n=22); B((.08, .05, .06), (-.02, .045, .13), black, bevel=.012); B((.05, .05, .10), (.255, .01, .010), black, bevel=.01)
    return k.join()
def weights(o):
    order = [g.name for g in o.vertex_groups]; W = np.zeros((len(o.data.vertices), len(SEG)))
    for i, v in enumerate(o.data.vertices):
        for g in v.groups: W[i, ix(order[g.group])] += g.weight
    return W / np.maximum(W.sum(1, keepdims=True), 1e-9)
def moved(co, W, J, B):
    """The body as the game's movement code (FLMen.cpp) places it. B: 19 parts of 7 numbers in Unreal's axes."""
    from motion import mat
    B = np.array(B, float).reshape(-1, 7); q = B[:, :4] * [-1, 1, -1, 1]; p = B[:, 4:] * [.01, -.01, .01]; M = mat(q); out = np.zeros_like(co)
    for i, s in enumerate(SEG[:-1]): out += W[:, i:i + 1] * ((co - J[s]) @ M[i].T + p[i])
    return out, M[-1], p[-1]
def studio(out, size, eye, look, lens=50, samples=24):
    f = Kit('floor'); f.box((60, 60, .1), (0, 0, -.05), simple('Floor', (.16, .14, .10), .95, noise=.3, nscale=3), bevel=0); sc = bpy.context.scene; w = bpy.data.worlds.new('w'); sc.world = w; w.node_tree.nodes['Background'].inputs[0].default_value = (.50, .60, .75, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .8
    l = bpy.data.lights.new('s', 'SUN'); l.energy = 5; l.angle = .02; l.color = (1, .90, .76); s = bpy.data.objects.new('s', l); sc.collection.objects.link(s); s.rotation_euler = Vector((-6, 4, -6)).to_track_quat('-Z', 'Y').to_euler(); cd = bpy.data.cameras.new('c'); cd.lens = lens; cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam; cam.location = eye; cam.rotation_euler = (Vector(look) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    r = sc.render; r.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = True; r.resolution_x, r.resolution_y = size; r.threads_mode = 'FIXED'; r.threads = 4; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; r.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)
def lighter(o, most):
    """The same shape with fewer faces: the finest details are in the pictures."""
    o.data.calc_loop_triangles(); n = len(o.data.loop_triangles)
    if n > most:
        import export as X
        X.select(o); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = most / n; m.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier='d')
    print('INFO triangles', n, 'to', min(n, most))
def skeleton(o, J, name):
    """Saves the man with his bones for Unreal, in centimetres. Every bone keeps the body's own directions, so the game can turn each part from its rest."""
    import export as X; from motion import PAR
    sc = bpy.context.scene; sc.unit_settings.scale_length = .01; o.data.transform(Matrix.Scale(100, 4)); a = bpy.data.armatures.new('Armature'); r = bpy.data.objects.new('Armature', a); sc.collection.objects.link(r); X.select(r); bpy.ops.object.mode_set(mode='EDIT')
    for s in SEG: b = a.edit_bones.new(s); b.head = Vector(J[s]) * 100; b.tail = b.head + Vector((0, 8, 0)); b.roll = 0; b.parent = a.edit_bones.get(PAR.get(s, 'chest' if s == 'rifle' else ''))
    bpy.ops.object.mode_set(mode='OBJECT'); mat = bpy.data.materials.new('M_' + name); o.data.materials.clear(); o.data.materials.append(mat); o.data.polygons.foreach_set('material_index', [0] * len(o.data.polygons)); [o.data.uv_layers.remove(l) for l in list(o.data.uv_layers) if l.name == 'flag']; o.name = o.data.name = name; o.parent = r; m = o.modifiers.new('Armature', 'ARMATURE'); m.object = r
    X.select(o); r.select_set(True); bpy.context.view_layer.objects.active = r; bpy.ops.export_scene.fbx(filepath=os.path.join(X.OUT, 'Meshes', name + '.fbx'), use_selection=True, object_types={'MESH', 'ARMATURE'}, mesh_smooth_type='FACE', add_leaf_bones=False, bake_anim=False, apply_unit_scale=True, primary_bone_axis='Y', secondary_bone_axis='X'); print('INFO saved', name)
def make(code):
    import export as X; o, J = dress(code); lighter(o, 42000); uv = o.data.uv_layers.new(name='UVMap'); o.data.uv_layers.active = uv; uv.active_render = True; X.unwrap(o); S.finish(o, 'Troop_' + code, 2048)
    d = os.path.join(os.environ.get('KEEP', X.OUT), f'troop_{code}.npz'); W = weights(o); T = np.array([p.vertices for p in o.data.polygons], np.int32); u = np.empty(len(o.data.loops) * 2); o.data.uv_layers['UVMap'].data.foreach_get('uv', u); np.savez_compressed(d, co=np.array([v.co for v in o.data.vertices], np.float32), w=W.astype(np.float16), f=T, uv=u.astype(np.float32), joints=np.array([J[s] for s in SEG]))   # for film_battle.py's previews
    skeleton(o, J, 'SK_Troop_' + code)
def weapon(nation):
    import export as X
    for at in (False, True): kit.reset(); o = arm(nation, at); lighter(o, 16000); n = ('Launcher_' if at else 'Rifle_') + nation; X.unwrap(o); X.bake(o, n, 1024, samples=4); X.fbx(o, 'SM_' + n)
if __name__ == '__main__':
    kit.reset(); what = sys.argv[2]
    if what == 'make': make(sys.argv[3])
    if what == 'arm': weapon(sys.argv[3])
    if what == 'look':
        drill = json.load(open(sys.argv[4])); X = 0
        for n, a in enumerate(sys.argv[5:]):
            code, do = a.split(':'); do, t = do.split('@'); o, J = dress(code); B = [m for m in drill if m[0] == do.split('/')[0] and m[2] == int((do.split('/') + ['0'])[1])][int(t)][3]; co = np.array([v.co for v in o.data.vertices]); c2, Mg, pg = moved(co, weights(o), J, B); o.data.vertices.foreach_set('co', c2.ravel()); o.data.update(); print('INFO', code, len(o.data.polygons), 'faces')
            g = arm(code[:2], False); turn_ = Matrix.Rotation(R(float(os.environ.get('TURN', 35))), 4, 'Z'); y = (n - (len(sys.argv) - 6) / 2) * float(os.environ.get('GAP', 1.1)); place = Matrix.Translation((0, -y, 0)) @ turn_; g.matrix_world = place @ Matrix.Translation(pg) @ Matrix(Mg.tolist()).to_4x4(); o.matrix_world = place; f_ = bpy.data.objects.get('FineCloth'); f_ and bpy.data.objects.remove(f_)
        z, back, lens = [float(q) for q in os.environ.get('CAM', '1.0,6.5,50').split(',')]; studio(sys.argv[3], tuple(int(q) for q in os.environ.get('SIZE', '1400,760').split(',')), (back, 0, z + .25), (0, 0, z), lens)
