"""Renders moments of a battle film, to judge it without Unreal. One unit is a metre.
python film_battle.py <work dir> stage                 builds the battlefield once and keeps it (theatre.blend)
python film_battle.py <work dir> shots <json> <out>    frames written by Tests/battle; or a list of {"cam","look","fov"} in Unreal centimetres
It lights and shades everything the way Unreal/Import/import_assets.py and FLTheatre do, so keep them in step."""
import sys, os, json, math, struct; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, kit; from kit import bpy, Vector, Matrix; from mathutils import Quaternion
R0 = os.path.join(HERE, '..', 'Unreal'); I = os.path.join(R0, 'Import'); D = os.path.join(R0, 'Content', 'Data'); WORK, WHAT = sys.argv[1:3]; TX = I + '/Textures/T_'
SUN = Vector((.62, .56, -.40)); SUNC = (1, .89, .76); HAZE = (.40, .44, .49); THICK = 1 / 5200.   # which way the light travels, and how soon the air hides things
class Nodes:
    def __init__(s, m): s.m = m; m.use_nodes = True; s.nt = m.node_tree; s.b = next((q for q in s.nt.nodes if q.type == 'BSDF_PRINCIPLED'), None)
    def n(s, kind, *a, out=0, **k):
        q = s.nt.nodes.new('ShaderNode' + kind)
        for x, v in k.items(): setattr(q, x, v)
        for i, v in enumerate(a):
            if v is None: continue
            if hasattr(v, 'is_linked'): s.nt.links.new(v, q.inputs[i])
            else: q.inputs[i].default_value = v
        return q.outputs[out] if out is not None else q
    def ma(s, op, *a): return s.n('Math', *a, operation=op)
    def mix(s, f, a, b, mode='MIX'): return s.n('MixRGB', f, a, b, blend_type=mode)
    def sep(s, v): return s.n('SeparateColor', v, out=None).outputs
    def tex(s, path, col, uv=None): q = s.n('TexImage', uv, out=None); q.image = bpy.data.images.load(path, check_existing=True); q.image.colorspace_settings.name = 'sRGB' if col else 'Non-Color'; return q
    def to(s, v, name): s.nt.links.new(v, s.b.inputs[name])
    def normal(s, v, k=1.): c = s.sep(v); return s.n('NormalMap', k, s.n('CombineColor', c[0], s.ma('SUBTRACT', 1., c[1]), c[2]))
    def air(s):
        """The haze between here and there."""
        o = next(q for q in s.nt.nodes if q.type == 'OUTPUT_MATERIAL'); cut = s.nt.nodes.get('cut'); end = cut.inputs[2] if cut else o.inputs[0]
        if not end.links: return
        src = end.links[0].from_socket; far = s.n('CameraData', out=None).outputs['View Distance']; f = s.ma('SUBTRACT', 1., s.ma('EXPONENT', s.ma('MULTIPLY', s.ma('MAXIMUM', s.ma('SUBTRACT', far, 60.), 0.), -THICK))); s.nt.links.new(s.n('MixShader', f, src, s.n('Emission', (*HAZE, 1), .92)), end)
def new(name): m = bpy.data.materials.new(name); return Nodes(m)
def land(name, a, b, tint, detail=1.):
    """M_Land: six scanned surfaces chosen by the painted masks, seen at two sizes so that no pattern repeats."""
    N = new(name); P = N.n('TexCoord', out=None).outputs['Object']; UV = N.n('TexCoord', out=None).outputs['UV']; A, B = N.sep(N.tex(TX + a, 0, UV).outputs[0]), N.sep(N.tex(TX + b, 0, UV).outputs[0]); T = N.tex(TX + tint, 0, UV).outputs[0]
    wide = N.n('Mapping', N.n('NewGeometry', out=None).outputs['Position'], None, None, None)
    pos = N.n('NewGeometry', out=None).outputs['Position']; at = lambda size, turn=0.: N.n('Mapping', pos, None, (0, 0, turn), (1 / size,) * 3); far = N.n('MapRange', N.n('CameraData', out=None).outputs['View Distance'], 25., 170., 0., 1.); blot = N.n('MapRange', N.n('TexNoise', at(34.), None, 1., 3., out=None).outputs[0], .40, .60, 0., 1.)
    def scan(n, s1, s2): return N.mix(blot, N.tex(TX + n + '_BC.jpg', 1, at(s1)).outputs[0], N.tex(TX + n + '_BC.jpg', 1, at(s2, .9)).outputs[0])
    turf = N.mix(.5, scan('Turf', 3.1, 7.3), scan('Meadow', 5.2, 17.)); col = turf; nor = N.tex(TX + 'Turf_N.jpg', 0, at(3.1)).outputs[0]
    soil = scan('Soil', 2.8, 6.7); hs = N.sep(soil)[1]
    for w, c, nn in ((A[2], scan('Leaves', 2.6, 6.1), 'Leaves'), (A[1], scan('Plough', 5.4, 8.7), 'Plough'), (B[0], soil, 'Soil'), (B[1], scan('Rock', 14., 31.), 'Rock'), (A[0], scan('Gravel', 2.4, 5.2), 'Gravel')):   # each edge follows the light and dark of the surface it uncovers
        e = N.n('MapRange', N.ma('ADD', w, N.ma('MULTIPLY', N.ma('SUBTRACT', N.sep(c)[1], .08), 1.6)), .38, .62, 0., 1.); e = N.ma('MULTIPLY', e, N.n('MapRange', w, .02, .10, 0., 1.)); col = N.mix(e, col, c); nor = N.mix(e, nor, N.tex(TX + nn + '_N.jpg', 0, at(dict(Leaves=2.6, Plough=5.4, Soil=2.8, Rock=14., Gravel=2.4)[nn])).outputs[0])
    col = N.mix(1., col, N.n('VectorMath', T, None, None, 2., operation='SCALE'), 'MULTIPLY'); wet = N.n('MapRange', N.ma('SUBTRACT', B[2], N.ma('MULTIPLY', hs, 1.2)), .30, .45, 0., 1.); col = N.mix(wet, col, N.mix(1., col, (.45, .43, .40, 1), 'MULTIPLY')); N.to(col, 'Base Color'); N.to(N.mix(wet, (.92,) * 3 + (1,), (.10,) * 3 + (1,)), 'Roughness'); N.to(N.normal(N.mix(N.ma('MAXIMUM', far, wet), nor, (.5, .5, 1, 1)), 1.), 'Normal'); N.b.inputs['Specular IOR Level'].default_value = .2; return N.m
GAIN = [(q.split()[0], float(q.split()[1])) for q in open(I + '/gain.txt') if q.strip() and q[0] != '#']
MATS = {}
def paint(n, char=0.):
    """M_Baked, M_Leaf, M_Canopy and the shared surfaces."""
    key = (n, round(char, 1))
    if key in MATS: return MATS[key]
    N = new(f'{n}_{char:.1f}'); MATS[key] = N.m; b = N.b
    if n == 'Canopy': b.inputs['Base Color'].default_value = (.012, .013, .011, 1); b.inputs['Roughness'].default_value = .03; b.inputs['Specular IOR Level'].default_value = .9; N.nt.links.new(N.n('MixShader', N.ma('ADD', N.ma('MULTIPLY', N.n('LayerWeight', .30, out=1), .50), .46), N.n('BsdfTransparent'), b.outputs[0]), next(q for q in N.nt.nodes if q.type == 'OUTPUT_MATERIAL').inputs[0]); return N.m
    if n == 'River': b.inputs['Base Color'].default_value = (.018, .026, .022, 1); b.inputs['Roughness'].default_value = .06; k = N.n('Bump', .12, None, None, N.n('TexNoise', N.n('NewGeometry', out=None).outputs['Position'], None, .9, 5., out=None).outputs[0]); N.to(k, 'Normal'); return N.m
    if n.startswith('Wood') or n.endswith('Leaf'):
        t = N.tex(TX + ('Wood' if n[:4] == 'Wood' else 'AshLeaf' if n == 'HedgeLeaf' else n) + '_BC.png', 1); r = N.n('ObjectInfo', out=None).outputs['Random']; hue = N.mix(1., t.outputs[0], N.mix(r, (.72, .82, .60, 1), (1.22, 1.08, .72, 1)), 'MULTIPLY'); N.to(hue, 'Base Color'); b.inputs['Roughness'].default_value = .85; b.inputs['Specular IOR Level'].default_value = .15
        lit = N.n('MixShader', .3, b.outputs[0], N.n('BsdfTranslucent', hue)); c = N.n('MixShader', N.ma('GREATER_THAN', t.outputs[1], .36), N.n('BsdfTransparent'), lit, out=None); c.name = 'cut'; N.nt.links.new(c.outputs[0], next(q for q in N.nt.nodes if q.type == 'OUTPUT_MATERIAL').inputs[0]); return N.m
    f = TX + n + '_'
    if not os.path.exists(f + 'BC.jpg'): b.inputs['Base Color'].default_value = (.2, .2, .18, 1); return N.m
    g = next((v for q, v in GAIN if n.startswith(q)), 1.); col = N.n('VectorMath', N.tex(f + 'BC.jpg', 1).outputs[0], None, None, g, operation='SCALE'); s = N.sep(N.tex(f + 'M.jpg', 0).outputs[0]); rough, metal = s[1], s[2]
    if char > 0: uv = N.n('Mapping', N.n('TexCoord', out=None).outputs['UV'], None, None, (3, 3, 1)); col = N.mix(min(1., char), col, N.tex(TX + 'Burnt_BC.jpg', 1, uv).outputs[0]); rough = N.mix(min(1., char), rough, (.94,) * 3 + (1,)); metal = N.ma('MULTIPLY', metal, 1 - min(1., char))
    N.to(col, 'Base Color'); N.to(rough, 'Roughness'); N.to(metal, 'Metallic')
    if os.path.exists(f + 'N.jpg'): N.to(N.normal(N.tex(f + 'N.jpg', 0).outputs[0]), 'Normal')
    if n.startswith(('Stone', 'V', 'Soldier', 'Tuft', 'Man', 'Troop')): b.inputs['Specular IOR Level'].default_value = .15
    if n.startswith(('F16', 'F35', 'Typhoon', 'Su35', 'Su57', 'J10', 'J20', 'B1B', 'H6K', 'Reaper', 'WingLoong', 'Lancet')): b.inputs['Specular IOR Level'].default_value = .22
    return N.m
MESH = {}
def mesh(n):
    if n in MESH: return MESH[n]
    if 'M_' + n in bpy.data.meshes: MESH[n] = bpy.data.meshes['M_' + n]; return MESH[n]
    old = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f'{I}/Meshes/SM_{n}.fbx'); o = (set(bpy.data.objects) - old).pop(); bpy.context.view_layer.update(); me = o.data; me.transform(o.matrix_world); bpy.data.objects.remove(o); own = owner(n); me.materials.clear(); me.materials.append(paint(own)); me.name = 'M_' + n; MESH[n] = me; return me
def owner(n):
    if n.endswith('_Glass'): return 'Canopy'
    if n[0] == 'V' and n[1:2].isdigit(): return 'V' + n.split('_')[1]
    return n if n.endswith('Leaf') or n.startswith(('Wood', 'River')) or os.path.exists(TX + n + '_BC.jpg') else n.rsplit('_', 1)[0]
def many(name, me, A):
    """Thousands of copies as one object. A: x y z in cm, rotation, size, as Unreal has them."""
    P = A[:, :3] * (.01, -.01, .01); Q = np.stack((A[:, 6], -A[:, 3], A[:, 4], -A[:, 5]), -1); pm = bpy.data.meshes.new(name); pm.vertices.add(len(P)); pm.vertices.foreach_set('co', P.astype('f').ravel())
    a = pm.attributes.new('turn', 'QUATERNION', 'POINT'); a.data.foreach_set('value', Q.astype('f').ravel()); a = pm.attributes.new('size', 'FLOAT', 'POINT'); a.data.foreach_set('value', A[:, 7].astype('f')); o = bpy.data.objects.new(name, pm); bpy.context.collection.objects.link(o); src = bpy.data.objects.new(name + '_src', me)
    g = bpy.data.node_groups.new(name, 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); X = g.nodes.new; L = g.links.new; i, u = X('NodeGroupInput'), X('NodeGroupOutput'); ip = X('GeometryNodeInstanceOnPoints'); oi = X('GeometryNodeObjectInfo'); oi.inputs[0].default_value = src
    t, s = X('GeometryNodeInputNamedAttribute'), X('GeometryNodeInputNamedAttribute'); t.data_type = 'QUATERNION'; t.inputs[0].default_value = 'turn'; s.data_type = 'FLOAT'; s.inputs[0].default_value = 'size'; ou = lambda n: next(q for q in n.outputs if q.enabled); mp = X('GeometryNodeMeshToPoints'); L(i.outputs[0], mp.inputs[0]); L(mp.outputs[0], ip.inputs['Points']); L(oi.outputs['Geometry'], ip.inputs['Instance']); L(ou(t), ip.inputs['Rotation']); L(ou(s), ip.inputs['Scale']); L(ip.outputs[0], u.inputs[0]); md = o.modifiers.new('n', 'NODES'); md.node_group = g; return o
def things():
    f = open(D + '/theatre_things.bin', 'rb')
    for _ in range(struct.unpack('<i', f.read(4))[0]): n, c, hx, hy = struct.unpack('<16siff', f.read(28)); yield n.split(b'\0')[0].decode(), np.frombuffer(f.read(32 * c), '<f4').reshape(-1, 8), hx, hy
def stage():
    kit.reset(); sc = bpy.context.scene
    for n, a, b, t in [(f'Land_{k:02d}', 'LandA_M.jpg', 'LandB_M.jpg', 'Land_Tint.jpg') for k in range(36)] + [('LandFar', 'LandFarA_M.jpg', 'LandFarB_M.jpg', 'LandFar_Tint.jpg')]:
        me = mesh(n); MATS.setdefault(a, None); MATS[a] = MATS[a] or land(a, a, b, t); me.materials.clear(); me.materials.append(MATS[a]); o = bpy.data.objects.new(n, me); sc.collection.objects.link(o)
        if n != 'LandFar': k = int(n[5:]); o.location = (-1536 + 512 * (k % 6 + .5), -1536 + 512 * (k // 6 + .5), 0)
    sc.collection.objects.link(bpy.data.objects.new('River', mesh('River')))
    for n, A, *_ in things(): many('T_' + n, mesh(n), A)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; q = bpy.data.images.load(TX + 'Sky.jpg'); q.scale(4096, 1024); a = np.empty(4096 * 1024 * 4, 'f'); q.pixels.foreach_get(a); yaw = math.degrees(math.atan2(-SUN.y, SUN.x)); a = np.roll(a.reshape(1024, 4096, 4), round(((-yaw - 27.7) / 360 - .25 + .0) * 4096), 1); low = np.repeat(a[:1], 1024, 0); e = bpy.data.images.new('sky', 4096, 2048, float_buffer=False); e.pixels.foreach_set(np.concatenate([low, a]).ravel()); e.pack(); N = nt.nodes.new('ShaderNodeTexEnvironment'); N.image = e; nt.links.new(N.outputs[0], bg.inputs[0]); lp = nt.nodes.new('ShaderNodeLightPath'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[3].default_value = 1.15; mr.inputs[4].default_value = 1.; nt.links.new(lp.outputs[0], mr.inputs[0]); nt.links.new(mr.outputs[0], bg.inputs[1])
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = 9.; l.angle = .010; l.color = SUNC; s = bpy.data.objects.new('sun', l); sc.collection.objects.link(s); s.rotation_euler = SUN.to_track_quat('-Z', 'Y').to_euler(); cd = bpy.data.cameras.new('cam'); cd.clip_start = .15; cd.clip_end = 16000; cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
    bpy.ops.wm.save_as_mainfile(filepath=WORK + '/theatre.blend'); print('INFO stage kept')
def grass(cam):
    """Tufts round the camera only, as FLTheatre grows them."""
    G = np.frombuffer(open(D + '/theatre_grass.bin', 'rb').read(), 'u1').reshape(1024, 1024)[::-1]; H = open(D + '/theatre.bin', 'rb'); x0, y0, st, low, w, h = struct.unpack('<ffffii', H.read(24)); Z = np.frombuffer(H.read(), '<u2').reshape(h, w)[::-1]; R = np.random.default_rng(1); reach = 95.; n = 90000; a, d = R.uniform(0, 6.283, n), 1.6 + reach * R.random(n) ** .72; x, y = cam.x + np.cos(a) * d, cam.y + np.sin(a) * d; ok = (np.abs(x) < 1530) & (np.abs(y) < 1530); x, y = x[ok], y[ok]
    g = G[((y + 1536) / 3).astype(int), ((x + 1536) / 3).astype(int)] / 255.; ok = R.random(len(x)) < g; x, y, g = x[ok], y[ok], g[ok]; u, v = (x + 1536) / 1.5, (y + 1536) / 1.5; i, j = u.astype(int), v.astype(int); p, q = u - i, v - j; z = low * .01 + .01 * ((Z[j, i] * (1 - p) + Z[j, i + 1] * p) * (1 - q) + (Z[j + 1, i] * (1 - p) + Z[j + 1, i + 1] * p) * q); t = R.uniform(0, 6.283, len(x)); k = R.integers(0, 4, len(x))
    A = np.stack((x * 100, -y * 100, z * 100 - 3, 0 * x, 0 * x, np.sin(t / 2), np.cos(t / 2), R.uniform(.28, .62, len(x)) * (.5 + .5 * g)), -1); return [many(f'G_{i}', mesh(f'Tuft_{i}'), A[k == i]) for i in range(4)]
def place(v): X, Y, Z = (Vector(v[j:j + 3]) for j in (3, 6, 9)); return Matrix(((X[0], -Y[0], Z[0], v[0] / 100), (-X[1], Y[1], -Z[1], -v[1] / 100), (X[2], -Y[2], Z[2], v[2] / 100), (0, 0, 0, 1)))
B = lambda v: Vector((v[0] / 100, -v[1] / 100, v[2] / 100))
SHEETS, SH = {}, 256
def sheet(n):
    from PIL import Image
    if n not in SHEETS: SHEETS[n] = np.asarray(Image.open(f'{I}/Textures/{n}.jpg').convert('RGB').resize((SH * 8, SH * 8), 2), 'f') / 255
    return SHEETS[n]
def film(q):
    """One picture of simulated fire or smoke, lit exactly as M_Pyro does it."""
    name, cells, sun, sky, smoke, (mix, fire, fade) = q[0], q[13:17], q[17:21], q[21:25], q[25:29], q[29:32]; C = lambda s, u, v: sheet(name[:-1] + s)[int(v * 8 + .5) * SH:int(v * 8 + .5) * SH + SH, int(u * 8 + .5) * SH:int(u * 8 + .5) * SH + SH]
    A, H = [C(s, *cells[:2]) * (1 - mix) + C(s, *cells[2:]) * mix for s in 'AB']; L = lambda f: (A @ np.array(f[:3], 'f') + H[..., 0] * f[3])[..., None]; x = np.clip((H[..., 1:2] - .17) * 1.205, 0, 1); o = H[..., 2:3] * fade; cool = 1 - np.clip(7 * x, 0, 1); return np.concatenate([(L(sun) * np.array((3.3, 2.85, 2.35), 'f') + L(sky) * np.array((.55, .62, .72), 'f')) * np.array(smoke[:3], 'f') * o * cool + np.concatenate([x ** 3 * 14, x ** 3 * 4.2 + x ** 5 * 7.5, x ** 3 * .25 + x ** 5 * 2.6], -1) * fire * fade, o], -1)
def spot(q):
    from PIL import Image; n = q[0]; c = q[13:17]
    if n not in SHEETS: SHEETS[n] = np.asarray(Image.open(f'{I}/Textures/{n}.png').convert('RGBA').resize((128, 128)), 'f') / 255
    t = SHEETS[n]; a = t[..., 3:] * c[3]; return np.concatenate([t[..., :3] ** 2.2 * np.array(c[:3], 'f') * a, a], -1)
def quad(a, m, k, cam):
    h, w = a.shape[:2]; im = bpy.data.images.new(f'sp{k}', w, h, alpha=True, float_buffer=True); im.alpha_mode = 'CHANNEL_PACKED'; im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(a[::-1].astype('f').ravel()); N = new(f'sp{k}'); N.nt.nodes.clear(); t = N.n('TexImage', out=None); t.image = im; t.extension = 'EXTEND'; N.n('OutputMaterial', N.n('AddShader', N.n('Emission', t.outputs[0]), N.n('BsdfTransparent', N.ma('SUBTRACT', 1., t.outputs[1]))), out=None)
    me = bpy.data.meshes.new('q'); me.from_pydata([(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], [], [(0, 1, 2, 3)]); u = me.uv_layers.new(); [setattr(u.data[j], 'uv', c) for j, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; me.materials.append(N.m); o = bpy.data.objects.new('q', me); bpy.context.scene.collection.objects.link(o); o.matrix_world = place(m); o.location += (cam - o.location).normalized() * .01 * (k % 50); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False; return o
TROOPS = {}
def man(q):
    """A soldier exactly as FLMen.cpp poses him: q is [doing, nation, x, y, z, yaw, since, stride, seed, launcher, 19 parts of 7 numbers]."""
    code = ('us', 'uk', 'ru', 'cn')[q[1]] + str(q[8] // 3 % 2)
    if code not in TROOPS:
        d = np.load(f'{WORK}/../mo/troop_{code}.npz'); TROOPS[code] = {k: d[k] for k in d}; me = bpy.data.meshes.new('M_' + code); f = d['f']; me.from_pydata(d['co'].tolist(), [], f.tolist()); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', d['uv']); me.materials.append(paint('Troop_' + code)); me.shade_smooth(); TROOPS[code]['me'] = me
    d = TROOPS[code]; B_ = np.array(q[10], float).reshape(19, 7); Q = B_[:, :4] * [-1, 1, -1, 1]; P = B_[:, 4:] * [.01, -.01, .01]; co, w = d['co'].astype(float), d['w'].astype(float); out = np.zeros_like(co); at = Matrix.Translation((q[2] / 100, -q[3] / 100, q[4] / 100)) @ Matrix.Rotation(math.radians(-q[5]), 4, 'Z'); L = []
    for i in range(18): M = np.array(Quaternion((Q[i][3], *Q[i][:3])).to_matrix()); out += w[:, i:i + 1] * ((co - d['joints'][i]) @ M.T + P[i])
    me = d['me'].copy(); me.vertices.foreach_set('co', out.astype('f').ravel()); me.update(); o = bpy.data.objects.new('man', me); bpy.context.scene.collection.objects.link(o); o.matrix_world = at; g = bpy.data.objects.new('gun', mesh(('Launcher_' if q[9] else 'Rifle_') + code[:2])); bpy.context.scene.collection.objects.link(g); g.matrix_world = at @ Matrix.Translation(P[18]) @ Quaternion((Q[18][3], *Q[18][:3])).to_matrix().to_4x4(); return [o, g]
def shots(src, out):
    bpy.ops.wm.open_mainfile(filepath=WORK + '/theatre.blend'); sc = bpy.context.scene; cam = sc.camera; cd = cam.data; r = sc.render; r.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('SPP', 12)); sc.cycles.use_denoising = True; sc.cycles.max_bounces = 3; sc.cycles.transparent_max_bounces = 220; r.resolution_x, r.resolution_y = [int(q) for q in os.environ.get('RES', '1200x502').split('x')]; r.threads_mode = 'FIXED'; r.threads = int(os.environ.get('THREADS', 4)); r.use_persistent_data = True
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(os.environ.get('EXP', '.45'))
    for i, fr in enumerate(json.load(open(src))):
        cam.location = B(fr['cam']); cam.rotation_euler = (B(fr['look']) - cam.location).to_track_quat('-Z', 'Y').to_euler(); cd.angle = math.radians(fr['fov']); tmp = grass(cam.location) if fr.get('grass', 1) else []
        for p in fr.get('parts', ()):
            n, char = p[0][3:], p[1]; o = bpy.data.objects.new(n, mesh(n)); sc.collection.objects.link(o); o.matrix_world = place(p[2:]); tmp.append(o)
            if char > .05: o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = paint(owner(n), char)
        for q in fr.get('men', ()): tmp += man(q)
        tmp += [quad(film(q), q[1:13], k, cam.location) for k, q in enumerate(fr.get('films', ()))] + [quad(spot(q), q[1:13], 1000 + k, cam.location) for k, q in enumerate(fr.get('sprites', ())) if q[0] != 'T_Scorch']
        for m in list(bpy.data.materials):
            if m.name[:2] != 'sp' and m.use_nodes and not m.get('air'): m['air'] = 1; Nodes(m).air()
        r.filepath = f'{out}_{i}.png'; bpy.ops.render.render(write_still=True)
        for o in tmp: bpy.data.objects.remove(o)
        for L in (bpy.data.materials, bpy.data.images): [L.remove(m) for m in list(L) if m.name.startswith('sp')]
if WHAT == 'stage': stage()
else: shots(*sys.argv[3:5])
