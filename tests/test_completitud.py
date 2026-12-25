# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""b, su error y la magnitud de completitud, frente a valores conocidos."""
import numpy as np

from _util import catalogo, check, fin, magnitudes, parecido, T0, DIA
from orangecontrib.orange_gualbe_eqp.core import completeness as c

# -- a mano: magnitudes 3.0, 3.1, 3.2, 3.5 -> media 3.2, exceso 0.2
m = np.array([3.0, 3.1, 3.2, 3.5])
f = c.fit(m, 3.0, .1)
parecido(f.b, np.log(1 + .1 / .2) / (np.log(10) * .1), "b con redondeo, a mano (1,761)", 1e-12)
parecido(f.b, 1.7609125905568124, "b es 10·log10(1,5)", 1e-12)
parecido(f.sigma, np.log(10) * f.b ** 2 * np.sqrt((.04 + .01 + 0 + .09) / 12),
         "error de Shi y Bolt, a mano", 1e-12)
parecido(f.a, np.log10(4) + f.b * 3, "a: los 4 sismos son los de M ≥ 3", 1e-12)
parecido(f.expected(3.0), 4, "la recta da 4 sismos en la magnitud de corte")
parecido(c.b_from_mean(.2, 0), 1 / (.2 * np.log(10)), "sin redondeo es la fórmula de Aki", 1e-12)
parecido(c.b_from_mean(.2, 1e-7), c.b_from_mean(.2, 0), "y es su límite", 1e-5)

# -- sin la corrección, el b sale mal (fallo de la base)
m = magnitudes(200000, b=1.0, mc=3.0)
f = c.fit(m, 3.0, .1)
check(abs(f.b - 1) < .01, "recupera b = 1 con magnitudes redondeadas (%.3f)" % f.b)
ingenuo = 1 / (np.log(10) * (m.mean() - 3.0))
check(ingenuo > 1.1, "sin corregir el redondeo saldría %.3f" % ingenuo)
for b in (.7, 1.3):
    f = c.fit(magnitudes(100000, b=b, semilla=3), 3.0, .1)
    check(abs(f.b - b) < 4 * f.sigma + .003, "recupera b = %.1f (%.3f ± %.3f)" % (b, f.b, f.sigma))
f = c.fit(magnitudes(100000, paso=.5, semilla=4), 3.0, .5)
check(abs(f.b - 1) < .02, "también con redondeo a 0,5 (%.3f)" % f.b)
bs = [c.fit(magnitudes(400, semilla=i), 3.0, .1) for i in range(300)]
real, dicho = np.std([x.b for x in bs]), np.mean([x.sigma for x in bs])
check(abs(real / dicho - 1) < .12, "el error típico es el que se observa (%.4f y %.4f)"
      % (real, dicho))

# -- b con diferencias positivas
b, n = c.b_positive(magnitudes(100000, semilla=5), .1)
check(abs(b - 1) < .02 and n > 30000, "b-positivo recupera b = 1 (%.3f, %d diferencias)" % (b, n))
m = magnitudes(60000, semilla=6, mc=2.0)
rng = np.random.default_rng(0)
umbral = 2.0 + 2 * np.abs(np.sin(np.arange(60000) / 9000))       # la red pierde pequeños a ratos
m = m[m >= umbral]
check(abs(c.b_positive(m, .1)[0] - 1) < .05 and c.fit(m, 2.0, .1).b < .75,
      "y resiste una completitud cambiante (%.2f, frente a %.2f)"
      % (c.b_positive(m, .1)[0], c.fit(m, 2.0, .1).b))

# -- redondeo de las magnitudes
for paso in (.01, .1, .2, .5, 1.0):
    parecido(c.magnitude_step(magnitudes(2000, paso=paso)), paso, "reconoce el paso %g" % paso)
parecido(c.magnitude_step([4.0]), .1, "con un sismo, una décima")
check((c.bins([3.95, 3.949, 4.049, 4.05], .1) == [40, 39, 40, 41]).all(), "intervalos centrados")
check((c.bins(np.round(np.arange(0, 9, .1), 6), .1) == np.arange(90)).all(),
      "0,1 en binario no cambia de intervalo")

# -- completitud conocida: por debajo de 3,0 la detección cae de forma gradual
rng = np.random.default_rng(1)
m = magnitudes(60000, mc=1.5, semilla=7)
visto = rng.uniform(size=len(m)) < np.where(m >= 2.95, 1, np.exp(-((3.0 - m) / .35) ** 2 * 1.5))
m = m[visto]
h = c.Histogram(m, .1)
for metodo, tol in (("maxc", .25), ("gft", .35), ("mbs", .25)):
    v, s = h.mc(metodo, 100)
    check(abs(v - 3.0) <= tol, "%s encuentra la completitud 3,0 (%.1f ± %.2f)" % (metodo, v, s))
    check(s < .3, "%s: error por remuestreo razonable" % metodo)
    b = c.fit(m, v, .1).b
    check(abs(b - 1) < .1, "%s: b desde ahí %.2f" % (metodo, b))
check(c.fit(m, 1.5, .1).b < .8, "por debajo de la completitud el b es engañoso (%.2f)"
      % c.fit(m, 1.5, .1).b)

# bondad del ajuste, a mano: con los recuentos exactos de una recta, 100 %
exacto = np.diff(-np.r_[10 ** (5 - .1 * np.arange(40)), 0])
r = c.goodness(exacto, .1)[0]
check(r[0] > 99.9, "una recta perfecta da R = 100 (%.2f)" % r[0])

# -- la completitud en el tiempo
m1, m2 = magnitudes(3000, mc=4.0, semilla=8), magnitudes(3000, mc=3.0, semilla=9)
t = T0 + np.arange(6000) * DIA
v = c.mc_in_time(t, np.r_[m1, m2], .1, "maxc", 500)
check(abs(np.median(v[:8, 2]) - 4.2) < .15 and abs(np.median(v[-8:, 2]) - 3.2) < .15,
      "la completitud baja de 4 a 3 a mitad del catálogo")
d = c.complete_since(v, 3.3, .1)
check(d is not None and 2900 <= (d - T0) / DIA <= 3800, "y se sabe desde cuándo es completo en 3,3")
check(c.complete_since(v, 5.0, .1) is None, "si siempre lo fue, no hay fecha")
check(np.isnan(c.complete_since(v, 2.0, .1)), "si ni al final lo es, tampoco")

# -- casos límite
for nombre, x in (("vacío", []), ("un sismo", [4.0]), ("iguales", [4.0] * 200),
                  ("sin magnitud", [np.nan] * 5)):
    h = c.Histogram(np.array(x, float), .1)
    vs = [h.mc(k, 10)[0] for k in c.METHODS]
    f = c.fit(np.array(x, float), 4.0, .1)
    check(np.isnan(f.b), "%s: b falta, no es infinito ni cero (completitud %s)" % (nombre, vs))
check(len(c.mc_in_time(np.array([]), np.array([]), .1, "maxc", 100)) == 0, "sin ventanas, vacío")
fin()
