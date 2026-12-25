# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Leer el fichero de catálogo que tenga el usuario, venga de donde venga.

Los CSV y TXT se leen aquí, con todas las columnas como texto: Orange adivina los tipos, y toma
por categorías las magnitudes con pocos valores o por texto las que llevan coma decimal. Los
demás formatos (Excel, .tab, .pkl) los lee Orange.
"""
import csv
import os

import numpy as np

from Orange.data import Domain, StringVariable, Table

from ..i18n import LocalizedError
from .catalog import guess_columns

TEXT = (".csv", ".txt", ".dat", ".tsv")
MAX_MB = 500


def read(path):
    """Tabla del fichero; ``LocalizedError`` si no se puede leer."""
    if not os.path.isfile(path):
        raise LocalizedError("The file {} does not exist.", os.path.basename(path))
    if os.path.splitext(path)[1].lower() not in TEXT:
        try:
            table = Table.from_file(path)
        except Exception as e:  # pylint: disable=broad-except
            raise LocalizedError("The file cannot be read: {}", str(e)[:200]) from e
    else:
        if os.path.getsize(path) > MAX_MB * 2 ** 20:
            raise LocalizedError("The file is larger than {} MB.", MAX_MB)
        with open(path, "rb") as f:
            table = read_text(f.read())
    table.name = os.path.splitext(os.path.basename(path))[0]
    return table


def _decode(data):
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", "replace")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("latin-1")


def _useful(columns):
    return {"time", "latitude", "longitude", "magnitude"} & set(columns)


def read_text(data):
    """Tabla de textos. Busca el separador y la cabecera, que puede ir tras un título."""
    lines = [r for r in _decode(data).splitlines() if r.strip(" ;,|\t")]
    if not lines:
        raise LocalizedError("The file is empty.")
    best = None
    for sep in ";|\t,":
        for i, line in enumerate(lines[:30]):
            header = [h.strip().lstrip("#").strip() for h in next(csv.reader([line], delimiter=sep))]
            score = len(_useful(guess_columns(header)))
            if score and (best is None or score > best[0]):
                best = score, sep, i, header
    if best is None or best[0] < 2:
        # sin nombres conocidos: la primera línea y el separador que más la parte
        first = next((r for r in lines if not r.startswith("#")), lines[0])
        sep = max(";|\t,", key=first.count)
        if not first.count(sep):
            raise LocalizedError("The columns of the file cannot be told apart: it should be a "
                                 "table separated by commas, semicolons or tabs, with the names "
                                 "of the columns in the first line.")
        header = [h.strip() for h in next(csv.reader([first], delimiter=sep))]
        best = 0, sep, lines.index(first), header
    _, sep, at, header = best
    rows = [r for r in csv.reader((x for x in lines[at + 1:] if not x.startswith("#")),
                                  delimiter=sep) if len(r) > 1]
    if rows and len(rows) > 1 and _orange_header(rows[0]):   # cabecera de tres filas de Orange
        rows = rows[2:]
    names, seen = [], set()
    for i, h in enumerate(header):
        h = h or "Column %d" % (i + 1)
        while h in seen:
            h += "'"
        seen.add(h)
        names.append(h)
    m = np.full((len(rows), len(names)), "", object)
    for i, r in enumerate(rows):
        for j, v in enumerate(r[:len(names)]):
            m[i, j] = v.strip()
    return Table.from_numpy(Domain([], metas=[StringVariable(n) for n in names]),
                            np.empty((len(rows), 0)), metas=m)


def _orange_header(row):
    kinds = {"continuous", "discrete", "string", "time", "c", "d", "s", "t", ""}
    return any(v.strip() for v in row) and all(
        v.strip().lower() in kinds or " " in v.strip() for v in row) \
        and any(v.strip().lower() in kinds - {""} for v in row)
