"""Routes under /api/auth/, moved out of main.py without behaviour changes.

Shared helpers still live in main.py for now; names the test scripts patch
on `main` are read through `main.<name>` so those patches keep working.
"""
import hmac
import re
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
from deps import logger
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Request
from fastapi import Response
from fastapi.responses import RedirectResponse
from models.database import ChildProfile
from models.database import User
from schemas.schemas import EmailRequestSchema
from schemas.schemas import GoogleLoginExchangeSchema
from schemas.schemas import PasswordResetRequestSchema
from schemas.schemas import PublicConfigSchema
from schemas.schemas import UserAISettingsUpdateSchema
from schemas.schemas import UserLoginSchema
from schemas.schemas import UserRegisterSchema
from schemas.schemas import UserResponseSchema
from schemas.schemas import VerifyEmailSchema
from services import billing_gateway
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
    AUTH_TOKEN_GOOGLE_LOGIN,
    AUTH_TOKEN_PASSWORD_RESET,
    DEFAULT_DAILY_AI_CREDITS,
    GENERIC_EMAIL_SENT_DETAIL,
    GOOGLE_CLIENT_ID,
    GOOGLE_CLIENT_SECRET,
    GOOGLE_LOGIN_CODE_TTL,
    GOOGLE_OAUTH_CHALLENGE_COOKIE_NAME,
    GOOGLE_OAUTH_NEXT_COOKIE_NAME,
    GOOGLE_OAUTH_STATE_COOKIE_NAME,
    GOOGLE_REDIRECT_URI,
    PARENT_COOKIE_DOMAIN,
    PARENT_COOKIE_SAMESITE,
    PARENT_COOKIE_SECURE,
    SIGNUP_MODE,
    SIGNUP_MODE_OPEN,
    TERMS_VERSION,
    USER_STATUS_PENDING,
    account_lock_remaining_seconds,
    build_frontend_redirect,
    build_user_response,
    child_needs_supervision,
    clear_failed_logins,
    clear_parent_session,
    consume_auth_token,
    create_parent_session,
    demo_login_available,
    effective_user_status,
    email_service,
    get_or_create_google_user,
    google_login_challenge,
    google_oauth_configured,
    hash_cpf,
    hash_password,
    issue_auth_token,
    normalize_oauth_next,
    notify_admin_of_signup,
    oauth_destination,
    password_needs_rehash,
    record_terms_acceptance,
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

# What the website sends to start a Google sign-in: the SHA-256 of a secret it
# keeps to itself.
_CHALLENGE = re.compile(r"^[0-9a-f]{64}$")


@router.get("/api/auth/config", response_model=PublicConfigSchema)
def public_config() -> PublicConfigSchema:
    """What this deployment offers, so no screen shows a button that cannot work."""

    return PublicConfigSchema(
        google_login=google_oauth_configured(),
        demo=demo_login_available(),
        signup_mode=SIGNUP_MODE,
        email=email_service.is_configured,
        payments=billing_gateway.is_configured(),
        terms_version=TERMS_VERSION,
    )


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
    has_cpf = bool((payload.cpf or "").strip()) and not payload.is_foreign
    if has_cpf and not validate_cpf(payload.cpf or ""):
        raise HTTPException(status_code=422, detail="CPF inválido.")
    if payload.accept_terms is False:
        raise HTTPException(status_code=422, detail="Aceite os termos de uso para criar a conta.")

    # The browser shows the same rules while typing, but this is the check that
    # actually holds: a direct HTTP call never runs the client-side meter.
    strength = validate_password_strength(payload.password)
    if not strength.is_valid:
        raise HTTPException(status_code=422, detail=password_policy_detail(strength))

    email = payload.email.lower().strip()
    if demo_account.is_demo_email(email) or session.exec(select(User).where(User.email == email)).first():
        raise HTTPException(status_code=409, detail="Este e-mail já está cadastrado.")

    if not has_cpf:
        # The column is unique and not null, and nobody has to give a CPF, so
        # the account gets a one-off marker (same idea as the Google sign-up).
        cpf_hash = f"none:{uuid.uuid4().hex}"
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
    if payload.accept_terms:
        record_terms_acceptance(user)
    session.add(user)
    session.commit()
    session.refresh(user)

    if not is_admin_signup:
        # In open mode this is the barrier that replaces the approval queue; in
        # manual mode it is still what makes a password reset possible later.
        send_verification_email(user, session)
        notify_admin_of_signup(user)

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
    if payload.accept_supervision and child_needs_supervision(child):
        child.supervision_accepted_at = datetime.utcnow()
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
    """Open a demo account for one visitor, with no credentials."""

    if not demo_login_available():
        raise HTTPException(status_code=404, detail="A demonstração não está disponível agora.")
    try:
        user = demo_account.create_demo_account(
            session, password_hash=hash_password(secrets.token_urlsafe(32))
        )
    except demo_account.DemoFullError as exc:
        raise HTTPException(
            status_code=503,
            detail="A demonstração está com muitas visitas agora. Tente de novo em alguns minutos.",
        ) from exc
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


# ── Google ────────────────────────────────────────────────────────────────────
# The API and the website live on different domains, so a cookie set here is one
# the website never sees. The callback hands over a one-time code instead, and
# the website trades it for its session. The code is useless without the secret
# the same browser tab kept when it started (`verifier`), which is what stops
# somebody from sending a link that signs another person in to the wrong account.


def _google_cookie_options() -> dict:
    return {
        "httponly": True,
        "secure": PARENT_COOKIE_SECURE,
        "samesite": PARENT_COOKIE_SAMESITE,
        "domain": PARENT_COOKIE_DOMAIN,
    }


def _finish_google_redirect(target: str) -> RedirectResponse:
    redirect = RedirectResponse(target)
    for cookie in (
        GOOGLE_OAUTH_STATE_COOKIE_NAME,
        GOOGLE_OAUTH_NEXT_COOKIE_NAME,
        GOOGLE_OAUTH_CHALLENGE_COOKIE_NAME,
    ):
        redirect.delete_cookie(key=cookie, **_google_cookie_options())
    return redirect


def _google_failure(reason: str) -> RedirectResponse:
    """Back to the sign-in screen, which explains it, instead of raw JSON."""

    return _finish_google_redirect(build_frontend_redirect(f"/login?google={reason}"))


@router.get("/api/auth/google/start")
def google_auth_start(next: str = "/parents", challenge: str = "") -> RedirectResponse:
    if not google_oauth_configured():
        return _google_failure("desligado")
    if not _CHALLENGE.fullmatch(challenge):
        return _google_failure("falhou")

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
    for key, value in (
        (GOOGLE_OAUTH_STATE_COOKIE_NAME, state),
        (GOOGLE_OAUTH_NEXT_COOKIE_NAME, normalize_oauth_next(next)),
        (GOOGLE_OAUTH_CHALLENGE_COOKIE_NAME, challenge),
    ):
        redirect.set_cookie(key=key, value=value, max_age=600, **_google_cookie_options())
    return redirect


@router.get("/api/auth/google/callback")
def google_auth_callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    session: Session = Depends(get_session),
) -> RedirectResponse:
    if not google_oauth_configured():
        return _google_failure("desligado")
    expected_state = request.cookies.get(GOOGLE_OAUTH_STATE_COOKIE_NAME) or ""
    challenge = request.cookies.get(GOOGLE_OAUTH_CHALLENGE_COOKIE_NAME) or ""
    if (
        not state
        or not hmac.compare_digest(state.encode("utf-8"), expected_state.encode("utf-8"))
        or not _CHALLENGE.fullmatch(challenge)
    ):
        return _google_failure("expirou")
    if not code:
        # The person pressed "cancel" on Google's screen.
        return _google_failure("cancelado")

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
        access_token = token_response.json().get("access_token")
        if not access_token:
            logger.warning("Google sign-in: the token answer carried no access_token")
            return _google_failure("falhou")

        profile_response = requests.get(
            "https://openidconnect.googleapis.com/v1/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=20,
        )
        profile_response.raise_for_status()
        profile = profile_response.json()
    except (requests.RequestException, ValueError):
        logger.warning("Google sign-in failed talking to Google", exc_info=True)
        return _google_failure("falhou")

    # Only an explicit yes: the address is about to be trusted to find an account.
    if profile.get("email_verified") not in (True, "true") or not profile.get("sub"):
        return _google_failure("email")
    if demo_account.is_demo_email(profile.get("email")):
        return _google_failure("falhou")

    user = get_or_create_google_user(profile, session)
    login_code = issue_auth_token(
        user=user,
        purpose=AUTH_TOKEN_GOOGLE_LOGIN,
        ttl=GOOGLE_LOGIN_CODE_TTL,
        session=session,
        binding=challenge,
    )
    destination = oauth_destination(request.cookies.get(GOOGLE_OAUTH_NEXT_COOKIE_NAME), user)
    # After the "#", so the code reaches the page and no server log on the way.
    fragment = urlencode({"code": login_code, "next": destination})
    return _finish_google_redirect(f"{build_frontend_redirect('/login/google')}#{fragment}")


@router.post("/api/auth/google/exchange")
def google_auth_exchange(
    payload: GoogleLoginExchangeSchema,
    response: Response,
    session: Session = Depends(get_session),
) -> dict[str, str]:
    """Trade the one-time code for a session."""

    user = consume_auth_token(
        raw_token=payload.code,
        purpose=AUTH_TOKEN_GOOGLE_LOGIN,
        session=session,
        binding=google_login_challenge(payload.verifier),
    )
    token = create_parent_session(response=response, session=session, user_id=user.id)
    return {
        "status": "success",
        "name": user.first_name,
        "token": token,
        "account_status": effective_user_status(user),
    }
