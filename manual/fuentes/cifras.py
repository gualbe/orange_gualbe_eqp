# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Las cifras de los textos salen de cifras.json, que escribe ejercicios.py: ninguna se teclea.

En los textos, ``[[e3_mc]]`` es la cifra ``e3_mc``. Si falta, el manual no se genera.
"""
import json
import os
import re

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cifras.json"),
          encoding="utf-8") as _f:
    CIFRAS = json.load(_f)
usadas = set()


def _una(m):
    usadas.add(m.group(1))
    return CIFRAS[m.group(1)]


def pon(x):
    if isinstance(x, str):
        return re.sub(r"\[\[(\w+)\]\]", _una, x)
    return type(x)(pon(y) for y in x) if type(x) in (list, tuple) else x


class ConCifras:
    """Un Manual (o ManualWeb) al que se le escribe con [[cifras]]."""

    def __init__(self, m):
        self._m = m

    def __getattr__(self, nombre):
        f = getattr(self._m, nombre)
        return (lambda *a, **k: f(*pon(a), **{n: pon(v) for n, v in k.items()})) if callable(f) else f
