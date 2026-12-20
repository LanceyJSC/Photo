"""Turn a script into finished files: MP4 (16:9 and/or 9:16), captions, thumbnail, metadata."""
from __future__ import annotations

import copy
import json
import shutil
import subprocess
import time
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw

from . import captions, draw, pixel, style
from .script import Line, Scene, Script, estimate_durations
from .tts import SAMPLE_RATE, Voice


def voice_script(script: Script, channel: dict, cache_dir: Path, *, silent: bool = False, log=print) -> None:
    """Synthesize every line and lay the script out on the timeline."""
    data = script.data
    if silent:
        script.layout(estimate_durations(script))
        return
    voice = Voice(data.get("voice", channel.get("voice", "am_michael")),
                  data.get("speed", channel.get("speed", 1.0)), cache_dir,
                  lang=data.get("voice_lang", channel.get("voice_lang")),
                  pronounce=dict(channel.get("pronounce") or {}, **(data.get("pronounce") or {})),
                  engine=data.get("voice_engine", channel.get("voice_engine", "kokoro")),
                  options=dict(channel.get("chatterbox") or {}, **(data.get("chatterbox") or {})))
    script.gap = float(data.get("line_gap", channel.get("line_gap", script.gap)))
    voice.prefetch([ln.text for s in script.scenes for ln in s.lines], log=log)
    durations = []
    n = sum(len(s.lines) for s in script.scenes)
    k = 0
    for s in script.scenes:
        row = []
        for ln in s.lines:
            k += 1
            ln.audio = voice.say(ln.text)
            row.append(len(ln.audio) / SAMPLE_RATE)
            log(f"  voice {k}/{n}: {row[-1]:.1f}s  {ln.text[:60]}")
        durations.append(row)
    script.layout(durations)


def mix_narration(script: Script) -> np.ndarray:
    out = np.zeros(int((script.duration + 0.5) * SAMPLE_RATE), dtype=np.float32)
    for s in script.scenes:
        for ln in s.lines:
            if ln.audio is None:
                continue
            a = int(ln.start * SAMPLE_RATE)
            seg = ln.audio[: len(out) - a]
            out[a:a + len(seg)] += seg
    peak = float(np.max(np.abs(out))) or 1.0
    return out * min(1.0, 0.89 / peak)


def full_mix(script: Script, short: bool = False) -> np.ndarray:
    """Voice plus the chiptune soundtrack and effects (explainer/sound.py), when the script names a mood."""
    from . import sound
    voice = mix_narration(script)
    if not (script.data.get("soundtrack") or any(s.data.get("sfx") for s in script.scenes)):
        return voice
    mix = voice + sound.soundtrack(script, voice, short=short)
    peak = float(np.max(np.abs(mix))) or 1.0
    return (mix * min(1.0, 0.95 / peak)).astype(np.float32)


def remux(video: Path, wav: Path, out: Path) -> None:
    """Swap a new soundtrack into an already-rendered video; the picture is copied untouched."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-i", str(wav), "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k",
                    "-ar", "48000", "-shortest", "-movflags", "+faststart", str(out)], check=True)


def soundtrack_only(script: Script, channel: dict, out_dir: Path, log=print) -> dict:
    """Re-mix the audio of videos already rendered in out_dir (same voice cache, so the timing matches)."""
    channel = with_look(script, channel)
    voice_script(script, channel, out_dir / "voice-cache", log=log)
    done = {}
    for kind, sc in (("video", script), ("short", None)):
        mp4 = out_dir / (f"{script.slug}.mp4" if kind == "video" else f"{script.slug}-short.mp4")
        if not mp4.exists():
            continue
        if kind == "short":
            sc = short_cut(script, channel)
        wav = out_dir / ("mix.wav" if kind == "video" else "mix-short.wav")
        sf.write(wav, full_mix(sc, short=kind == "short"), SAMPLE_RATE)
        tmp = mp4.with_suffix(".new.mp4")
        remux(mp4, wav, tmp)
        tmp.replace(mp4)
        done[kind] = mp4
        log(f"  {kind}: new soundtrack in {mp4}")
    return done


def short_cut(script: Script, channel: dict) -> Script:
    """A vertical Short made of the scenes marked `short: true`, plus an end card pointing to the full video."""
    picked = [s for s in script.scenes if s.data.get("short")]
    if not picked:
        raise ValueError("No scenes are marked `short: true` in this script")
    sc = copy.copy(script)
    sc.scenes = []
    for i, s in enumerate(picked):
        ns = Scene(index=i, data=s.data, lines=[Line(l.text, audio=l.audio) for l in s.lines], shapes=s.shapes)
        sc.scenes.append(ns)
    end = Scene(index=len(picked), data={"end": {"next": "Full video on the channel", "tagline": script.title},
                                          "say": []}, lines=[], shapes=[])
    sc.scenes.append(end)
    durs = [[len(l.audio) / SAMPLE_RATE if l.audio is not None else max(0.8, len(l.text.split()) / 158 * 60)
             for l in s.lines] for s in sc.scenes]
    sc.layout(durs)
    end.end = end.start + 3.0
    sc.duration = end.end
    return sc


def is_pixel(layout: style.Layout) -> bool:
    return layout.name.startswith("px")


def is_art(layout: style.Layout) -> bool:
    return layout.name.startswith("art")


ART_LANDSCAPE = style.Layout("art16x9", 480, 270, 1, 0, 0, 259, 2, 460, (10, 10), 2, False)
ART_PORTRAIT = style.Layout("art9x16", 270, 480, 1, 0, 0, 404, 2, 250, (135, 62), 2, True)


VEC_LANDSCAPE = style.Layout("vec16x9", 1920, 1080, 1, 0, 0, 1000, 34, 1400, (0, 0), 0, False)
VEC_PORTRAIT = style.Layout("vec9x16", 1080, 1920, 1, 0, 0, 1260, 58, 940, (0, 0), 0, True)


def is_vector(layout: style.Layout) -> bool:
    return layout.name.startswith("vec")


def with_look(script: Script, channel: dict) -> dict:
    """A script may override the channel's look (e.g. `look: art`). Sets also read the channel."""
    ch = dict(channel, look=script.data.get("look", channel.get("look", "diagram")),
              resolution=str(script.data.get("resolution", channel.get("resolution", "1080"))).lower())
    script.data["_channel"] = ch
    return ch


def layouts(channel: dict) -> tuple[style.Layout, style.Layout]:
    """(landscape, portrait) for the channel's look: `look: pixel` or `look: diagram`."""
    if channel.get("look", "diagram") == "vector":
        return VEC_LANDSCAPE, VEC_PORTRAIT
    if channel.get("look", "diagram") == "art":
        return ART_LANDSCAPE, ART_PORTRAIT
    if channel.get("look", "diagram") == "pixel":
        return pixel.PIXEL_LANDSCAPE, pixel.PIXEL_PORTRAIT
    return style.LANDSCAPE, style.PORTRAIT


def out_size(layout: style.Layout) -> tuple[int, int]:
    if is_art(layout):
        from .art import engine
        return engine.OUT_L if layout.w > layout.h else engine.OUT_P
    k = pixel.UPSCALE if is_pixel(layout) else 1
    return layout.w * k, layout.h * k


def frame_at(script: Script, t: float, layout: style.Layout, channel: dict, cache: dict, chunks=None,
             hint=[0]) -> Image.Image:
    if is_art(layout):
        from .art import engine
        ch = None
        if chunks:
            ch, hint[0] = captions.active(chunks, t, hint[0])
        return engine.frame(script, t, layout.h > layout.w, cache, ch)
    scene = next((s for s in script.scenes if s.start <= t < s.end), script.scenes[-1])
    if is_pixel(layout):
        sig = (layout.name,) + pixel.scene_signature(scene, t)
        base = cache.get(sig)
        if base is None:
            base = pixel.draw_scene(scene, t, layout, channel)
            cache.clear()
            cache[sig] = base
        img = base.copy()
        ch = None
        if chunks:
            ch, hint[0] = captions.active(chunks, t, hint[0])
        pixel.overlay(img, script, scene, t, layout, channel, ch)
        return pixel.upscale(img)
    sig = (layout.name,) + draw.scene_signature(scene, t)
    base = cache.get(sig)
    if base is None:
        bg = style.background(layout.w, layout.h).convert("RGBA")
        layer = draw.draw_scene_layer(scene, t, layout, channel)
        base = Image.alpha_composite(bg, layer).convert("RGB")
        cache.clear()  # only the latest state is ever reused
        cache[sig] = base
    img = base.copy()
    d = ImageDraw.Draw(img)
    # progress bar
    frac = min(1.0, t / script.duration) if script.duration else 0
    d.rectangle([0, layout.h - 8, layout.w, layout.h], fill=(18, 36, 58))
    d.rectangle([0, layout.h - 8, int(layout.w * frac), layout.h], fill=style.ACCENT)
    # watermark
    if not scene.data.get("end"):
        f = style.font("bold", 22 if layout.w > layout.h else 26)
        wx, wy = (layout.w - 40, 46) if layout.w > layout.h else (layout.w / 2, 150)
        d.text((wx, wy), channel.get("name", "").upper(), font=f, fill=style.DIM, anchor="rm" if layout.w > layout.h else "mm")
    if chunks:
        ch, hint[0] = captions.active(chunks, t, hint[0])
        if ch:
            captions.draw(img, ch, t, layout)
    return img


def encode(script: Script, layout: style.Layout, channel: dict, out_mp4: Path, wav: Path, *, fps: int = 30,
           music: str | None = None, music_volume: float = 0.08, log=print) -> None:
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg is required (https://ffmpeg.org/download.html)")
    if is_vector(layout):
        return encode_vector(script, layout, channel, out_mp4, wav, fps=fps, log=log)
    chunks = captions.build(script)
    n = int(np.ceil(script.duration * fps))
    # `resolution: 4k` doubles every finished frame to 3840x2160 (2160x3840 for Shorts) as it is encoded.
    # Pixel looks double with hard pixels, so each art pixel stays a crisp square; YouTube also gives
    # 4K uploads a better encode at every quality. The frames themselves are drawn exactly as before.
    up = channel.get("resolution", "1080") in ("4k", "2160", "2160p", "uhd")
    flags = "neighbor" if channel.get("look") in ("pixel", "art") else "lanczos"
    vscale = f"scale=iw*2:ih*2:flags={flags}" if up else None
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "{}x{}".format(*out_size(layout)), "-r", str(fps), "-i", "-", "-i", str(wav)]
    if music:
        cmd += ["-stream_loop", "-1", "-i", str(music)]
        fc = (f"[1:a]loudnorm=I=-16:TP=-1.5:LRA=11[v];[2:a]volume={music_volume},"
              f"afade=t=out:st={max(0, script.duration - 2):.2f}:d=2[m];"
              f"[v][m]amix=inputs=2:duration=first:normalize=0[a]")
        if vscale:
            fc += f";[0:v]{vscale}[vo]"
        cmd += ["-filter_complex", fc, "-map", "[vo]" if vscale else "0:v", "-map", "[a]"]
    else:
        if vscale:
            cmd += ["-vf", vscale]
        cmd += ["-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-map", "0:v", "-map", "1:a"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{script.duration:.3f}",
            "-movflags", "+faststart", str(out_mp4)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    cache: dict = {}
    hint = [0]
    t0 = time.time()
    try:
        for i in range(n):
            img = frame_at(script, i / fps, layout, channel, cache, chunks, hint)
            proc.stdin.write(img.tobytes())
            if i and i % (fps * 20) == 0:
                el = time.time() - t0
                log(f"  {layout.name}: {i / fps:5.0f}s / {script.duration:.0f}s  ({i / el:.0f} fps)")
    finally:
        proc.stdin.close()
        proc.wait()
    if proc.returncode:
        raise RuntimeError(f"ffmpeg failed with code {proc.returncode}")


def vector_scale(channel: dict) -> int:
    return 2 if channel.get("resolution", "1080") in ("4k", "2160", "2160p", "uhd") else 1


def encode_vector(script: Script, layout: style.Layout, channel: dict, out_mp4: Path, wav: Path, *, fps: int = 30,
                  log=print) -> None:
    """Vector frames are SVG, rasterised by a pool of Chromium workers straight at the output size
    (3840x2160 for 4K), so every edge stays sharp at any resolution."""
    from .vector import engine as ve, raster
    portrait = layout.h > layout.w
    size = ve.OUT_P if portrait else ve.OUT_L
    k = vector_scale(channel)
    chunks = captions.build(script)
    n = int(np.ceil(script.duration * fps))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps), "-i", "-",
           "-i", str(wav), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-map", "0:v", "-map", "1:a",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{script.duration:.3f}",
           "-movflags", "+faststart", str(out_mp4)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    cache: dict = {}
    hint = 0
    t0 = time.time()
    try:
        with raster.Pool(int(channel.get("render_workers", 0)) or None) as pool:
            for i in range(n):
                t = i / fps
                ch, hint = captions.active(chunks, t, hint)
                for img in pool.submit(ve.frame_svg(script, t, portrait, cache, ch), size, k):
                    proc.stdin.write(img)
                if i and i % (fps * 20) == 0:
                    el = time.time() - t0
                    log(f"  {layout.name}: {t:5.0f}s / {script.duration:.0f}s  ({i / el:.1f} fps)")
            for img in pool.drain():
                proc.stdin.write(img)
    finally:
        proc.stdin.close()
        proc.wait()
    if proc.returncode:
        raise RuntimeError(f"ffmpeg failed with code {proc.returncode}")


def thumbnail(script: Script, channel: dict, out_png: Path) -> None:
    """1280x720: the chosen scene's finished diagram on the right, 2-4 big words on the left."""
    spec = script.data.get("thumbnail") or {}
    words = spec.get("text") or [script.title.upper()]
    if isinstance(words, str):
        words = words.split("\n")
    scene = next((s for s in script.scenes if s.data.get("thumbnail")), None)
    if scene is None:
        scene = max(script.scenes, key=lambda s: len(s.shapes))
    if channel.get("look") == "vector":
        from .vector import engine as ve, raster
        return raster.render_one(ve.thumbnail_svg(script, words, channel), out_png, (1280, 720), 1)
    if channel.get("look") == "art":
        from .art import engine
        return engine.thumbnail(script, out_png, words)
    if channel.get("look") == "pixel":
        return _pixel_thumbnail(script, scene, words, channel, out_png)
    W, H = 1280, 720
    lay = style.Layout("thumb", W, H, 0.56, 470, 140, 0, 0, 0, (0, 0), 0, False)
    bg = style.background(W, H, 32).convert("RGBA")
    data = dict(scene.data)
    data.pop("big", None), data.pop("steps", None), data.pop("stat", None)
    data["heading"] = False
    sc = Scene(index=scene.index, data=data, lines=scene.lines, shapes=[s for s in scene.shapes if s["kind"] != "label"],
               start=scene.start, end=scene.end + 100)
    layer = draw.draw_scene_layer(sc, scene.end - 0.3, lay, channel)
    img = Image.alpha_composite(bg, layer)
    d = ImageDraw.Draw(img)
    size = 112 if max(len(w) for w in words) <= 9 else 92
    f = style.font("black", size)
    y = H / 2 - (len(words) - 1) * size * 0.55
    for i, w in enumerate(words):
        fill = style.ACCENT if i == len(words) - 1 else (255, 255, 255)
        d.text((56, y + i * size * 1.1), w.upper(), font=f, fill=fill, anchor="lm",
               stroke_width=8, stroke_fill=(5, 12, 22))
    fb = style.font("bold", 26)
    d.text((56, 52), channel.get("name", "").upper(), font=fb, fill=style.DIM, anchor="lm")
    img.convert("RGB").save(out_png)


def _pixel_thumbnail(script, scene, words, channel, out_png):
    from . import pixelfont as pf
    L = pixel.PIXEL_THUMB
    data = dict(scene.data)
    for k in ("big", "steps", "stat"):
        data.pop(k, None)
    data["heading"] = False
    sc = Scene(index=scene.index, data=data, lines=scene.lines,
               shapes=[s for s in scene.shapes if s["kind"] not in ("label", "text")], start=scene.start,
               end=scene.end + 100)
    img = pixel.draw_scene(sc, scene.end - 0.3, L, channel)
    k = 3 if max(len(w) for w in words) <= 8 else 2
    y = L.h / 2 - (len(words) - 1) * pf.line_height(k) * 0.75
    for i, w in enumerate(words):
        c = pixel.P["accent"] if i == len(words) - 1 else pixel.P["white"]
        pf.draw_text(img, 12, y + i * pf.line_height(k) * 1.5, w.upper(), c, k, "lm", pixel.P["shadow"])
    pf.draw_text(img, 12, 12, channel.get("name", "").upper(), pixel.P["dim"], 1, "lt")
    img.resize((1280, 720), Image.NEAREST).save(out_png)


def metadata(script: Script, channel: dict) -> dict:
    data = script.data
    chapters = []
    for s in script.scenes:
        if s.chapter:
            chapters.append((s.start, s.chapter))
    if chapters:
        chapters[0] = (0.0, chapters[0][1])
    ok = len(chapters) >= 3 and all(b[0] - a[0] >= 10 for a, b in zip(chapters, chapters[1:]))

    def ts(t):
        t = int(t)
        return f"{t // 60}:{t % 60:02d}"

    desc = [data.get("description", "").strip(), ""]
    if ok:
        desc += [f"{ts(t)} {name}" for t, name in chapters] + [""]
    if data.get("sources"):
        desc += ["Sources:"] + [f"- {s}" for s in data["sources"]] + [""]
    desc += [f"{channel.get('name', '')}: {channel.get('tagline', '')}".strip(": "),
             "Narration uses an AI voice. Diagrams are simplified for clarity."]
    return {
        "title": data.get("youtube_title", data["title"]),
        "description": "\n".join(desc).strip() + "\n",
        "tags": [str(x) for x in data.get("tags", [])],
        "chapters": [{"time": ts(t), "title": n} for t, n in chapters] if ok else [],
        "duration_seconds": round(script.duration, 1),
        "words": script.word_count(),
        "made_for_kids": False,
        "altered_or_synthetic_disclosure": False,
    }


def render(script: Script, channel: dict, out_dir: Path, *, formats=("16x9",), silent: bool = False,
           log=print) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    channel = with_look(script, channel)
    fps = int(channel.get("fps", 30))
    log(f"Voicing {script.title!r} ...")
    voice_script(script, channel, out_dir / "voice-cache", silent=silent, log=log)
    log(f"  {script.word_count()} words, {script.duration:.1f}s")
    results = {}
    music = channel.get("music")
    if music and not Path(music).exists():
        log(f"  music file {music} not found, rendering without music")
        music = None
    mv = float(channel.get("music_volume", 0.08))
    land, port = layouts(channel)
    if "16x9" in formats:
        wav = out_dir / "narration.wav"
        sf.write(wav, full_mix(script), SAMPLE_RATE)
        mp4 = out_dir / f"{script.slug}.mp4"
        log("Rendering 16:9 ...")
        encode(script, land, channel, mp4, wav, fps=fps, music=music, music_volume=mv, log=log)
        (out_dir / f"{script.slug}.srt").write_text(captions.srt(captions.build(script)), encoding="utf-8")
        results["video"] = mp4
    if "short" in formats:
        sc = short_cut(script, channel)
        wav = out_dir / "narration-short.wav"
        sf.write(wav, full_mix(sc, short=True), SAMPLE_RATE)
        mp4 = out_dir / f"{script.slug}-short.mp4"
        log(f"Rendering 9:16 Short ({sc.duration:.0f}s) ...")
        encode(sc, port, channel, mp4, wav, fps=fps, music=music, music_volume=mv, log=log)
        results["short"] = mp4
    if "9x16" in formats:
        wav = out_dir / "narration.wav"
        if not wav.exists():
            sf.write(wav, mix_narration(script), SAMPLE_RATE)
        mp4 = out_dir / f"{script.slug}-vertical.mp4"
        log("Rendering full-length 9:16 ...")
        encode(script, port, channel, mp4, wav, fps=fps, music=music, music_volume=mv, log=log)
        results["vertical"] = mp4
    png = out_dir / "thumbnail.png"
    thumbnail(script, channel, png)
    results["thumbnail"] = png
    meta = metadata(script, channel)
    (out_dir / "metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    md = [f"# {meta['title']}", "", "## Description", "", "```", meta["description"].rstrip(), "```", "",
          "## Tags", "", ", ".join(meta["tags"]), "",
          f"Length: {meta['duration_seconds']:.0f}s, {meta['words']} words."]
    (out_dir / "upload.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    results["metadata"] = out_dir / "upload.md"
    return results


def preview(script: Script, channel: dict, out_png: Path, *, scene: int, at: float | None,
            vertical: bool = False, silent: bool = True, cache_dir: Path | None = None) -> float:
    """Save one frame. `at` is seconds into the scene; default is its last moment."""
    channel = with_look(script, channel)
    layout = layouts(channel)[1 if vertical else 0]
    voice_script(script, channel, cache_dir or Path(".voice-cache"), silent=silent, log=lambda *_: None)
    s = script.scenes[scene - 1]
    t = s.end - 0.3 if at is None else s.start + at
    if is_vector(layout):
        from .vector import engine as ve, raster
        ch, _ = captions.active(captions.build(script), t, 0)
        Path(out_png).parent.mkdir(parents=True, exist_ok=True)
        raster.render_one(ve.frame_svg(script, t, vertical, {}, ch), out_png,
                          ve.OUT_P if vertical else ve.OUT_L, 1)
        return t
    img = frame_at(script, t, layout, channel, {}, captions.build(script), [0])
    Path(out_png).parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png)
    return t
