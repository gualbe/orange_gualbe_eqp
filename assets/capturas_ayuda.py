# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Capturas de los widgets para la ayuda y el README, sin enseñar ventanas ni usar la red.

    /Applications/Orange.app/Contents/MacOS/python assets/capturas_ayuda.py es
    /Applications/Orange.app/Contents/MacOS/python assets/capturas_ayuda.py en [carpeta [ANCHOxALTO]]

Con una carpeta, las deja en ella en vez de en ``doc/images``. Los datos son los del workflow de
ejemplo: los sismos de Hualien (Taiwán).
"""
import calendar
import os
import sys
import tempfile
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from orangewidget.settings import set_widget_settings_dir_components  # noqa: E402

TEMPORAL = tempfile.TemporaryDirectory()
set_widget_settings_dir_components(TEMPORAL.name, "capturas")
os.environ["XDG_CONFIG_HOME"] = TEMPORAL.name

from AnyQt.QtCore import Qt                              # noqa: E402
from AnyQt.QtWidgets import QApplication                 # noqa: E402

from Orange.classification import LogisticRegressionLearner  # noqa: E402
from orangecontrib.orange_gualbe_eqp import i18n         # noqa: E402
from orangecontrib.orange_gualbe_eqp.core import catalog, fdsn, features, imports  # noqa: E402
from orangecontrib.orange_gualbe_eqp.widgets import (  # noqa: E402
    owcatalogexplorer, owcatalogquality, owdeclustering, owearthquakecatalog, owearthquakeforecast,
    owforecastevaluation, owseismicbaselines, owseismicfeatures)

IDIOMA = sys.argv[1]
SALIDA = sys.argv[2] if len(sys.argv) > 2 else os.path.join(RAIZ, "doc", "images")
MEDIDA = tuple(map(int, sys.argv[3].split("x"))) if len(sys.argv) > 3 else None
owearthquakecatalog.cache_folder = lambda: TEMPORAL.name
i18n.write_help_pref = lambda lang: None

app = QApplication([])
i18n.set_language(IDIOMA, persist=False)
os.makedirs(SALIDA, exist_ok=True)

cat = catalog.from_table(imports.read(os.path.join(
    RAIZ, "orangecontrib", "orange_gualbe_eqp", "tutorials", "hualien.csv")))[0]
cat.start, cat.end = (float(calendar.timegm((a, 1, 1, 0, 0, 0))) for a in (1973, 2025))
usgs = fdsn.SERVICES["usgs"]
cat.known_period = True
cat.recipe = dict(source=usgs.name, cite=usgs.cite, steps=[])


def abre(modulo, clase, datos, **ajustes):
    cls = getattr(modulo, clase)
    w = cls.__new__(cls, stored_settings=ajustes)
    w.__init__()
    w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    w.show()
    w.resize(*MEDIDA) if MEDIDA else w.resize(w.sizeHint())     # antes de show() no tiene efecto
    if isinstance(datos, dict):
        for entrada, valor in datos.items():
            getattr(w, entrada)(*valor)
        w.handleNewSignals()
    elif datos is not None:
        w.set_catalog(datos)
        w.handleNewSignals()
    return w


def captura(w, nombre):
    fin, quieto = time.time() + 120, 0
    while quieto < 15 and time.time() < fin:
        app.processEvents()
        time.sleep(.01)
        quieto = 0 if w.task is not None else quieto + 1
    imagen = w.grab().toImage()
    if imagen.width() > 1600:               # las de pantalla Retina ocupan el triple
        imagen = imagen.scaledToWidth(1600, Qt.TransformationMode.SmoothTransformation)
    ruta = os.path.join(SALIDA, f"{nombre}_{IDIOMA}.png")
    imagen.save(ruta, "PNG", 0)
    print(os.path.basename(ruta), os.path.getsize(ruta) // 1024, "kB",
          [str(m) for g in w.message_groups for m in g.active], flush=True)
    w.onDeleteWidget()


w = abre(owearthquakecatalog, "OWEarthquakeCatalog", None, zone_kind="circle",
         date_from="1973-01-01", date_to="2025-01-01", until_now=False)
w._deliver(cat, True)
captura(w, "earthquakecatalog")

tabla = catalog.to_table(cat, "Hualien")
w = abre(owcatalogexplorer, "OWCatalogExplorer", tabla)
while w.catalog is None:
    app.processEvents()
w.select((cat.time > calendar.timegm((1999, 9, 1, 0, 0, 0)))
         & (cat.time < calendar.timegm((2003, 1, 1, 0, 0, 0))))
captura(w, "catalogexplorer")

w = abre(owcatalogquality, "OWCatalogQuality", tabla)
salidas = []
w.Outputs.complete.send = salidas.append
captura(w, "catalogquality")
captura(abre(owdeclustering, "OWDeclustering", salidas[-1]), "declustering")
captura(abre(owseismicfeatures, "OWSeismicFeatures", salidas[-1], target=6.0, shown="b"),
        "seismicfeatures")

# para pronosticar, una fila cada 7 días
pide = features.Params(4.7, 6.0, 30.0, every=7.0)
filas, ahora = features.tables(cat, pide, features.compute(cat, pide))
enviado = {}
w = abre(owseismicbaselines, "OWSeismicBaselines", dict(set_data=(filas,), set_catalog=(tabla,)))
w.Outputs.learner.send = lambda v: enviado.update(learner=v)
w.Outputs.model.send = lambda v: enviado.update(model=v)
captura(w, "seismicbaselines")
logistica = LogisticRegressionLearner()
w = abre(owforecastevaluation, "OWForecastEvaluation", dict(
    set_data=(filas,), set_catalog=(tabla,), insert_learner=(0, logistica)))
w.Outputs.results.send = lambda v: enviado.update(results=v)
captura(w, "forecastevaluation")
w = abre(owearthquakeforecast, "OWEarthquakeForecast", None)
w.clock = lambda: cat.end + 3600                # como si se acabara de descargar
w.set_model(logistica(filas))
w.set_situation(ahora)
w.set_results(enviado["results"])
w.handleNewSignals()
captura(w, "earthquakeforecast")
os._exit(0)                                 # Qt a veces falla al cerrarse
