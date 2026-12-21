"""API end to end with the Stage 1 fake render, against a temporary videos folder."""

import time
from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from studio.app import create_app
from studio.config import load_settings

REPO = Path(__file__).resolve().parents[2]
SAMPLE = REPO / "videos" / "softmax" / "renders" / "reel_draft.mp4"


@pytest.fixture
def client(tmp_path):
    settings = replace(load_settings(), videos_root=tmp_path / "videos", fake_render=True, open_browser=False)
    return TestClient(create_app(settings))


def wait_for(client, job_id, timeout=20.0):
    end = time.time() + timeout
    while time.time() < end:
        job = client.get(f"/api/jobs/{job_id}").json()
        if job["state"] not in ("queued", "running"):
            return job
        time.sleep(0.1)
    raise AssertionError("job did not finish")


def test_pages_served(client):
    assert client.get("/").status_code == 200
    assert client.get("/new").status_code == 200
    assert client.get("/v/nope").status_code == 404


def test_create_with_pause_does_not_render(client):
    meta = client.post("/api/videos", json={"title": "Softmax", "ramble": "words", "pause": True}).json()
    assert meta["status"] == "draft" and meta["job"] is None
    assert [v["slug"] for v in client.get("/api/videos").json()] == ["softmax"]


def test_empty_ramble_rejected(client):
    res = client.post("/api/videos", json={"title": "x", "ramble": "   "})
    assert res.status_code == 422


def test_script_save_and_version_fetch(client):
    slug = client.post("/api/videos", json={"ramble": "w", "pause": True}).json()["slug"]
    assert client.put(f"/api/videos/{slug}/script", json={"yaml": "title: A\n"}).json()["version"] == 1
    assert client.get(f"/api/videos/{slug}/versions/1").json()["yaml"] == "title: A\n"
    assert client.get(f"/files/{slug}/script.yaml?download=1").headers["content-disposition"].startswith("attachment")


@pytest.mark.skipif(not SAMPLE.exists(), reason="sample MP4 not rendered")
def test_fake_render_flow(client):
    meta = client.post("/api/videos", json={"title": "Demo", "ramble": "words", "format": "reel"}).json()
    assert meta["job"]["state"] in ("queued", "running")
    job = wait_for(client, meta["job"]["id"])
    assert job["state"] == "done" and job["output"] == "reel_draft_v0.mp4"
    video = client.get("/api/videos/demo").json()
    assert video["status"] == "rendered" and video["thumb"] and video["duration"] > 0
    assert client.get("/files/demo/renders/reel_draft_v0.mp4").headers["content-type"] == "video/mp4"
    assert "saved" in video["log"]


@pytest.mark.skipif(not SAMPLE.exists(), reason="sample MP4 not rendered")
def test_cancel(client):
    slug = client.post("/api/videos", json={"ramble": "w", "pause": True}).json()["slug"]
    job = client.post(f"/api/videos/{slug}/render", json={"format": "long", "quality": "draft"}).json()
    time.sleep(0.3)
    client.post(f"/api/jobs/{job['id']}/cancel")
    assert wait_for(client, job["id"])["state"] == "cancelled"
    assert client.get(f"/api/videos/{slug}").json()["status"] == "draft"


def test_bad_upload_returns_message(client):
    res = client.post("/api/extract-file", files={"file": ("x.pdf", b"%PDF", "application/pdf")})
    assert res.status_code == 422 and "isn't a .txt" in res.json()["error"]
