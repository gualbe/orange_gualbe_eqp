# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Las referencias con las que se compara cualquier pronóstico, como ``Learner`` de Orange.

    Usual frequency   la parte de las filas de entrenamiento cuya respuesta fue Sí
    Poisson           tasa constante, y magnitudes de Gutenberg-Richter
    Recent activity   regresión logística con la mayor magnitud de los últimos días
    ETAS              cada sismo puede tener réplicas (véase ``etas``)

Se ajustan con las filas de entrenamiento y, si se les da el catálogo, con los sismos anteriores a
la última de ellas; nunca con lo posterior. Al pronosticar una fila usan los sismos ocurridos hasta
su fecha.

Referencias
    Cornell (1968), BSSA 58, 1583-1606: probabilidad de excedencia de un proceso de Poisson.
    Reasenberg y Jones (1989), Science 243, 1173-1176: probabilidad a partir de la actividad
        reciente y Gutenberg-Richter.
    Ogata (1988): ETAS.
"""
import math

import numpy as np

from Orange.base import Learner, Model
from Orange.data import TimeVariable

from ..i18n import LocalizedError, LocalizedMessage
from . import etas
from .arrays import dot
from .catalog import DAY, TIME
from .completeness import b_from_mean, bins
from .features import FEATURES_KEY
from .geo import Zone

MIN_EVENTS = 10


class Task:
    """Qué se pronostica, según la receta de una tabla de Seismic Features."""

    def __init__(self, data):
        recipe = data.attributes.get(FEATURES_KEY) if isinstance(data.attributes, dict) else None
        if not isinstance(recipe, dict):
            raise LocalizedError("These data do not come from Seismic Features: the magnitude, the "
                                 "days and the zone of the forecast are not known.")
        self.target = float(recipe["target_magnitude"])
        self.horizon = float(recipe["horizon_days"])
        self.mref = float(recipe["reference_magnitude"])
        self.step = float(recipe["magnitude_step"])
        self.zone = Zone.from_dict(recipe["zone"])
        self.end = float(recipe["period_end"])
        self.known_end = bool(recipe.get("period_known"))
        self.uses_future = bool(recipe.get("uses_future"))

    def same(self, other):
        return (self.target, self.horizon, self.zone.as_dict()) \
            == (other.target, other.horizon, other.zone.as_dict())


def row_times(data):
    """Fecha de cada fila, en segundos."""
    for v in data.domain.metas + data.domain.attributes:
        if isinstance(v, TimeVariable) and v.name == TIME:
            t = np.asarray(data.get_column(v), float)
            if len(t) and not np.isfinite(t).all():
                raise LocalizedError("Some rows have no date.")
            return t
    raise LocalizedError("The rows have no date: keep the column “Time” that Seismic Features "
                         "makes.")


class History:
    """Lo que las referencias necesitan del catálogo."""

    def __init__(self, cat):
        known = np.isfinite(cat.mag)
        self.time, self.mag = cat.time[known], cat.mag[known]
        self.lat, self.lon = cat.lat[known], cat.lon[known]
        self.spans = list(cat.spans)
        self.end = float(cat.end)

    def events(self, task, until):
        """``(días, magnitudes, b, tramos)`` de los sismos que cuentan hasta un instante."""
        count = bins(self.mag, task.step) >= int(bins(task.mref, task.step))
        use = count & (self.time <= until) & task.zone.contains(self.lat, self.lon)
        spans = [(a / DAY, min(b, until) / DAY) for a, b in self.spans if a < until]
        return self.time[use] / DAY, self.mag[use], spans

    def enough(self, task, until):
        """Lo mismo que ``events``, si hay bastantes sismos para una tasa o una tendencia."""
        found = self.events(task, until)
        if len(found[0]) < MIN_EVENTS:
            raise LocalizedError("There are only {} earthquakes in the zone to learn from, and it "
                                 "takes {}.", len(found[0]), MIN_EVENTS)
        return found

    def check(self, times):
        if len(times) and (times.max() > self.end + 1 or times.min() < self.spans[0][0] - 1):
            raise LocalizedError("The catalogue does not cover the dates of the rows: connect the "
                                 "same catalogue that made them.")


def gutenberg_richter(mag, task):
    mean = float((bins(mag, task.step) - bins(task.mref, task.step)).mean() * task.step)
    return float(b_from_mean(np.array([mean]), task.step)[0])


class BaselineLearner(Learner):
    """``catalog`` es un ``Catalog`` o su ``History``; ``None``, si no se tiene."""

    needs_catalog = False
    should_stop = None

    def __init__(self, catalog=None, preprocessors=None):
        super().__init__(preprocessors=preprocessors)
        self.catalog = History(catalog) if hasattr(catalog, "spans") \
            and not isinstance(catalog, History) else catalog

    def __getstate__(self):
        state = dict(self.__dict__)
        state.pop("should_stop", None)
        return state

    def incompatibility_reason(self, domain):
        c = domain.class_var
        if c is None or not c.is_discrete or len(c.values) != 2:
            return "The class must have two values, as Seismic Features makes it."
        return None

    def same_as(self, other):
        return type(self) is type(other)

    def __call__(self, data, progress_callback=None):
        # antes que Orange, que con ese motivo lanza un ValueError sin traducir
        if self.incompatibility_reason(data.domain):
            raise LocalizedError("The class must have two values, as Seismic Features makes it.")
        return super().__call__(data, progress_callback)

    def fit_storage(self, data):
        y = np.asarray(data.Y, float)
        if not np.isfinite(y).any():
            raise LocalizedError("No row has a known answer to learn from.")
        model = self.build(data, Task(data), y)
        model.task = Task(data)
        return model

    def build(self, data, task, y):
        raise NotImplementedError


class BaselineModel(Model):
    """Las subclases dan en ``chance`` la probabilidad de Sí de cada fila."""

    task = None
    should_stop = None

    def __getstate__(self):
        state = dict(self.__dict__)
        state.pop("should_stop", None)
        return state

    def predict_storage(self, data):
        p = np.clip(np.asarray(self.chance(data), float), 0, 1)
        return (p > .5).astype(float), np.column_stack([1 - p, p])

    def chance(self, data):
        raise NotImplementedError

    def describe(self):
        """Lo que ha aprendido: ``(LocalizedMessage, valor, error típico o None)``."""
        return ()


class ConstantModel(BaselineModel):
    """``by_rate``: sale de la tasa de sismos por día, y no de las filas."""

    def __init__(self, p, facts=(), by_rate=False):
        super().__init__()
        self.p, self.facts, self.by_rate = float(p), tuple(facts), by_rate

    def chance(self, data):
        return np.full(len(data), self.p)

    def describe(self):
        return self.facts


class FrequencyLearner(BaselineLearner):
    """La respuesta de siempre: la frecuencia de Sí en las filas de entrenamiento."""

    name = "Usual frequency"

    def build(self, data, task, y):
        return ConstantModel(np.nanmean(y))


class PoissonLearner(BaselineLearner):
    """``P = 1 − exp(−λ h)``, con λ la tasa de sismos de la magnitud de referencia o mayor, llevada a
    la objetivo por Gutenberg-Richter. Sin catálogo no hay tasa: se queda en la frecuencia."""

    name = "Poisson"

    def build(self, data, task, y):
        if self.catalog is None:
            return ConstantModel(np.nanmean(y))
        times = row_times(data)
        self.catalog.check(times)
        t, mag, spans = self.catalog.enough(task, times.max())
        b = gutenberg_richter(mag, task)
        rate = len(t) / sum(z - a for a, z in spans)
        above = rate * 10 ** (-b * max(task.target - task.mref, 0))
        return ConstantModel(-math.expm1(-above * task.horizon), (
            (LocalizedMessage("Earthquakes per year, from the reference magnitude"), rate * 365.25, None),
            (LocalizedMessage("Earthquakes per year, from the target magnitude"), above * 365.25, None),
            (LocalizedMessage("b-value"), b, None)), by_rate=True)


class RecentLearner(BaselineLearner):
    """Regresión logística con una sola variable: la mayor magnitud de los últimos ``days`` días.

    Sin catálogo se toma de la propia tabla, que solo la tiene de 7 y de 30 días.
    """

    name = "Recent activity"
    COLUMNS = {7: "x6", 30: "Max magnitude 30 d"}

    def __init__(self, catalog=None, days=7, preprocessors=None):
        super().__init__(catalog, preprocessors)
        self.days = days

    def same_as(self, other):
        return super().same_as(other) and self.days == other.days

    def build(self, data, task, y):
        column = None
        if self.catalog is None:
            column = self.COLUMNS.get(self.days)
            if column is None or column not in data.domain:
                raise LocalizedError("Recent activity needs the catalogue, or the column “{}” of "
                                     "Seismic Features.", column or "x6")
            if not np.isfinite(np.asarray(data.get_column(column), float)).any():
                raise LocalizedError("No row has an earthquake in the last {} days: there is "
                                     "nothing to learn from.", self.days)
        else:
            times = row_times(data)
            self.catalog.check(times)
            self.catalog.enough(task, times.max())
        model = RecentModel(self.catalog, self.days, column)
        model.task = task
        x = model.recent(data)
        use = np.isfinite(y)
        model.a, model.k = logistic(x[use], y[use])
        return model


class RecentModel(BaselineModel):
    a = k = 0.0

    def __init__(self, catalog, days, column):
        super().__init__()
        self.catalog, self.days, self.column = catalog, days, column

    def recent(self, data):
        """Cuánto pasa de la magnitud de referencia la mayor reciente; sin sismos, un paso menos."""
        task = self.task
        if self.catalog is None:
            v = np.asarray(data.get_column(self.column), float)
        else:
            at = row_times(data)
            self.catalog.check(at)
            t, mag, _ = self.catalog.events(task, at.max() if len(at) else 0)
            at = at / DAY
            low, high = np.searchsorted(t, at - self.days, "right"), np.searchsorted(t, at, "right")
            v = np.array([mag[a:b].max() if b > a else np.nan for a, b in zip(low, high)])
        return np.where(np.isfinite(v), v - task.mref, -task.step)

    def chance(self, data):
        return 1 / (1 + np.exp(-(self.a + self.k * self.recent(data))))

    def describe(self):
        return (LocalizedMessage("Change of the log odds per unit of magnitude"), self.k, None),


def logistic(x, y):
    """``(a, k)`` de ``P = 1/(1 + e^{−(a + k x)})`` por máxima verosimilitud (Newton), con una
    penalización mínima en k por si las clases se separan del todo."""
    n, yes = len(y), y.sum()
    if yes in (0, n):
        p = (yes + .5) / (n + 1)                     # la frecuencia, sin llegar a 0 ni a 1
        return math.log(p / (1 - p)), 0.0
    middle, scale = x.mean(), x.std()
    if not scale > 1e-12:
        return math.log(yes / (n - yes)), 0.0
    z = np.column_stack([np.ones(n), (x - middle) / scale])
    ridge = np.diag([0, 1e-3])
    w = np.array([math.log(yes / (n - yes)), 0.0])

    def loss(v):
        s = dot(z, v)
        return np.logaddexp(0, s).sum() - dot(y, s) + v @ ridge @ v / 2

    for _ in range(100):
        p = 1 / (1 + np.exp(-dot(z, w)))
        grad = dot(p - y, z) + ridge @ w
        step = np.linalg.solve(dot((z * (p * (1 - p))[:, None]).T, z) + ridge, grad)
        size, now = 1.0, loss(w)
        while size > 1e-6 and loss(w - size * step) > now:
            size /= 2
        w = w - size * step
        if np.abs(step).max() < 1e-10:
            break
    return float(w[0] - w[1] * middle / scale), float(w[1] / scale)


class EtasLearner(BaselineLearner):
    name = "ETAS"
    needs_catalog = True

    def build(self, data, task, y):
        if self.catalog is None:
            raise LocalizedError("ETAS needs the catalogue: connect it to the input Catalog.")
        times = row_times(data)
        self.catalog.check(times)
        t, mag, spans = self.catalog.events(task, times.max())
        if len(t) < etas.MIN_EVENTS:
            raise LocalizedError("ETAS needs at least {} earthquakes to learn from, and there are "
                                 "{}.", etas.MIN_EVENTS, len(t))
        fitted = etas.fit(t, mag, gutenberg_richter(mag, task), task.mref, spans,
                          self.should_stop)
        return EtasModel(self.catalog, fitted)


class EtasModel(BaselineModel):
    def __init__(self, catalog, fitted):
        super().__init__()
        self.catalog, self.fitted = catalog, fitted

    def chance(self, data):
        at = row_times(data)
        if not len(at):
            return np.zeros(0)
        self.catalog.check(at)
        order = np.argsort(at, kind="stable")
        t, mag, _ = self.catalog.events(self.task, at.max())
        out = np.empty(len(at))
        out[order] = etas.probability(self.fitted, t, mag, at[order] / DAY, self.task.target,
                                      self.task.horizon, self.should_stop)
        return out

    def describe(self):
        f, e = self.fitted, self.fitted.errors
        if not f.clustered:
            return (LocalizedMessage("μ: earthquakes per day"), f.mu, None), \
                (LocalizedMessage("Aftershocks: none can be told apart from chance"), None, None)
        return ((LocalizedMessage("μ: background earthquakes per day"), f.mu, e.get("mu")),
                (LocalizedMessage("Direct aftershocks of an average earthquake"), f.branching, e.get("branching")),
                (LocalizedMessage("α: how much more large ones have"), f.alpha, e.get("alpha")),
                (LocalizedMessage("c (days)"), f.c, e.get("c")), (LocalizedMessage("p: how fast they fade"), f.p, e.get("p")),
                (LocalizedMessage("b-value"), f.b, None))


KINDS = {"poisson": PoissonLearner, "recent": RecentLearner, "etas": EtasLearner}


def references(catalog):
    """Las que acompañan a cualquier evaluación. ETAS, solo con el catálogo."""
    history = None if catalog is None else History(catalog)
    out = [FrequencyLearner(), PoissonLearner(history), RecentLearner(history)]
    return out + [EtasLearner(history)] if history is not None else out
