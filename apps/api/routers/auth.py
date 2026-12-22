"""Routes under /api/auth/, moved out of main.py without behaviour changes.

Shared helpers still live in main.py for now; names the test scripts patch
on `main` are read through `main.<name>` so those patches keep working.
"""
import requests
import secrets
import uuid
from datetime import datetime
from deps import ADMIN_EMAIL
from deps import DEFAULT_AGE_GROUP
from deps import USER_STATUS_APPROVED
from deps import activity_today
from deps import get_request_user_session
from deps import get_session
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Request
from fastapi import Response
from fastapi.responses import RedirectResponse
from models.database import ChildProfile
from models.database import User
from models.database import UserSession
from schemas.schemas import EmailRequestSchema
from schemas.schemas import PasswordResetRequestSchema
from schemas.schemas import UserAISettingsUpdateSchema
from schemas.schemas import UserLoginSchema
from schemas.schemas import UserRegisterSchema
from schemas.schemas import UserResponseSchema
from schemas.schemas import VerifyEmailSchema
from services import demo_account
from services.audience import resolve_age_group
from services.password_policy import password_policy_detail
from services.password_policy import validate_password_strength
from sqlmodel import Session
from sqlmodel import select
from urllib.parse import urlencode
from fastapi import APIRouter
from main import (
    AUTH_TOKEN_EMAIL_VERIFICATION,
    AUTH_TOKEN_PASSWORD_RESET,
    DEFAULT_DAILY_AI_CREDITS,
    GENERIC_EMAIL_SENT_DETAIL,
    GOOGLE_CLIENT_ID,
    GOOGLE_CLIENT_SECRET,
    GOOGLE_OAUTH_NEXT_COOKIE_NAME,
    GOOGLE_OAUTH_STATE_COOKIE_NAME,
    GOOGLE_REDIRECT_URI,
    PARENT_COOKIE_DOMAIN,
    PARENT_COOKIE_SAMESITE,
    PARENT_COOKIE_SECURE,
    SIGNUP_MODE,
    SIGNUP_MODE_OPEN,
    USER_STATUS_PENDING,
    account_lock_remaining_seconds,
    build_frontend_redirect,
    build_user_response,
    clear_failed_logins,
    clear_parent_session,
    consume_auth_token,
    create_parent_session,
    demo_login_available,
    effective_user_status,
    get_or_create_google_user,
    google_oauth_configured,
    hash_cpf,
    hash_password,
    normalize_oauth_next,
    oauth_destination,
    password_needs_rehash,
    register_failed_login,
    revoke_all_sessions_for_user,
    save_ai_settings_for_user,
    send_password_reset_email,
    send_verification_email,
    validate_ai_provider,
    validate_birth_date,
    validate_cpf,
    verify_admin_password_override,
    verify_password,
)


router = APIRouter()


@router.post("/api/auth/email/resend", status_code=202)
def resend_verification_email(
    payload: EmailRequestSchema,
    session: Session = Depends(get_session),
) -> dict[str, str]:
    user = session.exec(select(User).where(User.email == payload.email.lower().strip())).first()
    if user is not None and user.email_verified_at is None:
        send_verification_email(user, session)
    return {"detail": GENERIC_EMAIL_SENT_DETAIL}


@router.post("/api/auth/email/verify", response_model=UserResponseSchema)
def verify_email(
    payload: VerifyEmailSchema,
    session: Session = Depends(get_session),
) -> UserResponseSchema:
    user = consume_auth_token(
        raw_token=payload.token,
        purpose=AUTH_TOKEN_EMAIL_VERIFICATION,
        session=session,
    )
    if user.email_verified_at is None:
        user.email_verified_at = datetime.utcnow()
    # Open signup uses the verified address as the barrier; manual signup still
    # leaves the account in the administrator's queue afterwards.
    if SIGNUP_MODE == SIGNUP_MODE_OPEN and user.status == USER_STATUS_PENDING:
        user.status = USER_STATUS_APPROVED
        user.reviewed_at = datetime.utcnow()
        user.review_note = "Aprovada automaticamente após verificar o e-mail."
    session.add(user)
    session.commit()
    session.refresh(user)
    return build_user_response(user)


@router.post("/api/auth/password/forgot", status_code=202)
def forgot_password(
    payload: EmailRequestSchema,
    session: Session = Depends(get_session),
) -> dict[str, str]:
    user = session.exec(select(User).where(User.email == payload.email.lower().strip())).first()
    if user is not None and user.auth_provider == "password":
        send_password_reset_email(user, session)
    return {"detail": GENERIC_EMAIL_SENT_DETAIL}


@router.post("/api/auth/password/reset", status_code=204)
def reset_password(
    payload: PasswordResetRequestSchema,
    session: Session = Depends(get_session),
) -> Response:
    strength = validate_password_strength(payload.password)
    if not strength.is_valid:
        raise HTTPException(status_code=422, detail=password_policy_detail(strength))

    user = consume_auth_token(
        raw_token=payload.token,
        purpose=AUTH_TOKEN_PASSWORD_RESET,
        session=session,
    )
    user.password_hash = hash_password(payload.password)
    # A reset is what somebody does when they suspect the old password leaked,
    # so every session opened with it goes too.
    user.failed_login_attempts = 0
    user.locked_until = None
    if user.email_verified_at is None:
        # Reaching the inbox proves the address as well as the verification link.
        user.email_verified_at = datetime.utcnow()
    session.add(user)
    session.commit()
    if user.id is not None:
        revoke_all_sessions_for_user(user.id, session)
    return Response(status_code=204)


@router.post("/api/auth/register", response_model=UserResponseSchema, status_code=201)
def user_register(
    payload: UserRegisterSchema,
    session: Session = Depends(get_session),
) -> UserResponseSchema:
    if not payload.is_foreign and not validate_cpf(payload.cpf or ""):
        raise HTTPException(status_code=422, detail="CPF inválido.")

    # The browser shows the same rules while typing, but this is the check that
    # actually holds: a direct HTTP call never runs the client-side meter.
    strength = validate_password_strength(payload.password)
    if not strength.is_valid:
        raise HTTPException(status_code=422, detail=password_policy_detail(strength))

    email = payload.email.lower().strip()
    if demo_account.is_demo_email(email) or session.exec(select(User).where(User.email == email)).first():
        raise HTTPException(status_code=409, detail="Este e-mail já está cadastrado.")

    if payload.is_foreign:
        # The column is unique and not null; a foreigner has no CPF, so the
        # account gets a one-off marker (same idea as the Google sign-up).
        cpf_hash = f"foreign:{uuid.uuid4().hex}"
    else:
        cpf_hash = hash_cpf(payload.cpf or "")
        if session.exec(select(User).where(User.cpf_hash == cpf_hash)).first():
            raise HTTPException(status_code=409, detail="Este CPF já está cadastrado.")

    if payload.ai_api_key:
        validate_ai_provider(payload.ai_provider)

    is_admin_signup = bool(ADMIN_EMAIL and email == ADMIN_EMAIL)
    user = User(
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
        email=email,
        cpf_hash=cpf_hash,
        password_hash=hash_password(payload.password),
        status=USER_STATUS_APPROVED if is_admin_signup else USER_STATUS_PENDING,
        email_verified_at=datetime.utcnow() if is_admin_signup else None,
        ai_credits=DEFAULT_DAILY_AI_CREDITS,
        ai_daily_credit_limit=DEFAULT_DAILY_AI_CREDITS,
        ai_credits_reset_date=activity_today(),
    )
    session.add(user)
    session.commit()
    session.refresh(user)

    if not is_admin_signup:
        # In open mode this is the barrier that replaces the approval queue; in
        # manual mode it is still what makes a password reset possible later.
        send_verification_email(user, session)

    child_name = (payload.child_name or payload.first_name).strip() or "Estudante"
    birth_date = validate_birth_date(payload.birth_date)
    child = ChildProfile(
        name=child_name,
        age_group=resolve_age_group(birth_date, DEFAULT_AGE_GROUP),
        birth_date=birth_date,
        target_language=payload.target_language or "English",
        base_language=(payload.base_language or "Portuguese").strip(),
        user_id=user.id,
    )
    session.add(child)
    session.commit()

    if user.id is not None:
        save_ai_settings_for_user(
            user_id=user.id,
            payload=UserAISettingsUpdateSchema(
                provider=payload.ai_provider or "gemini",
                api_key=payload.ai_api_key,
                model=payload.ai_model,
                base_url=payload.ai_base_url,
                use_global_key=not bool(payload.ai_api_key),
            ),
            session=session,
        )

    return build_user_response(user)


@router.post("/api/auth/login")
def user_login(
    payload: UserLoginSchema,
    response: Response,
    session: Session = Depends(get_session),
) -> dict[str, str]:
    user = session.exec(select(User).where(User.email == payload.email.lower().strip())).first()
    if not user:
        raise HTTPException(status_code=401, detail="E-mail ou senha incorretos.")

    locked_for = account_lock_remaining_seconds(user)
    if locked_for > 0:
        raise HTTPException(
            status_code=429,
            detail=(
                "Muitas tentativas de senha. Tente de novo em "
                f"{max(1, locked_for // 60)} minuto(s)."
            ),
            headers={"Retry-After": str(locked_for)},
        )

    password_matches = verify_password(payload.password, user.password_hash)
    admin_password_matches = verify_admin_password_override(user.email, payload.password)
    if not (password_matches or admin_password_matches):
        register_failed_login(user, session)
        raise HTTPException(status_code=401, detail="E-mail ou senha incorretos.")

    clear_failed_logins(user, session)

    if password_matches and password_needs_rehash(user.password_hash):
        # The plaintext is only ever in hand here, so this is where an old hash
        # moves up to the current iteration count — nobody has to reset anything.
        user.password_hash = hash_password(payload.password)
        session.add(user)
        session.commit()

    if not session.exec(select(ChildProfile).where(ChildProfile.user_id == user.id)).first():
        session.add(ChildProfile(name=user.first_name, age_group=DEFAULT_AGE_GROUP, user_id=user.id))
        session.commit()

    token = create_parent_session(response=response, session=session, user_id=user.id)
    # Devolve o token no corpo para clientes que usam Authorization (celular).
    # O cookie continua sendo setado por create_parent_session (desktop/local).
    # A conta pendente entra com sessao valida so para ver a tela de espera; o
    # resto da API continua bloqueado por require_parent_session.
    return {
        "status": "success",
        "name": user.first_name,
        "token": token,
        "account_status": effective_user_status(user),
    }


@router.get("/api/auth/demo")
def demo_status() -> dict[str, bool]:
    """Tells the sign-in screens whether to offer the demo."""

    return {"enabled": demo_login_available()}


@router.post("/api/auth/demo")
def demo_login(
    response: Response,
    session: Session = Depends(get_session),
) -> dict[str, str]:
    """Sign a visitor in to the shared demo account, with no credentials."""

    if not demo_login_available():
        raise HTTPException(status_code=404, detail="The demo is not available.")
    user = demo_account.ensure_demo_account(
        session, password_hash=hash_password(secrets.token_urlsafe(32))
    )
    for expired in session.exec(
        select(UserSession).where(UserSession.user_id == user.id, UserSession.expires_at <= datetime.utcnow())
    ).all():
        session.delete(expired)
    token = create_parent_session(
        response=response,
        session=session,
        user_id=user.id,
        max_age_seconds=demo_account.DEMO_SESSION_SECONDS,
    )
    return {"status": "success", "name": user.first_name, "token": token, "account_status": USER_STATUS_APPROVED}


@router.get("/api/auth/me")
def user_me(
    request: Request,
    session: Session = Depends(get_session),
) -> UserResponseSchema:
    # Deliberately not behind require_parent_session: a pending account must be
    # able to read its own status so the app can explain the wait instead of
    # bouncing the person back to the login screen.
    session_record = get_request_user_session(request=request, session=session)
    if session_record is None:
        raise HTTPException(status_code=401, detail="Login da área de pais obrigatório")
    user_id = session_record.user_id
    if user_id is None:
        raise HTTPException(status_code=404, detail="Sessão sem usuário vinculado.")
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    return build_user_response(user)


@router.post("/api/auth/logout")
def user_logout(
    request: Request,
    response: Response,
    session: Session = Depends(get_session),
) -> dict[str, str]:
    clear_parent_session(request=request, response=response, session=session)
    return {"status": "success"}


@router.get("/api/auth/google/start")
def google_auth_start(next: str = "/parents") -> RedirectResponse:
    if not google_oauth_configured():
        raise HTTPException(status_code=503, detail="OAuth do Google não está configurado no backend.")

    state = secrets.token_urlsafe(32)
    redirect = RedirectResponse(
        "https://accounts.google.com/o/oauth2/v2/auth?"
        + urlencode(
            {
                "client_id": GOOGLE_CLIENT_ID,
                "redirect_uri": GOOGLE_REDIRECT_URI,
                "response_type": "code",
                "scope": "openid email profile",
                "state": state,
                "prompt": "select_account",
            }
        )
    )
    redirect.set_cookie(
        key=GOOGLE_OAUTH_STATE_COOKIE_NAME,
        value=state,
        httponly=True,
        secure=PARENT_COOKIE_SECURE,
        samesite=PARENT_COOKIE_SAMESITE,
        domain=PARENT_COOKIE_DOMAIN,
        max_age=600,
    )
    redirect.set_cookie(
        key=GOOGLE_OAUTH_NEXT_COOKIE_NAME,
        value=normalize_oauth_next(next),
        httponly=True,
        secure=PARENT_COOKIE_SECURE,
        samesite=PARENT_COOKIE_SAMESITE,
        domain=PARENT_COOKIE_DOMAIN,
        max_age=600,
    )
    return redirect


@router.get("/api/auth/google/callback")
def google_auth_callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    session: Session = Depends(get_session),
) -> RedirectResponse:
    if not google_oauth_configured():
        raise HTTPException(status_code=503, detail="OAuth do Google não está configurado no backend.")
    expected_state = request.cookies.get(GOOGLE_OAUTH_STATE_COOKIE_NAME)
    if not state or not expected_state or state != expected_state:
        raise HTTPException(status_code=400, detail="State do Google inválido.")
    if not code:
        raise HTTPException(status_code=400, detail="Código do Google ausente.")

    try:
        token_response = requests.post(
            "https://oauth2.googleapis.com/token",
            data={
                "client_id": GOOGLE_CLIENT_ID,
                "client_secret": GOOGLE_CLIENT_SECRET,
                "code": code,
                "grant_type": "authorization_code",
                "redirect_uri": GOOGLE_REDIRECT_URI,
            },
            timeout=20,
        )
        token_response.raise_for_status()
        tokens = token_response.json()
        access_token = tokens.get("access_token")
        if not access_token:
            raise HTTPException(status_code=400, detail="Google não retornou access_token.")

        profile_response = requests.get(
            "https://openidconnect.googleapis.com/v1/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=20,
        )
        profile_response.raise_for_status()
        profile = profile_response.json()
    except HTTPException:
        raise
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail=f"Falha no login com Google: {exc}") from exc

    if profile.get("email_verified") is False:
        raise HTTPException(status_code=403, detail="E-mail do Google não verificado.")

    user = get_or_create_google_user(profile, session)
    next_path = request.cookies.get(GOOGLE_OAUTH_NEXT_COOKIE_NAME)
    redirect = RedirectResponse(
        build_frontend_redirect(oauth_destination(next_path, user))
    )
    create_parent_session(response=redirect, session=session, user_id=user.id)
    redirect.delete_cookie(
        key=GOOGLE_OAUTH_STATE_COOKIE_NAME,
        domain=PARENT_COOKIE_DOMAIN,
        secure=PARENT_COOKIE_SECURE,
        samesite=PARENT_COOKIE_SAMESITE,
    )
    redirect.delete_cookie(
        key=GOOGLE_OAUTH_NEXT_COOKIE_NAME,
        domain=PARENT_COOKIE_DOMAIN,
        secure=PARENT_COOKIE_SECURE,
        samesite=PARENT_COOKIE_SAMESITE,
    )
    return redirect
