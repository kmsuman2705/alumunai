import logging
import smtplib
import ssl
from email.message import EmailMessage

from .config import get_settings

settings = get_settings()
logger = logging.getLogger("mailer")


def send_email(to: str, subject: str, body: str) -> None:
    """Sends mail via SMTP when SMTP_HOST is configured; otherwise skips (never raises)."""
    if not settings.smtp_host:
        logger.info("SMTP not configured; email not sent", extra={"subject": subject})
        return
    msg = EmailMessage()
    msg["From"] = settings.smtp_from
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            if settings.smtp_user and settings.smtp_password:
                smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(msg)
    except Exception:
        logger.error("Email send failed", exc_info=True)
