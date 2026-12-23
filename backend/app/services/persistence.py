"""Database persistence helpers with idempotent upserts and duplicate prevention."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Agent,
    Architect,
    AutomationJob,
    AutomationLog,
    BuildingConfiguration,
    DocumentDownloadHistory,
    DownloadStatus,
    Engineer,
    JobStatus,
    Project,
    ProjectApproval,
    ProjectDocument,
    Promoter,
)


def normalize_name(name: str) -> str:
    return re.sub(r"\s+", " ", name.strip()).lower()


def _clean_str(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def add_job_log(
    db: Session,
    job_id: str,
    stage: str,
    message: str,
    level: str = "INFO",
    metadata_json: dict | None = None,
) -> AutomationLog:
    entry = AutomationLog(
        job_id=job_id,
        level=level.upper(),
        stage=stage,
        message=message,
        metadata_json=metadata_json,
    )
    db.add(entry)
    db.commit()
    return entry


def set_job_status(
    db: Session,
    job: AutomationJob,
    status: JobStatus,
    *,
    error_message: str | None = None,
    verification_reason: str | None = None,
    verification_target_url: str | None = None,
    verification_screenshot_path: str | None = None,
) -> AutomationJob:
    job.status = status
    now = datetime.now(timezone.utc)
    if status == JobStatus.PROCESSING and job.started_at is None:
        job.started_at = now
    if status in (JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED):
        job.completed_at = now
        if job.started_at is not None:
            started = job.started_at
            if started.tzinfo is None:
                started = started.replace(tzinfo=timezone.utc)
            job.duration_seconds = round(max(0.0, (now - started).total_seconds()), 2)
    if error_message is not None:
        job.error_message = error_message
    if verification_reason is not None:
        job.verification_reason = verification_reason
    if verification_target_url is not None:
        job.verification_target_url = verification_target_url
    if verification_screenshot_path is not None:
        job.verification_screenshot_path = verification_screenshot_path
    if status == JobStatus.PROCESSING:
        job.verification_reason = None
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def upsert_promoter(db: Session, data: dict[str, Any]) -> Promoter | None:
    name = _clean_str(data.get("name"))
    if not name:
        return None
    norm = normalize_name(name)
    reg_no = _clean_str(data.get("registration_number"))

    promoter = None
    if reg_no:
        promoter = db.scalar(select(Promoter).where(Promoter.registration_number == reg_no))
    if promoter is None:
        promoter = db.scalar(select(Promoter).where(Promoter.normalized_name == norm))

    if promoter is None:
        promoter = Promoter(name=name, normalized_name=norm, registration_number=reg_no)
        db.add(promoter)
    else:
        promoter.name = name
        if reg_no and not promoter.registration_number:
            promoter.registration_number = reg_no

    for field in (
        "promoter_type",
        "address",
        "state",
        "district",
        "pincode",
        "email",
        "phone",
        "website",
        "past_experience",
    ):
        val = _clean_str(data.get(field))
        if val is not None:
            setattr(promoter, field, val)

    if data.get("raw_data"):
        promoter.raw_data = {**(promoter.raw_data or {}), **data["raw_data"]}

    db.flush()
    return promoter


def upsert_project(
    db: Session,
    data: dict[str, Any],
    *,
    job_id: str | None = None,
) -> Project | None:
    reg_no = _clean_str(data.get("registration_number"))
    name = _clean_str(data.get("name"))
    if not reg_no or not name:
        return None

    # Normalize leading '#' or whitespace if passed from card text
    reg_no = re.sub(r"^[#\s]+", "", reg_no).upper()

    promoter_obj = None
    promoter_name = _clean_str(data.get("promoter_name"))
    if promoter_name:
        promoter_obj = upsert_promoter(
            db,
            {
                "name": promoter_name,
                "state": data.get("state"),
                "district": data.get("district"),
                "pincode": data.get("pincode"),
                **(data.get("promoter_details") or {}),
            },
        )

    project = db.scalar(select(Project).where(Project.registration_number == reg_no))
    if project is None:
        project = Project(registration_number=reg_no, name=name)
        db.add(project)
    else:
        project.name = name

    string_fields = (
        "project_type",
        "status",
        "state",
        "district",
        "taluka",
        "pincode",
        "location_text",
        "address",
        "maps_url",
        "route_url",
        "portal_detail_id",
        "detail_url",
        "original_application_url",
        "qr_url",
        "certificate_url",
        "extension_certificate_url",
        "registration_date",
        "proposed_completion_date",
        "revised_completion_date",
        "last_modified_on_portal",
        "complaints_summary",
        "litigation_info",
    )
    for field in string_fields:
        val = _clean_str(data.get(field))
        if val is not None:
            setattr(project, field, val)

    for coord in ("latitude", "longitude"):
        if data.get(coord) is not None:
            setattr(project, coord, float(data[coord]))

    if data.get("qpr_summary"):
        project.qpr_summary = data["qpr_summary"]
    if data.get("details_extracted"):
        project.details_extracted = True
    project.last_extracted_at = datetime.now(timezone.utc)
    if promoter_obj is not None:
        project.promoter_id = promoter_obj.id
    if job_id is not None:
        project.last_job_id = job_id
    if data.get("raw_card_data"):
        project.raw_card_data = data["raw_card_data"]
    if data.get("raw_detail_data"):
        project.raw_detail_data = {**(project.raw_detail_data or {}), **data["raw_detail_data"]}

    db.flush()

    for arch in data.get("architects") or []:
        _upsert_architect(db, project.id, arch)
    for eng in data.get("engineers") or []:
        _upsert_engineer(db, project.id, eng)
    for bldg in data.get("buildings") or []:
        _upsert_building(db, project.id, bldg)
    for appr in data.get("approvals") or []:
        _upsert_approval(db, project.id, appr)
    for agent_data in data.get("agents") or []:
        _link_project_agent(db, project, agent_data, job_id=job_id)
    for doc in data.get("documents") or []:
        upsert_document_metadata(db, project, doc)

    db.commit()
    db.refresh(project)
    return project


def _link_project_agent(
    db: Session,
    project: Project,
    data: dict[str, Any],
    *,
    job_id: str | None = None,
) -> None:
    reg_no = _clean_str(data.get("registration_number"))
    name = _clean_str(data.get("name"))
    if not reg_no or not name:
        return
    reg_no = re.sub(r"^[#\s]+", "", reg_no).upper()
    agent = db.scalar(select(Agent).where(Agent.registration_number == reg_no))
    if agent is None:
        agent = Agent(registration_number=reg_no, name=name)
        db.add(agent)
    else:
        agent.name = name
    for field in ("state", "district", "pincode", "address", "status", "validity_date", "detail_url"):
        val = _clean_str(data.get(field))
        if val is not None:
            setattr(agent, field, val)
    agent.last_extracted_at = datetime.now(timezone.utc)
    if job_id is not None:
        agent.last_job_id = job_id
    db.flush()
    if agent not in project.agents:
        project.agents.append(agent)


def record_download_history(
    db: Session,
    document: ProjectDocument,
    status: DownloadStatus,
    *,
    http_status_code: int | None = None,
    file_size_bytes: int | None = None,
    error_message: str | None = None,
) -> DocumentDownloadHistory:
    entry = DocumentDownloadHistory(
        document_id=document.id,
        status=status,
        http_status_code=http_status_code,
        file_size_bytes=file_size_bytes,
        error_message=error_message,
    )
    db.add(entry)
    db.flush()
    return entry


def _upsert_architect(db: Session, project_id: str, data: dict[str, Any]) -> None:
    name = _clean_str(data.get("name"))
    if not name:
        return
    existing = db.scalar(
        select(Architect).where(Architect.project_id == project_id, Architect.name == name)
    )
    if existing is None:
        existing = Architect(project_id=project_id, name=name)
        db.add(existing)
    if data.get("coa_number"):
        existing.coa_number = _clean_str(data["coa_number"])
    if data.get("address"):
        existing.address = _clean_str(data["address"])
    if data.get("details"):
        existing.details = data["details"]


def _upsert_engineer(db: Session, project_id: str, data: dict[str, Any]) -> None:
    name = _clean_str(data.get("name"))
    if not name:
        return
    eng_type = _clean_str(data.get("engineer_type")) or "General"
    existing = db.scalar(
        select(Engineer).where(
            Engineer.project_id == project_id,
            Engineer.name == name,
            Engineer.engineer_type == eng_type,
        )
    )
    if existing is None:
        existing = Engineer(project_id=project_id, name=name, engineer_type=eng_type)
        db.add(existing)
    if data.get("license_number"):
        existing.license_number = _clean_str(data["license_number"])
    if data.get("address"):
        existing.address = _clean_str(data["address"])
    if data.get("details"):
        existing.details = data["details"]


def _upsert_building(db: Session, project_id: str, data: dict[str, Any]) -> None:
    building_name = _clean_str(data.get("building_name"))
    if not building_name:
        return
    wing = _clean_str(data.get("wing_name")) or ""
    unit_type = _clean_str(data.get("unit_type")) or ""
    existing = db.scalar(
        select(BuildingConfiguration).where(
            BuildingConfiguration.project_id == project_id,
            BuildingConfiguration.building_name == building_name,
            BuildingConfiguration.wing_name == wing,
            BuildingConfiguration.unit_type == unit_type,
        )
    )
    if existing is None:
        existing = BuildingConfiguration(
            project_id=project_id, building_name=building_name, wing_name=wing, unit_type=unit_type
        )
        db.add(existing)
    for field in ("proposed_completion_date",):
        if data.get(field) is not None:
            setattr(existing, field, _clean_str(data[field]))
    for field in ("number_of_floors", "number_of_apartments", "booked_apartments"):
        if data.get(field) is not None:
            setattr(existing, field, int(data[field]))
    if data.get("carpet_area_sqm") is not None:
        existing.carpet_area_sqm = float(data["carpet_area_sqm"])
    if data.get("raw_data"):
        existing.raw_data = data["raw_data"]


def _upsert_approval(db: Session, project_id: str, data: dict[str, Any]) -> None:
    approval_name = _clean_str(data.get("approval_name"))
    if not approval_name:
        return
    approval_number = _clean_str(data.get("approval_number")) or ""
    existing = db.scalar(
        select(ProjectApproval).where(
            ProjectApproval.project_id == project_id,
            ProjectApproval.approval_name == approval_name,
            ProjectApproval.approval_number == approval_number,
        )
    )
    if existing is None:
        existing = ProjectApproval(
            project_id=project_id,
            approval_name=approval_name,
            approval_number=approval_number,
        )
        db.add(existing)
    for field in ("issuing_authority", "approval_date", "status", "remarks"):
        val = _clean_str(data.get(field))
        if val is not None:
            setattr(existing, field, val)
    if data.get("raw_data"):
        existing.raw_data = data["raw_data"]


def upsert_document_metadata(
    db: Session, project: Project, data: dict[str, Any]
) -> ProjectDocument | None:
    source_url = _clean_str(data.get("source_url"))
    doc_name = _clean_str(data.get("document_name"))
    if not source_url or not doc_name:
        return None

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
            document_name=doc_name,
            document_category=_clean_str(data.get("document_category")) or "General",
            source_url=source_url,
            download_status=data.get("download_status") or DownloadStatus.PENDING,
        )
        db.add(doc)
    else:
        doc.document_name = doc_name
        if data.get("document_category"):
            doc.document_category = _clean_str(data["document_category"]) or doc.document_category
    db.flush()
    return doc


def upsert_agent(
    db: Session,
    data: dict[str, Any],
    *,
    job_id: str | None = None,
) -> Agent | None:
    reg_no = _clean_str(data.get("registration_number"))
    name = _clean_str(data.get("name"))
    if not reg_no or not name:
        return None
    reg_no = re.sub(r"^[#\s]+", "", reg_no).upper()

    agent = db.scalar(select(Agent).where(Agent.registration_number == reg_no))
    if agent is None:
        agent = Agent(registration_number=reg_no, name=name)
        db.add(agent)
    else:
        agent.name = name

    for field in (
        "state",
        "district",
        "pincode",
        "address",
        "status",
        "validity_date",
        "portal_detail_id",
        "detail_url",
        "application_url",
        "certificate_url",
    ):
        val = _clean_str(data.get(field))
        if val is not None:
            setattr(agent, field, val)

    agent.last_extracted_at = datetime.now(timezone.utc)
    if job_id is not None:
        agent.last_job_id = job_id
    if data.get("raw_data"):
        agent.raw_data = data["raw_data"]

    db.commit()
    db.refresh(agent)
    return agent
