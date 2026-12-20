"""The registry: every component a YAML script may use, its verbs, parts and default sizing.

This is the single source of truth. The compiler validates scripts against it, builds components
from it, and `docs/COMPONENTS.md` is generated from it (so docs can't drift from the code).
"""

from __future__ import annotations

import difflib
import inspect
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from manim import DOWN, LEFT, RIGHT, UP

from blueprint import components as bp
from blueprint.layout import Region

EDGES = {"up": UP, "down": DOWN, "left": LEFT, "right": RIGHT}

# Named functions for FunctionPlot (`function: exp`).
FUNCTIONS: dict[str, Callable[[float], float]] = {
    "exp": np.exp,
    "sigmoid": lambda x: 1 / (1 + np.exp(-x)),
    "tanh": np.tanh,
    "relu": lambda x: np.maximum(x, 0.0),
    "square": lambda x: x * x,
    "sin": np.sin,
    "cos": np.cos,
    "log": np.log,
    "linear": lambda x: x,
}

# Color names a script may use anywhere a color is expected (resolved against the active theme).
COLOR_NAMES = ("blue", "yellow", "green", "red", "orange", "purple", "text", "muted", "line")

# Keys every `show` accepts, besides the component's own arguments.
SHOW_KEYS = {"component", "id", "region", "grow", "padding", "defer", "layout", "size", "children"}


@dataclass
class ComponentSpec:
    name: str
    cls: type
    verbs: tuple[str, ...] = ()
    intro: str | None = None  # verb that animates it in when shown; None = fade in
    add_first: bool = False  # add to the scene before the intro (needed by type_on)
    sized: Callable[[Region, bool], dict[str, float]] | None = None  # region -> width/height kwargs
    refs: tuple[str, ...] = ()  # args that name other components (`target`, `from`, `to`)
    rename: dict[str, str] = field(default_factory=dict)  # YAML arg name -> constructor arg name
    skip_ctor: tuple[str, ...] = ()  # YAML args handled by the compiler, not passed to the constructor
    part_pattern: str | None = None  # regex of valid `id.part` names
    part_help: str = ""
    example: str = ""

    @property
    def summary(self) -> str:
        return (inspect.getdoc(self.cls) or "").split("\n\n")[0].replace("\n", " ")

    def ctor_params(self) -> dict[str, inspect.Parameter]:
        params = dict(inspect.signature(self.cls.__init__).parameters)
        params.pop("self", None)
        return params

    def accepts_any_kwargs(self) -> bool:
        return any(p.kind is inspect.Parameter.VAR_KEYWORD for p in self.ctor_params().values())

    def verb_params(self, verb: str) -> dict[str, inspect.Parameter]:
        params = dict(inspect.signature(getattr(self.cls, verb)).parameters)
        params.pop("self", None)
        return params


def _bar_sized(r: Region, stacked: bool) -> dict[str, float]:
    return {"width": r.width, "height": r.height * 0.92}


COMPONENTS: dict[str, ComponentSpec] = {}


def _register(spec: ComponentSpec) -> None:
    COMPONENTS[spec.name] = spec


_register(ComponentSpec(
    "Title", bp.Title,
    example='show: { component: Title, id: t, text: "What is softmax?", region: title }',
))
_register(ComponentSpec(
    "Label", bp.Label,
    example='show: { component: Label, id: note, text: "bigger stays bigger", muted: false, region: footer }',
))
_register(ComponentSpec(
    "Arrow", bp.Arrow, refs=("from", "to"), rename={"from": "start", "to": "end"},
    example="show: { component: Arrow, id: a, from: btns, to: chart, region: main }",
))
_register(ComponentSpec(
    "Callout", bp.Callout, verbs=("appear",), intro="appear", refs=("target",),
    skip_ctor=("target", "edge", "elbow"),
    sized=lambda r, stacked: {"max_width": r.width * 0.95},
    example=('show: { component: Callout, id: note, text: "one is negative", color: red, region: footer,\n'
             "        target: chart.bar_3, edge: right, elbow: true }"),
))
_register(ComponentSpec(
    "Counter", bp.Counter, verbs=("count_to",),
    example='show: { component: Counter, id: total, label: "sum =", value: 0, decimals: 3, region: footer }',
))
_register(ComponentSpec(
    "ButtonRow", bp.ButtonRow, verbs=("light", "unlight", "show_probs", "roulette"),
    sized=lambda r, stacked: {"width": min(r.width, 8.0)},
    part_pattern=r"(key|label)_\d+", part_help="key_N, label_N (N from 0)",
    example="show: { component: ButtonRow, id: btns, labels: [LEFT, RIGHT, JUMP, RUN], region: main }",
))
_register(ComponentSpec(
    "Slider", bp.Slider, verbs=("slide_to",),
    sized=lambda r, stacked: {"width": r.width * 0.8},
    example="show: { component: Slider, id: temp, label: 'T =', min_value: 0.2, max_value: 5, value: 1, region: aux }",
))
_register(ComponentSpec(
    "CodeBlock", bp.CodeBlock,
    verbs=("type_on", "highlight_lines", "clear_highlights", "dim_except", "undim", "show_value"),
    intro="type_on", add_first=True, part_pattern=r"line_\d+", part_help="line_N (N from 1)",
    example=('show: { component: CodeBlock, id: code, language: python, filename: softmax.py, region: main,\n'
             '        code: "def softmax(z):\\n    e = np.exp(z)\\n    return e / e.sum()" }'),
))
_register(ComponentSpec(
    "Equation", bp.Equation, verbs=("write_parts", "set_part_color"),
    example=('show: { component: Equation, id: eq, region: main,\n'
             '        parts: [[lhs, "\\\\mathrm{softmax}(z_1)"], [eq, "="], [num, "e^{z_1}"]] }'),
))
_register(ComponentSpec(
    "FunctionPlot", bp.FunctionPlot, verbs=("draw", "rise"), intro="draw",
    sized=lambda r, stacked: {"width": r.width * 0.92, "height": r.height * 0.85},
    example=('show: { component: FunctionPlot, id: plot, function: exp, x_range: [-1.5, 2.5, 1],\n'
             '        y_range: [0, 8, 2], label: "y = e^x", region: main }'),
))
_register(ComponentSpec(
    "BarChart", bp.BarChart, verbs=("grow", "animate_values"), intro="grow", sized=_bar_sized,
    part_pattern=r"(bar|readout|label)_\d+", part_help="bar_N, readout_N, label_N (N from 0)",
    example=('show: { component: BarChart, id: logits, values: [2.0, 1.0, 0.1, -1.0],\n'
             "        labels: [LEFT, RIGHT, JUMP, RUN], decimals: 1, region: aux }"),
))
_register(ComponentSpec(
    "NeuralLayer", bp.NeuralLayer, verbs=("build", "forward"), intro="build",
    sized=lambda r, stacked: {"width": r.width, "height": r.height * 0.9},
    part_pattern=r"(output|column)_\d+", part_help="output_N, column_N (N from 0)",
    example=("show: { component: NeuralLayer, id: net, layers: [3, 5, 4], "
             "output_labels: [LEFT, RIGHT, JUMP, RUN], region: main }"),
))
_register(ComponentSpec(
    "Level", bp.Level, verbs=("step_agent", "hop_over_enemy"),
    sized=lambda r, stacked: {"width": r.width, "height": r.height * (0.42 if stacked else 0.5)},
    part_pattern=r"(agent|enemy)", part_help="agent, enemy",
    example="show: { component: Level, id: level, region: main }",
))
_register(ComponentSpec(
    "Stinger", bp.Stinger, verbs=("play_in",), intro="play_in",
    example="show: { component: Stinger, id: logo, name: BLUEPRINT, region: main }",
))
_register(ComponentSpec(
    "Group", bp.Group, skip_ctor=("children",),
    example=("show: { component: Group, id: game, arrange: down, region: body,\n"
             "        children: [ {component: Level, id: level}, {component: ButtonRow, id: btns, labels: [A, B]} ] }"),
))

# What an Equation's `parts` argument names, for validating `eq.part_name` references.
EQUATION_PART_ARG = "parts"


# ---- lookups and suggestions ----------------------------------------------------


def suggest(word: str, options: list[str] | tuple[str, ...]) -> str:
    """' Did you mean `x`?' (or a short list of valid options) for a mistyped name."""
    close = difflib.get_close_matches(word, list(options), n=1, cutoff=0.5)
    if close:
        return f" Did you mean `{close[0]}`?"
    shown = ", ".join(f"`{o}`" for o in list(options)[:12])
    return f" Valid options: {shown}." if options else ""


def get_component(name: str) -> ComponentSpec:
    if name not in COMPONENTS:
        raise KeyError(f"unknown component `{name}`.{suggest(name, list(COMPONENTS))}")
    return COMPONENTS[name]


def check_part_name(spec: ComponentSpec, name: str, args: dict[str, Any]) -> str | None:
    """Error message if `name` isn't a valid part of this component, else None."""
    if spec.name == "Equation":
        names = [p[0] for p in args.get(EQUATION_PART_ARG, []) if isinstance(p, (list, tuple)) and p]
        return None if name in names else f"no part `{name}` in this Equation.{suggest(name, names)}"
    if spec.name == "Group":
        return None  # children are referenced by their own ids
    if spec.part_pattern is None:
        return f"{spec.name} has no parts to reference."
    if re.fullmatch(spec.part_pattern, name):
        return None
    return f"{spec.name} has no part `{name}`. Parts: {spec.part_help}."


def get_part(spec: ComponentSpec, obj: Any, name: str) -> Any:
    """The sub-mobject `name` of a built component (for leaders, highlights and camera moves)."""
    if spec.name == "Equation":
        return obj.part(name)
    kind, _, idx = name.partition("_")
    if spec.name == "BarChart":
        return {"bar": obj.bars, "readout": obj.readouts, "label": obj.labels}[kind][int(idx)]
    if spec.name == "ButtonRow":
        return {"key": obj.keys, "label": obj.labels}[kind][int(idx)]
    if spec.name == "CodeBlock":
        return obj.lines[int(idx) - 1]
    if spec.name == "NeuralLayer":
        return obj.outputs[int(idx)] if kind == "output" else obj.columns[int(idx)]
    if spec.name == "Level":
        return getattr(obj, name)
    raise KeyError(name)
