"""Experiments reach the team first, and browser errors reach the log."""
from __future__ import annotations

import asyncio
import logging
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parent.parent
TMP_DIR = Path(tempfile.mkdtemp(prefix="english-kids-experiments-"))
os.environ["DATABASE_URL"] = f"sqlite:///{(TMP_DIR / 'experiments.sqlite').as_posix()}"
os.environ["APP_ENV"] = "test"
os.environ["SESSION_SECRET"] = "test-session-secret"
os.environ["TTS_PROVIDER"] = "none"
os.environ["AUDIO_CACHE_DIR"] = str(TMP_DIR / "audio")
os.environ["AUTH_RATE_LIMIT"] = "3"
os.environ.pop("EXPERIMENT_STAGES", None)
os.environ.pop("INTERNAL_EMAILS", None)
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

import httpx  # noqa: E402

import main  # noqa: E402
from services import experiments  # noqa: E402

NAME = "one_tap_home"


def check_stages() -> None:
    def seen(email: str = "client@example.com", is_admin: bool = False, **env: str) -> bool:
        with patch.dict(os.environ, env):
            return NAME in experiments.enabled_for(email, is_admin=is_admin)

    assert experiments.EXPERIMENTS[NAME] == "internal", "a new experiment starts with the team"
    assert not seen(), "a customer must not see an internal experiment"
    assert seen(is_admin=True), "the administrator sees it"
    assert seen("Tester@Example.com", INTERNAL_EMAILS="other@example.com, tester@example.com")
    assert not seen("", INTERNAL_EMAILS=" , "), "a blank list lets nobody in"
    assert seen(EXPERIMENT_STAGES=f"{NAME}=all"), "a stage opens it to everybody"
    assert not seen(is_admin=True, EXPERIMENT_STAGES=f"{NAME}=off"), "off is off for the team too"
    assert not seen(EXPERIMENT_STAGES=f"{NAME}=everyone,unknown=all"), "a typo switches nothing on"
    with patch.dict(os.environ, {"EXPERIMENT_STAGES": "unknown=all"}):
        assert "unknown" not in experiments.stages()


async def check_client_errors() -> None:
    lines: list[str] = []
    handler = logging.Handler()
    handler.emit = lambda record: lines.append(record.getMessage())  # type: ignore[method-assign]
    logging.getLogger("tutor.client").addHandler(handler)
    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        sent = await client.post(
            "/api/client-errors",
            json={"message": "TypeError: x\nfake line", "path": "/reset-password?token=segredo#code=1"},
        )
        assert sent.status_code == 204, sent.text
        assert len(lines) == 1 and "\n" not in lines[0], lines
        assert "/reset-password" in lines[0] and "segredo" not in lines[0] and "code=1" not in lines[0]
        assert (await client.post("/api/client-errors", json={"message": "x" * 301})).status_code == 422
        await client.post("/api/client-errors", json={"message": "x"})
        limited = await client.post("/api/client-errors", json={"message": "x"})
        assert limited.status_code == 429, "a stranger must not be able to flood the log"


if __name__ == "__main__":
    check_stages()
    asyncio.run(check_client_errors())
    print("experiments and client error tests passed")
