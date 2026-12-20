"""Parse [[mark]] tags out of a narration line."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

MARK_RE = re.compile(r"\[\[\s*([A-Za-z_][\w-]*)\s*\]\]")


@dataclass(frozen=True)
class ParsedLine:
    """A narration line with its marks removed.

    `marks` maps a mark name to the index of the word it sits in front of
    (len(words) for a mark at the very end).
    """

    text: str
    words: list[str]
    marks: dict[str, int] = field(default_factory=dict)


def parse_marks(line: str) -> ParsedLine:
    """Split `line` into clean words and remember where each [[mark]] was."""
    words: list[str] = []
    marks: dict[str, int] = {}

    # re.split with one group alternates: text, mark name, text, mark name, ...
    pieces = MARK_RE.split(line or "")
    for i, piece in enumerate(pieces):
        if i % 2 == 0:
            words.extend(piece.split())
            continue
        if piece in marks:
            raise ValueError(f"mark [[{piece}]] appears twice in: {line!r}")
        marks[piece] = len(words)

    return ParsedLine(text=" ".join(words), words=words, marks=marks)
