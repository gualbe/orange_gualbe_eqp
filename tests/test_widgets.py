# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Los cinco widgets, uno a uno: qué envían, qué avisan y qué aguantan."""
from _util import DIA, T0, carpeta, catalogo, check, con_replicas, fin, parecido
from _qt import CACHE, abre, cierra, espera, eventos, mensajes

import os

import numpy as np
import requests
from AnyQt.QtCore import QPointF, Qt
from Orange.data import ContinuousVariable, Domain, StringVariable, Table

from _servicio import Respuesta, cliente
from orangecontrib.orange_gualbe_eqp.core import catalog as cat_
from orangecontrib.orange_gualbe_eqp.core import fdsn
from orangecontrib.orange_gualbe_eqp.core import features as ft
from orangecontrib.orange_gualbe_eqp.widgets.owcatalogexplorer import OWCatalogExplorer
from orangecontrib.orange_gualbe_eqp.widgets.owcatalogquality import OWCatalogQuality
from orangecontrib.orange_gualbe_eqp.widgets.owdeclustering import OWDeclustering
from orangecontrib.orange_gualbe_eqp.widgets.owearthquakecatalog import OWEarthquakeCatalog
from orangecontrib.orange_gualbe_eqp.widgets.owseismicfeatures import OWSeismicFeatures

DE_CATALOGO = (OWCatalogExplorer, OWCatalogQuality, OWDeclustering, OWSeismicFeatures)
NADA = Qt.KeyboardModifier.NoModifier


def tabla(cat):
    return cat_.to_table(cat)


def pon(w, data):
    (w.set_data if isinstance(w, OWEarthquakeCatalog) else w.set_catalog)(data)
    w.handleNewSignals()


def cat(t):
    return cat_.from_table(t)[0]


# ---------------------------------------------------------------- Earthquake Catalog
print("- Earthquake Catalog")
real = catalogo(3000, zona=(21, 26, 119, 123.5))
Verdadero = fdsn.Downloader
estado = {}


def servicio(**kw):
    c, estado["sesion"] = cliente(real, **kw)
    fdsn.Downloader = lambda folder, *_: Verdadero(folder, c, lambda: T0 + 4000 * DIA)


AJUSTES = dict(date_from="2000-01-01", date_to="2009-12-01", until_now=False, min_magnitude=3.0)
servicio(limite=500)
w, out = abre(OWEarthquakeCatalog, AJUSTES)
eventos()
check(not estado["sesion"].urls and not out, "abrir el widget no pide nada a la red")
w.download()
check(espera(w) and not w.Error.active, "descarga %s" % mensajes(w))
bien = cat(out["catalog"])
dentro = real.time <= w.request().end
check(len(bien) == dentro.sum() and bien.known_period and len(estado["sesion"].urls) > 6,
      "llegan todos (%d) aunque el servicio dé 500 por petición" % len(bien))
parecido(np.sort(bien.lat), np.sort(np.round(real.lat[dentro], 4)), "con la latitud en su sitio", 1e-6)
check("U.S. Geological Survey" in w.report_text() or "USGS" in w.report_text(), "se dice a quién citar")
ajustes = w.settingsHandler.pack_data(w)
cierra(w)

servicio()
w, out = abre(OWEarthquakeCatalog, ajustes)
check(espera(w) and len(out["catalog"]) == len(bien) and not estado["sesion"].urls,
      "al reabrir el flujo sale del disco, sin red")
cierra(w)

servicio(limite=500, antes=lambda n, url: Respuesta(503) if n > 4 else None)
w, out = abre(OWEarthquakeCatalog, dict(AJUSTES, min_magnitude=3.1))
w.download()
espera(w)
check(w.Error.active and "Try again later" in mensajes(w)[0], "servicio caído a medias: se dice y qué hacer")
check(out.get("catalog") is not None and 0 < len(out["catalog"]) < len(bien), "y se entrega lo bajado")
hechas = len(estado["sesion"].urls)
servicio(limite=500)
w.download()
espera(w)
todo = ((real.mag >= 3.1 - 1e-9) & dentro).sum()
check(len(out["catalog"]) == todo and not mensajes(w), "pulsar otra vez lo completa %s" % mensajes(w))
cierra(w)


def sin_red(n, url):
    raise requests.ConnectionError("no")


for nombre, antes, texto in (
        ("sin red", sin_red, "Check the network"),
        ("respuesta rota", lambda n, u: Respuesta(text="<html>mantenimiento</html>"), "not a catalogue")):
    servicio(antes=antes)
    w, out = abre(OWEarthquakeCatalog, dict(AJUSTES, min_magnitude=3.4))
    w.download()
    espera(w)
    check(texto in " ".join(mensajes(w)) and out.get("catalog") is None, "%s: %s" % (nombre, mensajes(w)))
    cierra(w)

servicio(limite=300, lento=.05)
w, out = abre(OWEarthquakeCatalog, dict(AJUSTES, min_magnitude=3.2))
w.download()
check(w.download_button.text() == "Stop", "mientras baja, el botón para")
while len(estado["sesion"].urls) < 6:
    eventos()
w.download_button.click()
eventos()
n = len(estado["sesion"].urls)
check(w.task is None and "Stopped" in " ".join(mensajes(w)) and 0 < len(out["catalog"]) < len(bien),
      "parar entrega lo que había %s" % mensajes(w))
espera(w)
check(len(estado["sesion"].urls) <= n + 1, "y deja de pedir")
cierra(w)

servicio()
w, out = abre(OWEarthquakeCatalog, dict(AJUSTES, date_from="2020-01-01"))
w.download()
check("before its end" in " ".join(mensajes(w)) and w.task is None, "fechas al revés")
cierra(w)
w, out = abre(OWEarthquakeCatalog, dict(AJUSTES, south=30.0, north=20.0))
w.download()
check("south of the zone" in " ".join(mensajes(w)), "zona imposible")
w._set_zone(fdsn.Zone("rectangle", -20, -10, 170, -175))
check((w.south, w.north, w.west) == (-20, -10, 170) and w.zone().contains([-15], [-179])[0],
      "zona sobre el meridiano 180")
w._zone_kind_changed()
w.zone_kind = "circle"
w._zone_kind_changed()
w._drawn(QPointF(10, 40), QPointF(11, 40), True, NADA)
check((w.center_lat, w.center_lon) == (40, 10) and 84 <= w.radius <= 86, "círculo dibujado en el mapa")
for clave, valor in (("center_lat", 38.3), ("center_lon", 142.4), ("radius", 400)):
    w.zone_spins[clave].setValue(valor)
check(w.map.sees(w.zone()), "una zona escrita lejos de lo que se ve lleva el mapa a ella")
antes = w.map.view.viewRange()
w.zone_spins["radius"].setValue(390)
check(w.map.view.viewRange() == antes, "y si ya está a la vista, el mapa no se mueve")
w._zone_kind_changed()
w.zone_kind = "rectangle"
w._zone_kind_changed()
w._set_zone(fdsn.Zone("rectangle", -20, -10, 170, -175))
w.zone_spins["north"].setValue(-30)                 # imposible: sin zona, no hay adónde ir
check(w.zone() is None and w.map.sees(fdsn.Zone("rectangle", -20, -10, 170, -175)),
      "una zona imposible no lo mueve")
w._clear_cache()
check(fdsn.cache_size(CACHE) == 0, "se puede borrar lo descargado")
cierra(w)

propia = Table.from_list(Domain([ContinuousVariable("lat"), ContinuousVariable("lon"),
                                 ContinuousVariable("mag")], metas=[StringVariable("fecha")]),
                         [[121.6, 23.9, 5, "2001-02-03 10:00"], [122, 24, 4, "2001-02-01 08:00"]])
w, out = abre(OWEarthquakeCatalog)
pon(w, propia)
espera(w)
check(w.source == "data" and out["catalog"] is None and "swapped" in " ".join(mensajes(w)),
      "conectar una tabla la usa; coordenadas intercambiadas: %s" % mensajes(w))
w.swap_check.setChecked(True)
espera(w)
check(list(cat(out["catalog"]).lat) == [24, 23.9] and not w.Error.active, "se cambian de sitio y se ordenan")
w.offset_spin.setValue(-3)
espera(w)
check(cat(out["catalog"]).time[0] % DIA == 11 * 3600, "hora local a UTC")
pon(w, None)
espera(w)
check(out["catalog"] is None, "sin datos no envía nada")
ruta = os.path.join(carpeta(), "ign.csv")
with open(ruta, "w", encoding="latin-1") as f:
    f.write("Evento;Fecha;Hora;Latitud;Longitud;Prof. (Km);Inten.;Mag.;Tipo Mag.;Localización\n"
            "es2001a;03/02/2001;10:00:01;37,25;-3,5;10;;3,2;4;SE GRANADA\n"
            "es2001b;25/02/2001;11:00:01;36,25;-7,5;;;2,9;4;GOLFO DE CÁDIZ\n")
w.open_file(ruta)
espera(w)
c = cat(out["catalog"])
check(list(c.lat) == [37.25, 36.25] and list(c.mag) == [3.2, 2.9] and c.place[1] == "GOLFO DE CÁDIZ",
      "CSV en español, con coma decimal y letra antigua")
w.open_file(ruta + "x")
espera(w)
check("does not exist" in " ".join(mensajes(w)) and out["catalog"] is None, "fichero que no existe")
cierra(w)

# ---------------------------------------------------------------- Catalog Explorer
print("- Catalog Explorer")
medio = catalogo(2000)
t = tabla(medio)
w, out = abre(OWCatalogExplorer)
pon(w, t)
espera(w)
check(len(out["annotated"]) == 2000 and out["selected"] is None, "sin selección")
w._dragged(w.map, QPointF(121, 23.5), QPointF(122, 24.5), True, NADA)
esperado = (medio.lon >= 121) & (medio.lon <= 122) & (medio.lat >= 23.5) & (medio.lat <= 24.5)
check(len(out["selected"]) == esperado.sum() == w.selected.sum(), "se eligen los del recuadro del mapa")
check(out["selected"].domain == t.domain and cat(out["selected"]).known_period,
      "con las columnas y el periodo del catálogo")
w._dragged(w.magnitudes, QPointF(T0, 4), QPointF(T0 + 9e8, 9), True, Qt.KeyboardModifier.ShiftModifier)
check((w.selected == (esperado | (medio.mag >= 4))).all(), "Mayúsculas añade")
w._dragged(w.depths, QPointF(T0, 0), QPointF(T0 + 9e8, 30), True, Qt.KeyboardModifier.ControlModifier)
check((w.selected == ((esperado | (medio.mag >= 4)) & ~(medio.depth <= 30))).all(), "Control quita")
check(out["annotated"].get_column("Selected").sum() == w.selected.sum(), "columna Selected")
guardado, elegidos = w.settingsHandler.pack_data(w), w.selected.copy()
w.slider.setValue(500)
check(w._cursor == T0 + 1825 * DIA and w._visible().sum() == (medio.time <= w._cursor).sum(),
      "la animación enseña lo ocurrido hasta su fecha")
w.play_button.click()
check(w.timer.isActive(), "se mueve")
pon(w, None)
check(not w.timer.isActive() and out["annotated"] is None, "y para al quitar los datos")
cierra(w)
w, out = abre(OWCatalogExplorer, guardado)
pon(w, t)
espera(w)
check((w.selected == elegidos).all(), "la selección se guarda con el flujo")
pon(w, tabla(catalogo(2000, semilla=9)))
espera(w)
check(not w.selected.any(), "pero no vale para otro catálogo")
cierra(w)
fiyi = catalogo(500, zona=(-25, -15, 175, 185))
w, out = abre(OWCatalogExplorer)
pon(w, tabla(fiyi))
espera(w)
w._dragged(w.map, QPointF(178, -25), QPointF(182, -15), True, NADA)
lon = cat(tabla(fiyi)).lon % 360
check(w.selected.sum() == ((lon >= 178) & (lon <= 182)).sum() > 100, "selección sobre el meridiano 180")
cierra(w)

# ---------------------------------------------------------------- Catalog Quality
print("- Catalog Quality")
rng = np.random.default_rng(3)
base = catalogo(4000, mc=3.0)
faltan = np.round(rng.uniform(1.5, 2.95, 1500), 1)
extra = catalogo(1500, semilla=5)
n = len(base) + len(extra) + 20
tipo = np.r_[["earthquake"] * (n - 20), ["quarry blast"] * 20]
mezcla = cat_.Catalog(np.r_[base.time, extra.time, extra.time[:20] + 5000], np.r_[base.lat, extra.lat, extra.lat[:20]],
                      np.r_[base.lon, extra.lon, extra.lon[:20]], np.r_[base.mag, faltan, [3.5] * 20],
                      event_type=tipo, magnitude_type=["ml"] * (n - 500) + ["mb"] * 500,
                      start=base.start, end=base.end)
w, out = abre(OWCatalogQuality)
pon(w, tabla(mezcla))
espera(w)
hecho = cat(out["complete"])
paso = hecho.last_step("completeness")
check(3.0 <= paso["mc"] <= 3.3 and hecho.mag.min() == paso["mc"], "completitud %.1f" % paso["mc"])
check(abs(paso["b"] - 1) < 3 * paso["sigma_b"], "b = %.3f ± %.3f, y era 1" % (paso["b"], paso["sigma_b"]))
check(len(out["complete"]) + len(out["removed"]) == n, "lo que no queda sale por la otra salida")
razones = out["removed"].get_column("Reason")
check((razones == 1).sum() == 20, "las 20 voladuras, con su razón")
w.scale_checks["mb"].setChecked(False)
espera(w)
check((out["removed"].get_column("Reason") == 2).sum() >= 480, "se puede quitar un tipo de magnitud")
w.scale_checks["mb"].setChecked(True)
espera(w)
w.manual_spin.setValue(4.0)
espera(w)
check(w.method == "manual" and cat(out["complete"]).mag.min() == 4.0, "a mano")
cierra(w)
w, out = abre(OWCatalogQuality)
pon(w, tabla(catalogo(20)))
espera(w)
check("at least 50" in " ".join(mensajes(w)) and len(out["complete"]) == 20,
      "con 20 sismos no se estima, se dice y pasan todos")
cierra(w)

# ---------------------------------------------------------------- Declustering
print("- Declustering")
con, hijo = con_replicas()
for ajustes in ({}, {"method": "windows"}):
    w, out = abre(OWDeclustering, ajustes)
    pon(w, tabla(con))
    espera(w)
    quedan = np.isin(con.time, cat(out["mainshocks"]).time)
    check((~quedan[hijo]).mean() > .9 and quedan[~hijo].mean() > .85,
          "%s: quita el %.0f %% de las réplicas y deja el %.0f %% de las demás" % (
              ajustes or "vecino", 100 * (~quedan[hijo]).mean(), 100 * quedan[~hijo].mean()))
    check(cat(out["mainshocks"]).last_step("declustering")["uses_future"] is True
          and "uses the future" in " ".join(mensajes(w)), "avisa de que usa el futuro")
    d = out["clusters"]
    check(len(d) == len(con) and d.get_column("Independent").sum() == len(out["mainshocks"]),
          "catálogo con grupos")
    w.causal = True
    w.run()
    espera(w)
    check(cat(out["mainshocks"]).last_step("declustering")["uses_future"] is False
          and "uses the future" not in " ".join(mensajes(w)), "solo con el pasado: sin aviso")
    todo = np.isin(con.time, cat(out["mainshocks"]).time)
    medio_ = len(con) // 2
    pon(w, tabla(con.subset(np.arange(len(con)) < medio_)))
    espera(w)
    antes = np.isin(con.time[:medio_], cat(out["mainshocks"]).time)
    check((todo[:medio_] == antes).all(), "y quitar lo posterior no cambia nada de lo anterior")
    cierra(w)
w, out = abre(OWDeclustering)
pon(w, tabla(catalogo(1500)))
espera(w)
check("cannot be told apart" in " ".join(mensajes(w)) and len(out["mainshocks"]) > 1400,
      "sin réplicas: lo dice y apenas quita (%d de 1.500)" % len(out["mainshocks"]))
w.line.setValue(-3.3)
w._threshold_dragged()
espera(w)
check(w.threshold == -3.3 and not w.auto, "el umbral se puede mover en el gráfico")
cierra(w)

# ---------------------------------------------------------------- Seismic Features
print("- Seismic Features")
w, out = abre(OWSeismicFeatures)
pon(w, tabla(medio))
espera(w)
d, ahora = out["features"], out["now"]
receta = d.attributes[ft.FEATURES_KEY]
check(3.0 <= w.mref <= 3.3 and receta["reference_magnitude"] == w.mref and receta["gap_days"] == 30
      and d.domain == ahora.domain, "receta, referencia automática (%.1f) y mismas columnas" % w.mref)
check(np.isnan(ahora.Y).all() and not np.isnan(d.Y).any() and len(ahora) > 0,
      "las filas sin plazo terminado salen aparte y sin clase (%d y %d)" % (len(d), len(ahora)))
w.rows = "step"
w.run()
espera(w)
check(out["features"].attributes[ft.FEATURES_KEY]["every_days"] == 7, "filas cada 7 días")
w.group_checks["pa"].setChecked(False)
espera(w)
check("mu" not in [a.name for a in out["features"].domain.attributes], "se eligen los grupos")
for k in w.groups[:]:
    w.group_checks[k].setChecked(False)
espera(w)
check("at least one group" in " ".join(mensajes(w)) and out["features"] is None, "sin grupos, se dice")
cierra(w)
w, out = abre(OWSeismicFeatures, dict(target=9.0))
pon(w, tabla(medio))
espera(w)
check("same class" in " ".join(mensajes(w)), "clase casi única: se avisa")
w.spins["target"].setValue(2.0)
espera(w)
check("below the reference" in " ".join(mensajes(w)), "objetivo bajo la referencia: se avisa")
cierra(w)
q, sq = abre(OWCatalogQuality)
pon(q, tabla(mezcla))
espera(q)
de, sd = abre(OWDeclustering, dict(method="windows"))
pon(de, sq["complete"])
espera(de)
w, out = abre(OWSeismicFeatures)
pon(w, sq["complete"])
espera(w)
check(w.mref == q.manual and not w.Warning.future.is_shown(), "la referencia viene de Catalog Quality")
pon(w, sd["mainshocks"])
espera(w)
check(w.Warning.future.is_shown() and w.found.future, "sin réplicas de antemano: avisa de que usa el futuro")
cierra(q, de, w)

# ---------------------------------------------------------------- lo que deben aguantar todos
print("- Robustez")
hueco = medio.subset(np.arange(2000) < 400)
hueco.mag[::3] = np.nan
hueco.depth[::2] = np.nan
iguales = medio.subset(np.arange(2000) < 400)
iguales.time[:] = iguales.time[0]
iguales.lat[:], iguales.lon[:] = 24, 121
mismas = medio.subset(np.arange(2000) < 400)
mismas.mag[:] = 4.0
sin = medio.subset(np.arange(2000) < 100)
sin.mag[:] = np.nan
RAROS = {"vacío": medio.subset(np.zeros(2000, bool)), "de un sismo": medio.subset(np.arange(2000) == 7),
         "con huecos": hueco, "todo en el mismo sitio e instante": iguales,
         "magnitudes iguales": mismas, "sin magnitudes": sin}
for cls in DE_CATALOGO:
    w, out = abre(cls)
    w.show()
    for nombre, c in RAROS.items():
        pon(w, tabla(c))
        check(espera(w) and not [m for m in mensajes(w) if "Traceback" in m], "%s: catálogo %s %s" % (
            cls.name, nombre, [m[:70] for m in mensajes(w) if "future" not in m]))
        eventos()
    pon(w, Table("iris"))
    espera(w)
    check(w.Error.active and "Earthquake Catalog" in mensajes(w)[0] and all(v is None for v in out.values()),
          "%s: una tabla que no es un catálogo dice qué hacer" % cls.name)
    # cambiar los datos a mitad del cálculo
    pon(w, tabla(catalogo(20000, semilla=4)))
    eventos()
    pon(w, tabla(catalogo(20000, semilla=6)))
    eventos()
    pon(w, t)
    espera(w)
    # una fila por sismo desde la referencia que ya tenga otros 49 detrás, y la de ahora mismo
    esperado = 2000 if cls is not OWSeismicFeatures else (medio.mag >= w.mref - 1e-6).sum() - 48
    llegan = sum(len(v) for k, v in out.items() if v is not None
                 and (k in ("features", "now", "complete", "removed") or k in ("annotated", "clusters")))
    check(llegan == esperado, "%s: si cambian los datos a medias, sale lo último (%d)" % (cls.name, llegan))
    pon(w, None)
    espera(w)
    check(all(v is None for v in out.values()) and not mensajes(w), "%s: sin catálogo, nada" % cls.name)
    cierra(w)

# ---------------------------------------------------------------- dos a la vez (fallo 9 de la base)
a, sa = abre(OWSeismicFeatures)
b, sb = abre(OWSeismicFeatures)
pon(a, t)
pon(b, tabla(mezcla))
espera(a)
espera(b)
solo, ss = abre(OWSeismicFeatures)
pon(solo, t)
espera(solo)
check(np.array_equal(sa["features"].X, ss["features"].X, equal_nan=True) and len(sb["features"]) != len(sa["features"]),
      "dos widgets a la vez no se pisan")
cierra(a, b, solo)
fin()
