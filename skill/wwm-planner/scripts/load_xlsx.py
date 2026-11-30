"""Lee la hoja de builds exportada como .xlsx y arma las piezas y los perfiles del optimizador.

Pestañas que usa:
- Resumen: el orden de prioridad de los perfiles (columna «Perfil») y, para el test de
  oráculo, los cambios, lo que sobra y lo que falta que calcula la hoja.
- Inventario: una fila por pieza. Columnas por nombre de encabezado: Pieza, Slot, Relay,
  Línea 1..5, Línea R, una columna por perfil (casilla) y, opcional, «Excluidas en R»
  (lo que ya salió en la R, separado por comas).
- Guías: una fila por tipo de línea y una columna por perfil, hasta la fila «Total».

Uso: python3 load_xlsx.py hoja.xlsx   → imprime la verificación completa.
"""
from __future__ import annotations

import re
import sys

import openpyxl

from wwm_planner.domain import DataError, Piece, Profile

TRUE = {True, "TRUE", "True", "true", "VERDADERO", 1, "1", "Sí", "x", "X"}

# Slot values in the Spanish sheet -> slot names in the domain. Values not listed (already
# English, or unknown) pass through unchanged; Piece rejects unknown ones.
SLOT_FROM_SHEET = {"Disco": "Disc", "Colgante": "Pendant", "Casco": "Helm", "Pechera": "Chest",
                   "Abanico": "Fan", "Paraguas": "Umbrella", "Tambor": "Drum", "Lanza": "Spear"}


def _headers(ws, row=1):
    out = {}
    for cell in ws[row]:
        if cell.value is not None:
            out[str(cell.value).strip()] = cell.column - 1
    return out


def _find_header_row(ws, first_value, max_rows=20):
    for r in range(1, max_rows + 1):
        if str(ws.cell(r, 1).value or "").strip() == first_value:
            return r
    raise DataError(f"No encontré la fila de encabezados «{first_value}» en la pestaña {ws.title}")


def read_summary(wb):
    ws = wb["Resumen"]
    hr = _find_header_row(ws, "Perfil")
    h = _headers(ws, hr)
    rows = {}
    r = hr + 1
    while ws.cell(r, 1).value:
        name = str(ws.cell(r, 1).value).strip()
        rows[name] = {
            "changes": ws.cell(r, h["Cambios hoy"] + 1).value if "Cambios hoy" in h else None,
            "extra": parse_counts(ws.cell(r, h["Sobra"] + 1).value) if "Sobra" in h else None,
            "missing": parse_counts(ws.cell(r, h["Falta"] + 1).value) if "Falta" in h else None,
        }
        r += 1
    if not rows:
        raise DataError("La pestaña Resumen no tiene perfiles")
    return rows


def parse_counts(text):
    """«1 Min Phys, 2 Power» → {'Min Phys': 1, 'Power': 2}."""
    if not text:
        return {}
    out = {}
    for part in str(text).split(","):
        m = re.match(r"\s*(\d+)\s+(.+?)\s*$", part)
        if not m:
            raise DataError(f"No entiendo «{part}» en Resumen")
        out[m.group(2)] = int(m.group(1))
    return out


def read_guides(wb, profile_names):
    ws = wb["Guías"]
    h = _headers(ws, 1)
    guides = {p: {} for p in profile_names}
    r = 2
    while True:
        key = ws.cell(r, 1).value
        if key is None or str(key).strip() == "Total":
            break
        key = str(key).strip()
        for p in profile_names:
            if p not in h:
                continue
            v = ws.cell(r, h[p] + 1).value
            if isinstance(v, (int, float)) and v:
                guides[p][key] = int(v)
        r += 1
    # Columnas PvP con fórmulas sin valor guardado: misma guía que el PvE con Vs. Player.
    for p in profile_names:
        if sum(guides[p].values()) == 0 and p.endswith("PvP"):
            pve = guides.get(p[:-3] + "PvE")
            if pve:
                g = dict(pve)
                g["Vs. Player"] = g.pop("DMG vs Boss", 0) + g.get("Vs. Player", 0)
                guides[p] = {k: v for k, v in g.items() if v}
    for p, g in guides.items():
        if not g:
            raise DataError(f"No encontré la guía de {p} en la pestaña Guías")
    return guides


def read_inventory(wb, profile_names):
    ws = wb["Inventario"]
    h = _headers(ws, 1)
    need = ["Pieza", "Slot", "Relay", "Línea 1", "Línea 2", "Línea 3", "Línea 4", "Línea 5", "Línea R"]
    missing = [c for c in need if c not in h]
    if missing:
        raise DataError(f"Faltan columnas en Inventario: {missing}")
    has_excl = "Excluidas en R" in h
    pieces, marks = {}, {p: [] for p in profile_names}
    for row in ws.iter_rows(min_row=2, values_only=True):
        name = row[h["Pieza"]]
        if not name:
            continue
        name = str(name).strip()
        if name in pieces:
            raise DataError(f"Pieza repetida en Inventario: {name}")
        lines = tuple(str(row[h[f"Línea {i}"]] or "").strip() for i in range(1, 6))
        r = row[h["Línea R"]]
        r = int(r) if r not in (None, "") else None
        excl, known = frozenset(), (r is None) or has_excl
        if has_excl and row[h["Excluidas en R"]]:
            raw = [x.strip() for x in str(row[h["Excluidas en R"]]).split(",") if x.strip()]
            if "?" in raw:          # «?»: historial de la R incompleto
                known = r is None
            excl = frozenset(x for x in raw if x != "?")
        slot = str(row[h["Slot"]]).strip()
        pieces[name] = Piece(
            name=name, slot=SLOT_FROM_SHEET.get(slot, slot), lines=lines,
            relayed=str(row[h["Relay"]]).strip() == "Sí", retuned_line=r, excluded_outcomes=excl,
            retune_history_known=known)
        for p in profile_names:
            if p in h and row[h[p]] in TRUE:
                marks[p].append(name)
    return pieces, marks


def load(path):
    wb = openpyxl.load_workbook(path, data_only=True)
    summary = read_summary(wb)
    names = list(summary)
    guides = read_guides(wb, names)
    pieces, marks = read_inventory(wb, names)
    profiles = [Profile(n, guides[n], marks[n]) for n in names]
    return pieces, profiles, summary


if __name__ == "__main__":
    from wwm_planner.reporting import ReportPresenter
    from wwm_planner.verification import BuildVerifier
    if len(sys.argv) != 2:
        sys.exit("Uso: python3 load_xlsx.py hoja.xlsx")
    pieces, profiles, _ = load(sys.argv[1])
    print(ReportPresenter().render(BuildVerifier().verify(pieces, profiles), pieces))
