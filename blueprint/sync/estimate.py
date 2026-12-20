"""Draft timings: how long a narration line takes to say, and when each mark lands.

Used until Rocket's recording is aligned (Phase 3 swaps in timings.json).
"""

from __future__ import annotations

from dataclasses import dataclass

from blueprint.sync.marks import parse_marks

DEFAULT_WPM = 150
# Extra pause after a word ending in this punctuation (seconds).
PAUSES = {",": 0.2, ";": 0.3, ":": 0.3, ".": 0.45, "?": 0.45, "!": 0.45}
LEAD_IN = 0.15  # breath before the first word
TAIL = 0.35  # settle after the last word


@dataclass(frozen=True)
class StepTiming:
    """Timing of one step, in seconds from the step's start."""

    text: str
    duration: float
    marks: dict[str, float]
    word_starts: list[float]


def estimate_step(line: str | None, wpm: float = DEFAULT_WPM, min_duration: float = 0.0,
                  pace: float = 1.0) -> StepTiming:
    """Estimate when each word starts, where the marks fall, and the step's total length.

    `pace` > 1 speeds everything up (words, pauses, lead-in, tail); < 1 slows it down.
    """
    min_duration = min_duration / pace
    parsed = parse_marks(line or "")
    if not parsed.words:
        marks = {name: 0.0 for name in parsed.marks}
        return StepTiming(text="", duration=min_duration, marks=marks, word_starts=[])

    # Step 1: walk the words at a steady pace, adding pauses after punctuation.
    per_word = 60.0 / wpm / pace
    t = LEAD_IN / pace
    starts: list[float] = []
    for word in parsed.words:
        starts.append(t)
        t += per_word + PAUSES.get(word[-1], 0.0) / pace
    end_of_speech = t

    # Step 2: a mark lands when the word after it starts (or at the end of speech).
    marks = {
        name: starts[idx] if idx < len(starts) else end_of_speech for name, idx in parsed.marks.items()
    }
    duration = max(end_of_speech + TAIL / pace, min_duration)
    return StepTiming(text=parsed.text, duration=duration, marks=marks, word_starts=starts)
