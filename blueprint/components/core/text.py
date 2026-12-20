"""Title and Label: themed text in IBM Plex Sans / Mono."""

from __future__ import annotations

from manim import Text

from blueprint.layout import px_to_font_size
from blueprint.theme import Theme, get_theme


class Title(Text):
    """Scene title in the primary text color.

    YAML: `show: { component: Title, id: t, text: "What is softmax?", region: title }`
    """

    def __init__(self, text: str, size_px: float = 72, theme: Theme | None = None, **kwargs) -> None:
        theme = theme or get_theme()
        kwargs.setdefault("color", theme.palette.text)
        super().__init__(text, font=theme.fonts.sans, weight="SEMIBOLD",
                         font_size=px_to_font_size(size_px), **kwargs)
        self.base_font_px = size_px


class Label(Text):
    """Small caption or annotation. `mono=True` uses IBM Plex Mono for hardware labels and pin names.

    YAML: `show: { component: Label, id: l, text: "logits", muted: true, region: footer }`
    """

    def __init__(
        self,
        text: str,
        size_px: float = 40,
        muted: bool = True,
        mono: bool = False,
        theme: Theme | None = None,
        **kwargs,
    ) -> None:
        theme = theme or get_theme()
        pal = theme.palette
        kwargs.setdefault("color", pal.text_muted if muted else pal.text)
        font = theme.fonts.mono if mono else theme.fonts.sans
        super().__init__(text, font=font, font_size=px_to_font_size(size_px), **kwargs)
        self.base_font_px = size_px
