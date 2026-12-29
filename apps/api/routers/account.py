"""Routes under /api/account/, moved out of main.py without behaviour changes.

Shared helpers still live in main.py for now; names the test scripts patch
on `main` are read through `main.<name>` so those patches keep working.
"""
from deps import get_session
from deps import logger
from deps import user_is_admin
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Request
from fastapi import Response
from schemas.schemas import AccountDeleteSchema
from schemas.schemas import ModuleSettingsSchema
from schemas.schemas import ModuleSettingsUpdateSchema
from schemas.schemas import PasswordChangeSchema
from services import account_data
from services import billing_gateway
from services.mercadopago_service import PaymentGatewayError
from services.modules import apply_module_changes
from services.password_policy import password_policy_detail
from services.password_policy import validate_password_strength
from sqlmodel import Session
from fastapi import APIRouter

import main
from main import (
    _module_settings_response,
    get_request_user,
    hash_password,
    record_terms_acceptance,
    revoke_all_sessions_for_user,
    verify_password,
)


router = APIRouter()


@router.post("/api/account/terms", status_code=204)
def accept_current_terms(request: Request, session: Session = Depends(get_session)) -> None:
    """The account read the notice that the terms changed and accepted the new text."""
    main.require_parent_session(request, session)
    user = get_request_user(request, session)
    if user is None:
        raise HTTPException(status_code=404, detail="Sessão sem usuário vinculado.")
    record_terms_acceptance(user)
    session.add(user)
    session.commit()


@router.post("/api/account/password", status_code=204)
def change_own_password(
    request: Request,
    payload: PasswordChangeSchema,
    session: Session = Depends(get_session),
) -> Response:
    main.require_parent_session(request, session)
    user = get_request_user(request=request, session=session)
    if user is None:
        raise HTTPException(status_code=404, detail="Sessão sem usuário vinculado.")
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=401, detail="Senha atual incorreta.")
    strength = validate_password_strength(payload.new_password)
    if not strength.is_valid:
        raise HTTPException(status_code=422, detail=password_policy_detail(strength))
    user.password_hash = hash_password(payload.new_password)
    session.add(user)
    session.commit()
    if user.id is not None:
        revoke_all_sessions_for_user(user.id, session)
    return Response(status_code=204)


@router.get("/api/account/export")
def export_own_account(
    request: Request,
    session: Session = Depends(get_session),
) -> dict:
    """A copy of everything stored about this account (LGPD art. 18)."""

    main.require_parent_session(request, session)
    user = get_request_user(request=request, session=session)
    if user is None:
        raise HTTPException(status_code=404, detail="Sessão sem usuário vinculado.")
    return account_data.export_account(session, user)


@router.post("/api/account/delete", status_code=200)
def delete_own_account(
    request: Request,
    payload: AccountDeleteSchema,
    session: Session = Depends(get_session),
) -> dict:
    """Erase the account and every row under it (LGPD art. 18).

    The password is asked for again because this cannot be undone and a stolen
    open session should not be enough to destroy a family's history.
    """

    main.require_parent_session(request, session)
    user = get_request_user(request=request, session=session)
    if user is None:
        raise HTTPException(status_code=404, detail="Sessão sem usuário vinculado.")
    if user_is_admin(user):
        raise HTTPException(
            status_code=409,
            detail="A conta do administrador não pode ser apagada por aqui.",
        )
    if not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Senha incorreta.")

    # First, because once the rows are gone nobody can stop the card from being
    # charged for an account that no longer exists.
    try:
        billing_gateway.cancel_account_subscription(session, user.id or 0)
    except PaymentGatewayError as exc:
        logger.exception("Could not cancel the subscription of account %s", user.id)
        raise HTTPException(
            status_code=502,
            detail="Não conseguimos cancelar a sua assinatura agora. Nada foi apagado; tente de novo em instantes.",
        ) from exc

    email = user.email
    deleted = account_data.delete_account(session, user)
    logger.info("account %s deleted itself: %s", email, deleted)
    return {"status": "deleted", "removed": deleted}


@router.post("/api/account/sessions/revoke", status_code=204)
def revoke_own_sessions(
    request: Request,
    session: Session = Depends(get_session),
) -> Response:
    """Sign this account out everywhere, including here."""

    main.require_parent_session(request, session)
    user = get_request_user(request=request, session=session)
    if user is None or user.id is None:
        raise HTTPException(status_code=404, detail="Sessão sem usuário vinculado.")
    revoke_all_sessions_for_user(user.id, session)
    return Response(status_code=204)


@router.get("/api/account/modules", response_model=ModuleSettingsSchema)
def get_account_modules(
    request: Request,
    session: Session = Depends(get_session),
) -> ModuleSettingsSchema:
    main.require_parent_session(request, session)
    return _module_settings_response(get_request_user(request=request, session=session))


@router.put("/api/account/modules", response_model=ModuleSettingsSchema)
def update_account_modules(
    request: Request,
    payload: ModuleSettingsUpdateSchema,
    session: Session = Depends(get_session),
) -> ModuleSettingsSchema:
    main.require_parent_session(request, session)
    user = get_request_user(request=request, session=session)
    if user is None:
        raise HTTPException(status_code=404, detail="Sessão sem usuário vinculado.")
    try:
        user.enabled_modules = apply_module_changes(user.enabled_modules, payload.modules)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    session.add(user)
    session.commit()
    session.refresh(user)
    return _module_settings_response(user)
