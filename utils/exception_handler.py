# ============================================================
# utils/exception_handler.py — Exception Handling Utility
# Equivalent to ExceptionHandlingUtil.java in the Java framework
#
# PURPOSE:
#   Centralise exception handling patterns to avoid boilerplate
#   try/except blocks scattered across every page and test file.
#
# PATTERNS COVERED:
#   1. safe_call()      → Run code, return default on failure
#   2. retry_on_error() → Retry N times before giving up
#   3. ignore_error()   → Run code, silently swallow exceptions
#   4. assert_no_error()→ Run code, fail test with clean message
#   5. log_and_raise()  → Log full context then re-raise
# ============================================================

import functools
import traceback
from typing import Any, Callable, Optional, Tuple, Type

from utils.logger import log


class ExceptionHandler:
    """
    Static utility methods for structured exception handling.

    PHILOSOPHY:
      Explicit > Silent. Always LOG what went wrong even when swallowing errors.
      Tests should fail for the RIGHT reason — not a confusing side-effect.
    """

    # ── Safe Execution ─────────────────────────────────────────────────────────

    @staticmethod
    def safe_call(
        action: Callable,
        default: Any = None,
        description: str = "action",
        log_error: bool = True
    ) -> Any:
        """
        Execute `action` and return its result. If it throws, return `default`.

        WHEN TO USE:
          - Optional UI checks where failure is acceptable
          - Getting text from elements that might not exist
          - Dismissing popups that may or may not be present
          - Any non-critical operation in page objects

        Args:
            action:      Lambda or function to execute
            default:     Return value if action throws (default: None)
            description: For logging — what were we trying to do?
            log_error:   Log the error if it occurs (default: True)

        Returns:
            Result of action on success, `default` on failure.

        Example:
            # Get cart count — returns 0 if the badge doesn't exist
            count = ExceptionHandler.safe_call(
                lambda: int(page.locator(".cart-count").inner_text()),
                default=0,
                description="get cart count"
            )
        """
        try:
            return action()
        except Exception as e:
            if log_error:
                log.warning(
                    f"⚠️  safe_call failed for '{description}': "
                    f"{type(e).__name__}: {str(e)[:150]}"
                )
            return default

    @staticmethod
    def ignore_error(
        action: Callable,
        description: str = "action",
        *,
        error_types: Tuple[Type[Exception], ...] = (Exception,)
    ) -> None:
        """
        Execute `action` and silently ignore specified error types.

        Stricter version of safe_call: you specify WHICH errors to ignore.
        Unspecified error types will still propagate.

        Args:
            action:      Action to execute
            description: For logging
            error_types: Tuple of exception types to swallow (default: all)

        Example:
            # Dismiss cookie banner — ignore if it's not there
            ExceptionHandler.ignore_error(
                lambda: page.locator(".cookie-accept").click(timeout=2000),
                "dismiss cookie banner",
                error_types=(TimeoutError, Exception)
            )
        """
        try:
            action()
        except error_types as e:
            log.debug(
                f"🔇 Ignored error in '{description}': "
                f"{type(e).__name__}: {str(e)[:100]}"
            )

    # ── Retry Logic ────────────────────────────────────────────────────────────

    @staticmethod
    def retry_on_error(
        action: Callable,
        retries: int = 3,
        delay_seconds: float = 0.5,
        description: str = "action",
        on_retry: Optional[Callable] = None,
        error_types: Tuple[Type[Exception], ...] = (Exception,)
    ) -> Any:
        """
        Retry `action` up to `retries` times if it raises an error.

        More advanced than WaitUtils.wait_and_retry because:
          - Accepts a callback to run BEFORE each retry (on_retry)
          - Allows filtering which error types trigger a retry
          - Returns the successful result

        Args:
            action:      The action to attempt
            retries:     Maximum number of total attempts (default 3)
            delay_seconds: Wait between attempts (default 0.5s)
            description: For logging
            on_retry:    Optional callable run before each retry attempt
                         (e.g., scroll to element, wait for animation)
            error_types: Only retry on these exception types

        Returns:
            Result of action on success.

        Raises:
            Last caught exception if all retries fail.

        Example:
            result = ExceptionHandler.retry_on_error(
                action=lambda: page.locator(".card").nth(0).click(),
                retries=3,
                delay_seconds=1,
                on_retry=lambda: page.wait_for_timeout(500),
                description="click first product card"
            )
        """
        import time

        last_exception = None

        for attempt in range(1, retries + 1):
            try:
                result = action()
                if attempt > 1:
                    log.info(f"✅ Succeeded on attempt {attempt}/{retries}: {description}")
                return result

            except error_types as e:
                last_exception = e
                log.warning(
                    f"⚠️  Attempt {attempt}/{retries} FAILED: '{description}'\n"
                    f"   {type(e).__name__}: {str(e)[:120]}"
                )

                if attempt < retries:
                    # Run cleanup/preparation before next retry
                    if on_retry:
                        ExceptionHandler.safe_call(
                            on_retry,
                            description=f"on_retry for {description}"
                        )
                    time.sleep(delay_seconds)

        log.error(f"❌ All {retries} attempts failed: '{description}'")
        raise last_exception

    # ── Test Assertion Wrapper ─────────────────────────────────────────────────

    @staticmethod
    def assert_no_exception(
        action: Callable,
        description: str = "action"
    ) -> Any:
        """
        Run an action and fail the test with a clean message if it throws.

        WHEN TO USE:
          In tests where an exception means test failure — but the built-in
          stack trace is confusing or too long to diagnose quickly.

        Args:
            action:      The action to run
            description: Human-readable description of what we're verifying

        Returns:
            Result of action on success.

        Raises:
            AssertionError: With a clear message on failure.

        Example:
            result = ExceptionHandler.assert_no_exception(
                lambda: home_page.search("plates"),
                "search should not throw an error"
            )
        """
        try:
            return action()
        except Exception as e:
            # Format a clear assertion error with full context
            tb = traceback.format_exc()
            raise AssertionError(
                f"Expected '{description}' to succeed, but got:\n"
                f"{type(e).__name__}: {str(e)}\n\n"
                f"Full traceback:\n{tb}"
            ) from e

    @staticmethod
    def log_and_raise(
        exception: Exception,
        context: str = "",
        screenshot_path: str = ""
    ) -> None:
        """
        Log full exception context and re-raise the exception.

        WHEN TO USE:
          In except blocks where you want to add context before propagating.

        Args:
            exception:       The caught exception to log and re-raise
            context:         Additional context string (what were you doing?)
            screenshot_path: Path to a failure screenshot (if captured)

        Example:
            try:
                product.click_add_to_cart()
            except Exception as e:
                ExceptionHandler.log_and_raise(
                    e,
                    context="Adding first search result to cart",
                    screenshot_path=ScreenshotUtils.capture(page, "add_to_cart_fail")
                )
        """
        error_details = (
            f"\n{'='*60}\n"
            f"❌ EXCEPTION: {type(exception).__name__}\n"
            f"📝 Context:   {context}\n"
            f"💬 Message:   {str(exception)}\n"
        )
        if screenshot_path:
            error_details += f"📸 Screenshot: {screenshot_path}\n"

        error_details += f"{'='*60}"

        log.error(error_details)
        raise exception


# ── Decorator: @handle_exception ──────────────────────────────────────────────
# Apply to page object methods to auto-handle exceptions.
# Equivalent to Java's @ExceptionHandler annotation.

def handle_exception(
    default_return: Any = None,
    description: str = "",
    log_error: bool = True
):
    """
    Decorator that wraps a method with safe_call behaviour.

    WHEN TO USE:
      On page object methods that perform optional checks.
      NOT for critical actions — those should fail loudly.

    Usage:
        class HomePage(BasePage):
            @handle_exception(default_return=0, description="get cart count")
            def get_cart_count(self) -> int:
                return int(self.locate(".cart-count").inner_text())

    If get_cart_count() raises, it returns 0 instead of crashing the test.
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)  # Preserves function name and docstring
        def wrapper(*args, **kwargs):
            name = description or func.__name__
            return ExceptionHandler.safe_call(
                action=lambda: func(*args, **kwargs),
                default=default_return,
                description=name,
                log_error=log_error
            )
        return wrapper
    return decorator
