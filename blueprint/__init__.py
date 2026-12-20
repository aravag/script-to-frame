"""Blueprint: code-driven 3B1B-style explainer videos on Manim CE."""

from __future__ import annotations

from typing import Any

__all__ = ["BlueprintScene", "components"]


def __getattr__(name: str) -> Any:
    """Import Manim-backed parts lazily, so layout/theme stay importable without a renderer."""
    if name == "BlueprintScene":
        from blueprint.scene import BlueprintScene

        return BlueprintScene
    if name == "components":
        import blueprint.components as components

        return components
    raise AttributeError(f"module 'blueprint' has no attribute {name!r}")
