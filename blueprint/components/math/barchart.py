"""BarChart: labelled bars that animate between value sets (e.g. scores -> probabilities)."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
from manim import (
    DOWN,
    UP,
    Animation,
    AnimationGroup,
    DecimalNumber,
    FadeIn,
    GrowFromEdge,
    Line,
    Rectangle,
    Text,
    UpdateFromAlphaFunc,
    VGroup,
    smooth,
)

from blueprint.layout import get_active_format, px_to_font_size, px_to_stroke, px_to_tex_size
from blueprint.theme import Theme, get_theme


class BarChart(VGroup):
    """Bars on a zero line, category labels underneath, value readouts at each bar tip.

    Negative values hang below the zero line in the "problem" color. The y-scale fits the
    current values (or `y_max` if given), so morphing to bigger values rescales smoothly.

    Verbs: `grow()`, `animate_values(values, decimals=None, color=None)`.
    Helpers: `bar_top(i)`, `slot_x(i)` give world positions for arrows and callouts.
    YAML: `show: { component: BarChart, id: logits, values: [2.0, 1.0, 0.1, -1.0],
                   labels: [LEFT, RIGHT, JUMP, RUN], region: aux }`
    """

    def __init__(
        self,
        values: Sequence[float],
        labels: Sequence[str],
        width: float = 6.0,
        height: float = 4.0,
        decimals: int = 1,
        color: str | None = None,
        y_max: float | None = None,
        theme: Theme | None = None,
    ) -> None:
        super().__init__()
        if len(values) != len(labels):
            raise ValueError(f"BarChart got {len(values)} values but {len(labels)} labels")
        self.theme = theme = theme or get_theme()
        pal = theme.palette
        self.values = np.array(values, dtype=float)
        self.decimals = decimals
        self.color = color or pal.blue
        self.y_max = y_max
        n = len(values)
        size_px = min(get_active_format().body_px, width / n * 135 / (max(len(s) for s in labels) * 0.66))
        self.base_font_px = size_px

        # Step 1: an invisible frame records where the chart is after moves and scales.
        self.local_w, self.local_h = width, height
        self.frame_box = Rectangle(width=width, height=height, stroke_opacity=0, fill_opacity=0)

        # Step 2: local geometry: label band at the bottom, readout room above and below the bars.
        label_h = size_px / 135 * 1.5
        readout_h = size_px / 135 * 1.4
        self.plot_bottom = -height / 2 + label_h + readout_h
        self.plot_top = height / 2 - readout_h
        slot = width / n
        self.bar_w = slot * 0.62
        self.xs = np.array([-width / 2 + slot * (i + 0.5) for i in range(n)])

        # Step 3: build the parts; _layout positions them for the current values.
        self.zero_line = Line([-width / 2, 0, 0], [width / 2, 0, 0], color=pal.line,
                              stroke_width=px_to_stroke(theme.strokes.line_px), stroke_opacity=0.8)
        self.bars = VGroup(*[Rectangle(width=self.bar_w, height=1, stroke_width=0) for _ in range(n)])
        self.readouts = VGroup(*[
            DecimalNumber(v, num_decimal_places=decimals, font_size=px_to_tex_size(size_px * 1.1))
            for v in values
        ])
        self.labels = VGroup(*[
            Text(s, font=theme.fonts.mono, color=pal.text_muted, font_size=px_to_font_size(size_px * 0.9))
            .move_to([x, -height / 2 + label_h / 2, 0])
            for s, x in zip(labels, self.xs, strict=True)
        ])
        self.add(self.frame_box, self.zero_line, self.bars, self.readouts, self.labels)
        self._layout(self.values)

    # ---- geometry ----------------------------------------------------------

    def _to_world(self, x: float, y: float) -> np.ndarray:
        """Map local chart coordinates to where the chart currently sits on screen."""
        s = self.frame_box.width / self.local_w
        return self.frame_box.get_center() + np.array([x * s, y * s, 0])

    def _scale(self, values: np.ndarray) -> tuple[float, float]:
        """Local units per value, and the local y of the zero line, for these values."""
        hi = self.y_max if self.y_max is not None else max(values.max(), 0.0)
        lo = min(values.min(), 0.0)
        unit = (self.plot_top - self.plot_bottom) / max(hi - lo, 1e-6)
        return unit, self.plot_bottom + (-lo) * unit

    def _layout(self, values: np.ndarray) -> None:
        """Place the zero line, every bar and its readout for `values` (runs each frame when animating)."""
        red = self.theme.palette.red
        s = self.frame_box.width / self.local_w
        unit, zero_y = self._scale(values)
        self.zero_line.move_to(self._to_world(0, zero_y))
        for bar, readout, x, v in zip(self.bars, self.readouts, self.xs, values, strict=True):
            h = max(abs(v) * unit, 1e-3)
            color = self.color if v >= 0 else red
            bar.stretch_to_fit_height(h * s)
            bar.set_fill(color, opacity=0.9)
            bar.move_to(self._to_world(x, zero_y + (h / 2 if v >= 0 else -h / 2)))
            readout.set_value(v)
            readout.set_color(color)
            readout.next_to(bar, UP if v >= 0 else DOWN, buff=0.1 * s)

    def bar_top(self, i: int) -> np.ndarray:
        """World point at the tip of bar i (top for positive, bottom for negative)."""
        bar = self.bars[i]
        return bar.get_top() if self.values[i] >= 0 else bar.get_bottom()

    def slot_x(self, i: int) -> float:
        return float(self._to_world(self.xs[i], 0)[0])

    # ---- verbs ---------------------------------------------------------------

    def grow(self, run_time: float = 1.2) -> Animation:
        """Zero line and labels fade in, bars grow out of the zero line, readouts follow."""
        bars = [GrowFromEdge(b, DOWN if v >= 0 else UP) for b, v in zip(self.bars, self.values, strict=True)]
        return AnimationGroup(
            FadeIn(self.zero_line), FadeIn(self.labels),
            AnimationGroup(*bars, lag_ratio=0.15),
            FadeIn(self.readouts, lag_ratio=0.15),
            lag_ratio=0.3, run_time=run_time,
        )

    def track(self, values_fn) -> BarChart:
        """Keep the bars following `values_fn()` every frame (e.g. driven by a Slider's tracker)."""

        def update(mob: BarChart) -> None:
            mob.values = np.array(values_fn(), dtype=float)
            mob._layout(mob.values)

        self.add_updater(update)
        return self

    def animate_values(self, values: Sequence[float], decimals: int | None = None,
                       color: str | None = None, run_time: float = 1.5) -> Animation:
        """Morph bars (and their readouts) to new values; the y-scale follows along."""
        start, end = self.values.copy(), np.array(values, dtype=float)
        if len(end) != len(start):
            raise ValueError(f"expected {len(start)} values, got {len(end)}")
        if decimals is not None:
            for r in self.readouts:
                r.num_decimal_places = decimals
            self.decimals = decimals
        if color is not None:
            self.color = color
        self.values = end  # later verbs start from here

        def update(mob: BarChart, alpha: float) -> None:
            mob._layout(start + (end - start) * alpha)

        return UpdateFromAlphaFunc(self, update, run_time=run_time, rate_func=smooth)
