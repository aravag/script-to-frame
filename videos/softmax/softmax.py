"""What is softmax?  (Phase 1: hand-written in Python; Phase 2 ports it to script.yaml.)

Every `say` line is a DRAFT for Rocket to rewrite. Keep each one a single sentence so
its [[marks]] are easy to place. Numbers on screen follow PLAN.md section 11 exactly.

Render from the repo root:
    .venv\\Scripts\\python.exe videos\\softmax\\softmax.py --format reel long --quality preview --stills
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from manim import (
    DOWN,
    LEFT,
    RIGHT,
    UP,
    AnimationGroup,
    Brace,
    Circumscribe,
    FadeIn,
    FadeOut,
    Indicate,
    MathTex,
    Rectangle,
    TransformFromCopy,
    VGroup,
    Write,
)

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from blueprint import BlueprintScene  # noqa: E402
from blueprint import components as bp  # noqa: E402
from blueprint.layout import px_to_tex_size  # noqa: E402

# ---- the numbers (section 11) ------------------------------------------------

LABELS = ["LEFT", "RIGHT", "JUMP", "RUN"]
LOGITS = np.array([2.0, 1.0, 0.1, -1.0])
EXPS = np.exp(LOGITS)  # [7.389, 2.718, 1.105, 0.368]
TOTAL = EXPS.sum()  # 11.580
PROBS = EXPS / TOTAL  # [0.638, 0.235, 0.095, 0.032]

assert np.allclose(np.round(EXPS, 3), [7.389, 2.718, 1.105, 0.368])
assert round(TOTAL, 3) == 11.580
assert np.allclose(np.round(PROBS, 3), [0.638, 0.235, 0.095, 0.032])

SOFTMAX_CODE = """import numpy as np

def softmax(z):
    e = np.exp(z - np.max(z))
    return e / e.sum()
"""


def softmax(z: np.ndarray) -> np.ndarray:
    e = np.exp(z - np.max(z))
    return e / e.sum()


# ---- shared builders (identical layout across scene cuts) ----------------------


def scores_chart(scene: BlueprintScene, values, decimals: int, color: str | None = None,
                 region: str = "aux", y_max: float | None = None) -> bp.BarChart:
    """The per-button bar chart, fitted to a region."""
    r = scene.region(region)
    chart = bp.BarChart(values, LABELS, width=r.width, height=r.height * 0.92, decimals=decimals,
                        color=color, y_max=y_max)
    scene.place(chart, region)
    return chart


def step_title(scene: BlueprintScene, number: int, text: str, color: str) -> bp.Title:
    """"Step N: ..." with the step number in its accent color (blue = step 1, yellow = step 2)."""
    prefix = f"Step {number}:"
    title = bp.Title(f"{prefix} {text}", t2c={prefix: color})
    scene.place(title, "title")
    return title


def game_layout(scene: BlueprintScene, with_probs: bool) -> tuple[bp.Level, bp.ButtonRow]:
    """Level on top, button row below, fitted into the body region."""
    body = scene.region("body")
    level = bp.Level(width=body.width, height=body.height * (0.42 if scene.stacked else 0.5))
    buttons = bp.ButtonRow(LABELS, width=min(body.width, 8.0))
    parts = [level, buttons]
    VGroup(level, buttons).arrange(DOWN, buff=0.7)
    if with_probs:
        # Build the probability bars under the keys now so the fit leaves room for them.
        parts.append(buttons.build_probs(PROBS))
    scene.place(VGroup(*parts), "body")
    return level, buttons


# ---- scenes ----------------------------------------------------------------------


class Hook(BlueprintScene):
    """1. The agent, an enemy, four buttons: how does it pick?"""

    def construct(self) -> None:
        level, buttons = game_layout(self, with_probs=False)
        title = bp.Title("How does it pick a button?")
        self.place(title, "title")

        # DRAFT
        with self.step("My agent is playing a platformer, and there's an enemy right ahead. [[enemy]]") as s:
            self.play(FadeIn(level.tiles, lag_ratio=0.05), FadeIn(level[1]), run_time=self.dur(0.8))
            self.play(FadeIn(level.agent, shift=DOWN * 0.4), run_time=self.dur(0.5))
            s.until("enemy")
            self.play(FadeIn(level.enemy, shift=LEFT * 0.3), run_time=self.dur(0.5))
            self.play(Indicate(level.enemy, color=self.theme.palette.red), run_time=self.dur(0.6))

        # DRAFT
        with self.step("Every frame, it has to press one of four buttons. [[buttons]]") as s:
            s.until("buttons")
            self.play(FadeIn(buttons, lag_ratio=0.2, shift=UP * 0.2), run_time=self.dur(0.8))

        # DRAFT
        with self.step("So how does it decide? [[question]]") as s:
            s.until("question")
            self.play(Write(title), buttons.roulette([0, 1, 2, 3, 1, 2], final=3, step_time=0.08),
                      run_time=self.dur(1.2))
            self.play(buttons.unlight(3))
        self.clear_all()


class RawScores(BlueprintScene):
    """2. The network scores each button; the scores (logits) aren't probabilities."""

    def construct(self) -> None:
        pal = self.theme.palette
        main = self.region("main")
        net = bp.NeuralLayer([3, 5, 4], width=main.width, height=main.height * 0.9, output_labels=LABELS)
        self.place(net, "main")
        chart = scores_chart(self, LOGITS, decimals=1)
        title = bp.Title("Raw scores (logits)")
        self.place(title, "title")

        # DRAFT
        with self.step("A neural network looks at the screen and scores every button. [[forward]]") as s:
            self.play(net.build(), FadeIn(title), run_time=self.dur(1.2))
            s.until("forward")
            self.play(net.forward(), run_time=self.dur(1.2))

        # DRAFT
        with self.step("These raw scores are called logits. [[bars]]") as s:
            s.until("bars")
            self.play(chart.grow(), run_time=self.dur(1.2))

        # DRAFT
        with self.step("But they aren't probabilities: one is negative, [[neg]] and they don't add up to one.") as s:
            callout = bp.Callout("these aren't probabilities: one's negative, and they don't add to 1",
                                 color=pal.red, max_width=self.region("footer").width)
            self.place(callout, "footer")
            callout.point_to(chart.bars[3], edge=RIGHT, elbow=True)  # clear of the -1.0 readout
            s.until("neg")
            self.play(callout.appear(), Indicate(chart.bars[3], color=pal.red), run_time=self.dur(0.9))

        # Visual beat: clear the network, keep the chart for step 1.
        with self.step(min_duration=0.6):
            self.play(FadeOut(net), FadeOut(callout), FadeOut(title), run_time=0.5)


class StepOne(BlueprintScene):
    """3. Step 1: e^x makes every score positive and keeps the order."""

    def construct(self) -> None:
        pal = self.theme.palette
        chart = scores_chart(self, LOGITS, decimals=1)
        self.add(chart)  # same place it was at the end of RawScores
        main = self.region("main")
        plot = bp.FunctionPlot(np.exp, x_range=(-1.5, 2.5, 1), y_range=(0, 8, 2),
                               width=main.width * 0.92, height=main.height * 0.85, label="y = e^x")
        self.place(plot, "main")
        title = step_title(self, 1, "make it positive", pal.blue)

        # DRAFT
        with self.step("Step one: raise e to the power of each score. [[curve]]") as s:
            self.play(Write(title), run_time=self.dur(0.8))
            s.until("curve")
            self.play(plot.draw(), run_time=self.dur(1.5))

        # DRAFT
        with self.step("Each score drops onto the curve and climbs to its new value. [[rise]]") as s:
            s.until("rise")
            rises = VGroup()
            for x in LOGITS:
                group, anim = plot.rise(float(x), color=pal.blue)
                self.play(anim, run_time=self.dur(0.9))
                rises.add(group)

        # DRAFT
        with self.step("The bars follow: [[morph]] seven point three nine, two point seven two, and so on.") as s:
            s.until("morph")
            self.play(chart.animate_values(EXPS, decimals=3), run_time=self.dur(1.5))

        # DRAFT
        with self.step("Bigger stays bigger, and the negative one becomes a small positive. [[key]]") as s:
            note = bp.Label("bigger stays bigger · negatives become small positives", muted=False,
                            max_width=self.region("footer").width)
            self.place(note, "footer")
            s.until("key")
            self.play(FadeIn(note, shift=UP * 0.1), Indicate(chart.bars[3], color=pal.green),
                      run_time=self.dur(0.9))

        # Visual beat: clear the plot, keep the chart for step 2.
        with self.step(min_duration=0.6):
            self.play(FadeOut(plot), FadeOut(rises), FadeOut(note), FadeOut(title), run_time=0.5)


class StepTwo(BlueprintScene):
    """4. Step 2: divide by the total; the results are probabilities that sum to 1."""

    def construct(self) -> None:
        pal = self.theme.palette
        chart = scores_chart(self, EXPS, decimals=3)
        self.add(chart)
        title = step_title(self, 2, "divide by the total", pal.yellow)

        # Build the stacked bar, its total, and one fraction row per button.
        main = self.region("main")
        bar_w = main.width * 0.9
        segments = VGroup(*[
            Rectangle(width=bar_w * v / TOTAL, height=0.45, stroke_color=pal.background,
                      stroke_width=3, fill_color=pal.blue, fill_opacity=0.95 - 0.18 * i)
            for i, v in enumerate(EXPS)
        ]).arrange(RIGHT, buff=0)
        brace = Brace(segments, UP, color=pal.yellow, buff=0.08)
        total = MathTex(f"{TOTAL:.3f}", color=pal.yellow, font_size=px_to_tex_size(self.profile.body_px * 1.3))
        total.next_to(brace, UP, buff=0.1)
        rows = VGroup()
        for name, v, p in zip(LABELS, EXPS, PROBS, strict=True):
            name_tex = bp.Label(name, mono=True, size_px=self.profile.body_px * 0.85)
            math = MathTex(f"{v:.3f}", r"\,/\,", f"{TOTAL:.3f}", "=", f"{p:.3f}",
                           font_size=px_to_tex_size(self.profile.body_px * 1.1), color=pal.text)
            math[0].set_color(pal.blue)
            math[2].set_color(pal.yellow)
            math[4].set_color(pal.green)
            rows.add(VGroup(name_tex, math).arrange(RIGHT, buff=0.3))
        rows.arrange(DOWN, buff=0.18, aligned_edge=LEFT)
        for row in rows:  # line the "=" signs up
            row.shift(RIGHT * (rows[0][1][3].get_x() - row[1][3].get_x()))
        block = VGroup(VGroup(total, brace, segments), rows).arrange(DOWN, buff=0.45)
        self.place(block, "main")

        # DRAFT
        with self.step("Step two: add them all up. [[stack]]") as s:
            self.play(Write(title), run_time=self.dur(0.8))
            s.until("stack")
            self.play(AnimationGroup(*[TransformFromCopy(b, seg) for b, seg in zip(chart.bars, segments,
                                                                                    strict=True)],
                                     lag_ratio=0.25), run_time=self.dur(1.4))
            self.play(FadeIn(brace), Write(total), run_time=self.dur(0.7))

        # DRAFT
        with self.step("Then divide each one by that total. [[divide]]") as s:
            s.until("divide")
            self.play(FadeIn(rows, lag_ratio=0.3, shift=DOWN * 0.1), run_time=self.dur(1.6))

        # DRAFT
        with self.step("Now they're probabilities, [[probs]] and they add up to exactly one. [[sum]]") as s:
            counter = bp.Counter("sum =", 0.0, decimals=3)
            self.place(counter, "footer")
            s.until("probs")
            self.play(chart.animate_values(PROBS, decimals=3, color=pal.green), run_time=self.dur(1.5))
            s.until("sum")
            self.play(FadeIn(counter), run_time=0.3)
            self.play(counter.count_to(1.0, run_time=self.dur(1.0)))
            self.play(Circumscribe(counter, color=pal.green), run_time=self.dur(0.8))
        self.clear_all()


class Formula(BlueprintScene):
    """5. The formula, written term by term, tied back to steps 1 and 2 by color."""

    def construct(self) -> None:
        pal = self.theme.palette
        # Two equations: the left-hand side, and the fraction (so each can sit on its own line).
        lhs = bp.Equation([("lhs", r"\mathrm{softmax}(z_1)"), ("eq", "=")])
        eq = bp.Equation([
            ("num", r"{e^{z_1}"), ("over", r"\over"),
            ("d1", r"e^{z_1}"), ("p1", "+"), ("d2", r"e^{z_2}"), ("p2", "+"),
            ("dots", r"\dots"), ("p3", "+"), ("dn", r"e^{z_n}}"),
        ])
        eq.set_part_color("num", pal.blue)  # blue = step 1 (input -> positive)
        for name in ("d1", "p1", "d2", "p2", "dots", "p3", "dn"):
            eq.set_part_color(name, pal.yellow)  # yellow = step 2 (the total)
        top_note = bp.Label("step 1: make it positive", color=pal.blue)
        bottom_note = bp.Label("step 2: divide by the total", color=pal.yellow)

        # Phone: lhs, note, fraction, note stacked, so the fraction can use the full width.
        # Long-form: lhs beside the fraction, with a note above and below the fraction.
        if self.stacked:
            layout = VGroup(lhs, top_note, eq, bottom_note).arrange(DOWN, buff=0.45)
        else:
            row = VGroup(lhs, eq).arrange(RIGHT, buff=0.3)
            top_note.next_to(eq, UP, buff=0.5)
            bottom_note.next_to(eq, DOWN, buff=0.5)
            layout = VGroup(row, top_note, bottom_note)
        self.place(layout, "body", padding=0.4, grow=True)  # one short formula: let it fill the frame
        title = bp.Title("Put together")
        self.place(title, "title")
        whole = VGroup(lhs, eq)
        den = eq.parts(["d1", "p1", "d2", "p2", "dots", "p3", "dn"])

        # DRAFT
        with self.step("Put both steps together and you get the softmax formula. [[lhs]]") as s:
            self.play(FadeIn(title), run_time=0.5)
            s.until("lhs")
            self.play(lhs.write_parts(["lhs", "eq"]), run_time=self.dur(1.0))

        # DRAFT
        with self.step("On top, e to the score: [[top]] that's step one.") as s:
            s.until("top")
            self.play(Write(eq.part("num")), run_time=self.dur(0.6))
            self.play(FadeIn(top_note, shift=DOWN * 0.1), Indicate(eq.part("num"), color=pal.blue),
                      run_time=self.dur(0.8))

        # DRAFT
        with self.step("On the bottom, the same thing for every button, added up: [[bottom]] step two.") as s:
            s.until("bottom")
            self.play(Write(eq.part("over")), run_time=self.dur(0.4))
            self.play(eq.write_parts(["d1", "p1", "d2", "p2", "dots", "p3", "dn"], lag_ratio=0.5),
                      run_time=self.dur(1.4))
            self.play(FadeIn(bottom_note, shift=UP * 0.1), Indicate(den, color=pal.yellow),
                      run_time=self.dur(0.8))

        # DRAFT
        with self.step("Divide, and every score becomes a probability. [[whole]]") as s:
            s.until("whole")
            self.play(Circumscribe(whole, color=pal.green), run_time=self.dur(1.0))
        self.clear_all()


class Code(BlueprintScene):
    """6. The code: two lines, and why we subtract the max."""

    def construct(self) -> None:
        pal = self.theme.palette
        code = bp.CodeBlock(SOFTMAX_CODE, filename="softmax.py")
        self.place(code, "main", grow=True)
        title = bp.Title("In code")
        self.place(title, "title")

        # DRAFT
        with self.step("In code, softmax is just two lines. [[type]]") as s:
            self.play(FadeIn(title), run_time=0.5)
            self.add(code)
            s.until("type")
            self.play(code.type_on(run_time=self.dur(2.6)))

        # DRAFT
        with self.step("n p dot exp is step one, [[exp]] and dividing by the sum is step two. [[div]]") as s:
            exp_mark = bp.Highlight(code.find(4, "np.exp("), kind="underline", color=pal.blue)
            div_mark = bp.Highlight(code.find(5, "e / e.sum()"), kind="underline", color=pal.yellow)
            s.until("exp")
            self.play(exp_mark.appear(), run_time=self.dur(0.6))
            s.until("div")
            self.play(div_mark.appear(), run_time=self.dur(0.6))

        # DRAFT
        with self.step("But notice: we subtract the biggest score first. [[max]]") as s:
            box = bp.Highlight(code.find(4, "- np.max(z)"), kind="box", color=pal.yellow)
            s.until("max")
            self.play(FadeOut(exp_mark), FadeOut(div_mark), code.highlight_lines([4]),
                      code.dim_except([4]), run_time=self.dur(0.6))
            self.play(box.appear(), run_time=self.dur(0.6))

        # DRAFT
        with self.step("That keeps exp from overflowing, and the answer doesn't change. [[why]]") as s:
            callout = bp.Callout("subtract the max so exp() doesn't overflow (same answer)",
                                 max_width=self.region("aux").width * 0.9)
            self.place(callout, "aux")
            callout.point_to(box)
            s.until("why")
            self.play(callout.appear(), run_time=self.dur(0.9))
        self.clear_all()


class BackToGame(BlueprintScene):
    """7. Back to the game: the agent samples a button; randomness = exploration."""

    def construct(self) -> None:
        level, buttons = game_layout(self, with_probs=True)
        note = bp.Label("sampling, not always picking the top: that's exploring", muted=False,
                        max_width=self.region("footer").width)
        self.place(note, "footer")

        # DRAFT
        with self.step("Back to the game: now every button has a probability. [[probs]]") as s:
            self.play(FadeIn(level), FadeIn(buttons), run_time=self.dur(0.8))
            s.until("probs")
            self.play(buttons.show_probs(), run_time=self.dur(1.0))

        # DRAFT
        with self.step("The agent doesn't just take the top one: it samples. [[sample]]") as s:
            s.until("sample")
            self.play(buttons.roulette([0, 1, 2, 3, 0, 2], final=1), run_time=self.dur(1.2))
            self.play(level.step_agent(level.width * 0.06), run_time=self.dur(0.6))

        # DRAFT
        with self.step("Usually RIGHT, but sometimes JUMP, [[jump]] and that randomness is how it explores.") as s:
            s.until("jump")
            self.play(buttons.unlight(1), run_time=0.2)
            self.play(buttons.roulette([3, 0, 1, 3], final=2), run_time=self.dur(0.9))
            self.play(level.hop_over_enemy(), run_time=self.dur(1.0))
            self.play(FadeIn(note, shift=UP * 0.1), run_time=self.dur(0.6))
        self.clear_all()


class Temperature(BlueprintScene):
    """8. (Long-form only) Temperature: divide the logits by T before softmax."""

    formats = ("long",)

    def construct(self) -> None:
        title = bp.Title("Bonus: temperature")
        self.place(title, "title")
        chart = scores_chart(self, PROBS, decimals=3, color=self.theme.palette.green, region="main", y_max=1.0)
        aux = self.region("aux")
        eq = bp.Equation([
            ("lhs", r"p_i"), ("eq", "="),
            ("num", r"{e^{z_i / T}"), ("over", r"\over"), ("den", r"e^{z_1/T} + \dots + e^{z_n/T}}"),
        ])
        slider = bp.Slider("T =", 0.2, 5.0, 1.0, width=aux.width * 0.8, decimals=1)
        side = VGroup(eq, slider).arrange(DOWN, buff=0.9)
        self.place(side, "aux")
        chart.track(lambda: softmax(LOGITS / slider.tracker.get_value()))

        # DRAFT
        with self.step("One more knob: temperature. Divide the scores by T first. [[knob]]") as s:
            self.play(FadeIn(title), FadeIn(chart), run_time=self.dur(0.8))
            s.until("knob")
            self.play(Write(eq), FadeIn(slider), run_time=self.dur(1.2))

        # DRAFT
        with self.step("Turn T down, [[cold]] and the top choice takes over.") as s:
            s.until("cold")
            self.play(slider.slide_to(0.3), run_time=self.dur(2.0))

        # DRAFT
        with self.step("Turn it up, [[hot]] and everything evens out, so the agent explores more.") as s:
            s.until("hot")
            self.play(slider.slide_to(4.0), run_time=self.dur(2.5))

        with self.step(min_duration=1.5):
            self.play(slider.slide_to(1.0), run_time=1.2)
        chart.clear_updaters()
        self.clear_all()


class Outro(BlueprintScene):
    """9. Stinger and what's next."""

    def construct(self) -> None:
        logo = bp.Stinger()
        self.place(logo, "main")
        nxt = bp.Label("next: how the agent learns from rewards", muted=False,
                       max_width=self.region("aux").width)
        self.place(nxt, "aux")
        if not self.stacked:  # long-form: keep the two close together in the middle
            VGroup(logo, nxt).arrange(DOWN, buff=0.8).move_to(self.region("body").center)

        # DRAFT
        with self.step("Next time: how the agent learns which buttons actually pay off. [[next]]") as s:
            self.play(logo.play_in(), run_time=self.dur(2.0))
            s.until("next")
            self.play(FadeIn(nxt, shift=UP * 0.15), run_time=self.dur(0.8))
        with self.step(min_duration=1.0):
            pass


SCENES = [Hook, RawScores, StepOne, StepTwo, Formula, Code, BackToGame, Temperature, Outro]


def main() -> None:
    from blueprint.render import render_video
    from blueprint.stills import step_end_stills

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--format", nargs="+", default=["reel"], choices=["reel", "short", "long"])
    parser.add_argument("--quality", default="preview", choices=["draft", "preview", "final"])
    parser.add_argument("--only", nargs="*", help="re-render just these scene classes")
    parser.add_argument("--safe-zones", action="store_true")
    parser.add_argument("--stills", action="store_true", help="save a PNG at the end of every step")
    args = parser.parse_args()

    out_dir = Path(__file__).parent / "renders"
    for fmt in args.format:
        video = render_video(SCENES, fmt, args.quality, out_dir, only=args.only, safe_zones=args.safe_zones,
                             media_dir=ROOT / "media")
        print("wrote", video)
        if args.stills:
            for clip in sorted((out_dir / "scenes").glob(f"*_{fmt}_{args.quality}.mp4")):
                step_end_stills(clip, out_dir / "stills" / f"{fmt}_{args.quality}")


if __name__ == "__main__":
    main()
