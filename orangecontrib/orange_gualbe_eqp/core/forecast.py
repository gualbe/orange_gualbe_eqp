# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""El pronóstico de ahora, con lo que hace falta para saber cuánto vale: las referencias, lo que
pasó otras veces y hasta cuándo llegan los datos."""
import numpy as np

from Orange.data import (ContinuousVariable, DiscreteVariable, Domain, StringVariable, Table)

from ..i18n import LocalizedError
from . import evaluation as ev
from .baselines import BaselineModel, EtasModel, Task, row_times
from .catalog import DAY, MAG, time_variable
from .features import FEATURES_KEY

NOT_EVALUATED, REFERENCE, OTHER = "not evaluated", "reference", "other forecast"


class Forecast:
    """``start`` y ``end`` del plazo; ``p``, la probabilidad; ``references``, ``[(nombre, p)]``.

    ``status`` es el veredicto de la evaluación, o por qué no lo hay. ``similar``, lo que pasó con
    probabilidades parecidas (véase ``evaluation.similar``). ``past``: ``(fechas, p, y)`` de la
    prueba. ``after_quake``: el modelo solo ha visto momentos en los que acababa de haber un sismo, y
    ahora no lo es, así que tenderá a dar de más.
    """
    similar = past = None
    after_quake = False
    status = NOT_EVALUATED


def make(model, situation, results=None):
    if situation is None or not len(situation):
        raise LocalizedError("There is no current situation: connect that output of Seismic "
                             "Features.")
    c = model.domain.class_var if model.domain is not None else None
    if c is None or not c.is_discrete or len(c.values) != 2:
        raise LocalizedError("This model does not answer Yes or No: train it with the output "
                             "Features of Seismic Features.")
    out = Forecast()
    out.task = task = Task(situation)
    when = row_times(situation)
    order = np.argsort(when, kind="stable")
    situation, when = situation[order], when[order]
    if situation.domain.class_var is not None and np.isfinite(situation.Y).any():
        raise LocalizedError("These rows already have their answer: connect the output Current "
                             "Situation of Seismic Features.")
    mine = situation.domain.class_var
    if mine is None or mine.name != c.name or isinstance(model, BaselineModel) \
            and not model.task.same(task):
        raise LocalizedError("The model and the current situation are of different forecasts: "
                             "“{}” and “{}”.", c.name, mine.name if mine is not None else "–")
    out.name = str(model.name)
    out.rows = when, ev.probabilities(model, situation)
    out.start, out.p = float(when[-1]), float(out.rows[1][-1])
    out.end = out.start + task.horizon * DAY
    recipe = situation.attributes[FEATURES_KEY]
    if not recipe["every_days"] and MAG in situation.domain:
        out.after_quake = bool(np.isnan(float(situation[-1][MAG]))) \
            and not isinstance(model, EtasModel) and not getattr(model, "by_rate", False)
    info = getattr(results, ev.KEY, None) if results is not None else None
    last = situation[-1:]
    if info is not None and not info["task"].same(task):
        out.status, info = OTHER, None
    known = dict(recipe.get("reference") or {})
    if info is not None:
        for name, m in info["models"].items():
            if info["kinds"][name] == "reference" or isinstance(m, BaselineModel):
                try:
                    known[name] = float(ev.probabilities(m, last)[0])
                except LocalizedError:              # su catálogo no llega hasta ahora
                    pass
        if out.name in info["probabilities"]:
            p, y, block = info["probabilities"][out.name], info["y"], info["block"]
            out.status = info["verdicts"].get(out.name, REFERENCE)
            out.similar = ev.similar(p, y, block, out.p)
            out.past = info["time"], p, y
    out.references = [(n, v) for n, v in known.items() if n != out.name]
    return out


def table(f):
    """Una fila por método, con el plazo al que se refiere."""
    domain = Domain([ContinuousVariable("Probability", 4)], None, [
        StringVariable("Method"), DiscreteVariable("Kind", values=("Model", "Reference")),
        time_variable("From"), time_variable("To"), ContinuousVariable("Magnitude from", 1)])
    rows = [(f.name, f.p, 0)] + [(n, p, 1) for n, p in f.references]
    metas = np.array([[n, k, f.start, f.end, f.task.target] for n, _, k in rows], object)
    out = Table.from_numpy(domain, np.array([[p] for _, p, _ in rows]), None, metas)
    out.name = "Forecast"
    return out
