"""Errors that happened in somebody's browser, written to the server's log.

A screen that breaks never reaches the API, so without this the only report of
it is a person giving up. Nothing here is stored: it is one log line.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter
from pydantic import BaseModel, Field

logger = logging.getLogger("tutor.client")

router = APIRouter()


class ClientErrorSchema(BaseModel):
    message: str = Field(max_length=300)
    # The path alone: a query string can hold a reset token or an e-mail.
    path: str = Field(default="", max_length=200)
    digest: str = Field(default="", max_length=80)


def _one_line(text: str) -> str:
    """Whoever writes this text is outside: it must not forge a second log line."""
    return "".join(character if character.isprintable() else " " for character in text)


@router.post("/api/client-errors", status_code=204, response_model=None)
def report_client_error(payload: ClientErrorSchema) -> None:
    logger.error(
        "client error path=%s digest=%s message=%s",
        _one_line(payload.path.partition("?")[0].partition("#")[0]),
        _one_line(payload.digest),
        _one_line(payload.message),
    )
