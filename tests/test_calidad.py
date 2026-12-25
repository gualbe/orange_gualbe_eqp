# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Lo que sobra en un catálogo: repetidos, tipos de magnitud y sucesos que no son terremotos."""
import numpy as np

from _util import DIA, T0, catalogo, check, fin
from orangecontrib.orange_gualbe_eqp.core import quality as q
from orangecontrib.orange_gualbe_eqp.core.catalog import Catalog

# el mismo sismo visto por dos redes, a 0,3 s y 4 km (así salía el de El Mayor-Cucapah de 2010)
c = Catalog([T0, T0 + .3, T0 + 40, T0 + 41, T0 + 42.5], [32.26, 32.29, 32.3, 33.9, 32.3],
            [-115.29, -115.30, -115.3, -118.7, -115.3], [7.2, 7.0, 4, 4, 4.5])
check(list(q.duplicates(c)) == [False, True, False, False, False],
      "se quita el repetido y se queda el mayor; ni 2,5 s después ni a 300 km")
check(list(q.duplicates(c, 3, 30)) == [False, True, True, False, False], "con 3 segundos, otro más")
trio = Catalog([T0, T0 + .5, T0 + 1], [0, 0, 0], [0, 0, 0], [5, 5, 5])
check(q.duplicates(trio).sum() == 2, "de tres iguales queda uno, también con la misma magnitud")
ids = Catalog([T0, T0 + DIA, T0 + 2 * DIA], [0, 0, 0], [0, 50, 90], [5, 5.1, 5], id=["a", "a", ""])
check(list(q.duplicates(ids)) == [True, False, False], "mismo identificador; sin él no se compara")
nan = Catalog([T0, T0 + .1], [0, 0], [179.99, -179.99], [np.nan, 4])
check(list(q.duplicates(nan)) == [True, False], "sin magnitud cede, también sobre el meridiano 180")
check(len(q.duplicates(c.subset(np.zeros(5, bool)))) == 0 and not q.duplicates(catalogo(1)).any(),
      "vacío y de un sismo")
check(q.duplicates(catalogo(5000)).sum() == 0, "sismos independientes: ninguno")
check([q.family(k) for k in ("mww", "Mwc", "mb_lg", "ml", "MLv", "Md", "mh", "", "Ms_20", "M", "lr")]
      == ["Mw", "Mw", "mb", "ML", "ML", "Md", "Mh", "", "Ms", "", "ML"], "escalas de magnitud")
check([q.is_earthquake(k) for k in ("earthquake", "", "Terremoto", "induced earthquake",
                                    "quarry blast", "explosion", "nuclear explosion", "ice quake")]
      == [True] * 4 + [False] * 4, "qué es un terremoto")
fin()
