# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Indicadores: a mano, frente a otra implementación hecha fila a fila, y sin usar el futuro."""
import time

import numpy as np

from _util import DIA, T0, catalogo, check, con_replicas, fin, lanza, parecido
from orangecontrib.orange_gualbe_eqp.core import features as f
from orangecontrib.orange_gualbe_eqp.core.cancel import Cancelled
from orangecontrib.orange_gualbe_eqp.core.catalog import Catalog, from_table, to_table
from orangecontrib.orange_gualbe_eqp.core.geo import Zone
from orangecontrib.orange_gualbe_eqp.i18n import LocalizedError

LN10 = np.log(10)


def columna(r, nombre):
    return r.x[:, r.names.index(nombre)]


# -- a mano, con cinco sismos -----------------------------------------------------------------
dias = np.array([0, 10, 30, 40, 100.])
cat = Catalog(T0 + dias * DIA, [24, 24, 24, 24, 24], [121] * 5, [3.0, 4.0, 3.2, 4.5, 3.1],
              start=T0, end=T0 + 200 * DIA)
p = f.Params(3.0, 4.0, 15, n=5, characteristic=4.0, step=.1)
r = f.compute(cat, p)
check(len(r.time) == 2 and r.time[0] == T0 + 100 * DIA and r.time[1] == cat.end,
      "la primera fila es el quinto sismo, y la última, el final del periodo")
parecido(columna(r, "T"), [100, 200], "T: días desde el primero de la ventana")
parecido(columna(r, "Mean magnitude"), [3.56, 3.56], "magnitud media")
b = np.log(1 + .1 / .56) / (LN10 * .1)
parecido(columna(r, "b"), [b, b], "b con la corrección del redondeo", 1e-12)
parecido(columna(r, "a")[0], np.log10(5) + 3 * b, "a", 1e-12)
parecido(columna(r, "dM")[0], 4.5 - (np.log10(5) + 3 * b) / b, "ΔM: observada menos esperada", 1e-12)
raiz = sum(10 ** ((11.8 + 1.5 * m) / 2) for m in (3.0, 4.0, 3.2, 4.5, 3.1))
parecido(columna(r, "log dE1/2")[0], np.log10(raiz / 100), "raíz de la energía por día", 1e-12)
parecido(columna(r, "mu")[0], 30, "μ: 30 días entre los dos de M ≥ 4")
check(np.isnan(columna(r, "c")[0]), "c falta con dos característicos (no es 0)")
check(np.isnan(columna(r, "x1")[0]), "x1 falta si no hay cuatro sismos más de historia")
parecido(columna(r, "x6"), [3.1, np.nan], "x6 falta si no hubo sismos en 7 días (no es 0)")
parecido(columna(r, "x7")[0], 10 ** -b, "x7 = P(M ≥ 4) con referencia 3", 1e-12)
parecido(columna(r, "Days since target"), [60, 160], "días desde el último M ≥ 4")
parecido(columna(r, "Events 90 d"), [3, 0], "sismos en (t − 90 días, t]")
check(np.isnan(columna(r, "Events 365 d")).all(), "sin un año de historia, el recuento anual falta")
check(list(r.y) == [0, 0] and list(r.finished) == [True, False],
      "sin sismo en 15 días la clase es No, y la última fila aún no la tiene")

# -- todos frente a la definición, fila a fila ------------------------------------------------
cat, _ = con_replicas(400, semilla=3)
N = 30


def definicion(cat, t, p):
    """Las fórmulas tal cual, solo con lo anterior a t."""
    en = np.flatnonzero((cat.time <= t) & (np.floor(cat.mag / .1 + .5 + 1e-7) >= round(p.mref / .1)))
    v = en[-p.n:]
    m, tt = cat.mag[v], cat.time[v]

    def bml(w):
        return np.log(1 + .1 / (cat.mag[w].mean() - p.mref)) / (LN10 * .1) if len(w) == p.n else np.nan
    o = {"b": bml(v)}
    o["a"] = np.log10(p.n) + o["b"] * p.mref
    acumulado = np.array([(m >= x - 1e-6).sum() for x in m])
    if p.fit == "ls":
        pend, corte = np.polyfit(m, np.log10(acumulado), 1)
        o["b"], o["a"] = -pend, corte
    o["eta"] = ((np.log10(acumulado) - (o["a"] - o["b"] * m)) ** 2).sum() / (p.n - 1)
    o["dM"] = m.max() - o["a"] / o["b"]
    if p.fit == "ml":
        o["sigma b"] = LN10 * o["b"] ** 2 * np.sqrt(((m - m.mean()) ** 2).sum() / (p.n * (p.n - 1)))
    o["T"] = (t - tt[0]) / DIA
    o["Mean magnitude"] = m.mean()
    o["log dE1/2"] = np.log10(np.sqrt(10 ** (11.8 + 1.5 * m)).sum() / o["T"])
    g = np.diff(tt[m >= p.characteristic - 1e-6]) / DIA
    o["mu"] = g.mean() if len(g) else np.nan
    o["c"] = g.std(ddof=1) / g.mean() if len(g) > 1 else np.nan
    if p.fit == "ml":
        bs = [bml(en[len(en) - 4 * i - p.n:len(en) - 4 * i] if len(en) - 4 * i >= p.n else [])
              for i in range(6)]
        for i in range(5):
            o["x%d" % (i + 1)] = bs[i] - bs[i + 1]
    rec = cat.mag[en][cat.time[en] > t - 7 * DIA]
    o["x6"] = rec.max() if len(rec) else np.nan
    o["x7"] = min(10 ** (-o["b"] * (p.target - p.mref)), 1)
    for d in (7, 30, 90, 365):
        o["Events %d d" % d] = (cat.time[en] > t - d * DIA).sum() if t - d * DIA >= cat.start \
            else np.nan
    rec = cat.mag[en][cat.time[en] > t - 30 * DIA]
    o["Max magnitude 30 d"] = rec.max() if len(rec) else np.nan
    ano, mes = o["Events 365 d"], (cat.time[en] > t - 30 * DIA).sum()
    q = 30 / 365
    o["beta"] = (mes - ano * q) / np.sqrt(ano * q * (1 - q)) if ano and ano == ano else np.nan
    g = cat.time[(cat.time <= t) & (cat.mag >= p.target)]
    o["Days since target"] = (t - g[-1]) / DIA if len(g) else np.nan
    o["Last magnitude"] = m[-1]
    la, lo = np.radians(cat.lat[v]), np.radians(cat.lon[v])
    u = np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], 1)
    o["Spread"] = 6371 * np.sqrt(((u - u.mean(0)) ** 2).sum(1).mean())
    o["Mean depth"] = np.nanmean(cat.depth[v]) if np.isfinite(cat.depth[v]).any() else np.nan
    clase = ((cat.time > t) & (cat.time <= t + p.horizon * DIA) & (cat.mag >= p.target)).any()
    return o, float(clase), t + p.horizon * DIA <= cat.end


cat.depth = np.where(np.arange(len(cat)) % 7, 10 + np.arange(len(cat)) % 31, np.nan)
for fit in ("ml", "ls"):
    for every in (0, 7):
        p = f.Params(3.0, 5.0, 30, n=N, every=every, fit=fit)
        r = f.compute(cat, p)
        filas = np.unique(np.linspace(0, len(r.time) - 1, 120).astype(int))
        esperado = [definicion(cat, r.time[i], p) for i in filas]
        peor = {n: np.nanmax(np.abs(columna(r, n)[filas] - [o[n] for o, _, _ in esperado]))
                for n in r.names if n in esperado[0][0]}
        huecos = all((np.isnan(columna(r, n)[filas]) == np.isnan([o[n] for o, _, _ in esperado])).all()
                     for n in peor)
        mal = {n: v for n, v in peor.items() if v > 1e-6}
        check(not mal and huecos, "%s, %s: %d indicadores iguales a su definición en %d filas %s"
              % (fit, "cada 7 días" if every else "por sismo", len(peor), len(filas), mal or ""))
        check(all(r.y[i] == c and r.finished[i] == h for i, (_, c, h) in zip(filas, esperado)),
              "y la clase y el plazo también (%d Yes)" % r.y.sum())

# -- nada usa el futuro -------------------------------------------------------------------------
rng = np.random.default_rng(0)
for fit in ("ml", "ls"):
    for every in (0, 5):
        p = f.Params(3.0, 5.0, 30, n=N, every=every, fit=fit)
        r = f.compute(cat, p)
        malas = 0
        for q in (.2, .5, .8):
            corte = r.time[int(q * len(r.time))]
            antes = cat.time <= corte
            borrado = cat.subset(antes)
            borrado.end = corte
            despues = cat.subset(np.arange(len(cat)))
            despues.mag = np.where(antes, cat.mag, np.round(rng.uniform(2, 9, len(cat)), 2))
            despues.lat = np.where(antes, cat.lat, rng.uniform(-80, 80, len(cat)))
            for otro in (borrado, despues):
                s = f.compute(otro, p)
                n = int((r.time <= corte).sum())
                igual = (s.time[:n] == r.time[:n]).all() and np.allclose(
                    s.x[:n], r.x[:n], rtol=0, atol=1e-12, equal_nan=True)
                malas += not igual
        check(not malas, "%s, cada %s: borrar o cambiar lo posterior no cambia ni un indicador"
              % (fit, every or "sismo"))

# -- la clase ------------------------------------------------------------------------------------
cat = Catalog(T0 + np.array([0, 1, 2, 3, 4, 14, 14.0001]) * DIA, [24, 24, 24, 24, 24, 24, 30],
              [121] * 7, [3, 3, 3.1, 3, 3, 5.0, 6.0], start=T0, end=T0 + 30 * DIA)
r = f.compute(cat, f.Params(3, 5.0, 10, n=5))
check(r.y[0] == 1, "un sismo justo al final del plazo cuenta, con M igual al umbral")
r = f.compute(cat, f.Params(3, 5.5, 10, n=5))
check(r.y[0] == 0, "y uno que llega 9 segundos tarde, no")
r = f.compute(cat, f.Params(3, 5.5, 11, n=5, zone=Zone("circle", lat=24, lon=121, km=50)))
check(r.y[0] == 0, "fuera de la zona no cuenta")
check(np.isnan(columna(f.compute(cat, f.Params(3, 5.0, 10, n=5)), "Days since target")[0]),
      "sin ninguno anterior, los días desde el último faltan (no son 0)")
r = f.compute(cat, f.Params(3, 5.0, 10, n=5, every=1))
check((np.diff(r.time) == DIA).all() and r.finished.sum() == 17 and (~r.finished).sum() == 10,
      "por días: 17 filas con clase y 10 en curso, la última al final del periodo")

# -- tablas -------------------------------------------------------------------------------------
cat, _ = con_replicas(400, semilla=3)
leido, _ = from_table(to_table(cat))
for every in (0, 7):
    p = f.Params(3.0, 5.0, 30, n=N, every=every)
    datos, ahora = f.tables(leido, p, f.compute(leido, p), "prueba")
    receta = datos.attributes[f.FEATURES_KEY]
    check(datos.domain == ahora.domain and np.isnan(ahora.Y).all() and not np.isnan(datos.Y).any()
          and len(ahora) >= 1, "tabla con clase (%d) y situación actual sin ella (%d)"
          % (len(datos), len(ahora)))
    check(receta["gap_days"] == 30 and receta["target_magnitude"] == 5 and receta["every_days"] == every
          and not receta["uses_future"], "la receta dice el plazo y cuántos días dejar libres")
    if not every:
        parecido(datos.get_column("Magnitude"), np.array(
            [leido.mag[np.flatnonzero(leido.time == t)[-1]] for t in datos.get_column("Time")]),
            "cada fila lleva la magnitud de su sismo")

# -- robustez -----------------------------------------------------------------------------------
p = f.Params(3, 5, 30)
for nombre, c in (("vacío", catalogo(0)), ("de un sismo", catalogo(1)), ("de 49", catalogo(49))):
    lanza(LocalizedError, lambda c=c: f.compute(c, p), "catálogo " + nombre, "window needs 50")
c = catalogo(200)
c.mag[:] = 3.0
r = f.compute(c, p)
check(np.isnan(columna(r, "b")).all() and np.isfinite(columna(r, "T")).all(),
      "magnitudes iguales: b falta, lo demás se calcula")
c = catalogo(200)
c.mag[::3] = np.nan
c.time[50:120] = c.time[50]
r = f.compute(c, p)
check(np.isfinite(columna(r, "b")).all() and len(np.unique(r.time)) == len(r.time),
      "con huecos y fechas repetidas, una fila por instante")
lanza(LocalizedError, lambda: f.compute(c, f.Params(3, 5, 0)), "horizonte 0", "horizon")
lanza(LocalizedError, lambda: f.compute(c, f.Params(3, 5, 30, every=1e-4)), "paso diminuto", "rows")
lanza(Cancelled, lambda: f.compute(c, p, should_stop=lambda: True), "se puede parar")

c = catalogo(100000, 20000)
t0 = time.time()
r = f.compute(c, f.Params(3, 6, 30))
t1 = time.time() - t0
check(t1 < 15 and len(r.time) > 99000, "100.000 sismos en %.1f s" % t1)
fin()
