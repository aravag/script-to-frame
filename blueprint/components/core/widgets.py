"""Counter, ButtonRow and Slider: small interactive-looking widgets."""

from __future__ import annotations

from collections.abc import Sequence

from manim import (
    DOWN,
    RIGHT,
    UP,
    Animation,
    AnimationGroup,
    ChangeDecimalToValue,
    DecimalNumber,
    Dot,
    FadeIn,
    Line,
    Rectangle,
    RoundedRectangle,
    Succession,
    Text,
    ValueTracker,
    VGroup,
)

from blueprint.components.core.text import Label
from blueprint.layout import get_active_format, px_to_font_size, px_to_stroke, px_to_tex_size, px_to_units
from blueprint.theme import Theme, get_theme


class Counter(VGroup):
    """A label and an animated number, e.g. "sum = 1.000".

    Verb: `count_to(value)`. YAML: `call: { target: total, verb: count_to, args: { value: 1.0 } }`
    """

    def __init__(self, label: str, value: float = 0.0, decimals: int = 3, size_px: float | None = None,
                 color: str | None = None, theme: Theme | None = None) -> None:
        super().__init__()
        theme = theme or get_theme()
        size_px = size_px or get_active_format().body_px
        self.text = Label(label, size_px=size_px, muted=False)
        self.number = DecimalNumber(value, num_decimal_places=decimals,
                                    font_size=px_to_tex_size(size_px * 1.15),
                                    color=color or theme.palette.green)
        self.add(self.text, self.number)
        self.arrange(RIGHT, buff=0.2)
        self.number.align_to(self.text, DOWN)
        self.base_font_px = size_px

    def count_to(self, value: float, run_time: float = 1.0) -> Animation:
        return ChangeDecimalToValue(self.number, value, run_time=run_time)


class ButtonRow(VGroup):
    """A row of keycaps (e.g. LEFT · RIGHT · JUMP · RUN) that can light up and show probabilities.

    Verbs: `light(i)`, `unlight(i)`, `show_probs(probs)`, `roulette(order, final)`.
    YAML: `show: { component: ButtonRow, id: btns, labels: [LEFT, RIGHT, JUMP, RUN], region: main }`
    """

    def __init__(self, labels: Sequence[str], width: float = 6.0, theme: Theme | None = None) -> None:
        super().__init__()
        self.theme = theme = theme or get_theme()
        pal = theme.palette
        n = len(labels)
        gap = width * 0.04
        key_w = (width - gap * (n - 1)) / n
        key_h = key_w * 0.52
        # Text size from the key width, so 4 keys fit side by side on a phone.
        size_px = min(get_active_format().body_px, key_w * 135 / (max(len(s) for s in labels) * 0.68))

        self.keys = VGroup()
        self.labels = VGroup()
        for label in labels:
            cap = RoundedRectangle(width=key_w, height=key_h, corner_radius=key_h * 0.18,
                                   fill_color=pal.panel, fill_opacity=1, stroke_color=pal.line,
                                   stroke_opacity=0.55, stroke_width=px_to_stroke(theme.strokes.line_px))
            text = Text(label, font=theme.fonts.mono, weight="MEDIUM", color=pal.text,
                        font_size=px_to_font_size(size_px)).move_to(cap)
            self.keys.add(cap)
            self.labels.add(text)
        VGroup(*[VGroup(k, t) for k, t in zip(self.keys, self.labels, strict=True)]).arrange(RIGHT, buff=gap)
        self.probs = VGroup()
        self.add(self.keys, self.labels)
        self.base_font_px = size_px
        self.key_h = key_h

    def light(self, i: int, color: str | None = None, run_time: float = 0.3) -> Animation:
        color = color or self.theme.palette.yellow
        return AnimationGroup(
            self.keys[i].animate.set_fill(color, opacity=0.28).set_stroke(color, opacity=1),
            self.labels[i].animate.set_color(color),
            run_time=run_time,
        )

    def unlight(self, i: int, run_time: float = 0.3) -> Animation:
        pal = self.theme.palette
        return AnimationGroup(
            self.keys[i].animate.set_fill(pal.panel, opacity=1).set_stroke(pal.line, opacity=0.55),
            self.labels[i].animate.set_color(pal.text),
            run_time=run_time,
        )

    def show_probs(self, probs: Sequence[float] | None = None, run_time: float = 1.0) -> Animation:
        """Little bars under each key with a percentage readout (built by `build_probs` if needed)."""
        if probs is not None or not len(self.probs):
            self.build_probs(probs)
        anims = [AnimationGroup(FadeIn(g[0], shift=UP * 0.1, scale=0.5), FadeIn(g[1])) for g in self.probs]
        return AnimationGroup(*anims, lag_ratio=0.15, run_time=run_time)

    def build_probs(self, probs: Sequence[float]) -> VGroup:
        """Make the probability bars without showing them, so a layout can leave room for them.

        They are not part of the row (show them with `show_probs()`); include `row.probs` in any
        group you fit to a region.
        """
        pal = self.theme.palette
        max_h = self.key_h * 1.3
        # All bars stand on one baseline below the keys and grow up toward them.
        baseline = self.keys.get_bottom()[1] - 0.2 - max_h
        self.probs = VGroup()
        for key, p in zip(self.keys, probs, strict=True):
            h = max(max_h * p, 0.02)
            bar = Rectangle(width=key.width * 0.5, height=h, stroke_width=0,
                            fill_color=pal.green, fill_opacity=0.9)
            bar.move_to([key.get_center()[0], baseline + h / 2, 0])
            pct = Text(f"{p * 100:.1f}%", font=self.theme.fonts.mono, color=pal.green,
                       font_size=px_to_font_size(self.base_font_px * 0.85))
            pct.move_to([key.get_center()[0], baseline - 0.1 - pct.height / 2, 0])
            self.probs.add(VGroup(bar, pct))
        return self.probs

    def roulette(self, order: Sequence[int], final: int, step_time: float = 0.12) -> Animation:
        """Flick a highlight across keys in `order`, landing on `final` (a random sample, visually)."""
        flicks = []
        for i in order:
            flicks.append(self.light(i, run_time=step_time))
            flicks.append(self.unlight(i, run_time=step_time))
        flicks.append(self.light(final, run_time=0.3))
        return Succession(*flicks)


class Slider(VGroup):
    """A labeled slider (e.g. temperature T) driven by `self.tracker`.

    Verb: `slide_to(value)`. YAML: `call: { target: temp, verb: slide_to, args: { value: 0.3 } }`
    """

    def __init__(self, label: str, min_value: float, max_value: float, value: float, width: float = 4.0,
                 decimals: int = 1, theme: Theme | None = None) -> None:
        super().__init__()
        theme = theme or get_theme()
        pal = theme.palette
        size_px = get_active_format().body_px
        self.min_value, self.max_value = min_value, max_value
        self.tracker = ValueTracker(value)

        # Track, knob and readout; the knob and number follow the tracker.
        self.track = Line([-width / 2, 0, 0], [width / 2, 0, 0], color=pal.line,
                          stroke_width=px_to_stroke(theme.strokes.emphasis_px), stroke_opacity=0.6)
        self.knob = Dot(radius=px_to_units(16), color=pal.yellow)
        self.name = Label(label, size_px=size_px, muted=False)
        self.number = DecimalNumber(value, num_decimal_places=decimals, color=pal.yellow,
                                    font_size=px_to_tex_size(size_px * 1.1))
        self.name.next_to(self.track, UP, buff=0.35).align_to(self.track, [-1, 0, 0])
        self.knob.add_updater(lambda m: m.move_to(self.track.point_from_proportion(self._proportion())))
        self.number.add_updater(lambda m: m.set_value(self.tracker.get_value()).next_to(self.name, RIGHT, 0.2))
        self.add(self.track, self.name, self.number, self.knob)
        self.knob.update()
        self.number.update()
        self.base_font_px = size_px

    def _proportion(self) -> float:
        v = self.tracker.get_value()
        return min(max((v - self.min_value) / (self.max_value - self.min_value), 0.0), 1.0)

    def slide_to(self, value: float, run_time: float = 1.5) -> Animation:
        return self.tracker.animate(run_time=run_time).set_value(value)
