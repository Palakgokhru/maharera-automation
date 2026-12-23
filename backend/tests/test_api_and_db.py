"""API validation, database persistence, duplicate prevention, and job lifecycle tests.

NOTE: Uses an isolated in-memory SQLite database so unit tests do not require a
running PostgreSQL instance. PostgreSQL compatibility of the DDL is checked
separately via `alembic upgrade head --sql` and against a live PostgreSQL DB
when available.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.base import Base
from app.database.session import get_db
from app.main import create_app
from app.models import (
    AutomationJob,
    DownloadStatus,
    JobStatus,
    Project,
    ProjectDocument,
    Promoter,
)
from app.services.document_downloader import DocumentDownloader
from app.services.persistence import upsert_agent, upsert_project


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session):
    app = create_app()

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client


def test_search_validation_rejects_bad_pincode(client):
    resp = client.post(
        "/api/search",
        json={"category": "PROJECT", "project_name": "Lodha", "pincode": "abc"},
    )
    assert resp.status_code == 422


def test_create_search_job_queues_and_returns_job_id(client, db_session):
    with patch("app.api.routes.schedule_automation_job") as mock_schedule:
        resp = client.post(
            "/api/search",
            json={
                "category": "PROJECT",
                "project_name": "Lodha",
                "district": "Pune",
                "max_pages": 2,
            },
        )
    assert resp.status_code == 202
    data = resp.json()
    assert data["status"] == "PENDING"
    assert data["category"] == "PROJECT"
    mock_schedule.assert_called_once_with(data["job_id"])

    job_resp = client.get(f"/api/jobs/{data['job_id']}")
    assert job_resp.status_code == 200
    assert job_resp.json()["logs"][0]["stage"] == "queued"

    jobs_list = client.get("/api/jobs")
    assert jobs_list.status_code == 200
    assert jobs_list.json()["total"] == 1


def test_project_upsert_and_duplicate_prevention(db_session, client):
    sample = {
        "registration_number": "# P52100011522",
        "name": "LODHA BELMONDO ASHBRIDGE D, E",
        "promoter_name": "Macrotech Developers Limited",
        "district": "Pune",
        "state": "MAHARASHTRA",
        "pincode": "412101",
        "status": "Registered",
        "architects": [{"name": "Studio Alpha", "coa_number": "CA/2020/1234"}],
        "buildings": [{"building_name": "Tower D", "wing_name": "D", "number_of_floors": 22}],
    }
    first = upsert_project(db_session, sample)
    second = upsert_project(db_session, {**sample, "status": "Ongoing"})
    assert first is not None and second is not None
    assert first.id == second.id
    assert len(db_session.scalars(select(Project)).all()) == 1
    assert len(db_session.scalars(select(Promoter)).all()) == 1

    # Promoter detail endpoint returns linked projects
    prom_list = client.get("/api/promoters?q=Macrotech")
    assert prom_list.status_code == 200
    prom_id = prom_list.json()["items"][0]["id"]
    prom_detail = client.get(f"/api/promoters/{prom_id}")
    assert prom_detail.status_code == 200
    assert len(prom_detail.json()["projects"]) == 1
    assert prom_detail.json()["projects"][0]["registration_number"] == "P52100011522"

    detail = client.get("/api/projects/P52100011522")
    assert detail.status_code == 200
    body = detail.json()
    assert body["status"] == "Ongoing"
    assert body["promoter"]["name"] == "Macrotech Developers Limited"
    assert len(body["architects"]) == 1
    assert len(body["building_configurations"]) == 1


def test_cancel_and_retry_job_lifecycle(client, db_session):
    with patch("app.api.routes.schedule_automation_job") as mock_sched:
        created = client.post("/api/search", json={"category": "PROJECT", "project_name": "RetryMe"}).json()
        job_id = created["job_id"]

        cancel_resp = client.post(f"/api/jobs/{job_id}/cancel")
        assert cancel_resp.status_code == 200
        assert cancel_resp.json()["status"] == "CANCELLED"

        # Cancelling again is rejected with 409
        assert client.post(f"/api/jobs/{job_id}/cancel").status_code == 409

        retry_resp = client.post(f"/api/jobs/{job_id}/retry")
        assert retry_resp.status_code == 202
        retry_id = retry_resp.json()["job_id"]
        assert retry_id != job_id
        assert mock_sched.call_count == 2

        retry_detail = client.get(f"/api/jobs/{retry_id}")
        assert retry_detail.status_code == 200
        assert retry_detail.json()["retry_count"] == 1


def test_document_history_and_path_traversal_protection(client, db_session, tmp_path):
    project = upsert_project(db_session, {"registration_number": "P52100000077", "name": "Sec Test"})
    assert project is not None
    # Create a restricted/skipped record via bad URL and verify history + file security
    doc = ProjectDocument(
        project_id=project.id,
        project_registration_number=project.registration_number,
        document_name="FakeTraversal",
        document_category="Public Document",
        source_url="https://example.gov.in/fake.pdf",
        local_path=str(Path(__file__).resolve()),  # outside storage/documents
        download_status=DownloadStatus.DOWNLOADED,
    )
    db_session.add(doc)
    db_session.commit()
    db_session.refresh(doc)

    # Path traversal / out-of-root file must be rejected with 404
    file_resp = client.get(f"/api/documents/{doc.id}/file")
    assert file_resp.status_code == 404

    hist_resp = client.get(f"/api/documents/{doc.id}/history")
    assert hist_resp.status_code == 200


def test_agent_upsert_deduplication_and_api(db_session, client):
    agent_data = {"registration_number": "A51800012345", "name": "Test Agent"}
    a1 = upsert_agent(db_session, agent_data)
    a2 = upsert_agent(db_session, {**agent_data, "district": "Thane"})
    assert a1 is not None and a2 is not None and a1.id == a2.id

    resp = client.get("/api/agents?q=Test")
    assert resp.status_code == 200
    assert resp.json()["total"] == 1
    assert resp.json()["items"][0]["district"] == "Thane"


def test_verify_endpoint_rejects_non_waiting_job(client, db_session):
    with patch("app.api.routes.schedule_automation_job"):
        created = client.post("/api/search", json={"category": "PROJECT", "project_name": "X"}).json()
    resp = client.post(f"/api/jobs/{created['job_id']}/verify", json={"action": "skip"})
    assert resp.status_code == 409

    # Missing job returns 404
    assert client.get("/api/jobs/non-existent").status_code == 404


def test_overview_metrics(client, db_session):
    upsert_project(db_session, {"registration_number": "P50000000001", "name": "Alpha"})
    with patch("app.api.routes.schedule_automation_job"):
        client.post("/api/search", json={"category": "PROJECT", "project_name": "Alpha"})

    overview = client.get("/api/overview")
    assert overview.status_code == 200
    data = overview.json()
    assert data["total_searches"] == 1
    assert data["pending_searches"] == 1
    assert data["total_projects"] == 1


@pytest.mark.asyncio
async def test_document_downloader_deduplicates_and_blocks_restricted(db_session, client, tmp_path):
    project = upsert_project(db_session, {"registration_number": "P52100000099", "name": "Doc Test"})
    assert project is not None

    pdf_bytes = b"%PDF-1.4\n%mock pdf content\n"

    def handler(request: httpx.Request) -> httpx.Response:
        if "forbidden.pdf" in str(request.url):
            return httpx.Response(403, text="Forbidden")
        if "captcha.pdf" in str(request.url):
            return httpx.Response(
                200,
                headers={"content-type": "text/html"},
                text="<html><body>Enter the CAPTCHA to continue</body></html>",
            )
        return httpx.Response(200, headers={"content-type": "application/pdf"}, content=pdf_bytes)

    transport = httpx.MockTransport(handler)
    downloader = DocumentDownloader(storage_root=tmp_path)
    async with httpx.AsyncClient(transport=transport) as http_client:
        d1 = await downloader.download_project_document(
            db_session,
            project,
            source_url="https://example.gov.in/cert.pdf",
            document_name="Registration Certificate",
            document_category="Certificate",
            client=http_client,
        )
        assert d1.download_status == DownloadStatus.DOWNLOADED
        assert d1.file_size_bytes == len(pdf_bytes)

        # Re-downloading same URL skips safely without duplicating rows
        d2 = await downloader.download_project_document(
            db_session,
            project,
            source_url="https://example.gov.in/cert.pdf",
            document_name="Registration Certificate",
            document_category="Certificate",
            client=http_client,
        )
        assert d2.id == d1.id
        assert len(db_session.scalars(select(ProjectDocument)).all()) == 1

        d_forbidden = await downloader.download_project_document(
            db_session,
            project,
            source_url="https://example.gov.in/forbidden.pdf",
            document_name="Restricted",
            client=http_client,
        )
        assert d_forbidden.download_status == DownloadStatus.RESTRICTED

        d_captcha = await downloader.download_project_document(
            db_session,
            project,
            source_url="https://example.gov.in/captcha.pdf",
            document_name="Captcha Gated",
            client=http_client,
        )
        assert d_captcha.download_status == DownloadStatus.RESTRICTED

        # Confirm download history persisted in DB
        hist = client.get(f"/api/documents/{d1.id}/history")
        assert hist.status_code == 200
        assert len(hist.json()) == 1
        assert hist.json()[0]["status"] == "DOWNLOADED"
        assert hist.json()[0]["http_status_code"] == 200
