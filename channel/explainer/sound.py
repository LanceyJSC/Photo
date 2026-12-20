"""Chiptune soundtrack and retro sound effects, made from scratch in code (no samples, no AI).

Music: each video names a mood (`soundtrack: {mood: ripper}` in its script). A mood is a short piece written
out note by note below: chords, a bass line, an arpeggio, a melody and a drum pattern. It is played for the
length of the video, with layers added or dropped at each chapter, and it ducks under the voice.

Effects: a scene can cue sounds with `sfx: ["rumble@0", "boom@L2+0.5"]`, meaning a rumble at the start of the
scene and a boom half a second after its second line starts. Every effect is synthesised below.
"""
from __future__ import annotations

import numpy as np

SR = 24000
_RNG = np.random.default_rng(1888)
NOTE = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6, "Gb": 6, "G": 7,
        "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}


# ------------------------------------------------------------------ building blocks
def midi(name: str) -> int:
    pitch, octave = name[:-1], int(name[-1])
    return 12 * (octave + 1) + NOTE[pitch]


def hz(m: float) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


def env(n: int, a=0.005, d=0.08, s=0.6, r=0.05, hold: int | None = None) -> np.ndarray:
    """ADSR envelope over n samples; the release starts at `hold` (default: the end minus the release)."""
    t = np.arange(n) / SR
    rel = r * SR
    hold = n - int(rel) if hold is None else hold
    e = np.where(t < a, t / max(a, 1e-6), s + (1 - s) * np.exp(-(t - a) / max(d, 1e-6)))
    tail = np.clip(1 - (np.arange(n) - hold) / max(rel, 1), 0, 1)
    return (e * np.where(np.arange(n) >= hold, tail, 1)).astype(np.float32)


def tone(f: float, n: int, wave: str = "pulse", duty: float = 0.25, bright: float = 4000.0,
         vibrato: float = 0.0) -> np.ndarray:
    """Band-limited pulse or triangle, built from harmonics (no aliasing), with optional delayed vibrato."""
    t = np.arange(n) / SR
    fm = f * (1 + vibrato * np.sin(2 * np.pi * 5.5 * t) * np.clip((t - 0.15) / 0.2, 0, 1)) if vibrato else f
    ph = 2 * np.pi * (np.cumsum(np.broadcast_to(fm, t.shape)) / SR if vibrato else f * t)
    out = np.zeros(n, np.float32)
    kmax = max(1, int(min(bright, SR / 2 - 500) / f))
    for k in range(1, kmax + 1):
        if wave == "pulse":
            c = 2 / (k * np.pi) * np.sin(k * np.pi * duty)
        else:                                   # triangle: odd harmonics only, falling fast
            if k % 2 == 0:
                continue
            c = 8 / (np.pi ** 2 * k * k) * (-1) ** ((k - 1) // 2)
        out += (c * np.sin(k * ph)).astype(np.float32)
    return out / (0.9 if wave == "triangle" else 0.75)


def noise(n: int, lo: float = 0.0, hi: float = 12000.0, tilt: float = 0.0, seed: int | None = None) -> np.ndarray:
    """White noise band-passed (and optionally tilted darker) in the frequency domain."""
    rng = np.random.default_rng(seed) if seed is not None else _RNG
    x = rng.standard_normal(n)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    g = ((f >= lo) & (f <= hi)).astype(float)
    if tilt:
        g *= (np.maximum(f, 20) / 1000.0) ** (-tilt)
    y = np.fft.irfft(X * g, n)
    return (y / (np.abs(y).max() + 1e-9)).astype(np.float32)


def lowpass(x: np.ndarray, cutoff: float) -> np.ndarray:
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / np.sqrt(1 + (f / cutoff) ** 4), len(x)).astype(np.float32)


def add(buf: np.ndarray, x: np.ndarray, at: int) -> None:
    if at >= len(buf) or at + len(x) <= 0:
        return
    if at < 0:
        x, at = x[-at:], 0
    m = min(len(x), len(buf) - at)
    buf[at:at + m] += x[:m]


# ------------------------------------------------------------------ drums
def kick(n=int(0.25 * SR)):
    t = np.arange(n) / SR
    f = 45 + 90 * np.exp(-t * 30)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 14)).astype(np.float32)


def snare(n=int(0.18 * SR)):
    t = np.arange(n) / SR
    return (0.7 * noise(n, 900, 7000, seed=3) * np.exp(-t * 22) + 0.4 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30)).astype(np.float32)


def hat(n=int(0.05 * SR)):
    t = np.arange(n) / SR
    return (noise(n, 6000, 11500, seed=5) * np.exp(-t * 90)).astype(np.float32)


def tick(n=int(0.03 * SR)):
    t = np.arange(n) / SR
    return (noise(n, 2500, 6000, seed=7) * np.exp(-t * 200)).astype(np.float32)


def dum(n=int(0.3 * SR)):          # low hand drum
    t = np.arange(n) / SR
    f = 80 + 60 * np.exp(-t * 25)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)).astype(np.float32)


def tek(n=int(0.08 * SR)):          # high hand drum slap
    t = np.arange(n) / SR
    return (0.6 * noise(n, 1500, 6000, seed=11) * np.exp(-t * 60) + 0.5 * np.sin(2 * np.pi * 420 * t) * np.exp(-t * 45)).astype(np.float32)


DRUMS = {"k": kick, "s": snare, "h": hat, "t": tick, "D": dum, "T": tek}


# ------------------------------------------------------------------ the pieces (written note by note)
# melody/bass bars: "NOTE/len" in sixteenths, "r/len" a rest; every bar adds up to 16.
# chords: one per bar, used by the arpeggio. drums: one 16-step pattern per instrument letter.
MOODS = {
    "ripper": dict(              # A minor, slow and eerie: music box over a ticking clock
        bpm=70,
        chords=["A3 C4 E4", "F3 A3 C4", "D3 F3 A3", "E3 G#3 B3"] * 2,
        bass=["A2/8 E2/8", "F2/8 C3/8", "D2/8 A2/8", "E2/8 B2/8"] * 2,
        melody=["E5/4 A5/4 G5/2 E5/2 C5/4", "D5/4 C5/2 A4/2 C5/8", "F5/4 E5/2 D5/2 A4/4 D5/4", "G#4/4 B4/4 E5/8",
                "C6/4 B5/4 A5/4 E5/4", "F5/4 E5/2 D5/2 C5/8", "D5/2 E5/2 F5/4 A5/4 F5/4", "E5/4 D5/4 B4/4 G#4/4"],
        arp=dict(step=2, wave="triangle", oct=1, gain=0.22),
        lead=dict(wave="pulse", duty=0.5, gain=0.16, vibrato=0.004, bright=2500, d=0.25, s=0.25),
        bass_inst=dict(wave="triangle", gain=0.5),
        drums={"t": "x...x...x...x..."},
        drum_gain=0.18,
    ),
    "dday": dict(                # G minor to B-flat, steady and solemn: snare march, horn-like lead
        bpm=88,
        chords=["G2 Bb2 D3", "Eb3 G3 Bb3", "Bb2 D3 F3", "F2 A2 C3", "G2 Bb2 D3", "C3 Eb3 G3", "D3 F#3 A3", "G2 Bb2 D3"],
        bass=["G1/8 D2/8", "Eb2/8 Bb1/8", "Bb1/8 F2/8", "F1/8 C2/8", "G1/8 D2/8", "C2/8 G1/8", "D2/8 A1/8", "G1/8 D2/8"],
        melody=["D5/6 G5/2 Bb5/4 A5/4", "G5/8 Eb5/4 G5/4", "F5/6 D5/2 Bb4/4 D5/4", "C5/12 r/4",
                "D5/4 G5/4 Bb5/4 D6/4", "C6/6 Bb5/2 G5/4 Eb5/4", "D5/4 F#5/4 A5/4 C6/4", "Bb5/4 A5/4 G5/8"],
        arp=dict(step=4, wave="triangle", oct=1, gain=0.16),
        lead=dict(wave="pulse", duty=0.25, gain=0.13, vibrato=0.004, bright=2200, d=0.3, s=0.55),
        bass_inst=dict(wave="triangle", gain=0.5),
        drums={"s": "x..x..x.x.x.x...", "k": "x.......x......."},
        drum_gain=0.20,
    ),
    "colosseum": dict(           # D minor march: drums and a brassy lead
        bpm=100,
        chords=["D3 F3 A3", "Bb2 D3 F3", "C3 E3 G3", "A2 C#3 E3", "D3 F3 A3", "Bb2 D3 F3", "G2 Bb2 D3", "A2 C#3 E3"],
        bass=["D2/2 D2/2 r/2 D2/2 A2/2 r/2 D2/4", "Bb1/2 Bb1/2 r/2 Bb1/2 F2/2 r/2 Bb1/4",
              "C2/2 C2/2 r/2 C2/2 G2/2 r/2 C2/4", "A1/2 A1/2 r/2 A1/2 E2/2 r/2 A1/4"] * 2,
        melody=["D5/6 A4/2 D5/4 F5/4", "F5/4 E5/2 D5/2 Bb4/8", "C5/4 E5/4 G5/4 E5/4", "C#5/8 E5/4 A5/4",
                "A5/6 F5/2 D5/4 A5/4", "Bb5/4 A5/2 G5/2 F5/8", "G5/4 F5/2 E5/2 D5/4 Bb4/4", "A4/4 C#5/4 E5/4 A5/4"],
        arp=dict(step=4, wave="pulse", duty=0.125, oct=1, gain=0.10),
        lead=dict(wave="pulse", duty=0.25, gain=0.15, vibrato=0.005, bright=3500, d=0.2, s=0.5),
        bass_inst=dict(wave="triangle", gain=0.55),
        drums={"k": "x.......x.......", "s": "x..x..x.x.x.xxxx"},
        drum_gain=0.30,
    ),
    "pyramids": dict(            # D Phrygian dominant: hand drums and a snake-charmer line
        bpm=84,
        chords=["D3 F#3 A3", "Eb3 G3 Bb3", "D3 F#3 A3", "G2 Bb2 D3", "D3 F#3 A3", "Eb3 G3 Bb3", "C3 Eb3 G3", "D3 F#3 A3"],
        bass=["D2/6 D2/2 A2/8", "Eb2/6 Eb2/2 Bb2/8", "D2/6 D2/2 A2/8", "G2/6 G2/2 D2/8"] * 2,
        melody=["D5/2 Eb5/2 F#5/4 G5/2 F#5/2 Eb5/4", "Eb5/4 D5/2 Eb5/2 F#5/8", "A5/2 G5/2 F#5/2 G5/2 A5/4 F#5/4",
                "G5/4 Bb5/4 A5/2 G5/2 F#5/4", "D6/4 C6/2 Bb5/2 A5/4 G5/4", "G5/2 F#5/2 Eb5/4 D5/8",
                "C5/4 Eb5/4 G5/4 F#5/4", "D5/16"],
        arp=dict(step=4, wave="pulse", duty=0.125, oct=1, gain=0.09),
        lead=dict(wave="pulse", duty=0.25, gain=0.15, vibrato=0.008, bright=3000, d=0.3, s=0.5),
        bass_inst=dict(wave="triangle", gain=0.5),
        drums={"D": "x.....x...x.....", "T": "...x..x....x.xx."},
        drum_gain=0.30,
    ),
    "pompeii": dict(             # E minor: calm town, then the mountain wakes
        bpm=84,
        chords=["E3 G3 B3", "C3 E3 G3", "G3 B3 D4", "D3 F#3 A3", "E3 G3 B3", "C3 E3 G3", "A2 C3 E3", "B2 D#3 F#3"],
        bass=["E2/8 B2/8", "C2/8 G2/8", "G2/8 D2/8", "D2/8 A2/8", "E2/8 B2/8", "C2/8 G2/8", "A1/8 E2/8", "B1/8 F#2/8"],
        melody=["B4/4 E5/4 F#5/2 G5/2 F#5/4", "E5/4 C5/4 E5/4 G5/4", "D5/6 B4/2 D5/4 G5/4", "F#5/8 A5/4 F#5/4",
                "G5/4 F#5/2 E5/2 B4/8", "C5/4 E5/2 G5/2 C6/8", "A5/4 G5/2 F#5/2 E5/4 C5/4", "D#5/4 F#5/4 B5/8"],
        arp=dict(step=2, wave="pulse", duty=0.125, oct=1, gain=0.09),
        lead=dict(wave="pulse", duty=0.5, gain=0.13, vibrato=0.004, bright=2500, d=0.25, s=0.35),
        bass_inst=dict(wave="triangle", gain=0.5),
        drums={"k": "x.......x.......", "h": "..x...x...x...x."},
        drum_gain=0.22,
    ),
    "jet": dict(                 # C major, bright and busy: engineering in motion
        bpm=112,
        chords=["C3 E3 G3", "A2 C3 E3", "F2 A2 C3", "G2 B2 D3", "C3 E3 G3", "E2 G2 B2", "F2 A2 C3", "G2 B2 D3"],
        bass=["C2/2 C3/2 C2/2 C3/2 C2/2 C3/2 C2/2 C3/2", "A1/2 A2/2 A1/2 A2/2 A1/2 A2/2 A1/2 A2/2",
              "F1/2 F2/2 F1/2 F2/2 F1/2 F2/2 F1/2 F2/2", "G1/2 G2/2 G1/2 G2/2 G1/2 G2/2 G1/2 G2/2",
              "C2/2 C3/2 C2/2 C3/2 C2/2 C3/2 C2/2 C3/2", "E1/2 E2/2 E1/2 E2/2 E1/2 E2/2 E1/2 E2/2",
              "F1/2 F2/2 F1/2 F2/2 F1/2 F2/2 F1/2 F2/2", "G1/2 G2/2 G1/2 G2/2 G1/2 G2/2 G1/2 G2/2"],
        melody=["E5/2 G5/2 C6/4 B5/2 G5/2 E5/4", "A5/4 G5/2 E5/2 C5/8", "F5/2 A5/2 C6/4 A5/2 F5/2 C5/4",
                "D5/4 G5/4 B5/4 D6/4", "C6/4 G5/4 E5/4 G5/4", "B5/4 G5/2 E5/2 B4/8",
                "A5/2 C6/2 F6/4 E6/2 C6/2 A5/4", "G5/8 F5/4 D5/4"],
        arp=dict(step=1, wave="pulse", duty=0.125, oct=2, gain=0.07),
        lead=dict(wave="pulse", duty=0.25, gain=0.13, vibrato=0.003, bright=3500, d=0.15, s=0.5),
        bass_inst=dict(wave="triangle", gain=0.5),
        drums={"k": "x.......x.......", "s": "....x.......x...", "h": "x.x.x.x.x.x.x.x."},
        drum_gain=0.24,
    ),
}

# which layers play at each energy level
LEVELS = {"off": (), "calm": ("bass", "arp"), "normal": ("bass", "arp", "drums"),
          "full": ("bass", "arp", "drums", "lead")}


def _bar_notes(bar: str):
    pos = 0
    for tok in bar.split():
        name, ln = tok.split("/")
        yield pos, int(ln), (None if name == "r" else midi(name))
        pos += int(ln)


def _render_bar(mood: dict, bar: int, layers, step_s: float, seed: int) -> dict[str, np.ndarray]:
    """One bar of each layer, rendered separately so the mixer can balance them."""
    n_bar = int(round(16 * step_s * SR))
    tail = int(0.6 * SR)
    out = {k: np.zeros(n_bar + tail, np.float32) for k in ("bass", "arp", "drums", "lead")}
    chords, nb = mood["chords"], len(mood["chords"])
    if "bass" in layers:
        bi = mood["bass_inst"]
        for pos, ln, m in _bar_notes(mood["bass"][bar % len(mood["bass"])]):
            if m is None:
                continue
            n = int(ln * step_s * SR)
            x = tone(hz(m), n + int(0.05 * SR), bi["wave"], bright=1500)
            x *= env(len(x), a=0.004, d=0.15, s=0.7, r=0.05, hold=n)
            add(out["bass"], bi["gain"] * x, int(pos * step_s * SR))
    if "arp" in layers:
        ar = mood["arp"]
        notes = [midi(c) + 12 * ar["oct"] for c in chords[bar % nb].split()]
        seq = notes + notes[-2:0:-1]                      # up and back down
        for k, pos in enumerate(range(0, 16, ar["step"])):
            n = int(ar["step"] * step_s * SR)
            m = seq[k % len(seq)]
            x = tone(hz(m), n + int(0.04 * SR), ar["wave"], duty=ar.get("duty", 0.25), bright=3000)
            x *= env(len(x), a=0.003, d=0.06, s=0.35, r=0.04, hold=n)
            add(out["arp"], ar["gain"] * x, int(pos * step_s * SR))
    if "drums" in layers:
        for letter, pat in mood["drums"].items():
            for pos, ch in enumerate(pat):
                if ch == "x":
                    add(out["drums"], mood["drum_gain"] * DRUMS[letter](), int(pos * step_s * SR))
    if "lead" in layers:
        ld = mood["lead"]
        for pos, ln, m in _bar_notes(mood["melody"][bar % len(mood["melody"])]):
            if m is None:
                continue
            n = int(ln * step_s * SR)
            x = tone(hz(m), n + int(0.08 * SR), ld["wave"], duty=ld["duty"], bright=ld["bright"], vibrato=ld["vibrato"])
            x *= env(len(x), a=0.01, d=ld["d"], s=ld["s"], r=0.08, hold=n)
            add(out["lead"], ld["gain"] * x, int(pos * step_s * SR))
    return out


def music(mood_name: str, length: float, plan: list[tuple[float, str]]) -> np.ndarray:
    """`plan`: (time, level) changes, e.g. [(0, "full"), (14.2, "normal"), ...]. Changes land on bar lines."""
    mood = MOODS[mood_name]
    step_s = 60.0 / mood["bpm"] / 4
    bar_s = 16 * step_s
    n_out = int(length * SR)
    out = np.zeros(n_out + SR, np.float32)
    cache: dict = {}
    nbars = int(np.ceil(length / bar_s)) + 1
    plan = sorted(plan)
    for b in range(nbars):
        t = b * bar_s
        level = plan[0][1]
        for pt, lv in plan:
            if pt <= t + bar_s * 0.5:          # a change near this bar line starts with this bar
                level = lv
        layers = LEVELS[level]
        if not layers:
            continue
        key = (b % 8, layers)
        if key not in cache:
            parts = _render_bar(mood, b % 8, layers, step_s, b)
            cache[key] = sum(parts.values())
        add(out, cache[key], int(round(t * SR)))
    out = out[:n_out]
    peak = np.abs(out).max() or 1.0
    return (out / peak).astype(np.float32)


# ------------------------------------------------------------------ effects
def _decay(n, rate):
    return np.exp(-np.arange(n) / SR * rate).astype(np.float32)


def fx_rumble(d=4.0):
    n = int(d * SR)
    t = np.arange(n) / SR
    x = noise(n, 20, 160, tilt=1.0, seed=21)
    shake = 0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 3.1 * t) * np.sin(2 * np.pi * 1.7 * t + 1))
    return x * shake * np.clip(t / 0.6, 0, 1) * np.clip((d - t) / 1.2, 0, 1)


def fx_boom(d=3.0):
    n = int(d * SR)
    t = np.arange(n) / SR
    body = noise(n, 20, 900, tilt=1.2, seed=22) * _decay(n, 2.2)
    thump = np.sin(2 * np.pi * np.cumsum(30 + 70 * np.exp(-t * 6)) / SR) * _decay(n, 3)
    return (0.7 * body + 0.8 * thump) * np.clip(t / 0.01, 0, 1)


def fx_whoosh(d=0.8):
    n = int(d * SR)
    t = np.arange(n) / SR
    base = noise(n, 200, 9000, tilt=0.6, seed=23)
    # a sweep: slide a soft band-pass upward by mixing two filtered copies
    lo, hi = lowpass(base, 900), base - lowpass(base, 2500)
    mix = np.clip(t / d, 0, 1)
    shape = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2
    return ((1 - mix) * lo + mix * hi) * shape


def fx_crowd(d=4.0):
    n = int(d * SR)
    t = np.arange(n) / SR
    x = np.zeros(n, np.float32)
    for k in range(10):                       # many voices: formant-ish bands that swell at random
        rng = np.random.default_rng(40 + k)
        c = rng.uniform(350, 1400)
        band = noise(n, c * 0.7, c * 1.4, seed=50 + k)
        swell = 0.5 + 0.5 * np.sin(2 * np.pi * rng.uniform(0.3, 1.2) * t + rng.uniform(0, 6))
        x += band * swell
    x /= np.abs(x).max() + 1e-9
    return x * np.clip(t / 0.5, 0, 1) * np.clip((d - t) / 1.0, 0, 1)


def fx_steps(d=3.0, every=0.5):
    n = int(d * SR)
    x = np.zeros(n, np.float32)
    for i, at in enumerate(np.arange(0.05, d - 0.1, every)):
        m = int(0.09 * SR)
        s = noise(m, 80, 1600, tilt=0.8, seed=60 + i % 2) * _decay(m, 45)
        add(x, s * (0.8 if i % 2 else 1.0), int(at * SR))
    return x


def fx_bell(d=4.0, f=330.0):
    n = int(d * SR)
    t = np.arange(n) / SR
    x = np.zeros(n, np.float32)
    for ratio, amp, rate in ((0.5, 0.5, 0.8), (1.0, 1.0, 1.0), (1.19, 0.5, 1.6), (1.5, 0.35, 1.8),
                             (2.0, 0.4, 2.2), (2.74, 0.2, 3.0), (3.76, 0.12, 4.0)):
        x += amp * np.sin(2 * np.pi * f * ratio * t) * np.exp(-t * rate)
    return x * np.clip(t / 0.004, 0, 1)


def fx_clock(d=4.0):
    n = int(d * SR)
    x = np.zeros(n, np.float32)
    for i, at in enumerate(np.arange(0.0, d, 0.5)):
        m = int(0.04 * SR)
        add(x, noise(m, 2000 if i % 2 else 3000, 7000, seed=70) * _decay(m, 160), int(at * SR))
    return x


def fx_clink(d=1.6, every=0.55):
    n = int(d * SR)
    t = np.arange(int(0.5 * SR)) / SR
    hit = (np.sin(2 * np.pi * 2900 * t) + 0.6 * np.sin(2 * np.pi * 4370 * t)) * np.exp(-t * 18)
    hit = hit + 0.5 * noise(len(t), 2000, 9000, seed=80) * np.exp(-t * 80)
    x = np.zeros(n, np.float32)
    for at in np.arange(0.02, d - 0.2, every):
        add(x, hit.astype(np.float32), int(at * SR))
    return x


def fx_splash(d=1.5):
    n = int(d * SR)
    t = np.arange(n) / SR
    return noise(n, 300, 8000, tilt=0.4, seed=90) * np.exp(-t * 3.5) * np.clip(t / 0.02, 0, 1)


def fx_water(d=4.0):
    n = int(d * SR)
    t = np.arange(n) / SR
    x = noise(n, 150, 2500, tilt=0.8, seed=91)
    lap = 0.55 + 0.45 * np.sin(2 * np.pi * 0.45 * t) ** 2
    return x * lap * np.clip(t / 0.8, 0, 1) * np.clip((d - t) / 1.0, 0, 1)


def fx_wind(d=5.0):
    n = int(d * SR)
    t = np.arange(n) / SR
    x = noise(n, 200, 1800, tilt=1.0, seed=92)
    gust = 0.5 + 0.5 * np.sin(2 * np.pi * 0.23 * t) * np.sin(2 * np.pi * 0.11 * t + 2)
    return x * gust * np.clip(t / 1.2, 0, 1) * np.clip((d - t) / 1.5, 0, 1)


def fx_scrape(d=2.5):
    n = int(d * SR)
    t = np.arange(n) / SR
    x = noise(n, 60, 900, tilt=0.5, seed=93)
    jitter = 0.6 + 0.4 * (noise(n, 0, 12, seed=94) > 0)
    return x * jitter * np.clip(t / 0.2, 0, 1) * np.clip((d - t) / 0.4, 0, 1)


def fx_paper(d=1.0):
    n = int(d * SR)
    t = np.arange(n) / SR
    x = noise(n, 1500, 10000, seed=95)
    crinkle = (noise(n, 0, 40, seed=96) > 0.1).astype(np.float32)
    return x * (0.3 + 0.7 * crinkle) * np.sin(np.pi * np.clip(t / d, 0, 1))


def fx_engine(d=6.0):
    """A jet spooling up: a rising whine over a growing roar."""
    n = int(d * SR)
    t = np.arange(n) / SR
    up = np.clip(t / (d * 0.7), 0, 1) ** 1.5
    f = 300 + 2500 * up
    whine = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25
    roar = noise(n, 60, 6000, tilt=0.9, seed=97)
    return (whine + roar * (0.15 + 0.85 * up)) * np.clip((d - t) / 0.8, 0, 1) * np.clip(t / 0.3, 0, 1)


def fx_hiss(d=3.0):
    n = int(d * SR)
    t = np.arange(n) / SR
    return noise(n, 2500, 11000, seed=98) * np.clip(t / 0.3, 0, 1) * np.clip((d - t) / 0.8, 0, 1)


def fx_pebbles(d=4.0, rate=14.0):
    """Small stones (or pumice) pattering down."""
    n = int(d * SR)
    x = np.zeros(n, np.float32)
    rng = np.random.default_rng(99)
    times = np.sort(rng.uniform(0, d - 0.1, int(rate * d)))
    for i, at in enumerate(times):
        m = int(0.05 * SR)
        hit = noise(m, 800, 7000, seed=100 + i % 7) * _decay(m, 120) * rng.uniform(0.3, 1.0)
        add(x, hit, int(at * SR))
    t = np.arange(n) / SR
    return x * np.clip(t / 0.5, 0, 1) * np.clip((d - t) / 0.8, 0, 1)


def fx_fanfare(d=2.4):
    """A short chiptune brass call."""
    out = np.zeros(int(d * SR), np.float32)
    for at, note, ln in ((0.0, "D5", 0.18), (0.2, "D5", 0.18), (0.4, "D5", 0.18), (0.6, "A5", 0.9), (1.55, "F#5", 0.3),
                         (1.9, "A5", 0.45)):
        n = int(ln * SR)
        x = tone(hz(midi(note)), n + int(0.06 * SR), "pulse", duty=0.25, bright=4000, vibrato=0.006)
        x *= env(len(x), a=0.01, d=0.2, s=0.6, r=0.06, hold=n)
        add(out, x, int(at * SR))
    return out


def fx_blip(d=0.25):
    n = int(d * SR)
    t = np.arange(n) / SR
    f = np.where(t < 0.06, 880, 1320)
    return (np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.5 * np.exp(-t * 14)).astype(np.float32)


SFX = {k[3:]: v for k, v in globals().items() if k.startswith("fx_")}
# how loud each effect sits: measured so the loudest moment of each stays 0-9 dB below the voice
SFX_GAIN = {"rumble": 0.11, "boom": 0.125, "whoosh": 0.22, "crowd": 0.12, "steps": 0.30, "bell": 0.034, "clock": 0.20,
            "clink": 0.07, "splash": 0.17, "water": 0.14, "wind": 0.14, "scrape": 0.12, "paper": 0.20,
            "engine": 0.12, "hiss": 0.14, "pebbles": 0.28, "fanfare": 0.077, "blip": 0.10}


def parse_cue(cue: str, scene) -> tuple[str, float, dict]:
    """'boom@L2+0.5:d=4,gain=0.8' -> name, absolute time, options."""
    opts = {}
    if ":" in cue:
        cue, o = cue.split(":", 1)
        for kv in o.split(","):
            k, v = kv.split("=")
            opts[k.strip()] = float(v)
    name, _, where = cue.partition("@")
    where = where or "0"
    off = 0.0
    for sign in ("+", "-"):
        if sign in where[1:]:
            i = where.index(sign, 1)
            off = float(where[i:])
            where = where[:i]
    if where.startswith("L"):
        k = int(where[1:]) - 1
        t = scene.lines[min(k, len(scene.lines) - 1)].start if scene.lines else scene.start
    elif where == "end":
        t = scene.end
    else:
        t = scene.start + float(where)
    return name.strip(), t + off, opts


def effects(script, length: float) -> np.ndarray:
    out = np.zeros(int(length * SR) + SR, np.float32)
    for i, s in enumerate(script.scenes):
        if s.data.get("chapter") and i > 0 and s.data.get("whoosh", True):
            add(out, SFX_GAIN["whoosh"] * fx_whoosh(), int(max(0, s.start - 0.35) * SR))
        for cue in s.data.get("sfx") or []:
            name, t, opts = parse_cue(cue, s)
            gain = opts.pop("gain", 1.0)
            x = SFX[name](**opts)
            add(out, (SFX_GAIN[name] * gain * x).astype(np.float32), int(t * SR))
    return out[:int(length * SR)]


# ------------------------------------------------------------------ the mix
def duck_curve(voice: np.ndarray, depth: float = 0.55) -> np.ndarray:
    """1.0 where the voice is silent, (1-depth) while it speaks, with soft attack/release."""
    hop = 240
    n = len(voice) // hop + 1
    pad = np.zeros(n * hop, np.float32)
    pad[:len(voice)] = np.abs(voice)
    rms = np.sqrt((pad.reshape(n, hop) ** 2).mean(1))
    on = (rms > 0.02).astype(np.float32)
    # release: hold the duck 0.35 s after speech, then come back up over ~0.6 s; attack ~0.08 s
    sm = np.zeros(n, np.float32)
    v = 0.0
    hold = 0
    for i in range(n):
        if on[i]:
            hold = 35
        elif hold:
            hold -= 1
        target = 1.0 if (on[i] or hold) else 0.0
        rate = 0.12 if target > v else 0.016
        v += (target - v) * rate
        sm[i] = v
    g = 1 - depth * sm
    return np.repeat(g, hop)[:len(voice)]


def soundtrack(script, voice: np.ndarray, short: bool = False) -> np.ndarray:
    """Music and effects for this script, already balanced against `voice` (same length, same rate)."""
    cfg = script.data.get("soundtrack") or {}
    n = len(voice)
    length = n / SR
    bed = np.zeros(n, np.float32)
    if cfg.get("mood") in MOODS:
        plan = []
        for i, s in enumerate(script.scenes):
            lv = s.data.get("music")
            if not lv:
                if s.data.get("end"):
                    lv = "full"
                elif i == 0:
                    lv = "full" if not short else "normal"
                elif s.data.get("chapter", "").lower().startswith("the takeaway"):
                    lv = "calm"
                else:
                    lv = cfg.get("level", "normal")
            plan.append((s.start, lv))
        m = music(cfg["mood"], length, plan)
        # the sequencer can round to one sample more or less than the voice
        m = np.pad(m[:n], (0, max(0, n - len(m))))
        level = float(cfg.get("volume", 0.11))
        m *= level * duck_curve(voice)
        # fade in briefly, fade out over the last 2.5 s
        t = np.arange(n) / SR
        m *= np.clip(t / 0.4, 0, 1) * np.clip((length - t) / 2.5, 0, 1)
        bed += m
    fx = effects(script, length)
    bed += np.pad(fx[:n], (0, max(0, n - len(fx)))) * duck_curve(voice, depth=0.3)
    return bed
