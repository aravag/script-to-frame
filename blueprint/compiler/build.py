"""Compile a validated script into BlueprintScene classes.

Two stages:
  validate_script()  static checks (names, arguments, ids, marks, regions) -> list of errors with line numbers.
                     No rendering and no Manim objects, so `blueprint check` is fast.
  compile_script()   validate, then turn each scene into a BlueprintScene subclass whose construct() builds
                     components from the registry and plays the steps.
"""

from __future__ import annotations

import importlib.util
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from manim import FadeIn, FadeOut, Write

from blueprint.compiler import registry
from blueprint.compiler.registry import COLOR_NAMES, COMPONENTS, SHOW_KEYS, ComponentSpec, suggest
from blueprint.compiler.schema import (
    ActionSpec,
    SceneSpec,
    Script,
    ScriptError,
    ScriptErrors,
    line_of,
    load_script,
)
from blueprint.layout import REGION_NAMES, Region
from blueprint.sync.marks import parse_marks
from blueprint.theme import THEMES, get_theme, set_theme

HEX_COLOR = re.compile(r"#[0-9a-fA-F]{6}")
HIGHLIGHT_KEYS = {"target", "kind", "color", "buff", "line", "text", "id"}
COLOR_KEYS = ("color", "accent")  # arguments holding a color name or hex


# ======================================================================================
# Stage 1: static validation
# ======================================================================================


@dataclass
class _Known:
    """A component id the script has defined so far, with what we know about it statically."""

    spec: ComponentSpec
    args: dict[str, Any]


class _Validator:
    def __init__(self, script: Script, base_dir: Path) -> None:
        self.script, self.base_dir = script, base_dir
        self.errors: list[ScriptError] = []

    def err(self, message: str, line: int) -> None:
        self.errors.append(ScriptError(message, line))

    # ---- script and scenes ----

    def run(self) -> list[ScriptError]:
        if self.script.theme not in THEMES:
            self.err(f"unknown theme `{self.script.theme}`.{suggest(self.script.theme, list(THEMES))}",
                     self.script.line)
        for scene in self.script.scenes:
            if scene.python:
                self.check_python_ref(scene)
            else:
                self.check_scene(scene)
        return self.errors

    def check_python_ref(self, scene: SceneSpec) -> None:
        file, _, cls = scene.python.partition(":")
        if not cls or not file.endswith(".py"):
            self.err("`python:` must look like `custom.py:ClassName`", scene.line)
        elif not (self.base_dir / file).exists():
            self.err(f"`python:` file `{file}` not found next to the script", scene.line)

    def check_scene(self, scene: SceneSpec) -> None:
        scope: dict[str, _Known] = {}
        for payload in scene.setup:
            self.check_show(payload, scope, in_setup=True)
        for step in scene.steps:
            marks = self.step_marks(step)
            for action in step.do:
                if action.at is not None and action.at not in marks:
                    self.err(f"unknown mark `{action.at}` in this step's `say:`.{suggest(action.at, list(marks))}"
                             if marks else f"`at: {action.at}` but this step's `say:` has no [[marks]]", action.line)
                self.check_action(action, scope)

    def step_marks(self, step) -> dict[str, int]:
        try:
            return parse_marks(step.say or "").marks
        except ValueError as exc:
            self.err(str(exc), step.line)
            return {}

    # ---- actions ----

    def check_action(self, action: ActionSpec, scope: dict[str, _Known]) -> None:
        verb = action.verb
        payload = getattr(action, verb)
        if verb == "show":
            self.check_show(payload, scope)
        elif verb == "hide":
            self.check_hide(payload, scope, action.line)
        elif verb == "call":
            self.check_call(payload, scope, action.line)
        elif verb == "highlight":
            self.check_highlight(payload, scope, action.line)
        elif verb == "wait":
            if not isinstance(payload, (int, float)) or payload <= 0:
                self.err("`wait:` takes a number of seconds greater than 0", action.line)
        elif verb == "camera":
            self.check_camera(payload, scope, action.line)
        elif verb == "clear" and not (payload is True or isinstance(payload, dict)):
            self.err("`clear:` takes `true` (or a mapping with `run_time`)", action.line)

    def check_show(self, payload: Any, scope: dict[str, _Known], *, in_setup: bool = False,
                   child: bool = False) -> None:
        line = line_of(payload)
        if not isinstance(payload, dict):
            self.err("`show:` must be a mapping with at least `component:` and `region:`", line)
            return
        name = payload.get("component")
        if not isinstance(name, str):
            self.err("`show:` needs `component:` (e.g. `component: BarChart`)", line)
            return
        if name not in COMPONENTS:
            self.err(f"unknown component `{name}`.{suggest(name, list(COMPONENTS))}", line_of(payload, "component"))
            return
        spec = COMPONENTS[name]

        self.check_show_keys(spec, payload)
        self.check_required(spec, payload, line)
        self.check_region(payload, line, child)
        self.check_layout_override(payload)
        self.check_colors(payload)
        self.check_equation_parts(spec, payload)

        # Children of a Group are built (and their ids defined) before the group itself.
        if spec.name == "Group":
            children = payload.get("children")
            if not isinstance(children, list) or not children:
                self.err("a Group needs `children:` (a list of components)", line)
            else:
                for c in children:
                    self.check_show(c, scope, child=True)

        # References to other components (`target:`, `from:`, `to:`) must already exist.
        for key in spec.refs:
            if key in payload:
                self.check_ref(payload[key], scope, line_of(payload, key))

        self.define(payload, spec, scope, line)

    def define(self, payload: dict, spec: ComponentSpec, scope: dict[str, _Known], line: int) -> None:
        cid = payload.get("id")
        if cid is None:
            return
        if not isinstance(cid, str):
            self.err("`id:` must be a name like `chart`", line_of(payload, "id"))
        elif cid in scope:
            self.err(f"id `{cid}` is already used in this scene", line_of(payload, "id"))
        else:
            scope[cid] = _Known(spec, payload)

    def check_show_keys(self, spec: ComponentSpec, payload: dict) -> None:
        if spec.accepts_any_kwargs():
            return  # Title/Label pass extra keys straight to Manim's Text
        ctor = {registry_name(spec, p) for p in spec.ctor_params()}
        allowed = SHOW_KEYS | ctor | set(spec.skip_ctor) | set(spec.refs)
        for key in payload:
            if key not in allowed:
                self.err(f"{spec.name} has no argument `{key}`.{suggest(key, sorted(allowed - SHOW_KEYS))}",
                         line_of(payload, key))

    def check_required(self, spec: ComponentSpec, payload: dict, line: int) -> None:
        supplied = {spec.rename.get(k, k) for k in payload}
        if spec.sized:
            supplied |= set(spec.sized(Region("probe", 0, 1, 0, 1), True))
        for pname, param in spec.ctor_params().items():
            if param.kind in (param.VAR_KEYWORD, param.VAR_POSITIONAL):
                continue
            if param.default is param.empty and pname not in supplied and pname not in ("children",):
                self.err(f"{spec.name} needs `{registry_name(spec, pname)}:`", line)

    def check_region(self, payload: dict, line: int, child: bool) -> None:
        region = payload.get("region")
        if region is None:
            if not child:
                self.err(f"`region:` is required; choose one of {', '.join(REGION_NAMES)}", line)
        elif region not in REGION_NAMES:
            self.err(f"unknown region `{region}`.{suggest(str(region), list(REGION_NAMES))}",
                     line_of(payload, "region"))

    def check_layout_override(self, payload: dict) -> None:
        layout = payload.get("layout")
        if layout is None:
            return
        if not isinstance(layout, dict):
            self.err("`layout:` maps a format to overrides, e.g. `layout: { reel: { region: aux } }`",
                     line_of(payload, "layout"))
            return
        for fmt, over in layout.items():
            if fmt not in ("reel", "short", "long") or not isinstance(over, dict):
                self.err(f"`layout:` keys must be reel, short or long, each with a mapping (got `{fmt}`)",
                         line_of(layout, fmt) or line_of(payload, "layout"))
            elif "region" in over and over["region"] not in REGION_NAMES:
                self.err(f"unknown region `{over['region']}` in layout override", line_of(over, "region"))

    def check_colors(self, payload: dict) -> None:
        for key, value in payload.items():
            if key in COLOR_KEYS or key.endswith("_color"):
                self.check_color(value, line_of(payload, key))
            elif key == "t2c" and isinstance(value, dict):
                for text, color in value.items():
                    self.check_color(color, line_of(value, text) or line_of(payload, key))

    def check_color(self, value: Any, line: int) -> None:
        if isinstance(value, str) and (value in COLOR_NAMES or HEX_COLOR.fullmatch(value)):
            return
        self.err(f"unknown color `{value}`. Use #RRGGBB or one of: {', '.join(COLOR_NAMES)}.", line)

    def check_equation_parts(self, spec: ComponentSpec, payload: dict) -> None:
        if spec.name != "Equation":
            return
        parts = payload.get("parts")
        ok = isinstance(parts, list) and parts and all(
            isinstance(p, list) and len(p) == 2 and all(isinstance(x, str) for x in p) for p in parts
        )
        if not ok:
            self.err('Equation `parts:` must be a list of [name, "tex"] pairs, e.g. [[lhs, "x"], [eq, "="]]',
                     line_of(payload, "parts") or line_of(payload))

    def check_ref(self, ref: Any, scope: dict[str, _Known], line: int) -> _Known | None:
        """A reference is `id` or `id.part`; both must exist."""
        if not isinstance(ref, str):
            self.err("a reference must be a component id (or `id.part`) written as a string", line)
            return None
        cid, _, part = ref.partition(".")
        if cid not in scope:
            self.err(f"unknown id `{cid}`.{suggest(cid, list(scope))}" if scope else
                     f"unknown id `{cid}` (nothing has been shown yet in this scene)", line)
            return None
        known = scope[cid]
        if part:
            problem = registry.check_part_name(known.spec, part, known.args)
            if problem:
                self.err(problem, line)
        return known

    # ---- the other verbs ----

    def check_hide(self, payload: Any, scope: dict[str, _Known], line: int) -> None:
        targets = payload.get("target") if isinstance(payload, dict) else payload
        for t in ([targets] if isinstance(targets, str) else targets or []):
            self.check_ref(t, scope, line_of(payload) or line)
        if not targets:
            self.err("`hide:` needs an id, a list of ids, or `{ target: id }`", line)

    def check_call(self, payload: Any, scope: dict[str, _Known], line: int) -> None:
        if not isinstance(payload, dict) or "target" not in payload or "verb" not in payload:
            self.err("`call:` needs `target:` (a component id) and `verb:` (an animation verb)",
                     line_of(payload) or line)
            return
        extra = set(payload) - {"target", "verb", "args"}
        for key in sorted(extra):
            self.err(f"`call:` has no key `{key}`.{suggest(key, ['target', 'verb', 'args'])}", line_of(payload, key))
        known = self.check_ref(payload["target"], scope, line_of(payload, "target"))
        if known is None:
            return
        verb, args = payload["verb"], payload.get("args") or {}
        if verb not in known.spec.verbs:
            self.err(f"{known.spec.name} has no verb `{verb}`.{suggest(str(verb), known.spec.verbs)}",
                     line_of(payload, "verb"))
            return
        if not isinstance(args, dict):
            self.err("`args:` must be a mapping of the verb's arguments", line_of(payload, "args"))
            return
        params = known.spec.verb_params(verb)
        for key in args:
            if key not in params:
                self.err(f"verb `{verb}` has no argument `{key}`.{suggest(key, list(params))}",
                         line_of(args, key) or line_of(payload, "args"))
        for pname, param in params.items():
            if param.default is param.empty and pname not in args and param.kind is param.POSITIONAL_OR_KEYWORD:
                self.err(f"verb `{verb}` needs `{pname}:` under `args:`", line_of(payload, "verb"))
        self.check_colors(args)

    def check_highlight(self, payload: Any, scope: dict[str, _Known], line: int) -> None:
        if not isinstance(payload, dict) or "target" not in payload:
            self.err("`highlight:` needs `target:` (a component id or `id.part`)", line_of(payload) or line)
            return
        for key in payload:
            if key not in HIGHLIGHT_KEYS:
                hint = suggest(key, sorted(HIGHLIGHT_KEYS))
                self.err(f"`highlight:` has no key `{key}`.{hint}", line_of(payload, key))
        if payload.get("kind", "box") not in ("box", "underline"):
            self.err("`kind:` must be `box` or `underline`", line_of(payload, "kind"))
        self.check_colors(payload)
        known = self.check_ref(payload["target"], scope, line_of(payload, "target"))
        if known and ("line" in payload or "text" in payload):
            if known.spec.name != "CodeBlock":
                self.err("`line:`/`text:` only work when the target is a CodeBlock", line_of(payload, "line"))
            elif "text" in payload and "line" not in payload:
                self.err("`text:` needs `line:` too (which line to search)", line_of(payload, "text"))
        cid = payload.get("id")
        if isinstance(cid, str):
            if cid in scope:
                self.err(f"id `{cid}` is already used in this scene", line_of(payload, "id"))
            else:
                scope[cid] = _Known(registry.get_component("Group"), {})  # a Highlight shape; only its id matters

    def check_camera(self, payload: Any, scope: dict[str, _Known], line: int) -> None:
        if payload == "reset":
            return
        if not isinstance(payload, dict) or "focus" not in payload:
            self.err("`camera:` is `reset` or `{ focus: id, zoom: 1.6 }`", line_of(payload) or line)
            return
        for key in payload:
            if key not in ("focus", "zoom"):
                self.err(f"`camera:` has no key `{key}`.{suggest(key, ['focus', 'zoom'])}", line_of(payload, key))
        self.check_ref(payload["focus"], scope, line_of(payload, "focus"))


def registry_name(spec: ComponentSpec, ctor_param: str) -> str:
    """The YAML spelling of a constructor argument (e.g. `start` is written `from`)."""
    for yaml_name, ctor_name in spec.rename.items():
        if ctor_name == ctor_param:
            return yaml_name
    return ctor_param


def validate_script(script: Script, base_dir: Path) -> list[ScriptError]:
    """All static problems in a script (empty list = fine)."""
    return _Validator(script, base_dir).run()


# ======================================================================================
# Stage 2: building and playing scenes
# ======================================================================================


@dataclass
class CompiledVideo:
    script: Script
    path: Path
    scenes: list[type]


def check_script(path: Path) -> Script:
    """Load and validate a script; raises ScriptErrors listing every problem."""
    script, _ = load_script(path)
    errors = validate_script(script, path.parent)
    if errors:
        raise ScriptErrors(errors, path.name)
    return script


def compile_script(path: Path) -> CompiledVideo:
    """Validate `path` and turn each scene into a BlueprintScene subclass."""
    script = check_script(path)
    set_theme(script.theme)
    names: set[str] = set()
    scenes = [_scene_class(script, spec, path, names) for spec in script.scenes]
    return CompiledVideo(script=script, path=path, scenes=scenes)


def _class_name(scene_id: str, taken: set[str]) -> str:
    base = "".join(w.capitalize() for w in re.split(r"[^0-9a-zA-Z]+", scene_id) if w) or "Scene"
    if base[0].isdigit():
        base = "S" + base
    name, n = base, 2
    while name in taken:
        name, n = f"{base}{n}", n + 1
    taken.add(name)
    return name


def _scene_class(script: Script, spec: SceneSpec, path: Path, taken: set[str]) -> type:
    from blueprint.scene import BlueprintScene

    formats = tuple(spec.formats or script.formats)
    pace = spec.pace or script.pace
    if spec.python:
        file, _, cls_name = spec.python.partition(":")
        module_spec = importlib.util.spec_from_file_location(f"custom_{path.stem}_{spec.id}", path.parent / file)
        module = importlib.util.module_from_spec(module_spec)
        module_spec.loader.exec_module(module)
        cls = getattr(module, cls_name)
        taken.add(cls.__name__)
        cls.formats, cls.pace, cls.subtitles = formats, pace, script.subtitles
        return cls

    file_name = path.name

    def construct(self: BlueprintScene) -> None:
        _Runner(self, file_name).run(spec)

    return type(_class_name(spec.id, taken), (BlueprintScene,), {
        "construct": construct, "grid": spec.grid, "formats": formats,
        "pace": pace, "subtitles": script.subtitles,
        "__doc__": f"Scene `{spec.id}` compiled from {file_name}.",
    })


class _Runner:
    """Builds components and plays the steps of one scene."""

    def __init__(self, scene, file: str) -> None:
        self.scene, self.file = scene, file
        self.theme = get_theme()
        self.objs: dict[str, Any] = {}
        self.specs: dict[str, ComponentSpec] = {}
        self.extras: dict[str, list] = {}  # mobjects a verb created (rise dots, ghost text) per target

    # ---- helpers ----

    def fail(self, exc: Exception, line: int) -> None:
        raise ScriptErrors([ScriptError(f"{type(exc).__name__}: {exc}", line)], self.file) from exc

    def color(self, value: Any) -> Any:
        """A color name (`yellow`) becomes the theme's hex; hex strings pass through."""
        if isinstance(value, str) and value in COLOR_NAMES:
            pal = self.theme.palette
            return {"muted": pal.text_muted}.get(value) or getattr(pal, value)
        return value

    def resolve_args(self, args: dict[str, Any]) -> dict[str, Any]:
        out = {}
        for key, value in args.items():
            if key in COLOR_KEYS or key.endswith("_color"):
                value = self.color(value)
            elif key == "t2c" and isinstance(value, dict):
                value = {text: self.color(c) for text, c in value.items()}
            out[key] = value
        return out

    def ref(self, ref: str) -> Any:
        """The mobject for `id` or `id.part`."""
        cid, _, part = ref.partition(".")
        obj = self.objs[cid]
        return registry.get_part(self.specs[cid], obj, part) if part else obj

    # ---- building ----

    def build(self, payload: dict, parent_region: str | None = None, in_setup: bool = False) -> Any:
        """Create a component from a `show` payload, place it, and register its id."""
        scene = self.scene
        spec = COMPONENTS[payload["component"]]
        merged = dict(payload)
        merged.update(payload.get("layout", {}).get(scene.profile.name, {}))  # per-format overrides
        region_name = merged.get("region") or parent_region
        region = scene.region(region_name)

        kwargs: dict[str, Any] = {}
        if spec.name == "Group":
            kwargs["children"] = [self.build(c, parent_region=region_name) for c in merged["children"]]
        for key, value in self.resolve_args({k: v for k, v in merged.items() if k not in SHOW_KEYS}).items():
            if key in spec.skip_ctor:
                continue
            if key in spec.refs:
                value = self.ref(value)
            if spec.name == "FunctionPlot" and key == "function":
                value = registry.FUNCTIONS[value]
            kwargs[spec.rename.get(key, key)] = value

        # Default width/height come from the region; `size: [w, h]` scales them as fractions of it.
        params = spec.ctor_params()
        if spec.sized:
            for key, value in spec.sized(region, scene.stacked).items():
                kwargs.setdefault(key, value)
        if "size" in merged:
            frac_w, frac_h = (list(merged["size"]) + [1.0, 1.0])[:2]
            if "width" in params and "width" not in payload:
                kwargs["width"] = region.width * frac_w
            if "height" in params and "height" not in payload:
                kwargs["height"] = region.height * frac_h

        obj = spec.cls(**kwargs)
        if merged.get("region") is not None:  # top-level components are placed; children arrange inside Group
            scene.place(obj, merged["region"], padding=merged.get("padding", 0.1), grow=bool(merged.get("grow", False)))
        if spec.name == "Callout":
            edge = registry.EDGES.get(merged.get("edge")) if merged.get("edge") else None
            obj.point_to(self.ref(merged["target"]), edge=edge, elbow=bool(merged.get("elbow", False)))

        if merged.get("id"):
            self.objs[merged["id"]] = obj
            self.specs[merged["id"]] = spec
        return obj

    def show(self, payload: dict, instant: bool = False) -> list:
        obj = self.build(payload)
        if instant:
            self.scene.add(obj)
            return []
        if payload.get("defer"):
            return []  # placed but not shown; a later verb (e.g. write_parts) reveals it
        spec = COMPONENTS[payload["component"]]
        if spec.add_first:
            self.scene.add(obj)
        if spec.intro:
            return [getattr(obj, spec.intro)()]
        return [Write(obj)] if spec.name == "Equation" else [FadeIn(obj)]

    # ---- running ----

    def run(self, spec: SceneSpec) -> None:
        for payload in spec.setup:
            try:
                self.show(payload, instant=True)
            except Exception as exc:  # noqa: BLE001  (wrapped with the script line)
                self.fail(exc, line_of(payload))
        for step in spec.steps:
            self.run_step(step)

    def run_step(self, step) -> None:
        scene = self.scene
        with scene.step(step.say, min_duration=step.run_time or 0.0) as s:
            self.show_subtitle(s, step)
            actions = step.do
            i = 0
            while i < len(actions):
                # Gather actions chained with `together: true` into one play() call.
                group = [actions[i]]
                while group[-1].together and i + len(group) < len(actions):
                    group.append(actions[i + len(group)])
                i += len(group)
                if group[0].at:
                    s.until(group[0].at)
                run_time = group[0].run_time or self.default_run_time(s, actions, i)
                anims = []
                for action in group:
                    try:
                        anims.extend(self.execute(action))
                    except ScriptErrors:
                        raise
                    except Exception as exc:  # noqa: BLE001
                        self.fail(exc, action.line)
                if anims:
                    scene.play(*anims, run_time=run_time)

    def show_subtitle(self, s, step) -> None:
        """Put this step's caption on screen (it is swapped out when the next step starts)."""
        self.scene.set_subtitle(None)
        text = step.subtitle if isinstance(step.subtitle, str) else s.timing.text
        if not self.scene.subtitles or step.subtitle is False or not text:
            return
        s.record.subtitle = text
        self.scene.set_subtitle(text)

    def default_run_time(self, s, actions: list[ActionSpec], next_index: int) -> float:
        """Fill the time until the next mark (clamped), or until the narration ends for the last action."""
        if next_index >= len(actions):
            return s.to_end(floor=0.5, cap=1.6)
        if actions[next_index].at:
            return s.to(actions[next_index].at, floor=0.4, cap=2.5)
        return self.scene.dur(0.8)

    def execute(self, action: ActionSpec) -> list:
        """Do one action; returns the animations to play (instant effects happen here)."""
        verb, payload, scene = action.verb, getattr(action, action.verb), self.scene
        if verb == "show":
            return self.show(payload)
        if verb == "hide":
            targets = payload.get("target") if isinstance(payload, dict) else payload
            mobs = []
            for t in ([targets] if isinstance(targets, str) else targets):
                mobs.append(self.ref(t))
                mobs.extend(self.extras.get(t, []))
            return [FadeOut(m) for m in mobs]
        if verb == "call":
            return self.call(payload)
        if verb == "highlight":
            return self.highlight(payload)
        if verb == "wait":
            scene.wait(float(payload))
            return []
        if verb == "camera":
            if payload == "reset":
                return [scene.reset_camera()]
            return [scene.focus_on(self.ref(payload["focus"]), zoom=float(payload.get("zoom", 1.6)))]
        if verb == "clear":
            scene.clear_all(float(payload.get("run_time", 0.5)) if isinstance(payload, dict) else 0.5)
            return []
        raise AssertionError(verb)

    def call(self, payload: dict) -> list:
        target = payload["target"]
        args = self.resolve_args(dict(payload.get("args") or {}))
        result = getattr(self.objs[target], payload["verb"])(**args)
        if isinstance(result, tuple):  # verbs like `rise` also return the mobjects they created
            made, anim = result
            self.extras.setdefault(target, []).append(made)
            return [anim]
        return [result]

    def highlight(self, payload: dict) -> list:
        from blueprint.components.core.shapes import Highlight

        if "line" in payload:
            code = self.objs[payload["target"]]  # validated: the target is a CodeBlock
            line = int(payload["line"])
            mob = code.find(line, payload["text"]) if "text" in payload else code.lines[line - 1]
        else:
            mob = self.ref(payload["target"])
        options = self.resolve_args({k: v for k, v in payload.items() if k in ("color", "buff")})
        shape = Highlight(mob, kind=payload.get("kind", "box"), **options)
        if payload.get("id"):
            self.objs[payload["id"]] = shape
            self.specs[payload["id"]] = registry.get_component("Group")
        return [shape.appear()]
