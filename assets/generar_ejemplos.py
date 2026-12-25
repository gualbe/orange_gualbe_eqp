# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.

"""Genera los workflows de ejemplo de Help → Example Workflows.

Uso, con el Python de Orange.app (la Orange más antigua que se use):
    python assets/generar_ejemplos.py [--imagenes CARPETA]

``--imagenes`` guarda además una captura del lienzo de cada uno (en macOS, con
``QT_QPA_PLATFORM=cocoa`` para que salga con la letra del sistema).

Cada add-on lleva al menos tres ejemplos, de menos a más, que entre todos usan todos sus
widgets. Los datos propios van junto a los .ows y se declaran en ``package-data``
(``datos_del_ejemplo``). El formato de ``EJEMPLOS`` está en ``ejemplos_lienzo.genera``.
"""
import os
import sys

from ejemplos_lienzo import abre, datos_del_ejemplo, dibuja, genera, temporal, termina

from orangecontrib.orange_gualbe_eqp import i18n
from orangecontrib.orange_gualbe_eqp.widgets import owearthquakecatalog

_VACIO = temporal()
owearthquakecatalog.cache_folder = lambda: _VACIO      # sin mirar lo que haya bajado el usuario
i18n.write_help_pref = lambda lang: None


def en_es(en, es):
    return en + "\n\n" + es


EJEMPLOS = [
    dict(
        fichero="1-from-catalogue-to-table.ows",
        titulo="Earthquake Prediction 1: from a catalogue to a table to learn from",
        descripcion="52 years of earthquakes around Hualien (Taiwan): see them, check them, "
                    "separate the aftershocks and prepare the table. / 52 años de sismos alrededor "
                    "de Hualien (Taiwán): verlos, revisarlos, separar las réplicas y preparar la "
                    "tabla.",
        nodos={
            "datos": ("OWFile", "hualien.csv", (110, 260), datos_del_ejemplo("hualien.csv")),
            "catalogo": ("OWEarthquakeCatalog", None, (290, 260), {"source": "data"}),
            "explorador": ("OWCatalogExplorer", None, (490, 130), {}),
            "calidad": ("OWCatalogQuality", None, (490, 260), {}),
            "replicas": ("OWDeclustering", None, (700, 130), {}),
            "indicadores": ("OWSeismicFeatures", None, (700, 330),
                            {"target": 6.0, "horizon": 30.0}),
            "tabla": ("OWTable", "Features", (910, 260), {}),
            "ahora": ("OWTable", "Current Situation", (910, 400), {}),
        },
        enlaces=[("datos", "Data", "catalogo", "Data"),
                 ("catalogo", "Catalog", "explorador", "Catalog"),
                 ("catalogo", "Catalog", "calidad", "Catalog"),
                 ("calidad", "Complete Catalog", "replicas", "Catalog"),
                 ("calidad", "Complete Catalog", "indicadores", "Catalog"),
                 ("indicadores", "Features", "tabla", "Data"),
                 ("indicadores", "Current Situation", "ahora", "Data")],
        notas=[(20, 330, 330, 190, en_es(
                    "The file has 2,129 earthquakes of M 4.5 or more, from the USGS. To download "
                    "others, open Earthquake Catalog, choose “Seismic service” and press "
                    "“Download”.",
                    "El fichero tiene 2.129 sismos de M 4,5 o mayor, del USGS. Para bajar otros, "
                    "abre Earthquake Catalog, elige «Servicio sísmico» y pulsa «Descargar».")),
               (380, 370, 270, 190, en_es(
                    "Below M 4.7 this catalogue misses earthquakes. Catalog Quality keeps the "
                    "1,359 above, and their b is close to 1, the usual value.",
                    "Por debajo de M 4,7 a este catálogo le faltan sismos. Catalog Quality deja "
                    "los 1.359 de arriba, y su b está cerca de 1, lo habitual.")),
               (600, 10, 420, 80, en_es(
                    "Declustering uses the future: good to study, not to forecast.",
                    "Declustering usa el futuro: sirve para estudiar, no para pronosticar.")),
               (690, 480, 400, 130, en_es(
                    "One row per earthquake, with what was known then. In 1 of every 5, another of "
                    "M ≥ 6 came within 30 days.",
                    "Una fila por sismo, con lo que se sabía entonces. En 1 de cada 5 vino otro de "
                    "M ≥ 6 antes de 30 días."))]),
    dict(
        fichero="2-why-random-testing-misleads.ows",
        titulo="Earthquake Prediction 2: why testing at random misleads",
        descripcion="The same model, tested by mixing past and future and tested as it would be "
                    "used. / El mismo modelo, probado mezclando pasado y futuro y probado como se "
                    "usaría.",
        nodos={
            "datos": ("OWFile", "hualien.csv", (90, 260), datos_del_ejemplo("hualien.csv")),
            "catalogo": ("OWEarthquakeCatalog", None, (240, 260), {"source": "data"}),
            "calidad": ("OWCatalogQuality", None, (390, 260), {}),
            "indicadores": ("OWSeismicFeatures", None, (560, 220),
                            {"target": 6.0, "horizon": 30.0}),
            "bosque": ("OWRandomForest", None, (560, 80),
                       {"n_estimators": 100, "use_random_state": True}),
            "azar": ("OWTestAndScore", "At random", (780, 80), {"n_folds": 2}),
            "tiempo": ("OWForecastEvaluation", None, (780, 380), {}),
        },
        enlaces=[("datos", "Data", "catalogo", "Data"),
                 ("catalogo", "Catalog", "calidad", "Catalog"),
                 ("calidad", "Complete Catalog", "indicadores", "Catalog"),
                 ("indicadores", "Features", "azar", "Data"),
                 ("bosque", "Learner", "azar", "Learner"),
                 ("indicadores", "Features", "tiempo", "Data"),
                 ("bosque", "Learner", "tiempo", "Learner"),
                 ("calidad", "Complete Catalog", "tiempo", "Catalog")],
        notas=[(870, 20, 330, 190, en_es(
                    "At random, the forest seems almost perfect: AUC 0.95. But consecutive rows "
                    "share the same earthquakes ahead: it has already seen the answer in the row "
                    "next to it.",
                    "Al azar, el bosque parece casi perfecto: AUC 0,95. Pero las filas seguidas "
                    "comparten los mismos sismos por venir: ya ha visto la respuesta en la fila de "
                    "al lado.")),
               (870, 310, 330, 210, en_es(
                    "Learning from the past and tested with the future, it drops to 0.62. ETAS, "
                    "that only knows about aftershocks, reaches 0.71. It cannot be told whether the "
                    "forest improves on the references.",
                    "Aprendiendo del pasado y probado con el futuro, se queda en 0,62. ETAS, que "
                    "solo sabe de réplicas, llega a 0,71. No se puede saber si el bosque mejora a "
                    "las referencias.")),
               (230, 440, 420, 150, en_es(
                    "Open Forecast Evaluation and look at the column “Improves?” and at the "
                    "intervals: with 20 blocks of time there is a lot of uncertainty.",
                    "Abre Forecast Evaluation y mira la columna «¿Mejora?» y los intervalos: con 20 "
                    "bloques de tiempo hay mucha incertidumbre."))]),
    dict(
        fichero="3-forecast-with-its-references.ows",
        titulo="Earthquake Prediction 3: a forecast, with what it is worth",
        descripcion="Compare a model with the references, keep the best and see the probability "
                    "for the next 30 days. / Comparar un modelo con las referencias, quedarse con "
                    "lo mejor y ver la probabilidad de los 30 días siguientes.",
        avisos=("The data end on", "The evaluation cannot tell"),
        nodos={
            "datos": ("OWFile", "hualien.csv", (80, 260), datos_del_ejemplo("hualien.csv")),
            "catalogo": ("OWEarthquakeCatalog", None, (220, 260), {"source": "data"}),
            "calidad": ("OWCatalogQuality", None, (360, 260), {}),
            "indicadores": ("OWSeismicFeatures", None, (510, 330),
                            {"target": 6.0, "horizon": 30.0, "rows": "step", "every": 7.0}),
            "logistica": ("OWLogisticRegression", None, (510, 460), {}),
            "etas": ("OWSeismicBaselines", "ETAS", (680, 180), {"kind": "etas"}),
            "tiempo": ("OWForecastEvaluation", None, (720, 330), {}),
            "ahora": ("OWEarthquakeForecast", None, (920, 260), {}),
        },
        enlaces=[("datos", "Data", "catalogo", "Data"),
                 ("catalogo", "Catalog", "calidad", "Catalog"),
                 ("calidad", "Complete Catalog", "indicadores", "Catalog"),
                 ("calidad", "Complete Catalog", "etas", "Catalog"),
                 ("indicadores", "Features", "etas", "Data"),
                 ("indicadores", "Features", "tiempo", "Data"),
                 ("calidad", "Complete Catalog", "tiempo", "Catalog"),
                 ("logistica", "Learner", "tiempo", "Learner"),
                 ("etas", "Learner", "tiempo", "Learner"),
                 ("etas", "Model", "ahora", "Model"),
                 ("indicadores", "Current Situation", "ahora", "Current Situation"),
                 ("tiempo", "Evaluation Results", "ahora", "Evaluation Results")],
        notas=[(20, 330, 400, 170, en_es(
                    "To forecast, better one row every 7 days than one per earthquake: the present "
                    "is any day, not just after an earthquake.",
                    "Para pronosticar, mejor una fila cada 7 días que una por sismo: el presente es "
                    "un día cualquiera, no justo después de un sismo.")),
               (620, 420, 380, 170, en_es(
                    "Here the logistic regression is worse than the four references. So the forecast "
                    "is made with one of them, ETAS, and not with it.",
                    "Aquí la regresión logística es peor que las cuatro referencias. Por eso el "
                    "pronóstico se hace con una de ellas, ETAS, y no con ella.")),
               (880, 40, 330, 190, en_es(
                    "11 % for 30 days, close to the 10 % of Poisson: nothing large had just happened. "
                    "The data end on 2024-12-26, and the widget warns that they are old.",
                    "11 % en 30 días, cerca del 10 % de Poisson: no acababa de pasar nada grande. Los datos "
                    "terminan el 2024-12-26, y el widget avisa de que son antiguos."))]),
]


def main():
    imagenes = sys.argv[sys.argv.index("--imagenes") + 1] if "--imagenes" in sys.argv else None
    for ejemplo in EJEMPLOS:
        ruta = genera(ejemplo)
        print(os.path.basename(ruta), os.path.getsize(ruta), "bytes")
        if imagenes:
            esquema, _, segundos = abre(ruta)
            dibuja(esquema, os.path.join(imagenes, ejemplo["fichero"][:-4] + ".png"))
            print(f"  abierto en {segundos:.1f} s")
    termina()


if __name__ == "__main__":
    main()
