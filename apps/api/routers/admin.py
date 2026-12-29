"""Routes under /api/admin/, moved out of main.py without behaviour changes.

Shared helpers still live in main.py for now; names the test scripts patch
on `main` are read through `main.<name>` so those patches keep working.
"""
import json
from datetime import datetime
from datetime import timedelta
from deps import USER_STATUS_APPROVED
from deps import USER_STATUS_REJECTED
from deps import get_request_user_session
from deps import get_session
from deps import get_user_ai_settings_record
from deps import logger
from deps import refresh_daily_ai_credits
from deps import user_is_admin
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Request
from models.database import AdminFlashcard
from models.database import ChildProfile
from models.database import ContentReport
from models.database import SharedCourse
from models.database import StudyDiscipline
from models.database import User
from models.database import UserAISettings
from models.database import UserSession
from schemas.schemas import AdminAICreditsSchema
from schemas.schemas import AdminUserReviewSchema
from schemas.schemas import ContentReportSchema
from schemas.schemas import RepositoryOutlineSchema
from schemas.schemas import ResolveContentReportSchema
from schemas.schemas import UserAISettingsSchema
from schemas.schemas import UserAISettingsUpdateSchema
from services import account_data
from services import billing_gateway
from services import demo_account
from services import public_disciplines_service
from services import shared_collection_service
from services.mercadopago_service import PaymentGatewayError
from services.modules import is_module_enabled
from sqlalchemy import func
from sqlmodel import Session
from sqlmodel import select
from fastapi import APIRouter

import main
from main import (
    SIGNUP_MODE,
    AdminFlashcardCreateSchema,
    AdminStudyStreak,
    AdminUserMetrics,
    USER_STATUSES,
    USER_STATUS_PENDING,
    _admin_generation_totals,
    _build_admin_profile_metrics,
    _build_admin_recent_notifications,
    _build_admin_user_schema,
    _require_admin,
    _review_user_account,
    build_ai_settings_schema,
    compute_active_study_streak,
    effective_user_status,
    email_service,
    google_oauth_configured,
    save_ai_settings_for_user,
)


router = APIRouter()


@router.get("/api/admin/check")
def admin_check(
    request: Request,
    session: Session = Depends(get_session),
) -> dict[str, bool | str]:
    session_record = get_request_user_session(request=request, session=session)
    if session_record is None or session_record.user_id is None:
        return {"is_admin": False}
    user = session.get(User, session_record.user_id)
    if user is None:
        return {"is_admin": False}
    is_admin = user_is_admin(user)
    return {"is_admin": is_admin, "email": user.email if is_admin else ""}


@router.get("/api/admin/health")
def admin_system_health(
    request: Request,
    session: Session = Depends(get_session),
) -> dict[str, str]:
    """Operational health exposed to the administrator UI."""

    _require_admin(request, session)
    session.exec(select(func.count(User.id))).one()
    return {
        "status": "ok",
        "database": "ok",
        "timestamp": datetime.utcnow().isoformat(),
        # What still has to be configured before strangers can use the app.
        "email": "ok" if email_service.is_configured else "off",
        "google_login": "ok" if google_oauth_configured() else "off",
        "payments": "ok" if billing_gateway.is_configured() else "off",
        "payment_notifications": "ok" if billing_gateway.webhook_secret() else "off",
        "signup_mode": SIGNUP_MODE,
    }


@router.get("/api/admin/users")
def admin_list_users(
    request: Request,
    status: str | None = None,
    session: Session = Depends(get_session),
) -> list[dict]:
    _require_admin(request, session)
    if status is not None and status not in USER_STATUSES:
        raise HTTPException(status_code=422, detail="Status inválido.")

    users = session.exec(
        select(User)
        .where(User.auth_provider != demo_account.DEMO_AUTH_PROVIDER)
        .order_by(User.created_at.desc(), User.id.desc())
    ).all()
    for user in users:
        refresh_daily_ai_credits(session, user)
    settings_by_user_id = {
        settings.user_id: settings
        for settings in session.exec(select(UserAISettings)).all()
    }
    totals = _admin_generation_totals(session)
    rows = [
        _build_admin_user_schema(
            user, settings_by_user_id.get(user.id or 0), totals.get(user.id or 0, 0)
        )
        for user in users
    ]
    if status is None:
        return rows
    return [row for row in rows if row["status"] == status]


@router.get("/api/admin/users/{user_id}/study-streaks", response_model=list[AdminStudyStreak])
def admin_list_user_study_streaks(
    user_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> list[AdminStudyStreak]:
    _require_admin(request, session)
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")

    profiles = session.exec(
        select(ChildProfile.id, ChildProfile.name)
        .where(ChildProfile.user_id == user_id)
        .order_by(ChildProfile.name, ChildProfile.id)
    ).all()
    coding_enabled = is_module_enabled(user.enabled_modules, "coding")
    streaks = []
    for profile_id, profile_name in profiles:
        streak_days, last_study_date = compute_active_study_streak(
            session, profile_id, coding_enabled=coding_enabled
        )
        streaks.append(
            AdminStudyStreak(
                profile_id=profile_id,
                profile_name=profile_name,
                streak_days=streak_days,
                last_study_date=last_study_date,
            )
        )
    return streaks


@router.get("/api/admin/users/{user_id}/metrics", response_model=AdminUserMetrics)
def admin_get_user_metrics(
    user_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> AdminUserMetrics:
    _require_admin(request, session)
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")

    profiles = session.exec(
        select(ChildProfile.id, ChildProfile.name)
        .where(ChildProfile.user_id == user_id)
        .order_by(ChildProfile.name, ChildProfile.id)
    ).all()
    coding_enabled = is_module_enabled(user.enabled_modules, "coding")
    return AdminUserMetrics(
        last_seen_at=session.exec(
            select(func.max(UserSession.last_seen_at)).where(UserSession.user_id == user_id)
        ).one(),
        profiles=[
            _build_admin_profile_metrics(
                session, profile_id, profile_name, coding_enabled=coding_enabled
            )
            for profile_id, profile_name in profiles
        ],
    )


@router.get("/api/admin/overview")
def admin_overview(
    request: Request,
    session: Session = Depends(get_session),
) -> dict:
    """Counters for the admin dashboard, so the pending queue is visible up front."""

    _require_admin(request, session)
    # Demo visitors are not customers: they would swell every number here.
    users = session.exec(select(User).where(User.auth_provider != demo_account.DEMO_AUTH_PROVIDER)).all()
    demos = select(User.id).where(User.auth_provider == demo_account.DEMO_AUTH_PROVIDER)
    for user in users:
        refresh_daily_ai_credits(session, user)
    counts = {status: 0 for status in USER_STATUSES}
    for user in users:
        status = effective_user_status(user)
        counts[status] = counts.get(status, 0) + 1

    week_ago = datetime.utcnow() - timedelta(days=7)
    return {
        "total_users": len(users),
        "pending_users": counts[USER_STATUS_PENDING],
        "approved_users": counts[USER_STATUS_APPROVED],
        "rejected_users": counts[USER_STATUS_REJECTED],
        "signups_last_7_days": sum(1 for user in users if user.created_at >= week_ago),
        "children": session.exec(
            select(func.count(ChildProfile.id)).where(
                ChildProfile.user_id.is_(None) | ChildProfile.user_id.not_in(demos)
            )
        ).one(),
        "ai_authorized_users": len(session.exec(select(UserAISettings)).all()),
        "out_of_credit_users": sum(
            1
            for user in users
            if not user.ai_unlimited and not user_is_admin(user) and user.ai_credits <= 0
        ),
        "ai_credits_spent": sum(user.ai_credits_used for user in users),
        "recent_notifications": _build_admin_recent_notifications(users),
    }


@router.post("/api/admin/users/{user_id}/approve")
def admin_approve_user(
    user_id: int,
    request: Request,
    payload: AdminUserReviewSchema | None = None,
    session: Session = Depends(get_session),
) -> dict:
    return _review_user_account(
        user_id=user_id,
        status=USER_STATUS_APPROVED,
        note=payload.note if payload else None,
        request=request,
        session=session,
    )


@router.post("/api/admin/users/{user_id}/reject")
def admin_reject_user(
    user_id: int,
    request: Request,
    payload: AdminUserReviewSchema | None = None,
    session: Session = Depends(get_session),
) -> dict:
    return _review_user_account(
        user_id=user_id,
        status=USER_STATUS_REJECTED,
        note=payload.note if payload else None,
        request=request,
        session=session,
    )


@router.delete("/api/admin/users/{user_id}")
def admin_delete_user(
    user_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> dict:
    """Permanently erase a regular account and all of its related data."""

    _require_admin(request, session)
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    if user_is_admin(user):
        raise HTTPException(
            status_code=409,
            detail="A conta do administrador não pode ser apagada.",
        )

    try:
        billing_gateway.cancel_account_subscription(session, user_id)
    except PaymentGatewayError as exc:
        logger.exception("Could not cancel the subscription of account %s", user_id)
        raise HTTPException(
            status_code=502,
            detail="A assinatura desta conta não pôde ser cancelada no Mercado Pago. Nada foi apagado.",
        ) from exc

    email = user.email
    deleted = account_data.delete_account(session, user)
    logger.info("account %s deleted by administrator: %s", email, deleted)
    return {"status": "deleted", "removed": deleted}


@router.put("/api/admin/users/{user_id}/ai-settings", response_model=UserAISettingsSchema)
def admin_save_user_ai_settings(
    user_id: int,
    payload: UserAISettingsUpdateSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> UserAISettingsSchema:
    _require_admin(request, session)
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    record = save_ai_settings_for_user(
        user_id=user_id,
        payload=payload,
        session=session,
    )
    return build_ai_settings_schema(record)


@router.post("/api/admin/users/{user_id}/ai-credits")
def admin_set_user_ai_credits(
    user_id: int,
    payload: AdminAICreditsSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> dict:
    """Set, top up, or uncap the AI credits of one account."""

    _require_admin(request, session)
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    if (
        payload.credits is None
        and payload.add is None
        and payload.daily_limit is None
        and payload.unlimited is None
    ):
        raise HTTPException(status_code=422, detail="Informe credits, add, daily_limit ou unlimited.")

    refresh_daily_ai_credits(session, user)
    if payload.daily_limit is not None:
        user.ai_daily_credit_limit = payload.daily_limit
        if payload.credits is None and payload.add is None:
            user.ai_credits = max(0, payload.daily_limit - user.ai_credits_used_today)
    if payload.credits is not None:
        user.ai_credits = payload.credits
    if payload.add is not None:
        user.ai_credits = max(0, user.ai_credits + payload.add)
    if payload.unlimited is not None:
        user.ai_unlimited = payload.unlimited

    session.add(user)
    session.commit()
    session.refresh(user)

    ai_settings = get_user_ai_settings_record(user_id, session)
    return _build_admin_user_schema(
        user, ai_settings, _admin_generation_totals(session).get(user.id or 0, 0)
    )


@router.delete("/api/admin/users/{user_id}/ai-settings", response_model=UserAISettingsSchema)
def admin_revoke_user_ai_settings(
    user_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> UserAISettingsSchema:
    """Take the AI authorization back, leaving the account itself untouched.

    Approval and AI access are two separate switches, so revoking here does not
    log the person out or block the rest of the app - only AI generation stops.
    """

    _require_admin(request, session)
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")

    record = get_user_ai_settings_record(user_id, session)
    if record is not None:
        # Dropping the row rather than blanking the key: a row with neither a key
        # nor the global flag is a state save_ai_settings_for_user refuses to
        # create, so keeping one here would be a shape nothing else expects.
        session.delete(record)
        session.commit()
    return build_ai_settings_schema(None)


@router.get("/api/admin/learn/modules")
def admin_list_modules(
    request: Request,
    session: Session = Depends(get_session),
) -> list[dict]:
    _require_admin(request, session)
    modules: list[dict] = []
    if not main.ADMIN_LEARN_DIR.exists():
        return modules
    for category_dir in sorted(main.ADMIN_LEARN_DIR.iterdir()):
        if not category_dir.is_dir():
            continue
        for module_file in sorted(category_dir.glob("*.json")):
            try:
                data = json.loads(module_file.read_text(encoding="utf-8"))
                modules.append({
                    "slug": data.get("slug", module_file.stem),
                    "title": data.get("title", module_file.stem),
                    "category": data.get("category", category_dir.name),
                    "description": data.get("description", ""),
                    "total_sections": len(data.get("sections", [])),
                    "total_quiz": len(data.get("quiz", [])),
                })
            except Exception:
                continue
    return modules


@router.get("/api/admin/learn/modules/{slug}")
def admin_get_module(
    slug: str,
    request: Request,
    session: Session = Depends(get_session),
) -> dict:
    _require_admin(request, session)
    if not main.ADMIN_LEARN_DIR.exists():
        raise HTTPException(status_code=404, detail="Módulo não encontrado.")
    for category_dir in main.ADMIN_LEARN_DIR.iterdir():
        if not category_dir.is_dir():
            continue
        for module_file in category_dir.glob("*.json"):
            try:
                data = json.loads(module_file.read_text(encoding="utf-8"))
                if data.get("slug") == slug or module_file.stem == slug:
                    return data
            except Exception:
                continue
    raise HTTPException(status_code=404, detail="Módulo não encontrado.")


@router.get("/api/admin/learn/flashcards")
def admin_list_flashcards(
    request: Request,
    session: Session = Depends(get_session),
) -> list[dict]:
    _require_admin(request, session)
    cards = session.exec(select(AdminFlashcard).order_by(AdminFlashcard.created_at.desc())).all()
    return [
        {
            "id": c.id,
            "front": c.front,
            "back": c.back,
            "category": c.category,
            "code_example": c.code_example,
            "created_at": c.created_at.isoformat(),
        }
        for c in cards
    ]


@router.post("/api/admin/learn/flashcards", status_code=201)
def admin_create_flashcard(
    payload: AdminFlashcardCreateSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> dict:
    _require_admin(request, session)
    card = AdminFlashcard(
        front=payload.front.strip(),
        back=payload.back.strip(),
        category=payload.category.strip() or "general",
        code_example=payload.code_example.strip() if payload.code_example else None,
    )
    session.add(card)
    session.commit()
    session.refresh(card)
    return {
        "id": card.id,
        "front": card.front,
        "back": card.back,
        "category": card.category,
        "code_example": card.code_example,
        "created_at": card.created_at.isoformat(),
    }


@router.delete("/api/admin/learn/flashcards/{card_id}", status_code=204)
def admin_delete_flashcard(
    card_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> None:
    _require_admin(request, session)
    card = session.get(AdminFlashcard, card_id)
    if card is None:
        raise HTTPException(status_code=404, detail="Flashcard não encontrado.")
    session.delete(card)
    session.commit()


# ── Reports about public content ─────────────────────────────────────────────


@router.get("/api/admin/reports", response_model=list[ContentReportSchema])
def admin_list_reports(
    request: Request, status: str = "open", session: Session = Depends(get_session)
) -> list[ContentReportSchema]:
    _require_admin(request, session)
    query = select(ContentReport).order_by(ContentReport.created_at.desc()).limit(200)
    query = query.where(ContentReport.status == "open" if status == "open" else ContentReport.status != "open")
    return [
        ContentReportSchema(
            **row.model_dump(exclude={"reporter_user_id", "resolved_at"}),
            hidden=public_disciplines_service.is_hidden(session, row.kind, row.target_id),
        )
        for row in session.exec(query).all()
    ]


def _report_or_404(session: Session, report_id: int) -> ContentReport:
    row = session.get(ContentReport, report_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Denúncia não encontrada.")
    return row


@router.get("/api/admin/reports/{report_id}/content", response_model=list[RepositoryOutlineSchema])
def admin_read_reported_content(report_id: int, request: Request, session: Session = Depends(get_session)):
    """What readers see, text included, even while it is hidden."""
    _require_admin(request, session)
    row = _report_or_404(session, report_id)
    if row.kind == "course":
        course = session.get(SharedCourse, row.target_id)
        return shared_collection_service.outline(session, course) if course else []
    discipline = session.get(StudyDiscipline, row.target_id)
    author = session.get(ChildProfile, discipline.child_id) if discipline else None
    return public_disciplines_service.outline(session, discipline, author, full=True) if author else []


@router.post("/api/admin/reports/{report_id}/resolve", status_code=204)
def admin_resolve_report(
    report_id: int, payload: ResolveContentReportSchema, request: Request, session: Session = Depends(get_session)
) -> None:
    _require_admin(request, session)
    public_disciplines_service.resolve(session, _report_or_404(session, report_id), payload.action == "remove")
    session.commit()
