"""Render BlueprintScenes in a given format and quality: single scenes, stills, or whole videos."""

from __future__ import annotations

import json
import shutil
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path

from manim import tempconfig

from blueprint import scene as scene_module
from blueprint.layout import QUALITY_PRESETS, get_format, set_active_format
from blueprint.sync.mux import concat, ensure_latex_on_path

DEFAULT_MEDIA_DIR = Path.cwd() / "media"


def render_scene(
    scene_cls: type,
    fmt: str = "long",
    quality: str = "final",
    *,
    still: bool = False,
    safe_zones: bool = False,
    uhd: bool = False,
    fps: int | None = None,
    out: Path | None = None,
    media_dir: Path = DEFAULT_MEDIA_DIR,
    time_offset: float = 0.0,
) -> Path:
    """Render `scene_cls`; returns the output path (copied to `out` if given).

    Movies also get a `<name>.steps.json` beside them: the scene's duration and when each
    step and mark happened. `time_offset` is where the scene starts in the whole video.
    """
    # Step 1: pick the format at the preset's resolution, and make it active for layout code.
    ensure_latex_on_path()
    short_px, preset_fps = QUALITY_PRESETS[quality]
    profile = get_format(fmt, uhd=True) if uhd else get_format(fmt).at_resolution(short_px)
    set_active_format(profile)
    scene_module.RENDER_FLAGS["safe_zones"] = safe_zones
    scene_module.RENDER_FLAGS["time_offset"] = time_offset

    # Step 2: point Manim's config at this format, then render inside a temporary config.
    name = f"{scene_cls.__name__}_{fmt}"
    options = {
        "pixel_width": profile.pixel_width,
        "pixel_height": profile.pixel_height,
        "frame_width": profile.frame_width,
        "frame_height": profile.frame_height,
        "frame_rate": fps or preset_fps,
        "media_dir": str(media_dir),
        "output_file": name,
        "save_last_frame": still,
        "write_to_movie": not still,
        "disable_caching": True,
        "verbosity": "WARNING",
        "progress_bar": "none",
    }
    with tempconfig(options):
        scene = scene_cls()
        scene.render()
        writer = scene.renderer.file_writer
        result = Path(writer.image_file_path if still else writer.movie_file_path)
        log = {"duration": scene.renderer.time,
               "steps": [asdict(r) for r in getattr(scene, "step_log", [])]}

    # Step 3: copy to the requested location and save the step log next to movies.
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(result, out)
        result = out
    if not still:
        result.with_suffix(".steps.json").write_text(json.dumps(log, indent=2), encoding="utf-8")
    return result


def clip_duration(clip: Path) -> float:
    """Length of a rendered scene clip, from its step log."""
    return float(json.loads(clip.with_suffix(".steps.json").read_text(encoding="utf-8"))["duration"])


def srt_time(seconds: float) -> str:
    """Seconds as an SRT timestamp, e.g. 83.5 -> 00:01:23,500."""
    ms = round(seconds * 1000)
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def write_srt(clips: Sequence[Path], out: Path) -> Path | None:
    """Write subtitles for the joined video from each clip's step log; None if nothing has a caption."""
    entries: list[str] = []
    offset = 0.0  # where each clip starts in the joined video
    for clip in clips:
        log = json.loads(clip.with_suffix(".steps.json").read_text(encoding="utf-8"))
        for step in log["steps"]:
            if step.get("subtitle"):
                entries.append(f"{len(entries) + 1}\n{srt_time(offset + step['start'])} --> "
                               f"{srt_time(offset + step['end'])}\n{step['subtitle']}\n")
        offset += float(log["duration"])
    if not entries:
        return None
    out.write_text("\n".join(entries), encoding="utf-8")
    return out


def render_video(
    scenes: Sequence[type],
    fmt: str,
    quality: str,
    out_dir: Path,
    *,
    only: Sequence[str] | None = None,
    safe_zones: bool = False,
    media_dir: Path = DEFAULT_MEDIA_DIR,
) -> Path:
    """Render each scene that belongs in `fmt` to out_dir/scenes/, then join them into one file.

    `only` re-renders just the named scene classes; the others reuse their existing clips.
    """
    clips: list[Path] = []
    offset = 0.0  # where the next scene starts in the joined video
    for cls in scenes:
        if fmt not in getattr(cls, "formats", (fmt,)):
            continue
        clip = out_dir / "scenes" / f"{cls.__name__}_{fmt}_{quality}.mp4"
        if only is None or cls.__name__ in only or not clip.exists():
            print(f"rendering {cls.__name__} [{fmt}, {quality}]", flush=True)
            render_scene(cls, fmt, quality, safe_zones=safe_zones, out=clip, media_dir=media_dir,
                         time_offset=offset)
        clips.append(clip)
        offset += clip_duration(clip)
    video = concat(clips, out_dir / f"{fmt}_{quality}.mp4")
    write_srt(clips, video.with_suffix(".srt"))
    return video
