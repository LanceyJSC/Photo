"""A pool of Chromium workers (raster.js) that turn SVG frames into images, in order."""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from collections import deque
from pathlib import Path

JS = Path(__file__).with_name("raster.js")


class Pool:
    def __init__(self, n=None, fmt="png", quality=92):
        if not shutil.which("node"):
            raise RuntimeError("node is required for look: vector (it drives Chromium through Playwright)")
        self.n = n or max(1, min(6, os.cpu_count() or 2))
        self.fmt, self.quality = fmt, quality
        self.tmp = Path(tempfile.mkdtemp(prefix="vecframes-"))
        self.procs = [subprocess.Popen(["node", str(JS)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       text=True, bufsize=1) for _ in range(self.n)]
        self.pending: deque = deque()
        self.k = 0

    def submit(self, svg: str, size, scale):
        """Queue one frame. Returns finished images (bytes) as they come out, in submission order."""
        done = []
        if len(self.pending) >= self.n:
            done.append(self._collect())
        i = self.k
        self.k += 1
        w = i % self.n
        src = self.tmp / f"f{i}.svg"
        dst = self.tmp / f"f{i}.{'jpg' if self.fmt == 'jpeg' else 'png'}"
        src.write_text(svg, encoding="utf-8")
        p = self.procs[w]
        p.stdin.write(f"{src}\t{dst}\t{size[0]}\t{size[1]}\t{scale}\t{self.fmt}\t{self.quality}\n")
        p.stdin.flush()
        self.pending.append((w, src, dst))
        return done

    def _collect(self) -> bytes:
        w, src, dst = self.pending.popleft()
        msg = self.procs[w].stdout.readline().strip()
        if msg != "ok":
            raise RuntimeError(f"frame render failed: {msg or 'worker exited'}")
        data = dst.read_bytes()
        src.unlink(missing_ok=True)
        dst.unlink(missing_ok=True)
        return data

    def drain(self):
        out = []
        while self.pending:
            out.append(self._collect())
        return out

    def close(self):
        for p in self.procs:
            try:
                p.stdin.close()
                p.wait(timeout=20)
            except Exception:
                p.kill()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def render_one(svg: str, out_path: Path, size, scale=1, fmt="png"):
    with Pool(1, fmt) as pool:
        pool.submit(svg, size, scale)
        Path(out_path).write_bytes(pool.drain()[0])
