"""Simulates fire and smoke in three dimensions and films it for the game: python3 make_pyro.py <kind> [grid width, 192] [out folder]
kinds: shell (a shell bursting in earth), fireball (a vehicle's fuel and ammunition going up), burn (a wreck on fire, endless), jet (ammunition burning out of a turret ring, endless),
muzzle (a tank gun, fired upwards; the game lays it along the barrel), puff (one rolling billow, for smoke columns, dust and trails).
Every kind gives two 8 x 8 sheets of 64 pictures, with the light kept apart so that Unreal can light the smoke from wherever the sun is:
T_Pyro_<kind>_A.jpg  red: light from the right, green: from the left, blue: from above
T_Pyro_<kind>_B.jpg  red: light from the camera's side, green: heat of the fire (square root), blue: how solid it is"""
import sys, os, time, numpy as np; from numba import njit, prange, set_num_threads; from scipy.fft import dct, idct, dst, idst; from scipy.ndimage import zoom, gaussian_filter; from PIL import Image
KIND = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 192; OUT = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Unreal', 'Import', 'Textures')
W = int(os.environ.get('THREADS', 4)); set_num_threads(W); rng = np.random.default_rng(int(os.environ.get('SEED', 5))); f4 = np.float32; s = N / 128.
TALL = dict(shell=1., fireball=1.25, burn=2., jet=2., muzzle=1.5, puff=1.)[KIND]; NZ = int(N * TALL) // 8 * 8; LOOP = KIND in ('burn', 'jet'); PRE = dict(burn=100, jet=70).get(KIND, 0); FRAMES = 64 + (24 if LOOP else 0)
@njit(parallel=True, fastmath=True)
def advect(f, u, v, w, dt):
    X, Y, Z = f.shape; o = np.empty_like(f)
    for i in prange(X):
        for j in range(Y):
            for k in range(Z):
                x = min(max(i - dt * u[i, j, k], 0.), X - 1.001); y = min(max(j - dt * v[i, j, k], 0.), Y - 1.001); z = min(max(k - dt * w[i, j, k], 0.), Z - 1.001); a = int(x); b = int(y); c = int(z); p = x - a; q = y - b; r = z - c
                o[i, j, k] = (((f[a, b, c] * (1 - p) + f[a + 1, b, c] * p) * (1 - q) + (f[a, b + 1, c] * (1 - p) + f[a + 1, b + 1, c] * p) * q) * (1 - r) + ((f[a, b, c + 1] * (1 - p) + f[a + 1, b, c + 1] * p) * (1 - q) + (f[a, b + 1, c + 1] * (1 - p) + f[a + 1, b + 1, c + 1] * p) * q) * r)
    return o
@njit(parallel=True, fastmath=True)
def sharpen(f, a, b, u, v, w, dt):
    """Second-order step kept between the values it came from, so edges stay crisp without ringing."""
    X, Y, Z = f.shape; g = np.empty_like(f)
    for i in prange(X):
        for j in range(Y):
            for k in range(Z):
                p = int(min(max(i - dt * u[i, j, k], 0.), X - 1.001)); q = int(min(max(j - dt * v[i, j, k], 0.), Y - 1.001)); r = int(min(max(k - dt * w[i, j, k], 0.), Z - 1.001)); lo = 1e9; hi = -1e9
                for d in range(8): e = f[p + (d & 1), q + (d >> 1 & 1), r + (d >> 2)]; lo = min(lo, e); hi = max(hi, e)
                g[i, j, k] = min(max(a[i, j, k] + .5 * (f[i, j, k] - b[i, j, k]), lo), hi)
    return g
def move(f, u, v, w, dt): a = advect(f, u, v, w, dt); return sharpen(f, a, advect(a, u, v, w, -dt), u, v, w, dt)
@njit(parallel=True, fastmath=True)
def curl_force(u, v, w, m, k, nx, ny, nz, amp, o1, o2, o3):
    """Swirls that the grid would otherwise lose, and fresh turbulence along the edges of the smoke."""
    X, Y, Z = u.shape; g = np.zeros_like(u); P = nx.shape[0]
    for i in prange(1, X - 1):
        for j in range(1, Y - 1):
            for l in range(1, Z - 1):
                a = w[i, j + 1, l] - w[i, j - 1, l] - v[i, j, l + 1] + v[i, j, l - 1]; b = u[i, j, l + 1] - u[i, j, l - 1] - w[i + 1, j, l] + w[i - 1, j, l]; c = v[i + 1, j, l] - v[i - 1, j, l] - u[i, j + 1, l] + u[i, j - 1, l]; g[i, j, l] = .5 * np.sqrt(a * a + b * b + c * c)
    du = np.zeros_like(u); dv = np.zeros_like(u); dw = np.zeros_like(u)
    for i in prange(2, X - 2):
        for j in range(2, Y - 2):
            for l in range(2, Z - 2):
                q = m[i, j, l]
                if q < .004: continue
                q = min(q * 2, 1.); a = .5 * (w[i, j + 1, l] - w[i, j - 1, l] - v[i, j, l + 1] + v[i, j, l - 1]); b = .5 * (u[i, j, l + 1] - u[i, j, l - 1] - w[i + 1, j, l] + w[i - 1, j, l]); c = .5 * (v[i + 1, j, l] - v[i - 1, j, l] - u[i, j + 1, l] + u[i, j - 1, l])
                x = g[i + 1, j, l] - g[i - 1, j, l]; y = g[i, j + 1, l] - g[i, j - 1, l]; z = g[i, j, l + 1] - g[i, j, l - 1]; e = 1 / (np.sqrt(x * x + y * y + z * z) + 1e-4); x *= e; y *= e; z *= e; t = amp * q; A = (i + o1) % P; B = (j + o2) % P; C = (l + o3) % P
                du[i, j, l] = k * q * (y * c - z * b) + t * nx[A, B, C]; dv[i, j, l] = k * q * (z * a - x * c) + t * ny[A, B, C]; dw[i, j, l] = k * q * (x * b - y * a) + t * nz[A, B, C]
    return du, dv, dw
# the box is open at the top and the sides, and closed by the ground
lx = (2 * np.cos(np.pi * (np.arange(N) + 1) / N) - 2).astype(f4); lz = (2 * np.cos(np.pi * (np.arange(NZ) + .5) / NZ) - 2).astype(f4); LAP = lx[:, None, None] + lx[None, :, None] + lz[None, None, :]
@njit(parallel=True, fastmath=True)
def div(u, v, w, src):
    X, Y, Z = u.shape; d = np.empty_like(u)
    for i in prange(X):
        for j in range(Y):
            for k in range(Z): d[i, j, k] = (u[i + 1, j, k] - u[i, j, k] if i + 1 < X else 0.) + (v[i, j + 1, k] - v[i, j, k] if j + 1 < Y else 0.) + (w[i, j, k + 1] - w[i, j, k] if k + 1 < Z else 0.) - src[i, j, k]
    return d
@njit(parallel=True, fastmath=True)
def push(u, v, w, p):
    X, Y, Z = u.shape
    for i in prange(X):
        for j in range(Y):
            for k in range(Z):
                u[i, j, k] = u[i, j, k] - (p[i, j, k] - (p[i - 1, j, k] if i else 0.)); v[i, j, k] = v[i, j, k] - (p[i, j, k] - (p[i, j - 1, k] if j else 0.)); w[i, j, k] = w[i, j, k] - (p[i, j, k] - p[i, j, k - 1]) if k else 0.
@njit(parallel=True, fastmath=True)
def centre(u, v, w):
    """Speeds are kept on the walls between cells; things are carried by the speed in the middle."""
    X, Y, Z = u.shape; a = np.empty_like(u); b = np.empty_like(u); c = np.empty_like(u)
    for i in prange(X):
        for j in range(Y):
            for k in range(Z): a[i, j, k] = .5 * (u[i, j, k] + (u[i + 1, j, k] if i + 1 < X else 0.)); b[i, j, k] = .5 * (v[i, j, k] + (v[i, j + 1, k] if j + 1 < Y else 0.)); c[i, j, k] = .5 * (w[i, j, k] + (w[i, j, k + 1] if k + 1 < Z else 0.))
    return a, b, c
@njit(fastmath=True)
def splat(D, w, u, v, P, r, amt, s):
    """Clods and fragments in flight, each dragging air and dust behind it."""
    X, Y, Z = D.shape
    for q in range(P.shape[0]):
        if P[q, 2] < 2: continue
        R = max(1.3, r[q] * s); n = int(R * 2) + 1; a, b, c = int(P[q, 0]), int(P[q, 1]), int(P[q, 2])
        for i in range(max(1, a - n), min(X - 1, a + n + 1)):
            for j in range(max(1, b - n), min(Y - 1, b + n + 1)):
                for k in range(max(1, c - n), min(Z - 1, c + n + 1)):
                    g = np.exp(-((i - P[q, 0]) ** 2 + (j - P[q, 1]) ** 2 + (k - P[q, 2]) ** 2) / (R * R)); D[i, j, k] = max(D[i, j, k], amt[q] * g); h = .5 * g; u[i, j, k] += h * (P[q, 3] - u[i, j, k]); v[i, j, k] += h * (P[q, 4] - v[i, j, k]); w[i, j, k] += h * (P[q, 5] - w[i, j, k])
def project(u, v, w, src):
    h = dst(dst(dct(div(u, v, w, src), type=4, axis=2, workers=W), type=2, axis=1, workers=W), type=2, axis=0, workers=W) / LAP; push(u, v, w, idct(idst(idst(h, type=2, axis=0, workers=W), type=2, axis=1, workers=W), type=4, axis=2, workers=W).astype(f4))
@njit(parallel=True, fastmath=True)
def back(f, new, old, ax, keep):
    """Puts the carried speeds back on the walls, with most of the finest swirls that averaging would lose."""
    X, Y, Z = f.shape; o = np.empty_like(f)
    for i in prange(X):
        for j in range(Y):
            for k in range(Z):
                if ax == 0: q = i > 0; n_ = new[i - q, j, k]; e = old[i - q, j, k]
                elif ax == 1: q = j > 0; n_ = new[i, j - q, k]; e = old[i, j - q, k]
                else: q = k > 0; n_ = new[i, j, k - q]; e = old[i, j, k - q]
                o[i, j, k] = .5 * (new[i, j, k] + n_) + keep * (f[i, j, k] - .5 * (old[i, j, k] + e))
    return o
def fbm(scales, amp, shape=(N, N, NZ)): return sum(a * zoom(rng.standard_normal([max(2, int(round(n * q / N))) for q in shape]).astype(f4), [q / max(2, int(round(n * q / N))) for q in shape], order=1, grid_mode=True, mode='grid-wrap')[:shape[0], :shape[1], :shape[2]] for n, a in zip(scales, amp)).astype(f4)
P_ = 64
def turb():   # tiling noise without divergence: blobs of two sizes
    def one(n): z = rng.standard_normal((n,) * 3).astype(f4); return zoom(z, P_ / n, order=1, grid_mode=True, mode='grid-wrap')
    a = [one(8) * 1.8 + one(16) * 1.3 + one(32) * 1.1 for _ in range(3)]; g = lambda q, x: np.roll(q, -1, x) - np.roll(q, 1, x); c = [g(a[2], 1) - g(a[1], 2), g(a[0], 2) - g(a[2], 0), g(a[1], 0) - g(a[0], 1)]; m = np.sqrt(sum(q * q for q in c)).mean(); return [np.ascontiguousarray(q / m).astype(f4) for q in c]
TB = turb(); I, J, K = np.meshgrid(np.arange(N, dtype=f4), np.arange(N, dtype=f4), np.arange(NZ, dtype=f4), indexing='ij', sparse=True); c0 = N / 2; g0 = 6 * s; X, Y, Z = (I - c0) / s, (J - c0) / s, (K - g0) / s   # units: the box is 128 wide
u, v, w, T, S, D, F = (np.zeros((N, N, NZ), f4) for _ in range(7)); n1, n2 = fbm((7, 15, 31, 63), (.6, .45, .3, .2)), fbm((12, 25, 50), (.5, .4, .3)); ball = lambda x, y, z, r, soft=2.: np.clip((r - np.sqrt((X - x) ** 2 + (Y - y) ** 2 + (Z - z) ** 2)) / soft, 0, 1)
floor = np.clip((K - g0 + 1.5 * s) / (2.5 * s), 0, 1).astype(f4); sponge = (np.clip((NZ - 1 - K) / (14 * s), 0, 1) * np.clip((N / 2 - 1 - np.abs(I - c0)) / (6 * s), 0, 1) * np.clip((N / 2 - 1 - np.abs(J - c0)) / (6 * s), 0, 1)).astype(f4)
C = dict(buoy=.30, weigh=.010, cool=(.012, .05), soot=1.0, burn=.09, blow=.55, conf=.30, stir=.55, fade=.004, kS=.115, kD=.10, drag=.030, dust=.0)
C.update(dict(shell=dict(buoy=.24, weigh=.018, dust=.050, stir=.75, soot=.7, burn=.30, blow=1.0, drag=.040, fade=.009), fireball=dict(buoy=.26, stir=1.15, conf=.55, burn=.075, blow=.62, cool=(.010, .045), soot=1.15), burn=dict(buoy=.42, stir=.34, cool=(.020, .060), soot=.85, burn=.16, blow=.25, drag=.02), jet=dict(buoy=.22, stir=.42, cool=(.012, .03), soot=.35, burn=.20, blow=.35, drag=.012), muzzle=dict(buoy=.10, stir=.80, conf=.32, burn=.30, blow=2.4, soot=.8, cool=(.035, .11), drag=.05, fade=.012, kS=.075), puff=dict(buoy=.10, stir=.40, drag=.035, fade=.010, kS=.10))[KIND])
def rays(count, up, lo, hi, tight):
    d = rng.standard_normal((count, 3)); d[:, 2] = np.abs(d[:, 2]) * up + .12; d /= np.linalg.norm(d, axis=1, keepdims=True); r = np.sqrt(X * X + Y * Y + Z * Z) + 1e-3; g = np.zeros((N, N, NZ), f4)
    for q in d: g += (rng.uniform(lo, hi) * np.exp(((X * q[0] + Y * q[1] + Z * q[2]) / r - 1) * rng.uniform(*tight))).astype(f4)
    return g, r
if KIND in ('shell', 'fireball'):
    G, r = rays(*((46, 2.2, .3, 1.1, (30, 120)) if KIND == 'shell' else (110, 1.5, .15, 1.0, (40, 220)))); R0 = 9 if KIND == 'shell' else 17; core = np.clip((R0 + 5 * n1 - r) / 2.5, 0, 1) * floor; F += (core * (.55 if KIND == 'shell' else 1.7) * (1 + .5 * n2).clip(.2)).astype(f4); T += (core * 1.5).astype(f4); near = np.exp(-(r / (R0 * 1.7)) ** 2); sp = (7.5 if KIND == 'shell' else 4.0) * s * near * (.25 + G); u += (sp * X / r).astype(f4); v += (sp * Y / r).astype(f4); w += (sp * np.maximum(Z, 0) / r * 1.15 + 1.2 * s * near).astype(f4)
    if KIND == 'shell': b = np.sqrt(X * X + Y * Y); D += (np.clip((15 + 6 * n2 - b) / 3, 0, 1) * np.clip((6 - np.abs(Z - 3)) / 2, 0, 1) * (1.5 + n1).clip(.1)).astype(f4); D += (np.clip((34 + 14 * n2 - b) / 10, 0, 1) * np.clip((3 - np.abs(Z - 1)) / 2, 0, 1) * .5).astype(f4)
if KIND == 'muzzle':   # burning powder gas just out of the barrel: a ragged egg of flame bursting outwards while it is thrown forward
    zc = 20; d = rng.standard_normal((90, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); r = np.sqrt(X * X + Y * Y + (Z - zc) ** 2) + 1e-3; G = np.zeros((N, N, NZ), f4)
    for q in d: G += (rng.uniform(.15, 1.) * np.exp(((X * q[0] + Y * q[1] + (Z - zc) * q[2]) / r - 1) * rng.uniform(40, 200))).astype(f4)
    e = np.sqrt((X * X + Y * Y) / 150 + (Z - zc) ** 2 / 340); core = np.clip((1 + .30 * n1 - e) / .15, 0, 1) * floor; F += (core * .8 * (1 + .6 * n2).clip(.2)).astype(f4); T += (core * 1.6).astype(f4); S += (core * .15).astype(f4)
    sp = 7.5 * s * np.exp(-(e / 1.5) ** 2) * (.35 + G) * floor; u += (sp * X / r).astype(f4); v += (sp * Y / r).astype(f4); w += (sp * ((Z - zc) / r * 1.1 + .55)).astype(f4)
if KIND == 'puff': r = np.sqrt(X * X + Y * Y + (Z - 36) ** 2); core = np.clip((22 + 7 * n1 - r) / 5, 0, 1); S += (core * 1.6 * (1 + .6 * n2).clip(.1)).astype(f4); T += (core * .55).astype(f4); q = 1.1 * s * np.exp(-(r / 24) ** 2); u += (q * X / (r + 1)).astype(f4); v += (q * Y / (r + 1)).astype(f4); w += (q * .9).astype(f4)
M = dict(shell=54, fireball=16).get(KIND, 0); CL = np.zeros((M, 6)); d = rng.standard_normal((M, 3)); d[:, 2] = np.abs(d[:, 2]) * (1.7 if KIND == 'shell' else 1.1) + .35; d /= np.linalg.norm(d, axis=1, keepdims=True); CL[:, :3] = np.array((c0, c0, g0 + 5 * s)) + d * 7 * s; CL[:, 3:] = d * (rng.uniform(1.6, 5.6, M) if KIND == 'shell' else rng.uniform(1.5, 4.2, M))[:, None] * s; CR = rng.uniform(.9, 2.6, M); CA = rng.uniform(.5, 1.5, M)
def fling(n, h):
    if not M or n > 34: return
    CL[:, :3] += CL[:, 3:] * h; CL[:, 5] -= .085 * s * h; CL[:, 3:] *= 1 - .012 * h; a = CA * max(0., 1 - n / 34); splat(D if KIND == 'shell' else S, w, u, v, CL, CR, a, s)
    if KIND == 'fireball': splat(T, w, u, v, CL, CR * .7, a * 1.6 * max(0., 1 - n / 20), s)
def feed(n, h):
    """What keeps burning."""
    global u, v, w, T, S, D, F
    if KIND == 'burn':   # several seats of fire along a hull, each flickering in its own time
        for a, (x, y, rr) in enumerate(((-13, 2, 7), (-2, -4, 9), (10, 3, 8), (2, 6, 6))): k = max(0., .75 + .6 * np.sin(n * .33 + a * 2.1) * np.sin(n * .17 + a)); m = (ball(x + 2.5 * np.sin(n * .21 + a), y, 1.5, rr, 3.) * floor * (1 + .8 * np.roll(n2, int(n * 2 + a * 17) % N, 0)).clip(0)).astype(f4); F[:] = np.maximum(F, m * k * .85); T[:] = np.maximum(T, m * k * .9); w += h * m * .5 * s; S += h * .03 * m
    if KIND == 'jet': m = (np.clip((6.5 - np.sqrt(X * X + Y * Y)) / 2, 0, 1) * np.clip((5 - np.abs(Z - 3)) / 2, 0, 1)).astype(f4); k = 1 + .22 * np.sin(n * .9) + .16 * np.sin(n * 2.3 + 1); F[:] = np.maximum(F, m * 1.6 * k); T[:] = np.maximum(T, m * 1.7); w[:] = w * (1 - m) + m * 6.2 * s * k; u += h * m * .4 * s * np.sin(n * .7); v += h * m * .4 * s * np.cos(n * .5)
def film():
    """Seen along y. The view is flat, so light from each side is a plain running sum along that side."""
    ds = 1 / s; den = (C['kS'] * np.maximum(S - .015, 0) + C['kD'] * np.maximum(D - .012, 0)) * floor * ds * 9; heat = np.clip(T - .22, 0, 2.4) * floor; al = 1 - np.exp(-den); cum = np.cumsum(den, 1); tr = np.exp(-(cum - den)); wt = tr * al; A = wt.sum(1)
    def lit(tau): return ((.62 * np.exp(-tau) + .28 * np.exp(-.32 * tau) + .10 * np.exp(-.08 * tau)) * wt).sum(1) / np.maximum(A, 1e-4)   # light that has bounced about inside the smoke reaches deeper
    o = [lit(np.cumsum(den[::-1], 0)[::-1] - den * .5), lit(np.cumsum(den, 0) - den * .5), lit(np.cumsum(den[:, :, ::-1], 2)[:, :, ::-1] - den * .5), lit(cum - den * .5)]; e = heat ** 2.2 * .16 * ds; fire = (e * tr * np.exp(-(np.cumsum(e, 1) - e) * .4)).sum(1); return [q.astype(f4) for q in o] + [fire.astype(f4), A.astype(f4), (1 - np.exp(-fire * 1.4)).astype(f4)]
film_, t0 = [], time.time()
for n in range(-PRE, FRAMES):
    if n >= 0: film_.append(film())
    early = KIND in ('shell', 'fireball', 'muzzle') and n < 6; sub = 3 if early else 2 if KIND in ('jet',) or n < 20 else 1; h = (1. if KIND != 'puff' else 1.) / sub; h *= {'burn': 1.35, 'jet': 1.1}.get(KIND, 1.)
    if KIND in ('fireball', 'shell', 'puff') and n > 10: h *= 1 + min(1., (n - 10) / 30)   # the camera's clock speeds up as the cloud slows down
    for q in range(sub):
        feed(n + q / sub, h); fling(n, h); burn = np.minimum(F, h * C['burn'] * (T > .25) * (F > 0)); F -= burn; T += burn * 1.5; S += burn * C['soot']; m = np.clip(S + D + T, 0, 1.5); o = rng.integers(0, P_, 3)
        k = C['stir'] * h * s * (1. if n > 4 else 1.6) * np.exp(-max(n, 0) * (.018 if not LOOP else 0)); du, dv, dw = curl_force(u, v, w, m, C['conf'] * h, *TB, k * .55, *(int(a) for a in o)); u += du; v += dv; w += dw + h * s * (C['buoy'] * T - C['weigh'] * S - C['dust'] * np.minimum(D, 1.6)); damp = 1 - C['drag'] * h; u *= damp; v *= damp; w *= damp; w[:, :, :int(g0 - 2 * s)] = 0
        project(u, v, w, burn * C['blow'] * s); a = centre(u, v, w); u, v, w = (back(f_, move(z, *a, h), z, x_, .62) for x_, (f_, z) in enumerate(zip((u, v, w), a))); T, S, D, F = (move(z, *a, h) for z in (T, S, D, F)); T = np.maximum(T - h * (C['cool'][0] * T + C['cool'][1] * T ** 3 * .5 + .006), 0); S *= (1 - C['fade'] * h * (1 if n > 14 else .3)) * (.4 + .6 * sponge) ** h; D *= 1 - .012 * h; T *= sponge ** h
    if n % 10 == 0: print('INFO', KIND, n, round(time.time() - t0), 's  T', round(float(T.max()), 2), 'S', round(float(S.max()), 2), 'v', round(float(np.abs(w).max()), 1), flush=True)
if LOOP:   # the last 24 pictures melt into the first, so it can run for ever
    for i in range(24): k = (i + 1) / 25; film_[i] = [a * k + b * (1 - k) for a, b in zip(film_[i], film_[64 + i])]
    film_ = film_[:64]
cell = int(os.environ.get('CELL', 512)); H, V = N, NZ; pad = int(N * .02); sheets = np.zeros((2, cell * 8, cell * 8, 3), f4); top = max(np.percentile(q[4], 99.8) for q in film_); print('INFO hottest', round(float(top), 2))
ex = np.clip(np.minimum(np.arange(cell), np.arange(cell)[::-1]) / (cell * .06), 0, 1); ey = np.clip(np.minimum(np.arange(cell)[::-1] / (cell * .10), np.arange(cell) / (cell * .012)), 0, 1); mask = (ex[:, None] * ey[None, :]).astype(f4)
if LOOP:   # an endless column thins out towards the top, where the game's own drifting smoke takes over from it
    t = np.arange(cell) / cell; x = np.abs(np.arange(cell) / cell - .5) * 2; ease = lambda q: np.clip(q, 0, 1) ** 2 * (3 - 2 * np.clip(q, 0, 1)); mask *= (ease((1 - t[None, :]) / .42) * ease((1.02 - x[:, None] * (.55 + .55 * t[None, :])) / .30)).astype(f4)
for n, q in enumerate(film_):
    R, L, U, Fr, fire, A, fa = q; near = np.maximum(gaussian_filter(A, 5 * s), 1e-4); fill = lambda z: np.where(A > .02, z, gaussian_filter(z * A, 5 * s) / near)   # colour bleeds past the edge, or shrunken pictures get dark rims
    big = lambda z: np.clip(zoom(z, (cell / H, cell / V), order=3, mode='nearest')[:cell, :cell], 0, 1); a = big(np.maximum(A, fa * .9)) * mask * (1 if LOOP else np.clip((63 - n) / 22, 0, 1) ** .9); y, x = n // 8 * cell, n % 8 * cell
    for sh, ch in ((0, (big(fill(R)), big(fill(L)), big(fill(U)))), (1, (big(fill(Fr)), np.clip(big(np.sqrt(np.clip(gaussian_filter(fire, .6) / top, 0, 1))) - .035, 0, 1) / .965 * mask, a))): sheets[sh, y:y + cell, x:x + cell] = np.stack(ch, -1).transpose(1, 0, 2)[::-1]
os.makedirs(OUT, exist_ok=True)
for i, nm in enumerate('AB'): p = os.path.join(OUT, f'T_Pyro_{KIND}_{nm}.jpg'); Image.fromarray((np.clip(sheets[i], 0, 1) * 255 + .5).astype(np.uint8)).save(p, quality=90, subsampling=0); print('INFO', p, os.path.getsize(p) >> 10, 'KB', round(time.time() - t0), 's')
