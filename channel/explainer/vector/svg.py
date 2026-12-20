"""A tiny SVG writer for the vector look. Every shape in the vector videos is written by hand through this."""
from __future__ import annotations

import math
from contextlib import contextmanager

W, H = 1920, 1080          # the world every view is drawn in (CSS px; rasterised at 2x for 4K)

# Shared filters, defined once per frame by the engine.
COMMON_DEFS = (
    '<filter id="blur2"><feGaussianBlur stdDeviation="2"/></filter>'
    '<filter id="blur3"><feGaussianBlur stdDeviation="3"/></filter>'
    '<filter id="blur8" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="8"/></filter>'
    '<filter id="blur20" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="20"/></filter>'
    '<filter id="blur40" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="40"/></filter>'
    '<filter id="grain"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="7"/>'
    '<feColorMatrix values="0 0 0 0 0.5  0 0 0 0 0.45  0 0 0 0 0.4  0 0 0 0.9 0"/></filter>'
    '<filter id="shadow" x="-20%" y="-20%" width="140%" height="160%"><feDropShadow dx="0" dy="4" stdDeviation="6" '
    'flood-color="#000" flood-opacity="0.45"/></filter>'
)


class Doc:
    """Collects shapes and defs. `prefix` keeps ids unique when two shots share one frame (cross-fades)."""

    def __init__(self, prefix="v"):
        self.out: list[str] = []
        self.defs: list[str] = []
        self.prefix = prefix
        self._n = 0

    def nid(self, p="g"):
        self._n += 1
        return f"{self.prefix}{p}{self._n}"

    def add(self, s: str):
        self.out.append(s)

    def body(self) -> str:
        return "".join(self.out)

    # ---------------------------------------------------------------- paints
    def lin(self, stops, x1=0, y1=0, x2=0, y2=1, units=None):
        i = self.nid("l")
        st = "".join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in stops)
        u = f' gradientUnits="{units}"' if units else ""
        self.defs.append(f'<linearGradient id="{i}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"{u}>{st}</linearGradient>')
        return f"url(#{i})"

    def rad(self, stops, cx=0.5, cy=0.5, r=0.5, units=None):
        i = self.nid("r")
        st = "".join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in stops)
        u = f' gradientUnits="{units}"' if units else ""
        self.defs.append(f'<radialGradient id="{i}" cx="{cx}" cy="{cy}" r="{r}"{u}>{st}</radialGradient>')
        return f"url(#{i})"

    def clip(self, inner: str) -> str:
        i = self.nid("c")
        self.defs.append(f'<clipPath id="{i}">{inner}</clipPath>')
        return f"url(#{i})"

    # ---------------------------------------------------------------- shapes
    def poly(self, pts, fill, extra=""):
        self.add(f'<path d="{path(pts)}" fill="{fill}" {extra}/>')

    def rect(self, x, y, w, h, fill, extra=""):
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" {extra}/>')

    def circle(self, x, y, r, fill, extra=""):
        self.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{fill}" {extra}/>')

    def ellipse(self, x, y, rx, ry, fill, extra=""):
        self.add(f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{fill}" {extra}/>')

    def line(self, x1, y1, x2, y2, stroke, w=2, extra=""):
        self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" '
                 f'stroke-width="{w}" {extra}/>')

    def text(self, x, y, s, size=30, fill="#fff", weight=700, anchor="middle", extra=""):
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="Inter, sans-serif" font-size="{size}" '
                 f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" {extra}>{esc(s)}</text>')

    @contextmanager
    def g(self, transform="", opacity=None, extra=""):
        a = f' transform="{transform}"' if transform else ""
        o = f' opacity="{opacity:.3f}"' if opacity is not None else ""
        self.add(f"<g{a}{o} {extra}>")
        yield
        self.add("</g>")


def path(pts, close=True):
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    return d + (" Z" if close else "")


def smooth(pts, close=True, k=0.5):
    """A smooth closed (or open) curve through the points (Catmull-Rom as cubic Beziers)."""
    n = len(pts)
    if n < 3:
        return path(pts, close)
    P = pts + pts[:2] if close else [pts[0]] + pts + [pts[-1]]
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    rng = range(n) if close else range(n - 1)
    for i in rng:
        if close:
            p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        else:
            p0, p1, p2, p3 = P[i], P[i + 1], P[i + 2], P[i + 3]
        c1 = (p1[0] + (p2[0] - p0[0]) * k / 3, p1[1] + (p2[1] - p0[1]) * k / 3)
        c2 = (p2[0] - (p3[0] - p1[0]) * k / 3, p2[1] - (p3[1] - p1[1]) * k / 3)
        d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return d + (" Z" if close else "")


def esc(s: str) -> str:
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def mix(c1, c2, t):
    t = min(1.0, max(0.0, t))
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{int(a[k] + (b[k] - a[k]) * t):02x}" for k in range(3))


def shade(c, f):
    a = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{max(0, min(255, int(v * f))):02x}" for v in a)


def clamp01(x):
    return min(1.0, max(0.0, x))


def ease(u):
    u = clamp01(u)
    return u * u * (3 - 2 * u)


def ease_out(u):
    u = clamp01(u)
    return 1 - (1 - u) ** 3


def ramp(t, t0, d):
    """0 before t0, 1 after t0 + d, eased in between."""
    return ease((t - t0) / d) if d > 0 else float(t >= t0)


def wave(t, f, ph=0.0):
    return math.sin(2 * math.pi * f * t + ph)
