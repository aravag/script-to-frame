"""The `blueprint` command: render, stills, preview, new.

    blueprint render videos/softmax --format reel long --draft
    blueprint stills videos/softmax --format reel --quality draft
    blueprint new my_video

A "video" is a folder (or a .py file) that defines `SCENES`, a list of BlueprintScene subclasses.
YAML scripts (`script.yaml`) arrive with the compiler in Phase 2.
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import sys
from pathlib import Path

# ---- finding and loading a video ------------------------------------------------


def find_video_file(target: Path) -> Path:
    """Resolve a folder or .py path to the Python file that defines SCENES."""
    if target.is_file():
        return target
    if not target.is_dir():
        raise SystemExit(f"error: {target} is not a file or folder")
    if (target / "script.yaml").exists():
        return target / "script.yaml"
    candidates = [p for p in sorted(target.glob("*.py")) if "SCENES" in p.read_text(encoding="utf-8")]
    if len(candidates) != 1:
        raise SystemExit(f"error: expected exactly one .py file defining SCENES in {target}, "
                         f"found {len(candidates)}")
    return candidates[0]


def load_scenes(video_file: Path) -> list[type]:
    """Compile a script.yaml, or import a Python video file and return its SCENES list."""
    if video_file.suffix in (".yaml", ".yml"):
        from blueprint.compiler import ScriptErrors, compile_script

        try:
            return compile_script(video_file).scenes
        except ScriptErrors as exc:
            n = len(exc.errors)
            raise SystemExit(f"{exc}\n\n{n} problem(s) in {video_file.name}; nothing was rendered.") from None
    spec = importlib.util.spec_from_file_location(f"video_{video_file.stem}", video_file)
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(video_file.parent))
    spec.loader.exec_module(module)
    scenes = getattr(module, "SCENES", None)
    if not scenes:
        raise SystemExit(f"error: {video_file} defines no SCENES list")
    return list(scenes)


def video_dir(target: Path) -> Path:
    return target if target.is_dir() else target.parent


# ---- commands -------------------------------------------------------------------


def cmd_render(args: argparse.Namespace) -> None:
    from blueprint.render import render_video
    from blueprint.stills import step_end_stills

    target = Path(args.video)
    scenes = load_scenes(find_video_file(target))
    out_dir = video_dir(target) / "renders"
    quality = "draft" if args.draft else "final" if args.final else args.quality

    for fmt in args.format:
        video = render_video(scenes, fmt, quality, out_dir, only=args.only, safe_zones=args.safe_zones,
                             media_dir=Path.cwd() / "media")
        print(f"wrote {video}")
        if args.stills:
            for clip in sorted((out_dir / "scenes").glob(f"*_{fmt}_{quality}.mp4")):
                step_end_stills(clip, out_dir / "stills" / f"{fmt}_{quality}")
            print(f"stills in {out_dir / 'stills' / f'{fmt}_{quality}'}")


def cmd_check(args: argparse.Namespace) -> None:
    """Validate a script.yaml without rendering: prints every problem with its line number."""
    from blueprint.compiler import ScriptErrors, check_script

    path = find_video_file(Path(args.video))
    if path.suffix not in (".yaml", ".yml"):
        raise SystemExit(f"error: `check` validates script.yaml files; {path.name} is Python")
    try:
        script = check_script(path)
    except ScriptErrors as exc:
        raise SystemExit(f"{exc}\n\n{len(exc.errors)} problem(s) in {path.name}") from None
    steps = sum(len(s.steps) for s in script.scenes)
    print(f"{path.name}: OK ({len(script.scenes)} scenes, {steps} steps)")


def cmd_stills(args: argparse.Namespace) -> None:
    from blueprint.stills import step_end_stills

    out_dir = video_dir(Path(args.video)) / "renders"
    clips = sorted((out_dir / "scenes").glob(f"*_{args.format}_{args.quality}.mp4"))
    if not clips:
        raise SystemExit(f"error: no {args.format}/{args.quality} clips in {out_dir / 'scenes'}; "
                         f"run `blueprint render` first")
    for clip in clips:
        step_end_stills(clip, out_dir / "stills" / f"{args.format}_{args.quality}")
    print(f"stills in {out_dir / 'stills' / f'{args.format}_{args.quality}'}")


def cmd_preview(args: argparse.Namespace) -> None:
    args.draft, args.final, args.quality = False, False, "preview"
    args.format, args.only, args.safe_zones, args.stills = [args.format], None, False, False
    cmd_render(args)
    movie = video_dir(Path(args.video)) / "renders" / f"{args.format[0]}_preview.mp4"
    if hasattr(os, "startfile"):
        os.startfile(movie)  # noqa: S606  # Windows: open in the default player


YAML_TEMPLATE = """\
title: {title}
scenes:
  - id: intro
    steps:
      - say: "One sentence of narration. [[bars]]"
        do:
          - show: {{ component: Title, id: t, text: "{title}", region: title }}
            together: true
          - show: {{ component: BarChart, id: chart, values: [1, 2, 3], labels: [A, B, C], region: main }}
            at: bars
      - run_time: 0.5
        do:
          - clear: true
"""


def cmd_new(args: argparse.Namespace) -> None:
    folder = Path("videos") / args.name
    if folder.exists():
        raise SystemExit(f"error: {folder} already exists")
    folder.mkdir(parents=True)
    title = args.name.replace("_", " ").replace("-", " ").capitalize()
    (folder / "script.yaml").write_text(YAML_TEMPLATE.format(title=title), encoding="utf-8")
    print(f"created {folder / 'script.yaml'}")
    print(f"next: blueprint check {folder}, then blueprint render {folder} --draft --stills")


# ---- entry point ----------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="blueprint", description="Code-driven explainer videos on Manim.")
    sub = parser.add_subparsers(dest="command", required=True)

    render = sub.add_parser("render", help="render a video (all scenes, joined)")
    render.add_argument("video", help="video folder or .py file that defines SCENES")
    render.add_argument("--format", nargs="+", default=["reel"], choices=["reel", "short", "long"])
    quality = render.add_mutually_exclusive_group()
    quality.add_argument("--quality", default="preview", choices=["draft", "preview", "final"])
    quality.add_argument("--draft", action="store_true", help="480p/15fps animatic")
    quality.add_argument("--final", action="store_true", help="1080p/60fps")
    render.add_argument("--only", nargs="*", metavar="SCENE", help="re-render just these scene classes")
    render.add_argument("--safe-zones", action="store_true", help="draw the safe-zone debug overlay")
    render.add_argument("--stills", action="store_true", help="save a PNG at the end of every step")
    render.set_defaults(func=cmd_render)

    check = sub.add_parser("check", help="validate script.yaml (no rendering); lists every problem with its line")
    check.add_argument("video", help="video folder or script.yaml")
    check.set_defaults(func=cmd_check)

    stills = sub.add_parser("stills", help="save a PNG at the end of every step of rendered scenes")
    stills.add_argument("video")
    stills.add_argument("--format", default="reel", choices=["reel", "short", "long"])
    stills.add_argument("--quality", default="draft", choices=["draft", "preview", "final"])
    stills.set_defaults(func=cmd_stills)

    preview = sub.add_parser("preview", help="render at 720p/30fps and open the player")
    preview.add_argument("video")
    preview.add_argument("--format", default="reel", choices=["reel", "short", "long"])
    preview.set_defaults(func=cmd_preview)

    new = sub.add_parser("new", help="scaffold videos/<name>/<name>.py")
    new.add_argument("name")
    new.set_defaults(func=cmd_new)
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
