"""Storage: folder layout, slugs, versions, render names, and path safety."""

import pytest

from studio.storage import NotFound, Storage, slugify


@pytest.fixture
def store(tmp_path):
    return Storage(tmp_path / "videos")


def test_slugify():
    assert slugify("Softmax, visually explained") == "softmax-visually-explained"
    assert slugify("   ") == "untitled-idea"
    assert slugify("PID control: from scratch!") == "pid-control-from-scratch"


def test_create_makes_folder_and_meta(store):
    meta = store.create_video("Softmax, visually explained", "ramble text", "typed", "long")
    folder = store.root / "softmax-visually-explained"
    assert (folder / "ramble.txt").read_text(encoding="utf-8") == "ramble text"
    assert (folder / "versions").is_dir() and (folder / "renders").is_dir()
    assert meta["status"] == "draft" and meta["format"] == "long" and meta["script_version"] == 0
    assert store.read_ramble(meta["slug"]) == "ramble text"


def test_duplicate_titles_get_numbered(store):
    a = store.create_video("Softmax", "x", "typed")
    b = store.create_video("Softmax", "y", "typed")
    assert (a["slug"], b["slug"]) == ("softmax", "softmax-2")


def test_empty_title_becomes_untitled(store):
    assert store.create_video("", "x", "typed")["title"] == "Untitled idea"


def test_save_script_versions(store):
    slug = store.create_video("V", "x", "typed")["slug"]
    assert store.save_script(slug, "title: a\n") == 1
    assert store.save_script(slug, "title: b\n", note="request: slower") == 2
    # Saving identical text doesn't add a version.
    assert store.save_script(slug, "title: b\n") == 2
    assert store.read_script(slug) == "title: b\n"
    assert store.read_version(slug, 1) == "title: a\n"
    versions = store.list_versions(slug)
    assert [v["version"] for v in versions] == [1, 2]
    assert versions[1]["note"] == "request: slower"
    assert store.get_meta(slug)["status"] == "script_ready"


def test_render_paths_and_listing(store):
    slug = store.create_video("V", "x", "typed")["slug"]
    path = store.render_path(slug, "reel", "draft", 3)
    assert path.name == "reel_draft_v3.mp4"
    path.write_bytes(b"fake")
    # Blueprint's own output in renders/ is not listed as one of ours.
    (path.parent / "reel_draft.mp4").write_bytes(b"blueprint scratch")
    renders = store.list_renders(slug)
    assert [(r.format, r.quality, r.version) for r in renders] == [("reel", "draft", 3)]
    with pytest.raises(ValueError):
        store.render_path(slug, "square", "draft", 1)


def test_paths_cannot_escape(store):
    slug = store.create_video("V", "x", "typed")["slug"]
    with pytest.raises(NotFound):
        store.folder("../etc")
    with pytest.raises(NotFound):
        store.file_path(slug, "../../secret.txt")
    with pytest.raises(NotFound):
        store.get_meta("does-not-exist")
    assert store.file_path(slug, "ramble.txt").name == "ramble.txt"


def test_list_skips_broken_folders(store):
    store.create_video("Good", "x", "typed")
    broken = store.root / "broken"
    broken.mkdir()
    (broken / "meta.json").write_text("{not json", encoding="utf-8")
    assert [m["slug"] for m in store.list_videos()] == ["good"]
