"""The script.yaml schema (pydantic), a YAML loader that remembers line numbers, and friendly errors.

Every error names the file, the line, what is wrong and the closest valid option, because the reader
of these errors is usually Claude fixing a script in one pass.
"""

from __future__ import annotations

import difflib
import types
import typing
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

FORMAT_NAMES = ("reel", "short", "long")
ACTION_VERBS = ("show", "hide", "call", "highlight", "wait", "camera", "clear")


# ---- errors ------------------------------------------------------------------------


@dataclass
class ScriptError:
    message: str
    line: int = 0

    def format(self, file: str) -> str:
        return f"{file}:{self.line}: {self.message}" if self.line else f"{file}: {self.message}"


class ScriptErrors(Exception):
    """One or more problems in a script; the message lists them all, one per line."""

    def __init__(self, errors: list[ScriptError], file: str) -> None:
        self.errors, self.file = errors, file
        shown = errors[:15]
        text = "\n".join(e.format(file) for e in shown)
        if len(errors) > len(shown):
            text += f"\n... and {len(errors) - len(shown)} more"
        super().__init__(text)


# ---- a YAML loader that keeps line numbers -------------------------------------------


class LineDict(dict):
    """A mapping from YAML that knows which line it (and each of its keys) started on."""

    line: int = 0
    key_lines: dict[str, int]

    def key_line(self, key: str) -> int:
        return self.key_lines.get(key, self.line)


class _LineLoader(yaml.SafeLoader):
    def construct_line_map(self, node: yaml.MappingNode):  # generator, like SafeLoader's own
        data = LineDict()
        yield data
        data.update(yaml.SafeLoader.construct_mapping(self, node, deep=True))
        data.line = node.start_mark.line + 1
        data.key_lines = {k.value: k.start_mark.line + 1 for k, _ in node.value if isinstance(k, yaml.ScalarNode)}


_LineLoader.add_constructor("tag:yaml.org,2002:map", _LineLoader.construct_line_map)


def line_of(payload: Any, key: str | None = None) -> int:
    """Line of `payload` (or of one of its keys), or 0 if it didn't come from a YAML mapping."""
    if not isinstance(payload, LineDict):
        return 0
    return payload.key_line(key) if key else payload.line


# ---- the models ---------------------------------------------------------------------------


class _Spec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    line: int = 0  # filled from the YAML; lets later checks point at the right line

    @model_validator(mode="before")
    @classmethod
    def _inject_line(cls, data: Any) -> Any:
        if isinstance(data, LineDict):
            return {**data, "line": data.line}
        return data


class ActionSpec(_Spec):
    """One thing that happens in a step. Exactly one verb key, plus optional timing keys."""

    at: str | None = None  # wait for this [[mark]] before starting
    run_time: float | None = None  # seconds; default fills the time until the next mark
    together: bool = False  # play at the same time as the next action
    show: Any = None
    hide: Any = None
    call: Any = None
    highlight: Any = None
    wait: float | None = None
    camera: Any = None
    clear: Any = None

    @model_validator(mode="after")
    def _one_verb(self) -> ActionSpec:
        used = [v for v in ACTION_VERBS if getattr(self, v) is not None]
        if len(used) != 1:
            raise ValueError(
                f"an action needs exactly one of {', '.join(ACTION_VERBS)} (found {len(used)}: "
                f"{', '.join(used) or 'none'})"
            )
        return self

    @property
    def verb(self) -> str:
        return next(v for v in ACTION_VERBS if getattr(self, v) is not None)


class StepSpec(_Spec):
    say: str | None = None  # the narration line, with optional [[marks]]; also the timing source
    do: list[ActionSpec] = []
    run_time: float | None = None  # minimum length for a step with no narration
    subtitle: str | bool | None = None  # caption text; false hides it, omitted uses `say:`


class SceneSpec(_Spec):
    id: str
    grid: Literal["off", "faint", "full"] = "faint"
    formats: list[Literal["reel", "short", "long"]] | None = None  # None = every format
    pace: float | None = Field(default=None, gt=0)  # overrides the script's `pace:` for this scene
    python: str | None = None  # "custom.py:ClassName" escape hatch
    setup: list[Any] = []  # components present at the start (carried over from the previous scene)
    steps: list[StepSpec] = []

    @model_validator(mode="after")
    def _steps_or_python(self) -> SceneSpec:
        if self.python is not None and (self.steps or self.setup):
            raise ValueError("a scene with `python:` can't also have `steps:` or `setup:`")
        if self.python is None and not self.steps:
            raise ValueError("a scene needs `steps:` (or `python:` for a hand-written scene)")
        return self


class Script(_Spec):
    title: str
    theme: str = "blueprint3b1b"
    formats: list[Literal["reel", "short", "long"]] = list(FORMAT_NAMES)
    pace: float = Field(default=1.0, gt=0)  # 1.0 normal, 1.3 faster, 0.8 slower
    subtitles: bool = False  # show each step's narration as a caption
    voice: str | None = None  # path to the recorded narration (used by align and --final)
    scenes: list[SceneSpec]

    @model_validator(mode="after")
    def _has_scenes(self) -> Script:
        if not self.scenes:
            raise ValueError("`scenes:` must list at least one scene")
        ids = [s.id for s in self.scenes]
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        if dupes:
            raise ValueError(f"scene ids must be unique; repeated: {', '.join(dupes)}")
        return self


# ---- loading and turning pydantic errors into helpful messages ---------------------------------


def load_script(path: Path) -> tuple[Script, Any]:
    """Parse and validate a script file; raises ScriptErrors listing every problem found."""
    file = path.name
    try:
        raw = yaml.load(path.read_text(encoding="utf-8"), Loader=_LineLoader)  # noqa: S506 (SafeLoader subclass)
    except yaml.YAMLError as exc:
        mark = getattr(exc, "problem_mark", None)
        problem = getattr(exc, "problem", None) or str(exc)
        raise ScriptErrors([ScriptError(f"YAML syntax error: {problem}", mark.line + 1 if mark else 0)], file) from None
    if not isinstance(raw, LineDict):
        raise ScriptErrors([ScriptError("the script must be a mapping with `title:` and `scenes:`", 1)], file)
    for key in [k for k in raw if isinstance(k, str) and k.startswith("_")]:
        del raw[key]  # `_name:` keys only hold YAML anchors for reuse
    try:
        return Script.model_validate(raw), raw
    except ValidationError as exc:
        raise ScriptErrors([_friendly(err, raw) for err in exc.errors()], file) from None


def _friendly(err: dict[str, Any], raw: Any) -> ScriptError:
    loc = tuple(err["loc"])
    line = _locate(raw, loc)
    kind = err["type"]
    if kind == "extra_forbidden":
        bad = str(loc[-1])
        model = _model_at(loc[:-1])
        valid = [f for f in (model.model_fields if model else []) if f != "line"]
        close = difflib.get_close_matches(bad, valid, n=1, cutoff=0.5)
        hint = f" Did you mean `{close[0]}`?" if close else (f" Valid keys here: {', '.join(valid)}." if valid else "")
        return ScriptError(f"unknown key `{bad}`.{hint}", line)
    if kind == "missing":
        return ScriptError(f"missing required key `{loc[-1]}`", line)
    if kind == "literal_error":
        return ScriptError(f"`{loc[-1]}` must be one of {err.get('ctx', {}).get('expected', '')}", line)
    msg = err["msg"].removeprefix("Value error, ")
    where = f"`{loc[-1]}`: " if loc and isinstance(loc[-1], str) and loc[-1] != "line" else ""
    return ScriptError(f"{where}{msg}", line)


def _locate(raw: Any, loc: tuple) -> int:
    """Line of the deepest part of `raw` that `loc` reaches (the key itself when it exists)."""
    line, node = getattr(raw, "line", 1), raw
    for part in loc:
        try:
            child = node[part]
        except (KeyError, IndexError, TypeError):
            break
        if isinstance(node, LineDict) and part in node.key_lines:
            line = node.key_lines[part]
        elif isinstance(child, LineDict):
            line = child.line
        node = child
    return line


def _model_at(loc: tuple) -> type[BaseModel] | None:
    """The pydantic model found by following `loc` from Script (None if it leaves the models)."""
    model: Any = Script
    for part in loc:
        if isinstance(part, int):
            continue  # list index: stay on the element type
        field = getattr(model, "model_fields", {}).get(part)
        if field is None:
            return None
        model = _inner_model(field.annotation)
        if model is None:
            return None
    return model if isinstance(model, type) and issubclass(model, BaseModel) else None


def _inner_model(annotation: Any) -> Any:
    """Unwrap list[X], X | None to the BaseModel X, if there is one."""
    origin = typing.get_origin(annotation)
    if origin in (list, typing.Union, types.UnionType):
        for arg in typing.get_args(annotation):
            found = _inner_model(arg)
            if found is not None:
                return found
        return None
    return annotation if isinstance(annotation, type) and issubclass(annotation, BaseModel) else None
