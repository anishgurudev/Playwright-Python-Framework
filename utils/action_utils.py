# ============================================================
# utils/action_utils.py — Abstracted UI Interaction Layer
# Equivalent to SeleniumAction.java in the Java framework
#
# PURPOSE:
#   Wraps Playwright's raw API calls with:
#     1. Logging (every action is logged — critical for debugging failures)
#     2. Error handling (human-readable errors, not cryptic stack traces)
#     3. Retry logic (integrates with WaitUtils.wait_and_retry)
#     4. Scroll-into-view (element must be visible to interact)
#
# WHY ABSTRACT?
#   If Playwright changes an API, we fix it HERE — not in 50 test files.
#   Locator strategy changes (CSS → data-testid) → change one place.
#
# USAGE:
#   from utils.action_utils import ActionUtils
#   actions = ActionUtils(page)
#   actions.click(page.locator(".btn-search"), "Search Button")
# ============================================================

from typing import Optional
from playwright.sync_api import Page, Locator, TimeoutError as PlaywrightTimeoutError

from utils.logger import log
from utils.wait_utils import WaitUtils
from config.config_reader import get_explicit_wait


class ActionUtils:
    """
    All UI interactions go through this class.

    Every method:
    - Logs what it's doing (action + element description)
    - Scrolls element into view if needed
    - Has built-in retry via WaitUtils
    - Raises descriptive errors on failure
    """

    def __init__(self, page: Page):
        """
        Args:
            page: Playwright Page object (from conftest fixture)
        """
        self.page = page
        # WaitUtils handles smart waits and retry logic
        self.wait_utils = WaitUtils(page)
        self._timeout = get_explicit_wait()

    # ── Core Actions ──────────────────────────────────────────────────────────

    def click(
        self,
        locator: Locator,
        description: str = "element",
        force: bool = False,
        retry: bool = True
    ) -> None:
        """
        Click an element with auto-scroll and optional retry.

        Args:
            locator:     Playwright Locator pointing to the element
            description: Human-readable label for logging (e.g., "Add to Cart")
            force:       Skip actionability checks — USE SPARINGLY.
                         Normally let Playwright verify visible+stable+enabled.
            retry:       Whether to retry on transient failure (default True)

        PLAYWRIGHT AUTO-WAITS before click:
          ✓ Element is attached to DOM
          ✓ Element is visible (not hidden)
          ✓ Element is stable (no ongoing animations)
          ✓ Element receives pointer events (not covered by overlay)
          ✓ Element is enabled (not disabled)
        """
        log.info(f"🖱️  Clicking: {description}")
        try:
            if retry:
                # Wrap click in retry in case of transient overlay/animation
                self.wait_utils.wait_and_retry(
                    action=lambda: locator.click(force=force, timeout=self._timeout),
                    description=f"click {description}",
                    retries=3,
                    delay_ms=500
                )
            else:
                locator.click(force=force, timeout=self._timeout)
            log.debug(f"✅ Clicked: {description}")
        except Exception as e:
            log.error(f"❌ Click failed on '{description}': {e}")
            raise

    def fill(
        self,
        locator: Locator,
        text: str,
        description: str = "input field",
        clear_first: bool = True
    ) -> None:
        """
        Type text into an input field.

        fill() vs type():
          - fill()  → clears field first, then sets value (fast, atomic)
          - type()  → simulates keystroke-by-keystroke (use for autocomplete)

        Args:
            locator:     Target input element
            text:        Text to enter
            description: Label for logging
            clear_first: Clear existing text before filling (default True)
        """
        log.info(f"⌨️  Filling '{description}' with: '{text}'")
        try:
            if clear_first:
                locator.clear(timeout=self._timeout)  # Remove pre-existing value
            locator.fill(text, timeout=self._timeout)
            log.debug(f"✅ Filled '{description}'")
        except Exception as e:
            log.error(f"❌ Fill failed on '{description}': {e}")
            raise

    def type_slowly(
        self,
        locator: Locator,
        text: str,
        description: str = "input field",
        delay_ms: int = 50
    ) -> None:
        """
        Type text character-by-character (simulates real keyboard input).

        WHEN TO USE:
          - Autocomplete/typeahead dropdowns that trigger on each keystroke
          - Search bars with real-time suggestions
          - Password fields that validate character by character

        Args:
            delay_ms: Milliseconds between each keystroke (default 50ms)
        """
        log.info(f"⌨️  Typing slowly into '{description}': '{text}'")
        locator.clear(timeout=self._timeout)
        locator.type(text, delay=delay_ms)
        log.debug(f"✅ Typed into '{description}'")

    def clear_and_fill(self, locator: Locator, text: str, description: str = "field") -> None:
        """Triple-clear approach for stubborn inputs that don't respond to fill()."""
        log.info(f"🧹 Clearing and filling '{description}'")
        locator.click()                       # Focus the field
        locator.press("Control+a")            # Select all (Ctrl+A)
        locator.press("Backspace")            # Delete selection
        locator.fill(text)                    # Set new value
        log.debug(f"✅ Cleared and filled '{description}'")

    def press_key(self, locator: Locator, key: str, description: str = "element") -> None:
        """
        Press a keyboard key on a focused element.

        Args:
            key: Key name — 'Enter', 'Tab', 'Escape', 'ArrowDown', etc.
                 Combos: 'Control+a', 'Shift+Tab', 'Meta+Enter' (Mac Cmd)

        Example:
            actions.press_key(search_box, "Enter", "Search Box")
        """
        log.info(f"⌨️  Pressing '{key}' on '{description}'")
        locator.press(key, timeout=self._timeout)

    def hover(self, locator: Locator, description: str = "element") -> None:
        """
        Hover over an element (triggers CSS :hover state, tooltips, dropdowns).

        WHEN TO USE:
          - Navigation menus that expand on hover
          - Tooltips that appear on hover
          - Dropdown menus triggered by mouse-over
        """
        log.info(f"🖱️  Hovering over: {description}")
        locator.hover(timeout=self._timeout)
        log.debug(f"✅ Hovered over '{description}'")

    def double_click(self, locator: Locator, description: str = "element") -> None:
        """Double-click for inline edit, file open, or special interactions."""
        log.info(f"🖱️  Double-clicking: {description}")
        locator.dbl_click(timeout=self._timeout)

    def right_click(self, locator: Locator, description: str = "element") -> None:
        """Right-click to open context menu."""
        log.info(f"🖱️  Right-clicking: {description}")
        locator.click(button="right", timeout=self._timeout)

    # ── Value Retrieval ────────────────────────────────────────────────────────

    def get_text(self, locator: Locator, description: str = "element") -> str:
        """
        Get visible text content of an element.

        inner_text() vs text_content():
          - inner_text()    → only VISIBLE text (respects CSS display:none)
          - text_content()  → ALL text including hidden nodes
          Most of the time you want inner_text() for assertions.
        """
        log.debug(f"📖 Getting text of: {description}")
        text = locator.inner_text(timeout=self._timeout).strip()
        log.debug(f"📖 Text of '{description}': '{text}'")
        return text

    def get_attribute(
        self,
        locator: Locator,
        attribute: str,
        description: str = "element"
    ) -> Optional[str]:
        """
        Get an HTML attribute value (e.g., href, src, data-id, aria-label).

        Returns None if the attribute doesn't exist (won't raise an error).
        """
        log.debug(f"📖 Getting attribute '{attribute}' of: {description}")
        value = locator.get_attribute(attribute, timeout=self._timeout)
        log.debug(f"📖 {description}[{attribute}] = '{value}'")
        return value

    def get_input_value(self, locator: Locator, description: str = "input") -> str:
        """
        Get the current value of an <input>, <textarea>, or <select> element.

        Note: For display text in non-form elements, use get_text() instead.
        """
        log.debug(f"📖 Getting input value of: {description}")
        value = locator.input_value(timeout=self._timeout)
        log.debug(f"📖 Input value of '{description}': '{value}'")
        return value

    def get_count(self, locator: Locator, description: str = "elements") -> int:
        """Count how many elements match this locator (0 if none found)."""
        count = locator.count()
        log.debug(f"🔢 Count of '{description}': {count}")
        return count

    # ── State Checks ───────────────────────────────────────────────────────────

    def is_visible(self, locator: Locator, description: str = "element") -> bool:
        """
        Returns True if element is visible WITHOUT throwing an error.

        Playwright's is_visible() never raises — returns False if not found.
        Safe for conditional logic in page objects.
        """
        visible = locator.is_visible()
        log.debug(f"👁️  Is visible '{description}': {visible}")
        return visible

    def is_enabled(self, locator: Locator, description: str = "element") -> bool:
        """Returns True if element is enabled (not disabled/readonly)."""
        enabled = locator.is_enabled()
        log.debug(f"🔓 Is enabled '{description}': {enabled}")
        return enabled

    def is_checked(self, locator: Locator, description: str = "checkbox") -> bool:
        """Returns True if checkbox/radio button is checked."""
        checked = locator.is_checked()
        log.debug(f"☑️  Is checked '{description}': {checked}")
        return checked

    # ── Dropdown / Select ──────────────────────────────────────────────────────

    def select_option_by_label(
        self,
        locator: Locator,
        label: str,
        description: str = "dropdown"
    ) -> None:
        """
        Select <option> by its visible text (like Selenium's Select by visible text).

        Works on native HTML <select> elements.
        For custom dropdowns (React Select, Ant Design), use click() + locator().
        """
        log.info(f"📋 Selecting '{label}' from '{description}'")
        locator.select_option(label=label, timeout=self._timeout)
        log.debug(f"✅ Selected '{label}' from '{description}'")

    def select_option_by_value(
        self,
        locator: Locator,
        value: str,
        description: str = "dropdown"
    ) -> None:
        """Select <option> by its `value` attribute (not visible text)."""
        log.info(f"📋 Selecting value='{value}' from '{description}'")
        locator.select_option(value=value, timeout=self._timeout)

    # ── Scroll ────────────────────────────────────────────────────────────────

    def scroll_into_view(self, locator: Locator, description: str = "element") -> None:
        """
        Scroll the page until the element is visible in the viewport.

        Playwright usually does this automatically before interactions,
        but explicit scrolling is useful for:
          - Lazy-loaded images (IntersectionObserver-based)
          - Sticky headers that cover elements
          - Virtual/windowed lists
        """
        log.debug(f"📜 Scrolling into view: {description}")
        locator.scroll_into_view_if_needed(timeout=self._timeout)

    def scroll_to_bottom(self) -> None:
        """Scroll to the very bottom of the page (triggers infinite scroll loading)."""
        log.debug("📜 Scrolling to page bottom")
        self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")

    def scroll_to_top(self) -> None:
        """Scroll back to the top of the page."""
        log.debug("📜 Scrolling to page top")
        self.page.evaluate("window.scrollTo(0, 0)")

    # ── Checkbox / Radio ──────────────────────────────────────────────────────

    def check(self, locator: Locator, description: str = "checkbox") -> None:
        """Check a checkbox (idempotent — does nothing if already checked)."""
        log.info(f"☑️  Checking: {description}")
        locator.check(timeout=self._timeout)

    def uncheck(self, locator: Locator, description: str = "checkbox") -> None:
        """Uncheck a checkbox (idempotent — does nothing if already unchecked)."""
        log.info(f"◻️  Unchecking: {description}")
        locator.uncheck(timeout=self._timeout)

    # ── Frame Handling ─────────────────────────────────────────────────────────

    def switch_to_frame(self, frame_locator_str: str):
        """
        Return a FrameLocator for interacting with elements inside an <iframe>.

        Example:
            frame = actions.switch_to_frame("#payment-iframe")
            frame.locator("#card-number").fill("4111111111111111")
        """
        log.debug(f"🖼️  Switching to frame: {frame_locator_str}")
        return self.page.frame_locator(frame_locator_str)

    # ── File Upload ────────────────────────────────────────────────────────────

    def upload_file(
        self,
        locator: Locator,
        file_path: str,
        description: str = "file upload"
    ) -> None:
        """
        Upload a file to an <input type="file"> element.

        Args:
            file_path: Absolute or relative path to the file to upload
        """
        log.info(f"📁 Uploading file to '{description}': {file_path}")
        locator.set_input_files(file_path, timeout=self._timeout)
        log.debug(f"✅ File uploaded: {file_path}")
