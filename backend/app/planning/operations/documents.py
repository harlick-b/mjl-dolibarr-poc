"""Shared validation for bounded Activity and financial-request attachments."""

from io import BytesIO

from fastapi import Request
from PIL import Image, UnidentifiedImageError
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.controllers.authentication import AuthError

MAX_BYTES = 20 * 1024 * 1024


def filename(value: str) -> str:
    name = value.strip()
    if (
        not name
        or len(name) > 200
        or "/" in name
        or "\\" in name
        or name in {".", ".."}
        or any(ord(character) < 32 or ord(character) == 127 for character in name)
    ):
        raise AuthError(422, "document_invalid")
    return name


def validate(content: bytes, name: str, media_type: str) -> None:
    expected = {
        ".pdf": "application/pdf",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
    }
    suffix = "." + name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if not content or len(content) > MAX_BYTES or expected.get(suffix) != media_type:
        raise AuthError(422, "document_invalid")
    if b"EICAR-STANDARD-ANTIVIRUS-TEST-FILE" in content:
        raise AuthError(422, "document_rejected")
    try:
        if media_type == "application/pdf":
            if not content.startswith(b"%PDF-") or any(
                marker in content
                for marker in (
                    b"/JavaScript",
                    b"/JS",
                    b"/EmbeddedFile",
                    b"/Launch",
                    b"/OpenAction",
                )
            ):
                raise ValueError
            reader = PdfReader(BytesIO(content), strict=True)
            if reader.is_encrypted or not reader.pages:
                raise ValueError
        else:
            with Image.open(BytesIO(content)) as image:
                required = "PNG" if media_type == "image/png" else "JPEG"
                if image.format != required or image.width * image.height > 40_000_000:
                    raise ValueError
                image.verify()
    except (
        Image.DecompressionBombError,
        PdfReadError,
        ValueError,
        OSError,
        UnidentifiedImageError,
    ):
        raise AuthError(422, "document_invalid") from None


async def bounded_content(request: Request) -> bytes:
    declared = request.headers.get("content-length")
    try:
        if declared is not None:
            size = int(declared)
            if size < 0 or size > MAX_BYTES:
                raise AuthError(422, "document_invalid")
    except ValueError:
        raise AuthError(422, "document_invalid") from None
    content = bytearray()
    async for chunk in request.stream():
        if len(content) + len(chunk) > MAX_BYTES:
            raise AuthError(422, "document_invalid")
        content.extend(chunk)
    return bytes(content)
