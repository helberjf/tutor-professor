"""Routes under /api/chat/, moved out of main.py without behaviour changes.

Shared helpers still live in main.py for now; names the test scripts patch
on `main` are read through `main.<name>` so those patches keep working.
"""
from deps import get_session
from deps import tts_service
from fastapi import Depends
from fastapi import Request
from schemas.schemas import ChatRequestSchema
from schemas.schemas import ChatResponseSchema
from sqlmodel import Session
from starlette.concurrency import run_in_threadpool
from fastapi import APIRouter
from main import (
    _tutor_reply,
    build_audio_url,
    resolve_kokoro_url,
    run_then_close,
)


router = APIRouter()


@router.post("/api/chat", response_model=ChatResponseSchema)
async def chat_with_tutor(
    payload: ChatRequestSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> ChatResponseSchema:
    response_text, auto_audio, voice = await run_then_close(
        session, lambda: _tutor_reply(payload, request, session)
    )

    audio_url = None
    if auto_audio:
        audio_file = await tts_service.generate_speech(
            response_text,
            voice,
            kokoro_url=await run_in_threadpool(resolve_kokoro_url),
        )
        if audio_file:
            audio_url = await run_in_threadpool(build_audio_url, audio_file)

    return ChatResponseSchema(response=response_text, audio_url=audio_url)
