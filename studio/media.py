"""Read an MP4's length and grab a thumbnail frame, using PyAV (already installed with Manim)."""

from __future__ import annotations

from pathlib import Path


def probe_and_thumb(video: Path, thumb: Path, at_fraction: float = 0.4, width: int = 640) -> float | None:
    """Return the video's duration in seconds and save a JPEG frame from ~40% in. None if unreadable."""
    try:
        import av
    except ImportError:
        return None
    try:
        with av.open(str(video)) as container:
            stream = container.streams.video[0]
            duration = (container.duration or 0) / 1_000_000 or None
            # Seek to the chosen point, then decode the first frame after it.
            if duration:
                container.seek(int(duration * at_fraction * 1_000_000), any_frame=False)
            for frame in container.decode(stream):
                image = frame.to_image()
                image.thumbnail((width, width))
                image.convert("RGB").save(thumb, "JPEG", quality=82)
                break
            return duration
    except Exception:  # noqa: BLE001  # a bad file just means no thumbnail
        return None
