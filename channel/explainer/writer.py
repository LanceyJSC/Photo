"""Draft a new script with Claude, in the same YAML format the renderer reads.

Credentials: `ant auth login` (or set ANTHROPIC_API_KEY). The draft is a starting point:
fact-check every claim before rendering.
"""
from __future__ import annotations

import re
from pathlib import Path

from .script import ScriptError, estimate_durations, load_script, slugify

ROOT = Path(__file__).resolve().parent.parent
FORMAT_DOC = ROOT / "SCRIPT_FORMAT.md"
EXAMPLE = ROOT / "scripts" / "01-zipper.yaml"

SYSTEM = """You write scripts for a faceless YouTube channel that explains how everyday objects work, \
in about three minutes, with animated diagrams instead of footage.

Voice: calm and curious, like a friend who just figured something out. Short spoken sentences, plain words, \
no hype, at most one light joke. Never invent facts, numbers, names or dates; if you are not sure of \
something, leave it out. Write for the ear: no parentheses, no abbreviations a narrator would stumble on.

Structure (one scene per beat):
1. Hook (about 10 s): a surprising claim or question. No greeting, no "welcome back".
2. The parts: the 3-4 parts that matter, drawn and labelled.
3. How it works, step by step: one idea per line, the moving part in the accent colour.
4. The clever bit: the "why" most people never notice.
5. A surprising fact or bit of history, only if you are certain of it.
6. Payoff: tie back to the hook.
7. End card scene (`end:` with `next:` naming another everyday object).

Length: 430-480 spoken words in total. Every scene needs a `chapter` (2-4 words) except the end card.
Draw real diagrams: each content scene should have shapes laid out on the 1600x800 canvas, timed with `at` \
cues to the line that mentions them. Keep shapes inside x 40-1560, y 40-760. Mark the hook and the clever-bit \
scenes `short: true`, and one scene `thumbnail: true`. Add `description`, `tags` (8-15), \
`thumbnail.text` (2-4 words as a list), and `sources` (references a fact-checker can look up).

Reply with the YAML only, inside one ```yaml fenced block."""


def _extract_yaml(text: str) -> str:
    m = re.search(r"```(?:yaml|yml)?\s*\n(.*?)```", text, re.S)
    return (m.group(1) if m else text).strip() + "\n"


def write_script(topic: str, scripts_dir: Path, *, effort: str = "high", model: str = "claude-opus-5-5") -> Path:
    try:
        import anthropic
    except ImportError as e:
        raise RuntimeError("Install the writer extra: pip install -e '.[write]'") from e

    fmt = FORMAT_DOC.read_text(encoding="utf-8") if FORMAT_DOC.exists() else ""
    example = EXAMPLE.read_text(encoding="utf-8") if EXAMPLE.exists() else ""
    client = anthropic.Anthropic()
    user = (f"Script format reference:\n\n{fmt}\n\nA finished example script:\n\n```yaml\n{example}```\n\n"
            f"Write a new script about: {topic}")
    messages = [{"role": "user", "content": user}]

    for attempt in range(2):
        try:
            with client.beta.messages.stream(
                model=model,
                max_tokens=64000,
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                output_config={"effort": effort},
                system=SYSTEM,
                messages=messages,
            ) as stream:
                msg = stream.get_final_message()
        except anthropic.AuthenticationError as e:
            raise RuntimeError("Claude API sign-in needed: run `ant auth login` or set ANTHROPIC_API_KEY") from e
        except anthropic.RateLimitError as e:
            raise RuntimeError("Claude API rate limit reached; try again in a minute") from e
        except anthropic.APIStatusError as e:
            raise RuntimeError(f"Claude API error {e.status_code}: {e.message}") from e
        except anthropic.APIConnectionError as e:
            raise RuntimeError("Could not reach the Claude API; check your network") from e

        if msg.stop_reason == "refusal":
            raise RuntimeError("Claude declined to write this script; try a different topic")
        text = "".join(b.text for b in msg.content if b.type == "text")
        yml = _extract_yaml(text)
        try:
            script = load_script(yml, from_text=True)
            break
        except ScriptError as e:
            if attempt == 1:
                raise RuntimeError(f"The draft did not validate: {e}") from e
            messages += [{"role": "assistant", "content": msg.content},
                         {"role": "user", "content": f"That YAML fails validation: {e}. Reply with the corrected "
                                                     f"full script in one ```yaml block."}]

    script.layout(estimate_durations(script))
    scripts_dir.mkdir(parents=True, exist_ok=True)
    n = len(list(scripts_dir.glob("[0-9][0-9]-*.yaml"))) + 1
    out = scripts_dir / f"{n:02d}-{script.data.get('slug') or slugify(script.title)}.yaml"
    header = (f"# DRAFT written by Claude ({model}). Fact-check every claim before rendering.\n"
              f"# {script.word_count()} words, about {int(script.duration) // 60}:{int(script.duration) % 60:02d}\n")
    out.write_text(header + yml, encoding="utf-8")
    return out
