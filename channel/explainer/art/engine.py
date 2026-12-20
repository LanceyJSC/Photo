"""Runs art sets: picks the shot, frames it with the camera, dissolves between shots and scenes, and
draws the overlay (chapter heading, word-timed captions, set UI).

A scene in the script names its set (`set: haul`); the script names the module that holds the sets
(`art: pyramids`). Each set is a class with a list of Shots. A Shot draws the native 480x270 frame
for a time t (seconds into the scene) and says where the camera looks.
"""
from __future__ import annotations

import importlib
from dataclasses import dataclass, field
from typing import Callable

import numpy as np
from PIL import Image

from .. import pixelfont as pf
from .core import BY, UP, H, W, C, bayer_grid, clamp01, ease

OUT_L = (W * UP, H * UP)          # 1920 x 1080
OUT_P = (1080, 1920)
PW, PH = 270, 480                 # native portrait overlay grid
SHOT_FADE = 0.4
SCENE_FADE = 0.45


def rgba(name, a=255):
    return tuple(int(v) for v in C[name]) + (a,)


@dataclass
class Shot:
    start: float
    draw: Callable[[float], np.ndarray]
    camera: Callable[[float], tuple] = None     # -> (x0, y0, x1, y1) in native px
    focus: Callable[[float], float] = None      # -> x (native px) to centre a vertical crop on


class Set:
    """Base class for an animated scene. Subclasses fill self.shots in build()."""
    thumb: tuple | None = None   # (t, (x0, y0, x1, y1)) for the thumbnail, box 16:9

    def __init__(self, scene, script=None):
        self.scene = scene
        self.script = script
        self.dur = max(0.1, scene.end - scene.start)
        self.cues = [ln.start - scene.start for ln in scene.lines]
        self.lens = [ln.dur for ln in scene.lines]
        self.rng = np.random.default_rng(abs(hash(type(self).__name__)) % (1 << 31))
        self.shots: list[Shot] = []
        self.build()
        if not self.shots:
            raise ValueError(f"set {type(self).__name__} has no shots")

    def cue(self, c: float) -> float:
        """Seconds into the scene of a narration cue (line index; fractions go part-way in)."""
        i = int(c)
        if i >= len(self.cues):
            return self.dur
        return self.cues[i] + (c - i) * self.lens[i]

    def word_time(self, line: int, word: str, nth: int = 0) -> float:
        """Seconds into the scene when `word` is spoken in narration line `line` (caption timing)."""
        from ..captions import line_chunks
        if line >= len(self.scene.lines):
            return self.dur
        ln = self.scene.lines[line]
        words = [w for c in line_chunks(ln.text, ln.start - self.scene.start, ln.dur) for w in c.words]
        hits = [w for w in words if w.text.lower().strip(".,;:!?\"'()").startswith(word.lower())]
        return hits[nth].start if len(hits) > nth else self.cue(line)

    def build(self):
        raise NotImplementedError

    def ui(self, ov: Image.Image, t: float, portrait: bool) -> None:
        """Draw unzoomed overlay items (labels, counters) on the native-size RGBA overlay."""


_REGISTRY: dict[str, type] = {}
_BY_MODULE: dict[tuple[str, str], type] = {}    # (module, name): a video's own set wins over a same-named one


def register(name):
    def deco(cls):
        _REGISTRY[name] = cls
        _BY_MODULE[(cls.__module__.rsplit(".", 1)[-1], name)] = cls
        return cls
    return deco


def set_class(module: str, name: str) -> type:
    importlib.import_module(f"explainer.art.{module}")
    from . import common  # noqa: F401  (generic sets such as the end card)
    for key in ((module, name), ("common", name)):
        if key in _BY_MODULE:
            return _BY_MODULE[key]
    if name not in _REGISTRY:
        raise KeyError(f"unknown art set {name!r} (module {module!r})")
    return _REGISTRY[name]


# ---------------------------------------------------------------- framing
def full_box(t=0):
    return (0.0, 0.0, float(W), float(H))


def zoom_box(cx, cy, z):
    w, h = W / z, H / z
    x0 = min(max(0.0, cx - w / 2), W - w)
    y0 = min(max(0.0, cy - h / 2), H - h)
    return (x0, y0, x0 + w, y0 + h)


def lerp_box(a, b, u):
    return tuple(p + (q - p) * u for p, q in zip(a, b))


def portrait_box(box, fx):
    x0, y0, x1, y1 = box
    h = y1 - y0
    w = h * 9 / 16
    cx = min(max(fx, x0 + w / 2), x1 - w / 2)
    return (cx - w / 2, y0, cx + w / 2, y1)


def shot_image(shot: Shot, t: float, portrait: bool) -> Image.Image:
    arr = shot.draw(t)
    box = shot.camera(t) if shot.camera else full_box()
    size = OUT_P if portrait else OUT_L
    if portrait:
        fx = shot.focus(t) if shot.focus else (box[0] + box[2]) / 2
        box = portrait_box(box, fx)
    return Image.fromarray(arr).resize(size, Image.NEAREST, box=box)


def _dither_mask(size, u, grain):
    w, h = size
    by = bayer_grid(h // grain + 1, w // grain + 1)
    m = np.repeat(np.repeat(by < u, grain, 0), grain, 1)[:h, :w]
    return m


def dissolve_img(a: Image.Image, b: Image.Image, u: float, grain=UP * 2) -> Image.Image:
    m = _dither_mask(a.size, u, grain)
    out = np.asarray(a).copy()
    out[m] = np.asarray(b)[m]
    return Image.fromarray(out)


def set_frame(st: Set, t: float, portrait: bool) -> Image.Image:
    idx = 0
    for i, sh in enumerate(st.shots):
        if sh.start <= t:
            idx = i
    img = shot_image(st.shots[idx], t, portrait)
    if idx > 0:
        u = (t - st.shots[idx].start) / SHOT_FADE
        if u < 1:
            prev = shot_image(st.shots[idx - 1], t, portrait)
            img = dissolve_img(prev, img, ease(u))
    return img


# ---------------------------------------------------------------- overlay
def _band(size, rows):
    w, h = size
    m = np.ones((h, w), np.float32)
    y0, y1 = rows
    by = bayer_grid(h, w)
    m[y0:y1] = np.where(by[y0:y1] < 0.5, 0.45, 0.7)
    return m


_BANDS = {}


def band_mult(portrait: bool) -> np.ndarray:
    key = portrait
    if key not in _BANDS:
        if portrait:
            m = _band((PW, PH), (280, 322))
        else:
            m = _band((W, H), (248, H))
        _BANDS[key] = np.repeat(np.repeat(m, UP, 0), UP, 1)[..., None]
    return _BANDS[key]


def text(ov, x, y, s, color="white", k=2, anchor="lt", outline="cap"):
    c = rgba(color) if isinstance(color, str) else color
    o = rgba(outline) if outline else None
    return pf.draw_text(ov, x, y, s, c, k, anchor, o)


def label(ov, x, y, s, color="white", k=1, anchor="mm", box="ui", border="accent", pad=3):
    """A small boxed label (pixel UI panel)."""
    from PIL import ImageDraw
    w, h = pf.text_width(s, k), pf.line_height(k)
    ax, ay = anchor[0], anchor[1]
    x0 = x - (w / 2 if ax == "m" else w if ax == "r" else 0) - pad
    y0 = y - (h / 2 if ay == "m" else h if ay == "b" else 0) - pad
    x1, y1 = x0 + w + 2 * pad, y0 + h + 2 * pad
    d = ImageDraw.Draw(ov)
    d.rectangle([x0 + 1, y0 + 1, x1 + 1, y1 + 1], fill=rgba("cap"))
    d.rectangle([x0, y0, x1, y1], fill=rgba(box), outline=rgba(border))
    pf.draw_text(ov, x0 + pad + 1, y0 + pad + 1, s, rgba(color), k, "lt")
    return x0, y0, x1, y1


def typed(s, t, rate=26):
    return s[: max(0, int(t * rate))]


def heading(ov, scene, t, portrait):
    h = scene.heading
    if not h or scene.data.get("end"):
        return
    h = h.upper()
    t_in, t_out = 0.25, 5.2
    if t < t_in:
        return
    n = len(h) if t < t_out else max(0, len(h) - int((t - t_out) * 40))
    s = h[: min(n, int((t - t_in) * 26))]
    if not s:
        return
    k = 2
    if portrait:
        text(ov, PW / 2, 62, s, "accent", k, "mt")
    else:
        text(ov, 10, 10, s, "accent", k, "lt")
        if len(s) < len(h) and t < t_out and int(t * 6) % 2:
            text(ov, 10 + pf.text_width(s, k) + 3, 10, "#", "white", k, "lt", None)


def caption(ov, chunk, t, portrait):
    if chunk is None:
        return
    k = 2
    words = [w.text.upper() for w in chunk.words]
    space = 3 * k
    widths = [pf.text_width(w, k) for w in words]
    maxw = 250 if portrait else 460
    rows, cur, cw = [], [], 0
    for i, w in enumerate(widths):
        if cur and cw + space + w > maxw:
            rows.append(cur)
            cur, cw = [], 0
        cur.append(i)
        cw += (space if len(cur) > 1 else 0) + w
    rows.append(cur)
    lh = pf.line_height(k) + 3 * k
    cy = 301 if portrait else 259
    width = PW if portrait else W
    y = cy - lh * (len(rows) - 1) / 2
    pop = 1 if t - chunk.start < 0.07 else 0
    for row in rows:
        total = sum(widths[i] for i in row) + space * (len(row) - 1)
        x = width / 2 - total / 2
        for i in row:
            w = chunk.words[i]
            on = w.start <= t < w.end
            text(ov, x, y - pop, words[i], "accent" if on else "white", k, "lm")
            x += widths[i] + space
        y += lh


# ---------------------------------------------------------------- the frame
def scene_set(script, scene, cache):
    key = ("set", id(scene))
    st = cache.get(key)
    if st is None:
        name = scene.data.get("set") or ("end" if scene.data.get("end") else None)
        if not name:
            raise ValueError(f"scene {scene.index + 1} has no `set` (needed for look: art)")
        module = script.data.get("art", "common")
        st = set_class(module, name)(scene, script)
        cache[key] = st
    return st


def frame(script, t, portrait, cache, chunk) -> Image.Image:
    i = next((k for k, s in enumerate(script.scenes) if s.start <= t < s.end), len(script.scenes) - 1)
    scene = script.scenes[i]
    st = scene_set(script, scene, cache)
    tl = t - scene.start
    img = set_frame(st, tl, portrait)
    if i > 0 and tl < SCENE_FADE:
        prev = script.scenes[i - 1]
        key = ("last", id(prev), portrait)
        last = cache.get(key)
        if last is None:
            pst = scene_set(script, prev, cache)
            last = set_frame(pst, prev.end - prev.start - 1 / 30, portrait)
            cache[key] = last
        img = dissolve_img(last, img, ease(tl / SCENE_FADE))
    arr = (np.asarray(img).astype(np.float32) * band_mult(portrait)).astype(np.uint8) \
        if chunk is not None else np.asarray(img)
    if i == 0 and tl < 0.6:
        m = _dither_mask(img.size, tl / 0.6, UP * 2)
        arr = arr * m[..., None].astype(np.uint8)
    img = Image.fromarray(arr)
    ov = Image.new("RGBA", (PW, PH) if portrait else (W, H), (0, 0, 0, 0))
    st.ui(ov, tl, portrait)
    heading(ov, scene, tl, portrait)
    caption(ov, chunk, t, portrait)
    ov = ov.resize(img.size, Image.NEAREST)
    img.paste(ov, (0, 0), ov)
    return img


def thumbnail(script, out_png, words):
    scene = next((s for s in script.scenes if s.data.get("thumbnail")), script.scenes[0])
    st = scene_set(script, scene, {})
    spec = st.thumb or (st.dur * 0.6, (80.0, 45.0, 400.0, 225.0))
    t, box = spec[0], spec[1]
    text_y = spec[2] if len(spec) > 2 else 90
    idx = max(i for i, sh in enumerate(st.shots) if sh.start <= t)
    arr = st.shots[idx].draw(t)
    img = Image.fromarray(arr).crop(tuple(int(v) for v in box)).resize((320, 180), Image.NEAREST)
    k = 3 if max(len(w) for w in words) <= 8 else 2
    lh = pf.line_height(k) * 1.45
    y = text_y - (len(words) - 1) * lh / 2
    for j, wd in enumerate(words):
        c = rgba("accent") if j == len(words) - 1 else rgba("white")
        pf.draw_text(img, 12, y + j * lh, wd.upper(), c[:3], k, "lm", rgba("cap")[:3])
    img.resize((1280, 720), Image.NEAREST).save(out_png)
