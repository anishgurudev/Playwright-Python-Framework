# ============================================================
# utils/screenshot_utils.py — Screenshot Capture Utility
# Equivalent to ScreenshotUtil.java in the Java framework
#
# PURPOSE:
#   Capture screenshots at key moments:
#   1. On test FAILURE (mandatory — for debugging)
#   2. On test PASS (optional — for audit trail)
#   3. On demand (manual call from test for milestones)
#   4. Full-page screenshots (scrolls and captures everything)
#
# PLAYWRIGHT ADVANTAGE:
#   Built-in screenshot support with zero external libraries.
#   Can capture: full page, viewport, or a specific element.
# ============================================================

import os
from datetime import datetime
from playwright.sync_api import Page, Locator

from utils.logger import log


class ScreenshotUtils:
    """Handles all screenshot capture operations."""

    # Root screenshots directory (relative to project root)
    SCREENSHOTS_DIR = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),  # project root
        "screenshots"
    )

    @staticmethod
    def _ensure_dir(path: str) -> str:
        """Create directory if it doesn't exist. Returns the path."""
        os.makedirs(path, exist_ok=True)
        return path

    @staticmethod
    def _timestamp() -> str:
        """Generate a file-safe timestamp string."""
        return datetime.now().strftime("%Y-%m-%d_%H-%M-%S-%f")[:-3]  # milliseconds

    @classmethod
    def capture(
        cls,
        page: Page,
        name: str,
        subfolder: str = "manual",
        full_page: bool = False
    ) -> str:
        """
        Take a screenshot of the current browser viewport (or full page).

        Args:
            page:      Playwright Page object
            name:      Descriptive name (included in filename)
            subfolder: Organise screenshots by category (failures, passes, etc.)
            full_page: If True, scrolls and captures the entire page height

        Returns:
            Absolute path to the saved screenshot file

        File naming: screenshots/failures/home_page_logo_2024-06-15_14-30-00-123.png
        """
        # Build directory: screenshots/<subfolder>/
        save_dir = cls._ensure_dir(os.path.join(cls.SCREENSHOTS_DIR, subfolder))

        # Safe filename: replace spaces/slashes with underscores
        safe_name = name.replace(" ", "_").replace("/", "_").replace("\\", "_")
        filename = f"{safe_name}_{cls._timestamp()}.png"
        filepath = os.path.join(save_dir, filename)

        try:
            page.screenshot(
                path=filepath,
                full_page=full_page,  # True = capture entire scrollable page
                timeout=5000          # 5s max — don't block test execution
            )
            log.info(f"📸 Screenshot saved: {filepath}")
            return filepath
        except Exception as e:
            log.error(f"❌ Screenshot failed: {e}")
            return ""

    @classmethod
    def capture_on_failure(cls, page: Page, test_name: str) -> str:
        """
        Capture a screenshot specifically for a failed test.
        Called automatically by conftest.py's pytest_runtest_makereport hook.

        Saves to: screenshots/failures/<test_name>_<timestamp>.png
        """
        log.warning(f"📸 Capturing failure screenshot for: {test_name}")
        return cls.capture(
            page=page,
            name=test_name,
            subfolder="failures",
            full_page=True  # Full page gives more context for debugging
        )

    @classmethod
    def capture_element(
        cls,
        locator: Locator,
        name: str,
        subfolder: str = "elements"
    ) -> str:
        """
        Screenshot a specific element only (crops to element bounds).

        WHEN TO USE:
          - Visual regression testing of individual components
          - Capturing product images, banners, or specific widgets
          - Before/after comparison of UI changes

        Args:
            locator: Playwright Locator pointing to the element to screenshot
        """
        save_dir = cls._ensure_dir(os.path.join(cls.SCREENSHOTS_DIR, subfolder))
        safe_name = name.replace(" ", "_")
        filepath = os.path.join(save_dir, f"{safe_name}_{cls._timestamp()}.png")

        try:
            locator.screenshot(path=filepath)
            log.info(f"📸 Element screenshot saved: {filepath}")
            return filepath
        except Exception as e:
            log.error(f"❌ Element screenshot failed: {e}")
            return ""

    @classmethod
    def capture_with_highlight(
        cls,
        page: Page,
        locator: Locator,
        name: str
    ) -> str:
        """
        Highlight an element with a red border, then screenshot.
        Useful for marking where a test focused during debugging.
        """
        try:
            # Add red border temporarily
            locator.evaluate("el => el.style.border = '3px solid red'")
            filepath = cls.capture(page, name, subfolder="highlighted")
            # Remove the border so test state isn't polluted
            locator.evaluate("el => el.style.border = ''")
            return filepath
        except Exception as e:
            log.error(f"❌ Highlighted screenshot failed: {e}")
            return ""
