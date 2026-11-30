"""Where Winds Meet build optimizer (being migrated into the wwm_planner package).

Implements the skill's "full verification": for each profile, in priority order, finds the
combination of 8 inventory pieces (with each piece's possible retunes) that leaves the fewest
changes against its guide.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from itertools import product

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from wwm_planner.domain import (ARMOR_SLOTS, CAPPED, GODSTATS, GUIDE_KEYS, KNOWN_LINES,  # noqa: F401
                                ORIGIN_ONLY, PATH_MAX, PATH_MIN, WEAPON_SLOTS, DataError,
                                NoSolution, Piece, Profile, Variant, changes, count_key, diff,
                                lines_of)

# --- Libraries ----------------------------------------------------------------------------

_BELL = ["Power", "Momentum", "Max Phys", "Max Bellstrike", "Crit", "Affinity"]


def library_options(library: str, slot: str) -> list[str]:
    """What a library can roll on a piece in that slot."""
    if library == "Bellstrike":
        return list(_BELL)
    if library not in ("Silkbind", "Bamboocut", "Stonesplit"):
        raise ValueError(f"Unknown library: {library}")
    path_max = "Max Formless" if slot in WEAPON_SLOTS else f"Max {library}"
    return ["Power", "Agility", "Min Phys", "Max Phys", path_max, "Crit"]


LIBRARIES = ["Bellstrike", "Silkbind", "Bamboocut", "Stonesplit"]


@dataclass
class ProfileResult:
    profile: str
    current_changes: int
    best_changes: int
    selection: list[Variant]
    missing: dict[str, int]
    extra: dict[str, int]
    changes_if_godstat_dropped: int | None = None
    swaps: list[tuple[str, str]] = field(default_factory=list)  # (unequip, equip)

    @property
    def retunes(self) -> list[Variant]:
        return [v for v in self.selection if v.is_retune]


# --- Validation ---------------------------------------------------------------------------

def validate(pieces: dict[str, Piece], profiles: list[Profile]) -> None:
    if not profiles:
        raise DataError("There are no profiles")
    for p in profiles:
        bad = set(p.guide) - GUIDE_KEYS
        if bad:
            raise DataError(f"The guide for {p.name} has unknown rows: {sorted(bad)}")
        total = sum(p.guide.values())
        if total != 40:
            raise DataError(f"The guide for {p.name} adds up to {total} lines (must be 40)")
        if any(v < 0 for v in p.guide.values()):
            raise DataError(f"The guide for {p.name} has negative values")
        missing = [x for x in p.equipped if x not in pieces]
        if missing:
            raise DataError(f"{p.name} has equipped pieces that are not in the inventory: {missing}")
        slots = [pieces[x].slot for x in p.equipped]
        if len(slots) != 8 or len(set(slots)) != 8:
            raise DataError(f"{p.name} has {len(slots)} equipped pieces in {len(set(slots))} slots "
                            f"(must be 8 pieces, one per slot)")
        if len([s for s in slots if s in WEAPON_SLOTS]) != 2:
            raise DataError(f"{p.name} must have exactly 2 weapons equipped")
    for pc in pieces.values():
        bad = [l for l in pc.lines if l not in KNOWN_LINES]
        if bad:
            raise DataError(f"{pc.name}: unknown line {bad} (typo?)")


# --- Piece rules --------------------------------------------------------------------------

def piece_limits_ok(lines, slot) -> bool:
    mx, pw = lines.count("Max Phys"), lines.count("Power")
    if slot in ("Helm", "Chest") and (mx > 1 or pw > 1):
        return False
    if mx > 2 or mx + pw > 3:
        return False
    rest = list(lines[1:])
    if len(set(rest)) != 4:                 # only line 1 may repeat
        return False
    # "Two path Max or two path Min" limits what a retune can ROLL (see retune_outcomes):
    # some origin pieces already have two, like Greaves E.
    return True


def retune_outcomes(piece: Piece, line: int) -> dict[str, tuple[str, ...]]:
    """What retuning that line can roll, with the libraries that roll it."""
    if piece.relayed:
        return {}
    if line == 1:
        return {}
    if piece.retuned_line is not None and line != piece.retuned_line:
        return {}
    i = line - 1
    current = piece.lines[i]
    others = [l for j, l in enumerate(piece.lines) if j >= 1 and j != i]
    out: dict[str, list[str]] = {}
    for lib in LIBRARIES:
        for x in library_options(lib, piece.slot):
            if x == current or x in piece.excluded_outcomes or x in others:
                continue
            if x in PATH_MAX and any(o in PATH_MAX for o in others):
                continue
            if x in PATH_MIN and any(o in PATH_MIN for o in others):
                continue
            new = list(piece.lines)
            new[i] = x
            if not piece_limits_ok(new, piece.slot):
                continue
            out.setdefault(x, []).append(lib)
    return {k: tuple(v) for k, v in out.items()}


def library_odds(piece: Piece, line: int, wanted) -> list[tuple[str, int, int]]:
    """For each library that can roll something in `wanted`: (library, hits, options).

    The options are what that library can roll on that line; the best library has the most
    hits per option. Sorted best first."""
    wanted = set([wanted] if isinstance(wanted, str) else wanted)
    per_lib: dict[str, list[str]] = {}
    for x, libs in retune_outcomes(piece, line).items():
        for lib in libs:
            per_lib.setdefault(lib, []).append(x)
    out = [(lib, len(wanted & set(opts)), len(opts)) for lib, opts in per_lib.items()
           if wanted & set(opts)]
    return sorted(out, key=lambda t: (-t[1] / t[2], LIBRARIES.index(t[0])))


def variants(piece: Piece) -> list[Variant]:
    res = [Variant(piece.name, tuple(piece.lines))]
    if piece.relayed:
        return res
    lines = [piece.retuned_line] if piece.retuned_line is not None else [2, 3, 4, 5]
    for ln in lines:
        for x, libs in retune_outcomes(piece, ln).items():
            new = list(piece.lines)
            old = new[ln - 1]
            new[ln - 1] = x
            res.append(Variant(piece.name, tuple(new), ln, old, x, libs,
                               confirm_in_preview=not piece.retune_history_known))
    return res


# --- Optimization -------------------------------------------------------------------------

def _profile_slots(profile, pieces):
    return [pieces[x].slot for x in profile.equipped]


def harms_others(v: Variant, pieces: dict[str, Piece], others: list[Profile]) -> bool:
    """Does this retune make worse any other profile that uses the piece today?"""
    for q in others:
        if v.piece_name in q.equipped:
            before = lines_of(q.equipped, pieces)
            after = lines_of([x if x != v.piece_name else v for x in q.equipped], pieces)
            if changes(after, q.guide) > changes(before, q.guide):
                return True
    return False


def solve_profile(profile: Profile, pieces: dict[str, Piece], locked: dict[str, Variant],
                  others: list[Profile] = (), strict: bool = True,
                  allow_retunes: bool = True) -> list[Variant]:
    """Best selection of 8 pieces for one profile.

    locked: pieces fixed by a higher-priority profile (only used as they ended up).
    others: the other profiles; a retune that makes one of them worse costs more in the
            tie-break (with the same change count, another option is chosen).
    strict: True = losing a godstat the guide asks for is not allowed.
    """
    slots = _profile_slots(profile, pieces)
    guide = profile.guide
    items: list[Variant] = []
    for name, pc in pieces.items():
        if pc.slot not in slots:
            continue
        if name in locked:
            items.append(locked[name])
        elif allow_retunes and not profile.on_hold:
            items += variants(pc)
        else:
            items.append(Variant(name, tuple(pc.lines)))
    for s in slots:
        if not any(pieces[v.piece_name].slot == s for v in items):
            raise NoSolution(f"{profile.name}: there is no {s} piece in the inventory")

    keys = sorted(set(guide) | {count_key(l) for v in items for l in v.lines})
    n, m = len(items), len(keys)
    N = n + 2 * m                       # pieces | extra lines | missing lines
    c = np.zeros(N)
    for i, v in enumerate(items):
        cost = 0
        if v.is_retune and v.piece_name not in locked:
            cost += 10 + (20 if harms_others(v, pieces, others) else 0)
        if v.piece_name not in profile.equipped:
            cost += 1
        c[i] = cost
    c[n + m:] = 1000                    # each missing line is one change
    A, lo, hi = [], [], []

    def row():
        return np.zeros(N)

    for s in slots:                     # one piece per slot
        r = row(); r[[i for i, v in enumerate(items) if pieces[v.piece_name].slot == s]] = 1
        A.append(r); lo.append(1); hi.append(1)
    for name in {v.piece_name for v in items}:  # one variant per piece
        r = row(); r[[i for i, v in enumerate(items) if v.piece_name == name]] = 1
        A.append(r); lo.append(0); hi.append(1)
    for j, k in enumerate(keys):        # count against the guide
        r = row()
        for i, v in enumerate(items):
            r[i] = sum(1 for l in v.lines if count_key(l) == k)
        r[n + j] = -1; r[n + m + j] = 1
        A.append(r); lo.append(guide.get(k, 0)); hi.append(guide.get(k, 0))
    ub = np.ones(N); ub[n:] = 40
    for j, k in enumerate(keys):
        if k in CAPPED or (strict and k in GODSTATS and guide.get(k, 0) > 0):
            ub[n + m + j] = 0           # cannot be missing
    res = milp(c, constraints=LinearConstraint(np.array(A), lo, hi),
               integrality=np.r_[np.ones(n), np.zeros(2 * m)], bounds=Bounds(np.zeros(N), ub))
    if res.status != 0:
        raise NoSolution(f"{profile.name}: no combination meets Crit, Precision"
                         + (" and the godstats" if strict else ""))
    sel = [items[i] for i in range(n) if res.x[i] > 0.5]
    order = {s: k for k, s in enumerate(slots)}
    return sorted(sel, key=lambda v: order[pieces[v.piece_name].slot])


def verify(pieces: dict[str, Piece], profiles: list[Profile]) -> list[ProfileResult]:
    """Full verification in priority order (the order of the list)."""
    validate(pieces, profiles)
    locked: dict[str, Variant] = {}
    results = []
    for p in profiles:
        others = [q for q in profiles if q is not p]
        sel = solve_profile(p, pieces, locked, others)
        lines = lines_of(sel, pieces)
        d = diff(lines, p.guide)
        cur_lines = lines_of(p.equipped, pieces)
        best = changes(lines, p.guide)
        alt = None
        try:
            rel = solve_profile(p, pieces, locked, others, strict=False)
            ch = changes(lines_of(rel, pieces), p.guide)
            if ch < best:
                alt = ch
        except NoSolution:
            pass
        swaps = []
        for v in sel:
            if v.piece_name not in p.equipped:
                out = [x for x in p.equipped if pieces[x].slot == pieces[v.piece_name].slot]
                swaps.append((out[0], v.piece_name))
        results.append(ProfileResult(
            profile=p.name, current_changes=changes(cur_lines, p.guide), best_changes=best,
            selection=sel, missing={k: -v for k, v in d.items() if v < 0},
            extra={k: v for k, v in d.items() if v > 0}, changes_if_godstat_dropped=alt,
            swaps=swaps))
        for v in sel:
            locked.setdefault(v.piece_name, v)
    return results


def brute_force(profile: Profile, pieces: dict[str, Piece], strict: bool = True,
                allow_retunes: bool = False) -> int:
    """Fewest changes by trying every combination (small inventories only)."""
    slots = _profile_slots(profile, pieces)
    options = []
    for s in slots:
        opts = []
        for pc in pieces.values():
            if pc.slot == s:
                opts += variants(pc) if allow_retunes else [Variant(pc.name, tuple(pc.lines))]
        options.append(opts)
    best = None
    for combo in product(*options):
        lines = [l for v in combo for l in v.lines]
        d = diff(lines, profile.guide)
        if any(d.get(k, 0) < 0 for k in CAPPED):
            continue
        if strict and any(d.get(k, 0) < 0 for k in GODSTATS if profile.guide.get(k, 0) > 0):
            continue
        ch = changes(lines, profile.guide)
        best = ch if best is None else min(best, ch)
    if best is None:
        raise NoSolution(profile.name)
    return best


def report(results: list[ProfileResult], pieces: dict[str, Piece] | None = None) -> str:
    out = []
    for r in results:
        out.append(f"## {r.profile}: today {r.current_changes} → best possible {r.best_changes}")
        if r.missing or r.extra:
            out.append(f"   missing {r.missing} · extra {r.extra}")
        for unequip, equip in r.swaps:
            out.append(f"   equip {equip} instead of {unequip}")
        for v in r.retunes:
            note = " (confirm in the in-game preview)" if v.confirm_in_preview else ""
            libs = ", ".join(v.libraries)
            if pieces is not None:
                odds = library_odds(pieces[v.piece_name], v.line_number, v.new_line)
                libs = " · ".join(f"{lib} 1 in {n}" for lib, _, n in odds)
            out.append(f"   retune {v.piece_name}: line {v.line_number} {v.old_line} → "
                       f"{v.new_line} [{libs}]{note}")
        if r.changes_if_godstat_dropped is not None:
            out.append(f"   dropping a godstat would lower it to {r.changes_if_godstat_dropped}")
    return "\n".join(out)
