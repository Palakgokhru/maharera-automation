"""Add CANCELLED status, job duration/retry, QPR, project_agents, and download history

Revision ID: 0002_schema_enhancements
Revises: 0001_initial_schema
Create Date: 2026-12-23
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0002_schema_enhancements"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

JSON_TYPE = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")
download_status_enum = postgresql.ENUM(
    "PENDING",
    "DOWNLOADED",
    "FAILED",
    "SKIPPED",
    "RESTRICTED",
    name="download_status",
    create_type=False,
)


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        # ALTER TYPE ... ADD VALUE cannot always run in a transaction block in older PG versions;
        # PostgreSQL 16 supports it cleanly inside transactions when not used in the same txn.
        op.execute("ALTER TYPE job_status ADD VALUE IF NOT EXISTS 'CANCELLED'")

    op.add_column("search_requests", sa.Column("location", sa.String(length=255), nullable=True))
    op.add_column("search_requests", sa.Column("project_status", sa.String(length=60), nullable=True))
    op.add_column(
        "search_requests",
        sa.Column("download_documents", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )

    op.add_column(
        "automation_jobs",
        sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "automation_jobs",
        sa.Column("duration_seconds", sa.Float(), nullable=True),
    )

    op.add_column("projects", sa.Column("qpr_summary", JSON_TYPE, nullable=True))
    op.add_column("projects", sa.Column("last_extracted_at", sa.DateTime(timezone=True), nullable=True))

    op.add_column("agents", sa.Column("last_extracted_at", sa.DateTime(timezone=True), nullable=True))

    op.create_table(
        "project_agents",
        sa.Column(
            "project_id",
            sa.String(length=36),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "agent_id",
            sa.String(length=36),
            sa.ForeignKey("agents.id", ondelete="CASCADE"),
            primary_key=True,
        ),
    )

    op.create_table(
        "document_download_history",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "document_id",
            sa.String(length=36),
            sa.ForeignKey("project_documents.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("status", download_status_enum, nullable=False),
        sa.Column("http_status_code", sa.Integer(), nullable=True),
        sa.Column("file_size_bytes", sa.Integer(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("attempted_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_document_download_history_document_id", "document_download_history", ["document_id"]
    )
    op.create_index(
        "ix_document_download_history_attempted_at", "document_download_history", ["attempted_at"]
    )


def downgrade() -> None:
    op.drop_table("document_download_history")
    op.drop_table("project_agents")
    op.drop_column("agents", "last_extracted_at")
    op.drop_column("projects", "last_extracted_at")
    op.drop_column("projects", "qpr_summary")
    op.drop_column("automation_jobs", "duration_seconds")
    op.drop_column("automation_jobs", "retry_count")
    op.drop_column("search_requests", "download_documents")
    op.drop_column("search_requests", "project_status")
    op.drop_column("search_requests", "location")
