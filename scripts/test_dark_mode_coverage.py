"""Fail when the app uses a light-theme utility class that dark mode does not remap.

Dark mode is implemented in globals.css by overriding a fixed list of Tailwind
classes. That list is easy to fall behind: using a shade nobody listed yet leaves
near-black text on the dark card, and nothing warns you — it just looks broken.
That is how `text-slate-950` shipped unreadable.

This test enumerates the classes the app actually uses and asserts each one is
covered by a `html[data-theme='dark']` rule.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "apps" / "web" / "src"
GLOBALS_CSS = SRC / "app" / "globals.css"

# Every coloured Tailwind text utility used by the app needs an explicit dark
# counterpart. Several of these are fine on a light card but become too dark
# when the card is remapped to the dark surface. 100/200 are intentionally
# excluded because they are already light enough for dark surfaces.
DARK_TEXT_SHADES = {"300", "400", "500", "600", "700", "800", "900", "950"}
TAILWIND_COLOR_FAMILIES = {
    "amber",
    "blue",
    "cyan",
    "emerald",
    "green",
    "indigo",
    "orange",
    "red",
    "rose",
    "sky",
    "slate",
    "teal",
    "violet",
}
CUSTOM_TEXT_CLASSES = {
    "text-primary",
    "text-primary-dark",
    "text-secondary-dark",
    "text-accent-dark",
    "text-kid-pink",
    "text-kid-orange",
}

# Light surfaces that need a dark counterpart.
LIGHT_SURFACE_CLASSES = {"bg-white", "bg-slate-50", "bg-slate-100"}

# Tinted surfaces are the other half of the same trap. A `bg-sky-100` icon tile
# keeps its light tint on a dark card while `text-sky-700` on top of it *is*
# remapped to a light shade, so the glyph turns light-on-light and disappears.
# That is how the level badge on the home page shipped unreadable. Only the
# pale shades belong here: 300+ are dark enough to stand on a dark card.
TINT_SURFACE_SHADES = {"50", "100", "200"}
CUSTOM_TINT_CLASSES = ("primary-light", "secondary-light", "accent-light")


def tint_surfaces(text: str) -> set[str]:
    """Pale tints in use, opacity suffix included.

    `bg-emerald-50/70` is a different class from `bg-emerald-50`, so covering the
    solid shade does nothing for it: that is how the admin notifications shipped
    with light text on a light card. A tint whose own class string already has a
    `dark:bg-*` counterpart handles the theme by itself.
    """
    families = "|".join(sorted(TAILWIND_COLOR_FAMILIES - {"slate"}))
    shades = "|".join(sorted(TINT_SURFACE_SHADES))
    customs = "|".join(CUSTOM_TINT_CLASSES)
    pattern = rf"(?<![\w:-])bg-(?:(?:{families})-(?:{shades})|{customs})(?:/\d+)?(?![\w/-])"
    found: set[str] = set()
    for literal in re.split(r"['\"`]", text):
        if "dark:bg-" in literal:
            continue
        found.update(re.findall(pattern, literal))
    return found


def hover_surfaces(text: str) -> set[str]:
    """Light surfaces that only appear under the pointer.

    `hover:bg-emerald-50` is one more class that `.bg-emerald-50` never reaches:
    "Virar carta" turned white under light text that way. Faint white overlays on
    coloured buttons (`hover:bg-white/15`) are intentional.
    """
    families = "|".join(sorted(TAILWIND_COLOR_FAMILIES))
    shades = "|".join(sorted(TINT_SURFACE_SHADES))
    customs = "|".join(CUSTOM_TINT_CLASSES)
    pattern = rf"(?<![\w:-])hover:bg-(?:(?:{families})-(?:{shades})(?:/\d+)?|(?:{customs})(?:/\d+)?|white(?:/[6-9]\d)?)(?![\w/-])"
    found: set[str] = set()
    for literal in re.split(r"['\"`]", text):
        if "dark:hover:bg-" not in literal:
            found.update(re.findall(pattern, literal))
    return found


def used_classes() -> set[str]:
    found: set[str] = set()
    for path in SRC.rglob("*.tsx"):
        text = path.read_text(encoding="utf-8")
        for family in TAILWIND_COLOR_FAMILIES:
            for literal in re.split(r"['\"`]", text):
                for shade in re.findall(rf"(?<![\w-])text-{family}-(\d{{2,3}}(?:/\d+)?)(?![\w-])", literal):
                    # A faded text colour paired with its own `dark:text-*` is themed already.
                    if "/" in shade and "dark:text-" in literal:
                        continue
                    if shade.split("/", 1)[0] in DARK_TEXT_SHADES:
                        found.add(f"text-{family}-{shade}")
        for cls in CUSTOM_TEXT_CLASSES:
            if re.search(rf"(?<![\w-]){re.escape(cls)}(?![\w-])", text):
                found.add(cls)
        for cls, opacity in re.findall(r"(?<![\w-])((?:bg-white|bg-slate-50|bg-slate-100)(?:/(\d+))?)(?![\w/-])", text):
            # Subtle white overlays on dark/gradient actions are intentional.
            # Opaque card surfaces must follow the theme, including /80.
            if not opacity or int(opacity) >= 60:
                found.add(cls)
        found |= tint_surfaces(text) | hover_surfaces(text)
    return found


def covered_classes() -> set[str]:
    css = GLOBALS_CSS.read_text(encoding="utf-8")
    covered: set[str] = set()
    for block in re.findall(r"html\[data-theme='dark'\][^{]*\{", css):
        for cls in re.findall(r"\.((?:text|bg)-[a-z0-9/-]+)", block):
            covered.add(cls)
        for cls in re.findall(r"\[class~='((?:text|bg)-[a-z0-9/-]+)'\]", block):
            covered.add(cls)
        for cls in re.findall(r"\[class~='(hover:bg-[a-z0-9/-]+)'\]:hover", block):
            covered.add(cls)
    return covered


def main() -> None:
    used = used_classes()
    covered = covered_classes()
    missing = sorted(used - covered)

    if missing:
        raise AssertionError(
            "These classes are used in the app but dark mode never remaps them, so "
            "they keep their light-theme colour on a dark background:\n  "
            + "\n  ".join(missing)
            + f"\n\nAdd them to a html[data-theme='dark'] rule in {GLOBALS_CSS.relative_to(ROOT)}."
        )

    print(f"Dark mode coverage OK ({len(used)} light-theme classes, all remapped).")


if __name__ == "__main__":
    main()
