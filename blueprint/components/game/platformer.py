"""An original, generic platformer: a blocky robot agent, a spiky crawler enemy, plain tiles.

Deliberately not any real game's characters or art (PLAN.md section 9, Media).
"""

from __future__ import annotations

import numpy as np
from manim import (
    UP,
    Animation,
    ArcBetweenPoints,
    Circle,
    Line,
    MoveAlongPath,
    Polygon,
    Rectangle,
    RoundedRectangle,
    Square,
    VGroup,
)

from blueprint.layout import px_to_stroke
from blueprint.theme import Theme, get_theme


class Agent(VGroup):
    """Blocky robot: square body, dark visor with two pixel eyes, antenna, two feet."""

    def __init__(self, size: float = 0.8, theme: Theme | None = None) -> None:
        super().__init__()
        theme = theme or get_theme()
        pal = theme.palette
        s = size
        body = RoundedRectangle(width=s, height=s * 0.9, corner_radius=s * 0.12, fill_color=pal.blue,
                                fill_opacity=1, stroke_width=0)
        visor = RoundedRectangle(width=s * 0.72, height=s * 0.3, corner_radius=s * 0.06,
                                 fill_color=pal.background, fill_opacity=1, stroke_width=0)
        visor.move_to(body.get_center() + UP * s * 0.12)
        eyes = VGroup(*[Square(s * 0.1, fill_color=pal.text, fill_opacity=1, stroke_width=0)
                        for _ in range(2)])
        eyes.arrange(buff=s * 0.18).move_to(visor).shift(np.array([s * 0.06, 0, 0]))
        antenna = Line(body.get_top(), body.get_top() + UP * s * 0.22, color=pal.line,
                       stroke_width=px_to_stroke(theme.strokes.line_px))
        bulb = Circle(radius=s * 0.06, fill_color=pal.yellow, fill_opacity=1, stroke_width=0)
        bulb.move_to(antenna.get_end())
        feet = VGroup(*[Rectangle(width=s * 0.26, height=s * 0.12, fill_color=pal.line, fill_opacity=1,
                                  stroke_width=0) for _ in range(2)])
        feet.arrange(buff=s * 0.22).next_to(body, direction=-UP, buff=0)
        self.add(antenna, bulb, body, visor, eyes, feet)


class Enemy(VGroup):
    """Spiky crawler: a low red block with three spikes and angry eyes."""

    def __init__(self, size: float = 0.7, theme: Theme | None = None) -> None:
        super().__init__()
        theme = theme or get_theme()
        pal = theme.palette
        s = size
        # Outline: flat bottom, three spikes along the top.
        w, h, spike = s * 1.1, s * 0.5, s * 0.3
        pts = [[-w / 2, 0, 0], [w / 2, 0, 0], [w / 2, h, 0]]
        for i in range(3, 0, -1):
            x_right = -w / 2 + w * i / 3
            x_mid = x_right - w / 6
            pts += [[x_mid, h + spike, 0], [x_right - w / 3, h, 0]]
        body = Polygon(*pts, fill_color=pal.red, fill_opacity=1, stroke_width=0)
        eyes = VGroup(*[Circle(radius=s * 0.08, fill_color=pal.text, fill_opacity=1, stroke_width=0)
                        for _ in range(2)])
        eyes.arrange(buff=s * 0.18).move_to([0, h * 0.5, 0])
        brow_w = px_to_stroke(theme.strokes.emphasis_px)
        brows = VGroup(
            Line([-s * 0.3, h * 0.85, 0], [-s * 0.08, h * 0.7, 0], color=pal.background, stroke_width=brow_w),
            Line([s * 0.3, h * 0.85, 0], [s * 0.08, h * 0.7, 0], color=pal.background, stroke_width=brow_w),
        )
        self.add(body, eyes, brows)


class Level(VGroup):
    """A strip of ground tiles with the agent on the left and an enemy ahead.

    Verbs: `step_agent(dx)`, `hop_over_enemy()`.
    YAML: `show: { component: Level, id: level, region: main }`
    """

    def __init__(self, width: float = 7.0, height: float = 3.0, theme: Theme | None = None) -> None:
        super().__init__()
        theme = theme or get_theme()
        pal = theme.palette
        tile = height * 0.2

        # Ground: one row of square tiles with a thin top edge, like a blueprint of bricks.
        n = int(np.ceil(width / tile))
        tiles = VGroup(*[Square(tile, fill_color=pal.panel, fill_opacity=1, stroke_color=pal.line,
                                stroke_opacity=0.35, stroke_width=px_to_stroke(1.5)) for _ in range(n)])
        tiles.arrange(buff=0).move_to([0, -height / 2 + tile / 2, 0])
        tiles.stretch_to_fit_width(width)
        self.ground_y = tiles.get_top()[1]

        # A floating platform for some depth.
        platform = VGroup(*[Square(tile * 0.8, fill_color=pal.panel, fill_opacity=1, stroke_color=pal.line,
                                   stroke_opacity=0.35, stroke_width=px_to_stroke(1.5)) for _ in range(3)])
        platform.arrange(buff=0).move_to([width * 0.3, self.ground_y + height * 0.42, 0])

        # Characters standing on the ground.
        self.agent = Agent(size=height * 0.22, theme=theme)
        self.agent.move_to([-width * 0.3, 0, 0]).align_to([0, self.ground_y, 0], -UP)
        self.enemy = Enemy(size=height * 0.22, theme=theme)
        self.enemy.move_to([width * 0.08, 0, 0]).align_to([0, self.ground_y, 0], -UP)
        self.add(tiles, platform, self.enemy, self.agent)
        self.tiles = tiles

    def step_agent(self, dx: float, run_time: float = 0.6) -> Animation:
        return self.agent.animate(run_time=run_time).shift(np.array([dx, 0, 0]))

    def hop_over_enemy(self, run_time: float = 1.0) -> Animation:
        """Arc the agent over the enemy, landing the same distance past it."""
        start = self.agent.get_center()
        land_x = 2 * self.enemy.get_center()[0] - start[0]
        end = np.array([land_x, start[1], 0])
        path = ArcBetweenPoints(start, end, angle=-np.pi * 0.75)
        return MoveAlongPath(self.agent, path, run_time=run_time)
