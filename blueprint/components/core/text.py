"""Title and Label: themed text in IBM Plex Sans / Mono, sized per format by default."""

from __future__ import annotations

import textwrap

from manim import Text

from blueprint.layout import get_active_format, px_to_font_size
from blueprint.theme import Theme, get_theme

# Average advance width of IBM Plex Sans, as a fraction of the em (for wrapping estimates).
SANS_ADVANCE_EM = 0.52


def wrap_to_width(text: str, max_width: float | None, size_px: float) -> str:
    """Insert line breaks so `text` fits in `max_width` units at `size_px` (Pango won't wrap Text)."""
    if max_width is None or "\n" in text:
        return text
    chars = max(8, int(max_width * 135 / (size_px * SANS_ADVANCE_EM)))
    return textwrap.fill(text, width=chars)


class Title(Text):
    """Scene title in the primary text color.

    YAML: `show: { component: Title, id: t, text: "What is softmax?", region: title }`
    """

    def __init__(self, text: str, size_px: float | None = None, color: str | None = None,
                 theme: Theme | None = None, **kwargs) -> None:
        theme = theme or get_theme()
        size_px = size_px or get_active_format().title_px
        super().__init__(text, font=theme.fonts.sans, weight="SEMIBOLD",
                         font_size=px_to_font_size(size_px), color=color or theme.palette.text, **kwargs)
        self.base_font_px = size_px


class Label(Text):
    """Caption or annotation. `mono=True` uses IBM Plex Mono for hardware labels and pin names.

    `max_width` (units) wraps long text onto several lines.
    YAML: `show: { component: Label, id: l, text: "logits", muted: true, region: footer }`
    """

    def __init__(
        self,
        text: str,
        size_px: float | None = None,
        muted: bool = True,
        mono: bool = False,
        color: str | None = None,
        max_width: float | None = None,
        weight: str = "NORMAL",
        theme: Theme | None = None,
        **kwargs,
    ) -> None:
        theme = theme or get_theme()
        pal = theme.palette
        size_px = size_px or get_active_format().body_px
        color = color or (pal.text_muted if muted else pal.text)
        font = theme.fonts.mono if mono else theme.fonts.sans
        super().__init__(wrap_to_width(text, max_width, size_px), font=font, weight=weight,
                         font_size=px_to_font_size(size_px), color=color, line_spacing=0.9, **kwargs)
        self.base_font_px = size_px
