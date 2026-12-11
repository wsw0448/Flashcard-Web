from sqlmodel import Session, select
from models import CardImage
from typing import Optional

MAX_IMAGE_BYTES = 2 * 1024 * 1024  # 2 MB
MAX_ALT_LENGTH = 200

# How each kind of image we accept starts, and the type to send it back as
SIGNATURES = {
    b"\x89PNG\r\n\x1a\n": "image/png",
    b"\xff\xd8\xff": "image/jpeg",
    b"GIF87a": "image/gif",
    b"GIF89a": "image/gif",
}


def image_type(data: bytes) -> Optional[str]:
    """The real type of an uploaded file, read from its first bytes. None if we don't accept it."""
    for signature, content_type in SIGNATURES.items():
        if data.startswith(signature):
            return content_type

    # WebP starts with RIFF, then the file's size, then WEBP
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"

    return None


def image_alts(card_ids: list[int], session: Session) -> dict[int, str]:
    """{card id: alt text} for the cards that have a picture. Never loads the pictures themselves."""
    rows = session.exec(
        select(CardImage.card_id, CardImage.alt).where(CardImage.card_id.in_(card_ids))
    ).all()
    return dict(rows)
