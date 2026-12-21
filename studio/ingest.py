"""Turn the three ramble sources (typed text, an uploaded file, a Google Doc link) into plain text."""

from __future__ import annotations

import io
import re
import urllib.error
import urllib.request

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
UPLOAD_TYPES = (".txt", ".md", ".docx")
DOC_ID_RE = re.compile(r"docs\.google\.com/document/(?:u/\d+/)?d/([A-Za-z0-9_-]{20,})")

DOC_HELP = ("Make sure the doc is shared as \"Anyone with the link can view\". "
            "Or download it as .txt (File > Download > Plain text) and use the upload tab.")


class IngestError(Exception):
    """A message that is safe and useful to show in the UI."""


def text_from_upload(filename: str, data: bytes) -> str:
    # Check the extension and size first so a wrong file gets a clear message, not a crash.
    name = filename.lower()
    if not name.endswith(UPLOAD_TYPES):
        raise IngestError(f"{filename} isn't a .txt, .md or .docx file.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise IngestError(f"{filename} is over 5 MB; that's a lot of ramble. Try a smaller file.")
    if name.endswith(".docx"):
        return _text_from_docx(data, filename)
    # Text files: UTF-8 (with or without BOM), falling back to Windows-1252 for old editors.
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return _clean(data.decode(encoding))
        except UnicodeDecodeError:
            continue
    raise IngestError(f"Couldn't read {filename} as text.")


def _text_from_docx(data: bytes, filename: str) -> str:
    # python-docx reads the paragraphs; one paragraph per line.
    from docx import Document

    try:
        doc = Document(io.BytesIO(data))
    except Exception as exc:  # noqa: BLE001  # any parse failure means "not a usable docx"
        raise IngestError(f"Couldn't open {filename} as a Word document.") from exc
    return _clean("\n".join(p.text for p in doc.paragraphs))


def doc_id_from_url(url: str) -> str:
    match = DOC_ID_RE.search(url.strip())
    if not match:
        raise IngestError("That doesn't look like a Google Doc link (https://docs.google.com/document/d/...).")
    return match.group(1)


def text_from_google_doc(url: str, timeout: float = 15.0) -> str:
    # Fetch the doc's plain-text export. Works only for docs shared "anyone with the link".
    doc_id = doc_id_from_url(url)
    export = f"https://docs.google.com/document/d/{doc_id}/export?format=txt"
    request = urllib.request.Request(export, headers={"User-Agent": "ExplainerStudio/0.1"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            content_type = response.headers.get("Content-Type", "")
            body = response.read(MAX_UPLOAD_BYTES + 1)
    except urllib.error.HTTPError as exc:
        raise IngestError(f"Google returned {exc.code} for that doc. {DOC_HELP}") from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise IngestError(f"Couldn't reach Google Docs ({exc}). {DOC_HELP}") from exc
    # A private doc redirects to a sign-in page, which comes back as HTML instead of text.
    if "text/plain" not in content_type:
        raise IngestError(f"That doc isn't public, so Google sent a sign-in page. {DOC_HELP}")
    text = _clean(body.decode("utf-8-sig", errors="replace"))
    if not text:
        raise IngestError("The doc is empty.")
    return text


def _clean(text: str) -> str:
    # Normalise line endings and trim; keep the words exactly as written.
    return text.replace("\r\n", "\n").replace("\r", "\n").strip()
