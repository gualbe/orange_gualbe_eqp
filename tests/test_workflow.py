# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Los ocho widgets en un workflow de Orange, como en el lienzo: crear, conectar, guardar y volver
a abrir. Los tests que crean el widget a mano no ven los fallos del lienzo."""
import io
import os
import sys
import time
import traceback

# Aquí se comprueban las conexiones, no la velocidad de Orange: con el ordenador ocupado, su Test and
# Score tarda minutos, porque OpenBLAS se reparte entre todos los procesadores
os.environ["OPENBLAS_NUM_THREADS"] = "1"
import _qt  # noqa: E402
from _util import check, fin

from AnyQt.QtWidgets import QDialog
from Orange.canvas.config import Config
from Orange.widgets.widget import OWWidget
from orangecanvas import config
from orangecanvas.registry import WidgetRegistry
from orangecanvas.scheme import SchemeLink, SchemeNode
from orangecanvas.scheme.readwrite import scheme_load
from orangewidget.workflow.discovery import WidgetDiscovery
from orangewidget.workflow.widgetsscheme import WidgetsScheme

NUESTRO = "orangecontrib.orange_gualbe_eqp"
MODULOS = ["_fuente", "Orange.widgets.evaluate.owtestandscore",
           "Orange.widgets.evaluate.owrocanalysis", "Orange.widgets.evaluate.owcalibrationplot",
           "Orange.widgets.model.owlogisticregression", "Orange.widgets.data.owtable"] + [
    NUESTRO + ".widgets.ow" + m for m in (
        "earthquakecatalog", "catalogexplorer", "catalogquality", "declustering",
        "seismicfeatures", "seismicbaselines", "forecastevaluation", "earthquakeforecast")]
# lo que un widget de Orange redefine a propósito
A_PROPOSITO = {"Error", "Warning", "Information", "Inputs", "Outputs", "name", "description",
               "icon", "priority", "keywords", "settingsHandler", "settings_version", "sizeHint",
               "want_main_area", "changeEvent", "handleNewSignals", "onDeleteWidget",
               "send_report"}


def main():
    errores = []

    def apunta(tipo, valor, traza):
        errores.append("".join(traceback.format_exception(tipo, valor, traza)))
    sys.excepthook = apunta             # lo que falla dentro de una señal de Qt acaba aquí

    config.set_default(Config())
    registro = WidgetRegistry()
    descubre = WidgetDiscovery(registro)
    for m in MODULOS:
        descubre.process_widget_module(m, category_name="Prueba")
    widgets = {w.qualified_name.rsplit(".", 1)[-1]: w for w in registro.widgets()}
    check(len(widgets) == len(MODULOS), "Orange descubre todos los widgets")

    def abre():
        s = WidgetsScheme()
        s.widget_manager.set_creation_policy(s.widget_manager.Immediate)
        return s

    def el(esquema, clase):
        return esquema.widget_for_node(next(
            n for n in esquema.nodes if n.description.qualified_name.endswith("." + clase)))

    def hasta(condicion, segundos=40):
        t = time.monotonic()
        while not condicion() and time.monotonic() - t < segundos:
            _qt.app.processEvents()
            time.sleep(.005)
        return condicion()

    s = abre()
    nodos = {k: SchemeNode(w) for k, w in widgets.items()}
    for n in nodos.values():
        s.add_node(n)
    check(not errores, "el lienzo crea los ocho widgets sin errores")
    for de, salida, a, entrada in (
            ("OWFuente", "Data", "OWEarthquakeCatalog", "Data"),
            ("OWEarthquakeCatalog", "Catalog", "OWCatalogExplorer", "Catalog"),
            ("OWEarthquakeCatalog", "Catalog", "OWCatalogQuality", "Catalog"),
            ("OWCatalogQuality", "Complete Catalog", "OWDeclustering", "Catalog"),
            ("OWCatalogQuality", "Complete Catalog", "OWSeismicFeatures", "Catalog"),
            ("OWSeismicFeatures", "Features", "OWTestAndScore", "Data"),
            ("OWLogisticRegression", "Learner", "OWTestAndScore", "Learner"),
            ("OWDeclustering", "Mainshocks", "OWTable", "Data"),
            ("OWSeismicFeatures", "Features", "OWLogisticRegression", "Data"),
            ("OWSeismicFeatures", "Features", "OWSeismicBaselines", "Data"),
            ("OWCatalogQuality", "Complete Catalog", "OWSeismicBaselines", "Catalog"),
            ("OWSeismicBaselines", "Learner", "OWTestAndScore", "Learner"),
            ("OWSeismicFeatures", "Features", "OWForecastEvaluation", "Data"),
            ("OWSeismicBaselines", "Learner", "OWForecastEvaluation", "Learner"),
            ("OWLogisticRegression", "Learner", "OWForecastEvaluation", "Learner"),
            ("OWCatalogQuality", "Complete Catalog", "OWForecastEvaluation", "Catalog"),
            ("OWForecastEvaluation", "Evaluation Results", "OWROCAnalysis", "Evaluation Results"),
            ("OWForecastEvaluation", "Evaluation Results", "OWCalibrationPlot",
             "Evaluation Results"),
            ("OWLogisticRegression", "Model", "OWEarthquakeForecast", "Model"),
            ("OWSeismicFeatures", "Current Situation", "OWEarthquakeForecast",
             "Current Situation"),
            ("OWForecastEvaluation", "Evaluation Results", "OWEarthquakeForecast",
             "Evaluation Results")):
        s.add_link(SchemeLink(nodos[de], nodos[de].output_channel(salida),
                              nodos[a], nodos[a].input_channel(entrada)))
    check(hasta(lambda: el(s, "OWSeismicFeatures").found is not None), "llega hasta Seismic Features")
    check(hasta(lambda: el(s, "OWDeclustering").found is not None), "y hasta Declustering")
    prueba = el(s, "OWTestAndScore")
    check(hasta(lambda: prueba.data is not None and len(prueba.learners) == 2
                and prueba.data.domain.has_discrete_class), "Test and Score admite la tabla")
    check(hasta(lambda: el(s, "OWCatalogExplorer").catalog is not None), "y el explorador, el catálogo")

    check(hasta(lambda: el(s, "OWForecastEvaluation").found is not None
                and len(el(s, "OWForecastEvaluation").found.e.methods) == 5), "se evalúa con sus referencias")
    check(hasta(lambda: el(s, "OWEarthquakeForecast").found is not None
                and len(el(s, "OWEarthquakeForecast").found.references) >= 4),
          "y el pronóstico sale junto a ellas")
    roc, calibra = el(s, "OWROCAnalysis"), el(s, "OWCalibrationPlot")
    check(hasta(lambda: roc.results is not None and calibra.results is not None)
          and len(roc.classifier_names) == 5 and not roc.Error.active and not calibra.Error.active,
          "ROC Analysis y Calibration Plot de Orange admiten los resultados")

    el(s, "OWSeismicFeatures").horizon = 45.0
    archivo = io.BytesIO()
    s.sync_node_properties()
    s.save_to(archivo, pretty=True, pickle_fallback=True)
    check(NUESTRO.encode() in archivo.getvalue() and b'format="pickle"' not in "".join(
        l for l in archivo.getvalue().decode().splitlines(True) if "eqp" in l).encode(),
        "el workflow se guarda")
    archivo.seek(0)
    otro, fallos = abre(), []
    scheme_load(otro, archivo, registry=registro, error_handler=fallos.append)
    check(not fallos and len(otro.links) == len(s.links)
          and el(otro, "OWSeismicFeatures").horizon == 45, "y se vuelve a abrir con sus ajustes")
    check(hasta(lambda: el(otro, "OWSeismicFeatures").found is not None), "y calcula")

    for clase in (c for c in widgets if NUESTRO in widgets[c].qualified_name):
        w = el(s, clase)
        propios = {n for k in type(w).__mro__ if k.__module__.startswith(NUESTRO)
                   for n in vars(k) if not n.startswith("__")}
        tapados = {n for n in propios if hasattr(OWWidget, n)} - A_PROPOSITO
        tapados |= {n for n in vars(w) if hasattr(QDialog, n)}
        check(not tapados, "%s no tapa nada de Qt ni de Orange %s" % (clase, sorted(tapados)))
    for e in errores:
        print(e)
    check(not errores, "ningún error en todo el recorrido")
    s.clear()
    otro.clear()
    _qt.eventos()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        check(False, traceback.format_exc())      # main() cambia el excepthook
    fin()
