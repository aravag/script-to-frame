"""Render a BlueprintScene in a given format and quality, as a movie or a still PNG."""

from __future__ import annotations

import shutil
from pathlib import Path

from manim import tempconfig

from blueprint import scene as scene_module
from blueprint.layout import QUALITY_PRESETS, get_format, set_active_format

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
) -> Path:
    """Render `scene_cls`; returns the output path (copied to `out` if given)."""
    # Step 1: pick the format at the preset's resolution, and make it active for layout code.
    short_px, preset_fps = QUALITY_PRESETS[quality]
    profile = get_format(fmt, uhd=uhd) if uhd else get_format(fmt).at_resolution(short_px)
    set_active_format(profile)
    scene_module.RENDER_FLAGS["safe_zones"] = safe_zones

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
        "disable_caching": still,
        "verbosity": "WARNING",
    }
    with tempconfig(options):
        scene = scene_cls()
        scene.render()
        writer = scene.renderer.file_writer
        result = Path(writer.image_file_path if still else writer.movie_file_path)

    # Step 3: copy to the requested location.
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(result, out)
        return out
    return result
