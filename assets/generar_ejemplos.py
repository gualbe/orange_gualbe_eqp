# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.

"""Genera los workflows de ejemplo de Help → Example Workflows.

Uso, con el Python de Orange.app (la Orange más antigua que se use):
    python assets/generar_ejemplos.py [--imagenes CARPETA]

``--imagenes`` guarda además una captura del lienzo de cada uno (en macOS, con
``QT_QPA_PLATFORM=cocoa`` para que salga con la letra del sistema).

Cada add-on lleva al menos tres ejemplos, de menos a más, que entre todos usan todos sus
widgets (aquí, por ahora, uno: los demás llegan con los widgets de pronóstico). Los datos propios van junto a los .ows y se declaran en ``package-data``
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
