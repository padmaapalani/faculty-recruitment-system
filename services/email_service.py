"""
Email Service
Stable production-safe email using SMTP with Flask-Mail.
Falls back to logging if email fails (prevents server crashes).
All credentials loaded from environment variables.
"""

import os
import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

logger = logging.getLogger(__name__)


def send_email(to_email: str, subject: str, body: str) -> bool:
    """
    Send an email using SMTP (Gmail or any SMTP provider).
    Reads config from environment variables:
        MAIL_SERVER   - SMTP server (default: smtp.gmail.com)
        MAIL_PORT     - SMTP port (default: 587)
        MAIL_USERNAME - sender email address
        MAIL_PASSWORD - sender email password / app password
        MAIL_SENDER   - display name (default: Faculty Recruitment)

    Returns True on success, False on failure.
    Falls back to logging instead of crashing the server.
    """
    mail_server = os.getenv("MAIL_SERVER", "smtp.gmail.com")
    mail_port = int(os.getenv("MAIL_PORT", "587"))
    mail_username = os.getenv("MAIL_USERNAME", "")
    mail_password = os.getenv("MAIL_PASSWORD", "")
    mail_sender = os.getenv("MAIL_SENDER", "Faculty Recruitment")

    # ── Validate config ──
    if not mail_username or not mail_password:
        logger.warning(
            f"[Email] MAIL_USERNAME or MAIL_PASSWORD not set. "
            f"Email to {to_email} NOT sent. Subject: {subject}"
        )
        _log_email_fallback(to_email, subject, body)
        return False

    # ── Build message ──
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"{mail_sender} <{mail_username}>"
    msg["To"] = to_email

    # Plain text version
    text_part = MIMEText(body, "plain")

    # HTML version (wrap body in simple HTML)
    html_body = body.replace("\n", "<br>")
    html_part = MIMEText(
        f"<html><body><p>{html_body}</p></body></html>",
        "html"
    )

    msg.attach(text_part)
    msg.attach(html_part)

    # ── Send via SMTP ──
    try:
        with smtplib.SMTP(mail_server, mail_port, timeout=10) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(mail_username, mail_password)
            server.sendmail(mail_username, to_email, msg.as_string())

        logger.info(f"[Email] Sent successfully to {to_email} | Subject: {subject}")
        return True

    except smtplib.SMTPAuthenticationError:
        logger.error(
            "[Email] SMTP authentication failed. "
            "Check MAIL_USERNAME and MAIL_PASSWORD (use an App Password for Gmail)."
        )
        _log_email_fallback(to_email, subject, body)
        return False

    except smtplib.SMTPConnectError:
        logger.error(
            f"[Email] Could not connect to SMTP server {mail_server}:{mail_port}. "
            "Check MAIL_SERVER and MAIL_PORT settings."
        )
        _log_email_fallback(to_email, subject, body)
        return False

    except Exception as e:
        logger.error(f"[Email] Failed to send email to {to_email}: {e}")
        _log_email_fallback(to_email, subject, body)
        return False


def _log_email_fallback(to_email: str, subject: str, body: str):
    """Log email details when SMTP sending fails (for manual follow-up)."""
    logger.info(
        f"[Email Fallback] TO: {to_email} | SUBJECT: {subject}\n"
        f"BODY:\n{body}\n"
        f"{'─' * 60}"
    )


def send_shortlist_email(name: str, email: str, post: str) -> bool:
    """Send shortlisting notification email to a candidate."""
    subject = "Shortlisted for Faculty Recruitment - Meenakshi Sundararajan Engineering College"
    body = f"""Dear {name},

Congratulations! We are pleased to inform you that you have been shortlisted for the position of {post} at Meenakshi Sundararajan Engineering College.

Our recruitment team will contact you shortly with further details regarding the next steps in the selection process.

Please keep your documents ready and await our communication.

Best regards,
Recruitment Team
Meenakshi Sundararajan Engineering College"""

    return send_email(email, subject, body)


def send_rejection_email(name: str, email: str, post: str) -> bool:
    """Send rejection notification email to a candidate."""
    subject = "Faculty Recruitment Application Update - Meenakshi Sundararajan Engineering College"
    body = f"""Dear {name},

Thank you for your application for the position of {post} at Meenakshi Sundararajan Engineering College.

After careful evaluation, we regret to inform you that your application has not been selected for the current opening.

We appreciate your interest in our institution and encourage you to apply for future openings that match your profile.

Best regards,
Recruitment Team
Meenakshi Sundararajan Engineering College"""

    return send_email(email, subject, body)
