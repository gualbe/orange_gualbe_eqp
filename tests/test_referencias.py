# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Las referencias: contra cuentas hechas de otra manera, contra simulaciones y sin ver el futuro."""
import math
import pickle

import numpy as np

from _util import DIA, T0, catalogo, check, fin, lanza, parecido
from _simula import catalogo_etas, descendencia, etas as simula

from Orange.data import Domain, Table
from Orange.evaluation import AUC, TestOnTrainingData
from orangecontrib.orange_gualbe_eqp.core import baselines as bl
from orangecontrib.orange_gualbe_eqp.core import etas
from orangecontrib.orange_gualbe_eqp.core import features as ft
from orangecontrib.orange_gualbe_eqp.core.geo import Zone
from orangecontrib.orange_gualbe_eqp.i18n import LocalizedError


def tabla(cat, **kw):
    p = ft.Params(**dict(dict(mref=3.0, target=5.0, horizon=30, n=30), **kw))
    return ft.tables(cat, p, ft.compute(cat, p))


def si(modelo, filas):
    return modelo(filas, 1)[:, 1]


cat = catalogo_etas(5, dias=4000, mu=.2)
datos, ahora = tabla(cat)
ref = cat.mag > 2.95
hasta = np.asarray(datos.metas[:, 0], float).max()

# - frecuencia y Poisson, a mano -
parecido(si(bl.FrequencyLearner()(datos), ahora), np.full(len(ahora), datos.Y.mean()), "frecuencia")
m = cat.mag[cat.time <= hasta]
b = math.log10(1 + .1 / (m.mean() - 3.0)) / .1                     # b con el redondeo de 0,1
tasa = len(m) / ((hasta - cat.start) / DIA)
parecido(si(bl.PoissonLearner(cat)(datos), ahora[:1]), [1 - math.exp(-tasa * 10 ** (-2 * b) * 30)],
         "Poisson con Gutenberg-Richter, a mano")
zona = Zone("circle", lat=24, lon=121.5, km=60)
en_zona = tabla(cat, zone=zona, target=4.0)[0]
dentro = zona.contains(cat.lat, cat.lon) & (cat.time <= hasta)
mz = cat.mag[dentro]
bz = math.log10(1 + .1 / (mz.mean() - 3.0)) / .1
fin_z = np.asarray(en_zona.metas[:, 0], float).max()
parecido(si(bl.PoissonLearner(cat)(en_zona), en_zona[:1]),
         [1 - math.exp(-len(mz) / ((fin_z - cat.start) / DIA) * 10 ** (-bz) * 30)], "y solo con los de la zona")
parecido(si(bl.PoissonLearner()(datos), ahora[:1]), [datos.Y.mean()], "sin catálogo, la frecuencia")
hueco = catalogo_etas(5, dias=4000, mu=.2)
hueco = hueco.subset((hueco.time < T0 + 1000 * DIA) | (hueco.time > T0 + 2000 * DIA))
hueco.gaps = [(T0 + 1000 * DIA, T0 + 2000 * DIA)]
con_hueco = tabla(hueco)[0]
modelo = bl.PoissonLearner(hueco)(con_hueco)
fin_h = np.asarray(con_hueco.metas[:, 0], float).max()
parecido(modelo.describe()[0][1], (hueco.time <= fin_h).sum() / ((fin_h - T0) / DIA - 1000) * 365.25,
         "un hueco sin observar no baja la tasa", 1e-6)

# - actividad reciente: la mayor de 7 días y una logística como la de scikit-learn -
from sklearn.linear_model import LogisticRegression  # noqa: E402
modelo = bl.RecentLearner(cat)(datos)
t = np.asarray(datos.metas[:, 0], float)
x = np.array([max([v for v in cat.mag[(cat.time > a - 7 * DIA) & (cat.time <= a)]], default=2.9) for a in t]) - 3
parecido(modelo.recent(datos), x, "la mayor magnitud de los últimos 7 días", 1e-9)
sk = LogisticRegression(C=1e6, tol=1e-10, max_iter=1000).fit(x[:, None], datos.Y)
parecido(si(modelo, datos), sk.predict_proba(x[:, None])[:, 1], "logística igual que scikit-learn", 1e-4)
parecido(si(bl.RecentLearner()(datos), datos), si(modelo, datos), "sin catálogo la toma de la columna x6", 1e-9)
quince = bl.RecentLearner(cat, days=15)(datos)
check(si(quince, datos).std() > 0 and quince.recent(datos).mean() > x.mean(), "con otros días, otra ventana")
lanza(LocalizedError, lambda: bl.RecentLearner(days=15)(datos), "sin catálogo y con 15 días, lo pide")
sin_clase = datos.transform(Domain(datos.domain.attributes, None, datos.domain.metas))
for hace in (bl.FrequencyLearner(), bl.PoissonLearner(cat), bl.RecentLearner(cat), bl.EtasLearner(cat)):
    lanza(LocalizedError, lambda: hace(sin_clase), "%s sin clase: el motivo, traducible" % hace.name)
motivos = []
for hace in (bl.PoissonLearner, bl.RecentLearner):
    try:
        hace(cat.subset(np.arange(9)))(datos)
    except LocalizedError as e:
        motivos.append(str(e))
check(len(motivos) == 2 and motivos[0] == motivos[1] and "only 9 earthquakes" in motivos[0], "con 9 sismos, Poisson y actividad reciente dicen lo mismo: %s" % motivos[:1])
a, k = bl.logistic(np.r_[np.zeros(50), np.ones(50)], np.r_[np.zeros(50), np.ones(50)])
check(np.isfinite([a, k]).all() and 1 / (1 + math.exp(-(a + k))) > .99, "clases separadas del todo: no se desborda")

# - ETAS: la suma de exponenciales es la de todos los pares -
rng = np.random.default_rng(1)
d, mag = simula(rng, 1500, mu=.3)
for c, p in ((.01, 1.2), (1e-4, .8), (2.0, 2.5)):
    w = 10 ** (.8 * (mag - 3))
    pares = np.array([(w[:i] * (d[i] - d[:i] + c) ** -p).sum() for i in range(len(d))])
    suma = etas.excitation(d, w, d) @ etas._coefficients(c, p)
    check(np.allclose(suma, pares, rtol=1e-3), "suma de pares con c=%g y p=%g (error %.0e)" % (
        c, p, np.max(np.abs(suma[1:] / pares[1:] - 1))))
from scipy.integrate import quad  # noqa: E402
for c, p in ((.01, 1.2), (.01, 1.0), (.5, .7)):
    parecido(etas.area(20, c, p), quad(lambda v: (v + c) ** -p, 0, 20, points=[c, 1])[0], "integral de Omori, p=%g" % p, 1e-6)


def verosimilitud(mu, k, alpha, c, p):
    w = k * 10 ** (alpha * (mag - 3))
    tasa_ = [mu + (w[:i] * (d[i] - d[:i] + c) ** -p).sum() for i in range(len(d))]
    return np.log(tasa_).sum() - mu * 1500 - sum(
        wi * ((1500 - ti + c) ** (1 - p) - c ** (1 - p)) / (1 - p) for wi, ti in zip(w, d))


f = etas.fit(d, mag, 1.0, 3.0, [(0, 1500)])
mejor = verosimilitud(f.mu, f.k, f.alpha, f.c, f.p)
parecido(f.loglik, mejor, "la verosimilitud es la de Ogata (1988), par a par", .05)
peores = [verosimilitud(*(v * (s if i == j else 1) for j, v in enumerate((f.mu, f.k, f.alpha, f.c, f.p))))
          for i in range(5) for s in (.97, 1.03)]
check(max(peores) < mejor + 1e-3, "y ningún parámetro mejora al moverlo un 3 %")

# - recupera los parámetros de catálogos simulados -
verdad = dict(mu=.3, alpha=.8, c=.01, p=1.2, branching=.6)
z = {n: [] for n in verdad}
valores = {n: [] for n in verdad}
for semilla in range(30):
    d1, m1 = simula(np.random.default_rng(100 + semilla), 3000, mu=.3, rama=.6, alpha=.8, c=.01, p=1.2)
    g = etas.fit(d1, m1, 1.0, 3.0, [(0, 3000)])
    for n, v in verdad.items():
        valores[n].append(getattr(g, n))
        z[n].append((getattr(g, n) - v) / g.errors[n])
for n, v in verdad.items():
    centro = np.median(valores[n])
    cerca = np.mean(np.abs(z[n]) < 1.96)
    check(abs(centro / v - 1) < .12 and cerca >= .77,
          "ETAS recupera %s: %.3f (era %g); el intervalo del 95 %% lo contiene en el %.0f %%" % (n, centro, v, 100 * cerca))
azar = catalogo(800)
g = etas.fit(azar.time / DIA, azar.mag, 1.0, 3.0, [(azar.start / DIA, azar.end / DIA)])
check(not g.clustered, "sin réplicas, se queda en Poisson")
lanza(LocalizedError, lambda: etas.fit(d[:30], mag[:30], 1, 3, [(0, 100)]), "con 30 sismos no ajusta")
enjambre = np.sort(np.r_[rng.uniform(0, 1000, 200), 500 + rng.normal(0, 30, 300)])
lanza(LocalizedError, lambda: etas.fit(enjambre, 3 + rng.exponential(.43, 500), 1, 3, [(0, 1000)]),
      "con un enjambre, que no son réplicas, no converge y lo dice", "converge")

# - la probabilidad, frente a simular el futuro -
k = .6 * .2 * .2 * .01 ** .2
modelo = etas.Etas(.2, k, .8, .01, 1.2, 1.0, 3.0)
for historia, mh, objetivo, dias in ((([0, 5, 9.9]), [5.5, 3.2, 4.5], 5.0, 30.0), ([9.99], [7.0], 5.0, 1.0),
                                     ([9.0], [6.0], 4.0, 7.0)):
    h, mh = np.array(historia, float), np.array(mh)
    p1 = etas.probability(modelo, h, mh, np.array([10.0]), objetivo, dias)[0]
    n, veces = 12000, 0
    for _ in range(n):
        ks, partes = k * 10 ** (.8 * (mh - 3)), [rng.uniform(10, 10 + dias, rng.poisson(.2 * dias))]
        for ti, ki in zip(h, ks):
            g0, g1 = (10 - ti + .01) ** -.2, (10 + dias - ti + .01) ** -.2
            u = rng.random(rng.poisson(ki * (g0 - g1) / .2))
            partes.append(ti + (g0 - u * (g0 - g1)) ** -5 - .01)
        nuevo = np.concatenate(partes)
        mn = 3 + rng.exponential(1 / math.log(10), len(nuevo))
        _, resto = descendencia(rng, nuevo, mn, k, .8, .01, 1.2, 1.0, 3.0, 10 + dias)
        veces += (mn >= objetivo).any() or (resto >= objetivo).any()
    e = math.sqrt(p1 * (1 - p1) / n)
    check(abs(veces / n - p1) < 3.5 * e, "P(M ≥ %g en %g días) = %.4f; simulando, %.4f ± %.4f" % (
        objetivo, dias, p1, veces / n, e))
sin = etas.Etas(.2, 0, 0, .01, 1.1, 1.0, 3.0)
parecido(etas.probability(sin, d, mag, d[:3], 5.0, 30.0), [1 - math.exp(-.2 * .01 * 30)] * 3, "sin réplicas, la de Poisson")

# - nada mira al futuro -
corte = T0 + 2500 * DIA
filas = datos[np.asarray(datos.metas[:, 0], float) <= corte]
otro = catalogo_etas(77, dias=4000, mu=.5)
mezcla = lambda extra: type(cat)(
    np.r_[cat.time[cat.time <= corte], extra.time[extra.time > corte]],
    *(np.r_[getattr(cat, n)[cat.time <= corte], getattr(extra, n)[extra.time > corte]] for n in ("lat", "lon", "mag")),
    start=cat.start, end=cat.end)
for hace in (bl.PoissonLearner, bl.RecentLearner, bl.EtasLearner):
    p1, p2 = (si(hace(c)(filas), filas) for c in (cat, mezcla(otro)))
    check(np.array_equal(p1, p2) and np.isfinite(p1).all(), "%s: cambiar el futuro no cambia nada" % hace.name)
modelo = bl.EtasLearner(cat)(filas)
todas = si(modelo, datos)
check(np.allclose(todas[:len(filas)], si(modelo, filas)), "pronosticar más filas no cambia las anteriores")
desorden = rng.permutation(len(datos))
parecido(si(modelo, datos[desorden]), todas[desorden], "ni el orden de las filas", 1e-9)

# - como Learners de Orange -
for hace in (bl.FrequencyLearner(), bl.PoissonLearner(cat), bl.RecentLearner(cat), bl.EtasLearner(cat)):
    modelo = hace(datos)
    copia = pickle.loads(pickle.dumps(modelo))
    check(modelo.name == hace.name and np.array_equal(si(copia, ahora), si(modelo, ahora)), "%s se guarda" % hace.name)
r = TestOnTrainingData()(datos, [bl.EtasLearner(cat), bl.FrequencyLearner()])
check(not any(r.failed) and np.isfinite(AUC(r)).all() and AUC(r)[1] == .5, "sirven en Test and Score (AUC %s)" % np.round(AUC(r), 2))
lanza(LocalizedError, lambda: bl.EtasLearner()(datos), "ETAS sin catálogo lo pide", "Catalog")
lanza(LocalizedError, lambda: bl.PoissonLearner()(Table("heart_disease")), "datos que no son de Seismic Features")
lanza(LocalizedError, lambda: bl.EtasLearner(catalogo(100, dias=300))(datos), "catálogo que no llega a las filas",
      "cover")
fin()
