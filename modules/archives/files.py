"""Uploaded file checks: size, type detected from the content (not the extension), SHA-256."""
from __future__ import annotations

import hashlib
from collections.abc import Callable
from dataclasses import dataclass

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile
from django.utils.translation import gettext as _

# (magic bytes, mime type). ZIP covers DOCX, XLSX, ODT, ODS (Office Open XML / OpenDocument).
SIGNATURES: list[tuple[bytes, str]] = [
    (b"%PDF-", "application/pdf"),
    (b"\x89PNG\r\n\x1a\n", "image/png"),
    (b"\xff\xd8\xff", "image/jpeg"),
    (b"II*\x00", "image/tiff"),
    (b"MM\x00*", "image/tiff"),
    (b"PK\x03\x04", "application/zip"),
]
OFFICE_EXTENSIONS = {"docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                     "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                     "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
                     "odt": "application/vnd.oasis.opendocument.text",
                     "ods": "application/vnd.oasis.opendocument.spreadsheet"}
TEXT_EXTENSIONS = {"txt", "csv", "md"}


class ScannerUnavailable(Exception):
    """A file scanner could not answer (service down, timeout)."""


@dataclass(frozen=True)
class Scanner:
    """Extension point `file_scanners`: `scan(upload)` returns the threat name, or None if clean."""
    name: str
    scan: Callable[[UploadedFile], str | None]
    ping: Callable[[], bool]


SCANNERS: list[Scanner] = []


def register_scanner(scanner: Scanner) -> None:
    SCANNERS[:] = [s for s in SCANNERS if s.name != scanner.name] + [scanner]


@dataclass(frozen=True)
class CheckedFile:
    upload: UploadedFile
    filename: str
    mime_type: str
    size: int
    sha256: str


def check_upload(upload: UploadedFile | None, *, entity_id: int | None = None) -> CheckedFile:
    """Raise ValidationError({"file": …}) unless the file is an accepted type under the size limit."""
    if upload is None:
        raise ValidationError({"file": [_("Choose a file.")]})
    from .settings import max_upload_mb
    limit = max_upload_mb(entity_id)        # P01, capped by the server
    max_bytes = limit * 1024 * 1024
    size = upload.size or 0
    if size == 0:
        raise ValidationError({"file": [_("The file is empty.")]})
    if size > max_bytes:
        raise ValidationError({"file": [_("The file exceeds %(mb)s MB.") % {"mb": limit}]})
    name = (upload.name or "document").replace("\\", "/").rsplit("/", 1)[-1][:255]
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""

    head = upload.read(16)
    upload.seek(0)
    mime = next((m for sig, m in SIGNATURES if head.startswith(sig)), None)
    if mime == "application/zip":
        mime = OFFICE_EXTENSIONS.get(ext)  # a ZIP is only accepted as an office document
    elif mime is None and ext in TEXT_EXTENSIONS and _is_utf8_text(upload):
        mime = "text/plain"
    if mime is None:
        raise ValidationError({"file": [_("This file type is not accepted (PDF, images, office documents, text).")]})

    for scanner in SCANNERS:  # antivirus add-ons (e.g. archives_antivirus_clamav)
        try:
            threat = scanner.scan(upload)
        except ScannerUnavailable as e:
            if getattr(settings, "OMNI_SCAN_FAIL_OPEN", False):
                continue
            raise ValidationError(
                {"file": [_("The antivirus cannot check the file right now; try again later.")]}
            ) from e
        finally:
            upload.seek(0)
        if threat:
            raise ValidationError({"file": [_("A virus was detected in this file (%(name)s).") % {"name": threat}]})

    digest = hashlib.sha256()
    for chunk in upload.chunks():
        digest.update(chunk)
    upload.seek(0)
    return CheckedFile(upload=upload, filename=name, mime_type=mime, size=size, sha256=digest.hexdigest())


def _is_utf8_text(upload: UploadedFile) -> bool:
    sample = upload.read(4096)
    upload.seek(0)
    if b"\x00" in sample:
        return False
    try:
        sample.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return True
