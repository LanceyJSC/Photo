"""Draw one scene's animated layer (diagram shapes, heading, big text, steps, stats).

Everything is drawn supersampled on a transparent canvas, then shrunk, so lines are smooth.
Each shape fades and draws itself on when its cue arrives, can move, and can fade out.
"""
from __future__ import annotations

import math

from PIL import Image, ImageDraw

from . import style
from .script import Scene

SS = 2              # supersampling factor
APPEAR = 0.45       # seconds for a shape to draw on
VANISH = 0.30
SCENE_FADE = 0.25


def ease(p: float) -> float:
    p = 0.0 if p < 0 else 1.0 if p > 1 else p
    return p * p * (3 - 2 * p)


def _moves(shape) -> list[dict]:
    m = shape.get("move")
    if not m:
        return []
    return m if isinstance(m, list) else [m]


def shape_state(scene: Scene, shape: dict, t: float):
    """(appear progress 0..1, alpha 0..1, dx, dy) for a shape at time t, or None if not visible."""
    t0 = scene.cue(shape.get("at", 0)) + float(shape.get("delay", 0))
    if t < t0:
        return None
    p = ease((t - t0) / float(shape.get("draw", APPEAR)))
    alpha = p if shape["kind"] not in ("line", "arrow", "wave", "arc", "spring") else min(1.0, p * 2.5)
    if shape.get("until") is not None:
        tu = scene.cue(shape["until"])
        if t >= tu + VANISH:
            return None
        if t > tu:
            alpha *= 1 - ease((t - tu) / VANISH)
    dx = dy = 0.0
    for mv in _moves(shape):
        tm = scene.cue(mv.get("at", shape.get("at", 0)))
        q = ease((t - tm) / float(mv.get("dur", 0.8)))
        by = mv.get("by", [0, 0])
        dx += by[0] * q
        dy += by[1] * q
    return p, alpha, dx, dy


def _rgba(rgb, a: float):
    return (*rgb, int(round(255 * max(0.0, min(1.0, a)))))


def _partial(points, p):
    """First fraction p (by length) of a polyline."""
    if p >= 1:
        return points
    segs = [math.dist(points[i], points[i + 1]) for i in range(len(points) - 1)]
    total = sum(segs) or 1
    want = total * p
    out = [points[0]]
    for i, s in enumerate(segs):
        if want <= s:
            f = want / s if s else 0
            a, b = points[i], points[i + 1]
            out.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
            return out
        want -= s
        out.append(points[i + 1])
    return out


def _dashed(d, pts, fill, width, dash, gap):
    for i in range(len(pts) - 1):
        (x1, y1), (x2, y2) = pts[i], pts[i + 1]
        L = math.dist((x1, y1), (x2, y2))
        if L == 0:
            continue
        ux, uy = (x2 - x1) / L, (y2 - y1) / L
        s = 0.0
        while s < L:
            e = min(L, s + dash)
            d.line([(x1 + ux * s, y1 + uy * s), (x1 + ux * e, y1 + uy * e)], fill=fill, width=width)
            s = e + gap


def _arrowhead(d, a, b, fill, size):
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    pts = [b]
    for s in (+1, -1):
        pts.append((b[0] - size * math.cos(ang + s * 0.45), b[1] - size * math.sin(ang + s * 0.45)))
    d.polygon(pts, fill=fill)


def _text(d, xy, text, size_px, rgba, weight="semibold", anchor="mm", outline=None):
    f = style.font(weight, size_px)
    kw = {}
    if outline:
        kw = {"stroke_width": max(1, int(size_px * 0.09)), "stroke_fill": outline}
    lines = str(text).split("\n")
    if len(lines) == 1:
        d.text(xy, text, font=f, fill=rgba, anchor=anchor, **kw)
    else:
        d.multiline_text(xy, str(text), font=f, fill=rgba, anchor=anchor, align="center", spacing=size_px * 0.2, **kw)


class Painter:
    def __init__(self, layout: style.Layout):
        self.L = layout
        self.k = layout.scale * SS  # canvas unit -> supersampled pixel

    def P(self, x, y):
        return self.L.to_px(x, y, SS)

    def width(self, w):
        return max(1, int(round(w * self.k)))

    def shape(self, d: ImageDraw.ImageDraw, sh: dict, p: float, alpha: float, dx: float, dy: float):
        kind = sh["kind"]
        base = style.ACCENT if sh.get("accent") else style.color(sh.get("color"))
        col = _rgba(base, alpha)
        w = self.width(sh.get("width", 5 if kind != "text" else 0))
        grow = 0.92 + 0.08 * p  # slight scale-up while appearing

        if kind in ("rect",):
            cx, cy = sh["x"] + sh["w"] / 2 + dx, sh["y"] + sh["h"] / 2 + dy
            hw, hh = sh["w"] / 2 * grow, sh["h"] / 2 * grow
            x1, y1 = self.P(cx - hw, cy - hh)
            x2, y2 = self.P(cx + hw, cy + hh)
            r = sh.get("r", 10) * self.k
            fill = _rgba(base, alpha * float(sh.get("fill", 0.12))) if sh.get("fill", 0.12) else None
            if sh.get("solid"):
                fill = _rgba(style.color(sh.get("solid")) if isinstance(sh.get("solid"), str) else style.BG, alpha)
            d.rounded_rectangle([x1, y1, x2, y2], radius=r, fill=fill, outline=col, width=w)
            if sh.get("label"):
                _text(d, self.P(cx, cy), sh["label"], sh.get("size", 30) * self.k, col, sh.get("weight", "semibold"))
        elif kind in ("circle", "ring"):
            cx, cy = sh["x"] + dx, sh["y"] + dy
            r = sh["r"] * grow * self.k
            px, py = self.P(cx, cy)
            fill_amt = sh.get("fill", 0.12 if kind == "circle" else 0)
            fill = _rgba(base, alpha * float(fill_amt)) if fill_amt else None
            if sh.get("solid"):
                fill = _rgba(style.BG, alpha)
            d.ellipse([px - r, py - r, px + r, py + r], fill=fill, outline=col, width=w)
            if sh.get("label"):
                _text(d, (px, py), sh["label"], sh.get("size", 30) * self.k, col, sh.get("weight", "semibold"))
        elif kind in ("line", "arrow"):
            pts = [self.P(x + dx, y + dy) for x, y in sh["points"]]
            pts = _partial(pts, p)
            if len(pts) >= 2:
                if sh.get("dash"):
                    _dashed(d, pts, col, w, 14 * self.k, 10 * self.k)
                else:
                    d.line(pts, fill=col, width=w, joint="curve")
                if kind == "arrow" or sh.get("arrow"):
                    _arrowhead(d, pts[-2], pts[-1], col, sh.get("head", 26) * self.k)
                if sh.get("arrow_start"):
                    _arrowhead(d, pts[1], pts[0], col, sh.get("head", 26) * self.k)
        elif kind == "poly":
            cx = sum(x for x, _ in sh["points"]) / len(sh["points"])
            cy = sum(y for _, y in sh["points"]) / len(sh["points"])
            pts = [self.P(cx + (x - cx) * grow + dx, cy + (y - cy) * grow + dy) for x, y in sh["points"]]
            fill_amt = sh.get("fill", 0.12)
            fill = _rgba(base, alpha * float(fill_amt)) if fill_amt else None
            if sh.get("solid"):
                fill = _rgba(style.BG, alpha)
            d.polygon(pts, fill=fill)
            d.line(pts + [pts[0]], fill=col, width=w, joint="curve")
            if sh.get("label"):
                _text(d, self.P(cx + dx, cy + dy), sh["label"], sh.get("size", 30) * self.k, col)
        elif kind == "text":
            _text(d, self.P(sh["x"] + dx, sh["y"] + dy), sh["text"], sh.get("size", 40) * self.k, col,
                  sh.get("weight", "semibold"), sh.get("anchor", "mm"))
        elif kind == "label":
            tx, ty = sh["x"] + dx, sh["y"] + dy
            if sh.get("to"):
                ex, ey = sh["to"][0] + dx, sh["to"][1] + dy
                pts = _partial([self.P(tx, ty), self.P(ex, ey)], p)
                # start the leader just outside the text
                d.line(pts, fill=_rgba(style.DIM if not sh.get("accent") else base, alpha), width=self.width(3))
                if p >= 1:
                    ex2, ey2 = self.P(ex, ey)
                    rr = 7 * self.k
                    d.ellipse([ex2 - rr, ey2 - rr, ex2 + rr, ey2 + rr], fill=col)
            size = sh.get("size", 34) * self.k
            px, py = self.P(tx, ty)
            f = style.font(sh.get("weight", "semibold"), size)
            box = d.textbbox((px, py), sh["text"], font=f, anchor=sh.get("anchor", "mm"))
            pad = 12 * self.k
            d.rounded_rectangle([box[0] - pad, box[1] - pad * 0.8, box[2] + pad, box[3] + pad * 0.8],
                                radius=8 * self.k, fill=_rgba(style.BG, alpha * 0.92),
                                outline=_rgba(base, alpha * 0.9), width=self.width(2.5))
            _text(d, (px, py), sh["text"], size, col, sh.get("weight", "semibold"), sh.get("anchor", "mm"))
        elif kind == "spring":
            x, y1, y2 = sh["x"] + dx, sh["y1"], sh["y2"] + dy
            half = sh.get("w", 40) / 2
            coils = int(sh.get("coils", 6))
            pts = [self.P(x, y1)]
            n = coils * 2
            for i in range(1, n + 1):
                yy = y1 + (y2 - y1) * (i - 0.5) / n
                pts.append(self.P(x + (half if i % 2 else -half), yy))
            pts.append(self.P(x, y2))
            d.line(_partial(pts, p), fill=col, width=w, joint="curve")
        elif kind == "wave":
            x1, y1, x2, y2 = sh["x1"] + dx, sh["y1"] + dy, sh["x2"] + dx, sh["y2"] + dy
            L = math.dist((x1, y1), (x2, y2)) or 1
            ux, uy = (x2 - x1) / L, (y2 - y1) / L
            nx, ny = -uy, ux
            amp, lam = sh.get("amp", 20), sh.get("length", 60)
            steps = max(8, int(L / 6))
            pts = []
            for i in range(steps + 1):
                s = L * i / steps
                o = amp * math.sin(2 * math.pi * s / lam)
                pts.append(self.P(x1 + ux * s + nx * o, y1 + uy * s + ny * o))
            pts = _partial(pts, p)
            d.line(pts, fill=col, width=w, joint="curve")
            if sh.get("arrow") and len(pts) > 2:
                _arrowhead(d, self.P(x1 + ux * (L - 20), y1 + uy * (L - 20)), pts[-1], col, 24 * self.k)
        elif kind == "arc":
            cx, cy, r = sh["x"] + dx, sh["y"] + dy, sh["r"]
            a0, a1 = math.radians(sh["start"]), math.radians(sh["end"])
            steps = 60
            pts = [self.P(cx + r * math.cos(a0 + (a1 - a0) * i / steps), cy + r * math.sin(a0 + (a1 - a0) * i / steps))
                   for i in range(steps + 1)]
            pts = _partial(pts, p)
            d.line(pts, fill=col, width=w, joint="curve")
            if sh.get("arrow") and len(pts) > 2:
                _arrowhead(d, pts[-3], pts[-1], col, sh.get("head", 26) * self.k)


def _wrap(d, text, f, max_w):
    words, lines, cur = text.split(), [], ""
    for wd in words:
        trial = (cur + " " + wd).strip()
        if d.textlength(trial, font=f) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def _item_alpha(scene, item, t):
    t0 = scene.cue(item.get("at", 0)) if isinstance(item, dict) else scene.start
    if t < t0:
        return 0.0, 0.0
    p = ease((t - t0) / APPEAR)
    a = p
    if isinstance(item, dict) and item.get("until") is not None:
        tu = scene.cue(item["until"])
        if t > tu:
            a *= 1 - ease((t - tu) / VANISH)
    return p, a


def scene_signature(scene: Scene, t: float) -> tuple:
    """Changes whenever the scene layer would look different; lets the renderer reuse frames."""
    sig = [scene.index, round(_scene_fade(scene, t), 2)]
    for sh in scene.shapes:
        st = shape_state(scene, sh, t)
        sig.append(None if st is None else (round(st[0], 2), round(st[1], 2), round(st[2], 1), round(st[3], 1)))
    for key in ("big", "steps"):
        for item in scene.data.get(key) or []:
            sig.append(tuple(round(v, 2) for v in _item_alpha(scene, item if isinstance(item, dict) else {}, t)))
    st = scene.data.get("stat")
    if st:
        sig.append(tuple(round(v, 2) for v in _item_alpha(scene, st, t)))
    sig.append(round(min(1.0, (t - scene.start) / APPEAR), 2))
    return tuple(sig)


def _scene_fade(scene: Scene, t: float) -> float:
    return min(1.0, max(0.0, (scene.end - t) / SCENE_FADE))


def draw_scene_layer(scene: Scene, t: float, layout: style.Layout, channel: dict | None = None) -> Image.Image:
    """RGBA layer (final size) for the scene at time t."""
    L = layout
    img = Image.new("RGBA", (L.w * SS, L.h * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pt = Painter(L)
    k = pt.k

    # heading
    head_p = ease((t - scene.start) / APPEAR)
    if scene.heading and not scene.data.get("end"):
        hx, hy = L.heading_xy
        f = style.font("bold", L.heading_size * SS)
        txt = scene.heading.upper()
        anchor = "mm" if L.heading_center else "lm"
        d.text((hx * SS, hy * SS), txt, font=f, fill=_rgba(style.ACCENT, head_p), anchor=anchor)
        tw = d.textlength(txt, font=f)
        ux = hx * SS - (tw / 2 if L.heading_center else 0)
        uy = hy * SS + L.heading_size * SS * 0.85
        d.line([(ux, uy), (ux + 70 * SS * head_p, uy)], fill=_rgba(style.ACCENT, head_p), width=4 * SS)

    for sh in scene.shapes:
        st = shape_state(scene, sh, t)
        if st is not None:
            pt.shape(d, sh, *st)

    big = scene.data.get("big") or []
    if big:
        size = 78 * k
        f = style.font("bold", size)
        rows = []
        for item in big:
            item = item if isinstance(item, dict) else {"text": str(item)}
            p, a = _item_alpha(scene, item, t)
            for ln in _wrap(d, item["text"], f, 1400 * k):
                rows.append((ln, a, item))
        lh = size * 1.25
        cy = 400
        y0 = pt.P(800, cy)[1] - lh * (len(rows) - 1) / 2
        for i, (ln, a, item) in enumerate(rows):
            if a <= 0:
                continue
            colr = style.ACCENT if item.get("accent") else style.color(item.get("color"))
            d.text((pt.P(800, 0)[0], y0 + i * lh + (1 - a) * 18 * k), ln, font=f, fill=_rgba(colr, a), anchor="mm")

    steps = scene.data.get("steps") or []
    if steps:
        size = 40 * k
        f = style.font("semibold", size)
        fn = style.font("bold", size * 0.8)
        x0, y = pt.P(60, 120)
        latest = -1
        for i, item in enumerate(steps):
            if _item_alpha(scene, item, t)[1] > 0:
                latest = i
        for i, item in enumerate(steps):
            p, a = _item_alpha(scene, item, t)
            if a <= 0:
                y += size * 2.0
                continue
            r = size * 0.62
            cx = x0 + r
            colr = style.INK if i == latest else style.DIM
            d.ellipse([cx - r, y - r, cx + r, y + r], fill=_rgba(style.ACCENT, a), outline=None)
            d.text((cx, y), str(i + 1), font=fn, fill=_rgba(style.BG, a), anchor="mm")
            lines = _wrap(d, item["text"], f, (item.get("width", 640)) * k)
            for j, ln in enumerate(lines):
                d.text((cx + r + 22 * k + (1 - p) * 20 * k, y + j * size * 1.2), ln, font=f,
                       fill=_rgba(colr, a), anchor="lm")
            y += size * (1.2 * len(lines) + 0.9)

    stat = scene.data.get("stat")
    if stat:
        p, a = _item_alpha(scene, stat, t)
        if a > 0:
            sx, sy = stat.get("x", 800), stat.get("y", 330)
            f = style.font("black", stat.get("size", 200) * k)
            d.text(pt.P(sx, sy - (1 - p) * 20), str(stat["value"]), font=f, fill=_rgba(style.ACCENT, a), anchor="mm")
            if stat.get("label"):
                fl = style.font("semibold", 46 * k)
                for j, ln in enumerate(_wrap(d, stat["label"], fl, 1300 * k)):
                    d.text((pt.P(sx, 0)[0], pt.P(0, sy + 150)[1] + j * 58 * k), ln, font=fl,
                           fill=_rgba(style.INK, a), anchor="mm")

    if scene.data.get("end"):
        _end_card(d, scene, t, L, channel or {})

    out = img.resize((L.w, L.h), Image.LANCZOS)
    fade = _scene_fade(scene, t)
    if fade < 1:
        a = out.getchannel("A").point(lambda v: int(v * fade))
        out.putalpha(a)
    return out


def _end_card(d, scene, t, L, channel):
    end = scene.data["end"] if isinstance(scene.data["end"], dict) else {}
    p = ease((t - scene.start) / 0.6)
    cx = L.w * SS / 2
    cy = L.h * SS * (0.40 if L.w > L.h else 0.42)
    name = channel.get("name", "")
    f1 = style.font("black", (110 if L.w > L.h else 96) * SS)
    d.text((cx, cy), name.upper(), font=f1, fill=_rgba(style.INK, p), anchor="mm")
    f2 = style.font("semibold", (40 if L.w > L.h else 44) * SS)
    tag = end.get("tagline", channel.get("end_card", ""))
    d.text((cx, cy + 100 * SS), tag, font=f2, fill=_rgba(style.DIM, p), anchor="mm")
    nxt = end.get("next")
    if nxt:
        p2 = ease((t - scene.start - 0.6) / 0.6)
        f3 = style.font("bold", (50 if L.w > L.h else 52) * SS)
        label = "NEXT:  " + nxt
        tw = d.textlength(label, font=f3)
        bx, by = cx - tw / 2 - 40 * SS, cy + 190 * SS
        d.rounded_rectangle([bx, by, cx + tw / 2 + 40 * SS, by + 110 * SS], radius=18 * SS,
                            outline=_rgba(style.ACCENT, p2), width=5 * SS, fill=_rgba(style.ACCENT, p2 * 0.10))
        d.text((cx, by + 55 * SS), label, font=f3, fill=_rgba(style.ACCENT, p2), anchor="mm")
