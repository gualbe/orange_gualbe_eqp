# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Todos los textos están en inglés y en español."""
from _util import check, fin

import re

from _claves_i18n import claves
from orangecontrib.orange_gualbe_eqp import i18n
from orangecontrib.orange_gualbe_eqp.core import fdsn

usadas = claves()
check(len(usadas) > 200, "%d textos" % len(usadas))
for k, f in usadas.items():
    es = i18n.ES.get(k)
    huecos = [len(re.findall("{}", x or "")) for x in (k, es)]
    if es is None or huecos[0] != huecos[1]:
        check(False, "%s: %r" % (f, k))
sobran = set(i18n.ES) - set(usadas)
check(not sobran, "sin traducciones de más %s" % sorted(sobran))
raras = [k for k, v in i18n.ES.items() if k.count("<b>") != v.count("<b>")
         or k.count("</b>") != v.count("</b>") or k.endswith(".") != v.endswith(".")
         or k.endswith("…") != v.endswith("…") or k.endswith(":") != v.endswith(":")]
check(not raras, "mismas marcas y puntuación %s" % raras)
check(set(i18n.ONE) <= set(usadas), "los singulares son de textos que se usan")
check(all(set(s.about) == {"en", "es"} for s in fdsn.SERVICES.values()), "servicios en los dos idiomas")
i18n.set_language("es", persist=False)
e = i18n.LocalizedError("The file {} does not exist.", "x")
check(str(e) == "The file x does not exist." and e.text() == "El fichero x no existe.",
      "el mismo error en los dos idiomas")
check(i18n.say("{} earthquakes have no magnitude.", 1) == "1 sismo no tiene magnitud.", "singular")
fin()
