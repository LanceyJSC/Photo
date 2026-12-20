"""Narration with Kokoro, a free open-source voice model (Apache-2.0, fine for commercial use).

Each line is synthesized once and cached on disk, so re-rendering after a visual tweak is fast.
"""
from __future__ import annotations

import hashlib
import os
import urllib.request
from pathlib import Path

import numpy as np

SAMPLE_RATE = 24000
MODEL_URLS = {
    "kokoro-v1.0.onnx": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
    "voices-v1.0.bin": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
}


def model_dir() -> Path:
    return Path(os.environ.get("EXPLAINER_MODELS", Path.home() / ".cache" / "explainer" / "models"))


def download_models(progress=print) -> Path:
    d = model_dir()
    d.mkdir(parents=True, exist_ok=True)
    for name, url in MODEL_URLS.items():
        dest = d / name
        if dest.exists() and dest.stat().st_size > 1_000_000:
            progress(f"have {dest}")
            continue
        progress(f"downloading {name} ...")
        tmp = dest.with_suffix(".part")
        urllib.request.urlretrieve(url, tmp)
        tmp.rename(dest)
    return d


# ------------------------------------------------------------------ pronunciation
# The voice reads text through espeak, which says years like "one thousand eight hundred eighty eight"
# and guesses at names. Before speaking, years become words and known names get respelled.
# A script can add its own with   pronounce: {Word: respelling}

PRONOUNCE = {
    "Whitechapel": "White-chapel",
    "Giuseppe": "Joo-seppy",
    "Pompeii": "Pom-pay",
    "Pompeii's": "Pom-pay's",
    "Stabiae": "Stay-bee-eye",
    "Misenum": "My-see-num",
    "pumice": "pummiss",
    "Tura": "Too-rah",
    "Menkaure": "Men-cow-ray",
}

_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen " \
        "seventeen eighteen nineteen".split()
_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def _two(n: int) -> str:
    if n < 20:
        return _ONES[n]
    t, o = divmod(n, 10)
    return _TENS[t] + ("-" + _ONES[o] if o else "")


def year_words(y: int) -> str:
    """1748 -> seventeen forty-eight, 1901 -> nineteen oh one, 1900 -> nineteen hundred,
    2005 -> two thousand and five, 2018 -> twenty eighteen."""
    hi, lo = divmod(y, 100)
    if 2000 <= y < 2010:
        return "two thousand" + (" and " + _ONES[lo] if lo else "")
    if lo == 0:
        return _two(hi) + " hundred"
    if lo < 10:
        return _two(hi) + " oh " + _ONES[lo]
    return _two(hi) + " " + _two(lo)


def normalise(text: str, extra: dict | None = None, defaults: bool = True) -> str:
    import re
    # a lone 4-digit number from 1100 to 2099 is a year (not 3,800 or 12.5)
    text = re.sub(r"(?<![\d,.])(1[1-9]\d\d|20\d\d)(?![\d,]\d|\.\d)",
                  lambda m: year_words(int(m.group(1))), text)
    lex = dict(PRONOUNCE if defaults else {}, **(extra or {}))
    for word in sorted(lex, key=len, reverse=True):
        text = re.sub(r"(?<![\w-])" + re.escape(word) + r"(?![\w-])", lex[word], text)
    return text


CHANNEL_DIR = Path(__file__).resolve().parent.parent


class Voice:
    """engine "kokoro": the small Kokoro model, in this process.
    engine "chatterbox": Chatterbox (MIT; Turbo or the full model), more natural, run in its own Python (EXPLAINER_TTS_PYTHON)
    by cb_worker.py, which checks every line with a speech recogniser and redoes lines that come out wrong.
    For Chatterbox, `voice` names a reference clip in channel/voices/ref_<voice>.wav that sets the voice."""

    def __init__(self, voice: str = "am_michael", speed: float = 1.0, cache_dir: Path | None = None,
                 lang: str | None = None, pronounce: dict | None = None, engine: str = "kokoro",
                 options: dict | None = None):
        self.engine = engine
        # chatterbox settings: model "turbo" (fast) or "full" (slower, more expressive), plus for "full"
        # exaggeration (emotion) and cfg_weight (lower = slower, calmer delivery)
        self.options = dict(options or {})
        self.voice, self.speed = voice, float(speed)
        # British voices (bf_/bm_) read with British pronunciation unless told otherwise
        self.lang = lang or ("en-gb" if voice[:1] == "b" else "en-us")
        self.pronounce = dict(pronounce or {})
        self.cache_dir = Path(cache_dir) if cache_dir else None
        self._kokoro = None

    def _engine(self):
        if self._kokoro is None:
            d = model_dir()
            onnx, voices = d / "kokoro-v1.0.onnx", d / "voices-v1.0.bin"
            if not onnx.exists() or not voices.exists():
                raise RuntimeError(f"Voice model not found in {d}. Run: explainer models")
            from kokoro_onnx import Kokoro
            self._kokoro = Kokoro(str(onnx), str(voices))
        return self._kokoro

    # ---------------------------------------------------------------- chatterbox
    def _ref(self) -> Path:
        p = CHANNEL_DIR / "voices" / f"ref_{self.voice}.wav"
        if not p.exists():
            raise RuntimeError(f"No reference clip for voice {self.voice!r}: expected {p}")
        return p

    def _cb_key(self, text: str) -> tuple[str, str]:
        spoken = normalise(text, self.pronounce, defaults=False)
        ref = hashlib.sha1(self._ref().read_bytes()).hexdigest()[:10]
        o = self.options
        tag = "cb-turbo" if o.get("model", "turbo") == "turbo" else \
            f"cb-full|{o.get('exaggeration', 0.5)}|{o.get('cfg_weight', 0.5)}"
        return spoken, hashlib.sha1(f"{tag}|{ref}|{spoken}".encode()).hexdigest()[:16]

    def prefetch(self, texts, log=print) -> None:
        """Synthesize all lines not yet in the cache in one worker run (the models load once)."""
        if self.engine != "chatterbox":
            return
        if not self.cache_dir:
            raise RuntimeError("the chatterbox engine needs a cache_dir")
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        jobs, seen = [], set()
        for t in texts:
            spoken, key = self._cb_key(t)
            out = self.cache_dir / f"{key}.npy"
            if not out.exists() and key not in seen:
                seen.add(key)
                jobs.append({"text": spoken, "check": normalise(t, defaults=False), "out": str(out)})
        if not jobs:
            return
        import json
        import subprocess
        py = os.environ.get("EXPLAINER_TTS_PYTHON")
        if not py:
            raise RuntimeError("Set EXPLAINER_TTS_PYTHON to the Python that has chatterbox-tts and faster-whisper")
        spec = self.cache_dir / "jobs.json"
        spec.write_text(json.dumps({"ref": str(self._ref()), "sample_rate": SAMPLE_RATE, **self.options, "jobs": jobs}))
        env = dict(os.environ)
        env.setdefault("HF_HUB_DISABLE_XET", "1")
        log(f"  chatterbox: {len(jobs)} line(s) to voice and check")
        proc = subprocess.Popen([py, str(Path(__file__).with_name("cb_worker.py")), str(spec)], env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        for line in proc.stdout:
            if line.startswith("  "):              # the worker's own report, not the model's chatter
                log(line.rstrip())
        if proc.wait() != 0:
            raise RuntimeError("chatterbox worker failed")

    def say(self, text: str) -> np.ndarray:
        if self.engine == "chatterbox":
            _, key = self._cb_key(text)
            p = self.cache_dir / f"{key}.npy"
            if not p.exists():
                self.prefetch([text])
            return np.load(p)
        spoken = normalise(text, self.pronounce)
        key = hashlib.sha1(f"{self.voice}|{self.speed}|{self.lang}|{spoken}".encode()).hexdigest()[:16]
        if self.cache_dir:
            p = self.cache_dir / f"{key}.npy"
            if p.exists():
                return np.load(p)
        samples, sr = self._engine().create(spoken, voice=self.voice, speed=self.speed, lang=self.lang)
        samples = np.asarray(samples, dtype=np.float32)
        if sr != SAMPLE_RATE:
            idx = np.linspace(0, len(samples) - 1, int(len(samples) * SAMPLE_RATE / sr))
            samples = np.interp(idx, np.arange(len(samples)), samples).astype(np.float32)
        samples = _trim(samples)
        if self.cache_dir:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            np.save(self.cache_dir / f"{key}.npy", samples)
        return samples


def _trim(x: np.ndarray, thresh: float = 0.004) -> np.ndarray:
    """Cut leading/trailing silence so the timeline controls the pauses."""
    loud = np.where(np.abs(x) > thresh)[0]
    if not len(loud):
        return x
    a = max(0, loud[0] - int(0.03 * SAMPLE_RATE))
    b = min(len(x), loud[-1] + int(0.08 * SAMPLE_RATE))
    return x[a:b]


def silence(seconds: float) -> np.ndarray:
    return np.zeros(int(seconds * SAMPLE_RATE), dtype=np.float32)
