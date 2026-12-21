"""Load studio/config.toml into one small settings object."""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

CONFIG_FILE = Path(__file__).with_name("config.toml")


@dataclass(frozen=True)
class Settings:
    host: str
    port: int
    videos_root: Path
    blueprint_repo: Path
    fake_render: bool
    sample_mp4: Path
    open_browser: bool


def _resolve(raw: str, base: Path) -> Path:
    """Expand ~ and make a relative path relative to `base`."""
    path = Path(raw).expanduser()
    return path if path.is_absolute() else (base / path).resolve()


def load_settings(config_file: Path | None = None) -> Settings:
    # STUDIO_CONFIG can point at another config file (used by tests); otherwise studio/config.toml.
    config_file = config_file or Path(os.environ.get("STUDIO_CONFIG", CONFIG_FILE))
    # Read the TOML file; every key has a sensible default so a missing key never crashes startup.
    data = tomllib.loads(config_file.read_text(encoding="utf-8"))
    base = config_file.parent
    repo = _resolve(data.get("blueprint_repo", ".."), base)
    return Settings(
        host=data.get("host", "127.0.0.1"),
        port=int(data.get("port", 8765)),
        videos_root=_resolve(data.get("videos_root", "~/ExplainerStudio/videos"), base),
        blueprint_repo=repo,
        fake_render=bool(data.get("fake_render", False)),
        sample_mp4=_resolve(data.get("sample_mp4", "videos/softmax/renders/reel_draft.mp4"), repo),
        open_browser=bool(data.get("open_browser", True)),
    )
