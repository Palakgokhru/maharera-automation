"""Playwright automation agent built against verified MahaRERA portal DOM."""

from __future__ import annotations

import asyncio
import logging
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from playwright.async_api import Page

from app.automation.browser_manager import BrowserSession, verification_registry
from app.automation.captcha_handler import (
    capture_verification_screenshot,
    detect_captcha_challenge,
)
from app.automation.detail_extractor import extract_project_details_from_page
from app.automation.parsers import (
    extract_page_info,
    extract_total_results,
    parse_agent_row_dict,
    parse_project_card_dict,
)
from app.core.config import get_settings
from app.models import SearchCategory

logger = logging.getLogger(__name__)

LogCallback = Callable[[str, str, str, dict | None], Awaitable[None]]
VerificationPauseCallback = Callable[[str, str, str | None], Awaitable[None]]
VerificationResumeCallback = Callable[[], Awaitable[None]]


@dataclass
class AutomationResult:
    category: SearchCategory
    records: list[dict[str, Any]] = field(default_factory=list)
    pages_scraped: int = 0
    total_results_reported: int | None = None
    cookies: dict[str, str] = field(default_factory=dict)
    verification_skipped: bool = False


class MahaRERAAutomationAgent:
    """Drives the official MahaRERA public search pages with explicit waits and robust locators."""

    def __init__(
        self,
        *,
        base_url: str | None = None,
        headless: bool | None = None,
        verification_timeout_seconds: int | None = None,
    ) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.maharera_base_url).rstrip("/")
        self.headless = settings.playwright_headless if headless is None else headless
        self.verification_timeout_seconds = (
            verification_timeout_seconds or settings.verification_timeout_seconds
        )

    async def execute_search(
        self,
        *,
        job_id: str,
        category: SearchCategory,
        params: dict[str, Any],
        max_pages: int = 1,
        fetch_details: bool = False,
        on_log: LogCallback | None = None,
        on_verification_pause: VerificationPauseCallback | None = None,
        on_verification_resume: VerificationResumeCallback | None = None,
    ) -> AutomationResult:
        async def log(stage: str, message: str, level: str = "INFO", meta: dict | None = None) -> None:
            logger.log(getattr(logging, level, logging.INFO), "[%s] %s: %s", job_id, stage, message)
            if on_log is not None:
                await on_log(stage, message, level, meta)

        result = AutomationResult(category=category)

        async with BrowserSession(headless=self.headless) as session:
            page = session.page
            assert page is not None

            if category == SearchCategory.PROJECT:
                await self._run_project_search(page, params, max_pages, result, log)
            elif category == SearchCategory.PROMOTER:
                await self._run_promoter_search(page, params, max_pages, result, log)
            elif category == SearchCategory.AGENT:
                await self._run_agent_search(page, params, max_pages, result, log)
            else:
                raise ValueError(f"Unsupported search category: {category}")

            if fetch_details and category in (SearchCategory.PROJECT, SearchCategory.PROMOTER):
                await self._fetch_project_details_with_verification(
                    page=page,
                    job_id=job_id,
                    result=result,
                    log=log,
                    on_verification_pause=on_verification_pause,
                    on_verification_resume=on_verification_resume,
                )

            try:
                raw_cookies = await session.context.cookies() if session.context else []
                result.cookies = {c["name"]: c["value"] for c in raw_cookies}
            except Exception:
                result.cookies = {}

        return result

    async def _run_project_search(
        self,
        page: Page,
        params: dict[str, Any],
        max_pages: int,
        result: AutomationResult,
        log: LogCallback,
    ) -> None:
        url = f"{self.base_url}/projects-search-result"
        await log("navigation", f"Opening MahaRERA projects search: {url}")
        await self._goto_with_retry(page, url, 'input[name="project_name"]', log)

        project_type = (
            params.get("project_type")
            or ("Revoked Projects" if "revoked" in (params.get("project_status") or "").lower() else "Registered Projects")
        ).strip()
        if "revoked" in project_type.lower() or "revoked" in (params.get("project_status") or "").lower():
            project_type = "Revoked Projects"
            revoked_radio = page.get_by_label("Revoked Projects", exact=False)
            if await revoked_radio.count() > 0:
                await revoked_radio.first.check()
        else:
            reg_radio = page.get_by_label("Registered Projects", exact=False)
            if await reg_radio.count() > 0:
                await reg_radio.first.check()

        query_term = params.get("registration_number") or params.get("project_name")
        if query_term:
            await page.locator('input[name="project_name"]').fill(str(query_term))

        pincode = params.get("pincode") or params.get("location")
        if pincode:
            await page.locator('input[name="project_location"]').fill(str(pincode))

        completion_date = params.get("completion_date")
        if completion_date:
            await page.locator('input[name="project_completion_date"]').fill(str(completion_date))

        state = params.get("state") or "MAHARASHTRA"
        await self._select_option_if_available(page, 'select[name="project_state"]', state)

        district = params.get("district")
        if district:
            await self._select_option_if_available(page, 'select[name="project_district"]', district)

        await log("search", "Submitting project search form", meta={"query": query_term, "district": district})
        await self._submit_search_form(page, 'input[name="project_name"]')

        await self._extract_card_pages(
            page=page,
            max_pages=max_pages,
            result=result,
            project_type_label=project_type,
            log=log,
        )

    async def _run_promoter_search(
        self,
        page: Page,
        params: dict[str, Any],
        max_pages: int,
        result: AutomationResult,
        log: LogCallback,
    ) -> None:
        url = f"{self.base_url}/promoters-search-result"
        await log("navigation", f"Opening MahaRERA promoters search: {url}")
        await self._goto_with_retry(page, url, 'input[name="promoters_name"]', log)

        query_term = params.get("promoter_name") or params.get("registration_number")
        if query_term:
            await page.locator('input[name="promoters_name"]').fill(str(query_term))

        pincode = params.get("pincode") or params.get("location")
        if pincode:
            await page.locator('input[name="promoter_location"]').fill(str(pincode))

        state = params.get("state") or "MAHARASHTRA"
        await self._select_option_if_available(page, 'select[name="project_state"], select[name*="state" i]', state)

        district = params.get("district")
        if district:
            await self._select_option_if_available(page, 'select[name="project_district"], select[name*="district" i]', district)

        await log("search", "Submitting promoter search form", meta={"query": query_term, "district": district})
        await self._submit_search_form(page, 'input[name="promoters_name"]')

        await self._extract_card_pages(
            page=page,
            max_pages=max_pages,
            result=result,
            project_type_label="Registered Projects",
            log=log,
        )

    async def _run_agent_search(
        self,
        page: Page,
        params: dict[str, Any],
        max_pages: int,
        result: AutomationResult,
        log: LogCallback,
    ) -> None:
        url = f"{self.base_url}/agents-search-result"
        await log("navigation", f"Opening MahaRERA agents search: {url}")
        await self._goto_with_retry(page, url, 'input[name="agent_name"]', log)

        query_term = params.get("agent_registration_number") or params.get("agent_name")
        if query_term:
            await page.locator('input[name="agent_name"]').fill(str(query_term))

        pincode = params.get("pincode") or params.get("location")
        if pincode:
            await page.locator('input[name="agent_location"]').fill(str(pincode))

        state = params.get("state") or "MAHARASHTRA"
        await self._select_option_if_available(page, 'select[name="agent_state"]', state)

        district = params.get("district")
        if district:
            await self._select_option_if_available(page, 'select[name="agent_district"]', district)

        await log("search", "Submitting agent search form", meta={"query": query_term, "district": district})
        await self._submit_search_form(page, 'input[name="agent_name"]')

        seen_regs: set[str] = set()
        for page_num in range(1, max_pages + 1):
            body_text = await page.locator("body").inner_text()
            if result.total_results_reported is None:
                result.total_results_reported = extract_total_results(body_text)
            curr_page, total_pages = extract_page_info(body_text)

            rows_locator = page.locator("table tbody tr")
            if await rows_locator.count() == 0:
                if "no record" in body_text.lower() or "0 result" in body_text.lower() or result.total_results_reported == 0:
                    await log("extract", "No matching agent records found on portal")
                    result.pages_scraped += 1
                    break
                try:
                    await rows_locator.first.wait_for(state="attached", timeout=15000)
                except Exception:
                    await log("extract", "Agent result table did not contain rows", "WARNING")
                    result.pages_scraped += 1
                    break

            raw_rows: list[dict[str, Any]] = await page.evaluate(
                """() => {
                    const table = document.querySelector('table');
                    if (!table) return [];
                    return Array.from(table.querySelectorAll('tbody tr, tr')).map((tr) => ({
                        cells: Array.from(tr.querySelectorAll('td')).map((td) => (td.innerText || '').trim()),
                        links: Array.from(tr.querySelectorAll('a[href]')).map((a) => ({
                            text: (a.innerText || a.getAttribute('title') || '').trim(),
                            href: a.getAttribute('href') || ''
                        }))
                    }));
                }"""
            )
            page_added = 0
            for raw_row in raw_rows:
                parsed = parse_agent_row_dict(
                    cells=raw_row["cells"],
                    links=raw_row["links"],
                    base_url=page.url,
                )
                if not parsed or parsed["registration_number"] in seen_regs:
                    continue
                seen_regs.add(parsed["registration_number"])
                parsed["state"] = params.get("state") or "MAHARASHTRA"
                parsed["district"] = params.get("district")
                parsed["pincode"] = params.get("pincode")
                result.records.append(parsed)
                page_added += 1

            result.pages_scraped += 1
            await log(
                "extract",
                f"Extracted {page_added} agent rows from page {curr_page or page_num} of {total_pages or '?'}",
            )
            if page_num >= max_pages:
                break
            if total_pages and (curr_page or page_num) >= total_pages:
                break
            if not await self._go_to_next_page(page, current_page=curr_page or page_num):
                break

    async def _extract_card_pages(
        self,
        *,
        page: Page,
        max_pages: int,
        result: AutomationResult,
        project_type_label: str,
        log: LogCallback,
    ) -> None:
        seen_regs: set[str] = set()
        for page_num in range(1, max_pages + 1):
            body_text = await page.locator("body").inner_text()
            if result.total_results_reported is None:
                result.total_results_reported = extract_total_results(body_text)
            curr_page, total_pages = extract_page_info(body_text)

            raw_cards = await self._collect_result_cards(page)
            page_added = 0
            for card in raw_cards:
                parsed = parse_project_card_dict(
                    card_text=card["text"],
                    links=card["links"],
                    base_url=page.url,
                    project_type_label=project_type_label,
                )
                if not parsed or parsed["registration_number"] in seen_regs:
                    continue
                seen_regs.add(parsed["registration_number"])
                result.records.append(parsed)
                page_added += 1

            result.pages_scraped += 1
            await log(
                "extract",
                f"Extracted {page_added} project cards from page {curr_page or page_num} of {total_pages or '?'}",
                meta={"total_reported": result.total_results_reported},
            )

            if page_num >= max_pages:
                break
            if total_pages and (curr_page or page_num) >= total_pages:
                break
            if not await self._go_to_next_page(page, current_page=curr_page or page_num):
                break

    async def _collect_result_cards(self, page: Page) -> list[dict[str, Any]]:
        """Identify each result card container by anchoring on registration numbers (P/A...) and links."""
        return await page.evaluate(
            """() => {
                const regRegex = /\\b[PA]\\d{8,14}\\b/;
                const candidates = Array.from(document.querySelectorAll('div, article, li, section'))
                    .filter((el) => {
                        const txt = el.innerText || '';
                        if (!regRegex.test(txt)) return false;
                        // Keep reasonably sized individual cards (not whole page wrapper)
                        const regMatches = txt.match(/\\b[PA]\\d{8,14}\\b/g) || [];
                        const uniqueRegs = new Set(regMatches);
                        return uniqueRegs.size === 1 && txt.length >= 60 && txt.length <= 2200;
                    });

                // Prefer the outermost single-project container that holds the View Details link (or richest links)
                const byReg = new Map();
                for (const el of candidates) {
                    const m = (el.innerText || '').match(/\\b([PA]\\d{8,14})\\b/);
                    if (!m) continue;
                    const reg = m[1];
                    const links = Array.from(el.querySelectorAll('a[href]')).map((a) => ({
                        text: (a.innerText || a.getAttribute('title') || '').replace(/\\s+/g, ' ').trim(),
                        href: a.getAttribute('href') || ''
                    }));
                    const score = links.length * 10 + (el.innerText || '').length / 100;
                    const prev = byReg.get(reg);
                    if (!prev || score > prev.score) {
                        byReg.set(reg, { score, text: el.innerText || '', links });
                    }
                }
                return Array.from(byReg.values()).map(({ text, links }) => ({ text, links }));
            }"""
        )

    async def _goto_with_retry(
        self,
        page: Page,
        url: str,
        ready_selector: str,
        log: LogCallback,
        attempts: int = 2,
    ) -> None:
        last_exc: Exception | None = None
        for attempt in range(1, attempts + 1):
            try:
                await page.goto(url, wait_until="domcontentloaded")
                await page.locator(ready_selector).wait_for(state="visible")
                return
            except Exception as exc:
                last_exc = exc
                if attempt < attempts:
                    await log(
                        "navigation",
                        f"Attempt {attempt} timed out loading {url}; retrying ({exc})",
                        "WARNING",
                    )
        raise RuntimeError(
            f"Portal page did not load expected form ({ready_selector}) at {url}: {last_exc}"
        )

    async def _select_option_if_available(self, page: Page, selector: str, target_value: str) -> None:
        dropdown = page.locator(selector)
        if await dropdown.count() == 0:
            return
        select_el = dropdown.first
        options = await select_el.evaluate(
            """(el) => Array.from(el.options).map((o) => ({ value: o.value, label: o.text.trim() }))"""
        )
        wanted = target_value.strip().lower()
        for opt in options:
            if opt["label"].lower() == wanted or opt["value"].lower() == wanted:
                await select_el.select_option(value=opt["value"])
                return
        for opt in options:
            if wanted in opt["label"].lower():
                await select_el.select_option(value=opt["value"])
                return

    async def _submit_search_form(self, page: Page, fallback_input_selector: str) -> None:
        search_btn = page.get_by_role("button", name=re.compile(r"^search$", re.IGNORECASE))
        if await search_btn.count() > 0:
            try:
                async with page.expect_navigation(wait_until="domcontentloaded", timeout=60000):
                    await search_btn.first.click()
                return
            except Exception:
                # Some Drupal/AJAX forms update in-place without full navigation.
                await search_btn.first.click()
                await page.wait_for_load_state("networkidle", timeout=30000)
                return

        submit_input = page.locator('input[type="submit"][value*="Search" i]')
        if await submit_input.count() > 0:
            async with page.expect_navigation(wait_until="domcontentloaded", timeout=60000):
                await submit_input.first.click()
            return

        await page.locator(fallback_input_selector).press("Enter")
        await page.wait_for_load_state("domcontentloaded", timeout=60000)

    async def _go_to_next_page(self, page: Page, current_page: int = 1) -> bool:
        from urllib.parse import urljoin

        next_page_num = current_page + 1
        selectors = [
            "a.next[href]",
            'a[rel="next"][href]',
            "li.next a[href]",
            'a[title*="Next" i][href]',
            f'a[href*="page={next_page_num}"]',
        ]
        for sel in selectors:
            loc = page.locator(sel)
            if await loc.count() > 0:
                href = await loc.first.get_attribute("href")
                if not href or href.strip() in ("", "#"):
                    continue
                next_url = urljoin(page.url, href.strip())
                if next_url == page.url:
                    continue
                await page.goto(next_url, wait_until="domcontentloaded", timeout=60000)
                return True

        link_loc = page.get_by_role("link", name=re.compile(r"^(next|>|»)$", re.IGNORECASE))
        if await link_loc.count() > 0 and await link_loc.first.is_visible():
            previous_url = page.url
            async with page.expect_navigation(wait_until="domcontentloaded", timeout=60000):
                await link_loc.first.click()
            return page.url != previous_url
        return False

    async def _fetch_project_details_with_verification(
        self,
        *,
        page: Page,
        job_id: str,
        result: AutomationResult,
        log: LogCallback,
        on_verification_pause: VerificationPauseCallback | None,
        on_verification_resume: VerificationResumeCallback | None,
    ) -> None:
        """Open individual project detail pages; pause compliantly if CAPTCHA appears."""
        for rec in result.records:
            detail_url = rec.get("detail_url")
            if not detail_url:
                continue

            await log("detail", f"Opening project details for {rec['registration_number']}: {detail_url}")
            try:
                await page.goto(detail_url, wait_until="domcontentloaded")
            except Exception as exc:
                await log("detail", f"Failed to load detail URL for {rec['registration_number']}: {exc}", "WARNING")
                continue

            has_captcha, reason = await detect_captcha_challenge(page)
            if has_captcha:
                screenshot_path = await capture_verification_screenshot(page, job_id)
                await log(
                    "verification",
                    reason or "Manual verification required on project detail page",
                    "WARNING",
                    {"url": detail_url, "screenshot": screenshot_path},
                )
                session = verification_registry.create(job_id)
                if on_verification_pause is not None:
                    await on_verification_pause(
                        reason or "CAPTCHA verification required",
                        detail_url,
                        screenshot_path,
                    )

                try:
                    await asyncio.wait_for(
                        session.event.wait(), timeout=self.verification_timeout_seconds
                    )
                except asyncio.TimeoutError:
                    verification_registry.remove(job_id)
                    result.verification_skipped = True
                    await log(
                        "verification",
                        "Verification timed out; skipping remaining CAPTCHA-gated detail pages and preserving listing data",
                        "WARNING",
                    )
                    return

                action = session.action
                captcha_text = session.captcha_text
                verification_registry.remove(job_id)

                if action in ("skip", "cancel"):
                    result.verification_skipped = True
                    await log("verification", f"User chose to {action} detail verification; preserving listing data")
                    if on_verification_resume is not None:
                        await on_verification_resume()
                    return

                if captcha_text:
                    captcha_input = page.locator(
                        'input[placeholder*="CAPTCHA" i], input[name*="captcha" i], input[id*="captcha" i]'
                    ).first
                    await captcha_input.fill(captcha_text)
                    submit_btn = page.get_by_role("button", name=re.compile(r"^submit$", re.IGNORECASE)).first
                    await submit_btn.click()
                    await page.wait_for_load_state("domcontentloaded", timeout=30000)

                if on_verification_resume is not None:
                    await on_verification_resume()

                still_captcha, _ = await detect_captcha_challenge(page)
                if still_captcha:
                    await log(
                        "verification",
                        "CAPTCHA gate remained active after submission; keeping listing-level data for this project",
                        "WARNING",
                    )
                    continue

            try:
                details = await extract_project_details_from_page(page, page.url)
                rec.update(details)
                await log(
                    "detail",
                    f"Extracted detail sections and {len(details.get('documents', []))} document links for {rec['registration_number']}",
                )
            except Exception as exc:
                await log(
                    "detail",
                    f"Detail parsing error for {rec['registration_number']}: {exc}",
                    "WARNING",
                )
