"""ffmpeg helpers: find the binary, join scene clips (audio muxing and stems arrive in Phase 3)."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

# Where winget and MiKTeX put things on Windows when they aren't on PATH yet.
_WINGET_PACKAGES = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Packages"
_MIKTEX_BIN = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "MiKTeX" / "miktex" / "bin" / "x64"


def find_ffmpeg() -> str:
    """Path to ffmpeg: PATH first, then winget's package folder."""
    found = shutil.which("ffmpeg")
    if found:
        return found
    for candidate in sorted(_WINGET_PACKAGES.glob("*FFmpeg*/**/bin/ffmpeg.exe")):
        return str(candidate)
    raise FileNotFoundError("ffmpeg not found; install it (winget install Gyan.FFmpeg) or add it to PATH")


def ensure_latex_on_path() -> None:
    """Put MiKTeX's bin folder on PATH for this process if `latex` isn't already reachable."""
    if shutil.which("latex") is None and _MIKTEX_BIN.is_dir():
        os.environ["PATH"] = f"{_MIKTEX_BIN}{os.pathsep}{os.environ.get('PATH', '')}"


def concat(clips: list[Path], out: Path) -> Path:
    """Join clips with the same size/codec into one file without re-encoding."""
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as listing:
        for clip in clips:
            listing.write(f"file '{clip.resolve().as_posix()}'\n")
        list_path = listing.name
    try:
        subprocess.run(
            [find_ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
             "-i", list_path, "-c", "copy", str(out)],
            check=True,
        )
    finally:
        os.unlink(list_path)
    return out
