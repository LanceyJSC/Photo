"""Channel art in the videos' pixel style: the YouTube banner (2560x1440) and profile picture (800x800).

    python tools/branding.py OUT_DIR

Reads the name and tagline from channel.yaml. The banner is drawn at 640x360 and scaled 4x with hard
pixels. YouTube crops it per device: TVs show all of it, desktops a 2560x423 strip through the middle,
phones the central 1546x423 (native: x 127-513, y 127-233). The name sits inside that central strip.
The picture is drawn at 100x100 and scaled 8x; YouTube shows it as a circle, often only 40 px across.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import yaml
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from explainer.art.pxkit import Canvas, banded, stars  # noqa: E402
from explainer.art.pxscene import outline_of, ptext, text_mask, text_w  # noqa: E402

BW, BH = 640, 360
SAFE_W = 386                                   # width of the strip every device shows (native px)
CONFETTI = ["s4", "s3", "y3", "f3", "b4", "v4", "z3", "p3", "a5"]


def night_bg(w, h, seed=4):
    ys = np.arange(h)[:, None] * np.ones((1, w))
    L = Canvas(w, h)
    L.a[:] = banded(np.clip(ys / h, 0, 1) * 0.9, ["q0", "q1", "q2", "s0", "s1"])
    L.m[:] = True
    stars(L, np.random.default_rng(seed), int(w * h / 1400), 0.0, y1=h)
    return L


def name_mask(name: str) -> np.ndarray:
    """The name as big as fits the strip: one line at size 5, else two balanced lines."""
    if text_w(name, 5) < SAFE_W:
        return text_mask(name, 5)
    words = name.split()
    best = min(range(1, len(words)), key=lambda i: max(text_w(" ".join(words[:i]), 1),
                                                        text_w(" ".join(words[i:]), 1)))
    lines = [" ".join(words[:best]), " ".join(words[best:])]
    k = 5 if max(text_w(l, 5) for l in lines) < SAFE_W else 4
    ms = [text_mask(l, k) for l in lines]
    w = max(m.shape[1] for m in ms)
    gap = k + 1
    out = np.zeros((ms[0].shape[0] * 2 + gap, w), bool)
    for i, m in enumerate(ms):
        x = (w - m.shape[1]) // 2
        out[i * (m.shape[0] + gap):i * (m.shape[0] + gap) + m.shape[0], x:x + m.shape[1]] = m
    return out


def banner(name: str, tagline: str) -> Image.Image:
    """The name assembling out of loose coloured pixels on a night sky. No subject, so it suits any video."""
    L = night_bg(BW, BH, seed=9)
    rng = np.random.default_rng(3)
    m = name_mask(name)
    th, tw = m.shape
    x0, y0 = (BW - tw) // 2, 176 - (th + 14) // 2      # name and tagline centred in the strip
    for _ in range(900):                       # pixels drifting out from the name, thinning towards it
        bx = rng.normal(BW / 2, 170)
        by = rng.normal(y0 + th / 2, 30)
        if not (0 <= bx < BW - 4 and 0 <= by < BH - 4):
            continue
        s = int(rng.choice([2, 3, 4, 5]))
        if rng.random() > 0.25 + abs(bx - BW / 2) / 320:
            continue
        L.rect(bx, by, bx + s, by + s, CONFETTI[int(rng.integers(0, len(CONFETTI)))])
    sh = np.zeros((BH, BW), bool)
    sh[y0 + 3:y0 + 3 + th, x0 + 3:x0 + 3 + tw] = m
    L.fill(sh, "s1")
    tm = np.zeros((BH, BW), bool)
    tm[y0:y0 + th, x0:x0 + tw] = m
    L.fill(outline_of(tm | sh) & ~(tm | sh), "o")
    ys = np.arange(BH)[:, None] * np.ones((1, BW))
    L.fill(tm, banded(np.clip((ys - y0) / th, 0, 1), ["n4", "n4", "y3", "f3"]))
    if tagline:
        ptext(L, BW // 2, y0 + th + 12, tagline, "n4", "o", "m", k=1, outline=True)
    return Image.fromarray(L.a).resize((BW * 4, BH * 4), Image.NEAREST)


def picture() -> Image.Image:
    """A chunky pixel globe with a few pixels lifting off it: the world, explained in pixels."""
    n = 100
    L = Canvas(n, n, fill="q1")
    cx, cy, r, t = 48, 52, 32, 4               # globe drawn in 4x4 blocks
    land = [(-0.55, -0.45, 0.42), (-0.15, -0.75, 0.25), (0.35, -0.2, 0.32), (-0.35, 0.45, 0.3),
            (0.45, 0.5, 0.22)]
    drawn = np.zeros((n, n), bool)
    for by in range(cy - r, cy + r, t):
        for bx in range(cx - r, cx + r, t):
            u, v = (bx + t / 2 - cx) / r, (by + t / 2 - cy) / r
            if u * u + v * v > 0.97:
                continue
            isl = any((u - lx) ** 2 + ((v - ly) * 1.2) ** 2 < rr * rr for lx, ly, rr in land)
            shade = (u + v) * 0.6             # lit from the upper left
            if isl:
                c = "v5" if shade < -0.35 else "v4" if shade < 0.25 else "v3"
            else:
                c = "b5" if shade < -0.35 else "b4" if shade < 0.25 else "b3"
            L.rect(bx, by, bx + t, by + t, c)
            drawn[by:by + t, bx:bx + t] = True
    for (u, v, w) in ((-0.2, -0.2, 3), (0.15, 0.25, 2), (-0.6, 0.15, 2)):     # clouds
        bx, by = int(cx + u * r) // t * t, int(cy + v * r) // t * t
        L.rect(bx, by, bx + w * t, by + t, "c6")
    L.fill(outline_of(drawn) & ~drawn, "o")
    for (x, y, s, c) in ((76, 20, 4, "b4"), (84, 12, 4, "v4"), (72, 10, 4, "y3"), (88, 26, 4, "s4")):
        L.rect(x, y, x + s, y + s, c)
    return Image.fromarray(L.a).resize((800, 800), Image.NEAREST)


def main(argv) -> int:
    out = Path(argv[1] if len(argv) > 1 else ".")
    out.mkdir(parents=True, exist_ok=True)
    ch = yaml.safe_load((Path(__file__).resolve().parents[1] / "channel.yaml").read_text())
    banner(ch["name"].upper(), (ch.get("tagline") or "").upper()).save(out / "channel-banner.png")
    picture().save(out / "channel-picture.png")
    print("wrote", out / "channel-banner.png", "and", out / "channel-picture.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
