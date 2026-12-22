"""Drapes a real cloth uniform over the soldier's body with Blender's cloth simulation, so the folds at knees, elbows, waist and ankles are true folds.
The body bends from its rest pose into a slight crouch while the loose cloth hangs and creases on it; the result is taken back to the rest pose and saved, with its weights, in uniform.npz.
python uniform.py <makehuman data folder> [frames]"""
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import soldier as S; from kit import *; import kit; import numpy as np, time
def main(frames=36):
    kit.reset(); V, F, W, J = S.body(); ix = S.SEG.index; hands = [ix(q + s) for q in ('hand', 'fing') for s in 'LR']; legs = [ix(q + s) for q in ('thigh', 'shin') for s in 'LR']; arms = [ix(q + s) for q in ('uarm', 'farm') for s in 'LR']; ank = J['footL'][2]
    bend = dict(hip=(0, 0, .790), lean=14, twist=-10, pelvis=(-8, 6, 0), head=(0, 0, 0), feet=(((.24, .13, .075), 0), ((-.20, -.13, .085), 14)), gun=((.40, -.10, -.12), 4, 4, 0)); G1 = S.pose(J, **bend); G0 = {s: (np.eye(3), np.zeros(3)) for s in S.SEG}
    from mathutils import Quaternion
    def at(t):   # the pose a fraction t of the way there, turning each part about its own joint
        G = {}
        for s in S.SEG: q = Quaternion().slerp(Matrix(G1[s][0].tolist()).to_quaternion(), t); M = np.array(q.to_matrix()); G[s] = M
        O = {}; par = dict(belly='pelvis', chest='belly', head='chest', uarmL='chest', uarmR='chest', farmL='uarmL', farmR='uarmR', handL='farmL', handR='farmR', fingL='handL', fingR='handR', thighL='pelvis', thighR='pelvis', shinL='thighL', shinR='thighR', footL='shinL', footR='shinR'); R = {}
        for s in S.SEG[:-1]:
            if s == 'pelvis': p = J[s] + (G1[s][0] @ J[s] + G1[s][1] - J[s]) * t
            else: M, o = R[par[s]]; p = M @ J[s] + o
            R[s] = (G[s], p - G[s] @ J[s])
        R['rifle'] = G0['rifle']; return R
    def warp(P, w, G, back=False):
        M = np.einsum('ns,sij->nij', w, np.array([G[s][0] for s in S.SEG])); o = w @ np.array([G[s][1] for s in S.SEG]); return np.einsum('nij,nj->ni', np.linalg.inv(M), P - o) if back else np.einsum('nij,nj->ni', M, P) + o
    # the body to collide with
    ids = sorted({i for f in F['body'] for i in f}); a = {v: n for n, v in enumerate(ids)}; me = bpy.data.meshes.new('body'); me.from_pydata([tuple(V[i]) for i in ids], [], [[a[i] for i in f] for f in F['body']]); me.update(); b = bpy.data.objects.new('body', me); bpy.context.collection.objects.link(b); b.shape_key_add(name='Basis'); sc = bpy.context.scene; K = 6
    for k in range(1, K + 1): q = b.shape_key_add(name=f'k{k}'); q.data.foreach_set('co', warp(V[ids], W[ids], at(k / K)).ravel())
    move = frames - 12
    for k in range(1, K + 1):
        q = b.data.shape_keys.key_blocks[f'k{k}']; f = lambda j: 1 + move * j / K; q.value = 0; q.keyframe_insert('value', frame=f(k - 1)); q.value = 1; q.keyframe_insert('value', frame=f(k))
        if k < K: q.value = 0; q.keyframe_insert('value', frame=f(k + 1))
    b.modifiers.new('c', 'COLLISION'); b.collision.thickness_outer = .004; b.collision.cloth_friction = 14
    # the cloth: loose all over, tighter where it is tucked in
    top = lambda f: min(V[i][2] for i in f); faces = [f for f in F['helper-tights'] if top(f) > ank + .035 and max(W[i][hands].sum() for i in f) < .75]; ids = sorted({i for f in faces for i in f}); a = {v: n for n, v in enumerate(ids)}
    me = bpy.data.meshes.new('cloth'); me.from_pydata([tuple(V[i]) for i in ids], [], [[a[i] for i in f] for f in faces]); me.update(); N = np.array([v.normal for v in me.vertices]); w = W[ids]; P = V[ids]; bm = bmesh.new(); bm.from_mesh(me); edge = np.array([v.is_boundary for v in bm.verts]); bm.free()
    waist = np.exp(-((P[:, 2] - J['pelvis'][2] - .115) / .035) ** 2) * (np.abs(P[:, 1]) < .24); push = .010 + .020 * w[:, legs].sum(1) + .011 * w[:, arms].sum(1); me.vertices.foreach_set('co', (P + N * (push * (1 - .55 * waist) * np.where(edge, .4, 1))[:, None]).ravel()); o = bpy.data.objects.new('cloth', me); bpy.context.collection.objects.link(o)
    for s in S.SEG: o.vertex_groups.new(name=s)
    pin = o.vertex_groups.new(name='pin'); near = lambda p, c, r: max(0., 1 - abs(p - c) / r)
    for n in range(len(ids)):
        for c in np.nonzero(w[n] > .005)[0]: o.vertex_groups[int(c)].add([n], float(w[n, c]), 'REPLACE')
        v = 1. if edge[n] else max(.05, .60 * waist[n], .35 * near(P[n][2], J['uarmL'][2] + .02, .07) * (abs(P[n][1]) < .24), .16 * near(P[n][2], J['shinL'][2], .06))   # held at waist, shoulders and a little at the knees, or it slides down
        pin.add([n], float(v), 'REPLACE')
    m = o.modifiers.new('sub', 'SUBSURF'); m.levels = m.render_levels = 2; m.subdivision_type = 'CATMULL_CLARK'; dg = bpy.context.evaluated_depsgraph_get(); hi = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); h = bpy.data.objects.new('hi', hi); bpy.context.collection.objects.link(h); [h.vertex_groups.new(name=g.name) for g in o.vertex_groups]; bpy.data.objects.remove(o)
    n = len(hi.vertices); WW = np.zeros((n, len(S.SEG))); PP = np.zeros(n)
    for i, v in enumerate(hi.vertices):
        for g in v.groups:
            if g.group < len(S.SEG): WW[i, g.group] = g.weight
            else: PP[i] = g.weight
    WW /= np.maximum(WW.sum(1, keepdims=True), 1e-9); C0 = np.empty(n * 3); hi.vertices.foreach_get('co', C0); C0 = C0.reshape(-1, 3); print('INFO cloth points', n)
    h.shape_key_add(name='Basis')   # pinned edges follow the body
    for k in range(1, K + 1):
        q = h.shape_key_add(name=f'k{k}'); q.data.foreach_set('co', warp(C0, WW, at(k / K)).ravel()); f = lambda j: 1 + move * j / K; q.value = 0; q.keyframe_insert('value', frame=f(k - 1)); q.value = 1; q.keyframe_insert('value', frame=f(k))
        if k < K: q.value = 0; q.keyframe_insert('value', frame=f(k + 1))
    c = h.modifiers.new('cloth', 'CLOTH'); s = c.settings; s.quality = 7; s.mass = .22; s.tension_stiffness = s.compression_stiffness = 22; s.shear_stiffness = 8; s.bending_stiffness = .10; s.tension_damping = s.compression_damping = 6; s.air_damping = 1.2; s.vertex_group_mass = 'pin'; s.pin_stiffness = 1.; s.shrink_min = -.075; s.shrink_max = -.075; c.collision_settings.collision_quality = 3; c.collision_settings.distance_min = .003; c.point_cache.frame_start = 1; c.point_cache.frame_end = frames + 2
    t0 = time.time()
    for f in range(1, frames + 1):
        sc.frame_set(f)
        if f % 8 == 0: print('INFO frame', f, round(time.time() - t0), 's', flush=True)
    dg = bpy.context.evaluated_depsgraph_get(); e = h.evaluated_get(dg).data; C = np.empty(n * 3); e.vertices.foreach_get('co', C); C = C.reshape(-1, 3); R0 = warp(C, WW, at(1.), True); far = np.linalg.norm(R0 - C0, axis=1); print('INFO moved', far.mean().round(4), far.max().round(3), np.isfinite(C).all()); k = np.clip((far - .05) / .07, 0, 1); E = np.array([e.vertices for e in hi.edges]); D = R0 - C0
    for _ in range(25): q = np.zeros(n); c_ = np.zeros(n); [np.add.at(q, E[:, i], k[E[:, 1 - i]]) or np.add.at(c_, E[:, i], 1) for i in (0, 1)]; k = np.maximum(k * .5 + .5 * q / np.maximum(c_, 1), 0)
    R0 = C0 + D * (1 - np.clip(k * 1.3, 0, 1))[:, None]   # where the cloth slid too far, ease back to where it started
    G = np.linalg.norm(R0 - C0, axis=1); print('INFO kept', G.mean().round(4), G.max().round(3))
    np.savez_compressed(os.path.join(HERE, 'uniform.npz'), rest=R0.astype(np.float32), posed=C.astype(np.float32), faces=np.array([list(p.vertices) for p in hi.polygons], np.int32), weights=WW.astype(np.float16))
if __name__ == '__main__': main(int(sys.argv[2]) if len(sys.argv) > 2 else 36)
