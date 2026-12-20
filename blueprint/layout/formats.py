"""Output format profiles: reel, short and long, with their safe zones.

Units: every format keeps its SHORT edge at 8 Manim units, so 1 unit is 135 px
at 1080p in every format. Sizes written "px" in this library mean pixels at
1080p; 4K and draft renders scale them automatically.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

SHORT_EDGE_UNITS = 8.0
REFERENCE_SHORT_EDGE_PX = 1080
REF_PX_PER_UNIT = REFERENCE_SHORT_EDGE_PX / SHORT_EDGE_UNITS  # 135


@dataclass(frozen=True)
class SafeMargins:
    """Fraction of the frame reserved on each edge (for platform UI or breathing room)."""

    top: float
    bottom: float
    left: float
    right: float


@dataclass(frozen=True)
class FormatProfile:
    name: str
    pixel_width: int
    pixel_height: int
    safe: SafeMargins
    min_body_px: int  # smallest body text (em, px at 1080p) that stays legible on this format
    min_code_px: int  # monospace code is denser, so it gets its own floor
    duration_scale: float  # multiplier on default animation durations
    stacked: bool  # True: main/aux stack vertically; False: side by side
    body_px: int = 48  # default size for labels and callouts
    title_px: int = 76  # default size for titles

    @property
    def is_vertical(self) -> bool:
        return self.pixel_height > self.pixel_width

    @property
    def _units_per_px(self) -> float:
        return SHORT_EDGE_UNITS / min(self.pixel_width, self.pixel_height)

    @property
    def frame_width(self) -> float:
        return self.pixel_width * self._units_per_px

    @property
    def frame_height(self) -> float:
        return self.pixel_height * self._units_per_px

    def at_resolution(self, short_edge_px: int) -> FormatProfile:
        """Same layout at a different pixel size (draft, preview, 4K)."""
        scale = short_edge_px / min(self.pixel_width, self.pixel_height)
        return replace(
            self,
            pixel_width=_even(self.pixel_width * scale),
            pixel_height=_even(self.pixel_height * scale),
        )


def _even(x: float) -> int:
    """Round to an even pixel count (H.264 needs even dimensions)."""
    return int(round(x / 2) * 2)


FORMATS: dict[str, FormatProfile] = {
    "reel": FormatProfile(
        name="reel",
        pixel_width=1080,
        pixel_height=1920,
        safe=SafeMargins(top=0.14, bottom=0.22, left=0.05, right=0.12),
        min_body_px=48,
        min_code_px=34,
        duration_scale=1.0,
        stacked=True,
    ),
    "short": FormatProfile(
        name="short",
        pixel_width=1080,
        pixel_height=1920,
        safe=SafeMargins(top=0.10, bottom=0.18, left=0.05, right=0.14),
        min_body_px=48,
        min_code_px=34,
        duration_scale=1.0,
        stacked=True,
    ),
    "long": FormatProfile(
        name="long",
        pixel_width=1920,
        pixel_height=1080,
        safe=SafeMargins(top=0.05, bottom=0.05, left=0.05, right=0.05),
        min_body_px=32,
        min_code_px=26,
        duration_scale=1.25,
        stacked=False,
        body_px=38,
        title_px=64,
    ),
}

# Render presets from PLAN.md section 13: short-edge pixels and frame rate.
QUALITY_PRESETS: dict[str, tuple[int, int]] = {
    "draft": (480, 15),
    "preview": (720, 30),
    "final": (1080, 60),
}


def get_format(name: str, *, uhd: bool = False) -> FormatProfile:
    """Look up a format by name; uhd=True gives the 4K variant (2160 px short edge)."""
    if name not in FORMATS:
        raise KeyError(f"unknown format {name!r}; choose one of {', '.join(FORMATS)}")
    profile = FORMATS[name]
    return profile.at_resolution(2160) if uhd else profile


def px_to_units(px: float) -> float:
    """Convert 1080p pixels to Manim units."""
    return px / REF_PX_PER_UNIT


def px_to_stroke(px: float) -> float:
    """Convert a 1080p pixel stroke width to Manim's stroke_width.

    Cairo draws stroke_width * 0.01 units, i.e. stroke_width * 1.35 px at 1080p.
    """
    return px / (0.01 * REF_PX_PER_UNIT)


# Measured with 8 units on the short edge: font_size=48 gives a ~90 px em for Pango
# text (IBM Plex cap height 62.8 px / 0.698) and a ~71 px em for TeX (x-height 30.5 px / 0.43).
TEXT_EM_PX_PER_FONT_SIZE = 1.875
TEX_EM_PX_PER_FONT_SIZE = 1.475


def px_to_font_size(px: float) -> float:
    """Manim `font_size` for Text/MarkupText whose em is `px` pixels at 1080p."""
    return px / TEXT_EM_PX_PER_FONT_SIZE


def px_to_tex_size(px: float) -> float:
    """Manim `font_size` for MathTex/Tex whose em is `px` pixels at 1080p."""
    return px / TEX_EM_PX_PER_FONT_SIZE
