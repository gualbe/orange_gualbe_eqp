# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Utilidades comunes de los tests (scripts sin pytest)."""
import atexit
import json
import os
import shutil
import sys
import tempfile
import warnings

warnings.filterwarnings("ignore")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def carpeta():
    """Carpeta temporal que se borra al terminar el test."""
    path = tempfile.mkdtemp(prefix="oge-test-")
    atexit.register(shutil.rmtree, path, True)
    return path


def _aislar():
    """Ajustes de los widgets e idioma en carpetas temporales (trampa 38 del hub)."""
    try:
        from orangewidget.settings import set_widget_settings_dir_components
        set_widget_settings_dir_components(carpeta(), "tests")
    except ImportError:
        pass
    base = carpeta()
    os.environ["XDG_CONFIG_HOME"] = base
    os.makedirs(os.path.join(base, "orange_gualbe_eqp"))
    with open(os.path.join(base, "orange_gualbe_eqp", "settings.json"), "w",
              encoding="utf-8") as f:
        json.dump({"language": "en"}, f)
    from orangecontrib.orange_gualbe_eqp import i18n
    i18n.write_help_pref = lambda lang: None


_aislar()
_state = {"fallos": 0, "ok": 0}


def check(ok, msg):
    print(("OK   " if ok else "FAIL ") + msg)
    _state["ok" if ok else "fallos"] += 1


def lanza(error, hacer, msg, texto=None):
    """Comprueba que ``hacer()`` lanza ``error`` (y que su mensaje contiene ``texto``)."""
    try:
        hacer()
    except error as e:
        check(texto is None or texto in str(e), msg + " [%s]" % str(e)[:90])
    except Exception as e:  # pylint: disable=broad-except
        check(False, "%s: lanzó %s: %s" % (msg, type(e).__name__, e))
    else:
        check(False, msg + ": no lanzó nada")


def fin():
    print("%d comprobaciones, %d fallos" % (_state["ok"] + _state["fallos"], _state["fallos"]))
    sys.exit(1 if _state["fallos"] else 0)


def parecido(a, b, msg, tol=1e-9):
    """``a`` y ``b`` iguales salvo ``tol``; los que faltan, en los mismos sitios."""
    import numpy as np
    a, b = np.asarray(a, float), np.asarray(b, float)
    ok = a.shape == b.shape and np.allclose(a, b, rtol=0, atol=tol, equal_nan=True)
    check(ok, msg if ok else "%s: %s frente a %s" % (msg, a.ravel()[:6], b.ravel()[:6]))


T0 = 946684800.0                 # 2000-01-01
DIA = 86400.0


def magnitudes(n, b=1.0, mc=3.0, paso=.1, semilla=0):
    """Gutenberg-Richter exacta, redondeada a ``paso`` y completa desde ``mc``."""
    import numpy as np
    rng = np.random.default_rng(semilla)
    m = mc - paso / 2 + rng.exponential(1 / (b * np.log(10)), n)
    return np.round(np.round(m / paso) * paso, 6) if paso else m


def catalogo(n=1000, dias=3650.0, semilla=0, b=1.0, mc=3.0, zona=(23, 25, 120, 123), **kw):
    """Sismos independientes: Poisson en el tiempo y uniformes en la zona."""
    import numpy as np
    from orangecontrib.orange_gualbe_eqp.core.catalog import Catalog
    rng = np.random.default_rng(semilla)
    s, no, w, e = zona
    datos = dict(depth=rng.uniform(0, 60, n), start=T0, end=T0 + dias * DIA)
    datos.update(kw)
    return Catalog(T0 + np.sort(rng.uniform(0, dias, n)) * DIA, rng.uniform(s, no, n),
                   rng.uniform(w, e, n), magnitudes(n, b, mc, semilla=semilla + 1), **datos)


def con_replicas(n=300, dias=3650.0, semilla=0, familias=12, por=40):
    """Catálogo con réplicas conocidas: devuelve (catálogo, si cada uno es réplica)."""
    import numpy as np
    from orangecontrib.orange_gualbe_eqp.core.catalog import Catalog
    rng = np.random.default_rng(semilla)
    base = catalogo(n, dias, semilla, zona=(20, 30, 115, 128))
    t, la, lo, m = base.time, base.lat, base.lon, np.minimum(base.mag, 5.0)
    hijo = np.zeros(n, bool)
    for i in range(familias):
        t0, y, x = T0 + rng.uniform(.05, .95) * dias * DIA, rng.uniform(21, 29), \
            rng.uniform(116, 127)
        # Omori: la mayoría en las primeras horas; a pocos kilómetros
        dt = .01 * (np.exp(rng.uniform(0, np.log(2000), por)) - 1) + 1e-3
        t = np.r_[t, t0, t0 + dt * DIA]
        la = np.r_[la, y, y + rng.normal(0, .03, por)]
        lo = np.r_[lo, x, x + rng.normal(0, .03, por)]
        m = np.r_[m, 6.5, np.minimum(magnitudes(por, semilla=100 + i), 5.5)]
        hijo = np.r_[hijo, False, np.ones(por, bool)]
    orden = np.argsort(t, kind="stable")
    return Catalog(t, la, lo, m, start=base.start, end=base.end), hijo[orden]
