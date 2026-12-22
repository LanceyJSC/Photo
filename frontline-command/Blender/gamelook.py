"""Renders what the game really gets: the exported model with its baked textures, in daylight.
python gamelook.py out.png <width>x<height> <yaw> <distance> <look height> <Model[:x:y:yaw] ...>   (a vehicle's moving parts come along)"""
import sys, os, glob; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from kit import *; import kit; I = H + '/../Unreal/Import'; DATA = H + '/../Unreal/Content/Data'
out, res, yaw, dist, h, *models = sys.argv[1:]; kit.reset(); sc = bpy.context.scene
def tex(nt, f, col): t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f, check_existing=True); t.image.colorspace_settings.name = 'sRGB' if col else 'Non-Color'; return t.outputs[0]
def mat(n):
    if n in bpy.data.materials: return bpy.data.materials[n]
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; b = next(q for q in nt.nodes if q.type == 'BSDF_PRINCIPLED'); L = nt.links.new; X = nt.nodes.new; T = f'{I}/Textures/T_{n}_'; L(tex(nt, T + 'BC.jpg', 1), b.inputs['Base Color']); s = X('ShaderNodeSeparateColor'); L(tex(nt, T + 'M.jpg', 0), s.inputs[0]); L(s.outputs[1], b.inputs['Roughness']); L(s.outputs[2], b.inputs['Metallic'])
    if os.path.exists(f'{I}/Detail/{n}.txt'):   # the fine detail layer, as in Unreal's M_Baked
        k, much = [float(v) for v in open(f'{I}/Detail/{n}.txt').read().split()]; u = X('ShaderNodeUVMap'); mp = X('ShaderNodeMapping'); mp.inputs[3].default_value = (k,) * 3; L(u.outputs[0], mp.inputs[0]); t = X('ShaderNodeTexImage'); t.image = bpy.data.images.load(I + '/Textures/T_Detail_M.jpg', check_existing=True); t.image.colorspace_settings.name = 'Non-Color'; L(mp.outputs[0], t.inputs[0]); d = X('ShaderNodeSeparateColor'); L(t.outputs[0], d.inputs[0])
        def ma(op, a, b_): q = X('ShaderNodeMath'); q.operation = op; [L(v, q.inputs[i]) if hasattr(v, 'is_linked') else setattr(q.inputs[i], 'default_value', v) for i, v in enumerate((a, b_))]; return q.outputs[0]
        f = ma('ADD', 1., ma('MULTIPLY', much, ma('ADD', ma('MULTIPLY', d.outputs[0], .9), ma('SUBTRACT', ma('MULTIPLY', d.outputs[1], .45), .675)))); v = X('ShaderNodeVectorMath'); v.operation = 'SCALE'; L(b.inputs['Base Color'].links[0].from_socket, v.inputs[0]); L(f, v.inputs['Scale']); L(v.outputs[0], b.inputs['Base Color']); L(ma('ADD', s.outputs[1], ma('MULTIPLY', ma('SUBTRACT', .5, d.outputs[1]), .22)), b.inputs['Roughness'])
    if os.path.exists(T + 'N.jpg'): c = X('ShaderNodeSeparateColor'); L(tex(nt, T + 'N.jpg', 0), c.inputs[0]); j = X('ShaderNodeCombineColor'); v = X('ShaderNodeMath'); v.operation = 'SUBTRACT'; v.inputs[0].default_value = 1; L(c.outputs[1], v.inputs[1]); L(c.outputs[0], j.inputs[0]); L(v.outputs[0], j.inputs[1]); L(c.outputs[2], j.inputs[2]); q = X('ShaderNodeNormalMap'); L(j.outputs[0], q.inputs[1]); L(q.outputs[0], b.inputs['Normal'])
    return m
def load(n, M):
    old = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f'{I}/Meshes/SM_{n}.fbx'); o = (set(bpy.data.objects) - old).pop(); bpy.context.view_layer.update(); own = n if os.path.exists(f'{I}/Textures/T_{n}_BC.jpg') else n.rsplit('_', 1)[0]; o.data.materials.clear(); o.data.materials.append(mat(own)); o.matrix_world = M @ o.matrix_world; return o
for q in models:
    n, *a = q.split(':'); x, y, r = [float(v) for v in a] if a else (0, 0, 0); M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(R(r), 4, 'Z'); load(n, M); rig = f'{DATA}/rig_{n}.txt'
    if not os.path.exists(rig): continue
    piv = (0, 0, 0)
    for l in open(rig):
        w = l.split(); f = lambda i: float(w[i]) / 100
        if w[0] == 'turret': piv = (f(1), -f(2), f(3))
        elif w[0] == 'part': load(f'{n}_{w[1].capitalize()}', M @ Matrix.Translation(piv))
        elif w[0] == 'store': load(f'{n}_Store{w[1]}', M @ Matrix.Translation((f(2), -f(3), f(4))))
        elif w[0] == 'spin': load(f'{n}_{w[1]}', M @ Matrix.Translation((f(3), -f(4), f(5))))
        elif w[0] == 'wheel': load(f'{n}_Wheel{w[1]}', M @ Matrix.Translation((f(2), -f(3), f(4))) @ Matrix.Rotation(math.pi if w[6] == '-1' else 0, 4, 'Z'))
        elif w[0] == 'track':
            P = [(float(w[i]) / 100, float(w[i + 1]) / 100) for i in range(3, len(w), 2)]; N = int(w[2]); D = [0]; [D.append(D[-1] + math.dist(a, b)) for a, b in zip(P, P[1:])]; src = None; j = 0
            for i in range(N):
                d = i * D[-1] / N
                while D[j + 1] < d: j += 1
                (ax, az), (bx, bz) = P[j], P[j + 1]; t = (d - D[j]) / max(1e-6, D[j + 1] - D[j]); m = M @ Matrix.Translation((ax + (bx - ax) * t, -float(w[1]) / 100, az + (bz - az) * t)) @ Matrix.Rotation(-math.atan2(bz - az, bx - ax), 4, 'Y')
                if src is None: src = load(n + '_Link', Matrix()); base = src.matrix_world.copy(); src.matrix_world = m @ base
                else: o = bpy.data.objects.new('l', src.data); bpy.context.collection.objects.link(o); o.matrix_world = m @ base
bpy.ops.mesh.primitive_plane_add(size=400); g = bpy.context.object; g.data.materials.append(simple('G', (.13, .105, .075), .95, noise=.4, nscale=3, bump=.4))
w = bpy.data.worlds.new('w'); sc.world = w; nt = w.node_tree; e = nt.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(os.environ['SKY']); nt.links.new(e.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = .9
l = bpy.data.lights.new('s', 'SUN'); l.energy = 3.6; l.angle = .012; l.color = (1, .88, .72); s = bpy.data.objects.new('s', l); sc.collection.objects.link(s); s.rotation_euler = Vector((-6, -6, -6)).to_track_quat('-Z', 'Y').to_euler()
cd = bpy.data.cameras.new('c'); cd.lens = 60; cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam; h, dist = float(h), float(dist); a = R(float(yaw)); cam.location = (dist * math.cos(a), dist * math.sin(a), h + dist * float(os.environ.get('UP', .12))); cam.rotation_euler = (Vector((0, 0, h)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
r = sc.render; r.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('SPP', 24)); sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4; r.resolution_x, r.resolution_y = map(int, res.split('x')); r.threads_mode = 'FIXED'; r.threads = int(os.environ.get('THREADS', 4)); sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; r.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)
