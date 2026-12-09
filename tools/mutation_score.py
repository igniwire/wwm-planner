"""Print the mutation score from mutmut's CI stats as Markdown (for the GitHub job summary).

Usage: python tools/mutation_score.py <mutmut-cicd-stats.json>...
One file per group of the CI run; their counts are added.

Score = detected / (detected + undetected), where detected = killed + timeout + segfault and
undetected = survived + no_tests + suspicious. A mutant no test reaches counts as undetected.
Skipped mutants are left out. The target is in docs/test-plan.md, section 1.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from collections.abc import Iterable
from pathlib import Path

DETECTED = ("killed", "timeout", "segfault")
UNDETECTED = ("survived", "no_tests", "suspicious")
# docs/test-plan.md, section 1: mutation score target.
TARGET_SCORE = 0.80


def mutation_score(stats: dict[str, int]) -> float | None:
    """Fraction of evaluated mutants that a test detected; None when none was evaluated."""
    detected = sum(stats.get(key, 0) for key in DETECTED)
    evaluated = detected + sum(stats.get(key, 0) for key in UNDETECTED)
    return detected / evaluated if evaluated else None


def added_stats(groups: Iterable[dict[str, int]]) -> dict[str, int]:
    """The counts of several groups' stats, added key by key."""
    total: Counter[str] = Counter()
    for stats in groups:
        total.update(stats)
    return dict(total)


def summary(stats: dict[str, int]) -> str:
    score = mutation_score(stats)
    if score is None:
        return "## Mutation score\n\nNo mutant was evaluated."
    verdict = "meets" if score >= TARGET_SCORE else "below"
    rows = "\n".join(f"| {key} | {stats.get(key, 0)} |" for key in DETECTED + UNDETECTED + ("skipped",))
    return (f"## Mutation score: {score:.0%} ({verdict} the {TARGET_SCORE:.0%} target)\n\n"
            f"| Mutants | Count |\n|---|---|\n{rows}")


def main(arguments: list[str]) -> int:
    if not arguments:
        print(__doc__.splitlines()[2], file=sys.stderr)
        return 2
    files = [Path(argument) for argument in arguments]
    missing = [str(path) for path in files if not path.is_file()]
    if missing:
        print(f"No stats file: {', '.join(missing)} (mutmut did not finish).\n")
    found = [path for path in files if path.is_file()]
    if found:
        print(summary(added_stats(json.loads(path.read_text(encoding="utf-8")) for path in found)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
