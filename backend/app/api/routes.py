"""REST API routes for the MahaRERA Automation Bot Agent."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.automation.browser_manager import is_playwright_installed, verification_registry
from app.core.config import get_settings
from app.database.session import check_database_connection, get_db
from app.models import (
    Agent,
    AutomationJob,
    DocumentDownloadHistory,
    DownloadStatus,
    JobStatus,
    Project,
    ProjectDocument,
    Promoter,
    SearchRequest,
)
from app.schemas.api import (
    AgentResponse,
    DashboardOverviewResponse,
    DocumentDownloadHistoryResponse,
    HealthResponse,
    JobDetailResponse,
    JobSummaryResponse,
    PaginatedResponse,
    ProjectDetailResponse,
    ProjectDocumentResponse,
    ProjectSummaryResponse,
    PromoterDetailResponse,
    PromoterSummary,
    SearchJobCreatedResponse,
    SearchRequestCreate,
    VerifyJobRequest,
)
from app.services.job_runner import cancel_running_job, schedule_automation_job
from app.services.persistence import add_job_log, set_job_status

router = APIRouter(prefix="/api")


def _serialize_project_summary(project: Project) -> ProjectSummaryResponse:
    return ProjectSummaryResponse(
        id=project.id,
        registration_number=project.registration_number,
        name=project.name,
        project_type=project.project_type,
        status=project.status,
        state=project.state,
        district=project.district,
        taluka=project.taluka,
        pincode=project.pincode,
        location_text=project.location_text,
        promoter_name=project.promoter.name if project.promoter else None,
        registration_date=project.registration_date,
        proposed_completion_date=project.proposed_completion_date,
        revised_completion_date=project.revised_completion_date,
        last_modified_on_portal=project.last_modified_on_portal,
        detail_url=project.detail_url,
        qr_url=project.qr_url,
        certificate_url=project.certificate_url,
        extension_certificate_url=project.extension_certificate_url,
        details_extracted=project.details_extracted,
        last_extracted_at=project.last_extracted_at,
        updated_at=project.updated_at,
    )


@router.get("/health", response_model=HealthResponse, tags=["System"])
def health_check() -> HealthResponse:
    settings = get_settings()
    db_ok, db_err = check_database_connection()
    return HealthResponse(
        status="ok" if db_ok else "degraded",
        database_connected=db_ok,
        database_error=db_err,
        playwright_available=is_playwright_installed(),
        environment=settings.app_env,
        max_result_pages=settings.max_result_pages,
    )


@router.get("/overview", response_model=DashboardOverviewResponse, tags=["Dashboard"])
def dashboard_overview(db: Session = Depends(get_db)) -> DashboardOverviewResponse:
    total_searches = db.scalar(select(func.count(AutomationJob.id))) or 0
    completed = (
        db.scalar(select(func.count(AutomationJob.id)).where(AutomationJob.status == JobStatus.COMPLETED))
        or 0
    )
    pending = (
        db.scalar(select(func.count(AutomationJob.id)).where(AutomationJob.status == JobStatus.PENDING))
        or 0
    )
    processing = (
        db.scalar(select(func.count(AutomationJob.id)).where(AutomationJob.status == JobStatus.PROCESSING))
        or 0
    )
    failed = (
        db.scalar(select(func.count(AutomationJob.id)).where(AutomationJob.status == JobStatus.FAILED))
        or 0
    )
    cancelled = (
        db.scalar(select(func.count(AutomationJob.id)).where(AutomationJob.status == JobStatus.CANCELLED))
        or 0
    )
    waiting = (
        db.scalar(
            select(func.count(AutomationJob.id)).where(
                AutomationJob.status == JobStatus.WAITING_FOR_VERIFICATION
            )
        )
        or 0
    )
    total_projects = db.scalar(select(func.count(Project.id))) or 0
    total_promoters = db.scalar(select(func.count(Promoter.id))) or 0
    total_agents = db.scalar(select(func.count(Agent.id))) or 0
    total_docs = (
        db.scalar(
            select(func.count(ProjectDocument.id)).where(
                ProjectDocument.download_status == DownloadStatus.DOWNLOADED
            )
        )
        or 0
    )

    recent = db.scalars(
        select(AutomationJob)
        .options(joinedload(AutomationJob.search_request))
        .order_by(desc(AutomationJob.created_at))
        .limit(8)
    ).all()

    return DashboardOverviewResponse(
        total_searches=total_searches,
        completed_searches=completed,
        pending_searches=pending,
        processing_searches=processing,
        failed_searches=failed,
        cancelled_searches=cancelled,
        waiting_verification_searches=waiting,
        total_projects=total_projects,
        total_promoters=total_promoters,
        total_agents=total_agents,
        total_documents_downloaded=total_docs,
        recent_jobs=[JobSummaryResponse.model_validate(j) for j in recent],
    )


@router.post(
    "/search",
    response_model=SearchJobCreatedResponse,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["Automation"],
)
async def create_search_job(
    payload: SearchRequestCreate,
    db: Session = Depends(get_db),
) -> SearchJobCreatedResponse:
    params = payload.model_dump(mode="json")
    search_request = SearchRequest(
        category=payload.category,
        query_params=params,
        project_name=payload.project_name,
        registration_number=payload.registration_number,
        promoter_name=payload.promoter_name,
        agent_name=payload.agent_name or payload.agent_registration_number,
        state=payload.state,
        district=payload.district,
        location=payload.location,
        pincode=payload.pincode,
        project_type=payload.project_type,
        project_status=payload.project_status,
        completion_date=payload.completion_date,
        max_pages=payload.max_pages,
        fetch_details=payload.fetch_details,
        download_documents=payload.download_documents,
    )
    db.add(search_request)
    db.flush()

    job = AutomationJob(search_request_id=search_request.id, status=JobStatus.PENDING)
    db.add(job)
    db.commit()
    db.refresh(job)

    add_job_log(
        db,
        job.id,
        "queued",
        f"Search job queued for {payload.category.value}",
        metadata_json=params,
    )
    schedule_automation_job(job.id)

    return SearchJobCreatedResponse(
        job_id=job.id,
        search_request_id=search_request.id,
        status=job.status,
        category=payload.category,
        message="Search job accepted and queued for Playwright execution.",
    )


@router.get("/jobs", response_model=PaginatedResponse, tags=["Automation"])
def list_jobs(
    status_filter: JobStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse:
    stmt = select(AutomationJob).options(joinedload(AutomationJob.search_request))
    count_stmt = select(func.count(AutomationJob.id))
    if status_filter is not None:
        stmt = stmt.where(AutomationJob.status == status_filter)
        count_stmt = count_stmt.where(AutomationJob.status == status_filter)

    total = db.scalar(count_stmt) or 0
    jobs = db.scalars(
        stmt.order_by(desc(AutomationJob.created_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return PaginatedResponse(
        items=[JobSummaryResponse.model_validate(j) for j in jobs],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/jobs/{job_id}", response_model=JobDetailResponse, tags=["Automation"])
def get_job_detail(job_id: str, db: Session = Depends(get_db)) -> JobDetailResponse:
    job = db.scalar(
        select(AutomationJob)
        .options(
            joinedload(AutomationJob.search_request),
            selectinload(AutomationJob.logs),
        )
        .where(AutomationJob.id == job_id)
    )
    if job is None:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")
    return JobDetailResponse.model_validate(job)


@router.post("/jobs/{job_id}/verify", tags=["Automation"])
def submit_verification(
    job_id: str,
    payload: VerifyJobRequest,
    db: Session = Depends(get_db),
) -> dict:
    job = db.get(AutomationJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")
    if job.status != JobStatus.WAITING_FOR_VERIFICATION:
        raise HTTPException(
            status_code=409,
            detail=f"Job is currently {job.status.value}, not WAITING_FOR_VERIFICATION",
        )
    if payload.action == "submit" and not (payload.captcha_text or "").strip():
        raise HTTPException(status_code=422, detail="captcha_text is required when action is 'submit'")

    resolved = verification_registry.resolve(
        job_id,
        action=payload.action,
        captcha_text=(payload.captcha_text or "").strip() or None,
    )
    if not resolved:
        raise HTTPException(
            status_code=409,
            detail="No active paused browser session found for this job (it may have expired or restarted).",
        )
    add_job_log(
        db,
        job_id,
        "verification",
        f"Received authorized verification action: {payload.action}",
    )
    return {"job_id": job_id, "action": payload.action, "resumed": True}


@router.get("/jobs/{job_id}/verification-screenshot", tags=["Automation"])
def get_verification_screenshot(job_id: str, db: Session = Depends(get_db)) -> FileResponse:
    job = db.get(AutomationJob, job_id)
    if job is None or not job.verification_screenshot_path:
        raise HTTPException(status_code=404, detail="Verification screenshot not available")
    settings = get_settings()
    path = Path(job.verification_screenshot_path).resolve()
    allowed_dir = settings.verification_dir.resolve()
    if allowed_dir not in path.parents or not path.is_file():
        raise HTTPException(status_code=404, detail="Verification screenshot file not found")
    return FileResponse(
        path=str(path),
        media_type="image/png",
        headers={"X-Content-Type-Options": "nosniff"},
    )


@router.post("/jobs/{job_id}/cancel", tags=["Automation"])
def cancel_job(job_id: str, db: Session = Depends(get_db)) -> dict:
    job = db.get(AutomationJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")
    if job.status in (JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED):
        raise HTTPException(
            status_code=409,
            detail=f"Cannot cancel job in terminal state {job.status.value}",
        )
    set_job_status(db, job, JobStatus.CANCELLED, error_message="Cancelled by user")
    add_job_log(db, job_id, "cancelled", "Cancellation requested by user", level="WARNING")
    signal_sent = cancel_running_job(job_id)
    return {"job_id": job_id, "status": JobStatus.CANCELLED.value, "signal_sent": signal_sent}


@router.post(
    "/jobs/{job_id}/retry",
    response_model=SearchJobCreatedResponse,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["Automation"],
)
async def retry_job(job_id: str, db: Session = Depends(get_db)) -> SearchJobCreatedResponse:
    old_job = db.get(AutomationJob, job_id)
    if old_job is None:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")
    req = db.get(SearchRequest, old_job.search_request_id)
    if req is None:
        raise HTTPException(status_code=404, detail="Original search request not found")
    if old_job.status in (JobStatus.PENDING, JobStatus.PROCESSING, JobStatus.WAITING_FOR_VERIFICATION):
        raise HTTPException(
            status_code=409,
            detail=f"Cannot retry job while it is {old_job.status.value}",
        )

    new_job = AutomationJob(
        search_request_id=req.id,
        status=JobStatus.PENDING,
        retry_count=old_job.retry_count + 1,
    )
    db.add(new_job)
    db.commit()
    db.refresh(new_job)
    add_job_log(
        db,
        new_job.id,
        "queued",
        f"Retry #{new_job.retry_count} queued from job {old_job.id}",
        metadata_json=req.query_params,
    )
    schedule_automation_job(new_job.id)
    return SearchJobCreatedResponse(
        job_id=new_job.id,
        search_request_id=req.id,
        status=new_job.status,
        category=req.category,
        message=f"Retry job #{new_job.retry_count} queued.",
    )


@router.get("/projects", response_model=PaginatedResponse, tags=["Projects"])
def list_projects(
    q: str | None = Query(default=None),
    district: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    promoter: str | None = Query(default=None),
    sort_by: str = Query(
        default="updated_at",
        pattern="^(updated_at|name|registration_number|district|registration_date|proposed_completion_date)$",
    ),
    sort_dir: str = Query(default="desc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse:
    stmt = select(Project).options(joinedload(Project.promoter))
    count_stmt = select(func.count(Project.id))

    if q:
        like = f"%{q.strip()}%"
        cond = or_(
            Project.name.ilike(like),
            Project.registration_number.ilike(like),
            Project.location_text.ilike(like),
        )
        stmt = stmt.where(cond)
        count_stmt = count_stmt.where(cond)
    if district:
        stmt = stmt.where(Project.district.ilike(f"%{district.strip()}%"))
        count_stmt = count_stmt.where(Project.district.ilike(f"%{district.strip()}%"))
    if status_filter:
        stmt = stmt.where(Project.status.ilike(f"%{status_filter.strip()}%"))
        count_stmt = count_stmt.where(Project.status.ilike(f"%{status_filter.strip()}%"))
    if promoter:
        like_p = f"%{promoter.strip()}%"
        stmt = stmt.join(Project.promoter).where(Promoter.name.ilike(like_p))
        count_stmt = count_stmt.join(Project.promoter).where(Promoter.name.ilike(like_p))

    sort_col = getattr(Project, sort_by)
    order_fn = asc if sort_dir == "asc" else desc

    total = db.scalar(count_stmt) or 0
    rows = db.scalars(
        stmt.order_by(order_fn(sort_col)).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return PaginatedResponse(
        items=[_serialize_project_summary(p) for p in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/projects/{registration_number}", response_model=ProjectDetailResponse, tags=["Projects"])
def get_project_detail(
    registration_number: str,
    db: Session = Depends(get_db),
) -> ProjectDetailResponse:
    reg_no = registration_number.strip().lstrip("#").upper()
    project = db.scalar(
        select(Project)
        .options(
            joinedload(Project.promoter),
            selectinload(Project.agents),
            selectinload(Project.architects),
            selectinload(Project.engineers),
            selectinload(Project.building_configurations),
            selectinload(Project.approvals),
            selectinload(Project.documents),
        )
        .where(Project.registration_number == reg_no)
    )
    if project is None:
        raise HTTPException(status_code=404, detail=f"Project '{reg_no}' not found")

    promoter_dto = None
    if project.promoter is not None:
        p_count = (
            db.scalar(select(func.count(Project.id)).where(Project.promoter_id == project.promoter.id))
            or 0
        )
        promoter_dto = PromoterSummary.model_validate(project.promoter).model_copy(
            update={"project_count": p_count}
        )

    base = _serialize_project_summary(project).model_dump()
    return ProjectDetailResponse(
        **base,
        address=project.address,
        latitude=project.latitude,
        longitude=project.longitude,
        maps_url=project.maps_url,
        route_url=project.route_url,
        portal_detail_id=project.portal_detail_id,
        original_application_url=project.original_application_url,
        complaints_summary=project.complaints_summary,
        litigation_info=project.litigation_info,
        qpr_summary=project.qpr_summary,
        promoter=promoter_dto,
        agents=project.agents,
        architects=project.architects,
        engineers=project.engineers,
        building_configurations=project.building_configurations,
        approvals=project.approvals,
        documents=project.documents,
        raw_card_data=project.raw_card_data,
        raw_detail_data=project.raw_detail_data,
    )


@router.get("/promoters", response_model=PaginatedResponse, tags=["Promoters"])
def list_promoters(
    q: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse:
    count_sub = (
        select(Project.promoter_id, func.count(Project.id).label("proj_count"))
        .group_by(Project.promoter_id)
        .subquery()
    )
    stmt = select(Promoter, func.coalesce(count_sub.c.proj_count, 0)).outerjoin(
        count_sub, Promoter.id == count_sub.c.promoter_id
    )
    count_stmt = select(func.count(Promoter.id))
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(Promoter.name.ilike(like))
        count_stmt = count_stmt.where(Promoter.name.ilike(like))

    total = db.scalar(count_stmt) or 0
    rows = db.execute(
        stmt.order_by(desc(func.coalesce(count_sub.c.proj_count, 0)), asc(Promoter.name))
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    items = [
        PromoterSummary.model_validate(prom).model_copy(update={"project_count": int(cnt)})
        for prom, cnt in rows
    ]
    return PaginatedResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/promoters/{promoter_id}", response_model=PromoterDetailResponse, tags=["Promoters"])
def get_promoter_detail(promoter_id: str, db: Session = Depends(get_db)) -> PromoterDetailResponse:
    promoter = db.scalar(
        select(Promoter)
        .options(selectinload(Promoter.projects))
        .where(Promoter.id == promoter_id)
    )
    if promoter is None:
        raise HTTPException(status_code=404, detail=f"Promoter '{promoter_id}' not found")
    base = PromoterSummary.model_validate(promoter).model_dump()
    base["project_count"] = len(promoter.projects)
    return PromoterDetailResponse(
        **base,
        projects=[_serialize_project_summary(p) for p in promoter.projects],
    )


@router.get("/agents", response_model=PaginatedResponse, tags=["Agents"])
def list_agents(
    q: str | None = Query(default=None),
    district: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse:
    stmt = select(Agent)
    count_stmt = select(func.count(Agent.id))
    if q:
        like = f"%{q.strip()}%"
        cond = or_(Agent.name.ilike(like), Agent.registration_number.ilike(like))
        stmt = stmt.where(cond)
        count_stmt = count_stmt.where(cond)
    if district:
        stmt = stmt.where(Agent.district.ilike(f"%{district.strip()}%"))
        count_stmt = count_stmt.where(Agent.district.ilike(f"%{district.strip()}%"))

    total = db.scalar(count_stmt) or 0
    agents = db.scalars(
        stmt.order_by(desc(Agent.updated_at)).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return PaginatedResponse(
        items=[AgentResponse.model_validate(a) for a in agents],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/documents", response_model=PaginatedResponse, tags=["Documents"])
def list_documents(
    registration_number: str | None = Query(default=None),
    download_status: DownloadStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse:
    stmt = select(ProjectDocument)
    count_stmt = select(func.count(ProjectDocument.id))
    if registration_number:
        reg = registration_number.strip().lstrip("#").upper()
        stmt = stmt.where(ProjectDocument.project_registration_number == reg)
        count_stmt = count_stmt.where(ProjectDocument.project_registration_number == reg)
    if download_status is not None:
        stmt = stmt.where(ProjectDocument.download_status == download_status)
        count_stmt = count_stmt.where(ProjectDocument.download_status == download_status)

    total = db.scalar(count_stmt) or 0
    docs = db.scalars(
        stmt.order_by(desc(ProjectDocument.created_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return PaginatedResponse(
        items=[ProjectDocumentResponse.model_validate(d) for d in docs],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/documents/{document_id}", tags=["Documents"])
def get_document_metadata(document_id: str, db: Session = Depends(get_db)) -> dict:
    doc = db.scalar(
        select(ProjectDocument)
        .options(selectinload(ProjectDocument.download_history))
        .where(ProjectDocument.id == document_id)
    )
    if doc is None:
        raise HTTPException(status_code=404, detail=f"Document '{document_id}' not found")
    data = ProjectDocumentResponse.model_validate(doc).model_dump()
    data["file_available"] = bool(doc.local_path and Path(doc.local_path).is_file())
    data["file_url"] = f"/api/documents/{doc.id}/file" if data["file_available"] else None
    data["download_history"] = [
        DocumentDownloadHistoryResponse.model_validate(h).model_dump()
        for h in doc.download_history
    ]
    return data


@router.get("/documents/{document_id}/history", tags=["Documents"])
def get_document_history(document_id: str, db: Session = Depends(get_db)) -> list[DocumentDownloadHistoryResponse]:
    doc = db.get(ProjectDocument, document_id)
    if doc is None:
        raise HTTPException(status_code=404, detail=f"Document '{document_id}' not found")
    rows = db.scalars(
        select(DocumentDownloadHistory)
        .where(DocumentDownloadHistory.document_id == document_id)
        .order_by(desc(DocumentDownloadHistory.attempted_at))
    ).all()
    return [DocumentDownloadHistoryResponse.model_validate(r) for r in rows]


@router.get("/documents/{document_id}/file", tags=["Documents"])
def download_document_file(document_id: str, db: Session = Depends(get_db)) -> FileResponse:
    doc = db.get(ProjectDocument, document_id)
    if doc is None:
        raise HTTPException(status_code=404, detail=f"Document '{document_id}' not found")
    if not doc.local_path:
        raise HTTPException(status_code=404, detail="Document file has not been downloaded locally")
    settings = get_settings()
    target = Path(doc.local_path).resolve()
    allowed_root = settings.documents_dir.resolve()
    if allowed_root not in target.parents or not target.is_file():
        raise HTTPException(status_code=404, detail="Stored document file could not be located")
    return FileResponse(
        path=str(target),
        media_type=doc.content_type or "application/octet-stream",
        filename=target.name,
        headers={"X-Content-Type-Options": "nosniff"},
    )
