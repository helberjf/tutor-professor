"""Changes that reach the team before they reach every account.

An experiment is a name and a stage. "internal" shows it only to the
administrator and to the addresses in INTERNAL_EMAILS, so it is used for real
before anybody else sees it. EXPERIMENT_STAGES moves one without a new version:

    EXPERIMENT_STAGES="one_tap_home=all"

An experiment ends: once it is for everybody, or given up, its name leaves this
file together with the branch it kept in the code.
"""

from __future__ import annotations

import os

STAGES = ("off", "internal", "all")

EXPERIMENTS: dict[str, str] = {
    # The day's queue as one button at the top of the home screen.
    "one_tap_home": "internal",
}


def stages() -> dict[str, str]:
    current = dict(EXPERIMENTS)
    for entry in os.getenv("EXPERIMENT_STAGES", "").split(","):
        name, _, stage = (part.strip() for part in entry.partition("="))
        # A typo must not switch anything on: only known names and stages count.
        if name in current and stage in STAGES:
            current[name] = stage
    return current


def is_internal(email: str, *, is_admin: bool) -> bool:
    listed = {item.strip().lower() for item in os.getenv("INTERNAL_EMAILS", "").split(",") if item.strip()}
    return is_admin or email.strip().lower() in listed


def enabled_for(email: str, *, is_admin: bool) -> list[str]:
    internal = is_internal(email, is_admin=is_admin)
    return sorted(name for name, stage in stages().items() if stage == "all" or (stage == "internal" and internal))
