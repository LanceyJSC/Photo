"""Each nation's field headquarters, in metres, facing -Y: python command.py <us|uk|ru|cn ...>. Goes into Unreal/Import as HQ_<nation> at the game's scale (4 m to a unit).
us: tan tent inside earth-filled barriers. uk: sandbagged watch post beside a box shelter. ru: log and earth bunker with a netted shelter. cn: concrete post and camouflaged command tent."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import random; from kit import *; import battlefield as T
class Post(Kit):
    def soft(s, n, mat, vs, fs, **k): s.mesh(vs, fs, mat, bevel=0, name=n, **k)
    def bags(s, runs, mats, seed=1, skip=None):
        """Stacked sandbags: runs of (x0, y0, x1, y1, rows, z)."""
        r = random.Random(seed); S = [([], []) for _ in mats]; P = ((-.5, .0), (-.46, .55), (-.30, .95), (.0, 1.), (.30, .95), (.46, .55), (.5, .0))
        for x0, y0, x1, y1, rows, z in runs:
            d = Vector((x1 - x0, y1 - y0, 0)); L = d.length; d.normalize(); yaw = math.atan2(d.y, d.x)
            for row in range(rows):
                t = .24 if row % 2 else 0
                while t < L + .05:
                    c = Vector((x0, y0, z + .065 + row * .118)) + d * t; t += .46
                    if skip and skip(c): continue
                    vs, fs = S[r.randrange(len(mats))]; k = len(vs); l, w, h = .52 * r.uniform(.93, 1.06), .30 * r.uniform(.92, 1.1), .165 * r.uniform(.9, 1.08); M = Matrix.Translation(c + Vector((r.uniform(-.015, .015), r.uniform(-.025, .025), 0))) @ Matrix.Rotation(yaw + r.uniform(-.07, .07), 4, 'Z') @ Matrix.Rotation(r.uniform(-.05, .05), 4, 'X'); sag = r.uniform(-.012, .012)
                    for a, b in P:
                        for i in range(8): q = math.pi * 2 * i / 8; cy, cz = math.cos(q), math.sin(q); vs.append(tuple(M @ Vector((a * l, .5 * w * max(b, .35) * math.copysign(abs(cy) ** .7, cy), .5 * h * max(b, .12) * math.copysign(abs(cz) ** .8, cz) + sag * a * a * 4))))
                    for j in range(6): fs += [(k + j * 8 + i, k + j * 8 + (i + 1) % 8, k + (j + 1) * 8 + (i + 1) % 8, k + (j + 1) * 8 + i) for i in range(8)]
                    fs += [tuple(k + i for i in range(8)), tuple(k + 48 + i for i in range(8))]
        for (vs, fs), m in zip(S, mats):
            if vs: s.soft('bags', m, vs, fs)
    def hesco(s, x0, y0, x1, y1, h, seed=3, z=0):
        """A row of wire baskets lined with cloth and filled with earth; the cloth bulges between the wires."""
        r = random.Random(seed); d = Vector((x1 - x0, y1 - y0, 0)); n = max(1, round(d.length / 1.0)); w = d.length / n; d.normalize(); yaw = math.degrees(math.atan2(d.y, d.x)); cloth, soil, wire = MESH(), EARTH(), STEEL(); e = Vector((-d.y, d.x, 0))
        for i in range(n):
            c = Vector((x0, y0, 0)) + d * (i + .5) * w; vs, fs = [], []; m = 7; H = h * r.uniform(.97, 1.02)
            for zi in range(6):
                f = zi / 5; b = .055 * math.sin(math.pi * min(1, f * 1.1)) + .012
                for k in range(4 * m): side, t = divmod(k, m); t = t / m - .5; o = .5 + b * (1 - (2 * t) ** 2) * r.uniform(.75, 1.2); a, bb = ((t, -o), (o, t), (-t, o), (-o, -t))[side]; vs.append((a * w, bb * w, z + f * H))
            q = 4 * m; fs = [(zi * q + k, zi * q + (k + 1) % q, (zi + 1) * q + (k + 1) % q, (zi + 1) * q + k) for zi in range(5) for k in range(q)]; s.soft('cloth', cloth, vs, fs, loc=c, rot=(0, 0, yaw))
            g = 6; vs = [((a / g - .5) * w * .98, (b / g - .5) * w * .98, z + H - .07 + .13 * math.sin(math.pi * a / g) * math.sin(math.pi * b / g) + r.uniform(-.03, .03)) for a in range(g + 1) for b in range(g + 1)]; s.soft('soil', soil, vs, [(a * 7 + b, a * 7 + b + 1, a * 7 + b + 8, a * 7 + b + 7) for a in range(g) for b in range(g)], loc=c, rot=(0, 0, yaw))
            for sg in (-1, 1): p = c + e * sg * w * .515 + d * w * .5; s.rod((p.x, p.y, z), (p.x, p.y, z + H + .02), .013, wire, n=6)
    def net(s, x0, y0, x1, y1, top, poles, mats, seed=5, cell=.155, open_=.24):
        """Garnished camouflage net: thousands of cloth leaves on a sagging sheet."""
        r = random.Random(seed); S = [([], []) for _ in mats]
        for i in range(int((x1 - x0) / cell)):
            for j in range(int((y1 - y0) / cell)):
                if r.random() < open_: continue
                x, y = x0 + (i + .5) * cell + r.uniform(-.05, .05), y0 + (j + .5) * cell + r.uniform(-.05, .05); vs, fs = S[r.randrange(len(mats))]; k = len(vs); a = r.uniform(0, 3.14); l, w = cell * r.uniform(.65, 1.0), cell * r.uniform(.28, .62); u, v = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
                for p, q in ((-1, -1), (0, -1.3), (1, -.8), (1, .9), (0, 1.2), (-1, 1)): X, Y = x + (u[0] * p * l + v[0] * q * w) * .8, y + (u[1] * p * l + v[1] * q * w) * .8; vs.append((X, Y, top(X, Y) + r.uniform(-.045, .045)))
                fs.append(tuple(range(k, k + 6)))
        for (vs, fs), m in zip(S, mats): s.soft('net', m, vs, fs)
        for x, y in poles: s.rod((x, y, 0), (x, y, top(x, y) + .02), .024, STEEL(), n=8); s.cyl(.17, .02, (x, y, top(x, y) + .02), DARK(), n=14)
    def mast(s, x, y, h, guys=2.0, head='yagi'):
        m = STEEL(); s.rod((x, y, 0), (x, y, h * .5), .038, m, n=10); s.rod((x, y, h * .5), (x, y, h), .026, m, n=10); s.cyl(.05, .07, (x, y, h * .5), DARK(), n=10)
        for i in range(3): a = R(90 + 120 * i); g = min(guys, 1.4); s.rod((x, y, h * .72), (x + math.cos(a) * g * .8, y + math.sin(a) * g * .8, .02), .006, DARK(), n=5)
        if head == 'yagi': s.rod((x - .5, y, h - .1), (x + .5, y, h - .1), .012, m, n=6); [s.rod((x + q, y, h - .1 - l), (x + q, y, h - .1 + l), .007, m, n=5) for q, l in ((-.48, .30), (-.25, .27), (0, .25), (.25, .22), (.46, .20))]
        elif head == 'disc': [s.rod((x, y, h - .05), (x + math.cos(a) * .42, y + math.sin(a) * .42, h - .55), .007, m, n=5) for a in (i * .785 for i in range(8))]; [s.rod((x, y, h), (x + math.cos(a) * .34, y + math.sin(a) * .34, h), .006, m, n=5) for a in (i * .785 for i in range(8))]
        else: s.rod((x, y, h), (x, y, h + 1.6), .010, DARK(), r2=.003, n=6)
    def dish(s, x, y, z, r, yaw, paint_):
        """Parabolic antenna on a tripod, with its feed arm."""
        n, m = 36, 7; f = [(r * j / m, .28 * r * (j / m) ** 2) for j in range(m + 1)]; vs = [(0, 0, 0)] + [(a * math.cos(6.2832 * i / n), a * math.sin(6.2832 * i / n), b) for a, b in f[1:] for i in range(n)]; fs = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + j * n + i, 1 + j * n + (i + 1) % n, 1 + (j + 1) * n + (i + 1) % n, 1 + (j + 1) * n + i) for j in range(m - 1) for i in range(n)]
        o = s.mesh(vs, fs, paint_, bevel=0); q = o.modifiers.new('t', 'SOLIDIFY'); q.thickness = -.02; M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(R(yaw), 4, 'Z') @ Matrix.Rotation(R(52), 4, 'X'); o.matrix_world = M; P = lambda *a: tuple(M @ Vector(a)); D = DARK()
        s.rod(P(0, -r * .97, .28 * r), P(0, -.05, r * .95), .016, D, n=6); s.cyl(.05, .16, P(0, 0, r * .95), D, tuple(math.degrees(a) for a in M.to_euler()), n=12); [s.rod(P(g * r * .7, r * .66, .27 * r), P(0, 0, r * .95), .009, D, n=5) for g in (-1, 1)]; s.box((.22, .20, .16), P(0, 0, -.10), D, rot=tuple(math.degrees(a) for a in M.to_euler()))
        for i in range(3): a = R(yaw + 90 + 120 * i); s.rod((x, y, z - .12), (x + math.cos(a) * .55, y + math.sin(a) * .55, .02), .022, D, n=8)
    def shelter(s, x, y, z, L, W, H, p, yaw=0, door=1):
        """Ribbed box body as carried on army trucks: door, steps, air conditioner, lashing rings."""
        k = len(s.obs); s.box((L, W, H), (0, 0, H / 2), p, bevel=.05); D = DARK()
        for g in (-1, 1):
            for i in range(int(L / .34)): a = -L / 2 + .2 + i * .34; s.box((.09, .03, H - .30), (a, g * (W / 2 + .008), H / 2), p, bevel=.01) if not (g == -1 and door and abs(a - L * .22) < .58) else None
        for sx in (-1, 1):
            for sy in (-1, 1): s.box((.12, .12, H + .04), (sx * (L / 2 - .02), sy * (W / 2 - .02), H / 2), p, bevel=.02); s.box((.16, .16, .11), (sx * (L / 2 - .03), sy * (W / 2 - .03), .05), D); s.box((.16, .16, .11), (sx * (L / 2 - .03), sy * (W / 2 - .03), H - .03), D)
        if door:
            a, b = L * .22, -W / 2 - .02; s.box((.92, .06, 1.92), (a, b, 1.08), p, bevel=.02); s.box((.80, .03, 1.78), (a, b - .03, 1.08), p, bevel=.03); s.box((.30, .02, .26), (a, b - .05, 1.62), glass(), bevel=.01); s.rod((a + .33, b - .07, .85), (a + .33, b - .07, 1.25), .016, D, n=8); s.boxes((.05, .06, .14), [(a - .45, b - .02, q) for q in (.4, 1.1, 1.75)], D)
            for i in range(2): s.box((.7, .26, .035), (a, b - .22 - .22 * i, -.02 - .17 * i + .1), D)
        s.box((.70, .36, .52), (-L / 2 + .55, -W / 2 - .18, H - .55), p, bevel=.02); [s.box((.60, .015, .025), (-L / 2 + .55, -W / 2 - .365, H - .76 + .06 * i), D, rot=(28, 0, 0), bevel=0) for i in range(8)]
        for i in range(3): s.box((L - .1, .05, .03), (0, -W / 2 + W * (i + .5) / 3, H + .012), p, bevel=.008)
        M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(R(yaw), 4, 'Z'); bpy.context.view_layer.update()
        for o in s.obs[k:]: o.matrix_world = M @ o.matrix_world
    def tent(s, x0, x1, y0, y1, h, fab, ribs=5):
        """Frame tent: sagging fabric between ribs, with a rolled door and windows."""
        n, m = ribs * 6, 18; yc, hw = (y0 + y1) / 2, (y1 - y0) / 2; vs = []; r = random.Random(2)
        prof = lambda a: (math.copysign(abs(math.cos(a)) ** .62, math.cos(a)) * hw, abs(math.sin(a)) ** .72 * h)
        for i in range(n + 1):
            t = i / n; sag = .055 * abs(math.sin(math.pi * t * ribs)) ** .8
            for j in range(m + 1): a = math.pi * j / m; py, pz = prof(a); vs.append((x0 + (x1 - x0) * t, yc + py * (1 - sag * .7), pz * (1 - sag * .9) + r.uniform(-.008, .008)))
        fs = [(i * (m + 1) + j, i * (m + 1) + j + 1, (i + 1) * (m + 1) + j + 1, (i + 1) * (m + 1) + j) for i in range(n) for j in range(m)] + [tuple(range(m + 1)), tuple(n * (m + 1) + j for j in range(m + 1))]; s.soft('tent', fab, vs, fs); D = DARK()
        for i in range(ribs + 1):
            x = x0 + (x1 - x0) * i / ribs; P = [prof(math.pi * j / 14) for j in range(15)]; [s.rod((x, yc + a[0] * 1.012, a[1] * 1.012), (x, yc + b[0] * 1.012, b[1] * 1.012), .026, fab, n=6) for a, b in zip(P, P[1:])]
            for g in (-1, 1): s.rod((x, yc + g * hw * .93, h * .58), (x, yc + g * (hw + .55), .02), .006, D, n=4); s.rod((x, yc + g * (hw + .55), 0), (x, yc + g * (hw + .5), .12), .014, D, n=5)
        dk = simple('Opening', (.006, .006, .006), .95); s.box((.05, 1.1, 1.75), (x1 + .0, yc, .87), dk, bevel=.02); s.rod((x1 + .07, yc - .62, 1.80), (x1 + .07, yc + .62, 1.80), .075, fab, n=12)
    def crates(s, at, p, seed=4):
        r = random.Random(seed)
        for x, y, z, l, w, h in at: a = r.uniform(-9, 9); s.box((l, w, h), (x, y, z + h / 2), p, rot=(0, 0, a), bevel=.012); [s.box((.035, w + .02, h + .015), (x + q * l * .33 * math.cos(R(a)), y + q * l * .33 * math.sin(R(a)), z + h / 2), DARK(), rot=(0, 0, a), bevel=.004) for q in (-1, 1)]
    def can(s, x, y, z, p, yaw=0): s.box((.35, .16, .44), (x, y, z + .22), p, rot=(0, 0, yaw), bevel=.03); s.rod((x - .09, y, z + .47), (x + .09, y, z + .47), .014, p, n=6); s.cyl(.03, .05, (x + .13, y, z + .46), p, n=8)
    def gun(s, x, y, z, yaw=0):
        """Heavy machine gun on its mount, pointing at -Y."""
        D = DARK(); k = len(s.obs); s.box((.11, .72, .16), (0, .22, 0), D, bevel=.01); s.rod((0, -.12, .01), (0, -.95, .01), .017, D, n=10); s.rod((0, -.14, .01), (0, -.42, .01), .033, D, n=10); s.cyl(.028, .10, (0, -.97, .01), D, (90, 0, 0), n=10); s.box((.17, .24, .19), (-.16, .10, -.02), simple('Ammo', (.07, .08, .04), .6, noise=.3), bevel=.008); [s.rod((g * .05, .60, .06), (g * .05, .60, -.08), .014, D, n=6) for g in (-1, 1)]; s.rod((0, .12, -.08), (0, .12, -.55), .035, D, n=8); [s.rod((0, .12, -.35), (.42 * math.cos(a), .12 + .42 * math.sin(a), -.62), .018, D, n=6) for a in (R(30), R(150), R(270))]
        M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(R(yaw), 4, 'Z'); bpy.context.view_layer.update()
        for o in s.obs[k:]: o.matrix_world = M @ o.matrix_world
    def flag(s, nat, x, y, z=4.75, h=7.0):
        s.rod((x, y, 0), (x, y, h), .038, STEEL(), r2=.028, n=10); s.sphere(.06, (x, y, h + .02), simple('Knob', (.5, .4, .15), .35, .8)); n, w, t = 26, 2.7, 1.75; vs = [(x + .05 + w * i / n, y + .20 * math.sin(i * .55 + v * .5) * (i / n) ** .5, z + t * v - .32 * (i / n) ** 2 - .04 * math.sin(i * .5)) for i in range(n + 1) for v in (0, .25, .5, .75, 1)]
        m = bpy.data.materials.new('FlagCloth'); m.use_nodes = True; nt = m.node_tree; b = next(q for q in nt.nodes if q.type == 'BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value = .85; N = lambda k, **a: Kit and _new(nt, k, a); tc = N('ShaderNodeAttribute', attribute_name='flag'); g = N('ShaderNodeTexImage'); g.image = bpy.data.images.load(os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Art', 'flags', nat + '.png')), check_existing=True); nt.links.new(tc.outputs['Vector'], g.inputs[0]); mu = N('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 1; ns = N('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 3; rp = N('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = (.42, .40, .37, 1); rp.color_ramp.elements[1].color = (.78, .76, .73, 1); nt.links.new(ns.outputs[0], rp.inputs[0]); nt.links.new(g.outputs[0], mu.inputs[6]); nt.links.new(rp.outputs[0], mu.inputs[7]); nt.links.new(mu.outputs[2], b.inputs['Base Color'])
        o = s.mesh(vs, [(5 * i + v, 5 * i + 5 + v, 5 * i + 6 + v, 5 * i + 1 + v) for i in range(n) for v in range(4)], m, bevel=0); at = o.data.attributes.new('flag', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', [c for i in range(n + 1) for v in (0, .25, .5, .75, 1) for c in (i / n, v, 0)])
def _new(nt, k, a):
    n = nt.nodes.new(k); [setattr(n, q, v) for q, v in a.items()]; return n
EARTH = lambda: simple('Earth', (.20, .150, .100), .97, noise=.45, nscale=7, bump=1.)
def MESH():
    """Tan lining cloth behind a 7.5 cm welded wire grid."""
    m = bpy.data.materials.get('Basket')
    if m: return m
    m = simple('Basket', (.36, .29, .20), .93, noise=.38, nscale=2.6, bump=.5); nt = m.node_tree; L = nt.links.new; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); src = b.inputs['Base Color'].links[0].from_socket; tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sp.inputs[0])
    def mth(op, a, v=None):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op
        for i, q in enumerate((a, v)):
            if q is not None: L(q, n.inputs[i]) if hasattr(q, 'is_linked') else setattr(n.inputs[i], 'default_value', q)
        return n.outputs[0]
    line = lambda q: mth('LESS_THAN', mth('PINGPONG', q, .0375), .0040); g = mth('MAXIMUM', line(sp.outputs[2]), line(mth('ADD', sp.outputs[0], sp.outputs[1]))); mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L(g, mx.inputs[0]); L(src, mx.inputs[6]); mx.inputs[7].default_value = (.17, .165, .155, 1); L(mx.outputs[2], b.inputs['Base Color'])
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .5; mu = nt.nodes.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = .75; L(mx.outputs[2], mu.inputs[6]); L(ao.outputs['Color'], mu.inputs[7]); L(mu.outputs[2], b.inputs['Base Color']); return m
def sacks(c, n='Sack'): return [simple(f'{n}{i}', tuple(q * f for q in c), .95, noise=.35, nscale=9, bump=.7) for i, f in enumerate((.82, 1., 1.16))]
def leaves(cs): return [simple(f'Leaf{i}', c, .95, noise=.4, nscale=12) for i, c in enumerate(cs)]
def us():
    k = Post('HQ'); tan = paint('SandPaint', (.40, .32, .215), wear=.4, streaks=.5, dust_h=.5); fab = simple('TentCloth', (.40, .325, .225), .95, noise=.22, nscale=2.2, bump=.35); B = sacks((.42, .345, .24)); O = paint('BoxPaint', (.10, .11, .055), wear=.6)
    k.tent(-3.0, 1.1, -.3, 2.6, 2.35, fab); k.hesco(-3.9, 3.1, 3.9, 3.1, 1.45, 1); k.hesco(-3.75, -2.0, -3.75, 2.6, 1.45, 2); k.hesco(-3.2, -2.35, -.2, -2.35, 1.15, 5); k.hesco(3.6, -1.0, 3.6, 2.6, 1.45, 4)
    k.shelter(2.2, 1.6, .15, 1.9, 1.8, 2.05, tan, yaw=-6); k.bags([(.55, -2.6, 2.7, -2.6, 7, 0), (.45, -2.5, .45, -1.3, 7, 0), (2.8, -2.5, 2.8, -1.3, 7, 0)], B, 2, skip=lambda c: 1.25 < c.x < 2.0 and c.z > .62); k.gun(1.62, -2.35, .92); k.bags([(-3.3, -2.35, -.3, -2.35, 1, 1.18)], B, 6)
    k.dish(-1.9, -1.35, 1.15, .72, 35, simple('DishPaint', (.46, .43, .36), .6, noise=.18)); k.mast(3.0, .35, 5.6, 1.2); k.mast(-3.1, 2.75, 4.4, .9, 'whip'); k.crates([(.1, -1.0, 0, .9, .5, .42), (.15, -1.02, .42, .8, .45, .36), (-.55, -1.25, 0, .6, .45, .5)], O); [k.can(3.05 + .0 * i, -.9 + .22 * i, 0, tan, 90) for i in range(3)]; k.flag('us', 2.95, 2.45); return k.join()
def uk():
    k = Post('HQ'); grn = paint('GreenPaint', (.095, .105, .052), ((.022, .023, .020),), scale=.9, wear=.6, streaks=.7, dust_h=.5); B = sacks((.33, .29, .185)); wood = simple('Timber', (.23, .155, .085), .9, noise=.45, nscale=5, bump=.6); iron = paint('SheetPaint', (.30, .30, .285), wear=1., streaks=1., rough=.5, metal=.6, dust_h=.1); O = paint('BoxPaint', (.10, .11, .055), wear=.6)
    k.hesco(-3.6, -1.6, -.6, -1.6, 1.95, 1); k.hesco(-3.6, .9, -.6, .9, 1.95, 2); k.hesco(-3.35, -1.1, -3.35, .4, 1.95, 3); k.hesco(-.85, -1.1, -.85, .4, 1.95, 4); k.box((3.3, 3.3, .12), (-2.1, -.35, 2.02), wood); k.boxes((3.4, .16, .05), [(-2.1, -1.92 + i * .2, 2.09) for i in range(17)], wood, bevel=.008)
    k.bags([(-3.65, -1.9, -.55, -1.9, 8, 2.1), (-3.65, 1.15, -.55, 1.15, 8, 2.1), (-3.75, -1.7, -3.75, 1.0, 8, 2.1), (-.45, -1.7, -.45, 1.0, 8, 2.1)], B, 3, skip=lambda c: (abs(c.x + 2.1) < .5 and c.y < 0 and c.z > 2.75)); k.gun(-2.1, -1.55, 3.05)
    for x in (-3.55, -.65):
        for y in (-1.75, 1.0): k.box((.12, .12, 2.2), (x, y, 3.2), wood, bevel=.008)
    k.box((3.5, .12, .16), (-2.1, -1.75, 4.24), wood); k.box((3.5, .12, .16), (-2.1, 1.0, 4.10), wood); n = 56; vs = [(-4.0 + 3.8 * i / n, y, 4.34 - (y + 2.2) * .044 + .028 * math.sin(i * 1.5708)) for i in range(n + 1) for y in (-2.2, 1.45)]; o = k.mesh(vs, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], iron, bevel=0); q = o.modifiers.new('t', 'SOLIDIFY'); q.thickness = .012; k.bags([(-3.7, -1.6, -.6, -1.6, 1, 4.33), (-3.7, .6, -.6, .6, 1, 4.24), (-3.6, -.5, -.7, -.5, 1, 4.29)], B, 8)
    for i in range(8): k.box((.6, .06, .05), (-.05 + .0 * i, -.55 - i * .02, .25 + i * .24), wood, bevel=.006)
    [k.box((.06, .08, 2.25), (g, -.62, 1.08), wood, rot=(4, 0, 0), bevel=.008) for g in (-.36, .26)]
    k.shelter(2.0, .85, .35, 3.1, 2.05, 2.1, grn, yaw=4); k.boxes((.35, .35, .35), [(.8, .2, .17), (3.2, .3, .17), (.8, 1.6, .17), (3.2, 1.6, .17)], simple('Block', (.28, .27, .25), .95, noise=.3, bump=.5)); k.bags([(.5, -1.5, 3.7, -1.5, 5, 0), (3.8, -1.4, 3.8, 1.9, 5, 0)], B, 5, skip=lambda c: 1.6 < c.x < 2.6 and c.y < -1.3)
    k.mast(3.45, -.75, 5.8, 1.1, 'disc'); k.dish(1.2, .9, 3.15, .55, -25, simple('DishPaint', (.10, .11, .07), .7, noise=.2)); k.crates([(1.0, -2.1, 0, .9, .45, .4), (3.1, -2.0, 0, .7, .5, .45)], O); [k.can(3.0 - .22 * i, -.95, 0, O, 90) for i in range(4)]; k.flag('uk', .15, 1.9); return k.join()
def ru():
    k = Post('HQ'); C = paint('ConcretePaint', (.255, .245, .22), wear=.25, rough=.9, streaks=1.2, dust_h=.6, chip=(.33, .31, .28)); log = simple('Log', (.115, .080, .050), .92, noise=.5, nscale=6, bump=.9); B = sacks((.215, .205, .125)); grn = paint('KungPaint', (.060, .078, .036), wear=.6, streaks=.8, dust_h=.5); S = EARTH(); O = paint('BoxPaint', (.075, .085, .042), wear=.7); dk = simple('Opening', (.004, .004, .004), .95)
    for i in range(4): k.box((4.6 - .05 * i, 3.6 - .05 * i, .44), (-1.55, .35, .22 + .45 * i), C, bevel=.03)
    k.box((1.7, .5, .30), (-2.3, -1.42, 1.18), dk); k.box((2.0, .34, .12), (-2.3, -1.56, 1.40), C); k.box((2.0, .40, .12), (-2.3, -1.56, .98), C); k.box((1.0, .3, 1.55), (-.35, -1.44, .80), dk); [k.box((.16, .5, 1.75), (-.35 + g * .60, -1.62, .87), C) for g in (-1, 1)]; k.box((1.5, .7, .16), (-.35, -1.66, 1.82), C); k.box((.95, .06, 1.5), (-.02, -1.80, .78), STEEL(), rot=(0, 0, 38)); k.gun(-2.3, -.88, 1.21)
    [k.rod((-4.1 + r_, -1.75, 1.93), (-4.1 + r_ + .02, 2.45, 1.95), .145, log, n=12) for r_ in [i * .295 for i in range(18)]]; g = 26; r = random.Random(3); hill = lambda x, y: 2.02 + .62 * max(0, 1 - ((x + 1.55) / 2.75) ** 4) ** .6 * max(0, 1 - ((y - .4) / 2.05) ** 4) ** .6; vs = [(-4.2 + 5.3 * a / g, -1.6 + 4.0 * b / g, hill(-4.2 + 5.3 * a / g, -1.6 + 4.0 * b / g) + r.uniform(-.045, .045)) for a in range(g + 1) for b in range(g + 1)]; k.soft('roof', S, vs, [(a * 27 + b, a * 27 + b + 1, a * 27 + b + 28, a * 27 + b + 27) for a in range(g) for b in range(g)])
    k.bags([(-4.1, -1.72, .95, -1.72, 3, 2.05), (-3.6, -2.35, -1.15, -2.35, 5, 0), (.45, -2.2, 1.5, -2.2, 6, 0)], B, 4); k.shelter(2.75, 1.0, .45, 1.95, 3.0, 2.0, grn, yaw=0, door=0); k.boxes((.3, .3, .45), [(2.0, -.2, .22), (3.5, -.2, .22), (2.0, 2.2, .22), (3.5, 2.2, .22)], log); k.box((.8, .06, 1.65), (2.75, -.54, 1.40), grn); [k.box((.7, .28, .05), (2.75, -.72 - .24 * i, .42 - .18 * i), DARK()) for i in range(2)]
    top = lambda x, y: 3.25 + .35 * math.sin(x * 1.1 + .5) * math.cos(y * .9) - .28 * max(0, abs(y + .2) - 1.4) ** 1.6 - .7 * max(0, x - 3.4) ** 1.2; k.net(.55, -2.4, 4.1, 2.7, top, [(.8, -2.1), (3.8, -2.1), (.9, 2.5), (3.7, 2.5)], leaves(((.050, .066, .028), (.085, .090, .040), (.120, .098, .058))))
    k.mast(-3.5, 1.7, 6.0, 1.2, 'disc'); k.mast(.5, 2.4, 4.6, 1., 'whip'); k.dish(-1.4, .8, 3.25, .5, 20, grn); k.crates([(1.9, -1.7, 0, 1.1, .4, .3), (1.92, -1.72, .3, 1.1, .4, .3), (3.0, -1.7, 0, .8, .55, .5)], O); [k.can(.95, -1.45 + .22 * i, 0, O, 90) for i in range(3)]; k.flag('ru', .75, 1.6); return k.join()
def cn():
    k = Post('HQ'); C = paint('ConcretePaint', (.27, .265, .24), wear=.2, rough=.9, streaks=1., dust_h=.5, chip=(.34, .33, .30)); dig = paint('DigitalPaint', (.125, .130, .070), ((.055, .070, .034), (.20, .165, .095)), scale=1.5, pixel=.11, wear=.5, streaks=.5, dust_h=.5); B = sacks((.255, .245, .150)); O = paint('BoxPaint', (.075, .095, .045), wear=.6); dk = simple('Opening', (.004, .004, .004), .95); D = DARK()
    k.slab([(-3.8, -1.5), (-3.3, -2.0), (-1.3, -2.0), (-.8, -1.5), (-.8, .9), (-1.3, 1.4), (-3.3, 1.4), (-3.8, .9)], 0, 1.35, C, bevel=.03); ring = lambda e: [(-3.8 - e, -1.5 - e * .4), (-3.3 - e * .4, -2.0 - e), (-1.3 + e * .4, -2.0 - e), (-.8 + e, -1.5 - e * .4), (-.8 + e, .9 + e * .4), (-1.3 + e * .4, 1.4 + e), (-3.3 - e * .4, 1.4 + e), (-3.8 - e, .9 + e * .4)]; k.slab(ring(-.12), 1.35, 1.72, dk); [k.box((.24, .24, .40), (x, y, 1.53), C) for x, y in ring(-.10)]; k.slab(ring(.22), 1.70, 1.92, C, bevel=.03); k.slab(ring(-.15), 1.92, 2.12, C, inset=.12, bevel=.04); k.gun(-2.3, -1.42, 1.50); k.box((.9, .08, 1.3), (-.76, -.3, .65), STEEL(), rot=(0, 0, 90))
    k.tent(-.2, 3.7, -.2, 2.7, 2.3, dig, 4); k.bags([(-.3, -1.95, 3.6, -1.95, 7, 0), (3.95, -1.85, 3.95, 2.6, 7, 0), (-4.05, -2.45, -.9, -2.45, 5, 0)], B, 7, skip=lambda c: 1.0 < c.x < 2.1 and c.y > -2.2 and c.x < 3)
    top = lambda x, y: 2.62 + .22 * math.sin(x * 1.3) * math.cos(y * 1.2) - .35 * max(0, abs(y + .3) - 1.2) ** 1.5; k.net(-4.2, -.3, -.5, 2.8, lambda x, y: top(x, y) + .15, [(-4.0, -.1), (-.7, -.1), (-4.0, 2.6), (-.7, 2.6)], leaves(((.060, .078, .034), (.100, .112, .056), (.175, .145, .085))), open_=.30)
    k.dish(.55, -1.05, 1.25, .75, -20, O); k.mast(3.4, -1.2, 5.6, 1., 'yagi'); k.mast(-3.6, 2.2, 4.8, .9, 'whip'); k.crates([(2.5, -1.2, 0, 1.0, .45, .38), (2.52, -1.2, .38, .95, .45, .38), (1.7, -1.1, 0, .6, .5, .45)], O); k.box((1.05, .75, .85), (-1.5, 2.1, .50), O, bevel=.04); [k.box((.02, .6, .03), (-.96, 2.1, .3 + .08 * i), D, bevel=0) for i in range(6)]; k.flag('cn', -.45, 2.3); return k.join()
if __name__ == '__main__':
    import export as X
    for n in sys.argv[1:]:
        reset(); o = globals()[n](); print('INFO', n, len(o.data.polygons), 'faces', [round(a, 2) for a in o.dimensions]); X.unwrap(o); X.bake(o, 'HQ_' + n, 2048); o.data.transform(Matrix.Scale(.25 * min(1, 8.4 / o.dimensions.x), 4)); X.fbx(o, 'SM_HQ_' + n); print('exit 0')
