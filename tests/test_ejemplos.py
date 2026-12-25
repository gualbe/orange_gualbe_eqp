# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.

"""Los workflows de Help → Example Workflows, abiertos con los widgets de verdad.

La primera parte vale para cualquier add-on del grupo; ``comprueba_contenido`` contrasta
lo que dicen las notas de estos ejemplos con lo que calculan.
"""
import os
import re
import sys
from xml.etree import ElementTree

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
if not os.path.isdir(ASSETS):
    print("SALTADO: necesita assets/, que está en el repositorio y no en el sdist")
    sys.exit(0)
sys.path.insert(0, ASSETS)

import ejemplos_lienzo as lienzo  # noqa: E402  (antes que nada de Orange)
from generar_ejemplos import EJEMPLOS  # noqa: E402

from orangecontrib.orange_gualbe_eqp import i18n  # noqa: E402
from orangecontrib.orange_gualbe_eqp.widgets._common import date  # noqa: E402

from orangecanvas.preview.scanner import preview_parse, scheme_svg_thumbnail  # noqa: E402
from orangecanvas.registry import set_global_registry  # noqa: E402
from Orange.evaluation import AUC  # noqa: E402

MAXIMO = 15         # segundos para abrir cada uno, con margen para un ordenador ocupado
fallos = 0


def check(bien, texto):
    global fallos
    print("  ✔" if bien else "  FAIL", texto, flush=True)
    fallos += not bien


def tabla(esquema, titulo):
    """La tabla que envía un nodo."""
    (enviada, *_) = [v for enlace in esquema.links if enlace.source_node.title == titulo
                     for v in esquema.signal_manager.link_contents(enlace).values()]
    return enviada


def nodo(esquema, titulo):
    (n,) = [n for n in esquema.nodes if n.title == titulo]
    return esquema.widget_for_node(n)


# ------------------------------------------------------- común a los add-ons
set_global_registry(lienzo.REGISTRO)
ficheros = sorted(f for f in os.listdir(lienzo.CARPETA) if f.endswith(".ows"))
check(len(ficheros) >= 3, f"hay ejemplos ({len(ficheros)})")
check(ficheros == sorted(e["fichero"] for e in EJEMPLOS), "son los del generador")
usados, titulos, abiertos = set(), set(), {}
for ejemplo in EJEMPLOS:
    print(ejemplo["fichero"])
    ruta = os.path.join(lienzo.CARPETA, ejemplo["fichero"])
    arbol = ElementTree.parse(ruta)
    titulo, descripcion, _ = preview_parse(ruta)
    check(titulo == ejemplo["titulo"] and descripcion == ejemplo["descripcion"],
          "título y descripción")
    titulos.add(titulo)
    check(len(arbol.findall(".//annotations/text")) == len(ejemplo["notas"]) > 0, "notas")
    miniatura = scheme_svg_thumbnail(ruta)
    check(miniatura.count("<path") > len(ejemplo["nodos"]), "Orange le genera la miniatura")
    personales = lienzo.rutas_personales(ruta)
    check(not personales, f"sin rutas personales {personales or ''}")

    esquema, errores, segundos = lienzo.abre(ruta)
    check(not errores, f"se carga entero {errores or ''}")
    check((len(esquema.nodes), len(esquema.links))
          == (len(ejemplo["nodos"]), len(ejemplo["enlaces"])), "están los nodos y los enlaces")
    check(all(e.enabled for e in esquema.links), "enlaces activos")
    problemas = lienzo.revisa(esquema, ejemplo.get("avisos", ()), ejemplo.get("vacios", ()))
    check(not problemas, f"salidas con datos y sin errores {problemas or ''}")
    faltan = {n.title: lienzo.ajustes_que_faltan(esquema).get(n.title)
              for n in esquema.nodes if lienzo.es_propio(n)}
    check(not any(faltan.values()), f"fija todos los ajustes del add-on {faltan if any(faltan.values()) else ''}")
    enviados = [id(v) for e in esquema.links
                for v in esquema.signal_manager.link_contents(e).values()]
    lienzo.espera(esquema, calma=1)
    check(enviados == [id(v) for e in esquema.links
                       for v in esquema.signal_manager.link_contents(e).values()],
          "al dar por abierto el flujo ya había acabado todo el cálculo")
    check(segundos < MAXIMO, f"se abre en {segundos:.1f} s")
    usados |= {n.description.qualified_name for n in esquema.nodes if lienzo.es_propio(n)}
    abiertos[ejemplo["fichero"]] = esquema
propios = {w.qualified_name for w in lienzo.REGISTRO.widgets()
           if w.qualified_name.startswith(f"orangecontrib.{lienzo.PAQUETE}.")}
check(usados == propios, f"entre todos usan todos los widgets {propios - usados or ''}")
check(len(titulos) == len(EJEMPLOS), "títulos distintos")


# ---------------------------------------------------------- lo de este add-on
def comprueba_contenido():
    """Cada cifra o afirmación de las notas, contrastada con lo que calcula el flujo."""
    print("Lo que dicen las notas")
    for ejemplo in EJEMPLOS:
        for *_, texto in ejemplo["notas"]:
            en, es = texto.split("\n\n")
            botones = re.findall("“(.+?)”", en)
            check([i18n.ES.get(b) for b in botones] == re.findall("«(.+?)»", es),
                  f"en los dos idiomas, con los botones que hay {botones or ''}")
    flujo, azar, pronostico = (abiertos[e["fichero"]] for e in EJEMPLOS)
    calidad = nodo(flujo, "Catalog Quality").found
    c = calidad.cat
    check(len(c) == 2129 and c.mag.min() == 4.5 and round((c.end - c.start) / 86400 / 365.25) == 52,
          "2.129 sismos de M 4,5 o mayor en 52 años")
    quedan = (calidad.reason < 0).sum()
    check(round(calidad.mc, 1) == 4.7 and quedan == 1359 and abs(calidad.fit.b - 1) < .05,
          f"completo desde M {calidad.mc:.1f}: quedan {quedan}, con b = {calidad.fit.b:.2f}")
    check(nodo(flujo, "Declustering").found.causal is False, "Declustering usa el futuro")
    f = nodo(flujo, "Seismic Features").found
    si = f.result.y[f.result.finished].mean()
    check(.18 < si < .22 and f.params.target == 6 and f.params.horizon == 30,
          f"en 1 de cada 5 vino otro de M ≥ 6 ({si:.3f})")
    check(len(tabla(flujo, "Seismic Features")) > 1000, "la tabla llega")

    prueba = nodo(azar, "At random")
    (resultado,) = [ranura.results.value for ranura in prueba.learners.values()]
    al_azar = float(AUC(resultado)[0])
    e = nodo(azar, "Forecast Evaluation").found.e
    por = {s.name: s for s in e.methods}
    bosque = next(s for s in e.methods if s.kind == "model")
    check(round(al_azar, 2) == .95, f"al azar, AUC {al_azar:.3f}")
    check(round(bosque.values["auc"][0], 2) == .62 and round(por["ETAS"].values["auc"][0], 2) == .71,
          f"con el futuro, {bosque.values['auc'][0]:.3f}; ETAS, {por['ETAS'].values['auc'][0]:.3f}")
    check(bosque.verdict() == "unknown" and e.block.max() + 1 == 20,
          "no se puede saber si mejora, con 20 bloques")

    f = nodo(pronostico, "Seismic Features").found
    check(f.params.every == 7, "una fila cada 7 días")
    e = nodo(pronostico, "Forecast Evaluation").found.e
    (logistica,) = (s for s in e.methods if s.kind == "model")
    peor_que = [n for n, d in logistica.against.items() if d.verdict == "worse"]
    check(logistica.verdict() == "worse" and len(peor_que) == len(logistica.against) == 4,
          f"la regresión logística es peor que las cuatro referencias: {peor_que}")
    w = nodo(pronostico, "Earthquake Forecast")
    poisson = dict(w.found.references)["Poisson"]
    check(w.found.name == "ETAS" and round(w.found.p, 2) == .11 and round(poisson, 2) == .10,
          f"ETAS da {w.found.p:.3f}, y Poisson {poisson:.3f}")
    check(date(w.found.start) == "2024-12-26" and w.Warning.old.is_shown(),
          "datos hasta el 26 de diciembre de 2024, y avisa")


comprueba_contenido()
print("OK" if not fallos else f"FAIL: {fallos}", flush=True)
lienzo.termina(1 if fallos else 0)
