"""Routes under /api/billing/, moved out of main.py without behaviour changes.

Shared helpers still live in main.py for now; names the test scripts patch
on `main` are read through `main.<name>` so those patches keep working.
"""
import json
from datetime import datetime
from datetime import timedelta
from deps import daily_ai_credit_limit
from deps import get_session
from deps import logger
from deps import raise_ai_credits_to_plan
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Request
from models.database import BillingEvent
from models.database import Subscription
from schemas.schemas import CheckoutRequestSchema
from schemas.schemas import CheckoutResponseSchema
from schemas.schemas import PlanSchema
from schemas.schemas import SubscriptionSchema
from services import billing_gateway
from services import billing_service
from services import mercadopago_service
from services.billing_service import SUBSCRIPTION_CANCELED
from services.billing_service import SUBSCRIPTION_TRIALING
from services.billing_service import get_plan
from services.billing_service import public_plans
from services.mercadopago_service import PaymentGatewayError
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session
from sqlmodel import select
from fastapi import APIRouter

import main
from main import (
    BILLING_NOT_CONFIGURED_DETAIL,
    BILLING_PROVIDER,
    BILLING_WEBHOOK_SECRET,
    FRONTEND_BASE_URL,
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

GATEWAY_UNAVAILABLE_DETAIL = (
    "O Mercado Pago não respondeu agora. Nada foi cobrado; tente de novo em instantes."
)


def _sync_quietly(session: Session, user_id: int) -> None:
    """Refresh from the gateway without letting it take the screen down."""

    try:
        billing_gateway.sync_account(session, user_id)
    except PaymentGatewayError:
        logger.warning("Could not refresh the subscription of account %s", user_id, exc_info=True)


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
    # Coming back from the checkout, or past the end of a paid period: ask the
    # gateway now rather than wait for a notification that may be late.
    if user and user.id and billing_gateway.needs_sync(get_subscription(session, user.id)):
        _sync_quietly(session, user.id)
        raise_ai_credits_to_plan(session, user)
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
        daily_ai_limit=daily_ai_credit_limit(session, user) if user else 0,
        payments_enabled=billing_gateway.is_configured(),
        can_cancel=bool(
            record
            and record.provider_subscription_id
            and record.status != SUBSCRIPTION_CANCELED
            and billing_gateway.is_configured()
        ),
        checkout_pending=bool(record and record.pending_subscription_id),
        trial_available=record is None,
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
        raise_ai_credits_to_plan(session, user)
        return CheckoutResponseSchema(
            detail=(
                f"Teste do plano {plan.name} liberado por {plan.trial_days} dias. "
                "Nada será cobrado: quando ele terminar, a conta volta ao plano gratuito."
            )
        )

    # Paying is where a gateway becomes unavoidable. Until one is configured this
    # says so plainly instead of pretending to have taken the money.
    if not billing_gateway.is_configured():
        raise HTTPException(status_code=503, detail=BILLING_NOT_CONFIGURED_DETAIL)

    record = get_subscription(session, user.id)
    if (
        record is not None
        and record.provider_subscription_id
        and record.status != SUBSCRIPTION_CANCELED
        and record.plan_code == plan.code
    ):
        raise HTTPException(status_code=409, detail="Você já assina este plano.")
    payer_email = (payload.payer_email or user.email).strip().lower()
    if "@" not in payer_email or " " in payer_email:
        raise HTTPException(status_code=422, detail="Informe um e-mail válido para o pagamento.")
    try:
        checkout_url = billing_gateway.start_checkout(
            session,
            user=user,
            plan=plan,
            payer_email=payer_email,
            back_url=f"{FRONTEND_BASE_URL}/account?pagamento=retorno",
        )
    except PaymentGatewayError as exc:
        logger.exception("Checkout failed for account %s", user.id)
        raise HTTPException(status_code=502, detail=GATEWAY_UNAVAILABLE_DETAIL) from exc
    return CheckoutResponseSchema(
        checkout_url=checkout_url,
        detail="Conclua o pagamento no Mercado Pago. O plano começa assim que ele for confirmado.",
    )


@router.post("/api/billing/cancel", response_model=SubscriptionSchema)
def cancel_my_subscription(
    request: Request,
    session: Session = Depends(get_session),
) -> SubscriptionSchema:
    """Stop renewing. What was already paid for keeps working until it ends."""

    main.require_parent_session(request, session)
    user = get_request_user(request=request, session=session)
    if user is None or user.id is None:
        raise HTTPException(status_code=404, detail="Sessão sem usuário vinculado.")
    try:
        cancelled = billing_gateway.cancel_account_subscription(session, user.id)
    except PaymentGatewayError as exc:
        logger.exception("Cancelling failed for account %s", user.id)
        raise HTTPException(
            status_code=502,
            detail="O Mercado Pago não respondeu agora e a assinatura continua ativa. Tente de novo em instantes.",
        ) from exc
    if not cancelled:
        raise HTTPException(status_code=409, detail="Não há assinatura ativa para cancelar.")
    return get_my_subscription(request=request, session=session)


@router.post("/api/billing/webhook/mercadopago")
def mercadopago_webhook(
    request: Request,
    raw_body: bytes = Depends(_raw_body),
    session: Session = Depends(get_session),
) -> dict[str, str]:
    """Mercado Pago saying that something changed. What changed is read from them."""

    secret = billing_gateway.webhook_secret()
    if not billing_gateway.is_configured() or not secret:
        raise HTTPException(status_code=503, detail=BILLING_NOT_CONFIGURED_DETAIL)
    try:
        body = json.loads(raw_body.decode("utf-8") or "{}")
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=400, detail="Corpo inválido.") from exc
    body = body if isinstance(body, dict) else {}
    data = body.get("data") if isinstance(body.get("data"), dict) else {}
    data_id = request.query_params.get("data.id") or ""
    if not mercadopago_service.signature_is_valid(
        header=request.headers.get("x-signature"),
        request_id=request.headers.get("x-request-id"),
        data_id=data_id,
        secret=secret,
    ):
        raise HTTPException(status_code=401, detail="Assinatura inválida.")

    topic = str(body.get("type") or request.query_params.get("type") or "")
    resource_id = data_id or str(data.get("id") or "")
    if not mercadopago_service.is_resource_id(resource_id):
        return {"status": "ignored"}
    token = billing_gateway.access_token()
    try:
        if topic == "subscription_preapproval":
            applied = billing_gateway.apply_gateway_state(
                session, mercadopago_service.read_subscription(token, resource_id)
            )
        elif topic == "subscription_authorized_payment":
            applied = billing_gateway.apply_payment_result(
                session, mercadopago_service.read_authorized_payment(token, resource_id)
            )
        else:
            applied = False
    except PaymentGatewayError as exc:
        # Anything but a 2xx makes Mercado Pago send it again later.
        logger.warning("Mercado Pago notification %s not handled yet", topic, exc_info=True)
        raise HTTPException(status_code=502, detail="Tente novamente.") from exc
    return {"status": "applied" if applied else "ignored"}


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

    if not isinstance(event, dict):
        raise HTTPException(status_code=400, detail="Corpo inválido.")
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

    # Recorded in the same commit as its effect. Recording it first would turn a
    # failure halfway into a payment the retry then skips as "already seen".
    session.add(
        BillingEvent(provider=provider, provider_event_id=event_id, event_type=event_type)
    )
    try:
        applied = _apply_billing_event(event=event, event_type=event_type, session=session)
        session.commit()
    except IntegrityError:
        # The same event arrived twice at once, and the other one won.
        session.rollback()
        return {"status": "duplicate"}
    return {"status": "applied" if applied else "ignored"}
