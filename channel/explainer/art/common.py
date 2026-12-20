"""Generic sets usable by any video: the end card."""
from __future__ import annotations

import math

import numpy as np

from .. import pixelfont as pf
from .core import ANIM, H, W, Layer, darken, ease_back, rect
from .engine import Set, Shot, register, rgba, text
from .kit import far_pyramid, moon, sky, star_field, stars


@register("end")
class EndCard(Set):
    def build(self):
        rng = np.random.default_rng(9)
        self.sky = sky("night")
        moon(self.sky, 380, 60, 12)
        self.field = star_field(rng, 90, W, 150)
        land = Layer()
        far_pyramid(land, 150, 120, 214, 120, "night3", "night1", courses=True)
        far_pyramid(land, 300, 160, 214, 62, "night3", "night1")
        rect(land, 0, 210, W, H, "night1")
        darken(land, 0, 230, W, H, 0.7, 0.5)
        self.land = land
        self.shots = [Shot(0.0, self.draw)]

    def draw(self, t):
        L = self.sky.copy()
        stars(L, self.field, t)
        out = L.a.copy()
        m = self.land.m
        out[m] = self.land.a[m]
        return out

    def ui(self, ov, t, portrait):
        ch = (self.script.data.get("_channel") or {}) if self.script else {}
        end = self.scene.data.get("end")
        end = end if isinstance(end, dict) else {}
        name = ch.get("name", "").upper()
        tag = (end.get("tagline") or ch.get("tagline") or "").upper()
        nxt = (end.get("next") or ch.get("end_card") or "").upper()
        cx = ov.width / 2
        cy = ov.height * (0.32 if portrait else 0.3)
        room = ov.width - 20
        rows, k = [name], 1                       # the biggest size that fits on one line...
        for kk in (4, 3):
            if pf.text_width(name, kk) <= room:
                rows, k = [name], kk
                break
        else:                                     # ...or on two balanced lines
            words = name.split()
            splits = [(" ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words))]
            if splits:
                pair = min(splits, key=lambda p: max(pf.text_width(p[0], 1), pf.text_width(p[1], 1)))
                for kk in (3, 2):
                    if max(pf.text_width(r, kk) for r in pair) <= room:
                        rows, k = list(pair), kk
                        break
                else:
                    rows, k = [name], 2 if pf.text_width(name, 2) <= room else 1
        n = int(max(0.0, t - 0.2) * 20)
        lh = 8 * k + 3                            # line height for the name
        y0 = cy - (len(rows) - 1) * lh / 2
        for i, row in enumerate(rows):
            m = n - sum(len(r) + 1 for r in rows[:i])
            if row and m > 0:
                text(ov, cx, y0 + i * lh, row[:m], "white", k, "mm")
        cy = y0 + (len(rows) - 1) * lh            # everything below follows the last line
        if t > 1.0 and tag:
            for i, row in enumerate(pf.wrap(tag, 1, ov.width - 30)):
                text(ov, cx, cy + 7 * k // 2 + 10 + i * 10, row, "dim", 1, "mt")
        # subscribe button with a click
        if t > 1.4:
            s = ease_back((t - 1.4) / 0.35)
            bx, by = cx, cy + 50
            w = 76 * s
            from PIL import ImageDraw
            d = ImageDraw.Draw(ov)
            pressed = 2.4 < t < 2.6
            col = "red_dk" if pressed else "red"
            d.rectangle([bx - w / 2 + 2, by - 9 + 2, bx + w / 2 + 2, by + 9 + 2], fill=rgba("cap"))
            d.rectangle([bx - w / 2, by - 9 + (1 if pressed else 0), bx + w / 2, by + 9 + (1 if pressed else 0)],
                        fill=rgba(col))
            if s > 0.9:
                label = "SUBSCRIBED" if t > 2.6 else "SUBSCRIBE"
                text(ov, bx, by + (1 if pressed else 0), label, "white", 1, "mm", None)
            # cursor
            if 1.8 < t < 3.4:
                u = min(1.0, (t - 1.8) / 0.6)
                px = bx + 60 * (1 - u) + 10
                py = by + 30 * (1 - u) + 4
                for i, row in enumerate(["#....", "##...", "###..", "####.", "##...", "#.#.."]):
                    for j, c in enumerate(row):
                        if c == "#":
                            ov.putpixel((int(px + j), int(py + i)), rgba("white"))
        if t > 2.0 and nxt:
            text(ov, cx, cy + 74, nxt, "accent", 1, "mt")
