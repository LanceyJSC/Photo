"""Simulates a shell burst in three dimensions and films it for the game: python3 make_blast.py [grid size, 176] [seed]
Hot gas bursts out of the ground in uneven jets, throws dirt, rises, rolls up and cools to smoke. 8 x 8 pictures go to Unreal/Import/Textures/T_Blast.png.
The colours are stored so that Unreal's M_Blast (colour to the power 1.6, times HEAT) shows true brightness."""
import sys, os, time, numpy as np; from numba import njit, prange, set_num_threads; from scipy.fft import dctn, idctn; from scipy.ndimage import zoom, gaussian_filter; from PIL import Image
set_num_threads(int(os.environ.get('THREADS', 4))); N = int(sys.argv[1]) if len(sys.argv) > 1 else 176; rng = np.random.default_rng(int(sys.argv[2]) if len(sys.argv) > 2 else 3); HEAT = np.array((3.2, 2.5, 1.85)); FRAMES, SUB = 54, 2; NX, NY, NZ = N, N, N; s = N / 128.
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
def limit(f, g, u, v, w, dt):   # keeps the sharpened result between the values it came from
    X, Y, Z = f.shape
    for i in prange(X):
        for j in range(Y):
            for k in range(Z):
                a = int(min(max(i - dt * u[i, j, k], 0.), X - 1.001)); b = int(min(max(j - dt * v[i, j, k], 0.), Y - 1.001)); c = int(min(max(k - dt * w[i, j, k], 0.), Z - 1.001)); lo = 1e9; hi = -1e9
                for d in range(8): e = f[a + (d & 1), b + (d >> 1 & 1), c + (d >> 2)]; lo = min(lo, e); hi = max(hi, e)
                g[i, j, k] = min(max(g[i, j, k], lo), hi)
def sharp(f, u, v, w, dt): a = advect(f, u, v, w, dt); b = advect(a, u, v, w, -dt); g = a + .5 * (f - b); limit(f, g, u, v, w, dt); return g
kx = np.pi * np.arange(N) / N; lam = (2 * np.cos(kx) - 2).astype(np.float32); L = lam[:, None, None] + lam[None, :, None] + lam[None, None, :]; L[0, 0, 0] = 1
def grad(p, a): g = np.zeros_like(p); S = [slice(None)] * 3; A, B = list(S), list(S); A[a] = slice(2, None); B[a] = slice(None, -2); C = list(S); C[a] = slice(1, -1); g[tuple(C)] = .5 * (p[tuple(A)] - p[tuple(B)]); return g
def project(u, v, w, src):
    d = grad(u, 0) + grad(v, 1) + grad(w, 2) - src; h = dctn(d, type=2, workers=int(os.environ.get('THREADS', 4))) / L; h[0, 0, 0] = 0; p = idctn(h, type=2, workers=int(os.environ.get('THREADS', 4))).astype(np.float32); return u - grad(p, 0), v - grad(p, 1), w - grad(p, 2)
def fbm(scales, amp): return sum(a * zoom(rng.standard_normal((n, n, n)).astype(np.float32), N / n, order=1, grid_mode=True, mode='grid-wrap') for n, a in zip(scales, amp))
I, J, K = np.meshgrid(*[np.arange(N, dtype=np.float32)] * 3, indexing='ij'); cx = N / 2; g0 = 7 * s; dx, dy, dz = I - cx, J - cx, K - g0; r = np.sqrt(dx * dx + dy * dy + dz * dz) + 1e-3; n1 = fbm((8, 16, 32), (.55, .35, .22)); n2 = fbm((10, 24, 48), (.5, .4, .3))
core = np.clip((9.5 * s + 4.5 * s * n1 - r) / (2 * s), 0, 1) * np.clip((K - g0 + 2 * s) / (2 * s), 0, 1); T = (core * (1.25 + .3 * n2)).astype(np.float32); smoke = (core * 1.0).astype(np.float32); base = np.sqrt(dx * dx + dy * dy); dirt = (np.clip((13 * s + 4 * s * n2 - base) / (3 * s), 0, 1) * np.clip((4.5 * s - np.abs(K - g0 - 2 * s)) / (2 * s), 0, 1) * (1 + .6 * n1)).clip(0).astype(np.float32)
# uneven jets: fast in some directions, slow in others, leaning upwards
D = rng.standard_normal((60, 3)); D[:, 2] = np.abs(D[:, 2]) * 1.1 + .15; D /= np.linalg.norm(D, axis=1, keepdims=True); G = np.zeros_like(r)
for d in D: G += rng.uniform(.25, .8) * np.exp(((dx * d[0] + dy * d[1] + dz * d[2]) / r - 1) * rng.uniform(20, 70))
rough = [fbm((24, 48), (.6, .5)) for _ in range(3)]; push = np.clip(.75 + 1.5 * n2 + .9 * n1, .05, 2.6).astype(np.float32); soil = np.clip((K - g0 + 1.5 * s) / (2.5 * s), 0, 1).astype(np.float32)
near = np.exp(-(r / (15 * s)) ** 2); sp = 5.6 * s * near * (.32 + G); u, v, w = (sp * dx / r).astype(np.float32), (sp * dy / r).astype(np.float32), (sp * np.maximum(dz, -.1 * r) / r + 1.4 * s * near).astype(np.float32); grain = fbm((N // 6, N // 3, N // 2, N), (.6, .75, .75, .5)).astype(np.float32); out = []; t0 = time.time()
def film(T, smoke, dirt, grain):
    """Seen along y, front to back, lit by a sun high on the left behind the camera and by the fire itself."""
    g = np.clip(.5 + .42 * grain, 0, 1); q = 1 / s; smoke = np.clip(smoke * 1.55 - .75 * g, 0, None) * (.55 + .75 * (1 - g)); T = np.clip(T * (1.5 - 1.05 * g) - .10 * g, 0, None); a = np.clip(smoke, 0, 4) * soil * .34 * q; b = np.clip(dirt, 0, 4) * soil * .30 * q; T = T * soil; rho = a + b; up = np.cumsum(rho[:, :, ::-1], 2)[:, :, ::-1]; fr = np.cumsum(rho, 1); left = np.cumsum(rho, 0); lit = .55 * np.exp(-.50 * (up * .55 + fr * .30 + left * .25)) + .20 * np.exp(-.22 * up) + .05; heat = np.clip(T, 0, 1.6); f = np.clip((heat - .20) / .95, 0, 1.3); e = np.stack([3.3 * f ** 1.1, 1.35 * f ** 1.75, .42 * f ** 3.2], -1); glow = gaussian_filter(f, 5 * s)[..., None] * np.array((1.0, .38, .10), np.float32) * .55
    col = ((a[..., None] * np.array((.30, .285, .27), np.float32) + b[..., None] * np.array((.40, .30, .205), np.float32)) * (lit[..., None] * np.array((1.15, 1.05, .95), np.float32) + glow)) / np.maximum(rho, 1e-6)[..., None]; ext = rho + f * .10 * q; al = 1 - np.exp(-ext); tr = np.exp(-(np.cumsum(ext, 1) - ext)); mix = np.clip(f * 2.2, 0, 1)[..., None]; c = col * (1 - mix) + e * mix; W = (tr * al)[..., None]; C = (c * W).sum(1); A = W.sum(1); m_ = int(N * .115); return C[m_:N - m_, :N - 2 * m_], A[m_:N - m_, :N - 2 * m_]   # the middle of the box, with the ground near the bottom
dt = 1.
for n in range(FRAMES):
    C, A = film(T, smoke, dirt, grain); out.append((C, A)); m = SUB if n > 5 else 3
    for _ in range(m):
        h = dt / SUB if n > 5 else dt / 3; a = u, v, w; u, v, w = (sharp(q, *a, h) for q in a); T, smoke, dirt, grain = (sharp(q, *a, h) for q in (T, smoke, dirt, grain)); T = np.maximum(T - h * (.010 + .040 * T * T + .020 * T), 0); smoke = np.maximum(smoke * (1 - .010 * h) + h * .035 * np.clip(T * 1.6, 0, 1), 0) * (1 - (.018 * h if n > 24 else 0)); dirt = dirt * (1 - .022 * h)
        w += h * s * (.42 * T + .026 * smoke - .052 * np.minimum(dirt, 1.5)); wx, wy, wz = grad(w, 1) - grad(v, 2), grad(u, 2) - grad(w, 0), grad(v, 0) - grad(u, 1); m_ = np.sqrt(wx * wx + wy * wy + wz * wz); gx, gy, gz = grad(m_, 0), grad(m_, 1), grad(m_, 2); l = np.sqrt(gx * gx + gy * gy + gz * gz) + 1e-4; gx /= l; gy /= l; gz /= l; k = .34 * h * np.clip(smoke + dirt + T, 0, 1); u += k * (gy * wz - gz * wy); v += k * (gz * wx - gx * wz); w += k * (gx * wy - gy * wx)
        stir = h * s * 2.6 * np.exp(-n * .13) * np.clip(T * 1.5, 0, 1); roll = (n * 3 + _) * 5 % N; u += stir * np.roll(rough[0], roll, 2); v += stir * np.roll(rough[1], roll, 0); w += stir * np.roll(rough[2], roll, 1); u, v, w = (gaussian_filter(q, .30 if n < 12 else .40) for q in (u, v, w))
        damp = 1 - .045 * h; u *= damp; v *= damp; w *= damp; w[:, :, :int(g0) - int(3 * s)] = 0; u, v, w = project(u, v, w, (1.75 * np.exp(-n * .40) * np.clip(T, 0, 1) * push).astype(np.float32))
    if n > 12: smoke, dirt = gaussian_filter(smoke, .36), gaussian_filter(dirt, .5)   # drifting smoke softens
    if n % 9 == 0: print('INFO', n, round(time.time() - t0), 's', float(T.max()), float(np.abs(w).max()), flush=True)
cell = 512 if N >= 150 else 256; sheet = np.zeros((cell * 8, cell * 8, 4), np.uint8)
edge = np.clip(np.minimum.reduce([np.arange(cell), np.arange(cell)[::-1]]) / (cell * .05), 0, 1); mask = edge[:, None] * edge[None, :]
for n, (C, A) in enumerate(out):
    fade = np.clip((FRAMES - 1 - n) / 16, 0, 1) ** .8; col = C / np.maximum(A, 1e-4); z = cell / C.shape[0]; big = lambda q: np.clip(zoom(q, z, order=3), 0, None)[:cell, :cell]; a = np.clip(big(A[..., 0]), 0, 1); L_ = np.stack([big(col[..., i]) for i in range(3)], -1); c = np.clip(L_ / HEAT, 0, 1) ** (1 / 1.6); c = np.where(c < .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055); im = np.dstack([c, (a * fade)]).transpose(1, 0, 2)[::-1]; im[..., 3] *= mask; y, x = n // 8 * cell, n % 8 * cell; sheet[y:y + cell, x:x + cell] = (np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)
o = os.environ.get('OUT') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Unreal', 'Import', 'Textures', 'T_Blast.png'); Image.fromarray(sheet).save(o, optimize=True); print('INFO', o, os.path.getsize(o) >> 10, 'KB', round(time.time() - t0), 's')
