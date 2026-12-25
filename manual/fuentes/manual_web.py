# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""El manual en la web: el mismo contenido que generar_manual.py pone en Word, en docs/.

    manual_web.py CARPETA_DE_CAPTURAS [CARPETA_DE_LA_WEB]

Los textos salen de generar_manual.py y los *_texto.py, la ayuda (doc/) y los workflows de
ejemplo. Aquí solo están la portada y los resúmenes de las tarjetas. Lo llama generar.sh, después
del Word y el PDF, que también se ofrecen para descargar.
"""
import glob
import os
import re
import shutil
import sys
import tempfile
from xml.etree import ElementTree

import ejercicios_texto
import generar_manual as texto
from maquetacion import ANCHO, RECUADROS, compone
from web import Html, Sitio, rico
from web.rst import ayuda

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
PAQUETE = os.path.join(RAIZ, "orangecontrib", "orange_gualbe_eqp")
ICONOS = os.path.join(PAQUETE, "widgets", "icons")
MANUAL = os.path.join(RAIZ, "manual", texto.NOMBRE)
GITHUB = "https://github.com/gualbe/orange_gualbe_eqp"
CM = 48                     # píxeles de pantalla por cada centímetro del Word
TONOS = dict(nota="azul", consejo="verde", atencion="rojo", objetivo="acento", observa="violeta",
             reto="acento", solucion="gris")

CONFIG = dict(
    nombre="orange_gualbe_eqp", titulo="Earthquake Prediction", version=texto.VERSION,
    autor="Gualberto Asencio Cortés", anio=2026,
    licencia="Software libre con licencia [GPL-3.0 o posterior](%s/blob/main/LICENSE) y los "
             "términos adicionales de su [NOTICE](%s/blob/main/NOTICE). Orange Data Mining y sus "
             "iconos son del Laboratorio de Bioinformática de la Universidad de Liubliana. Una "
             "probabilidad no es una predicción, y esto no es un sistema de alerta."
             % (GITHUB, GITHUB),
    acento="#4a7fc1", acento_texto="#2f5d96", icono=os.path.join(ICONOS, "category.svg"),
    descargas=[("Descargar PDF", MANUAL + ".pdf"), ("Descargar Word", MANUAL + ".docx")],
    enlaces=[("Código en GitHub", GITHUB),
             ("Paquete en PyPI", "https://pypi.org/project/orange-gualbe-eqp/")],
    url_publica="https://gualbe.github.io/orange_gualbe_eqp/")

CAPITULOS = {
    "1": "Una probabilidad no es una predicción. Empieza por aquí.",
    "2": "Instalar el add-on, conocer los ocho widgets y abrir los ejemplos.",
    "3": "Magnitud, completitud, réplicas, ETAS y por qué no se prueba al azar.",
    "4": "Cada widget, con sus controles numerados y su ayuda completa.",
    "5": "Diez ejercicios guiados, con sus datos, sus cifras y sus soluciones.",
    "6": "Qué mide cada columna, su fórmula y de dónde sale.",
    "7": "El veredicto, el Brier, el diagrama de Molchan y los intervalos.",
    "8": "Diez maneras de obtener un resultado magnífico y falso.",
    "9": "Qué significa cada aviso y qué hacer.",
    "Apéndice A": "Lo mismo que hacen los widgets, desde un programa.",
    "Apéndice B": "Los términos del manual, en una línea cada uno.",
    "Apéndice C": "Autoría, licencias, crédito al trabajo de partida y referencias."}


def _autores(cita):
    """«Aki, 1965», «Shi y Bolt, 1982» o «Reyes y otros, 2013»."""
    quien, año = re.match(r"(.+?) \((\d{4})\)", cita).groups()
    quien = re.findall(r"([^,.]+), (?:[A-Z]\.[ -]?)+", quien + " ")
    quien = [x.strip() for x in quien]
    return "%s, %s" % (" y ".join(quien) if len(quien) < 3 else quien[0] + " y otros", año)


def ayuda_con_citas(trabajo):
    """Copia de doc/ sin las citas de Sphinx (``[AKI]_``), que ``web.rst`` no lleva a la web: en el
    texto queda «(Aki, 1965)» y, al final, la lista de referencias. Las fórmulas sangradas pasan a
    bloques de código por lo mismo, y la M con raya, que las letras de la web no tienen, a «Mmed»."""
    copia = os.path.join(trabajo, "doc")
    shutil.copytree(os.path.join(RAIZ, "doc"), copia, ignore=shutil.ignore_patterns("_*", "conf.py"))
    for ruta in glob.glob(os.path.join(copia, "widgets", "*.rst")):
        with open(ruta, encoding="utf-8") as f:
            t = f.read().replace("M\u0304", "Mmed")
        citas = {k: _autores(v) for k, v in re.findall(r"^\.\. \[(\w+)\] (.+)$", t, re.M)}
        t = re.sub(r"\[\w+\]_(?:\s+\[\w+\]_)*", lambda m: "(%s)" % "; ".join(
            citas[k] for k in re.findall(r"\[(\w+)\]_", m.group())), t)
        t = re.sub(r"\n\n {6}((?!\* )\S.* = .+)\n(?=\n)", r"\n\n   ::\n\n      \1\n", t)  # las fórmulas
        t = re.sub(r"^\.\. \[\w+\] ", "- ", t, flags=re.M)
        t = re.sub(r"^References / Referencias\n-+", "Referencias\n-----------", t, flags=re.M)
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(t)
    return copia


def etiquetas(t):
    """Como en el Word, las «etiquetas de la pantalla» van en azul y en negrita."""
    if isinstance(t, Html):
        return t
    return Html(re.sub("«(?:[^«»]|«[^»]*»)+»", r'<strong style="color:var(--accent-text)">\g<0></strong>', rico(t)))


class ManualWeb:
    """Los mismos métodos que maquetacion.Manual, sobre un Sitio. Lo que solo tiene sentido en
    papel (cuerpos, anchos de columna, saltos de página) se ignora."""

    def __init__(self, capturas, salida, trabajo):
        self.capturas, self.trabajo, self.usadas = capturas, trabajo, {}
        self.iconos = {n: os.path.join(ICONOS, "ow%s.svg" % i) for i, n, _ in texto.WIDGETS}
        self.resumen = {n: d for _, n, d in texto.WIDGETS}
        self._al_cerrar, self.doc = None, ayuda_con_citas(trabajo)
        self.s = Sitio(salida, {**CONFIG, "portada": dict(
            titulo="Earthquake Prediction para Orange",
            lema="Del catálogo sísmico a una probabilidad que se compara siempre con lo que ya se sabe. "
                 "Manual práctico del add-on **orange_gualbe_eqp**: ocho widgets control a control, "
                 "diez ejercicios paso a paso y los 27 indicadores. Para investigar y enseñar: **no es un "
                 "sistema de alerta**.",
            imagen=(self._imagen("e2_animacion"), "Catalog Explorer cinco días después del terremoto de "
                    "Hualien de abril de 2024: las réplicas, en color vivo"),
            datos=["Versión " + texto.VERSION, "Diciembre de 2026", "Gualberto Asencio Cortés"],
            empezar="capítulo 1")})

    # - páginas -
    def h1(self, t, **_):
        self.cierra()
        self.s.capitulo(t, CAPITULOS[t.split(".")[0]])

    def h2(self, t, **_):
        widget = re.sub(r"^4\.\d\. ", "", t)
        if widget in self.iconos:
            self._pagina(t, self.resumen[widget], self.iconos[widget])
            self._al_cerrar = lambda: self._ayuda(re.sub(r"\W", "", widget).lower())
        elif t.endswith("Workflows de ejemplo"):
            self._pagina(t, "Tres workflows ya montados, con su captura y para descargar.")
            self._al_cerrar = self._ejemplos
        elif t.endswith("Los datos"):
            self._pagina(t, "Los cinco ficheros de los ejercicios, para descargar.")
            self._al_cerrar = self._datos
        else:
            self.s.h(2, t)

    def h3(self, t, **_):
        # en una página propia, que ya se lleva el nivel 2, sube uno
        self.s.h(2 if self.s.pag.padre else 3, t)

    def _pagina(self, *args):
        self.cierra()
        self.s.pagina(*args)

    def cierra(self):
        """Añade a la página que se acaba lo que solo tiene la web."""
        f, self._al_cerrar = self._al_cerrar, None
        if f:
            f()

    def _ayuda(self, widget):
        s = self.s
        s.h(2, "Ayuda completa")
        s.p("Es la página que abre **F1** dentro de Orange.")
        ayuda(s, os.path.join(self.doc, "widgets", widget + ".rst"), negritas=True)

    def _datos(self):
        s = self.s
        s.h(2, "Descargarlos")
        s.p("Cita la fuente si los usas. Los del USGS son de dominio público, y el del EMSC, CC BY 4.0.")
        for nombre, que, fuente, _ in ejercicios_texto.DATOS:
            s.descarga(os.path.join(PAQUETE, "tutorials", nombre) if nombre == "hualien.csv" else
                       os.path.join(RAIZ, "manual", "datos", nombre), "%s (%s)" % (que, fuente))

    def _ejemplos(self):
        s = self.s
        s.h(2, "Uno a uno")
        s.p("También puedes descargarlos y abrirlos con **File → Open**. Hace falta tener instalado el "
            "add-on.")
        for ruta in sorted(glob.glob(os.path.join(PAQUETE, "tutorials", "*.ows"))):
            flujo = ElementTree.parse(ruta).getroot()
            nombre = os.path.basename(ruta)[:-4]
            s.h(3, flujo.get("title"), referencia=False)
            s.p(etiquetas(flujo.get("description").split(" / ")[1]))
            s.figura(os.path.join(self.capturas, nombre + ".png"), "El ejemplo %s en el lienzo, con "
                     "sus notas en inglés y en español." % nombre[0], numerada=False)
            s.descarga(ruta, "Descargar el workflow")

    # - texto -
    def p(self, t, **_):
        self.s.p(etiquetas(t))

    def lista(self, *items):
        self.s.puntos([etiquetas(x) for x in items])

    def pasos(self, *items, desde=1):
        self.s.pasos([(etiquetas(x[0]), [etiquetas(y) for y in x[1]]) if isinstance(x, tuple)
                      else etiquetas(x) for x in items], desde)

    def recuadro(self, tipo, *textos, titulo=None):
        self.s.caja(TONOS[tipo], titulo or RECUADROS[tipo][0], *[
            [etiquetas(y) for y in x] if isinstance(x, list) else etiquetas(x) for x in textos])
        if tipo == "objetivo":
            self.s.pag.resumen = textos[0]

    def tabla(self, cabecera, filas, *_):
        self.s.tabla(cabecera, [[etiquetas(x) for x in f] for f in filas])

    def leyenda(self, *filas):
        self.tabla(["N.º", "Elemento", "Para qué sirve"],
                   [[str(i), *f] for i, f in enumerate(filas, 1)])

    def ficha(self, n, titulo, nivel, minutos, datos):
        self._pagina("Ejercicio %d. %s" % (n, titulo))
        self.s.ficha([("Nivel:", nivel), ("Duración:", minutos), ("Datos:", datos)])

    def codigo(self, t):
        self.s.codigo(t.strip("\n"))

    def con_icono(self, filas):
        self.s.iconos([(self.iconos[n], n, d) for _, n, d in filas])

    # - figuras -
    @staticmethod
    def _png(name):
        return name

    def _imagen(self, name, ancho=ANCHO - .6, **como):
        """La captura ya compuesta, igual que en el Word. Si sale dos veces igual, vale la misma."""
        clave = name, repr(sorted(como.items()))
        if clave not in self.usadas:
            n = sum(k[0] == name for k in self.usadas)
            self.usadas[clave] = os.path.join(self.trabajo, name + ("-%d" % (n + 1) if n else "")
                                              + ".png")
            compone(self.capturas, name, ancho, **como).save(self.usadas[clave])
        return self.usadas[clave]

    def figura(self, name, pie, ancho=ANCHO - .6, recorte=None, marcas=(), margen=16, borde=True):
        como = dict(recorte=recorte, marcas=marcas, margen=margen) if recorte or marcas else {}
        self.s.figura(self._imagen(name, ancho, **como), etiquetas(pie), ancho=ancho * CM, borde=borde)


def main():
    capturas = os.path.abspath(sys.argv[1])
    salida = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.join(RAIZ, "docs")
    with tempfile.TemporaryDirectory() as trabajo:
        m = ManualWeb(capturas, salida, trabajo)
        texto.contenido(m)
        m.cierra()
        m.s.escribe()
    print("web: %d páginas, %d figuras del manual" % (len(m.s.paginas) + 1, m.s.nfig))


if __name__ == "__main__":
    main()
