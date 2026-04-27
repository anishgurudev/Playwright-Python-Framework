# ============================================================
# config/config_reader.py — Configuration Reader
# Equivalent to ConfigReader.java in the Java framework
#
# PURPOSE:
#   Single source of truth for all configuration values.
#   Tests and utilities import from here — never hardcode values.
#
# DESIGN: Singleton pattern — config is loaded once, reused everywhere
# ============================================================

import configparser  # Built-in Python library to parse .properties / .ini files
import os            # For path resolution — works on Windows, Mac, Linux

# ── Singleton holder ──────────────────────────────────────────────────────────
# _config is a module-level variable. Python imports are cached, so this
# effectively gives us a singleton — config is read ONCE per test session.
_config = None


def _load_config() -> configparser.ConfigParser:
    """
    Internal function: reads config.properties from disk.

    Why configparser?
    - Handles [section] headers, key=value pairs, and comments (#)
    - Works with Java-style .properties files (with a [DEFAULT] trick)
    - Built into Python — no extra install needed

    Returns:
        configparser.ConfigParser: Parsed configuration object
    """
    global _config

    # Only load once (singleton behaviour)
    if _config is None:
        _config = configparser.ConfigParser()

        # Build an absolute path to config.properties regardless of where
        # pytest is run from. __file__ = this file's path, go up one level.
        config_path = os.path.join(
            os.path.dirname(__file__),   # .../config/
            "config.properties"
        )

        # configparser requires at least one [section] header.
        # We inject a fake [DEFAULT] so plain key=value files work.
        with open(config_path, "r") as f:
            raw_content = "[DEFAULT]\n" + f.read()

        _config.read_string(raw_content)

    return _config


# ── Public accessor functions ─────────────────────────────────────────────────
# Each function is named get_<key>() — mirrors Java's ConfigReader.getBrowser() etc.

def get_browser() -> str:
    """Returns browser name: chromium | firefox | webkit"""
    return _load_config()["DEFAULT"].get("BROWSER", "chromium").strip()


def get_url() -> str:
    """Returns the base URL of the application under test"""
    return _load_config()["DEFAULT"].get("URL", "https://example.com").strip()


def get_default_timeout() -> int:
    """Returns Playwright's default action timeout in milliseconds"""
    return int(_load_config()["DEFAULT"].get("DEFAULT_TIMEOUT", "30000"))


def get_explicit_wait() -> int:
    """Returns explicit wait timeout in milliseconds"""
    return int(_load_config()["DEFAULT"].get("EXPLICIT_WAIT", "10000"))


def get_page_load_timeout() -> int:
    """Returns page/navigation load timeout in milliseconds"""
    return int(_load_config()["DEFAULT"].get("PAGE_LOAD_TIMEOUT", "30000"))


def get_max_retry() -> int:
    """Returns number of test retry attempts on failure"""
    return int(_load_config()["DEFAULT"].get("MAX_RETRY", "1"))


def get_env() -> str:
    """Returns environment label (e.g., Production, Staging)"""
    return _load_config()["DEFAULT"].get("ENV", "Production").strip()


def is_headless() -> bool:
    """
    Returns True if tests should run without a visible browser window.
    Always True in CI (detected via CI environment variable).
    """
    # If running in CI/CD pipeline (GitHub Actions, Jenkins, etc.), force headless
    if os.environ.get("CI"):
        return True
    value = _load_config()["DEFAULT"].get("HEADLESS", "false").strip().lower()
    return value == "true"


def get_screenshot_on() -> str:
    """Returns screenshot capture strategy: always | on_failure | never"""
    return _load_config()["DEFAULT"].get("SCREENSHOT_ON", "on_failure").strip()


def get_log_level() -> str:
    """Returns logging level: DEBUG | INFO | WARNING | ERROR"""
    return _load_config()["DEFAULT"].get("LOG_LEVEL", "INFO").strip()


def get_slow_mo() -> int:
    """Returns slow-motion delay in ms (0 = full speed)"""
    return int(_load_config()["DEFAULT"].get("SLOW_MO", "0"))


def get_viewport() -> dict:
    """Returns viewport dimensions as {'width': int, 'height': int}"""
    cfg = _load_config()["DEFAULT"]
    return {
        "width": int(cfg.get("VIEWPORT_WIDTH", "1920")),
        "height": int(cfg.get("VIEWPORT_HEIGHT", "1080"))
    }
