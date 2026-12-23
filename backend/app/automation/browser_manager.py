"""Playwright browser session manager and authorized verification pause/resume registry."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Optional

from playwright.async_api import Browser, BrowserContext, Page, Playwright, async_playwright

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def is_playwright_installed() -> bool:
    try:
        import playwright.async_api  # noqa: F401
        return True
    except ImportError:
        return False


@dataclass
class VerificationSession:
    """Holds synchronization state for a job paused at WAITING_FOR_VERIFICATION."""

    job_id: str
    event: asyncio.Event = field(default_factory=asyncio.Event)
    action: str = "cancel"  # "submit" | "skip" | "cancel"
    captcha_text: Optional[str] = None


class VerificationRegistry:
    """In-memory registry for paused browser verification sessions (single-process MVP)."""

    def __init__(self) -> None:
        self._sessions: dict[str, VerificationSession] = {}

    def create(self, job_id: str) -> VerificationSession:
        session = VerificationSession(job_id=job_id)
        self._sessions[job_id] = session
        return session

    def get(self, job_id: str) -> VerificationSession | None:
        return self._sessions.get(job_id)

    def resolve(self, job_id: str, action: str, captcha_text: str | None = None) -> bool:
        session = self._sessions.get(job_id)
        if session is None:
            return False
        session.action = action
        session.captcha_text = captcha_text
        session.event.set()
        return True

    def remove(self, job_id: str) -> None:
        self._sessions.pop(job_id, None)


verification_registry = VerificationRegistry()


class BrowserSession:
    """Async context manager managing Chromium lifecycle, timeouts, and clean teardown."""

    def __init__(self, headless: bool | None = None) -> None:
        settings = get_settings()
        self.headless = settings.playwright_headless if headless is None else headless
        self.timeout_ms = settings.playwright_timeout_ms
        self.nav_timeout_ms = settings.playwright_nav_timeout_ms
        self._pw: Playwright | None = None
        self.browser: Browser | None = None
        self.context: BrowserContext | None = None
        self.page: Page | None = None

    async def __aenter__(self) -> "BrowserSession":
        self._pw = await async_playwright().start()
        self.browser = await self._pw.chromium.launch(
            headless=self.headless,
            args=["--disable-dev-shm-usage", "--no-sandbox"],
        )
        self.context = await self.browser.new_context(
            viewport={"width": 1366, "height": 900},
            accept_downloads=True,
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
        )
        self.context.set_default_timeout(self.timeout_ms)
        self.context.set_default_navigation_timeout(self.nav_timeout_ms)
        self.page = await self.context.new_page()
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        try:
            if self.context is not None:
                await self.context.close()
        except Exception as err:
            logger.debug("Error closing Playwright context: %s", err)
        try:
            if self.browser is not None:
                await self.browser.close()
        except Exception as err:
            logger.debug("Error closing Playwright browser: %s", err)
        try:
            if self._pw is not None:
                await self._pw.stop()
        except Exception as err:
            logger.debug("Error stopping Playwright driver: %s", err)
