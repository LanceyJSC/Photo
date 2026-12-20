"""Pixel-art look: every frame is drawn at 480x270 with no smoothing, then scaled up 4x with hard pixels.

Same scripts, same cues as the diagram look; only the drawing changes:
fixed palette, 1-pixel outlines with a drop shadow, bitmap font, and animation that steps
at 12 frames a second the way hand-made pixel animation does.
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from . import pixelfont as pf
from .draw import _moves, _partial, ease
from .script import Scene
from .style import Layout

UPSCALE = 4
ANIM_FPS = 12

# Palette (16 colours)
P = {
    "bg": (22, 24, 44), "bg2": (34, 38, 68), "bg3": (48, 54, 92),
    "shadow": (10, 10, 22), "ink": (244, 238, 220), "dim": (128, 136, 178),
    "accent": (255, 196, 64), "accent_dk": (196, 120, 36), "red": (236, 76, 76), "red_dk": (150, 40, 56),
    "cyan": (92, 204, 236), "cyan_dk": (44, 110, 160), "green": (112, 216, 112), "green_dk": (48, 130, 80),
    "white": (255, 255, 255),
}
DARK = {"ink": "dim", "accent": "accent_dk", "red": "red_dk", "cyan": "cyan_dk", "green": "green_dk",
        "dim": "bg3", "white": "dim"}

PIXEL_LANDSCAPE = Layout("px16x9", 480, 270, 0.2375, 50, 34, 247, 2, 440, (18, 16), 2, False)
PIXEL_PORTRAIT = Layout("px9x16", 270, 480, 0.16, 7, 140, 350, 2, 250, (135, 104), 2, True)
PIXEL_THUMB = Layout("px-thumb", 320, 180, 0.13, 118, 36, 0, 0, 0, (0, 0), 0, False)


def _cname(sh: dict) -> str:
    if sh.get("accent"):
        return "accent"
    c = sh.get("color") or "ink"
    return c if c in P else "ink"


def _fill_col(name: str, amount: float):
    """Pixel art has no transparency: a fill is a flat darker shade of the outline colour."""
    if not amount:
        return None
    base = P[DARK.get(name, "bg3")]
    bg = P["bg"]
    a = min(1.0, 0.12 + 1.4 * float(amount))
    return tuple(int(bg[i] + (base[i] - bg[i]) * a) for i in range(3))


def _k_for(size: float, layout: Layout) -> int:
    """Map an authored text size (canvas units) to an integer pixel-font scale."""
    px = size * layout.scale
    return max(1, int(round(px / 7.5)))


@lru_cache(maxsize=4)
def background(w: int, h: int) -> Image.Image:
    """Dark backdrop: 4x4 ordered-dither gradient toward the bottom and a sparse dot grid."""
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    yy, xx = np.mgrid[0:h, 0:w]
    grad = np.clip((yy / h - 0.35) / 0.65, 0, 1) * 0.9
    use2 = grad > bayer[yy % 4, xx % 4]
    img = np.empty((h, w, 3), np.uint8)
    img[:] = P["bg"]
    img[use2] = P["bg2"]
    dots = (xx % 12 == 0) & (yy % 12 == 0)
    img[dots] = P["bg3"]
    return Image.fromarray(img)


def _step(t: float) -> float:
    return math.floor(t * ANIM_FPS) / ANIM_FPS


def shape_state(scene: Scene, sh: dict, t: float):
    """Like the diagram look, but stepped: (progress 0..1, visible, dx, dy)."""
    t = _step(t)
    t0 = scene.cue(sh.get("at", 0)) + float(sh.get("delay", 0))
    if t < t0:
        return None
    p = min(1.0, (t - t0) / float(sh.get("draw", 0.4)))
    p = math.floor(p * 4) / 4 if p < 1 else 1.0  # four drawing steps
    if sh.get("until") is not None and t >= scene.cue(sh["until"]):
        return None
    dx = dy = 0.0
    for mv in _moves(sh):
        tm = scene.cue(mv.get("at", sh.get("at", 0)))
        q = ease((t - tm) / float(mv.get("dur", 0.8)))
        by = mv.get("by", [0, 0])
        dx += by[0] * q
        dy += by[1] * q
    return p, dx, dy


class PixelPainter:
    def __init__(self, img: Image.Image, layout: Layout):
        self.img, self.L = img, layout
        self.d = ImageDraw.Draw(img)

    def P(self, x, y):
        return (int(round(self.L.ox + x * self.L.scale)), int(round(self.L.oy + y * self.L.scale)))

    def w(self, width):
        return max(1, int(round(width * self.L.scale * 0.55)))

    def text(self, x, y, s, size, colour, anchor="mm", outline=True):
        k = _k_for(size, self.L)
        lines = str(s).split("\n")
        lh = pf.line_height(k) + 2 * k
        y0 = y - lh * (len(lines) - 1) / 2
        for i, ln in enumerate(lines):
            pf.draw_text(self.img, x, y0 + i * lh, ln, colour, k, anchor, P["shadow"] if outline else None)

    def shape(self, sh, p, dx, dy):
        d, kind = self.d, sh["kind"]
        name = _cname(sh)
        col, shadow = P[name], P["shadow"]
        w = self.w(sh.get("width", 5))
        pop = 1.0 if p >= 1 else 0.75 + 0.25 * p  # pops in over a few frames

        if kind == "rect":
            cx, cy = sh["x"] + sh["w"] / 2 + dx, sh["y"] + sh["h"] / 2 + dy
            hw, hh = sh["w"] / 2 * pop, sh["h"] / 2 * pop
            x1, y1 = self.P(cx - hw, cy - hh)
            x2, y2 = self.P(cx + hw, cy + hh)
            r = min(3, max(0, int(sh.get("r", 10) * self.L.scale * 0.4)))
            fill = P["bg"] if sh.get("solid") else _fill_col(name, sh.get("fill", 0.12))
            d.rounded_rectangle([x1 + 1, y1 + 1, x2 + 1, y2 + 1], radius=r, fill=shadow)
            d.rounded_rectangle([x1, y1, x2, y2], radius=r, fill=fill, outline=col, width=w)
            if sh.get("label"):
                self.text((x1 + x2) / 2, (y1 + y2) / 2, sh["label"], sh.get("size", 30), col, outline=False)
        elif kind in ("circle", "ring"):
            px, py = self.P(sh["x"] + dx, sh["y"] + dy)
            r = max(1, int(round(sh["r"] * self.L.scale * pop)))
            amt = sh.get("fill", 0.12 if kind == "circle" else 0)
            fill = P["bg"] if sh.get("solid") else _fill_col(name, amt)
            if kind == "ring":
                w = self.w(sh.get("width", 5))
            d.ellipse([px - r + 1, py - r + 1, px + r + 1, py + r + 1], outline=shadow, width=w, fill=shadow if fill else None)
            d.ellipse([px - r, py - r, px + r, py + r], fill=fill, outline=col, width=w)
            if sh.get("label"):
                self.text(px, py, sh["label"], sh.get("size", 30), col, outline=False)
        elif kind in ("line", "arrow"):
            pts = _partial([self.P(x + dx, y + dy) for x, y in sh["points"]], p)
            if len(pts) >= 2:
                if sh.get("dash"):
                    self._dashed(pts, col, w)
                else:
                    d.line([(a + 1, b + 1) for a, b in pts], fill=shadow, width=w)
                    d.line(pts, fill=col, width=w)
                if (kind == "arrow" or sh.get("arrow")) and p >= 1:
                    self._head(pts[-2], pts[-1], col, sh.get("head", 26))
                if sh.get("arrow_start") and p >= 1:
                    self._head(pts[1], pts[0], col, sh.get("head", 26))
        elif kind == "poly":
            cx = sum(x for x, _ in sh["points"]) / len(sh["points"])
            cy = sum(y for _, y in sh["points"]) / len(sh["points"])
            pts = [self.P(cx + (x - cx) * pop + dx, cy + (y - cy) * pop + dy) for x, y in sh["points"]]
            fill = P["bg"] if sh.get("solid") else _fill_col(name, sh.get("fill", 0.12))
            d.polygon([(a + 1, b + 1) for a, b in pts], fill=shadow)
            d.polygon(pts, fill=fill, outline=None)
            d.line(pts + [pts[0]], fill=col, width=w)
            if sh.get("label"):
                self.text(*self.P(cx + dx, cy + dy), sh["label"], sh.get("size", 30), col, outline=False)
        elif kind == "text":
            anchor = sh.get("anchor", "mm")
            self.text(*self.P(sh["x"] + dx, sh["y"] + dy), sh["text"], sh.get("size", 40), col, anchor)
        elif kind == "label":
            tx, ty = self.P(sh["x"] + dx, sh["y"] + dy)
            if sh.get("to"):
                ex, ey = self.P(sh["to"][0] + dx, sh["to"][1] + dy)
                seg = _partial([(tx, ty), (ex, ey)], p)
                d.line(seg, fill=P["dim"] if name == "ink" else col, width=1)
                if p >= 1:
                    d.rectangle([ex - 1, ey - 1, ex + 1, ey + 1], fill=col)
            k = _k_for(sh.get("size", 34), self.L)
            tw, th = pf.text_width(str(sh["text"]).upper(), k), pf.line_height(k)
            box = [tx - tw // 2 - 3, ty - th // 2 - 3, tx + tw // 2 + 3, ty + th // 2 + 2]
            d.rectangle([box[0] + 1, box[1] + 1, box[2] + 1, box[3] + 1], fill=P["shadow"])
            d.rectangle(box, fill=P["bg"], outline=col, width=1)
            pf.draw_text(self.img, tx, ty, str(sh["text"]), col, k, "mm")
        elif kind == "spring":
            x, y1, y2 = sh["x"] + dx, sh["y1"], sh["y2"] + dy
            half = sh.get("w", 40) / 2
            n = int(sh.get("coils", 6)) * 2
            pts = [self.P(x, y1)]
            for i in range(1, n + 1):
                pts.append(self.P(x + (half if i % 2 else -half), y1 + (y2 - y1) * (i - 0.5) / n))
            pts.append(self.P(x, y2))
            d.line(_partial(pts, p), fill=col, width=w)
        elif kind == "wave":
            x1, y1, x2, y2 = sh["x1"] + dx, sh["y1"] + dy, sh["x2"] + dx, sh["y2"] + dy
            L = math.dist((x1, y1), (x2, y2)) or 1
            ux, uy = (x2 - x1) / L, (y2 - y1) / L
            amp, lam = sh.get("amp", 20), sh.get("length", 60)
            steps = max(8, int(L / 10))
            pts = []
            for i in range(steps + 1):
                s = L * i / steps
                o = amp * math.sin(2 * math.pi * s / lam)
                pts.append(self.P(x1 + ux * s - uy * o, y1 + uy * s + ux * o))
            pts = _partial(pts, p)
            d.line(pts, fill=col, width=w)
            if sh.get("arrow") and p >= 1:
                self._head(self.P(x1 + ux * (L - 20), y1 + uy * (L - 20)), pts[-1], col, 24)
        elif kind == "arc":
            cx, cy, r = sh["x"] + dx, sh["y"] + dy, sh["r"]
            a0, a1 = math.radians(sh["start"]), math.radians(sh["end"])
            pts = [self.P(cx + r * math.cos(a0 + (a1 - a0) * i / 40), cy + r * math.sin(a0 + (a1 - a0) * i / 40))
                   for i in range(41)]
            pts = _partial(pts, p)
            d.line(pts, fill=col, width=w)
            if sh.get("arrow") and p >= 1:
                self._head(pts[-4], pts[-1], col, sh.get("head", 26))

    def _dashed(self, pts, col, w):
        for i in range(len(pts) - 1):
            (x1, y1), (x2, y2) = pts[i], pts[i + 1]
            L = math.dist((x1, y1), (x2, y2))
            n = int(L // 3)
            for j in range(0, n, 2):
                a, b = j / max(n, 1), min(1, (j + 1) / max(n, 1))
                self.d.line([(x1 + (x2 - x1) * a, y1 + (y2 - y1) * a), (x1 + (x2 - x1) * b, y1 + (y2 - y1) * b)],
                            fill=col, width=w)

    def _head(self, a, b, col, size):
        s = max(3, int(round(size * self.L.scale * 0.9)))
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        pts = [b] + [(b[0] - s * math.cos(ang + k * 0.5), b[1] - s * math.sin(ang + k * 0.5)) for k in (1, -1)]
        self.d.polygon([(int(round(x)), int(round(y))) for x, y in pts], fill=col)


def _item_on(scene, item, t):
    t = _step(t)
    if not isinstance(item, dict):
        return t >= scene.start, 1.0
    t0 = scene.cue(item.get("at", 0))
    if t < t0:
        return False, 0.0
    if item.get("until") is not None and t >= scene.cue(item["until"]):
        return False, 0.0
    return True, min(1.0, (t - t0) / 0.3)


def scene_signature(scene: Scene, t: float) -> tuple:
    sig = [scene.index, _step(t) >= scene.end - 0.17]
    for sh in scene.shapes:
        st = shape_state(scene, sh, t)
        sig.append(None if st is None else (st[0], round(st[1] * 0.2375), round(st[2] * 0.2375)))
    for key in ("big", "steps"):
        for item in scene.data.get(key) or []:
            sig.append(_item_on(scene, item, t))
    if scene.data.get("stat"):
        sig.append(_item_on(scene, scene.data["stat"], t))
    if scene.data.get("end"):
        sig.append(min(4, int((_step(t) - scene.start) * 4)))
    return tuple(sig)


def draw_scene(scene: Scene, t: float, layout: Layout, channel: dict | None = None) -> Image.Image:
    """Full low-res frame for the scene (background included), without captions."""
    img = background(layout.w, layout.h).copy()
    if _step(t) >= scene.end - 0.17:  # two-frame cut to black between scenes
        return img
    pp = PixelPainter(img, layout)
    L = layout

    if scene.heading and not scene.data.get("end"):
        k = L.heading_size
        hx, hy = L.heading_xy
        anchor = "mt" if L.heading_center else "lt"
        x0, y0, x1, y1 = pf.draw_text(img, hx, hy, scene.heading.upper(), P["accent"], k, anchor, P["shadow"])
        pp.d.rectangle([x0, y1 + 2 * k + 1, x0 + 16, y1 + 2 * k + 2], fill=P["accent"])

    for sh in scene.shapes:
        st = shape_state(scene, sh, t)
        if st is not None:
            pp.shape(sh, *st)

    big = scene.data.get("big") or []
    if big:
        k = 4 if L.w > L.h else 3
        rows = []
        for item in big:
            item = item if isinstance(item, dict) else {"text": str(item)}
            on, q = _item_on(scene, item, t)
            for ln in pf.wrap(item["text"].upper(), k, int(L.w * 0.9)):
                rows.append((ln, on, q, item))
        lh = pf.line_height(k) + 3 * k
        cy = pp.P(800, 400)[1]
        y0 = cy - lh * (len(rows) - 1) / 2
        for i, (ln, on, q, item) in enumerate(rows):
            if on:
                c = P["accent"] if item.get("accent") else P[item.get("color", "ink")]
                bounce = -k if q < 1 else 0
                pf.draw_text(img, L.w / 2, y0 + i * lh + bounce, ln, c, k, "mm", P["shadow"])

    steps = scene.data.get("steps") or []
    if steps:
        x0, y = pp.P(60, 120)
        latest = max([i for i, it in enumerate(steps) if _item_on(scene, it, t)[0]], default=-1)
        for i, item in enumerate(steps):
            on, _ = _item_on(scene, item, t)
            if on:
                pp.d.rectangle([x0, y - 6, x0 + 12, y + 6], fill=P["accent"])
                pf.draw_text(img, x0 + 6, y, str(i + 1), P["bg"], 1, "mm")
                lines = pf.wrap(item["text"].upper(), 1, int(item.get("width", 640) * L.scale))
                for j, ln in enumerate(lines):
                    pf.draw_text(img, x0 + 18, y + j * 10, ln, P["ink"] if i == latest else P["dim"], 1, "lm", P["shadow"])
                y += 10 * len(lines) + 8
            else:
                y += 18

    stat = scene.data.get("stat")
    if stat:
        on, _ = _item_on(scene, stat, t)
        if on:
            sx, sy = pp.P(stat.get("x", 800), stat.get("y", 330))
            pf.draw_text(img, sx, sy, str(stat["value"]).upper(), P["accent"], 6 if L.w > L.h else 4, "mm", P["shadow"])
            if stat.get("label"):
                for j, ln in enumerate(pf.wrap(stat["label"].upper(), 2, int(L.w * 0.85))):
                    pf.draw_text(img, sx, sy + 34 + j * 20, ln, P["ink"], 2, "mm", P["shadow"])

    if scene.data.get("end"):
        _end_card(img, pp, scene, t, L, channel or {})
    return img


def _end_card(img, pp, scene, t, L, channel):
    end = scene.data["end"] if isinstance(scene.data["end"], dict) else {}
    step = _step(t) - scene.start
    cx = L.w // 2
    cy = int(L.h * (0.36 if L.w > L.h else 0.40))
    name = channel.get("name", "").upper()
    k = 5 if L.w > L.h else 3
    while k > 1 and pf.text_width(name, k) > L.w * 0.9:
        k -= 1
    if step >= 0:
        pf.draw_text(img, cx, cy, name, P["ink"], k, "mm", P["shadow"])
    if step >= 0.25:
        tag = str(end.get("tagline", channel.get("end_card", ""))).upper()
        for j, ln in enumerate(pf.wrap(tag, 1 if L.w > L.h else 1, int(L.w * 0.9))):
            pf.draw_text(img, cx, cy + 7 * k // 2 + 12 + j * 10, ln, P["dim"], 1, "mm", P["shadow"])
    nxt = end.get("next")
    if nxt and step >= 0.6:
        kk = 2 if L.w > L.h else 1
        label = "NEXT: " + str(nxt).upper()
        lines = pf.wrap(label, kk, int(L.w * 0.86))
        lh = pf.line_height(kk) + 2 * kk
        top = cy + 7 * k // 2 + 26
        hgt = lh * len(lines) + 10
        wid = max(pf.text_width(l, kk) for l in lines) + 16
        blink = int(step * 2) % 2 == 0
        pp.d.rectangle([cx - wid // 2 + 2, top + 2, cx + wid // 2 + 2, top + hgt + 2], fill=P["shadow"])
        pp.d.rectangle([cx - wid // 2, top, cx + wid // 2, top + hgt], fill=P["bg"],
                       outline=P["accent"] if blink else P["accent_dk"], width=2)
        for j, ln in enumerate(lines):
            pf.draw_text(img, cx, top + 6 + lh * j + pf.line_height(kk) // 2, ln, P["accent"], kk, "mm")


def overlay(img: Image.Image, script, scene: Scene, t: float, layout: Layout, channel: dict, chunk) -> None:
    """Per-frame items: progress bar, channel tag, caption."""
    d = ImageDraw.Draw(img)
    L = layout
    frac = min(1.0, t / script.duration) if script.duration else 0
    d.rectangle([0, L.h - 2, L.w, L.h], fill=P["bg3"])
    d.rectangle([0, L.h - 2, int(L.w * frac), L.h], fill=P["accent"])
    if not scene.data.get("end"):
        name = channel.get("name", "").upper()
        if L.w > L.h:
            pf.draw_text(img, L.w - 10, 12, name, P["dim"], 1, "rt")
        else:
            pf.draw_text(img, L.w / 2, 44, name, P["dim"], 1, "mt")
    if chunk is not None:
        draw_caption(img, chunk, t, L)


def draw_caption(img, chunk, t, L: Layout):
    k = L.caption_size
    words = [w.text.upper() for w in chunk.words]
    space = 3 * k
    widths = [pf.text_width(w, k) for w in words]
    rows, cur, cw = [], [], 0
    for i, w in enumerate(widths):
        if cur and cw + space + w > L.caption_width:
            rows.append(cur)
            cur, cw = [], 0
        cur.append(i)
        cw += (space if len(cur) > 1 else 0) + w
    rows.append(cur)
    lh = pf.line_height(k) + 3 * k
    y = L.caption_y - lh * (len(rows) - 1) / 2
    for row in rows:
        total = sum(widths[i] for i in row) + space * (len(row) - 1)
        x = L.w / 2 - total / 2
        for i in row:
            w = chunk.words[i]
            on = w.start <= t < w.end
            pf.draw_text(img, x, y, words[i], P["accent"] if on else P["white"], k, "lm", P["shadow"])
            x += widths[i] + space
        y += lh


def upscale(img: Image.Image) -> Image.Image:
    return img.resize((img.width * UPSCALE, img.height * UPSCALE), Image.NEAREST)
