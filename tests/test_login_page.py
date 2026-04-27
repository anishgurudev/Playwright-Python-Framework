# ============================================================
# tests/test_login_page.py — Login / Authentication Tests
# Equivalent to LoginPageTests.java in the Java framework
#
# CREDENTIAL STRATEGY:
#   Tests pull credentials from testData.json (never hardcoded).
#   Sensitive data (real passwords) should come from env vars
#   or a secrets manager — never committed to source control.
#
# TEST CATEGORIES:
#   smoke      → Login page loads, basic form works
#   regression → Error states, validation, remember me, OTP
#   login      → All login-specific tests (custom marker)
# ============================================================

import pytest

# LoginPage is imported for type hints only — fixture is provided by conftest.py
from pages.login_page import LoginPage
from utils.data_utils import DataUtils

# ── Load test data once for the module ────────────────────────────────────────
# DataUtils reads from test_data/testData.json
# This avoids repeating data in every test
_data = DataUtils.load_json("testData.json")
_login_data = _data.get("login", {})

# Extract data with safe defaults (tests fail clearly if data is missing)
VALID_EMAIL    = _login_data.get("valid_email", "")
VALID_PASSWORD = _login_data.get("valid_password", "")
INVALID_EMAIL  = _login_data.get("invalid_email", "wrong@test.com")
INVALID_PASS   = _login_data.get("invalid_password", "WrongPass123!")
LOCKED_EMAIL   = _login_data.get("locked_email", "")


# ── Note on login_page fixture ─────────────────────────────────────────────────
# The `login_page` fixture is provided by conftest.py (project root).
# It is available to ALL test files automatically — no local declaration needed.
# conftest.py: LoginPage(page).open() → already on login page when injected.

class TestLoginPage:
    """Test suite for Login / Authentication functionality."""

    # ── Smoke Tests ─────────────────────────────────────────────────────────────

    @pytest.mark.smoke
    @pytest.mark.login
    def test_login_page_loads(self, login_page: LoginPage):
        """
        Verify the login page renders with all key elements.

        This is the most basic test — if this fails, everything fails.
        """
        assert login_page.is_on_login_page(), \
            "Login page should have email input and login button visible"

    @pytest.mark.smoke
    @pytest.mark.login
    def test_login_page_title(self, login_page: LoginPage):
        """Verify the page title includes a login-related keyword."""
        title = login_page.get_title().lower()
        assert any(keyword in title for keyword in ["login", "sign in", "account"]), \
            f"Login page title should contain login keyword. Got: '{title}'"

    # ── Valid Login ────────────────────────────────────────────────────────────

    @pytest.mark.smoke
    @pytest.mark.login
    @pytest.mark.skipif(not VALID_EMAIL, reason="Valid credentials not configured in testData.json")
    def test_valid_login_succeeds(self, login_page: LoginPage):
        """
        Verify a user can log in with valid credentials.

        @skipif ensures this test is skipped (not failed) if no
        credentials are configured — avoids false failures in CI
        where secrets aren't set up.
        """
        login_page.login_and_wait(VALID_EMAIL, VALID_PASSWORD)

        assert login_page.is_logged_in(), \
            f"Login with valid credentials should redirect to dashboard"

    @pytest.mark.regression
    @pytest.mark.login
    @pytest.mark.skipif(not VALID_EMAIL, reason="Valid credentials not configured")
    def test_welcome_message_shows_after_login(self, login_page: LoginPage):
        """Verify a personalised welcome message appears after successful login."""
        login_page.login_and_wait(VALID_EMAIL, VALID_PASSWORD)

        welcome = login_page.get_welcome_text()
        # Welcome text should not be empty — could be 'Hello, Anish' or similar
        assert len(welcome) > 0, "Welcome message should appear after login"

    # ── Invalid Login ──────────────────────────────────────────────────────────

    @pytest.mark.regression
    @pytest.mark.login
    def test_invalid_password_shows_error(self, login_page: LoginPage):
        """
        Verify an error message appears for incorrect password.

        WHAT WE'RE TESTING:
          - Site does NOT accept wrong password
          - Error message is shown to the user (not a silent failure)
          - User is NOT redirected to the dashboard
        """
        login_page.login(INVALID_EMAIL, INVALID_PASS)

        # Give page time to show error
        login_page.page.wait_for_timeout(2000)

        error = login_page.get_error_message()
        assert len(error) > 0, \
            "An error message should appear for invalid credentials"

        assert not login_page.is_logged_in(), \
            "User should NOT be logged in after invalid credentials"

    @pytest.mark.regression
    @pytest.mark.login
    def test_empty_email_shows_error(self, login_page: LoginPage):
        """
        Verify submitting with empty email shows validation error.

        Tests HTML5 validation and/or server-side validation.
        """
        # Submit without filling email
        login_page.enter_password("SomePassword123").click_login()
        login_page.page.wait_for_timeout(1500)

        # Should still be on login page (not redirected)
        assert login_page.is_on_login_page(), \
            "Submitting with empty email should keep user on login page"

    @pytest.mark.regression
    @pytest.mark.login
    def test_empty_password_shows_error(self, login_page: LoginPage):
        """Verify submitting with empty password shows validation."""
        login_page.enter_email("someone@example.com").click_login()
        login_page.page.wait_for_timeout(1500)

        assert login_page.is_on_login_page(), \
            "Submitting with empty password should keep user on login page"

    # ── Show / Hide Password Toggle ────────────────────────────────────────────

    @pytest.mark.regression
    @pytest.mark.login
    def test_password_field_is_masked_by_default(self, login_page: LoginPage):
        """
        Verify the password field type is 'password' (masked) by default.

        Security requirement: passwords must not be visible without
        explicit user action.
        """
        input_type = login_page.get_password_input_type()
        assert input_type == "password", \
            f"Password field should be masked by default (type='password'), got: '{input_type}'"

    @pytest.mark.regression
    @pytest.mark.login
    def test_show_password_toggle_reveals_text(self, login_page: LoginPage):
        """
        Verify clicking the eye icon changes field type from 'password' to 'text'.

        This tests the show/hide password feature UX.
        """
        # Type a password first (toggle may only work when field has content)
        login_page.enter_password("TestPassword123!")

        # Toggle visibility
        login_page.toggle_show_password()

        # Field type should now be 'text' (password visible)
        input_type = login_page.get_password_input_type()
        assert input_type == "text", \
            f"After toggle, password field should be type='text', got: '{input_type}'"

    # ── Navigation Links ───────────────────────────────────────────────────────

    @pytest.mark.regression
    @pytest.mark.login
    def test_forgot_password_link_navigates(self, login_page: LoginPage):
        """Verify 'Forgot Password' link navigates to the password reset page."""
        login_page.click_forgot_password()

        current_url = login_page.get_current_url().lower()
        # Different sites use different URL patterns
        assert any(keyword in current_url for keyword in ["forgot", "reset", "recover"]), \
            f"Forgot password link should navigate to reset page. URL: {current_url}"

    @pytest.mark.regression
    @pytest.mark.login
    def test_create_account_link_navigates(self, login_page: LoginPage):
        """Verify 'Create Account' link navigates to the registration page."""
        login_page.click_create_account()

        current_url = login_page.get_current_url().lower()
        assert any(keyword in current_url for keyword in ["register", "create", "signup"]), \
            f"Create account link should navigate to registration. URL: {current_url}"

    # ── Parameterized Invalid Credential Tests ─────────────────────────────────

    @pytest.mark.regression
    @pytest.mark.login
    @pytest.mark.parametrize("email,password,scenario", [
        ("notanemail",          "Password1!",  "invalid email format"),
        ("valid@test.com",      "",            "empty password"),
        ("",                    "Password1!",  "empty email"),
        ("nonexist@test.com",   "WrongPass1!", "non-existent account"),
    ])
    def test_various_invalid_inputs(
        self,
        login_page: LoginPage,
        email: str,
        password: str,
        scenario: str
    ):
        """
        Data-driven test: multiple invalid input combinations.

        Each row tests a different invalid scenario — all should fail login.
        The `scenario` parameter is used only in the failure message.
        """
        login_page.login(email, password)
        login_page.page.wait_for_timeout(2000)

        assert not login_page.is_logged_in(), \
            f"User should NOT be logged in for scenario: '{scenario}'"
