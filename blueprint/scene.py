"""BlueprintScene: a Manim Scene with the active theme, format, regions and grid wired in."""

from __future__ import annotations

from manim import ManimColor, Mobject, Scene

from blueprint.components.core.grid import GridBackground
from blueprint.components.core.placement import fit_to
from blueprint.components.core.safe_zones import SafeZoneOverlay
from blueprint.layout import Region, get_active_format, regions_for
from blueprint.theme import get_theme
from blueprint.theme.fonts import register_bundled_fonts

# Debug switches the renderer sets before a scene starts (e.g. --safe-zones).
RENDER_FLAGS: dict[str, bool] = {"safe_zones": False}


class BlueprintScene(Scene):
    """Base class for hand-written scenes (the Python escape hatch) and compiled YAML scenes.

    Class attributes:
      grid: "off" | "faint" | "full"
      grid_drift: units/second the grid slides (0 to keep it still)
    """

    grid: str = "faint"
    grid_drift: float = 0.04

    def setup(self) -> None:
        # Step 1: load fonts and read the active theme and format.
        register_bundled_fonts()
        self.theme = get_theme()
        self.profile = get_active_format()
        self.regions: dict[str, Region] = regions_for(self.profile)

        # Step 2: paint the canvas and lay the grid behind everything.
        self.camera.background_color = ManimColor(self.theme.palette.background)
        if self.grid != "off":
            self.grid_bg = GridBackground(mode=self.grid)
            if self.grid_drift:
                self.grid_bg.drift(self.grid_drift)
            self.add(self.grid_bg)

        # Step 3: debug overlay stays on top of everything.
        if RENDER_FLAGS.get("safe_zones"):
            self.add_foreground_mobject(SafeZoneOverlay())

    def region(self, name: str) -> Region:
        """A named region of the current format (title, main, aux, footer, full)."""
        if name not in self.regions:
            raise KeyError(f"unknown region {name!r}; choose one of {', '.join(self.regions)}")
        return self.regions[name]

    def place(self, mob: Mobject, region: str = "main", *, padding: float = 0.1,
              grow: bool = False) -> Mobject:
        """Fit `mob` into a named region (scaled to fit, never below legible text size)."""
        return fit_to(mob, self.region(region), profile=self.profile, padding=padding, grow=grow,
                      where=f"{type(self).__name__}/{type(mob).__name__}")
