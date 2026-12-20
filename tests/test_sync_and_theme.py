"""Marks, draft timing estimates, and the One Dark Pro Darker table from PLAN.md section 5.3."""

import pytest

from blueprint.sync.estimate import LEAD_IN, TAIL, estimate_step
from blueprint.sync.marks import parse_marks
from blueprint.theme.onedark_pro_darker import ONE_DARK_PRO_DARKER as C


def test_parse_marks_strips_tags_and_records_word_index():
    parsed = parse_marks("My agent sees a goomba. [[enemy]] Then it picks a button. [[end]]")
    assert parsed.text == "My agent sees a goomba. Then it picks a button."
    assert parsed.marks == {"enemy": 5, "end": 10}  # index of the word each mark sits in front of


def test_duplicate_mark_is_rejected():
    with pytest.raises(ValueError, match="twice"):
        parse_marks("a [[x]] b [[x]]")


def test_estimate_places_marks_in_order_and_inside_the_step():
    timing = estimate_step("One two three. [[a]] Four five six. [[b]]")
    assert 0 < timing.marks["a"] < timing.marks["b"] <= timing.duration - TAIL + 1e-9
    assert timing.word_starts[0] == pytest.approx(LEAD_IN)


def test_estimate_pauses_after_punctuation():
    with_stop = estimate_step("one. two")
    without = estimate_step("one two")
    assert with_stop.word_starts[1] > without.word_starts[1]


def test_step_without_narration_uses_min_duration():
    timing = estimate_step(None, min_duration=0.6)
    assert timing.duration == 0.6 and timing.marks == {}


def test_one_dark_pro_darker_matches_the_spec_table():
    assert C.background == "#23272E"
    assert (C.gutter, C.gutter_active) == ("#495162", "#ABB2BF")
    assert C.text == "#ABB2BF"
    assert C.keyword == "#C678DD"
    assert C.function == "#61AFEF"
    assert C.string == "#98C379"
    assert C.number == "#D19A66"
    assert C.type == "#E5C07B"
    assert C.variable == "#E06C75"
    assert C.operator == "#56B6C2"
    assert C.comment == "#7F848E"
    assert C.line_highlight == "#2C313A"
    assert C.selection == "#677696"


def test_pace_scales_step_length_and_marks():
    slow = estimate_step("One two three. [[a]] Four five six.")
    fast = estimate_step("One two three. [[a]] Four five six.", pace=2.0)
    assert fast.duration == pytest.approx(slow.duration / 2)
    assert fast.marks["a"] == pytest.approx(slow.marks["a"] / 2)


def test_srt_has_offsets_and_skips_steps_without_captions(tmp_path):
    import json

    from blueprint.render import srt_time, write_srt

    assert srt_time(83.5) == "00:01:23,500"
    for name, dur in (("a", 4.0), ("b", 3.0)):
        steps = [{"start": 0.5, "end": 2.0, "subtitle": f"hello {name}"},
                 {"start": 2.0, "end": dur, "subtitle": None}]
        (tmp_path / f"{name}.steps.json").write_text(json.dumps({"duration": dur, "steps": steps}))
    out = write_srt([tmp_path / "a.mp4", tmp_path / "b.mp4"], tmp_path / "v.srt")
    text = out.read_text()
    assert "00:00:00,500 --> 00:00:02,000\nhello a" in text
    assert "00:00:04,500 --> 00:00:06,000\nhello b" in text  # second clip starts after the first
    assert text.count("-->") == 2
