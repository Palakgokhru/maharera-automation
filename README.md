# MahaRERA Automation Bot Agent

Full-stack application for searching publicly available real estate project, promoter, and agent registration data from the official Maharashtra Real Estate Regulatory Authority portal ([maharera.maharashtra.gov.in](https://maharera.maharashtra.gov.in/)), storing normalized records in PostgreSQL, managing compliant document downloads, and monitoring jobs through a Next.js dashboard.

## Architecture

```text
maharera-automation/
├── frontend/                   # Next.js (App Router), TypeScript, Tailwind CSS
│   └── src/
│       ├── app/                # Overview, Search, Projects, Project Detail, Promoters, Agents, Documents, History
│       ├── components/         # AppShell, StatusBadge
│       └── lib/api.ts          # Typed REST client
├── backend/
│   ├── alembic/                # Alembic migrations (0001_initial_schema)
│   ├── app/
│   │   ├── api/routes.py       # FastAPI REST endpoints
│   │   ├── automation/         # Playwright session manager, parsers, CAPTCHA detector, detail extractor, agent
│   │   ├── core/               # Settings (pydantic-settings) and logging
│   │   ├── database/           # SQLAlchemy 2.0 base & session management
│   │   ├── models/             # 11 normalized ORM models
│   │   ├── schemas/            # Pydantic request/response contracts
│   │   ├── services/           # Persistence upserts, document downloader, background job runner
│   │   └── utils/              # Safe filename & SHA-256 helpers
│   ├── scripts/                # Live MahaRERA portal smoke test
│   └── tests/                  # Pytest unit, API, downloader, and Playwright fixture tests
├── storage/
│   ├── documents/              # Downloaded public documents (never stored as DB blobs)
│   └── verification/           # Temporary screenshots for WAITING_FOR_VERIFICATION jobs
├── docs/
│   ├── portal-inspection.md    # Verified live MahaRERA DOM & CAPTCHA findings
│   └── deployment.md           # Hosting guide & free-tier limitations
├── docker-compose.yml          # Local PostgreSQL 16 service
└── .env.example                # Environment variable template
```

## Verified Portal Behavior & Compliant CAPTCHA Handling

Based on live inspection (see [docs/portal-inspection.md](docs/portal-inspection.md)):
- **Project Search** (`/projects-search-result`), **Promoter Search** (`/promoters-search-result`), and **Agent Search** (`/agents-search-result`) on `www.maharera.maharashtra.gov.in` are publicly accessible **without CAPTCHA**.
- **Individual project detail pages** on `maharerait.maharashtra.gov.in/public/project/view/<id>` require passing a **6-character alphanumeric CAPTCHA**.
- This agent **never solves or bypasses CAPTCHAs**. When `fetch_details=true` encounters a CAPTCHA gate, it pauses the Playwright browser session, sets the job status to `WAITING_FOR_VERIFICATION`, captures a screenshot under `storage/verification/`, and waits for an authorized user to submit the CAPTCHA text or skip/cancel via the dashboard (`POST /api/jobs/{job_id}/verify`).

## Quick Start

### 1. Environment Variables
Copy `.env.example` to `.env` and update `POSTGRES_PASSWORD` / `DATABASE_URL`:
```powershell
Copy-Item .env.example .env
```
Create `frontend/.env.local`:
```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

### 2. PostgreSQL (Docker)
Start Docker Desktop, then launch PostgreSQL 16:
```powershell
docker compose up -d postgres
```
Run Alembic migrations:
```powershell
cd backend
python -m alembic upgrade head
```

### 3. Backend (FastAPI + Playwright)
```powershell
cd backend
python -m pip install -r requirements.txt
python -m playwright install chromium
python -m uvicorn app.main:app --reload --port 8000
```
API docs are available at `http://localhost:8000/docs`.

### 4. Frontend (Next.js)
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000`.

## Key API Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/api/health` | Database connectivity & Playwright availability |
| `GET` | `/api/overview` | Dashboard KPI counters & recent jobs |
| `POST` | `/api/search` | Validate request, queue background Playwright job, return `job_id` (`202`) |
| `GET` | `/api/jobs` | Paginated search job history |
| `GET` | `/api/jobs/{job_id}` | Job status, duration, metrics, verification state, execution logs |
| `POST` | `/api/jobs/{job_id}/cancel` | Cancel a pending, processing, or waiting verification job |
| `POST` | `/api/jobs/{job_id}/retry` | Queue a retry job for a failed or cancelled search |
| `POST` | `/api/jobs/{job_id}/verify` | Resume paused verification job (`submit`, `skip`, or `cancel`) |
| `GET` | `/api/jobs/{job_id}/verification-screenshot` | Serve paused CAPTCHA screenshot safely |
| `GET` | `/api/projects` | Filterable (search, district, promoter, status), sortable, paginated project records |
| `GET` | `/api/projects/{registration_number}` | Full project detail including promoter, agents, architects, engineers, buildings, approvals, QPR, documents |
| `GET` | `/api/promoters` | Stored promoters with linked project counts |
| `GET` | `/api/promoters/{promoter_id}` | Promoter detail with associated project list |
| `GET` | `/api/agents` | Stored real estate agent records (filterable by name/cert and district) |
| `GET` | `/api/documents` | Tracked document metadata & download statuses |
| `GET` | `/api/documents/{document_id}` | Document metadata, download history, and file URL |
| `GET` | `/api/documents/{document_id}/history` | Chronological PostgreSQL download attempt history |
| `GET` | `/api/documents/{document_id}/file` | Download stored local file (path-traversal protected, `nosniff`) |

- **docs/portal-inspection.md** — Verified live MahaRERA DOM & CAPTCHA findings
- **docs/deployment.md** — Hosting guide, Dockerfiles & free-tier limitations
- **docs/demo-checklist.md** — Step-by-step recording checklist for final demo video

## Testing

```powershell
# Backend unit, API, downloader & Playwright fixture tests
cd backend
python -m pytest -v

# Verify PostgreSQL DDL generation from Alembic migrations
python -m alembic upgrade head --sql

# Optional live MahaRERA smoke test (requires internet access)
python scripts/smoke_live_portal.py

# Frontend build & smoke tests
cd ../frontend
npm run build
npm test
```

## Security Notes
- Never commit `.env`, `frontend/.env.local`, database credentials, or downloaded sensitive documents.
- `CORS_ORIGINS` is explicitly configured via environment variables.
- File serving validates paths resolve strictly inside `storage/documents` and `storage/verification`.
