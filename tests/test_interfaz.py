# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Lo que deben cumplir los ocho widgets: nombres, textos que caben, idioma, ajustes, informe y
memoria."""
from _util import catalogo, check, con_replicas, fin
from _qt import abre, app, cierra, espera, eventos, mensajes

import gc
import inspect
import os
import re
import weakref

from AnyQt.QtCore import QEvent
from AnyQt.QtSvg import QSvgRenderer
from AnyQt.QtWidgets import (QAbstractButton, QCheckBox, QComboBox, QGroupBox, QLabel, QPushButton,
                             QRadioButton, QScrollArea, QStyle, QStyleOptionButton)
from Orange.classification import LogisticRegressionLearner
from Orange.widgets.settings import Setting
from Orange.widgets.widget import OWWidget

from orangecontrib.orange_gualbe_eqp import i18n, widgets
from orangecontrib.orange_gualbe_eqp.core import evaluation, features
from orangecontrib.orange_gualbe_eqp.core.catalog import to_table
from orangecontrib.orange_gualbe_eqp.widgets import _common as c
from orangecontrib.orange_gualbe_eqp.widgets._i18n_qt import switch_language
from orangecontrib.orange_gualbe_eqp.widgets.owcatalogexplorer import OWCatalogExplorer
from orangecontrib.orange_gualbe_eqp.widgets.owcatalogquality import OWCatalogQuality
from orangecontrib.orange_gualbe_eqp.widgets.owdeclustering import OWDeclustering
from orangecontrib.orange_gualbe_eqp.widgets.owearthquakecatalog import OWEarthquakeCatalog
from orangecontrib.orange_gualbe_eqp.widgets.owearthquakeforecast import OWEarthquakeForecast
from orangecontrib.orange_gualbe_eqp.widgets.owforecastevaluation import OWForecastEvaluation
from orangecontrib.orange_gualbe_eqp.widgets.owseismicbaselines import OWSeismicBaselines
from orangecontrib.orange_gualbe_eqp.widgets.owseismicfeatures import OWSeismicFeatures

TODOS = [OWEarthquakeCatalog, OWCatalogExplorer, OWCatalogQuality, OWDeclustering,
         OWSeismicFeatures, OWSeismicBaselines, OWForecastEvaluation, OWEarthquakeForecast]
con = con_replicas(600)[0]
con.magnitude_type[:] = "mw"
con.magnitude_type[::3] = "mb"
datos = to_table(con)
pide = features.Params(3.0, 5.0, 30.0, n=30, every=7.0)
filas, ahora = features.tables(con, pide, features.compute(con, pide))
modelo = LogisticRegressionLearner()(filas)
resultados = evaluation.evaluate(filas, [LogisticRegressionLearner()], con).results


def pon(w, data):
    si = data is not None
    if isinstance(w, OWEarthquakeForecast):
        w.set_model(modelo if si else None)
        w.set_situation(ahora if si else None)
        w.set_results(resultados if si else None)
    elif isinstance(w, (OWSeismicBaselines, OWForecastEvaluation)):
        w.set_data(filas if si else None)
        w.set_catalog(data)
        if isinstance(w, OWForecastEvaluation) and not w.learners:
            w.insert_learner(0, LogisticRegressionLearner())
    else:
        (w.set_data if isinstance(w, OWEarthquakeCatalog) else w.set_catalog)(data)
    w.handleNewSignals()


# - declaración -
aqui = os.path.dirname(widgets.__file__)
check([w.name for w in sorted(TODOS, key=lambda w: w.priority)] == [
    "Earthquake Catalog", "Catalog Explorer", "Catalog Quality", "Declustering",
    "Seismic Features", "Seismic Baselines", "Forecast Evaluation", "Earthquake Forecast"],
      "nombres y orden")
for icono in [w.icon for w in TODOS] + [widgets.ICON]:
    ruta = os.path.join(aqui, icono)
    svg = open(ruta, encoding="utf-8").read() if os.path.exists(ruta) else ""
    colores = set(re.findall("#[0-9A-Fa-f]{6}", svg))
    check(QSvgRenderer(ruta).isValid() and 'viewBox="0 0 48 48"' in svg and "<rect" not in svg
          and colores <= {"#333333", "#666666", "#B2B2B2", "#FFFFFF"}, "icono " + icono)
metodos = {n for n, v in inspect.getmembers(OWWidget) if callable(v)}
for cls in TODOS:
    propios = {n for n, v in vars(cls).items() if isinstance(v, Setting)}
    check(not propios & metodos, "%s: ajustes sin nombre de método" % cls.name)

# - formatos -
i18n.set_language("en", persist=False)
check([c.num(1234.5, 1), c.percent(.123, 1), c.num(float("nan")), c.date(0, 16)]
      == ["1,234.5", "12.3 %", "–", "1970-01-01 00:00"], "formatos en inglés")
i18n.set_language("es", persist=False)
check([c.num(1234.5, 1), c.num(-.5, 1)] == ["1.234,5", "−0,5"], "y en español")


# - los textos caben: panel, botones, casillas, desplegables y etiquetas -
def cortados(w):
    out = []
    for b in w.controlArea.findChildren(QAbstractButton):
        if not b.isVisible() or not b.text() or not isinstance(b, (QCheckBox, QRadioButton,
                                                                   QPushButton)):
            continue
        opt = QStyleOptionButton()
        b.initStyleOption(opt)
        que = QStyle.SubElement.SE_CheckBoxContents if isinstance(b, QCheckBox) else \
            QStyle.SubElement.SE_RadioButtonContents if isinstance(b, QRadioButton) else \
            QStyle.SubElement.SE_PushButtonContents
        sitio = b.style().subElementRect(que, opt, b).width()
        falta = b.fontMetrics().horizontalAdvance(b.text()) - sitio
        if falta > 0:
            out.append((b.text(), falta))
    for l_ in w.controlArea.findChildren(QLabel):
        if l_.isVisible() and l_.text() and not l_.wordWrap() \
                and l_.width() < l_.sizeHint().width():
            out.append((l_.text(), l_.sizeHint().width() - l_.width()))
    for cb in w.controlArea.findChildren(QComboBox):
        # vale lo que hay elegido: los nombres de columnas pueden ser de cualquier largo
        falta = cb.fontMetrics().horizontalAdvance(cb.currentText()) - (cb.width() - 34)
        if cb.isVisible() and falta > 0:
            out.append((cb.currentText(), falta))
    return out


VARIANTES = [(OWEarthquakeCatalog, {}), (OWEarthquakeCatalog, {"zone_kind": "circle"}),
             (OWEarthquakeCatalog, {"source": "data"}), (OWCatalogExplorer, {}),
             (OWCatalogQuality, {}), (OWDeclustering, {}), (OWDeclustering, {"method": "windows"}),
             (OWSeismicFeatures, {}), (OWSeismicFeatures, {"target_zone": "circle", "fit": "ls"}),
             (OWSeismicBaselines, {}), (OWSeismicBaselines, {"kind": "recent"}),
             (OWForecastEvaluation, {}), (OWEarthquakeForecast, {})]
for idioma in ("es", "en"):
    i18n.set_language(idioma, persist=False)
    for cls, ajustes in VARIANTES:
        w, _ = abre(cls, dict(ajustes))
        w.show()
        eventos()
        if cls is not OWEarthquakeCatalog or ajustes.get("source") == "data":
            pon(w, datos)
        espera(w)
        for ancho, alto in ((w.sizeHint().width(), w.sizeHint().height()), (640, 480)):
            w.resize(ancho, alto)
            eventos()
            panel = w.controlArea
            while not isinstance(panel, QScrollArea):
                panel = panel.parentWidget()
            mal = cortados(w)
            check(w.controlArea.width() - 4 <= panel.viewport().width() and not mal,
                  "%s %s (%s, %d×%d): cabe todo %s" % (
                      cls.name, list(ajustes.values()), idioma, w.width(), w.height(),
                      mal or (w.controlArea.width(), panel.viewport().width())))
        check(w.width() <= 760 and w.height() <= 560, "%s: se puede dejar pequeña (%d×%d)" % (
            cls.name, w.width(), w.height()))
        cierra(w)

# - ajustes que no valen -
MALOS = {
    OWEarthquakeCatalog: dict(source="otro", service=None, date_from="ayer", min_magnitude="x",
                              zone_kind=3, south=float("nan"), radius=-4, delivered={"a": 1},
                              columns=[1], order="z", path=5),
    OWCatalogExplorer: dict(color_by="rosa", min_shown=None, speed=0, chosen=[1], trail="no"),
    OWCatalogQuality: dict(seconds=-1, km="lejos", dropped=4, method="magia", manual=[], tab=77),
    OWDeclustering: dict(method="x", window_kind=1, foreshock=900, b_value="b", dimension=None,
                         threshold=float("inf")),
    OWSeismicFeatures: dict(rows="x", every=0, mref=None, n=-3, target="M", horizon=0,
                            target_zone=2, groups="gr", fit="?", above=99, shown=8),
    OWSeismicBaselines: dict(kind="mago", recent_days=None, given_name=4),
    OWForecastEvaluation: dict(cuts=0, learn="mitad", chosen=[1]),
    OWEarthquakeForecast: {}}
for cls, malos in MALOS.items():
    w, out = abre(cls, malos)
    pon(w, datos)
    w.show()
    bien = espera(w)
    check(bien and not w.Error.active and any(v is not None for v in out.values()),
          "%s: se abre con ajustes no válidos y funciona %s" % (cls.name, mensajes(w)))
    cierra(w)

# - idioma en caliente, informe, cierre con una tarea en marcha y memoria -
for cls in TODOS:
    w, out = abre(cls)
    w.show()
    pon(w, datos)
    espera(w)
    switch_language("es")
    espera(w)
    titulos = {b.title() for b in w.controlArea.findChildren(QGroupBox) if b.title()}
    check(titulos and titulos <= set(i18n.ES.values()), "%s: en español %s" % (
        cls.name, sorted(titulos)[:3]))
    check(w.locale().toString(1.5) == "1,5", "%s: coma decimal" % cls.name)
    w.create_report_html()
    w.send_report()
    check(True, "%s: informe" % cls.name)
    switch_language("en")
    espera(w)
    pon(w, None)
    pon(w, datos)
    ref = weakref.ref(w)
    cierra(w)
    del w, out
    for _ in range(3):
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        eventos()
        gc.collect()
    check(ref() is None, "%s: no se queda en memoria" % cls.name)
check(not i18n.missing_keys(), "nada sin traducir %s" % i18n.missing_keys())
fin()
