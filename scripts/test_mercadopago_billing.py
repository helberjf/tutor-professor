"""The Mercado Pago subscription, against a stand-in for its API.

No request leaves the machine. What matters: nothing is granted before the
gateway says so, a forged notification changes nothing, changing plan stops the
old charge, and cancelling keeps what was paid for.
"""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parent.parent
TMP_DIR = Path(tempfile.mkdtemp(prefix="english-kids-mp-"))
SECRET = "notification-secret"

os.environ["DATABASE_URL"] = f"sqlite:///{(TMP_DIR / 'mp.sqlite').as_posix()}"
os.environ["APP_ENV"] = "test"
os.environ["SESSION_SECRET"] = "test-session-secret"
os.environ["TTS_PROVIDER"] = "none"
os.environ["AUDIO_CACHE_DIR"] = str(TMP_DIR / "audio")
os.environ["ADMIN_EMAIL"] = "admin@example.com"
os.environ["FRONTEND_BASE_URL"] = "https://site.example"
os.environ["PARENT_COOKIE_SECURE"] = "false"
os.environ["BILLING_PROVIDER"] = "mercadopago"
os.environ["MERCADOPAGO_ACCESS_TOKEN"] = "TEST-token"
os.environ["MERCADOPAGO_WEBHOOK_SECRET"] = SECRET

sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import httpx  # noqa: E402
import requests  # noqa: E402

import main  # noqa: E402
from account_approval_support import approve_all_accounts  # noqa: E402
from services import mercadopago_service  # noqa: E402

EMAIL = "assinante@example.com"
PASSWORD = "Senha@Forte123"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


class Reply:
    def __init__(self, status_code: int, data: dict) -> None:
        self.status_code = status_code
        self.data = data
        self.text = json.dumps(data)

    def json(self) -> dict:
        return self.data


class FakeGateway:
    def __init__(self) -> None:
        self.subscriptions: dict[str, dict] = {}
        self.payments: dict[str, dict] = {}
        self.down = False

    def request(self, method, url, *, headers, json=None, timeout=None):
        require(headers["Authorization"] == "Bearer TEST-token", "every call carries our token")
        require(bool(timeout), "a call with no timeout can hang a worker")
        if self.down:
            raise requests.ConnectionError("down")
        path = url.removeprefix("https://api.mercadopago.com")
        if method == "POST" and path == "/preapproval":
            require(json["status"] == "pending" and len(json["reason"]) <= 60, str(json))
            new_id = f"pre{len(self.subscriptions) + 1}"
            self.subscriptions[new_id] = {**json, "id": new_id, "init_point": f"https://pay.example/{new_id}"}
            return Reply(201, self.subscriptions[new_id])
        if path.startswith("/preapproval/"):
            found = self.subscriptions.get(path.rsplit("/", 1)[1])
            if found is None:
                return Reply(404, {})
            if method == "PUT":
                found.update(json)
            return Reply(200, found)
        if path.startswith("/authorized_payments/"):
            return Reply(200, self.payments[path.rsplit("/", 1)[1]])
        raise AssertionError(f"unexpected call {method} {path}")

    def authorize(self, subscription_id: str, days: int = 30) -> None:
        due = datetime.now(timezone.utc) + timedelta(days=days)
        self.subscriptions[subscription_id].update(
            status="authorized", next_payment_date=due.isoformat(), payer_id=77
        )


async def notify(http: httpx.AsyncClient, topic: str, data_id: str, *, secret: str = SECRET) -> httpx.Response:
    manifest = f"id:{data_id};request-id:req-1;ts:1704908010;"
    digest = hmac.new(secret.encode(), manifest.encode(), hashlib.sha256).hexdigest()
    return await http.post(
        "/api/billing/webhook/mercadopago",
        params={"data.id": data_id},
        json={"type": topic, "data": {"id": data_id}},
        headers={"x-signature": f"ts=1704908010,v1={digest}", "x-request-id": "req-1"},
    )


async def run() -> None:
    main.on_startup()
    gateway = FakeGateway()
    transport = httpx.ASGITransport(app=main.app)
    with patch.object(mercadopago_service.requests, "request", side_effect=gateway.request):
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as http:
            await http.post(
                "/api/auth/register",
                json={"first_name": "Ana", "last_name": "T", "email": EMAIL, "password": PASSWORD},
            )
            approve_all_accounts(main)
            require(
                (await http.post("/api/auth/login", json={"email": EMAIL, "password": PASSWORD})).status_code == 200,
                "login",
            )

            async def subscription() -> dict:
                answer = await http.get("/api/billing/subscription")
                require(answer.status_code == 200, answer.text)
                return answer.json()

            async def checkout(plan: str) -> httpx.Response:
                return await http.post("/api/billing/checkout", json={"plan_code": plan})

            trial = await checkout("family")
            require(trial.json()["checkout_url"] is None and not gateway.subscriptions, "a trial asks for no card")
            require((await http.get("/api/ai/credits")).json()["credits"] == 10, "the trial lifts today's AI limit")

            opened = await checkout("family")
            require(opened.json()["checkout_url"] == "https://pay.example/pre1", opened.text)
            state = await subscription()
            require(state["status"] == "trialing" and state["checkout_pending"], f"nothing granted yet: {state}")

            forged = await notify(http, "subscription_preapproval", "pre1", secret="wrong")
            require(forged.status_code == 401, "a forged notification is refused")

            gateway.authorize("pre1")
            require((await notify(http, "subscription_preapproval", "pre1")).json()["status"] == "applied", "paid")
            require((await notify(http, "subscription_preapproval", "pre1")).status_code == 200, "a repeat is harmless")
            state = await subscription()
            require(state["status"] == "active" and state["plan"]["code"] == "family", str(state))
            require(state["can_cancel"] and not state["checkout_pending"], str(state))
            require((await checkout("family")).status_code == 409, "the same plan is not sold twice")

            # A refused card: still in, but told about it. The next approval clears it.
            for outcome, expected in (("rejected", "past_due"), ("approved", "active")):
                gateway.payments["9"] = {"preapproval_id": "pre1", "payment": {"status": outcome}}
                await notify(http, "subscription_authorized_payment", "9")
                require((await subscription())["status"] == expected, f"{outcome} -> {expected}")

            # Changing plan, with no notification at all: coming back is enough.
            await checkout("study")
            gateway.authorize("pre2")
            state = await subscription()
            require(state["plan"]["code"] == "study" and state["daily_ai_limit"] == 50, str(state))
            require(gateway.subscriptions["pre1"]["status"] == "cancelled", "the old plan must stop charging")
            await notify(http, "subscription_preapproval", "pre1")
            require((await subscription())["status"] == "active", "the old plan ending does not end the new one")

            gateway.down = True
            require((await http.post("/api/billing/cancel")).status_code == 502, "a cancel that failed says so")
            delete = {"password": PASSWORD}
            refused = await http.post("/api/account/delete", json=delete)
            require(refused.status_code == 502, "no account is erased while its card is still charged")
            require((await subscription())["status"] == "active", "the screen works with the gateway down")
            gateway.down = False

            cancelled = await http.post("/api/billing/cancel")
            require(cancelled.status_code == 200, cancelled.text)
            state = cancelled.json()
            require(
                state["plan"]["code"] == "study" and state["cancel_at_period_end"] and not state["can_cancel"],
                f"the paid period stays: {state}",
            )
            require(gateway.subscriptions["pre2"]["status"] == "cancelled", "and the charge stops")
            require((await http.post("/api/billing/cancel")).status_code == 409, "nothing left to cancel")

            # Somebody else's subscription on the same gateway account.
            gateway.subscriptions["other"] = {"id": "other", "status": "authorized", "external_reference": "x"}
            require((await notify(http, "subscription_preapproval", "other")).json()["status"] == "ignored", "not ours")
            require((await http.post("/api/account/delete", json=delete)).status_code == 200, "delete the account")


if __name__ == "__main__":
    asyncio.run(run())
    print("mercado pago billing: ok")
