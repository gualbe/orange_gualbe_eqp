#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
#
# Rehace el manual en PDF (manual/) y su versión web (docs/). Solo en macOS. Hace también el Word del
# que sale el PDF y con el que se compara la web: se queda en este equipo, no se sube.
#
#   manual/fuentes/generar.sh             con las capturas ya hechas: menos de un minuto
#   manual/fuentes/generar.sh --capturas  repite antes los ejercicios y las capturas: un minuto más.
#                                         Falla si alguna cifra ya no es la de cifras.json
#
# No descarga catálogos: usa los de manual/datos, que bajó datos.py. Con la primera ejecución instala
# en $TRABAJO unas bibliotecas de Python. Necesita Orange.app y LibreOffice. Las capturas van a
# $CAPTURAS, y lo demás, a $TRABAJO.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
ORANGE=/Applications/Orange.app/Contents/MacOS/python
CAPTURAS="${CAPTURAS:-$HOME/Library/Caches/orange_gualbe_eqp/manual}"
TRABAJO="${TRABAJO:-${TMPDIR:-/tmp}/manual_orange_gualbe_eqp}"
PY="$TRABAJO/venv/bin/python"
mkdir -p "$TRABAJO" "$CAPTURAS"

if [ ! -x "$PY" ]; then
    echo "Entorno de Python"
    python3 -m venv "$TRABAJO/venv"
fi
"$PY" -m pip -q --disable-pip-version-check install python-docx pypdf pillow docutils

if [ "${1:-}" = --capturas ]; then
    echo "Ejercicios y capturas (los registros, en $TRABAJO/capturas-*.log)"
    # En una pantalla que no es Retina las capturas saldrían a la mitad de resolución
    escala=$("$ORANGE" -c "from AnyQt.QtWidgets import QApplication as A; a = A([]); print(max(1, round(2 / a.primaryScreen().devicePixelRatio())))")
    export QT_SCALE_FACTOR=$escala OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
    fallo=0; tareas=()
    { "$ORANGE" ejercicios.py "$CAPTURAS" 1 2 4 11 && "$ORANGE" flujos.py "$CAPTURAS" &&
      QT_QPA_PLATFORM=cocoa "$ORANGE" ../../assets/generar_ejemplos.py --imagenes "$CAPTURAS"
    } > "$TRABAJO/capturas-1.log" 2>&1 < /dev/null & tareas+=($!)
    "$ORANGE" ejercicios.py "$CAPTURAS" 3 5 6 8 > "$TRABAJO/capturas-2.log" 2>&1 < /dev/null & tareas+=($!)
    "$ORANGE" ejercicios.py "$CAPTURAS" 7 9 10 > "$TRABAJO/capturas-3.log" 2>&1 < /dev/null & tareas+=($!)
    for t in "${tareas[@]}"; do wait "$t" || fallo=1; done
    if [ $fallo = 1 ]; then tail -n 8 "$TRABAJO"/capturas-*.log; exit 1; fi
fi

echo "Word y PDF"
"$PY" generar_manual.py "$CAPTURAS" ..
echo "Versión web"
"$PY" manual_web.py "$CAPTURAS" ../../docs
"$PY" web/comprobar.py ../../docs ../Manual_usuario_orange_gualbe_eqp.docx
