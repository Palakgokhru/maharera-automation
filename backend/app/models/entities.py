"""Normalized SQLAlchemy 2.0 ORM models for MahaRERA automation."""

from __future__ import annotations

import enum
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Table,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, JSONType, TimestampMixin, utcnow


project_agents = Table(
    "project_agents",
    Base.metadata,
    Column("project_id", ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True),
    Column("agent_id", ForeignKey("agents.id", ondelete="CASCADE"), primary_key=True),
)


class SearchCategory(str, enum.Enum):
    PROJECT = "PROJECT"
    PROMOTER = "PROMOTER"
    AGENT = "AGENT"


class JobStatus(str, enum.Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    WAITING_FOR_VERIFICATION = "WAITING_FOR_VERIFICATION"
    CANCELLED = "CANCELLED"


class DownloadStatus(str, enum.Enum):
    PENDING = "PENDING"
    DOWNLOADED = "DOWNLOADED"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"
    RESTRICTED = "RESTRICTED"


class SearchRequest(Base, TimestampMixin):
    __tablename__ = "search_requests"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    category: Mapped[SearchCategory] = mapped_column(
        Enum(SearchCategory, name="search_category"), nullable=False, index=True
    )
    query_params: Mapped[dict] = mapped_column(JSONType, nullable=False, default=dict)
    project_name: Mapped[Optional[str]] = mapped_column(String(255), index=True)
    registration_number: Mapped[Optional[str]] = mapped_column(String(100), index=True)
    promoter_name: Mapped[Optional[str]] = mapped_column(String(255), index=True)
    agent_name: Mapped[Optional[str]] = mapped_column(String(255), index=True)
    state: Mapped[Optional[str]] = mapped_column(String(100), default="MAHARASHTRA")
    district: Mapped[Optional[str]] = mapped_column(String(120), index=True)
    location: Mapped[Optional[str]] = mapped_column(String(255))
    pincode: Mapped[Optional[str]] = mapped_column(String(20))
    project_type: Mapped[Optional[str]] = mapped_column(String(60))
    project_status: Mapped[Optional[str]] = mapped_column(String(60))
    completion_date: Mapped[Optional[str]] = mapped_column(String(60))
    max_pages: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    fetch_details: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    download_documents: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    jobs: Mapped[list["AutomationJob"]] = relationship(
        back_populates="search_request", cascade="all, delete-orphan"
    )


class AutomationJob(Base, TimestampMixin):
    __tablename__ = "automation_jobs"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    search_request_id: Mapped[str] = mapped_column(
        ForeignKey("search_requests.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[JobStatus] = mapped_column(
        Enum(JobStatus, name="job_status"),
        default=JobStatus.PENDING,
        nullable=False,
        index=True,
    )
    pages_scraped: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_results_reported: Mapped[Optional[int]] = mapped_column(Integer)
    records_extracted: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    documents_downloaded: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duration_seconds: Mapped[Optional[float]] = mapped_column(Float)
    verification_reason: Mapped[Optional[str]] = mapped_column(Text)
    verification_target_url: Mapped[Optional[str]] = mapped_column(String(500))
    verification_screenshot_path: Mapped[Optional[str]] = mapped_column(String(500))
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    search_request: Mapped["SearchRequest"] = relationship(back_populates="jobs")
    logs: Mapped[list["AutomationLog"]] = relationship(
        back_populates="job", cascade="all, delete-orphan", order_by="AutomationLog.created_at"
    )


class Promoter(Base, TimestampMixin):
    __tablename__ = "promoters"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    name: Mapped[str] = mapped_column(String(300), nullable=False, index=True)
    normalized_name: Mapped[str] = mapped_column(String(300), nullable=False, unique=True, index=True)
    registration_number: Mapped[Optional[str]] = mapped_column(String(100), unique=True, index=True)
    promoter_type: Mapped[Optional[str]] = mapped_column(String(120))
    address: Mapped[Optional[str]] = mapped_column(Text)
    state: Mapped[Optional[str]] = mapped_column(String(100))
    district: Mapped[Optional[str]] = mapped_column(String(120))
    pincode: Mapped[Optional[str]] = mapped_column(String(20))
    email: Mapped[Optional[str]] = mapped_column(String(255))
    phone: Mapped[Optional[str]] = mapped_column(String(60))
    website: Mapped[Optional[str]] = mapped_column(String(500))
    past_experience: Mapped[Optional[str]] = mapped_column(Text)
    raw_data: Mapped[Optional[dict]] = mapped_column(JSONType)

    projects: Mapped[list["Project"]] = relationship(back_populates="promoter")


class Project(Base, TimestampMixin):
    __tablename__ = "projects"
    __table_args__ = (
        Index("ix_projects_district_status", "district", "status"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    registration_number: Mapped[str] = mapped_column(
        String(100), nullable=False, unique=True, index=True
    )
    name: Mapped[str] = mapped_column(String(400), nullable=False, index=True)
    project_type: Mapped[Optional[str]] = mapped_column(String(120))
    status: Mapped[Optional[str]] = mapped_column(String(120), index=True)
    state: Mapped[Optional[str]] = mapped_column(String(100))
    district: Mapped[Optional[str]] = mapped_column(String(120), index=True)
    taluka: Mapped[Optional[str]] = mapped_column(String(120))
    pincode: Mapped[Optional[str]] = mapped_column(String(20), index=True)
    location_text: Mapped[Optional[str]] = mapped_column(String(300))
    address: Mapped[Optional[str]] = mapped_column(Text)
    latitude: Mapped[Optional[float]] = mapped_column(Float)
    longitude: Mapped[Optional[float]] = mapped_column(Float)
    maps_url: Mapped[Optional[str]] = mapped_column(String(1000))
    route_url: Mapped[Optional[str]] = mapped_column(String(1000))

    portal_detail_id: Mapped[Optional[str]] = mapped_column(String(60), index=True)
    detail_url: Mapped[Optional[str]] = mapped_column(String(1000))
    original_application_url: Mapped[Optional[str]] = mapped_column(String(1000))
    qr_url: Mapped[Optional[str]] = mapped_column(String(1000))
    certificate_url: Mapped[Optional[str]] = mapped_column(String(1000))
    extension_certificate_url: Mapped[Optional[str]] = mapped_column(String(1000))

    registration_date: Mapped[Optional[str]] = mapped_column(String(60))
    proposed_completion_date: Mapped[Optional[str]] = mapped_column(String(60))
    revised_completion_date: Mapped[Optional[str]] = mapped_column(String(60))
    last_modified_on_portal: Mapped[Optional[str]] = mapped_column(String(60))

    complaints_summary: Mapped[Optional[str]] = mapped_column(Text)
    litigation_info: Mapped[Optional[str]] = mapped_column(Text)
    qpr_summary: Mapped[Optional[list]] = mapped_column(JSONType)
    details_extracted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    last_extracted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    promoter_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("promoters.id", ondelete="SET NULL"), index=True
    )
    last_job_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("automation_jobs.id", ondelete="SET NULL"), index=True
    )

    raw_card_data: Mapped[Optional[dict]] = mapped_column(JSONType)
    raw_detail_data: Mapped[Optional[dict]] = mapped_column(JSONType)

    promoter: Mapped[Optional["Promoter"]] = relationship(back_populates="projects")
    agents: Mapped[list["Agent"]] = relationship(
        secondary=project_agents, back_populates="projects"
    )
    architects: Mapped[list["Architect"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    engineers: Mapped[list["Engineer"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    documents: Mapped[list["ProjectDocument"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    building_configurations: Mapped[list["BuildingConfiguration"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    approvals: Mapped[list["ProjectApproval"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )


class Agent(Base, TimestampMixin):
    __tablename__ = "agents"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    registration_number: Mapped[str] = mapped_column(
        String(100), nullable=False, unique=True, index=True
    )
    name: Mapped[str] = mapped_column(String(300), nullable=False, index=True)
    state: Mapped[Optional[str]] = mapped_column(String(100))
    district: Mapped[Optional[str]] = mapped_column(String(120), index=True)
    pincode: Mapped[Optional[str]] = mapped_column(String(20))
    address: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[Optional[str]] = mapped_column(String(100))
    validity_date: Mapped[Optional[str]] = mapped_column(String(60))
    portal_detail_id: Mapped[Optional[str]] = mapped_column(String(60), index=True)
    detail_url: Mapped[Optional[str]] = mapped_column(String(1000))
    application_url: Mapped[Optional[str]] = mapped_column(String(1000))
    certificate_url: Mapped[Optional[str]] = mapped_column(String(1000))
    last_job_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("automation_jobs.id", ondelete="SET NULL"), index=True
    )
    last_extracted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    raw_data: Mapped[Optional[dict]] = mapped_column(JSONType)

    projects: Mapped[list["Project"]] = relationship(
        secondary=project_agents, back_populates="agents"
    )


class Architect(Base, TimestampMixin):
    __tablename__ = "architects"
    __table_args__ = (
        UniqueConstraint("project_id", "name", name="uq_architects_project_name"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(300), nullable=False)
    coa_number: Mapped[Optional[str]] = mapped_column(String(120))
    address: Mapped[Optional[str]] = mapped_column(Text)
    details: Mapped[Optional[dict]] = mapped_column(JSONType)

    project: Mapped["Project"] = relationship(back_populates="architects")


class Engineer(Base, TimestampMixin):
    __tablename__ = "engineers"
    __table_args__ = (
        UniqueConstraint("project_id", "name", "engineer_type", name="uq_engineers_project_name_type"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(300), nullable=False)
    engineer_type: Mapped[str] = mapped_column(String(100), default="General", nullable=False)
    license_number: Mapped[Optional[str]] = mapped_column(String(120))
    address: Mapped[Optional[str]] = mapped_column(Text)
    details: Mapped[Optional[dict]] = mapped_column(JSONType)

    project: Mapped["Project"] = relationship(back_populates="engineers")


class BuildingConfiguration(Base, TimestampMixin):
    __tablename__ = "building_configurations"
    __table_args__ = (
        UniqueConstraint(
            "project_id", "building_name", "wing_name", "unit_type",
            name="uq_building_cfg_identity",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    building_name: Mapped[str] = mapped_column(String(200), nullable=False)
    wing_name: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    unit_type: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    proposed_completion_date: Mapped[Optional[str]] = mapped_column(String(60))
    number_of_floors: Mapped[Optional[int]] = mapped_column(Integer)
    number_of_apartments: Mapped[Optional[int]] = mapped_column(Integer)
    booked_apartments: Mapped[Optional[int]] = mapped_column(Integer)
    carpet_area_sqm: Mapped[Optional[float]] = mapped_column(Float)
    raw_data: Mapped[Optional[dict]] = mapped_column(JSONType)

    project: Mapped["Project"] = relationship(back_populates="building_configurations")


class ProjectApproval(Base, TimestampMixin):
    __tablename__ = "project_approvals"
    __table_args__ = (
        UniqueConstraint(
            "project_id", "approval_name", "approval_number",
            name="uq_project_approval_identity",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    approval_name: Mapped[str] = mapped_column(String(300), nullable=False)
    issuing_authority: Mapped[Optional[str]] = mapped_column(String(255))
    approval_number: Mapped[str] = mapped_column(String(150), default="", nullable=False)
    approval_date: Mapped[Optional[str]] = mapped_column(String(60))
    status: Mapped[Optional[str]] = mapped_column(String(100))
    remarks: Mapped[Optional[str]] = mapped_column(Text)
    raw_data: Mapped[Optional[dict]] = mapped_column(JSONType)

    project: Mapped["Project"] = relationship(back_populates="approvals")


class ProjectDocument(Base, TimestampMixin):
    __tablename__ = "project_documents"
    __table_args__ = (
        UniqueConstraint("project_id", "source_url", name="uq_project_doc_source_url"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    project_registration_number: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True
    )
    document_name: Mapped[str] = mapped_column(String(400), nullable=False)
    document_category: Mapped[str] = mapped_column(String(150), default="General", nullable=False)
    source_url: Mapped[str] = mapped_column(String(1500), nullable=False)
    local_path: Mapped[Optional[str]] = mapped_column(String(1000))
    content_type: Mapped[Optional[str]] = mapped_column(String(150))
    file_size_bytes: Mapped[Optional[int]] = mapped_column(Integer)
    sha256_hash: Mapped[Optional[str]] = mapped_column(String(64), index=True)
    download_status: Mapped[DownloadStatus] = mapped_column(
        Enum(DownloadStatus, name="download_status"),
        default=DownloadStatus.PENDING,
        nullable=False,
        index=True,
    )
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    downloaded_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    project: Mapped["Project"] = relationship(back_populates="documents")
    download_history: Mapped[list["DocumentDownloadHistory"]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
        order_by="DocumentDownloadHistory.attempted_at.desc()",
    )


class DocumentDownloadHistory(Base):
    __tablename__ = "document_download_history"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    document_id: Mapped[str] = mapped_column(
        ForeignKey("project_documents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[DownloadStatus] = mapped_column(
        Enum(DownloadStatus, name="download_status"), nullable=False
    )
    http_status_code: Mapped[Optional[int]] = mapped_column(Integer)
    file_size_bytes: Mapped[Optional[int]] = mapped_column(Integer)
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    attempted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False, index=True
    )

    document: Mapped["ProjectDocument"] = relationship(back_populates="download_history")


class AutomationLog(Base):
    __tablename__ = "automation_logs"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    job_id: Mapped[str] = mapped_column(
        ForeignKey("automation_jobs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    level: Mapped[str] = mapped_column(String(20), default="INFO", nullable=False)
    stage: Mapped[str] = mapped_column(String(80), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[Optional[dict]] = mapped_column(JSONType)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False, index=True
    )

    job: Mapped["AutomationJob"] = relationship(back_populates="logs")
