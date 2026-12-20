"""Stinger: a short, original, themeable logo animation for intros and outros.

A square is drafted like a blueprint (dimension lines, then the outline), and the
channel name types in beside it. The name is a placeholder until Rocket picks one.
"""

from __future__ import annotations

from manim import (
    DOWN,
    LEFT,
    RIGHT,
    UP,
    Animation,
    AnimationGroup,
    Create,
    FadeIn,
    Line,
    Square,
    Succession,
    Text,
    VGroup,
    Write,
)

from blueprint.layout import px_to_font_size, px_to_stroke
from blueprint.theme import Theme, get_theme

PLACEHOLDER_NAME = "BLUEPRINT"


class Stinger(VGroup):
    """Logo mark + name. Verb: `play_in()`.

    YAML: `show: { component: Stinger, id: logo, name: BLUEPRINT, region: main }`
    """

    def __init__(self, name: str = PLACEHOLDER_NAME, size: float = 1.4, theme: Theme | None = None) -> None:
        super().__init__()
        theme = theme or get_theme()
        pal = theme.palette
        stroke = px_to_stroke(theme.strokes.emphasis_px)
        thin = px_to_stroke(theme.strokes.line_px)

        # The mark: a square with an inner accent square, offset like a drafting detail.
        self.outer = Square(size, stroke_color=pal.line, stroke_width=stroke)
        self.inner = Square(size * 0.45, stroke_color=pal.blue, stroke_width=stroke, fill_color=pal.blue,
                            fill_opacity=0.25).move_to(self.outer.get_corner(UP + RIGHT) + (DOWN + LEFT) * size * 0.3)

        # Dimension lines along the top and left, with end ticks.
        gap = size * 0.15
        top_y = self.outer.get_top()[1] + gap
        left_x = self.outer.get_left()[0] - gap
        tick = size * 0.06
        dims = VGroup(
            Line([self.outer.get_left()[0], top_y, 0], [self.outer.get_right()[0], top_y, 0]),
            Line([self.outer.get_left()[0], top_y - tick, 0], [self.outer.get_left()[0], top_y + tick, 0]),
            Line([self.outer.get_right()[0], top_y - tick, 0], [self.outer.get_right()[0], top_y + tick, 0]),
            Line([left_x, self.outer.get_bottom()[1], 0], [left_x, self.outer.get_top()[1], 0]),
            Line([left_x - tick, self.outer.get_bottom()[1], 0], [left_x + tick, self.outer.get_bottom()[1], 0]),
            Line([left_x - tick, self.outer.get_top()[1], 0], [left_x + tick, self.outer.get_top()[1], 0]),
        ).set_stroke(pal.text_muted, width=thin, opacity=0.8)
        self.dims = dims

        self.name = Text(name, font=theme.fonts.mono, weight="MEDIUM", color=pal.text,
                         font_size=px_to_font_size(size * 135 * 0.42))
        self.mark = VGroup(dims, self.outer, self.inner)
        self.name.next_to(self.mark, RIGHT, buff=size * 0.35)
        self.add(self.mark, self.name)
        self.base_font_px = size * 135 * 0.42

    def play_in(self, run_time: float = 2.0) -> Animation:
        return Succession(
            Create(self.dims, lag_ratio=0.2),
            AnimationGroup(Create(self.outer), FadeIn(self.inner, scale=0.6), lag_ratio=0.5),
            Write(self.name),
            run_time=run_time,
        )
