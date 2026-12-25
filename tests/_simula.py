# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Catálogos ETAS simulados por ramificación: cada sismo tiene sus réplicas, y estas las suyas."""
import numpy as np

from _util import DIA, T0


def _omori(rng, n, c, p):
    return c * (rng.random(n) ** (1 / (1 - p)) - 1)              # p > 1: función inversa


def descendencia(rng, t, m, k, alpha, c, p, b, mref, hasta, techo=9.0):
    """Fechas y magnitudes de toda la descendencia de unos sismos, hasta un instante."""
    ts, ms = [np.zeros(0)], [np.zeros(0)]
    total = k * c ** (1 - p) / (p - 1)
    while len(t):
        n = rng.poisson(total * 10 ** (alpha * (m - mref)))
        t = np.repeat(t, n) + _omori(rng, n.sum(), c, p)
        t = t[t <= hasta]
        m = np.minimum(mref + rng.exponential(1 / (b * np.log(10)), len(t)), techo)
        ts.append(t)
        ms.append(m)
    return np.concatenate(ts), np.concatenate(ms)


def etas(rng, dias, mu=.2, rama=.6, alpha=.8, c=.01, p=1.2, b=1.0, mref=3.0, antes=1000,
         techo=9.0):
    """``(días, magnitudes)`` en orden, desde el día 0; ``rama`` es el número medio de réplicas."""
    k = rama * (b - alpha) / b * (p - 1) * c ** (p - 1)
    n = rng.poisson(mu * (dias + antes))
    t = rng.uniform(-antes, dias, n)
    m = np.minimum(mref + rng.exponential(1 / (b * np.log(10)), n), techo)
    t2, m2 = descendencia(rng, t, m, k, alpha, c, p, b, mref, dias, techo)
    t, m = np.r_[t, t2], np.r_[m, m2]
    orden = np.argsort(t)
    t, m = t[orden], m[orden]
    return t[t >= 0], m[t >= 0]


def catalogo_etas(semilla, dias=3650, **kw):
    """Lo mismo como ``Catalog``, con magnitudes redondeadas a 0,1 y epicentros en Taiwán."""
    from orangecontrib.orange_gualbe_eqp.core.catalog import Catalog
    rng = np.random.default_rng(semilla)
    mref = kw.pop("mref", 3.0)
    t, m = etas(rng, dias, mref=mref - .05, **kw)
    n = len(t)
    return Catalog(T0 + t * DIA, rng.uniform(23, 25, n), rng.uniform(120, 123, n), np.round(m, 1),
                   depth=rng.uniform(0, 60, n), start=T0, end=T0 + dias * DIA)
