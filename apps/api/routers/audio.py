"""Routes under /api/audio/, moved out of main.py without behaviour changes.

Shared helpers still live in main.py for now; names the test scripts patch
on `main` are read through `main.<name>` so those patches keep working.
"""
import hmac
from datetime import datetime
from deps import audio_cache_dir
from deps import get_session
from deps import logger
from deps import tts_service
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Request
from fastapi import Response
from fastapi.responses import FileResponse
from fastapi.responses import RedirectResponse
from pathlib import Path
from schemas.schemas import SpeakRequestSchema
from schemas.schemas import SpeakResponseSchema
from services.audio_store import AudioStoreError
from services.tts_service import language_bcp47 as tts_language_bcp47
from sqlmodel import Session
from starlette.concurrency import run_in_threadpool
from fastapi import APIRouter

import main
from main import (
    AUDIO_URL_TTL_SECONDS,
    _speech_settings,
    build_audio_url,
    resolve_kokoro_url,
    run_then_close,
    sign_audio_filename,
)


router = APIRouter()


@router.get("/api/audio/file/{filename}")
def get_audio_file(filename: str, expires: int = 0, signature: str = "") -> Response:
    # Reject anything with a path separator before touching the filesystem: the
    # name comes straight from the URL.
    if filename != Path(filename).name or filename.startswith("."):
        raise HTTPException(status_code=404, detail="Áudio não encontrado.")
    if expires < int(datetime.utcnow().timestamp()):
        raise HTTPException(status_code=403, detail="Link de áudio expirado.")
    expected = sign_audio_filename(filename, expires)
    if not hmac.compare_digest(expected, signature or ""):
        raise HTTPException(status_code=403, detail="Link de áudio inválido.")

    audio_path = (audio_cache_dir / filename).resolve()
    if audio_cache_dir.resolve() in audio_path.parents and audio_path.is_file():
        return FileResponse(audio_path, media_type="audio/mpeg")

    # Not on this instance's disk. It may still be in shared storage — written by
    # another instance, or by this one before it was recycled.
    if main.audio_store is not None:
        try:
            return RedirectResponse(main.audio_store.signed_url(filename, AUDIO_URL_TTL_SECONDS))
        except AudioStoreError:
            logger.warning("Áudio %s is in neither the local cache nor the store", filename)
    raise HTTPException(status_code=404, detail="Áudio não encontrado.")


@router.post("/api/audio/speak", response_model=SpeakResponseSchema)
async def speak_text(
    payload: SpeakRequestSchema,
    request: Request,
    session: Session = Depends(get_session),
) -> SpeakResponseSchema:
    def settings():
        voice, language = _speech_settings(payload, request, session)
        if (main.jobs.enabled() and main.audio_store is not None and payload.next_text
                and payload.next_text.strip() and payload.next_text != payload.text):
            actor = main.require_parent_session(request, session)
            child = main.get_requested_child(request=request, session=session)
            if actor.user_id and not main.demo_account.demo_request.get():
                main.jobs.enqueue(session, "audio", actor.user_id, child.id,
                    dict(session_id=actor.id, text=payload.next_text, language=language),
                    identity=[payload.next_text, voice, language])
                session.commit()
        return voice, language

    voice, language = await run_then_close(session, settings)
    lang = tts_language_bcp47(language)
    audio_file = await tts_service.generate_speech(
        payload.text,
        voice,
        language=language,
        kokoro_url=await run_in_threadpool(resolve_kokoro_url),
    )
    if not audio_file:
        return SpeakResponseSchema(audio_url=None, fallback_text=payload.text, lang=lang)

    return SpeakResponseSchema(
        audio_url=await run_in_threadpool(build_audio_url, audio_file), lang=lang
    )
