"""Generate docs/COMPONENTS.md from the registry, so the reference can't drift from the code.

Run:  .venv\\Scripts\\python.exe -m blueprint.compiler.docs
"""

from __future__ import annotations

import inspect
from pathlib import Path

from blueprint.compiler.build import registry_name
from blueprint.compiler.registry import COLOR_NAMES, COMPONENTS, FUNCTIONS, ComponentSpec

OUT = Path(__file__).resolve().parents[2] / "docs" / "COMPONENTS.md"
SKIP_ARGS = {"theme", "kwargs"}


def _default(param: inspect.Parameter) -> str:
    if param.default is param.empty:
        return "**required**"
    return f"`{param.default!r}`"


def _args_table(spec: ComponentSpec) -> list[str]:
    rows = []
    for name, param in spec.ctor_params().items():
        if name in SKIP_ARGS or param.kind in (param.VAR_KEYWORD, param.VAR_POSITIONAL):
            continue
        rows.append(f"| `{registry_name(spec, name)}` | {_default(param)} |")
    if not rows:
        return []
    return ["| argument | default |", "|---|---|", *rows, ""]


def _verbs(spec: ComponentSpec) -> list[str]:
    lines = []
    for verb in spec.verbs:
        params = [f"{n}{'' if p.default is p.empty else '=' + repr(p.default)}"
                  for n, p in spec.verb_params(verb).items()]
        doc = (inspect.getdoc(getattr(spec.cls, verb)) or "").split("\n")[0]
        lines.append(f"- `{verb}({', '.join(params)})` {doc}".rstrip())
    return [*lines, ""] if lines else []


def render() -> str:
    colors = ", ".join(f"`{c}`" for c in COLOR_NAMES)
    functions = ", ".join(f"`{f}`" for f in FUNCTIONS)
    out = [
        "# Components (generated: do not edit; run `python -m blueprint.compiler.docs`)",
        "",
        "Use a component with the action `show: { component: Name, id: x, region: main, ... }`.",
        f"Colors: {colors} or `#RRGGBB`. `FunctionPlot.function` is one of: {functions}.",
        "Width/height are filled from the region automatically; `size: [w, h]` scales them as fractions of it.",
        "",
    ]
    for spec in COMPONENTS.values():
        out += [f"## {spec.name}", "", spec.summary, ""]
        out += _args_table(spec)
        if spec.verbs:
            out += ["Verbs (used with `call: { target: id, verb: name, args: {...} }`):", ""]
            out += _verbs(spec)
        if spec.part_pattern:
            out += [f"Parts you can reference as `id.part` (targets, highlights, camera): {spec.part_help}.", ""]
        if spec.intro:
            out += [f"Showing it plays `{spec.intro}` (otherwise it fades in).", ""]
        if spec.example:
            out += ["```yaml", spec.example, "```", ""]
    return "\n".join(out)


def main() -> None:
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(render(), encoding="utf-8")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
