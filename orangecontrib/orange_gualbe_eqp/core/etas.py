# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""ETAS temporal: cada sismo, grande o pequeño, puede tener réplicas, y estas las suyas.

La tasa de sismos de magnitud ``mref`` o mayor en el instante ``t`` es

    λ(t) = μ + Σ_{ti < t} K · 10^(α (mi − mref)) · (t − ti + c)^(−p)        (t en días)

y las magnitudes siguen Gutenberg-Richter, sin depender de lo anterior.

Para no sumar todos los pares, ``(t+c)^(−p)`` se escribe como suma de exponenciales:
``x^(−p) = ∫ s^p e^(−s x) du / Γ(p)``, con ``s = e^u``, por la regla del trapecio, que aquí
converge exponencialmente. Cada exponencial se actualiza de un sismo al siguiente.

La probabilidad de que haya al menos un sismo de magnitud ``M`` en los ``h`` días siguientes no
se aproxima con ``1 − exp(−N)``: los sismos vienen en racimos. Si ``q(x)`` es la probabilidad de
que un sismo cualquiera, o su descendencia, llegue a ``M`` en ``x`` días,

    q(x) = 1 − E_m[ 1{m < M} · exp(−K 10^(α (m − mref)) ∫_0^x (v+c)^(−p) q(x−v) dv) ]

y la probabilidad pedida es ``1 − exp(−∫_0^h λ0(t+u) q(h−u) du)``, con ``λ0`` la tasa que ya
dejan los sismos ocurridos.

Referencias
    Ogata (1988), J. Am. Stat. Assoc. 83, 9-27: el modelo y su verosimilitud.
    Daley y Vere-Jones (2003), An Introduction to the Theory of Point Processes, cap. 6 y 7:
        procesos de ramificación y función generadora.
"""
import math

import numpy as np
from scipy import optimize, special

from ..i18n import LocalizedError
from .arrays import dot
from .cancel import check

DAYS_REF = 100.0                 # la productividad se da como réplicas directas en estos días
C_LOW, C_HIGH, P_LOW, P_HIGH, A_HIGH = 1e-4, 10.0, .6, 3.0, 2.5
MIN_EVENTS = 50
_H = .6
_S = np.exp(np.arange(math.log(1e-11), math.log(30 / C_LOW), _H))     # nudos de la suma


class Etas:
    """Parámetros ajustados. ``k`` es la K de la fórmula y ``b`` el de Gutenberg-Richter."""

    def __init__(self, mu, k, alpha, c, p, b, mref, loglik=np.nan, loglik_poisson=np.nan,
                 errors=None, n=0):
        self.mu, self.k, self.alpha, self.c, self.p = mu, k, alpha, c, p
        self.b, self.mref = b, mref
        self.loglik, self.loglik_poisson, self.n = loglik, loglik_poisson, n
        #: errores típicos de mu, alpha, c, p y branching; vacío si no se pueden estimar
        self.errors = errors or {}

    @property
    def branching(self):
        """Réplicas directas de un sismo medio; infinito si ``p <= 1`` o ``alpha >= b``."""
        return branching(self.k, self.alpha, self.c, self.p, self.b)

    @property
    def clustered(self):
        return self.k > 0


def branching(k, alpha, c, p, b):
    if k <= 0:
        return 0.0
    if p <= 1 or alpha >= b:
        return math.inf
    return k * c ** (1 - p) / (p - 1) * b / (b - alpha)


def area(x, c, p):
    """``∫_0^x (v+c)^(−p) dv``."""
    x = np.asarray(x, float)
    u = np.log1p(x / c)
    q = 1 - p
    return c ** q * (np.expm1(q * u) / q if abs(q) > 1e-9 else u)


def _area_slopes(x, c, p):
    """Derivadas de ``area`` respecto a c y a p."""
    e = 1e-5
    return (np.asarray(x, float) + c) ** -p - c ** -p, \
        (area(x, c, p + e) - area(x, c, p - e)) / (2 * e)


def _coefficients(c, p):
    return _H * np.exp(p * np.log(_S) - _S * c - special.gammaln(p))


def excitation(time, weight, at, inclusive=False, should_stop=None):
    """``R[i, j] = Σ w_k e^(−s_j (at_i − t_k))`` con los sismos anteriores a ``at_i``; con
    ``inclusive``, también los de ese mismo instante. Las dos listas, en orden."""
    out = np.zeros((len(at), len(_S)))
    count = np.searchsorted(time, at, "right" if inclusive else "left")
    r = np.zeros(len(_S))
    done, now = 0, 0.0
    for i in range(len(at)):
        if not i % 4000:
            check(should_stop)
        new = count[i]
        if new > done:
            if new - done == 1:                                   # lo normal: uno más
                t = time[done]
                r *= np.exp(-_S * (t - now))
                r += weight[done]
                now = t
            else:
                t = time[new - 1]
                r *= np.exp(-_S * (t - now))
                for a in range(done, new, 2000):
                    z = slice(a, min(a + 2000, new))
                    r += dot(weight[z], np.exp(-_S * (t - time[z])[:, None]))
                now = t
            done = new
        if done:
            out[i] = r * np.exp(-_S * (at[i] - now))
    return out


def fit(time, mag, b, mref, spans, should_stop=None, progress=None):
    """``Etas`` de máxima verosimilitud. ``time`` en días y en orden; ``spans``, los tramos
    observados. Si los datos no determinan el modelo, ``LocalizedError`` con el motivo."""
    time, mag = np.asarray(time, float), np.asarray(mag, float) - mref
    n = len(time)
    if n < MIN_EVENTS:
        raise LocalizedError("ETAS needs at least {} earthquakes to learn from, and there are {}.",
                             MIN_EVENTS, n)
    length = sum(z - a for a, z in spans)
    ends = [(np.maximum(z - time, 0), np.maximum(a - time, 0)) for a, z in spans]
    flat = n * math.log(n / length) - n
    rate = n / length

    def integral(weight, c, p):
        return dot(weight, sum(area(z, c, p) - area(a, c, p) for z, a in ends))

    def slopes(weight, c, p):
        parts = [(_area_slopes(z, c, p), _area_slopes(a, c, p)) for z, a in ends]
        return (dot(weight, sum(z[0] - a[0] for z, a in parts)),
                dot(weight, sum(z[1] - a[1] for z, a in parts)))

    def loss(x, r, weight):
        """Menos el logaritmo de la verosimilitud (sin la constante) y su gradiente en
        log μ, log A, log c y p, con A las réplicas directas en ``DAYS_REF`` días."""
        mu, a, c, p = math.exp(x[0]), math.exp(x[1]), math.exp(x[2]), x[3]
        ref = float(area(DAYS_REF, c, p))
        ref_c, ref_p = (float(v) for v in _area_slopes(DAYS_REF, c, p))
        k = a / ref
        q = _coefficients(c, p)
        g = dot(r, q)
        lam = mu + k * g
        inv = 1 / lam
        total = integral(weight, c, p)
        d_c, d_p = slopes(weight, c, p)
        value = -(np.log(lam).sum() - mu * length - k * total)
        g_c = dot(r, -_S * q)
        g_p = dot(r, (np.log(_S) - special.digamma(p)) * q)
        kg = k * dot(inv, g) - k * total
        grad = np.array([
            mu * (inv.sum() - length),
            kg,
            c * (k * dot(inv, g_c) - k * d_c - ref_c / ref * kg),
            k * dot(inv, g_p) - k * d_p - ref_p / ref * kg])
        return value / n, -grad / n

    bounds = [(math.log(rate * 1e-4), math.log(rate * 3)), (math.log(1e-6), math.log(1e3)),
              (math.log(C_LOW), math.log(C_HIGH)), (P_LOW, P_HIGH)]
    seen = {}

    def profile(alpha, starts=()):
        alpha = float(alpha)
        check(should_stop)
        weight = 10 ** (alpha * mag)
        r = excitation(time, weight, time, should_stop=should_stop)
        best = None
        share = .4 / max(weight.mean(), 1e-300)
        near = [seen[min(seen, key=lambda v: abs(v - alpha))][1]] if seen else \
            [(math.log(rate * .5), math.log(share), math.log(.02), 1.1),
             (math.log(rate * .8), math.log(share * .5), math.log(.3), 1.5)]
        for x0 in list(starts) or near:
            got = optimize.minimize(loss, np.clip(x0, *np.transpose(bounds)), (r, weight),
                                    "L-BFGS-B", True, bounds=bounds,
                                    options=dict(maxiter=300, ftol=1e-12, gtol=1e-6))
            if np.isfinite(got.fun) and (best is None or got.fun < best.fun):
                best = got
        if best is None:
            raise LocalizedError("ETAS did not converge with these earthquakes.")
        seen[alpha] = best.fun, best.x, best
        if progress is not None:
            progress(min(len(seen) / 18, .95))
        return best.fun

    grid = [.2, .8, 1.4, 2.0]
    values = [profile(a) for a in grid]
    i = int(np.argmin(values))
    low, high = ([0] + grid)[i], (grid + [A_HIGH])[i + 1]
    optimize.minimize_scalar(profile, bounds=(low, high), method="bounded",
                             options=dict(xatol=2e-3, maxiter=25))
    alpha = min(seen, key=lambda v: seen[v][0])
    # otra vez desde el principio con el mejor alfa: si llega a otro sitio mejor, se queda
    old = seen[alpha]
    seen.clear()
    profile(alpha, [old[1], (math.log(rate * .5), old[1][1], math.log(.02), 1.1),
                    (math.log(rate * .8), old[1][1], math.log(.3), 1.5)])
    value, x, result = seen[alpha]
    like = -value * n
    if like - flat < 3 or math.exp(x[1]) < 1e-5:
        # nada que ganar con las réplicas: es un proceso de Poisson, y se queda en eso
        return Etas(rate, 0.0, 0.0, .01, 1.1, b, mref, flat, flat, n=n)
    pushed = np.abs(result.jac) * [min(abs(x[j] - bounds[j][0]), abs(x[j] - bounds[j][1]), 1)
                                   for j in range(4)]
    if not result.success and pushed.max() > 1e-3:
        raise LocalizedError("ETAS did not converge with these earthquakes.")
    for name, bad in (("c", x[2] > bounds[2][1] - 1e-3), ("p", x[3] > P_HIGH - 1e-3),
                      ("p", x[3] < P_LOW + 1e-3), ("α", alpha > A_HIGH - .01),
                      ("μ", x[0] < bounds[0][0] + 1e-3)):
        if bad:
            raise LocalizedError("ETAS did not converge: {} goes to its limit, so these "
                                 "earthquakes do not determine it.", name)
    c, p = math.exp(x[2]), float(x[3])
    k = math.exp(x[1]) / float(area(DAYS_REF, c, p))
    out = Etas(math.exp(x[0]), k, alpha, c, p, b, mref, like, flat, n=n)
    out.errors = _errors(out, x, time, mag, loss, n, should_stop)
    if progress is not None:
        progress(1.0)
    return out


def _errors(model, x, time, mag, loss, n, should_stop):
    """Errores típicos por la matriz de información observada, con diferencias centradas."""
    step = np.array([1e-3, 1e-3, 1e-3, 1e-3])
    e = 5e-3
    cache = {}

    def gradient(z, alpha):
        if alpha not in cache:
            weight = 10 ** (alpha * mag)
            cache[alpha] = excitation(time, weight, time, should_stop=should_stop), weight
        return loss(z, *cache[alpha])

    a = model.alpha
    if a < 2 * e:
        return {}
    h = np.zeros((5, 5))
    for j in range(4):
        d = np.zeros(4)
        d[j] = step[j]
        h[j, :4] = (gradient(x + d, a)[1] - gradient(x - d, a)[1]) / (2 * step[j])
    up, down, here = gradient(x, a + e), gradient(x, a - e), gradient(x, a)
    h[4, :4] = h[:4, 4] = (up[1] - down[1]) / (2 * e)
    h[4, 4] = (up[0] - 2 * here[0] + down[0]) / e ** 2
    h = (h + h.T) / 2 * n
    try:
        if np.linalg.eigvalsh(h).min() <= 0:
            return {}
        cov = np.linalg.inv(h)
    except np.linalg.LinAlgError:
        return {}

    def of(z):
        c, p = math.exp(z[2]), z[3]
        return branching(math.exp(z[1]) / float(area(DAYS_REF, c, p)), z[4], c, p, model.b)

    full = np.r_[x, a]
    slope = np.array([(of(full + d) - of(full - d)) / 2e-4 for d in np.eye(5) * 1e-4])
    sd = np.sqrt(np.diag(cov))
    out = dict(mu=model.mu * sd[0], alpha=sd[4], c=model.c * sd[2], p=sd[3])
    if np.isfinite(slope).all():
        out["branching"] = math.sqrt(slope @ cov @ slope)
    return {k: float(v) for k, v in out.items()}


# -- probabilidad ---------------------------------------------------------------------------

def _chances(model, target, horizon, points=160):
    """``(x, q)``: probabilidad de que la descendencia de un sismo, con él, llegue a la magnitud
    ``target`` en ``x`` días. Lineal a trozos entre los nudos."""
    x = np.r_[0, np.geomspace(min(model.c, horizon) * .02, horizon, points)]
    top = max(target - model.mref, 0.0)
    rho = 10 ** (-model.b * top)
    q = np.empty(len(x))
    q[0] = rho
    if not model.clustered or top <= 0:
        q[:] = rho
        return x, q
    # la magnitud, por cuadratura de Gauss-Legendre en su función de distribución
    u, w = np.polynomial.legendre.leggauss(40)
    u, w = (u + 1) / 2 * (1 - rho), w / 2 * (1 - rho)
    k = model.k * 10 ** (model.alpha * -np.log10(1 - u) / model.b)
    c, p = model.c, model.p
    for i in range(1, len(x)):
        left, right = _weights(x[:i + 1], x[i], c, p)
        fixed = dot(left, q[:i]) + dot(right[:-1], q[1:i])
        value = q[i - 1]
        for _ in range(100):
            new = 1 - dot(w, np.exp(-k * (fixed + right[-1] * value)))
            if abs(new - value) < 1e-13:
                break
            value = new
        q[i] = value
    return x, q


def _weights(nodes, x, c, p):
    """Pesos de ``∫ (x − w + c)^(−p) q(w) dw`` para q lineal en cada celda: extremo izquierdo y
    derecho de cada una."""
    a, b = nodes[:-1], nodes[1:]
    far, near = x - a, np.maximum(x - b, 0)
    whole = area(far, c, p) - area(near, c, p)
    # ∫ (w − a)(x − w + c)^(−p) dw = (far + c)·whole − ∫ (v + c)^(1−p) dv
    first = (far + c) * whole - (area(far, c, p - 1) - area(near, c, p - 1))
    right = np.clip(first / (b - a), 0, whole)
    return whole - right, right


def probability(model, time, mag, at, target, horizon, should_stop=None):
    """Probabilidad de al menos un sismo de magnitud ``target`` en ``(at, at + horizon]``, con los
    sismos hasta ``at`` inclusive. Fechas en días y en orden."""
    x, q = _chances(model, target, horizon)
    middle, width = (q[1:] + q[:-1]) / 2, np.diff(x)
    base = model.mu * (middle @ width)
    if not model.clustered:
        return np.full(len(at), -math.expm1(-base))
    r = excitation(time, 10 ** (model.alpha * (np.asarray(mag) - model.mref)), at, True,
                   should_stop)
    # ∫_0^h e^(−s u) q(h − u) du, con q lineal a trozos
    left = horizon - x[1:]
    s = _S[:, None]
    z = s * width
    e0 = np.where(z > 1e-6, -np.expm1(-z) / np.where(z > 0, z, 1), 1 - z / 2)
    e1 = np.where(z > 1e-3, (1 - (1 + z) * np.exp(-z)) / np.where(z > 0, z, 1) ** 2,
                  .5 - z / 3)
    # en cada celda u = left + width·y; q pasa de q[i+1] (y = 0) a q[i] (y = 1)
    part = np.exp(-s * left) * width * (q[1:] * e0 + (q[:-1] - q[1:]) * e1)
    seen = dot(r, _coefficients(model.c, model.p) * part.sum(1))
    return -np.expm1(-(base + model.k * seen))
