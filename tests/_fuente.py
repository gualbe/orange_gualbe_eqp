# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Widget de los tests que envía siempre el mismo catálogo."""
from _util import con_replicas

from Orange.data import Table
from Orange.widgets.widget import Output, OWWidget

from orangecontrib.orange_gualbe_eqp.core.catalog import to_table

__package__ = "orangecontrib.orange_gualbe_eqp.widgets"     # de aquí saca Orange el icono


class OWFuente(OWWidget):
    name = "Fuente"
    icon = "icons/category.svg"

    class Outputs:
        data = Output("Data", Table)

    want_main_area = False

    def __init__(self):
        super().__init__()
        self.Outputs.data.send(to_table(con_replicas(1500)[0]))
