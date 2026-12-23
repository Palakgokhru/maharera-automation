"""Filename sanitization and safe storage path utilities."""

from __future__ import annotations

import hashlib
import mimetypes
import re
from pathlib import Path
from urllib.parse import urlparse


def sanitize_filename(name: str, max_length: int = 120) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", name.strip())
    cleaned = cleaned.strip("._-") or "document"
    if len(cleaned) > max_length:
        stem, dot, ext = cleaned.rpartition(".")
        if dot and len(ext) <= 10:
            cleaned = f"{stem[: max_length - len(ext) - 1]}.{ext}"
        else:
            cleaned = cleaned[:max_length]
    return cleaned


def infer_extension(url: str, content_type: str | None) -> str:
    path_ext = Path(urlparse(url).path).suffix.lower()
    if path_ext and re.match(r"^\.[a-z0-9]{1,8}$", path_ext):
        return path_ext
    if content_type:
        mime = content_type.split(";")[0].strip().lower()
        guessed = mimetypes.guess_extension(mime)
        if guessed:
            return guessed
    return ".bin"


def safe_document_path(base_dir: Path, registration_number: str, filename: str) -> Path:
    safe_reg = sanitize_filename(registration_number.upper(), max_length=60)
    safe_file = sanitize_filename(filename, max_length=120)
    target_dir = (base_dir / safe_reg).resolve()
    base_resolved = base_dir.resolve()
    if base_resolved not in target_dir.parents and target_dir != base_resolved:
        raise ValueError("Resolved document directory escapes storage root")
    target_dir.mkdir(parents=True, exist_ok=True)
    target = (target_dir / safe_file).resolve()
    if target_dir not in target.parents:
        raise ValueError("Resolved document path escapes project folder")
    return target


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()
