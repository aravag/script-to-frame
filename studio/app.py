"""Explainer Studio web server: three pages plus a small JSON API. Localhost only, one user."""

from __future__ import annotations

import os
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from studio.config import Settings, load_settings
from studio.ingest import IngestError, text_from_google_doc, text_from_upload
from studio.jobs import JobQueue
from studio.storage import FORMATS, QUALITIES, NotFound, Storage

STATIC = Path(__file__).with_name("static")


# ---- request bodies -------------------------------------------------------------

class NewVideo(BaseModel):
    title: str = ""
    ramble: str
    source: str = "typed"          # typed | upload | gdoc
    format: str = "reel"
    pause: bool = False            # True: stop after the script so the YAML can be read first


class ScriptBody(BaseModel):
    yaml: str
    note: str = "edited by hand"


class RenderBody(BaseModel):
    format: str
    quality: str = "draft"


class FormatBody(BaseModel):
    format: str


class DocBody(BaseModel):
    url: str


# ---- app --------------------------------------------------------------------------

def display_path(path: Path) -> str:
    """Show a folder as ~/... when it is under the home folder, like the design does."""
    try:
        return "~/" + path.relative_to(Path.home()).as_posix()
    except ValueError:
        return path.as_posix()


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    storage = Storage(settings.videos_root)
    jobs = JobQueue(storage, settings)
    app = FastAPI(title="Explainer Studio", docs_url=None, redoc_url=None)
    app.state.settings, app.state.storage, app.state.jobs = settings, storage, jobs

    # Unknown videos/files become a clean 404 instead of a stack trace.
    @app.exception_handler(NotFound)
    async def _not_found(_req, exc: NotFound):
        return JSONResponse({"error": f"Not found: {exc}"}, status_code=404)

    @app.exception_handler(IngestError)
    async def _ingest(_req, exc: IngestError):
        return JSONResponse({"error": str(exc)}, status_code=422)

    def video_summary(meta: dict) -> dict:
        # meta.json plus the live job state (so a card can show "Rendering · 62%").
        job = jobs.active_for(meta["slug"])
        thumb = (settings.videos_root / meta["slug"] / "thumb.jpg")
        return {**meta, "job": job.to_dict(since=10**9) if job else None,
                "thumb": f"/files/{meta['slug']}/thumb.jpg?v={int(thumb.stat().st_mtime)}" if thumb.exists() else None}

    # ---- pages ----------------------------------------------------------------------

    @app.get("/", include_in_schema=False)
    def page_home():
        return FileResponse(STATIC / "index.html")

    @app.get("/new", include_in_schema=False)
    def page_new():
        return FileResponse(STATIC / "new.html")

    @app.get("/v/{slug}", include_in_schema=False)
    def page_video(slug: str):
        storage.folder(slug)  # 404 for unknown videos
        return FileResponse(STATIC / "video.html")

    # ---- app info -------------------------------------------------------------------

    @app.get("/api/info")
    def info():
        return {"host": settings.host, "port": settings.port, "videos_root": display_path(settings.videos_root),
                "fake_render": settings.fake_render}

    # ---- videos ---------------------------------------------------------------------

    @app.get("/api/videos")
    def list_videos():
        return [video_summary(m) for m in storage.list_videos()]

    @app.post("/api/videos")
    def create_video(body: NewVideo):
        # Save the ramble as a new folder; unless paused, go straight on to a draft render.
        if not body.ramble.strip():
            raise HTTPException(422, "The ramble is empty. Type, upload or fetch some text first.")
        if body.format not in FORMATS:
            raise HTTPException(422, f"Unknown format {body.format!r}")
        meta = storage.create_video(body.title, body.ramble, body.source, body.format)
        # Stage 3 will generate the script here first; Stage 1 goes straight to the (fake) render.
        if not body.pause:
            jobs.submit_render(meta["slug"], body.format, "draft")
        return video_summary(storage.get_meta(meta["slug"]))

    @app.get("/api/videos/{slug}")
    def get_video(slug: str):
        meta = storage.get_meta(slug)
        latest = jobs.latest_for(slug)
        return {
            **video_summary(meta),
            "folder": display_path(storage.folder(slug)),
            "ramble": storage.read_ramble(slug),
            "script": storage.read_script(slug),
            "versions": storage.list_versions(slug),
            "renders": [asdict(r) for r in storage.list_renders(slug)],
            "last_job": latest.to_dict() if latest else None,
            "log": storage.read_log(slug),
        }

    @app.delete("/api/videos/{slug}")
    def delete_video(slug: str):
        if jobs.active_for(slug):
            raise HTTPException(409, "Cancel the render before deleting this video.")
        storage.delete_video(slug)
        return {"ok": True}

    @app.put("/api/videos/{slug}/script")
    def save_script(slug: str, body: ScriptBody):
        version = storage.save_script(slug, body.yaml, body.note)
        return {"version": version, "versions": storage.list_versions(slug)}

    @app.get("/api/videos/{slug}/versions/{version}")
    def get_version(slug: str, version: int):
        return {"version": version, "yaml": storage.read_version(slug, version)}

    @app.put("/api/videos/{slug}/format")
    def set_format(slug: str, body: FormatBody):
        if body.format not in FORMATS:
            raise HTTPException(422, f"Unknown format {body.format!r}")
        return storage.update_meta(slug, format=body.format)

    @app.post("/api/videos/{slug}/open-folder")
    def open_folder(slug: str):
        # Show the folder in Explorer/Finder. Only meaningful because the app runs on this laptop.
        folder = storage.folder(slug)
        if hasattr(os, "startfile"):
            os.startfile(folder)  # noqa: S606
        else:
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(folder)])
        return {"ok": True}

    # ---- renders + jobs -------------------------------------------------------------

    @app.post("/api/videos/{slug}/render")
    def render(slug: str, body: RenderBody):
        storage.folder(slug)
        if body.format not in FORMATS or body.quality not in QUALITIES:
            raise HTTPException(422, "format must be reel/short/long and quality draft/final")
        return jobs.submit_render(slug, body.format, body.quality).to_dict()

    @app.get("/api/jobs/{job_id}")
    def get_job(job_id: str, since: int = 0):
        job = jobs.jobs.get(job_id)
        if not job:
            raise HTTPException(404, "No such job (the server may have restarted).")
        return job.to_dict(since=since)

    @app.post("/api/jobs/{job_id}/cancel")
    def cancel_job(job_id: str):
        job = jobs.cancel(job_id)
        if not job:
            raise HTTPException(404, "No such job.")
        return job.to_dict(since=10**9)

    # ---- ramble sources -------------------------------------------------------------

    @app.post("/api/extract-file")
    async def extract_file(file: Annotated[UploadFile, File()]):
        data = await file.read()
        return {"text": text_from_upload(file.filename or "file", data), "filename": file.filename}

    @app.post("/api/fetch-doc")
    def fetch_doc(body: DocBody):
        return {"text": text_from_google_doc(body.url)}

    # ---- files (player, thumbnails, downloads) ----------------------------------------

    @app.get("/files/{slug}/{relpath:path}")
    def serve_file(slug: str, relpath: str, download: bool = False):
        # Play/serve a file from a video folder; ?download=1 makes the browser save it instead.
        path = storage.file_path(slug, relpath)
        media = "video/mp4" if path.suffix == ".mp4" else None
        if download:
            name = f"{slug}_{path.name}" if path.suffix == ".mp4" else f"{slug}.{path.name.split('.')[-1]}"
            if path.name == "script.yaml":
                name = f"{slug}_script.yaml"
            return FileResponse(path, media_type=media or "application/octet-stream", filename=name)
        if path.suffix == ".yaml":
            return Response(path.read_text(encoding="utf-8"), media_type="text/plain; charset=utf-8")
        return FileResponse(path, media_type=media)

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app
