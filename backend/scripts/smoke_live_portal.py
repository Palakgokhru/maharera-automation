"""Live smoke test against official MahaRERA public search pages (no CAPTCHA bypass)."""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.automation.agent import MahaRERAAutomationAgent
from app.models import SearchCategory


async def main() -> None:
    agent = MahaRERAAutomationAgent(headless=True)

    print("=== LIVE TEST 1: Projects search ('Lodha', 1 page) ===")
    proj_res = await agent.execute_search(
        job_id="smoke-proj-1",
        category=SearchCategory.PROJECT,
        params={"project_name": "Lodha", "state": "MAHARASHTRA", "project_type": "Registered Projects"},
        max_pages=1,
        fetch_details=False,
    )
    print(f"Pages scraped: {proj_res.pages_scraped}, Total reported: {proj_res.total_results_reported}, Extracted: {len(proj_res.records)}")
    for r in proj_res.records[:3]:
        summary = {k: r.get(k) for k in ("registration_number", "name", "promoter_name", "district", "pincode", "state", "last_modified_on_portal", "detail_url", "latitude", "longitude")}
        print(json.dumps(summary, indent=2))

    print("\n=== LIVE TEST 2: Agents search (1 page) ===")
    agent_res = await agent.execute_search(
        job_id="smoke-agent-1",
        category=SearchCategory.AGENT,
        params={"state": "MAHARASHTRA"},
        max_pages=1,
        fetch_details=False,
    )
    print(f"Pages scraped: {agent_res.pages_scraped}, Total reported: {agent_res.total_results_reported}, Extracted: {len(agent_res.records)}")
    for r in agent_res.records[:3]:
        summary = {k: r.get(k) for k in ("registration_number", "name", "portal_detail_id", "detail_url", "application_url")}
        print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
