# ============================================================
# utils/js_utils.py — JavaScript Execution Utility
# Equivalent to JavaScriptUtils.java in the Java framework
#
# PURPOSE:
#   Some elements CANNOT be interacted with via normal Playwright actions:
#   - Elements hidden behind overlays (cookie banners, modals)
#   - Elements with pointer-events: none in CSS
#   - Read-only inputs (value must be set via JS)
#   - Custom web components with shadow DOM
#   - Elements that need JS-based state manipulation
#
# ⚠️  USE AS A LAST RESORT:
#   JS bypasses Playwright's actionability checks. Always try the standard
#   Playwright approach first. JS interactions don't guarantee the user
#   would actually be able to interact — use for edge cases only.
#
# USAGE:
#   from utils.js_utils import JSUtils
#   js = JSUtils(page)
#   js.js_click(page.locator(".stubborn-btn"), "Stubborn Button")
# ============================================================

from typing import Any, Optional
from playwright.sync_api import Page, Locator

from utils.logger import log


class JSUtils:
    """
    JavaScript-powered interactions for elements that resist normal Playwright actions.
    """

    def __init__(self, page: Page):
        """
        Args:
            page: Playwright Page object
        """
        self.page = page

    # ── JS Click ──────────────────────────────────────────────────────────────

    def js_click(self, locator: Locator, description: str = "element") -> None:
        """
        Click an element via JavaScript — bypasses all actionability checks.

        WHEN TO USE:
          ✓ Element is covered by a cookie consent banner
          ✓ Element has pointer-events: none (JS animation in progress)
          ✓ Element is scrolled out of viewport and scroll fails
          ✗ Don't use just because the element seems hard to click

        HOW IT WORKS:
          locator.evaluate() runs JavaScript in the browser context
          with the matched element as the `el` argument.
        """
        log.info(f"⚡ JS Click on: {description}")
        try:
            locator.evaluate("el => el.click()")
            log.debug(f"✅ JS Click succeeded: {description}")
        except Exception as e:
            log.error(f"❌ JS Click failed on '{description}': {e}")
            raise

    def js_click_by_selector(self, selector: str, description: str = "element") -> None:
        """
        Click by CSS selector directly via JS (when locator can't be constructed).

        WHEN TO USE: When the element doesn't exist yet as a Locator.
        """
        log.info(f"⚡ JS Click by selector '{selector}': {description}")
        self.page.evaluate(f"document.querySelector('{selector}').click()")

    # ── JS Scroll ─────────────────────────────────────────────────────────────

    def scroll_to_element(self, locator: Locator, description: str = "element") -> None:
        """
        Scroll element into viewport using JS scrollIntoView.

        WHEN TO USE:
          - Playwright's built-in scroll fails (sticky headers, nested scroll containers)
          - Lazy-loaded content that only loads when scrolled into view
        """
        log.debug(f"📜 JS scrollIntoView: {description}")
        locator.evaluate("el => el.scrollIntoView({ behavior: 'smooth', block: 'center' })")

    def scroll_page_by(self, x: int = 0, y: int = 500) -> None:
        """
        Scroll the page by a pixel offset.

        Args:
            x: Horizontal scroll in pixels (usually 0)
            y: Vertical scroll in pixels (positive = down, negative = up)
        """
        log.debug(f"📜 JS scroll by ({x}, {y})")
        self.page.evaluate(f"window.scrollBy({x}, {y})")

    def scroll_to_bottom(self) -> None:
        """Scroll to the absolute bottom of the page (triggers infinite scroll)."""
        log.debug("📜 JS scroll to document bottom")
        self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")

    def scroll_to_top(self) -> None:
        """Scroll back to the top of the page."""
        log.debug("📜 JS scroll to top")
        self.page.evaluate("window.scrollTo(0, 0)")

    # ── JS Value Manipulation ─────────────────────────────────────────────────

    def set_value(self, locator: Locator, value: str, description: str = "input") -> None:
        """
        Set an input's value via JS (for read-only inputs or custom components).

        WHEN TO USE:
          - Date pickers that block keyboard input
          - Read-only fields that need programmatic value setting
          - React/Vue controlled inputs where fill() doesn't trigger onChange

        IMPORTANT: After setting via JS, trigger the 'input' event so the
        framework (React, Angular) picks up the change.
        """
        log.info(f"⚡ JS setting value of '{description}' to: '{value}'")
        # Set the value AND dispatch input/change events so React/Vue state updates
        locator.evaluate(
            """(el, val) => {
                // Native input value setter (works with React's synthetic events)
                const nativeSetter = Object.getOwnPropertyDescriptor(
                    window.HTMLInputElement.prototype, 'value'
                ).set;
                nativeSetter.call(el, val);

                // Dispatch events so React/Vue/Angular detect the change
                el.dispatchEvent(new Event('input', { bubbles: true }));
                el.dispatchEvent(new Event('change', { bubbles: true }));
            }""",
            value
        )
        log.debug(f"✅ Value set for '{description}'")

    def get_inner_html(self, locator: Locator, description: str = "element") -> str:
        """Get the raw HTML markup inside an element."""
        log.debug(f"📖 Getting innerHTML of: {description}")
        return locator.evaluate("el => el.innerHTML")

    def get_computed_style(
        self,
        locator: Locator,
        property_name: str,
        description: str = "element"
    ) -> str:
        """
        Get a CSS computed style property value.

        Useful for asserting visual state that isn't reflected in attributes.

        Example:
            color = js.get_computed_style(locator, "color", "Error Text")
            # Returns: "rgb(255, 0, 0)"
        """
        log.debug(f"🎨 Getting computed '{property_name}' of: {description}")
        return locator.evaluate(
            f"el => window.getComputedStyle(el).{property_name}"
        )

    # ── JS Highlighting (Debug Aid) ────────────────────────────────────────────

    def highlight_element(self, locator: Locator, color: str = "red") -> None:
        """
        Visually highlight an element with a colored border (DEBUGGING ONLY).

        WHEN TO USE: During test development to visually verify locator accuracy.
        Remove from production tests — slows execution and changes page state.
        """
        log.debug(f"🎨 Highlighting element with {color} border")
        locator.evaluate(
            f"el => el.style.border = '3px solid {color}'"
        )

    # ── JS Storage / Cookies ──────────────────────────────────────────────────

    def set_local_storage(self, key: str, value: str) -> None:
        """
        Set a value in localStorage directly.

        WHEN TO USE: Bypassing login by setting auth tokens directly.
        Dramatically speeds up tests that normally require login flow.
        """
        log.debug(f"💾 Setting localStorage['{key}']")
        self.page.evaluate(
            f"() => window.localStorage.setItem('{key}', '{value}')"
        )

    def get_local_storage(self, key: str) -> Optional[str]:
        """Read a value from localStorage."""
        log.debug(f"💾 Getting localStorage['{key}']")
        return self.page.evaluate(
            f"() => window.localStorage.getItem('{key}')"
        )

    def clear_local_storage(self) -> None:
        """Clear all localStorage (reset state between tests)."""
        log.debug("🗑️  Clearing all localStorage")
        self.page.evaluate("() => window.localStorage.clear()")

    # ── Page Utilities ────────────────────────────────────────────────────────

    def get_page_title(self) -> str:
        """Get the document title via JS (same as page.title() but explicit)."""
        return self.page.evaluate("() => document.title")

    def is_element_in_viewport(self, locator: Locator) -> bool:
        """
        Check if an element is currently visible in the browser viewport.

        Uses getBoundingClientRect — returns True only if fully in view.
        Useful for checking lazy-loaded images have appeared.
        """
        return locator.evaluate("""
            el => {
                const rect = el.getBoundingClientRect();
                return (
                    rect.top >= 0 &&
                    rect.left >= 0 &&
                    rect.bottom <= window.innerHeight &&
                    rect.right <= window.innerWidth
                );
            }
        """)

    def execute_script(self, script: str, *args: Any) -> Any:
        """
        Run arbitrary JavaScript on the page.

        Args:
            script: JS code. Use `() => ...` for no-arg scripts.
            args:   Arguments passed to the script (accessible as arguments[0], [1]...)

        Returns:
            Whatever the JS returns (None if void)

        Example:
            result = js.execute_script("() => document.readyState")
        """
        log.debug(f"⚡ Executing JS: {script[:60]}...")
        return self.page.evaluate(script, *args)
