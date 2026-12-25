# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Los textos en inglés del add-on que deben estar en ``i18n.ES``.

En el motor, el primer argumento de ``tr`` y de los mensajes. En los widgets muchos textos van
en tablas (columnas, opciones), así que se recoge toda cadena que parezca un texto y se quita
lo que no se traduce: los nombres de widgets y señales, y lo de ``NO_SE_TRADUCEN``.
"""
import ast
import os

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "orangecontrib",
                    "orange_gualbe_eqp")
LLAMADAS = {"tr", "say", "LocalizedMessage", "LocalizedError", "CatalogError", "ServiceError"}
NO_SE_TRADUCEN = {"USGS", "Selected", " UTC", "0 km", "700 km",
                  "<b>M %s</b>", "M ≥ %s", "p &lt; 0.001", "p = %.3f", "Single", "Mainshock", "Foreshock",
                  "Aftershock", "Days since target", "Events 7 d", "Events 30 d", "Events 90 d",
                  "Events 365 d", "Last magnitude", "Max magnitude 30 d", "Mean depth",
                  "Mean magnitude", "Spread", "log dE1/2", "sigma b"}
#: palabras sueltas en minúsculas y lo que recibe un constructor de otra clase
SUELTAS = {"days": "owseismicfeatures.py", "within": "owcatalogquality.py",
           "b-value": "owdeclustering.py", "independent": "owdeclustering.py",
           "dependent": "owdeclustering.py",
           "The latitude and the longitude are swapped: most latitudes are beyond 90 degrees. Tick "
           "“Swap latitude and longitude” in “My data” of Earthquake Catalog.": "catalog.py"}
FIJOS = {"name", "description", "icon", "keywords"}      # atributos del widget


def _texto(n):
    return n.value if isinstance(n, ast.Constant) and isinstance(n.value, str) else None


def _llamada(n):
    return getattr(n.func, "id", getattr(n.func, "attr", ""))


def _parece_texto(s):
    limpio = s.strip().replace("<b>", "")
    return len(limpio) > 1 and (limpio[0].isupper() or " " in limpio and limpio[0].isalpha()
                                or limpio[0] in "{★≈1234567890" and " " in limpio) \
        and not s.startswith(("background", "color", "QLabel"))


def _del_motor(arbol):
    for n in ast.walk(arbol):
        if isinstance(n, ast.Call) and n.args and _llamada(n) in LLAMADAS and _texto(n.args[0]):
            yield _texto(n.args[0])


def _de_widget(arbol):
    fuera = set()
    for n in ast.walk(arbol):
        if isinstance(n, (ast.ClassDef, ast.FunctionDef, ast.Module)) and ast.get_docstring(n):
            fuera.add(n.body[0].value)
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") in FIJOS | {"__all__"}:
            fuera.update(ast.walk(n.value))
        if isinstance(n, ast.Call) and _llamada(n) in (
                "Input", "Output", "MultiInput", "ContinuousVariable", "DiscreteVariable",
                "StringVariable", "getattr", "setattr", "hasattr"):
            fuera.update(ast.walk(n))
        if isinstance(n, ast.JoinedStr):
            fuera.update(ast.walk(n))
        if isinstance(n, ast.comprehension):                # nombres de columnas de tablas
            fuera.update(x for x in ast.walk(n.iter) if (_texto(x) or "X")[0].islower())
    for n in ast.walk(arbol):
        s = _texto(n)
        if s and n not in fuera and _parece_texto(s) and s not in NO_SE_TRADUCEN:
            yield s


def claves():
    """``{texto: archivo}``."""
    out = dict(SUELTAS)
    for base, _, files in os.walk(RAIZ):
        for f in sorted(files):
            if not f.endswith(".py") or f in ("i18n.py", "i18n_es.py"):
                continue
            with open(os.path.join(base, f), encoding="utf-8") as fh:
                arbol = ast.parse(fh.read())
            widget = os.path.basename(base) == "widgets" and f != "__init__.py"
            for s in list(_del_motor(arbol)) + (list(_de_widget(arbol)) if widget else []):
                out.setdefault(s, f)
    return out


if __name__ == "__main__":
    for clave, archivo in claves().items():
        print(archivo, repr(clave))
