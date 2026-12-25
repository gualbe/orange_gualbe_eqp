# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Evaluar pronósticos como se van a usar: aprender del pasado y probar con lo que vino después.

El periodo de prueba se parte en cortes seguidos. Para cada uno se entrena con todas las filas cuyo
plazo había terminado cuando empieza, y se pronostican las suyas. Nada de lo que se elige mira el
periodo de prueba: el umbral de cada corte es la frecuencia de Sí en su entrenamiento (con
probabilidades bien calibradas es el que hace máxima la R), y no se escoge ninguna referencia: hay que
mejorarlas todas.

Las filas seguidas no son independientes: comparten plazo y réplicas. La incertidumbre sale de
bloques de tiempo largos. La de cada medida, remuestreando bloques; la de la diferencia con una
referencia, de la t de Student con las sumas por bloque, corregida por su asimetría.

Referencias
    Hanssen y Kuipers (1965), Meded. Verh. 81, KNMI: R = aciertos − falsas alarmas.
    Aki (1981), en Earthquake Prediction, AGU, 566-574: ganancia de probabilidad.
    Molchan (1991), Tectonophysics 193, 267-276; Zechar y Jordan (2008), GJI 172, 715-724:
        diagrama de Molchan.
    Brier (1950), Mon. Weather Rev. 78, 1-3.
    Künsch (1989), Ann. Stat. 17, 1217-1241; Ibragimov y Müller (2010), J. Bus. Econ. Stat. 28,
        453-468: inferencia con bloques y pocos grupos.
    Hall (1992), J. R. Stat. Soc. B 54, 221-228: intervalos de una media con datos asimétricos.
"""
import copy
import math

import numpy as np

from Orange.base import Model
from Orange.evaluation import Results

from ..i18n import LocalizedError, LocalizedMessage
from .arrays import dot, one_thread
from .baselines import BaselineLearner, Task, references, row_times
from .cancel import Cancelled, check
from .catalog import DAY

KEY = "earthquake_evaluation"
MEASURES = ("auc", "ap", "brier", "r", "gain")
CONFIDENCE = .95
MIN_TRAIN, MIN_BLOCKS, MAX_BLOCKS = 30, 8, 20
BETTER, WORSE, UNKNOWN, FEW = "better", "worse", "unknown", "few"


class Cut:
    def __init__(self, train, test, start, end):
        self.train, self.test, self.start, self.end = train, test, start, end


def cuts(time, y, horizon, count, first):
    """``(cortes, saltados)``. ``horizon`` en días; ``first``, la parte del periodo que solo sirve
    para aprender. Se salta el corte cuyo entrenamiento no tenga de qué aprender."""
    low, high = time.min(), time.max()
    edges = np.linspace(low + first * (high - low), high, count + 1)
    out, skipped = [], 0
    for i, (a, b) in enumerate(zip(edges[:-1], edges[1:])):
        train = np.flatnonzero(time <= a - horizon * DAY)
        test = np.flatnonzero((time >= a) & ((time < b) | (i == count - 1)))
        if not len(test):
            continue
        if len(train) < MIN_TRAIN or len(np.unique(y[train])) < 2:
            skipped += 1
            continue
        out.append(Cut(train, test, a, b))
    return out, skipped


# -- medidas --------------------------------------------------------------------------------
# ``weight`` es cuántas veces cuenta cada fila; al remuestrear bloques, cuántas salió el suyo

def _ranked(p, y, weight):
    """Sumas de Sí y de No al bajar el umbral, una por valor distinto de p."""
    order = np.argsort(-p, kind="stable")
    last = np.r_[np.diff(p[order]) != 0, True]
    w = np.atleast_2d(weight)[:, order]
    yes = np.cumsum(w * y[order], 1)[:, last]
    return yes, np.cumsum(w, 1)[:, last] - yes


def ranking(p, y, weight=None):
    """``(AUC, precisión media)``, una por fila de ``weight``; faltan si no hay de las dos clases."""
    one = weight is None
    yes, no = _ranked(p, y, np.ones(len(p)) if one else weight)
    ty, tn = yes[:, -1:], no[:, -1:]
    y0, n0 = (np.concatenate([np.zeros((len(v), 1)), v], 1) for v in (yes, no))
    with np.errstate(divide="ignore", invalid="ignore"):
        auc = (np.diff(n0) * (y0[:, 1:] + y0[:, :-1]) / 2).sum(1) / (ty * tn)[:, 0]
        precision = np.where(yes + no > 0, yes / np.where(yes + no > 0, yes + no, 1), 0)
        ap = (np.diff(y0) * precision).sum(1) / ty[:, 0]
    bad = (ty * tn)[:, 0] <= 0
    auc[bad] = ap[bad] = np.nan
    return (float(auc[0]), float(ap[0])) if one else (auc, ap)


def decisions(alert, y, weight=None):
    """``(R, ganancia)``: aciertos menos falsas alarmas, y frecuencia de Sí al avisar entre la de
    siempre."""
    one = weight is None
    w = np.ones((1, len(y))) if one else weight
    a = alert.astype(float)
    yes, total, on, hit = dot(w, y), w.sum(1), dot(w, a), dot(w, a * y)
    with np.errstate(divide="ignore", invalid="ignore"):
        r = hit / yes - (on - hit) / (total - yes)
        gain = (hit / on) / (yes / total)
    r[(yes <= 0) | (yes >= total)] = np.nan
    gain[(on <= 0) | (yes <= 0)] = np.nan
    return (float(r[0]), float(gain[0])) if one else (r, gain)


def molchan(p, y, duration):
    """``(tiempo en aviso, fallos)`` al bajar el umbral, contando tiempo y no filas: cada fila vale
    hasta la siguiente. Empieza en (0, 1) y acaba en (1, 0)."""
    yes, no = _ranked(p, y, duration)
    total, target = yes[0] + no[0], yes[0]
    if not len(p) or total[-1] <= 0 or target[-1] <= 0:
        return np.array([0.0, 1.0]), np.array([1.0, 0.0])
    return np.r_[0, total / total[-1]], np.r_[1, 1 - target / target[-1]]


def durations(time, parts):
    """Días que vale cada fila de prueba: hasta la siguiente, dentro de su corte y sin cruzar un
    hueco sin observar."""
    out = np.zeros(len(time))
    for a, b in parts:
        k = np.flatnonzero((time >= a) & (time <= b))
        k = k[np.argsort(time[k], kind="stable")]
        if len(k):
            out[k] = np.diff(np.r_[time[k], b]) / DAY
    return np.maximum(out, 0)


# -- bloques --------------------------------------------------------------------------------

def blocks(time, horizon):
    """Número de bloque de cada fila: tramos iguales de tiempo, de al menos dos plazos."""
    low, high = time.min(), time.max()
    count = int(np.clip((high - low) / DAY // (2 * horizon), 1, MAX_BLOCKS))
    at = np.minimum(((time - low) / max(high - low, 1) * count).astype(int), count - 1)
    return np.unique(at, return_inverse=True)[1].reshape(-1)


class Difference:
    """Lo que una referencia yerra más que el modelo (positivo: gana el modelo), por fila."""

    def __init__(self, value, low, high, verdict, count):
        self.value, self.low, self.high = value, low, high
        self.verdict, self.count = verdict, count


def compare(p, reference, y, block):
    """Diferencia de Brier entre una referencia y un modelo, con su intervalo por bloques."""
    from scipy import stats
    d = (reference - y) ** 2 - (p - y) ** 2
    value = float(d.mean())
    count = int(block.max()) + 1
    n = np.bincount(block, minlength=count).astype(float)
    some_yes = len(np.unique(block[y > 0])) if (y > 0).any() else 0
    if count < MIN_BLOCKS or some_yes < 3 or not (y == 0).any():
        return Difference(value, np.nan, np.nan, FEW, count)
    rest = np.bincount(block, d, count) - value * n
    se = math.sqrt(count / (count - 1) * (rest ** 2).sum()) / n.sum()
    if se <= 1e-15:
        return Difference(value, value, value, UNKNOWN, count)
    # si unos pocos bloques llevan casi todas las filas, cuentan como pocos
    free = max(min(n.sum() ** 2 / (n ** 2).sum(), count) - 1, 1)
    t = stats.t.ppf((1 + CONFIDENCE) / 2, free)
    # los terremotos son pocos y pesan mucho: la t sola se fía demasiado del lado de la cola. Se
    # toma, en cada lado, el límite más prudente de la t y de la corrección de Hall por asimetría
    skew = (rest ** 3).mean() / (rest ** 2).mean() ** 1.5
    low = value - se * max(t, _hall(t, skew, count))
    high = value + se * max(t, -_hall(-t, skew, count))
    return Difference(value, low, high, BETTER if low > 0 else WORSE if high < 0 else UNKNOWN,
                      count)


def _hall(t, skew, n):
    """El límite ``t`` corregido por la asimetría (transformación cúbica de Hall, 1992)."""
    if abs(skew) < 1e-6:
        return t
    inside = 1 + skew * (t / math.sqrt(n) - skew / (6 * n))
    return 3 * math.sqrt(n) / skew * (math.copysign(abs(inside) ** (1 / 3), inside) - 1)


# -- evaluación -----------------------------------------------------------------------------

class Scores:
    """Medidas de un método y su intervalo: ``{medida: (valor, desde, hasta)}``."""

    def __init__(self, name, p, kind):
        self.name, self.p, self.kind = name, p, kind
        self.values = {}
        self.against = {}                          # nombre de la referencia -> Difference

    def verdict(self):
        """Mejora solo si mejora a todas; es peor si pierde con alguna."""
        found = [d.verdict for d in self.against.values()]
        if not found or FEW in found:
            return FEW
        if all(v == BETTER for v in found):
            return BETTER
        return WORSE if WORSE in found else UNKNOWN


class Evaluation:
    pass


def measure(p, y, alert, block, draws):
    """``{medida: (valor, desde, hasta)}`` con el remuestreo de bloques ya sorteado."""
    err = (p - y) ** 2
    auc, ap = ranking(p, y)
    r, gain = decisions(alert, y)
    point = dict(auc=auc, ap=ap, brier=float(err.mean()), r=r, gain=gain)
    many = {k: [] for k in MEASURES}
    for i in range(0, len(draws), 50):
        w = draws[i:i + 50][:, block].astype(float)
        a, b = ranking(p, y, w)
        c, d = decisions(alert, y, w)
        for k, v in zip(MEASURES, (a, b, dot(w, err) / w.sum(1), c, d)):
            many[k].append(v)
    out = {}
    for k in MEASURES:
        v = np.concatenate(many[k]) if many[k] else np.zeros(0)
        v = v[np.isfinite(v)]
        low, high = np.quantile(v, [(1 - CONFIDENCE) / 2, (1 + CONFIDENCE) / 2]) \
            if len(v) >= .8 * max(len(draws), 1) and len(draws) else (np.nan, np.nan)
        out[k] = point[k], float(low), float(high)
    return out


def probabilities(model, rows):
    """Probabilidad de Sí de cada fila."""
    p = np.asarray(model(rows, Model.Probs), float)
    if p.ndim != 2 or p.shape[1] != 2 or not np.isfinite(p).all():
        raise LocalizedError("It does not give a probability for every row.")
    return np.clip(p[:, 1], 0, 1)


def unique_names(names):
    out = []
    for n in names:
        i, new = 2, n
        while new in out:
            new, i = "%s (%d)" % (n, i), i + 1
        out.append(new)
    return out


def evaluate(data, learners=(), catalog=None, count=5, first=.5, resamples=600, should_stop=None,
             progress=None):
    """``Evaluation`` de ``learners`` con sus referencias. ``data`` es la tabla Features."""
    with one_thread():
        return _evaluate(data, learners, catalog, count, first, resamples, should_stop, progress)


def _evaluate(data, learners, catalog, count, first, resamples, should_stop, progress):
    task = Task(data)
    c = data.domain.class_var
    if c is None or not c.is_discrete or len(c.values) != 2:
        raise LocalizedError("The class must have two values, as Seismic Features makes it.")
    keep = np.isfinite(np.asarray(data.Y, float))
    when = row_times(data)
    order = np.argsort(when, kind="stable")
    order = order[keep[order]]                      # sin respuesta no se puede ni aprender ni probar
    if len(order) < 2 * MIN_TRAIN:
        raise LocalizedError("There are {} rows with a known answer, and it takes at least {}.",
                             len(order), 2 * MIN_TRAIN)
    data, time = data[order], when[order]
    y = np.asarray(data.Y, float)
    parts, skipped = cuts(time, y, task.horizon, count, first)
    if not parts:
        raise LocalizedError("There is not enough past to learn from: before each test there must "
                             "be {} rows, with some Yes and some No. Use a longer catalogue, a "
                             "smaller magnitude or a shorter term.", MIN_TRAIN)
    ours = references(catalog)
    methods = [(r, "reference") for r in ours if not any(
        isinstance(m, BaselineLearner) and r.same_as(m) for m in learners)]
    methods += [(m, "baseline" if isinstance(m, BaselineLearner) else "model") for m in learners]
    names = unique_names([str(m.name) for m, _ in methods])
    test = np.concatenate([q.test for q in parts])
    fold = np.concatenate([np.full(len(q.test), i) for i, q in enumerate(parts)])
    usual = np.concatenate([np.full(len(q.test), y[q.train].mean()) for q in parts])

    out = Evaluation()
    out.task, out.data, out.parts, out.skipped = task, data, parts, skipped
    out.failures, out.methods = [], []
    out.time, out.y, out.fold = time[test], y[test], fold
    out.block = blocks(out.time, task.horizon)
    out.duration = durations(out.time, [(q.start, q.end) for q in parts])
    n_blocks = int(out.block.max()) + 1
    rng = np.random.default_rng(0)
    draws = np.array([np.bincount(rng.integers(0, n_blocks, n_blocks), minlength=n_blocks)
                      for _ in range(resamples if n_blocks >= MIN_BLOCKS else 0)])
    steps, done = len(methods) * (len(parts) + 1), 0
    used = []
    for (learner, kind), name in zip(methods, names):
        p = np.empty(len(test))
        try:
            for i, q in enumerate(parts):
                check(should_stop)
                p[fold == i] = probabilities(_train(learner, data[q.train], should_stop),
                                             data[q.test])
                done += 1
                if progress is not None:
                    progress(done / steps)
        except Cancelled:
            raise
        except Exception as e:  # pylint: disable=broad-except
            # un modelo puede fallar de mil maneras: se dice cuál y se sigue con los demás
            check(should_stop)
            out.failures.append((name, kind, e if isinstance(e, LocalizedMessage)
                                 or isinstance(e, LocalizedError) else str(e) or type(e).__name__))
            continue
        s = Scores(name, p, kind)
        s.values = measure(p, out.y, p > usual, out.block, draws)
        out.methods.append(s)
        used.append((learner, name, kind))
        done += 1
    rivals = [s for s in out.methods if s.kind != "model"]
    for s in out.methods:
        if s.kind != "reference":
            s.against = {r.name: compare(s.p, r.p, out.y, out.block)
                         for r in rivals if r is not s}
    # las referencias, ajustadas con todo, para el pronóstico de ahora
    out.models = {}
    for learner, name, kind in used:
        if kind != "model":
            try:
                out.models[name] = _train(learner, data, should_stop)
            except LocalizedError:
                pass
    out.results = _results(out, data, test, used)
    return out


def _train(learner, rows, should_stop):
    if isinstance(learner, BaselineLearner):
        # el mismo objeto puede estar en otro widget, que se para por su cuenta
        learner = copy.copy(learner)
        learner.should_stop = should_stop
    return learner(rows)


def _results(out, data, test, used):
    """Resultados para los widgets de evaluación de Orange, con lo nuestro en ``KEY``."""
    p = np.array([s.p for s in out.methods]).reshape(len(out.methods), len(test))
    r = Results(data=data, domain=data.domain, row_indices=test,
                folds=[slice(*np.searchsorted(out.fold, (i, i + 1)))
                       for i in range(len(out.parts))],
                actual=out.y, predicted=(p > .5).astype(float),
                probabilities=np.stack([1 - p, p], 2), learners=[u[0] for u in used],
                nmethods=len(used), nrows=len(test), nclasses=2, score_by_folds=False)
    r.learner_names = [u[1] for u in used]
    r.failed = [None] * len(used)
    setattr(r, KEY, dict(
        task=out.task, time=out.time, y=out.y, block=out.block, models=out.models,
        probabilities={s.name: s.p for s in out.methods},
        kinds={s.name: s.kind for s in out.methods},
        verdicts={s.name: s.verdict() for s in out.methods if s.kind != "reference"},
        scores={s.name: s.values for s in out.methods}))
    return r


# -- lo que pasó con valores parecidos ------------------------------------------------------

def similar(p, y, block, now, share=.1, least=30):
    """De las filas de prueba, las de probabilidad más parecida a ``now``: ``(cuántas, desde, hasta,
    frecuencia de Sí, bloques distintos)``; ``None`` si ``now`` queda fuera de lo visto."""
    if len(p) < least or not p.min() - 1e-9 <= now <= p.max() + 1e-9:
        return None
    k = min(max(int(share * len(p)), least), len(p))
    away = np.abs(p - now)
    near = away <= np.partition(away, k - 1)[k - 1]            # con los empates
    return int(near.sum()), float(p[near].min()), float(p[near].max()), float(y[near].mean()), \
        len(np.unique(block[near]))
