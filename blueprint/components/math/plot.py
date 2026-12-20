"""FunctionPlot: themed axes with a curve, and a dot that can ride up to the curve."""

from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np
from manim import (
    DOWN,
    LEFT,
    RIGHT,
    UP,
    Animation,
    AnimationGroup,
    Axes,
    Create,
    DashedLine,
    DecimalNumber,
    Dot,
    FadeIn,
    MathTex,
    Succession,
    VGroup,
)

from blueprint.layout import get_active_format, px_to_stroke, px_to_tex_size, px_to_units
from blueprint.theme import Theme, get_theme


class FunctionPlot(VGroup):
    """Axes + y = f(x) curve, sized to `width` x `height` units.

    Verbs: `draw()`, `rise(x)` (dot on the x-axis climbs to the curve, value read off the y-axis).
    YAML: `show: { component: FunctionPlot, id: expplot, function: exp, x_range: [-1.5, 2.5],
                   y_range: [0, 8, 2], label: "y = e^x", region: main }`
    """

    def __init__(
        self,
        function: Callable[[float], float],
        x_range: Sequence[float] = (-2, 2, 1),
        y_range: Sequence[float] = (0, 8, 2),
        width: float = 6.0,
        height: float = 4.0,
        label: str | None = None,
        color: str | None = None,
        theme: Theme | None = None,
    ) -> None:
        super().__init__()
        self.theme = theme = theme or get_theme()
        pal = theme.palette
        self.function = function
        self.color = color or pal.blue
        self.size_px = get_active_format().body_px

        # Step 1: axes in line-work color, ticks labelled in muted TeX.
        tick_size = px_to_tex_size(self.size_px * 0.9)
        self.axes = Axes(
            x_range=list(x_range), y_range=list(y_range), x_length=width, y_length=height, tips=False,
            axis_config={"color": pal.line, "stroke_width": px_to_stroke(theme.strokes.line_px),
                         "stroke_opacity": 0.7, "font_size": tick_size, "include_numbers": True,
                         "tick_size": px_to_units(8)},
        )
        self.axes.x_axis.numbers.set_color(pal.text_muted)
        self.axes.y_axis.numbers.set_color(pal.text_muted)

        # Step 2: the curve, clipped to the visible y range.
        x_lo, x_hi = x_range[0], x_range[1]
        y_hi = y_range[1]
        x_max = x_hi
        if function(x_hi) > y_hi:  # stop where the curve leaves the top of the plot
            xs = np.linspace(x_lo, x_hi, 400)
            inside = xs[np.array([function(x) for x in xs]) <= y_hi]
            x_max = float(inside.max()) if len(inside) else x_hi
        self.curve = self.axes.plot(function, x_range=[x_lo, x_max], color=self.color,
                                    stroke_width=px_to_stroke(theme.strokes.emphasis_px))
        self.add(self.axes, self.curve)

        # Step 3: optional label near the top of the curve.
        self.label = None
        if label:
            self.label = MathTex(label, font_size=px_to_tex_size(self.size_px * 1.2), color=self.color)
            self.label.next_to(self.axes.c2p(x_max, function(x_max)), LEFT, buff=0.25)
            self.add(self.label)
        self.base_font_px = self.size_px  # tick numbers are secondary, so judge legibility by body size

    def c2p(self, x: float, y: float) -> np.ndarray:
        return self.axes.c2p(x, y)

    def draw(self, run_time: float = 1.5) -> Animation:
        anims = [Create(self.axes), Create(self.curve)]
        if self.label is not None:
            anims.append(FadeIn(self.label))
        return Succession(*anims, run_time=run_time)

    def rise(self, x: float, color: str | None = None, decimals: int = 3,
             run_time: float = 1.2) -> tuple[VGroup, Animation]:
        """A dot appears at (x, 0), climbs to (x, f(x)); a dashed guide reads the value off the y-axis.

        Returns (the new mobjects, the animation) so the scene can keep or clear them.
        """
        pal = self.theme.palette
        color = color or pal.yellow
        y = self.function(x)
        dot = Dot(self.c2p(x, 0), radius=px_to_units(10), color=color)
        top = self.c2p(x, y)
        stem = DashedLine(self.c2p(x, 0), top, color=color, stroke_width=px_to_stroke(2), stroke_opacity=0.7)
        guide = DashedLine(top, self.c2p(0, y), color=color, stroke_width=px_to_stroke(2), stroke_opacity=0.7)
        value = DecimalNumber(y, num_decimal_places=decimals, color=color,
                              font_size=px_to_tex_size(self.size_px * 0.95))
        # Readout to the lower right of the point (empty space under a rising curve); for points
        # almost on the x-axis, above-right instead so it doesn't sit on the axis.
        near_axis = y < (self.axes.y_range[1] - self.axes.y_range[0]) * 0.08
        if near_axis:  # above-left: the rising curve is to the right, so that corner is empty
            value.next_to(top, UP + LEFT, buff=0.1)
        else:
            value.next_to(top, RIGHT, buff=0.15).shift(DOWN * value.height * 0.7)
        group = VGroup(stem, guide, value, dot)
        anim = Succession(
            FadeIn(dot, scale=0.5, run_time=run_time * 0.15),
            AnimationGroup(dot.animate.move_to(top), Create(stem), run_time=run_time * 0.5),
            AnimationGroup(Create(guide), FadeIn(value, shift=DOWN * 0.05), run_time=run_time * 0.35),
        )
        return group, anim
