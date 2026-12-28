import logging

from app.worker.tasks import send_email
from app.core.config import settings


logger = logging.getLogger(__name__)


def queue_email(
    recipient: str,
    subject: str,
    body: str
):
    if settings.TESTING:
        logger.info(
            "Test mode: email not queued. Recipient=%s Subject=%s",
            recipient,
            subject
        )
        return

    try:
        send_email.delay(
            recipient=recipient,
            subject=subject,
            body=body
        )

    except Exception:
        logger.exception(
            "Unable to enqueue email for %s",
            recipient
        )