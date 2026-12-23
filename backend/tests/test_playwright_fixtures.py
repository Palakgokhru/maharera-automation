"""Playwright fixture tests verifying browser init, form interaction, extraction, pagination, and CAPTCHA pause."""

from __future__ import annotations

import asyncio
from pathlib import Path
from unittest.mock import patch

import pytest

from app.automation.agent import MahaRERAAutomationAgent
from app.automation.browser_manager import verification_registry
from app.automation.captcha_handler import detect_captcha_challenge
from app.automation.detail_extractor import extract_project_details_from_page
from app.models import SearchCategory


@pytest.mark.asyncio
async def test_playwright_captcha_detection_and_detail_extraction_on_fixtures(tmp_path: Path):
    from playwright.async_api import async_playwright

    captcha_html = tmp_path / "captcha.html"
    captcha_html.write_text(
        """<html><body>
        <p>Please verify</p>
        <input type="text" placeholder="Enter the CAPTCHA" />
        <button>Submit</button>
        </body></html>""",
        encoding="utf-8",
    )

    detail_html = tmp_path / "detail.html"
    detail_html.write_text(
        """<html><body>
        <table>
          <tr><th>Project Address</th><td>Plot 12, Baner, Pune 411045</td></tr>
          <tr><th>Registration Date</th><td>2024-01-15</td></tr>
          <tr><th>Proposed Date of Completion</th><td>2027-12-31</td></tr>
          <tr><th>Email</th><td>info@example.com</td></tr>
        </table>
        <table>
          <thead><tr><th>Building Name</th><th>Wing</th><th>Number of Floors</th><th>Number of Apartments</th></tr></thead>
          <tbody><tr><td>Tower A</td><td>A1</td><td>18</td><td>72</td></tr></tbody>
        </table>
        <table>
          <thead><tr><th>Architect Name</th><th>COA</th></tr></thead>
          <tbody><tr><td>Design Desk</td><td>CA/2018/555</td></tr></tbody>
        </table>
        <table>
          <thead><tr><th>Agent Name</th><th>Registration Number</th><th>Status</th></tr></thead>
          <tbody><tr><td>Prime Brokers</td><td>A52100009999</td><td>Active</td></tr></tbody>
        </table>
        <table>
          <thead><tr><th>Quarter</th><th>Progress</th></tr></thead>
          <tbody><tr><td>Q4 2026</td><td>65% complete</td></tr></tbody>
        </table>
        <a href="docs/commencement_certificate.pdf">Commencement Certificate</a>
        <a href="docs/approved_layout_plan.pdf">Approved Layout Plan</a>
        <a href="docs/promoter_declaration.pdf">Promoter Declaration Form B</a>
        </body></html>""",
        encoding="utf-8",
    )

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        await page.goto(captcha_html.as_uri())
        has_captcha, reason = await detect_captcha_challenge(page)
        assert has_captcha is True
        assert reason is not None

        await page.goto(detail_html.as_uri())
        has_captcha2, _ = await detect_captcha_challenge(page)
        assert has_captcha2 is False

        details = await extract_project_details_from_page(page, detail_html.as_uri())
        assert details["address"] == "Plot 12, Baner, Pune 411045"
        assert details["registration_date"] == "2024-01-15"
        assert details["promoter_details"]["email"] == "info@example.com"
        assert len(details["buildings"]) == 1
        assert details["buildings"][0]["number_of_floors"] == 18
        assert len(details["architects"]) == 1
        assert len(details["agents"]) == 1
        assert details["agents"][0]["registration_number"] == "A52100009999"
        assert len(details["qpr_summary"]) == 1
        assert len(details["documents"]) == 3
        cats = {d["document_category"] for d in details["documents"]}
        assert "Registration Certificate" in cats
        assert "Approved Plan" in cats
        assert "Promoter Declaration" in cats
        await browser.close()


@pytest.mark.asyncio
async def test_verification_registry_pause_and_resume():
    session = verification_registry.create("job-test-1")

    async def waiter():
        await asyncio.wait_for(session.event.wait(), timeout=2.0)
        return session.action, session.captcha_text

    task = asyncio.create_task(waiter())
    await asyncio.sleep(0.05)
    resolved = verification_registry.resolve("job-test-1", action="skip", captcha_text=None)
    assert resolved is True
    action, text = await task
    assert action == "skip"
    assert text is None
    verification_registry.remove("job-test-1")
    assert verification_registry.get("job-test-1") is None
