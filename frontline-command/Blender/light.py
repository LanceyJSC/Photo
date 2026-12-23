"""Lighter versions for things seen from further off, and the parachute. Usage: light.py men <folder with troop_*.npz> | leaves | chute"""
import sys, glob, os
import numpy as np
import kit
from kit import *
import export as X
def men(folder):
    import troops as T
    for f in sorted(glob.glob(folder + '/troop_*.npz')):
        code = os.path.basename(f)[6:-4]; d = np.load(f)
        for name, most in (('_L1', 9000), ('_L2', 2200)):
            kit.reset(); me = bpy.data.meshes.new('m'); me.from_pydata(d['co'].tolist(), [], d['f'].tolist()); uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', d['uv'].ravel()); o = bpy.data.objects.new('m', me); bpy.context.collection.objects.link(o); w = d['w'].astype(float)
            for i, s in enumerate(T.SEG):
                g = o.vertex_groups.new(name=s)
                for v in np.nonzero(w[:, i] > .004)[0]: g.add([int(v)], float(w[v, i]), 'REPLACE')
            bpy.ops.object.select_all(action='DESELECT'); T.lighter(o, most); o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); T.skeleton(o, dict(zip(T.SEG, d['joints'])), f'SK_Troop_{code}{name}')
def leaves():
    """Trees in the middle distance: fewer leaves, each larger, so the crown keeps its shape."""
    rnd = np.random.default_rng(5)
    for n, keep, big in (('OakLeaf', .28, 1.85), ('AshLeaf', .28, 1.85), ('HedgeLeaf', .32, 1.75)):
        kit.reset(); bpy.ops.import_scene.fbx(filepath=f'{X.OUT}/Meshes/SM_{n}.fbx'); o = next(q for q in bpy.data.objects if q.type == 'MESH'); me = o.data; me.transform(o.matrix_world); o.matrix_world.identity(); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); lp = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', lp); uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); nor = np.array([q.vector for q in me.corner_normals])
        key = np.unique(np.round(co, 5), axis=0, return_inverse=True)[1].ravel(); L = [p.loop_start for p in me.polygons]; tot = [p.loop_total for p in me.polygons]; up = list(range(key.max() + 1))
        def root(i):
            while up[i] != i: up[i] = up[up[i]]; i = up[i]
            return i
        for s, t in zip(L, tot): r = root(key[lp[s]]); [up.__setitem__(root(key[lp[s + k]]), r) for k in range(1, t)]
        lab = np.array([root(i) for i in range(len(up))])
        leaf = np.array([lab[key[lp[s]]] for s in L]); ids = np.unique(leaf); some = set(rnd.choice(ids, int(len(ids) * keep), replace=False).tolist()); V, F, U, N = [], [], [], []
        mid = {i: co[key_].mean(0) for i, key_ in ((i, np.nonzero(lab[key] == i)[0]) for i in some)}
        for s, t, i in zip(L, tot, leaf):
            if i not in some: continue
            F.append(tuple(range(len(V), len(V) + t)))
            for k in range(s, s + t): V.append(mid[i] + (co[lp[k]] - mid[i]) * big); U.append(uv[k]); N.append(nor[k])
        m2 = bpy.data.meshes.new('leaf'); m2.from_pydata(np.array(V).tolist(), [], F); l = m2.uv_layers.new(name='UVMap'); l.data.foreach_set('uv', np.array(U).ravel()); m2.polygons.foreach_set('use_smooth', [True] * len(m2.polygons)); m2.normals_split_custom_set(np.array(N).tolist()); q = bpy.data.objects.new(n + 'Mid', m2); bpy.context.collection.objects.link(q); X.fbx(q, f'SM_{n}Mid'); print('INFO', n, len(ids), 'leaves, kept', len(some))
def chute():
    """A round military parachute, 9 m across, with its lines running to the shoulders. The origin is the jumper's harness, 1.5 m above the feet."""
    k = Kit('SM_Chute'); cloth = paint('ChuteCloth', (.150, .155, .095), None, rough=.85, wear=0, dust_h=0); line = simple('ChuteLine', (.20, .20, .15), .9); n = 28; r0, top = 4.3, 7.9; v, f = [], []; J = 9; P = 4
    for j in range(J + 1):
        q = j / J; a = q * math.radians(96)
        for i in range(n * P): w = 2 * math.pi * i / (n * P); puff = 1 + .035 * abs(math.sin(w * n / 2)) * math.sin(min(a, math.pi / 2)); r = (.28 + (r0 - .28) * math.sin(a) ** .92) * puff; v.append((r * math.cos(w), r * math.sin(w), top - 2.55 * (1 - math.cos(a)) - (.10 * (1 - abs(math.sin(w * n / 2))) if j == J else 0)))
    N = n * P; f = [(j * N + i, (j + 1) * N + i, (j + 1) * N + (i + 1) % N, j * N + (i + 1) % N) for j in range(J) for i in range(N)]; k.mesh(v, f, cloth, bevel=0)
    for i in range(n): w = 2 * math.pi * i / n; a = Vector((r0 * .995 * math.cos(w), r0 * .995 * math.sin(w), top - 2.55 * (1 - math.cos(math.radians(96))) - .1)); s = 1 if a.y > 0 else -1; b = Vector((.0 + .05 * math.cos(w), s * .22, .62)); k.rod(a, b, .009, line, n=4)
    for s in (1, -1): k.rod((0, s * .22, .62), (0, s * .17, -.02), .022, line, n=6)
    o = k.join(); o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); X.full(o, 'Chute', 512)
if __name__ == '__main__': dict(men=lambda: men(sys.argv[2]), leaves=leaves, chute=chute)[sys.argv[1]]()
