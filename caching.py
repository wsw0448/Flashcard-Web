import hashlib
import json

from fastapi import Request
from pathlib import Path

STATIC_DIR = Path(__file__).parent / "static"

def make_etag(data) -> str:
    """A short fingerprint of `data`. The same data always gives the same ETag."""
    text = json.dumps(data, sort_keys=True, default=str)
    digest = hashlib.sha256(text.encode()).hexdigest()
    return f'"{digest[:16]}"'


def etag_matches(request: Request, etag: str) -> bool:
    """True when the browser says it already has this exact version."""
    sent = request.headers.get("if-none-match", "")
    return etag in [tag.strip() for tag in sent.split(",")]


def static_version(name: str) -> str:
    """A short fingerprint of a file in static/. It changes whenever the file does."""
    data = (STATIC_DIR / name).read_bytes()
    return hashlib.sha256(data).hexdigest()[:12]


def static_url(name: str) -> str:
    """The URL for a file in static/, with its version on the end."""
    return f"/static/{name}?v={static_version(name)}"


def bytes_etag(data: bytes) -> str:
    """A short fingerprint of raw bytes, such as an uploaded picture."""
    return f'"{hashlib.sha256(data).hexdigest()[:16]}"'
