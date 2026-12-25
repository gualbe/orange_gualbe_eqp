# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Productos de matrices sin repartirlos entre procesadores.

Aquí las matrices son pequeñas y los productos, miles. OpenBLAS los reparte entre todos los
procesadores y se pasa el tiempo coordinándolos: evaluar el catálogo de ejemplo costaba 4,3 s con 16
procesadores ocupados, y así 0,6 s con uno.
"""
import threading

import numpy as np

_lock = threading.Lock()
_calm = {"inside": 0, "limits": None}


class one_thread:
    """Mientras dura, BLAS usa un solo procesador en todo Orange.

    Para los modelos de otros: con el ordenador ocupado, la regresión logística de scikit-learn pasa
    de décimas de segundo a más de un minuto. El límite es del proceso entero; se cuenta cuántos lo
    piden y lo quita el último, sin depender del orden en que acaben. Con Accelerate (el BLAS de
    macOS) no hace nada, ni hace falta: tarda lo mismo con el ordenador ocupado.
    """

    def __enter__(self):
        with _lock:
            _calm["inside"] += 1
            if _calm["inside"] == 1:
                from threadpoolctl import threadpool_limits      # lo trae scikit-learn
                _calm["limits"] = threadpool_limits(limits=1, user_api="blas")

    def __exit__(self, *_):
        with _lock:
            _calm["inside"] -= 1
            if not _calm["inside"]:
                limits, _calm["limits"] = _calm["limits"], None
                limits.restore_original_limits()


def dot(a, b):
    """``a @ b``, con ``b`` de una dimensión, o ``a`` de una y ``b`` de dos."""
    if b.ndim == 1:
        return np.einsum("...i,i->...", a, b)
    return np.einsum("i,ij->j", a, b) if a.ndim == 1 else np.einsum("ki,ij->kj", a, b)
