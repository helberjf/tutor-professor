"""Optional Upstash Redis REST transport. Authoritative state stays in Postgres."""
from __future__ import annotations

import hashlib
import logging
import os
import threading
import time

import requests

logger = logging.getLogger(__name__)
_local = threading.local()
_retry_at = 0.0


class Unavailable(Exception):
    pass


def configured() -> bool:
    return bool(os.getenv("UPSTASH_REDIS_REST_URL", "").startswith("https://")
                and os.getenv("UPSTASH_REDIS_REST_TOKEN"))


def key(purpose: str, *parts: object) -> str:
    namespace = os.getenv("REDIS_PREFIX") or os.getenv("VERCEL_ENV", "local")
    digest = hashlib.sha256(repr(parts).encode()).hexdigest()
    return f"tutor:{namespace}:{purpose}:{digest}"


def command(*args):
    global _retry_at
    if not configured() or time.monotonic() < _retry_at:
        raise Unavailable
    if not hasattr(_local, "http"):
        _local.http = requests.Session()
    try:
        response = _local.http.post(
            os.environ["UPSTASH_REDIS_REST_URL"].rstrip("/"),
            headers={"Authorization": "Bearer " + os.environ["UPSTASH_REDIS_REST_TOKEN"]},
            json=[str(arg) for arg in args], timeout=(0.6, 1.0), allow_redirects=False,
        )
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict) or "result" not in data or "error" in data:
            raise ValueError
        return data["result"]
    except (requests.RequestException, ValueError):
        _retry_at = time.monotonic() + 10
        logger.warning("Redis unavailable; using fallback for 10s")
        raise Unavailable from None


_RELEASE = """if redis.call('GET',KEYS[1]) == ARGV[1] then
 return redis.call('DEL',KEYS[1]) else return 0 end"""


def release(name: str, owner: str) -> None:
    try:
        command("EVAL", _RELEASE, 1, name, owner)
    except Unavailable:
        pass  # The lease also expires by itself.
