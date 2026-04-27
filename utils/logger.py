# ============================================================
# utils/logger.py — Centralized Logging Utility
# Equivalent to Log4j2 configuration in the Java framework
#
# LIBRARY: loguru — far simpler than Python's built-in logging
#   - Colored output in terminal
#   - Automatic file rotation (no size blowup)
#   - Thread-safe out of the box
#   - One-liner setup vs Log4j2's XML config
#
# USAGE (in any file):
#   from utils.logger import log
#   log.info("Clicked search button")
#   log.error("Element not found: {selector}", selector=".btn")
# ============================================================

import sys
import os
from datetime import datetime
from loguru import logger as _loguru_logger  # Import the raw loguru logger

from config.config_reader import get_log_level


def _setup_logger():
    """
    Configure loguru with:
      1. Console handler  — colored, human-readable output in terminal
      2. File handler     — timestamped log file per session in /logs/

    Called once at module import. Returns the configured logger.
    """

    # ── Remove loguru's default handler (plain stderr output) ──────────────────
    _loguru_logger.remove()

    # ── Console Handler ────────────────────────────────────────────────────────
    # Format breakdown:
    #   {time:HH:mm:ss}  → readable time (not full ISO)
    #   {level: <8}      → level name padded to 8 chars (INFO    , WARNING )
    #   {name}           → module name (e.g., utils.action_utils)
    #   {function}       → calling function name
    #   {line}           → line number
    #   {message}        → the actual log message
    _loguru_logger.add(
        sys.stdout,
        level=get_log_level(),
        colorize=True,
        format=(
            "<green>{time:HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
            "<level>{message}</level>"
        )
    )

    # ── File Handler ───────────────────────────────────────────────────────────
    # Creates a new log file each test session with a timestamp in the name.
    # rotation="10 MB" → starts a new file when current hits 10MB
    # retention="7 days" → auto-deletes log files older than 7 days
    logs_dir = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),  # project root
        "logs"
    )
    os.makedirs(logs_dir, exist_ok=True)  # Create /logs/ if it doesn't exist

    # Timestamp: 2024-06-15_14-30-00  (colons replaced — invalid in Windows filenames)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    log_file = os.path.join(logs_dir, f"test_run_{timestamp}.log")

    _loguru_logger.add(
        log_file,
        level="DEBUG",          # File captures everything; console respects config
        rotation="10 MB",       # New file after 10MB
        retention="7 days",     # Auto-clean old logs
        compression="zip",      # Compress rotated logs to save space
        format=(
            "{time:YYYY-MM-DD HH:mm:ss.SSS} | "
            "{level: <8} | "
            "{name}:{function}:{line} | "
            "{message}"
        )
    )

    return _loguru_logger


# ── Module-level singleton ─────────────────────────────────────────────────────
# 'log' is what every other module imports.
# Because Python caches module imports, setup runs exactly once per session.
#
#   from utils.logger import log
#   log.info("Hello")
log = _setup_logger()
