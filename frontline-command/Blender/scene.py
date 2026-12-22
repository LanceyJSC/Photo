"""Composes the full game table: python scene.py <assets.blend> out.png [width] [samples]"""
import sys, os, json; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import kit; from kit import *; import table as T
lib, out = sys.argv[1:3]; WID = int(sys.argv[3]) if len(sys.argv) > 3 else 960; SPP = int(sys.argv[4]) if len(sys.argv) > 4 else 16
kit.reset(); sc = bpy.context.scene
with bpy.data.libraries.load(lib) as (a, b): b.meshes = [m for m in a.meshes if m.startswith('SM_')]
M = {m.name[3:]: m for m in b.meshes}
def put(mesh, x, y, z=None, rot=0, s=1., tilt=(0, 0)):
    o = bpy.data.objects.new(mesh.name, mesh); sc.collection.objects.link(o); o.location = (x, y, T.height(x, y) if z is None else z); o.rotation_euler = (R(tilt[0]), R(tilt[1]), R(rot)); o.scale = (s,) * 3; return o
T.battlefield(); T.table()
def unit(slot, lane, art, short, nat, op, atk, df, model, rot, s=.86, z=None, squad=False, who=0):
    x = (slot - 2) * T.SLOT; y = (lane - 1) * T.LANE; side = 1 if who == 0 else -1
    p = T.plate(dict(art=art, short=short, nat=nat, op=op, atk=atk, **{'def': df})); p.location = (x, y - .80, .20); p.rotation_euler = (R(26), 0, 0); p.scale = (.84,) * 3
    if squad:
        rnd = random.Random(slot * 7 + lane)
        for i, (dx, dy, r) in enumerate(((-.42, .28, 8), (-.05, .46, -12), (.36, .24, 15), (.12, .10, -4))): put(M['Soldier'], x + dx, y + dy, rot=r + (0 if who else 180), s=1.45)
        put(M['BagsA' if slot % 2 else 'BagsB'], x + .05, y + .42, rot=rot, s=1.25)
    else: put(M[model], x, y + .34, z=z, rot=rot, s=s * 1.2)
import random
U, G = 1, 0   # who: 0 = you, 1 = enemy
unit(0, 0, 'us_abrams', 'Abrams', 'us', 2, 5, 7, 'Abrams', 52); unit(1, 0, 'us_f16', 'F-16C', 'us', 1, 3, 3, 'F16', 62, z=.82, s=.95); unit(3, 0, 'us_himars', 'HIMARS', 'us', 2, 4, 3, 'HIMARS', 128, s=.95); unit(4, 0, 'apache', 'Apache', 'us', 2, 4, 3, 'Apache', 118, z=.62, s=.95)
unit(1, 1, 'us_bradley', 'Bradley', 'us', 1, 3, 3, 'IFV', 60, s=.9); unit(2, 1, 'us_marines', 'Marines', 'us', 1, 1, 3, None, 100, squad=True); unit(3, 1, 'us_rangers', 'Rangers', 'us', 1, 2, 2, None, 80, squad=True)
unit(0, 2, 'ru_ka52', 'Ka-52', 'ru', 2, 4, 3, 'Hind', -62, z=.62, s=.86, who=1); unit(1, 2, 'ru_t90', 'T-90M', 'ru', 2, 4, 5, 'T90', -60, who=1); unit(3, 2, 'ru_msta', 'Msta-S', 'ru', 1, 2, 3, 'Howitzer', -118, s=.84, who=1); unit(4, 2, 'ru_su35', 'Su-35S', 'ru', 1, 3, 4, 'Su35', -122, z=.82, s=.85, who=1)
for nat, y, hp, flip in (('us', -T.LANE, 20, 0), ('ru', T.LANE, 16, 0)):
    h = T.hq(nat); h.location = (0, y + .18, T.height(0, y + .2) - .02); h.scale = (.80,) * 3; k = T.Piece('HQPlate'); k.rounded(1.30, .46, .08, 0, .08, T.FRAME()); k.rounded(1.30, .46, .08, .07, .11, T.BRASS(), hole=(1.20, .36), bevel=.006); k.box((1.18, .34, .03), (0, 0, .085), T.nation(nat), bevel=.006)
    k.text('HQ', .22, (-.32, 0, .105), T.IVORY(), depth=.008); k.badge('def', hp, (.36, 0, .10), .27); q = k.join(); q.location = (0, y - .66, .22); q.rotation_euler = (R(26), 0, 0)
# dressing
for n, x, y, r, s in (('BagLine2', -3.6, -1.18, 4, 1), ('BagLine', -1.2, -1.22, -3, 1), ('BagLine2', 1.3, -1.2, 2, .9), ('BagLine', 3.7, -1.18, 5, 1), ('BagLine2', -3.4, 1.2, 182, 1), ('BagLine', -.9, 1.22, 177, 1), ('BagLine2', 1.6, 1.2, 180, .9), ('BagLine', 4.0, 1.2, 183, 1), ('Watchtower', -6.2, -1.3, 20, .9), ('Watchtower', 6.25, 1.5, 200, .9), ('Crate', -3.55, -2.0, 30, 1), ('Crate', -3.45, -1.8, -15, 1), ('Crate', 3.6, -3.3, 70, 1), ('Jerrycan', 3.75, -2.2, 20, .7), ('Jerrycan', 3.88, -2.18, -20, .7), ('Crate', -3.6, 3.1, 10, 1), ('Wire', -5, .02, 0, 1), ('Wire', 5.1, .05, 6, 1)): put(M[n], x, y, rot=r, s=s)
put(M['Radio'], -8.35, .9, -.57, 100, 1.5); put(M['Crate'], 8.7, 2.2, -.57, 75, 4.2); put(M['Jerrycan'], 8.6, .1, -.57, 110, 3.6)
# camera, with your hand of cards held in front of it
cd = bpy.data.cameras.new('Cam'); cam = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.lens = 40; cam.location = (0, -11.4, 14.2); tgt = Vector((0, -1.12, 0)); cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler(); bpy.context.view_layer.update()
HAND = [dict(nat='us', name='M1A2 Abrams', type='Tank', cost=6, op=2, atk=5, text='Heavy Armor 1', art='us_abrams', **{'def': 7}), dict(nat='us', name='Javelin Team', type='Infantry', cost=3, op=1, atk=2, text='Deploy: deal 3 damage to an enemy tank.', art='us_javelin', **{'def': 2}), dict(nat='us', name='F-35A Lightning II', type='Fighter', cost=6, op=2, atk=4, text='Smokescreen', art='us_f35', **{'def': 4}), dict(nat='us', name='Tomahawk Strike', type='Order', cost=4, text='Deal 4 damage to an enemy unit or HQ.', art='us_tomahawk'), dict(nat='us', name='MQ-9 Reaper', type='Bomber', cost=3, op=1, atk=2, text='Smokescreen. Deploy: draw a card.', art='us_reaper', **{'def': 2})]
D = 7.2; hw = D * 18 / 40; hh = hw * 9 / 16
for i, c in enumerate(HAND):
    a = i - 2; o = T.card(c); o.matrix_world = cam.matrix_world @ Matrix.Translation((a * .80, -hh + .20 - .035 * a * a, -D + a * .035)) @ Matrix.Rotation(R(-4.2 * a), 4, 'Z') @ Matrix.Rotation(R(-6), 4, 'X') @ Matrix.Scale(.60, 4)
# light: warm low key, cool window fill, practical lamp glow over the table
w = bpy.data.worlds.new('W'); sc.world = w; w.node_tree.nodes['Background'].inputs[0].default_value = (.16, .22, .34, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .32
def light(kind, loc, to, e, size, col, sy=None):
    l = bpy.data.lights.new('L', kind); l.energy = e; l.color = col; o = bpy.data.objects.new('L', l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if kind == 'SUN': l.angle = R(size)
    elif kind == 'AREA': l.size = size; (setattr(l, 'shape', 'RECTANGLE'), setattr(l, 'size_y', sy)) if sy else None
    elif kind == 'SPOT': l.spot_size = R(size); l.spot_blend = .8; l.shadow_soft_size = .5
    return o
light('SPOT', (-9, 7.5, 9.5), (.5, 0, 0), 14500, 78, (1, .68, .38)); light('AREA', (9, 6, 8), (0, 0, 0), 800, 5, (.42, .62, 1)); light('AREA', (0, -5, 13), (0, 0, 0), 560, 8, (1, .90, .76)); light('AREA', (0, -13, 9.5), tuple(cam.matrix_world @ Vector((0, -hh, -D))), 210, 5, (1, .93, .84))
for x, y in ((-6.0, -.1), (5.9, .2), (-6.0, 3.25), (2.3, 1.35)):   # small fires in the ruins
    l = light('POINT', (x, y, .5), (x, y, 0), 38, 0, (1, .36, .08)); l.data.shadow_soft_size = .12; k = Kit('Fire'); f = simple('Fire', (1., .30, .04), .8, emit=16.)
    for i in range(9): a = i * 2.4; k.cyl(.035, .16 + .05 * (i % 3), (x + .06 * math.cos(a), y + .06 * math.sin(a), T.height(x, y) + .11), f, rot=(8 * math.cos(a), 8 * math.sin(a), 0), r2=.002, n=7, bevel=0)
    k.join()
cd.dof.use_dof = True; cd.dof.focus_distance = 16.6; cd.dof.aperture_fstop = 9
r = sc.render; r.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; r.resolution_x, r.resolution_y = WID, WID * 9 // 16; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .35
r.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True); print('INFO tris', sum(len(o.data.polygons) for o in sc.objects if o.type == 'MESH'))
