# Deployment Guide & Hosting Limitations

## Recommended Architecture

| Layer | Recommended Service | Notes |
| --- | --- | --- |
| Frontend (`frontend/`) | **Vercel** or **Netlify** | Set `NEXT_PUBLIC_API_BASE_URL` to your deployed FastAPI HTTPS origin. |
| Backend + Playwright (`backend/`) | **Render (Docker)**, **Railway**, **Fly.io**, or **AWS EC2 / DigitalOcean Droplet** | Requires Chromium system libraries and sufficient RAM (>= 1 GB recommended for Chromium + FastAPI). |
| PostgreSQL | **Neon**, **Supabase**, **RDS**, or managed Postgres | Set `DATABASE_URL` using `postgresql+psycopg://...` and run `alembic upgrade head`. |
| Document Storage | Persistent volume (Docker/EC2/Fly Volume) or S3-compatible bucket | Local `storage/documents/` does not persist across ephemeral container restarts. |

## Important Free-Tier Limitations

1. **Browser Automation (Playwright / Chromium)**:
   - Serverless platforms (Vercel Functions, AWS Lambda free tiers, Netlify Functions) cannot reliably run long-lived Chromium sessions (cold starts, binary size limits, 10–60s execution timeouts).
   - Free PaaS containers (e.g., 512 MB RAM) often OOM when Chromium opens heavy government portal pages; 1 GB+ RAM is strongly recommended.
2. **In-Memory Verification Pause Registry**:
   - The MVP `VerificationRegistry` holds paused `WAITING_FOR_VERIFICATION` Playwright browser sessions in a single FastAPI worker process. Run with `--workers 1` for MVP verification pause/resume, or move jobs to Celery/RQ + Redis with sticky session routing in production.
3. **Persistent File Storage**:
   - Free container tiers typically use ephemeral filesystems that wipe `storage/documents/` and `storage/verification/` on redeploy or sleep. Mount a persistent disk or swap `DocumentDownloader` to store files in S3/R2 while keeping metadata in PostgreSQL.
4. **PostgreSQL Availability & Sleeping Databases**:
   - Free managed Postgres tiers may pause after inactivity, causing brief initial connection errors until woken. Connection pooling with `pool_pre_ping=True` is already enabled in `app/database/session.py`.
5. **MahaRERA Portal Rate & Availability**:
   - Pages on `www.maharera.maharashtra.gov.in` commonly take 10–30 seconds to load. Keep `MAX_RESULT_PAGES` conservative (1–3 pages) and avoid aggressive concurrent scraping.

## Production Checklist
- Use a strong `POSTGRES_PASSWORD` and HTTPS for all origins.
- Set `CORS_ORIGINS` to your exact frontend domain (no wildcard `*`).
- Run `alembic upgrade head` before starting `uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1`.
- Back up PostgreSQL and document storage regularly.
