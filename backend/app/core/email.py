import asyncio
import logging
import smtplib
from email.message import EmailMessage

from app.core.config import settings


logger = logging.getLogger(__name__)


def _send_email_sync(recipient: str, otp: str) -> None:
    message = EmailMessage()
    message["Subject"] = "Your Krowdly password reset code"
    message["From"] = settings.SMTP_FROM_EMAIL
    message["To"] = recipient
    message.set_content(
        "Your Krowdly password reset code is "
        f"{otp}. It expires in {settings.PASSWORD_RESET_OTP_EXPIRE_MINUTES} "
        "minutes. If you did not request this, you can ignore this email."
    )

    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as smtp:
        if settings.SMTP_USE_TLS:
            smtp.starttls()
        if settings.SMTP_USERNAME:
            smtp.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
        smtp.send_message(message)


async def send_password_reset_otp(recipient: str, otp: str) -> bool:
    if not settings.SMTP_HOST:
        if settings.PASSWORD_RESET_DEV_MODE:
            logger.info("Development password reset OTP for %s: %s", recipient, otp)
            return True
        return False

    try:
        await asyncio.to_thread(_send_email_sync, recipient, otp)
        return True
    except (OSError, smtplib.SMTPException):
        logger.exception("Could not send password reset OTP email")
        return False
