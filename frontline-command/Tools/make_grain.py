"""Draws T_Grain_M.jpg, a pattern without seams that gives large surfaces their unevenness: python3 make_grain.py
red: billows, like the lumps of a cloud or of a meadow seen from far off; green: clumps; blue: broad soft patches. It breaks up fields in the distance (Land.usf) and the edges of smoke and fire (Smoke.usf)."""
import os, numpy as np; from PIL import Image
N = 1024; R = np.random.default_rng(11); a = (np.arange(N) + .5) / N; X, Y = np.meshgrid(a, a)
def soft(n, seed):   # smooth noise with n lumps across
    g = np.random.default_rng(seed).random((n, n)); x, y = X * n, Y * n; i, j = x.astype(int), y.astype(int); u, v = x - i, y - j; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v); q = lambda r, c: g[r % n, c % n]; return (q(j, i) * (1 - u) + q(j, i + 1) * u) * (1 - v) + (q(j + 1, i) * (1 - u) + q(j + 1, i + 1) * u) * v
def cells(n, seed):   # how far the nearest of n x n scattered points is
    p = np.random.default_rng(seed).random((n, n, 2)); wx, wy = X * n + .35 * (soft(n * 2, seed + 1) - .5), Y * n + .35 * (soft(n * 2, seed + 2) - .5); i, j = np.floor(wx).astype(int), np.floor(wy).astype(int); d = np.full((N, N), 9.)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1): q = p[(j + dy) % n, (i + dx) % n]; d = np.minimum(d, np.hypot(i + dx + q[..., 0] - wx, j + dy + q[..., 1] - wy))
    return np.clip(d, 0, 1)
even = lambda z: (np.argsort(np.argsort(z.ravel(), kind='stable'), kind='stable').reshape(z.shape) / z.size)   # every shade equally often
billow = sum(k * (1 - cells(n, 20 + n)) for n, k in ((6, 1.), (13, .6), (29, .36), (61, .22), (127, .13))); clump = sum(k * (1 - cells(n, 50 + n)) for n, k in ((24, 1.), (53, .7), (117, .5))); patch = sum(k * soft(n, 80 + n) for n, k in ((4, 1.), (9, .6), (19, .35), (41, .2)))
out = np.stack([even(q) for q in (billow, clump, patch)], -1); p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Unreal', 'Import', 'Textures', 'T_Grain_M.jpg'); Image.fromarray((out * 255 + .5).astype('u1')).save(p, quality=93, subsampling=0); print(p)
