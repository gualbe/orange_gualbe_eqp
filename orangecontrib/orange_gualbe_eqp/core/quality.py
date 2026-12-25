# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Lo que sobra en un catálogo: sismos repetidos y sucesos que no son terremotos."""
import numpy as np

from .geo import chord, unit

REASONS = ("Duplicate", "Not an earthquake", "Magnitude type", "No magnitude",
           "Before the complete period", "Below completeness")
DUPLICATE, NOT_QUAKE, SCALE, NO_MAGNITUDE, EARLY, BELOW = range(6)

# familias de magnitud: mww, mwc, mwb… son todas de momento
FAMILIES = (("mw", "Mw"), ("mb", "mb"), ("ms", "Ms"), ("ml", "ML"), ("md", "Md"), ("mc", "Md"),
            ("lr", "ML"))


def family(scale):
    """Escala a la que pertenece un tipo de magnitud; vacía si no se sabe."""
    scale = str(scale).strip().lower()
    for start, name in FAMILIES:
        if scale.startswith(start):
            return name
    return {"mi": "Mw", "m": "", "me": "Me", "mh": "Mh"}.get(scale, scale if scale else "")


def is_earthquake(kind):
    """Lo que no dice qué es, se supone terremoto: muchas redes no rellenan el tipo."""
    kind = str(kind).strip().lower()
    if kind in ("", "not reported", "not existing", "unknown", "?", "volcanic"):
        return True
    return "earthquake" in kind or "terremoto" in kind or "sismo" in kind


def duplicates(cat, seconds=2.0, km=30.0):
    """Máscara de los repetidos: mismo identificador, o tan cerca en fecha y lugar de otro que
    son el mismo sismo visto por dos redes. De cada grupo se queda el de mayor magnitud."""
    n = len(cat)
    out = np.zeros(n, bool)
    if n < 2:
        return out
    mag = np.where(np.isfinite(cat.mag), cat.mag, -np.inf)
    order = np.lexsort((np.arange(n), -mag))
    rank = np.empty(n, int)
    rank[order] = np.arange(n)
    seen = {}
    for i in order:
        key = cat.id[i]
        if key:
            out[i] = key in seen
            seen.setdefault(key, i)
    xyz = unit(cat.lat, cat.lon)
    limit = chord(km) ** 2
    # vecinos en la lista ordenada por fecha: el siguiente, el de después… mientras haya cerca
    for gap in range(1, n):
        a = np.arange(n - gap)
        close = cat.time[gap:] - cat.time[:-gap] <= seconds
        if not close.any():
            break
        a = a[close]
        b = a + gap
        same = ((xyz[a] - xyz[b]) ** 2).sum(1) <= limit
        a, b = a[same], b[same]
        out[np.where(rank[a] > rank[b], a, b)] = True
    return out
