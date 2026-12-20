"""Steps: one narration line plus the animations that go with it.

    with self.step("The network spits out a score for each button. [[scores]]") as s:
        s.until("scores")                      # wait for the word after [[scores]]
        self.play(chart.grow(), run_time=s.to_end(cap=1.2))
    # leaving the block waits out the rest of the line

If the animations run longer than the narration, the step simply ends later
(and the overrun is logged), so nothing gets cut off.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from blueprint.sync.estimate import StepTiming, estimate_step

if TYPE_CHECKING:
    from blueprint.scene import BlueprintScene

log = logging.getLogger("blueprint.timeline")
MIN_WAIT = 1e-3


@dataclass
class StepRecord:
    """What actually happened in a step, in scene seconds (used for stills and reports)."""

    index: int
    say: str
    start: float
    planned: float
    end: float = 0.0
    marks: dict[str, float] = field(default_factory=dict)
    subtitle: str | None = None  # text shown on screen for this step (also written to the .srt)


class Step:
    def __init__(self, scene: BlueprintScene, say: str | None, index: int, min_duration: float) -> None:
        self.scene = scene
        self.index = index
        self.timing: StepTiming = scene.timing_for(index, say, min_duration)
        self.start = 0.0
        self.record: StepRecord | None = None

    # ---- context manager --------------------------------------------------

    def __enter__(self) -> Step:
        self.start = self.scene.time
        self.record = StepRecord(
            index=self.index,
            say=self.timing.text,
            start=self.start,
            planned=self.timing.duration,
            marks={k: self.start + v for k, v in self.timing.marks.items()},
        )
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if exc_type is not None:
            return
        # Wait out the rest of the narration, then log if animations overran it.
        self._wait(self.start + self.timing.duration - self.scene.time)
        assert self.record is not None
        self.record.end = self.scene.time
        self.scene.check_safe_area(self.index)
        overrun = self.record.end - (self.start + self.timing.duration)
        if overrun > 0.05:
            log.info("%s step %d runs %.2fs past its narration", type(self.scene).__name__,
                     self.index, overrun)
        self.scene.step_log.append(self.record)

    # ---- helpers for scene code -------------------------------------------

    def mark_time(self, mark: str) -> float:
        """Scene time at which `mark` lands."""
        if mark not in self.timing.marks:
            raise KeyError(f"no [[{mark}]] in step {self.index}: {self.timing.text!r}")
        return self.start + self.timing.marks[mark]

    def until(self, mark: str) -> None:
        """Wait until `mark` (no-op if we're already past it)."""
        self._wait(self.mark_time(mark) - self.scene.time)

    def to(self, mark: str, floor: float = 0.4, cap: float | None = None) -> float:
        """Seconds from now until `mark`, clamped, for use as a run_time."""
        return _clamp(self.mark_time(mark) - self.scene.time, floor, cap)

    def to_end(self, floor: float = 0.4, cap: float | None = None) -> float:
        """Seconds from now until the narration ends, clamped, for use as a run_time."""
        return _clamp(self.start + self.timing.duration - self.scene.time, floor, cap)

    def _wait(self, seconds: float) -> None:
        if seconds > MIN_WAIT:
            self.scene.wait(seconds)


def _clamp(x: float, floor: float, cap: float | None) -> float:
    x = max(x, floor)
    return min(x, cap) if cap is not None else x


def default_timing(say: str | None, min_duration: float, pace: float = 1.0) -> StepTiming:
    return estimate_step(say, min_duration=min_duration, pace=pace)
