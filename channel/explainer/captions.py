"""Word-timed captions: chunks of a few words, the spoken word highlighted."""
from __future__ import annotations

from dataclasses import dataclass

from PIL import ImageDraw

from . import style

MAX_WORDS = 5
MAX_CHARS = 30


@dataclass
class Word:
    text: str
    start: float
    end: float


@dataclass
class Chunk:
    words: list[Word]

    @property
    def start(self):
        return self.words[0].start

    @property
    def end(self):
        return self.words[-1].end

    @property
    def text(self):
        return " ".join(w.text for w in self.words)


def _weight(word: str) -> float:
    w = len(word.strip(".,;:!?\"'()")) + 1.5
    if word.endswith((",", ";", ":")):
        w += 3
    if word.endswith((".", "!", "?")):
        w += 5
    return w


def line_chunks(text: str, start: float, dur: float) -> list[Chunk]:
    words = text.split()
    weights = [_weight(w) for w in words]
    total = sum(weights) or 1
    t = start
    timed = []
    for wd, wt in zip(words, weights):
        d = dur * wt / total
        timed.append(Word(wd, t, t + d))
        t += d
    chunks, cur = [], []
    for w in timed:
        cur.append(w)
        n_chars = sum(len(x.text) + 1 for x in cur)
        if len(cur) >= MAX_WORDS or n_chars >= MAX_CHARS or w.text.endswith((".", ",", "?", "!", ";", ":")):
            chunks.append(Chunk(cur))
            cur = []
    if cur:
        chunks.append(Chunk(cur))
    # avoid one-word orphans at the end of a line
    if len(chunks) > 1 and len(chunks[-1].words) == 1 and len(chunks[-2].words) < MAX_WORDS:
        chunks[-2].words += chunks.pop().words
    return chunks


def build(script) -> list[Chunk]:
    out = []
    for s in script.scenes:
        for ln in s.lines:
            out.extend(line_chunks(ln.text, ln.start, ln.dur))
    # keep each chunk on screen until the next one starts (no flicker in short gaps)
    for a, b in zip(out, out[1:]):
        if 0 < b.start - a.end < 0.6:
            a.words[-1].end = b.start
    return out


def active(chunks: list[Chunk], t: float, hint: int = 0) -> tuple[Chunk | None, int]:
    i = max(0, min(hint, len(chunks) - 1)) if chunks else 0
    while i < len(chunks) and chunks[i].end <= t:
        i += 1
    while i > 0 and chunks[i - 1].end > t:
        i -= 1
    if i < len(chunks) and chunks[i].start <= t < chunks[i].end:
        return chunks[i], i
    return None, i


def draw(img, chunk: Chunk, t: float, layout: style.Layout) -> None:
    d = ImageDraw.Draw(img)
    size = layout.caption_size
    f = style.font("black", size)
    words = [w.text for w in chunk.words]
    space = d.textlength(" ", font=f)
    widths = [d.textlength(w, font=f) for w in words]
    # wrap into at most two rows
    rows, cur, cw = [], [], 0.0
    for i, w in enumerate(widths):
        if cur and cw + space + w > layout.caption_width:
            rows.append(cur)
            cur, cw = [], 0.0
        cur.append(i)
        cw += (space if len(cur) > 1 else 0) + w
    rows.append(cur)
    lh = size * 1.2
    y = layout.caption_y - lh * (len(rows) - 1) / 2
    stroke = max(3, size // 12)
    for row in rows:
        total = sum(widths[i] for i in row) + space * (len(row) - 1)
        x = layout.w / 2 - total / 2
        for i in row:
            w = chunk.words[i]
            on = w.start <= t < w.end
            fill = style.ACCENT if on else (255, 255, 255)
            d.text((x, y), w.text, font=f, fill=fill, anchor="lm", stroke_width=stroke, stroke_fill=(5, 12, 22))
            x += widths[i] + space
        y += lh


def srt(chunks: list[Chunk]) -> str:
    def ts(t):
        ms = int(round(t * 1000))
        h, ms = divmod(ms, 3_600_000)
        m, ms = divmod(ms, 60_000)
        s, ms = divmod(ms, 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
    out = []
    for i, c in enumerate(chunks, 1):
        out.append(f"{i}\n{ts(c.start)} --> {ts(c.end)}\n{c.text}\n")
    return "\n".join(out)
