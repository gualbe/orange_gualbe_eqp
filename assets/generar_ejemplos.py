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

from ejemplos_lienzo import abre, datos_de_orange, dibuja, genera, termina

EJEMPLOS = [
    # Sustitúyelo, junto con el widget Ejemplo, por los ejemplos reales
    dict(
        fichero="1-ejemplo.ows",
        titulo="Earthquake Prediction 1: primer ejemplo",
        descripcion="El widget de la plantilla reenvía los datos de iris.",
        nodos={
            "datos": ("OWFile", None, (100, 200), datos_de_orange("iris.tab")),
            "ejemplo": ("OWEjemplo", None, (290, 200), {}),
            "tabla": ("OWTable", None, (480, 200), {}),
        },
        enlaces=[("datos", "Data", "ejemplo", "Data"),
                 ("ejemplo", "Data", "tabla", "Data")],
        notas=[(180, 60, 240, 70, "Abre Data Table: llegan las 150 flores.")]),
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
