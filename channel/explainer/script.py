"""Load and validate a video script (YAML), and lay it out on a timeline."""
from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

SHAPE_KINDS = {"rect", "circle", "ring", "line", "arrow", "poly", "text", "label", "spring", "wave", "arc"}
SCENE_KEYS = {
    "chapter", "heading", "say", "shapes", "big", "steps", "stat", "end", "hold", "short", "thumbnail", "note",
    "set", "sfx", "music", "whoosh",
}

# Pauses (seconds) used when laying out narration.
PAD_IN = 0.30
GAP = 0.22
PAD_OUT = 0.55


class ScriptError(ValueError):
    pass


@dataclass
class Line:
    text: str
    start: float = 0.0
    dur: float = 0.0
    audio: object = None  # numpy array once synthesized

    @property
    def end(self) -> float:
        return self.start + self.dur


@dataclass
class Scene:
    index: int
    data: dict
    lines: list[Line]
    shapes: list[dict]
    start: float = 0.0
    end: float = 0.0

    @property
    def chapter(self) -> str | None:
        return self.data.get("chapter")

    @property
    def heading(self) -> str | None:
        h = self.data.get("heading", self.data.get("chapter"))
        return None if h in (None, False) else str(h)

    def cue(self, c) -> float:
        """Absolute time of a cue. A cue is a narration line index; fractions go part-way into a line."""
        if c is None:
            return self.start
        c = float(c)
        if c < 0:
            return self.start
        i = int(c)
        frac = c - i
        if i >= len(self.lines):
            return self.end
        ln = self.lines[i]
        return ln.start + frac * ln.dur


@dataclass
class Script:
    path: Path | None
    data: dict
    scenes: list[Scene] = field(default_factory=list)
    duration: float = 0.0
    gap: float = GAP          # pause between lines (channel.yaml line_gap)

    @property
    def title(self) -> str:
        return self.data["title"]

    @property
    def slug(self) -> str:
        return self.data.get("slug") or slugify(self.title)

    def word_count(self) -> int:
        return sum(len(ln.text.split()) for s in self.scenes for ln in s.lines)

    def layout(self, durations: list[list[float]]) -> None:
        """Place every line and scene on the timeline given each line's spoken length."""
        t = 0.0
        for scene, durs in zip(self.scenes, durations):
            scene.start = t
            t += PAD_IN
            for k, (ln, d) in enumerate(zip(scene.lines, durs)):
                ln.start, ln.dur = t, d
                t += d
                if k < len(scene.lines) - 1:
                    t += self.gap + (0.12 if ln.text.rstrip().endswith(("?", "!", ".")) else 0.0)
            t += PAD_OUT + float(scene.data.get("hold", 0))
            if scene.data.get("end"):
                t = max(t, scene.start + 6.0)
            scene.end = t
        self.duration = t


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60]


def _as_lines(say) -> list[str]:
    if say is None:
        return []
    if isinstance(say, str):
        say = [say]
    out = []
    for item in say:
        item = " ".join(str(item).split())
        if item:
            out.append(item)
    return out


def _offset_points(pts, dx, dy):
    return [[p[0] + dx, p[1] + dy] for p in pts]


def expand_shape(shape: dict, where: str) -> list[dict]:
    """Validate one shape and unroll its `repeat` into concrete copies."""
    if not isinstance(shape, dict) or "kind" not in shape:
        raise ScriptError(f"{where}: every shape needs a `kind`")
    kind = shape["kind"]
    if kind not in SHAPE_KINDS:
        raise ScriptError(f"{where}: unknown kind {kind!r} (use one of {sorted(SHAPE_KINDS)})")
    need = {
        "rect": ("x", "y", "w", "h"), "circle": ("x", "y", "r"), "ring": ("x", "y", "r"),
        "line": ("points",), "arrow": ("points",), "poly": ("points",), "text": ("x", "y", "text"),
        "label": ("x", "y", "text"), "spring": ("x", "y1", "y2"), "wave": ("x1", "y1", "x2", "y2"),
        "arc": ("x", "y", "r", "start", "end"),
    }[kind]
    missing = [k for k in need if k not in shape]
    if missing:
        raise ScriptError(f"{where}: {kind} is missing {', '.join(missing)}")
    rep = shape.get("repeat")
    if not rep:
        return [shape]
    n = int(rep.get("n", 1))
    dx, dy = float(rep.get("dx", 0)), float(rep.get("dy", 0))
    n2 = int(rep.get("n2", 1))
    dx2, dy2 = float(rep.get("dx2", 0)), float(rep.get("dy2", 0))
    stagger = float(rep.get("stagger", 0))
    out = []
    k = 0
    for j in range(n2):
        for i in range(n):
            c = copy.deepcopy(shape)
            c.pop("repeat", None)
            ox, oy = i * dx + j * dx2, i * dy + j * dy2
            for kx, ky in (("x", "y"), ("x1", "y1"), ("x2", "y2")):
                if kx in c:
                    c[kx] = c[kx] + ox
                if ky in c:
                    c[ky] = c[ky] + oy
            if "points" in c:
                c["points"] = _offset_points(c["points"], ox, oy)
            if "to" in c:
                c["to"] = [c["to"][0] + ox, c["to"][1] + oy]
            c["delay"] = float(c.get("delay", 0)) + k * stagger
            out.append(c)
            k += 1
    return out


def load_script(path_or_text, *, from_text: bool = False) -> Script:
    if from_text:
        data = yaml.safe_load(path_or_text)
        path = None
    else:
        path = Path(path_or_text)
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ScriptError("script must be a YAML mapping")
    for key in ("title", "scenes"):
        if key not in data:
            raise ScriptError(f"script is missing `{key}`")
    if not isinstance(data["scenes"], list) or not data["scenes"]:
        raise ScriptError("`scenes` must be a non-empty list")
    script = Script(path=path, data=data)
    for i, sd in enumerate(data["scenes"]):
        where = f"scene {i + 1}"
        if not isinstance(sd, dict):
            raise ScriptError(f"{where}: must be a mapping")
        unknown = set(sd) - SCENE_KEYS
        if unknown:
            raise ScriptError(f"{where}: unknown keys {sorted(unknown)}")
        lines = [Line(t) for t in _as_lines(sd.get("say"))]
        if not lines and not sd.get("end") and not sd.get("hold"):
            raise ScriptError(f"{where}: needs `say` lines (or `hold` seconds)")
        shapes = []
        for j, sh in enumerate(sd.get("shapes") or []):
            shapes.extend(expand_shape(sh, f"{where}, shape {j + 1}"))
        for j, sh in enumerate(shapes):
            for key in ("at", "until"):
                v = sh.get(key)
                if v is not None and float(v) > len(lines) + 0.001:
                    raise ScriptError(f"{where}, shape {j + 1}: {key}={v} is past the scene's {len(lines)} lines")
        script.scenes.append(Scene(index=i, data=sd, lines=lines, shapes=shapes))
    return script


def estimate_durations(script: Script, wpm: float = 158.0) -> list[list[float]]:
    """Spoken length without running TTS (used for previews and tests)."""
    return [[max(0.8, len(ln.text.split()) / wpm * 60.0) for ln in s.lines] for s in script.scenes]
