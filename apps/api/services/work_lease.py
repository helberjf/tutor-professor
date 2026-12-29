"""One worker at a time on slow work, across every instance, with no open transaction.

An advisory lock would hold a pooled connection for as long as the provider
takes to answer. A lease is a row with an expiry: taking and releasing it are
two short statements, and a worker that dies simply lets it run out.

The row lives in `ratelimitcounter`, already shared by every instance and
already pruned by expiry. Buckets there start at a real epoch second, so
window_start = 0 can never be one of them.
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timedelta

from sqlalchemy import DateTime, bindparam, text

_CLAIM = text(
    """
    INSERT INTO ratelimitcounter (rule, subject, window_start, hits, expires_at)
    VALUES (:rule, :subject, 0, 1, :expires_at)
    ON CONFLICT (rule, subject, window_start)
    DO UPDATE SET expires_at = EXCLUDED.expires_at
    WHERE ratelimitcounter.expires_at <= :now
    RETURNING hits
    """
).bindparams(bindparam("expires_at", type_=DateTime), bindparam("now", type_=DateTime))

_RELEASE = text(
    """
    DELETE FROM ratelimitcounter
    WHERE rule = :rule AND subject = :subject AND window_start = 0 AND expires_at = :expires_at
    """
).bindparams(bindparam("expires_at", type_=DateTime))


def _subject(parts: tuple[object, ...]) -> str:
    # Hashed because titles are free text and the column is not that wide.
    return hashlib.blake2b(repr(parts).encode("utf-8"), digest_size=16).hexdigest()


def claim_lease(bind, name: str, *parts: object, seconds: int) -> datetime | None:
    """The lease's expiry, which is also its receipt, or None while somebody holds it."""

    now = datetime.utcnow()
    expires_at = now + timedelta(seconds=seconds)
    with bind.begin() as connection:
        row = connection.execute(
            _CLAIM,
            {"rule": name, "subject": _subject(parts), "expires_at": expires_at, "now": now},
        ).first()
    return expires_at if row is not None else None


def release_lease(bind, name: str, *parts: object, receipt: datetime) -> None:
    """Let go of our own lease; one taken over after expiring is left alone."""

    with bind.begin() as connection:
        connection.execute(
            _RELEASE, {"rule": name, "subject": _subject(parts), "expires_at": receipt}
        )
