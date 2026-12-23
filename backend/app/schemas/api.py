"""Pydantic request and response schemas for the MahaRERA REST API."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import DownloadStatus, JobStatus, SearchCategory


class SearchRequestCreate(BaseModel):
    category: SearchCategory = SearchCategory.PROJECT
    project_name: Optional[str] = Field(default=None, max_length=255)
    registration_number: Optional[str] = Field(default=None, max_length=100)
    promoter_name: Optional[str] = Field(default=None, max_length=255)
    agent_name: Optional[str] = Field(default=None, max_length=255)
    agent_registration_number: Optional[str] = Field(default=None, max_length=100)
    state: str = Field(default="MAHARASHTRA", max_length=100)
    district: Optional[str] = Field(default=None, max_length=120)
    location: Optional[str] = Field(default=None, max_length=120)
    pincode: Optional[str] = Field(default=None, max_length=20)
    project_type: Optional[str] = Field(default="Registered Projects", max_length=60)
    project_status: Optional[str] = Field(default=None, max_length=60)
    completion_date: Optional[str] = Field(default=None, max_length=60)
    max_pages: int = Field(default=1, ge=1, le=20)
    fetch_details: bool = Field(
        default=False,
        description="Attempt to open individual project detail pages (may pause for CAPTCHA verification).",
    )
    download_documents: bool = Field(default=False)

    @field_validator("pincode")
    @classmethod
    def validate_pincode(cls, value: Optional[str]) -> Optional[str]:
        if value is None or not value.strip():
            return None
        cleaned = value.strip()
        if not cleaned.isdigit() or len(cleaned) not in (5, 6):
            raise ValueError("Pincode must be a 5 or 6 digit number")
        return cleaned

    @field_validator(
        "project_name",
        "registration_number",
        "promoter_name",
        "agent_name",
        "agent_registration_number",
        "district",
        "location",
        "completion_date",
        "project_status",
        mode="before",
    )
    @classmethod
    def strip_empty(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        text = str(value).strip()
        return text or None


class SearchJobCreatedResponse(BaseModel):
    job_id: str
    search_request_id: str
    status: JobStatus
    category: SearchCategory
    message: str


class AutomationLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    level: str
    stage: str
    message: str
    metadata_json: Optional[dict[str, Any]] = None
    created_at: datetime


class SearchRequestSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    category: SearchCategory
    project_name: Optional[str] = None
    registration_number: Optional[str] = None
    promoter_name: Optional[str] = None
    agent_name: Optional[str] = None
    state: Optional[str] = None
    district: Optional[str] = None
    location: Optional[str] = None
    pincode: Optional[str] = None
    project_type: Optional[str] = None
    project_status: Optional[str] = None
    completion_date: Optional[str] = None
    max_pages: int
    fetch_details: bool
    download_documents: bool = False
    query_params: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class JobSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    search_request_id: str
    status: JobStatus
    pages_scraped: int
    total_results_reported: Optional[int] = None
    records_extracted: int
    documents_downloaded: int
    error_message: Optional[str] = None
    retry_count: int = 0
    duration_seconds: Optional[float] = None
    verification_reason: Optional[str] = None
    verification_target_url: Optional[str] = None
    verification_screenshot_path: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    search_request: Optional[SearchRequestSummary] = None


class JobDetailResponse(JobSummaryResponse):
    logs: list[AutomationLogResponse] = Field(default_factory=list)


class VerifyJobRequest(BaseModel):
    captcha_text: Optional[str] = Field(default=None, max_length=32)
    action: str = Field(default="submit", pattern="^(submit|skip|cancel)$")


class PromoterSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    registration_number: Optional[str] = None
    promoter_type: Optional[str] = None
    address: Optional[str] = None
    state: Optional[str] = None
    district: Optional[str] = None
    pincode: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    past_experience: Optional[str] = None
    project_count: int = 0
    created_at: datetime
    updated_at: datetime


class ArchitectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    coa_number: Optional[str] = None
    address: Optional[str] = None
    details: Optional[dict[str, Any]] = None


class EngineerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    engineer_type: str
    license_number: Optional[str] = None
    address: Optional[str] = None
    details: Optional[dict[str, Any]] = None


class BuildingConfigurationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    building_name: str
    wing_name: str
    unit_type: str
    proposed_completion_date: Optional[str] = None
    number_of_floors: Optional[int] = None
    number_of_apartments: Optional[int] = None
    booked_apartments: Optional[int] = None
    carpet_area_sqm: Optional[float] = None


class ProjectApprovalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    approval_name: str
    issuing_authority: Optional[str] = None
    approval_number: str
    approval_date: Optional[str] = None
    status: Optional[str] = None
    remarks: Optional[str] = None


class DocumentDownloadHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    document_id: str
    status: DownloadStatus
    http_status_code: Optional[int] = None
    file_size_bytes: Optional[int] = None
    error_message: Optional[str] = None
    attempted_at: datetime


class ProjectDocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    project_registration_number: str
    document_name: str
    document_category: str
    source_url: str
    local_path: Optional[str] = None
    content_type: Optional[str] = None
    file_size_bytes: Optional[int] = None
    sha256_hash: Optional[str] = None
    download_status: DownloadStatus
    error_message: Optional[str] = None
    downloaded_at: Optional[datetime] = None
    created_at: datetime


class ProjectSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    registration_number: str
    name: str
    project_type: Optional[str] = None
    status: Optional[str] = None
    state: Optional[str] = None
    district: Optional[str] = None
    taluka: Optional[str] = None
    pincode: Optional[str] = None
    location_text: Optional[str] = None
    promoter_name: Optional[str] = None
    registration_date: Optional[str] = None
    proposed_completion_date: Optional[str] = None
    revised_completion_date: Optional[str] = None
    last_modified_on_portal: Optional[str] = None
    detail_url: Optional[str] = None
    qr_url: Optional[str] = None
    certificate_url: Optional[str] = None
    extension_certificate_url: Optional[str] = None
    details_extracted: bool
    last_extracted_at: Optional[datetime] = None
    updated_at: datetime


class PromoterDetailResponse(PromoterSummary):
    projects: list[ProjectSummaryResponse] = Field(default_factory=list)


class AgentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    registration_number: str
    name: str
    state: Optional[str] = None
    district: Optional[str] = None
    pincode: Optional[str] = None
    address: Optional[str] = None
    status: Optional[str] = None
    validity_date: Optional[str] = None
    detail_url: Optional[str] = None
    application_url: Optional[str] = None
    certificate_url: Optional[str] = None
    last_extracted_at: Optional[datetime] = None
    updated_at: datetime


class ProjectDetailResponse(ProjectSummaryResponse):
    address: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    maps_url: Optional[str] = None
    route_url: Optional[str] = None
    portal_detail_id: Optional[str] = None
    original_application_url: Optional[str] = None
    complaints_summary: Optional[str] = None
    litigation_info: Optional[str] = None
    qpr_summary: Optional[list[dict[str, Any]]] = None
    promoter: Optional[PromoterSummary] = None
    agents: list[AgentResponse] = Field(default_factory=list)
    architects: list[ArchitectResponse] = Field(default_factory=list)
    engineers: list[EngineerResponse] = Field(default_factory=list)
    building_configurations: list[BuildingConfigurationResponse] = Field(default_factory=list)
    approvals: list[ProjectApprovalResponse] = Field(default_factory=list)
    documents: list[ProjectDocumentResponse] = Field(default_factory=list)
    raw_card_data: Optional[dict[str, Any]] = None
    raw_detail_data: Optional[dict[str, Any]] = None


class PaginatedResponse(BaseModel):
    items: list[Any]
    total: int
    page: int
    page_size: int


class DashboardOverviewResponse(BaseModel):
    total_searches: int
    completed_searches: int
    pending_searches: int
    processing_searches: int = 0
    failed_searches: int
    cancelled_searches: int = 0
    waiting_verification_searches: int
    total_projects: int
    total_promoters: int
    total_agents: int
    total_documents_downloaded: int
    recent_jobs: list[JobSummaryResponse] = Field(default_factory=list)


class HealthResponse(BaseModel):
    status: str
    database_connected: bool
    database_error: Optional[str] = None
    playwright_available: bool
    environment: str
    max_result_pages: int = 3
