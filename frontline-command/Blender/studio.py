"""Look-dev render of one model: python studio.py tank out.png [olive|sand|grey] [samples]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit; from kit import *; import vehicles as V; from abrams import abrams, TAN; from t90 import t90, GREEN; from carriers import IFV; from jets import AIR; from armour import ARMOUR; from launchers import LAUNCH; from helicopters import HELI; V.ALL.update(abrams=abrams, t90=t90, **{q: (lambda p, f=f: f()) for q, f in IFV.items()}, **{q: (lambda p, f=f: f().k.join()) for q, f in AIR.items()}, **{q: (lambda p, f=f[0]: f()) for q, f in ARMOUR.items()}, **{q: (lambda p, f=f[0]: f().k.join()) for q, f in LAUNCH.items()}, **{q: (lambda p, f=f: f().k.join()) for q, f in HELI.items()}); V.TAN, V.GREEN = TAN, GREEN
n, out = sys.argv[1:3]; pal = {'olive': V.OLIVE, 'sand': V.SAND, 'grey': V.GREY, 'tan': V.TAN, 'green': V.GREEN}[sys.argv[3] if len(sys.argv) > 3 else 'olive']
kit.reset(); o = V.ALL[n](pal); sc = bpy.context.scene; print(n, len(o.data.polygons), 'faces')
air = n in ('jet', 'helicopter', 'drone', 'bomber', *AIR); ex = max(o.dimensions)
f = Kit('floor'); f.box((200, 200, .1), (0, 0, -.05 - (2.5 if air and n != 'helicopter' else 0)), simple('Floor', (.10, .09, .075), .8, noise=.35, nscale=1.2, bump=.5), bevel=0)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.32, .42, .60, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .35
def light(kind, loc, e, size, col):
    l = bpy.data.lights.new('l', kind); l.energy = e; l.color = col; ob = bpy.data.objects.new('l', l); sc.collection.objects.link(ob); ob.location = loc; ob.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if kind == 'AREA': l.size = size
    else: l.angle = R(size)
light('SUN', (-1.5, -8, 6.5), 6.5, 1.5, (1, .86, .68)); light('AREA', (ex * 1.1, -ex * .3, ex * .8), 22 * ex * ex, ex, (.62, .78, 1)); light('AREA', (-ex * .7, ex * 1.1, ex * .7), 40 * ex * ex, ex * .5, (1, .62, .34))
cam = bpy.data.cameras.new('c'); cam.lens = 62; c = bpy.data.objects.new('c', cam); sc.collection.objects.link(c); sc.camera = c; t = Vector((ex * .04, 0, o.dimensions.z * .42 if not air else .4 if n != 'helicopter' else 2))
c.location = t + Vector((1.25, -1.05, .62 if not air else .85)).normalized() * ex * 1.75; c.rotation_euler = (t - c.location).to_track_quat('-Z', 'Y').to_euler(); cam.dof.use_dof = True; cam.dof.focus_distance = (t - c.location).length; cam.dof.aperture_fstop = .9
r = sc.render; r.engine = 'CYCLES'; sc.cycles.samples = int(sys.argv[4]) if len(sys.argv) > 4 else 48; sc.cycles.use_denoising = True; r.resolution_x, r.resolution_y = map(int, os.environ.get('RES', '1280x720').split('x')); r.threads_mode = 'FIXED'; r.threads = int(os.environ.get('THREADS', 4)); sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .1; r.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)
