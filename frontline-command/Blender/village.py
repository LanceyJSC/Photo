"""Buildings for the battlefield at life size: cottages, houses, a farm, barns and a church, each whole, damaged and gutted. Walls have thickness, real window openings,
floors and rafters behind them, so that a shell hole shows a room. python village.py <cache> <surfaces|build|sheet>
Every building is one model per surface (SM_V0a_Plaster, SM_V0a_Brick, ...), and all buildings share the same tiled surfaces (T_VPlaster_BC, ...)."""
import sys, os, math, random; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
CACHE = sys.argv[1] if len(sys.argv) > 1 else ''; IMP = os.path.join(HERE, '..', 'Unreal', 'Import')
SURF = {'Plaster': ('worn_plaster_wall', 3.2), 'Render': ('damaged_plaster', 3.), 'Brick': ('brick_wall_006', 1.9), 'Stone': ('stone_wall_04', 2.4), 'Tile': ('roof_tiles_14', 2.6), 'Slate': ('roof_slates_02', 2.4), 'Plank': ('old_planks_02', 2.), 'Dark': (None, 1.)}   # scan, metres across
# name: length, width, storeys, pitch, wall, roof, windows along the front, special
KINDS = {'V0': (9., 6.4, 1, .95, 'Plaster', 'Tile', 3, ''), 'V1': (10.5, 7.6, 2, .85, 'Render', 'Tile', 4, ''), 'V2': (8., 9., 2, 1.0, 'Brick', 'Slate', 3, ''), 'V3': (12.5, 7., 2, .8, 'Stone', 'Slate', 4, ''), 'V4': (19., 9.5, 1, .95, 'Brick', 'Tile', 0, 'barn'), 'V5': (21., 9.5, 2, 1.15, 'Stone', 'Slate', 5, 'church')}

class Shell:
    def __init__(s, seed): s.F = {k: ([], [], []) for k in SURF}; s.r = random.Random(seed); s.g = np.random.default_rng(seed)
    def quad(s, surf, P, uv=None):
        V, F, U = s.F[surf]; k = SURF[surf][1]; P = [np.asarray(p, 'd') for p in P]; n = len(V); V += P; F.append(tuple(range(n, n + len(P))))
        if uv is None: a = P[1] - P[0]; a = a / max(np.linalg.norm(a), 1e-9); nn = np.cross(P[1] - P[0], P[-1] - P[0]); nn = nn / max(np.linalg.norm(nn), 1e-9); b = np.cross(nn, a); uv = [(p @ a, p @ b) for p in P]
        U.append([(x / k, y / k) for x, y in uv])
    def box(s, surf, c, size, X=(1, 0, 0), Y=(0, 1, 0), Z=(0, 0, 1)):
        X, Y, Z = (np.array(q, 'd') * d / 2 for q, d in zip((X, Y, Z), size)); c = np.array(c, 'd')
        for a, b, n in ((X, Y, Z), (Y, Z, X), (Z, X, Y)):
            for q in (1, -1): s.quad(surf, [c + q * n - a - b * q, c + q * n + a - b * q, c + q * n + a + b * q, c + q * n - a + b * q])
    def sheet(s, M, at, U, W, thick, front, back, edge, cell, rough=None):
        """A wall or roof cut out of a grid of cells. M[j, i] says which are there; rough marks corners torn by a blast."""
        U, W, at = (np.array(q, 'd') for q in (U, W, at)); n = np.cross(U, W); nj, ni = M.shape; J = np.zeros((nj + 1, ni + 1, 2)); D = np.zeros((nj + 1, ni + 1))
        if rough is not None: J[rough] = s.g.uniform(-.42, .42, (int(rough.sum()), 2)) * cell; D[rough] = s.g.uniform(-.05, .05, int(rough.sum()))
        P = lambda i, j, back: at + U * (i * cell + J[j, i, 0]) + W * (j * cell + J[j, i, 1]) - n * (thick if back else 0) + n * D[j, i]; q2 = lambda i, j: (i * cell + J[j, i, 0], j * cell + J[j, i, 1]); solid = lambda i, j: 0 <= i < ni and 0 <= j < nj and M[j, i]
        torn = rough if rough is not None else np.zeros((nj + 1, ni + 1), bool)
        for j in range(nj):
            i = 0
            while i < ni:
                if not M[j, i]: i += 1; continue
                e = i + 1   # runs of whole cells become one long face
                while e < ni and M[j, e] and not torn[j:j + 2, i:e + 1].any() and not torn[j:j + 2, e:e + 2].any() and e - i < 12: e += 1
                s.quad(front, [P(i, j, 0), P(e, j, 0), P(e, j + 1, 0), P(i, j + 1, 0)], [q2(i, j), q2(e, j), q2(e, j + 1), q2(i, j + 1)]); s.quad(back, [P(e, j, 1), P(i, j, 1), P(i, j + 1, 1), P(e, j + 1, 1)], [q2(e, j), q2(i, j), q2(i, j + 1), q2(e, j + 1)]); i = e
            for i in range(ni):
                if not M[j, i]: continue
                for (a, b, c, d), o in (((i, j, i + 1, j), (i, j - 1)), ((i + 1, j, i + 1, j + 1), (i + 1, j)), ((i + 1, j + 1, i, j + 1), (i, j + 1)), ((i, j + 1, i, j), (i - 1, j))):
                    if not solid(*o): s.quad(edge, [P(a, b, 1), P(c, d, 1), P(c, d, 0), P(a, b, 0)])
    def rubble(s, surf, x, y, r, n, big=.5):
        for _ in range(n):
            a, q = s.r.uniform(0, 6.283), r * abs(s.r.gauss(0, .5)); e = np.linalg.qr(s.g.normal(size=(3, 3)))[0]; d = s.r.uniform(.12, big); z = max(0, .22 * r * (1 - q / r)) * s.r.random(); f = s.r.uniform(-.35, .35); yaw = s.r.uniform(0, 6.283)
            if surf == 'Plank': X = np.array((math.cos(yaw) * math.cos(f), math.sin(yaw) * math.cos(f), math.sin(f))); Y = np.cross((0, 0, 1), X); Y /= np.linalg.norm(Y); s.box(surf, (x + q * math.cos(a), y + q * math.sin(a), z + d * abs(math.sin(f)) / 2 + .04), (d, s.r.uniform(.08, .22), s.r.uniform(.03, .10)), X, Y, np.cross(X, Y))
            else: s.box(surf, (x + q * math.cos(a), y + q * math.sin(a), z + d * .2), (d, d * s.r.uniform(.4, .9), d * s.r.uniform(.12 if surf in ('Tile', 'Slate') else .25, .6)), e[0], e[1], e[2])

def smooth(g, n, m, k): from PIL import Image; return np.asarray(Image.fromarray(g.random((max(2, n // k), max(2, m // k))).astype('f')).resize((m, n), 3))
def make(name, hurt, seed):
    L, W, storeys, pitch, wall, roof, wins, special = KINDS[name]; s = Shell(seed); c = .25; T = .38; H = 2.75 * storeys + (.6 if storeys == 1 else .25)
    if special == 'barn': H = 4.6
    if special == 'church': H = 7.
    rise = W / 2 * pitch; inner = 'Plaster' if wall != 'Brick' or special else 'Render'
    blast = [(s.r.uniform(-.5, .5) * L, s.r.choice((-1, 1)) * W / 2, s.r.uniform(.45, 1.05) * H, s.r.uniform(1.5, 2.3) * (1.9 if hurt == 1 else 1.25)) for _ in range(0 if not hurt else 2 if hurt == 1 else 3)]
    def bite(X, Y, Z, k=1.):   # is this place blown away?
        g = np.zeros(np.broadcast(X, Y, Z).shape, bool); ns = smooth(s.g, *g.shape, 3) * .9 + .5 * s.g.random(g.shape)
        for x, y, z, r in blast: g |= np.sqrt((X - x) ** 2 + (Y - y) ** 2 + (Z - z) ** 2) < r * k * (.55 + .62 * ns)
        if hurt == 2: g |= Z > H * (.42 + .62 * smooth(s.g, *g.shape, 9)) + rise * .5 * ns
        return g
    def face(at, U, length, front_side, gable):
        ni, nj = round(length / c), round((H + (rise if gable else 0)) / c); i, j = np.meshgrid((np.arange(ni) + .5) * c, (np.arange(nj) + .5) * c); M = np.ones((nj, ni), bool); at = np.array(at, 'd'); U = np.array(U, 'd')
        if gable: M &= j < H + rise * (1 - np.abs(i - length / 2) / (length / 2)) - .05
        holes = []
        def hole(x, z, w, h, door=0): M[(np.abs(i - x) < w / 2) & (j > z) & (j < z + h)] = False; holes.append((x, z, w, h, door))
        snap = lambda v: round(v / c) * c
        if special == 'barn':
            if front_side: hole(length / 2, 0, 4., 3.75, 2)
            elif gable: hole(length / 2, H - .5, 1.5, 1.5)
        elif special == 'church':
            if not gable: [hole(snap(length * (q + .5) / wins), 1.5, 1.5, 4.) for q in range(wins)]
            else: hole(length / 2, 0, 2., 3., 1); hole(length / 2, H - 1.5, 2., 2.)
        else:
            n = wins if not gable else 2
            for st in range(storeys):
                for q in range(n):
                    x = snap(length * (q + .5) / n); z = 2.75 * st + .75
                    if front_side and st == 0 and q == n // 2: hole(x, 0, 1., 2.25, 1)
                    elif not gable or s.r.random() < .55: hole(x, z, 1., 1.5)
            if gable: hole(length / 2, H + .25, .75, 1.)
        X, Y, Z = at[0] + U[0] * i, at[1] + U[1] * i, j; B = bite(X, Y, Z) & M if hurt else np.zeros_like(M); M &= ~B
        if hurt:   # nothing hangs in the air
            seen = np.zeros_like(M); seen[0] = M[0]
            for jj in range(1, nj):
                row = M[jj] & (seen[jj - 1] | np.roll(seen[jj - 1], 1) | np.roll(seen[jj - 1], -1))
                for _ in range(6): row |= M[jj] & (np.roll(row, 1) | np.roll(row, -1))
                seen[jj] = row
            B |= M & ~seen; M = seen
        R = np.zeros((nj + 1, ni + 1), bool)
        for a in (0, 1):
            for b in (0, 1): R[a:nj + a, b:ni + b] |= B
        R[0] = False; s.sheet(M, at, U, (0, 0, 1), T, wall, inner, 'Brick' if hurt and wall != 'Stone' else wall, c, R); n = np.cross(U, (0, 0, 1))
        for x, z, w, h, door in holes:   # frames, glass, sills and doors where the wall round them still stands
            jj, ii = min(nj - 1, int((z + h + .1) / c)), int(x / c)
            if B[max(0, int(z / c) - 1):jj + 1, max(0, int((x - w / 2) / c) - 1):int((x + w / 2) / c) + 2].any(): continue
            m = at + U * x + np.array((0, 0, z + h / 2)) - n * .16; Up = (0, 0, 1)
            if door: [s.box('Plank', m + U * (w * (q + .5) / door - w / 2) + n * .04 * (q + 1), (w / door - .03, .07, h - .04), U, n) for q in range(door)]; s.box('Plank', m + np.array((0, 0, h / 2 - .03)) + n * .08, (w + .16, .16, .12), U, n); continue
            for q in (-1, 1): s.box('Plank', m + U * q * (w / 2 - .035), (.07, .09, h), U, n); s.box('Plank', m + np.array((0, 0, q * (h / 2 - .035))), (w, .09, .07), U, n)
            s.box('Plank', m, (.045, .06, h), U, n); s.box('Plank', m + np.array((0, 0, h * .12)), (w, .06, .045), U, n); s.box('Stone', m - np.array((0, 0, h / 2 + .05)) + n * .16, (w + .3, .26, .10), U, n)
            if special != 'church': s.box('Stone' if wall != 'Brick' else 'Brick', m + np.array((0, 0, h / 2 + .10)) + n * .165, (w + .3, .05, .2), U, n)
            if not hurt or s.r.random() < .35: s.quad('Dark', [m - n * .03 + U * a * w / 2 + np.array((0, 0, b * h / 2)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            if storeys == 2 and not special and s.r.random() < .55:   # shutters
                for q in (-1, 1): s.box('Plank', m + U * q * (w * .97 + .06) + n * .20, (.5, .04, h), U, n)
        return M
    face((-L / 2, -W / 2, 0), (1, 0, 0), L, 1, 0); face((L / 2, W / 2, 0), (-1, 0, 0), L, 0, 0); face((L / 2, -W / 2, 0), (0, 1, 0), W, 0, 1); face((-L / 2, W / 2, 0), (0, -1, 0), W, 0, 1)
    # floors, broken where the walls are
    for st in range(1, storeys + (special == '')):
        ni, nj = round((L - 2 * T) / .5), round((W - 2 * T) / .5); i, j = np.meshgrid(np.arange(ni) * .5 - L / 2 + T, np.arange(nj) * .5 - W / 2 + T); M = np.ones((nj, ni), bool); z = 2.75 * st
        if special: break
        if hurt: M &= ~bite(i, j, np.full_like(i, z), 1.15)
        if hurt == 2: M &= smooth(s.g, nj, ni, 4) > .42
        if M.any(): s.sheet(M, (-L / 2 + T, -W / 2 + T, z), (1, 0, 0), (0, 1, 0), .22, 'Plank', 'Render', 'Plank', .5, None)
    s.box('Render', (0, 0, .02), (L - .5, W - .5, .04))
    # the roof: rafters and battens, and tiles over whatever is left
    sl = math.hypot(W / 2, rise); over = .45; ang = np.array((0, W / 2, rise)) / sl
    for side in (-1, 1) if hurt < 2 else ():
        ax = np.array((side * 1., 0, 0)); up = np.array((0, side * -1. * W / 2, rise)) / sl * 1.; up = np.array((0, -side * -1 * (W / 2) / sl, rise / sl)) if 0 else up; base = np.array((-side * (L / 2 + .35), side * W / 2, H)) - up * over; base[2] += .06; length = L + .7; ax = np.array((side * 1., 0, 0)); n = np.cross(ax, up)
        if n[2] < 0: ax = -ax; base[0] = -base[0]; n = -n
        ni, nj = round(length / .35), round((sl + over) / .35); i, j = np.meshgrid((np.arange(ni) + .5) * .35, (np.arange(nj) + .5) * .35); M = np.ones((nj, ni), bool); X, Y, Z = base[0] + ax[0] * i, base[1] + up[1] * j, base[2] + up[2] * j; B = np.zeros_like(M)
        if hurt: B = bite(X, Y, Z, 1.5) if hurt == 1 else smooth(s.g, nj, ni, 5) < .74; B |= s.g.random(M.shape) < .02
        R = np.zeros((nj + 1, ni + 1), bool)
        for a in (0, 1):
            for b in (0, 1): R[a:nj + a, b:ni + b] |= B
        k = (sl + over) / (nj * .35); s.sheet(M & ~B, base + n * .13, ax, up * k, .06, roof, 'Plank', roof, .35, R)
        for q in range(round(length / .7) + 1):   # rafters
            x = min(q * .7, length - .05) + .02; top = sl + over
            if hurt: top *= 1 if hurt == 1 and s.r.random() < .8 else s.r.uniform(.25, 1.) if s.r.random() < .8 else 0
            if hurt == 2 and s.r.random() < .35: continue
            if top > .3: s.box('Plank', base + ax * x + up * top / 2 + n * .02, (.09, top, .16), ax, up, n)
        s.box('Plank', base + ax * length / 2 + up * .02 + n * .06, (length, .04, .20), ax, up, n) if hurt < 2 else None
    if hurt < 2: s.box(roof, (0, 0, H + rise + .16), (L + .7, .30, .12))
    if not special:
        for x in (-L / 2 + .55, L / 2 - .55)[:1 + (L > 10)]: h = rise + 1.25; s.box('Brick', (x, 0, H + h / 2 - .1), (.75, .62, h)) if hurt < 2 else s.box('Brick', (x, 0, H * .45), (.8, .7, H * .9)); s.box('Stone', (x, 0, H + h - .08), (.9, .77, .12)) if hurt < 2 else None; [s.box('Tile', (x + q, 0, H + h + .16), (.22, .22, .36)) for q in (-.18, .18)] if hurt == 0 else None
    if special == 'church':   # the tower, with louvred belfry openings and a slate spire
        t = 5.4; X = -L / 2 - t / 2 + .3; h = 17. if hurt < 2 else 12.
        for U, at in (((1, 0, 0), (X - t / 2, -t / 2, 0)), ((0, 1, 0), (X + t / 2, -t / 2, 0)), ((-1, 0, 0), (X + t / 2, t / 2, 0)), ((0, -1, 0), (X - t / 2, t / 2, 0))):
            ni, nj = round(t / c), round(h / c); i, j = np.meshgrid((np.arange(ni) + .5) * c, (np.arange(nj) + .5) * c); M = np.ones((nj, ni), bool); M[(np.abs(i - t / 2) < .75) & (j > 12.) & (j < 15.)] = False; M[(np.abs(i - t / 2) < .4) & (j > 6.) & (j < 8.)] = False; B = np.zeros_like(M)
            if hurt: a = np.array(at, 'd') + np.array(U, 'd') * t / 2; B = (np.hypot(i - t / 2 - s.r.uniform(-1.5, 1.5), j - s.r.uniform(6, 11)) < s.r.uniform(1., 1.9) * (.6 + .6 * smooth(s.g, nj, ni, 3))) | (j > h - (0 if hurt == 1 else 3.6 * smooth(s.g, nj, ni, 6)))
            R = np.zeros((nj + 1, ni + 1), bool)
            for a in (0, 1):
                for b in (0, 1): R[a:nj + a, b:ni + b] |= B & M
            s.sheet(M & ~B, at, U, (0, 0, 1), .7, 'Stone', 'Stone', 'Stone', c, R); u = np.array(U, 'd'); nn = np.cross(u, (0, 0, 1)); m = np.array(at, 'd') + u * t / 2
            if hurt < 2: [s.box('Plank', m + np.array((0, 0, 12.2 + q * .3)) - nn * .25, (1.5, .3, .04), u, (nn * .8 + np.array((0, 0, -.6)))) for q in range(9)]
            for q in (0, 1): s.box('Stone', m + u * (q - .5) * (t - .1) + nn * .15 + np.array((0, 0, 3.4)), (.9, .9, 6.8), u, nn)   # buttresses
        for z in (5.3, 11.2, 16.9): s.box('Stone', (X, 0, z), (t + .3, t + .3, .22)) if z < h else None
        if hurt < 2:
            a = [np.array((X + q * (t / 2 + .25), w * (t / 2 + .25), h)) for q, w in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; tip = np.array((X, 0, h + 9.5)); [s.quad('Slate', [a[q], a[(q + 1) % 4], tip]) for q in range(4)]; s.box('Dark', (X, 0, h + 10.3), (.08, .08, 1.7)); s.box('Dark', (X, 0, h + 10.6), (.8, .08, .08))
    if hurt:
        w = 'Brick' if wall != 'Stone' else 'Stone'
        for x, y, z, r in blast: s.rubble(w, x, y * 1.25, r * .8 + .8, 60 * hurt, .55); s.rubble('Plank', x, y * 1.2, r + .7, 16 * hurt, 2.4); s.rubble(roof, x, y * 1.3, r * .8 + .8, 30 * hurt, .4)
        if hurt == 2: [s.rubble(q, 0, 0, W * .62, n, d) for q, n, d in ((w, 260, .7), (roof, 120, .5), ('Plank', 90, 4.2))]
    return s
def objects(name, hurt, seed):
    from kit import bpy; s = make(name, hurt, seed); out = []
    for k, (V, F, U) in s.F.items():
        if not F: continue
        me = bpy.data.meshes.new(k); me.from_pydata([tuple(v) for v in V], [], F); uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', [q for f in U for p in f for q in p]); o = bpy.data.objects.new(f'{name}{"abc"[hurt]}_{k}', me); bpy.context.collection.objects.link(o); out.append((k, o))
    return out
def build():
    import kit; from export import fbx
    for i, n in enumerate(KINDS):
        for hurt in range(3): kit.reset(); [fbx(o, 'SM_' + o.name) for _, o in objects(n, hurt, 100 + i * 10 + hurt)]
def surfaces():
    """The tiled surfaces, for the buildings and for the land."""
    from PIL import Image
    for n, (scan, _) in {**{'V' + k: v for k, v in SURF.items()}, 'Meadow': ('rocky_terrain_02', 0), 'Rock': ('aerial_rocks_02', 0), 'Gravel': ('rocky_trail', 0), 'Plough': ('farm_furrows', 0), 'Leaves': ('forest_leaves_03', 0)}.items():
        out = os.path.join(IMP, 'Textures', f'T_{n}_'); size = 1024
        if scan is None: Image.new('RGB', (16, 16), (16, 18, 20)).save(out + 'BC.jpg'); Image.new('RGB', (16, 16), (0, 40, 0)).save(out + 'M.jpg'); Image.new('RGB', (16, 16), (128, 128, 255)).save(out + 'N.jpg'); continue
        g = lambda k: Image.open(f'{CACHE}/surfaces/{scan}_{k}.jpg').convert('RGB').resize((size, size), 1); tone = {'VBrick': (.74, .84, .92), 'VTile': (1.18, .80, .66), 'VSlate': (.50, .53, .58), 'Gravel': (.86, .86, .84), 'Meadow': (1., .98, .95)}.get(n, (1, 1, 1)); Image.fromarray((np.asarray(g('Diffuse')) * tone).clip(0, 255).astype('u1')).save(out + 'BC.jpg', quality=90); a = np.asarray(g('nor_gl')).copy(); a[..., 1] = 255 - a[..., 1]; Image.fromarray(a).save(out + 'N.jpg', quality=90, subsampling=0); r = np.asarray(g('Rough'))[..., 0]; Image.fromarray(np.stack((r * 0, r, r * 0), -1)).save(out + 'M.jpg', quality=88)
    print('INFO surfaces')
def sheet():
    """All of them side by side, to look at."""
    import kit; from kit import bpy, Vector; kit.reset(); mats = {}
    for k in SURF:
        m = bpy.data.materials.new(k); m.use_nodes = True; nt = m.node_tree; b = next(q for q in nt.nodes if q.type == 'BSDF_PRINCIPLED'); t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(IMP, 'Textures', f'T_V{k}_BC.jpg')); nt.links.new(t.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .9; mats[k] = m
    for i, n in enumerate(KINDS):
        for hurt in range(3):
            for k, o in objects(n, hurt, 100 + i * 10 + hurt): o.data.materials.append(mats[k]); o.location = ((i % 3) * 34 + (9 if n == 'V5' else 0), (hurt + 3 * (i // 3)) * -24, 0); o.rotation_euler = (0, 0, .35)
    bpy.ops.mesh.primitive_plane_add(size=600); sc = bpy.context.scene; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.5, .62, .8, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .8; l = bpy.data.lights.new('s', 'SUN'); l.energy = 4; l.angle = .02; o = bpy.data.objects.new('s', l); sc.collection.objects.link(o); o.rotation_euler = (.9, .1, .7)
    cd = bpy.data.cameras.new('c'); cd.lens = 40; cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); cam.location = (38, -205, 88); cam.rotation_euler = (Vector((38, -58, 0)) - cam.location).to_track_quat('-Z', 'Y').to_euler(); sc.camera = cam; sc.render.engine = 'CYCLES'; sc.cycles.samples = 12; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 1360, 1040; sc.view_settings.view_transform = 'AgX'; sc.render.filepath = sys.argv[3]; bpy.ops.render.render(write_still=True)
if __name__ == '__main__': [globals()[q]() for q in sys.argv[2:3]]
