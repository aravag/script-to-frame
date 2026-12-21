"""All file access for Explainer Studio lives here, so it can be swapped for a server store later.

Layout of one video:

    <videos_root>/<slug>/
        ramble.txt
        script.yaml                      the current script
        versions/script_v1.yaml, ...     every script change, never overwritten
        renders/<format>_<draft|final>_v<N>.mp4   N = script version it was rendered from
        render.log                       log of the most recent render
        thumb.jpg                        frame grabbed from the latest render
        meta.json                        title, status, dates, format, last error
"""

from __future__ import annotations

import json
import re
import shutil
import threading
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

FORMATS = ("reel", "short", "long")
QUALITIES = ("draft", "final")

# Status values shown on the cards and the video page.
STATUSES = ("draft", "script_ready", "generating", "queued", "rendering", "rendered", "error")

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,79}$")
RENDER_RE = re.compile(r"^(reel|short|long)_(draft|final)_v(\d+)\.mp4$")
VERSION_RE = re.compile(r"^script_v(\d+)\.yaml$")


class NotFound(Exception):
    """The video (or file) asked for does not exist."""


@dataclass
class RenderFile:
    name: str
    format: str
    quality: str
    version: int
    size: int
    modified: str


def now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def slugify(title: str) -> str:
    """'Softmax, visually explained' -> 'softmax-visually-explained'."""
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug[:60].strip("-") or "untitled-idea"


def _write_atomic(path: Path, text: str) -> None:
    # Write to a temp file first, then swap it in, so a crash never leaves half a file.
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


class Storage:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)
        # meta.json is written from request handlers and the render worker; one lock keeps them in order.
        self._lock = threading.RLock()

    # ---- paths ------------------------------------------------------------------

    def folder(self, slug: str) -> Path:
        """The video's folder; refuses anything that isn't a plain slug (no ../ tricks)."""
        if not SLUG_RE.match(slug):
            raise NotFound(slug)
        path = self.root / slug
        if not (path / "meta.json").exists():
            raise NotFound(slug)
        return path

    def file_path(self, slug: str, relpath: str) -> Path:
        """A file inside a video folder, checked so it can't point outside it."""
        base = self.folder(slug).resolve()
        path = (base / relpath).resolve()
        if base not in path.parents or not path.is_file():
            raise NotFound(relpath)
        return path

    # ---- videos -----------------------------------------------------------------

    def _unique_slug(self, title: str) -> str:
        # Add -2, -3, ... when a folder with that name already exists.
        base = slugify(title)
        slug, n = base, 2
        while (self.root / slug).exists():
            slug, n = f"{base}-{n}", n + 1
        return slug

    def create_video(self, title: str, ramble: str, source: str, fmt: str = "reel") -> dict:
        # Make the folder, save the ramble, and start meta.json in the "draft" state.
        with self._lock:
            title = title.strip() or "Untitled idea"
            slug = self._unique_slug(title)
            folder = self.root / slug
            (folder / "versions").mkdir(parents=True)
            (folder / "renders").mkdir()
            _write_atomic(folder / "ramble.txt", ramble)
            stamp = now_iso()
            meta = {
                "slug": slug, "title": title, "status": "draft", "created": stamp, "updated": stamp,
                "format": fmt if fmt in FORMATS else "reel", "source": source, "last_error": None,
                "script_version": 0, "duration": None, "latest_render": None,
            }
            _write_atomic(folder / "meta.json", json.dumps(meta, indent=2))
            return meta

    def get_meta(self, slug: str) -> dict:
        return json.loads((self.folder(slug) / "meta.json").read_text(encoding="utf-8"))

    def update_meta(self, slug: str, **fields) -> dict:
        # Read, change, write back under the lock so two writers can't lose each other's fields.
        with self._lock:
            meta = self.get_meta(slug)
            meta.update(fields)
            meta["updated"] = now_iso()
            _write_atomic(self.folder(slug) / "meta.json", json.dumps(meta, indent=2))
            return meta

    def list_videos(self) -> list[dict]:
        # Every folder with a readable meta.json, newest change first. Broken folders are skipped.
        videos = []
        for meta_file in self.root.glob("*/meta.json"):
            try:
                videos.append(json.loads(meta_file.read_text(encoding="utf-8")))
            except (OSError, json.JSONDecodeError):
                continue
        return sorted(videos, key=lambda m: m.get("updated", ""), reverse=True)

    def delete_video(self, slug: str) -> None:
        shutil.rmtree(self.folder(slug))

    # ---- ramble -----------------------------------------------------------------

    def read_ramble(self, slug: str) -> str:
        path = self.folder(slug) / "ramble.txt"
        return path.read_text(encoding="utf-8") if path.exists() else ""

    # ---- script + versions ------------------------------------------------------

    def read_script(self, slug: str) -> str:
        path = self.folder(slug) / "script.yaml"
        return path.read_text(encoding="utf-8") if path.exists() else ""

    def list_versions(self, slug: str) -> list[dict]:
        # Oldest first: [{version: 1, name, modified, note}, ...]
        folder = self.folder(slug) / "versions"
        notes = self._version_notes(slug)
        out = []
        for path in folder.glob("script_v*.yaml"):
            match = VERSION_RE.match(path.name)
            if match:
                n = int(match.group(1))
                out.append({"version": n, "name": path.name, "note": notes.get(str(n), ""),
                            "modified": datetime.fromtimestamp(path.stat().st_mtime, UTC)
                            .isoformat(timespec="seconds")})
        return sorted(out, key=lambda v: v["version"])

    def read_version(self, slug: str, version: int) -> str:
        path = self.folder(slug) / "versions" / f"script_v{int(version)}.yaml"
        if not path.exists():
            raise NotFound(f"script_v{version}.yaml")
        return path.read_text(encoding="utf-8")

    def _version_notes(self, slug: str) -> dict:
        path = self.folder(slug) / "versions" / "notes.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

    def save_script(self, slug: str, text: str, note: str = "") -> int:
        """Make `text` the current script and keep a numbered copy. Returns the new version number."""
        with self._lock:
            folder = self.folder(slug)
            # Saving the exact same text again doesn't create a new version.
            if text == self.read_script(slug) and self.list_versions(slug):
                return self.get_meta(slug)["script_version"]
            versions = self.list_versions(slug)
            n = (versions[-1]["version"] if versions else 0) + 1
            _write_atomic(folder / "versions" / f"script_v{n}.yaml", text)
            _write_atomic(folder / "script.yaml", text)
            # A short note per version ("edited by hand", "request: slower scene 3") for the Versions tab.
            notes = self._version_notes(slug)
            notes[str(n)] = note
            _write_atomic(folder / "versions" / "notes.json", json.dumps(notes, indent=2))
            meta = self.get_meta(slug)
            status = "script_ready" if meta["status"] in ("draft", "error") else meta["status"]
            self.update_meta(slug, script_version=n, status=status)
            return n

    # ---- renders ----------------------------------------------------------------

    def render_path(self, slug: str, fmt: str, quality: str, version: int) -> Path:
        """Where a render of this script version goes, e.g. renders/reel_draft_v3.mp4."""
        if fmt not in FORMATS or quality not in QUALITIES:
            raise ValueError(f"bad format/quality: {fmt}/{quality}")
        return self.folder(slug) / "renders" / f"{fmt}_{quality}_v{int(version)}.mp4"

    def list_renders(self, slug: str) -> list[RenderFile]:
        # Only files that match our naming scheme; Blueprint's own scratch output is ignored. Newest first.
        out = []
        for path in (self.folder(slug) / "renders").glob("*.mp4"):
            match = RENDER_RE.match(path.name)
            if match:
                stat = path.stat()
                out.append(RenderFile(path.name, match.group(1), match.group(2), int(match.group(3)), stat.st_size,
                                      datetime.fromtimestamp(stat.st_mtime, UTC).isoformat(timespec="seconds")))
        return sorted(out, key=lambda r: r.modified, reverse=True)

    # ---- render log ---------------------------------------------------------------

    def write_log(self, slug: str, text: str) -> None:
        _write_atomic(self.folder(slug) / "render.log", text)

    def read_log(self, slug: str) -> str:
        path = self.folder(slug) / "render.log"
        return path.read_text(encoding="utf-8") if path.exists() else ""

    # ---- thumbnail ----------------------------------------------------------------

    def thumb_path(self, slug: str) -> Path:
        return self.folder(slug) / "thumb.jpg"
