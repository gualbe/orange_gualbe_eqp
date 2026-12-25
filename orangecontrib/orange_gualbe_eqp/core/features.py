# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""De un catálogo a una tabla para aprender: indicadores de lo pasado y clase de lo que vendrá.

Regla única para todos los indicadores: la fila del instante ``t`` solo ve los sismos de fecha
``<= t``, y su ventana son los ``n`` últimos de magnitud de referencia o mayor, con el actual. La
clase mira ``(t, t + horizonte]``. Si ese plazo no ha terminado dentro del periodo observado, no
hay clase: la fila es «situación actual».

Referencias
    Panakkat y Adeli (2007), Int. J. Neural Syst. 17, 13-33: T, Mmean, dE^½, b, η, ΔM, μ y c.
    Reyes, Morales-Esteban y Martínez-Álvarez (2013), Appl. Soft Comput. 13, 1314-1328: x1 a x7.
    Martínez-Álvarez et al. (2013), Knowl.-Based Syst. 50, 198-210: comparación de los dos.
    Asim et al. (2018), PLOS ONE 13, e0199004: las mismas expresiones, por escrito.
    Matthews y Reasenberg (1988), PAGEOPH 126, 357-372: estadístico beta de cambio de tasa.
    b y su error típico: véase ``completeness``.
"""
import copy

import numpy as np

from Orange.data import ContinuousVariable, DiscreteVariable, Domain, StringVariable, Table

from ..i18n import LocalizedError, LocalizedMessage
from .arrays import dot
from .cancel import check
from .catalog import DAY, KEY, MAG, TIME, attributes, share_outside, time_variable
from .completeness import LN10, b_from_mean, bins, magnitude_step
from .geo import EARTH_KM, Zone, unit

FEATURES_KEY = "earthquake_features"
GROUPS = ("gr", "pa", "bchange", "recent", "space")
COUNT_DAYS = (7, 30, 90, 365)
MAX_ROWS = 1_000_000


class Params:
    """Qué se calcula. ``every`` son los días entre filas; 0, una fila por sismo."""

    def __init__(self, mref, target, horizon, n=50, every=0.0, characteristic=None, fit="ml",
                 groups=GROUPS, zone=None, step=None):
        self.mref, self.target, self.horizon = float(mref), float(target), float(horizon)
        self.n, self.every, self.fit, self.groups = int(n), float(every), fit, tuple(groups)
        self.characteristic = float(self.mref + 1 if characteristic is None else characteristic)
        self.zone = zone or Zone()
        self.step = step


class Result:
    def __init__(self, names, x, time, y, finished, event, step):
        self.names, self.x, self.time, self.y = names, x, time, y
        self.finished, self.event, self.step = finished, event, step


def _short(v):
    return "%g" % round(v, 4)


def row_times(cat, used, p):
    """Instantes de las filas: los de los sismos usados o un paso fijo desde el comienzo del
    periodo; al final, siempre, el último momento observado."""
    if p.every:
        first = np.ceil(cat.start / DAY - 1e-9) * DAY
        count = max((cat.end - first) / (p.every * DAY) + 1, 0)
        if count > MAX_ROWS:
            raise LocalizedError("That step makes more than {} rows: use a longer one.",
                                 "{:,}".format(MAX_ROWS))
        t = first + np.arange(int(count + 1e-9)) * p.every * DAY
    else:
        t = np.unique(cat.time[used])
    t = t[t <= cat.end]
    return np.r_[t, cat.end] if not len(t) or t[-1] < cat.end else t


def compute(cat, p, should_stop=None, progress=None):
    """``Result`` con una fila por instante que tenga detrás ``n`` sismos.

    Si el periodo tiene huecos sin observar, cada tramo va por su cuenta: ni los indicadores ni la
    clase cruzan de uno a otro. La situación actual es solo la del último.
    """
    spans = cat.spans
    if len(spans) == 1:
        return _compute(cat, p, should_stop, progress)
    p = copy.copy(p)
    p.step = _coarse(cat, p)
    parts, problem = [], None
    for i, (a, b) in enumerate(spans):
        try:
            r = _compute(cat.piece(a, b), p, should_stop, None)
        except LocalizedError as e:                  # un tramo con pocos sismos no da filas
            problem = e
            continue
        parts.append((r, r.finished | (i == len(spans) - 1)))
        if progress:
            progress((i + 1) / len(spans))
    if not parts:
        raise problem
    r = parts[0][0]
    return Result(r.names, *(np.concatenate([getattr(q, k)[keep] for q, keep in parts])
                             for k in ("x", "time", "y", "finished", "event")), r.step)


def cautions(cat, p):
    """Lo que el catálogo no puede ver y haría falsa la clase: ``LocalizedMessage``."""
    out = []
    share = share_outside(cat, p.zone)
    if share:
        out.append(LocalizedMessage(
            "{} of the target circle is outside the area of this catalogue: earthquakes there are "
            "missing, and some No would be false. Make the circle smaller or download a wider "
            "zone.", "%d %%" % round(100 * share) if share >= .01 else "1 %"))
    for s in cat.recipe.get("steps", ()):
        if s.get("step") != "selection":
            continue
        high = s.get("max_magnitude")
        if high is not None:
            out.append(LocalizedMessage(
                "The earthquakes above magnitude {} were left out in Catalog Explorer: without "
                "them the class would be false. Select by dates or by zone only.", _short(high)))
        if s.get("uneven"):
            out.append(LocalizedMessage(
                "The selection made in Catalog Explorer does not cover the same zone and magnitudes "
                "all the time: some changes in these indicators come from the selection, not from "
                "the Earth."))
    return out


def _coarse(cat, p):
    """El redondeo, deducido de los primeros sismos: están en el pasado de todas las filas."""
    known = np.isfinite(cat.mag)
    return p.step or max(magnitude_step(cat.mag[known & (cat.mag >= p.mref - .05)][:p.n]), .1)


def _compute(cat, p, should_stop, progress):
    known = np.isfinite(cat.mag)
    if p.n < 5:
        raise LocalizedError("The window needs at least 5 earthquakes.")
    if not p.horizon > 0:
        raise LocalizedError("The horizon must be longer than 0 days.")
    coarse = _coarse(cat, p)
    kref = int(bins(p.mref, coarse))
    used = np.zeros(len(cat), bool)
    used[known] = bins(cat.mag[known], coarse) >= kref
    if used.sum() < p.n:
        raise LocalizedError(
            "There are {} earthquakes of magnitude {} or more, and the window needs {}. Lower the "
            "reference magnitude or shorten the window.", int(used.sum()), _short(p.mref), p.n)
    e = cat.subset(used)
    e.start, e.end = cat.start, cat.end
    t = row_times(cat, used, p)
    hi = np.searchsorted(e.time, t, "right")
    t, hi = t[hi >= p.n], hi[hi >= p.n]
    if not len(t):
        raise LocalizedError("No row has {} earthquakes before it.", p.n)
    lo = hi - p.n
    k = bins(e.mag, coarse) - kref
    names, columns = [], []

    def add(name, values):
        names.append(name)
        columns.append(np.asarray(values, float))

    if progress:
        progress(.05)
    b, sigma = _sliding_b(k, p.n, coarse)          # del sismo n-1 en adelante
    at = hi - p.n                                  # posición de cada fila en esos arreglos
    peak = _sliding_max(e.mag, p.n)[at]
    if p.fit == "ls" or "gr" in p.groups:
        ls_b, ls_a, eta = _histograms(k, p, coarse, b, kref, at, should_stop, progress)
        if p.fit == "ls":
            # los cambios de b necesitan la serie entera, no solo la de las filas
            every = np.arange(len(b))
            b = ls_b if len(at) == len(every) and (at == every).all() else \
                _histograms(k, p, coarse, b, kref, every, should_stop, None)[0]
        a = ls_a if p.fit == "ls" else np.log10(p.n) + b[at] * kref * coarse
    check(should_stop)
    if "gr" in p.groups:
        add("b", b[at])
        add("a", a)
        add("eta", eta)
        with np.errstate(divide="ignore", invalid="ignore"):
            add("dM", peak - np.where(b[at] > 0, a / b[at], np.nan))
        if p.fit == "ml":
            add("sigma b", sigma[at])
    if "pa" in p.groups:
        span = (t - e.time[lo]) / DAY
        add("T", span)
        add("Mean magnitude", _sliding_sum(e.mag, p.n)[at] / p.n)
        root = _sliding_sum(10 ** ((11.8 + 1.5 * e.mag) / 2), p.n)[at]
        with np.errstate(divide="ignore", invalid="ignore"):
            add("log dE1/2", np.where(span > 0, np.log10(root / span), np.nan))
        mu, c = _characteristic(e, p, lo, hi)
        add("mu", mu)
        add("c", c)
    if "bchange" in p.groups:
        for i in range(5):
            new, old = at - 4 * i, at - 4 * (i + 1)
            v = np.full(len(t), np.nan)
            ok = old >= 0
            v[ok] = b[new[ok]] - b[old[ok]]
            add("x%d" % (i + 1), v)
        add("x6", _recent_max(e, t, hi, 7))
        add("x7", np.minimum(10 ** (-b[at] * (p.target - kref * coarse)), 1.0))
    if "recent" in p.groups:
        for days in COUNT_DAYS:
            seen = t - days * DAY >= cat.start - 1
            n = hi - np.searchsorted(e.time, t - days * DAY, "right")
            add("Events %d d" % days, np.where(seen, n, np.nan))
        add("Max magnitude 30 d", _recent_max(e, t, hi, 30))
        year = hi - np.searchsorted(e.time, t - 365 * DAY, "right")
        month = hi - np.searchsorted(e.time, t - 30 * DAY, "right")
        share = 30 / 365
        with np.errstate(divide="ignore", invalid="ignore"):
            beta = (month - year * share) / np.sqrt(year * share * (1 - share))
        add("beta", np.where((t - 365 * DAY >= cat.start - 1) & (year > 0), beta, np.nan))
        large = _targets(cat, p)
        i = np.searchsorted(large, t, "right") - 1
        add("Days since target", np.where(i >= 0, (t - large[np.maximum(i, 0)]) / DAY, np.nan)
            if len(large) else np.full(len(t), np.nan))
        add("Last magnitude", e.mag[hi - 1])
    if "space" in p.groups:
        mean = _sliding_sum(unit(e.lat, e.lon), p.n)[at] / p.n
        add("Spread", EARTH_KM * np.sqrt(np.maximum(1 - (mean ** 2).sum(1), 0)))
        seen = np.isfinite(e.depth)
        total = _sliding_sum(np.where(seen, e.depth, 0), p.n)[at]
        count = _sliding_sum(seen.astype(float), p.n)[at]
        with np.errstate(divide="ignore", invalid="ignore"):
            add("Mean depth", np.where(count > 0, total / count, np.nan))
    if progress:
        progress(.95)
    y, finished = classes(cat, t, p)
    event = np.full(len(t), -1)
    same = e.time[hi - 1] == t
    event[same] = e.rows[hi[same] - 1]
    return Result(names, np.column_stack(columns) if columns else np.empty((len(t), 0)), t, y,
                  finished, event, coarse)


def _targets(cat, p):
    """Fechas de los sismos objetivo: la magnitud pedida o más, en la zona."""
    with np.errstate(invalid="ignore"):
        return cat.time[(cat.mag >= p.target - 1e-6) & p.zone.contains(cat.lat, cat.lon)]


def classes(cat, t, p):
    """1 si hay al menos un sismo de la magnitud objetivo, en la zona, en ``(t, t+horizonte]``."""
    times = _targets(cat, p)
    until = t + p.horizon * DAY
    y = np.searchsorted(times, until, "right") > np.searchsorted(times, t, "right")
    return y.astype(float), until <= cat.end


# -- ventanas de n sismos: el elemento j es la que acaba en el sismo n-1+j -------------------

def _sliding_sum(v, n):
    """Sumas de n seguidos. Cada una de cero, no por diferencias de una suma acumulada: la energía
    varía en 10 órdenes de magnitud y un sismo enorme borraría a los que vienen después."""
    view = np.lib.stride_tricks.sliding_window_view(np.asarray(v, float), n, axis=0)
    return np.concatenate([view[i:i + 20000].sum(-1) for i in range(0, len(view), 20000)])


def _sliding_max(v, n):
    view = np.lib.stride_tricks.sliding_window_view(v, n)
    return np.concatenate([view[i:i + 20000].max(-1) for i in range(0, len(view), 20000)])


def _sliding_b(k, n, step):
    s = np.cumsum(np.r_[0, k])                     # enteros: sin errores de redondeo
    q = np.cumsum(np.r_[0, k * k])
    mean = (s[n:] - s[:-n]) / n
    var = np.maximum((q[n:] - q[:-n]) / n - mean ** 2, 0)
    b = b_from_mean(mean * step, step)
    return b, LN10 * b * b * step * np.sqrt(var / (n - 1))


def _histograms(k, p, step, b, kref, at, should_stop, progress):
    """b y a por mínimos cuadrados, y eta del ajuste elegido, en las filas ``at``.

    N(i) es el número de sismos de la ventana de magnitud igual o mayor que la del i-ésimo; cada
    sismo es un punto de la recta, como en Panakkat y Adeli.
    """
    width = int(k.max()) + 1
    rows = len(at)
    out_b, out_a, eta = (np.full(rows, np.nan) for _ in range(3))
    m = (kref + np.arange(width)) * step
    view = np.lib.stride_tricks.sliding_window_view(k, p.n)
    size = max(2_000_000 // max(width, p.n), 1)
    for i in range(0, rows, size):
        check(should_stop)
        if progress:
            progress(.1 + .8 * i / rows)
        part = view[at[i:i + size]]
        r = len(part)
        h = np.bincount((part + np.arange(r)[:, None] * width).ravel(),
                        minlength=r * width).reshape(r, width)
        above = np.cumsum(h[:, ::-1], axis=1)[:, ::-1]
        logs = np.log10(np.maximum(above, 1))      # donde no hay sismos, h es 0 y no cuenta
        sm, sl = dot(h, m), (h * logs).sum(1)
        smm, sml = dot(h, m * m), dot(h * logs, m)
        den = sm * sm - p.n * smm
        with np.errstate(divide="ignore", invalid="ignore"):
            bb = np.where(den < -1e-9, (p.n * sml - sm * sl) / den, np.nan)
        aa = (sl + bb * sm) / p.n
        out_b[i:i + size], out_a[i:i + size] = bb, aa
        if p.fit == "ml":
            bb = b[at[i:i + size]]
            aa = np.log10(p.n) + bb * kref * step
        eta[i:i + size] = (h * (logs - (aa[:, None] - bb[:, None] * m)) ** 2).sum(1) / (p.n - 1)
    return out_b, out_a, eta


def _characteristic(e, p, lo, hi):
    """Media y coeficiente de variación de los días entre sismos característicos de la ventana.

    Con menos de dos sismos no hay media, y con menos de tres no hay variación: faltan.
    """
    index = np.flatnonzero(e.mag >= p.characteristic - 1e-6)
    mu, c = np.full(len(lo), np.nan), np.full(len(lo), np.nan)
    first, last = np.searchsorted(index, lo), np.searchsorted(index, hi)
    count = last - first
    for r in np.flatnonzero(count >= 2) if len(index) else ():
        gaps = np.diff(e.time[index[first[r]:last[r]]]) / DAY
        mu[r] = gaps.mean()
        if len(gaps) >= 2 and mu[r] > 0:
            c[r] = gaps.std(ddof=1) / mu[r]
    return mu, c


def _recent_max(e, t, hi, days):
    """Mayor magnitud en los últimos ``days`` días; falta si no hubo ningún sismo."""
    lo = np.searchsorted(e.time, t - days * DAY, "right")
    out = np.full(len(t), np.nan)
    some = np.flatnonzero(hi > lo)
    # tabla dispersa: máximos de tramos de longitud 2^j
    levels = [e.mag]
    while 2 ** len(levels) <= len(e.mag):
        half = 2 ** (len(levels) - 1)
        levels.append(np.maximum(levels[-1][:-half], levels[-1][half:]))
    j = np.floor(np.log2(np.maximum(hi - lo, 1))).astype(int)
    for level in np.unique(j[some]):
        r = some[j[some] == level]
        out[r] = np.maximum(levels[level][lo[r]], levels[level][hi[r] - 2 ** level])
    return out


# -- tablas ---------------------------------------------------------------------------------

_DECIMALS = {"T": 1, "mu": 1, "Spread": 1, "Mean depth": 1, "Days since target": 1}


def class_name(p):
    return "M ≥ %s in %s days" % (_short(p.target), _short(p.horizon))


def tables(cat, p, r, name=None):
    """``(datos, situación actual)``: el mismo dominio; en la segunda, la clase falta."""
    variables = [ContinuousVariable(n, _DECIMALS.get(n, 0 if n.startswith("Events") else 3))
                 for n in r.names]
    target = DiscreteVariable(class_name(p), values=("No", "Yes"))
    metas = [time_variable(TIME)]
    if not p.every:
        metas.append(ContinuousVariable(MAG, 2))
        metas.append(StringVariable("Place"))
    domain = Domain(variables, target, metas)
    mag = {int(row): i for i, row in enumerate(cat.rows)}
    recipe = dict(
        version=1, every_days=p.every, window_events=p.n, reference_magnitude=p.mref,
        magnitude_step=r.step, characteristic_magnitude=p.characteristic, fit=p.fit,
        groups=list(p.groups), target_magnitude=p.target, horizon_days=p.horizon,
        zone=p.zone.as_dict(), period_start=cat.start, period_end=cat.end,
        period_known=cat.known_period, gaps=[list(g) for g in cat.gaps],
        # quien separe en entrenamiento y prueba tiene que dejar libres estos días
        gap_days=p.horizon,
        uses_future=any(s.get("uses_future") for s in cat.recipe.get("steps", [])))
    out = []
    for which, label in ((r.finished, "Seismic Features"), (~r.finished, "Current Situation")):
        rows = np.flatnonzero(which)
        m = np.empty((len(rows), len(metas)), object)
        m[:, 0] = r.time[rows]
        if not p.every:
            for j, row in enumerate(r.event[rows]):
                i = mag.get(int(row), -1)
                m[j, 1] = cat.mag[i] if i >= 0 else np.nan
                m[j, 2] = cat.place[i] if i >= 0 else ""
        y = r.y[rows] if label == "Seismic Features" else np.full(len(rows), np.nan)
        table = Table.from_numpy(domain, r.x[rows], y, m)
        table.name = "%s: %s" % (label, name) if name else label
        table.attributes = {KEY: attributes(cat), FEATURES_KEY: copy.deepcopy(recipe)}
        out.append(table)
    out[1].attributes[FEATURES_KEY]["reference"] = _reference(cat, out[0])
    return tuple(out)


def _reference(cat, data):
    """Con qué comparar cualquier pronóstico de la situación actual, aunque no se conecte nada más."""
    from .baselines import FrequencyLearner, PoissonLearner
    out = {}
    if len(data):
        for learner in (FrequencyLearner(), PoissonLearner(cat)):
            try:
                out[learner.name] = float(learner(data).p)
            except LocalizedError:
                pass
    return out
