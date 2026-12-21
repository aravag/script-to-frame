"""Ramble sources: uploads (.txt/.md/.docx) and Google Doc link parsing. No network calls."""

import io

import pytest

from studio.ingest import IngestError, doc_id_from_url, text_from_upload


def test_txt_and_md_upload():
    assert text_from_upload("r.txt", b"hello\r\nworld\n") == "hello\nworld"
    assert text_from_upload("r.md", "\ufeff# idea".encode()) == "# idea"


def test_cp1252_fallback():
    assert text_from_upload("r.txt", "caf\xe9".encode("cp1252")) == "café"


def test_docx_upload():
    from docx import Document

    doc = Document()
    doc.add_paragraph("First thought.")
    doc.add_paragraph("Second thought.")
    buf = io.BytesIO()
    doc.save(buf)
    assert text_from_upload("ramble.docx", buf.getvalue()) == "First thought.\nSecond thought."


def test_bad_uploads_give_clear_errors():
    with pytest.raises(IngestError, match="isn't a .txt"):
        text_from_upload("song.mp3", b"x")
    with pytest.raises(IngestError, match="Word document"):
        text_from_upload("fake.docx", b"not a zip")


def test_doc_id_from_url():
    doc_id = "1AbCdEfGhIjKlMnOpQrStUvWxYz0123456789"
    assert doc_id_from_url(f"https://docs.google.com/document/d/{doc_id}/edit?usp=sharing") == doc_id
    assert doc_id_from_url(f"https://docs.google.com/document/u/0/d/{doc_id}/") == doc_id
    with pytest.raises(IngestError, match="doesn't look like"):
        doc_id_from_url("https://example.com/doc")
