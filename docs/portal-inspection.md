# Verified MahaRERA Portal Inspection Report

Inspected live on **2026-12-23** via browser navigation against:
- `https://maharera.maharashtra.gov.in/` (redirects to `https://www.maharera.maharashtra.gov.in/`)
- `https://maharerait.maharashtra.gov.in/public/project/view/1629`

No CAPTCHAs were solved or bypassed; inspection paused at the CAPTCHA gate on the project detail route.

## 1. Search Sections Discovered

| Category | URL | CAPTCHA on Search Page? | Result Layout |
| --- | --- | --- | --- |
| Registered / Revoked Projects | `https://www.maharera.maharashtra.gov.in/projects-search-result` | **No** | Cards (10 per page) |
| Promoters (standalone route) | `https://www.maharera.maharashtra.gov.in/promoters-search-result` | **No** | Project-level cards (10 per page) |
| Real Estate Agents | `https://www.maharera.maharashtra.gov.in/agents-search-result` | **No** | 6-column HTML table (10 per page) |

Homepage also has a tabbed quick-search widget ("Search for MahaRERA Information") with tabs: Projects, Promoters, Real Estate Agent, Complaints, plus `View Projects on Map` (`/map-projects-search-result`).

## 2. Projects Search Form (`/projects-search-result`)

- Radio buttons (`name="project_type"`): `Registered Projects` (default), `Revoked Projects`
- Text input (`name="project_name"`): placeholder `Project Name/ MahaRERA Registration Number`
- Text input (`name="project_location"`): placeholder `Pincode`
- Text input (`name="project_completion_date"`): placeholder `Completion Date`
- Dropdown (`name="project_state"`): 36 options, default `MAHARASHTRA`
- Dropdown (`name="project_district"`): 38 options, default `District` (e.g., `Pune`, `Thane`, `Mumbai Suburban`, `Mumbai City`, `Raigarh`, `Nagpur`, `Nashik`, `Palghar`, `DHARASHIV`)
- Buttons: `Search`, `Reset`, `Back` (`/`)
- Note: No separate project type, status dropdown, or locality textbox exists on the search form itself.

### Verified Search Results (`"Lodha"`)
- Returned **132 results across 14 pages** (default unfiltered load: 49,810 results / 4,981 pages).
- Each card contains:
  - Registration Number (e.g., `# P52100011522`)
  - Project Name (e.g., `LODHA BELMONDO ASHBRIDGE D, E`)
  - Promoter Name (e.g., `Macrotech Developers Limited`)
  - Location / Taluka link (Google Maps search link with coordinates) + `Find Route` link
  - `State`, `Pincode`, `District`, `Last Modified` date
  - `Certificate` -> `View Certificate` (`#` placeholder on card in initial snapshot)
  - `Extension Certificate` -> `N/A` or `View Extension Certificate`
  - `Application` links:
    - `View Details` -> `https://maharerait.maharashtra.gov.in/public/project/view/<id>`
    - `View Original Application` -> `https://maharerait.maharashtra.gov.in/public/project/view/<id>?isOriginal=true`
    - `View QR` -> `https://maharerait.maharashtra.gov.in/project/view/<id>`
- Pagination: `Pages X of Y`, next-page arrow (`>`), and `Go to page:` dropdown.

## 3. Promoters Search Form (`/promoters-search-result`)

- Text input (`name="promoters_name"`): placeholder `Promoter Name/ Project Registration Number`
- Text input (`name="promoter_location"`): placeholder `Pincode`
- State dropdown (36 options, default `MAHARASHTRA`)
- District dropdown (38 options)
- Buttons: `Search`, `Reset`, `Back`
- Returns **project-level cards** (49,690 unfiltered across 4,969 pages) with Registration Number, Project Name, Promoter Name, Location/Google Maps links, State, Pincode, District, Last Modified, Extension Certificate, `View Details`, `View Original Application`.

## 4. Real Estate Agents Search Form (`/agents-search-result`)

- Text input (`name="agent_name"`): placeholder `Agent Name/ Agent Registration Number`
- Text input (`name="agent_location"`): placeholder `Pincode`
- Dropdown (`name="agent_state"`): 36 options, default `MAHARASHTRA`
- Dropdown (`name="agent_district"`): 38 options
- Buttons: `Search`, `Reset`, `Back`
- Results: **6-column HTML table** (`61,250` unfiltered across `6,125` pages):
  1. `Sr. No`
  2. `Agent Name`
  3. `Certificate No.`
  4. `View Details` (`https://maharerait.maharashtra.gov.in/agent/view/<id>`)
  5. `View Application` (`https://maharerait.maharashtra.gov.in/agent/view/<id>?isOriginal=true`)
  6. `View Certificate` (`View Agent`)

## 5. CAPTCHA & Performance Observations

- **CAPTCHA Gate on Project Detail Pages**: Navigating to `https://maharerait.maharashtra.gov.in/public/project/view/1629` shows a **6-character alphanumeric CAPTCHA** (`placeholder="Enter the CAPTCHA"`, refresh icon `↻`, `Submit` button) before revealing full project details, promoter address, architect/engineer, building configuration, approvals, certificates, or downloadable documents.
  - This application **must NOT** attempt to solve or bypass this CAPTCHA. When triggered during detail extraction, the Playwright session pauses and the job transitions to `WAITING_FOR_VERIFICATION`, allowing an authorized user to complete verification manually.
- **Slow Loading**: Pages on `www.maharera.maharashtra.gov.in` commonly take **10–30 seconds** to load. Playwright must use 45–60s navigation/selector timeouts and explicit waits rather than arbitrary `sleep()`.
- **Non-fatal asset error**: `themes/maharera/images/right-arrow.png` returned HTTP 404.
- **TLS / Popups**: None encountered during inspection.
