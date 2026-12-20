"""Theme registry and the active theme that every component reads from."""

from __future__ import annotations

from blueprint.theme.base import CodeColors, Fonts, Palette, Strokes, Theme
from blueprint.theme.blueprint3b1b import BLUEPRINT_3B1B

THEMES: dict[str, Theme] = {BLUEPRINT_3B1B.name: BLUEPRINT_3B1B}

_active: Theme = BLUEPRINT_3B1B


def get_theme() -> Theme:
    """The theme components should color themselves with right now."""
    return _active


def set_theme(theme: Theme | str) -> Theme:
    """Switch the active theme by object or registered name."""
    global _active
    _active = THEMES[theme] if isinstance(theme, str) else theme
    return _active


__all__ = [
    "CodeColors",
    "Fonts",
    "Palette",
    "Strokes",
    "Theme",
    "THEMES",
    "get_theme",
    "set_theme",
]
