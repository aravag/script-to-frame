"""GridBackground: the faint engineering-blueprint grid behind every scene."""

from __future__ import annotations

import numpy as np
from manim import Line, VGroup

from blueprint.layout import FormatProfile, get_active_format, px_to_stroke
from blueprint.theme import Theme, get_theme

# How strong each grid mode is, relative to the theme's opacities.
GRID_MODES = {"off": 0.0, "faint": 0.8, "full": 1.3}


class GridBackground(VGroup):
    """Blueprint grid: minor lines every `minor` units, a major line every `major_every`.

    YAML: set per scene with `grid: off | faint | full`.
    Verbs: `drift(speed)` makes the grid slide slowly so it feels alive but never competes.
    """

    def __init__(
        self,
        mode: str = "faint",
        minor: float = 0.25,
        major_every: int = 4,
        profile: FormatProfile | None = None,
        theme: Theme | None = None,
    ) -> None:
        super().__init__()
        if mode not in GRID_MODES:
            raise ValueError(f"grid mode must be one of {list(GRID_MODES)}, got {mode!r}")
        profile = profile or get_active_format()
        theme = theme or get_theme()
        self.mode = mode
        self.major = minor * major_every
        self._offset = np.zeros(3)

        # Step 1: cover the frame plus one major cell on each side, so drifting never shows an edge.
        half_w = profile.frame_width / 2 + self.major
        half_h = profile.frame_height / 2 + self.major
        strength = GRID_MODES[mode]
        pal, strokes = theme.palette, theme.strokes

        # Step 2: build vertical and horizontal lines; every `major_every`th one is a major line.
        n_x = int(np.ceil(half_w / minor))
        n_y = int(np.ceil(half_h / minor))
        for i in range(-n_x, n_x + 1):
            self.add(self._line(i, major_every, [i * minor, -half_h, 0], [i * minor, half_h, 0],
                                pal, strokes, strength))
        for j in range(-n_y, n_y + 1):
            self.add(self._line(j, major_every, [-half_w, j * minor, 0], [half_w, j * minor, 0],
                                pal, strokes, strength))

    @staticmethod
    def _line(index, major_every, start, end, pal, strokes, strength) -> Line:
        """One grid line, styled as major or minor."""
        is_major = index % major_every == 0
        color = pal.grid_major if is_major else pal.grid_minor
        opacity = (pal.grid_major_opacity if is_major else pal.grid_minor_opacity) * strength
        width = strokes.grid_major_px if is_major else strokes.grid_minor_px
        return Line(start, end, stroke_color=color, stroke_width=px_to_stroke(width),
                    stroke_opacity=opacity)

    def drift(self, speed: float = 0.04, direction: tuple[float, float] = (1.0, 0.6),
              start_time: float = 0.0) -> GridBackground:
        """Slide the grid slowly forever (units/second); wraps every major cell so it never ends.

        `start_time` is where this scene starts in the whole video, so the grid
        doesn't jump at cuts between scenes.
        """
        step = np.array([*direction, 0.0])
        step = step / np.linalg.norm(step) * speed

        # Start where the previous scene's grid left off.
        initial = np.mod(step * start_time, self.major)
        initial[2] = 0.0
        self.shift(initial)
        self._offset = initial.copy()

        # Each frame: move a little, and jump back one major cell once we've drifted that far.
        def update(mob: GridBackground, dt: float) -> None:
            delta = step * dt
            mob._offset += delta
            mob.shift(delta)
            for axis in (0, 1):
                if abs(mob._offset[axis]) >= mob.major:
                    back = np.zeros(3)
                    back[axis] = -np.sign(mob._offset[axis]) * mob.major
                    mob._offset += back
                    mob.shift(back)

        self.add_updater(update)
        return self
