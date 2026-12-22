"""Contact renders for judging downloaded models: python preview.py outdir a.glb b.glb ..."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit, time; from kit import *
out, files = sys.argv[1], sys.argv[2:]
def bounds(obs):
    p = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]; return Vector(map(min, *p)), Vector(map(max, *p))
for f in files:
    try:
        kit.reset(); n = os.path.basename(f)[:-4]; bpy.ops.import_scene.gltf(filepath=f); bpy.context.view_layer.update(); sc = bpy.context.scene
        ms = [o for o in sc.objects if o.type == 'MESH']; a, b = bounds(ms); c, e = (a + b) / 2, (b - a).length
        bpy.ops.mesh.primitive_plane_add(size=e * 30, location=(c.x, c.y, a.z)); bpy.context.object.data.materials.append(simple('F', (.16, .15, .14), .8))
        w = bpy.data.worlds.new('w'); sc.world = w; w.node_tree.nodes['Background'].inputs[0].default_value = (.5, .6, .75, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .6
        l = bpy.data.lights.new('s', 'SUN'); l.energy = 4.5; l.angle = .03; l.color = (1, .9, .76); s = bpy.data.objects.new('s', l); sc.collection.objects.link(s); s.rotation_euler = (R(50), 0, R(20))
        cd = bpy.data.cameras.new('c'); cd.lens = 60; cd.clip_end = e * 50; cd.clip_start = e * .001; cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam; cam.location = c + Vector((1.1, -1.2, .75)).normalized() * e * 1.75; cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
        r = sc.render; r.engine = 'CYCLES'; r.threads_mode = 'FIXED'; r.threads = 2; sc.cycles.samples = 12; sc.cycles.use_denoising = True; r.resolution_x, r.resolution_y = 480, 320; r.filepath = os.path.abspath(f'{out}/{n}.png'); bpy.ops.render.render(write_still=True)
        print('INFO', n, len(ms), 'objs', sum(len(o.data.polygons) for o in ms), 'polys', len(bpy.data.images), 'tex', tuple(round(x, 2) for x in b - a))
    except Exception as ex: print('INFO', f, 'FAILED', ex)
