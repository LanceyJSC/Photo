"""Runs vector sets: each scene names a set (`set: eruption`), the script names the module (`art: pompeii_vec`).

A Set holds Shots. A Shot draws its world (1920x1080 SVG units) for a time t (seconds into the scene), says
where the camera looks (cx, cy, zoom) and where a vertical Short should centre (focus x), and lists the
on-screen notes and pins for that moment. The engine frames the world, cross-fades shots and scenes, and
draws the overlay in screen space (chapter heading, notes, pins, word-timed captions), so the same set
serves the 16:9 video and the 9:16 Short. Frames are SVG, rasterised by Chromium (see raster.py).
"""
from __future__ import annotations

import importlib
import math
from dataclasses import dataclass, field
from typing import Callable

from .svg import COMMON_DEFS, Doc, H, W, clamp01, ease, esc

OUT_L = (1920, 1080)
OUT_P = (1080, 1920)
SHOT_FADE = 0.5
SCENE_FADE = 0.5
ACCENT = "#ffb347"
WARM = "#ffd6a8"


# ---------------------------------------------------------------- notes and pins
@dataclass
class Note:
    """Screen-space text. kind: title (top centre), sub (under the title), pill (top right), big (centre)."""
    text: str
    t0: float = 0.0
    kind: str = "title"
    t1: float | None = None
    color: str | None = None


@dataclass
class Pin:
    """A label pointing at a spot in the world (x, y); the label sits dx, dy screen px away."""
    x: float
    y: float
    text: str
    t0: float = 0.0
    dx: float = 0.0
    dy: float = -120.0
    color: str | None = None
    t1: float | None = None


@dataclass
class Shot:
    start: float
    draw: Callable                                   # (doc, t) -> None, draws the world
    camera: Callable | None = None                   # t -> (cx, cy, zoom)
    focus: Callable | None = None                    # t -> x to centre a vertical crop on
    ui: Callable | None = None                       # t -> [Note | Pin]


class Set:
    thumb: tuple | None = None       # (t, (cx, cy, zoom)) for the thumbnail

    def __init__(self, scene, script=None):
        self.scene = scene
        self.script = script
        self.dur = max(0.1, scene.end - scene.start)
        self.cues = [ln.start - scene.start for ln in scene.lines]
        self.lens = [ln.dur for ln in scene.lines]
        self.shots: list[Shot] = []
        self.build()
        if not self.shots:
            raise ValueError(f"set {type(self).__name__} has no shots")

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

    def line_t(self, line):
        return self.cues[line] if line < len(self.cues) else self.dur

    def build(self):
        raise NotImplementedError


_BY_MODULE: dict[tuple[str, str], type] = {}


def register(name):
    def deco(cls):
        _BY_MODULE[(cls.__module__.rsplit(".", 1)[-1], name)] = cls
        return cls
    return deco


def set_class(module: str, name: str) -> type:
    importlib.import_module(f"explainer.vector.{module}")
    if (module, name) not in _BY_MODULE:
        raise KeyError(f"unknown vector set {name!r} in {module!r}")
    return _BY_MODULE[(module, name)]


# ---------------------------------------------------------------- framing
def lerp_cam(a, b, u):
    return tuple(p + (q - p) * u for p, q in zip(a, b))


def view_box(cam, portrait, focus=None):
    """World rectangle (x0, y0, w, h) the screen shows."""
    cx, cy, z = cam if cam else (W / 2, H / 2, 1.0)
    z = max(1.0, z)
    w, h = W / z, H / z
    x0 = min(max(0.0, cx - w / 2), W - w)
    y0 = min(max(0.0, cy - h / 2), H - h)
    if portrait:
        pw = h * 9 / 16
        fx = cx if focus is None else focus
        px = min(max(fx - pw / 2, x0), x0 + w - pw)
        return (px, y0, pw, h)
    return (x0, y0, w, h)


def transform(box, out):
    x0, y0, w, h = box
    k = out[1] / h
    return f"scale({k:.5f}) translate({-x0:.2f},{-y0:.2f})", k


# ---------------------------------------------------------------- text measuring (Inter, approximate)
_NARROW = set("iljtf.,:;'!|I1 ")
_WIDE = set("MWmw@%")


_FONTS = {400: "Regular", 500: "Medium", 600: "SemiBold", 700: "Bold", 800: "ExtraBold", 900: "Black"}
_METRICS: dict = {}


def _metrics(weight):
    """Advance widths (in em) of the installed Inter, so text boxes fit what Chromium draws."""
    w = min(_FONTS, key=lambda k: abs(k - weight))
    if w not in _METRICS:
        try:
            from fontTools.ttLib import TTFont
            f = TTFont(f"/usr/share/fonts/opentype/inter/Inter-{_FONTS[w]}.otf")
            cm, hm, u = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
            _METRICS[w] = {chr(c): hm[g][0] / u for c, g in cm.items() if c < 0x2200}
        except Exception:
            _METRICS[w] = None
    return _METRICS[w]


def text_w(s, size, weight=700):
    m = _metrics(weight)
    if m:
        return sum(m.get(ch, 0.6) for ch in s) * size
    tot = 0.0
    for ch in s:
        if ch in _NARROW:
            tot += 0.30
        elif ch in _WIDE:
            tot += 0.88
        elif ch.isupper() or ch.isdigit():
            tot += 0.68
        else:
            tot += 0.56
    return tot * size * (1.04 if weight >= 800 else 1.0)


# ---------------------------------------------------------------- overlay
def _appear(t, t0, t1=None, d=0.35):
    a = ease((t - t0) / d)
    if t1 is not None:
        a *= 1 - ease((t - t1) / d)
    return a


def chapter_number(script, scene):
    n = 0
    for s in script.scenes:
        if s.data.get("chapter") and s.data.get("heading", True) is not False and not s.data.get("end"):
            n += 1
        if s is scene:
            return n
    return n


def heading(d: Doc, script, scene, tl, portrait, out):
    h = scene.heading
    if not h or scene.data.get("end"):
        return
    num = chapter_number(script, scene)
    a = _appear(tl, 0.2, 5.5 if portrait else None, 0.4)
    if a <= 0.01:
        return
    dy = 12 * (1 - a)
    if portrait:
        cx = out[0] / 2
        with d.g(f"translate(0,{dy:.1f})", a):
            d.text(cx, 236, f"CHAPTER {num}", 26, WARM, 600, extra='letter-spacing="5" filter="url(#shadow)"')
            d.text(cx, 300, h, 56, "#fff", 800, extra='filter="url(#shadow)"')
            d.rect(cx - 40, 322, 80, 6, "#ff8a3d", 'rx="3"')
    else:
        with d.g(f"translate(0,{dy:.1f})", a):
            d.rect(72, 66, 8, 72, "#ff8a3d", 'rx="2"')
            d.text(100, 88, f"CHAPTER {num}", 20, WARM, 600, "start", 'letter-spacing="4"')
            d.text(100, 132, h, 42, "#fff", 800, "start", 'filter="url(#shadow)"')


def box_text(d, cx, y, s, size, fill, weight=800, pad=(26, 14), bg="#120e0c", bga=0.62, anchor="middle"):
    tw = text_w(s, size, weight)
    bw, bh = tw + 2 * pad[0], size + 2 * pad[1]
    x0 = cx - bw / 2 if anchor == "middle" else cx - pad[0] if anchor == "start" else cx - bw + pad[0]
    d.rect(x0, y - bh / 2, bw, bh, bg, f'rx="{bh * 0.28:.1f}" opacity="{bga}"')
    d.text(cx, y + size * 0.36, s, size, fill, weight, anchor)
    return x0, y - bh / 2, bw, bh


def notes(d: Doc, items, t, portrait, out, script_scene_has_heading):
    titles = [n for n in items if isinstance(n, Note) and n.kind in ("title", "sub")
              and _appear(t, n.t0, n.t1) > 0.01]
    ow, oh = out
    if portrait:
        pill_on = any(isinstance(n, Note) and n.kind == "pill" and _appear(t, n.t0, n.t1) > 0.01 for n in items)
        y = 475 if script_scene_has_heading else (350 if pill_on else 300)
        cx = ow / 2
    else:
        y = 104
        cx = ow / 2 + 60
    for n in titles:
        a = _appear(t, n.t0, n.t1)
        if a <= 0.01:
            continue
        big = n.kind == "title"
        size = (52 if big else 36) if portrait else (40 if big else 28)
        fill = n.color or ("#fff" if big else WARM)
        s = n.text
        # long notes on a Short wrap onto two rows
        rows = [s]
        if portrait and text_w(s, size, 800) > ow - 120 and " " in s:
            ws = s.split()
            best = min(range(1, len(ws)), key=lambda i: abs(len(" ".join(ws[:i])) - len(" ".join(ws[i:]))))
            rows = [" ".join(ws[:best]), " ".join(ws[best:])]
        with d.g(f"translate(0,{10 * (1 - a):.1f})", a):
            for r in rows:
                box_text(d, cx, y, r, size, fill, 800 if big else 700)
                y += size + (30 if portrait else 24)
        y += 8
    ends = [n for n in items if isinstance(n, Note) and n.kind.startswith("end_")]
    for n in ends:
        a = _appear(t, n.t0, n.t1, 0.6)
        if a <= 0.01:
            continue
        yy = {"end_name": 0.36, "end_tag": 0.47, "end_next": 0.60}[n.kind] * oh
        dy = 16 * (1 - a)
        with d.g(f"translate(0,{dy:.1f})", a):
            if n.kind == "end_name":
                size = 104 if not portrait else 84
                rows = [n.text] if text_w(n.text, size, 900) < ow - 100 else n.text.split(" ", 1)
                for j, r in enumerate(rows):
                    d.text(ow / 2, yy + j * size * 1.05 - (len(rows) - 1) * size * 0.5, r, size, "#fff", 900, "middle",
                           'filter="url(#shadow)" letter-spacing="2"')
            elif n.kind == "end_tag":
                d.text(ow / 2, yy + (40 if portrait else 0), n.text, 40 if portrait else 36, WARM, 600, "middle", 'letter-spacing="3"')
            else:
                box_text(d, ow / 2, yy + (40 if portrait else 0), n.text, 40 if portrait else 32, "#fff", 800,
                         pad=(34, 18), bg="#ff8a3d", bga=0.95)
    for n in items:
        if not isinstance(n, Note) or n.kind not in ("pill", "big"):
            continue
        a = _appear(t, n.t0, n.t1)
        if a <= 0.01:
            continue
        if n.kind == "pill":
            size = 40 if portrait else 26
            x = ow - (60 if portrait else 72)
            yy = ((372 if script_scene_has_heading else 250) if portrait else 94)
            tw = text_w(n.text, size, 700)
            with d.g("", a):
                d.rect(x - tw - 52, yy - size * 0.5 - 16, tw + 52, size + 32, "#000",
                       f'rx="{(size + 32) / 2:.0f}" opacity="0.42"')
                d.text(x - 26, yy + size * 0.36, n.text, size, n.color or "#fff", 700, "end")
        else:
            size = 84 if portrait else 92
            yy = oh * (0.40 if portrait else 0.44)
            k = 0.9 + 0.1 * a
            with d.g(f"translate({ow / 2:.1f},{yy:.1f}) scale({k:.3f})", a):
                d.text(0, size * 0.35, n.text, size, n.color or "#fff", 900, "middle",
                       'filter="url(#shadow)" letter-spacing="1"')


def pins(d: Doc, items, t, xf, out):
    (k, x0, y0) = xf
    ow, oh = out
    for p in items:
        if not isinstance(p, Pin):
            continue
        a = _appear(t, p.t0, p.t1)
        if a <= 0.01:
            continue
        sx, sy = (p.x - x0) * k, (p.y - y0) * k
        size = 30 if ow < oh else 24
        tw = text_w(p.text, size, 800) + 40
        lx = min(max(sx + p.dx, tw / 2 + 24), ow - tw / 2 - 24)
        ly = min(max(sy + p.dy, 60), oh - 60)
        grow = ease((t - p.t0) / 0.4)
        ex = sx + (lx - sx) * grow
        ey = sy + (ly - sy) * grow
        with d.g("", a):
            d.line(sx, sy, ex, ey + (18 if ly < sy else -18) * grow, "#fff", 3, 'stroke-linecap="round" opacity="0.9"')
            d.circle(sx, sy, 7, "#fff")
            d.circle(sx, sy, 4, p.color or ACCENT)
            if grow > 0.6:
                box_text(d, lx, ly, p.text, size, p.color or "#fff", 800, pad=(20, 10), bga=0.7)


def caption(d: Doc, chunk, t, portrait, out):
    if chunk is None:
        return
    ow, oh = out
    size = 58 if portrait else 34
    words = [w.text for w in chunk.words]
    sp = text_w(" ", size, 800) + size * 0.06
    widths = [text_w(x, size, 800) for x in words]
    maxw = ow - (140 if portrait else 500)
    rows, cur, cw = [], [], 0.0
    for i, wd in enumerate(widths):
        if cur and cw + sp + wd > maxw:
            rows.append(cur)
            cur, cw = [], 0.0
        cur.append(i)
        cw += (sp if len(cur) > 1 else 0) + wd
    rows.append(cur)
    lh = size * 1.25
    cy = oh * 0.66 if portrait else oh - 58
    y = cy - lh * (len(rows) - 1) / 2
    width = max(sum(widths[i] for i in r) + sp * (len(r) - 1) for r in rows)
    pad = 28 if portrait else 22
    d.rect(ow / 2 - width / 2 - pad, y - lh / 2 - 8, width + 2 * pad, lh * len(rows) + 16, "#120e0c",
           f'rx="{14 if portrait else 12}" opacity="0.72"')
    for r in rows:
        total = sum(widths[i] for i in r) + sp * (len(r) - 1)
        x = ow / 2 - total / 2
        for i in r:
            wd = chunk.words[i]
            on = wd.start <= t < wd.end
            d.text(x, y + size * 0.36, wd.text, size, ACCENT if on else "#fff", 800, "start")
            x += widths[i] + sp
        y += lh


# ---------------------------------------------------------------- the frame
def scene_set(script, scene, cache):
    key = ("set", id(scene))
    st = cache.get(key)
    if st is None:
        name = scene.data.get("set") or ("end" if scene.data.get("end") else None)
        if not name:
            raise ValueError(f"scene {scene.index + 1} has no `set` (needed for look: vector)")
        st = set_class(script.data.get("art"), name)(scene, script)
        cache[key] = st
    return st


def shot_at(st: Set, t):
    idx = 0
    for i, sh in enumerate(st.shots):
        if sh.start <= t:
            idx = i
    return idx


def world(defs, st: Set, idx, t, portrait, out, prefix, opacity=None):
    sh = st.shots[idx]
    doc = Doc(prefix)
    doc.portrait = portrait
    sh.draw(doc, t)
    cam = sh.camera(t) if sh.camera else None
    foc = sh.focus(t) if sh.focus else None
    box = view_box(cam, portrait, foc)
    tf, k = transform(box, out)
    defs.extend(doc.defs)
    o = f' opacity="{opacity:.3f}"' if opacity is not None else ""
    svg = f'<g transform="{tf}"{o}>{doc.body()}</g>'
    return svg, (k, box[0], box[1])


def frame_svg(script, t, portrait, cache, chunk) -> str:
    out = OUT_P if portrait else OUT_L
    ow, oh = out
    i = next((k for k, s in enumerate(script.scenes) if s.start <= t < s.end), len(script.scenes) - 1)
    scene = script.scenes[i]
    st = scene_set(script, scene, cache)
    tl = t - scene.start
    defs: list[str] = []
    parts = [f'<rect width="{ow}" height="{oh}" fill="#000"/>']
    idx = shot_at(st, tl)
    under = None
    u = 1.0
    if idx > 0 and tl - st.shots[idx].start < SHOT_FADE:
        u = ease((tl - st.shots[idx].start) / SHOT_FADE)
        under = (st, idx - 1, tl)
    elif i > 0 and tl < SCENE_FADE:
        prev = script.scenes[i - 1]
        pst = scene_set(script, prev, cache)
        pt = prev.end - prev.start - 1 / 30
        u = ease(tl / SCENE_FADE)
        under = (pst, len(pst.shots) - 1, pt)
    if under is not None:
        svg, _ = world(defs, under[0], under[1], under[2], portrait, out, "u")
        parts.append(svg)
    svg, xf = world(defs, st, idx, tl, portrait, out, "w", None if under is None else u)
    parts.append(svg)
    # film finish
    parts.append(f'<rect width="{ow}" height="{oh}" filter="url(#grain)" opacity="0.06"/>')
    ov = Doc("o")
    ov.rect(0, 0, ow, oh, ov.rad([(0.55, "#000", 0), (1, "#000", 0.4)], 0.5, 0.48, 0.78))
    if chunk is not None:     # a soft dark band behind the captions
        if portrait:
            ov.rect(0, oh * 0.66 - 260, ow, 520, ov.lin([(0, "#000", 0), (0.5, "#000", 0.28), (1, "#000", 0)]))
        else:
            ov.rect(0, oh - 170, ow, 170, ov.lin([(0, "#000", 0), (1, "#000", 0.35)]))
    items = st.shots[idx].ui(tl) if st.shots[idx].ui else []
    heading(ov, script, scene, tl, portrait, out)
    has_head = bool(scene.heading) and not scene.data.get("end") and (not portrait or tl < 6.0)
    notes(ov, items, tl, portrait, out, has_head)
    pins(ov, items, tl, xf, out)
    caption(ov, chunk, t, portrait, out)
    if i == 0 and tl < 0.6:
        ov.rect(0, 0, ow, oh, "#000", f'opacity="{1 - ease(tl / 0.6):.3f}"')
    end = script.duration
    if end - t < 0.5:
        ov.rect(0, 0, ow, oh, "#000", f'opacity="{ease((0.5 - (end - t)) / 0.5):.3f}"')
    defs.extend(ov.defs)
    parts.append(ov.body())
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{ow}" height="{oh}" viewBox="0 0 {ow} {oh}">'
            f'<defs>{COMMON_DEFS}{"".join(defs)}</defs>{"".join(parts)}</svg>')


def thumbnail_svg(script, words, channel) -> str:
    """1280x720 (rasterised at 1x): the chosen scene's moment, big words on the left."""
    scene = next((s for s in script.scenes if s.data.get("thumbnail")), script.scenes[0])
    st = scene_set(script, scene, {})
    t, cam = st.thumb or (st.dur * 0.6, None)
    idx = shot_at(st, t)
    out = (1280, 720)
    defs: list[str] = []
    sh = st.shots[idx]
    doc = Doc("t")
    sh.draw(doc, t)
    box = view_box(cam or (sh.camera(t) if sh.camera else None), False)
    tf, _ = transform(box, out)
    defs.extend(doc.defs)
    ov = Doc("o")
    ov.rect(0, 0, 1280, 720, ov.lin([(0, "#0c0908", 0.82), (0.45, "#0c0908", 0.35), (0.7, "#0c0908", 0)], 0, 0, 1, 0))
    size = 128 if max(len(x) for x in words) <= 8 else 104
    y = 360 - (len(words) - 1) * size * 0.55
    for j, wd in enumerate(words):
        c = "#ff8a3d" if j == len(words) - 1 else "#fff"
        ov.text(56, y + j * size * 1.08 + size * 0.36, wd.upper(), size, c, 900, "start",
                'stroke="#120c0a" stroke-width="10" paint-order="stroke" letter-spacing="-2"')
    ov.text(58, 64, (channel.get("name") or "").upper(), 26, WARM, 700, "start", 'letter-spacing="4"')
    defs.extend(ov.defs)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720" viewBox="0 0 1280 720">'
            f'<defs>{COMMON_DEFS}{"".join(defs)}</defs><g transform="{tf}">{doc.body()}</g>'
            f'<rect width="1280" height="720" filter="url(#grain)" opacity="0.05"/>{ov.body()}</svg>')
