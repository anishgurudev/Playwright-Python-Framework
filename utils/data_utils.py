# ============================================================
# utils/data_utils.py — Test Data Management Utility
# Equivalent to Apache POI + JSON-simple in the Java framework
#
# PURPOSE:
#   Centralised data loading for tests. Tests should NEVER
#   hardcode values — all data comes from this layer.
#
# SUPPORTED SOURCES:
#   1. JSON files  → testData.json (primary data store)
#   2. CSV files   → Tabular test data (data-driven testing)
#   3. Environment variables → Secrets (passwords, API keys)
#   4. Runtime generators → Random data for unique test runs
#
# USAGE:
#   from utils.data_utils import DataUtils
#
#   # Load full JSON file
#   data = DataUtils.load_json("testData.json")
#   email = data["login"]["valid_email"]
#
#   # Quick access to a nested value
#   email = DataUtils.get("login.valid_email")
#
#   # Random unique email for registration tests
#   email = DataUtils.generate_email()
# ============================================================

import json
import csv
import os
import random
import string
import re
from datetime import datetime
from typing import Any, Optional

from utils.logger import log


class DataUtils:
    """
    Static utility class for test data access.

    All methods are @staticmethod so you can call them without instantiating:
        DataUtils.load_json("testData.json")
        DataUtils.get("login.email")
    """

    # Path to the test_data/ directory (relative to project root)
    _DATA_DIR = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),  # project root
        "test_data"
    )

    # In-memory cache: loaded JSON files stay in memory for the session
    # Avoids re-reading the same file on every test
    _cache: dict = {}

    # ── JSON Data Loading ──────────────────────────────────────────────────────

    @classmethod
    def load_json(cls, filename: str) -> dict:
        """
        Load a JSON test data file and return it as a Python dictionary.

        CACHING: The file is read once per session and cached in memory.
        If the file changes during a run, call load_json(filename, force=True).

        Args:
            filename: Just the filename (e.g., "testData.json").
                      Looks in the test_data/ directory automatically.

        Returns:
            Dictionary containing all data from the JSON file.

        Raises:
            FileNotFoundError: If the file doesn't exist
            json.JSONDecodeError: If the JSON is malformed

        Example:
            data = DataUtils.load_json("testData.json")
            email = data["login"]["valid_email"]
        """
        # Check in-memory cache first
        if filename in cls._cache:
            return cls._cache[filename]

        filepath = os.path.join(cls._DATA_DIR, filename)

        if not os.path.exists(filepath):
            raise FileNotFoundError(
                f"Test data file not found: {filepath}\n"
                f"Expected location: {cls._DATA_DIR}/{filename}"
            )

        log.debug(f"📂 Loading test data: {filepath}")

        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        cls._cache[filename] = data
        log.debug(f"✅ Loaded {len(data)} top-level keys from {filename}")
        return data

    @classmethod
    def get(cls, dot_path: str, default: Any = None, source: str = "testData.json") -> Any:
        """
        Get a nested value from testData.json using dot notation.

        This is a convenience shortcut for load_json + nested dict access.
        Much cleaner than: data["login"]["credentials"]["valid_email"]

        Args:
            dot_path: Dot-separated path to the value (e.g., "login.valid_email")
            default:  Value to return if path doesn't exist (default: None)
            source:   JSON filename to load from (default: "testData.json")

        Returns:
            The value at the path, or `default` if not found.

        Examples:
            email = DataUtils.get("login.valid_email")
            terms = DataUtils.get("search.valid_terms")  # Returns a list
            count = DataUtils.get("search.expected_results.plates.min_count")
        """
        try:
            data = cls.load_json(source)

            # Walk through each key in the dot path
            # "login.valid_email" → data["login"]["valid_email"]
            keys = dot_path.split(".")
            value = data

            for key in keys:
                if isinstance(value, dict):
                    value = value[key]
                else:
                    # Path goes deeper than the data structure
                    log.warning(f"⚠️  Key '{key}' not accessible in path '{dot_path}'")
                    return default

            # Override with environment variable if set
            # ENV pattern: TEST_DATA_LOGIN_VALID_EMAIL overrides login.valid_email
            env_key = "TEST_DATA_" + dot_path.upper().replace(".", "_")
            env_value = os.environ.get(env_key)
            if env_value is not None:
                log.debug(f"🌿 Using ENV override for '{dot_path}': {env_key}")
                return env_value

            return value

        except (KeyError, TypeError):
            log.debug(f"⚠️  Path '{dot_path}' not found in {source}, using default: {default}")
            return default

    # ── CSV Data Loading ───────────────────────────────────────────────────────

    @classmethod
    def load_csv(cls, filename: str) -> list[dict]:
        """
        Load a CSV file as a list of dictionaries.

        Each row becomes a dict with column headers as keys.
        Useful for data-driven tests with many rows.

        Args:
            filename: CSV filename in test_data/ (e.g., "search_terms.csv")

        Returns:
            List of dicts, one per CSV row.

        CSV format example (search_terms.csv):
            term,min_expected,category
            plates,10,dinnerware
            glasses,5,drinkware

        Returns:
            [
                {"term": "plates", "min_expected": "10", "category": "dinnerware"},
                {"term": "glasses", "min_expected": "5",  "category": "drinkware"},
            ]
        """
        filepath = os.path.join(cls._DATA_DIR, filename)

        if not os.path.exists(filepath):
            raise FileNotFoundError(f"CSV not found: {filepath}")

        log.debug(f"📂 Loading CSV: {filepath}")
        rows = []

        with open(filepath, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Strip whitespace from all values (common CSV issue)
                rows.append({k: v.strip() for k, v in row.items()})

        log.debug(f"✅ Loaded {len(rows)} rows from {filename}")
        return rows

    # ── Environment Variable Access ────────────────────────────────────────────

    @staticmethod
    def get_env(key: str, default: str = "") -> str:
        """
        Get a value from environment variables.

        WHEN TO USE:
          - Credentials that should NEVER be in source control
          - CI/CD pipeline values (API keys, test account passwords)
          - Values that differ between local and CI environments

        Args:
            key:     Environment variable name (e.g., "TEST_USER_PASSWORD")
            default: Fallback if env var is not set

        Example:
            password = DataUtils.get_env("TEST_USER_PASSWORD")
            api_key  = DataUtils.get_env("API_KEY")

        CI Setup (GitHub Actions example):
            env:
              TEST_USER_EMAIL: ${{ secrets.TEST_USER_EMAIL }}
              TEST_USER_PASSWORD: ${{ secrets.TEST_USER_PASSWORD }}
        """
        value = os.environ.get(key, default)
        if not value:
            log.debug(f"⚠️  ENV '{key}' not set — using default: '{default}'")
        return value

    @staticmethod
    def get_credentials() -> tuple[str, str]:
        """
        Get test user credentials from environment variables.

        Priority order:
          1. Environment variables (TEST_USER_EMAIL, TEST_USER_PASSWORD)
          2. testData.json login.valid_email and login.valid_password

        Returns:
            Tuple of (email, password)

        Security: Logs that credentials were found, but NEVER logs the values.
        """
        email = (
            os.environ.get("TEST_USER_EMAIL")
            or DataUtils.get("login.valid_email")
        )
        password = (
            os.environ.get("TEST_USER_PASSWORD")
            or DataUtils.get("login.valid_password")
        )

        if email and password:
            log.debug("🔐 Test credentials loaded successfully")
        else:
            log.warning("⚠️  Test credentials not configured — login tests may be skipped")

        return email or "", password or ""

    # ── Test Data Generators ───────────────────────────────────────────────────
    # Generate unique, random data to avoid collisions between test runs.
    # Essential for tests that create resources (accounts, orders, etc.)

    @staticmethod
    def generate_email(prefix: str = "auto_test") -> str:
        """
        Generate a unique email address for registration tests.

        Format: auto_test_20240615_143000_abc12@mailinator.com
          - Timestamp: ensures uniqueness per run
          - Random suffix: ensures uniqueness within the same second
          - mailinator.com: public temp email domain (no inbox needed)

        Args:
            prefix: Email prefix (default: "auto_test")

        Returns:
            Unique email string

        Example:
            email = DataUtils.generate_email("new_user")
            # → "new_user_20240615_143022_x7k3q@mailinator.com"
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        random_suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=5))
        email = f"{prefix}_{timestamp}_{random_suffix}@mailinator.com"
        log.debug(f"📧 Generated email: {email}")
        return email

    @staticmethod
    def generate_password(length: int = 12) -> str:
        """
        Generate a random password meeting common requirements:
          - Minimum 12 characters
          - At least 1 uppercase, 1 lowercase, 1 digit, 1 special char

        Args:
            length: Total password length (minimum 12 recommended)

        Returns:
            Random password string
        """
        # Ensure at least one of each required character type
        chars = [
            random.choice(string.ascii_uppercase),   # 1 uppercase
            random.choice(string.ascii_lowercase),   # 1 lowercase
            random.choice(string.digits),            # 1 digit
            random.choice("!@#$%^&*"),               # 1 special char
        ]
        # Fill remaining length with random mix
        all_chars = string.ascii_letters + string.digits + "!@#$%^&*"
        chars += random.choices(all_chars, k=max(0, length - 4))

        # Shuffle so required chars aren't always at the start
        random.shuffle(chars)
        password = "".join(chars)
        log.debug(f"🔑 Generated password (length={length})")  # Don't log the actual password
        return password

    @staticmethod
    def generate_name(first_only: bool = False) -> str:
        """
        Generate a random human-readable test name.

        Args:
            first_only: If True, returns only first name

        Returns:
            "FirstName LastName" or "FirstName"
        """
        first_names = ["Alice", "Bob", "Charlie", "Diana", "Edward",
                       "Fiona", "George", "Hannah", "Ivan", "Julia"]
        last_names  = ["Smith", "Johnson", "Williams", "Brown", "Jones",
                       "Garcia", "Miller", "Davis", "Wilson", "Taylor"]

        first = random.choice(first_names)
        if first_only:
            return first
        return f"{first} {random.choice(last_names)}"

    @staticmethod
    def generate_phone() -> str:
        """Generate a random US-format phone number: (555) 123-4567."""
        area = random.randint(200, 999)
        prefix = random.randint(100, 999)
        line = random.randint(1000, 9999)
        return f"({area}) {prefix}-{line}"

    @staticmethod
    def generate_random_string(length: int = 8, lowercase: bool = True) -> str:
        """
        Generate a random alphanumeric string.

        Useful for:
          - Unique product search terms
          - Comment text
          - Any field that needs unique content

        Args:
            length:    Character count
            lowercase: If True, uses only lowercase letters

        Returns:
            Random alphanumeric string
        """
        charset = string.ascii_lowercase if lowercase else string.ascii_letters
        charset += string.digits
        return "".join(random.choices(charset, k=length))

    # ── Validation Helpers ─────────────────────────────────────────────────────

    @staticmethod
    def is_valid_email(email: str) -> bool:
        """
        Simple email format validation using regex.

        Note: This validates FORMAT only, not deliverability.
        Use for test data quality checks.
        """
        pattern = r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$"
        return bool(re.match(pattern, email))

    @staticmethod
    def is_valid_price(price_str: str) -> bool:
        """
        Validate that a price string matches the expected format.

        Accepts: "$12.99", "12.99", "$1,234.56"
        Rejects: "free", "N/A", "", "price"
        """
        clean = price_str.strip().replace(",", "").replace("$", "")
        try:
            float(clean)
            return True
        except ValueError:
            return False
