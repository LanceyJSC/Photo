"""The battlefield that a finished match is replayed on: three kilometres square at life size, one unit to the metre.
Two ridges, each with a headquarters, face each other across a valley with a village, woods, hedged fields, lanes and a river; hills close the view eight kilometres off.
python theatre.py <cache dir from Tools/get_scans.py> <shape|land|far|houses|places|surfaces ...>
shape:    heights and what grows where (Content/Data/theatre.bin; kept in the cache as theatre.npz for the other steps)
land:     the ground as 36 models with few triangles where it is flat (SM_Land_00 .. SM_Land_35), its masks and tints
far:      the country and hills beyond, and the river (SM_LandFar, SM_River)
surfaces: the scanned ground surfaces it is painted with
places:   every tree, hedge, building, rock and pole (Content/Data/theatre_things.bin), which also tells vehicles what to drive round
Everything here is worked out from the seed, so the same field comes out every time."""
import sys, os, math, struct; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
CACHE = sys.argv[1] if len(sys.argv) > 1 else ''; IMP = os.path.join(HERE, '..', 'Unreal', 'Import'); DATA = os.path.join(HERE, '..', 'Unreal', 'Content', 'Data')
HALF = 1536.; N = 2049; STEP = 2 * HALF / (N - 1)   # 1.5 m between heights
HQS = [(-880., 20.), (880., -20.)]; VILLAGE = (30., 330.)

def soft(a, b, v): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def vn(x, y, size, seed, octaves=4, gain=.5):
    """Smooth noise from about -1 to 1 for whole arrays at once."""
    r = 0; amp = 1; tot = 0; x, y = np.asarray(x, 'd'), np.asarray(y, 'd')
    for o in range(octaves):
        G = np.random.default_rng(seed * 100 + o).random((256, 256)) * 2 - 1; an = .6 + o * 1.1; u = (x * math.cos(an) + y * math.sin(an)) / size * 2 ** o + 91.3; v = (-x * math.sin(an) + y * math.cos(an)) / size * 2 ** o + 47.7   # each layer turned, or the noise shows its grid
        i, j = np.floor(u).astype(int), np.floor(v).astype(int); a, b = u - i, v - j; a, b = a * a * a * (a * (a * 6 - 15) + 10), b * b * b * (b * (b * 6 - 15) + 10); g = lambda p, q: G[(j + q) % 256, (i + p) % 256]
        r = r + amp * ((g(0, 0) * (1 - a) + g(1, 0) * a) * (1 - b) + (g(0, 1) * (1 - a) + g(1, 1) * a) * b); tot += amp * .62; amp *= gain
    return r / tot

# ---------- lanes and the river ----------
def curve(P, n=24):
    """A smooth line through the given points."""
    P = np.array([2 * np.array(P[0]) - P[1], *P, 2 * np.array(P[-1]) - P[-2]], 'd'); t = np.linspace(0, 1, n, endpoint=False)[:, None]; out = []
    for i in range(1, len(P) - 2): a, b, c, d = P[i - 1:i + 3]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.concatenate(out + [P[-2:-1]])
ROADS = [  # half width, tarred, line
    (3.4, 1, curve([(-1700, 60), (-1300, 10), (-960, -34), (-700, 40), (-420, 150), (-170, 285), (30, 318), (230, 300), (470, 170), (720, 30), (960, 30), (1300, -40), (1700, -80)])),
    (2.3, 0, curve([(-880, -30), (-760, -190), (-520, -300), (-240, -330), (0, -285), (260, -330), (540, -300), (770, -170), (890, 20)])),
    (2.3, 0, curve([(30, 318), (12, 190), (-14, 40), (0, -120), (0, -285), (40, -520), (-60, -900), (-20, -1700)])),
    (2.0, 0, curve([(-420, 150), (-440, -40), (-520, -300), (-640, -620), (-900, -1000), (-1000, -1700)])),
    (2.0, 0, curve([(470, 170), (440, -60), (540, -300), (700, -640), (820, -1100), (900, -1700)])),
    (2.0, 0, curve([(30, 318), (60, 430), (180, 505), (420, 520), (760, 470), (1100, 400), (1700, 420)])),
    (2.0, 0, curve([(-170, 285), (-330, 430), (-640, 480), (-1000, 420), (-1700, 460)]))]
RIVER = curve([(-1700, 700), (-1200, 640), (-820, 690), (-420, 600), (-80, 590), (240, 660), (620, 640), (980, 560), (1300, 610), (1700, 560)])
def near(x, y, L, every=1):
    """Distance from each place to a line, and how far along it the closest point is."""
    x, y = np.asarray(x, 'd'), np.asarray(y, 'd'); best = np.full(x.shape, 1e18); at = np.zeros(x.shape); s = 0.
    for a, b in zip(L[:-1:every], L[every::every]):
        d = b - a; l2 = max(d @ d, 1e-9); t = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / l2, 0, 1); q = (x - a[0] - t * d[0]) ** 2 + (y - a[1] - t * d[1]) ** 2; w = q < best; best = np.where(w, q, best); at = np.where(w, s + t * math.sqrt(l2), at); s += math.sqrt(l2)
    return np.sqrt(best), at
WATER = 3.0   # the height of the river

# ---------- the shape of the land ----------
def broad(x, y):
    """Hills and valley without anything small."""
    ridge = lambda cx, w, s: np.exp(-((x - cx - 60 * np.sin(y / 330 + s)) / w) ** 2) * (.82 + .30 * vn(x * 0, y, 420, 31 + int(cx > 0), 2))
    h = 46 * ridge(-900, 300, .4) + 50 * ridge(900, 290, 2.1); h = h + 96 * np.exp(-((x - 190) / 520) ** 2 - ((y - 1180) / 330) ** 2) * (1 + .25 * vn(x, y, 210, 41, 3)) + 40 * np.exp(-((x + 260) / 700) ** 2 - ((y + 1250) / 380) ** 2)
    h = h + 9 * vn(x, y, 520, 21, 3) + 3.2 * vn(x, y, 150, 22, 3) + 10.5; far = np.maximum(np.abs(x), np.abs(y)) - HALF
    return h + soft(0, 2600, far) * (150 + 150 * vn(x, y, 1500, 51, 5, .55)) + soft(3200, 6800, far) * (240 + 260 * np.abs(vn(x, y, 2600, 52, 5, .55)))
def height(x, y, craters=None):
    h = broad(x, y); d, _ = near(x, y, RIVER, 3); bed = WATER + 1.6 + .030 * d; w = soft(330, 60, d); h = h * (1 - w) + np.minimum(h, bed + 7 * soft(60, 330, d)) * w   # the valley of the river
    inner = np.maximum(np.abs(x), np.abs(y)) < HALF + 100
    for cx, cy, r, blend in ((*HQS[0], 62, 90), (*HQS[1], 62, 90), (*VILLAGE, 130, 150)): q = np.hypot(x - cx, y - cy); c = broad(np.array([cx]), np.array([cy]))[0]; f = soft(r + blend, r, q) * .92; h = h * (1 - f) + (c + (h - c) * .12) * f
    small = .55 * vn(x, y, 38, 23, 3) + .13 * vn(x, y, 7, 24, 2); h = h + small * inner
    for half, tar, L in ROADS:   # lanes are cut level across, with a bank and a shallow ditch either side
        d, _ = near(x, y, L, 2); m = d < 26
        if not m.any(): continue
        px, py = x[m], y[m]; q = h[m]; f = soft(half + 9, half + .6, d[m]); ex = broad(px, py); flat = 0; n = 0
        q = q * (1 - f) + (q - .55 * vn(px, py, 38, 23, 3) - .13 * vn(px, py, 7, 24, 2) + .10 * (1 - (np.minimum(d[m], half) / half) ** 2)) * f; q = q - .42 * np.exp(-((d[m] - half - 2.1) / .8) ** 2); h[m] = q
    d, _ = near(x, y, RIVER, 1); wide = 13 + 3.5 * vn(x, y, 160, 25, 2); bank = soft(wide + 7, wide - 6, d); h = h * (1 - bank) + (WATER - 2.4) * bank
    if craters is not None:
        for cx, cy, r in craters:
            m = (np.abs(x - cx) < 2.4 * r) & (np.abs(y - cy) < 2.4 * r); q = np.hypot(x[m] - cx, y[m] - cy) / r; h[m] += r * (-.34 * np.maximum(0, 1 - q * q) + .10 * np.exp(-((q - 1.12) / .26) ** 2))
    return h
def fields(x, y):
    """Which field a place lies in, how far it is from the hedge, what grows there and which way it was ploughed."""
    w1, w2 = 26 * vn(x, y, 380, 7, 2), 26 * vn(x, y, 380, 8, 2); u = x * .96 + y * .28 + w1; v = -x * .28 + y * .96 + w2; row = np.floor(v / 118); u = u + 70 * (row % 2) + 22 * np.sin(row * 2.7); w = 165 + 38 * np.sin(row * 1.9); col = np.floor(u / w)
    e = np.minimum(np.minimum(u - col * w, (col + 1) * w - u), np.minimum(v - row * 118, (row + 1) * 118 - v)); r = np.abs(np.sin(row * 12.9898 + col * 78.233) * 43758.5453) % 1; return r, e, (row * 3 + col * 2 + (r > .6)).astype(int) % 5, u
def wooded(x, y):
    w = soft(.10, .22, vn(x, y, 330, 9, 3)) ; keep = soft(190, 330, np.abs(y + 20)) + soft(700, 900, np.abs(x)); w = w * np.clip(keep, 0, 1)   # the ground they fight over stays open
    for cx, cy in HQS: w = w * soft(95, 150, np.hypot(x - cx, y - cy))
    w = np.maximum(w, soft(60, 95, broad(x, y)) * (np.abs(x) < 900) * (y > 700) * soft(-.35, .05, vn(x, y, 120, 12, 2))); d, _ = near(x, y, RIVER, 3); w = w * soft(22, 40, d) * soft(150, 230, np.hypot(x - VILLAGE[0], y - VILLAGE[1])); return w
def lanes(x, y):
    best = np.full(np.shape(x), 1e9); tar = np.zeros(np.shape(x))
    for half, t, L in ROADS: d, _ = near(x, y, L, 2); d = d - half; w = d < best; best = np.where(w, d, best); tar = np.where(w, t, tar)
    return best, tar
def crater_list():
    R = np.random.default_rng(77); L = []
    while len(L) < 420:
        x, y = R.normal(0, 330), R.normal(20, 300); r = float(np.clip(R.lognormal(.72, .35), 1.1, 5.5))
        if abs(x) > 760 or abs(y) > 780 or lanes(np.array([x]), np.array([y]))[0][0] < r + 1 and R.random() < .8: continue
        if near(np.array([x]), np.array([y]), RIVER, 3)[0][0] < 26: continue
        L.append((x, y, r))
    return np.array(L)
def rows(fn, X, Y, *more):
    """Works out fn(x, y) a band at a time on every processor."""
    from multiprocessing import Pool
    k = max(1, len(X) // 48); parts = [(X[q:q + k], Y[q:q + k], *more) for q in range(0, len(X), k)]
    with Pool(4) as pool: got = pool.starmap(fn, parts, 1)
    return tuple(np.concatenate([g[q] for g in got]) for q in range(len(got[0]))) if isinstance(got[0], tuple) else np.concatenate(got)
def grid(n, half=HALF): a = np.linspace(-half, half, n); return np.meshgrid(a, a)
def shape():
    X, Y = grid(N); C = crater_list(); H = rows(height, X, Y, C); np.savez_compressed(f'{CACHE}/theatre.npz', H=H.astype('f'), C=C); print('INFO heights', H.min().round(1), H.max().round(1), 'steepest within 700 m', np.degrees(np.arctan(np.hypot(*np.gradient(H[560:1490, 560:1490], STEP)).max())).round())
    G = H[::-1]; low = float(G.min()); q = np.clip((G - low) * 100, 0, 65535).astype('<u2')   # for the game: first corner, spacing, lowest height, columns, rows, then centimetres above the lowest, row by row from the north
    with open(os.path.join(DATA, 'theatre.bin'), 'wb') as f: f.write(struct.pack('<ffffii', -HALF * 100, -HALF * 100, STEP * 100, low * 100, N, N)); f.write(q.tobytes())
    print('INFO theatre.bin', os.path.getsize(os.path.join(DATA, 'theatre.bin')) // 1024, 'KB')

# ---------- the ground as a model ----------
def mesh():
    """Splits the ground into triangles only where it bends (python3 with numba)."""
    from numba import njit
    H = np.load(f'{CACHE}/theatre.npz')['H'].astype('d'); a = np.linspace(-HALF, HALF, N); X, Y = np.meshgrid(a, a); allow = .045 + .32 * soft(560, 1300, np.hypot(X, Y * 1.1)); allow = np.minimum(allow, .05 + .012 * np.maximum(0, near(X, Y, ROADS[0][2], 6)[0] - 6))
    @njit(cache=False)
    def errors(H, W):   # after Evans, Kirkpatrick and Townsend: right-angled triangles, halved again and again
        n = H.shape[0]; s = n - 1; E = np.zeros((n, n)); num = s * s * 2 - 2; parents = num - s * s
        for i in range(num - 1, -1, -1):
            k = i + 2; ax = ay = bx = by = cx = cy = 0
            if k & 1: bx = by = cx = s
            else: ax = ay = cy = s
            k >>= 1
            while k > 1:
                mx = (ax + bx) >> 1; my = (ay + by) >> 1
                if k & 1: bx, by = ax, ay; ax, ay = cx, cy
                else: ax, ay = bx, by; bx, by = cx, cy
                cx, cy = mx, my; k >>= 1
            mx = (ax + bx) >> 1; my = (ay + by) >> 1; e = abs((H[ay, ax] + H[by, bx]) / 2 - H[my, mx]) / W[my, mx]; E[my, mx] = max(E[my, mx], e)
            if i < parents: lx = (ax + cx) >> 1; ly = (ay + cy) >> 1; rx = (bx + cx) >> 1; ry = (by + cy) >> 1; E[my, mx] = max(E[my, mx], E[ly, lx], E[ry, rx])
        return E
    @njit(cache=False)
    def cut(E, out):
        n = E.shape[0]; s = n - 1; st = np.zeros((4096, 6), np.int64); top = 2; st[0] = np.array([0, 0, s, s, s, 0]); st[1] = np.array([s, s, 0, 0, 0, s]); c = 0
        while top:
            top -= 1; ax, ay, bx, by, cx, cy = st[top]; mx = (ax + bx) >> 1; my = (ay + by) >> 1
            if abs(ax - cx) + abs(ay - cy) > 1 and (E[my, mx] > 1 or abs(ax - cx) + abs(ay - cy) > 48): st[top] = np.array([cx, cy, ax, ay, mx, my]); st[top + 1] = np.array([bx, by, cx, cy, mx, my]); top += 2
            else: out[c, 0] = ay * n + ax; out[c, 1] = by * n + bx; out[c, 2] = cy * n + cx; c += 1
        return c
    E = errors(H, allow); out = np.zeros((9000000, 3), np.int64); c = cut(E, out); T = out[:c]; p = np.stack((T % N, T // N), -1); area = (p[:, 1, 0] - p[:, 0, 0]) * (p[:, 2, 1] - p[:, 0, 1]) - (p[:, 1, 1] - p[:, 0, 1]) * (p[:, 2, 0] - p[:, 0, 0]); T = np.where((area < 0)[:, None], T[:, ::-1], T)
    np.savez_compressed(f'{CACHE}/theatre_mesh.npz', T=T.astype('i')); print('INFO triangles', c)
def land():
    """Writes the 36 pieces (needs Blender)."""
    import kit; from kit import bpy; from export import fbx
    H = np.load(f'{CACHE}/theatre.npz')['H'].astype('d'); T = np.load(f'{CACHE}/theatre_mesh.npz')['T']; gy, gx = np.gradient(H, STEP); P = np.stack((-gx, -gy, np.ones_like(gx)), -1); P /= np.linalg.norm(P, axis=-1, keepdims=True); P = P.reshape(-1, 3)
    cx, cy = (T % N).mean(1), (T // N).mean(1); own = np.minimum(cy * 6 // N, 5).astype(int) * 6 + np.minimum(cx * 6 // N, 5).astype(int)
    for k in range(36):
        kit.reset(); t = T[own == k]; u, inv = np.unique(t, return_inverse=True); i, j = u % N, u // N; mid = np.array([-HALF + 512 * (k % 6 + .5), -HALF + 512 * (k // 6 + .5)]); co = np.stack((-HALF + i * STEP - mid[0], -HALF + j * STEP - mid[1], H[j, i]), -1); me = bpy.data.meshes.new('Land'); me.from_pydata(co.tolist(), [], inv.reshape(-1, 3).tolist()); me.shade_smooth()
        uv = me.uv_layers.new(name='UVMap'); vi = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', vi); uv.data.foreach_set('uv', np.stack(((i[vi]) / (N - 1), (j[vi]) / (N - 1)), -1).astype('f').ravel()); me.normals_split_custom_set_from_vertices(P[u].tolist())
        o = bpy.data.objects.new('Land', me); bpy.context.collection.objects.link(o); fbx(o, f'SM_Land_{k:02d}')
    print('INFO land', len(T))

# ---------- what covers it ----------
PLOUGH, WHEAT, STUBBLE, PASTURE, HAY = range(5)
def cover(x, y, C, H=None):
    """Two pictures' worth of amounts: gravel, ploughed earth, fallen leaves; bare mud, rock, wet. And the colour each place leans towards."""
    r, e, kind, u = fields(x, y); w = wooded(x, y); d, tar = lanes(x, y); far = soft(300, 130, np.hypot(x - VILLAGE[0], y - VILLAGE[1]))
    gravel = soft(.35, -.25, d + .25 * vn(x, y, 3, 61, 2)); verge = soft(3.2, .4, d); open_ = (1 - w) * soft(1.5, 3.2, e) * (1 - far); plough = open_ * (kind == PLOUGH) * soft(2.5, 5, d)
    fight = soft(620, 220, np.abs(x)) * soft(560, 260, np.abs(y - 10)); mud = .55 * verge * (1 - tar) + soft(.18, .55, vn(x, y, 48, 62, 4) * .8 + .42 * fight - .10) * (.35 + .65 * fight) * (1 - .8 * w); wet = soft(.55, .85, vn(x, y, 26, 63, 3)) * fight * .5 + .55 * np.exp(-((d - 2.1) / .7) ** 2) * soft(-.2, .3, vn(x, y, 30, 64, 2))
    for cx, cy, R in C:
        m = (np.abs(x - cx) < 3.4 * R) & (np.abs(y - cy) < 3.4 * R)
        if m.any(): q = np.hypot(x[m] - cx, y[m] - cy) / R * (1 + .22 * vn(x[m], y[m], 2.2, 65, 2)); mud[m] = np.maximum(mud[m], soft(2.6, 1.2, q)); wet[m] = np.maximum(wet[m], .95 * soft(.42, .25, q) * (R > 2.2))
    for cx, cy in HQS: q = np.hypot(x - cx, y - cy); mud = np.maximum(mud, .8 * soft(75, 40, q + 9 * vn(x, y, 20, 66, 3)))
    rd, _ = near(x, y, RIVER, 2); mud = np.maximum(mud, soft(22, 15, rd)); wet = np.maximum(wet, soft(18, 13, rd) * .8)
    tone = np.array([(.88, .86, .84), (1.16, 1.06, .74), (1.16, 1.09, .92), (.84, .98, .76), (1.02, 1.03, .80)])[kind] * (.84 + .32 * r[..., None]); wild = np.array((.86, .92, .74)); f = (open_ * soft(1.5, 3, e))[..., None]; tone = tone * f + wild * (1 - f); tone = tone * (1 + .13 * vn(x, y, 60, 67, 4) + .06 * vn(x, y, 9, 68, 2))[..., None]
    crop = open_ * ((kind == WHEAT) | (kind == STUBBLE) | (kind == HAY)); lines = .5 + .5 * np.cos(u * 6.2832 / 24.); tone = tone * (1 - .20 * crop * (lines > .985))[..., None]; tone = tone * (1 - .30 * w[..., None]) * (1 - .45 * tar[..., None] * gravel[..., None])
    return np.stack((gravel, plough * (1 - gravel), w * (1 - gravel)), -1).astype('f'), np.stack((mud * (1 - gravel * .8), np.zeros_like(mud), wet), -1).astype('f'), tone.astype('f')
def paint():
    from PIL import Image
    M = 4096; X, Y = grid(M); d = np.load(f'{CACHE}/theatre.npz'); A, B, T = rows(cover, X, Y, d['C']); H = d['H']; gy, gx = np.gradient(H, STEP); sl = np.asarray(Image.fromarray(np.hypot(gx, gy).astype('f')).resize((M, M), Image.BILINEAR)); B[..., 1] = soft(.42, .66, sl + .10 * vn(X, Y, 30, 69, 3)) * (Y > 640) * (1 - A[..., 0])
    ao = np.asarray(Image.fromarray(H.astype('f')).filter(__import__('PIL.ImageFilter', fromlist=['x']).GaussianBlur(4)) if 0 else Image.fromarray(H.astype('f')).resize((M // 8, M // 8), Image.BOX).resize((M, M), Image.BICUBIC)); hh = np.asarray(Image.fromarray(H.astype('f')).resize((M, M), Image.BICUBIC)); T = T * (1 + np.clip((hh - ao) * .35, -.30, .12))[..., None]
    save = lambda n, a, q: Image.fromarray((np.clip(a, 0, 1)[::-1] * 255 + .5).astype('u1')).save(os.path.join(IMP, 'Textures', n), quality=q, subsampling=0); save('T_LandA_M.jpg', A, 92); save('T_LandB_M.jpg', B, 92); save('T_Land_Tint.jpg', T / 2, 92); np.savez_compressed(f'{CACHE}/theatre_cover.npz', A=(A[::4, ::4] * 255).astype('u1'), B=(B[::4, ::4] * 255).astype('u1')); print('INFO painted', A.mean((0, 1)).round(2), B.mean((0, 1)).round(2), T.mean((0, 1)).round(2))

# ---------- the country beyond ----------
WIDE = 8600.
def far():
    """Hills, fields and woods out to the horizon, painted like the battlefield but coarser; and the river's surface."""
    import kit; from kit import bpy; from export import fbx; from PIL import Image
    a = [HALF - 14.]; st = 26.
    while a[-1] < WIDE: a.append(a[-1] + st); st *= 1.045
    a[-1] = WIDE; a = np.concatenate((-np.array(a)[::-1], np.linspace(-HALF, HALF, 61)[1:-1], np.array(a))); X, Y = np.meshgrid(a, a); Z = broad(X, Y); d, _ = near(X, Y, RIVER, 3); e = np.maximum(np.abs(X), np.abs(Y)); w = soft(330, 60, d) * (e < HALF + 500); Z = Z * (1 - w) + np.minimum(Z, WATER + 1.6 + .03 * d + 7 * soft(60, 330, d)) * w - 1.2 * soft(HALF + 60, HALF - 14, e); n = len(a); I = np.arange(n * n).reshape(n, n)
    f = [(I[j, i], I[j, i + 1], I[j + 1, i + 1], I[j + 1, i]) for j in range(n - 1) for i in range(n - 1) if e[j:j + 2, i:i + 2].max() > HALF - 13]; used, inv = np.unique(np.array(f), return_inverse=True); co = np.stack((X, Y, Z), -1).reshape(-1, 3)[used]
    kit.reset(); me = bpy.data.meshes.new('LandFar'); me.from_pydata(co.tolist(), [], inv.reshape(-1, 4).tolist()); me.shade_smooth(); uv = me.uv_layers.new(name='UVMap'); vi = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', vi); uv.data.foreach_set('uv', ((co[vi, :2] + WIDE) / (2 * WIDE)).astype('f').ravel()); o = bpy.data.objects.new('LandFar', me); bpy.context.collection.objects.link(o); fbx(o, 'SM_LandFar'); np.savez_compressed(f'{CACHE}/theatre_far.npz', a=a, Z=Z)
    L = RIVER[::3]; t = np.gradient(L, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); nn = np.stack((-t[:, 1], t[:, 0]), -1); V = [(*(p + q * m * 24), WATER) for p, q in zip(L, nn) for m in (1, -1)]; kit.reset(); me = bpy.data.meshes.new('River'); me.from_pydata([tuple(map(float, v)) for v in V], [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(L) - 1)]); uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', [c / 6. for l in me.loops for c in me.vertices[l.vertex_index].co[:2]]); o = bpy.data.objects.new('River', me); bpy.context.collection.objects.link(o); fbx(o, 'SM_River')
def farpaint():
    from PIL import Image
    M = 4096; X, Y = grid(M, WIDE); A, B, T = rows(cover, X, Y, np.zeros((0, 3))); H = broad(X[::4, ::4], Y[::4, ::4]); gy, gx = np.gradient(H, 2 * WIDE / 1024); sl = np.asarray(Image.fromarray(np.hypot(gx, gy).astype('f')).resize((M, M), 2)); B[..., 1] = soft(.40, .62, sl + .12 * vn(X, Y, 180, 69, 3)); hi = np.asarray(Image.fromarray(H.astype('f')).resize((M, M), 2)); A[..., 2] *= soft(330, 230, hi)
    save = lambda n, a: Image.fromarray((np.clip(a, 0, 1)[::-1] * 255 + .5).astype('u1')).save(os.path.join(IMP, 'Textures', n), quality=90); save('T_LandFarA_M.jpg', A); save('T_LandFarB_M.jpg', B); save('T_LandFar_Tint.jpg', T / 2); print('INFO painted the country')

# ---------- everything that stands on it ----------
SLOTS = [(q - 2) * 140. for q in range(5)]; LINES = {'front': 60., 'infantry': 175., 'armour': 270., 'artillery': 540.}   # where units of either side take up their places, also in FLReplay.h
def places():
    d = np.load(f'{CACHE}/theatre.npz'); H, C = d['H'], d['C']; cv = np.load(f'{CACHE}/theatre_cover.npz'); fd = np.load(f'{CACHE}/theatre_far.npz'); R = np.random.default_rng(5); out = {}
    def ground(x, y):
        x, y = np.asarray(x, 'd'), np.asarray(y, 'd'); u = np.clip((x + HALF) / STEP, 0, N - 1.001); v = np.clip((y + HALF) / STEP, 0, N - 1.001); i, j = u.astype(int), v.astype(int); a, b = u - i, v - j; z = (H[j, i] * (1 - a) + H[j, i + 1] * a) * (1 - b) + (H[j + 1, i] * (1 - a) + H[j + 1, i + 1] * a) * b
        return np.where(np.maximum(np.abs(x), np.abs(y)) < HALF, z, broad(x, y) - .6)
    def put(name, x, y, scale=1., yaw=None, sink=0., tilt=0., z=None, block=None):
        """block: half length and half width that nothing may drive through, in metres at scale 1."""
        x, y = np.atleast_1d(np.asarray(x, 'd')), np.atleast_1d(np.asarray(y, 'd')); n = len(x)
        if not n: return
        yaw = R.uniform(0, 6.2832, n) if yaw is None else np.broadcast_to(yaw, n); sc = np.broadcast_to(np.asarray(scale, 'd'), n); z = (ground(x, y) if z is None else np.broadcast_to(z, n)) - sink * sc; ta = R.uniform(0, 6.2832, n); tl = np.abs(R.normal(0, 1, n)) * tilt; a = -yaw   # y runs the other way in Unreal
        q1 = np.stack((np.cos(ta) * np.sin(tl / 2), np.sin(ta) * np.sin(tl / 2), 0 * tl, np.cos(tl / 2)), -1); q2 = np.stack((0 * a, 0 * a, np.sin(a / 2), np.cos(a / 2)), -1); ax, ay, az, aw = q1.T; bx, by, bz, bw = q2.T; q = np.stack((aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz), -1)
        g = out.setdefault(name, [block or (0, 0), []]); g[1].append(np.concatenate((np.stack((x * 100, -y * 100, z * 100), -1), q, sc[:, None]), 1).astype('<f4'))
    jit = lambda half, s: (lambda g: (g[0].ravel() + R.uniform(-.42, .42, g[0].size) * s, g[1].ravel() + R.uniform(-.42, .42, g[0].size) * s))(np.meshgrid(np.arange(-half, half, s), np.arange(-half, half, s)))
    def keep(x, y, m): return x[m], y[m]
    lane = lambda x, y: lanes(x, y)[0]; river = lambda x, y: near(x, y, RIVER, 2)[0]; hq = lambda x, y: np.min([np.hypot(x - a, y - b) for a, b in HQS], 0); vil = lambda x, y: np.hypot(x - VILLAGE[0], y - VILLAGE[1])
    spots = np.array([(s * f, y) for f in LINES.values() for s in (-1, 1) for y in SLOTS]); spot = lambda x, y: np.min([np.hypot((x - a) * .8, y - b) for a, b in spots], 0)
    # --- the village: houses along its lanes, worse hurt towards the front; two farms
    B = []; free = lambda x, y, r: all(math.hypot(x - a, y - b) > r + c for a, b, c in B) and spot(np.array([x]), np.array([y]))[0] > 30
    def house(kind, hurt, x, y, yaw): L, W = __import__('village').KINDS[kind][:2]; B.append((x, y, math.hypot(L, W) / 2)); [put(f'{kind}{"abc"[hurt]}_{k}', x, y, 1., yaw, .12, 0, None, ((L + 1.2) / 2, (W + 1.2) / 2) if k in ('Plaster', 'Render', 'Brick', 'Stone') else None) for k in __import__('village').SURF if os.path.exists(os.path.join(IMP, 'Meshes', f'SM_{kind}{"abc"[hurt]}_{k}.fbx'))]
    x, y = VILLAGE; house('V5', 1, x + 33, y + 34, 3.0)
    for half, tar, L in ROADS:
        t = np.gradient(L, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); s = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))))
        for q in np.arange(5, s[-1], 7.):
            p = np.array([np.interp(q, s, L[:, k]) for k in (0, 1)]); w = np.array([np.interp(q, s, t[:, k]) for k in (0, 1)])
            if vil(*p) > 175: continue
            for side in (-1, 1):
                k = f'V{R.integers(0, 4)}'; off = half + 3.2 + __import__('village').KINDS[k][1] / 2 + R.uniform(0, 5); c = p + np.array((-w[1], w[0])) * side * off
                if R.random() < .80 and free(*c, 7.2) and lane(c[:1], c[1:])[0] > 4.4: hurt = int(np.clip(round(R.normal(1.25 - .009 * (c[1] - 250), .6)), 0, 2)); house(k, hurt, *c, math.atan2(w[1], w[0]) + (math.pi if side < 0 else 0) + math.pi)
    for fx, fy, hurt in ((-560, 395, 0), (640, 330, 1), (-330, -455, 1), (420, -470, 0), (-1150, 300, 0), (1180, -330, 0)): house('V4', hurt, fx, fy, .3); house('V0', hurt, fx + 25, fy - 12, 1.8); house('V3', 0, fx + 2, fy - 29, .25)
    built = lambda x, y, r: np.min([np.hypot(x - a, y - b) - c for a, b, c in B], 0) > r
    # --- trees: whole models round the fighting, pictures of the same trees in the depths of the woods
    x, y = jit(HALF, 7.4); w = wooded(x, y); ok = (R.random(len(x)) < soft(.30, .62, w)) & (lane(x, y) > 7.5) & (river(x, y) > 19) & (hq(x, y) > 78) & (spot(x, y) > 34); x, y, w = x[ok], y[ok], w[ok]; ok = built(x, y, 3); x, y, w = x[ok], y[ok], w[ok]; close = (np.abs(x) < 1010) & (y < 720) & (y > -700) & ((w < .97) | (R.random(len(x)) < .22))
    def tree(k, x, y, s): a = R.uniform(0, 6.283, len(x)); [put(k + p, x, y, s, a, .15, 0, None, (.55, .55) if p == 'Trunk' else None) for p in ('Trunk', 'Branch', 'Leaf')]
    def wood(x, y, big=1.):
        k = np.floor(vn(x, y, 140, 71, 2) * 1.6 + R.uniform(0, 1.4, len(x)) + 1.).astype(int).clip(0, 2)
        for i in range(3): m = k == i; put(f'Wood_{i}', x[m], y[m], 4 * R.uniform(.85, 1.35, m.sum()) * big, None, .4)
    n = R.random(close.sum()) < .55; a, b = x[close], y[close]; tree('Oak', a[n], b[n], 4 * R.uniform(.8, 1.35, n.sum())); tree('Ash', a[~n], b[~n], 4 * R.uniform(.75, 1.3, (~n).sum())); wood(x[~close], y[~close]); print('INFO trees', close.sum(), (~close).sum())
    x, y = jit(420, 34); ok = (R.random(len(x)) < .15) & (lane(x, y) > 4) & (spot(x, y) > 40) & built(x, y, 4) & (vil(x, y) > 60) & (wooded(x, y) < .2); a, b = keep(x, y, ok); n = R.random(len(a)) < .5; tree('Oak', a[n], b[n], 4 * R.uniform(.8, 1.2, n.sum())); tree('Ash', a[~n], b[~n], 4 * R.uniform(.7, 1.2, (~n).sum()))   # single trees between the lines
    x, y = jit(420, 26); ok = (R.random(len(x)) < .10) & (lane(x, y) > 3) & (spot(x, y) > 30) & built(x, y, 3); a, b = keep(x, y, ok); s = 4 * R.uniform(.8, 1.2, len(a)); an = R.uniform(0, 6.28, len(a)); [put('Oak' + p, a, b, s, an, .2, .09, None, (.55, .55) if p == 'Trunk' else None) for p in ('Trunk', 'Branch')]   # and some stripped by shellfire
    # --- hedges along the fields, with gaps
    x, y = jit(HALF, 2.6); r, e, k, _ = fields(x, y); ok = (e < 1.15) & (vn(x, y, 42, 72, 2) > -.38) & (lane(x, y) > 2.2) & (wooded(x, y) < .35) & (river(x, y) > 20) & (hq(x, y) > 74) & (spot(x, y) > 26); x, y = keep(x, y, ok); ok = built(x, y, 1.5); x, y = keep(x, y, ok); near_ = np.hypot(x, y) < 900; put('HedgeLeaf', x[near_], y[near_], R.uniform(.7, 1.25, near_.sum()), None, .1); put('Wood_3', x[~near_], y[~near_], 4 * R.uniform(.9, 1.4, (~near_).sum()), None, .1); n = R.random(len(x)) < .035; tree('Ash', x[n & near_], y[n & near_], 4 * R.uniform(.7, 1.15, (n & near_).sum())); wood(x[n & ~near_], y[n & ~near_]); print('INFO hedge', near_.sum(), (~near_).sum())
    # --- woods beyond, thinning out with distance
    x, y = jit(4600, 17.); e = np.maximum(np.abs(x), np.abs(y)); ok = (e > HALF + 8) & (wooded(x, y) > .5) & (R.random(len(x)) < soft(5200, 1500, e)); x, y = keep(x, y, ok); a = fd['a']; from numpy import searchsorted
    i, j = np.clip(searchsorted(a, x) - 1, 0, len(a) - 2), np.clip(searchsorted(a, y) - 1, 0, len(a) - 2); u, v = (x - a[i]) / (a[i + 1] - a[i]), (y - a[j]) / (a[j + 1] - a[j]); Z = fd['Z']; z = (Z[j, i] * (1 - u) + Z[j, i + 1] * u) * (1 - v) + (Z[j + 1, i] * (1 - u) + Z[j + 1, i + 1] * u) * v; k = R.integers(0, 3, len(x)); [put(f'Wood_{q}', x[k == q], y[k == q], 4 * R.uniform(1.2, 1.9, (k == q).sum()), None, 0, 0, z[k == q] - .5) for q in range(3)]; print('INFO far woods', len(x))
    # --- stones, stumps, logs, poles
    for k in range(10):
        n = 34 if k < 7 else 500; x, y = R.normal(0, 420, n), R.normal(20, 330, n); x, y = keep(x, y, (lane(x, y) > 2) & built(x, y, 1) & (river(x, y) > 13) & (spot(x, y) > (18 if k < 7 else 0))); put(f'Stone_{k}', x, y, R.uniform(.22, .75, len(x)) if k < 7 else R.uniform(.05, .16, len(x)), None, .10, .15, None, (.95, .8) if k < 7 else None)
        if k < 7: x, y = R.uniform(-600, 900, 120), R.uniform(820, 1350, 120); put(f'Stone_{k}', x, y, R.uniform(1.2, 4.5, 120), None, .22, .3)
    for n, c, s in (('Stump', 70, .55), ('LogA', 40, 1.7), ('LogB', 40, 1.7)): x, y = R.normal(0, 330, c), R.normal(0, 290, c); x, y = keep(x, y, (lane(x, y) > 3) & (spot(x, y) > 22) & built(x, y, 2)); put(n, x, y, s * R.uniform(.7, 1.1, len(x)), None, .05, 0, None, (.75, .75) if n == 'Stump' else (1.5, .2))
    for i in range(5): x, y = R.normal(0, 380, 160), R.normal(0, 300, 160); put(f'Bark_{i}', x, y, 4 * R.uniform(.7, 1.3, 160), None, 0)
    for r_ in (0, 2, 5): half, _, L = ROADS[r_]; s = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1)))); t = np.gradient(L, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); q = np.arange(10, s[-1], 46.); p = np.stack([np.interp(q, s, L[:, k]) for k in (0, 1)], -1); w = np.stack([np.interp(q, s, t[:, k]) for k in (0, 1)], -1); p = p + np.stack((w[:, 1], -w[:, 0]), -1) * (half + 3.4); m = (np.abs(p) < HALF - 5).all(1) & built(p[:, 0], p[:, 1], 1.) & (lane(p[:, 0], p[:, 1]) > 2.5); put('Pole', p[m, 0], p[m, 1], 1., np.arctan2(w[m, 1], w[m, 0]) + math.pi / 2, .1, .03, None, (.25, .25))
    q = np.linspace(0, 1, 13); put('Pylon', -1450 + q * 2900, 860 + q * 520, 4., math.atan2(520, 2900) + math.pi / 2, .5, 0, None, (1.2, 1.2))
    # --- sandbagged positions where infantry will hold, facing the enemy
    for a, b in spots[np.abs(spots[:, 0]) < 200]:
        s = -np.sign(a)
        for m in (-1, 0, 1):
            cx, cy = a + s * (13 + R.uniform(-2, 2)), b + m * 17 + R.uniform(-3, 3); n = int(R.integers(9, 15))
            for row in range(3):
                for i in range(n - row): ang = (i + .5 * row - (n - 1) / 2) * .62 / 5.5; px = cx - s * (1 - math.cos(ang)) * 5.5 * 1.6; py = cy + math.sin(ang) * 5.5; k = int(R.integers(0, 3)); put(f'Sandbag_{k}', px, py, 4 * .98, ang * -s + math.pi / 2 + R.normal(0, .05), 0, .04, ground(px, py) - .03 + row * .155, (.45, .45) if row == 0 and i % 2 == 0 else None)
    with open(os.path.join(DATA, 'theatre_things.bin'), 'wb') as f:
        f.write(struct.pack('<i', len(out)))
        for n, (b, L) in sorted(out.items()): a = np.concatenate(L); f.write(n.encode().ljust(16, b'\0') + struct.pack('<iff', len(a), b[0] * 100, b[1] * 100) + a.tobytes())
    # how thick the grass stands, a byte for every 3 metres, row by row from the north
    M = 1024; X, Y = grid(M); A, W = cv['A'] / 255., cv['B'] / 255.; g = (1 - soft(.05, .4, A[..., 0])) * (1 - .92 * soft(.2, .6, A[..., 1])) * (1 - .85 * A[..., 2]) * (1 - .8 * soft(.2, .8, W[..., 0])) * (1 - W[..., 1]); kind = fields(X, Y)[2]; g *= np.where((kind == STUBBLE) & (A[..., 2] < .3), .45, 1.) * (river(X, Y) > 15) * built(X, Y, .5) * (.55 + .45 * soft(-.5, .5, vn(X, Y, 24, 73, 3))); open(os.path.join(DATA, 'theatre_grass.bin'), 'wb').write((np.clip(g, 0, 1)[::-1] * 255).astype('u1').tobytes())
    print('INFO things', len(out), sum(len(q) for v in out.values() for q in v[1]), 'buildings', len(B), os.path.getsize(os.path.join(DATA, 'theatre_things.bin')) // 1024, 'KB')
def hedge():
    """A clump of hedge three metres long, hung with the same sprigs of leaves as the ash trees."""
    import kit, random; from kit import bpy, bmesh, Vector; from mathutils import Euler; from export import fbx
    kit.reset(); bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); r = random.Random(4)
    for _ in range(420):
        p = Vector((r.gauss(0, .8), r.gauss(0, .36), abs(r.gauss(.75, .42)) + .06)); h = r.uniform(.22, .40); e = Euler((r.gauss(0, .6) + 1.571, 0, r.uniform(0, 6.283))).to_matrix(); f = bm.faces.new([bm.verts.new(p + e @ Vector((a * h, b * h, 0))) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); j = r.randrange(4)
        for l, (a, b) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = ((j % 2 + .01 + a * .98) / 2, (1 - j // 2 + .01 + b * .98) / 2)
    me = bpy.data.meshes.new('t'); bm.to_mesh(me); me.normals_split_custom_set_from_vertices([(v.co - Vector((0, 0, .2))).normalized() for v in me.vertices]); o = bpy.data.objects.new('HedgeLeaf', me); bpy.context.collection.objects.link(o); fbx(o, 'SM_HedgeLeaf')

if __name__ == '__main__':
    for step in sys.argv[2:]: globals()[step]()
