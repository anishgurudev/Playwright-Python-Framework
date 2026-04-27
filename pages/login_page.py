# ============================================================
# pages/login_page.py — Login Page Object
# Equivalent to LoginPage.java in the Java framework
#
# RESPONSIBILITIES:
#   1. Navigate to the login page
#   2. Fill credentials (from test data — NEVER hardcoded)
#   3. Submit login form
#   4. Handle OTP step if triggered
#   5. Return readable state: is_logged_in(), get_error_message()
#
# DESIGN:
#   All methods return `self` (fluent interface) so tests can chain:
#     login_page.open().enter_email(email).enter_password(pwd).submit()
# ============================================================

from playwright.sync_api import Page

from base.base_page import BasePage
from locators.login_page_locators import LoginPageLocators
from utils.logger import log

LOC = LoginPageLocators


class LoginPage(BasePage):
    """
    Page Object for the Login / Sign-In page.

    ANTI-PATTERN REMINDER:
      ✗ NEVER hardcode credentials in this file or any page file
      ✓ Receive credentials as parameters from test data layer
    """

    def __init__(self, page: Page):
        super().__init__(page)

        # ── Locators ──────────────────────────────────────────────────────────
        self.email_input      = self.locate(LOC.EMAIL_INPUT)
        self.password_input   = self.locate(LOC.PASSWORD_INPUT)
        self.login_button     = self.locate(LOC.LOGIN_BUTTON)
        self.error_message    = self.locate(LOC.ERROR_MESSAGE)
        self.account_dash     = self.locate(LOC.ACCOUNT_DASHBOARD)
        self.welcome_message  = self.locate(LOC.WELCOME_MESSAGE)
        self.forgot_password  = self.locate(LOC.FORGOT_PASSWORD_LINK)
        self.create_account   = self.locate(LOC.CREATE_ACCOUNT_LINK)
        self.remember_me      = self.locate(LOC.REMEMBER_ME_CHECKBOX)
        self.show_password    = self.locate(LOC.SHOW_PASSWORD_TOGGLE)
        self.logout_button    = self.locate(LOC.LOGOUT_BUTTON)

    # ── Navigation ─────────────────────────────────────────────────────────────

    def open(self) -> "LoginPage":
        """
        Navigate directly to the login page.

        The path is read from LoginPageLocators.LOGIN_PAGE_URL_PATH
        so changing the URL only requires updating the locator file.
        """
        log.info("🔐 Opening Login page")
        self.navigate(LOC.LOGIN_PAGE_URL_PATH)
        # Verify we're on the login page
        self.waits.wait_for_visible(
            self.email_input,
            description="Email input (confirms login page loaded)"
        )
        return self

    # ── Form Interaction ───────────────────────────────────────────────────────

    def enter_email(self, email: str) -> "LoginPage":
        """
        Type the email address into the email field.

        Args:
            email: User's email address (e.g., "testuser@example.com")
        """
        log.info(f"📧 Entering email: {email}")
        self.actions.fill(self.email_input, email, "Email Input")
        return self

    def enter_password(self, password: str) -> "LoginPage":
        """
        Type the password. Logged as '***' — never logs actual password.

        Args:
            password: Account password (comes from test data, never hardcoded)
        """
        log.info("🔑 Entering password: [REDACTED]")
        self.actions.fill(self.password_input, password, "Password Input")
        return self

    def toggle_show_password(self) -> "LoginPage":
        """Click the eye icon to reveal/hide the password field."""
        log.info("👁️  Toggling password visibility")
        self.actions.click(self.show_password, "Show Password Toggle")
        return self

    def check_remember_me(self) -> "LoginPage":
        """Check the 'Keep me logged in' checkbox."""
        log.info("☑️  Checking 'Remember Me'")
        self.actions.check(self.remember_me, "Remember Me")
        return self

    def click_login(self) -> "LoginPage":
        """
        Click the Sign In / Login button to submit credentials.

        After clicking, the page may:
          a) Redirect to account dashboard (success)
          b) Show an OTP input (2FA required)
          c) Show an error message (invalid credentials)
        """
        log.info("🖱️  Clicking Login button")
        self.actions.click(self.login_button, "Login Button")
        return self

    # ── High-Level Composite Actions ───────────────────────────────────────────

    def login(self, email: str, password: str) -> "LoginPage":
        """
        Complete login flow: email → password → submit.

        This is the PRIMARY method tests use for logging in.
        Combines enter_email + enter_password + click_login.

        Args:
            email:    User account email
            password: User account password

        Returns:
            self — caller then checks is_logged_in() or get_error_message()

        Example:
            login_page.open().login(email, password)
            assert login_page.is_logged_in()
        """
        log.info(f"🔐 Performing login for: {email}")
        return (
            self.enter_email(email)
                .enter_password(password)
                .click_login()
        )

    def login_and_wait(self, email: str, password: str, timeout_ms: int = 10000) -> "LoginPage":
        """
        Login and wait for the account dashboard to appear.

        Use this when you need to confirm login before continuing.
        Uses retry for cases where the redirect is slow.
        """
        self.login(email, password)

        # Wait for either: success (dashboard) OR failure (error message)
        self.waits.wait_and_retry(
            action=lambda: (
                # Condition: dashboard visible OR error visible
                self.account_dash.is_visible() or self.error_message.is_visible()
            ),
            description="login result (success or error)",
            retries=5,
            delay_ms=1000
        )
        return self

    # ── OTP / 2FA Handling ─────────────────────────────────────────────────────

    def is_otp_step_visible(self) -> bool:
        """
        Returns True if the OTP/2FA verification step is showing.

        After login, check this to know whether OTP is required
        before the account dashboard appears.
        """
        otp_input = self.locate(LOC.OTP_INPUT)
        otp_digits = self.locate(LOC.OTP_DIGIT_INPUTS)
        return otp_input.is_visible() or otp_digits.count() > 0

    def enter_otp(self, otp_code: str) -> "LoginPage":
        """
        Enter the OTP code into the verification field(s).

        Handles two layouts:
          1. Single input box — fill the whole code at once
          2. Split digit boxes — type each digit into its own box

        Args:
            otp_code: 6-digit OTP code (e.g., "123456")
                      Typically retrieved via EmailUtils.get_otp_from_email()
        """
        log.info(f"🔢 Entering OTP: {otp_code}")

        # Check which OTP layout is present
        single_input = self.locate(LOC.OTP_INPUT)
        digit_inputs = self.locate(LOC.OTP_DIGIT_INPUTS)

        if single_input.is_visible():
            # Single input box — type entire code
            self.actions.fill(single_input, otp_code, "OTP Input")

        elif digit_inputs.count() > 0:
            # Split digit boxes — type each digit individually
            # Each box auto-advances focus to the next on input
            for index, digit in enumerate(otp_code):
                digit_box = digit_inputs.nth(index)
                digit_box.type(digit, delay=50)  # Small delay for auto-advance

        else:
            raise RuntimeError("OTP input field not found on page")

        return self

    def submit_otp(self) -> "LoginPage":
        """Click the OTP verify/submit button."""
        log.info("🖱️  Submitting OTP")
        verify_btn = self.locate(LOC.OTP_VERIFY_BUTTON)
        self.actions.click(verify_btn, "OTP Verify Button")
        return self

    def resend_otp(self) -> "LoginPage":
        """Click the 'Resend Code' link to request a new OTP."""
        log.info("🔄 Requesting OTP resend")
        resend = self.locate(LOC.RESEND_OTP_LINK)
        self.actions.click(resend, "Resend OTP")
        return self

    def complete_otp_login(self, otp_code: str) -> "LoginPage":
        """
        Handle the full OTP step: enter code + submit.

        Usage:
            login_page.login(email, password)

            if login_page.is_otp_step_visible():
                otp = EmailUtils.get_latest_otp(email)
                login_page.complete_otp_login(otp)
        """
        return self.enter_otp(otp_code).submit_otp()

    # ── Logout ─────────────────────────────────────────────────────────────────

    def logout(self) -> "LoginPage":
        """
        Click the logout button to end the session.

        Navigates back to login or homepage depending on site config.
        """
        log.info("🚪 Logging out")
        self.actions.click(self.logout_button, "Logout Button")
        # Wait for redirect after logout
        self.page.wait_for_load_state("domcontentloaded")
        return self

    # ── Navigation Links ───────────────────────────────────────────────────────

    def click_forgot_password(self) -> "LoginPage":
        """Click the 'Forgot Password' link."""
        log.info("🔗 Clicking Forgot Password")
        self.actions.click(self.forgot_password, "Forgot Password Link")
        return self

    def click_create_account(self) -> "LoginPage":
        """Click the 'Create an Account' / Register link."""
        log.info("🔗 Clicking Create Account")
        self.actions.click(self.create_account, "Create Account Link")
        return self

    # ── State Checks (used by tests for assertions) ────────────────────────────

    def is_logged_in(self) -> bool:
        """
        Returns True if the user is successfully logged in.

        Checks for presence of the account dashboard element
        which only appears after authentication.
        """
        logged_in = self.account_dash.is_visible()
        log.debug(f"🔐 Is logged in: {logged_in}")
        return logged_in

    def get_error_message(self) -> str:
        """
        Returns the login error message text (empty string if no error).

        Common errors:
          - "Incorrect email address or password"
          - "Your account has been locked"
          - "Please verify your email"
        """
        if self.error_message.is_visible():
            msg = self.actions.get_text(self.error_message, "Error Message")
            log.warning(f"⚠️  Login error: '{msg}'")
            return msg
        return ""

    def get_welcome_text(self) -> str:
        """Returns the welcome message text after login (e.g., 'Hello, Anish')."""
        if self.welcome_message.is_visible():
            return self.actions.get_text(self.welcome_message, "Welcome Message")
        return ""

    def is_on_login_page(self) -> bool:
        """Returns True if we're currently on the login page."""
        return self.email_input.is_visible() and self.login_button.is_visible()

    def get_password_input_type(self) -> str:
        """
        Returns the type attribute of the password field.

        Before toggle: 'password' (masked)
        After toggle:  'text' (visible)

        Use in tests to verify the show/hide toggle works.
        """
        return self.actions.get_attribute(
            self.password_input, "type", "Password Input"
        ) or "password"
