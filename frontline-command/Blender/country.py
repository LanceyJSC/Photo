"""The country beyond the battlefield: woods, hedges, farm buildings and pylons that show how big the land is.
python country.py <cache dir from Tools/get_scans.py> <land|cards|trees|farm|places ...>
cards: photographs the scanned trees and bushes from two sides, for the thousands that stand far away (T_Wood_BC.png, SM_Wood_0..3)
land:  two and a half kilometres of rolling fields, woods and lanes in every direction (SM_Country, T_Country_BC.jpg)
trees: the same scanned trees as full models, for those on the battlefield itself (SM_Oak_*, SM_Ash_*)
farm:  houses, a barn, a church and pylons (SM_House, SM_Barn, SM_Church, SM_Pylon)
places: where everything stands (Content/Data/country.bin, the same layout as scatter.bin)"""
import sys, os, struct, math, random; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import kit; from kit import *; import battlefield as T, nature; from mathutils import Euler, noise
from export import DATA, fbx
CACHE = sys.argv[1] if len(sys.argv) > 1 else ''; TEX = nature.TEX
KINDS = [('fir_sapling_medium', 3.4), ('island_tree_02', 2.6), ('tree_small_02', 2.2), ('shrub_04', .55)]   # and how tall each stands in the game, in units of 4 m
PX = 512
def cards():
    sheet = np.zeros((PX * 2, PX * 4, 4), 'f'); wide = []
    for i, (n, tall) in enumerate(KINDS):
        kit.reset(); sc = bpy.context.scene; bpy.ops.import_scene.gltf(filepath=f'{CACHE}/mdl/{n}/{n}.gltf'); bpy.context.view_layer.update(); obs = [o for o in bpy.data.objects if o.type == 'MESH']
        if n.startswith(('shrub', 'fir')): obs = sorted(obs, key=lambda o: -max(o.dimensions))[:1]   # one of several
        for o in list(bpy.data.objects):
            if o.type == 'MESH' and o not in obs: bpy.data.objects.remove(o)
        co = np.array([o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]); lo, hi = co.min(0), co.max(0); c = (lo + hi) / 2; size = max(hi[2] - lo[2], (hi - lo)[:2].max() * 1.02)
        for m in bpy.data.materials:   # plain leaves and bark: no shine, seen in even light, so the game can light them itself
            b = next((q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED'), None) if m.use_nodes else None
            if b: b.inputs['Roughness'].default_value = 1; [m.node_tree.links.remove(l) for k in ('Roughness', 'Metallic') for l in list(b.inputs[k].links)]; b.inputs['Metallic'].default_value = 0; b.inputs['Specular IOR Level'].default_value = 0
        w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.1
        cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.ortho_scale = size; cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam; r = sc.render; r.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 3; r.film_transparent = True; r.resolution_x = r.resolution_y = PX; sc.view_settings.view_transform = 'Standard'; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; r.threads_mode = 'FIXED'; r.threads = int(os.environ.get('THREADS', 2))
        for v in range(2):
            a = v * math.pi / 2; d = Vector((math.sin(a), -math.cos(a), 0)); cam.location = Vector((c[0], c[1], lo[2] + size / 2)) + d * size * 3; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); cd.clip_end = size * 10; r.filepath = f'/tmp/card_{i}_{v}.png'; bpy.ops.render.render(write_still=True)
            im = bpy.data.images.load(r.filepath); p = np.empty(PX * PX * 4, 'f'); im.pixels.foreach_get(p); p = p.reshape(PX, PX, 4); p[..., :3] = np.where(p[..., 3:] > .02, p[..., :3] / np.maximum(p[..., 3:], .02), 0).clip(0, 1); p[..., :3] = nature.spread(p[..., :3], p[..., 3] > .35); sheet[(1 - v) * PX:(2 - v) * PX, i * PX:(i + 1) * PX] = p; print('INFO card', n, v, round(float((p[..., 3] > .4).mean()), 2), p[..., :3][p[..., 3] > .4].mean(0).round(2))
        wide.append(size / (hi[2] - lo[2]))
    kit.reset(); im = bpy.data.images.new('w', PX * 4, PX * 2, alpha=True); im.alpha_mode = 'CHANNEL_PACKED'; im.pixels.foreach_set(sheet.ravel()); im.file_format = 'PNG'; im.filepath_raw = os.path.join(TEX, 'T_Wood_BC.png'); im.save()
    for i, (n, tall) in enumerate(KINDS):   # two pictures crossed, with normals that point outwards and up as on a real crown
        bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); h = tall * wide[i]
        for v in range(2):
            a = v * math.pi / 2; x = Vector((math.cos(a), math.sin(a), 0)) * h / 2; q = [bm.verts.new(p) for p in (-x, x, x + Vector((0, 0, h)), -x + Vector((0, 0, h)))]; f = bm.faces.new(q)
            for l, (s, t) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = ((i + .004 + s * .992) / 4, (1 - v + .004 + t * .992) / 2)
        me = bpy.data.meshes.new(f'Wood_{i}'); bm.to_mesh(me); bm.free(); me.normals_split_custom_set_from_vertices([(Vector((v.co.x, v.co.y, 0)).normalized() * .7 + Vector((0, 0, .7 if v.co.z > .1 else .5))).normalized() for v in me.vertices]); o = bpy.data.objects.new(f'Wood_{i}', me); bpy.context.collection.objects.link(o); fbx(o, f'SM_Wood_{i}')

# ---------- the land ----------
REACH = 620.   # 2.5 km
def soft(a, b, v): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def vn(x, y, size, seed, octaves=4):
    """Smooth noise from about -1 to 1 for whole arrays at once."""
    r = 0; amp = 1; tot = 0
    for o in range(octaves):
        G = np.random.default_rng(seed * 100 + o).random((256, 256)) * 2 - 1; u, v = np.asarray(x) / size * 2 ** o + 91.3, np.asarray(y) / size * 2 ** o + 47.7; i, j = np.floor(u).astype(int), np.floor(v).astype(int); a, b = u - i, v - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b); g = lambda p, q: G[(i + p) % 256, (j + q) % 256]
        r = r + amp * ((g(0, 0) * (1 - a) + g(1, 0) * a) * (1 - b) + (g(0, 1) * (1 - a) + g(1, 1) * a) * b); tot += amp * .62; amp *= .5
    return r / tot
def out(x, y): return np.maximum(np.maximum(T.X0 - x, x - T.X1), np.maximum(T.Y0 - y, y - T.Y1))
def rise(x, y):
    """Broad hills: the land climbs away from the battlefield, so that field after field can be seen behind each other."""
    d = np.maximum(out(x, y), 0); return soft(0, 60, d) * (.030 * d + 3.4 * vn(x, y, 95, 5, 3) + 11 * soft(90, 420, d) * vn(x, y, 260, 6, 3)) + soft(330, 600, d) * 13
def fields(x, y):
    """Which field a place lies in, and how far it is from the field's edge."""
    u = x * .94 + y * .34 + 9 * vn(x, y, 120, 7, 2); v = -x * .34 + y * .94 + 9 * vn(x, y, 120, 8, 2); row = np.floor(v / 27); u = u + 17 * (row % 2) + 6 * np.sin(row * 2.7); w = 38 + 9 * np.sin(row * 1.9); col = np.floor(u / w)
    e = np.minimum(np.minimum(u - col * w, (col + 1) * w - u), np.minimum(v - row * 27, (row + 1) * 27 - v)); return (np.abs(np.sin(row * 12.9898 + col * 78.233) * 43758.5453) % 1), e, (row * 7 + col * 3) % 5
def wooded(x, y): d = out(x, y); return soft(.16, .30, vn(x, y, 62, 9, 3) - .25 * soft(26, 8, d) + .10 * soft(150, 500, d))
VILLAGES = [(-74, 118), (96, 190), (-190, 60), (20, 330)]
def village(x, y): return np.min([np.hypot(x - a, y - b) for a, b in VILLAGES], 0)
ZOOM = float(np.arcsinh(REACH / 60))
def warp(u): return .5 + .5 * np.arcsinh(u / 60) / ZOOM   # the picture gives nearby land more of its pixels
def land():
    ax = [0.]; st = 1.5
    while ax[-1] < REACH: ax.append(ax[-1] + st); st *= 1.0 if ax[-1] < 48 else 1.035
    ax = np.array(ax); xs = np.concatenate((-ax[:0:-1], ax)); ys = xs + 0; X, Y = np.meshgrid(xs, ys); D = out(X, Y); Z = rise(X, Y); near = D < 60
    cx, cy = np.clip(X, T.X0, T.X1), np.clip(Y, T.Y0, T.Y1); memo = {}
    def base(x, y):
        k = (round(float(x), 2), round(float(y), 2))
        if k not in memo: memo[k] = sum(T.height(k[0] + e, k[1] + f) for e in (-.7, 0, .7) for f in (-.7, 0, .7)) / 9
        return memo[k]
    Z = Z + np.vectorize(base)(cx, cy) * (1 - .6 * soft(0, 200, D)) - .06 - .5 * soft(0, -4, D) + .25 * vn(X, Y, 14, 11, 3) * soft(2, 20, D); n = len(xs); I = np.arange(n * n).reshape(n, n)
    f = [(I[j, i], I[j, i + 1], I[j + 1, i + 1], I[j + 1, i]) for j in range(n - 1) for i in range(n - 1) if D[j:j + 2, i:i + 2].max() > -2.5]
    me = bpy.data.meshes.new('Country'); me.from_pydata(np.stack((X, Y, Z), -1).reshape(-1, 3).tolist(), [], [tuple(map(int, q)) for q in f]); me.shade_smooth(); uv = me.uv_layers.new(name='UVMap'); vi = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', vi); uv.data.foreach_set('uv', np.stack((warp(X.ravel()[vi]), warp(Y.ravel()[vi])), -1).astype('f').ravel())
    o = bpy.data.objects.new('Country', me); bpy.context.collection.objects.link(o); bm = bmesh.new(); bm.from_mesh(me); [bm.verts.remove(v) for v in list(bm.verts) if not v.link_faces]; bm.to_mesh(me); fbx(o, 'SM_Country'); np.savez_compressed(os.path.join(CACHE, 'land.npz'), xs=xs, Z=Z.astype('f')); print('INFO land', len(me.polygons), 'faces', Z.min().round(1), Z.max().round(1))
    # painted from the air: every pixel knows which field it is in
    from PIL import Image
    N = 4096; t = (np.arange(N) + .5) / N * 2 - 1; g = 60 * np.sinh(t * ZOOM); img = np.zeros((N, N, 3), 'f'); S = lambda n: np.asarray(Image.open(f'{CACHE}/surfaces/{n}_Diffuse.jpg').convert('RGB').resize((1024, 1024))).astype('f') / 255
    lin = lambda c: c ** 2.2; tx = {k: lin(S(n)) for k, n in dict(plough='farm_furrows', soil='brown_mud_03', wood='forrest_ground_01').items()}; tile = lambda im, x, y, s: im[(y / s * 1024).astype(int) % 1024, (x / s * 1024).astype(int) % 1024]
    P = lambda n: np.asarray(Image.open(os.path.join(TEX, n)).convert('RGB').resize((1024, 1024))).astype('f') / 255; k, tint = P('T_GroundFar_M.jpg'), P('T_GroundFar_Tint.jpg'); q = np.clip(k * (2.4, 1, 2.2) + (-.86, 0, -.77), 0, 1).astype('f')   # the battlefield as M_Ground shows it from far off, to join on to
    fr = np.array((.112, .069, .032), 'f') * (1 - q[..., :1]) + np.array((.106, .0955, .028), 'f') * q[..., :1]; fr = (fr * (1 - q[..., 2:]) + np.array((.092, .063, .032), 'f') * q[..., 2:]) * tint * 2; print('INFO battlefield colour', fr.mean((0, 1)).round(3))
    kinds = np.array([(.118, .108, .046), (.088, .098, .036), (.165, .135, .070), (.105, .083, .054), (.132, .122, .052)], 'f')   # pasture, young wheat, stubble, plough, meadow
    for j in range(0, N, 256):
        y = g[j:j + 256][:, None] * np.ones((1, N)); x = np.ones((len(y), 1)) * g[None]; r, e, k = fields(x, y); d = out(x, y); k = k.astype(int); c = kinds[k] * (.82 + .36 * r[..., None]); grain = tile(tx['plough'], x, y, 9.); grain = grain / grain.mean((0, 1)); c = c * np.where((k == 3)[..., None], grain, .75 + .25 * grain); mott = 1 + .20 * vn(x, y, 9, 21, 5) + .16 * vn(x, y, 1.3, 22, 2); c *= mott[..., None]
        lines = .5 + .5 * np.sin((x * .94 + y * .34) * 6.283 / 3.4); c *= (1 - .12 * (lines > .93) * (k != 0) * soft(260, 120, d))[..., None]   # tramlines
        verge = soft(1.3, .3, e)[..., None]; c = c * (1 - verge) + np.array((.060, .066, .026)) * verge; w = wooded(x, y)[..., None]; c = c * (1 - w) + tile(tx['wood'], x, y, 5.) * .30 * w; v = soft(16, 6, village(x, y))[..., None]; c = c * (1 - .6 * v) + np.array((.12, .105, .08)) * .6 * v
        lane = soft(.75, .45, np.abs(e - 1.1) + 9 * (r > .45)); c = c * (1 - .75 * lane[..., None]) + np.array((.21, .18, .13)) * .75 * lane[..., None]; mx, my = np.clip(x, 2 * T.X0 - x, 2 * T.X1 - x), y; W, H = nature.FAR[1] - nature.FAR[0], nature.FAR[3] - nature.FAR[2]; near = fr[(1023 - ((y - nature.FAR[2]) / H * 1024).astype(int)) % 1024, ((x - nature.FAR[0]) / W * 1024).astype(int) % 1024]; b = soft(3, 30, d + 7 * vn(x, y, 11, 23, 3))[..., None]; img[j:j + 256] = near * (1 - b) + c * b
    Image.fromarray(((img.clip(0, 1) ** (1 / 2.2))[::-1] * 255 + .5).astype('u1')).save(os.path.join(TEX, 'T_Country_BC.jpg'), quality=90); Image.new('RGB', (16, 16), (0, 244, 0)).save(os.path.join(TEX, 'T_Country_M.jpg'))

# ---------- trees close by ----------
NEAR = {'Oak': ('island_tree_02', 2.9, 3600, 5200, 2300), 'Ash': ('tree_small_02', 2.5, 3000, 4200, 2000)}   # scan, height, triangles of trunk and of branches, sprigs of leaves
def plain(): 
    """Even light and nothing shiny, for photographing leaves that the game will light itself."""
    sc = bpy.context.scene; r = sc.render
    for m in bpy.data.materials:
        b = next((q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED'), None) if m.use_nodes else None
        if b: [m.node_tree.links.remove(l) for k in ('Roughness', 'Metallic') for l in list(b.inputs[k].links)]; b.inputs['Roughness'].default_value = 1; b.inputs['Metallic'].default_value = 0; b.inputs['Specular IOR Level'].default_value = 0
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.1; cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
    r.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 3; r.film_transparent = True; r.resolution_x = r.resolution_y = PX; sc.view_settings.view_transform = 'Standard'; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; r.threads_mode = 'FIXED'; r.threads = int(os.environ.get('THREADS', 2)); return cam
def shot(cam, at, way, size, path):
    cam.data.ortho_scale = size; cam.location = at + way * size * 4; cam.rotation_euler = (-way).to_track_quat('-Z', 'Y').to_euler(); cam.data.clip_end = size * 10; bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(path); p = np.empty(PX * PX * 4, 'f'); im.pixels.foreach_get(p); p = p.reshape(PX, PX, 4)
    p[..., :3] = np.where(p[..., 3:] > .02, p[..., :3] / np.maximum(p[..., 3:], .02), 0).clip(0, 1); p[..., :3] = nature.spread(p[..., :3], p[..., 3] > .35); return p
def trees():
    from PIL import Image
    for name, (n, tall, wood, twigs, sprigs) in NEAR.items():
        kit.reset(); bpy.ops.import_scene.gltf(filepath=f'{CACHE}/mdl/{n}/{n}.gltf'); bpy.context.view_layer.update(); obs = [o for o in bpy.data.objects if o.type == 'MESH']; parts = []
        def pts(me): a = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', a); return a.reshape(-1, 3)
        for o in obs: o.data.transform(o.matrix_world); o.matrix_world = Matrix()
        co = np.concatenate([pts(o.data) for o in obs]); lo, hi = co.min(0), co.max(0); low = co[co[:, 2] < lo[2] + .03 * (hi[2] - lo[2])]; k = tall / (hi[2] - lo[2]); shift = Matrix.Scale(k, 4) @ Matrix.Translation(-Vector((*low[:, :2].mean(0).tolist(), float(lo[2]))))
        for o in obs:
            o.data.transform(shift)
            for i, m in enumerate(o.data.materials): parts.append((m, o, i))
        for m, o, i in parts:
            me = o.data
            mi = np.empty(len(me.polygons), 'i'); me.polygons.foreach_get('material_index', mi); kind = 'Leaf' if 'lea' in m.name.lower() else 'Branch' if 'branch' in m.name.lower() else 'Trunk'; img = next(q.image for q in m.node_tree.nodes if q.type == 'TEX_IMAGE' and 'diff' in q.image.filepath)
            if kind != 'Leaf':
                bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != i], context='FACES'); q = bpy.data.meshes.new('t'); bm.to_mesh(q); bm.free(); q = nature.slim(q, wood if kind == 'Trunk' else twigs); q.shade_smooth(); q.materials.clear(); ob = bpy.data.objects.new(name + kind, q); bpy.context.collection.objects.link(ob); fbx(ob, f'SM_{name}{kind}'); bpy.data.objects.remove(ob)
                px = np.empty(img.size[0] * img.size[1] * 4, 'f'); img.pixels.foreach_get(px); px = px.reshape(img.size[1], img.size[0], 4)[::-1]; Image.fromarray((px[..., :3].clip(0, 1) * 255 + .5).astype('u1')).resize((1024, 1024), 1).save(os.path.join(TEX, f'T_{name}{kind}_BC.jpg'), quality=90); Image.new('RGB', (16, 16), (0, 235, 0)).save(os.path.join(TEX, f'T_{name}{kind}_M.jpg')); continue
            # leaves: photographed a sprig at a time, then hung through the crown where the scan has them
            c = np.empty(len(me.polygons) * 3, 'f'); me.polygons.foreach_get('center', c); c = c.reshape(-1, 3)[mi == i]; rng = np.random.default_rng(3); c = c[rng.integers(0, len(c), 30000)]; at = c[rng.integers(0, len(c), sprigs)]
            for _ in range(8): own = np.concatenate([((c[q:q + 4000, None] - at[None]) ** 2).sum(2).argmin(1) for q in range(0, len(c), 4000)]); cnt = np.maximum(np.bincount(own, minlength=sprigs), 1); at = np.stack([np.bincount(own, c[:, q], sprigs) / cnt for q in range(3)], 1)
            rad = np.sqrt(np.bincount(own, ((c - at[own]) ** 2).sum(1), sprigs) / cnt) * 1.55; big = float(np.median(rad)); mid = np.median(at, 0); order = np.argsort(np.abs(rad - big) - .0004 * cnt)[:4]
        cam = plain(); sheet = np.zeros((PX * 2, PX * 2, 4), 'f'); every = [(o.data, o) for o in obs]
        for j, s_ in enumerate(order):   # only what lies inside the sprig is left in the picture
            tmp = []
            for me, o in every:
                P = pts(me); near = ((P - at[s_]) ** 2).sum(1) < (rad[s_] * 1.12) ** 2; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[q] for q in np.nonzero(~near)[0]], context='VERTS'); bark = [i for i, m in enumerate(me.materials) if not any(w in m.name.lower() for w in ('lea', 'branch'))]; bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in bark], context='FACES'); q = bpy.data.meshes.new('t'); bm.to_mesh(q); bm.free(); [q.materials.append(m) for m in me.materials]; ob = bpy.data.objects.new('t', q); bpy.context.collection.objects.link(ob); tmp.append(ob); o.hide_render = True
            way = Vector((at[s_] - mid).tolist()).normalized(); sheet[(1 - j // 2) * PX:(2 - j // 2) * PX, (j % 2) * PX:(j % 2 + 1) * PX] = shot(cam, Vector(at[s_].tolist()), way, float(rad[s_]) * 2.3, f'/tmp/sprig_{name}_{j}.png'); [bpy.data.objects.remove(q) for q in tmp]
        Image.fromarray((sheet[::-1].clip(0, 1) * 255 + .5).astype('u1')).save(os.path.join(TEX, f'T_{name}Leaf_BC.png')); bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); rnd = random.Random(8)
        for p_, r_ in zip(at, rad):
            for _ in range(2):
                e = Euler((rnd.gauss(0, .5) + 1.571, 0, rnd.uniform(0, 6.283))).to_matrix() @ Matrix.Rotation(rnd.uniform(-.6, .6), 3, 'Z'); h = float(r_) * 1.25; q = [bm.verts.new(Vector(p_.tolist()) + e @ Vector((a * h, b * h, 0))) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; f = bm.faces.new(q); j = rnd.randrange(4)
                for l, (a, b) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = ((j % 2 + .01 + a * .98) / 2, (1 - j // 2 + .01 + b * .98) / 2)
        me = bpy.data.meshes.new('t'); bm.to_mesh(me); m0 = Vector(mid.tolist()) - Vector((0, 0, .15 * tall)); me.normals_split_custom_set_from_vertices([((v.co - m0).normalized() + Vector((0, 0, .3))).normalized() for v in me.vertices]); ob = bpy.data.objects.new(name + 'Leaf', me); bpy.context.collection.objects.link(ob); fbx(ob, f'SM_{name}Leaf'); print('INFO', name, 'sprig', round(big, 3), len(me.polygons))

# ---------- buildings and pylons ----------
def farm():
    from export import full, merge, select
    brick, white, tile, slate, wood, dark, glass_, stone = simple('Brick', (.20, .085, .055), .95, noise=.6, nscale=40), simple('White', (.46, .42, .34), .95, noise=.35, nscale=6), simple("Tile", (.155, .072, .050), .9, noise=.6, nscale=18), simple('Slate', (.075, .08, .085), .8, noise=.5, nscale=18), simple('Wood', (.085, .065, .048), .95, noise=.6, nscale=14), simple('Dark', (.012, .012, .012), .9), simple('Pane', (.03, .035, .04), .25), simple('Stone', (.24, .215, .17), .95, noise=.5, nscale=16)
    def gable(k, L, W, h, r, wall, roof, x=0, y=0, over=.09):   # all in units of 4 m
        k.box((L, W, h), (x, y, h / 2), wall, bevel=.004); k.mesh([(x + a * L / 2, y + b * W / 2, h) for a in (-1, 1) for b in (-1, 1)] + [(x + a * L / 2, y, h + r) for a in (-1, 1)], [(0, 4, 1), (2, 3, 5), (0, 2, 5, 4), (1, 4, 5, 3)], wall, bevel=0)
        for sy in (-1, 1): lo = (W / 2 + over); z0 = h - over * r / (W / 2); k.mesh([(x + a * (L / 2 + over), y + sy * q, z + dz) for a in (-1, 1) for q, z in ((lo, z0), (0, h + r)) for dz in (.012, .05)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3), (0, 2, 6, 4)], roof, bevel=0)
    def windows(k, L, W, h, rows, n, x=0, y=0):
        for sy in (-1, 1):
            for z in rows:
                for i in range(n): k.box((.20, .02, .28), (x - L / 2 + L * (i + .5) / n, y + sy * (W / 2 + .002), z), glass_, bevel=.002); k.box((.25, .03, .03), (x - L / 2 + L * (i + .5) / n, y + sy * (W / 2 + .004), z - .16), white, bevel=.002)
    def make(name, res, fn): kit.reset_objects() if hasattr(kit, 'reset_objects') else [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]; k = Kit(name); fn(k); o = k.join(); full(o, name, res, normal=False, samples=4)
    def house(k): gable(k, 2.7, 1.7, 1.35, .85, white, tile); windows(k, 2.7, 1.7, 1.35, (.42, 1.02), 4); k.box((.26, .24, .7), (.85, 0, 2.15), brick, bevel=.004); k.box((.26, .24, .7), (-.95, 0, 2.15), brick, bevel=.004); k.box((.26, .04, .5), (0, -.86, .25), wood); gable(k, 1.1, 1.1, .75, .5, brick, tile, 1.85, .2)
    def barn(k): gable(k, 5.2, 2.6, 1.25, 1.15, brick, slate); k.boxes((.9, .04, 1.05), [(x, sy * 1.31, .53) for x in (-1.4, 1.3) for sy in (-1, 1)], wood); gable(k, 2.4, 1.6, .85, .55, stone, tile, 3.6, -.7); k.cyl(.55, 2.6, (-3.5, .3, 1.3), simple('Silo', (.33, .34, .34), .5, .6, noise=.3)); k.sphere(.55, (-3.5, .3, 2.6), simple('Silo', (.33, .34, .34), .5, .6, noise=.3), scale=(1, 1, .5))
    def church(k): gable(k, 5., 2.2, 1.9, 1.5, stone, slate); windows(k, 5., 2.2, 1.9, (1.05,), 5); k.box((1.5, 1.5, 5.2), (-3., 0, 2.6), stone, bevel=.006); k.box((1.62, 1.62, .1), (-3., 0, 4.2), stone); k.mesh([(-3 + a * .82, b * .82, 5.2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [(-3, 0, 9.4)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], slate, bevel=0); k.boxes((.02, .34, .7), [(-3 + q * .76, 0, 4.7) for q in (-1, 1)], dark); k.boxes((.34, .02, .7), [(-3, q * .76, 4.7) for q in (-1, 1)], dark)
    def pylon(k):   # 50 m tall, with the wires to the next one 240 m on
        g = simple('Zinc', (.23, .24, .25), .55, .5); w = lambda z: 1.05 - .078 * z if z < 9 else .35 - .02 * (z - 9); zs = [0, 1.8, 3.4, 4.8, 6., 7.1, 8.1, 9., 9.8, 10.6, 11.4, 12.4]
        for a, b in zip(zs, zs[1:]):
            A, B = w(a), w(b); c = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
            for i in range(4): p, q = c[i], c[(i + 1) % 4]; k.rod((p[0] * A, p[1] * A, a), (p[0] * B, p[1] * B, b), .035, g, n=4); k.rod((p[0] * A, p[1] * A, a), (q[0] * B, q[1] * B, b), .018, g, n=3); k.rod((q[0] * A, q[1] * A, a), (p[0] * B, p[1] * B, b), .018, g, n=3)
        for z, r in ((9., 2.0), (10.6, 2.6), (12.2, 1.6)):
            for sy in (-1, 1):
                for sx in (-1, 1): k.rod((sx * w(z), 0, z), (0, sy * r, z + .1), .024, g, n=3); k.rod((sx * w(z), 0, z + .5), (0, sy * r, z + .1), .018, g, n=3)
                k.rod((0, sy * r, z + .1), (0, sy * r, z - .5), .03, dark, n=4); pts = [(60 * t / 10, sy * r, z - .5 - 2.6 * 4 * (t / 10) * (1 - t / 10)) for t in range(11)]; [k.rod(p, q, .012, dark, n=3) for p, q in zip(pts, pts[1:])]
    for n, res, fn in (('House', 1024, house), ('Barn', 1024, barn), ('Church', 1024, church), ('Pylon', 512, pylon)): make(n, res, fn)

# ---------- where everything stands ----------
def places():
    q = np.load(os.path.join(CACHE, 'land.npz')); xs, Z = q['xs'], q['Z']; rnd = np.random.default_rng(5); G = {}
    def ground(x, y): i, j = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2), np.clip(np.searchsorted(xs, y) - 1, 0, len(xs) - 2); a, b = (x - xs[i]) / (xs[i + 1] - xs[i]), (y - xs[j]) / (xs[j + 1] - xs[j]); return (Z[j, i] * (1 - a) + Z[j, i + 1] * a) * (1 - b) + (Z[j + 1, i] * (1 - a) + Z[j + 1, i + 1] * a) * b
    def put(name, x, y, yaw, sc, sink=.05): z = ground(x, y) - sink; [G.setdefault(name, []).append((a * 100, -b * 100, c * 100, 0., 0., -math.sin(w / 2), math.cos(w / 2), s)) for a, b, c, w, s in zip(x, y, z, yaw, sc)]
    n = 260000; r = 32 + (REACH - 60) * rnd.random(n) ** 1.35; a = rnd.random(n) * 6.283; x, y = r * np.cos(a) * 1., 17 + r * np.sin(a); ok = (out(x, y) > 1.5) & (np.abs(x) < REACH - 8) & (np.abs(y) < REACH - 8); x, y = x[ok], y[ok]
    f, e, _ = fields(x, y); w = wooded(x, y); hedge = (e < .8) & (vn(x, y, 40, 31, 2) > -.25); lone = rnd.random(len(x)) < .0012; vil = village(x, y); garden = (vil < 13) & (rnd.random(len(x)) < .06); take = ((rnd.random(len(x)) < w * .30) | (hedge & (rnd.random(len(x)) < .85)) | lone | garden) & ((vil > 9) | garden)
    x, y, w = x[take], y[take], w[take]; far = np.hypot(x, y); pine = vn(x, y, 120, 33, 2) > .18; roll = rnd.random(len(x)); bush = (w < .3) & (roll < .55); kind = np.where(bush, 3, np.where(pine & (w > .3), 0, np.where(roll < .78, 1, 2))); size = (.75 + .55 * rnd.random(len(x))) * np.where(bush, 1.5, 1.) * (1 + .25 * soft(150, 500, far))
    for i in range(4): m = kind == i; put(f'Wood_{i}', x[m], y[m], rnd.random(m.sum()) * 6.283, size[m])
    for i, (a, b) in enumerate(VILLAGES):
        put('Church', np.array([a + 1.]), np.array([b + 2.]), np.array([.4 + i]), np.array([1.])); k = 15; ang = np.arange(k) * 2.4; rad = 4.5 + 2.1 * np.sqrt(np.arange(k)); put('House', a + rad * np.cos(ang), b + rad * np.sin(ang), rnd.random(k) * 6.28, .9 + .25 * rnd.random(k)); put('Barn', a + np.array([13., -14.]), b + np.array([-6., 8.]), np.array([.6, 2.2]), np.array([1., .9]))
    for a, b in ((-46, 66), (58, 84), (150, 90), (-120, 170), (0, 230), (-230, 250), (210, 330), (-52, -30), (60, -60)): put('Barn', np.array([a * 1.]), np.array([b * 1.]), np.array([a * .7]), np.array([1.])); put('House', np.array([a + 5.5]), np.array([b + 4.]), np.array([b * .3]), np.array([1.]))
    way = math.radians(17); t = np.arange(-6, 7) * 60.; put("Pylon", -10 + t * math.cos(way), 146 + t * math.sin(way), np.full(13, way), np.ones(13), .1)
    # full trees on the battlefield itself: belts of them behind the enemy's lines and down both sides, never in front of a fight
    R_ = random.Random(12); spots = []; house = lambda x, y: any(math.hypot(x - cx, y - cy) < sc * .8 for cx, cy, _, _, sc in nature.RUINS)
    while len(spots) < 150:
        u = R_.random(); x, y = (R_.uniform(-33, 33), R_.choice((20.5, 31., 41.)) + R_.gauss(0, 1.5)) if u < .62 else (R_.choice((-1, 1)) * R_.uniform(21, 33), R_.uniform(-6, 43)) if u < .92 else (R_.uniform(-30, 30), R_.uniform(12, 43))
        if abs(x) > 33 or y > 43.5 or abs(x + 9.2 - .9 * math.sin(y * .22)) < 1.1 or house(x, y) or u < .62 and math.sin(x * .31 + y) > .25 or any(math.hypot(x - a, y - b) < .75 for a, b, _ in spots): continue
        spots.append((x, y, 'Oak' if R_.random() < .45 else 'Ash'))
    for x, y, n in spots:
        w, sc = R_.uniform(0, 6.283), R_.uniform(.7, 1.15); [G.setdefault(n + part, []).append((x * 100, -y * 100, (T.height(x, y) - .04) * 100, 0., 0., -math.sin(w / 2), math.cos(w / 2), sc)) for part in ('Trunk', 'Branch', 'Leaf')]
    p = os.path.join(DATA, 'country.bin')
    with open(p, 'wb') as F:
        F.write(struct.pack('<i', len(G)))
        for n, L in sorted(G.items()): F.write(struct.pack('<16si', n.encode(), len(L))); F.write(np.array(L, '<f4').tobytes())
    print('INFO places', {k: len(v) for k, v in sorted(G.items())}, os.path.getsize(p))
if __name__ == '__main__':
    for j in sys.argv[2:]: kit.reset(); globals()[j]()
