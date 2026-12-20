"""Unit tests for pieces that don't need a renderer: formats, regions, token roles."""

import pytest

from blueprint.layout import FORMATS, get_format, px_to_stroke, regions_for, safe_rect
from blueprint.theme.onedark_pro_darker import classify_code


@pytest.mark.parametrize("name", ["reel", "short", "long"])
def test_short_edge_is_eight_units(name):
    profile = get_format(name)
    assert min(profile.frame_width, profile.frame_height) == pytest.approx(8.0)


def test_4k_keeps_frame_units():
    hd, uhd = get_format("long"), get_format("long", uhd=True)
    assert (uhd.pixel_width, uhd.pixel_height) == (3840, 2160)
    assert uhd.frame_width == pytest.approx(hd.frame_width)


def test_reel_safe_rect_respects_reserved_ui():
    profile = FORMATS["reel"]
    rect = safe_rect(profile)
    h, w = profile.frame_height, profile.frame_width
    assert rect.top == pytest.approx(h / 2 - 0.14 * h)
    assert rect.bottom == pytest.approx(-h / 2 + 0.22 * h)
    assert rect.right == pytest.approx(w / 2 - 0.12 * w)


@pytest.mark.parametrize("name", ["reel", "short", "long"])
def test_regions_inside_safe_rect_and_not_overlapping(name):
    regions = regions_for(get_format(name))
    full = regions["full"]
    for key in ("title", "main", "aux", "footer"):
        r = regions[key]
        assert full.contains(r.left, r.right, r.bottom, r.top), key
    main, aux = regions["main"], regions["aux"]
    if get_format(name).stacked:
        assert main.bottom > aux.top  # main stacked above aux
    else:
        assert main.right < aux.left  # main left of aux


def test_stroke_conversion():
    # stroke_width 4 is 5.4 px at 1080p.
    assert px_to_stroke(5.4) == pytest.approx(4.0)


def test_softmax_tokens_get_one_dark_roles():
    lines = classify_code("import numpy as np\ndef softmax(z):\n    e = np.exp(z - np.max(z))\n")
    roles = {text: role for line in lines for text, role in line if text.strip()}
    assert roles["import"] == "keyword"
    assert roles["def"] == "keyword"
    assert roles["softmax"] == "function"
    assert roles["exp"] == "function"  # called, so function color
    assert roles["="] == "operator"
    assert roles["."] == "text"
    assert len(lines) == 3
