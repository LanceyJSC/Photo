"""Chatterbox narration worker, run with the Python that has chatterbox-tts and faster-whisper installed
(see EXPLAINER_TTS_PYTHON in tts.py). It is a separate process because those packages need their own
environment (PyTorch).

    python cb_worker.py jobs.json

jobs.json: {"ref": "voices/ref.wav", "jobs": [{"text": "...", "out": ".../key.npy"}, ...]}

Each line is spoken, then transcribed with Whisper and compared with the script. If words are missing,
swapped or added, the line is generated again (up to TRIES times) and the closest take is kept. A line that
never matches well is reported on stderr so the renderer can say so.
"""
from __future__ import annotations

import difflib
import json
import re
import sys

import numpy as np

TRIES = 5
GOOD = 0.97            # word-match ratio that counts as a clean take

_ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
         "seventeen eighteen nineteen").split()
_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
_ORD = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth", "nine": "ninth",
        "twelve": "twelfth"}


def _two(n):
    if n < 20:
        return _ONES[n]
    t, o = divmod(n, 10)
    return _TENS[t] + (" " + _ONES[o] if o else "")


def _cardinal(n):
    if n < 100:
        return _two(n)
    if n < 1000:
        h, r = divmod(n, 100)
        return _ONES[h] + " hundred" + (" " + _two(r) if r else "")
    for div, word in ((10 ** 9, "billion"), (10 ** 6, "million"), (1000, "thousand")):
        if n >= div:
            q, r = divmod(n, div)
            return _cardinal(q) + " " + word + (" " + _cardinal(r) if r else "")
    return str(n)


def _year(y):
    hi, lo = divmod(y, 100)
    if 2000 <= y < 2010:
        return "two thousand" + (" " + _ONES[lo] if lo else "")
    if lo == 0:
        return _two(hi) + " hundred"
    if lo < 10:
        return _two(hi) + " oh " + _ONES[lo]
    return _two(hi) + " " + _two(lo)


def words(text: str) -> list[str]:
    """Lower-case words with numbers spelled out, so '1888', '2,000' and '17th' compare with the script."""
    t = text.lower().replace("-", " ").replace("%", " percent")

    def num(m):
        raw, suf = m.group(1), m.group(2) or ""
        if "." in raw:
            a, b = raw.split(".", 1)
            return f" {_cardinal(int(a.replace(',', '')))} point {' '.join(_ONES[int(c)] for c in b if c.isdigit())} "
        n = int(raw.replace(",", ""))
        if suf:
            w = _cardinal(n).split()
            last = w[-1]
            w[-1] = _ORD.get(last, (last[:-1] + "ieth") if last.endswith("y") else last + "th")
            return " " + " ".join(w) + " "
        if "," not in raw and 1100 <= n <= 2099:
            return " " + _year(n) + " "
        return " " + _cardinal(n) + " "

    t = re.sub(r"(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)(st|nd|rd|th)?", num, t)
    t = re.sub(r"[^a-z' ]+", " ", t)
    ws = " ".join(_UNITS.get(w, w) for w in (w.strip("'") for w in t.split()) if w).split()
    # "a hundred and ninety" and "190" are the same words once spoken: one hundred ninety
    out = []
    for j, w in enumerate(ws):
        nxt = ws[j + 1] if j + 1 < len(ws) else ""
        prev = out[-1] if out else ""
        if w == "a" and nxt in _BIG:
            w = "one"
        elif w == "and" and prev in _NUMW and nxt in _NUMW:
            continue
        out.append(w)
    return out


_UNITS = {"km": "kilometres", "kms": "kilometres", "kg": "kilograms", "kgs": "kilograms",
          "mph": "miles per hour", "kph": "kilometres per hour"}
_BIG = {"hundred", "thousand", "million", "billion"}
_NUMW = set(_ONES) | set(_TENS) | _BIG


def _merge(a: list[str], other: set[str]) -> list[str]:
    """Join neighbouring words that the other side wrote as one ("bath houses" / "bathhouses")."""
    out, i = [], 0
    while i < len(a):
        if i + 1 < len(a) and a[i] + a[i + 1] in other:
            out.append(a[i] + a[i + 1])
            i += 2
        else:
            out.append(a[i])
            i += 1
    return out


def score(target: str, heard: str) -> float:
    a, b = words(target), words(heard)
    a, b = _merge(a, set(b)), _merge(b, set(a))
    if not a:
        return 1.0
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def trim(x, sr, thresh=0.004):
    loud = np.where(np.abs(x) > thresh)[0]
    if not len(loud):
        return x
    return x[max(0, loud[0] - int(0.03 * sr)): min(len(x), loud[-1] + int(0.08 * sr))]


def main(path):
    import torch
    import torchaudio
    from faster_whisper import WhisperModel

    torch.set_num_threads(4)
    spec = json.load(open(path))
    full = spec.get("model", "turbo") == "full"
    if full:      # the full model: slower, more expressive; exaggeration and cfg_weight shape the delivery
        from chatterbox.tts import ChatterboxTTS
        tts = ChatterboxTTS.from_pretrained(device="cpu")
        if spec.get("ref"):
            tts.prepare_conditionals(spec["ref"], exaggeration=float(spec.get("exaggeration", 0.5)))
        ex, cfg = float(spec.get("exaggeration", 0.5)), float(spec.get("cfg_weight", 0.5))
        gen = lambda text, attempt: tts.generate(text, exaggeration=ex, cfg_weight=cfg,
                                                 temperature=0.8 if attempt == 0 else 0.7)
    else:
        from chatterbox.tts_turbo import ChatterboxTurboTTS
        tts = ChatterboxTurboTTS.from_pretrained(device="cpu")
        if spec.get("ref"):
            tts.prepare_conditionals(spec["ref"])
        gen = lambda text, attempt: tts.generate(text, temperature=0.8 if attempt == 0 else 0.7)
    asr = WhisperModel(spec.get("asr", "medium.en"), device="cpu", compute_type="int8")
    sr_out = int(spec.get("sample_rate", 24000))
    jobs = spec["jobs"]
    for i, job in enumerate(jobs, 1):
        text = job["text"]
        best = (-1.0, None, "")
        for attempt in range(TRIES):
            torch.manual_seed(1000 * attempt + i)
            wav = gen(text, attempt)
            w = wav.squeeze(0)
            heard_in = torchaudio.functional.resample(w, tts.sr, 16000).numpy()
            segs, _ = asr.transcribe(heard_in, beam_size=5, language="en")
            heard = " ".join(s.text.strip() for s in segs)
            sc = max(score(text, heard), score(job.get("check", text), heard))  # respelt names: either spelling counts
            if sc > best[0]:
                best = (sc, w, heard)
            if sc >= GOOD:
                break
        sc, w, heard = best
        if tts.sr != sr_out:
            w = torchaudio.functional.resample(w, tts.sr, sr_out)
        a = trim(w.numpy().astype(np.float32), sr_out)
        np.save(job["out"], a)
        flag = "" if sc >= GOOD else "  CHECK"
        print(f"  line {i}/{len(jobs)}: match {sc:.2f} after {attempt + 1} take(s){flag}", flush=True)
        if sc < GOOD:
            print(f"    script: {text}\n    heard:  {heard}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
