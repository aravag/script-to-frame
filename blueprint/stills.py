"""Pull still frames out of rendered clips so a human (or Claude) can look at every beat."""

from __future__ import annotations

import json
from pathlib import Path

import av

SETTLE = 0.05  # grab this long before a step ends, when its animations have settled


def frames_at(video: Path, times: list[float], out_dir: Path, prefix: str) -> list[Path]:
    """Save the frame nearest each time (seconds) as PNG; returns the paths written."""
    out_dir.mkdir(parents=True, exist_ok=True)
    wanted = sorted(set(round(t, 3) for t in times))
    written: list[Path] = []
    with av.open(str(video)) as container:
        stream = container.streams.video[0]
        # Decode in order once and keep the first frame at or past each wanted time.
        i = 0
        last = None
        for frame in container.decode(stream):
            t = float(frame.pts * stream.time_base)
            while i < len(wanted) and t >= wanted[i]:
                path = out_dir / f"{prefix}_{i:02d}_{wanted[i]:06.2f}s.png"
                frame.to_image().save(path)
                written.append(path)
                i += 1
            last = frame
        # Times past the end get the last frame.
        while i < len(wanted) and last is not None:
            path = out_dir / f"{prefix}_{i:02d}_end.png"
            last.to_image().save(path)
            written.append(path)
            i += 1
    return written


def step_end_stills(clip: Path, out_dir: Path) -> list[Path]:
    """One still at the end of every step of a scene clip (uses the clip's .steps.json)."""
    steps = json.loads(clip.with_suffix(".steps.json").read_text(encoding="utf-8"))["steps"]
    times = [max(s["end"] - SETTLE, 0.0) for s in steps]
    return frames_at(clip, times, out_dir, clip.stem)
