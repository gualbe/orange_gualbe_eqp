# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Separar los sismos independientes de sus precursores y réplicas.

Los dos métodos miran hacia delante: un sismo deja de ser «principal» porque *después* hubo otro
mayor. Quien vaya a predecir con el resultado estaría usando el futuro; para eso está la variante
``causal``, en la que cada sismo se decide solo con los anteriores.

Referencias
    Gardner y Knopoff (1974), BSSA 64, 1363-1367, tabla 1 (aquí, su ajuste habitual).
    Uhrhammer (1986), Earthquake Notes 57, 21; ventanas de Grünthal, según van Stiphout, Zhuang
        y Marsan (2012), CORSSA, doi:10.5078/corssa-52382934.
    Baiesi y Paczuski (2004), Phys. Rev. E 69, 066106.
    Zaliapin, Gabrielov, Keilis-Borok y Wong (2008), PRL 101, 018501; Zaliapin y Ben-Zion
        (2013), JGR 118, 2847-2864.
    Luen y Stark (2012), GJI 189, 691-700; Brown y Zhao (2002), Sankhya A 64, 611-625.
"""
import math
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from .cancel import check
from .catalog import DAY, YEAR
from .geo import EARTH_KM, chord, distance, unit

WINDOWS = ("gardner-knopoff", "uhrhammer", "gruenthal")
KINDS = ("Single", "Mainshock", "Foreshock", "Aftershock")
SINGLE, MAIN, FORE, AFTER = range(4)
THREADS = 4
MIN_KM = .1                      # dos epicentros en el mismo punto no están a distancia cero
SAMPLE = 20000                   # con estos basta para estimar ese 1 %
FALLBACK = .01                   # sin dos poblaciones: lo que solo pasa el 1 % de las veces al azar


def window(mag, name="gardner-knopoff"):
    """``(kilómetros, días)`` de la ventana de cada magnitud."""
    m = np.asarray(mag, float)
    if name == "gardner-knopoff":
        return 10 ** (.1238 * m + .983), \
            np.where(m >= 6.5, 10 ** (.032 * m + 2.7389), 10 ** (.5409 * m - .547))
    if name == "uhrhammer":
        return np.exp(-1.024 + .804 * m), np.exp(-2.87 + 1.235 * m)
    if name == "gruenthal":
        # bajo la raíz no puede haber un negativo: solo pasa con magnitudes menores que 0
        return np.exp(1.77 + np.sqrt(np.maximum(.037 + 1.02 * m, 0))), \
            np.where(m >= 6.5, 10 ** (2.8 + .024 * m),
                     np.exp(-3.95 + np.sqrt(np.maximum(.62 + 17.32 * m, 0))))
    raise ValueError(name)


class Clusters:
    """Grupo de cada sismo (numerados por fecha del primero) y su papel en él.

    ``kept`` son los independientes: los sueltos y el principal de cada grupo; en la variante
    causal, los que en su momento no dependían de ninguno anterior.
    """

    def __init__(self, root, mag, causal=False):
        root = np.asarray(root)
        n = len(root)
        _, first, group = np.unique(root, return_index=True, return_inverse=True)
        group = group.reshape(-1)
        rank = np.empty(len(first), int)
        rank[np.argsort(first, kind="stable")] = np.arange(len(first))
        self.group = rank[group] if n else np.zeros(0, int)
        self.size = np.bincount(self.group)[self.group] if n else np.zeros(0, int)
        index = np.arange(n)
        # el mayor de cada grupo; si empatan, el primero
        order = np.lexsort((index, -np.asarray(mag, float), self.group))
        starts = np.r_[True, np.diff(self.group[order]) > 0] if n else np.zeros(0, bool)
        self.main = order[starts][self.group] if n else np.zeros(0, int)
        self.kind = np.where(self.size == 1, SINGLE, np.where(
            index == self.main, MAIN, np.where(index < self.main, FORE, AFTER)))
        self.kept = index == root if causal else index == self.main

    @property
    def count(self):
        return int((np.bincount(self.group) > 1).sum()) if len(self.group) else 0


def gardner_knopoff(cat, name="gardner-knopoff", foreshock=1.0, causal=False, should_stop=None):
    """Del sismo mayor al menor, cada uno que siga libre se queda con los libres de su ventana.

    ``foreshock`` es la fracción de la ventana de tiempo que se mira hacia atrás. Con ``causal``
    se va por fechas: un sismo depende de uno anterior, independiente y no menor que él, si cae en
    su ventana.
    """
    n = len(cat)
    km, days = window(cat.mag, name)
    limit = chord(km) ** 2
    ahead = np.searchsorted(cat.time, cat.time + days * DAY, "right")
    behind = np.searchsorted(cat.time, cat.time - foreshock * days * DAY, "left")
    xyz = unit(cat.lat, cat.lon)
    root = np.full(n, -1)
    order = np.arange(n) if causal else np.lexsort((np.arange(n), -cat.mag))
    for step, i in enumerate(order):
        if not step % 2000:
            check(should_stop)
        if root[i] >= 0:
            continue
        root[i] = i
        lo, hi = (i + 1 if causal else behind[i]), ahead[i]
        free = np.flatnonzero(root[lo:hi] < 0) + lo
        if causal:
            free = free[cat.mag[free] <= cat.mag[i]]
        if len(free):
            near = ((xyz[free] - xyz[i]) ** 2).sum(1) <= limit[i]
            root[free[near]] = i
    return Clusters(root, cat.mag, causal)


# -- vecino más próximo ---------------------------------------------------------------------

class Neighbours:
    """Vecino anterior más próximo de cada sismo.

    ``eta = t · r^df · 10^(-b m)`` con t en años, r en km y m la magnitud del anterior; ``time``
    y ``space`` son sus dos factores normalizados (log10). El primer sismo no tiene vecino.
    """

    def __init__(self, parent, eta, time, space):
        self.parent, self.eta, self.time, self.space = parent, eta, time, space

    @property
    def valid(self):
        return self.parent >= 0


def nearest(cat, b=1.0, df=1.6, should_stop=None, progress=None, only=None):
    """``Neighbours`` con todos los pares, sin guardar más que una fila cada vez. ``only``: los
    sismos de los que se busca; por defecto, todos.

    Se minimiza ``eta^(2/df) = (t·10^(-b m))^(2/df) · r²``: evita una potencia por par. La
    distancia por el círculo máximo sale de la cuerda c por la serie de (2 asen c/2)², que solo
    puede quedarse corta: si el elegido está cerca, lo es también con la distancia exacta; si está
    lejos, se repasan con ella los pocos que aún podrían ganarle. El valor final se calcula
    siempre con la exacta. Todo en 32 bits, salvo que ``p`` sea tan grande que no quepa.
    """
    n = len(cat)
    parent = np.full(n, -1)
    if n < 2:
        empty = np.full(n, np.nan)
        return Neighbours(parent, empty, empty.copy(), empty.copy())
    p = 2 / df
    heavy = -b * p * (cat.mag - cat.mag.mean())
    gaps = np.diff(np.unique(cat.time))
    if not len(gaps):                                              # todos a la vez
        empty = np.full(n, np.nan)
        return Neighbours(parent, empty, empty.copy(), empty.copy())
    # extremos del producto, y de cada factor, en potencias de 10
    long, brief = np.log10(cat.time[-1] - cat.time[0]), np.log10(gaps.min())
    highest = max(p * long, 0) + max(heavy.max(), 0) + 8.7
    lowest = min(p * brief, 0) + min(heavy.min(), 0) + 2 * math.log10(MIN_KM)
    real = np.float32 if highest < 37 and lowest > -36 else np.float64
    xyz = (unit(cat.lat, cat.lon) * EARTH_KM).astype(real)
    x, y, z = (np.ascontiguousarray(c) for c in xyz.T)
    weight = (10 ** heavy).astype(real)
    before = np.searchsorted(cat.time, cat.time, "left")          # solo anteriores de verdad
    k = real(1 / (12 * EARTH_KM ** 2))
    k2 = real(12 ** 2 / 90)
    floor = real(MIN_KM ** 2)

    def work(part):
        d, r, s, t = (np.empty(n, real) for _ in range(4))
        for count, j in enumerate(part):
            if not count % 256:
                check(should_stop)
                if progress is not None and part[0] == wanted[0]:
                    progress(count / len(part))
            m = before[j]
            if not m:
                continue
            dd, rr, ss, tt = d[:m], r[:m], s[:m], t[:m]
            np.subtract(x[:m], x[j], out=dd)
            np.multiply(dd, dd, out=rr)
            for c in (y, z):
                np.subtract(c[:m], c[j], out=dd)
                np.multiply(dd, dd, out=dd)
                np.add(rr, dd, out=rr)
            np.multiply(rr, k, out=dd)                             # c²/12, con radio 1
            np.multiply(dd, k2, out=ss)
            np.add(ss, 1, out=ss)
            np.multiply(ss, dd, out=ss)
            np.add(ss, 1, out=ss)
            np.multiply(rr, ss, out=rr)
            np.maximum(rr, floor, out=rr)
            np.subtract(cat.time[j], cat.time[:m], out=tt, casting="unsafe")
            if df == 1.6:                                          # t^1,25 = t·raíz cuarta de t
                np.sqrt(tt, out=ss)
                np.sqrt(ss, out=ss)
                np.multiply(tt, ss, out=tt)
            else:
                np.power(tt, real(p), out=tt)
            np.multiply(rr, tt, out=rr)
            np.multiply(rr, weight[:m], out=rr)
            i = rr.argmin()
            # la serie se queda corta en distancias enormes: si gana uno de esos, cuenta exacta
            if abs(x[i] - x[j]) + abs(y[i] - y[j]) + abs(z[i] - z[j]) > EARTH_KM / 2:
                exact = distance(cat.lat[i], cat.lon[i], cat.lat[j], cat.lon[j]) ** 2
                short = max((x[i] - x[j]) ** 2 + (y[i] - y[j]) ** 2 + (z[i] - z[j]) ** 2, floor)
                # la serie nunca da menos que la cuerda: con esto no se escapa ninguno
                near = np.flatnonzero(rr <= rr[i] * (exact / short) * 1.0001)
                exact = distance(cat.lat[near], cat.lon[near], cat.lat[j], cat.lon[j])
                i = near[(df * np.log10(np.maximum(exact, MIN_KM)) - b * cat.mag[near]
                          + np.log10(cat.time[j] - cat.time[near])).argmin()]
            parent[j] = i

    wanted = range(n) if only is None else np.sort(only)
    if n < 3000:
        work(wanted)
    else:
        with ThreadPoolExecutor(THREADS) as pool:
            for f in [pool.submit(work, wanted[i::THREADS]) for i in range(THREADS)]:
                f.result()
    has = parent >= 0
    i = parent[has]
    years = (cat.time[has] - cat.time[i]) / YEAR
    km = np.maximum(distance(cat.lat[has], cat.lon[has], cat.lat[i], cat.lon[i]), MIN_KM)
    time, space, eta = (np.full(n, np.nan) for _ in range(3))
    time[has] = np.log10(years) - b * cat.mag[i] / 2
    space[has] = df * np.log10(km) - b * cat.mag[i] / 2
    eta[has] = time[has] + space[has]
    return Neighbours(parent, eta, time, space)


class Mixture:
    """Dos normales ajustadas a log10(eta): la de las réplicas (menor) y la de fondo."""

    def __init__(self, weights, means, sds):
        self.weights, self.means, self.sds = weights, means, sds

    @property
    def separation(self):
        """D de Ashman, Bird y Zepf (1994): por debajo de 2 no hay dos poblaciones claras."""
        return math.sqrt(2) * abs(self.means[1] - self.means[0]) \
            / math.sqrt(self.sds[0] ** 2 + self.sds[1] ** 2)

    @property
    def bimodal(self):
        return self.separation > 2 and min(self.weights) > .02

    def density(self, x, i):
        return self.weights[i] / (self.sds[i] * math.sqrt(2 * math.pi)) \
            * np.exp(-.5 * ((np.asarray(x, float) - self.means[i]) / self.sds[i]) ** 2)

    @property
    def threshold(self):
        """Donde un sismo es igual de probable en las dos, entre las dos medias."""
        x = np.linspace(self.means[0], self.means[1], 4001)
        over = self.density(x, 1) >= self.density(x, 0)
        return float(x[over.argmax()]) if over.any() else float(x[-1])


def mixture(values, iterations=500):
    """``Mixture`` por el algoritmo EM (Hicks, 2011, y Zaliapin y Ben-Zion, 2013)."""
    v = np.asarray(values, float)
    v = v[np.isfinite(v)]
    if len(v) < 20 or v.std() < 1e-9:
        return None
    best = None
    for low, high in ((5, 60), (20, 80), (40, 90)):              # el EM depende de dónde empieza
        mean = np.percentile(v, (low, high))
        sd = np.full(2, v.std() / 2)
        w = np.array([.5, .5])
        last = -np.inf
        for _ in range(iterations):
            logs = np.log(w) - np.log(sd) - .5 * ((v[:, None] - mean) / sd) ** 2
            top = logs.max(1)
            total = top + np.log(np.exp(logs - top[:, None]).sum(1))
            r = np.exp(logs - total[:, None])
            nk = np.maximum(r.sum(0), 1e-9)
            w = np.maximum(nk / len(v), 1e-12)
            mean = (r * v[:, None]).sum(0) / nk
            sd = np.sqrt(np.maximum((r * (v[:, None] - mean) ** 2).sum(0) / nk, 1e-4))
            like = total.mean()
            if like - last < 1e-8:
                break
            last = like
        order = np.argsort(mean)
        if best is None or like > best[0]:
            best = like, Mixture(w[order], mean[order], sd[order])
    return best[1]


def shuffled(cat, seed=0):
    """El mismo catálogo sin agrupación en el tiempo: fechas al azar en el periodo y magnitudes
    barajadas, con los mismos epicentros."""
    rng = np.random.default_rng(seed)
    out = cat.subset(np.arange(len(cat)))
    out.time = np.sort(rng.uniform(cat.start, cat.end, len(cat)))
    out.gaps = []
    where = rng.permutation(len(cat))
    out.lat, out.lon, out.mag = cat.lat[where], cat.lon[where], cat.mag[rng.permutation(len(cat))]
    return out


def families(neighbours, threshold, mag, causal=False):
    """``Clusters`` al cortar los vínculos de ``log10(eta)`` igual o mayor que el umbral."""
    n = len(neighbours.parent)
    with np.errstate(invalid="ignore"):
        tied = neighbours.valid & (neighbours.eta < threshold)
    root = np.where(tied, neighbours.parent, np.arange(n))
    while True:                                                  # cada paso dobla el salto
        up = root[root]
        if (up == root).all():
            break
        root = up
    return Clusters(root, mag, causal)


# -- ¿queda algo que no sea Poisson? --------------------------------------------------------

class PoissonTest:
    def __init__(self, n, intervals, counts, chi2, p_chi2, ks, p_ks):
        self.n, self.intervals, self.counts = n, intervals, counts
        self.chi2, self.p_chi2, self.ks, self.p_ks = chi2, p_chi2, ks, p_ks

    @property
    def p(self):
        """Valor p conjunto de las dos pruebas (Bonferroni)."""
        return min(1.0, 2 * min(self.p_chi2, self.p_ks))


def poisson_test(time, start, end):
    """¿Son compatibles las fechas con un proceso de Poisson de tasa constante?

    Dado el número de sismos, serían uniformes en el periodo. Se contrasta de dos maneras: la
    dispersión del recuento por intervalos (ve los grupos) y Kolmogorov-Smirnov (ve las
    tendencias). ``None`` si hay menos de 20 sismos.
    """
    from scipy import stats
    time = np.asarray(time, float)
    n = len(time)
    if n < 20 or not end > start:
        return None
    intervals = min(max(n // 10, 2), 100)
    counts = np.histogram(time, bins=intervals, range=(start, end))[0]
    expected = n / intervals
    chi2 = float(((counts - expected) ** 2).sum() / expected)
    ks = stats.kstest(np.clip((time - start) / (end - start), 0, 1), "uniform")
    return PoissonTest(n, intervals, counts, chi2, float(stats.chi2.sf(chi2, intervals - 1)),
                       float(ks.statistic), float(ks.pvalue))
