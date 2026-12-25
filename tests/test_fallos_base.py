# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Los fallos comprobados del add-on en el que se inspira este, uno a uno: aquí no están.

La numeración es la de la ficha 2026-12-25-eqp-alta. Los demás tests entran en más detalle.
"""
import time

import numpy as np

from _servicio import cliente
from _util import DIA, T0, carpeta, catalogo, check, con_replicas, fin
from orangecontrib.orange_gualbe_eqp.core import completeness as gr
from orangecontrib.orange_gualbe_eqp.core import decluster as dc
from orangecontrib.orange_gualbe_eqp.core import fdsn
from orangecontrib.orange_gualbe_eqp.core import features as ft
from orangecontrib.orange_gualbe_eqp.core.catalog import Catalog
from orangecontrib.orange_gualbe_eqp.core.geo import Zone

cat = catalogo(3000)
r = ft.compute(cat, ft.Params(3.0, 5.0, 30))
col = lambda r, n: r.x[:, r.names.index(n)]

bajado = {}
for clave in fdsn.SERVICES:
    c = cliente(cat)[0]
    d = fdsn.Downloader(carpeta(), c, lambda: T0 + 4000 * DIA)
    bajado[clave] = d.run(fdsn.Request(clave, max(T0, fdsn.SERVICES[clave].start), T0 + 3650 * DIA, 3.0,
                                       Zone("rectangle", south=20, north=30, west=118, east=125)))
check(all(len(b) and 23 <= b.lat.min() and b.lat.max() <= 25 and 120 <= b.lon.min() and b.lon.max() <= 123
          for b in bajado.values()), "1: latitud y longitud en su sitio en los seis servicios")

grande = catalogo(20000)
t = time.perf_counter()
ft.compute(grande, ft.Params(3.0, 5.0, 30))
t = time.perf_counter() - t
check(t < 10, "2: 20.000 sismos de una pasada, %.1f s" % t)

con, hijo = con_replicas(1000)
cerca = dc.nearest(con)
quedan = dc.families(cerca, dc.mixture(cerca.eta).threshold, con.mag).kept
check(quedan[~hijo].mean() > .9 and quedan[hijo].mean() < .1,
      "3: el vecino más próximo usa un umbral: deja el %.0f %% de los independientes y el %.0f %% de las "
      "réplicas" % (100 * quedan[~hijo].mean(), 100 * quedan[hijo].mean()))

primera = r.x[0]
check(np.isnan(primera[r.names.index("x1")]) and np.isnan(col(r, "x5")[:19]).all()
      and np.isfinite(col(r, "x5")[20:]).all(), "4: sin historia, x1 a x5 faltan; no son 0")
pocos = ft.compute(cat, ft.Params(3.0, 5.0, 30, characteristic=5.5))
check(np.isnan(col(pocos, "mu")).any() and not (col(pocos, "mu") == 0).any() and not (col(pocos, "c") == 0).any(),
      "4: μ y c faltan sin bastantes sismos característicos; no son 0")

check((col(r, "T") > 0).all(), "5: T nunca es negativo")

bien = True
media = cat.mag[:50].mean()
for ref in (3.0, media, round(media, 1), round(media, 2), float(np.median(cat.mag)), cat.mag[7]):
    x = ft.compute(cat, ft.Params(ref, 5.0, 30))
    bien &= not np.isinf(x.x).any()
check(bien, "6: ninguna magnitud de referencia lo para, tampoco la media de una ventana")

corto = fdsn.Downloader(carpeta(), cliente(cat)[0], lambda: T0 + 4000 * DIA).run(
    fdsn.Request("usgs", T0 + 1000 * DIA, T0 + 2000 * DIA))
f = ft.compute(corto, ft.Params(3.0, 5.0, 30))
check(corto.time.min() >= T0 + 1000 * DIA and corto.end == T0 + 2000 * DIA
      and f.time[0] >= T0 + 1000 * DIA and f.time[-1] == T0 + 2000 * DIA,
      "7: las fechas elegidas llegan hasta los indicadores")

check(len(np.unique(col(r, "b"))) > 100 and .7 < np.median(col(r, "b")) < 1.4,
      "8: con los valores por defecto, b varía (%d valores)" % len(np.unique(col(r, "b"))))

otro = ft.compute(catalogo(500, semilla=8), ft.Params(3.0, 5.0, 7, n=20))
check(np.array_equal(ft.compute(cat, ft.Params(3.0, 5.0, 30)).x, r.x, equal_nan=True) and len(otro.x) < len(r.x),
      "9: un cálculo no deja nada que cambie el siguiente (y dos widgets a la vez, en test_widgets)")

datos, ahora = ft.tables(cat, ft.Params(3.0, 5.0, 30), r)
check((r.time[r.finished] + 30 * DIA <= cat.end).all() and np.isnan(ahora.Y).all() and len(ahora) > 0,
      "10: las filas cuyo plazo no ha terminado no tienen clase")

check(datos.attributes[ft.FEATURES_KEY]["gap_days"] == 30,
      "11: la tabla dice cuántos días hay que dejar libres al evaluar")

# - los que la ficha dejó por confirmar -
m = catalogo(200000, b=1.0).mag
sin = 1 / (np.log(10) * (m.mean() - 3.0))
check(abs(gr.fit(m, 3.0, .1).b - 1) < .01 and sin > 1.1,
      "b: con la corrección del redondeo, %.3f; sin ella, %.3f (y es 1)" % (gr.fit(m, 3.0, .1).b, sin))
a, b, dm = col(r, "a"), col(r, "b"), col(r, "dM")
pico = np.array([cat.mag[(cat.time <= t)][-50:].max() for t in r.time])
check(np.allclose(dm, pico - a / b, atol=1e-9), "todos los indicadores miran la misma ventana, con el sismo actual")
seis = ft.compute(cat, ft.Params(3.5, 6.0, 30))
check(np.allclose(col(seis, "x7"), 10 ** (-col(seis, "b") * 2.5)), "x7 es P(M ≥ 6) también con otra referencia")
km, dias = dc.window(np.array([5.0, 7.0]))
check(dias[0] > 100 and dias[1] > 900, "las ventanas de Gardner-Knopoff están en días y nada las recorta")
fin()
