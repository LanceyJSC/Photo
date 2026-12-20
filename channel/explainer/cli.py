"""explainer: write, preview and render faceless explainer videos.

  explainer models                       download the free Kokoro voice (~350 MB, once)
  explainer write "how a stapler works"  draft a new script with Claude (needs API access)
  explainer check scripts/01-zipper.yaml word count, estimated length, format errors
  explainer preview scripts/01-zipper.yaml --scene 3 [--at 4.5] [--vertical]
  explainer render scripts/01-zipper.yaml [--short] [--vertical] [--silent]
  explainer soundtrack scripts/01-zipper.yaml --out-dir out   new music/effects into rendered videos
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

from .script import ScriptError, estimate_durations, load_script


def load_channel(script_path: Path | None, override: str | None = None) -> dict:
    cands = [Path(override)] if override else []
    if script_path:
        cands += [script_path.parent / "channel.yaml", script_path.parent.parent / "channel.yaml"]
    cands += [Path.cwd() / "channel.yaml"]
    for c in cands:
        if c.exists():
            cfg = yaml.safe_load(c.read_text(encoding="utf-8")) or {}
            if cfg.get("music") and not Path(cfg["music"]).is_absolute():
                cfg["music"] = str((c.parent / cfg["music"]).resolve())
            return cfg
    return {"name": "", "voice": "am_michael", "speed": 0.95, "fps": 30}


def _mmss(t: float) -> str:
    return f"{int(t) // 60}:{int(t) % 60:02d}"


def cmd_check(a) -> int:
    bad = 0
    for p in a.scripts:
        try:
            s = load_script(p)
        except (ScriptError, yaml.YAMLError) as e:
            print(f"{p}: ERROR {e}")
            bad += 1
            continue
        s.layout(estimate_durations(s))
        print(f"{p}: OK  {s.word_count()} words, about {_mmss(s.duration)} "
              f"({len(s.scenes)} scenes, {sum(len(x.shapes) for x in s.scenes)} shapes)")
        if a.verbose:
            for sc in s.scenes:
                print(f"   {_mmss(sc.start)}  scene {sc.index + 1:2d}  {sc.heading or ''}")
    return 1 if bad else 0


def cmd_preview(a) -> int:
    from .render import preview
    path = Path(a.script)
    s = load_script(path)
    ch = load_channel(path, a.channel)
    out = Path(a.out or f"preview-{s.slug}-s{a.scene}.png")
    t = preview(s, ch, out, scene=a.scene, at=a.at, vertical=a.vertical, silent=not a.voice,
                cache_dir=Path(a.out_dir) / s.slug / "voice-cache")
    print(f"wrote {out} (t={t:.1f}s)")
    return 0


def cmd_render(a) -> int:
    from .render import render
    path = Path(a.script)
    s = load_script(path)
    ch = load_channel(path, a.channel)
    formats = ["16x9"]
    if a.short:
        formats.append("short")
    if a.vertical:
        formats.append("9x16")
    if a.only_short:
        formats = ["short"]
    res = render(s, ch, Path(a.out_dir) / s.slug, formats=formats, silent=a.silent)
    for k, v in res.items():
        print(f"{k:10s} {v}")
    return 0


def cmd_soundtrack(a) -> int:
    from .render import soundtrack_only
    path = Path(a.script)
    s = load_script(path)
    ch = load_channel(path, a.channel)
    res = soundtrack_only(s, ch, Path(a.out_dir) / s.slug)
    return 0 if res else 1


def cmd_write(a) -> int:
    from .writer import write_script
    out = write_script(a.topic, Path(a.scripts_dir), effort=a.effort, model=a.model)
    print(f"wrote {out}\nFact-check every claim, then: explainer check {out}")
    return 0


def cmd_models(a) -> int:
    from .tts import download_models
    d = download_models()
    print(f"voice model ready in {d}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="explainer", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--channel", help="path to channel.yaml (default: next to the scripts)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("check", help="validate scripts and estimate length")
    p.add_argument("scripts", nargs="+")
    p.add_argument("-v", "--verbose", action="store_true")
    p.set_defaults(fn=cmd_check)

    p = sub.add_parser("preview", help="save one frame as PNG")
    p.add_argument("script")
    p.add_argument("--scene", type=int, default=1)
    p.add_argument("--at", type=float, help="seconds into the scene (default: its end)")
    p.add_argument("--vertical", action="store_true")
    p.add_argument("--voice", action="store_true", help="use real voice timing instead of an estimate")
    p.add_argument("--out")
    p.add_argument("--out-dir", default="out")
    p.set_defaults(fn=cmd_preview)

    p = sub.add_parser("soundtrack", help="re-mix music and effects into videos already rendered in --out-dir")
    p.add_argument("script")
    p.add_argument("--out-dir", default="out")
    p.set_defaults(fn=cmd_soundtrack)

    p = sub.add_parser("render", help="render the video, Short, thumbnail and upload notes")
    p.add_argument("script")
    p.add_argument("--short", action="store_true", help="also render a vertical Short from `short: true` scenes")
    p.add_argument("--only-short", action="store_true")
    p.add_argument("--vertical", action="store_true", help="also render the full video in 9:16")
    p.add_argument("--silent", action="store_true", help="no voice: estimated timing, for quick visual checks")
    p.add_argument("--out-dir", default="out")
    p.set_defaults(fn=cmd_render)

    p = sub.add_parser("write", help="draft a script with Claude")
    p.add_argument("topic")
    p.add_argument("--scripts-dir", default="scripts")
    p.add_argument("--effort", default="high", choices=["low", "medium", "high", "xhigh", "max"])
    p.add_argument("--model", default="claude-opus-5-5")
    p.set_defaults(fn=cmd_write)

    p = sub.add_parser("models", help="download the Kokoro voice model")
    p.set_defaults(fn=cmd_models)

    a = ap.parse_args(argv)
    try:
        return a.fn(a)
    except (ScriptError, RuntimeError, ValueError, yaml.YAMLError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
