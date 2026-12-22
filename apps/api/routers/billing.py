"""Routes under /api/billing/, moved out of main.py without behaviour changes.

Shared helpers still live in main.py for now; names the test scripts patch
on `main` are read through `main.<name>` so those patches keep working.
"""
import json
from datetime import datetime
from datetime import timedelta
from deps import get_session
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Request
from models.database import BillingEvent
from models.database import Subscription
from schemas.schemas import CheckoutRequestSchema
from schemas.schemas import CheckoutResponseSchema
from schemas.schemas import PlanSchema
from schemas.schemas import SubscriptionSchema
from services import billing_service
from services.billing_service import SUBSCRIPTION_TRIALING
from services.billing_service import get_plan
from services.billing_service import public_plans
from sqlmodel import Session
from sqlmodel import select
from fastapi import APIRouter

import main
from main import (
    BILLING_NOT_CONFIGURED_DETAIL,
    BILLING_PROVIDER,
    BILLING_WEBHOOK_SECRET,
    _apply_billing_event,
    _plan_schema,
    _raw_body,
    _webhook_signature_is_valid,
    get_entitlement,
    get_request_user,
    get_subscription,
    month_cost_cents,
)


router = APIRouter()


@router.get("/api/billing/plans", response_model=list[PlanSchema])
def list_plans() -> list[PlanSchema]:
    return [_plan_schema(plan) for plan in public_plans()]


@router.get("/api/billing/subscription", response_model=SubscriptionSchema)
def get_my_subscription(
    request: Request,
    session: Session = Depends(get_session),
) -> SubscriptionSchema:
    main.require_parent_session(request, session)
    user = get_request_user(request=request, session=session)
    entitlement = get_entitlement(session, user)
    record = get_subscription(session, user.id) if user and user.id else None
    return SubscriptionSchema(
        plan=_plan_schema(entitlement.plan),
        status=entitlement.status,
        trial_ends_at=entitlement.trial_ends_at,
        current_period_end=entitlement.current_period_end,
        cancel_at_period_end=bool(record.cancel_at_period_end) if record else False,
        children_used=entitlement.children_count,
        generations_used=entitlement.generations_used,
        generations_remaining=entitlement.generations_remaining,
        month_cost_cents=month_cost_cents(session, user.id) if user and user.id else 0,
        provider=record.provider if record else "none",
    )


@router.post("/api/billing/checkout", response_model=CheckoutResponseSchema)
def start_checkout(
    request: Request,
    payload: CheckoutRequestSchema,
    session: Session = Depends(get_session),
) -> CheckoutResponseSchema:
    main.require_parent_session(request, session)
    user = get_request_user(request=request, session=session)
    if user is None or user.id is None:
        raise HTTPException(status_code=404, detail="Sessão sem usuário vinculado.")

    plan = get_plan(payload.plan_code)
    if plan.code == billing_service.PLAN_FREE or not plan.is_public:
        raise HTTPException(status_code=422, detail="Este plano não pode ser assinado aqui.")

    # The trial asks for no card, so it needs no gateway. An account gets one:
    # the check is for any previous subscription, not for a previous trial of
    # this plan, or cancelling and re-subscribing would renew it forever.
    if plan.trial_days > 0 and get_subscription(session, user.id) is None:
        now = datetime.utcnow()
        session.add(
            Subscription(
                user_id=user.id,
                plan_code=plan.code,
                status=SUBSCRIPTION_TRIALING,
                provider=BILLING_PROVIDER,
                trial_ends_at=now + timedelta(days=plan.trial_days),
                current_period_start=now,
                current_period_end=now + timedelta(days=plan.trial_days),
            )
        )
        session.commit()
        return CheckoutResponseSchema(
            detail=(
                f"Teste do plano {plan.name} liberado por {plan.trial_days} dias. "
                "O pagamento será pedido quando o teste terminar."
            )
        )

    # Paying is where a gateway becomes unavoidable. Until one is configured this
    # says so plainly instead of pretending to have taken the money.
    raise HTTPException(status_code=503, detail=BILLING_NOT_CONFIGURED_DETAIL)


@router.post("/api/billing/webhook", status_code=202)
def billing_webhook(
    request: Request,
    raw_body: bytes = Depends(_raw_body),
    session: Session = Depends(get_session),
) -> dict[str, str]:
    if not BILLING_WEBHOOK_SECRET:
        raise HTTPException(status_code=503, detail=BILLING_NOT_CONFIGURED_DETAIL)

    signature = request.headers.get("x-webhook-signature", "")
    if not _webhook_signature_is_valid(raw_body, signature):
        raise HTTPException(status_code=401, detail="Assinatura inválida.")

    try:
        event = json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=400, detail="Corpo inválido.") from exc

    event_id = str(event.get("id") or "").strip()
    event_type = str(event.get("type") or "").strip()
    if not event_id or not event_type:
        raise HTTPException(status_code=400, detail="Evento sem id ou tipo.")

    provider = BILLING_PROVIDER or "unknown"
    # Gateways retry. A repeated "payment succeeded" that extends the period
    # twice is a free month nobody paid for, so the id is the guard.
    already_seen = session.exec(
        select(BillingEvent).where(
            BillingEvent.provider == provider,
            BillingEvent.provider_event_id == event_id,
        )
    ).first()
    if already_seen is not None:
        return {"status": "duplicate"}

    session.add(
        BillingEvent(provider=provider, provider_event_id=event_id, event_type=event_type)
    )
    session.commit()

    applied = _apply_billing_event(event=event, event_type=event_type, session=session)
    return {"status": "applied" if applied else "ignored"}
