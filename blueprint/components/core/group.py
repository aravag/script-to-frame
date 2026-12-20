"""Group: several components arranged together (a row or column) and placed as one."""

from __future__ import annotations

from manim import DOWN, RIGHT, Mobject, VGroup


class Group(VGroup):
    """Arrange child components in a column (`down`) or row (`right`) and place them as one unit.

    Children are built first (each is a normal component), then arranged. Use it for layouts like
    "equation, note, fraction, note" or "level above a row of buttons". Children keep their ids, so
    later steps can target them individually.

    YAML:
        show:
          component: Group
          id: game
          arrange: down            # down | right   (default down)
          buff: 0.6                # gap between children, in units
          region: body
          children:
            - { component: Level, id: level }
            - { component: ButtonRow, id: btns, labels: [LEFT, RIGHT, JUMP, RUN] }
    """

    def __init__(self, children: list[Mobject], arrange: str = "down", buff: float = 0.5) -> None:
        super().__init__(*children)
        if arrange not in ("down", "right"):
            raise ValueError(f"Group arrange must be 'down' or 'right', got {arrange!r}")
        self.arrange(DOWN if arrange == "down" else RIGHT, buff=buff)
        self.children = list(children)
