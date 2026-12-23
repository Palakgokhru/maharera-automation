"""Responsible CAPTCHA and manual verification detection (never bypasses)."""

from __future__ import annotations

import logging
from pathlib import Path

from playwright.async_api import Page

from app.core.config import get_settings

logger = logging.getLogger(__name__)


async def detect_captcha_challenge(page: Page) -> tuple[bool, str | None]:
    """Detect whether the current page presents a CAPTCHA or verification gate."""
    try:
        captcha_input = page.get_by_placeholder("Enter the CAPTCHA", exact=False)
        if await captcha_input.count() > 0 and await captcha_input.first.is_visible():
            return True, "MahaRERA alphanumeric CAPTCHA gate detected on project detail page"

        generic_input = page.locator(
            'input[name*="captcha" i], input[id*="captcha" i], input[placeholder*="captcha" i]'
        )
        if await generic_input.count() > 0 and await generic_input.first.is_visible():
            return True, "CAPTCHA input challenge detected"

        body_text = (await page.locator("body").inner_text(timeout=5000)).lower()
        if "enter the captcha" in body_text or "verify you are human" in body_text:
            return True, "Human verification prompt detected"

        return False, None
    except Exception as exc:
        logger.debug("CAPTCHA check warning: %s", exc)
        return False, None


async def capture_verification_screenshot(page: Page, job_id: str) -> str | None:
    """Save a screenshot of the paused verification page for authorized user inspection."""
    try:
        settings = get_settings()
        target = settings.verification_dir / f"{job_id}.png"
        await page.screenshot(path=str(target), full_page=False)
        return str(target)
    except Exception as exc:
        logger.warning("Failed to capture verification screenshot for job %s: %s", job_id, exc)
        return None
