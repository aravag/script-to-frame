"""Register the bundled OFL fonts with Pango so renders match on every machine."""

from __future__ import annotations

import logging
from pathlib import Path

FONT_DIR = Path(__file__).parent / "fonts"
log = logging.getLogger("blueprint.fonts")

_registered = False


def register_bundled_fonts() -> list[Path]:
    """Register every .ttf/.otf in theme/fonts once per process; returns the files registered."""
    global _registered
    if _registered:
        return []

    # Import lazily: manimpango is heavy and only needed when rendering.
    import manimpango

    # Register each font file; Pango then finds it by family name.
    files = sorted([*FONT_DIR.glob("*.ttf"), *FONT_DIR.glob("*.otf")])
    for path in files:
        manimpango.register_font(str(path))
    _registered = True

    if not files:
        log.warning("No bundled fonts in %s; Pango will fall back to system fonts.", FONT_DIR)
    return files


def check_families(families: list[str]) -> list[str]:
    """Return the families Pango can't find, so a theme can warn instead of silently falling back."""
    import manimpango

    available = set(manimpango.list_fonts())
    return [f for f in families if f not in available]
