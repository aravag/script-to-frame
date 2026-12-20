"""NeuralLayer: a small feed-forward network drawn as nodes and edges, flowing left to right."""

from __future__ import annotations

from collections.abc import Sequence

from manim import (
    RIGHT,
    Animation,
    AnimationGroup,
    Circle,
    Create,
    FadeIn,
    Line,
    ShowPassingFlash,
    Succession,
    Text,
    VGroup,
)

from blueprint.layout import get_active_format, px_to_font_size, px_to_stroke
from blueprint.theme import Theme, get_theme


class NeuralLayer(VGroup):
    """Layers of nodes (e.g. [3, 5, 4]) with all-to-all edges; optional labels on the output nodes.

    Verbs: `build()`, `forward()` (a pulse travels through the edges and lights the nodes).
    YAML: `show: { component: NeuralLayer, id: net, layers: [3, 5, 4],
                   output_labels: [LEFT, RIGHT, JUMP, RUN], region: main }`
    """

    def __init__(self, layers: Sequence[int], width: float = 5.0, height: float = 3.5,
                 output_labels: Sequence[str] | None = None, theme: Theme | None = None) -> None:
        super().__init__()
        self.theme = theme = theme or get_theme()
        pal = theme.palette
        size_px = get_active_format().body_px
        self.base_font_px = size_px

        # Step 1: leave room on the right for output labels.
        label_w = (size_px / 135) * 0.62 * max((len(s) for s in output_labels), default=0) + 0.3 \
            if output_labels else 0.0
        net_w = width - label_w
        radius = min(height / (max(layers) * 2.8), net_w / (len(layers) * 4))

        # Step 2: nodes, spaced evenly in each column.
        self.columns: list[VGroup] = []
        for i, count in enumerate(layers):
            x = -width / 2 + radius + (net_w - 2 * radius) * i / max(len(layers) - 1, 1)
            col = VGroup(*[
                Circle(radius=radius, stroke_color=pal.line, stroke_width=px_to_stroke(theme.strokes.line_px),
                       fill_color=pal.panel, fill_opacity=1).move_to([x, 0, 0])
                for _ in range(count)
            ])
            col.arrange(direction=[0, -1, 0], buff=radius * 0.9).move_to([x, 0, 0])
            self.columns.append(col)

        # Step 3: edges between neighbouring columns, faint so nodes stay readable.
        self.edge_groups: list[VGroup] = []
        for left, right in zip(self.columns, self.columns[1:], strict=False):
            edges = VGroup(*[
                Line(a.get_right(), b.get_left(), stroke_color=pal.line, stroke_opacity=0.22,
                     stroke_width=px_to_stroke(1.5))
                for a in left for b in right
            ])
            self.edge_groups.append(edges)

        self.add(*self.edge_groups, *self.columns)
        self.outputs = self.columns[-1]

        # Step 4: labels beside the output nodes.
        self.output_labels = VGroup()
        if output_labels:
            for node, text in zip(self.outputs, output_labels, strict=True):
                label = Text(text, font=theme.fonts.mono, color=pal.text_muted,
                             font_size=px_to_font_size(size_px))
                label.next_to(node, RIGHT, buff=0.2)
                self.output_labels.add(label)
            self.add(self.output_labels)

    def build(self, run_time: float = 1.5) -> Animation:
        """Nodes pop in column by column, then edges draw."""
        cols = [FadeIn(c, lag_ratio=0.1, scale=0.6) for c in self.columns]
        return Succession(
            AnimationGroup(*cols, lag_ratio=0.3),
            AnimationGroup(*[Create(e, lag_ratio=0.01) for e in self.edge_groups],
                           FadeIn(self.output_labels)),
            run_time=run_time,
        )

    def forward(self, run_time: float = 1.5, color: str | None = None) -> Animation:
        """A pulse of light flows through each edge layer and the nodes light up behind it."""
        color = color or self.theme.palette.blue
        stages = []
        for edges, col in zip(self.edge_groups, self.columns[1:], strict=True):
            flash = edges.copy().set_stroke(color, opacity=0.9, width=px_to_stroke(3))
            stages.append(AnimationGroup(
                ShowPassingFlash(flash, time_width=0.5),
                col.animate.set_fill(color, opacity=0.35).set_stroke(color),
                lag_ratio=0.5,
            ))
        first = self.columns[0].animate.set_fill(color, opacity=0.35).set_stroke(color)
        return Succession(first, *stages, run_time=run_time)
