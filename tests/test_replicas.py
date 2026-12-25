# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Separación de réplicas: ventanas publicadas, grupos hechos a mano y catálogos con réplicas
conocidas."""
import json
import os
import time

import numpy as np

from _util import DIA, T0, catalogo, check, con_replicas, fin, lanza, parecido
from orangecontrib.orange_gualbe_eqp.core import decluster as d
from orangecontrib.orange_gualbe_eqp.core.cancel import Cancelled
from orangecontrib.orange_gualbe_eqp.core.catalog import YEAR, Catalog
from orangecontrib.orange_gualbe_eqp.core.geo import distance

# -- ventanas: las de la tabla 1 de Gardner y Knopoff (1974), con su ajuste
km, dias = d.window([2.5, 4.0, 5.0, 6.0, 7.0, 8.0])
check(np.all(np.abs(km / [19.5, 30, 40, 54, 70, 94] - 1) < .08),
      "kilómetros de la tabla de 1974 (%s)" % np.round(km))
check(np.all(np.abs(dias / [6, 42, 155, 510, 915, 985] - 1) < .12),
      "días de la tabla de 1974 (%s)" % np.round(dias))
parecido(d.window(6.5)[1], 10 ** (.032 * 6.5 + 2.7389), "en 6,5 ya es la rama de los grandes", 1e-9)

# -- a mano: M6 en el día 100; una réplica dentro, otra lejos, otra tarde y un precursor
t = T0 + np.array([90, 100, 110, 120, 700, 95]) * DIA
cat = Catalog(t, [24, 24, 24.1, 27, 24, 24.05], [121] * 6, [4, 6, 5, 4.5, 4.2, 6.0])
# por fechas: 90 (M4), 95 (M6), 100 (M6), 110 (M5), 120 (M4,5 lejos), 700 (M4,2 tarde)
g = d.gardner_knopoff(cat)
check(list(g.kept) == [False, True, False, False, True, True], "quedan los que tocan")
check([d.KINDS[k] for k in g.kind] == ["Foreshock", "Mainshock", "Aftershock", "Aftershock",
                                       "Single", "Single"], "y cada uno con su papel")
check(g.count == 1 and list(g.size) == [4, 4, 4, 4, 1, 1], "un grupo de cuatro")
g = d.gardner_knopoff(cat, foreshock=0.0)
check(g.kept[0], "sin ventana hacia atrás, el anterior no es precursor")
g = d.gardner_knopoff(cat, causal=True)
check(list(g.kept) == [True, True, False, False, True, True],
      "solo con el pasado, el anterior al grande se queda")

# -- con réplicas conocidas
cat, replica = con_replicas()
for nombre, g in (("Gardner-Knopoff", d.gardner_knopoff(cat)),
                  ("vecino más próximo", None)):
    if g is None:
        v = d.nearest(cat)
        mezcla = d.mixture(v.eta)
        check(mezcla.bimodal, "se ven dos poblaciones (D = %.1f)" % mezcla.separation)
        g = d.families(v, mezcla.threshold, cat.mag)
    quitadas = ~g.kept
    check((quitadas & replica).sum() > .95 * replica.sum(),
          "%s quita las réplicas (%d de %d)" % (nombre, (quitadas & replica).sum(), replica.sum()))
    check((quitadas & ~replica).sum() < .25 * (~replica).sum(),
          "%s respeta a los independientes (quita %d de %d)"
          % (nombre, (quitadas & ~replica).sum(), (~replica).sum()))
    antes, luego = (d.poisson_test(cat.time[w], cat.start, cat.end)
                    for w in (np.ones(len(cat), bool), g.kept))
    check(antes.p < 1e-6 < .01 < luego.p, "%s: lo que queda es compatible con Poisson "
          "(p = %.2f; antes %.0e)" % (nombre, luego.p, antes.p))

# -- vecino más próximo: igual que la definición, par a par
for df, b, zona in ((1.6, 1.0, (20, 30, 115, 128)), (1.3, .8, (-60, 70, 0, 360))):
    cat = catalogo(400, semilla=2, zona=zona)
    v = d.nearest(cat, b, df)
    eta = np.full(400, np.nan)
    padre = np.full(400, -1)
    for j in range(1, 400):
        r = np.maximum(distance(cat.lat[:j], cat.lon[:j], cat.lat[j], cat.lon[j]), .1)
        x = (cat.time[j] - cat.time[:j]) / YEAR * r ** df * 10 ** (-b * cat.mag[:j])
        padre[j], eta[j] = x.argmin(), np.log10(x.min())
    check((padre != v.parent).sum() == 0,
          "mismo vecino que par a par (df = %g, %d distintos)" % (df, (padre != v.parent).sum()))
    parecido(v.eta, eta, "y la misma eta", 1e-9)
    parecido(v.time + v.space, v.eta, "que es la suma de sus dos partes")
t = T0 + np.array([0, 0, 0, 5.]) * DIA
v = d.nearest(Catalog(t, [24] * 4, [121] * 4, [4, 4, 4, 4]))
check(list(v.parent[:3]) == [-1] * 3 and v.parent[3] == 0 and np.isfinite(v.eta[3]),
      "misma fecha y mismo sitio: nadie es anterior a otro, y no hay infinitos")

# -- sin réplicas no se inventa dos poblaciones, y la salida al azar quita pocas
cat = catalogo(3000, semilla=5)
v = d.nearest(cat)
check(not d.mixture(v.eta).bimodal, "un catálogo de Poisson no es bimodal (D = %.2f)"
      % d.mixture(v.eta).separation)
azar = d.nearest(d.shuffled(cat))
umbral = np.nanquantile(azar.eta, d.FALLBACK)
g = d.families(v, umbral, cat.mag)
check((~g.kept).mean() < .03, "con el umbral del azar se quita el %.1f %%" % (100 * (~g.kept).mean()))
ps = [d.poisson_test(catalogo(500, semilla=i).time, T0, T0 + 3650 * DIA).p for i in range(200)]
check(np.mean(np.array(ps) < .05) < .1, "la prueba rechaza Poisson las veces que debe (%.3f)"
      % np.mean(np.array(ps) < .05))
r = np.random.default_rng(3)
tendencia = T0 + np.sqrt(r.uniform(size=400)) * 3650 * DIA
check(d.poisson_test(tendencia, T0, T0 + 3650 * DIA).p_ks < 1e-6, "y ve una tasa que crece")
check(d.poisson_test(np.arange(10), 0, 10) is None, "con 10 sismos no hay prueba")

# -- la variante causal no usa el futuro
cat, _ = con_replicas(semilla=4)
corte = cat.time[len(cat) // 2]
pasado = cat.subset(cat.time <= corte)
n = len(pasado)
v, w = d.nearest(cat), d.nearest(pasado)
for nombre, a, b in (
        ("Gardner-Knopoff", d.gardner_knopoff(cat, causal=True), d.gardner_knopoff(pasado, causal=True)),
        ("vecino", d.families(v, -4.5, cat.mag, True), d.families(w, -4.5, pasado.mag, True))):
    check((a.kept[:n] == b.kept).all() and (~b.kept).any(),
          "%s causal: borrar el futuro no cambia lo decidido" % nombre)
a, b = d.gardner_knopoff(cat), d.gardner_knopoff(pasado)
check((a.kept[:n] != b.kept).any(), "la variante normal, en cambio, sí usa el futuro")

# -- casos límite y parada
for n in (0, 1, 2):
    cat = catalogo(n)
    v = d.nearest(cat)
    ok = len(d.gardner_knopoff(cat).kept) == n and len(d.families(v, -5, cat.mag).kept) == n
    check(ok and d.mixture(v.eta) is None, "%d sismos" % n)
cat = catalogo(5000)
lanza(Cancelled, lambda: d.nearest(cat, should_stop=lambda: True), "el vecino se puede parar")
lanza(Cancelled, lambda: d.gardner_knopoff(cat, should_stop=lambda: True), "y la ventana también")

# -- velocidad y memoria
cat = catalogo(20000, 7300)
t0 = time.time()
d.nearest(cat)
t1 = time.time()
d.gardner_knopoff(cat)
t2 = time.time()
check(t1 - t0 < 20 and t2 - t1 < 20, "20.000 sismos: vecino %.1f s, ventana %.1f s"
      % (t1 - t0, t2 - t1))

# -- contraste con OpenQuake 3.26.2, guardado por assets/contrastar_openquake.py
ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "openquake_gk.json")
if os.path.exists(ruta):
    with open(ruta, encoding="utf-8") as f:
        ref = json.load(f)
    c = ref["catalog"]
    cat = Catalog(c["time"], c["lat"], c["lon"], c["mag"])
    for caso in ref["cases"]:
        g = d.gardner_knopoff(cat, caso["window"], caso["foreshock"])
        papel = np.where(g.kind == d.FORE, -1, np.where(g.kind == d.AFTER, 1, 0))
        suyo, grupo = np.array(caso["flag"]), np.array(caso["group"])
        # Si se mira menos hacia atrás, OpenQuake deja que un sismo menor se quede como réplica
        # con otro mayor y posterior que ya estaba suelto. Aquí nadie depende de uno menor.
        raros = np.zeros(len(cat), bool)
        for i in np.unique(grupo[grupo > 0]):
            en = grupo == i
            raros |= en & (cat.mag[en].max() > cat.mag[en & (suyo == 0)].max())
        check((papel == suyo)[~raros].all() and (caso["foreshock"] < 1 or not raros.any()),
              "OpenQuake: %s, hacia atrás %g: iguales los %d (aparte, %d en grupos con una "
              "«réplica» mayor que su principal)" % (caso["window"], caso["foreshock"],
                                                     (~raros).sum(), raros.sum()))
else:
    check(False, "falta " + ruta)
# - vecino más próximo, exacto con cualquier ajuste -
rng = np.random.default_rng(3)
mundo = Catalog(np.sort(rng.uniform(0, 30 * YEAR, 900)), np.degrees(np.arcsin(rng.uniform(-1, 1, 900))),
                   rng.uniform(-180, 180, 900), np.round(2.5 + rng.exponential(.43, 900), 1))
for nombre, c in (("región", catalogo(900)), ("mundo", mundo)):
    km = np.maximum(distance(c.lat[:, None], c.lon[:, None], c.lat, c.lon), d.MIN_KM)
    dt = (c.time[:, None] - c.time) / YEAR
    peor = 0
    for b in (0, 1, 3):
        for df in (.5, 1, 1.6, 3):
            with np.errstate(all="ignore"):
                eta = np.where(dt > 0, np.log10(np.where(dt > 0, dt, 1)) + df * np.log10(km) - b * c.mag, np.inf)
            peor = max(peor, np.abs(d.nearest(c, b, df).eta[1:] - eta.min(1)[1:]).max())
    check(peor < 1e-3, "%s: el vecino es el más próximo con los b y dimensiones que se pueden elegir (%.1e)"
          % (nombre, peor))
algunos = np.array([5, 700, 899])
check(np.array_equal(d.nearest(mundo, only=algunos).parent[algunos], d.nearest(mundo).parent[algunos]),
      "buscar solo el de algunos sismos da lo mismo")
fin()
