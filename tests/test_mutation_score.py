"""tools/mutation_score.py turns mutmut's CI stats into the score shown in the CI summary."""
import importlib.util
import json
from pathlib import Path

import pytest
from fixture_paths import HERE

SCORE_SCRIPT = Path(HERE).parent / "tools" / "mutation_score.py"


def load_score_script():
    spec = importlib.util.spec_from_file_location("mutation_score", SCORE_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("stats, expected", [
    ({"killed": 8, "survived": 2}, 0.8),
    ({"killed": 6, "timeout": 1, "segfault": 1, "survived": 1, "no_tests": 1}, 0.8),
    ({"killed": 3, "suspicious": 1, "skipped": 50}, 0.75),
    ({"skipped": 4}, None),
])
def test_score_counts_detected_over_evaluated_mutants(stats, expected):
    assert load_score_script().mutation_score(stats) == expected


@pytest.mark.parametrize("stats, verdict", [
    ({"killed": 8, "survived": 2}, "Mutation score: 80% (meets the 80% target)"),
    ({"killed": 7, "survived": 3}, "Mutation score: 70% (below the 80% target)"),
])
def test_summary_compares_the_score_with_the_target(stats, verdict):
    assert verdict in load_score_script().summary(stats)


def test_main_prints_the_summary_from_the_stats_file(tmp_path, capsys):
    stats_file = tmp_path / "mutmut-cicd-stats.json"
    stats_file.write_text(json.dumps({"killed": 9, "survived": 1}), encoding="utf-8")
    assert load_score_script().main([str(stats_file)]) == 0
    output = capsys.readouterr().out
    assert "Mutation score: 90%" in output
    assert "| survived | 1 |" in output


def test_a_missing_stats_file_is_reported_without_failing(tmp_path, capsys):
    assert load_score_script().main([str(tmp_path / "missing.json")]) == 0
    assert "mutmut did not finish" in capsys.readouterr().out
