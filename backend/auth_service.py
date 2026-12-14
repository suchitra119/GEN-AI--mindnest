"""
Authentication & Password Reset Service for MindNest.

Provides:
1. Secure PBKDF2 password hashing and verification using Python's standard library.
2. 6-digit verification code generation for Forgot Password.
3. Email delivery via SMTP (when configured in .env) with clean local demo fallback.
"""

import hashlib
import hmac
import logging
import secrets
import smtplib
from datetime import datetime, timedelta
from email.message import EmailMessage
from typing import Optional

from backend.config import settings

logger = logging.getLogger(__name__)


def hash_password(plain_password: str) -> str:
    """Hash a password with a random salt using PBKDF2-SHA256."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        plain_password.encode("utf-8"),
        salt.encode("utf-8"),
        120_000,
    ).hex()
    return f"{salt}${digest}"


def verify_password(plain_password: str, stored_hash: str) -> bool:
    """Safely check a plain password against a stored salt$hash string."""
    if not stored_hash or "$" not in stored_hash:
        return False
    try:
        salt, expected_digest = stored_hash.split("$", 1)
        actual_digest = hashlib.pbkdf2_hmac(
            "sha256",
            plain_password.encode("utf-8"),
            salt.encode("utf-8"),
            120_000,
        ).hex()
        return hmac.compare_digest(actual_digest, expected_digest)
    except Exception:
        return False


def generate_reset_code() -> str:
    """Generate a random 6-digit numeric verification code."""
    return f"{secrets.randbelow(900000) + 100000}"


def get_reset_expiry(minutes: int = 10) -> str:
    """Return an ISO-formatted expiration timestamp N minutes from now."""
    return (datetime.now() + timedelta(minutes=minutes)).strftime("%Y-%m-%d %H:%M:%S")


def is_code_expired(expires_at_str: str) -> bool:
    """Check whether a reset code's expiration timestamp has passed."""
    try:
        expires_at = datetime.strptime(expires_at_str, "%Y-%m-%d %H:%M:%S")
        return datetime.now() > expires_at
    except ValueError:
        return True


def send_reset_code_email(to_email: str, code: str) -> tuple[bool, Optional[str]]:
    """
    Send the 6-digit password reset code via SMTP if configured in .env.

    Returns:
        (sent_via_email, demo_code_if_not_sent)
    """
    if not settings.is_smtp_configured():
        return False, code

    msg = EmailMessage()
    msg["Subject"] = "MindNest — Your Password Reset Verification Code"
    msg["From"] = settings.SMTP_EMAIL
    msg["To"] = to_email
    msg.set_content(
        f"Hello,\n\n"
        f"Your MindNest password reset verification code is: {code}\n\n"
        f"This code expires in 10 minutes.\n"
        f"If you did not request a password reset, you can safely ignore this email.\n\n"
        f"— MindNest (Learn it. Remember it. Master it.)"
    )

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
            server.starttls()
            server.login(settings.SMTP_EMAIL, settings.SMTP_PASSWORD)
            server.send_message(msg)
        return True, None
    except Exception as exc:
        logger.warning("SMTP email delivery failed (%s); returning demo code fallback.", type(exc).__name__)
        return False, code