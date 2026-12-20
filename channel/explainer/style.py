"""Colours, fonts and per-aspect layouts for the blueprint look."""
from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

BG = (10, 24, 42)
GRID = (20, 42, 68)
GRID_MAJOR = (27, 54, 86)
INK = (238, 230, 212)
DIM = (128, 150, 172)
ACCENT = (255, 178, 52)
RED = (255, 99, 84)
CYAN = (112, 205, 232)
GREEN = (120, 214, 140)

COLORS = {"ink": INK, "dim": DIM, "accent": ACCENT, "red": RED, "cyan": CYAN, "green": GREEN, "bg": BG}

# Virtual canvas every diagram is authored in.
CANVAS_W, CANVAS_H = 1600, 800

_FONT_DIRS = [
    "/usr/share/fonts/opentype/inter",
    "/usr/share/fonts/truetype/inter",
    "/Library/Fonts",
    os.path.expanduser("~/Library/Fonts"),
    "C:/Windows/Fonts",
    "/usr/share/fonts/truetype/dejavu",
]
_FONT_FILES = {
    "regular": ["Inter-Regular.otf", "Inter-Regular.ttf", "Arial.ttf", "arial.ttf", "DejaVuSans.ttf"],
    "medium": ["Inter-Medium.otf", "Inter-Medium.ttf", "Arial.ttf", "arial.ttf", "DejaVuSans.ttf"],
    "semibold": ["Inter-SemiBold.otf", "Inter-SemiBold.ttf", "Arial Bold.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"],
    "bold": ["InterDisplay-Bold.otf", "Inter-Bold.otf", "Inter-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"],
    "black": ["InterDisplay-Black.otf", "Inter-Black.otf", "InterDisplay-ExtraBold.otf", "Arial Black.ttf", "ariblk.ttf", "DejaVuSans-Bold.ttf"],
}


@lru_cache(maxsize=None)
def _font_path(weight: str) -> str | None:
    env = os.environ.get(f"EXPLAINER_FONT_{weight.upper()}")
    if env and os.path.exists(env):
        return env
    for name in _FONT_FILES[weight]:
        for d in _FONT_DIRS:
            p = os.path.join(d, name)
            if os.path.exists(p):
                return p
    return None


@lru_cache(maxsize=512)
def font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    size = max(6, int(round(size)))
    path = _font_path(weight)
    if path:
        return ImageFont.truetype(path, size)
    return ImageFont.load_default(size)


def color(name_or_rgb, default=INK):
    if name_or_rgb is None:
        return default
    if isinstance(name_or_rgb, str):
        if name_or_rgb.startswith("#") and len(name_or_rgb) == 7:
            return tuple(int(name_or_rgb[i:i + 2], 16) for i in (1, 3, 5))
        return COLORS.get(name_or_rgb, default)
    return tuple(name_or_rgb)


@dataclass(frozen=True)
class Layout:
    """Where everything goes for one output aspect."""
    name: str
    w: int
    h: int
    scale: float        # canvas units -> pixels
    ox: float           # canvas origin in pixels
    oy: float
    caption_y: int      # vertical centre of the caption block
    caption_size: int
    caption_width: int
    heading_xy: tuple[int, int]
    heading_size: int
    heading_center: bool

    def to_px(self, x: float, y: float, ss: int = 1) -> tuple[float, float]:
        return ((self.ox + x * self.scale) * ss, (self.oy + y * self.scale) * ss)


LANDSCAPE = Layout("16x9", 1920, 1080, 0.95, 200, 128, 985, 54, 1500, (84, 74), 34, False)
PORTRAIT = Layout("9x16", 1080, 1920, 0.64, 28, 560, 1390, 64, 960, (540, 430), 46, True)


@lru_cache(maxsize=4)
def background(w: int, h: int, step: int = 40) -> Image.Image:
    """Navy blueprint paper: fine grid, heavier every 5th line, soft vignette."""
    img = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(img)
    for i, x in enumerate(range(0, w + 1, step)):
        d.line([(x, 0), (x, h)], fill=GRID_MAJOR if i % 5 == 0 else GRID, width=1)
    for i, y in enumerate(range(0, h + 1, step)):
        d.line([(0, y), (w, y)], fill=GRID_MAJOR if i % 5 == 0 else GRID, width=1)
    # vignette: darken edges
    import numpy as np
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    k = np.clip(1.0 - 0.38 * np.clip(r - 0.55, 0, None), 0.55, 1.0)
    arr = (np.asarray(img).astype(np.float32) * k[..., None]).clip(0, 255).astype("uint8")
    return Image.fromarray(arr)
