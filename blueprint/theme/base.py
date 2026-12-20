"""Theme dataclasses: every color, font and stroke a component may use lives here."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Palette:
    """Canvas and accent colors (hex strings)."""

    background: str
    grid_minor: str
    grid_minor_opacity: float
    grid_major: str
    grid_major_opacity: float
    text: str
    text_muted: str
    line: str
    blue: str
    yellow: str
    green: str
    red: str
    orange: str
    purple: str
    panel: str = "#131E30"  # card / keycap fill, one step lighter than the background


@dataclass(frozen=True)
class Fonts:
    """Pango family names. Math uses TeX and needs no entry."""

    sans: str
    mono: str
    code: str


@dataclass(frozen=True)
class CodeColors:
    """Editor colors for CodeBlock, keyed by semantic token role."""

    background: str
    title_bar: str
    gutter: str
    gutter_active: str
    text: str
    keyword: str
    function: str
    string: str
    number: str
    type: str
    variable: str
    operator: str
    comment: str
    line_highlight: str
    selection: str
    selection_opacity: float

    def for_role(self, role: str) -> str:
        """Color for a token role name such as 'keyword' (falls back to plain text)."""
        return getattr(self, role, self.text)


@dataclass(frozen=True)
class Strokes:
    """Stroke widths in pixels at 1080p (converted to Manim units by layout.px_to_stroke)."""

    line_px: float = 2.5
    emphasis_px: float = 4.5
    grid_minor_px: float = 1.0
    grid_major_px: float = 1.5


@dataclass(frozen=True)
class Theme:
    name: str
    palette: Palette
    fonts: Fonts
    code: CodeColors
    strokes: Strokes = Strokes()
    corner_radius: float = 0.12  # Manim units; "slightly rounded" cards
