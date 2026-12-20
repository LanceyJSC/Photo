"""Detailed pixel-art painter (the "v4" look): same 480x270 native pixels, but every surface is
shaded by hand-style rules instead of flat fills.

How a frame is made:
  * shapes are painted into a DCanvas as (ramp, value, normal) per pixel, not as colours;
    a value is where the material sits on its ramp in neutral light (brick 0.55, paper 0.8 ...);
  * each shape can carry a bevel (rounded edges from its own outline), so bricks, cobbles,
    coats and lamp posts get a lit side and a shadow side;
  * lights (gas lamps, windows, lanterns) and a cool ambient are summed per pixel; the result is
    snapped to the ramp with a narrow ordered dither at band edges, so shading reads as clean
    pixel clusters, never smooth gradients;
  * emitters (flames, lit glass) keep their own value; objects can get a dark inner outline and
    a rim light on the edge that faces the main light.

Every colour still comes from fixed, hue-shifted ramps (shadows lean violet, lights lean gold).
"""
from __future__ import annotations

import math

import numpy as np

W, H = 480, 270

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 + 1 / 32


def hx(s):
    s = s.lstrip("#")
    return [int(s[i:i + 2], 16) for i in (0, 2, 4)]


RAMPS = {
    "brick": "#1a1020 #2e1624 #461e2a #602832 #7c3436 #98443a #b45a44 #cc7652 #e09868 #f0bc88",
    "mortar": "#16141e #26222e #383242 #4c4554 #625a68 #7a7180 #948a94 #b0a6a8 #ccc2bc",
    "stone": "#1a1824 #2a2838 #3e3a4a #545062 #6e687a #8a8492 #a8a0aa #c6bec0 #e0d8d0 #f4eee2",
    "cobble": "#0a0c18 #12162a #1c2238 #282f48 #363e5a #46506e #5a6482 #727a94 #8e92a6 #b0aeb8",
    "iron": "#06060e #0e1020 #161a30 #20263e #2c344e #3c4660 #505c76 #6a7890 #8a98ac",
    "glow": "#4a1e10 #6e2e10 #96440e #be6214 #e0861e #f4aa30 #fcc850 #ffe080 #fff2b4 #fffce8",
    "navy": "#06070f #0c0f1e #121730 #1a2040 #222a50 #2c3762 #384676 #485888 #5e6e9c #7c8cb2",
    "skin": "#24121a #3e1e22 #5c2c2a #7c3e32 #9c5440 #b86c4e #d08a62 #e4a87c #f2c69c #fbe2c4",
    "wood": "#120a10 #22121a #341c20 #4a2826 #62362e #7c4636 #985a40 #b4724e",
    "paper": "#2a2026 #403430 #5a4a3e #766250 #927c62 #ae9878 #c8b490 #dccca8 #ece0c0 #f8f2dc",
    "sky": "#04050c #070916 #0b0e20 #10152c #161d3a #1e2748 #283358 #34406a",
    "fog": "#1a2036 #242c46 #303a56 #3e4a68 #4e5a7a #606c8c #76809e #9098b0",
    "curtain": "#1e0812 #34101c #4c1824 #66202c #822c34 #9e3c3c #ba5444 #d0704e",
    "brass": "#2a1a0c #4a2c10 #6e4416 #94601e #ba8028 #d8a238 #ecc458 #f8e488 #fff8c8",
    "hair": "#0c080a #1a1012 #2a1a18 #3c2620 #50342a #66443a",
    "leather": "#050508 #0c0c14 #16161f #22222e #30303e #424254 #5a5a6e",
    "ink": "#0a0810 #1a1420 #2c2430",
    "moon": "#3a4060 #5a6484 #8490b0 #b4bcd0 #dce0e8 #f4f4f0",
    "red": "#2a0a10 #48121a #6a1a22 #8e242a #b23432 #cc4a3a #e06a4a",
    "green": "#0c1410 #142018 #1e2e20 #2a3e2a #385036 #4a6444",
}
RN = list(RAMPS)
RID = {k: i for i, k in enumerate(RN)}
RLEN = np.array([len(RAMPS[k].split()) for k in RN])
_MAXL = RLEN.max()
LUT = np.zeros((len(RN), _MAXL, 3), np.uint8)
for _i, _k in enumerate(RN):
    _cs = [hx(c) for c in RAMPS[_k].split()]
    for _j in range(_MAXL):
        LUT[_i, _j] = _cs[min(_j, len(_cs) - 1)]


def rgb(ramp, level):
    return LUT[RID[ramp], level].copy()


# ---------------------------------------------------------------- masks and bevels
def poly(pts, ox=0, oy=0, w=W, h=H):
    """Filled polygon mask (even-odd, pixel centres)."""
    pts = [(x + ox, y + oy) for x, y in pts]
    ys = np.arange(h) + 0.5
    xs = np.arange(w) + 0.5
    m = np.zeros((h, w), bool)
    n = len(pts)
    y0 = max(0, int(min(p[1] for p in pts)) - 1)
    y1 = min(h, int(max(p[1] for p in pts)) + 2)
    for yi in range(y0, y1):
        y = ys[yi]
        cr = []
        for i in range(n):
            (xa, ya), (xb, yb) = pts[i], pts[(i + 1) % n]
            if (ya <= y < yb) or (yb <= y < ya):
                cr.append(xa + (y - ya) * (xb - xa) / (yb - ya))
        cr.sort()
        for a, b in zip(cr[0::2], cr[1::2]):
            m[yi] |= (xs >= a) & (xs < b)
    return m


def ellipse(cx, cy, rx, ry, w=W, h=H):
    yy, xx = np.mgrid[0:h, 0:w]
    return ((xx + 0.5 - cx) / max(rx, 0.5)) ** 2 + ((yy + 0.5 - cy) / max(ry, 0.5)) ** 2 <= 1.0


def rect(x0, y0, x1, y1, w=W, h=H):
    m = np.zeros((h, w), bool)
    m[max(0, int(y0)):max(0, int(y1)), max(0, int(x0)):max(0, int(x1))] = True
    return m


def erode_dist(mask, r):
    """City-block distance to the outside, capped at r (0 outside)."""
    d = np.zeros(mask.shape, np.float32)
    cur = mask.copy()
    for _ in range(r):
        d += cur
        nxt = cur.copy()
        nxt[1:] &= cur[:-1]
        nxt[:-1] &= cur[1:]
        nxt[:, 1:] &= cur[:, :-1]
        nxt[:, :-1] &= cur[:, 1:]
        cur = nxt
        if not cur.any():
            break
    return d


def bevel(mask, r=3, mode="round", strength=1.0):
    """Normal (nx, ny) for a shape from its outline: 'round' domes, 'cyl' rounds only across x,
    'cylv' only across y, 'edge' a hard 1..r px bevel with a flat face."""
    if mode == "cyl":
        d = erode_dist(mask, r)
        # horizontal-only distance
        d = np.zeros(mask.shape, np.float32)
        cur = mask.copy()
        for _ in range(r):
            d += cur
            nxt = cur.copy()
            nxt[:, 1:] &= cur[:, :-1]
            nxt[:, :-1] &= cur[:, 1:]
            cur = nxt
    elif mode == "cylv":
        d = np.zeros(mask.shape, np.float32)
        cur = mask.copy()
        for _ in range(r):
            d += cur
            nxt = cur.copy()
            nxt[1:] &= cur[:-1]
            nxt[:-1] &= cur[1:]
            cur = nxt
    else:
        d = erode_dist(mask, r)
    u = np.clip(d / r, 0, 1)
    if mode == "edge":
        hgt = np.clip(d, 0, r) / r
    else:
        hgt = np.sqrt(np.clip(1 - (1 - u) ** 2, 0, 1))
    gy, gx = np.gradient(hgt)
    k = strength * r * 0.9
    nx, ny = -gx * k, -gy * k
    nx[~mask] = 0
    ny[~mask] = 0
    return nx.astype(np.float32), ny.astype(np.float32)


def noise(h, w, scale, seed=0, sy=None):
    """Smooth value noise in 0..1 (bilinear over a random lattice); sy stretches it vertically."""
    sy = scale if sy is None else sy
    rng = np.random.default_rng(seed)
    gh, gw = int(h / sy) + 3, int(w / scale) + 3
    g = rng.random((gh, gw)).astype(np.float32)
    yy = np.arange(h) / sy
    xx = np.arange(w) / scale
    y0 = yy.astype(int)
    x0 = xx.astype(int)
    fy = (yy - y0)[:, None]
    fx = (xx - x0)[None, :]
    fy = fy * fy * (3 - 2 * fy)
    fx = fx * fx * (3 - 2 * fx)
    a = g[y0][:, x0]
    b = g[y0][:, x0 + 1]
    c = g[y0 + 1][:, x0]
    d = g[y0 + 1][:, x0 + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


# ---------------------------------------------------------------- the canvas
class Light:
    def __init__(self, x, y, z=30.0, r=200.0, i=1.0, cone=None, shadow=None):
        self.x, self.y, self.z, self.r, self.i = x, y, z, r, i
        self.cone = cone            # (dx, dy, half_angle_rad) or None
        self.shadow = shadow        # optional (h, w) float map 0..1 multiplier


class DCanvas:
    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.R = np.full((h, w), -1, np.int16)
        self.V = np.zeros((h, w), np.float32)
        self.NX = np.zeros((h, w), np.float32)
        self.NY = np.zeros((h, w), np.float32)
        self.E = np.zeros((h, w), bool)          # emits (ignores lighting)
        self.O = np.zeros((h, w), np.int16)      # object id (for outlines / rims)
        self.AO = np.zeros((h, w), np.float32)   # extra darkening 0..1 (contact shadows)
        self.th = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]

    def copy(self):
        c = DCanvas.__new__(DCanvas)
        c.w, c.h, c.th = self.w, self.h, self.th
        for k in ("R", "V", "NX", "NY", "E", "O", "AO"):
            setattr(c, k, getattr(self, k).copy())
        return c

    def put(self, mask, ramp, v, normal=None, emit=False, obj=0, keep_ao=False):
        if not mask.any():
            return
        self.R[mask] = RID[ramp]
        self.V[mask] = v[mask] if np.ndim(v) else v
        if normal is None:
            self.NX[mask] = 0
            self.NY[mask] = 0
        else:
            self.NX[mask] = normal[0][mask]
            self.NY[mask] = normal[1][mask]
        self.E[mask] = emit
        self.O[mask] = obj
        if not keep_ao:
            self.AO[mask] = 0

    def shape(self, mask, ramp, v, r=0, mode="round", emit=False, obj=0, strength=1.0):
        n = bevel(mask, r, mode, strength) if r > 0 else None
        self.put(mask, ramp, v, n, emit, obj)
        return mask

    def px(self, x, y, ramp, v, emit=False):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.R[y, x] = RID[ramp]
            self.V[y, x] = v
            self.NX[y, x] = 0
            self.NY[y, x] = 0
            self.E[y, x] = emit

    def line(self, x0, y0, x1, y1, ramp, v, emit=False):
        n = int(max(abs(x1 - x0), abs(y1 - y0), 1))
        for k in range(n + 1):
            self.px(round(x0 + (x1 - x0) * k / n), round(y0 + (y1 - y0) * k / n), ramp, v, emit)

    def adjust(self, mask, dv):
        """Shift stored values (texture, folds) without touching normals."""
        self.V[mask] = np.clip(self.V[mask] + (dv[mask] if np.ndim(dv) else dv), 0, 1)

    # ------------------------------------------------------------ lighting
    def light_field(self, lights, amb=0.3, amb_dir=(0.0, -0.6)):
        h, w = self.h, self.w
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        nx, ny = self.NX, self.NY
        nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0.05, 1))
        nn = np.sqrt(nx * nx + ny * ny + nz * nz)
        nx, ny, nz = nx / nn, ny / nn, nz / nn
        ax, ay = amb_dir
        az = math.sqrt(max(0.05, 1 - ax * ax - ay * ay))
        tot = amb * (0.55 + 0.45 * np.clip(nx * ax + ny * ay + nz * az, 0, 1))
        for L in lights:
            dx, dy = L.x - xx, L.y - yy
            dz = np.full_like(dx, L.z)
            d = np.sqrt(dx * dx + dy * dy + dz * dz)
            lam = np.clip((nx * dx + ny * dy + nz * dz) / d, 0, 1)
            fall = np.clip(1 - np.sqrt(dx * dx + dy * dy) / L.r, 0, 1) ** 1.6
            c = L.i * fall * (0.25 + 0.75 * lam)
            if L.cone is not None:
                cx, cy, ha = L.cone
                cl = math.hypot(cx, cy)
                cosang = (-dx * cx - dy * cy) / (np.sqrt(dx * dx + dy * dy) + 1e-3) / cl
                c = c * np.clip((cosang - math.cos(ha)) / (1 - math.cos(ha)) * 3, 0, 1)
            if L.shadow is not None:
                c = c * L.shadow
            tot = tot + c
        return tot

    def levels(self, lights, amb=0.3, gain=1.0, amb_dir=(0.0, -0.6)):
        """Continuous ramp position 0..1 per pixel (before snapping)."""
        lf = self.light_field(lights, amb, amb_dir)
        p = self.V * np.clip(lf * gain, 0, 1.6)
        p = p * (1 - self.AO)
        p = np.where(self.E, self.V, p)
        return p

    def snap(self, p, spread=0.26):
        """Ramp positions -> palette levels with a narrow ordered dither at band edges."""
        r = np.clip(self.R, 0, None)
        n = RLEN[r] - 1
        q = np.clip(p, 0, 1) * n
        base = np.floor(q)
        frac = q - base
        thr = 0.5 + (self.th - 0.5) * spread * 2
        lv = (base + (frac > thr)).astype(np.int32)
        return np.clip(lv, 0, n)

    def outline(self, lv, obj, k=-2, rim_to=None, rim_k=2, rim_obj_only=True):
        """Darken the outermost pixels of object `obj`; brighten the ones facing (rx, ry)."""
        m = self.O == obj
        inner = m.copy()
        inner[1:] &= m[:-1]
        inner[:-1] &= m[1:]
        inner[:, 1:] &= m[:, :-1]
        inner[:, :-1] &= m[:, 1:]
        edge = m & ~inner
        out = lv.copy()
        if rim_to is not None:
            rx, ry = rim_to
            yy, xx = np.mgrid[0:self.h, 0:self.w]
            # outward direction: towards the missing neighbour
            ox = (~np.roll(m, 1, 1)).astype(int) * -1 + (~np.roll(m, -1, 1)).astype(int)
            oy = (~np.roll(m, 1, 0)).astype(int) * -1 + (~np.roll(m, -1, 0)).astype(int)
            face = (ox * (rx - xx) + oy * (ry - yy)) > 0
            rim = edge & face
            out[rim] = out[rim] + rim_k
            edge = edge & ~face
        out[edge] = out[edge] + k
        r = np.clip(self.R, 0, None)
        return np.clip(out, 0, RLEN[r] - 1)

    def to_rgb(self, lv):
        r = np.clip(self.R, 0, None)
        out = LUT[r, lv]
        out[self.R < 0] = 0
        return out


def dither_over(D: DCanvas, density, ramp, v, emit=True, seed_off=(0, 0)):
    """Put a ramp/value over the canvas where density beats the Bayer threshold (fog, haze)."""
    ox, oy = seed_off
    th = np.roll(np.roll(D.th, oy % 4, 0), ox % 4, 1)
    m = density > th
    D.R[m] = RID[ramp]
    D.V[m] = v[m] if np.ndim(v) else v
    D.NX[m] = 0
    D.NY[m] = 0
    D.E[m] = emit
    D.O[m] = 0
    D.AO[m] = 0
    return m


# ---------------------------------------------------------------- tints that stay inside the palette
_ALL = LUT.reshape(-1, 3).astype(np.float32)
_VALID = np.zeros(len(RN) * _MAXL, bool)
for _i in range(len(RN)):
    _VALID[_i * _MAXL:_i * _MAXL + RLEN[_i]] = True
_tint_cache = {}


def tint_table(c, a):
    """For every palette colour, the nearest palette colour to (1-a)*colour + a*c."""
    key = (tuple(c), round(a, 3))
    if key in _tint_cache:
        return _tint_cache[key]
    mix = _ALL * (1 - a) + np.array(c, np.float32) * a
    cand = np.nonzero(_VALID)[0]
    d = ((mix[:, None, :] - _ALL[cand][None, :, :]) ** 2).sum(-1)
    out = cand[d.argmin(1)]
    _tint_cache[key] = out
    return out


def apply_tint(D: DCanvas, lv, mask, c, a):
    """Tint masked pixels toward colour c by amount a, snapping to the nearest palette colour."""
    flat = np.clip(D.R, 0, None).astype(np.int64) * _MAXL + lv
    tbl = tint_table(c, a)
    new = tbl[flat[mask]]
    R = D.R.copy()
    lv2 = lv.copy()
    R[mask] = new // _MAXL
    lv2[mask] = new % _MAXL
    D.R = R
    return lv2


def banded_mask(D: DCanvas, field, edges, shift=(0, 0)):
    """Masks for field > each edge, with a 2-px ordered dither where the field crosses the edge."""
    th = np.roll(np.roll(D.th, shift[1] % 4, 0), shift[0] % 4, 1)
    out = []
    for e in edges:
        out.append(field + (th - 0.5) * 0.08 > e)
    return out
