"""Named screen regions (title, main, aux, footer, full) computed from a format's safe area.

Coordinates are Manim units with the origin at the frame center.
"""

from __future__ import annotations

from dataclasses import dataclass

from blueprint.layout.formats import FormatProfile

REGION_NAMES = ("title", "main", "aux", "footer", "body", "full")

# Share of the safe area's height given to the title and footer bands.
TITLE_SHARE = {"stacked": 0.11, "side": 0.15}
FOOTER_SHARE = {"stacked": 0.19, "side": 0.14}  # stacked: room for a 3-line callout at 48 px
MAIN_SHARE_SIDE = 0.55  # in long-form, main takes 55% of the width, aux the rest
GAP = 0.25  # units between neighbouring regions


@dataclass(frozen=True)
class Region:
    name: str
    left: float
    right: float
    bottom: float
    top: float

    @property
    def width(self) -> float:
        return self.right - self.left

    @property
    def height(self) -> float:
        return self.top - self.bottom

    @property
    def center(self) -> tuple[float, float, float]:
        return ((self.left + self.right) / 2, (self.bottom + self.top) / 2, 0.0)

    def contains(self, left: float, right: float, bottom: float, top: float, tol: float = 1e-6) -> bool:
        """True if the box lies fully inside this region."""
        return (
            left >= self.left - tol
            and right <= self.right + tol
            and bottom >= self.bottom - tol
            and top <= self.top + tol
        )


def safe_rect(profile: FormatProfile) -> Region:
    """The area where text and key visuals must stay."""
    w, h = profile.frame_width, profile.frame_height
    s = profile.safe
    return Region(
        name="full",
        left=-w / 2 + s.left * w,
        right=w / 2 - s.right * w,
        bottom=-h / 2 + s.bottom * h,
        top=h / 2 - s.top * h,
    )


def regions_for(profile: FormatProfile) -> dict[str, Region]:
    """Split the safe area into named regions; stacked for 9:16, side by side for 16:9."""
    # Step 1: cut a title band off the top and a footer band off the bottom.
    full = safe_rect(profile)
    key = "stacked" if profile.stacked else "side"
    title_bottom = full.top - TITLE_SHARE[key] * full.height
    footer_top = full.bottom + FOOTER_SHARE[key] * full.height
    title = Region("title", full.left, full.right, title_bottom, full.top)
    footer = Region("footer", full.left, full.right, full.bottom, footer_top)

    # Step 2: split what's left into main and aux; "body" is the two together.
    mid_top, mid_bottom = title_bottom - GAP, footer_top + GAP
    body = Region("body", full.left, full.right, mid_bottom, mid_top)
    if profile.stacked:
        split = (mid_top + mid_bottom) / 2
        main = Region("main", full.left, full.right, split + GAP / 2, mid_top)
        aux = Region("aux", full.left, full.right, mid_bottom, split - GAP / 2)
    else:
        split = full.left + MAIN_SHARE_SIDE * full.width
        main = Region("main", full.left, split - GAP / 2, mid_bottom, mid_top)
        aux = Region("aux", split + GAP / 2, full.right, mid_bottom, mid_top)

    return {"title": title, "main": main, "aux": aux, "footer": footer, "body": body, "full": full}
