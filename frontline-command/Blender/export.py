"""Turns the Blender models into game files for Unreal: one FBX per model plus baked textures.
python export.py <asset ...>   assets: see JOBS at the bottom. Output: Unreal/Import and Unreal/Content/Data.
Textures: _BC base colour, _N normal (DirectX), _M masks (R emissive, G roughness, B metallic)."""
import sys, os, struct, numpy as np; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import kit; from kit import *; import battlefield as T, vehicles as V; from abrams import abrams; from t90 import t90; from carriers import IFV, GUN; from jets import AIR; from armour import ARMOUR, GUN2; from launchers import LAUNCH, cargo; from helicopters import HELI
OUT = os.path.join(HERE, '..', 'Unreal', 'Import'); DATA = os.path.join(HERE, '..', 'Unreal', 'Content', 'Data')
def select(o):
    bpy.context.view_layer.update(); [q.select_set(False) for q in bpy.context.view_layer.objects if q]
    o.select_set(True); bpy.context.view_layer.objects.active = o
def unwrap(o):
    select(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=R(60), island_margin=.0015, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
def planar(o, x0, x1, y0, y1):
    me = o.data; uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', [c for l in me.loops for c in ((me.vertices[l.vertex_index].co.x - x0) / (x1 - x0), (me.vertices[l.vertex_index].co.y - y0) / (y1 - y0))])
def fbx(o, name):
    o.name = o.data.name = name; o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0); o.scale = (1, 1, 1); select(o); m = bpy.data.materials.new('M_' + name); keep = list(o.data.materials); o.data.materials.clear(); o.data.materials.append(m)
    o.data.polygons.foreach_set('material_index', [0] * len(o.data.polygons)); bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, 'Meshes', name + '.fbx'), use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE', use_mesh_modifiers=True, bake_anim=False, add_leaf_bones=False)
    print('INFO', name, len(o.data.polygons), 'faces')
def bake(o, name, res, samples=6, normal=True, q=92, big=False):
    """Bakes every material on o into one texture set."""
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = False; sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('THREADS', 4)); sc.render.bake.margin = max(4, res // 256); sc.render.bake.normal_g = 'NEG_Y'; sc.view_settings.view_transform = 'Standard'; select(o); mats = []
    for m in {m.name: m for m in o.data.materials}.values():
        nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); im = nt.nodes.new('ShaderNodeTexImage'); nt.nodes.active = im; em = nt.nodes.new('ShaderNodeEmission'); mk = nt.nodes.new('ShaderNodeCombineColor')
        mk.inputs[0].default_value = 1. if b.inputs['Emission Strength'].default_value > 1 else 0.
        for s, d in (('Roughness', mk.inputs[1]), ('Metallic', mk.inputs[2])):
            i = b.inputs[s]
            if i.is_linked: nt.links.new(i.links[0].from_socket, d)
            else: d.default_value = i.default_value
        c = b.inputs['Base Color']; col = c.links[0].from_socket if c.is_linked else None
        if col is None: rgb = nt.nodes.new('ShaderNodeRGB'); rgb.outputs[0].default_value = c.default_value; col = rgb.outputs[0]
        mats.append((nt, b, out, im, em, mk, col))
    for suf in ('BC', 'M', 'N') if normal else ('BC', 'M'):
        size = res * (2 if big and suf == 'BC' else 1); img = bpy.data.images.new(f'{name}_{suf}', size, size, alpha=False); img.colorspace_settings.name = 'sRGB' if suf == 'BC' else 'Non-Color'
        for nt, b, out, im, em, mk, col in mats:
            im.image = img; nt.links.new((b if suf == 'N' else em).outputs[0], out.inputs[0])
            if suf != 'N': nt.links.new(col if suf == 'BC' else mk.outputs[0], em.inputs[0])
            else: [nt.links.remove(l) for q in ('Base Color', 'Roughness', 'Metallic', 'Emission Color') for l in list(b.inputs[q].links)]; sc.cycles.samples = min(samples, 3)   # only the relief is wanted now, and the paint is slow to work out
        bpy.ops.object.bake(type='NORMAL' if suf == 'N' else 'EMIT'); s = sc.render.image_settings; s.file_format = 'JPEG'; s.quality = q; img.file_format = 'JPEG'; img.filepath_raw = os.path.join(OUT, 'Textures', f'T_{name}_{suf}.jpg'); img.save(quality=q)
def spread(o, drop=None, name=None, much=.45):
    """Gives the whole picture to the faces the game keeps: spare wheels and track links shrink to nothing. Notes how often the fine detail layer repeats, so scratches are life size."""
    me = o.data
    if drop:
        gone = np.array([drop(p.index) for p in me.polygons]); select(o); a = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get('uv', a); a = a.reshape(-1, 2); of = np.empty(len(me.loops), int)
        for p in me.polygons: of[p.loop_start:p.loop_start + p.loop_total] = p.index
        a[gone[of]] = 0; me.uv_layers.active.data.foreach_set('uv', a.ravel()); me.vertices.foreach_set('select', np.zeros(len(me.vertices), bool)); me.edges.foreach_set('select', np.zeros(len(me.edges), bool)); me.polygons.foreach_set('select', ~gone); bpy.context.scene.tool_settings.use_uv_select_sync = True
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.pack_islands(margin=.0012, rotate=True, scale=True); bpy.ops.object.mode_set(mode='OBJECT')
    me.calc_loop_triangles(); uv = me.uv_layers.active.data; A = B = 0
    for t in me.loop_triangles: a, b, c = (uv[i].uv for i in t.loops); u = abs((b - a).cross(c - a)) / 2; A += t.area if u > 0 else 0; B += u
    print('INFO picture used', round(B, 2)); os.makedirs(os.path.join(OUT, 'Detail'), exist_ok=True); open(os.path.join(OUT, 'Detail', name + '.txt'), 'w').write(f'{math.sqrt(A / B) / 1.3:.3f} {much}')
def full(o, name, res, **k): unwrap(o); bake(o, name, res, **k); fbx(o, 'SM_' + name)
def split(o, test):
    """Moves the faces whose centre passes test into a new object."""
    a = o.data; bm = bmesh.new(); bm.from_mesh(a); bmesh.ops.delete(bm, geom=[f for f in bm.faces if not test(f.calc_center_median())], context='FACES'); b = bpy.data.meshes.new('part'); bm.to_mesh(b); bm.free(); [b.materials.append(m) for m in a.materials]
    bm = bmesh.new(); bm.from_mesh(a); bmesh.ops.delete(bm, geom=[f for f in bm.faces if test(f.calc_center_median())], context='FACES'); bm.to_mesh(a); bm.free(); p = bpy.data.objects.new('part', b); bpy.context.collection.objects.link(p); return p
def merge(obs):
    k = Kit('m'); k.obs = obs; bpy.context.view_layer.update(); return k.join()
def field():
    ax = T._axis; T._axis = lambda a, b, c0, c1, f, g: ax(a, b, c0, c1, .046, 1.035); T.battlefield(); bpy.context.view_layer.update(); return list(bpy.context.scene.objects)
def terrain():
    obs = field(); g = next(o for o in obs if o.name == 'SM_Battlefield'); near = split(g, lambda c: abs(c.x) < 8.5 and -5 < c.y < 5.5)
    planar(near, -8.5, 8.5, -5, 5.5); bake(near, 'GroundNear', 4096, samples=2); fbx(near, 'SM_GroundNear'); planar(g, T.X0 - 1, T.X1 + 1, T.Y0 - 1, T.Y1 + 1.5); bake(g, 'GroundFar', 4096, samples=2); fbx(g, 'SM_GroundFar')
def props():
    obs = field(); groups = {}; F = open(os.path.join(DATA, 'scatter.bin'), 'wb')
    for o in obs:
        n = o.name.split('.')[0]
        if n in ('Grass', 'Rock', 'Sandbag', 'Tree') and o.type == 'MESH': groups.setdefault((n, o.data.name), []).append(o)
    F.write(struct.pack('<i', len(groups))); cnt = {}
    for (n, d), L in sorted(groups.items()):
        i = cnt[n] = cnt.get(n, -1) + 1; name = f'{n}{i}'; F.write(struct.pack('<16si', name.encode(), len(L)))
        for o in L:   # Unreal is left handed: mirror y
            p, q, s = o.matrix_world.decompose(); F.write(struct.pack('<8f', p.x * 100, -p.y * 100, p.z * 100, -q.x, q.y, -q.z, q.w, s.x))
        o = bpy.data.objects.new(name, L[0].data.copy()); bpy.context.collection.objects.link(o); full(o, name, {'Grass': 128, 'Rock': 512, 'Sandbag': 512, 'Tree': 512}[n], normal=n != 'Grass')
    F.close(); print('INFO scatter', {k: len(v) for k, v in groups.items()})
def ruin(): full(merge([o for o in field() if o.name.startswith('SM_Ruin')]), 'Ruins', 4096, samples=3)
def wire(): full(merge([o for o in field() if o.name.startswith(('SM_Wire', 'Wire'))]), 'Wire', 1024, normal=False)
def card_parts():
    """Frames and enamel badges. The faces and numbers are separate, so any new card only needs a picture."""
    def blank(k): k.text = lambda *a, **b: None; return k
    F, B = T.FRAME(), T.BRASS()
    for name, unit in (('CardUnit', 1), ('CardOrder', 0)):
        k = blank(T.Piece(name)); k.rounded(1.5, 2.1, .10, 0, .05, F); k.rounded(1.5, 2.1, .10, .045, .085, F, hole=(1.36, 1.96)); k.rounded(1.375, 1.975, .05, .05, .078, B, hole=(1.33, 1.93), bevel=.006); k.badge('cost', 0, (-.60, .90, .08), .215)
        if unit: k.badge('op', 0, (-.62, .50, .08), .125); k.badge('atk', 0, (-.58, -.90, .08), .20); k.badge('def', 0, (.58, -.90, .08), .20)
        full(k.join(), name, 1024)
    w, h = 2.02, 1.72; k = blank(T.Piece('Plate')); k.rounded(w, h, .08, 0, .07, F); k.rounded(w, h, .08, .065, .12, F, hole=(w - .15, h - .15)); k.rounded(w - .135, h - .135, .05, .07, .112, B, hole=(w - .18, h - .18), bevel=.006)
    k.badge('op', 0, (-w / 2 + .10, h / 2 - .10, .11), .115); k.badge('atk', 0, (-w / 2 + .12, -h / 2 + .14, .11), .20); k.badge('def', 0, (w / 2 - .12, -h / 2 + .14, .11), .20); full(k.join(), 'Plate', 1024)
    k = blank(T.Piece('HQPlate')); k.rounded(1.30, .46, .08, 0, .08, F); k.rounded(1.30, .46, .08, .07, .11, B, hole=(1.20, .36), bevel=.006); k.badge('def', 0, (.36, 0, .10), .27); full(k.join(), 'HQPlate', 512)
    me = bpy.data.meshes.new('q'); me.from_pydata([(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(name='UVMap'); [setattr(uv.data[i], 'uv', p) for i, p in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; o = bpy.data.objects.new('q', me); bpy.context.collection.objects.link(o); fbx(o, 'SM_Quad')
    k = Kit('a'); k.box((1, 2, 3), (.5, 1, 1.5), T.STEEL() if hasattr(T, 'STEEL') else STEEL(), bevel=0); fbx(k.join(), 'SM_Axis')   # import check: proves axes and scale survived
# turret pivot (x), gun direction in the x-z plane, muzzle
GUNS = dict(Abrams=((.35, 0), (1, 0), (5.85, 0, 1.98)), Tank=((0, 0), (1, 0), (6.44, 0, 2.02)), T90=((0, 0), (1, 0), (6.08, 0, 1.74)), Howitzer=((-.6, 0), (math.cos(R(24)), math.sin(R(24))), (1.15 + 6.97 * math.cos(R(24)), 0, 2.42 + 6.97 * math.sin(R(24)))), Launcher=((0, 0), (1, 0), (1.0, 0, 3.3)), Nest=((.28, 0), (1, 0), (1.26, 0, .755)), AtNest=((.28, 0), (1, 0), (.82, 0, .84)), Truck=((0, 0), (1, 0), (0, 0, 0)))
GUNS.update(GUN); GUNS.update(GUN2)
def rigged(o, name, res=2048):
    """Bakes the whole vehicle once, then saves its body, turret, gun, one of each wheel and one track link apart, with rig_<name>.txt saying where they go.
    Turret and gun are centred on the turret ring, wheels on their axle, the link on its own middle. Unreal axes, centimetres."""
    tr, names = [dict(t) for t in kit.TRACKS], list(kit.PARTS); unwrap(o); lay = o.data.attributes['part'].data; tag = [names[q.value] for q in lay]; used = set()
    if tr:
        i = next(i for i, t in enumerate(tr) if t['y'] > 0); seen = set(); used = {f'wheel{i}_{j}' for j, w in enumerate(tr[i]['wheels']) if not (round(w[2], 3) in seen or seen.add(round(w[2], 3)))}; mid = np.mean([w[0] for w in tr[i]['wheels']]); used.add(f'track{i}')
    def drop(f): n = tag[f]; return n.startswith(('wheel', 'track')) and (n not in used or n.startswith('track') and (abs(o.data.polygons[f].center.x - mid) > 1.2 or o.data.polygons[f].center.z > .14))
    spread(o, drop, name); bake(o, name, res, samples=4, q=88, big=True); L = []; cm = lambda *p: ' '.join(f'{c * 100:.2f}' for c in p); piv, gd, mz = GUNS[name]
    if 'gun' in names:   # flashes come from the true end of the barrel, wherever the model has it
        P_ = np.array([o.data.vertices[v].co for f in o.data.polygons if tag[f.index] == 'gun' for v in f.vertices]); far = P_ @ np.array((gd[0], 0, gd[1])); tip = P_[far > far.max() - .06]; was, mz = mz, tuple((tip.min(0) + tip.max(0)) / 2); max(abs(p - q) for p, q in zip(was, mz)) > .1 and print('INFO', name, 'muzzle was', was, 'is', [round(float(c), 2) for c in mz])
    def take(pred):
        a = o.data
        bm = bmesh.new(); bm.from_mesh(a); lay = bm.faces.layers.int['part']; bmesh.ops.delete(bm, geom=[f for f in bm.faces if not pred(f, names[f[lay]])], context='FACES'); b = bpy.data.meshes.new('part'); bm.to_mesh(b); bm.free(); [b.materials.append(m) for m in a.materials]; p = bpy.data.objects.new('part', b); bpy.context.collection.objects.link(p); return p
    def part(suffix, pred, at): p = take(pred); p.data.transform(Matrix.Translation(-Vector(at))); fbx(p, f'SM_{name}_{suffix}'); return p
    L.append(f'turret {cm(piv[0], -piv[1], 0)}'); L.append(f'gun {gd[0]:.4f} {gd[1]:.4f}'); L.append(f'muzzle {cm(mz[0], -mz[1], mz[2])}'); at = (piv[0], piv[1], 0)
    L += [f'part {n}' for n in ('turret', 'gun') if n in names]
    if 'turret' in names: part('Turret', lambda f, n: n == 'turret', at)
    if 'gun' in names: part('Gun', lambda f, n: n == 'gun', at)
    if tr:
        side = next(i for i, t in enumerate(tr) if t['y'] > 0); t = tr[side]; ws = t['wheels']; kinds = {}
        for i, (x, z, r) in enumerate(ws): kinds.setdefault(round(r, 3), i)
        for k, (r, i) in enumerate(kinds.items()): x, z, _ = ws[i]; part(f'Wheel{k}', lambda f, n, i=i: n == f'wheel{side}_{i}', (x, t['y'], z))
        for q in tr:
            for x, z, r in q['wheels']: L.append(f"wheel {list(kinds).index(round(r, 3))} {cm(x, -q['y'], z, r)} {1 if q['y'] > 0 else -1}")
            if q['links']: L.append(f"track {cm(-q['y'])} {q['links']} " + ' '.join(cm(*p) for p in q['path']))
        if t['links']:
            # one link from the middle of the flat bottom run
            path, step = t['path'], t['step']; ds = [0]
            for a, b in zip(path, path[1:]): ds.append(ds[-1] + math.dist(a, b))
            flat = ds[-2]; xs = [path[-2][0] + (i * step - flat) for i in range(t['links']) if i * step > flat + step]; cx = xs[len(xs) // 2]
            p = part('Link', lambda f, n: n == f'track{side}' and abs(f.calc_center_median().x - cx) < step * .5 and f.calc_center_median().z < .12, (cx, t['y'], path[-1][1])); print('INFO link faces', len(p.data.polygons))
    fbx(take(lambda f, n: not (n in ('turret', 'gun') or n.startswith(('wheel', 'track')))), 'SM_' + name); open(os.path.join(DATA, f'rig_{name}.txt'), 'w').write('\n'.join(L) + '\n')
def vehicle(kind, pal, name):
    if kind in IFV: kit.TRACKS.clear()
    o = IFV[kind]() if kind in IFV else ARMOUR[kind][0]() if kind in ARMOUR else abrams() if kind == 'abrams' else t90() if kind == 't90' else cargo().k.join() if kind == 'truck' else V.ALL[kind](getattr(V, pal)); bpy.context.view_layer.update()
    rigged(o, name) if name in GUNS else full(o, name, 512 if name in ('Missile', 'Bomb') else 1024 if name in ('Crate', 'Barrier') else 2048)
def launcher(kind, name):
    """A rocket or missile launcher. Its rig file also lists the mouth of every loaded tube."""
    f, _, piv, deg = LAUNCH[kind]; s = f(); o = s.k.join(); T_ = s.tubes[:12]; GUNS[name] = ((piv, 0), (math.cos(R(deg)), math.sin(R(deg))), T_[0]); rigged(o, name)
    with open(os.path.join(DATA, f'rig_{name}.txt'), 'a') as F: F.writelines(f'tube {x * 100:.2f} {-y * 100:.2f} {z * 100:.2f}\n' for x, y, z in T_)
def aircraft(kind, name, res=2048):
    """An aircraft with its weapons, open bay doors and propeller saved apart. rig_<name>.txt says where each weapon hangs, so what is fired really leaves the aircraft."""
    a = {**AIR, **HELI}[kind](); names = list(kit.PARTS); o = a.k.join(); names = list(kit.PARTS) or names; unwrap(o); spread(o, None, name, .4); bake(o, name, res, samples=4, q=88, big=True); cm = lambda x, y, z: f'{x * 100:.2f} {-y * 100:.2f} {z * 100:.2f}'; first = (a.stores or a.bays or [(0, 0, 0)])[0]; L = [f'muzzle {cm(*getattr(a, "gun", first))}']
    def part(suffix, want, at):
        d = o.data; bm = bmesh.new(); bm.from_mesh(d); lay = bm.faces.layers.int['part']; bmesh.ops.delete(bm, geom=[f for f in bm.faces if not want(names[f[lay]])], context='FACES'); b = bpy.data.meshes.new('part'); bm.to_mesh(b); bm.free(); [b.materials.append(m) for m in d.materials]; p = bpy.data.objects.new('part', b); bpy.context.collection.objects.link(p); p.data.transform(Matrix.Translation(-Vector(at))); fbx(p, 'SM_' + name + suffix)
    for i, at in enumerate(a.stores):
        L.append(f'store {i // 2} {cm(*at)}')
        if i % 2 == 0: part(f'_Store{i // 2}', lambda n, i=i: n == f'store{i}', at)
    L += [f'bay 0 {cm(*at)}' for at in a.bays]
    if 'glass' in names: L.append('glass 1'); part('_Glass', lambda n: n == 'glass', (0, 0, 0))
    if a.bays: L.append('doors 1'); part('_Doors', lambda n: n == 'doors', (0, 0, 0))
    spins = [('Prop', 'x', (a.prop[0], 0, a.prop[1]), 6.)] if a.prop else getattr(a, 'spins', [])   # part, axis it turns about, where, and how fast
    for q, ax, at, sp in spins: L.append(f'spin {q} {ax} {cm(*at)} {sp}'); part('_' + q, lambda n, q=q: n == q.lower(), at)
    part('', lambda n: not n.startswith(('store', 'doors', 'prop', 'rotor', 'tail', 'glass')), (0, 0, 0)); open(os.path.join(DATA, f'rig_{name}.txt'), 'w').write('\n'.join(L) + '\n')
PLANES = dict(f16='F16', f35='F35', f35b='F35B', typhoon='Typhoon', su35='Su35', su57='Su57', j10='J10', j20='J20', b1b='B1B', h6k='H6K', reaper='Reaper', lancet='Lancet', wingloong='WingLoong', apache='Apache', apacheuk='ApacheUK', ka52='Ka52', z10='Z10')
def heights():
    """Ground heights on a grid, so vehicles follow the terrain: x0 y0 step columns rows, then tenths of a centimetre."""
    x0, y0, st, nx, ny = -30., -8.5, .1, 601, 301
    with open(os.path.join(DATA, 'heights.bin'), 'wb') as F: F.write(struct.pack('<fffii', x0 * 100, -y0 * 100, st * 100, nx, ny)); F.write(struct.pack(f'<{nx * ny}h', *(max(-32000, min(32000, round(T.height(x0 + i * st, y0 + j * st) * 1000))) for j in range(ny) for i in range(nx))))
JOBS = dict(terrain=terrain, heights=heights, props=props, ruin=ruin, wire=wire, card=card_parts, abrams=lambda: vehicle('abrams', '', 'Abrams'), t90=lambda: vehicle('t90', '', 'T90'), **{n.lower(): (lambda k=k, p=p, n=n: vehicle(k, p, n)) for n, k, p in (('Truck', 'truck', 'OLIVE'), ('Crate', 'crate', 'OLIVE'), ('Barrier', 'barrier', 'OLIVE'))}, **{k: (lambda k=k, n=n: aircraft(k, n)) for k, n in PLANES.items()}, **{k: (lambda k=k, n=n: vehicle(k, '', n)) for k, n in (('bradley', 'Bradley'), ('warrior', 'Warrior'), ('ajax', 'Ajax'), ('bmp3', 'BMP3'), ('zbd04', 'ZBD04'), *((k, q[1]) for k, q in ARMOUR.items()))}, **{k: (lambda k=k, n=q[1]: launcher(k, n)) for k, q in LAUNCH.items()})
if __name__ == '__main__':
    os.makedirs(DATA, exist_ok=True)
    for j in sys.argv[1:]: kit.reset(); T.Piece.fonts.clear(); JOBS[j]()
