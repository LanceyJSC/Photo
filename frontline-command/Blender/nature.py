"""Battlefield made from scanned surfaces (see Tools/get_scans.py): ground layers, rocks, dead wood, grass and ruined buildings.
python nature.py <cache dir> <masks|scans|ruins|scatter ...>"""
import sys, os, struct, math, random; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import kit; from kit import *; import battlefield as T; from mathutils import Euler, noise
from export import OUT, DATA, fbx
CACHE = sys.argv[1] if len(sys.argv) > 1 else ''; TEX = os.path.join(OUT, 'Textures')
NEAR, FAR = (-8.5, 8.5, -5., 5.5), (T.X0 - 1, T.X1 + 1, T.Y0 - 1, T.Y1 + 1.5)   # the areas the two ground models' textures cover
TRACK = -2.62   # the dirt track where fights are filmed
RUINS = [(-7.6, 1.2, 12, 0, 2.3), (7.9, .9, -20, 1, 2.5), (-6.9, 6.6, 5, 1, 2.8), (12.6, -5.4, 30, 0, 2.2), (1.6, 7.0, -8, 0, 2.9), (5.6, 7.9, 14, 1, 3.2), (-2.6, 8.4, 20, 0, 3.), (-13, 5, 40, 0, 3.4), (13, 6, -35, 0, 3.6), (9.5, 13, 10, 1, 3.8), (-4, 14, -12, 0, 4.), (3, 13.4, 25, 1, 3.8)]
def step(a, b, x): t = min(1., max(0., (x - a) / (b - a))); return t * t * (3 - 2 * t)
def grassy(x, y): return noise.fractal((x * .9, y * .9, 40), 1., 2., 5)
def rut(x, y): d = y - TRACK - .05 * math.sin(x * .8); return max(math.exp(-((d - s) / .085) ** 2) for s in (-.33, .33)) * step(13., 11., abs(x))

# ---------- pictures ----------
def picture(path, size=None):
    im = bpy.data.images.load(path, check_existing=False); im.colorspace_settings.name = 'Non-Color'
    if size: im.scale(size, size)
    a = np.empty(len(im.pixels), 'f'); im.pixels.foreach_get(a); a = a.reshape(im.size[1], im.size[0], im.channels)[..., :3].copy(); bpy.data.images.remove(im); return a
def store(a, name, q=90):
    h, w = a.shape[:2]; im = bpy.data.images.new(name, w, h, alpha=False); im.colorspace_settings.name = 'Non-Color'; b = np.ones((h, w, 4), 'f'); b[..., :3] = np.clip(a, 0, 1); im.pixels.foreach_set(b.ravel()); im.file_format = 'JPEG'; im.filepath_raw = os.path.join(TEX, f'T_{name}.jpg'); im.save(quality=q); bpy.data.images.remove(im); print('INFO', name, w, h)
def surface(src, name, size=2048, tint=(1, 1, 1), grey=0., files=None):
    d, n, r = files or [f'{CACHE}/surfaces/{src}_{k}.jpg' for k in ('Diffuse', 'nor_gl', 'Rough')]; a = picture(d, size); l = a.mean(2, keepdims=True); store((a * (1 - grey) + l * grey) * np.array(tint, 'f'), name + '_BC')
    a = picture(n, size); a[..., 1] = 1 - a[..., 1]; store(a, name + '_N'); a = picture(r, size); store(np.stack([np.zeros_like(a[..., 0]), a[..., 1 if 'arm' in os.path.basename(r) else 0], np.zeros_like(a[..., 0])], 2), name + '_M')

def spread(a, keep):
    """Fills everything outside keep with the nearest colours, so leaves can be drawn without cutting them out."""
    if min(keep.shape) == 1 or keep.all(): return a
    w = keep.astype('f')[..., None]; half = lambda q: (q[::2, ::2] + q[1::2, ::2] + q[::2, 1::2] + q[1::2, 1::2]) / 4; W = half(w); small = half(a * w) / np.maximum(W, 1e-6); big = spread(small, W[..., 0] > 0).repeat(2, 0).repeat(2, 1); return np.where(keep[..., None], a, big)

# ---------- where each ground layer shows ----------
def mask_rows(job):
    x0, x1, y0, y1, w, h, rows = job; out = []
    for j in rows:
        y = y0 + (y1 - y0) * (j + .5) / h; line = []
        for i in range(w):
            x = x0 + (x1 - x0) * (i + .5) / w; e = .02 + (x1 - x0) / w * .5; z = T.height(x, y); sl = math.hypot(T.height(x + e, y) - T.height(x - e, y), T.height(x, y + e) - T.height(x, y - e)) / (2 * e)
            rt = rut(x, y) if abs(y - TRACK) < 1 else 0; lane = step(.95, .45, abs(y - TRACK)) * step(13., 11., abs(x)); road = math.exp(-(abs(x + 9.2 - .9 * math.sin(y * .22)) / .75) ** 4); near = max([0.] + [step(sc * .95, sc * .45, math.hypot(x - cx, y - cy)) for cx, cy, _, _, sc in RUINS if abs(x - cx) < sc and abs(y - cy) < sc])
            n = grassy(x, y); g = step(-.30, .16, n) * step(.62, .28, sl) * step(-.12, -.05, z) * (1 - .62 * lane) * (1 - .9 * rt) * (1 - .85 * road) * (1 - .8 * near); low = any(math.hypot(x - cx, y - cy) < r for cx, cy, r in T.CRATERS) or abs(abs(y) - T.LANE / 2) < .3; wet = step(-.095, -.165, z) if low and abs(x) < 14 else 0.; wet *= step(16., 9., math.hypot(x, y - 1)); st = min(1, .75 * rt + .85 * road + .9 * near + .35 * step(.1, .5, noise.fractal((x * .6, y * .6, 77), 1., 2., 4)))
            scorch = 1.
            for cx, cy, r in T.CRATERS:
                d = math.hypot(x - cx, y - cy) / r
                if d < 2.2: scorch = min(scorch, .42 + .58 * step(.7, 2.2, d + .25 * noise.noise((x * 5, y * 5, 3))))
            t = 1 + .32 * noise.fractal((x * .35, y * .35, 60), 1., 2., 4); warm = .06 * noise.fractal((x * .5, y * .5, 90), 1., 2., 3); line.append((g, wet, st, *(.5 * t * scorch * k for k in (1 + warm, 1, 1 - warm))))
        out.append(line)
    return rows, out
def masks():
    from multiprocessing import get_context
    for name, (x0, x1, y0, y1), w in (('GroundNear', NEAR, 896), ('GroundFar', FAR, 896)):
        h = 2 * round(w * (y1 - y0) / (x1 - x0) / 2); a = np.zeros((h, w, 6), 'f'); n = 4
        with get_context('fork').Pool(n) as P:
            for rows, out in P.imap_unordered(mask_rows, [(x0, x1, y0, y1, w, h, list(range(k, h, n * 6))) for k in range(n * 6)]): a[rows] = np.array(out, 'f')
        store(a[..., :3], name + '_M', 93); store(a[..., 3:], name + '_Tint', 93)

def edge():
    """Open country beyond the modelled battlefield, so aircraft never see it end. The far ground's texture repeats over it."""
    st = 1.5; xs = [-110 + st * i for i in range(147)]; ys = [-90 + st * i for i in range(90)]; I = {}; v, f = [], []
    def at(x, y):
        if (x, y) not in I: out = max(T.X0 - x, x - T.X1, T.Y0 - y, 0.); I[x, y] = len(v); v.append((x, y, sum(T.height(x + e, y + f) for e in (-.7, 0, .7) for f in (-.7, 0, .7)) / 9 - .06 - .5 * step(4, 0, out) * (out < 0) + .5 * noise.fractal((x * .05, y * .05, 9), 1., 2., 3) * step(0, 25, out)))
        return I[x, y]
    for x in xs[:-1]:
        for y in ys[:-1]:
            if x + st > T.X0 + st and x < T.X1 - st and y + st > T.Y0 + st: continue   # hidden under the battlefield
            f.append((at(x, y), at(x + st, y), at(x + st, y + st), at(x, y + st)))
    me = bpy.data.meshes.new('GroundEdge'); me.from_pydata(v, [], f); me.shade_smooth(); uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', [c for l in me.loops for c in ((v[l.vertex_index][0] - FAR[0]) / (FAR[1] - FAR[0]), (v[l.vertex_index][1] - FAR[2]) / (FAR[3] - FAR[2]))]); o = bpy.data.objects.new('GroundEdge', me); bpy.context.collection.objects.link(o); fbx(o, 'SM_GroundEdge')

# ---------- scanned models ----------
def load(n):
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{CACHE}/mdl/{n}/{n}.gltf'); new = [o for o in bpy.data.objects if o not in old]; bpy.context.view_layer.update(); r = {}
    for o in new:
        if o.type == 'MESH': me = o.data.copy(); me.transform(o.matrix_world); r[o.name] = me
    [bpy.data.objects.remove(o) for o in new]; return r
def slim(me, faces):
    """Cuts the triangle count, keeping the shape and the texture coordinates."""
    o = bpy.data.objects.new('t', me); bpy.context.collection.objects.link(o); me.calc_loop_triangles(); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(1., faces / len(me.loop_triangles)); m.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get(); r = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); return r
def solo(meshes, name, base=0., radius=None):
    """Joins meshes [(mesh, matrix)] into one model, centred, with its lowest point at base times its height."""
    bm = bmesh.new()
    for me, mx in meshes: q = me.copy(); q.transform(mx); bm.from_mesh(q); bpy.data.meshes.remove(q)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); co = np.array([v.co for v in me.vertices]); lo, hi = co.min(0), co.max(0); c = (lo + hi) / 2; s = radius * 2 / max(hi - lo) if radius else 1.; me.transform(Matrix.Scale(s, 4) @ Matrix.Translation((-c[0], -c[1], -(lo[2] + base * (hi[2] - lo[2]))))); me.shade_smooth()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); fbx(o, 'SM_' + name)
def scans():
    f = lambda n, *k: [f'{CACHE}/mdl/{n}/textures/{n}_{q}_1k.jpg' for q in k]
    surface('brown_mud_03', 'Soil', tint=(1.10, .98, .82)); surface('forrest_ground_01', 'Turf', tint=(.66, .66, .44), grey=.35); surface('brown_mud_rocks_01', 'Stones', tint=(1., .95, .86)); surface('brick_wall_006', 'RuinBrick', 1024, tint=(.62, .57, .53), grey=.60); surface('cracked_concrete_wall', 'RuinPlaster', 1024, tint=(.72, .70, .65), grey=.15); surface('bark_brown_02', 'Bark', 512, tint=(.62, .60, .58), grey=.5)
    surface('', 'Stone', 1024, tint=(.92, .88, .80), files=f('rock_moss_set_02', 'diff', 'nor_gl', 'rough')); rocks = list(load('rock_moss_set_02').values()); I = Matrix()
    for i, me in enumerate(rocks[:7]): solo([(slim(me, 1300), I)], f'Stone_{i}', .22, 1.)
    for i, me in enumerate(rocks[:3]): solo([(slim(me, 160), I)], f'Stone_{7 + i}', .2, 1.)
    for n, m, k in (('dead_tree_trunk', 'LogA', 1500), ('dead_tree_trunk_02', 'LogB', 1800), ('tree_stump_02', 'Stump', 1300)): surface('', m, 1024, tint=(.8, .77, .72), files=[next(os.path.join(f'{CACHE}/mdl/{n}/textures', q) for q in os.listdir(f'{CACHE}/mdl/{n}/textures') if s in q) for s in ('diff', 'nor_gl', 'rough' if any('rough' in q for q in os.listdir(f'{CACHE}/mdl/{n}/textures')) else 'arm')]); solo([(slim(next(iter(load(n).values())), k), I)], m, .12)

# ---------- grass, blade by blade ----------
def relief(h, name, k):
    """Writes a height picture as the normal map the game expects."""
    gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k; n = np.stack([-gx, gy, np.ones_like(h)], 2); store(n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5, name, 92)
def grass():
    """Four patches of meadow grass about a metre across: narrow curved blades in clumps, straw among the green, seed heads and flattened dead stems. The texture is 32 blades side by side."""
    r = np.random.default_rng(5); N, C = 1024, 32; w = N // C; y = np.linspace(0, 1, N)[:, None]; bc = np.zeros((N, N, 3), 'f'); h = np.zeros((N, N), 'f'); low = np.repeat(np.repeat(r.random((32, C)), 32, 0), 1, 1)
    low = (low + np.roll(low, 11, 0) + np.roll(low, 23, 0)) / 3
    for c in range(C):
        x = np.linspace(-1, 1, w)[None]; dry = c >= 21; a = np.array((.40, .345, .215) if dry else (.215, .265, .105)) * r.uniform(.80, 1.18) * (1 + r.uniform(-.07, .07, 3)); tip = np.array((.47, .40, .26)); foot = np.array((.27, .245, .15)); t = np.clip((y - r.uniform(.62, .92)) / .22, 0, 1); f = np.clip(1 - y / .22, 0, 1); v = 1 + .10 * np.sin(x * 21 + c) + .07 * r.standard_normal((1, w)); q = (a * (1 - t[..., None]) + tip * t[..., None]) * (1 - f[..., None]) + foot * f[..., None]
        bc[:, c * w:(c + 1) * w] = q * (v * (.80 + .40 * low[:, c:c + 1]) * (1 + .20 * np.exp(-(x / .12) ** 2)))[..., None] * (.62 + .38 * np.clip(y / .35, 0, 1))[..., None]; h[:, c * w:(c + 1) * w] = np.abs(x) * 5 + .5 * np.sin(x * 21 + c)
    store(bc, 'Tuft_BC', 92); relief(h, 'Tuft_N', .5); store(np.stack([np.zeros((N, N)), np.full((N, N), .62), np.zeros((N, N))], 2), 'Tuft_M'); rnd = random.Random(12)
    for q in range(4):
        v, f, uv, nn = [], [], [], []
        def blade(bx, by, a, l, wd, lean, c, seg=3, droop=1., z0=-.02):
            k = len(v); dx, dy = math.cos(a), math.sin(a); tw = a + math.pi / 2 + rnd.uniform(-.6, .6); sx, sy = math.cos(tw), math.sin(tw)
            for i in range(seg + 1):
                t = i / seg; out = l * lean * t ** 1.8; z = z0 + l * (t - .5 * lean * droop * t ** 2.6); ww = wd / 2 * (1 - t ** 2.2 * .97); x, y = bx + dx * out, by + dy * out
                for e in (-1, 1): v.append((x + sx * ww * e, y + sy * ww * e, max(z, .004 if i else z0))); uv.append(((c + .5 + .44 * e) / C, .01 + .98 * t)); nn.append(Vector((dx * .45 + sx * e * .25, dy * .45 + sy * e * .25, 1)).normalized())
            f.extend((k + 2 * i, k + 2 * i + 1, k + 2 * i + 3, k + 2 * i + 2) for i in range(seg))
        dryness = (.25, .40, .60, .33)[q]; col = lambda: rnd.randrange(21, C) if rnd.random() < dryness else rnd.randrange(21)
        for m in range(9):
            r_, a_ = .50 * math.sqrt(rnd.random()), rnd.uniform(0, 6.28); cx, cy = r_ * math.cos(a_), r_ * math.sin(a_); tall = rnd.uniform(.24, .62)
            for i in range(19): a = rnd.uniform(0, 6.28); d = abs(rnd.gauss(0, .045)); blade(cx + d * math.cos(a), cy + d * math.sin(a), a + rnd.uniform(-.5, .5), tall * rnd.uniform(.45, 1.15), rnd.uniform(.007, .012), rnd.uniform(.15, .85), col())
            if rnd.random() < .55:   # a stalk with its seed head
                a = rnd.uniform(0, 6.28); l = tall * rnd.uniform(1.25, 1.6); lean = rnd.uniform(.12, .3); blade(cx, cy, a, l, .0045, lean, rnd.randrange(25, C)); tx, ty, tz = cx + math.cos(a) * l * lean * .86, cy + math.sin(a) * l * lean * .86, l * (.92 - .5 * lean * .8)
                for e in range(5): blade(tx + rnd.uniform(-.006, .006), ty + rnd.uniform(-.006, .006), rnd.uniform(0, 6.28), .085 * rnd.uniform(.7, 1.1), .011, .30, rnd.randrange(26, C), 1, 0, tz - .015 + e * .013)
        for i in range(60): r_, a_ = .62 * math.sqrt(rnd.random()), rnd.uniform(0, 6.28); blade(r_ * math.cos(a_), r_ * math.sin(a_), rnd.uniform(0, 6.28), rnd.uniform(.08, .22), rnd.uniform(.006, .010), rnd.uniform(.3, 1.0), col(), 2)
        for i in range(34): r_, a_ = .60 * math.sqrt(rnd.random()), rnd.uniform(0, 6.28); blade(r_ * math.cos(a_), r_ * math.sin(a_), rnd.uniform(0, 6.28), rnd.uniform(.15, .38), .008, 1.25, rnd.randrange(21, C), 2, 1.45)   # last year's, lying flat
        me = bpy.data.meshes.new(f'Tuft_{q}'); me.from_pydata(v, [], f); me.uv_layers.new(name='UVMap').data.foreach_set('uv', [k for l in me.loops for k in uv[l.vertex_index]]); me.shade_smooth(); me.normals_split_custom_set_from_vertices(nn); o = bpy.data.objects.new(f'Tuft_{q}', me); bpy.context.collection.objects.link(o); print('INFO tuft', len(f)); fbx(o, f'SM_Tuft_{q}')

# ---------- sandbags ----------
def bags():
    """Three filled hessian bags, 60 by 36 cm: pillow corners, creases gathered at the ends, a sewn seam, a woven texture with soil worked into it."""
    r = np.random.default_rng(9); N = 1024; yy, xx = np.mgrid[0:N, 0:N] / N; f = np.fft.fftfreq(N) * N; fr = np.hypot(f[:, None], f[None]); fr[0, 0] = 1
    def cloud(p, lo=1): q = np.real(np.fft.ifft2(np.fft.fft2(r.standard_normal((N, N))) * np.where(fr < lo, 0, fr ** -p))); return (q - q.mean()) / q.std()
    big, mid, fine = cloud(1.7), cloud(1.2, 6), cloud(.4, 60); warp = .0009 * mid; a, b = np.sin((xx + warp) * 2 * np.pi * 128), np.sin((yy + warp) * 2 * np.pi * 96); over = np.sign(np.sin(xx * np.pi * 128) * np.sin(yy * np.pi * 96)); th = np.where(over > 0, np.abs(np.cos(xx * np.pi * 128)), np.abs(np.cos(yy * np.pi * 96))) ** .6
    seam = np.exp(-((yy - .5) / .006) ** 2) + np.exp(-(np.minimum(yy, 1 - yy) / .006) ** 2); stain = np.clip(.5 + .33 * big + .16 * mid, 0, 1)[..., None]; c = np.array((.545, .475, .355)) * (1 - stain) + np.array((.375, .315, .225)) * stain; c = c * (.70 + .34 * th + .05 * fine + .05 * mid)[..., None] * (1 - .25 * seam)[..., None]; store(c, 'Sandbag_BC', 90); relief(th * 1.5 + .35 * fine + 2.2 * cloud(1.6, 3) + 3 * seam, 'Sandbag_N', .45); store(np.stack([np.zeros_like(th), .93 - .05 * th, np.zeros_like(th)], 2), 'Sandbag_M')
    for q in range(3):
        nu, nt = 26, 20; v, uv, F = [], [], []; L, W, H = .0750, .0450, .0215; sd = q * 9.1
        for i in range(nu + 1):
            u = -1 + 2 * i / nu; u = math.copysign(abs(u) ** .8, u); au = abs(u); wu = W * (1 - .30 * au ** 7) * (1 + .05 * noise.noise((u * 2, sd, 1))); hu = max(.0012, H * (1 - au ** 3.4) ** .55)
            for j in range(nt + 1):
                t = 2 * math.pi * j / nt; c, n = math.cos(t), math.sin(t); y, z = wu * math.copysign(abs(c) ** .72, c), hu * math.copysign(abs(n) ** .75, n); pinch = au ** 5; crease = pinch * .0032 * math.sin(7 * c * (1 + .2 * math.sin(sd)) + sd + u) * abs(n); lump = .0036 * noise.fractal((u * 1.6 + sd, c * 1.3, n * 1.3 + sd), 1., 2., 3) * (1 - pinch)
                x = L * u * (1 + .055 * abs(c) ** 5 * pinch - .03 * (1 - abs(c)) * pinch); k = 1 + lump / .03; z = z * k + crease; z = max(z, -H * .80) ; sag = -.006 * (u * .8) ** 2 * (1 if q != 1 else -.4); v.append((x, y * k, z + sag)); uv.append(((u + 1) / 2, j / nt))
        for i in range(nu):
            for j in range(nt): F.append((i * (nt + 1) + j, i * (nt + 1) + j + 1, (i + 1) * (nt + 1) + j + 1, (i + 1) * (nt + 1) + j))
        me = bpy.data.meshes.new(f'Sandbag_{q}'); me.from_pydata(v, [], F); me.uv_layers.new(name='UVMap').data.foreach_set('uv', [k for l in me.loops for k in uv[l.vertex_index]]); me.shade_smooth(); print('INFO bag volume', sum(p.center.dot(p.normal) * p.area for p in me.polygons) > 0); o = bpy.data.objects.new(f'Sandbag_{q}', me); bpy.context.collection.objects.link(o); fbx(o, f'SM_Sandbag_{q}')
def parapets(old, put, rnd):
    """Breastworks where the old bags stood, laid in five sagging courses with headers between the stretchers and a few bags fallen off."""
    done = {(1 if -v[1] > 0 else -1, math.floor((v[0] / 100 + 6.3) / 1.42)) for k, L in old.items() if k.startswith('Sandbag') for v in L}
    for sg, sec in sorted(done):
        x0 = -6.2 + sec * 1.42; line = lambda x: sg * (T.LANE / 2 - .23) + .10 * math.sin(x * 1.3 + sg * T.LANE / 2) + .05 * math.sin(x * 3.7); slump = rnd.uniform(.2, .8)
        for row, n in enumerate((9, 8, 8, 7, 5)):
            x = x0 - .02 + row * .07 + rnd.uniform(-.02, .02); end = x0 + n * .135
            while x < end:
                head = rnd.random() < .22; w = .092 if head else .142; m = x + w / 2; dip = .012 * math.exp(-((m - x0) / 1.1 - slump) ** 2 * 18) * row; y = line(m) + rnd.uniform(-.008, .008) + sg * -.004 * row
                put(f'Sandbag_{rnd.randrange(3)}', m, y, rnd.uniform(.96, 1.05), tilt=.07, sink=-(.012 + row * .0345 - dip), turn=(math.pi / 2 if head else 0) + math.atan2(line(m + .05) - line(m - .05), .1) + rnd.uniform(-.10, .10) + rnd.choice((0, math.pi))); x += w
        for i in range(rnd.randrange(1, 5)): m = x0 + rnd.uniform(-.1, 1.25); put(f'Sandbag_{rnd.randrange(3)}', m, line(m) + rnd.choice((-1, 1)) * rnd.uniform(.09, .20), 1., .25, -.010)

# ---------- ruined buildings, brick by brick ----------
BW, BH, TH = .0575, .01925, .11   # one brick long, one course high, wall thickness, in game units (4 m)
class Shell:
    def __init__(s): s.v, s.f, s.uv = [], [], []
    def quad(s, p, uv): k = len(s.v); s.v += p; s.f.append((k, k + 1, k + 2, k + 3)); s.uv += uv
    def block(s, m, size, rnd):
        """A loose brick or lump, with its texture taken from a random spot."""
        a, b, c = (q / 2 for q in size); P = [m @ Vector((x, y, z)) for z in (-c, c) for x, y in ((-a, -b), (a, -b), (a, b), (-a, b))]; u, w = rnd.random(), rnd.random()
        for q in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): e, h = (P[q[1]] - P[q[0]]).length / .575, (P[q[2]] - P[q[1]]).length / .575; s.quad([P[i] for i in q], [(u, w), (u + e, w), (u + e, w + h), (u, w + h)])
    def save(s, name):
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in s.v], [], s.f); uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', [c for q in s.uv for c in q]); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); fbx(o, 'SM_' + name)
def wall(br, pl, a, b, top, holes, plaster, seed, rnd):
    """A broken wall from a to b (ground points). top(t) is its height; bricks are missing along the break and round the holes; plaster has fallen off in patches."""
    d = b - a; L = d.length; d.normalize(); out = Vector((d.y, -d.x, 0)); nx = max(3, round(L / BW)); nz = 192; keep = {}
    def solid(u, z):   # is there still wall here? The break is a line with big steps and small ones
        if not 0 <= u <= 1: return False
        x = u * L; ragged = .10 * noise.fractal((x * 4 + seed, z * 3, 3), 1., 2., 4)
        if z > top(u) + ragged or z > .30 and noise.fractal((x * 2.6 + seed, z * 2.8, 9), 1., 2., 4) > .74 - .35 * z: return False
        return not any(abs(u - hu) * L < hw / 2 + max(0., .11 * noise.fractal((z * 5 + seed, hu * 9, 1), 1., 2., 4)) and z0 - .01 < z < z1 + max(0., .16 * noise.fractal((x * 5, seed, 2), 1., 2., 4)) for hu, hw, z0, z1 in holes)
    for j in range(nz):
        for i in range(nx):
            u0 = (i + .5 * (j % 2)) / nx; z = (j + .5) * BH; q = [k for k in range(5) if solid(u0 + (k + .5) / 5 / nx, z)]
            if q: keep[i, j] = (q[0] / 5, 1 - (q[-1] + 1) / 5)   # how much of the brick has gone at each end
    for j in range(nz):   # nothing thinner than three bricks stands for long
        run = []
        for i in range(nx + 1):
            if (i, j) in keep: run.append((i, j)); continue
            if len(run) < 3: [keep.pop(q) for q in run]
            run = []
    seen, todo = {}, [(0, q) for q in keep if q[1] == 0]   # whatever nothing holds up has fallen: a brick may lean out at most four from the one that carries it
    for reach in range(5):
        todo, now = [], [q for r, q in todo if r == reach]
        while now:
            q = now.pop()
            if q in seen: continue
            seen[q] = reach; i, j = q; e = j % 2; now += [w for w in ((i, j + 1), (i - 1 + 2 * e, j + 1)) if w in keep and w not in seen]; todo += [(reach + 1, w) for w in ((i - 1, j), (i + 1, j)) if w in keep]
    keep = {q: v for q, v in keep.items() if q in seen}
    G = lambda i, j, s: a + d * ((i + .5 * (j % 2)) * BW) + out * s + Vector((0, 0, j * BH)); z = lambda q: Vector((0, 0, q))
    for i, j in keep:
        bare = not plaster or noise.fractal((i * .11 + seed, j * .05, 4), 1., 2., 3) > .30 or any((i + e, j + f) not in keep for e in (-1, 0, 1) for f in (0, 1, 2, 3)); m = br if bare else pl; o = TH / 2 - (.006 if bare and plaster else 0) + rnd.uniform(-.002, .002); tile = .575 if bare else .80
        lo, hi, jag = (i - 1, j) not in keep, (i + 1, j) not in keep, rnd.random() < .72   # bricks along a break are snapped off raggedly
        snap = lambda k: min(.8, max(0., k + (rnd.uniform(-.12, .12) if jag else 0))) * BW
        c0, c1 = ({e: snap(keep[i, j][w]) if t else 0. for e in (1, -1)} for w, t in ((0, lo), (1, hi)))
        up = [k for k in ((i, j + 1), (i - 1 + 2 * (j % 2), j + 1)) if k in keep]; h = {e: BH * (1 - (rnd.uniform(0, .45) if len(up) == 0 and jag else 0)) for e in (0, 1, 2, 3)}
        A, B, C_, D_ = G(i, j, o) + d * c0[1], G(i + 1, j, o) - d * c1[1], G(i + 1, j, -o) - d * c1[-1], G(i, j, -o) + d * c0[-1]
        for s, p0, p1, h0, h1 in ((1, A, B, h[0], h[1]), (-1, D_, C_, h[3], h[2])):
            u0, u1, v0, v1 = (i + .5 * (j % 2)) * BW / tile, (i + 1 + .5 * (j % 2)) * BW / tile, j * BH / tile, (j + 1) * BH / tile; q, t = [p0, p1, p1 + z(h1), p0 + z(h0)], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]; m.quad(q if s > 0 else q[::-1], t if s > 0 else t[::-1])
        if len(up) < 2: br.quad([A + z(h[0]), B + z(h[1]), C_ + z(h[2]), D_ + z(h[3])], [(0, .1), (.1, .1), (.1, .29), (0, .29)])
        if (i, j - 1) not in keep and j: br.quad([D_, C_, B, A], [(0, .1), (.1, .1), (.1, .29), (0, .29)])
        if lo: br.quad([D_, A, A + z(h[0]), D_ + z(h[3])], [(.3, .1), (.49, .1), (.49, .1335), (.3, .1335)])
        if hi: br.quad([B, C_, C_ + z(h[2]), B + z(h[1])], [(.3, .1), (.49, .1), (.49, .1335), (.3, .1335)])
def ruins():
    br, pl = Shell(), Shell(); rnd = random.Random(21); beams = Kit('RuinTimber'); wood = simple('OldWood', (.075, .052, .034), .92, noise=.5, nscale=8, bump=.6)
    for n, (cx, cy, rot, brick, sc) in enumerate(RUINS):
        cr, sr = math.cos(R(rot)), math.sin(R(rot)); W = lambda x, y, z=0.: Vector((cx + (x * cr - y * sr) * sc, cy + (x * sr + y * cr) * sc, z)); floor = min(T.height(*W(x, y)[:2]) for x in (-.4, 0, .4) for y in (-.3, 0, .3)) - .10
        full = rnd.uniform(.50, .66) * sc; walls = [((-.4, -.3), (.4, -.3)), ((-.4, .3), (-.4, -.3)), ((.4, -.3), (.4, .3)), ((.4, .3), (-.4, .3))]
        for w, (a, b) in enumerate(walls):
            if w == 3 and rnd.random() < .45: continue
            L = math.dist(a, b) * sc; s = n * 7.3 + w * 3.1; low = .22 if w in (0, 3) else .32; top = lambda t, s=s, low=low: full * min(1.15, max(low * .5, low + 1.15 * (abs(t - .5) * 1.1) ** 1.2 + .75 * noise.fractal((t * 2.1 + s, s * .7, 1.5), 1., 2., 4))) + .10
            k = max(1, int(L / .75)); holes = [((i + .5) / k, .30, .34, .72) if (i + w + n) % 3 else ((i + .5) / k, .27, 0., .66) for i in range(k)]; wall(br, pl, W(*a, floor), W(*b, floor), top, holes, not brick, s, rnd)
        for i in range(int(95 * sc)):   # fallen bricks, thickest along the walls
            a, b = rnd.choice(walls); t = rnd.random(); p = W(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t); r = abs(rnd.gauss(0, .16)) + .03; g = rnd.uniform(0, 6.28); x, y = p.x + r * math.cos(g), p.y + r * math.sin(g); big = rnd.random() < .10; size = [q * rnd.uniform(1.4, 3.4) for q in (.05, .045, .028)] if big else (.055, .026, .017)
            heap = .10 * math.exp(-(r / .16) ** 2) * rnd.random(); (pl if big and not brick else br).block(Matrix.Translation((x, y, T.height(x, y) + size[2] * .3 + heap)) @ Euler((rnd.uniform(-.6, .6), rnd.uniform(-.6, .6), rnd.uniform(0, 6.28))).to_matrix().to_4x4(), size, rnd)
        for i in range(4): p, q = W(rnd.uniform(-.32, .32), -.24), W(rnd.uniform(-.32, .32), .26); beams.rod((p.x, p.y, T.height(p.x, p.y) + .02), (q.x, q.y, floor + .1 + rnd.uniform(.3, .75) * full), .022, wood, n=6)
    print('INFO bricks', len(br.f), len(pl.f)); br.save('RuinBrick'); pl.save('RuinPlaster'); from export import full as bakeall; bakeall(beams.join(), 'RuinTimber', 512, samples=2)

# ---------- where everything stands ----------
def scatter():
    """Rewrites scatter.bin: new rocks, dead wood and grass; the sandbag walls and trees stay where they were."""
    p = os.path.join(DATA, 'scatter.bin'); f = open(p, 'rb'); old = {}
    for _ in range(struct.unpack('<i', f.read(4))[0]): n, c = struct.unpack('<16si', f.read(20)); old[n.split(b'\0')[0].decode()] = [struct.unpack('<8f', f.read(32)) for _ in range(c)]
    G = {k: v for k, v in old.items() if k.startswith('Bark_')}; open_ = lambda v: abs(v[0]) < 1750 and 90 < v[1] < 620   # no trees between the camera and a fight
    G.update({k.replace('Tree', 'Bark_'): v for k, v in old.items() if k.startswith('Tree')}); rnd = random.Random(31)
    for k in G: G[k] = [v for v in G[k] if not (k.startswith('Bark') and open_(v))]
    def put(name, x, y, sc, tilt=0., sink=0., turn=None):
        q = Euler((rnd.uniform(-tilt, tilt), rnd.uniform(-tilt, tilt), rnd.uniform(0, 6.283) if turn is None else turn)).to_quaternion(); G.setdefault(name, []).append((x * 100, -y * 100, (T.height(x, y) - sink) * 100, -q.x, q.y, -q.z, q.w, sc))
    track = lambda x, y, w: abs(y - TRACK) < w and abs(x) < 12.6; house = lambda x, y, k=.62: any(math.hypot(x - cx, y - cy) < sc * k for cx, cy, _, _, sc in RUINS); wide = lambda: (rnd.uniform(-17, 17), rnd.uniform(-7, 17))
    parapets(old, put, rnd); n = 0
    while n < 6200:   # grass grows in the same patches as the turf in the ground texture
        x, y = (rnd.uniform(-9, 9), rnd.uniform(-5.2, 6)) if n < 4600 else wide(); g = grassy(x, y)
        if g < -.14 or T.height(x, y) < -.07 or house(x, y, .42) or rnd.random() > .35 + 2 * (g + .14) or abs(abs(y - TRACK) - .33) < .12 and abs(x) < 12: continue
        put(f'Tuft_{rnd.randrange(4)}', x, y, rnd.uniform(.19, .34) * (.7 if track(x, y, .9) else 1.), .08, .004); n += 1
    for i in range(1500): x, y = wide(); track(x, y, .30) or put(f'Stone_{7 + rnd.randrange(3)}', x, y, rnd.uniform(.010, .036), .5, .003)
    for i in range(190):
        x, y = wide()
        if not (track(x, y, 1.05) or house(x, y)): put(f'Stone_{rnd.randrange(7)}', x, y, rnd.uniform(.05, .13) if rnd.random() < .8 else rnd.uniform(.15, .30), .25)
    for m, c, s in (('LogA', 16, .30), ('LogB', 12, .27), ('Stump', 14, .27)):
        for i in range(c):
            x, y = wide()
            while abs(x) < 17.5 and -6.2 < y < -.9 or house(x, y) or abs(y) < .5: x, y = wide()
            put(m, x, y, s * rnd.uniform(.8, 1.3), .06, .01)
    for q in range(4):   # thin blades fill in further away
        for v in old.get(f'Grass{q}', [])[::3 if 'Tree0' in old else 1]: x, y = v[0] / 100, -v[1] / 100; grassy(x, y) > -.1 and not house(x, y, .42) and G.setdefault(f'Grass{q}', []).append((*v[:7], min(1.2, v[7])))
    with open(p, 'wb') as F:
        F.write(struct.pack('<i', len(G)))
        for n, L in sorted(G.items()): F.write(struct.pack('<16si', n.encode(), len(L))); [F.write(struct.pack('<8f', *v)) for v in L]
    print('INFO scatter', {k: len(v) for k, v in sorted(G.items())})
def trees():
    """The bare trees again, with scanned bark wrapped round them."""
    T.trees(random.Random(11)); seen = {}
    for o in list(bpy.context.scene.objects):
        if o.type == 'MESH' and o.data.name.startswith('SM_Tree'): seen.setdefault(o.data.name, o.data)
    for i, (n, me) in enumerate(sorted(seen.items())):
        me = me.copy(); uv = me.uv_layers.new(name='UVMap')
        for p in me.polygons:
            for a, l in enumerate(p.loop_indices): c = me.vertices[me.loops[l].vertex_index].co; uv.data[l].uv = ((0, 1, 1, 0)[a] * .33 + (p.index % 3) * .33, c.length * 2.2)
        o = bpy.data.objects.new('t', me); bpy.context.collection.objects.link(o); fbx(o, f'SM_Bark_{i}')
if __name__ == '__main__':
    for j in sys.argv[2:]: kit.reset(); dict(masks=masks, edge=edge, scans=scans, ruins=ruins, scatter=scatter, trees=trees, grass=grass, bags=bags)[j]()
