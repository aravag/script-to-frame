"""The YAML compiler's static checks: every mistake should be reported with its line and a hint."""

from __future__ import annotations

from pathlib import Path

import pytest

from blueprint.compiler import ScriptErrors, check_script

GOOD = """\
title: T
scenes:
  - id: a
    steps:
      - say: "hello [[x]]"
        do:
          - show: { component: BarChart, id: chart, values: [1, 2], labels: [A, B], region: aux }
            at: x
"""


def write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "script.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def errors_of(tmp_path: Path, text: str) -> list[str]:
    with pytest.raises(ScriptErrors) as info:
        check_script(write(tmp_path, text))
    return [e.format("script.yaml") for e in info.value.errors]


def test_good_script_passes(tmp_path: Path) -> None:
    assert check_script(write(tmp_path, GOOD)).title == "T"


def test_unknown_component_suggests_and_has_line(tmp_path: Path) -> None:
    (msg,) = errors_of(tmp_path, GOOD.replace("BarChart", "BarChar"))
    assert "script.yaml:7:" in msg and "Did you mean `BarChart`" in msg


def test_unknown_region_and_mark(tmp_path: Path) -> None:
    bad = GOOD.replace("region: aux", "region: auxx").replace("at: x", "at: y")
    msgs = " | ".join(errors_of(tmp_path, bad))
    assert "unknown region `auxx`" in msgs and "unknown mark `y`" in msgs


def test_unknown_argument_and_missing_required(tmp_path: Path) -> None:
    msgs = " | ".join(errors_of(tmp_path, GOOD.replace("labels: [A, B]", "lables: [A, B]")))
    assert "no argument `lables`" in msgs and "needs `labels:`" in msgs


def test_reference_to_unknown_id(tmp_path: Path) -> None:
    text = GOOD + "          - hide: chrt\n"
    assert "unknown id `chrt`" in " ".join(errors_of(tmp_path, text))


def test_unknown_top_level_key_hint(tmp_path: Path) -> None:
    assert "Did you mean `scenes`" in " ".join(errors_of(tmp_path, GOOD.replace("scenes:", "scene:")))


def test_yaml_syntax_error_reports_a_line(tmp_path: Path) -> None:
    (msg,) = errors_of(tmp_path, "title: T\nscenes: [\n")
    assert "YAML syntax error" in msg


def test_underscore_keys_hold_anchors(tmp_path: Path) -> None:
    text = "_a: &x {component: Title, text: hi}\n" + GOOD
    assert check_script(write(tmp_path, text)).title == "T"


def test_pace_and_subtitles_are_accepted(tmp_path: Path) -> None:
    text = GOOD.replace("title: T\n", "title: T\npace: 1.5\nsubtitles: true\n")
    script = check_script(write(tmp_path, text))
    assert script.pace == 1.5 and script.subtitles


def test_bad_pace_is_reported_with_its_line(tmp_path: Path) -> None:
    (msg,) = errors_of(tmp_path, GOOD.replace("title: T\n", "title: T\npace: 0\n"))
    assert msg.startswith("script.yaml:") and "pace" in msg
