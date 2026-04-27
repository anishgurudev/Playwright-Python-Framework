# ============================================================
# base/base_page.py — Base Page Object (Foundation Class)
# Equivalent to BasePage.java in the Java framework
#
# PURPOSE:
#   Every page object INHERITS from BasePage.
#   This eliminates code duplication across pages by providing:
#     1. Direct access to all utility classes (ActionUtils, WaitUtils, JSUtils)
#     2. Common methods every page needs (navigate, screenshot, etc.)
#     3. The `page.locator()` shortcut via `self.locate()`
#
# INHERITANCE CHAIN:
#   HomePage   ─┐
#   SearchPage ─┼─ extends ─► BasePage (this file)
#   LoginPage  ─┘
#
# USAGE:
#   In any Page class:
#     from base.base_page import BasePage
#     class HomePage(BasePage):
#         def search(self, keyword):
#             self.actions.fill(self.locate(LOC.SEARCH_BAR), keyword)
# ============================================================

from playwright.sync_api import Page, Locator

from utils.action_utils import ActionUtils
from utils.wait_utils import WaitUtils
from utils.js_utils import JSUtils
from utils.screenshot_utils import ScreenshotUtils
from utils.logger import log
from config.config_reader import get_url, get_explicit_wait


class BasePage:
    """
    Foundation class for all Page Object classes.

    All Page Objects inherit from this class to get:
    - self.page         → Raw Playwright Page (for advanced use)
    - self.actions      → ActionUtils (click, fill, get_text, etc.)
    - self.waits        → WaitUtils (wait_for_visible, wait_and_retry, etc.)
    - self.js           → JSUtils (js_click, scroll, set_value, etc.)
    - self.locate()     → Shortcut for page.locator()
    - self.navigate()   → Go to a URL
    - self.screenshot() → Capture current state
    """

    def __init__(self, page: Page):
        """
        Initialize the base page with all utilities.

        Args:
            page: Playwright Page object injected by the test fixture (conftest.py)

        ── Why inject `page`? ──
        Every page in the browser session is the SAME `page` object.
        By passing it through the constructor, all pages share one browser
        context — navigation, cookies, and localStorage persist between pages.
        """
        # The raw Playwright Page — available for any operation not covered by utils
        self.page = page

        # ── Utility Layer ──────────────────────────────────────────────────────
        # Each utility is instantiated with the shared `page` object.
        # Use these instead of calling page methods directly in Page classes.

        self.actions = ActionUtils(page)
        """UI interaction layer: click, fill, hover, select, get_text..."""

        self.waits = WaitUtils(page)
        """Smart wait layer: wait_for_visible, wait_and_retry, wait_for_network_idle..."""

        self.js = JSUtils(page)
        """JavaScript layer: js_click, scroll, set_value, highlight..."""

        # Config values used by multiple methods
        self._base_url = get_url()
        self._timeout = get_explicit_wait()

        log.debug(f"🏗️  Initialized: {self.__class__.__name__}")

    # ── Locator Shortcut ───────────────────────────────────────────────────────

    def locate(self, selector: str) -> Locator:
        """
        Create a Playwright Locator from a CSS/XPath selector string.

        This is the PRIMARY way to reference elements in page classes.

        WHY `locate()` INSTEAD OF `page.locator()` DIRECTLY?
          Shorter syntax in page classes: self.locate(LOC.BTN) vs self.page.locator(LOC.BTN)
          In future, we could add logging, selector validation, or retry
          logic here without changing all page files.

        PLAYWRIGHT LOCATOR KEY FACTS:
          ✓ LAZY: No DOM query happens until you interact with it
          ✓ NO STALE: Re-queries DOM every time — no StaleElementReferenceException
          ✓ AUTO-WAIT: click(), fill() etc. wait for actionability automatically

        Args:
            selector: CSS selector, XPath, text locator, etc.

        Returns:
            Playwright Locator (not yet resolved — lazy evaluation)

        Examples:
            self.locate("button.add-to-cart")
            self.locate("//div[@class='product-card']")  # XPath
            self.locate("[data-testid='search-input']")  # data-testid
        """
        return self.page.locator(selector)

    def locate_by_text(self, text: str, exact: bool = False) -> Locator:
        """
        Locate an element by its visible text content.

        Args:
            text:  Visible text to search for
            exact: True = exact full match, False = substring match

        Example:
            self.locate_by_text("Add to Cart").click()
            self.locate_by_text("Plates", exact=True)
        """
        return self.page.get_by_text(text, exact=exact)

    def locate_by_role(self, role: str, name: str = "") -> Locator:
        """
        Locate an element by its ARIA role (most accessible selector strategy).

        Args:
            role: ARIA role — "button", "link", "textbox", "heading", "img", etc.
            name: Accessible name (aria-label, button text, or linked label)

        Examples:
            self.locate_by_role("button", "Add to Cart")
            self.locate_by_role("heading", "Search Results")
            self.locate_by_role("link", "Home")
        """
        if name:
            return self.page.get_by_role(role, name=name)
        return self.page.get_by_role(role)

    def locate_by_placeholder(self, placeholder: str) -> Locator:
        """Locate <input> by its placeholder attribute text."""
        return self.page.get_by_placeholder(placeholder)

    def locate_by_label(self, label: str) -> Locator:
        """Locate form input by its associated <label> text."""
        return self.page.get_by_label(label)

    def locate_by_test_id(self, test_id: str) -> Locator:
        """
        Locate element by data-testid attribute — the GOLD STANDARD for test selectors.

        Requires developers to add data-testid="..." to HTML elements.
        Completely immune to CSS/class changes and refactoring.
        """
        return self.page.get_by_test_id(test_id)

    # ── Navigation ────────────────────────────────────────────────────────────

    def navigate(self, path: str = "") -> "BasePage":
        """
        Navigate to a URL. Prepends base URL if path is relative.

        Args:
            path: Relative path (e.g., "/search?q=plates") or full URL.
                  Empty string → navigate to base URL (homepage).

        Returns:
            self — enables method chaining: page.navigate("/search").wait_for_load()

        Examples:
            self.navigate()            # → base URL
            self.navigate("/plates")   # → base URL + /plates
            self.navigate("https://google.com")  # → full URL
        """
        url = path if path.startswith("http") else f"{self._base_url.rstrip('/')}/{path.lstrip('/')}"
        log.info(f"🌐 Navigating to: {url}")
        self.page.goto(url, wait_until="domcontentloaded", timeout=self._timeout)
        log.debug(f"✅ Navigation complete: {self.page.url}")
        return self

    def go_back(self) -> None:
        """Navigate browser back (equivalent to clicking back button)."""
        log.info("⬅️  Going back")
        self.page.go_back(wait_until="domcontentloaded")

    def reload(self) -> None:
        """Reload the current page."""
        log.info("🔄 Reloading page")
        self.page.reload(wait_until="domcontentloaded")

    # ── Page Info ─────────────────────────────────────────────────────────────

    def get_title(self) -> str:
        """Returns the current page's document <title>."""
        title = self.page.title()
        log.debug(f"📄 Page title: '{title}'")
        return title

    def get_current_url(self) -> str:
        """Returns the current browser URL."""
        url = self.page.url
        log.debug(f"🔗 Current URL: {url}")
        return url

    def url_contains(self, partial_url: str) -> bool:
        """Returns True if the current URL contains the given substring."""
        return partial_url in self.page.url

    # ── Popup / Overlay Dismissal ─────────────────────────────────────────────

    def dismiss_popup_if_present(self, close_selector: str, description: str = "popup") -> None:
        """
        Dismiss a popup/modal/cookie banner IF it's visible.

        This is a defensive check — doesn't fail if popup isn't showing.
        Call this at the start of tests that might encounter popups.

        Args:
            close_selector: CSS selector for the close/dismiss button
            description:    Human-readable name for logging

        Example:
            self.dismiss_popup_if_present(".cookie-accept", "Cookie Banner")
            self.dismiss_popup_if_present(".modal-close", "Email Signup Popup")
        """
        try:
            close_btn = self.locate(close_selector)
            if close_btn.is_visible():
                log.info(f"🚫 Dismissing {description}...")
                close_btn.click(timeout=3000)
                log.debug(f"✅ Dismissed {description}")
        except Exception:
            # Popup wasn't there — completely fine
            log.debug(f"ℹ️  No {description} to dismiss")

    # ── Screenshot ────────────────────────────────────────────────────────────

    def screenshot(self, name: str = "", full_page: bool = False) -> str:
        """
        Take a screenshot from any page object.

        Args:
            name:      Descriptive name (class name used if empty)
            full_page: Capture full scrollable page

        Returns:
            Path to saved screenshot file
        """
        label = name or self.__class__.__name__.lower()
        return ScreenshotUtils.capture(
            page=self.page,
            name=label,
            subfolder="manual",
            full_page=full_page
        )

    # ── Wait Shortcuts ─────────────────────────────────────────────────────────
    # These are convenience wrappers so page classes don't have to type
    # self.waits.wait_for_page_load() — they can use self.wait_for_load()

    def wait_for_load(self) -> "BasePage":
        """Wait for page 'load' event (all resources downloaded)."""
        self.waits.wait_for_page_load()
        return self

    def wait_for_network_idle(self) -> "BasePage":
        """Wait until no active network requests for 500ms."""
        self.waits.wait_for_network_idle()
        return self

    def wait_for_url(self, partial_url: str) -> "BasePage":
        """Wait until the URL contains partial_url."""
        self.waits.wait_for_url_contains(partial_url)
        return self
