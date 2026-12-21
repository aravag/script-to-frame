"""A one-at-a-time background job queue for renders, with a live log and cancel.

Stage 1 runs a fake render (copies a sample MP4 while printing fake progress).
Stage 2 swaps `_run_render` for the real Blueprint subprocess.
"""

from __future__ import annotations

import queue
import shutil
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from studio.config import Settings
from studio.media import probe_and_thumb
from studio.storage import Storage


class Cancelled(Exception):
    pass


@dataclass
class Job:
    id: str
    slug: str
    kind: str                     # "render" now; "generate" arrives in Stage 3
    format: str
    quality: str
    state: str = "queued"         # queued -> running -> done | failed | cancelled
    progress: float = 0.0         # 0..1
    step: str = ""                # short label, e.g. "scene 2/5  Hook"
    log: list[str] = field(default_factory=list)
    queued_at: float = field(default_factory=time.time)
    started_at: float | None = None
    ended_at: float | None = None
    error: str | None = None
    output: str | None = None
    cancel_event: threading.Event = field(default_factory=threading.Event)

    def to_dict(self, since: int = 0) -> dict:
        # `since` lets the browser ask only for log lines it hasn't seen yet.
        end = self.ended_at or time.time()
        return {
            "id": self.id, "slug": self.slug, "kind": self.kind, "format": self.format, "quality": self.quality,
            "state": self.state, "progress": round(self.progress, 3), "step": self.step,
            "elapsed": round(end - self.started_at, 1) if self.started_at else 0.0,
            "error": self.error, "output": self.output,
            "log": self.log[since:], "log_total": len(self.log),
        }


class JobQueue:
    def __init__(self, storage: Storage, settings: Settings) -> None:
        self.storage = storage
        self.settings = settings
        self.jobs: dict[str, Job] = {}
        self._pending: queue.Queue[str] = queue.Queue()
        self._lock = threading.Lock()
        threading.Thread(target=self._worker, name="render-worker", daemon=True).start()

    # ---- public API -------------------------------------------------------------

    def submit_render(self, slug: str, fmt: str, quality: str) -> Job:
        # One active job per video: asking again while one is queued/running returns that job.
        with self._lock:
            active = self.active_for(slug)
            if active:
                return active
            job = Job(id=uuid.uuid4().hex[:12], slug=slug, kind="render", format=fmt, quality=quality)
            self.jobs[job.id] = job
        self.storage.update_meta(slug, status="queued", last_error=None, format=fmt)
        self._pending.put(job.id)
        return job

    def cancel(self, job_id: str) -> Job | None:
        job = self.jobs.get(job_id)
        if job and job.state in ("queued", "running"):
            job.cancel_event.set()
            # A queued job never started, so mark it right away; a running one stops at its next check.
            if job.state == "queued":
                self._finish(job, "cancelled")
        return job

    def active_for(self, slug: str) -> Job | None:
        for job in self.jobs.values():
            if job.slug == slug and job.state in ("queued", "running"):
                return job
        return None

    def latest_for(self, slug: str) -> Job | None:
        mine = [j for j in self.jobs.values() if j.slug == slug]
        return max(mine, key=lambda j: j.queued_at) if mine else None

    # ---- worker -------------------------------------------------------------------

    def _worker(self) -> None:
        # Take jobs one at a time, in the order they were asked for.
        while True:
            job = self.jobs.get(self._pending.get())
            if not job or job.state != "queued":
                continue
            job.state, job.started_at = "running", time.time()
            self.storage.update_meta(job.slug, status="rendering")
            try:
                self._run_render(job)
                self._finish(job, "done")
            except Cancelled:
                self._finish(job, "cancelled")
            except Exception as exc:  # noqa: BLE001  # any failure is shown in the UI, never crashes the worker
                job.error = str(exc) or exc.__class__.__name__
                self._log(job, f"error    {job.error}")
                self._finish(job, "failed")

    def _finish(self, job: Job, state: str) -> None:
        # Record the outcome on the job, in meta.json, and in render.log.
        job.state, job.ended_at = state, time.time()
        if state == "cancelled":
            self._log(job, "cancelled")
        try:
            meta = self.storage.get_meta(job.slug)
            had_render = bool(meta.get("latest_render"))
            if state == "done":
                self.storage.update_meta(job.slug, status="rendered", last_error=None)
            elif state == "failed":
                self.storage.update_meta(job.slug, status="error", last_error=job.error)
            else:
                fallback = "rendered" if had_render else ("script_ready" if meta.get("script_version") else "draft")
                self.storage.update_meta(job.slug, status=fallback)
            self.storage.write_log(job.slug, "\n".join(job.log) + "\n")
        except Exception:  # noqa: BLE001  # the video may have been deleted mid-render
            pass

    def _log(self, job: Job, line: str) -> None:
        job.log.append(line)

    def _check_cancel(self, job: Job) -> None:
        if job.cancel_event.is_set():
            raise Cancelled

    # ---- the render itself (FAKE in Stage 1) --------------------------------------

    def _run_render(self, job: Job) -> None:
        # Pretend to render 5 scenes, then copy the sample MP4 into the versioned render name.
        meta = self.storage.get_meta(job.slug)
        version = meta.get("script_version", 0)
        sample = self.settings.sample_mp4
        if not sample.exists():
            raise RuntimeError(f"sample MP4 for the fake render is missing: {sample}")
        self._log(job, f"fake render  [{job.format}, {job.quality}]  script v{version}")
        scenes = ["Hook", "RawScores", "StepOne", "StepTwo", "Outro"]
        for i, name in enumerate(scenes, start=1):
            for _ in range(5):
                time.sleep(0.12)
                self._check_cancel(job)
            job.progress = i / (len(scenes) + 1)
            job.step = f"scene {i}/{len(scenes)}  {name}"
            self._log(job, f"rendering {name} [{job.format}, {job.quality}]")
        out = self.storage.render_path(job.slug, job.format, job.quality, version)
        shutil.copyfile(sample, out)
        self._after_render(job, out)

    def _after_render(self, job: Job, out: Path) -> None:
        # Grab the thumbnail and length, and point meta.json at the new file.
        duration = probe_and_thumb(out, self.storage.thumb_path(job.slug))
        self.storage.update_meta(job.slug, latest_render=out.name, duration=duration)
        job.progress, job.step, job.output = 1.0, "done", out.name
        self._log(job, f"saved    {out.name}")
