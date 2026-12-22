"""Loads the exported game files back and renders them, to prove the FBX and textures belong together.
python check_export.py out.png Name:x:y:scale ..."""
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import kit; from kit import *
I = os.path.join(HERE, '..', 'Unreal', 'Import'); kit.reset(); sc = bpy.context.scene
for a in sys.argv[2:]:
    n, x, y, s = a.split(':'); old = set(sc.objects); bpy.ops.import_scene.fbx(filepath=f'{I}/Meshes/SM_{n}.fbx'); o = (set(sc.objects) - old).pop(); m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; b = next(q for q in nt.nodes if q.type == 'BSDF_PRINCIPLED')
    def tex(suf): t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.abspath(f'{I}/Textures/T_{n}_{suf}.jpg')); t.image.colorspace_settings.name = 'sRGB' if suf == 'BC' else 'Non-Color'; return t.outputs[0]
    nt.links.new(tex('BC'), b.inputs['Base Color']); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tex('M'), sp.inputs[0]); nt.links.new(sp.outputs[1], b.inputs['Roughness']); nt.links.new(sp.outputs[2], b.inputs['Metallic'])
    if os.path.exists(f'{I}/Textures/T_{n}_N.jpg'):
        # DirectX normals: flip green back for Blender
        c = nt.nodes.new('ShaderNodeSeparateColor'); j = nt.nodes.new('ShaderNodeCombineColor'); v = nt.nodes.new('ShaderNodeMath'); v.operation = 'SUBTRACT'; v.inputs[0].default_value = 1; nt.links.new(tex('N'), c.inputs[0]); nt.links.new(c.outputs[0], j.inputs[0]); nt.links.new(c.outputs[1], v.inputs[1]); nt.links.new(v.outputs[0], j.inputs[1]); nt.links.new(c.outputs[2], j.inputs[2]); q = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(j.outputs[0], q.inputs[1]); nt.links.new(q.outputs[0], b.inputs['Normal'])
    o.data.materials.clear(); o.data.materials.append(m); o.location = (float(x), float(y), .16 if float(s) < 1 else 0); o.scale = [v * float(s) for v in o.scale]
w = bpy.data.worlds.new('w'); sc.world = w; w.node_tree.nodes['Background'].inputs[0].default_value = (.45, .5, .6, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .6
l = bpy.data.lights.new('s', 'SUN'); l.energy = 4.5; l.angle = .02; l.color = (1, .82, .6); s = bpy.data.objects.new('s', l); sc.collection.objects.link(s); s.rotation_euler = Vector((9, -6.5, -6)).to_track_quat('-Z', 'Y').to_euler()
cd = bpy.data.cameras.new('c'); cd.lens = 30; cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam; cam.location = (0, -7.2, 4.6); cam.rotation_euler = (Vector((0, -.6, .2)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
r = sc.render; r.engine = 'CYCLES'; sc.cycles.samples = 10; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 3; r.resolution_x, r.resolution_y = 1280, 720; r.threads_mode = 'FIXED'; r.threads = int(os.environ.get('THREADS', 4)); r.filepath = os.path.abspath(sys.argv[1]); bpy.ops.render.render(write_still=True)
