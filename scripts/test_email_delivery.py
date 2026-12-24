"""What leaves for the mail server: the sender, where answers go, and a link in one piece."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "apps" / "api"))

from services import email_service  # noqa: E402

LINK = "https://site.example/verify-email?token=" + "a1B2_-" * 12
SETTINGS = {
    "EMAIL_PROVIDER": "smtp",
    "SMTP_HOST": "smtp.example.com",
    "SMTP_PORT": "465",
    "SMTP_USERNAME": "user",
    "SMTP_PASSWORD": "not-a-real-password",
    "EMAIL_FROM": "Tutor and Professor <no-reply@example.com>",
    "EMAIL_REPLY_TO": "help@example.com",
}


class FakeServer:
    sent: list = []
    logins: list = []
    broken = False

    def __init__(self, host: str, port: int, **_: object) -> None:
        assert (host, port) == ("smtp.example.com", 465), (host, port)

    def __enter__(self) -> "FakeServer":
        return self

    def __exit__(self, *_: object) -> None:
        return None

    def login(self, username: str, password: str) -> None:
        self.logins.append((username, password))

    def send_message(self, message: object) -> None:
        if self.broken:
            raise OSError("mail server is down")
        self.sent.append(message)


def send(**overrides: str) -> bool:
    message = email_service.EmailMessageSpec(
        to="person@example.com", subject="Confirme seu e-mail — Tutor and Professor", body=f"Olá!\n\n{LINK}\n"
    )
    with patch.dict(os.environ, {**SETTINGS, **overrides}), patch("smtplib.SMTP_SSL", FakeServer):
        service = email_service.EmailService()
        assert service.is_configured
        return service.send(message)


if __name__ == "__main__":
    assert send() is True
    message = FakeServer.sent.pop()
    assert FakeServer.logins == [("user", "not-a-real-password")]
    assert message["From"] == "Tutor and Professor <no-reply@example.com>", message["From"]
    assert message["Reply-To"] == "help@example.com", message["Reply-To"]
    assert message["Subject"] == "Confirme seu e-mail — Tutor and Professor"
    assert LINK in message.get_content(), "the link must arrive whole"

    assert send(EMAIL_REPLY_TO="") is True
    assert FakeServer.sent.pop()["Reply-To"] is None

    FakeServer.broken = True
    assert send() is False, "a mail server that is down must not break the request"
    print("email delivery tests passed")
