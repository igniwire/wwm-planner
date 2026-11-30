"""Optimizador de builds de Where Winds Meet.

Implementa la «Verificación completa» de la skill wwm-planner: para cada perfil, en orden
de prioridad, busca la combinación de 8 piezas del inventario (material incluido, con los
retuneos posibles de cada pieza) que deja menos cambios contra su guía.

Uso típico:
    from optimizer import Piece, Profile, verify
    resultados = verify(piezas, perfiles)

Los datos se cargan con load_xlsx.py (desde la hoja exportada) o se arman a mano.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from itertools import product

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

# --- Reglas del juego -------------------------------------------------------------------

WEAPON_SLOTS = {"Abanico", "Paraguas", "Tambor", "Lanza", "Mo Blade"}
ARMOR_SLOTS = ["Disco", "Colgante", "Casco", "Pechera", "Greaves", "Bracer"]
ALL_SLOTS = WEAPON_SLOTS | set(ARMOR_SLOTS)

PATH_MAX = {"Max Formless", "Max Stonesplit", "Max Silkbind", "Max Bellstrike", "Max Bamboocut"}
PATH_MIN = {"Min Formless", "Min Stonesplit", "Min Silkbind", "Min Bellstrike", "Min Bamboocut"}

# Líneas que el retuneo nunca da (solo de origen).
ORIGIN_ONLY = {"Precision", "All Martial", "All Mystic", "Single-Target Mystic", "Area Mystic",
               "DMG vs Boss", "Vs. Player", "Fan %", "Umbrella %", "Mo Blade %", "Art of Drum"}
GODSTATS = {"All Martial", "All Mystic", "Single-Target Mystic", "Area Mystic", "DMG vs Boss",
            "Vs. Player", "Fan %", "Umbrella %", "Mo Blade %", "Art of Drum"}
CAPPED = {"Crit", "Precision"}  # su total tiene que llegar a la guía

_BELL = ["Power", "Momentum", "Max Phys", "Max Bellstrike", "Crit", "Affinity"]


def library_options(library: str, slot: str) -> list[str]:
    """Lo que puede dar una biblioteca en una pieza de ese slot."""
    if library == "Bellstrike":
        return list(_BELL)
    if library not in ("Silkbind", "Bamboocut", "Stonesplit"):
        raise ValueError(f"Biblioteca desconocida: {library}")
    path_max = "Max Formless" if slot in WEAPON_SLOTS else f"Max {library}"
    return ["Power", "Agility", "Min Phys", "Max Phys", path_max, "Crit"]


LIBRARIES = ["Bellstrike", "Silkbind", "Bamboocut", "Stonesplit"]

# Fila de la guía en la que cuenta cada línea (igual que la hoja).
COUNT_AS = {"Max Formless": "Max Formless / Max Stonesplit",
            "Max Stonesplit": "Max Formless / Max Stonesplit"}


def count_key(line: str) -> str:
    return COUNT_AS.get(line, line)


class DataError(ValueError):
    """Datos de entrada inválidos (pieza, guía o perfil mal cargados)."""


class NoSolution(RuntimeError):
    """No hay ninguna combinación que cumpla las restricciones."""


# --- Datos ---------------------------------------------------------------------------------

@dataclass(frozen=True)
class Piece:
    name: str
    slot: str
    lines: tuple[str, ...]
    frozen: bool = False                     # relayeada (congelada): no se retunea
    r: int | None = None                     # línea R (1 a 5) o None si nunca se retuneó
    excluded: frozenset[str] = frozenset()   # lo que ya salió en la R (no puede volver a salir)
    r_history_known: bool = True             # False: el historial de la R es incompleto

    def __post_init__(self):
        if self.slot not in ALL_SLOTS:
            raise DataError(f"{self.name}: slot desconocido «{self.slot}»")
        if len(self.lines) != 5:
            raise DataError(f"{self.name}: tiene {len(self.lines)} líneas (tienen que ser 5)")
        if self.r is not None and not 2 <= self.r <= 5:
            raise DataError(f"{self.name}: línea R {self.r} inválida (la línea 1 nunca se retunea)")


@dataclass
class Profile:
    name: str
    guide: dict[str, int]
    current: list[str]                       # piezas marcadas hoy
    no_spend: bool = False                   # build en espera: no se le proponen retuneos


@dataclass(frozen=True)
class Variant:
    piece: str
    lines: tuple[str, ...]
    line: int | None = None                  # línea retuneada (1 a 5) o None si queda igual
    old: str | None = None
    new: str | None = None
    libraries: tuple[str, ...] = ()
    confirm_preview: bool = False            # depende de un historial de R desconocido

    @property
    def is_retune(self) -> bool:
        return self.line is not None


@dataclass
class ProfileResult:
    profile: str
    current_changes: int
    best_changes: int
    selection: list[Variant]
    missing: dict[str, int]
    extra: dict[str, int]
    godstat_alternative: int | None = None   # cambios si se acepta perder una godstat
    swaps: list[tuple[str, str]] = field(default_factory=list)  # (sale, entra)

    @property
    def retunes(self) -> list[Variant]:
        return [v for v in self.selection if v.is_retune]


# --- Validaciones -------------------------------------------------------------------------

# Todas las líneas que puede tener una pieza (las filas de la pestaña Guías).
KNOWN_LINES = ({"Max Phys", "Power", "Crit", "Agility", "Precision", "Min Phys", "Momentum",
                "Affinity", "Body", "Physical Defense", "Max HP"}
               | PATH_MAX | PATH_MIN | ORIGIN_ONLY)
GUIDE_KEYS = (KNOWN_LINES - {"Max Formless", "Max Stonesplit"}) | {"Max Formless / Max Stonesplit"}


def validate(pieces: dict[str, Piece], profiles: list[Profile]) -> None:
    if not profiles:
        raise DataError("No hay perfiles")
    for p in profiles:
        bad = set(p.guide) - GUIDE_KEYS
        if bad:
            raise DataError(f"La guía de {p.name} tiene filas desconocidas: {sorted(bad)}")
        total = sum(p.guide.values())
        if total != 40:
            raise DataError(f"La guía de {p.name} suma {total} líneas (tiene que sumar 40)")
        if any(v < 0 for v in p.guide.values()):
            raise DataError(f"La guía de {p.name} tiene valores negativos")
        missing = [x for x in p.current if x not in pieces]
        if missing:
            raise DataError(f"{p.name} tiene marcadas piezas que no están en el inventario: {missing}")
        slots = [pieces[x].slot for x in p.current]
        if len(slots) != 8 or len(set(slots)) != 8:
            raise DataError(f"{p.name} tiene {len(slots)} piezas marcadas en {len(set(slots))} slots "
                            f"(tienen que ser 8 piezas, una por slot)")
        if len([s for s in slots if s in WEAPON_SLOTS]) != 2:
            raise DataError(f"{p.name} tiene que tener exactamente 2 armas marcadas")
    for pc in pieces.values():
        bad = [l for l in pc.lines if l not in KNOWN_LINES]
        if bad:
            raise DataError(f"{pc.name}: línea desconocida {bad} (¿mal escrita?)")


# --- Reglas de pieza ----------------------------------------------------------------------

def piece_limits_ok(lines, slot) -> bool:
    mx, pw = lines.count("Max Phys"), lines.count("Power")
    if slot in ("Casco", "Pechera") and (mx > 1 or pw > 1):
        return False
    if mx > 2 or mx + pw > 3:
        return False
    rest = list(lines[1:])
    if len(set(rest)) != 4:                 # solo la línea 1 puede repetirse
        return False
    # «Dos Max o dos Min de camino» limita lo que puede SALIR en un retuneo (ver
    # retune_outcomes): hay piezas de origen que ya traen dos, como la Greaves E.
    return True


def retune_outcomes(piece: Piece, line: int) -> dict[str, tuple[str, ...]]:
    """Lo que puede salir retuneando esa línea, con las bibliotecas que lo dan."""
    if piece.frozen:
        return {}
    if line == 1:
        return {}
    if piece.r is not None and line != piece.r:
        return {}
    i = line - 1
    current = piece.lines[i]
    others = [l for j, l in enumerate(piece.lines) if j >= 1 and j != i]
    out: dict[str, list[str]] = {}
    for lib in LIBRARIES:
        for x in library_options(lib, piece.slot):
            if x == current or x in piece.excluded or x in others:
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
    """Para cada biblioteca que puede dar algo de «wanted»: (biblioteca, aciertos, opciones).

    Las opciones son lo que puede salir en esa línea con esa biblioteca; la mejor es la de más
    aciertos sobre opciones. Ordenado de mejor a peor."""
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
    if piece.frozen:
        return res
    lines = [piece.r] if piece.r is not None else [2, 3, 4, 5]
    for ln in lines:
        for x, libs in retune_outcomes(piece, ln).items():
            new = list(piece.lines)
            old = new[ln - 1]
            new[ln - 1] = x
            res.append(Variant(piece.name, tuple(new), ln, old, x, libs,
                               confirm_preview=not piece.r_history_known))
    return res


# --- Conteo -----------------------------------------------------------------------------------

def diff(lines, guide: dict[str, int]) -> dict[str, int]:
    c = Counter(count_key(l) for l in lines)
    keys = set(c) | set(guide)
    return {k: c.get(k, 0) - guide.get(k, 0) for k in keys if c.get(k, 0) != guide.get(k, 0)}


def changes(lines, guide) -> int:
    d = diff(lines, guide)
    over = sum(v for v in d.values() if v > 0)
    under = -sum(v for v in d.values() if v < 0)
    return max(over, under)


def lines_of(selection, pieces) -> list[str]:
    out = []
    for x in selection:
        out += list(x.lines) if isinstance(x, Variant) else list(pieces[x].lines)
    return out


# --- Optimización -------------------------------------------------------------------------

def _profile_slots(profile, pieces):
    return [pieces[x].slot for x in profile.current]


def harms_others(v: Variant, pieces: dict[str, Piece], others: list[Profile]) -> bool:
    """¿Este retuneo empeora a algún otro perfil que hoy usa la pieza?"""
    for q in others:
        if v.piece in q.current:
            before = lines_of(q.current, pieces)
            after = lines_of([x if x != v.piece else v for x in q.current], pieces)
            if changes(after, q.guide) > changes(before, q.guide):
                return True
    return False


def solve_profile(profile: Profile, pieces: dict[str, Piece], locked: dict[str, Variant],
                  others: list[Profile] = (), strict: bool = True,
                  allow_retunes: bool = True) -> list[Variant]:
    """Mejor selección de 8 piezas para un perfil.

    locked: piezas que fijó un perfil de mayor prioridad (solo se usan como quedaron).
    others: los demás perfiles; un retuneo que empeora a alguno que usa la pieza cuesta más
            en el desempate (a igual cantidad de cambios, se elige otra opción).
    strict: True = no se acepta perder una godstat que pida la guía.
    """
    slots = _profile_slots(profile, pieces)
    guide = profile.guide
    items: list[Variant] = []
    for name, pc in pieces.items():
        if pc.slot not in slots:
            continue
        if name in locked:
            items.append(locked[name])
        elif allow_retunes and not profile.no_spend:
            items += variants(pc)
        else:
            items.append(Variant(name, tuple(pc.lines)))
    for s in slots:
        if not any(pieces[v.piece].slot == s for v in items):
            raise NoSolution(f"{profile.name}: no hay ninguna pieza de {s} en el inventario")

    keys = sorted(set(guide) | {count_key(l) for v in items for l in v.lines})
    n, m = len(items), len(keys)
    N = n + 2 * m                       # piezas | líneas de más | líneas de menos
    c = np.zeros(N)
    for i, v in enumerate(items):
        cost = 0
        if v.is_retune and v.piece not in locked:
            cost += 10 + (20 if harms_others(v, pieces, others) else 0)
        if v.piece not in profile.current:
            cost += 1
        c[i] = cost
    c[n + m:] = 1000                    # cada línea que falta es un cambio
    A, lo, hi = [], [], []

    def row():
        return np.zeros(N)

    for s in slots:                     # una pieza por slot
        r = row(); r[[i for i, v in enumerate(items) if pieces[v.piece].slot == s]] = 1
        A.append(r); lo.append(1); hi.append(1)
    for name in {v.piece for v in items}:  # una variante por pieza
        r = row(); r[[i for i, v in enumerate(items) if v.piece == name]] = 1
        A.append(r); lo.append(0); hi.append(1)
    for j, k in enumerate(keys):        # conteo contra la guía
        r = row()
        for i, v in enumerate(items):
            r[i] = sum(1 for l in v.lines if count_key(l) == k)
        r[n + j] = -1; r[n + m + j] = 1
        A.append(r); lo.append(guide.get(k, 0)); hi.append(guide.get(k, 0))
    ub = np.ones(N); ub[n:] = 40
    for j, k in enumerate(keys):
        if k in CAPPED or (strict and k in GODSTATS and guide.get(k, 0) > 0):
            ub[n + m + j] = 0           # no puede faltar
    res = milp(c, constraints=LinearConstraint(np.array(A), lo, hi),
               integrality=np.r_[np.ones(n), np.zeros(2 * m)], bounds=Bounds(np.zeros(N), ub))
    if res.status != 0:
        raise NoSolution(f"{profile.name}: ninguna combinación cumple Crit, Precision"
                         + (" y las godstats" if strict else ""))
    sel = [items[i] for i in range(n) if res.x[i] > 0.5]
    order = {s: k for k, s in enumerate(slots)}
    return sorted(sel, key=lambda v: order[pieces[v.piece].slot])


def verify(pieces: dict[str, Piece], profiles: list[Profile]) -> list[ProfileResult]:
    """Verificación completa en orden de prioridad (el orden de la lista)."""
    validate(pieces, profiles)
    locked: dict[str, Variant] = {}
    results = []
    for p in profiles:
        others = [q for q in profiles if q is not p]
        sel = solve_profile(p, pieces, locked, others)
        lines = lines_of(sel, pieces)
        d = diff(lines, p.guide)
        cur_lines = lines_of(p.current, pieces)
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
            if v.piece not in p.current:
                out = [x for x in p.current if pieces[x].slot == pieces[v.piece].slot]
                swaps.append((out[0], v.piece))
        results.append(ProfileResult(
            profile=p.name, current_changes=changes(cur_lines, p.guide), best_changes=best,
            selection=sel, missing={k: -v for k, v in d.items() if v < 0},
            extra={k: v for k, v in d.items() if v > 0}, godstat_alternative=alt, swaps=swaps))
        for v in sel:
            locked.setdefault(v.piece, v)
    return results


def brute_force(profile: Profile, pieces: dict[str, Piece], strict: bool = True,
                allow_retunes: bool = False) -> int:
    """Mínimo de cambios probando todas las combinaciones (solo para inventarios chicos)."""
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
        out.append(f"## {r.profile}: hoy {r.current_changes} → mejor posible {r.best_changes}")
        if r.missing or r.extra:
            out.append(f"   falta {r.missing} · sobra {r.extra}")
        for a, b in r.swaps:
            out.append(f"   equipar {b} en lugar de {a}")
        for v in r.retunes:
            nota = " (confirmar en la vista previa)" if v.confirm_preview else ""
            libs = ", ".join(v.libraries)
            if pieces is not None:
                odds = library_odds(pieces[v.piece], v.line, v.new)
                libs = " · ".join(f"{lib} 1 en {n}" for lib, _, n in odds)
            out.append(f"   retunear {v.piece}: línea {v.line} {v.old} → {v.new} [{libs}]{nota}")
        if r.godstat_alternative is not None:
            out.append(f"   perdiendo una godstat bajaría a {r.godstat_alternative}")
    return "\n".join(out)
