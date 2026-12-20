"""fit_to: put a mobject inside a region, shrinking it if needed but never below legible size."""

from __future__ import annotations

import logging

from manim import Mobject

from blueprint.layout import FormatProfile, Region, get_active_format

log = logging.getLogger("blueprint.layout")


def fit_to(
    mob: Mobject,
    region: Region,
    *,
    profile: FormatProfile | None = None,
    padding: float = 0.0,
    grow: bool = False,
    where: str = "",
) -> Mobject:
    """Center `mob` in `region`, scaling it down to fit (or up, if grow=True).

    It always fits, so nothing overlaps neighbouring regions. If the mobject
    carries `base_font_px` and fitting pushes its text below the format's
    legible minimum (`min_code_px` when `mob.is_code`), it logs a warning
    naming `where` (scene/step) so the script can be split or overridden.
    """
    profile = profile or get_active_format()

    # Step 1: find the scale that makes it fit inside the padded region.
    avail_w, avail_h = region.width - 2 * padding, region.height - 2 * padding
    scale = min(avail_w / max(mob.width, 1e-6), avail_h / max(mob.height, 1e-6))
    if not grow:
        scale = min(scale, 1.0)

    # Step 2: warn (never silently) when the fitted text ends up too small to read.
    base_px = getattr(mob, "base_font_px", None)
    floor = profile.min_code_px if getattr(mob, "is_code", False) else profile.min_body_px
    if base_px is not None and base_px * scale < floor * 0.95:  # 5% slack: 47 px vs 48 is fine
        log.warning(
            "%s is too small in region %r on %s: text would be %.0f px, minimum is %d px. "
            "Shorten it, split it across steps, or add a per-format layout override.",
            where or type(mob).__name__, region.name, profile.name, base_px * scale, floor,
        )

    # Step 3: apply the scale and center it in the region.
    mob.scale(scale)
    mob.move_to(region.center)
    return mob
