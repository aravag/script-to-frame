"""CodeBlock: a VS Code-style editor card with One Dark Pro Darker token colors.

The whole listing (gutter + code) is one Pango MarkupText, so baselines and
monospace columns line up exactly. Each glyph is then mapped back to its line,
token and character, which is what the animation verbs work on.

Line numbers in the public verbs are 1-based, matching the gutter.
"""

from __future__ import annotations

import logging
from collections.abc import Iterable
from xml.sax.saxutils import escape

import numpy as np
from manim import (
    RIGHT,
    Animation,
    AnimationGroup,
    Circle,
    MarkupText,
    Rectangle,
    Restore,
    RoundedRectangle,
    Succession,
    Text,
    VGroup,
)

from blueprint.layout import px_to_font_size, px_to_stroke
from blueprint.theme import Theme, get_theme
from blueprint.theme.onedark_pro_darker import classify_code

log = logging.getLogger("blueprint.code")

GUTTER_GAP = "  "  # spaces between line number and code
Z_WINDOW, Z_HIGHLIGHT, Z_TEXT = 0.0, 0.25, 0.5  # draw order inside the card


class CodeBlock(VGroup):
    """Syntax-highlighted code in an editor window (rounded card, three dots, filename tab, gutter).

    Verbs (line numbers 1-based):
      `type_on()`            chrome appears, then the code types in character by character
                             (add the block to the scene first: `self.add(code)`)
      `highlight_lines(ls)`  editor line-highlight behind those lines
      `dim_except(ls)`       fade every other line; `undim()` restores
      `find(line, text)`     glyphs of `text` on `line` (to box, underline or point at)
      `show_value(line, s)`  debugger-style ghost text at the end of a line
    YAML: `show: { component: CodeBlock, id: code, language: python, filename: softmax.py,
                   code: "def softmax(z):\\n    ...", region: main }`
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
        self.show_gutter = show_gutter
        self.token_lines = classify_code(code, language)

        # Step 1: lay out gutter + code as a single markup text.
        markup = self._markup(self.token_lines, show_gutter)
        self.text = MarkupText(markup, font=theme.fonts.code, font_size=px_to_font_size(font_px))

        # Step 2: map glyphs back to lines, tokens and characters so verbs can target them.
        self._index_glyphs(show_gutter)

        # Step 3: draw the editor window around the text.
        self.chrome = self._chrome(filename, window_dots, font_px)
        self.add(self.chrome, self.text)

        # Step 4: fix the draw order explicitly (window < line highlights < text). Animated
        # highlight bands get re-added to the scene on top, which would otherwise cover the text.
        self.chrome.set_z_index(Z_WINDOW)
        self.highlight_layer.set_z_index(Z_HIGHLIGHT)
        self.text.set_z_index(Z_TEXT)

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
        """Walk the glyph list in reading order and slice it per gutter number, token and character."""
        glyphs = list(self.text.submobjects)
        expected = sum(
            (len(str(n)) if show_gutter else 0) + sum(len(t.replace(" ", "")) for t, _ in toks)
            for n, toks in enumerate(self.token_lines, start=1)
        )
        self.lines: list[VGroup] = []
        self.tokens: list[list[tuple[str, str, VGroup]]] = []
        self.gutter: list[VGroup] = []
        self.chars: list[list[tuple[str, object]]] = []  # per line: (char, glyph or None for spaces)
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
            # Each token owns one glyph per non-space character.
            line_tokens, line_chars = [], []
            for text, role in toks:
                group = VGroup()
                for ch in text:
                    if ch == " ":
                        line_chars.append((ch, None))
                    else:
                        group.add(glyphs[cursor])
                        line_chars.append((ch, glyphs[cursor]))
                        cursor += 1
                line_tokens.append((text, role, group))
            self.tokens.append(line_tokens)
            self.chars.append(line_chars)
            self.lines.append(VGroup(*[g for _, _, grp in line_tokens for g in grp]))

    def _chrome(self, filename: str | None, window_dots: bool, font_px: float) -> VGroup:
        """Rounded window: dark title bar with dots and a filename tab, editor area behind the code."""
        colors, pal = self.theme.code, self.theme.palette
        unit = font_px / 135  # one em, in units; chrome scales with the font
        pad_x, pad_y, bar_h = 1.2 * unit, 1.0 * unit, 1.7 * unit
        radius = self.theme.corner_radius * font_px / 36 * 1.4

        # Step 1: sizes from the text block.
        min_w = 8 * unit + (len(filename) * 0.6 * unit if filename else 0)
        width = max(self.text.width + 2 * pad_x, min_w)
        body_h = self.text.height + 2 * pad_y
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
        self.editor_box = editor
        bar_center_y = outer.get_top()[1] - bar_h / 2

        # Step 3: the three window dots, drawn in theme accents.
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
                         font_size=px_to_font_size(font_px * 0.8))
            tab = Rectangle(width=label.width + 1.4 * unit, height=bar_h,
                            fill_color=colors.background, fill_opacity=1, stroke_width=0)
            tab.move_to([x + tab.width / 2, bar_center_y, 0])
            label.move_to(tab)
            chrome.add(tab, label)

        # Step 5: put the text inside the editor area, top-left aligned with padding.
        self.text.move_to([outer.get_left()[0] + pad_x + self.text.width / 2,
                           editor.get_top()[1] - pad_y - self.text.height / 2, 0])
        # Highlights go in their own layer, drawn after the window and before the text.
        self.highlight_layer = VGroup()
        chrome.add(self.highlight_layer)
        return chrome

    # ---- geometry ----------------------------------------------------------

    def _line_centers(self) -> np.ndarray:
        """y of each line's center (from gutter digits, which every line has)."""
        rows = self.gutter if self.show_gutter else self.lines
        ys = np.array([g.get_center()[1] if len(g) else np.nan for g in rows], dtype=float)
        known = np.flatnonzero(~np.isnan(ys))
        if len(known) == 0:
            return np.full(len(rows), self.text.get_center()[1])
        # Empty lines (no gutter) get interpolated positions.
        return np.interp(np.arange(len(rows)), known, ys[known])

    def _line_pitch(self) -> float:
        ys = self._line_centers()
        return float(abs(ys[0] - ys[1])) if len(ys) > 1 else self.text.height

    def _check_line(self, line: int) -> int:
        if not 1 <= line <= len(self.token_lines):
            raise IndexError(f"line {line} out of range 1..{len(self.token_lines)}")
        return line - 1

    def find(self, line: int, text: str) -> VGroup:
        """Glyphs of the first occurrence of `text` on `line` (spaces carry no glyph)."""
        i = self._check_line(line)
        chars = self.chars[i]
        source = "".join(c for c, _ in chars)
        at = source.find(text)
        if at < 0:
            raise ValueError(f"{text!r} not found on line {line}: {source!r}")
        return VGroup(*[g for _, g in chars[at:at + len(text)] if g is not None])

    # ---- verbs ---------------------------------------------------------------

    def type_on(self, run_time: float = 2.5, chrome_time: float = 0.5) -> Animation:
        """Window fades in, then each line's number and characters appear in reading order."""
        # Hide everything now; the animation brings it back without re-adding sub-parts to the scene.
        self.chrome.save_state()
        self.chrome.set_opacity(0)
        order = []
        for gutter, line in zip(self.gutter or [VGroup()] * len(self.lines), self.lines, strict=True):
            order.extend(gutter)
            order.extend(line)
        for g in order:
            g.set_fill(opacity=0)
        typing = AnimationGroup(*[g.animate.set_fill(opacity=1) for g in order], lag_ratio=1,
                                run_time=max(run_time - chrome_time, 0.2))
        return Succession(Restore(self.chrome, run_time=chrome_time), typing)

    def highlight_lines(self, lines: Iterable[int], color: str | None = None,
                        run_time: float = 0.4) -> Animation:
        """Editor line-highlight band behind the given lines."""
        color = color or self.theme.code.line_highlight
        centers, pitch = self._line_centers(), self._line_pitch()
        anims = []
        for line in lines:
            y = centers[self._check_line(line)]
            band = Rectangle(width=self.editor_box.width, height=pitch, stroke_width=0,
                             fill_color=color, fill_opacity=0)
            band.move_to([self.editor_box.get_center()[0], y, 0])
            band.set_z_index(Z_HIGHLIGHT)
            self.highlight_layer.add(band)
            anims.append(band.animate.set_fill(opacity=1))
        return AnimationGroup(*anims, run_time=run_time)

    def clear_highlights(self, run_time: float = 0.3) -> Animation:
        return AnimationGroup(*[b.animate.set_fill(opacity=0) for b in self.highlight_layer],
                              run_time=run_time)

    def dim_except(self, lines: Iterable[int], opacity: float = 0.3, run_time: float = 0.5) -> Animation:
        """Fade every line (code and gutter number) except `lines`, empty lines included."""
        keep = {self._check_line(n) for n in lines}
        gutter = self.gutter or [VGroup()] * len(self.lines)  # no gutter when show_gutter=False
        dimmed = VGroup(*[VGroup(self.lines[i], gutter[i]) for i in range(len(self.lines))
                          if i not in keep])
        return AnimationGroup(dimmed.animate.set_fill(opacity=opacity), run_time=run_time)

    def undim(self, run_time: float = 0.5) -> Animation:
        return AnimationGroup(VGroup(*self.lines, *self.gutter).animate.set_fill(opacity=1),
                              run_time=run_time)

    def show_value(self, line: int, text: str, run_time: float = 0.6) -> tuple[Text, Animation]:
        """Ghost text (comment color, italic) after the end of `line`, like an inline debugger value."""
        from manim import FadeIn

        i = self._check_line(line)
        ghost = Text(text, font=self.theme.fonts.code, slant="ITALIC", color=self.theme.code.comment,
                     font_size=px_to_font_size(self.base_font_px * 0.9))
        ghost.height = self._line_pitch() * 0.55  # match the block's current (fitted) scale
        anchor = self.lines[i] if len(self.lines[i]) else self.gutter[i]
        ghost.next_to(anchor, RIGHT, buff=self._line_pitch() * 0.8)
        ghost.set_y(self._line_centers()[i])
        return ghost, FadeIn(ghost, shift=RIGHT * 0.1, run_time=run_time)
