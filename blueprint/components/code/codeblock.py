"""CodeBlock: a VS Code-style editor card with One Dark Pro Darker token colors.

The whole listing (gutter + code) is one Pango MarkupText, so baselines and
monospace columns line up exactly. Each glyph is then mapped back to its line
and token, which is what the animation verbs (Phase 1) work on.
"""

from __future__ import annotations

import logging
from xml.sax.saxutils import escape

from manim import Circle, MarkupText, Rectangle, RoundedRectangle, Text, VGroup

from blueprint.layout import px_to_font_size, px_to_stroke
from blueprint.theme import Theme, get_theme
from blueprint.theme.onedark_pro_darker import classify_code

log = logging.getLogger("blueprint.code")

GUTTER_GAP = "  "  # spaces between line number and code


class CodeBlock(VGroup):
    """Syntax-highlighted code in an editor window (rounded card, three dots, filename tab, gutter).

    YAML: `show: { component: CodeBlock, id: code, language: python, filename: softmax.py,
                   code: "def softmax(z):\\n    ...", region: main }`

    Attributes for animation:
      - `lines[i]`: VGroup of the code glyphs on line i (0-based, gutter excluded)
      - `tokens[i]`: list of (text, role, VGroup of glyphs) for line i
      - `gutter[i]`: the line-number glyphs for line i
    """

    def __init__(
        self,
        code: str,
        language: str = "python",
        filename: str | None = None,
        font_px: float = 36,
        show_gutter: bool = True,
        window_dots: bool = True,
        theme: Theme | None = None,
    ) -> None:
        super().__init__()
        self.theme = theme = theme or get_theme()
        self.base_font_px = font_px
        self.is_code = True  # fit_to uses the format's code legibility floor
        self.source = code
        self.token_lines = classify_code(code, language)

        # Step 1: lay out gutter + code as a single markup text.
        markup = self._markup(self.token_lines, show_gutter)
        self.text = MarkupText(markup, font=theme.fonts.code, font_size=px_to_font_size(font_px))

        # Step 2: map glyphs back to lines and tokens so verbs can target them.
        self._index_glyphs(show_gutter)

        # Step 3: draw the editor window around the text.
        self.chrome = self._chrome(filename, window_dots, font_px)
        self.add(self.chrome, self.text)

    @classmethod
    def from_string(cls, code: str, language: str = "python", **kwargs) -> CodeBlock:
        return cls(code, language=language, **kwargs)

    # ---- building ---------------------------------------------------------

    def _markup(self, token_lines: list[list[tuple[str, str]]], show_gutter: bool) -> str:
        """Pango markup: a colored span per token, gutter numbers right-aligned."""
        colors = self.theme.code
        width = len(str(len(token_lines)))
        rows = []
        for n, tokens in enumerate(token_lines, start=1):
            row = ""
            if show_gutter:
                row += f'<span foreground="{colors.gutter}">{str(n).rjust(width)}</span>{GUTTER_GAP}'
            for text, role in tokens:
                style = ' style="italic"' if role == "comment" else ""
                row += f'<span foreground="{colors.for_role(role)}"{style}>{escape(text)}</span>'
            rows.append(row)
        # Ligatures off: JetBrains Mono would merge "->" or "==" into one glyph and break indexing.
        return '<span font_features="liga=0,calt=0">' + "\n".join(rows) + "</span>"

    def _index_glyphs(self, show_gutter: bool) -> None:
        """Walk the glyph list in reading order and slice it per gutter number and token."""
        glyphs = list(self.text.submobjects)
        expected = sum(
            (len(str(n)) if show_gutter else 0) + sum(len(t.replace(" ", "")) for t, _ in toks)
            for n, toks in enumerate(self.token_lines, start=1)
        )
        self.lines: list[VGroup] = []
        self.tokens: list[list[tuple[str, str, VGroup]]] = []
        self.gutter: list[VGroup] = []
        if len(glyphs) != expected:
            log.warning("CodeBlock glyph count %d != expected %d; token verbs disabled.",
                        len(glyphs), expected)
            return

        cursor = 0
        for n, toks in enumerate(self.token_lines, start=1):
            # Gutter digits for this line.
            k = len(str(n)) if show_gutter else 0
            self.gutter.append(VGroup(*glyphs[cursor:cursor + k]))
            cursor += k
            # Each token owns as many glyphs as it has non-space characters.
            line_tokens = []
            for text, role in toks:
                k = len(text.replace(" ", ""))
                line_tokens.append((text, role, VGroup(*glyphs[cursor:cursor + k])))
                cursor += k
            self.tokens.append(line_tokens)
            self.lines.append(VGroup(*[g for _, _, grp in line_tokens for g in grp]))

    def _chrome(self, filename: str | None, window_dots: bool, font_px: float) -> VGroup:
        """Rounded window: dark title bar with dots and a filename tab, editor area behind the code."""
        colors, pal = self.theme.code, self.theme.palette
        unit = font_px / 36 * 0.27  # scale chrome with the font
        pad_x, pad_y, bar_h = 1.6 * unit, 1.3 * unit, 1.7 * unit
        radius = self.theme.corner_radius * font_px / 36 * 1.4

        # Step 1: sizes from the text block.
        width = self.text.width + 2 * pad_x
        body_h = self.text.height + 2 * pad_y
        min_w = 8 * unit + (len(filename) * 0.6 * unit if filename else 0)
        width = max(width, min_w)
        total_h = body_h + bar_h

        # Step 2: outer card (title-bar color) and the editor area below the bar.
        outer = RoundedRectangle(width=width, height=total_h, corner_radius=radius,
                                 fill_color=colors.title_bar, fill_opacity=1,
                                 stroke_color=pal.line, stroke_opacity=0.12,
                                 stroke_width=px_to_stroke(1.5))
        editor = RoundedRectangle(width=width, height=body_h, corner_radius=radius,
                                  fill_color=colors.background, fill_opacity=1, stroke_width=0)
        editor.align_to(outer, direction=[0, -1, 0])
        # Square off the editor's top corners where it meets the bar.
        patch = Rectangle(width=width, height=radius, fill_color=colors.background,
                          fill_opacity=1, stroke_width=0)
        patch.align_to(editor, direction=[0, 1, 0])
        chrome = VGroup(outer, editor, patch)
        bar_center_y = outer.get_top()[1] - bar_h / 2

        # Step 3: the three window dots, drawn in theme accents (dimmed).
        x = outer.get_left()[0] + 0.9 * unit
        if window_dots:
            for color in (pal.red, pal.yellow, pal.green):
                dot = Circle(radius=0.22 * unit, fill_color=color, fill_opacity=0.85, stroke_width=0)
                dot.move_to([x, bar_center_y, 0])
                chrome.add(dot)
                x += 0.75 * unit
            x += 0.4 * unit

        # Step 4: the filename tab, same color as the editor so it reads as "open".
        if filename:
            label = Text(filename, font=self.theme.fonts.sans, color=colors.gutter_active,
                         font_size=px_to_font_size(font_px * 0.72))
            tab = Rectangle(width=label.width + 1.4 * unit, height=bar_h,
                            fill_color=colors.background, fill_opacity=1, stroke_width=0)
            tab.move_to([x + tab.width / 2, bar_center_y, 0])
            label.move_to(tab)
            chrome.add(tab, label)

        # Step 5: put the text inside the editor area, top-left aligned with padding.
        self.text.move_to([outer.get_left()[0] + pad_x + self.text.width / 2,
                           editor.get_top()[1] - pad_y - self.text.height / 2, 0])
        return chrome
