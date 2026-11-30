"""El solver tiene que encontrar el mismo mínimo que probar todas las combinaciones."""
import random

import pytest

from optimizer import (ARMOR_SLOTS, NoSolution, Piece, Profile, brute_force, changes,
                       solve_profile)

POOL = ["Max Phys", "Power", "Crit", "Agility", "Min Phys", "Momentum", "Affinity", "Precision",
        "All Martial", "DMG vs Boss", "Max Silkbind"]
SLOTS = ["Fan", "Umbrella", *ARMOR_SLOTS]


def random_piece(rng, name, slot, retunable):
    while True:
        first = rng.choice(POOL)
        rest = rng.sample([x for x in POOL], 4)
        lines = (first, *rest)
        mx, pw = lines.count("Max Phys"), lines.count("Power")
        if mx <= 2 and mx + pw <= 3 and not (slot in ("Helm", "Chest") and (mx > 1 or pw > 1)):
            r = rng.choice([None, 2, 3, 4, 5]) if retunable else None
            return Piece(name, slot, lines, relayed=not retunable, retuned_line=r)


def random_case(seed, retunable_slots=()):
    rng = random.Random(seed)
    pieces = {}
    for s in SLOTS:
        n_opts = rng.choice([2, 3]) if not retunable_slots or s in retunable_slots else rng.choice([1, 2])
        for k in range(n_opts):
            n = f"{s} {k}"
            pieces[n] = random_piece(rng, n, s, s in retunable_slots)
    current = [f"{s} 0" for s in SLOTS]
    # Guía alcanzable: los conteos de una combinación al azar, con algunas líneas movidas.
    combo = [rng.choice([n for n in pieces if pieces[n].slot == s]) for s in SLOTS]
    guide = {}
    for n in combo:
        for l in pieces[n].lines:
            guide[l] = guide.get(l, 0) + 1
    for _ in range(rng.randint(0, 4)):
        a = rng.choice([k for k, v in guide.items() if v > 0 and k not in ("Crit", "Precision")])
        b = rng.choice(["Max Phys", "Power", "Momentum", "Agility"])
        guide[a] -= 1
        guide[b] = guide.get(b, 0) + 1
    guide = {k: v for k, v in guide.items() if v}
    return pieces, Profile("P", guide, current)


@pytest.mark.parametrize("seed", range(40))
def test_sin_retuneos(seed):
    pieces, prof = random_case(seed)
    _compare(pieces, prof, allow_retunes=False)


@pytest.mark.parametrize("seed", range(40, 60))
def test_con_retuneos_en_dos_slots(seed):
    pieces, prof = random_case(seed, retunable_slots=("Disc", "Bracer"))
    _compare(pieces, prof, allow_retunes=True)


def _compare(pieces, prof, allow_retunes):
    for strict in (True, False):
        try:
            esperado = brute_force(prof, pieces, strict=strict, allow_retunes=allow_retunes)
        except NoSolution:
            with pytest.raises(NoSolution):
                solve_profile(prof, pieces, {}, [], strict=strict, allow_retunes=allow_retunes)
            continue
        sel = solve_profile(prof, pieces, {}, [], strict=strict, allow_retunes=allow_retunes)
        assert changes([l for v in sel for l in v.lines], prof.guide) == esperado
