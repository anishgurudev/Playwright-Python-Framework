# ============================================================
# conftest.py — pytest Fixtures, Hooks & Configuration
# Equivalent to TestListeners.java + BaseTest.java in Java framework
#
# ── KEY FIX ──────────────────────────────────────────────────
# pytest-playwright ALREADY registers these CLI flags:
#   --browser     chromium | firefox | webkit
#   --headed      run with visible browser
#   --slowmo      slow down each action by N ms
#   --base-url    override base URL
#
# pytest-playwright ALREADY provides these fixtures:
#   browser       → Playwright Browser (session-scoped)
#   context       → BrowserContext    (function-scoped)
#   page          → Page              (function-scoped)
#
# We MUST NOT re-register them → causes argparse.ArgumentError.
# Instead: configure pytest-playwright via pytest.ini [playwright]
# section, and just build our PAGE OBJECT fixtures on top of `page`.
#
# WHAT THIS FILE PROVIDES:
#   1. pytest_configure  → dynamic timestamped HTML report path
#   2. --env option      → our own custom flag (no conflict)
#   3. home_page fixture → HomePage built on top of playwright's `page`
#   4. search_page       → SearchPage fixture
#   5. login_page        → LoginPage fixture
#   6. Screenshot hook   → auto-capture on test failure
# ============================================================

import os
import pytest
from datetime import datetime

# Playwright Page type hint only — fixture itself comes from pytest-playwright
from playwright.sync_api import Page

from pages.home_page import HomePage
from pages.search_page import SearchPage
from pages.login_page import LoginPage
from utils.screenshot_utils import ScreenshotUtils
from utils.logger import log
from config import config_reader as cfg


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 1: CUSTOM CLI OPTIONS
#
# Only add options that pytest-playwright does NOT already own.
# pytest-playwright owns: --browser, --headed, --slowmo, --base-url,
#   --browser-channel, --device, --screenshot, --tracing, --video
#
# We add: --env  (our own environment label — no conflict)
# ══════════════════════════════════════════════════════════════════════════════

def pytest_addoption(parser):
    """
    Register ONLY our own custom CLI options.

    ✗ DO NOT add --headed, --browser → owned by pytest-playwright
    ✓ Safe to add anything that pytest-playwright doesn't already register

    Usage:
        pytest --env=staging
    """
    parser.addoption(
        "--env",
        action="store",
        default=None,
        help="Override environment label in reports: Production | Staging | Dev"
    )


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 2: REPORT CONFIGURATION
#
# Hook: pytest_configure runs BEFORE any test collection.
# We use it to build the dynamic, timestamped HTML report path.
#
# Report name: reports/html/test_report_Production_chromium_2024-06-15_14-30-00.html
#
# WHY HERE and not pytest.ini?
#   pytest.ini --html=path is STATIC — same filename every run (overwrites).
#   pytest_configure lets us inject a DYNAMIC timestamp at runtime.
# ══════════════════════════════════════════════════════════════════════════════

def pytest_configure(config):
    """
    Called once before test collection starts.

    Sets the HTML report output path dynamically so every run produces
    a uniquely named report file — equivalent to ExtentReports' dynamic
    file naming in the Java framework.

    The path is injected into config.option.htmlpath which pytest-html reads.
    """
    # ── Ensure the reports directory exists ──────────────────────────────────
    reports_dir = os.path.join(os.path.dirname(__file__), "reports", "html")
    os.makedirs(reports_dir, exist_ok=True)

    # ── Build timestamp string ────────────────────────────────────────────────
    # Colons are invalid in Windows filenames → use dashes
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

    # Env label: CLI --env flag → config.properties → fallback "Test"
    # Use getoption safely — it may not be available at configure stage
    try:
        env = config.getoption("--env", default=None) or cfg.get_env() or "Test"
    except Exception:
        env = cfg.get_env() or "Test"

    # Browser: read from config.properties
    browser = cfg.get_browser()

    # ── Build and set the report path ────────────────────────────────────────
    report_name = f"test_report_{env}_{browser}_{timestamp}.html"
    report_path = os.path.join(reports_dir, report_name)

    # Guard: skip if running as a pytest-xdist worker node
    if not hasattr(config, "workerinput"):
        # Only set if --html wasn't already passed on the command line
        try:
            existing = config.option.htmlpath
        except AttributeError:
            existing = None

        if not existing:
            # pytest-html reads this attribute to know where to write the report
            try:
                config.option.htmlpath = report_path
                log.info(f"📊 HTML report → {report_path}")
            except AttributeError:
                # pytest-html not installed — silently skip
                pass

    # ── Populate Environment Table in HTML Report ─────────────────────────────
    # pytest-html 4.x reads config._metadata to build the Environment table.
    # This replaces the old pytest_html_env_table hook which no longer exists.
    # Each key-value pair here becomes one row in the report's Environment section.
    config._metadata = {
        "Browser":     cfg.get_browser().title(),
        "Environment": env,
        "Base URL":    cfg.get_url(),
        "Headless":    str(cfg.is_headless()),
        "Viewport":    f"{cfg.get_viewport()['width']}x{cfg.get_viewport()['height']}",
        "Run At":      datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


def pytest_html_report_title(report):
    """
    Customise the <title> of the generated HTML report page.
    Called by pytest-html during report generation.
    Valid in pytest-html 3.x and 4.x.
    """
    report.title = (
        f"E-Commerce Automation | "
        f"{cfg.get_env()} | "
        f"{cfg.get_browser().title()}"
    )


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 3: BROWSER LAUNCH & CONTEXT CONFIGURATION
#
# pytest-playwright exposes two special overridable fixtures:
#
#   browser_type_launch_args  → passed to browser.launch(**args)
#   browser_context_args      → passed to browser.new_context(**args)
#
# By overriding them here we bridge config.properties (HEADLESS, SLOW_MO,
# VIEWPORT etc.) into pytest-playwright, which otherwise ignores our file.
#
# HEADLESS PRIORITY ORDER:
#   1. CLI --headed flag          ← highest (user typed it explicitly)
#   2. config.properties HEADLESS ← our setting
#   3. playwright default (True)  ← lowest
# ══════════════════════════════════════════════════════════════════════════════

@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args: dict) -> dict:
    """
    Override pytest-playwright's browser launch arguments.

    scope="session" must match pytest-playwright's scope for this fixture.

    Injects:
      headless → config.properties HEADLESS=true/false
                 Skipped when --headed is on the CLI (pytest-playwright
                 already sets headless:False in its own dict in that case).
      slow_mo  → config.properties SLOW_MO value (ms per action)

    HOW TO SHOW THE BROWSER UI:
      Option A (one-off):    pytest --headed
      Option B (permanent):  set HEADLESS=false in config/config.properties
    """
    # If --headed was passed, playwright already has headless:False — honour it
    already_headed = not browser_type_launch_args.get("headless", True)
    headless = False if already_headed else cfg.is_headless()

    return {
        **browser_type_launch_args,
        "headless": headless,
        "slow_mo":  cfg.get_slow_mo(),
    }


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args: dict) -> dict:
    """
    Override pytest-playwright's browser context arguments.

    A browser context = one isolated incognito-style session per test.
    We apply viewport size and locale from config.properties here.
    """
    viewport = cfg.get_viewport()
    return {
        **browser_context_args,
        "viewport": {"width": viewport["width"], "height": viewport["height"]},
        "ignore_https_errors": True,
        "locale":      "en-US",
        "timezone_id": "America/New_York",
    }


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 4: PAGE CONFIGURATION HOOK
#
# pytest-playwright provides the `page` fixture.
# We CONFIGURE that page (timeouts) via this autouse fixture.
# ══════════════════════════════════════════════════════════════════════════════

@pytest.fixture(autouse=True)
def configure_page_timeouts(page: Page):
    """
    Apply timeout settings from config.properties to every test's page.

    autouse=True → runs for every test automatically, no explicit request needed.

    pytest-playwright creates the `page` fixture; we receive it here and
    apply our configuration before the test body runs.
    """
    page.set_default_timeout(cfg.get_default_timeout())
    page.set_default_navigation_timeout(cfg.get_page_load_timeout())

    log.debug(
        f"⚙️  Page timeouts → action={cfg.get_default_timeout()}ms "
        f"| nav={cfg.get_page_load_timeout()}ms"
    )

    yield  # Test body runs here
    # No teardown needed — pytest-playwright closes the page automatically


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 4: PAGE OBJECT FIXTURES
#
# These wrap pytest-playwright's built-in `page` fixture inside our
# Page Object classes. Tests declare them as parameters and receive
# ready-to-use, already-navigated page objects.
#
# FIXTURE CHAIN:
#   pytest-playwright provides: page (raw Playwright Page)
#   We build on top:            home_page, search_page, login_page
#
# IMPORTANT: Both page objects in a test share the SAME `page` instance
# (same browser tab). Navigation by one is visible to the other.
# ══════════════════════════════════════════════════════════════════════════════

@pytest.fixture()
def home_page(page: Page) -> HomePage:
    """
    Provides a HomePage instance already navigated to the base URL
    with any cookie/popup banners dismissed.

    Built on pytest-playwright's `page` fixture — no need to manage
    browser lifecycle yourself.

    Example:
        def test_logo_visible(home_page):
            assert home_page.is_logo_visible()
    """
    hp = HomePage(page)
    hp.open()           # Navigate to base URL from config.properties
    hp.dismiss_popups() # Dismiss cookie banners / email popups
    log.info("🏠 [fixture] home_page ready")
    return hp


@pytest.fixture()
def search_page(page: Page) -> SearchPage:
    """
    Provides a SearchPage instance (not pre-navigated).

    Tests use this AFTER performing a search via home_page.
    Shares the same `page` tab as home_page.

    Example:
        def test_search(home_page, search_page):
            home_page.search("plates")
            search_page.wait_for_results()
            assert search_page.get_product_count() > 0
    """
    log.info("🔍 [fixture] search_page ready")
    return SearchPage(page)


@pytest.fixture()
def login_page(page: Page) -> LoginPage:
    """
    Provides a LoginPage instance already navigated to the login URL.

    Example:
        def test_login(login_page):
            login_page.login(email, password)
            assert login_page.is_logged_in()
    """
    lp = LoginPage(page)
    lp.open()
    log.info("🔐 [fixture] login_page ready")
    return lp


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 5: FAILURE SCREENSHOT HOOK
#
# Equivalent to ITestListener.onTestFailure() in TestNG/Java.
# Automatically captures a full-page screenshot when any test FAILS.
# ══════════════════════════════════════════════════════════════════════════════

@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """
    After each test CALL phase: capture screenshot if test failed.

    The screenshot is saved to screenshots/failures/<test_name>_<timestamp>.png
    and attached to the pytest-html report as an inline image.

    HOW HOOKWRAPPER WORKS:
      `yield` runs the test. After it, we inspect the result.
      tryfirst=True means we run before any other hook for this event.
    """
    outcome = yield
    report = outcome.get_result()

    # Only act on the 'call' phase (actual test body), not setup/teardown
    if report.when == "call" and report.failed:

        # Get the raw Playwright `page` fixture from this test's fixtures
        page_fixture: Page = item.funcargs.get("page")

        if page_fixture is None:
            return  # Test didn't use a browser page

        # Build a clean Windows-safe filename from the pytest node ID
        # node ID: "tests/test_home.py::TestHome::test_logo"
        # filename: "tests_test_home_py__TestHome__test_logo"
        test_name = (
            item.nodeid
            .replace("::", "__")
            .replace("/", "_")
            .replace("\\", "_")
            .replace(".py", "_py")
        )

        log.warning(f"💥 FAILED: {item.nodeid} — capturing screenshot")

        screenshot_path = ScreenshotUtils.capture_on_failure(
            page=page_fixture,
            test_name=test_name
        )

        # Attach screenshot as inline image in the pytest-html report
        if screenshot_path and os.path.exists(screenshot_path):
            try:
                from pytest_html import extras
                extra = getattr(report, "extras", [])
                extra.append(extras.image(screenshot_path))
                report.extras = extra
            except (ImportError, Exception) as e:
                log.debug(f"⚠️  Could not attach screenshot to report: {e}")


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 6: HTML REPORT — ENVIRONMENT TABLE
#
# Environment data is set in pytest_configure via config._metadata above.
# pytest-html 4.x reads _metadata automatically — no separate hook needed.
#
# ✗ pytest_html_env_table  → does NOT exist in pytest-html 4.x (causes INTERNALERROR)
# ✓ config._metadata       → the correct approach for pytest-html 3.x and 4.x
# ══════════════════════════════════════════════════════════════════════════════
