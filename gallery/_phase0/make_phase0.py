"""Phase 0 acceptance: one still per format with grid, TeX equation, label and code card.

Run from the repo root:  .venv\\Scripts\\python.exe gallery\\_phase0\\make_phase0.py
Writes gallery/_phase0/<format>.png and <format>_safe.png (with the safe-zone overlay).
"""

from __future__ import annotations

import sys
from pathlib import Path

from manim import DOWN, MathTex, VGroup

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from blueprint import BlueprintScene  # noqa: E402
from blueprint import components as bp  # noqa: E402
from blueprint.layout import px_to_tex_size  # noqa: E402
from blueprint.render import render_scene  # noqa: E402

SOFTMAX_CODE = """import numpy as np

def softmax(z):
    e = np.exp(z - np.max(z))
    return e / e.sum()
"""


class Phase0Look(BlueprintScene):
    grid_drift = 0.0  # still frame: keep the grid where it was drawn

    def construct(self) -> None:
        pal = self.theme.palette

        # Title in the title band.
        self.add(self.place(bp.Title("What is softmax?"), "title"))

        # Equation (term-by-term sum) with a muted label under it, in the main region.
        eq = MathTex(
            r"\mathrm{softmax}(z_1)", "=",
            r"{e^{z_1}", r"\over", r"e^{z_1} + e^{z_2} + \dots + e^{z_n}}",
            font_size=px_to_tex_size(64), color=pal.text,
        )
        eq[2].set_color(pal.blue)    # numerator ties to step 1 (make positive)
        eq[4].set_color(pal.yellow)  # denominator ties to step 2 (divide by total)
        label = bp.Label("each score becomes a probability")
        group = VGroup(eq, label).arrange(DOWN, buff=0.4)
        group.base_font_px = 40
        self.add(self.place(group, "main"))

        # Code card in the aux region.
        code = bp.CodeBlock(SOFTMAX_CODE, filename="softmax.py")
        self.add(self.place(code, "aux"))


def main() -> None:
    out_dir = ROOT / "gallery" / "_phase0"
    media = ROOT / "media"
    for fmt in ("reel", "short", "long"):
        for safe in (False, True):
            name = f"{fmt}_safe.png" if safe else f"{fmt}.png"
            path = render_scene(Phase0Look, fmt, "final", still=True, safe_zones=safe,
                                out=out_dir / name, media_dir=media)
            print("wrote", path)


if __name__ == "__main__":
    main()
