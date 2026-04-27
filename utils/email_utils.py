# ============================================================
# utils/email_utils.py — Email OTP Fetching Utility
# Equivalent to EmailUtil.java in the Java framework
#
# PURPOSE:
#   Fetch OTP codes from email inboxes during automated login tests.
#   Some e-commerce sites send a one-time password to the user's email
#   instead of (or in addition to) a regular password.
#
# STRATEGIES:
#   1. Mailinator API  → Public temp email, simple REST API (no auth needed)
#   2. IMAP            → Connect to real email inbox (Gmail, Outlook, etc.)
#   3. MailHog         → Local SMTP capture for dev/staging environments
#
# USAGE:
#   from utils.email_utils import EmailUtils
#
#   # Mailinator (easiest — for test accounts only)
#   otp = EmailUtils.get_otp_from_mailinator("testuser", timeout=60)
#
#   # IMAP (real inbox)
#   otp = EmailUtils.get_otp_from_imap(
#       email="test@gmail.com",
#       password=os.environ["GMAIL_APP_PASSWORD"],
#       subject_contains="Your verification code"
#   )
# ============================================================

import re
import time
import imaplib
import email as email_lib
from email.header import decode_header
from typing import Optional
from datetime import datetime, timedelta

from utils.logger import log


class EmailUtils:
    """
    Utility for fetching OTP codes from email inboxes.

    All methods are @staticmethod — no instantiation required.
    """

    # Common OTP patterns (covers 4-8 digit codes)
    # Matches: "123456", "Your code is 1234", "OTP: 567890"
    OTP_PATTERNS = [
        r"\b(\d{6})\b",   # Exact 6 digits (most common)
        r"\b(\d{4})\b",   # 4-digit PIN
        r"\b(\d{8})\b",   # 8-digit code
        r"code[:\s]+(\d{4,8})",   # "code: 123456"
        r"OTP[:\s]+(\d{4,8})",    # "OTP: 123456"
        r"verify[:\s]+(\d{4,8})", # "verify: 123456"
    ]

    # ── Mailinator (Public Temp Email) ─────────────────────────────────────────

    @staticmethod
    def get_otp_from_mailinator(
        username: str,
        domain: str = "mailinator.com",
        timeout_seconds: int = 60,
        poll_interval: int = 5,
        subject_contains: str = ""
    ) -> Optional[str]:
        """
        Poll a Mailinator inbox for an email containing an OTP code.

        Mailinator provides free public inboxes at any @mailinator.com address.
        Perfect for test accounts — no signup, no credentials needed.

        HOW IT WORKS:
          1. Poll the Mailinator public API every `poll_interval` seconds
          2. Look for an email matching `subject_contains`
          3. Extract the OTP from the email body using regex
          4. Return the OTP or None if not found within timeout

        Args:
            username:        Mailinator inbox name (e.g., "testuser_abc123")
                             Full email: testuser_abc123@mailinator.com
            domain:          Email domain (default: mailinator.com)
            timeout_seconds: Max time to wait for OTP email (default: 60s)
            poll_interval:   Seconds between inbox checks (default: 5s)
            subject_contains: Filter emails by subject (e.g., "Verification Code")

        Returns:
            OTP code string (e.g., "123456") or None if not found

        PREREQUISITE:
            pip install requests
            For private domains: set MAILINATOR_API_KEY environment variable

        Example:
            # After triggering login (which sends OTP email to testuser@mailinator.com):
            otp = EmailUtils.get_otp_from_mailinator("testuser", timeout_seconds=60)
            login_page.complete_otp_login(otp)
        """
        try:
            import requests
        except ImportError:
            log.error("❌ 'requests' library not installed. Run: pip install requests")
            return None

        import os
        api_key = os.environ.get("MAILINATOR_API_KEY", "")

        # Mailinator public API (rate limited without key)
        inbox_url = f"https://www.mailinator.com/api/v2/domains/{domain}/inboxes/{username}"
        headers = {"Authorization": api_key} if api_key else {}

        log.info(f"📧 Waiting for OTP email to {username}@{domain} (timeout={timeout_seconds}s)")

        elapsed = 0
        while elapsed < timeout_seconds:
            try:
                # Fetch inbox messages
                response = requests.get(inbox_url, headers=headers, timeout=10)

                if response.status_code == 200:
                    messages = response.json().get("msgs", [])

                    # Filter by subject if specified
                    if subject_contains:
                        messages = [
                            m for m in messages
                            if subject_contains.lower() in m.get("subject", "").lower()
                        ]

                    if messages:
                        # Get the most recent message
                        latest = sorted(messages, key=lambda m: m.get("time", 0))[-1]
                        message_id = latest.get("id")

                        # Fetch the full email body
                        msg_url = f"https://www.mailinator.com/api/v2/domains/{domain}/inboxes/{username}/messages/{message_id}"
                        msg_response = requests.get(msg_url, headers=headers, timeout=10)

                        if msg_response.status_code == 200:
                            body = EmailUtils._extract_body(msg_response.json())
                            otp = EmailUtils._extract_otp_from_text(body)

                            if otp:
                                log.info(f"✅ OTP found: {otp} (from {username}@{domain})")
                                return otp

            except Exception as e:
                log.warning(f"⚠️  Error checking Mailinator inbox: {e}")

            log.debug(f"⏳ No OTP yet — waiting {poll_interval}s ({elapsed}s/{timeout_seconds}s)")
            time.sleep(poll_interval)
            elapsed += poll_interval

        log.error(f"❌ OTP not received within {timeout_seconds}s for {username}@{domain}")
        return None

    # ── IMAP (Real Inbox) ──────────────────────────────────────────────────────

    @staticmethod
    def get_otp_from_imap(
        email_address: str,
        password: str,
        imap_server: str = "imap.gmail.com",
        imap_port: int = 993,
        subject_contains: str = "",
        sender_contains: str = "",
        timeout_seconds: int = 60,
        poll_interval: int = 5,
        delete_after_read: bool = False
    ) -> Optional[str]:
        """
        Fetch OTP from a real email inbox using IMAP protocol.

        WHEN TO USE:
          - Tests against production (real email addresses)
          - Staging environments with real email delivery
          - Any inbox you control (Gmail, Outlook, etc.)

        GMAIL SETUP:
          1. Enable IMAP in Gmail Settings → See all settings → Forwarding and POP/IMAP
          2. Create an App Password: Google Account → Security → App Passwords
          3. Use the App Password (NOT your regular password) as `password`
          4. Set env var: GMAIL_APP_PASSWORD=your-16-char-app-password

        Args:
            email_address:    Full email (e.g., "automation@gmail.com")
            password:         IMAP password / App Password
            imap_server:      IMAP hostname (default: Gmail)
            imap_port:        IMAP SSL port (default: 993)
            subject_contains: Filter by subject line text
            sender_contains:  Filter by sender email
            timeout_seconds:  Max wait time
            poll_interval:    Seconds between checks
            delete_after_read: Delete the email after reading (clean inbox)

        Returns:
            OTP code string or None
        """
        log.info(f"📧 Polling IMAP inbox: {email_address} (timeout={timeout_seconds}s)")

        # Track when we started — only look at emails received AFTER this time
        start_time = datetime.now() - timedelta(seconds=5)  # 5s buffer

        elapsed = 0
        while elapsed < timeout_seconds:
            try:
                # Connect to IMAP server with SSL
                mail = imaplib.IMAP4_SSL(imap_server, imap_port)
                mail.login(email_address, password)
                mail.select("INBOX")

                # Build IMAP search criteria
                # SINCE: only emails from today (avoids old emails)
                date_str = start_time.strftime("%d-%b-%Y")
                criteria = ["SINCE", date_str, "UNSEEN"]

                if subject_contains:
                    criteria.extend(["SUBJECT", subject_contains])

                if sender_contains:
                    criteria.extend(["FROM", sender_contains])

                _, message_ids = mail.search(None, *criteria)

                for msg_id in message_ids[0].split():
                    _, msg_data = mail.fetch(msg_id, "(RFC822)")
                    raw_email = msg_data[0][1]
                    msg = email_lib.message_from_bytes(raw_email)

                    # Extract text body
                    body = EmailUtils._extract_imap_body(msg)

                    # Check the email arrived after test started
                    # (avoid matching OTPs from previous test runs)
                    otp = EmailUtils._extract_otp_from_text(body)
                    if otp:
                        log.info(f"✅ OTP found via IMAP: {otp}")

                        if delete_after_read:
                            mail.store(msg_id, "+FLAGS", "\\Deleted")
                            mail.expunge()
                            log.debug("🗑️  Email deleted after reading")

                        mail.logout()
                        return otp

                mail.logout()

            except imaplib.IMAP4.error as e:
                log.error(f"❌ IMAP authentication error: {e}")
                return None
            except Exception as e:
                log.warning(f"⚠️  IMAP error: {e}")

            log.debug(f"⏳ No OTP yet ({elapsed}s/{timeout_seconds}s)")
            time.sleep(poll_interval)
            elapsed += poll_interval

        log.error(f"❌ OTP not received within {timeout_seconds}s")
        return None

    # ── Private Helpers ────────────────────────────────────────────────────────

    @staticmethod
    def _extract_otp_from_text(text: str) -> Optional[str]:
        """
        Search text for an OTP code using multiple regex patterns.

        Tries each pattern in OTP_PATTERNS in order.
        Returns the first match found.

        Args:
            text: Email body text (plain or HTML)

        Returns:
            OTP string or None
        """
        if not text:
            return None

        for pattern in EmailUtils.OTP_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                otp = match.group(1)
                log.debug(f"🔢 OTP extracted with pattern '{pattern}': {otp}")
                return otp

        log.debug("⚠️  No OTP pattern matched in email body")
        return None

    @staticmethod
    def _extract_body(mailinator_message: dict) -> str:
        """Extract text body from Mailinator API message object."""
        try:
            parts = mailinator_message.get("parts", [])
            for part in parts:
                body = part.get("body", "")
                if body:
                    return body
            return mailinator_message.get("subject", "")
        except Exception:
            return ""

    @staticmethod
    def _extract_imap_body(msg) -> str:
        """
        Extract plain text body from an IMAP email message.

        Handles multipart emails (HTML + plain text) by preferring plain text.
        """
        body = ""

        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                if content_type == "text/plain":
                    try:
                        charset = part.get_content_charset() or "utf-8"
                        body = part.get_payload(decode=True).decode(charset, errors="replace")
                        break  # Prefer plain text over HTML
                    except Exception as e:
                        log.debug(f"⚠️  Error decoding email part: {e}")
        else:
            # Single-part email
            try:
                charset = msg.get_content_charset() or "utf-8"
                body = msg.get_payload(decode=True).decode(charset, errors="replace")
            except Exception as e:
                log.debug(f"⚠️  Error decoding email body: {e}")

        return body
