"""Shared modelling and material helpers for the Frontline Command Blender assets."""
import bpy, bmesh, math, os
from mathutils import Vector, Matrix
R = math.radians

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import addon_utils
    addon_utils.enable('cycles', default_set=True)

# ---------- materials (all procedural, no outside textures) ----------
def _nodes(name):
    m = bpy.data.materials.get(name)
    if m: return m, None, None, None
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    return m, nt, b, lambda t, **k: _mk(nt, t, k)
def _mk(nt, t, k):
    n = nt.nodes.new(t)
    for a, v in k.items():
        if a.startswith('i_'):
            key = a[2:].replace('_', ' '); n.inputs[int(key) if key.isdigit() else key].default_value = v
        else: setattr(n, a, v)
    return n
def _ramp(nt, src, stops):
    r = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(src, r.inputs[0]); e = r.color_ramp.elements
    while len(e) < len(stops): e.new(.5)
    for x, (p, c) in zip(e, stops): x.position = p; x.color = (*c, 1) if len(c) == 3 else c
    return r.outputs[0]
def _mix(nt, f, a, b, mode='MIX'):
    m = nt.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = mode
    for s, v in ((m.inputs[0], f), (m.inputs[6], a), (m.inputs[7], b)):
        if hasattr(v, 'is_linked'): nt.links.new(v, s)
        else: s.default_value = v if not isinstance(v, tuple) else (*v[:3], 1)
    return m.outputs[2]

def paint(name, base, camo=None, scale=1.1, rough=.62, metal=0., wear=1., dust=(.27, .21, .14), dust_h=.45, streaks=0., chip=(.34, .33, .30), pixel=0.):
    """Painted metal: camo patches, edge chips from bevel curvature, grime in crevices, dust low down."""
    m, nt, b, N = _nodes(name)
    if not nt: return m
    L = nt.links.new; tc = N('ShaderNodeTexCoord'); P = tc.outputs['Object']
    col = (*base, 1)
    if camo:
        for i, c in enumerate(camo):
            n = N('ShaderNodeTexNoise', i_Scale=scale * (1 + .25 * i), i_Detail=2.5, i_Roughness=.45, i_Distortion=.5)
            mp = N('ShaderNodeMapping'); mp.inputs[1].default_value = (i * 7.3, i * 3.1, i * 5.7); L(P, mp.inputs[0]); src = mp.outputs[0]
            if pixel: sn = N('ShaderNodeVectorMath', operation='SNAP'); sn.inputs[1].default_value = (pixel,) * 3; L(src, sn.inputs[0]); src = sn.outputs[0]   # square digital camouflage
            L(src, n.inputs['Vector'])
            f = _ramp(nt, n.outputs[0], [(.50, (0, 0, 0)), (.515, (1, 1, 1))]); col = _mix(nt, f, col, c)
    # scans of real scratched paint, worn plate and dried mud (Poly Haven, CC0), one in each channel, laid on from all sides
    gm = N('ShaderNodeMapping'); gm.inputs[3].default_value = (.62, .62, .62); L(P, gm.inputs[0]); gi = N('ShaderNodeTexImage'); gi.image = bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'grunge.jpg'), check_existing=True); gi.image.colorspace_settings.name = 'Non-Color'; gi.projection = 'BOX'; gi.projection_blend = .25; L(gm.outputs[0], gi.inputs[0]); gs = N('ShaderNodeSeparateColor'); L(gi.outputs[0], gs.inputs[0]); scr, worn, mud = gs.outputs[0], gs.outputs[1], gs.outputs[2]
    var = N('ShaderNodeTexNoise', i_Scale=2.2, i_Detail=10., i_Roughness=.72); L(P, var.inputs['Vector']); amt = min(1., .35 + .65 * wear)
    col = _mix(nt, .55 * amt, col, _ramp(nt, var.outputs[0], [(.3, (.74, .73, .71)), (.7, (1.12, 1.12, 1.12))]), 'MULTIPLY')
    col = _mix(nt, amt, col, _ramp(nt, worn, [(.10, (.80, .785, .765)), (.5, (1, 1, 1)), (.92, (1.14, 1.135, 1.12))]), 'MULTIPLY'); col = _mix(nt, amt, col, _ramp(nt, scr, [(.0, (.45, .43, .40)), (.30, (.93, .93, .93)), (.62, (1.03, 1.03, 1.03)), (.95, (1.5, 1.47, 1.42))]), 'MULTIPLY')
    ao = N('ShaderNodeAmbientOcclusion', samples=6); ao.inputs['Distance'].default_value = .25
    grime = _ramp(nt, ao.outputs['AO'], [(.35, (.30, .26, .22)), (.85, (1, 1, 1))])
    col = _mix(nt, .85, col, grime, 'MULTIPLY')
    sx = N('ShaderNodeSeparateXYZ'); L(P, sx.inputs[0])
    if streaks:   # rain and dirt runs down the sides
        streaks *= .55
        sm = N('ShaderNodeMapping'); sm.inputs[3].default_value = (2.4, 2.4, .30); L(P, sm.inputs[0]); sn = N('ShaderNodeTexNoise', i_Scale=2.2, i_Detail=6., i_Roughness=.7); L(sm.outputs[0], sn.inputs['Vector'])
        col = _mix(nt, streaks, col, _ramp(nt, sn.outputs[0], [(.34, (.52, .45, .37)), (.60, (1, 1, 1))]), 'MULTIPLY')
        bn = N('ShaderNodeTexNoise', i_Scale=.75, i_Detail=8., i_Roughness=.6); L(P, bn.inputs['Vector']); col = _mix(nt, streaks, col, _ramp(nt, bn.outputs[0], [(.34, (.66, .61, .54)), (.52, (1, 1, 1)), (.70, (1.14, 1.11, 1.05))]), 'MULTIPLY')
    if dust_h > 0:
        dn = N('ShaderNodeTexNoise', i_Scale=4., i_Detail=7.); L(P, dn.inputs['Vector'])
        a = N('ShaderNodeMath', operation='MULTIPLY_ADD', i_1=.7, i_2=-.35); L(dn.outputs[0], a.inputs[0])
        s = N('ShaderNodeMath', operation='ADD'); L(sx.outputs[2], s.inputs[0]); L(a.outputs[0], s.inputs[1])
        d = _ramp(nt, s.outputs[0], [(0, (.62, .62, .62)), (min(dust_h, 1), (.0, .0, .0))]); col = _mix(nt, d, col, dust)
        # caked mud with hard edges low down, and dust lying on whatever faces up
        q = N('ShaderNodeMath', operation='MULTIPLY_ADD', i_1=-1.05 / max(.3, min(dust_h, 1.)), i_2=1.0); L(sx.outputs[2], q.inputs[0]); q2 = N('ShaderNodeMath', operation='MULTIPLY_ADD', i_1=.55); L(mud, q2.inputs[0]); L(q.outputs[0], q2.inputs[2]); q3 = N('ShaderNodeMath', operation='MULTIPLY_ADD', i_1=.9); L(dn.outputs[0], q3.inputs[0]); L(q2.outputs[0], q3.inputs[2])
        caked = _ramp(nt, q3.outputs[0], [(.93, (0, 0, 0)), (1., (.92, .92, .92))]); mc = _ramp(nt, mud, [(.1, tuple(c * .34 for c in dust)), (.8, tuple(c * .82 for c in dust))]); col = _mix(nt, caked, col, mc)
        ge = N('ShaderNodeNewGeometry'); gn = N('ShaderNodeSeparateXYZ'); L(ge.outputs['Normal'], gn.inputs[0]); up = _ramp(nt, gn.outputs[2], [(.55, (0, 0, 0)), (.95, (1, 1, 1))]); ud = N('ShaderNodeMath', operation='MULTIPLY'); L(up, ud.inputs[0]); L(_ramp(nt, dn.outputs[0], [(.35, (.10,) * 3), (.70, (.55,) * 3)]), ud.inputs[1]); col = _mix(nt, ud.outputs[0], col, dust)
    bv = N('ShaderNodeBevel', samples=4); bv.inputs[0].default_value = .012
    g = N('ShaderNodeNewGeometry'); dt = N('ShaderNodeVectorMath', operation='DOT_PRODUCT'); L(bv.outputs[0], dt.inputs[0]); L(g.outputs['Normal'], dt.inputs[1])
    wn = N('ShaderNodeTexNoise', i_Scale=22., i_Detail=6.); L(P, wn.inputs['Vector'])
    e = N('ShaderNodeMath', operation='SUBTRACT', i_0=1.); L(dt.outputs['Value'], e.inputs[1])
    e2 = N('ShaderNodeMath', operation='MULTIPLY'); L(e.outputs[0], e2.inputs[0]); L(wn.outputs[0], e2.inputs[1])
    wear_f = _ramp(nt, e2.outputs[0], [(.045, (0, 0, 0)), (.10, (wear * .75,) * 3)])
    col = _mix(nt, wear_f, col, chip); L(col, b.inputs['Base Color'])
    rr = _ramp(nt, worn, [(.1, (min(1, rough + .16),) * 3), (.9, (rough - .10,) * 3)]); L(rr, b.inputs['Roughness'])
    if metal: b.inputs['Metallic'].default_value = metal
    else: L(wear_f, b.inputs['Metallic'])
    fn = N('ShaderNodeTexNoise', i_Scale=90., i_Detail=3.); L(P, fn.inputs['Vector']); bp = N('ShaderNodeBump', i_Strength=.35 * amt, i_Distance=.006); L(scr, bp.inputs['Height']); b2 = N('ShaderNodeBump', i_Distance=.006); L(fn.outputs[0], b2.inputs['Height']); L(bp.outputs[0], b2.inputs['Normal']); b2.inputs['Strength'].default_value = .14
    if dust_h > 0:   # sanded anti-slip coating on the decks, and mud that stands off the plate
        L(_ramp(nt, gn.outputs[2], [(.7, (.12,) * 3), (.98, (.55,) * 3)]), b2.inputs['Strength']); b3 = N('ShaderNodeBump', i_Strength=.8, i_Distance=.02); h3 = N('ShaderNodeMath', operation='MULTIPLY'); L(caked, h3.inputs[0]); L(mud, h3.inputs[1]); L(h3.outputs[0], b3.inputs['Height']); L(b2.outputs[0], b3.inputs['Normal']); b2 = b3
    L(b2.outputs[0], b.inputs['Normal'])
    return m
def simple(name, col, rough=.5, metal=0., emit=0., noise=.0, nscale=20., bump=0., alpha=None):
    m, nt, b, N = _nodes(name)
    if not nt: return m
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    if noise or bump:
        L = nt.links.new; tc = N('ShaderNodeTexCoord'); n = N('ShaderNodeTexNoise', i_Scale=nscale, i_Detail=8., i_Roughness=.65); L(tc.outputs['Object'], n.inputs['Vector'])
        if noise: L(_mix(nt, 1., (*col, 1), _ramp(nt, n.outputs[0], [(.25, (1 - noise,) * 3), (.75, (1 + noise,) * 3)]), 'MULTIPLY'), b.inputs['Base Color'])
        if bump: bp = N('ShaderNodeBump', i_Strength=bump, i_Distance=.02); L(n.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
    return m
def glass(): 
    m, nt, b, N = _nodes('Glass')
    if nt:
        b.inputs['Base Color'].default_value = (.012, .02, .024, 1); b.inputs['Roughness'].default_value = .06; b.inputs['Coat Weight'].default_value = 1.
    return m
RUBBER = lambda: simple('Rubber', (.022, .021, .02), .85, noise=.4, bump=.3)
STEEL = lambda: simple('Steel', (.13, .125, .115), .42, .9, noise=.45, nscale=14, bump=.12)
DARK = lambda: simple('GunMetal', (.035, .036, .038), .45, .7, noise=.3)

# ---------- geometry ----------
TRACKS, PARTS = [], []   # filled while a vehicle is built, read by export.py
class Kit:
    part = 'body'        # name given to whatever is added next, so export.py can cut the model into moving parts
    def __init__(s, name): s.name = name; s.obs = []; TRACKS.clear(); PARTS[:] = ['body']
    def _add(s, me, mat, loc, rot, bevel, seg=2, smooth=True, name='p'):
        o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
        o.location = loc; o.rotation_euler = [R(a) for a in rot]
        if mat: me.materials.append(mat)
        if smooth:
            for p in me.polygons: p.use_smooth = True
        if bevel and mat and mat.name.split('.')[0].endswith('Paint'): bevel *= .42   # armour plate has crisp edges; soft ones make a tank look like a toy
        if bevel:
            b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = R(28); b.harden_normals = True
        elif smooth:
            es = o.modifiers.new('e', 'EDGE_SPLIT'); es.split_angle = R(32)
        o['part'] = s.part; s.obs.append(o); return o
    def mesh(s, v, f, mat, loc=(0, 0, 0), rot=(0, 0, 0), bevel=.012, mirror=False, **k):
        me = bpy.data.meshes.new('m'); me.from_pydata(v, [], f); bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        o = s._add(me, mat, loc, rot, bevel, **k)
        if mirror:
            m = o.modifiers.new('m', 'MIRROR'); m.use_axis = (False, True, False); m.use_clip = True; o.modifiers.move(len(o.modifiers) - 1, 0)
        return o
    def box(s, size, loc, mat, rot=(0, 0, 0), bevel=.012, taper=(1, 1), shift=(0, 0), **k):
        x, y, z = (a / 2 for a in size); tx, ty = taper; dx, dy = shift
        v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z)] + [(a * tx + dx, b * ty + dy, z) for a, b in ((-x, -y), (x, -y), (x, y), (-x, y))]
        return s.mesh(v, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat, loc, rot, min(bevel, min(size) * .3), **k)
    def boxes(s, size, locs, mat, **k):
        for l in locs: s.box(size, l, mat, **k)
    def cyl(s, r, h, loc, mat, rot=(0, 0, 0), r2=None, n=28, bevel=.006, **k):
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=h)
        me = bpy.data.meshes.new('c'); bm.to_mesh(me); bm.free(); return s._add(me, mat, loc, rot, min(bevel, r * .3, h * .3), **k)
    def rod(s, a, b, r, mat, r2=None, n=16, bevel=0):
        a, b = Vector(a), Vector(b); d = b - a; o = s.cyl(r, d.length, (a + b) / 2, mat, r2=r2, n=n, bevel=bevel); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); return o
    def sphere(s, r, loc, mat, scale=(1, 1, 1), rot=(0, 0, 0)):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=18, radius=r); me = bpy.data.meshes.new('s'); bm.to_mesh(me); bm.free()
        o = s._add(me, mat, loc, rot, 0); o.scale = scale; return o
    def prism(s, pts, y0, y1, mat, **k):
        """Side profile (x,z) extruded across y."""
        n = len(pts); v = [(x, y0, z) for x, z in pts] + [(x, y1, z) for x, z in pts]
        return s.mesh(v, [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat, **k)
    def slab(s, pts, z0, z1, mat, inset=0, **k):
        """Plan outline (x,y) extruded up z."""
        n = len(pts); c = Vector((sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n)); t = [Vector(p) + (c - Vector(p)) * inset for p in pts]
        return s.mesh([(x, y, z0) for x, y in pts] + [(p.x, p.y, z1) for p in t], [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat, **k)
    def loft(s, secs, mat, n=24, cap=True, mirror=False, **k):
        """Fuselage from sections (x, zc, half width, half height, squareness 2=ellipse)."""
        v, f = [], []
        for x, zc, w, h, q in secs:
            for i in range(n):
                a = 2 * math.pi * i / n; c, d = math.cos(a), math.sin(a)
                v.append((x, w * math.copysign(abs(c) ** (2 / q), c), zc + h * math.copysign(abs(d) ** (2 / q), d)))
        for j in range(len(secs) - 1):
            for i in range(n): a, b = j * n + i, j * n + (i + 1) % n; f.append((a, b, b + n, a + n))
        if cap: f += [tuple(range(n)), tuple(range((len(secs) - 1) * n, len(secs) * n))]
        k.setdefault('bevel', 0); return s.mesh(v, f, mat, **k)
    def wing(s, root, tip, t0, t1, mat, both=True):
        """Tapered aerofoil between root and tip chords: each ((lead x, trail x), y, z)."""
        def sec(c, y, z, t):
            l, r = c; w = l - r; return [(l, y, z), (l - w * .25, y, z + t), (l - w * .6, y, z + t * .8), (r, y, z), (l - w * .6, y, z - t * .6), (l - w * .25, y, z - t * .7)]
        v = sec(*root, t0) + sec(*tip, t1); f = [tuple(range(6)), tuple(range(6, 12))] + [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)]
        s.mesh(v, f, mat, bevel=0)
        if both: s.mesh([(x, -y, z) for x, y, z in v], f, mat, bevel=0)
    def fin(s, pts, y, t, mat, cant=0, both=True):
        """Vertical fin from an (x,z) outline whose first z is the hinge; cant leans it outward."""
        z0 = pts[0][1]
        for sg in ((1, -1) if both else (1,)):
            v = [(x, sg * (y + (z - z0) * math.tan(R(cant)) + d * t), z) for d in (-.5, .5) for x, z in pts]; n = len(pts)
            s.mesh(v, [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat, bevel=min(.01, t * .3))
    def lathe(s, prof, at, side, mat, n=40):
        """Turned part on a sideways axle: (radius, distance outwards) points from the outside in."""
        x, y, z = at; m = len(prof); v = [(x + r * math.cos(2 * math.pi * i / n), y + side * o, z + r * math.sin(2 * math.pi * i / n)) for r, o in prof for i in range(n)]; f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m - 1) for i in range(n)]
        if prof[-1][0] < .03: f.append(tuple((m - 1) * n + i for i in range(n)))
        return s.mesh(v, f, mat, bevel=0)
    def track(s, y, w, wheels, r, x0, x1, zt, mat_wheel, idler=.8, links=74, sprocket=True):
        """Track run around road wheels, drive sprocket and idler, built from real links."""
        rub, stl = RUBBER(), simple('TrackSteel', (.075, .064, .050), .82, .15, noise=.5, nscale=9, bump=.3);   # tracks are dull with mud, never shiny
        ri = r * idler; pts = []
        def arc(cx, cz, rad, a0, a1, n=9): return [(cx + rad * math.cos(R(a0 + (a1 - a0) * i / n)), cz + rad * math.sin(R(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
        th = .035; path = arc(wheels[0], r + th, r + th, -90, -45, 3) + arc(x1, zt, ri + th, -45, 90) + arc(x0, zt, ri + th, 90, 225) + arc(wheels[-1], r + th, r + th, 225, 270, 3)
        path.append(path[0]); ds = [0]
        for a, b in zip(path, path[1:]): ds.append(ds[-1] + math.dist(a, b))
        step = ds[-1] / links; j = 0; v, f = [], []; hx, hy, hz = step * .44, w / 2, .022
        for i in range(links):
            d = i * step
            while ds[j + 1] < d: j += 1
            a, b = path[j], path[j + 1]; t = (d - ds[j]) / (ds[j + 1] - ds[j]); cx, cz = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            u = Vector((b[0] - a[0], 0, b[1] - a[1])).normalized(); nn = Vector((u.z, 0, -u.x))
            for (sx, sy, sz, oy, on) in ((hx, hy, hz, 0, 0), (hx * .35, hy * .92, .018, 0, hz + .014), (hx * .4, w * .06, .04, 0, -hz - .03)):
                k = len(v)
                for du, dy, dn in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)):
                    q = Vector((cx, y + oy, cz)) + u * du * sx + nn * (on + dn * sz); v.append((q.x, y + oy + dy * sy, q.z))
                f += [tuple(k + e for e in t) for t in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
        keep = s.part; s.part = f'track{len(TRACKS)}'; s.mesh(v, f, stl, bevel=0, smooth=False); T = dict(y=y, path=path, step=step, links=links, wheels=[]); TRACKS.append(T)
        def wheel(x, z, rad):
            s.part = f'wheel{len(TRACKS) - 1}_{len(T["wheels"])}'; T['wheels'].append((x, z, rad))
            sd = 1 if y > 0 else -1; q = rad
            for o in (-1, 1): c = sd * o * w * .27; a_, b_ = c - w * .15, c + w * .15; s.lathe([(q * .79, a_), (q * .97, a_), (q, a_ + .012), (q, b_ - .012), (q * .97, b_), (q * .79, b_)], (x, y, z), sd, rub); o * sd < 0 and s.lathe([(q * .80, b_), (q * .80, a_), (q * .3, a_), (q * .02, a_)], (x, y, z), sd, mat_wheel)
            b_ = w * .42; s.lathe([(q * .80, b_ - w * .28), (q * .80, b_ + .006), (q * .755, b_ + .006), (q * .735, b_ - .010), (q * .66, b_ - .030), (q * .40, b_ - .058), (q * .36, b_ - .050), (q * .34, b_ - .012), (q * .02, b_ - .012)], (x, y, z), sd, mat_wheel)
            s.lathe([(q * .27, b_ - .02), (q * .27, b_ + .022), (q * .24, b_ + .032), (q * .13, b_ + .034), (q * .12, b_ + .046), (q * .02, b_ + .046)], (x, y, z), sd, stl, 28); n = 10
            for i in range(n): a = i * 2 * math.pi / n; s.cyl(q * .045, .030, (x + q * .55 * math.cos(a), y + sd * (b_ - .034), z + q * .55 * math.sin(a)), stl, (90, 0, 0), n=6, bevel=0)
            for i in range(6): a = i * math.pi / 3; s.cyl(q * .022, .016, (x + q * .19 * math.cos(a), y + sd * (b_ + .036), z + q * .19 * math.sin(a)), stl, (90, 0, 0), n=6, bevel=0)
        for x in wheels: wheel(x, r + th, r)
        for x in (x0, x1): wheel(x, zt, ri)
        s.part = keep
    def tyre(s, x, y, r, w, hub):
        keep = s.part; T = next((t for t in TRACKS if t['y'] == y), None)
        if not T: T = dict(y=y, path=[], step=0, links=0, wheels=[]); TRACKS.append(T)
        s.part = f'wheel{TRACKS.index(T)}_{len(T["wheels"])}'; T['wheels'].append((x, r, r))
        sd = 1 if y > 0 else -1; c = (x, y, r); s.lathe([(r * .56, -w * .42), (r * .70, -w * .5), (r * .88, -w * .49), (r * .97, -w * .42), (r * .985, -w * .3), (r * .985, w * .3), (r * .97, w * .42), (r * .90, w * .49), (r * .885, w * .475), (r * .80, w * .505), (r * .70, w * .5), (r * .69, w * .485), (r * .60, w * .465), (r * .56, w * .42)], c, sd, RUBBER(), 48)
        s.lathe([(r * .585, w * .40), (r * .585, w * .475), (r * .555, w * .475), (r * .535, w * .42), (r * .50, w * .30), (r * .46, w * .20), (r * .33, w * .16), (r * .31, w * .20), (r * .30, w * .30), (r * .22, w * .36), (r * .20, w * .46), (r * .13, w * .48), (r * .02, w * .48)], c, sd, hub, 40); s.lathe([(r * .58, -w * .40), (r * .30, -w * .30), (r * .02, -w * .30)], c, sd, hub, 24)
        for i in range(10): a = i * math.pi / 5; s.cyl(r * .030, .035, (x + r * .40 * math.cos(a), y + sd * w * .19, r + r * .40 * math.sin(a)), STEEL(), (90, 0, 0), n=6, bevel=0)
        for i in range(8): a = i * math.pi / 4; s.cyl(r * .016, .02, (x + r * .255 * math.cos(a), y + sd * w * .335, r + r * .255 * math.sin(a)), STEEL(), (90, 0, 0), n=6, bevel=0)
        v, f = [], []; n = 30
        for i in range(n):
            a = 2 * math.pi * i / n
            for sg in (-1, 1):
                k = len(v); a2 = a + (0 if sg < 0 else math.pi / n)
                for da, dy, dr in ((-.05, .02, 0), (.05, .02, 0), (.05, .48, 0), (-.05, .48, 0), (-.05, .02, 1), (.05, .02, 1), (.05, .48, 1), (-.05, .48, 1)):
                    q = r * .985 + dr * .03; v.append((x + q * math.cos(a2 + da), y + sg * dy * w, r + q * math.sin(a2 + da)))
                f += [tuple(k + e for e in t) for t in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
        s.mesh(v, f, RUBBER(), bevel=0, smooth=False); s.part = keep
    def join(s):
        """Bake modifiers and merge into one mesh, origin at ground level."""
        dg = bpy.context.evaluated_depsgraph_get(); bm = bmesh.new(); mats = []; lay = bm.faces.layers.int.new('part'); done = 0
        for o in s.obs:
            e = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(e); me.transform(o.matrix_world); mp = []
            if o.matrix_world.determinant() < 0: me.flip_normals()
            for m in me.materials:
                if m not in mats: mats.append(m)
                mp.append(mats.index(m))
            for p in me.polygons: p.material_index = mp[p.material_index] if mp else 0
            bm.from_mesh(me); bm.faces.ensure_lookup_table(); lay = bm.faces.layers.int['part']; n = o.get('part', 'body')
            if n not in PARTS: PARTS.append(n)
            for i in range(done, len(bm.faces)): bm.faces[i][lay] = PARTS.index(n)
            done = len(bm.faces)
        for o in s.obs: bpy.data.objects.remove(o)
        me = bpy.data.meshes.new(s.name); bm.to_mesh(me); bm.free()
        for m in mats: me.materials.append(m)
        o = bpy.data.objects.new(s.name, me); bpy.context.collection.objects.link(o); return o
