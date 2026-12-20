"""BlueprintScene: a Manim scene with the active theme, format, regions, grid and narration steps."""

from __future__ import annotations

import logging

from manim import DOWN, Animation, ManimColor, Mobject, MovingCameraScene

from blueprint.components.core.grid import GridBackground
from blueprint.components.core.placement import fit_to
from blueprint.components.core.safe_zones import SafeZoneOverlay
from blueprint.layout import Region, get_active_format, regions_for
from blueprint.sync.estimate import StepTiming
from blueprint.theme import get_theme
from blueprint.theme.fonts import register_bundled_fonts
from blueprint.timeline import Step, StepRecord, default_timing

log = logging.getLogger("blueprint.scene")

# Debug switches the renderer sets before a scene starts (e.g. --safe-zones).
RENDER_FLAGS: dict[str, float | bool] = {"safe_zones": False, "time_offset": 0.0}


class BlueprintScene(MovingCameraScene):
    """Base class for hand-written scenes (the Python escape hatch) and compiled YAML scenes.

    Class attributes:
      grid: "off" | "faint" | "full"
      grid_drift: units/second the grid slides (0 keeps it still)
      formats: formats this scene appears in (e.g. ("long",) for long-form-only scenes)
      pace: speed multiplier for step lengths and default animation durations
      subtitles: show each step's narration as a caption
    """

    grid: str = "faint"
    grid_drift: float = 0.04
    formats: tuple[str, ...] = ("reel", "short", "long")
    pace: float = 1.0  # > 1 plays faster, < 1 slower (set from `pace:` in the script)
    subtitles: bool = False  # show each step's narration as a caption

    def setup(self) -> None:
        super().setup()
        # Step 1: load fonts and read the active theme and format.
        register_bundled_fonts()
        self.theme = get_theme()
        self.profile = get_active_format()
        self.regions: dict[str, Region] = regions_for(self.profile)
        self.step_log: list[StepRecord] = []
        self._step_index = 0

        # Step 2: paint the canvas and lay the grid behind everything.
        self.camera.background_color = ManimColor(self.theme.palette.background)
        if self.grid != "off":
            self.grid_bg = GridBackground(mode=self.grid)
            if self.grid_drift:
                self.grid_bg.drift(self.grid_drift, start_time=float(RENDER_FLAGS["time_offset"]))
            self.add(self.grid_bg)

        # Step 3: debug overlay stays on top of everything.
        if RENDER_FLAGS.get("safe_zones"):
            self.add_foreground_mobject(SafeZoneOverlay())

    # ---- subtitles --------------------------------------------------------

    def set_subtitle(self, text: str | None) -> None:
        """Show `text` as a caption at the bottom of the footer (None removes the current one)."""
        from blueprint.components.core.text import Label

        old = getattr(self, "_subtitle", None)
        if old is not None:
            self.remove_foreground_mobject(old)
            self.remove(old)
            self._subtitle = None
        if not text:
            return
        footer = self.region("footer")
        label = Label(text, size_px=self.profile.min_body_px, muted=False, max_width=footer.width)
        label.set_stroke(self.theme.palette.background, width=6, background=True)  # keeps it readable
        label.move_to(footer.center)
        label.align_to([0, footer.bottom, 0], DOWN)
        self.add_foreground_mobject(label)
        self._subtitle = label

    # ---- layout -----------------------------------------------------------

    def region(self, name: str) -> Region:
        """A named region of the current format (title, main, aux, footer, body, full)."""
        if name not in self.regions:
            raise KeyError(f"unknown region {name!r}; choose one of {', '.join(self.regions)}")
        return self.regions[name]

    def place(self, mob: Mobject, region: str = "main", *, padding: float = 0.1,
              grow: bool = False) -> Mobject:
        """Fit `mob` into a named region (scaled to fit; warns if text gets too small)."""
        return fit_to(mob, self.region(region), profile=self.profile, padding=padding, grow=grow,
                      where=f"{type(self).__name__}/step {self._step_index}/{type(mob).__name__}")

    @property
    def stacked(self) -> bool:
        """True on 9:16 formats, where main and aux stack vertically."""
        return self.profile.stacked

    # ---- timing -----------------------------------------------------------

    def step(self, say: str | None = None, min_duration: float = 0.0) -> Step:
        """Start a narration step; use as `with self.step("...[[mark]]...") as s:`."""
        self._step_index += 1
        return Step(self, say, self._step_index, min_duration)

    def timing_for(self, index: int, say: str | None, min_duration: float) -> StepTiming:
        """Timing for a step. Estimated from word count now; Phase 3 reads timings.json here."""
        return default_timing(say, min_duration, self.pace)

    def dur(self, seconds: float) -> float:
        """A default animation duration, stretched for long-form's calmer pace."""
        return seconds * self.profile.duration_scale / self.pace

    def check_safe_area(self, step_index: int) -> list[str]:
        """Warn about anything on screen outside the safe area (runs at the end of every step).

        Returns the class names flagged, so tests can assert on them. The grid and debug overlay
        are skipped; everything else (including things faded out but still in the scene) is checked.
        """
        safe = self.region("full")
        skip = {getattr(self, "grid_bg", None), *self.foreground_mobjects}
        flagged = []
        for mob in self.mobjects:
            if mob in skip or not (mob.has_points() or mob.submobjects):
                continue
            left, right = mob.get_left()[0], mob.get_right()[0]
            bottom, top = mob.get_bottom()[1], mob.get_top()[1]
            if not safe.contains(left, right, bottom, top, tol=0.05):
                flagged.append(type(mob).__name__)
                log.warning(
                    "%s step %d: %s extends outside the safe area on %s (x %.1f..%.1f, y %.1f..%.1f; "
                    "safe x %.1f..%.1f, y %.1f..%.1f)",
                    type(self).__name__, step_index, type(mob).__name__, self.profile.name,
                    left, right, bottom, top, safe.left, safe.right, safe.bottom, safe.top,
                )
        return flagged

    # ---- camera helpers ---------------------------------------------------

    def focus_on(self, mob: Mobject, zoom: float = 1.6) -> Animation:
        """Animation: move the camera to `mob` and zoom in."""
        frame = self.camera.frame
        return frame.animate.move_to(mob).set(width=self.profile.frame_width / zoom)

    def reset_camera(self) -> Animation:
        """Animation: back to the full frame."""
        frame = self.camera.frame
        return frame.animate.move_to([0, 0, 0]).set(width=self.profile.frame_width)

    def clear_all(self, run_time: float = 0.5) -> None:
        """Fade out everything except the grid."""
        from manim import FadeOut

        keep = {getattr(self, "grid_bg", None), *self.foreground_mobjects}
        mobs = [m for m in self.mobjects if m not in keep]
        if mobs:
            self.play(*[FadeOut(m) for m in mobs], run_time=run_time)
