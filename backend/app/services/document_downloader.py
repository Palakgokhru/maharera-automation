"""Public document downloader with duplicate prevention and safe storage."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import DownloadStatus, Project, ProjectDocument
from app.services.persistence import record_download_history
from app.utils.files import infer_extension, safe_document_path, sanitize_filename, sha256_file

logger = logging.getLogger(__name__)


class DocumentDownloader:
    """Downloads publicly accessible project documents without bypassing access controls."""

    def __init__(self, storage_root: Path | None = None, timeout_seconds: float | None = None):
        settings = get_settings()
        self.storage_root = storage_root or settings.documents_dir
        self.timeout_seconds = timeout_seconds or settings.http_download_timeout_seconds
        self.max_size_bytes = settings.max_document_size_bytes

    def is_valid_public_url(self, url: str) -> bool:
        if not url:
            return False
        stripped = url.strip()
        if stripped in ("#", "") or stripped.lower().startswith(("javascript:", "mailto:", "data:")):
            return False
        parsed = urlparse(stripped)
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)

    async def download_project_document(
        self,
        db: Session,
        project: Project,
        *,
        source_url: str,
        document_name: str,
        document_category: str = "General",
        cookies: dict[str, str] | None = None,
        client: httpx.AsyncClient | None = None,
    ) -> ProjectDocument:
        doc = db.scalar(
            select(ProjectDocument).where(
                ProjectDocument.project_id == project.id,
                ProjectDocument.source_url == source_url,
            )
        )
        if doc is None:
            doc = ProjectDocument(
                project_id=project.id,
                project_registration_number=project.registration_number,
                document_name=document_name,
                document_category=document_category,
                source_url=source_url,
                download_status=DownloadStatus.PENDING,
            )
            db.add(doc)
            db.flush()

        # Duplicate prevention: if already downloaded and file still exists, skip re-download.
        if (
            doc.download_status == DownloadStatus.DOWNLOADED
            and doc.local_path
            and Path(doc.local_path).is_file()
        ):
            logger.info("Skipping already downloaded document: %s", doc.source_url)
            return doc

        if not self.is_valid_public_url(source_url):
            doc.download_status = DownloadStatus.SKIPPED
            doc.error_message = "Invalid or non-downloadable link placeholder"
            record_download_history(
                db, doc, DownloadStatus.SKIPPED, error_message=doc.error_message
            )
            db.commit()
            db.refresh(doc)
            return doc

        owns_client = client is None
        http_client = client or httpx.AsyncClient(
            timeout=self.timeout_seconds,
            follow_redirects=True,
            headers={"User-Agent": "MahaRERA-Automation-Agent/1.0 (public-data-research)"},
        )

        try:
            async with http_client.stream("GET", source_url, cookies=cookies) as response:
                if response.status_code in (401, 403):
                    doc.download_status = DownloadStatus.RESTRICTED
                    doc.error_message = f"HTTP {response.status_code}: document access restricted"
                    record_download_history(
                        db,
                        doc,
                        DownloadStatus.RESTRICTED,
                        http_status_code=response.status_code,
                        error_message=doc.error_message,
                    )
                    db.commit()
                    db.refresh(doc)
                    return doc

                if response.status_code >= 400:
                    doc.download_status = DownloadStatus.FAILED
                    doc.error_message = f"HTTP {response.status_code} while fetching document"
                    record_download_history(
                        db,
                        doc,
                        DownloadStatus.FAILED,
                        http_status_code=response.status_code,
                        error_message=doc.error_message,
                    )
                    db.commit()
                    db.refresh(doc)
                    return doc

                content_type = (response.headers.get("content-type") or "").split(";")[0].strip().lower()
                # If portal returned a login/CAPTCHA HTML page instead of a file, treat as restricted.
                if "text/html" in content_type and not source_url.lower().endswith((".html", ".htm")):
                    snippet_bytes = b""
                    async for chunk in response.aiter_bytes():
                        snippet_bytes += chunk
                        if len(snippet_bytes) >= 4096:
                            break
                    snippet = snippet_bytes.decode("utf-8", errors="ignore").lower()
                    if "captcha" in snippet or "login" in snippet:
                        doc.download_status = DownloadStatus.RESTRICTED
                        doc.error_message = "Document URL returned a verification/login HTML page"
                        record_download_history(
                            db,
                            doc,
                            DownloadStatus.RESTRICTED,
                            http_status_code=response.status_code,
                            error_message=doc.error_message,
                        )
                        db.commit()
                        db.refresh(doc)
                        return doc
                    doc.download_status = DownloadStatus.SKIPPED
                    doc.error_message = "URL returned HTML webpage instead of a downloadable document"
                    record_download_history(
                        db,
                        doc,
                        DownloadStatus.SKIPPED,
                        http_status_code=response.status_code,
                        error_message=doc.error_message,
                    )
                    db.commit()
                    db.refresh(doc)
                    return doc

                ext = infer_extension(str(response.url), content_type)
                base_name = sanitize_filename(document_name, max_length=100)
                if not base_name.lower().endswith(ext):
                    base_name = f"{base_name}{ext}"
                target_path = safe_document_path(
                    self.storage_root, project.registration_number, base_name
                )

                bytes_written = 0
                temp_path = target_path.with_suffix(target_path.suffix + ".part")
                with temp_path.open("wb") as fh:
                    async for chunk in response.aiter_bytes():
                        bytes_written += len(chunk)
                        if bytes_written > self.max_size_bytes:
                            fh.close()
                            temp_path.unlink(missing_ok=True)
                            doc.download_status = DownloadStatus.FAILED
                            doc.error_message = f"File exceeds max size cap ({self.max_size_bytes} bytes)"
                            record_download_history(
                                db,
                                doc,
                                DownloadStatus.FAILED,
                                http_status_code=response.status_code,
                                error_message=doc.error_message,
                            )
                            db.commit()
                            db.refresh(doc)
                            return doc
                        fh.write(chunk)

                if bytes_written == 0:
                    temp_path.unlink(missing_ok=True)
                    doc.download_status = DownloadStatus.FAILED
                    doc.error_message = "Downloaded file was empty (0 bytes)"
                    record_download_history(
                        db,
                        doc,
                        DownloadStatus.FAILED,
                        http_status_code=response.status_code,
                        file_size_bytes=0,
                        error_message=doc.error_message,
                    )
                    db.commit()
                    db.refresh(doc)
                    return doc

                temp_path.replace(target_path)
                file_hash = sha256_file(target_path)

                # Deduplicate identical content within same project if already stored
                existing_same = db.scalar(
                    select(ProjectDocument).where(
                        ProjectDocument.project_id == project.id,
                        ProjectDocument.sha256_hash == file_hash,
                        ProjectDocument.id != doc.id,
                        ProjectDocument.download_status == DownloadStatus.DOWNLOADED,
                    )
                )
                if existing_same and existing_same.local_path and Path(existing_same.local_path).is_file():
                    target_path.unlink(missing_ok=True)
                    doc.local_path = existing_same.local_path
                else:
                    doc.local_path = str(target_path)

                doc.content_type = content_type or None
                doc.file_size_bytes = bytes_written
                doc.sha256_hash = file_hash
                doc.download_status = DownloadStatus.DOWNLOADED
                doc.error_message = None
                doc.downloaded_at = datetime.now(timezone.utc)
                record_download_history(
                    db,
                    doc,
                    DownloadStatus.DOWNLOADED,
                    http_status_code=response.status_code,
                    file_size_bytes=bytes_written,
                )
                db.commit()
                db.refresh(doc)
                return doc
        except httpx.HTTPError as exc:
            logger.warning("Document download HTTP error for %s: %s", source_url, exc)
            doc.download_status = DownloadStatus.FAILED
            doc.error_message = str(exc)
            record_download_history(db, doc, DownloadStatus.FAILED, error_message=doc.error_message)
            db.commit()
            db.refresh(doc)
            return doc
        except Exception as exc:
            logger.exception("Unexpected document download failure for %s", source_url)
            doc.download_status = DownloadStatus.FAILED
            doc.error_message = str(exc)
            record_download_history(db, doc, DownloadStatus.FAILED, error_message=doc.error_message)
            db.commit()
            db.refresh(doc)
            return doc
        finally:
            if owns_client:
                await http_client.aclose()
