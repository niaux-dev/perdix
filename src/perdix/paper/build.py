"""Compile the LaTeX variants with latexmk."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path


def build_pdf(tex: Path, out_pdf: Path) -> None:
    if shutil.which("latexmk") is None:
        raise RuntimeError("latexmk not found; install a TeX distribution or use build_pdf: false")
    build_dir = tex.parent / f"_build_{tex.stem}"
    env = dict(os.environ, SOURCE_DATE_EPOCH="0", FORCE_SOURCE_DATE="1")
    cmd = ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error",
           f"-outdir={build_dir.name}", tex.name]
    proc = subprocess.run(cmd, cwd=tex.parent, env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        tail = "\n".join(proc.stdout.splitlines()[-30:])
        raise RuntimeError(f"latexmk failed for {tex.name}:\n{tail}")
    shutil.copyfile(build_dir / f"{tex.stem}.pdf", out_pdf)
