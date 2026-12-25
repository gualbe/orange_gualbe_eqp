# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Evaluación por cortes en el tiempo: medidas contra otras cuentas, y nada mira el futuro."""
import json
import math
import os

import numpy as np

from _util import DIA, T0, catalogo, check, fin, lanza, parecido
from _simula import catalogo_etas

from Orange.classification import LogisticRegressionLearner, MajorityLearner, RandomForestLearner
from Orange.evaluation import AUC, CA
from orangecontrib.orange_gualbe_eqp.core import baselines as bl
from orangecontrib.orange_gualbe_eqp.core import evaluation as ev
from orangecontrib.orange_gualbe_eqp.core import features as ft
from orangecontrib.orange_gualbe_eqp.core.cancel import Cancelled
from orangecontrib.orange_gualbe_eqp.i18n import LocalizedError

# - medidas -
from sklearn.metrics import average_precision_score, roc_auc_score  # noqa: E402
rng = np.random.default_rng(0)
bien = True
for i in range(40):
    n = int(rng.integers(10, 300))
    y = (rng.random(n) < .3).astype(float)
    y[:2] = 0, 1
    p = np.round(rng.random(n) + .3 * y, int(rng.integers(1, 4)))          # con empates
    a, ap = ev.ranking(p, y)
    veces = rng.integers(0, 4, n)
    veces[:2] = 1
    aw, apw = ev.ranking(p, y, veces[None].astype(float))
    k = np.repeat(np.arange(n), veces)
    bien &= abs(a - roc_auc_score(y, p)) < 1e-12 and abs(ap - average_precision_score(y, p)) < 1e-12 \
        and abs(aw[0] - roc_auc_score(y[k], p[k])) < 1e-12 and abs(apw[0] - average_precision_score(y[k], p[k])) < 1e-12
    alerta = p > .5
    tp, fp = (alerta & (y == 1)).sum(), (alerta & (y == 0)).sum()
    r, g = ev.decisions(alerta, y)
    bien &= abs(r - (tp / y.sum() - fp / (n - y.sum()))) < 1e-12
    bien &= not alerta.any() or abs(g - tp / alerta.sum() / y.mean()) < 1e-12
check(bien, "AUC, precisión media, R y ganancia, como scikit-learn y a mano, también remuestreadas")
check(all(np.isnan(ev.ranking(np.array([.1, .2]), np.zeros(2)))) and np.isnan(ev.decisions(np.zeros(3, bool), np.array([0, 1, 1.]))[1]),
      "sin las dos clases, o sin avisos, falta: no es 0")

p, y, w = np.array([.9, .5, .5, .1]), np.array([1, 0, 1, 0.]), np.array([1, 2, 3, 4.])
tau, nu = ev.molchan(p, y, w)
parecido(tau, [0, .1, .6, 1], "Molchan: tiempo en aviso")
parecido(nu, [1, .75, 0, 0], "Molchan: fallos")
t = np.array([0, 1, 5, 10, 12.]) * DIA
parecido(ev.durations(t, [(0, 8 * DIA), (10 * DIA, 15 * DIA)]), [1, 4, 3, 2, 3], "cada fila vale hasta la siguiente de su corte")

# - cortes -
tiempo = np.arange(0, 1000, 5) * DIA
clase = (np.arange(200) % 7 == 0).astype(float)
partes, saltados = ev.cuts(tiempo, clase, 30, 5, .5)
check(len(partes) == 5 and not saltados and np.array_equal(np.concatenate([q.test for q in partes]), np.flatnonzero(tiempo >= tiempo.max() / 2)),
      "los cortes cubren la segunda mitad, sin repetir")
check(all(tiempo[q.train].max() + 30 * DIA <= tiempo[q.test].min() for q in partes)
      and all(len(a.train) < len(b.train) for a, b in zip(partes, partes[1:])),
      "cada entrenamiento acaba un plazo antes de su prueba, y crece")
sin = clase.copy()
sin[:130] = 0
check(ev.cuts(tiempo, sin, 30, 5, .5)[1] == 2, "se saltan los cortes sin ningún Sí del que aprender")

# - la diferencia con una referencia, a mano -
bloque = np.repeat(np.arange(10), 20)
y = (rng.random(200) < .3).astype(float)
p, q = np.clip(.3 + .3 * (y - .3) + rng.normal(0, .1, 200), 0, 1), np.full(200, .3)
d = ev.compare(p, q, y, bloque)
dif = ((q - y) ** 2 - (p - y) ** 2).reshape(10, 20).mean(1)
from scipy import stats  # noqa: E402
tt, se, g = stats.t.ppf(.975, 9), dif.std(ddof=1) / math.sqrt(10), stats.skew(dif)
# Hall (1992): T + g (T²/3 + 1/6)/√n + g² T³/(27 n) sigue la t; se resuelve por bisección
from scipy.optimize import brentq  # noqa: E402
hall = lambda q: brentq(lambda v: v + g * (v * v / 3 + 1 / 6) / math.sqrt(10) + g * g * v ** 3 / 270 - q, -60, 60)
parecido([d.value, d.low, d.high], [dif.mean(), dif.mean() - se * max(tt, hall(tt)), dif.mean() + se * max(tt, -hall(-tt))],
         "t de Student sobre las medias por bloque, corregida por asimetría")
check(d.verdict == ev.BETTER and ev.compare(q, p, y, bloque).verdict == ev.WORSE and ev.compare(q, q, y, bloque).verdict == ev.UNKNOWN,
      "mejor, peor, y lo mismo no se sabe")
check(ev.compare(p, q, y, bloque // 2).verdict == ev.FEW, "con 5 bloques no se puede decir nada")
b = ev.blocks(np.arange(0, 3650, 3) * DIA, 30)
check(b.max() + 1 == 20 and ev.blocks(np.arange(0, 600, 3) * DIA, 30).max() + 1 == 9, "bloques de al menos dos plazos, 20 como mucho")

# - evaluación entera -
cat = catalogo_etas(11, dias=6000, mu=.2)
P = ft.Params(3.0, 5.0, 20, n=30)
datos, ahora = ft.tables(cat, P, ft.compute(cat, P))


def adivino(filas):
    """Hace trampa: para comprobar que lo que mejora se reconoce."""
    modelo = bl.FrequencyLearner()(filas)
    modelo.chance = lambda f: .02 + .9 * np.nan_to_num(np.asarray(f.Y, float))
    return modelo


adivino.name = "cheat"
rf = RandomForestLearner(n_estimators=30, random_state=0)
e = ev.evaluate(datos, [rf, adivino, bl.EtasLearner(cat)], cat)
nombres = [s.name for s in e.methods]
check(nombres == ["Usual frequency", "Poisson", "Recent activity", "random forest", "cheat", "ETAS"], "referencias siempre, y ETAS una vez: %s" % nombres)
por = {s.name: s for s in e.methods}
check(por["cheat"].verdict() == ev.BETTER and set(por["cheat"].against) == {"Usual frequency", "Poisson", "Recent activity", "ETAS"},
      "lo que de verdad mejora, se dice")
check(por["random forest"].verdict() in (ev.UNKNOWN, ev.WORSE) and "ETAS" not in por["ETAS"].against, "y un modelo cualquiera no")
s = por["random forest"]
parecido(s.values["brier"][0], ((s.p - e.y) ** 2).mean(), "Brier")
check(all(lo <= v <= hi for v, lo, hi in (s.values[k] for k in ev.MEASURES)), "cada medida, dentro de su intervalo")
for q, i in zip(e.parts, range(9)):
    if i in (0, 4):
        parecido(s.p[e.fold == i], rf(e.data[q.train])(e.data[q.test], 1)[:, 1], "corte %d: igual que entrenar a mano" % (i + 1))
r = e.results
parecido(AUC(r), [ev.ranking(x.p, e.y)[0] for x in e.methods], "Orange calcula la misma AUC con los resultados")
check(len(CA(r)) == 6 and r.learner_names == nombres and len(r.folds) == 5 and np.array_equal(r.data.Y[r.row_indices], r.actual),
      "los resultados sirven en Orange")
info = getattr(r, ev.KEY)
check(set(info["models"]) == {"Usual frequency", "Poisson", "Recent activity", "ETAS"}, "van las referencias ajustadas con todo")

# - cambiar el futuro no cambia lo anterior, y barajar no cambia nada -
corte = e.parts[2].end
tiempos = np.asarray(datos.metas[:, 0], float)
trozo = datos.copy()
tarde = tiempos > corte
with trozo.unlocked():
    trozo.X[tarde] = rng.normal(size=trozo.X[tarde].shape)
    trozo.Y[tarde] = 1 - trozo.Y[tarde]
raro = cat.subset(np.arange(len(cat)))
raro.mag = np.where(raro.time > corte, 3.0, raro.mag)
e2 = ev.evaluate(trozo, [rf], raro)
antes = e.fold <= 2
antes &= e.time + 20 * DIA <= corte
check(all(np.array_equal(next(x for x in e2.methods if x.name == n).p[antes], por[n].p[antes])
          for n in nombres if n != "cheat"), "cambiar el futuro no cambia ninguna probabilidad anterior")
e3 = ev.evaluate(datos[rng.permutation(len(datos))], [], cat)
check(all(np.allclose(next(x for x in e3.methods if x.name == n).p, por[n].p) for n in ("Poisson", "ETAS")), "ni el orden de las filas")

# - sin catálogo, fallos y paradas -
e = ev.evaluate(datos, [MajorityLearner(), LogisticRegressionLearner()])
check([s.name for s in e.methods][:3] == ["Usual frequency", "Poisson", "Recent activity"] and not e.failures, "sin catálogo, tres referencias")


def roto(_):
    raise RuntimeError("se rompe")


roto.name = "broken"
e = ev.evaluate(datos, [roto, bl.EtasLearner()])
check([f[0] for f in e.failures] == ["broken", "ETAS"] and len(e.methods) == 3, "si uno falla, los demás siguen y se dice")
lanza(Cancelled, lambda: ev.evaluate(datos, [rf], cat, should_stop=lambda: True), "se puede parar")
lanza(LocalizedError, lambda: ev.evaluate(datos[:40]), "con pocas filas, lo dice")
nunca = datos.copy()
with nunca.unlocked():
    nunca.Y[:] = 0
lanza(LocalizedError, lambda: ev.evaluate(nunca), "sin ningún Sí, lo dice", "past to learn")
poco = catalogo(400)
pp = ft.Params(3.0, 4.5, 200, n=20)
e = ev.evaluate(ft.tables(poco, pp, ft.compute(poco, pp))[0], [LogisticRegressionLearner()])
check(e.methods[-1].verdict() == ev.FEW and np.isnan(e.methods[-1].values["auc"][1]), "con pocos plazos distintos, no se puede saber")

# - lo que pasó con valores parecidos -
p, y = np.linspace(0, 1, 1000), (np.arange(1000) % 2).astype(float)
n, a, b, f, k = ev.similar(p, y, np.arange(1000) // 50, .5)
check(n == 100 and abs((a + b) / 2 - .5) < .002 and f == .5 and k in (2, 3), "las cien filas más parecidas")
check(ev.similar(p * .3, y, np.zeros(1000), .5) is None, "si nunca dio un valor así, no hay con qué comparar")

# - BLAS en un solo procesador mientras se evalúa, y como estaba al acabar -
from threadpoolctl import threadpool_info  # noqa: E402
from orangecontrib.orange_gualbe_eqp.core.arrays import one_thread  # noqa: E402
hilos = lambda: [x["num_threads"] for x in threadpool_info() if x["user_api"] == "blas"]
antes_ = hilos()
uno, otro_ = one_thread(), one_thread()
uno.__enter__()
otro_.__enter__()
uno.__exit__()
dentro = hilos()
otro_.__exit__()
# Orange-Gualbe.app usa Accelerate, que no se puede limitar así ni lo necesita: allí la lista está vacía
check(all(x == 1 for x in dentro) and len(dentro) == len(antes_) and hilos() == antes_,
      "BLAS, a uno mientras quede alguien evaluando y luego como estaba %s" % antes_)

# - falsos «mejora»: la medida grande, guardada, y una pequeña aquí -
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "falsos_positivos.json"), encoding="utf-8") as f:
    medido = json.load(f)
n = medido["repeticiones"]
peor = max(v.get("better", 0) for k, v in medido.items() if isinstance(v, dict) and k != "sabe algo")
check(medido["sabe algo"]["better"] / n > .5, "y el que sabe algo se reconoce en el %.0f %%" % (100 * medido["sabe algo"]["better"] / n))
check(n >= 200 and peor / n <= 1 - medido["confianza"], "en %d series sin relación, como mucho %d falsos «mejora»" % (n, peor))
falsos = 0
for i in range(12):
    c = catalogo_etas(500 + i, dias=5000, mu=.15)
    d = ft.tables(c, P, ft.compute(c, P))[0]
    with d.unlocked():
        d.X[:] = rng.normal(size=d.X.shape)
    falsos += sum(s.verdict() == ev.BETTER for s in ev.evaluate(d, [LogisticRegressionLearner()], c, resamples=0).methods if s.kind == "model")
check(falsos <= 1, "y aquí, %d de 12" % falsos)
fin()
