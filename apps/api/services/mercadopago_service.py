"""The Mercado Pago calls the subscription flow needs, and nothing else.

Every answer this module returns was read from Mercado Pago's API with our own
access token. A notification is only a hint that something changed: its body is
never believed, the subscription is read again instead. That is also why the app
keeps working when a notification is late or never arrives.
"""
from __future__ import annotations

import hashlib
import hmac
import logging
import re
import uuid
from datetime import datetime, timezone
from urllib.parse import quote

import requests

logger = logging.getLogger("main")

API_BASE_URL = "https://api.mercadopago.com"
TIMEOUT_SECONDS = 15
# Mercado Pago refuses a longer "reason" with a 400.
MAX_REASON_LENGTH = 60

STATUS_PENDING = "pending"
STATUS_AUTHORIZED = "authorized"
STATUS_PAUSED = "paused"
STATUS_CANCELLED = "cancelled"

_RESOURCE_ID = re.compile(r"^[A-Za-z0-9_-]{1,120}$")


class PaymentGatewayError(RuntimeError):
    """The gateway refused or did not answer. The message is safe to log."""


def is_resource_id(value: str | None) -> bool:
    return bool(value and _RESOURCE_ID.fullmatch(value))


def _call(method: str, path: str, access_token: str, body: dict | None = None) -> dict:
    headers = {"Authorization": f"Bearer {access_token}"}
    if method == "POST":
        headers["X-Idempotency-Key"] = uuid.uuid4().hex
    try:
        response = requests.request(
            method, f"{API_BASE_URL}{path}", headers=headers, json=body, timeout=TIMEOUT_SECONDS
        )
    except requests.RequestException as exc:
        raise PaymentGatewayError(f"{method} {path}: {type(exc).__name__}") from exc
    if response.status_code >= 400:
        # The body explains the refusal and carries no secret of ours; it is
        # trimmed because it goes to the log.
        raise PaymentGatewayError(f"{method} {path}: HTTP {response.status_code} {response.text[:300]}")
    try:
        data = response.json()
    except ValueError as exc:
        raise PaymentGatewayError(f"{method} {path}: resposta ilegível") from exc
    if not isinstance(data, dict):
        raise PaymentGatewayError(f"{method} {path}: resposta inesperada")
    return data


def create_subscription(
    *,
    access_token: str,
    reason: str,
    amount_cents: int,
    currency: str,
    payer_email: str,
    back_url: str,
    external_reference: str,
) -> dict:
    """Open a monthly subscription; the buyer picks how to pay at ``init_point``."""

    return _call(
        "POST",
        "/preapproval",
        access_token,
        {
            "reason": reason[:MAX_REASON_LENGTH],
            "external_reference": external_reference,
            "payer_email": payer_email,
            "back_url": back_url,
            "status": STATUS_PENDING,
            "auto_recurring": {
                "frequency": 1,
                "frequency_type": "months",
                "transaction_amount": round(amount_cents / 100, 2),
                "currency_id": currency,
            },
        },
    )


def read_subscription(access_token: str, subscription_id: str) -> dict:
    return _call("GET", f"/preapproval/{quote(subscription_id, safe='')}", access_token)


def cancel_subscription(access_token: str, subscription_id: str) -> dict:
    return _call(
        "PUT",
        f"/preapproval/{quote(subscription_id, safe='')}",
        access_token,
        {"status": STATUS_CANCELLED},
    )


def read_authorized_payment(access_token: str, payment_id: str) -> dict:
    return _call("GET", f"/authorized_payments/{quote(payment_id, safe='')}", access_token)


def signature_is_valid(
    *, header: str | None, request_id: str | None, data_id: str | None, secret: str
) -> bool:
    """The check from Mercado Pago's own SDK: an empty pair is left out of the text."""

    timestamp = ""
    received = ""
    for part in (header or "").split(","):
        key, _, value = part.partition("=")
        if key.strip().lower() == "ts":
            timestamp = value.strip()
        elif key.strip().lower() == "v1":
            received = value.strip()
    if not secret or not timestamp.isdigit() or not received:
        return False
    manifest = ""
    if (data_id or "").strip():
        manifest += f"id:{data_id.strip()};"
    if (request_id or "").strip():
        manifest += f"request-id:{request_id.strip()};"
    manifest += f"ts:{timestamp};"
    expected = hmac.new(secret.encode("utf-8"), manifest.encode("utf-8"), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected.encode("ascii"), received.encode("utf-8"))


def parse_moment(value: object) -> datetime | None:
    """A gateway date as the naive UTC the database stores."""

    if not value:
        return None
    try:
        moment = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if moment.tzinfo is not None:
        moment = moment.astimezone(timezone.utc).replace(tzinfo=None)
    return moment
