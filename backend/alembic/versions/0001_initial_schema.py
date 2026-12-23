"""Initial MahaRERA normalized schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-23
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

JSON_TYPE = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")

search_category_enum = sa.Enum("PROJECT", "PROMOTER", "AGENT", name="search_category")
job_status_enum = sa.Enum(
    "PENDING",
    "PROCESSING",
    "COMPLETED",
    "FAILED",
    "WAITING_FOR_VERIFICATION",
    name="job_status",
)
download_status_enum = sa.Enum(
    "PENDING", "DOWNLOADED", "FAILED", "SKIPPED", "RESTRICTED", name="download_status"
)


def upgrade() -> None:
    op.create_table(
        "search_requests",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("category", search_category_enum, nullable=False),
        sa.Column("query_params", JSON_TYPE, nullable=False),
        sa.Column("project_name", sa.String(length=255), nullable=True),
        sa.Column("registration_number", sa.String(length=100), nullable=True),
        sa.Column("promoter_name", sa.String(length=255), nullable=True),
        sa.Column("agent_name", sa.String(length=255), nullable=True),
        sa.Column("state", sa.String(length=100), nullable=True),
        sa.Column("district", sa.String(length=120), nullable=True),
        sa.Column("pincode", sa.String(length=20), nullable=True),
        sa.Column("project_type", sa.String(length=60), nullable=True),
        sa.Column("completion_date", sa.String(length=60), nullable=True),
        sa.Column("max_pages", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("fetch_details", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_search_requests_category", "search_requests", ["category"])
    op.create_index("ix_search_requests_project_name", "search_requests", ["project_name"])
    op.create_index("ix_search_requests_registration_number", "search_requests", ["registration_number"])
    op.create_index("ix_search_requests_promoter_name", "search_requests", ["promoter_name"])
    op.create_index("ix_search_requests_agent_name", "search_requests", ["agent_name"])
    op.create_index("ix_search_requests_district", "search_requests", ["district"])

    op.create_table(
        "automation_jobs",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "search_request_id",
            sa.String(length=36),
            sa.ForeignKey("search_requests.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("status", job_status_enum, nullable=False),
        sa.Column("pages_scraped", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_results_reported", sa.Integer(), nullable=True),
        sa.Column("records_extracted", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("documents_downloaded", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("verification_reason", sa.Text(), nullable=True),
        sa.Column("verification_target_url", sa.String(length=500), nullable=True),
        sa.Column("verification_screenshot_path", sa.String(length=500), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_automation_jobs_search_request_id", "automation_jobs", ["search_request_id"])
    op.create_index("ix_automation_jobs_status", "automation_jobs", ["status"])

    op.create_table(
        "promoters",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("name", sa.String(length=300), nullable=False),
        sa.Column("normalized_name", sa.String(length=300), nullable=False),
        sa.Column("registration_number", sa.String(length=100), nullable=True),
        sa.Column("promoter_type", sa.String(length=120), nullable=True),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("state", sa.String(length=100), nullable=True),
        sa.Column("district", sa.String(length=120), nullable=True),
        sa.Column("pincode", sa.String(length=20), nullable=True),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("phone", sa.String(length=60), nullable=True),
        sa.Column("website", sa.String(length=500), nullable=True),
        sa.Column("past_experience", sa.Text(), nullable=True),
        sa.Column("raw_data", JSON_TYPE, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("normalized_name", name="uq_promoters_normalized_name"),
        sa.UniqueConstraint("registration_number", name="uq_promoters_registration_number"),
    )
    op.create_index("ix_promoters_name", "promoters", ["name"])
    op.create_index("ix_promoters_normalized_name", "promoters", ["normalized_name"])
    op.create_index("ix_promoters_registration_number", "promoters", ["registration_number"])

    op.create_table(
        "projects",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("registration_number", sa.String(length=100), nullable=False),
        sa.Column("name", sa.String(length=400), nullable=False),
        sa.Column("project_type", sa.String(length=120), nullable=True),
        sa.Column("status", sa.String(length=120), nullable=True),
        sa.Column("state", sa.String(length=100), nullable=True),
        sa.Column("district", sa.String(length=120), nullable=True),
        sa.Column("taluka", sa.String(length=120), nullable=True),
        sa.Column("pincode", sa.String(length=20), nullable=True),
        sa.Column("location_text", sa.String(length=300), nullable=True),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("maps_url", sa.String(length=1000), nullable=True),
        sa.Column("route_url", sa.String(length=1000), nullable=True),
        sa.Column("portal_detail_id", sa.String(length=60), nullable=True),
        sa.Column("detail_url", sa.String(length=1000), nullable=True),
        sa.Column("original_application_url", sa.String(length=1000), nullable=True),
        sa.Column("qr_url", sa.String(length=1000), nullable=True),
        sa.Column("certificate_url", sa.String(length=1000), nullable=True),
        sa.Column("extension_certificate_url", sa.String(length=1000), nullable=True),
        sa.Column("registration_date", sa.String(length=60), nullable=True),
        sa.Column("proposed_completion_date", sa.String(length=60), nullable=True),
        sa.Column("revised_completion_date", sa.String(length=60), nullable=True),
        sa.Column("last_modified_on_portal", sa.String(length=60), nullable=True),
        sa.Column("complaints_summary", sa.Text(), nullable=True),
        sa.Column("litigation_info", sa.Text(), nullable=True),
        sa.Column("details_extracted", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column(
            "promoter_id",
            sa.String(length=36),
            sa.ForeignKey("promoters.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "last_job_id",
            sa.String(length=36),
            sa.ForeignKey("automation_jobs.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("raw_card_data", JSON_TYPE, nullable=True),
        sa.Column("raw_detail_data", JSON_TYPE, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("registration_number", name="uq_projects_registration_number"),
    )
    op.create_index("ix_projects_registration_number", "projects", ["registration_number"])
    op.create_index("ix_projects_name", "projects", ["name"])
    op.create_index("ix_projects_status", "projects", ["status"])
    op.create_index("ix_projects_district", "projects", ["district"])
    op.create_index("ix_projects_pincode", "projects", ["pincode"])
    op.create_index("ix_projects_portal_detail_id", "projects", ["portal_detail_id"])
    op.create_index("ix_projects_promoter_id", "projects", ["promoter_id"])
    op.create_index("ix_projects_last_job_id", "projects", ["last_job_id"])
    op.create_index("ix_projects_district_status", "projects", ["district", "status"])

    op.create_table(
        "agents",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("registration_number", sa.String(length=100), nullable=False),
        sa.Column("name", sa.String(length=300), nullable=False),
        sa.Column("state", sa.String(length=100), nullable=True),
        sa.Column("district", sa.String(length=120), nullable=True),
        sa.Column("pincode", sa.String(length=20), nullable=True),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=100), nullable=True),
        sa.Column("validity_date", sa.String(length=60), nullable=True),
        sa.Column("portal_detail_id", sa.String(length=60), nullable=True),
        sa.Column("detail_url", sa.String(length=1000), nullable=True),
        sa.Column("application_url", sa.String(length=1000), nullable=True),
        sa.Column("certificate_url", sa.String(length=1000), nullable=True),
        sa.Column(
            "last_job_id",
            sa.String(length=36),
            sa.ForeignKey("automation_jobs.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("raw_data", JSON_TYPE, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("registration_number", name="uq_agents_registration_number"),
    )
    op.create_index("ix_agents_registration_number", "agents", ["registration_number"])
    op.create_index("ix_agents_name", "agents", ["name"])
    op.create_index("ix_agents_district", "agents", ["district"])
    op.create_index("ix_agents_portal_detail_id", "agents", ["portal_detail_id"])
    op.create_index("ix_agents_last_job_id", "agents", ["last_job_id"])

    op.create_table(
        "architects",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "project_id",
            sa.String(length=36),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=300), nullable=False),
        sa.Column("coa_number", sa.String(length=120), nullable=True),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("details", JSON_TYPE, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("project_id", "name", name="uq_architects_project_name"),
    )
    op.create_index("ix_architects_project_id", "architects", ["project_id"])

    op.create_table(
        "engineers",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "project_id",
            sa.String(length=36),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=300), nullable=False),
        sa.Column("engineer_type", sa.String(length=100), nullable=False, server_default="General"),
        sa.Column("license_number", sa.String(length=120), nullable=True),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("details", JSON_TYPE, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("project_id", "name", "engineer_type", name="uq_engineers_project_name_type"),
    )
    op.create_index("ix_engineers_project_id", "engineers", ["project_id"])

    op.create_table(
        "building_configurations",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "project_id",
            sa.String(length=36),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("building_name", sa.String(length=200), nullable=False),
        sa.Column("wing_name", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("unit_type", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("proposed_completion_date", sa.String(length=60), nullable=True),
        sa.Column("number_of_floors", sa.Integer(), nullable=True),
        sa.Column("number_of_apartments", sa.Integer(), nullable=True),
        sa.Column("booked_apartments", sa.Integer(), nullable=True),
        sa.Column("carpet_area_sqm", sa.Float(), nullable=True),
        sa.Column("raw_data", JSON_TYPE, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "project_id", "building_name", "wing_name", "unit_type", name="uq_building_cfg_identity"
        ),
    )
    op.create_index("ix_building_configurations_project_id", "building_configurations", ["project_id"])

    op.create_table(
        "project_approvals",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "project_id",
            sa.String(length=36),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("approval_name", sa.String(length=300), nullable=False),
        sa.Column("issuing_authority", sa.String(length=255), nullable=True),
        sa.Column("approval_number", sa.String(length=150), nullable=False, server_default=""),
        sa.Column("approval_date", sa.String(length=60), nullable=True),
        sa.Column("status", sa.String(length=100), nullable=True),
        sa.Column("remarks", sa.Text(), nullable=True),
        sa.Column("raw_data", JSON_TYPE, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "project_id", "approval_name", "approval_number", name="uq_project_approval_identity"
        ),
    )
    op.create_index("ix_project_approvals_project_id", "project_approvals", ["project_id"])

    op.create_table(
        "project_documents",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "project_id",
            sa.String(length=36),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("project_registration_number", sa.String(length=100), nullable=False),
        sa.Column("document_name", sa.String(length=400), nullable=False),
        sa.Column("document_category", sa.String(length=150), nullable=False, server_default="General"),
        sa.Column("source_url", sa.String(length=1500), nullable=False),
        sa.Column("local_path", sa.String(length=1000), nullable=True),
        sa.Column("content_type", sa.String(length=150), nullable=True),
        sa.Column("file_size_bytes", sa.Integer(), nullable=True),
        sa.Column("sha256_hash", sa.String(length=64), nullable=True),
        sa.Column("download_status", download_status_enum, nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("downloaded_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("project_id", "source_url", name="uq_project_doc_source_url"),
    )
    op.create_index("ix_project_documents_project_id", "project_documents", ["project_id"])
    op.create_index(
        "ix_project_documents_project_registration_number",
        "project_documents",
        ["project_registration_number"],
    )
    op.create_index("ix_project_documents_sha256_hash", "project_documents", ["sha256_hash"])
    op.create_index("ix_project_documents_download_status", "project_documents", ["download_status"])

    op.create_table(
        "automation_logs",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "job_id",
            sa.String(length=36),
            sa.ForeignKey("automation_jobs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("level", sa.String(length=20), nullable=False, server_default="INFO"),
        sa.Column("stage", sa.String(length=80), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("metadata_json", JSON_TYPE, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_automation_logs_job_id", "automation_logs", ["job_id"])
    op.create_index("ix_automation_logs_created_at", "automation_logs", ["created_at"])


def downgrade() -> None:
    op.drop_table("automation_logs")
    op.drop_table("project_documents")
    op.drop_table("project_approvals")
    op.drop_table("building_configurations")
    op.drop_table("engineers")
    op.drop_table("architects")
    op.drop_table("agents")
    op.drop_table("projects")
    op.drop_table("promoters")
    op.drop_table("automation_jobs")
    op.drop_table("search_requests")

    download_status_enum.drop(op.get_bind(), checkfirst=True)
    job_status_enum.drop(op.get_bind(), checkfirst=True)
    search_category_enum.drop(op.get_bind(), checkfirst=True)
