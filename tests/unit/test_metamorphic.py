"""Metamorphic tests for the retune rules: how the offered outcomes change when the input does.

Soft rules may only add flags; they never take an outcome away (docs/test-plan.md, section 5).
"""
import random
from dataclasses import replace

import pytest

from wwm_planner.domain import Piece
from wwm_planner.domain.lines import RETUNABLE_LINE_NUMBERS
from wwm_planner.retuning import outcomes as outcomes_module
from wwm_planner.retuning import retune_outcomes

POOL = ["Max Phys", "Power", "Crit", "Agility", "Min Phys", "Momentum", "Affinity", "Precision",
        "Max Silkbind", "Max Bellstrike", "Vs. Player", "DMG vs Boss"]
SLOTS = ["Fan", "Spear", "Disc", "Pendant", "Helm", "Chest", "Greaves", "Bracer"]
# Enough random pieces for every line, slot and history to come up; test_retune_rules.py checks each
# rule on its own.
CASES = 15


def random_piece(seed):
    rng = random.Random(seed)
    retuned_line = rng.choice([None, *RETUNABLE_LINE_NUMBERS])
    return Piece("X", rng.choice(SLOTS), tuple(rng.choice(POOL) for _ in range(5)),
                 retuned_line=retuned_line,
                 excluded_outcomes=frozenset(rng.sample(POOL, rng.randint(0, 2))),
                 retune_history_known=rng.random() < 0.5)


def offered_per_line(piece):
    return {number: retune_outcomes(piece, number) for number in RETUNABLE_LINE_NUMBERS}


def flags_per_outcome(offered):
    return {(number, line): set(outcome.flags)
            for number, outcomes in offered.items() for line, outcome in outcomes.items()}


@pytest.mark.parametrize("seed", range(CASES))
def test_adding_an_exclusion_never_adds_outcomes_and_only_adds_flags(seed):
    piece = random_piece(seed)
    more = replace(piece, excluded_outcomes=piece.excluded_outcomes | {random.Random(seed).choice(POOL)})
    before, after = offered_per_line(piece), offered_per_line(more)
    assert any(before.values())
    assert all(set(after[n]) <= set(before[n]) for n in RETUNABLE_LINE_NUMBERS)
    flags_before = flags_per_outcome(before)
    assert all(flags >= flags_before[key] for key, flags in flags_per_outcome(after).items())


@pytest.mark.parametrize("seed", range(CASES))
def test_marking_the_history_unknown_never_removes_outcomes(seed):
    piece = replace(random_piece(seed), retune_history_known=True)
    unknown = replace(piece, retune_history_known=False)
    before, after = offered_per_line(piece), offered_per_line(unknown)
    assert any(before.values())
    assert all(set(after[n]) >= set(before[n]) for n in RETUNABLE_LINE_NUMBERS)


@pytest.mark.parametrize("dropped", range(len(outcomes_module.SOFT_RETUNE_RULES)))
@pytest.mark.parametrize("seed", range(0, CASES, 5))
def test_dropping_a_soft_rule_only_adds_outcomes(seed, dropped, monkeypatch):
    piece = random_piece(seed)
    before = offered_per_line(piece)
    assert any(before.values())
    rules = outcomes_module.SOFT_RETUNE_RULES
    monkeypatch.setattr(outcomes_module, "SOFT_RETUNE_RULES", rules[:dropped] + rules[dropped + 1:])
    after = offered_per_line(piece)
    assert all(set(after[n]) >= set(before[n]) for n in RETUNABLE_LINE_NUMBERS)
