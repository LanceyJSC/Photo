"""Fight view: the camera drops to ground level and the units rise from their cards. python fight.py out.png [width] [samples]"""
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import kit; from kit import *; import battlefield as T, vehicles as V, random; from abrams import abrams
out = sys.argv[1]; WID = int(sys.argv[2]) if len(sys.argv) > 2 else 960; SPP = int(sys.argv[3]) if len(sys.argv) > 3 else 12
kit.reset(); sc = bpy.context.scene; T.battlefield(); M = 1 / 4   # vehicles are in metres, the battlefield is 4 m per unit
def place(c, x, y): p = T.plate(c, 2.02, 1.72); p.location = (x, y, T.height(x, y) + .10); return p
def light(kind, loc, to, e, size, col):
    l = bpy.data.lights.new('L', kind); l.energy = e; l.color = col; o = bpy.data.objects.new('L', l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if kind == 'SUN': l.angle = R(size)
    elif kind == 'POINT': l.shadow_soft_size = size
    return o
A, B = Vector((-1.2, -2.45, 0)), Vector((1.6, 3.4, 0)); h = math.degrees(math.atan2(B.y - A.y, B.x - A.x))
place(dict(art='us_abrams', short='Abrams', nat='us', op=2, atk=5, **{'def': 7}), A.x, A.y); place(dict(art='ru_t90', short='T-90M', nat='ru', op=2, atk=4, **{'def': 5}), B.x, B.y)
t = abrams(); t.scale = (M,) * 3; t.location = (A.x, A.y, T.height(A.x, A.y) + .24); t.rotation_euler = (R(1.5), R(-2.5), R(h)); e = V.tank(V.OLIVE); e.scale = (M,) * 3; e.location = (B.x, B.y, T.height(B.x, B.y) + .22); e.rotation_euler.z = R(h + 176)
bpy.context.view_layer.update(); mz = t.matrix_world @ Vector((5.85, 0, 1.98)); d = (t.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized(); q = d.to_track_quat('Z', 'Y')
# muzzle flash: layered flame petals, sparks and a hard light
k = Kit('Flash'); rnd = random.Random(3); f1 = simple('FlashCore', (1., .72, .32), .5, emit=60.); f2 = simple('FlashFlame', (1., .32, .06), .5, emit=14.)
for i in range(34):
    a = i * 2.399; sp = rnd.uniform(.04, .42); v = (d + q @ Vector((math.cos(a) * sp, math.sin(a) * sp, 0))).normalized(); L = rnd.uniform(.30, .85) * (1.15 - sp); k.rod(mz + v * .02, mz + v * L * .45, .022, f2 if sp > .2 else f1, r2=.05 if sp > .2 else .07, n=10); k.rod(mz + v * L * .45, mz + v * L, .05 if sp > .2 else .07, f2 if sp > .2 else f1, r2=.003, n=10)
for i in range(70): v = (d + Vector((rnd.uniform(-.5, .5), rnd.uniform(-.5, .5), rnd.uniform(-.3, .45)))).normalized(); s = rnd.uniform(.5, 1.7); k.rod(mz + v * s, mz + v * (s + rnd.uniform(.03, .10)), .0035, f1, n=5)
k.join(); light('POINT', mz + d * .35, mz, 420, .12, (1, .55, .20))
for i, (x, y, hh, wd) in enumerate(((-7.4, 1.5, 7, 2.6), (8.1, 1.2, 8, 2.8), (5.6, 8.2, 12, 4.5), (-2.4, 14.4, 15, 6), (-14, 21, 18, 7), (15, 26, 20, 9), (3.5, 30, 22, 9))): T.smoke(x, y + .3, hh, wd, seed=i + 1, a=.9)
T.haze([9, 13, 18, 24, 31, 40], col=(.80, .56, .38), a=.13)
for x, y in ((-7.5, 1.3), (8., 1.), (5.6, 7.8), (-2.5, 13.8)): light('POINT', (x, y, .7), (x, y, 0), 110, .2, (1, .36, .08))
# low sun behind the enemy, dusk sky
w = bpy.data.worlds.new('W'); sc.world = w; nt = w.node_tree; bg = nt.nodes['Background']; tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sx.inputs[0]); r = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(sx.outputs[2], r.inputs[0]); E = r.color_ramp.elements
E[0].position = .0; E[0].color = (1., .50, .20, 1); E[1].position = .55; E[1].color = (.10, .15, .27, 1); m = E.new(.12); m.color = (.62, .38, .27, 1); m = E.new(.28); m.color = (.24, .25, .33, 1); nt.links.new(r.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .75
light('SUN', (-7, 5.5, 3.0), (0, 0, 0), 5.5, 1., (1, .62, .34)); l = light('AREA', (1.5, -7, 3), t.location, 60, 0, (.60, .74, 1)); l.data.size = 3
cd = bpy.data.cameras.new('Cam'); cam = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.lens = 28; cam.location = (.55, -6.0, 1.75); g = Vector((.10, -1.0, .50)); cam.rotation_euler = (g - cam.location).to_track_quat('-Z', 'Y').to_euler(); cd.dof.use_dof = True; cd.dof.focus_distance = (t.location - cam.location).length; cd.dof.aperture_fstop = 2.2
r = sc.render; r.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4; sc.cycles.transparent_max_bounces = 24; r.resolution_x, r.resolution_y = WID, WID * 9 // 16; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .3; r.threads_mode = 'FIXED'; r.threads = int(os.environ.get('THREADS', 4)); r.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)
