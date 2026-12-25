# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Seismic Baselines, Forecast Evaluation y Earthquake Forecast, como se usan."""
from _util import DIA, T0, catalogo, check, fin, lanza, parecido
from _simula import catalogo_etas
from _qt import abre, app, cierra, espera, eventos, mensajes

import re
import time

import numpy as np
from AnyQt.QtCore import QTimer
from Orange.classification import LogisticRegressionLearner, MajorityLearner, NaiveBayesLearner
from Orange.data import ContinuousVariable, DiscreteVariable, Domain, Table
from Orange.regression import MeanLearner

from orangecontrib.orange_gualbe_eqp.core import baselines as bl
from orangecontrib.orange_gualbe_eqp.core import evaluation as ev
from orangecontrib.orange_gualbe_eqp.core import features as ft
from orangecontrib.orange_gualbe_eqp.core import forecast as fc
from orangecontrib.orange_gualbe_eqp.core.catalog import to_table
from orangecontrib.orange_gualbe_eqp.i18n import LocalizedError, set_language
from orangecontrib.orange_gualbe_eqp.widgets.owearthquakeforecast import OWEarthquakeForecast
from orangecontrib.orange_gualbe_eqp.widgets.owforecastevaluation import OWForecastEvaluation
from orangecontrib.orange_gualbe_eqp.widgets.owseismicbaselines import OWSeismicBaselines

cat = catalogo_etas(11, dias=6000, mu=.2)
tabla_cat = to_table(cat)


def pide(c=cat, **kw):
    p = ft.Params(**dict(dict(mref=3.0, target=5.0, horizon=20, n=30, every=7.0), **kw))
    return ft.tables(c, p, ft.compute(c, p))


datos, ahora = pide()


def pon(w, **entradas):
    for k, v in entradas.items():
        getattr(w, "set_" + k)(v)
    w.handleNewSignals()
    return espera(w)


# ---------------------------------------------------------------- Seismic Baselines
print("- Seismic Baselines")
w, out = abre(OWSeismicBaselines)
w.show()
pon(w)
check(out["learner"] is None and out["model"] is None and "needs the catalogue" in mensajes(w)[0], "ETAS sin catálogo: lo pide")
pon(w, catalog=tabla_cat)
check(isinstance(out["learner"], bl.EtasLearner) and out["model"] is None and not mensajes(w), "con catálogo da el Learner, sin datos no hay modelo")
pon(w, data=datos)
solo = bl.EtasLearner(cat)(datos)
parecido(out["model"](ahora, 1), solo(ahora, 1), "el modelo es el del motor")
check(out["model"].name == "ETAS" and "background" in w.result_note.text(), "enseña lo que ha aprendido")
for clase, tipo in (("poisson", bl.PoissonLearner), ("recent", bl.RecentLearner)):
    w.kind = clase
    w.run()
    espera(w)
    check(type(out["learner"]) is tipo and out["model"].name == tipo.name, tipo.name)
w.days_spin.setValue(15)
espera(w)
check(out["learner"].days == 15, "días de la actividad reciente")
w.name_edit.setText("Mi referencia")
w.name_edit.editingFinished.emit()
espera(w)
check(out["learner"].name == out["model"].name == "Mi referencia", "nombre propio")
pon(w, catalog=None)
check(out["model"] is None and "column “x6”" in " ".join(mensajes(w)) or "needs the catalogue" in " ".join(mensajes(w)),
      "con 15 días y sin catálogo lo dice %s" % mensajes(w))
w.days_spin.setValue(30)
espera(w)
check(out["model"] is not None and not w.Error.active, "con 30, le basta la tabla")
futuro = cat.subset(np.arange(len(cat)))
futuro = futuro.step("declustering", uses_future=True)
pon(w, catalog=to_table(futuro))
check(w.Warning.future.is_shown(), "avisa si el catálogo pasó por un Declustering que mira al futuro")
pon(w, catalog=to_table(catalogo(200, dias=200)))
check(out["model"] is None and "cover the dates" in " ".join(mensajes(w)), "catálogo que no llega a las filas")
pon(w, data=Table("iris"), catalog=tabla_cat)
check(out["model"] is None and "do not come from Seismic Features" in " ".join(mensajes(w)), "tabla que no es de Seismic Features")
cierra(w)
rng = np.random.default_rng(1)
enjambre = catalogo(500)
enjambre.time = np.sort(np.r_[T0 + rng.uniform(0, 3650, 200) * DIA, T0 + (1800 + rng.normal(0, 30, 300)) * DIA])
de, da = pide(enjambre, target=4.0)
w, out = abre(OWSeismicBaselines)
pon(w, data=de, catalog=to_table(enjambre))
check(out["model"] is None and out["learner"] is not None and "did not converge" in " ".join(mensajes(w)),
      "si ETAS no converge lo dice, y no da un modelo")
cierra(w)

# tablas con receta y fechas, pero con otra clase: antes, la ventana de error de Orange
DOS = "The class must have two values"
dom = datos.domain
tres = DiscreteVariable("clase", values=("a", "b", "c"))
otras = {"sin clase": Domain(dom.attributes, None, dom.metas),
         "tres valores": Domain(dom.attributes, tres, dom.metas),
         "numérica": Domain(dom.attributes, ContinuousVariable("y"), dom.metas),
         "dos clases": Domain(dom.attributes, [dom.class_var, tres], dom.metas)}
for clase in bl.KINDS:
    w, out = abre(OWSeismicBaselines, dict(kind=clase))
    for nombre, dominio in otras.items():
        pon(w, data=datos.transform(dominio), catalog=tabla_cat)
        check(DOS in " ".join(mensajes(w)) and out["model"] is None and type(out["learner"]) is bl.KINDS[clase],
              "%s, %s: lo dice, y el Learner sale" % (clase, nombre))
    set_language("es", persist=False)
    w.retranslate()
    check("La clase tiene que tener dos valores" in " ".join(mensajes(w)), "y en español")
    set_language("en", persist=False)
    pon(w, data=datos)
    check(out["model"] is not None and not w.Error.active, "con la tabla buena, se recupera")
    cierra(w)

# «Actividad reciente» sin sismos utilizables: ni modelo ni silencio, como Poisson
sin_magnitud = cat.subset(np.arange(len(cat)))
sin_magnitud.mag = np.full(len(cat), np.nan)
sin_x6 = datos.copy()
with sin_x6.unlocked():
    sin_x6.X[:, [a.name for a in dom.attributes].index("x6")] = np.nan
for clase in ("poisson", "recent"):
    w, out = abre(OWSeismicBaselines, dict(kind=clase))
    for nombre, c in (("vacío", cat.subset(np.zeros(len(cat), bool))), ("sin magnitudes", sin_magnitud)):
        pon(w, data=datos, catalog=to_table(c))
        check(out["model"] is None and out["learner"] is not None and
              "only 0 earthquakes" in " ".join(mensajes(w)), "%s, catálogo %s: lo dice" % (clase, nombre))
    cierra(w)
w, out = abre(OWSeismicBaselines, dict(kind="recent"))
pon(w, data=sin_x6)
check(out["model"] is None and "in the last 7 days" in " ".join(mensajes(w)), "y sin catálogo, con x6 vacía, también")
cierra(w)

# réplicas directas sin límite: se dice, y no «–»
w, out = abre(OWSeismicBaselines)
pon(w, data=datos, catalog=tabla_cat)
check("no limit" not in w.result_note.text(), "con límite, el número")
f = w.found.model.fitted
for cambio in (dict(p=.95), dict(alpha=f.b)):
    antes = {k: getattr(f, k) for k in cambio}
    for k, v in cambio.items():
        setattr(f, k, v)
    w.retranslate_dynamic()
    check(np.isinf(f.branching) and "earthquake: <b>no limit (p ≤ 1 or α ≥ b)</b><br>" in w.result_note.text()
          and "–" not in w.result_note.text(), "sin límite con %s" % cambio)
    for k, v in antes.items():
        setattr(f, k, v)
cierra(w)

# ---------------------------------------------------------------- Forecast Evaluation
print("- Forecast Evaluation")
w, out = abre(OWForecastEvaluation)
w.show()
pon(w, data=datos)
check([s.name for s in w.found.e.methods] == ["Usual frequency", "Poisson", "Recent activity"] and "ETAS" in mensajes(w)[0],
      "sin conectar nada más ya hay referencias, y propone ETAS")
pon(w, catalog=tabla_cat)
check(len(w.found.e.methods) == 4 and not mensajes(w), "con el catálogo, cuatro")
w.insert_learner(0, LogisticRegressionLearner())
w.insert_learner(1, bl.EtasLearner(bl.History(cat)))
pon(w)
motor = ev.evaluate(datos, [LogisticRegressionLearner(), bl.EtasLearner(cat)], cat)
check([s.name for s in w.found.e.methods] == [s.name for s in motor.methods], "los que se conectan y las referencias, sin repetir")
parecido(out["results"].probabilities, motor.results.probabilities, "igual que el motor")
texto = [w.scores.item(0, j).text() for j in range(w.scores.columnCount())]
check(texto[0] == "logistic regression" and texto[1] in ("Cannot be told", "No, it is worse") and
      texto[2].startswith("%.2f" % motor.methods[-2].values["auc"][0]), "tabla de medidas %s" % texto[:3])
filas = {w.scores.item(i, 0).text(): i for i in range(w.scores.rowCount())}
w.scores.selectRow(filas["ETAS"])
check("ETAS" in w.verdict.text() and w.chosen == "ETAS", "elegir una fila cambia el veredicto y los gráficos")
w.scores.selectRow(filas["Poisson"])
check("is a reference" in w.verdict.text(), "una referencia no se juzga")
w._changed("cuts", 3)
espera(w)
check(len(w.found.e.parts) == 3 and len(out["results"].folds) == 3, "tres cortes")


def tramposo(rows):
    m = bl.FrequencyLearner()(rows)
    m.chance = lambda f: .02 + .9 * np.nan_to_num(np.asarray(f.Y, float))
    return m


tramposo.name = "cheat"


def al_reves(rows):
    m = bl.FrequencyLearner()(rows)
    m.chance = lambda f: .92 - .9 * np.nan_to_num(np.asarray(f.Y, float))
    return m


al_reves.name = "backwards"
w.set_learner(0, al_reves)
w.chosen = "backwards"
pon(w)
check(re.search("is worse than 4 references</b>: .*, .*, .*, ETAS. Better use one of them", w.verdict.text()), "peor que varias, en plural")
set_language("es", persist=False)
w.retranslate()
check("es peor que 4 referencias</b>" in w.verdict.text() and "Mejor usa una de ellas" in w.verdict.text(), "y en español")
contra = w.current().against
w.current().against = {"Poisson": contra["Poisson"]}
check("es peor que una referencia</b>: Poisson. Mejor usa esa" in w.verdict_text(), "peor que una, en singular")
set_language("en", persist=False)
w.retranslate()
check("is worse than a reference</b>: Poisson. Better use that one" in w.verdict_text(), "y en inglés")
w.current().against = contra


def roto(rows):
    raise ValueError("se rompe")


roto.name = "broken"
w.set_learner(0, tramposo)
w.set_learner(1, roto)
w.chosen = ""
pon(w)
check("improves on all the references" in w.verdict.text(), "lo que mejora se dice")
check(w.Warning.failures.is_shown() and "broken" in str(w.Warning.failures) and "se rompe" in str(w.Warning.failures),
      "un modelo que falla no para a los demás")
w.remove_learner(1)
w.set_learner(0, MeanLearner())
pon(w)
check(w.Warning.failures.is_shown() and len(w.found.e.methods) == 4, "un modelo de regresión se queda fuera, y se dice")
w.set_learner(0, NaiveBayesLearner())
pon(w, data=Table("heart_disease"))
check(out["results"] is None and w.Error.active, "tabla ajena %s" % mensajes(w)[:1])
corto = catalogo(400)
poco, _ = pide(corto, target=4.5, horizon=200, every=0, n=20)
pon(w, data=poco, catalog=to_table(corto))
check("too few data" in w.verdict.text(), "con pocos bloques: no se puede saber")
pon(w, data=datos[:0])
check(out["results"] is None and w.Error.active, "sin filas %s" % mensajes(w)[:1])
pon(w, data=None, catalog=None)
check(out["results"] is None and not mensajes(w), "sin datos, nada")
# parar y cambiar a medias
pon_lento = [LogisticRegressionLearner() for _ in range(4)]
w.learners = pon_lento
w.set_data(datos)
w.handleNewSignals()
eventos(2)
w.stop_button.click()
espera(w)
check(w.found is None and w.task is None, "se puede parar")
cierra(w)
# dos widgets con el mismo Learner: parar uno no para al otro
comun = bl.EtasLearner(cat)
a, sa = abre(OWForecastEvaluation)
b, sb = abre(OWForecastEvaluation)
for x in (a, b):
    x.insert_learner(0, comun)
    x.set_data(datos)
    x.handleNewSignals()
eventos(3)
a.halt()
espera(b)
check(sb["results"] is not None and comun.should_stop is None, "parar uno no estropea al otro, con el mismo Learner")
cierra(a, b)

# ---------------------------------------------------------------- Earthquake Forecast
print("- Earthquake Forecast")
lr = LogisticRegressionLearner()
modelo, resultados = lr(datos), motor.results
hoy = cat.end + 3600
w, out = abre(OWEarthquakeForecast)
w.clock = lambda: hoy
w.show()
pon(w, model=modelo, situation=ahora)
f = w.found
parecido(f.p, modelo(ahora, 1)[-1, 1], "la probabilidad de la última fila")
check(f.start == cat.end and f.end == cat.end + 20 * DIA, "el plazo empieza donde acaban los datos")
nombres = [n for n, _ in f.references]
check(nombres == ["Usual frequency", "Poisson"] and w.Warning.worth.is_shown() and "Nobody has checked" in str(w.Warning.worth),
      "sin evaluación también hay referencias, y avisa de que nadie lo ha comprobado")
parecido(dict(f.references)["Poisson"], bl.PoissonLearner(cat)(datos).p, "la de Poisson")
parecido(dict(f.references)["Usual frequency"], datos.Y.mean(), "la frecuencia habitual")
pon(w, results=resultados)
f = w.found
check({"Usual frequency", "Poisson", "Recent activity", "ETAS"} == {n for n, _ in f.references}, "con ella, las cuatro")
parecido(dict(f.references)["ETAS"], solo(ahora, 1)[-1, 1], "la de ETAS, ajustada con todas las filas")
pp = next(s.p for s in motor.methods if s.name == modelo.name)
k = np.argsort(np.abs(pp - f.p), kind="stable")[:max(int(.1 * len(pp)), 30)]
parecido(f.similar[3], motor.y[k].mean(), "lo que pasó con valores parecidos, a mano", .03)
veredicto = next(s for s in motor.methods if s.name == modelo.name).verdict()
check(f.status == veredicto and w.Warning.worth.is_shown(), "si no mejora a las referencias, avisa (%s)" % veredicto)
check(not w.Warning.old.is_shown() and not w.Warning.quake.is_shown(), "datos recientes: sin aviso")
t = out["forecast"]
check(len(t) == 5 and t.metas[0][0] == modelo.name and abs(t.X[0, 0] - f.p) < 1e-12, "salida: una fila por método")
todo = " ".join((w.verdict.text(), w.task_note.text(), w.data_note.text(), w.worth_note.text())).lower()
check(not re.search("alarm|danger|predict", todo) and "not a prediction" in w.limits_note.text(), "sin alarmas ni «predicción»")
hoy = cat.end + 5 * DIA
pon(w)
check("5 days ago" in str(w.Warning.old), "datos de hace 5 días: avisa")
hoy = cat.end + 25 * DIA
pon(w)
check("no longer a forecast" in str(w.Warning.old), "plazo terminado: lo dice")
hoy = cat.end
pon(w, model=solo)
check(w.found.status == fc.REFERENCE and not w.Warning.worth.is_shown() or w.found.status in (ev.UNKNOWN, ev.BETTER, ev.WORSE),
      "una referencia como modelo")
otros, luego = pide(target=4.5)
pon(w, model=lr(otros), situation=luego)
check(w.found.status == fc.OTHER and "another forecast" in str(w.Warning.worth), "evaluación de otro pronóstico: no se usa")
pon(w, model=modelo)
check(out["forecast"] is None and "different forecasts" in " ".join(mensajes(w)), "modelo de otra magnitud: no se mezcla")
cerca = pide(zone=bl.Zone("circle", lat=24, lon=121.5, km=60))[1]
pon(w, model=solo, situation=cerca, results=None)
check(out["forecast"] is None and w.Error.active, "ETAS de otra zona: no se mezcla")
pon(w, model=modelo, situation=datos)
check("already have their answer" in " ".join(mensajes(w)), "la tabla Features en vez de Current Situation")
pon(w, situation=ahora[:0])
check(out["forecast"] is None and w.Error.active, "sin filas")
pon(w, model=MeanLearner()(Table("housing")), situation=ahora)
check("Yes or No" in " ".join(mensajes(w)), "modelo de regresión")
pon(w, model=None, situation=None)
check(out["forecast"] is None and not mensajes(w), "sin entradas, nada")
# filas por sismo: ahora no acaba de haber uno
por_sismo, situacion = pide(every=0)
pon(w, model=lr(por_sismo), situation=situacion)
check(w.Warning.quake.is_shown(), "modelo que solo ha visto momentos con sismo: avisa")
pon(w, model=bl.EtasLearner(cat)(por_sismo))
check(not w.Warning.quake.is_shown(), "a ETAS no le afecta")
cierra(w)
nunca = fc.make(MajorityLearner()(datos), ahora, None)
check(0 < nunca.p < 1 and nunca.similar is None, "modelo constante")
lanza(LocalizedError, lambda: fc.make(modelo, None), "sin situación")

# ---------------------------------------------------------------- 20.000 filas sin pararse
print("- Pausas")
grande = catalogo_etas(3, dias=36500, mu=.29)
muchas, ultima = pide(grande, every=0, target=5.5, horizon=30)
tabla_grande = to_table(grande)
marcas = []
reloj = QTimer()
reloj.timeout.connect(lambda: marcas.append(time.perf_counter()))
reloj.start(0)
w, out = abre(OWForecastEvaluation)
v, sal = abre(OWSeismicBaselines)
for x in (w, v):
    x.show()
w.insert_learner(0, LogisticRegressionLearner())
eventos(20)
del marcas[:]
pon(v, data=muchas, catalog=tabla_grande)
pon(w, data=muchas, catalog=tabla_grande)
pausa = np.diff(marcas).max()
check(len(muchas) >= 20000 and out["results"] is not None and pausa < .2, "%d filas: mayor pausa %.2f s" % (len(muchas), pausa))
reloj.stop()
cierra(w, v)
fin()
