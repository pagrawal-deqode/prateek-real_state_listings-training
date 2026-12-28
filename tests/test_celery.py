
from unittest.mock import patch

from app.core.config import settings
from app.worker.tasks import send_email


@patch("app.worker.tasks.smtplib.SMTP")
def test_send_email_uses_smtp(mock_smtp, monkeypatch):

    monkeypatch.setattr(
        settings,
        "SMTP_HOST",
        "smtp.example.test"
    )

    monkeypatch.setattr(
        settings,
        "SMTP_FROM_EMAIL",
        "noreply@example.test"
    )

    monkeypatch.setattr(
        settings,
        "SMTP_PORT",
        587
    )

    monkeypatch.setattr(
        settings,
        "SMTP_USE_TLS",
        True
    )

    mock_connection = (
        mock_smtp.return_value.__enter__.return_value
    )

    result = send_email.run(
        recipient="test@example.com",
        subject="Test notification",
        body="This is a test email."
    )

    assert result["status"] == "sent"

    assert result["recipient"] == "test@example.com"

    mock_connection.starttls.assert_called_once()

    mock_connection.send_message.assert_called_once()
