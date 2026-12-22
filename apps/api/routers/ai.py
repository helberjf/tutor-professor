"""Routes under /api/ai/, moved out of main.py without behaviour changes.

Shared helpers still live in main.py for now; names the test scripts patch
on `main` are read through `main.<name>` so those patches keep working.
"""
from deps import get_session
from deps import get_user_ai_settings_record
from deps import refresh_daily_ai_credits
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Request
from models.database import User
from schemas.schemas import AIProviderSchema
from schemas.schemas import UserAISettingsSchema
from schemas.schemas import UserAISettingsUpdateSchema
from sqlmodel import Session
from fastapi import APIRouter

import main
from main import (
    AI_PROVIDER_OPTIONS,
    build_ai_credits_schema,
    build_ai_settings_schema,
    save_ai_settings_for_user,
)


router = APIRouter()


@router.get("/api/ai/providers", response_model=list[AIProviderSchema])
def list_ai_providers() -> list[AIProviderSchema]:
    return [AIProviderSchema(**provider) for provider in AI_PROVIDER_OPTIONS]


@router.get("/api/ai/credits")
def get_my_ai_credits(
    request: Request,
    session: Session = Depends(get_session),
) -> dict:
    session_record = main.require_parent_session(request, session)
    if session_record.user_id is None:
        return build_ai_credits_schema(None)
    user = session.get(User, session_record.user_id)
    if user is not None:
        refresh_daily_ai_credits(session, user)
    return build_ai_credits_schema(user)


@router.get("/api/ai/settings", response_model=UserAISettingsSchema)
@router.get("/api/user/ai-settings", response_model=UserAISettingsSchema)
def get_user_ai_settings(
    request: Request,
    session: Session = Depends(get_session),
) -> UserAISettingsSchema:
    session_record = main.require_parent_session(request, session)
    if session_record.user_id is None:
        raise HTTPException(status_code=403, detail="Configurações de IA requerem login de usuário.")
    return build_ai_settings_schema(get_user_ai_settings_record(session_record.user_id, session))


@router.put("/api/ai/settings", response_model=UserAISettingsSchema)
@router.post("/api/user/ai-settings", response_model=UserAISettingsSchema)
def save_user_ai_settings(
    payload: UserAISettingsUpdateSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> UserAISettingsSchema:
    session_record = main.require_parent_session(request, session)
    if session_record.user_id is None:
        raise HTTPException(status_code=403, detail="Configurações de IA requerem login de usuário.")
    record = save_ai_settings_for_user(user_id=session_record.user_id, payload=payload, session=session)
    return build_ai_settings_schema(record)
