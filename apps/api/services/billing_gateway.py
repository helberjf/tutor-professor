"""Keeps an account's subscription equal to what the payment gateway says.

Off until BILLING_PROVIDER=mercadopago and MERCADOPAGO_ACCESS_TOKEN are both
set. Everything here is state-based: it reads the subscription from the gateway
and copies its state, so running it twice, or late, gives the same result.
"""
from __future__ import annotations

import logging
import os
from datetime import datetime

from sqlmodel import Session, select

from models.database import Subscription, User
from services import mercadopago_service as mercadopago
from services.billing_service import (
    PLAN_FREE,
    SUBSCRIPTION_ACTIVE,
    SUBSCRIPTION_CANCELED,
    SUBSCRIPTION_PAST_DUE,
    Plan,
    get_plan,
)

logger = logging.getLogger("main")

PROVIDER_MERCADOPAGO = "mercadopago"
_REFERENCE_PREFIX = "tutor-professor"


def access_token() -> str:
    return os.getenv("MERCADOPAGO_ACCESS_TOKEN", "").strip()


def webhook_secret() -> str:
    return os.getenv("MERCADOPAGO_WEBHOOK_SECRET", "").strip()


def is_configured() -> bool:
    provider = os.getenv("BILLING_PROVIDER", "none").strip().lower()
    return provider == PROVIDER_MERCADOPAGO and bool(access_token())


def build_reference(user_id: int, plan_code: str) -> str:
    return f"{_REFERENCE_PREFIX}:{user_id}:{plan_code}"


def parse_reference(value: object) -> tuple[int, str] | None:
    parts = str(value or "").split(":")
    if len(parts) != 3 or parts[0] != _REFERENCE_PREFIX or not parts[1].isdigit():
        return None
    return int(parts[1]), parts[2]


def start_checkout(
    session: Session, *, user: User, plan: Plan, payer_email: str, back_url: str
) -> str:
    """Open the subscription at the gateway and return the address to pay at."""

    created = mercadopago.create_subscription(
        access_token=access_token(),
        reason=f"Tutor and Professor - Plano {plan.name}",
        amount_cents=plan.price_cents,
        currency=plan.currency,
        payer_email=payer_email,
        back_url=back_url,
        external_reference=build_reference(user.id or 0, plan.code),
    )
    checkout_url = str(created.get("init_point") or "")
    subscription_id = str(created.get("id") or "")
    if not checkout_url.startswith("https://") or not mercadopago.is_resource_id(subscription_id):
        raise mercadopago.PaymentGatewayError("POST /preapproval: resposta sem endereço de pagamento")

    record = session.exec(select(Subscription).where(Subscription.user_id == user.id)).first()
    if record is None:
        record = Subscription(user_id=user.id, plan_code=PLAN_FREE)
    # Kept apart from the subscription in force: somebody who opens the checkout
    # and gives up must not lose, or gain, anything.
    record.pending_subscription_id = subscription_id
    record.updated_at = datetime.utcnow()
    session.add(record)
    session.commit()
    return checkout_url


def apply_gateway_state(session: Session, remote: dict) -> bool:
    """Copy one subscription read from the gateway onto the account it belongs to."""

    subscription_id = str(remote.get("id") or "")
    reference = parse_reference(remote.get("external_reference"))
    if not subscription_id or reference is None:
        return False
    user_id, plan_code = reference
    record = session.exec(select(Subscription).where(Subscription.user_id == user_id)).first()
    if record is None or subscription_id not in (
        record.provider_subscription_id,
        record.pending_subscription_id,
    ):
        # Not one this account opened here (an old attempt, or another system on
        # the same gateway account).
        return False

    status = str(remote.get("status") or "")
    is_current = subscription_id == record.provider_subscription_id
    replaced_id: str | None = None

    if status == mercadopago.STATUS_AUTHORIZED:
        plan = get_plan(plan_code)
        if plan.is_free:
            return False
        if not is_current and record.provider_subscription_id:
            replaced_id = record.provider_subscription_id
        period_end = mercadopago.parse_moment(remote.get("next_payment_date"))
        # A payment that failed keeps the subscription "authorized" over there
        # while the card is retried, so only a new period clears past_due.
        if not (
            is_current
            and record.status == SUBSCRIPTION_PAST_DUE
            and period_end == record.current_period_end
        ):
            record.status = SUBSCRIPTION_ACTIVE
        record.plan_code = plan.code
        record.provider = PROVIDER_MERCADOPAGO
        record.provider_subscription_id = subscription_id
        record.provider_customer_id = str(remote.get("payer_id") or "") or record.provider_customer_id
        if subscription_id == record.pending_subscription_id:
            record.pending_subscription_id = None
        record.trial_ends_at = None
        record.current_period_start = record.current_period_start or datetime.utcnow()
        record.current_period_end = period_end or record.current_period_end
        record.cancel_at_period_end = False
    elif status in (mercadopago.STATUS_CANCELLED, mercadopago.STATUS_PAUSED):
        if is_current:
            record.status = SUBSCRIPTION_CANCELED
            record.cancel_at_period_end = True
        if subscription_id == record.pending_subscription_id:
            record.pending_subscription_id = None
    else:
        return False

    record.updated_at = datetime.utcnow()
    session.add(record)
    session.commit()

    if replaced_id:
        # The new plan is in force, so the old one must stop charging.
        try:
            mercadopago.cancel_subscription(access_token(), replaced_id)
        except mercadopago.PaymentGatewayError:
            logger.exception(
                "Could not cancel the replaced subscription %s: cancel it by hand", replaced_id
            )
    return True


def sync_account(session: Session, user_id: int) -> bool:
    """Read again whatever this account has open at the gateway."""

    if not is_configured():
        return False
    record = session.exec(select(Subscription).where(Subscription.user_id == user_id)).first()
    if record is None:
        return False
    changed = False
    for subscription_id in dict.fromkeys(
        [record.provider_subscription_id, record.pending_subscription_id]
    ):
        if subscription_id:
            remote = mercadopago.read_subscription(access_token(), subscription_id)
            changed = apply_gateway_state(session, remote) or changed
    return changed


def needs_sync(record: Subscription | None) -> bool:
    if record is None or not is_configured():
        return False
    if record.pending_subscription_id:
        return True
    return bool(
        record.provider_subscription_id
        and record.status != SUBSCRIPTION_CANCELED
        and record.current_period_end
        and record.current_period_end < datetime.utcnow()
    )


def apply_payment_result(session: Session, payment: dict) -> bool:
    """A recurring charge went through or was refused."""

    subscription_id = str(payment.get("preapproval_id") or "")
    if not mercadopago.is_resource_id(subscription_id):
        return False
    changed = apply_gateway_state(
        session, mercadopago.read_subscription(access_token(), subscription_id)
    )
    record = session.exec(
        select(Subscription).where(Subscription.provider_subscription_id == subscription_id)
    ).first()
    if record is None or record.status == SUBSCRIPTION_CANCELED:
        return changed
    outcome = payment.get("payment")
    payment_status = str((outcome or {}).get("status") or "") if isinstance(outcome, dict) else ""
    if payment_status == "approved":
        record.status = SUBSCRIPTION_ACTIVE
    elif payment_status in {"rejected", "cancelled", "refunded", "charged_back"}:
        record.status = SUBSCRIPTION_PAST_DUE
    else:
        return changed
    record.updated_at = datetime.utcnow()
    session.add(record)
    session.commit()
    return True


def cancel_account_subscription(session: Session, user_id: int) -> bool:
    """Stop the charges. The paid period keeps working until it ends."""

    record = session.exec(select(Subscription).where(Subscription.user_id == user_id)).first()
    if record is None:
        return False
    open_ids = [
        subscription_id
        for subscription_id in dict.fromkeys(
            [record.provider_subscription_id, record.pending_subscription_id]
        )
        if subscription_id
    ]
    if record.status == SUBSCRIPTION_CANCELED and not record.pending_subscription_id:
        return False
    if not open_ids or record.provider not in (PROVIDER_MERCADOPAGO, "none", ""):
        return False
    for subscription_id in open_ids:
        mercadopago.cancel_subscription(access_token(), subscription_id)
    if record.provider_subscription_id:
        record.status = SUBSCRIPTION_CANCELED
        record.cancel_at_period_end = True
    record.pending_subscription_id = None
    record.updated_at = datetime.utcnow()
    session.add(record)
    session.commit()
    return True
