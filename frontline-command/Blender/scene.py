"""Composes the board view: python scene.py out.png [width] [samples]"""
import sys, os, json; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import kit; from kit import *; import battlefield as T
out = sys.argv[1]; WID = int(sys.argv[2]) if len(sys.argv) > 2 else 960; SPP = int(sys.argv[3]) if len(sys.argv) > 3 else 16
import random
kit.reset(); sc = bpy.context.scene; T.battlefield()
def unit(slot, lane, art, short, nat, op, atk, df):
    """A unit on the board is its photo card. The 3D model only appears when it fights (see fight.py)."""
    x = (slot - 2) * T.SLOT; y = (lane - 1) * T.LANE; p = T.plate(dict(art=art, short=short, nat=nat, op=op, atk=atk, **{'def': df}), 2.02, 1.72); p.location = (x, y, .16); p.rotation_euler = (R(7), 0, 0); return p
unit(0, 0, 'us_abrams', 'Abrams', 'us', 2, 5, 7); unit(1, 0, 'us_f16', 'F-16C', 'us', 1, 3, 3); unit(3, 0, 'us_himars', 'HIMARS', 'us', 2, 4, 3); unit(4, 0, 'apache', 'Apache', 'us', 2, 4, 3)
unit(1, 1, 'us_bradley', 'Bradley', 'us', 1, 3, 3); unit(2, 1, 'us_marines', 'Marines', 'us', 1, 1, 3); unit(3, 1, 'us_rangers', 'Rangers', 'us', 1, 2, 2)
unit(0, 2, 'ru_ka52', 'Ka-52', 'ru', 2, 4, 3); unit(1, 2, 'ru_t90', 'T-90M', 'ru', 2, 4, 5); unit(3, 2, 'ru_msta', 'Msta-S', 'ru', 1, 2, 3); unit(4, 2, 'ru_su35', 'Su-35S', 'ru', 1, 3, 4)
for nat, y, hp in (('us', -T.LANE, 20), ('ru', T.LANE, 16)):
    h = T.hq(nat); h.location = (0, y + .22, T.height(0, y + .2) - .02); h.scale = (.86,) * 3; k = T.Piece('HQPlate'); k.rounded(1.30, .46, .08, 0, .08, T.FRAME()); k.rounded(1.30, .46, .08, .07, .11, T.BRASS(), hole=(1.20, .36), bevel=.006); k.box((1.18, .34, .03), (0, 0, .085), T.nation(nat), bevel=.006)
    k.text('HQ', .22, (-.32, 0, .105), T.IVORY(), depth=.008); k.badge('def', hp, (.36, 0, .10), .27); q = k.join(); q.location = (0, y - .66, .22); q.rotation_euler = (R(26), 0, 0)
# camera, with your hand of cards held in front of it
cd = bpy.data.cameras.new('Cam'); cam = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.lens = 30; cam.location = (0, -9.2, 10.4); tgt = Vector((0, -.45, 0)); cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler(); bpy.context.view_layer.update()
HAND = [dict(nat='us', name='M1A2 Abrams', type='Tank', cost=6, op=2, atk=5, text='Heavy Armor 1', art='us_abrams', **{'def': 7}), dict(nat='us', name='Javelin Team', type='Infantry', cost=3, op=1, atk=2, text='Deploy: deal 3 damage to an enemy tank.', art='us_javelin', **{'def': 2}), dict(nat='us', name='F-35A Lightning II', type='Fighter', cost=6, op=2, atk=4, text='Smokescreen', art='us_f35', **{'def': 4}), dict(nat='us', name='Tomahawk Strike', type='Order', cost=4, text='Deal 4 damage to an enemy unit or HQ.', art='us_tomahawk'), dict(nat='us', name='MQ-9 Reaper', type='Bomber', cost=3, op=1, atk=2, text='Smokescreen. Deploy: draw a card.', art='us_reaper', **{'def': 2})]
D = 5.6; hw = D * 18 / 30; hh = hw * 9 / 16
for i, c in enumerate(HAND):
    a = i - 2; o = T.card(c); o.matrix_world = cam.matrix_world @ Matrix.Translation((a * .82, -hh + .10 - .035 * a * a, -D + a * .035)) @ Matrix.Rotation(R(-4.2 * a), 4, 'Z') @ Matrix.Rotation(R(-6), 4, 'X') @ Matrix.Scale(.60, 4)
P = lambda o, x, y, s, d=.0: setattr(o, 'matrix_world', cam.matrix_world @ Matrix.Translation((x, y, -D + d)) @ Matrix.Scale(s, 4))   # pin to the screen
k = T.Piece('Kredits'); k.badge('cost', 7, (0, 0, 0), .34); [k.cyl(.075, .05, (.55 + i * .19, 0, .03), T.GOLD() if i < 7 else T.FRAME(), n=6, bevel=.01) for i in range(8)]; P(k.join(), -hw + .42, -hh + .40, .8)
k = T.Piece('EndTurn'); k.cyl(.50, .09, (0, 0, .03), T.FRAME(), n=48, bevel=.02); k.cyl(.45, .06, (0, 0, .07), T.BRASS(), n=48, bevel=.015); k.cyl(.40, .07, (0, 0, .10), simple('Btn', (.60, .13, .02), .35, .3), n=48, bevel=.03); k.text('END', .24, (0, .10, .145), T.IVORY(), weight='ExtraBold'); k.text('TURN', .24, (0, -.11, .145), T.IVORY(), weight='ExtraBold'); P(k.join(), hw - .52, -hh + .52, .85)
# late-afternoon battlefield light, smoke and haze
w = bpy.data.worlds.new('W'); sc.world = w; w.node_tree.nodes['Background'].inputs[0].default_value = (.36, .43, .56, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .42
def light(kind, loc, to, e, size, col):
    l = bpy.data.lights.new('L', kind); l.energy = e; l.color = col; o = bpy.data.objects.new('L', l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if kind == 'SUN': l.angle = R(size)
    elif kind == 'AREA': l.size = size
    return o
light('SUN', (-9, 5.5, 6.2), (0, 0, 0), 5.2, 1.2, (1, .74, .48)); light('AREA', (0, -10.5, 8.4), tuple(cam.matrix_world @ Vector((0, -hh, -D))), 110, 4, (1, .93, .84))
for i, (x, y, h, wd) in enumerate(((-7.4, 1.5, 7, 2.6), (8.1, 1.2, 8, 2.8), (5.6, 8.2, 12, 4.5), (-2.4, 14.4, 15, 6), (-14, 11, 14, 5), (15, 16, 16, 7))): T.smoke(x, y + .3, h, wd, seed=i + 1, a=.8 if i > 1 else .6)
T.haze([7, 10, 13.5, 17.5, 22, 28, 35])
for x, y in ((-7.5, 1.3), (8., 1.), (5.6, 7.8), (-2.5, 13.8)):   # fires in the ruins
    l = light('POINT', (x, y, .7), (x, y, 0), 90, 0, (1, .36, .08)); l.data.shadow_soft_size = .2; k = Kit('Fire'); f = simple('Fire', (1., .30, .04), .8, emit=16.)
    for i in range(14): a = i * 2.4; q = .05 + .02 * i; k.cyl(.07, .30 + .12 * (i % 3), (x + q * math.cos(a), y + q * math.sin(a), T.height(x, y) + .16), f, rot=(9 * math.cos(a), 9 * math.sin(a), 0), r2=.003, n=7, bevel=0)
    k.join()
r = sc.render; r.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.cycles.transparent_max_bounces = 24; r.resolution_x, r.resolution_y = WID, WID * 9 // 16; r.threads_mode = 'FIXED'; r.threads = int(os.environ.get('THREADS', 4)); sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .35
r.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True); print('INFO tris', sum(len(o.data.polygons) for o in sc.objects if o.type == 'MESH'))
