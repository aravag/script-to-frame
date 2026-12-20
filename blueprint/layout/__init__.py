"""Formats, safe zones and named regions, plus the format that is rendering right now."""

from __future__ import annotations

from blueprint.layout.formats import (
    FORMATS,
    QUALITY_PRESETS,
    FormatProfile,
    get_format,
    px_to_font_size,
    px_to_stroke,
    px_to_tex_size,
    px_to_units,
)
from blueprint.layout.regions import REGION_NAMES, Region, regions_for, safe_rect

_active: FormatProfile = FORMATS["long"]


def get_active_format() -> FormatProfile:
    """The format the current render uses (set by blueprint.render before the scene starts)."""
    return _active


def set_active_format(profile: FormatProfile) -> None:
    global _active
    _active = profile


__all__ = [
    "FORMATS",
    "QUALITY_PRESETS",
    "REGION_NAMES",
    "FormatProfile",
    "Region",
    "get_active_format",
    "get_format",
    "px_to_font_size",
    "px_to_stroke",
    "px_to_tex_size",
    "px_to_units",
    "regions_for",
    "safe_rect",
    "set_active_format",
]
