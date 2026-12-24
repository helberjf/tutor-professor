"""The public pages promise what the API delivers.

Prices and limits are written in the site so a visitor does not wait for the
API. The API is what applies them, so the two are compared here.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "apps" / "web" / "src"
sys.path.insert(0, str(ROOT / "apps" / "api"))

from services import billing_service  # noqa: E402


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def published_plans() -> dict[str, dict[str, str]]:
    source = read(WEB / "lib" / "plans.ts")
    plans = {}
    for entry in re.findall(r"^  \{ (code: .*?) \},$", source, re.MULTILINE):
        fields = dict(re.findall(r"(\w+): ('[^']*'|[^,]+)", entry))
        plans[fields["code"].strip("'")] = {key: value.strip("'") for key, value in fields.items()}
    return plans


def check_plans() -> None:
    published = published_plans()
    offered = {plan.code: plan for plan in billing_service.public_plans()}
    assert published.keys() == offered.keys(), (published.keys(), offered.keys())
    match = re.search(r"^DEFAULT_DAILY_AI_CREDITS = (\d+)", read(ROOT / "apps" / "api" / "main.py"), re.MULTILINE)
    assert match, "DEFAULT_DAILY_AI_CREDITS moved: update this test"
    minimum = int(match.group(1))
    for code, plan in offered.items():
        students = "null" if plan.max_children == billing_service.UNLIMITED else str(plan.max_children)
        expected = {
            "name": plan.name,
            "priceCents": str(plan.price_cents),
            "students": students,
            "aiPerDay": str(max(plan.daily_ai_generations, minimum)),
            "trialDays": str(plan.trial_days),
        }
        actual = {key: published[code][key] for key in expected}
        assert actual == expected, f"{code}: the site says {actual}, the API applies {expected}"


def check_legal_pages() -> None:
    for name in ("termos", "privacidade", "planos"):
        assert (WEB / "app" / name / "page.tsx").exists(), f"/{name} is missing"
    register = read(WEB / "app" / "register" / "page.tsx")
    assert "/termos" in register and "/privacidade" in register, "sign-up must link what is being accepted"
    assert "accept_terms" in register, "sign-up must send the acceptance"
    privacy = read(WEB / "app" / "privacidade" / "page.tsx")
    assert "anotações e resultados de estudo" in privacy, "analyses send study results to the AI: the policy says so"
    assert "tenant" not in privacy.lower()


if __name__ == "__main__":
    check_plans()
    check_legal_pages()
    print("public page tests passed")
