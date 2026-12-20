# Blueprint — conventions

- Build plan: `PLAN.md`. Work phase by phase; don't start a phase until the previous one's acceptance checks pass.
- **To make a video: read `docs/AUTHORING.md` then `docs/COMPONENTS.md`, write `videos/<name>/script.yaml`, then
  `bp check|render` (`bp.cmd` in the repo root; on PATH). Don't read or edit library code for this.**
  Regenerate COMPONENTS.md with `python -m blueprint.compiler.docs` after changing the registry.
- Python 3.11+, type hints, `ruff` + `pytest`. Small functions, a plain-language comment above each step.
- Components never hard-code screen coordinates (use `layout/` regions) or colors (use the active theme).
- Render env: Windows, `.venv` (Python 3.14, Manim 0.22.1), MiKTeX at
  `%LOCALAPPDATA%\Programs\MiKTeX\miktex\bin\x64` (prepend to PATH if `latex` isn't found; package
  auto-install is on). Phase 0 stills: `.venv\Scripts\python.exe gallery\_phase0\make_phase0.py`.
- `blueprint.layout` and `blueprint.theme` must not import Manim, so their unit tests run anywhere.
- Text sizes are em pixels at 1080p: use `px_to_font_size` for Text and `px_to_tex_size` for MathTex.
- After any visual change, render stills and **open the PNGs and look** before calling it done.
