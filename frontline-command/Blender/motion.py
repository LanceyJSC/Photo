"""Recorded human movement for the soldiers. Takes motion capture (Carnegie Mellon University Motion Capture Database, free to use, BVH version by B. Hahne),
fits it to our soldiers' limbs and saves the parts the game uses in Unreal/Content/Data/moves.bin.
python motion.py <makehuman data folder> <cmu-mocap data folder>
File: joints at rest, then clips. Every frame: where the hips are, then how far each part has turned from rest. Metres, x forward, y left, z up; FLMen.cpp turns them into Unreal's axes."""
import sys, os, struct, math; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, soldier as S
BODY = S.SEG[:-1]; N = len(BODY); PAR = dict(belly='pelvis', chest='belly', head='chest', uarmL='chest', uarmR='chest', farmL='uarmL', farmR='uarmR', handL='farmL', handR='farmR', fingL='handL', fingR='handR', thighL='pelvis', thighR='pelvis', shinL='thighL', shinR='thighR', footL='shinL', footR='shinR')
END = dict(uarm='farm', farm='hand', hand='fing', fing='tip', thigh='shin', shin='foot', foot='toe')
FROM = dict(pelvis='Hips', belly='LowerBack', chest='Spine1', head='Head', **{f'{a}{s}': f'{n}{b}' for s, n in (('L', 'Left'), ('R', 'Right')) for a, b in (('uarm', 'Arm'), ('farm', 'ForeArm'), ('hand', 'Hand'), ('fing', 'Hand'), ('thigh', 'UpLeg'), ('shin', 'Leg'), ('foot', 'Foot'))})
C = np.array([[0, 0, 1.], [1, 0, 0], [0, 1, 0]])   # the recordings face z with y up
INCH = .0564                                       # metres in one of their units
def load(p):
    J, st = [], []; it = iter(open(p))
    for l in it:
        w = l.split()
        if not w: continue
        if w[0] in ('ROOT', 'JOINT'): J.append(dict(name=w[1], par=st[-1] if st else -1)); st.append(len(J) - 1)
        elif w[0] == 'End': J.append(dict(name=J[st[-1]]['name'] + '_End', par=st[-1], ch=[])); st.append(len(J) - 1)
        elif w[0] == 'OFFSET': J[st[-1]]['off'] = np.array([float(q) for q in w[1:]])
        elif w[0] == 'CHANNELS': J[st[-1]]['ch'] = w[2:]
        elif w[0] == '}': st.pop()
        elif w[0] == 'Frame': break
    return J, np.array([[float(q) for q in l.split()] for l in it if l.strip()])
def turn(ax, a):
    a = np.radians(a); c, s, o, z = np.cos(a), np.sin(a), np.ones_like(a), np.zeros_like(a); M = dict(X=[[o, z, z], [z, c, -s], [z, s, c]], Y=[[c, z, s], [z, o, z], [-s, z, c]], Z=[[c, -s, z], [s, c, z], [z, z, o]])[ax]; return np.moveaxis(np.array(M), -1, 0)
def world(J, D):
    R, P, k = [], [], 0
    for j in J:
        r = np.repeat(np.eye(3)[None], len(D), 0); t = np.repeat(j['off'][None], len(D), 0).astype(float)
        for c in j['ch']:
            v = D[:, k]; k += 1
            if c.endswith('position'): t[:, 'XYZ'.index(c[0])] = v
            else: r = r @ turn(c[0], v)
        p = j['par']; R.append(r if p < 0 else R[p] @ r); P.append(t if p < 0 else P[p] + np.einsum('nij,nj->ni', R[p], t))
    return np.array(R), np.array(P)
def between(a, b):
    """The smallest turn that takes direction a to direction b."""
    a, b = S.unit(a), S.unit(b); v = np.cross(a, b); c = a @ b; K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)
def quat(M):
    from mathutils import Matrix
    return np.array([(lambda q: (q.x, q.y, q.z, q.w))(Matrix(m.tolist()).to_quaternion()) for m in M])
def mat(q): x, y, z, w = (q / np.linalg.norm(q, axis=-1, keepdims=True)).T; return np.moveaxis(np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]).T, 1, 2) if q.ndim > 1 else mat(q[None])[0]
def joints(J, Q, H):
    """Where every joint is, from the turns of the parts and the hips."""
    P = np.zeros((len(Q), N, 3)); M = np.array([mat(Q[:, i]) for i in range(N)])
    for i, b in enumerate(BODY): P[:, i] = H if b == 'pelvis' else P[:, BODY.index(PAR[b])] + np.einsum('nij,j->ni', M[BODY.index(PAR[b])], J[b] - J[PAR[b]])
    return P, M
def fit(J, path, a, b, step=4, way=True):
    """Frames a to b of a recording on our soldier: turns (frames, parts, 4), hips. 120 frames a second down to 30."""
    B, D = load(path); R, P = world(B, D[a:b:step]); ix = {j['name']: i for i, j in enumerate(B)}; Q = np.zeros((R.shape[1], N, 4))
    for i, s in enumerate(BODY):
        k = ix[FROM[s]]; M = C @ R[k] @ C.T; e = END.get(s[:-1])
        if e: kid = next((j for j in B if j['par'] == k and np.linalg.norm(j['off']) > .3 and 'Thumb' not in j['name']), B[k]); to = 'tip' + s[-1] if s[:4] == 'fing' else e + s[-1]; M = M @ between(J[to] - J[s], C @ kid['off'])
        Q[:, i] = quat(M)
    
    for t in range(1, len(Q)): Q[t] *= np.where((Q[t] * Q[t - 1]).sum(-1, keepdims=True) < 0, -1, 1)
    leg = lambda f: sum(np.linalg.norm(f(x) - f(y)) for x, y in (('a', 'b'), ('b', 'c'))); ours = np.linalg.norm(J['shinL'] - J['thighL']) + np.linalg.norm(J['footL'] - J['shinL']); o = {j['name']: np.linalg.norm(j['off']) for j in B}; k = ours / (o['LeftLeg'] + o['LeftFoot']); H = (C @ P[ix['Hips']].T).T * k
    return Q, H
def about_z(Q, H, deg):
    """Turns the whole clip round to face another way."""
    a = math.radians(deg); z = np.array([0, 0, math.sin(a / 2), math.cos(a / 2)]); x, y, zz, w = Q[..., 0], Q[..., 1], Q[..., 2], Q[..., 3]; c, s = z[3], z[2]; q = np.stack([c * x - s * y, c * y + s * x, c * zz + s * w, c * w - s * zz], -1); m = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]); return q, H @ m.T
def low(J, Q, H):
    """The lowest point of the body in every frame: soles, knees, hands, hips, chest, head."""
    P, M = joints(J, Q, H); L = []
    for s in 'LR':
        i = BODY.index('foot' + s); f, t = J['foot' + s], J['toe' + s]
        for p in ((f[0] - .07, f[1], -.012), (t[0] + .03, t[1], -.012), (t[0] + .03, t[1] + .03, -.012), (t[0] + .03, t[1] - .03, -.012)): L.append((P[:, i] + np.einsum('nij,j->ni', M[i], np.array(p) - f))[:, 2])
        L += [P[:, BODY.index('shin' + s), 2] - .085, P[:, BODY.index('hand' + s), 2] - .05, P[:, BODY.index('farm' + s), 2] - .06]
    for b, r in (('pelvis', .13), ('chest', .15), ('head', .11)): L.append(P[:, BODY.index(b), 2] - r)
    return np.min(L, 0)
def smooth(x, n): k = np.hanning(2 * n + 3)[1:-1]; k /= k.sum(); return np.convolve(np.pad(x, n, mode='edge'), k, 'valid')
def facing(Q):
    m = mat(Q[:, 0]) @ np.array([1., 0, 0]); return math.degrees(math.atan2(m[:, 1].mean(), m[:, 0].mean()))
def stride(J, path, frames=40):
    """One full double step that ends exactly as it began, facing and moving along x."""
    Q, H = fit(J, path, 8, 100000, 1); n = len(Q); best = None; d = lambda i, j: (1 - np.abs((Q[i] * Q[j]).sum(-1)))[[0, 1, 2, 12, 13, 14, 15, 16, 17]].sum()
    for i in range(6, n - 60, 2):
        for L in range(66, min(118, n - i - 4), 1):
            e = d(i, i + L)
            if best is None or e < best[0]: best = (e, i, L)
    e, i, L = best; q, h = Q[i:i + L + 1].copy(), H[i:i + L + 1].copy(); go = h[-1] - h[0]; a = -math.degrees(math.atan2(go[1], go[0])); q, h = about_z(q, h, a); go = h[-1] - h[0]; t = np.linspace(0, 1, L + 1)[:, None]
    for p in range(N):   # share the small difference between the two ends out along the clip
        last = q[-1, p] * (1 if q[-1, p] @ q[0, p] > 0 else -1); q[:, p] += (q[0, p] - last) * (t - .5) ; q[:, p] /= np.linalg.norm(q[:, p], axis=-1, keepdims=True)
    h = h - h[0] - t * go; h[:, :2] -= h[:, :2].mean(0); h[:, 2] += J['pelvis'][2]; pick = np.linspace(0, L, frames + 1); g = lambda a: np.stack([np.interp(pick, np.arange(L + 1), c) for c in a.reshape(L + 1, -1).T], -1).reshape((frames + 1,) + a.shape[1:]); q, h = g(q), g(h); q /= np.linalg.norm(q, axis=-1, keepdims=True); l = low(J, q, h); h[:, 2] -= np.percentile(l, 30); l = low(J, q, h); h[:, 2] += np.maximum(0, -l); print('INFO stride', os.path.basename(path), 'match', round(float(e), 4), 'length', round(float(go[0]), 2), 'm in', round(L / 120, 2), 's'); return q[:-1], h[:-1], float(go[0])
def cut(J, path, a, b, way=0., ground=True, rate=None):
    """A piece of a recording, standing on the ground, starting over the origin. rate: seconds the piece should take, or a warp of 0..1 to 0..1."""
    Q, H = fit(J, path, a, b); Q, H = about_z(Q, H, way - facing(Q[:4])); H[:, :2] -= H[0, :2]
    if ground: l = low(J, Q, H); H[:, 2] -= smooth(l, 3); l = low(J, Q, H); H[:, 2] += np.maximum(0, -l)
    if rate: n = len(Q); T, warp = rate; m = max(2, int(round(T * 30)) + 1); at = np.clip([warp(i / (m - 1)) * (n - 1) for i in range(m)], 0, n - 1); g = lambda A: np.stack([np.interp(at, np.arange(n), c) for c in A.reshape(n, -1).T], -1).reshape((m,) + A.shape[1:]); Q, H = g(Q), g(H); Q /= np.linalg.norm(Q, axis=-1, keepdims=True)
    return Q, H
def still(J, name):
    G = S.pose(J, **S.POSES[name]); return quat(np.array([G[b][0] for b in BODY]))[None], (G['pelvis'][0] @ J['pelvis'] + G['pelvis'][1])[None]
def main(cmu):
    J = S.body()[3]; f = lambda n: f'{cmu}/{n[:3]}/{n[1:] if n[0] == "0" else n}.bvh'; f = lambda s, t: f'{cmu}/{s:03d}/{s:02d}_{t:02d}.bvh'; E = lambda p: lambda t: t ** p; L = []
    for n, s, t in (('Run0', 16, 35), ('Run1', 9, 2)): q, h, l = stride(J, f(s, t)); L.append((n, q, h, l))
    def back(q, h): h = h[::-1].copy(); h[:, :2] -= h[0, :2]; return q[::-1], h
    L.append(('Stand', *cut(J, f(77, 2), 120, 930), 0)); L.append(('Ready', *cut(J, f(77, 3), 230, 980), 0))
    q, h = cut(J, f(77, 17), 100, 600, rate=(1.55, lambda t: 1 - t ** 1.25)); q, h = about_z(q, h, -facing(q[:3])); h[:, :2] -= h[0, :2]; L.append(('Fall0', q, h, 0))       # knees give way, then down on the face
    q, h = cut(J, f(90, 18), 96, 262); L.append(('Fall1', q, h, 0))       # knocked flat on the back
    q, h = cut(J, f(90, 16), 330, 560); L.append(('Fall2', q, h, 0))      # lifted off the feet by a blast
    q, h = cut(J, f(77, 16), 60, 560, rate=(1.25, lambda t: 1 - t ** .9)); q, h = about_z(q, h, -facing(q[:3])); h[:, :2] -= h[0, :2]; L.append(('Fall3', q, h, 0))
    q, h = cut(J, f(77, 17), 110, 640, rate=(2.0, lambda t: t)); L.append(('Rise', q, h, 0))
    S.POSES['Hang'] = dict(hip=(0, 0, .95), lean=4, feet=(((.10, .10, .13), 26), ((-.02, -.10, .10), 32)), gun=((.2, -.05, -.4), 0, 60, 0))
    for n in ('Kneel', 'Tripod', 'Prone', 'Crouch', 'Hang'): L.append((n, *still(J, n), 0))
    out = os.path.join(HERE, '..', 'Unreal', 'Content', 'Data', 'moves.bin'); p = lambda v: v
    with open(out, 'wb') as F:
        F.write(struct.pack('<4sii', b'MOV1', N, len(L)))
        for b in BODY + ['tipL', 'tipR', 'toeL', 'toeR', 'rifle']: F.write(struct.pack('<3f', *p(J[b])))
        for n, q, h, l in L:
            F.write(struct.pack('<16siff', n.encode(), len(q), 30., l)); print('INFO', n, len(q), 'frames, lowest', round(float(low(J, q, h).min()), 3), 'to', round(float(low(J, q, h).max()), 3))
            for t in range(len(q)): F.write(struct.pack('<3f', *p(h[t]))); [F.write(struct.pack('<4f', x, y, z, w)) for x, y, z, w in q[t]]
    print('INFO saved', os.path.getsize(out) // 1024, 'KB'); return J, L
if __name__ == '__main__': main(sys.argv[2])
