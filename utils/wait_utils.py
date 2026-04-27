# ============================================================
# utils/wait_utils.py — Smart Wait Strategies
# Equivalent to WaitUtils.java in the Java framework
#
# WHY WAITS MATTER:
#   Modern SPAs (React, Vue, Angular) update the DOM asynchronously.
#   Hard sleeps (time.sleep) make tests slow AND brittle.
#   Smart waits poll until a condition is true or timeout hits.
#
# PLAYWRIGHT ADVANTAGE over Selenium:
#   - Built-in auto-waiting: locator.click() waits for visible+stable+enabled
#   - BUT we still need EXPLICIT waits for: network calls, animations,
#     custom spinners, API-driven content, and dynamic element appearance.
#
# USAGE:
#   from utils.wait_utils import WaitUtils
#   waits = WaitUtils(page)
#   waits.wait_for_visible(page.locator(".product-card"))
# ============================================================

import time
from typing import Optional, Callable
from playwright.sync_api import Page, Locator, TimeoutError as PlaywrightTimeoutError

from utils.logger import log
from config.config_reader import get_explicit_wait


class WaitUtils:
    """
    Centralised wait strategies for Playwright.

    All methods accept an optional `timeout_ms` so callers can override
    the default without touching config — useful for extra-slow elements.
    """

    def __init__(self, page: Page):
        """
        Args:
            page: Playwright Page object (injected from conftest fixture)
        """
        self.page = page
        # Default wait from config (e.g., 10000ms = 10s)
        self._default_timeout = get_explicit_wait()

    # ── Visibility Waits ──────────────────────────────────────────────────────

    def wait_for_visible(
        self,
        locator: Locator,
        timeout_ms: Optional[int] = None,
        description: str = "element"
    ) -> Locator:
        """
        Wait until element is VISIBLE in the viewport.
        'Visible' = attached to DOM + not hidden (display:none, visibility:hidden)

        WHEN TO USE: After navigating, after clicking a button that shows new UI.

        Args:
            locator:     Playwright Locator (lazy — won't stale like Selenium WebElement)
            timeout_ms:  Override timeout in ms (None = use config default)
            description: Human-readable name for logging

        Returns:
            The same locator (for chaining)
        """
        timeout = timeout_ms or self._default_timeout
        log.debug(f"⏳ Waiting for '{description}' to be visible (timeout={timeout}ms)")
        try:
            locator.wait_for(state="visible", timeout=timeout)
            log.debug(f"✅ '{description}' is visible")
        except PlaywrightTimeoutError:
            log.error(f"❌ '{description}' NOT visible after {timeout}ms")
            raise
        return locator

    def wait_for_hidden(
        self,
        locator: Locator,
        timeout_ms: Optional[int] = None,
        description: str = "element"
    ) -> None:
        """
        Wait until element DISAPPEARS (hidden or detached from DOM).

        WHEN TO USE: Waiting for loaders/spinners to disappear before interacting.
        Example: wait for loading overlay to hide before clicking button underneath.
        """
        timeout = timeout_ms or self._default_timeout
        log.debug(f"⏳ Waiting for '{description}' to disappear (timeout={timeout}ms)")
        try:
            locator.wait_for(state="hidden", timeout=timeout)
            log.debug(f"✅ '{description}' is hidden/gone")
        except PlaywrightTimeoutError:
            log.error(f"❌ '{description}' still visible after {timeout}ms")
            raise

    def wait_for_attached(
        self,
        locator: Locator,
        timeout_ms: Optional[int] = None,
        description: str = "element"
    ) -> Locator:
        """
        Wait until element EXISTS in DOM (even if not visible).

        WHEN TO USE: For elements that are in DOM but hidden (e.g., modals
        that are rendered but not yet shown).
        """
        timeout = timeout_ms or self._default_timeout
        log.debug(f"⏳ Waiting for '{description}' to attach to DOM")
        locator.wait_for(state="attached", timeout=timeout)
        return locator

    # ── Network / Navigation Waits ────────────────────────────────────────────

    def wait_for_page_load(self, timeout_ms: Optional[int] = None) -> None:
        """
        Wait for the page to reach 'load' state (all resources loaded).

        WHEN TO USE: After page.goto() or after clicking a link that navigates.
        Playwright's goto() already waits, but this is useful after JS navigation.
        """
        timeout = timeout_ms or self._default_timeout
        log.debug("⏳ Waiting for page to fully load...")
        self.page.wait_for_load_state("load", timeout=timeout)
        log.debug("✅ Page loaded")

    def wait_for_network_idle(self, timeout_ms: Optional[int] = None) -> None:
        """
        Wait until no network requests have been made for 500ms.

        WHEN TO USE: After search/filter actions that trigger API calls.
        WARNING: Can be slow on pages with polling/analytics. Use sparingly.
        """
        timeout = timeout_ms or self._default_timeout
        log.debug("⏳ Waiting for network to go idle...")
        self.page.wait_for_load_state("networkidle", timeout=timeout)
        log.debug("✅ Network is idle")

    def wait_for_url_contains(self, partial_url: str, timeout_ms: Optional[int] = None) -> None:
        """
        Wait until the current URL contains a specific substring.

        WHEN TO USE: After form submission or navigation to verify routing.
        Example: wait_for_url_contains("/search?q=plates")
        """
        timeout = timeout_ms or self._default_timeout
        log.debug(f"⏳ Waiting for URL to contain '{partial_url}'")
        self.page.wait_for_url(f"**{partial_url}**", timeout=timeout)
        log.debug(f"✅ URL now contains '{partial_url}'")

    # ── Count / Text Waits ────────────────────────────────────────────────────

    def wait_for_count(
        self,
        locator: Locator,
        expected_count: int,
        timeout_ms: Optional[int] = None,
        description: str = "elements"
    ) -> None:
        """
        Wait until a locator matches EXACTLY `expected_count` elements.

        WHEN TO USE: After search results load — wait until N product cards appear.
        More reliable than waiting for a spinner to disappear.
        """
        timeout = timeout_ms or self._default_timeout
        log.debug(f"⏳ Waiting for {expected_count} '{description}' to appear")
        # Playwright's expect() has built-in polling — perfect for this
        from playwright.sync_api import expect
        expect(locator).to_have_count(expected_count, timeout=timeout)
        log.debug(f"✅ Found {expected_count} '{description}'")

    def wait_for_text_in_element(
        self,
        locator: Locator,
        expected_text: str,
        timeout_ms: Optional[int] = None,
        description: str = "element"
    ) -> None:
        """
        Wait until an element's text content contains `expected_text`.

        WHEN TO USE: Cart count updates, status messages, dynamic headings.
        """
        timeout = timeout_ms or self._default_timeout
        log.debug(f"⏳ Waiting for '{description}' to contain text: '{expected_text}'")
        from playwright.sync_api import expect
        expect(locator).to_contain_text(expected_text, timeout=timeout)
        log.debug(f"✅ Text '{expected_text}' found in '{description}'")

    # ── Stale Element / Dynamic Element Handling ──────────────────────────────

    def wait_and_retry(
        self,
        action: Callable,
        description: str = "action",
        retries: int = 3,
        delay_ms: int = 500,
    ):
        """
        ⭐ CORE ANTI-FLAKINESS METHOD ⭐

        Retries an action if it fails due to:
          - Element not yet rendered (timing issue)
          - Element detached from DOM mid-action (stale reference)
          - Element temporarily covered by overlay (animation)

        HOW IT WORKS:
          1. Try the action
          2. If it succeeds → return the result
          3. If it throws → wait delay_ms, then retry
          4. After all retries exhausted → re-raise last exception

        PLAYWRIGHT vs SELENIUM STALENESS:
          Playwright Locators are LAZY — they re-query the DOM every time
          you interact with them. Unlike Selenium's WebElement which is a
          cached reference that goes stale after DOM updates.

          However, we still need retry for:
          - Animations covering elements mid-click
          - Race conditions in SPA route transitions
          - Network-delayed content appearing

        Args:
            action:      Lambda or function to retry: lambda: locator.click()
            description: For logging
            retries:     How many total attempts (default 3)
            delay_ms:    Wait between attempts in milliseconds (default 500ms)

        Returns:
            Whatever `action` returns

        Example:
            result = waits.wait_and_retry(
                lambda: page.locator(".add-to-cart").click(),
                description="Add to cart button",
                retries=3
            )
        """
        last_exception = None
        for attempt in range(1, retries + 1):
            try:
                log.debug(f"🔄 Attempt {attempt}/{retries} → {description}")
                result = action()
                if attempt > 1:
                    log.info(f"✅ Succeeded on attempt {attempt}: {description}")
                return result

            except Exception as e:
                last_exception = e
                log.warning(
                    f"⚠️  Attempt {attempt}/{retries} failed for '{description}': "
                    f"{type(e).__name__}: {str(e)[:120]}"
                )
                if attempt < retries:
                    # Convert ms to seconds for time.sleep
                    time.sleep(delay_ms / 1000)
                    log.debug(f"⏸  Waiting {delay_ms}ms before retry...")

        # All retries exhausted — propagate the last error
        log.error(f"❌ All {retries} attempts failed for '{description}'")
        raise last_exception

    def wait_for_spinner_to_disappear(
        self,
        spinner_selector: str = ".loading, .spinner, [data-loading]",
        timeout_ms: Optional[int] = None
    ) -> None:
        """
        Generic spinner/loader dismissal.

        WHEN TO USE: Before any interaction that requires page content to finish
        loading. Spinners block clicks and cause flakiness.

        Args:
            spinner_selector: CSS selector for the loading indicator
            timeout_ms:       How long to wait for it to disappear
        """
        timeout = timeout_ms or self._default_timeout
        spinner = self.page.locator(spinner_selector)

        # Only wait if spinner actually exists in DOM right now
        if spinner.count() > 0:
            log.debug(f"⏳ Spinner detected — waiting for it to hide...")
            self.wait_for_hidden(spinner, timeout_ms=timeout, description="page spinner")

    def poll_until(
        self,
        condition: Callable[[], bool],
        description: str = "condition",
        timeout_ms: Optional[int] = None,
        poll_interval_ms: int = 500,
    ) -> None:
        """
        Custom polling loop — waits until a Python function returns True.

        WHEN TO USE: For conditions that Playwright's built-in waits can't handle.
        Example: checking a database value, API response, or complex JS state.

        Args:
            condition:        A callable that returns True when condition is met
            description:      What we're waiting for
            timeout_ms:       Max wait time
            poll_interval_ms: How often to check

        Example:
            waits.poll_until(
                lambda: page.locator(".cart-count").inner_text() == "3",
                description="cart count == 3"
            )
        """
        timeout = (timeout_ms or self._default_timeout) / 1000  # convert to seconds
        interval = poll_interval_ms / 1000
        elapsed = 0.0

        log.debug(f"⏳ Polling for: {description} (timeout={timeout}s)")
        while elapsed < timeout:
            try:
                if condition():
                    log.debug(f"✅ Condition met: {description} (after {elapsed:.1f}s)")
                    return
            except Exception as e:
                log.debug(f"⚠️  Condition check error: {e} — retrying...")

            time.sleep(interval)
            elapsed += interval

        raise TimeoutError(
            f"Condition '{description}' not met after {timeout}s"
        )
