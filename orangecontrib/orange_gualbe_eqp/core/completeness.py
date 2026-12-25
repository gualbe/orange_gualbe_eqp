# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Ley de Gutenberg-Richter y magnitud de completitud.

Todo trabaja sobre el recuento de sismos por intervalo de magnitud, de ancho ``step`` y centro
``k·step``: es como se publican las magnitudes, y permite remuestrear en milisegundos.

Referencias
    Aki (1965), Bull. Earthq. Res. Inst. 43, 237-239: b de máxima verosimilitud.
    Tinti y Mulargia (1987), BSSA 77, 2125-2134: b con magnitudes agrupadas; Marzocchi et al.
        (2020), GJI 220, 1845-1856, ec. 17, llega a la misma expresión.
    Shi y Bolt (1982), BSSA 72, 1677-1687: error típico de b.
    van der Elst (2021), JGR 126, e2020JB021027: b con diferencias positivas («b-positive»).
    Wyss, Hasegawa, Wiemer y Umino (1999), PAGEOPH 155, 233-246; Wiemer y Wyss (2000), BSSA 90,
        859-869: curvatura máxima y bondad del ajuste.
    Cao y Gao (2002), GRL 29(9), doi:10.1029/2001GL013775; Woessner y Wiemer (2005),
        BSSA 95, 684-698: estabilidad de b e incertidumbre por remuestreo.
"""
import math

import numpy as np

LN10 = math.log(10)
METHODS = ("maxc", "gft", "mbs")
MAXC_CORRECTION = .2            # Woessner y Wiemer (2005): la curvatura máxima se queda corta
MIN_EVENTS = 50                 # menos sismos no dan un b que sirva
STEPS = (1.0, .5, .2, .1, .05, .01)


def magnitude_step(mag):
    """Redondeo de las magnitudes: el mayor de ``STEPS`` que cumplen nueve de cada diez.

    Un catálogo con unas pocas magnitudes de dos decimales sigue siendo de una décima.
    """
    m = np.asarray(mag, float)
    m = m[np.isfinite(m)]
    if len(m) < 2 or m.min() == m.max():
        return .1
    for s in STEPS:
        if (np.abs(m / s - np.rint(m / s)) < 1e-6 / s).mean() >= .9:
            return s
    return .01


def bins(mag, step):
    """Intervalo de cada magnitud: el entero ``k`` más próximo a ``m / step`` (.5, hacia arriba)."""
    return np.floor(np.asarray(mag, float) / step + .5 + 1e-7).astype(int)


def b_from_mean(excess, step):
    """b a partir de la media de ``m - mc``, con ``mc`` el centro del primer intervalo.

    Si las magnitudes son continuas, ``step`` es 0 y ``mc`` el valor mínimo (Aki). Falta si todas
    las magnitudes son iguales: b sería infinito.
    """
    excess = np.asarray(excess, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        if step > 0:
            b = np.log1p(step / excess) / (LN10 * step)
        else:
            b = 1 / (LN10 * excess)
    return np.where(excess > 1e-9, b, np.nan)


class GR:
    """Ajuste de Gutenberg-Richter por encima de ``mc``: ``log10 N(>=m) = a - b m``."""

    def __init__(self, n, mc, step, b, sigma):
        self.n, self.mc, self.step, self.b, self.sigma = n, mc, step, b, sigma

    @property
    def a(self):
        return math.log10(self.n) + self.b * self.mc if self.n else math.nan

    def expected(self, m):
        """Número esperado de sismos de magnitud ``m`` o mayor."""
        return self.n * 10 ** (-self.b * (np.asarray(m, float) - self.mc))


def fit(mag, mc, step):
    """``GR`` con los sismos de ``mc`` o más. ``mc`` se lleva al centro de su intervalo."""
    m = np.asarray(mag, float)
    k = bins(m[np.isfinite(m)], step)
    kc = int(bins(mc, step))
    k = k[k >= kc]
    n = len(k)
    if n < 2:
        return GR(n, kc * step, step, math.nan, math.nan)
    mean = k.mean()
    b = float(b_from_mean((mean - kc) * step, step))
    sigma = LN10 * b * b * step * math.sqrt(((k - mean) ** 2).sum() / (n * (n - 1)))
    return GR(n, kc * step, step, b, sigma)


def b_positive(mag, step):
    """``(b, número de diferencias)`` con las subidas entre sismos seguidos, en su orden.

    Una red saturada tras un sismo grande pierde los pequeños, no las diferencias positivas
    entre los que sí registra: resiste la falta pasajera de sismos.
    """
    m = np.asarray(mag, float)
    d = np.diff(bins(m[np.isfinite(m)], step))
    d = d[d >= 1]
    if len(d) < 2:
        return math.nan, len(d)
    return float(b_from_mean((d.mean() - 1) * step, step)), len(d)


# -- completitud ----------------------------------------------------------------------------

def _tail(counts):
    """Por intervalo de corte: sismos, media y varianza de su índice, sumando de él hacia arriba."""
    k = np.arange(counts.shape[-1], dtype=float)
    rev = lambda x: np.cumsum(x[..., ::-1], axis=-1)[..., ::-1]
    n = rev(counts)
    with np.errstate(divide="ignore", invalid="ignore"):
        mean = rev(counts * k) / n
        var = rev(counts * k * k) / n - mean ** 2
    return n, mean, np.maximum(var, 0)


def _curves(counts, step):
    """b y su error típico para cada corte. ``counts`` es (..., intervalos)."""
    counts = np.asarray(counts, float)
    n, mean, var = _tail(counts)
    b = b_from_mean((mean - np.arange(counts.shape[-1])) * step, step)
    with np.errstate(divide="ignore", invalid="ignore"):
        sigma = LN10 * b * b * step * np.sqrt(var / np.maximum(n - 1, 1))
    b = np.where(n >= 2, b, np.nan)
    return n, b, sigma


def _peak(counts):
    """Intervalo con más sismos; si empatan varios, el mayor."""
    width = counts.shape[-1]
    return width - 1 - np.argmax(counts[..., ::-1], axis=-1)


def goodness(counts, step):
    """R de Wiemer y Wyss (2000), en %, para cada corte: cuánto se parecen los recuentos
    acumulados a los de la recta ajustada desde ese corte."""
    counts = np.atleast_2d(np.asarray(counts, float))
    n, b, _ = _curves(counts, step)
    width = counts.shape[-1]
    r = np.full(counts.shape, np.nan)
    for c in range(width):
        above = np.arange(width - c)
        with np.errstate(invalid="ignore", divide="ignore", over="ignore"):
            model = n[:, c:c + 1] * 10 ** (-b[:, c:c + 1] * step * above)
            r[:, c] = 100 - 100 * np.abs(n[:, c:] - model).sum(1) / n[:, c:].sum(1)
    r[n < MIN_EVENTS] = np.nan
    return r


def _maxc(counts, step):
    k = _peak(counts) + int(round(MAXC_CORRECTION / step))
    return np.where((counts.sum(-1) >= MIN_EVENTS) & (k < counts.shape[-1]), k, -1)


def _gft(counts, step):
    r = goodness(counts, step)
    out = np.full(len(r), -1)
    for level in (90.0, 95.0):                      # si llega al 95, manda
        ok = np.nan_to_num(r, nan=-1.0) >= level
        out = np.where(ok.any(1), ok.argmax(1), out)
    return out


def _mbs(counts, step):
    n, b, sigma = _curves(counts, step)
    width = counts.shape[-1]
    m = max(int(round(.5 / step)), 2)               # media de b en media unidad de magnitud
    padded = np.concatenate([np.where(n >= MIN_EVENTS, b, np.nan),
                             np.full((len(b), m), np.nan)], axis=1)
    ave = np.mean([padded[:, i:i + width] for i in range(m)], axis=0)
    with np.errstate(invalid="ignore"):
        ok = np.abs(ave - b) <= sigma
    ok &= np.arange(width) >= _peak(counts)[:, None]
    return np.where(ok.any(1), ok.argmax(1), -1)


_FINDERS = {"maxc": _maxc, "gft": _gft, "mbs": _mbs}


class Histogram:
    """Recuento de magnitudes por intervalo, desde ``first`` (en intervalos)."""

    def __init__(self, mag, step):
        m = np.asarray(mag, float)
        k = bins(m[np.isfinite(m)], step)
        self.step, self.n = step, len(k)
        self.first = int(k.min()) if len(k) else 0
        self.counts = np.bincount(k - self.first) if len(k) else np.zeros(1, int)

    @property
    def centers(self):
        return np.round((self.first + np.arange(len(self.counts))) * self.step, 6)

    def curves(self):
        """Centros, sismos acumulados, b y su error típico según el corte."""
        n, b, sigma = _curves(self.counts, self.step)
        return self.centers, n, b, sigma

    def mc(self, method, resamples=0, seed=0):
        """``(mc, error típico)``; ``nan`` si el método no encuentra ninguna.

        El error sale de volver a calcular con ``resamples`` catálogos remuestreados.
        """
        find = _FINDERS[method]
        k = int(find(self.counts[None].astype(float), self.step)[0])
        if k < 0 or not self.n:
            return math.nan, math.nan
        value = round((self.first + k) * self.step, 6)
        if not resamples:
            return value, math.nan
        rng = np.random.default_rng(seed)
        draws = rng.multinomial(self.n, self.counts / self.n, size=resamples).astype(float)
        ks = find(draws, self.step)
        ks = ks[ks >= 0]
        return value, float(ks.std() * self.step) if len(ks) > 1 else math.nan


def mc_in_time(time, mag, step, method, window, should_stop=None):
    """Completitud en ventanas de ``window`` sismos que avanzan de media en media.

    Devuelve (inicio, fin, mc) de cada ventana.
    """
    from .cancel import check
    ok = np.isfinite(mag)
    time, mag = np.asarray(time)[ok], np.asarray(mag)[ok]
    out = []
    hop = max(window // 2, 1)
    last = max(len(time) - window, 0)
    starts = list(range(0, last + 1, hop))
    if starts and starts[-1] != last:
        starts.append(last)
    for i in starts:
        check(should_stop)
        part = slice(i, min(i + window, len(time)))
        if part.stop - part.start < MIN_EVENTS:
            continue
        out.append((time[part.start], time[part.stop - 1],
                    Histogram(mag[part], step).mc(method)[0]))
    return np.array(out, float).reshape(-1, 3)


def complete_since(windows, mc, step):
    """Fecha desde la que todas las ventanas siguientes son completas en ``mc``; ``None`` si lo
    son todas y ``nan`` si ni la última lo es.

    Una décima de más es ruido de la estimación. Y las ventanas muy breves no cuentan: son las
    horas que siguen a un sismo grande, cuando la red no da abasto, no una época.
    """
    if not len(windows):
        return None
    length = windows[:, 1] - windows[:, 0]
    brief = length < (windows[-1, 1] - windows[0, 0]) / 100
    bad = ~(windows[:, 2] <= mc + 1.5 * step) & ~brief
    if not bad.any():
        return None
    i = int(np.flatnonzero(bad)[-1])
    return float(windows[i, 1]) if i + 1 < len(windows) else math.nan
