"""Equation: MathTex whose pieces have names, so steps can write, color or point at single terms."""

from __future__ import annotations

from collections.abc import Sequence

from manim import Animation, AnimationGroup, MathTex, VGroup, Write

from blueprint.layout import get_active_format, px_to_tex_size
from blueprint.theme import Theme, get_theme


class Equation(MathTex):
    """TeX built from named parts. Write sums out term by term, not with Sigma (Rocket's style).

        Equation([("lhs", r"\\mathrm{softmax}(z_1)"), ("eq", "="), ("num", r"{e^{z_1}"),
                  ("over", r"\\over"), ("den", r"e^{z_1} + \\dots + e^{z_n}}")])

    Verbs: `write_parts(names)`, `set_part_color(name, color)`; `part(name)` returns the sub-mobject.
    YAML: `show: { component: Equation, id: eq, parts: [[lhs, "..."], [eq, "="]], region: main }`
    """

    def __init__(self, parts: Sequence[tuple[str, str]], size_px: float | None = None,
                 color: str | None = None, theme: Theme | None = None, **kwargs) -> None:
        theme = theme or get_theme()
        size_px = size_px or get_active_format().body_px * 1.5
        self.names = [name for name, _ in parts]
        if len(set(self.names)) != len(self.names):
            raise ValueError(f"Equation part names must be unique: {self.names}")
        super().__init__(*[tex for _, tex in parts], font_size=px_to_tex_size(size_px),
                         color=color or theme.palette.text, **kwargs)
        self.base_font_px = size_px * 0.7  # sub/superscripts are the smallest legible bits

    def part(self, name: str) -> VGroup:
        if name not in self.names:
            raise KeyError(f"no part {name!r}; parts are {self.names}")
        return self[self.names.index(name)]

    def parts(self, names: Sequence[str]) -> VGroup:
        return VGroup(*[self.part(n) for n in names])

    def set_part_color(self, name: str, color: str) -> Equation:
        """Color one named part (not called `color`: that would shadow Manim's color property)."""
        self.part(name).set_color(color)
        return self

    def write_parts(self, names: Sequence[str], run_time: float = 1.0, lag_ratio: float = 0.6) -> Animation:
        """Write the named parts one after another."""
        return AnimationGroup(*[Write(self.part(n)) for n in names], lag_ratio=lag_ratio, run_time=run_time)
