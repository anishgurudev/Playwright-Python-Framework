# ============================================================
# locators/login_page_locators.py — Login Page Selectors
#
# Covers:
#   1. Standard email/password login form
#   2. OTP / Email verification step
#   3. Error and success states
#   4. Social login (Google, Apple) if present
#
# SECURITY NOTE:
#   Credentials are NEVER stored here. Only element locators.
#   Test credentials come from test_data/testData.json or
#   environment variables. Never commit real credentials.
# ============================================================


class LoginPageLocators:
    """
    All CSS selectors for the Login / Account page.

    URL pattern: /login.php, /account/login, /signin
    """

    # ── Page Entry Points ──────────────────────────────────────────────────────

    LOGIN_PAGE_URL_PATH = "/login.php"
    """Relative path to the login page — used in navigate() calls"""

    LOGIN_PAGE_HEADING = "h1.page-heading, h1:has-text('Sign In'), [data-page='login'] h1"
    """'Sign In' or 'Login' heading on the login page"""

    # ── Login Form ─────────────────────────────────────────────────────────────

    EMAIL_INPUT = (
        "input[name='login_email'], "
        "input[type='email'], "
        "input[placeholder*='email' i], "
        "#login-email"
    )
    """Email address input field"""

    PASSWORD_INPUT = (
        "input[name='login_pass'], "
        "input[type='password'], "
        "input[placeholder*='password' i], "
        "#login-password"
    )
    """Password input field"""

    SHOW_PASSWORD_TOGGLE = (
        "button[aria-label*='show password' i], "
        ".password-toggle, "
        "[data-show-password]"
    )
    """Eye icon to reveal/hide the typed password"""

    LOGIN_BUTTON = (
        "input[value='Sign In'], "
        "button[type='submit']:has-text('Sign In'), "
        "button[type='submit']:has-text('Login'), "
        "[data-login-submit]"
    )
    """Submit button that triggers authentication"""

    REMEMBER_ME_CHECKBOX = "input[name='remember_me'], #remember-me"
    """'Keep me logged in' checkbox"""

    # ── Helper Links ───────────────────────────────────────────────────────────

    FORGOT_PASSWORD_LINK = (
        "a[href*='forgot'], "
        "a:has-text('Forgot'), "
        "a:has-text('Reset Password')"
    )
    """Forgot password link"""

    CREATE_ACCOUNT_LINK = (
        "a[href*='register'], "
        "a[href*='create-account'], "
        "a:has-text('Create')"
    )
    """Link to registration/sign-up page"""

    # ── OTP / Verification ─────────────────────────────────────────────────────
    # Used when the site sends a one-time passcode to the user's email

    OTP_INPUT = "input[name='otp'], input[placeholder*='code' i], #otp-input"
    """OTP code input field (single box or first of multiple)"""

    OTP_DIGIT_INPUTS = "input.otp-digit, input[maxlength='1'][type='text']"
    """Individual digit boxes (when OTP is split into 6 separate inputs)"""

    OTP_VERIFY_BUTTON = "button:has-text('Verify'), button:has-text('Submit Code')"
    """OTP submission/verify button"""

    RESEND_OTP_LINK = "a:has-text('Resend'), button:has-text('Resend Code')"
    """Resend OTP link (appears after timer expires)"""

    OTP_TIMER = ".otp-timer, [data-otp-countdown]"
    """Countdown timer shown while waiting for OTP"""

    # ── Error States ───────────────────────────────────────────────────────────

    ERROR_MESSAGE = (
        ".alertBox-message, "
        "[data-login-error], "
        ".error-message, "
        ".alert.alert-danger"
    )
    """Error message shown for wrong credentials, account locked, etc."""

    FIELD_VALIDATION_ERROR = ".form-field-error, [aria-invalid='true'] + .error"
    """Inline validation error next to a specific form field"""

    # ── Success States ─────────────────────────────────────────────────────────

    ACCOUNT_DASHBOARD = ".account-body, [data-page='account'], .account-dashboard"
    """Element present on the account dashboard after successful login"""

    WELCOME_MESSAGE = ".account-heading, [data-welcome], h1:has-text('Hello')"
    """'Hello, [name]' greeting shown after login"""

    LOGOUT_BUTTON = (
        "a[href*='logout'], "
        "a:has-text('Sign Out'), "
        "button:has-text('Log Out')"
    )
    """Logout / Sign Out button or link"""

    # ── Social Login ───────────────────────────────────────────────────────────

    GOOGLE_LOGIN_BUTTON = "button:has-text('Google'), [aria-label*='Google']"
    """'Continue with Google' button"""

    APPLE_LOGIN_BUTTON = "button:has-text('Apple'), [aria-label*='Apple']"
    """'Continue with Apple' button"""
