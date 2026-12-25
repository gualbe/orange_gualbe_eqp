# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Elegir una parte del catálogo no inventa calma: ni fuera de las fechas, ni fuera de la zona."""
from _util import DIA, T0, catalogo, check, con_replicas, fin
from _qt import abre, cierra, espera, eventos, mensajes

import numpy as np
from AnyQt.QtCore import QPointF, Qt

from orangecontrib.orange_gualbe_eqp.core import catalog as ca
from orangecontrib.orange_gualbe_eqp.core import decluster as dc
from orangecontrib.orange_gualbe_eqp.core import features as ft
from orangecontrib.orange_gualbe_eqp.core.geo import Zone, distance
from orangecontrib.orange_gualbe_eqp.widgets.owcatalogexplorer import OWCatalogExplorer
from orangecontrib.orange_gualbe_eqp.widgets.owdeclustering import OWDeclustering
from orangecontrib.orange_gualbe_eqp.widgets.owseismicfeatures import OWSeismicFeatures

SHIFT, CTRL = Qt.KeyboardModifier.ShiftModifier, Qt.KeyboardModifier.ControlModifier
NADA = Qt.KeyboardModifier.NoModifier
cat = catalogo(3000)
caja = Zone("rectangle", south=23, north=25, west=120, east=123)
cat.recipe = dict(source="USGS", zone=caja.as_dict(), steps=[])
tabla = ca.to_table(cat)
dia = lambda d: T0 + d * DIA
MAX = float(cat.mag.max()) + 1


def explora(*arrastres, **ajustes):
    """Lo que sale de Catalog Explorer tras arrastrar: (panel, x0, y0, x1, y1, teclas)."""
    w, out = abre(OWCatalogExplorer, ajustes or None)
    w.set_catalog(tabla)
    espera(w)
    for panel, x0, y0, x1, y1, teclas in arrastres:
        w._dragged(getattr(w, panel), QPointF(x0, y0), QPointF(x1, y1), True, teclas)
    eventos()
    sel = out["selected"]
    return w, sel, None if sel is None else ca.from_table(sel)[0]


# - 1. fechas -
for panel, y0, y1 in (("totals", 0, 10), ("magnitudes", 0, MAX), ("depths", -10, 900)):
    w, sel, c = explora((panel, dia(1000), y0, dia(1500), y1, NADA))
    check(c.spans == [(dia(1000), dia(1500))] and c.known_period and not ft.cautions(c, ft.Params(3, 5, 30)),
          "elegir fechas en %s: solo se observó ese tramo" % panel)
    cierra(w)

w, sel, c = explora(("totals", dia(500), 0, dia(1200), 1, NADA), ("totals", dia(2000), 0, dia(2900), 1, SHIFT),
                    ("totals", dia(2800), 0, dia(3000), 1, SHIFT))
tramos = [(dia(500), dia(1200)), (dia(2000), dia(3000))]
check(c.spans == tramos, "dos tramos con Mayúsculas, y el tercero alarga el segundo")
for cada, n in ((0, 30), (5, 30)):
    r = ft.compute(c, ft.Params(3.0, 5.0, 30, n=n, every=cada))
    dentro = sum(((r.time >= a) & (r.time <= b)).astype(int) for a, b in tramos)
    check(len(r.time) > 100 and (dentro == 1).all(), "ninguna fila fuera de los dos tramos (cada %g días)" % cada)
    acabadas = r.time[r.finished] + 30 * DIA
    check(all(((acabadas <= b) & (acabadas > a)).any() for a, b in tramos)
          and all(any(a < t <= b for a, b in tramos) for t in acabadas),
          "el plazo de cada fila con clase acaba dentro de su tramo")
    check((r.time[~r.finished] > tramos[1][1] - 30 * DIA).all(), "la situación actual es solo la del último tramo")
    # cada tramo, igual que si fuera un catálogo aparte
    solo = ft.compute(c.piece(*tramos[1]), ft.Params(3.0, 5.0, 30, n=n, every=cada))
    k = r.time >= tramos[1][0]
    check(np.array_equal(r.x[k], solo.x, equal_nan=True) and np.array_equal(r.y[k], solo.y),
          "los indicadores no cruzan el hueco")
datos, ahora = ft.tables(c, ft.Params(3.0, 5.0, 30), ft.compute(c, ft.Params(3.0, 5.0, 30)))
check(ca.from_table(sel)[0].gaps == c.gaps and len(c.gaps) == 1, "el hueco viaja con la tabla")
menos = sel[np.arange(0, len(sel), 2)]
check(ca.from_table(menos)[0].spans[0][1] == dia(1200), "y se conserva si alguien quita filas después")
check(datos.attributes[ft.FEATURES_KEY]["gaps"] == [[dia(1200), dia(2000)]], "la receta de los indicadores lo dice")
guardado = w.settingsHandler.pack_data(w)
otro, sale = abre(OWCatalogExplorer, guardado)
otro.set_catalog(tabla)
espera(otro)
check(ca.from_table(sale["selected"])[0].spans == tramos, "al abrir el flujo, los mismos tramos")
cierra(w, otro)

w, sel, c = explora(("totals", dia(500), 0, dia(3000), 1, NADA), ("totals", dia(1000), 0, dia(2000), 1, CTRL))
check(c.spans == [(dia(500), dia(1000)), (dia(2000), dia(3000))], "quitar unas fechas con Control deja un hueco")
cierra(w)

# sin saber cómo se eligió, se deduce
w, _, _ = explora()
w.select((cat.time >= dia(1000)) & (cat.time <= dia(1500)))
s = ca.selection(cat, w.selected, w.choices)
check(dia(995) < s.start and s.end <= dia(1500), "un tramo seguido de sismos es una elección de fechas")
w.select(cat.lat > 24)
s = ca.selection(cat, w.selected, w.choices)
check(s.start == cat.start and s.end == cat.end and s.known_period and not s.gaps, "una zona conserva el periodo")
cierra(w)

# - la prueba de Poisson no confunde el hueco con calma -
w, sel, c = explora(("totals", dia(0), 0, dia(1200), 1, NADA), ("totals", dia(2400), 0, dia(3650), 1, SHIFT))
bien = dc.poisson_test(c.observed(c.time), 0, float(c.observed(c.end))).p
check(bien > .01 and dc.poisson_test(c.time, c.start, c.end).p < 1e-6,
      "Poisson con hueco: p = %.2f; tomándolo por calma, casi 0" % bien)
cierra(w)

# - 2. catálogo vacío -
vacia = ca.to_table(catalogo(5).subset(np.zeros(5, bool)))
w, out = abre(OWCatalogExplorer)
w.set_catalog(vacia)
espera(w)
check(len(out["annotated"]) == 0 and "Selected" in [v.name for v in out["annotated"].domain.metas]
      and out["selected"] is None and not mensajes(w), "un catálogo sin sismos no da error")
w._dragged(w.totals, QPointF(0, 0), QPointF(1, 1), True, NADA)
w.select(None)
cierra(w)

# - 3. zona objetivo fuera de lo que se ve -
la, lo = Zone("circle", lat=60, lon=179, km=800).sample()
d = distance(la, lo, 60, 179)
check(d.max() < 800 and d.max() > 799 and abs((d < 400).mean() * 4000 / len(d) * len(d) / 4000 - .25) < .03,
      "los puntos de muestra llenan el círculo por igual, también sobre el meridiano 180")
dentro, fuera = Zone("circle", lat=24, lon=121.5, km=80), Zone("circle", lat=24, lon=121.5, km=1500)
borde = Zone("circle", lat=25, lon=121.5, km=80)
partes = [ca.share_outside(cat, z) for z in (dentro, fuera, borde, Zone())]
check(partes[0] == 0 and partes[1] > .98 and .4 < partes[2] < .6 and partes[3] == 0,
      "parte del círculo fuera de la zona descargada: %s" % np.round(partes, 2))
mismo = catalogo(50)
mismo.recipe = dict(zone=dentro.as_dict())
check(ca.share_outside(mismo, dentro) == 0, "un círculo igual que el descargado no se sale")
check(ca.share_outside(catalogo(50), fuera) == 0, "con datos propios, sin zona conocida, no se inventa un aviso")

w, sel, c = explora(("map", 120.5, 23.2, 122.5, 24.4, NADA))
check(c.end == cat.end and c.known_period and not c.gaps, "elegir en el mapa conserva el periodo")
check(ca.share_outside(c, dentro) > .1 and ca.share_outside(c, Zone("circle", lat=23.8, lon=121.5, km=40)) == 0,
      "tras elegir en el mapa, la zona es la elegida y no la descargada")
f, fo = abre(OWSeismicFeatures, dict(target_zone="circle", lat=24.0, lon=121.5, km=80.0))
f.set_catalog(sel)
espera(f)
check(any("target circle is outside" in m for m in mensajes(f)), "y Seismic Features avisa")
f._put("km", 30)
f._put("lat", 23.8)
f._zone_changed()
espera(f)
check(not any("circle" in m for m in mensajes(f)), "con el círculo dentro, deja de avisar")
cierra(w, f)
w, sel, c = explora(("map", 120, 23, 121.5, 25, NADA), ("map", 121.4, 23, 123, 25, SHIFT))
check(ca.share_outside(c, dentro) == 0, "dos cajas con Mayúsculas suman")
cierra(w)
w, sel, c = explora(("map", 120, 23, 123, 25, NADA), ("map", 121.4, 23.9, 121.6, 24.1, CTRL))
check(0 < ca.share_outside(c, dentro) < .1, "y lo quitado con Control falta")
cierra(w)

# - magnitudes y mezclas -
w, sel, c = explora(("magnitudes", dia(0), 2.9, dia(3650), 4.55, NADA))
check(any("above magnitude" in m.text() or "por encima" in m.text() for m in ft.cautions(c, ft.Params(3, 5, 30))),
      "si la selección deja fuera los sismos grandes, avisa")
cierra(w)
w, sel, c = explora(("map", 120, 23, 121.5, 25, NADA), ("totals", dia(1000), 0, dia(1500), 1, SHIFT))
check(c.recipe["steps"][-1]["uneven"] and len(ft.cautions(c, ft.Params(3, 5, 30))) == 1,
      "mezclar una zona con unas fechas también se dice")
cierra(w)

# - 4. réplicas quitadas a mano -
con, _ = con_replicas(1500)
w, out = abre(OWDeclustering)
w.set_catalog(ca.to_table(con))
espera(w)
grupos = out["clusters"]
papel = np.array([grupos.domain["Role"].values[int(v)] for v in grupos.get_column("Role")])
usa = lambda t: any(s.get("uses_future") for s in ca.from_table(t)[0].recipe["steps"])
check(not usa(grupos), "el catálogo con grupos, entero, no usa el futuro")
check(usa(grupos[papel != "Aftershock"]) and usa(grupos[np.isin(papel, ("Single", "Mainshock"))])
      and usa(grupos[papel == "Single"]), "filtrar a mano por el papel de cada sismo, sí")
check(not usa(grupos[grupos.X[:, 0] < dia(1800)]), "recortar las fechas, no")
w.causal = True
w.run()
espera(w)
grupos = out["clusters"]
papel = np.array([grupos.domain["Role"].values[int(v)] for v in grupos.get_column("Role")])
check(not usa(grupos[papel != "Aftershock"]), "con la variante que solo usa el pasado, tampoco")
cierra(w)

fin()
