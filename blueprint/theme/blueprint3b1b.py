"""Default theme: 3B1B's dark canvas and soft accents on a faint blueprint grid."""

from blueprint.theme.base import Fonts, Palette, Theme
from blueprint.theme.onedark_pro_darker import ONE_DARK_PRO_DARKER

BLUEPRINT_3B1B = Theme(
    name="blueprint3b1b",
    palette=Palette(
        background="#0D1421",
        grid_minor="#1A2A40",
        grid_minor_opacity=0.40,
        grid_major="#24405F",
        grid_major_opacity=0.60,
        text="#E6EDF3",
        text_muted="#8A9BB0",
        line="#C9D6E3",
        blue="#58C4DD",
        yellow="#FFD866",
        green="#83C167",
        red="#FC6255",
        orange="#F0AC5F",
        purple="#B48EF0",
    ),
    fonts=Fonts(sans="IBM Plex Sans", mono="IBM Plex Mono", code="JetBrains Mono"),
    code=ONE_DARK_PRO_DARKER,
)
