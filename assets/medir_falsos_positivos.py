# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Cuántas veces dice Forecast Evaluation que un modelo mejora cuando no puede mejorar.

    python assets/medir_falsos_positivos.py parte repeticiones carpeta      (cada parte, un proceso)
    python assets/medir_falsos_positivos.py resumen carpeta                 (escribe tests/datos)

Cada repetición simula con ETAS dos series de 11 a 15 años con réplicas. La clase sale de una y los
indicadores de la otra: tienen la misma memoria, pero ninguna relación. Se evalúan una regresión
logística, un bosque aleatorio y un modelo tímido que siempre dice «casi imposible», que acierta mucho
mientras no pasa nada. Además, dos pronósticos igual de buenos, cada uno con su error lento, y, para
ver que la prueba también reconoce lo bueno, uno que sabe parte de la respuesta.
"""
import collections
import glob
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "tests"))

import _util  # noqa: E402,F401  (aísla ajustes e idioma)
import numpy as np  # noqa: E402

from Orange.classification import LogisticRegressionLearner, RandomForestLearner  # noqa: E402

from _simula import catalogo_etas  # noqa: E402
from orangecontrib.orange_gualbe_eqp.core import baselines, evaluation, features  # noqa: E402

#: (magnitud objetivo, plazo, días de la serie, fondo al día, réplicas por sismo); las partes impares
#: usan el primero y las pares el segundo
ESCENARIOS = ((5.0, 20, 5500, .15, .6), (4.5, 10, 4000, .12, .8))
MODELOS = ("logistic regression", "random forest", "timid")


def timido(rows):
    """Como un ``Learner``: para el evaluador, un modelo cualquiera."""
    model = baselines.FrequencyLearner()(rows)
    model.p = .002
    return model


timido.name = "timid"


def repite(semilla, escenario):
    objetivo, plazo, dias, fondo, rama = escenario
    cada = (0.0, 7.0)[semilla % 2]
    rng = np.random.default_rng(semilla)
    real, ajena = (catalogo_etas(2 * semilla + j, dias=dias, mu=fondo, rama=rama, alpha=.8)
                   for j in (0, 1))
    p = features.Params(3.0, objetivo, plazo, n=30, every=cada)
    datos, otros = (features.tables(c, p, features.compute(c, p))[0] for c in (real, ajena))
    filas = np.linspace(0, len(otros) - 1, len(datos)).astype(int)
    datos = datos.copy()
    with datos.unlocked(datos.X):
        datos.X[:] = otros.X[filas]
    e = evaluation.evaluate(datos, [
        LogisticRegressionLearner(),
        RandomForestLearner(n_estimators=50, min_samples_leaf=20, random_state=0), timido],
        real, resamples=0)
    por = {s.name: s for s in e.methods}
    out = dict(cada=cada)
    for m in MODELOS:
        out[m] = por[m].verdict()
        sin = [d.verdict for n, d in por[m].against.items() if n != "ETAS"]
        out[m + " sin ETAS"] = "better" if set(sin) == {"better"} else "few" if "few" in sin else "no"
    if "ETAS" in por:
        base = np.clip(por["ETAS"].p, 1e-4, 1 - 1e-4)
        nudos = np.linspace(e.time.min(), e.time.max(), 12)

        def gemelo():
            error = np.interp(e.time, nudos, rng.normal(0, .7, 12))
            return 1 / (1 + np.exp(-(np.log(base / (1 - base)) + error)))
        out["dos igual de buenos"] = evaluation.compare(gemelo(), gemelo(), e.y, e.block).verdict
    sabe = [evaluation.compare(.05 + .35 * e.y, s.p, e.y, e.block).verdict for s in e.methods
            if s.kind == "reference"]
    out["sabe algo"] = "better" if set(sabe) == {"better"} else "few" if "few" in sabe else "unknown"
    return out


def resume(carpeta):
    todo = [r for f in glob.glob(os.path.join(carpeta, "falsos_*.json"))
            for r in json.load(open(f, encoding="utf-8"))]
    out = dict(repeticiones=len(todo), confianza=evaluation.CONFIDENCE)
    for k in [m + s for m in MODELOS for s in ("", " sin ETAS")] + ["dos igual de buenos", "sabe algo"]:
        out[k] = dict(sorted(collections.Counter(r[k] for r in todo if k in r).items()))
    with open(os.path.join(RAIZ, "tests", "datos", "falsos_positivos.json"), "w",
              encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    if sys.argv[1] == "resumen":
        resume(sys.argv[2])
    else:
        parte, n, carpeta = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
        with open(os.path.join(carpeta, "falsos_%d.json" % parte), "w", encoding="utf-8") as fh:
            json.dump([repite(100000 * parte + i, ESCENARIOS[1 - parte % 2]) for i in range(n)], fh)
