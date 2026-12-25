# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Guarda lo que OpenQuake decide en un catálogo sintético, para tests/test_replicas.py.

Uso: python assets/contrastar_openquake.py CARPETA

CARPETA es una instalación suelta (``pip install --no-deps --target CARPETA openquake.engine toml``
y lo que pida). OpenQuake no es una dependencia del add-on ni se distribuye con él: solo se
comparan resultados. Su fecha decimal descarta la hora y su año es de 364,75 días; para comparar
el algoritmo se le da la fecha exacta con ese mismo año, y se cuenta también la diferencia con su
fecha original.
"""
import json
import os
import sys
from types import SimpleNamespace

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(AQUI, ".."), os.path.join(AQUI, "..", "tests"), sys.argv[1]]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from _util import con_replicas  # noqa: E402
from orangecontrib.orange_gualbe_eqp.core import decluster  # noqa: E402
from openquake.hmtk.seismicity.declusterer import dec_gardner_knopoff as oq  # noqa: E402
from openquake.hmtk.seismicity.declusterer import distance_time_windows as w  # noqa: E402

VENTANAS = {"gardner-knopoff": w.GardnerKnopoffWindow, "uhrhammer": w.UhrhammerWindow,
            "gruenthal": w.GruenthalWindow}

cat, _ = con_replicas(n=1500, familias=30, por=50, semilla=11)
# magnitudes sin empates: entre iguales, el orden de OpenQuake es arbitrario
rng = np.random.default_rng(0)
cat.mag = np.round(cat.mag + rng.uniform(-.049, .049, len(cat)), 6)
assert len(np.unique(cat.mag)) > .97 * len(cat)
cat.mag += np.arange(len(cat)) * 1e-9
cat.time, cat.lat, cat.lon = np.round(cat.time), np.round(cat.lat, 4), np.round(cat.lon, 4)

fecha = pd.to_datetime(cat.time, unit="s")
c = SimpleNamespace(data=dict(         # lo único que lee de su clase Catalogue
    magnitude=cat.mag, longitude=cat.lon, latitude=cat.lat, year=fecha.year.values,
    month=fecha.month.values, day=fecha.day.values))
original = oq.decimal_year
casos = []
for nombre, ventana in VENTANAS.items():
    for atras in (0.0, .5, 1.0):
        config = {"time_distance_window": ventana(), "fs_time_prop": atras}
        oq.decimal_year = original
        suyo = oq.GardnerKnopoffType1().decluster(c, config)[1]
        oq.decimal_year = lambda *a: cat.time / (w.DAYS * 86400)
        grupo, exacto = oq.GardnerKnopoffType1().decluster(c, config)
        g = decluster.gardner_knopoff(cat, nombre, atras)
        mio = np.where(g.kind == decluster.FORE, -1, np.where(g.kind == decluster.AFTER, 1, 0))
        print("%-16s %.1f  dependientes %4d de %d; distintos: %d (con su fecha original, %d)" % (
            nombre, atras, (exacto != 0).sum(), len(cat), (mio != exacto).sum(),
            (mio != suyo).sum()))
        casos.append(dict(window=nombre, foreshock=atras, flag=exacto.tolist(),
                          group=grupo.tolist()))

# time_cutoff está en días; la base lo ofrecía en años, con 1 por defecto
for corte in (None, 1, 365):
    km, t = w.GardnerKnopoffWindow().calc(np.array([4.0, 6.0, 7.5]), corte)
    print("time_cutoff =", corte, "-> ventanas de", np.round(t * w.DAYS, 1), "días")

with open(os.path.join(AQUI, "..", "tests", "datos", "openquake_gk.json"), "w",
          encoding="utf-8") as f:
    json.dump(dict(source="openquake.engine, GardnerKnopoffType1", cases=casos, catalog=dict(
        time=cat.time.tolist(), lat=cat.lat.tolist(), lon=cat.lon.tolist(),
        mag=np.round(cat.mag, 9).tolist())), f, separators=(",", ":"))
