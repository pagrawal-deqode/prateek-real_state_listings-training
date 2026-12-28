import logging
import smtplib

from email.message import EmailMessage

from celery.exceptions import MaxRetriesExceededError

from app.worker.celery_app import celery_app
from app.core.config import settings


logger = logging.getLogger(__name__)


@celery_app.task(
    bind=True,
    name="emails.send_email",
    autoretry_for=(
        smtplib.SMTPException,
        OSError
    ),
    retry_backoff=True,
    retry_backoff_max=600,
    retry_jitter=True,
    max_retries=5
)
def send_email(
    self,
    recipient: str,
    subject: str,
    body: str
):
    if not settings.SMTP_HOST:
        raise ValueError("SMTP_HOST is not configured")

    if not settings.SMTP_FROM_EMAIL:
        raise ValueError("SMTP_FROM_EMAIL is not configured")

    message = EmailMessage()

    message["Subject"] = subject
    message["From"] = settings.SMTP_FROM_EMAIL
    message["To"] = recipient

    message.set_content(body)

    try:
        with smtplib.SMTP(
            settings.SMTP_HOST,
            settings.SMTP_PORT,
            timeout=30
        ) as smtp:

            if settings.SMTP_USE_TLS:
                smtp.starttls()

            if settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
                smtp.login(
                    settings.SMTP_USERNAME,
                    settings.SMTP_PASSWORD
                )

            smtp.send_message(message)

        logger.info(
            "Email successfully sent to %s: %s",
            recipient,
            subject
        )

        return {
            "status": "sent",
            "recipient": recipient,
            "subject": subject
        }

    except (smtplib.SMTPException, OSError):
        logger.exception(
            "Email delivery failed for recipient %s",
            recipient
        )
        raise