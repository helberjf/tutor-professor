"""Run the test scripts several at a time and show only what failed.

    python scripts/run_tests.py            # API and web
    python scripts/run_tests.py api        # scripts/test_*.py
    python scripts/run_tests.py web        # apps/web/scripts/test-*.mjs
    python scripts/run_tests.py billing    # only names containing "billing"

Every script is a program of its own with its own temporary database, so they do
not see each other. --jobs limits how many run at once, and --shard 1/2 runs half of
them, for a CI job that divides the work with another.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "apps" / "web"
TIMEOUT_SECONDS = 600
# Needs a site already running on port 3198; see docs/testing.md.
NEEDS_SERVER = {"test-exam-generation-browser.mjs"}
# One unittest file that would hold the whole run open, so it goes in parts.
SPLIT = {"test_database_bootstrap.py": 3}
# Started first, for the same reason.
SLOW = ("test_database_bootstrap", "test_api_routes")


def parts(path: Path) -> list[list[str]]:
    """The arguments of each part of a script; one empty part when it is not split."""
    count = SPLIT.get(path.name, 1)
    if count == 1:
        return [[]]
    source = path.read_text(encoding="utf-8")
    case = re.findall(r"^class (\w+)\(unittest\.TestCase\)", source, re.MULTILINE)
    tests = re.findall(r"^    def (test_\w+)", source, re.MULTILINE)
    if len(case) != 1 or not tests:
        raise SystemExit(f"{path.name} no longer has a single TestCase: review SPLIT")
    return [[f"{case[0]}.{name}" for name in tests[index::count]] for index in range(count)]


def commands(filters: list[str]) -> list[tuple[str, list[str], Path]]:
    areas = {item for item in filters if item in {"api", "web"}} or {"api", "web"}
    names = [item for item in filters if item not in {"api", "web"}]
    found: list[tuple[str, list[str], Path]] = []
    if "api" in areas:
        for path in sorted((ROOT / "scripts").glob("test_*.py")):
            split = parts(path)
            for index, arguments in enumerate(split, 1):
                label = path.name if len(split) == 1 else f"{path.name} {index}/{len(split)}"
                found.append((label, [sys.executable, str(path), *arguments], ROOT))
    if "web" in areas:
        for path in sorted((WEB / "scripts").glob("test-*.mjs")):
            if path.name not in NEEDS_SERVER:
                found.append((path.name, ["node", str(path)], WEB))
    if names:
        found = [item for item in found if any(name in item[0] for name in names)]
    return sorted(found, key=lambda item: not item[0].startswith(SLOW))


def run(command: list[str], cwd: Path) -> tuple[int, str, float]:
    started = time.monotonic()
    environment = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
    try:
        done = subprocess.run(
            command, cwd=cwd, env=environment, timeout=TIMEOUT_SECONDS,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
        )
        code, output = done.returncode, done.stdout.decode("utf-8", "replace")
    except subprocess.TimeoutExpired as error:
        code, output = 124, (error.stdout or b"").decode("utf-8", "replace") + "\ntimed out"
    return code, output, time.monotonic() - started


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("filters", nargs="*", help="api, web, or part of a script's name")
    parser.add_argument("--jobs", type=int, default=max(2, min(4, os.cpu_count() or 2)))
    parser.add_argument("--shard", default="1/1", help="which part of the scripts to run, as in 1/2")
    options = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    part, _, of = options.shard.partition("/")
    if not (part.isdigit() and of.isdigit() and 1 <= int(part) <= int(of)):
        parser.error("--shard is a part and a total, as in 1/2")
    selected = commands(options.filters)[int(part) - 1 :: int(of)]
    if not selected:
        print("no test matches")
        return 2
    started = time.monotonic()
    failed: list[str] = []
    durations: list[tuple[float, str]] = []
    with ThreadPoolExecutor(options.jobs) as pool:
        waiting = {pool.submit(run, command, cwd): name for name, command, cwd in selected}
        for future in as_completed(waiting):
            name = waiting[future]
            code, output, seconds = future.result()
            durations.append((seconds, name))
            print(f"{'ok  ' if code == 0 else 'FAIL'} {name} ({seconds:.0f}s)", flush=True)
            if code != 0:
                failed.append(name)
                # The end of the output is where the assertion is.
                print("\n".join(f"    {line}" for line in output.strip().splitlines()[-40:]), flush=True)
    slowest = ", ".join(f"{name} {seconds:.0f}s" for seconds, name in sorted(durations, reverse=True)[:5])
    print(f"\n{len(selected) - len(failed)} passed, {len(failed)} failed in {time.monotonic() - started:.0f}s")
    print(f"slowest: {slowest}")
    if failed:
        print("failed: " + ", ".join(sorted(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
