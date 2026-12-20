"""Helpers shared by the v3 pixel-art videos: in-frame pixel text, sprite timing, heave motion,
light pools, and the PxSet base class with exact word timing."""
from __future__ import annotations

import math

import numpy as np

from .. import pixelfont as pf
from .engine import Set
from .pxkit import C, Canvas, checker, shift

FPS = 30
SPF = 8          # sprite frames per second


# ====================================================================== shared helpers
def frame_of(t, n, fps=SPF, off=0):
    return (int(t * fps) + off) % n


def text_mask(s, k=1):
    s = s.upper()
    cols = []
    for i, ch in enumerate(s):
        rows = pf._rows(ch)
        g = np.array([[c == "#" for c in r] for r in rows], bool)
        cols.append(g)
        if i < len(s) - 1:
            cols.append(np.zeros((7, 1), bool))
    m = np.concatenate(cols, axis=1) if cols else np.zeros((7, 0), bool)
    if k > 1:
        m = m.repeat(k, 0).repeat(k, 1)
    return m


def blit_mask(F: Canvas, m, x, y, c):
    x, y = int(x), int(y)
    h, w = m.shape
    x0, y0, x1, y1 = max(0, x), max(0, y), min(F.w, x + w), min(F.h, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    sub = m[y0 - y:y1 - y, x0 - x:x1 - x]
    F.a[y0:y1, x0:x1][sub] = C[c]
    F.m[y0:y1, x0:x1][sub] = True


def ptext(F: Canvas, x, y, s, c="n4", sh="o", anchor="l", k=1, n=None, outline=False):
    """Pixel-font text painted into the frame (part of the art, so it pans with the camera)."""
    if n is not None:
        s = s[:max(0, n)]
    if not s:
        return
    m = text_mask(s, k)
    full = text_mask(s if n is None else s, k)
    w = full.shape[1]
    if anchor == "m":
        x -= w // 2
    elif anchor == "r":
        x -= w
    if outline:
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1), (-1, 1), (1, -1), (-1, -1)):
            blit_mask(F, m, x + dx, y + dy, sh)
    elif sh:
        blit_mask(F, m, x + 1, y + 1, sh)
    blit_mask(F, m, x, y, c)


def text_w(s, k=1):
    return text_mask(s, k).shape[1]


def typed_n(t, t0, rate=18):
    return int(max(0.0, t - t0) * rate)


class Heave:
    """Distance pulled by a hauling team: a slow strain, then a surge, every `period` seconds."""

    def __init__(self, secs, v=12.0, period=1.5, slow=3.0, factor=None):
        n = int(secs * FPS) + 3
        t = np.arange(n) / FPS
        vv = v * (0.25 + 1.5 * np.clip(np.sin(math.pi * ((t % period) / period - 0.3) / 0.7), 0, 1) ** 2)
        vv[t % period < 0.3 * period] = slow
        if factor is not None:
            vv = vv * factor(t)
        self.period = period
        self.t = t
        self.d = np.concatenate([[0.0], np.cumsum(vv[:-1] / FPS)])

    def __call__(self, t):
        return float(np.interp(t, self.t, self.d))

    def pulse(self, t):
        return 0.5 + 0.5 * math.cos(2 * math.pi * ((t % self.period) / self.period - 0.65))


def mask_rect(h, w, x0, y0, x1, y1):
    m = np.zeros((h, w), bool)
    x0, y0, x1, y1 = max(0, int(x0)), max(0, int(y0)), min(w, int(x1)), min(h, int(y1))
    if x1 > x0 and y1 > y0:
        m[y0:y1, x0:x1] = True
    return m


def outline_of(m):
    """Pixels just outside mask m (4-neighbour)."""
    o = np.zeros_like(m)
    o[1:] |= m[:-1]
    o[:-1] |= m[1:]
    o[:, 1:] |= m[:, :-1]
    o[:, :-1] |= m[:, 1:]
    return o & ~m


def light_pool(F: Canvas, cx, cy, r, steps=3, ring=26, sy=1.0):
    """Torch or lamp light: everything outside radius r gets darker in banded rings."""
    ys, xs = np.ogrid[0:F.h, 0:F.w]
    d = np.sqrt((xs - cx) ** 2 + ((ys - cy) * sy) ** 2)
    ck = checker(F.h, F.w)
    k = np.zeros((F.h, F.w), np.int32)
    for i in range(steps):
        edge = r + i * ring
        k -= ((d > edge + 3) | ((d > edge - 3) & ck)).astype(np.int32)
    shift(F.a, k != 0, k)



class PxSet(Set):
    def w(self, line, word, nth=0, lead=0.15):
        """Seconds into the scene when `word` (exact, case-insensitive) is spoken, minus a lead."""
        from ..captions import line_chunks
        if line >= len(self.scene.lines):
            return self.dur
        ln = self.scene.lines[line]
        words = [x for c in line_chunks(ln.text, ln.start - self.scene.start, ln.dur) for x in c.words]
        hits = [x for x in words if x.text.lower().strip(".,;:!?\"'()") == word.lower()]
        if len(hits) <= nth:
            raise KeyError(f"{word!r} not in line {line}: {ln.text}")
        return max(0.0, hits[nth].start - lead)


