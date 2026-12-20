"""One Dark Pro Darker code colors: semantic roles, a Pygments Style, and a tokenizer.

`classify_code` turns source into (text, role) pairs. Roles name a field of
`CodeColors` ("keyword", "function", ...), so CodeBlock can color and animate
each token on its own.
"""

from __future__ import annotations

from pygments import lex
from pygments.lexers import get_lexer_by_name
from pygments.style import Style
from pygments.token import (
    Comment,
    Keyword,
    Name,
    Number,
    Operator,
    String,
    Token,
    _TokenType,
)

from blueprint.theme.base import CodeColors

ONE_DARK_PRO_DARKER = CodeColors(
    background="#23272E",
    title_bar="#1B1F24",
    gutter="#495162",
    gutter_active="#ABB2BF",
    text="#ABB2BF",
    keyword="#C678DD",
    function="#61AFEF",
    string="#98C379",
    number="#D19A66",
    type="#E5C07B",
    variable="#E06C75",
    operator="#56B6C2",
    comment="#7F848E",
    line_highlight="#2C313A",
    selection="#677696",
    selection_opacity=0.376,  # 0x60 / 0xFF from #67769660
)


class OneDarkProDarkerStyle(Style):
    """Reusable Pygments style with the same colors (e.g. for HTML export)."""

    name = "one-dark-pro-darker"
    background_color = ONE_DARK_PRO_DARKER.background
    highlight_color = ONE_DARK_PRO_DARKER.line_highlight
    styles = {
        Token: ONE_DARK_PRO_DARKER.text,
        Comment: f"italic {ONE_DARK_PRO_DARKER.comment}",
        Keyword: ONE_DARK_PRO_DARKER.keyword,
        Keyword.Constant: ONE_DARK_PRO_DARKER.number,
        Name: ONE_DARK_PRO_DARKER.variable,
        Name.Function: ONE_DARK_PRO_DARKER.function,
        Name.Class: ONE_DARK_PRO_DARKER.type,
        Name.Builtin: ONE_DARK_PRO_DARKER.type,
        Name.Builtin.Pseudo: ONE_DARK_PRO_DARKER.type,
        Name.Namespace: ONE_DARK_PRO_DARKER.text,
        String: ONE_DARK_PRO_DARKER.string,
        Number: ONE_DARK_PRO_DARKER.number,
        Operator: ONE_DARK_PRO_DARKER.operator,
        Operator.Word: ONE_DARK_PRO_DARKER.keyword,
    }


def _base_role(ttype: _TokenType) -> str:
    """Map a Pygments token type to a role, before context fixes."""
    # Check the most specific families first: Keyword.Constant (True/None) is a number-ish color.
    if ttype in Keyword.Constant:
        return "number"
    if ttype in Operator.Word:  # and / or / not / in
        return "keyword"
    if ttype in Keyword:
        return "keyword"
    if ttype in Comment:
        return "comment"
    if ttype in String:
        return "string"
    if ttype in Number:
        return "number"
    if ttype in Operator:
        return "operator"
    if ttype in Name.Function:
        return "function"
    if ttype in Name.Class or ttype in Name.Builtin:
        return "type"
    if ttype in Name.Namespace:
        return "text"
    if ttype in Name:
        return "variable"
    return "text"


def classify_code(code: str, language: str = "python") -> list[list[tuple[str, str]]]:
    """Split code into lines of (text, role) tokens, colored like VS Code's One Dark Pro.

    Pygments marks every bare identifier as Name, so we use context the way the
    editor does: a name followed by "(" is a function call, and the "." of
    attribute access stays plain text instead of operator cyan.
    """
    # Step 1: tokenize with Pygments; tabs become 4 spaces so columns are stable.
    lexer = get_lexer_by_name(language, stripnl=False, ensurenl=False)
    raw = [(ttype, text) for ttype, text in lex(code.expandtabs(4), lexer)]

    # Step 2: give each token a role, then patch roles that depend on neighbours.
    roles = [_base_role(ttype) for ttype, _ in raw]
    for i, (ttype, text) in enumerate(raw):
        nxt = _next_non_space(raw, i)
        if roles[i] == "variable" and nxt is not None and raw[nxt][1].startswith("("):
            roles[i] = "function"
        if text == "." and ttype in Operator:
            roles[i] = "text"

    # Step 3: split tokens on newlines so each line is its own list.
    lines: list[list[tuple[str, str]]] = [[]]
    for (_, text), role in zip(raw, roles, strict=True):
        parts = text.split("\n")
        for j, part in enumerate(parts):
            if j > 0:
                lines.append([])
            if part:
                lines[-1].append((part, role))

    # Step 4: drop the single empty line a trailing newline leaves behind.
    if len(lines) > 1 and not lines[-1]:
        lines.pop()
    return lines


def _next_non_space(raw: list[tuple[_TokenType, str]], i: int) -> int | None:
    """Index of the next token that isn't pure whitespace, or None."""
    for j in range(i + 1, len(raw)):
        if raw[j][1].strip():
            return j
    return None
