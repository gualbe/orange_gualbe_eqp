# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Prepara las costas que dibujan los mapas, a partir de Natural Earth (dominio público).

    python assets/generar_costas.py <carpeta con 110m.geojson, 50m.geojson y 10m.geojson>

Los ficheros son ne_{110m,50m,10m}_land.geojson de
https://github.com/nvkelso/natural-earth-vector/tree/master/geojson. Deja
``core/land.npz``: para cada escala, los anillos seguidos en milésimas de grado (diferencias
entre puntos, para que ocupe poco) y dónde empieza cada uno.
"""
import json
import os
import sys

import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "orangecontrib", "orange_gualbe_eqp", "core", "land.npz")
TOLERANCIA = {"110m": 0, "50m": .01, "10m": .006}     # grados


def simplifica(p, tol):
    """Douglas-Peucker sin recursión."""
    keep = np.zeros(len(p), bool)
    keep[[0, -1]] = True
    pending = [(0, len(p) - 1)]
    while pending:
        a, b = pending.pop()
        if b - a < 2:
            continue
        base, inner = p[b] - p[a], p[a + 1:b] - p[a]
        length = np.hypot(*base)
        d = np.hypot(*inner.T) if length == 0 else \
            np.abs(base[0] * inner[:, 1] - base[1] * inner[:, 0]) / length
        i = int(d.argmax())
        if d[i] > tol:
            keep[a + 1 + i] = True
            pending += [(a, a + 1 + i), (a + 1 + i, b)]
    return p[keep]


def main(folder):
    out = {}
    for scale, tol in TOLERANCIA.items():
        with open(os.path.join(folder, scale + ".geojson"), encoding="utf-8") as f:
            data = json.load(f)
        points, starts, total = [], [], 0
        for feature in data["features"]:
            g = feature["geometry"]
            polygons = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
            for ring in (r for p in polygons for r in p):
                r = np.asarray(ring, float)[:, :2]
                # el anillo empieza y acaba en el mismo punto: se parte por el más lejano
                far = int(np.hypot(*(r - r[0]).T).argmax())
                r = np.vstack([simplifica(r[:far + 1], tol), simplifica(r[far:], tol)[1:]])
                q = np.rint(r * 1000).astype(np.int32)
                q = q[np.r_[True, (np.diff(q, axis=0) != 0).any(axis=1)]]
                if len(q) < 4:
                    continue
                starts.append(total)
                points.append(np.vstack([q[:1], np.diff(q, axis=0)]))
                total += len(q)
        out["points_" + scale] = np.vstack(points)
        out["starts_" + scale] = np.asarray(starts, np.int32)
        print(scale, len(starts), "anillos,", total, "puntos")
    np.savez_compressed(SALIDA, **out)
    print(os.path.getsize(SALIDA) // 1024, "kB")


if __name__ == "__main__":
    main(sys.argv[1])
