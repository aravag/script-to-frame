"""SafeZoneOverlay: debug overlay (--safe-zones) showing reserved platform UI and regions."""

from __future__ import annotations

from manim import DashedVMobject, Rectangle, Text, VGroup

from blueprint.layout import FormatProfile, Region, get_active_format, px_to_stroke, regions_for
from blueprint.theme import Theme, get_theme


class SafeZoneOverlay(VGroup):
    """Shades the reserved edges red and outlines each named region.

    Meant to be compared against a real phone screenshot; margins live in layout/formats.py.
    """

    def __init__(self, profile: FormatProfile | None = None, theme: Theme | None = None) -> None:
        super().__init__()
        profile = profile or get_active_format()
        theme = theme or get_theme()
        pal = theme.palette
        regions = regions_for(profile)
        full = regions["full"]
        w, h = profile.frame_width, profile.frame_height

        # Step 1: shade the four reserved bands (outside the safe rect).
        bands = [
            (-w / 2, w / 2, full.top, h / 2),          # top
            (-w / 2, w / 2, -h / 2, full.bottom),      # bottom
            (-w / 2, full.left, full.bottom, full.top),  # left
            (full.right, w / 2, full.bottom, full.top),  # right
        ]
        for left, right, bottom, top in bands:
            if right - left > 1e-6 and top - bottom > 1e-6:
                self.add(_box(left, right, bottom, top, fill=pal.red, fill_opacity=0.18))

        # Step 2: outline the safe rect and each region with a dashed line and a small name tag.
        for name, region in regions.items():
            color = pal.red if name == "full" else pal.yellow
            self.add(_outline(region, color))
            if name != "full":
                tag = Text(name, font=theme.fonts.mono, font_size=20, color=color)
                tag.move_to([region.left + 0.08, region.top - 0.08, 0], aligned_edge=[-1, 1, 0])
                self.add(tag)


def _box(left, right, bottom, top, fill, fill_opacity) -> Rectangle:
    rect = Rectangle(width=right - left, height=top - bottom, stroke_width=0,
                     fill_color=fill, fill_opacity=fill_opacity)
    return rect.move_to([(left + right) / 2, (bottom + top) / 2, 0])


def _outline(region: Region, color: str) -> DashedVMobject:
    rect = Rectangle(width=region.width, height=region.height, stroke_color=color,
                     stroke_width=px_to_stroke(2), fill_opacity=0).move_to(region.center)
    return DashedVMobject(rect, num_dashes=60)
