# Demo Video Recording Checklist

Use this checklist when recording your final submission walkthrough:

1. **System Health & Overview Dashboard (`/`)**
   - Show the Overview page with live database/Playwright health bar.
   - Highlight separate KPI counters: Total Searches, Completed, Pending, Processing, Failed, Awaiting Verification, Projects, Promoters, Agents, Documents.
2. **Project Search (`/search`)**
   - Select **Projects**, enter `Lodha`, Max Pages = `2`, click **Start MahaRERA Search**.
   - Show queued confirmation notice, live polling status (`PENDING` -> `PROCESSING` -> `COMPLETED`), and real-time Playwright logs.
3. **Promoter & Agent Searches (`/search`)**
   - Run a **Promoters** search (e.g. `Macrotech`, Max Pages = `1`).
   - Run an **Agents** search (Max Pages = `1`).
4. **Projects Listing & Filtering (`/projects`)**
   - Filter by district/promoter, sort columns, and demonstrate pagination.
5. **Project Detail Page (`/projects/[regNo]`)**
   - Show registration details, promoter info, Google Maps coordinates/link, architects, engineers, agents, building configuration, approvals, QPR, certificates, documents, and `"Not Available"` indicators for CAPTCHA-gated fields not yet fetched.
6. **Promoters & Agents Pages (`/promoters`, `/agents`)**
   - Click a promoter row to show associated projects in the side panel.
   - Filter agents by name/certificate number and district.
7. **CAPTCHA Verification Workflow (Compliant Pause & Resume)**
   - Run a project search with **Open individual detail pages** checked.
   - Show job pausing at `WAITING_FOR_VERIFICATION` with the captured CAPTCHA screenshot rendered inside the dashboard.
   - Demonstrate authorized manual entry **or** clicking **Skip Details** to preserve listing-level data.
8. **Documents & Download History (`/documents`)**
   - Filter documents by registration number / download status.
   - Click a document row to show SHA-256 hash and PostgreSQL-persisted download attempt history.
   - Download a locally stored file.
9. **Search History & Job Controls (`/history`)**
   - Show Job ID, status, record counts, execution duration, error/log viewer, **Cancel** button, and **Retry** button.
10. **PostgreSQL Persistence Proof**
    - Refresh the browser (or restart backend) and show persisted projects, promoters, agents, jobs, and logs still served from PostgreSQL.
