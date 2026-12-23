"""Background automation job runner keeping FastAPI endpoints non-blocking."""

from __future__ import annotations

import asyncio
import logging

from app.automation.agent import MahaRERAAutomationAgent
from app.core.config import get_settings
from app.database.session import SessionLocal
from app.models import AutomationJob, DownloadStatus, JobStatus, SearchCategory, SearchRequest
from app.services.document_downloader import DocumentDownloader
from app.services.persistence import add_job_log, set_job_status, upsert_agent, upsert_project

logger = logging.getLogger(__name__)

# Keep strong references to running background tasks so GC cannot cancel them mid-run.
_background_tasks: set[asyncio.Task] = set()


def schedule_automation_job(job_id: str) -> None:
    task = asyncio.create_task(run_automation_job(job_id))
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)


async def run_automation_job(job_id: str) -> None:
    db = SessionLocal()
    settings = get_settings()
    try:
        job = db.get(AutomationJob, job_id)
        if job is None:
            logger.error("Job %s not found when starting background runner", job_id)
            return

        req = db.get(SearchRequest, job.search_request_id)
        if req is None:
            set_job_status(db, job, JobStatus.FAILED, error_message="Associated SearchRequest not found")
            return

        set_job_status(db, job, JobStatus.PROCESSING)
        add_job_log(
            db,
            job_id,
            "start",
            f"Starting {req.category.value} automation job",
            metadata_json=req.query_params,
        )

        async def on_log(stage: str, message: str, level: str = "INFO", meta: dict | None = None) -> None:
            add_job_log(db, job_id, stage, message, level=level, metadata_json=meta)

        async def on_pause(reason: str, target_url: str, screenshot_path: str | None) -> None:
            set_job_status(
                db,
                job,
                JobStatus.WAITING_FOR_VERIFICATION,
                verification_reason=reason,
                verification_target_url=target_url,
                verification_screenshot_path=screenshot_path,
            )

        async def on_resume() -> None:
            set_job_status(db, job, JobStatus.PROCESSING)

        agent = MahaRERAAutomationAgent()
        result = await agent.execute_search(
            job_id=job_id,
            category=req.category,
            params=req.query_params,
            max_pages=min(req.max_pages, settings.max_result_pages),
            fetch_details=req.fetch_details,
            on_log=on_log,
            on_verification_pause=on_pause,
            on_verification_resume=on_resume,
        )

        download_requested = bool((req.query_params or {}).get("download_documents"))
        downloader = DocumentDownloader() if download_requested else None
        docs_downloaded = 0
        records_saved = 0

        if req.category in (SearchCategory.PROJECT, SearchCategory.PROMOTER):
            for rec in result.records:
                project = upsert_project(db, rec, job_id=job_id)
                if project is None:
                    continue
                records_saved += 1

                if downloader is not None:
                    doc_candidates = list(rec.get("documents") or [])
                    if rec.get("certificate_url"):
                        doc_candidates.append(
                            {
                                "document_name": f"{project.registration_number}_certificate",
                                "document_category": "Certificate",
                                "source_url": rec["certificate_url"],
                            }
                        )
                    if rec.get("extension_certificate_url"):
                        doc_candidates.append(
                            {
                                "document_name": f"{project.registration_number}_extension_certificate",
                                "document_category": "Extension Certificate",
                                "source_url": rec["extension_certificate_url"],
                            }
                        )
                    for doc_meta in doc_candidates:
                        doc = await downloader.download_project_document(
                            db,
                            project,
                            source_url=doc_meta["source_url"],
                            document_name=doc_meta["document_name"],
                            document_category=doc_meta.get("document_category", "General"),
                            cookies=result.cookies,
                        )
                        if doc.download_status == DownloadStatus.DOWNLOADED:
                            docs_downloaded += 1
        elif req.category == SearchCategory.AGENT:
            for rec in result.records:
                agent_row = upsert_agent(db, rec, job_id=job_id)
                if agent_row is not None:
                    records_saved += 1

        job.pages_scraped = result.pages_scraped
        job.total_results_reported = result.total_results_reported
        job.records_extracted = records_saved
        job.documents_downloaded = docs_downloaded
        set_job_status(db, job, JobStatus.COMPLETED)
        add_job_log(
            db,
            job_id,
            "completed",
            f"Completed: {records_saved} records saved, {result.pages_scraped} page(s) scraped, {docs_downloaded} document(s) downloaded",
            metadata_json={
                "total_results_reported": result.total_results_reported,
                "verification_skipped": result.verification_skipped,
            },
        )
    except Exception as exc:
        logger.exception("Automation job %s failed", job_id)
        try:
            job = db.get(AutomationJob, job_id)
            if job is not None:
                set_job_status(db, job, JobStatus.FAILED, error_message=str(exc))
                add_job_log(db, job_id, "error", str(exc), level="ERROR")
        except Exception:
            logger.exception("Failed to record job failure state for %s", job_id)
    finally:
        db.close()
