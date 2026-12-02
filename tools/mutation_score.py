"""Print the mutation score from mutmut's CI stats as Markdown (for the GitHub job summary).

Usage: python tools/mutation_score.py mutants/mutmut-cicd-stats.json

Score = detected / (detected + undetected), where detected = killed + timeout + segfault and
undetected = survived + no_tests + suspicious. A mutant no test reaches counts as undetected.
Skipped mutants are left out. The target is in docs/test-plan.md, section 1.
"""
from __future__ import annotations

import json
import sys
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


def summary(stats: dict[str, int]) -> str:
    score = mutation_score(stats)
    if score is None:
        return "## Mutation score\n\nNo mutant was evaluated."
    verdict = "meets" if score >= TARGET_SCORE else "below"
    rows = "\n".join(f"| {key} | {stats.get(key, 0)} |" for key in DETECTED + UNDETECTED + ("skipped",))
    return (f"## Mutation score: {score:.0%} ({verdict} the {TARGET_SCORE:.0%} target)\n\n"
            f"| Mutants | Count |\n|---|---|\n{rows}")


def main(arguments: list[str]) -> int:
    if len(arguments) != 1:
        print(__doc__.splitlines()[2], file=sys.stderr)
        return 2
    stats_file = Path(arguments[0])
    if not stats_file.is_file():
        print(f"## Mutation score\n\nNo stats file: {stats_file} (mutmut did not finish).")
        return 0
    print(summary(json.loads(stats_file.read_text(encoding="utf-8"))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
