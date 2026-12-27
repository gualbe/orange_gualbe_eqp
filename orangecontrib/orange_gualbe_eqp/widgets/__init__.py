# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.

import os

from .._manuales import registra

NAME = "Earthquake Prediction"
DESCRIPTION = "Seismic catalogues, completeness, declustering and features to forecast " \
              "earthquakes."
ICON = "icons/category.svg"
BACKGROUND = "#4A7FC1"

# Ayuda nativa (F1 / "?"): HTML generado con Sphinx DENTRO del paquete
# (orangecontrib/orange_gualbe_eqp/_help/html) para que funcione igual instalado
# desde PyPI que en editable. Se calcula con __file__, no con el marcador
# {DEVELOP_ROOT} (no es fiable con instalaciones editables).
_HELP_DIR = os.path.normpath(
    os.path.join(os.path.dirname(__file__), "..", "_help", "html")
)

WIDGET_HELP_PATH = (
    (_HELP_DIR + os.sep, None),
)

# El manual de usuario, en Help → Add-on User Manuals
registra(NAME)
