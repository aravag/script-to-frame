"""Card, Arrow, Callout and Highlight: the blueprint-style line work."""

from __future__ import annotations

import numpy as np
from manim import (
    DOWN,
    LEFT,
    RIGHT,
    UP,
    Animation,
    AnimationGroup,
    Create,
    Dot,
    FadeIn,
    Line,
    Mobject,
    RoundedRectangle,
    SurroundingRectangle,
    VGroup,
    VMobject,
)
from manim import Arrow as ManimArrow

from blueprint.components.core.text import Label
from blueprint.layout import px_to_stroke, px_to_units
from blueprint.theme import Theme, get_theme


class Card(VGroup):
    """Rounded panel, optionally wrapped around content.

    YAML: `show: { component: Card, id: c, width: 4, height: 2, region: aux }`
    """

    def __init__(self, content: Mobject | None = None, width: float | None = None,
                 height: float | None = None, padding: float = 0.3, accent: str | None = None,
                 theme: Theme | None = None) -> None:
        super().__init__()
        theme = theme or get_theme()
        pal = theme.palette
        # Size from the content plus padding unless given explicitly.
        w = width or (content.width + 2 * padding if content else 3.0)
        h = height or (content.height + 2 * padding if content else 2.0)
        self.box = RoundedRectangle(width=w, height=h, corner_radius=theme.corner_radius,
                                    fill_color=pal.panel, fill_opacity=0.92,
                                    stroke_color=accent or pal.line, stroke_opacity=0.9 if accent else 0.25,
                                    stroke_width=px_to_stroke(theme.strokes.line_px))
        self.add(self.box)
        if content is not None:
            content.move_to(self.box)
            self.add(content)
        self.content = content


class Arrow(ManimArrow):
    """Thin technical arrow in line-work color (or an accent).

    YAML: `show: { component: Arrow, id: a, from: btns, to: logits }`
    """

    def __init__(self, start, end, color: str | None = None, emphasis: bool = False,
                 buff: float = 0.1, theme: Theme | None = None, **kwargs) -> None:
        theme = theme or get_theme()
        px = theme.strokes.emphasis_px if emphasis else theme.strokes.line_px
        super().__init__(start, end, buff=buff, color=color or theme.palette.line,
                         stroke_width=px_to_stroke(px), tip_length=px_to_units(22),
                         max_tip_length_to_length_ratio=0.3, max_stroke_width_to_length_ratio=100,
                         **kwargs)


class Callout(VGroup):
    """A short note in a card, with a leader line ending in a dot at what it's about.

    Build it, position it (`callout.move_to(...)` or `scene.place(callout, "footer")`), then call
    `point_to(target)` to draw the leader. Verb: `appear()`.
    YAML: `show: { component: Callout, id: note, text: "...", target: logits.bar_3, region: footer }`
    """

    def __init__(self, text: str, color: str | None = None, max_width: float | None = None,
                 size_px: float | None = None, theme: Theme | None = None) -> None:
        super().__init__()
        self.theme = theme = theme or get_theme()
        self.color = color or theme.palette.yellow
        self.label = Label(text, size_px=size_px, muted=False,
                           max_width=max_width - 0.6 if max_width else None)
        self.card = Card(self.label, padding=0.25, accent=self.color)
        self.base_font_px = self.label.base_font_px
        self.leader = VGroup()
        self.add(self.card)

    def point_to(self, target: Mobject | np.ndarray, side: np.ndarray | None = None,
                 edge: np.ndarray | None = None, elbow: bool = False) -> Callout:
        """Draw a leader from the card to a dot on `target`.

        `edge` (UP/DOWN/LEFT/RIGHT) picks which side of the target the dot sits on; by default the
        side facing the card. `elbow=True` routes the leader at right angles, like a dimension
        line: out of the card sideways, then straight up or down, then into the target. Use it
        when a straight line would cut across labels. Elbows attach to a LEFT or RIGHT edge.
        """
        if isinstance(target, Mobject):
            edge = edge if edge is not None else _facing_side(target, self.card.get_center())
            point = target.get_edge_center(edge)
        else:
            point = np.asarray(target, dtype=float)
        stroke = px_to_stroke(self.theme.strokes.line_px)
        if elbow:
            if edge is None or abs(edge[0]) < 0.5:
                raise ValueError("elbow leaders attach to a LEFT or RIGHT edge of the target")
            turn_x = point[0] + np.sign(edge[0]) * 0.25  # run just outside the target
            side = RIGHT if turn_x > self.card.get_center()[0] else LEFT
            start = self.card.get_edge_center(side)
            line = VMobject(stroke_color=self.color, stroke_width=stroke)
            line.set_points_as_corners([start, [turn_x, start[1], 0], [turn_x, point[1], 0], point])
        else:
            side = side if side is not None else _facing_side(self.card, point)
            start = self.card.get_edge_center(side)
            line = Line(start, point, stroke_color=self.color, stroke_width=stroke)
        dot = Dot(point, radius=px_to_units(7), color=self.color)
        self.remove(self.leader)
        self.leader = VGroup(line, dot)
        self.add(self.leader)
        return self

    def appear(self, run_time: float = 0.8) -> Animation:
        """Card fades in, then the leader draws out to the target."""
        return AnimationGroup(FadeIn(self.card, shift=UP * 0.1), Create(self.leader),
                              lag_ratio=0.5, run_time=run_time)


def _facing_side(box: Mobject, point: np.ndarray) -> np.ndarray:
    """Which edge of `box` faces `point` (up/down preferred, as in dimension drawings)."""
    dx, dy = point[0] - box.get_center()[0], point[1] - box.get_center()[1]
    if abs(dy) * box.width >= abs(dx) * box.height:
        return UP if dy > 0 else DOWN
    return RIGHT if dx > 0 else LEFT


class Highlight(VGroup):
    """Draws attention to a mobject: `kind="box"` (rounded outline + soft fill) or `"underline"`.

    Verb: `appear()`. YAML: `highlight: { target: code.line_3, kind: box, color: yellow }`
    """

    def __init__(self, target: Mobject, kind: str = "box", color: str | None = None,
                 buff: float = 0.08, theme: Theme | None = None) -> None:
        super().__init__()
        theme = theme or get_theme()
        color = color or theme.palette.yellow
        stroke = px_to_stroke(theme.strokes.emphasis_px - 1)
        if kind == "box":
            self.shape = SurroundingRectangle(target, buff=buff, corner_radius=0.06, color=color,
                                              stroke_width=stroke, fill_color=color, fill_opacity=0.10)
        elif kind == "underline":
            left, right = target.get_corner(DOWN + LEFT), target.get_corner(DOWN + RIGHT)
            self.shape = Line(left + DOWN * buff, right + DOWN * buff, color=color, stroke_width=stroke)
        else:
            raise ValueError(f"Highlight kind must be 'box' or 'underline', got {kind!r}")
        self.add(self.shape)

    def appear(self, run_time: float = 0.6) -> Animation:
        return Create(self.shape, run_time=run_time)
