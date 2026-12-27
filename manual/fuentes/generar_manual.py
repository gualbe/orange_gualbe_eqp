# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Manual de usuario de orange_gualbe_eqp, en PDF (con LibreOffice, desde un Word que no se publica).

    generar_manual.py CARPETA_DE_CAPTURAS CARPETA_DE_SALIDA

Las capturas salen de ejercicios.py y flujos.py, y las cifras, de cifras.json; generar.sh lo
encadena todo, con la versión web. Se genera dos veces: la segunda, con los números de página del
índice, que se buscan en el PDF de la primera. Necesita python-docx, pypdf y Pillow.
"""
import json
import os
import subprocess
import sys
import tempfile
import tomllib

import ejercicios_texto
import lectura_texto
import widgets_texto
from cifras import ConCifras
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt
from maquetacion import GRIS, SUAVE, TONO_HEX, Manual

NOMBRE = "Manual_usuario_orange_gualbe_eqp"
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "pyproject.toml"),
          "rb") as _f:
    VERSION = tomllib.load(_f)["project"]["version"]
SOFFICE = "/Applications/LibreOffice.app/Contents/MacOS/soffice"
WIDGETS = widgets_texto.WIDGETS


def portada(m):
    for _ in range(2):
        m.doc.add_paragraph()
    p = m.doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for i, (icono, nombre, _) in enumerate(WIDGETS):
        if i:
            p.add_run(" ")
        m.dibujo(p, m._png("icono_" + icono), 1.3, "Icono de " + nombre)
    m.doc.add_paragraph()
    p = m.doc.add_paragraph(style="Title")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run("Earthquake Prediction para Orange")
    m.p("Manual de usuario del add-on **orange_gualbe_eqp**", True, 15, GRIS, 4)
    m.p("Del catálogo sísmico a una probabilidad que se compara con lo ya sabido", True, 12.5, GRIS, 22)
    t = m._tabla(1, [13], (160, 240))
    c = t.rows[0].cells[0]
    m._celda(c, SUAVE, SUAVE, TONO_HEX)
    m.rico(c.paragraphs[0], "**Qué encontrarás en este manual**")
    for tx in ("Qué se puede hacer con terremotos y datos, y qué no.",
               "Las ideas de sismología que hacen falta, sin dar nada por sabido.",
               "Los ocho widgets, con cada control señalado y explicado.",
               "Diez ejercicios guiados, con sus datos, sus pantallas y las cifras que salen.",
               "Los 27 indicadores: qué mide cada uno, su fórmula y de dónde sale.",
               "Cómo leer los resultados, los errores habituales, un glosario y el uso desde Python."):
        m.rico(c.add_paragraph(style="List Bullet"), tx).paragraph_format.space_after = Pt(2)
    m._cierra(t, [13])
    m._aire(8)
    t = m._tabla(1, [13], (140, 240))
    c = t.rows[0].cells[0]
    m._celda(c, "FFF4E5", "FFF4E5", "C77700")
    m.rico(c.paragraphs[0], "**Una probabilidad no es una predicción, y esto no es un sistema de alerta.** "
           "Es para investigar y enseñar. Para tu seguridad, sigue a protección civil.")
    m._cierra(t, [13])
    for _ in range(3):
        m.doc.add_paragraph()
    m.p("Versión %s del add-on · Diciembre de 2026" % VERSION, True, 10.5, GRIS, 2)
    m.p("Gualberto Asencio Cortés", True, 10.5, GRIS, 2)
    m.p("Licencia GPL-3.0-or-later", True, 9, GRIS)


def introduccion(m):
    m.h1("1. Qué se puede hacer y qué no")
    m.recuadro("atencion", "**Nadie sabe predecir un terremoto**: decir de antemano dónde, cuándo y de "
               "qué tamaño será. Este add-on tampoco. Lo que hace es estimar una *probabilidad*, para una "
               "zona y un plazo, y decir cuánto vale esa estimación.",
               "**No es un sistema de alerta.** No tomes con él ninguna decisión que afecte a la seguridad "
               "de nadie. Para eso están protección civil y el servicio sísmico de tu país.")
    m.p("**orange_gualbe_eqp** añade a Orange ocho widgets que llevan de un *catálogo sísmico*, la lista de "
        "los terremotos registrados, a un pronóstico. Por el camino enseñan si el catálogo es de fiar, "
        "preparan una tabla de la que aprender y, lo más importante, comparan el modelo con lo que la "
        "sismología ya sabe. Basta con saber usar Orange: la sismología necesaria está en el capítulo 3.")
    m.h2("1.1. La idea en una imagen")
    m.figura("idea", "De los sismos del pasado a una probabilidad. Cada caja es una pregunta.",
             borde=False)
    m.h2("1.2. Una probabilidad no es una predicción")
    m.tabla(["Frase", "¿La puede decir este add-on?"], [
        ["“Mañana habrá un terremoto de magnitud 7 en Japón.”", "**No.** Es una predicción, y nadie sabe "
         "hacerlas."],
        ["“En 30 días, la probabilidad de un M ≥ 6 en esta zona es del 20 %.”", "**Sí.** Es un pronóstico: "
         "admite que lo más probable es que no pase nada."],
        ["“Lo normal en esta zona es un 19 %.”", "**Sí**, y hay que decirlo siempre al lado: sin ello, el "
         "20 % parece una noticia y no lo es."],
        ["“Este modelo es mejor que las referencias.”", "**Solo si lo es con datos que no había visto** y "
         "frente a todas. Casi nunca pasa."],
        ["“La probabilidad es baja, así que no hay peligro.”", "**No.** Un 5 % ocurre una de cada veinte "
         "veces, y el peligro depende de los edificios, no solo del sismo."]], [7.6, 9.0], 9.5)
    m.p("Un pronóstico se juzga con muchos casos, nunca con uno. Si dice 20 % y no pasa nada, no ha "
        "fallado; si dice 20 % y hay un terremoto, no ha acertado. Lo que cuenta es que, de cada cien veces "
        "que dice 20 %, ocurra en unas veinte.")
    m.h2("1.3. Qué puedes esperar de verdad")
    m.p("Con los datos de Hualien (Taiwán) que trae el add-on y terremotos de magnitud 6 o más, **ningún "
        "modelo de los que probamos en este manual mejora a las referencias**. Con el sur de España y con "
        "Japón, tampoco. No es un defecto del programa, ni algo que se arregle con otro "
        "algoritmo: es lo que dicen los datos cuando se les pregunta sin trampas.")
    m.lista("Un modelo que “acierta el 95 %” suele estar mal probado. En el ejercicio 7 verás el mismo "
            "bosque aleatorio pasar de un AUC de [[e7_azar_rf]] a [[e7_rf]] al probarlo como se usaría.",
            "Que un modelo no mejore a las referencias también es un resultado, y vale la pena contarlo.",
            "Las referencias sí sirven: ETAS sabe cuánto sube la probabilidad después de un sismo grande.")


def primeros_pasos(m):
    m.h1("2. Instalación y primeros pasos")
    m.h2("2.1. Instalar el add-on")
    m.p("Necesitas **Orange 3.32 o posterior** y nada más: el resto ya viene con Orange. Lo hemos "
        "probado en macOS con Orange 3.40 y 3.41; en Windows, en Linux y con versiones anteriores, no.")
    m.pasos("En Orange, abre el menú **Options → Add-ons…**",
            "Pulsa **Add more…**, escribe `orange_gualbe_eqp` y acepta.",
            "Marca su casilla en la lista, pulsa **OK** y espera a que termine.",
            "Reinicia Orange. En el panel de widgets aparece la categoría **Earthquake Prediction**, de "
            "color azul.")
    m.recuadro("consejo", "Si prefieres el terminal, usa el Python de Orange, no el del sistema. En macOS: "
               "`/Applications/Orange.app/Contents/MacOS/python -m pip install orange_gualbe_eqp`. Para "
               "actualizar, añade `--upgrade`.")
    m.h2("2.2. Los ocho widgets")
    m.con_icono([(m._png("icono_" + i), n, d) for i, n, d in WIDGETS])
    m.p("Se conectan casi siempre en el mismo orden:", junto=True)
    m.figura("wf_mapa", "Mapa de widgets. Por el centro, el camino principal. Arriba, mirar el catálogo, "
             "separar réplicas y las referencias. Abajo, tu modelo, con cualquier widget de Orange que dé "
             "probabilidades.")
    m.h2("2.3. Un primer vistazo")
    m.p("Dos minutos y dos widgets, para ver si todo funciona:", junto=True)
    m.pasos("Añade **Earthquake Catalog** al lienzo y ábrelo.",
            "En «Ir a…» elige una región que te interese. Deja «USGS» y «Magnitud desde» 4,5.",
            "Pulsa «Descargar». Los puntos aparecen en el mapa: el tamaño es la magnitud, y el color, la "
            "profundidad.",
            "Conecta **Catalog Explorer** y pulsa «Reproducir».")
    m.recuadro("nota", "El widget no usa la red hasta que pulsas «Descargar». Lo que baja se guarda en tu "
               "ordenador, y la próxima vez se lee de ahí.")
    m.h2("2.4. Idioma, ayuda y convenciones")
    m.lista("Los **nombres de los widgets y de las conexiones** están siempre en inglés, como en el resto de "
            "Orange, para que los workflows se puedan compartir. Todo lo demás, en español o en inglés.",
            "El **idioma** se cambia con el selector que hay abajo a la derecha en cualquiera de los ocho "
            "widgets, y vale para todos.",
            "**F1**, o el botón **?** de abajo a la izquierda, abre la ayuda del widget.",
            "Este manual se abre desde el menú **Help → Add-on User Manuals → Earthquake Prediction** "
            "(la versión web, con conexión).",
            "Todas las **fechas y horas** son UTC, la hora universal, que es la de los catálogos.",
            "**M ≥ 6** se lee “magnitud 6 o mayor”.")
    m.recuadro("nota", "En este manual, los textos entre comillas y en azul, como «Descargar», son etiquetas "
               "de la pantalla. Los nombres de widgets y conexiones se escriben como aparecen en Orange. Los "
               "widgets propios de Orange se ven en inglés.")
    m.h2("2.5. Workflows de ejemplo")
    m.p("El add-on trae tres workflows montados, con los terremotos de Hualien (Taiwán) de 1973 a 2024 y "
        "notas en inglés y en español que dicen qué mirar. No necesitan conexión.")
    m.pasos("Abre el menú **Help → Example Workflows**.",
            "Busca los que empiezan por **Earthquake Prediction**: los demás son de Orange o de otros "
            "add-ons.", "Elige uno y pulsa **Open**.")
    m.figura("ejemplos", "Los tres ejemplos en el cuadro Example Workflows.", 10.5)
    m.tabla(["Ejemplo", "Qué enseña", "Para seguir"], [
        ["**1.** From a catalogue to a table to learn from", "Ver un catálogo, revisarlo, separar las "
         "réplicas y preparar los indicadores.", "Ejercicios 2, 3, 5 y 6"],
        ["**2.** Why testing at random misleads", "El mismo modelo, probado al azar y con el futuro.",
         "Ejercicio 7"],
        ["**3.** A forecast, with what it is worth", "Comparar un modelo con las referencias, quedarse con "
         "la mejor y ver la probabilidad.", "Ejercicios 8 y 10"]], [6.0, 7.2, 3.4], 9)
    m.recuadro("nota", "Orange abre una copia sin nombre: cámbiala sin miedo y, si quieres conservarla, "
               "guárdala con **File → Save As…**")


def ideas(m):
    m.h1("3. Las ideas que necesitas")
    m.p("Ocho ideas, en el orden en que aparecen al trabajar. Si ya sabes sismología, lee al menos los "
        "apartados 3.6 a 3.8.")
    m.h2("3.1. La magnitud")
    m.p("Mide el tamaño de un terremoto en su origen. La escala es logarítmica: cada unidad es una amplitud "
        "diez veces mayor y unas **32 veces más energía**. Un M 7 libera como mil M 5. No hay que "
        "confundirla con la *intensidad*, que es lo que se nota en cada sitio y depende de la distancia y del "
        "suelo.")
    m.p("Hay varias escalas (Mw, mb, ML, Ms…), que no miden lo mismo. Se parecen en los sismos medianos y "
        "se separan en los grandes y en los pequeños. Un catálogo que las mezcla tiene un ruido que "
        "conviene conocer.")
    m.h2("3.2. La ley de Gutenberg-Richter y el valor b")
    m.p("Los terremotos pequeños son mucho más frecuentes que los grandes, y lo son de una manera muy "
        "regular: por cada M 6 hay unos diez M 5 y unos cien M 4. En fórmula, log₁₀ N(≥M) = a − b·M.",
        junto=True)
    m.figura("e3_ley", "Los sismos de Hualien. Cada punto es el número de sismos de esa magnitud o mayores. "
             "Desde M [[e3_mc]] siguen una recta: su pendiente es b.", recorte=("law",), margen=(30, 36), ancho=14.5)
    m.lista("**b** es la pendiente. Casi siempre está cerca de 1. Con b mayor hay más sismos pequeños por "
            "cada grande; con b menor, menos.",
            "**a** depende de la actividad de la zona y de los años que abarque el catálogo.",
            "Un b muy lejos de 1 suele ser una pista de que algo va mal en los datos, no en la Tierra.")
    m.h2("3.3. La completitud")
    m.p("En la figura anterior, los puntos se doblan por debajo de M [[e3_mc]]. No es que haya pocos "
        "terremotos pequeños: es que **la red no los registró todos**. La *magnitud de completitud*, Mc, es "
        "aquella desde la que no falta ninguno.")
    m.p("Es la comprobación más importante de todas. Las redes mejoran con los años y registran cada vez "
        "más sismos pequeños; quien no lo tenga en cuenta verá “un aumento de la actividad” que solo es una "
        "red mejor. En el ejercicio 4 verás el caso contrario: un catálogo que deja de recoger los pequeños "
        "de un año para otro.")
    m.h2("3.4. Réplicas, precursores y sismos principales")
    m.p("Un terremoto grande desencadena otros: sus **réplicas**. Son muchas el primer día y cada vez menos "
        "después, según la ley de Omori-Utsu. Si uno mayor llega después de otros más pequeños, a esos se "
        "les llama **precursores**, pero solo *a posteriori*: mientras ocurren, no se distinguen de "
        "cualquier otro sismo.")
    m.figura("e2_animacion", "Hualien, cinco días después del terremoto de magnitud [[e2_m]] de abril de "
             "2024. En color vivo, sus réplicas; apagado, todo lo anterior.", recorte=("map",), margen=2,
             ancho=9)
    m.p("Los terremotos, por tanto, **se agrupan solos**. Un modelo que diga “es más probable después de uno "
        "grande” acertará muchas veces sin haber descubierto nada nuevo.")
    m.h2("3.5. Poisson y ETAS: lo que ya se sabe")
    m.tabla(["Modelo", "Qué supone", "Qué contesta"], [
        ["**Poisson**", "Los sismos llegan al azar, siempre al mismo ritmo y sin memoria.",
         "La misma probabilidad todos los días."],
        ["**Actividad reciente**", "Solo importa la mayor magnitud de los últimos días.",
         "Más si ha habido un sismo grande hace poco."],
        ["**ETAS**", "Hay un fondo constante y, además, cada sismo puede tener réplicas, que pueden tener "
         "las suyas. Más cuanto mayor es, y menos según pasa el tiempo.",
         "Sube mucho después de uno grande y baja poco a poco."]], [3.6, 7.8, 5.2], 9.5)
    m.p("Son las **referencias**: lo que hay que mejorar para poder decir que un modelo aporta algo. ETAS es "
        "la más difícil, porque es un buen resumen de lo que se sabe de las réplicas.")
    m.h2("3.6. Qué ve cada fila, y qué se le pregunta")
    m.p("Para aprender, el catálogo se convierte en una tabla. Cada fila es un momento: a la izquierda, lo "
        "que se sabía; a la derecha, lo que pasó después.", junto=True)
    m.figura("fila", "Una fila de Seismic Features. Los indicadores solo miran hacia atrás, y la clase, solo "
             "hacia delante.", borde=False)
    m.recuadro("atencion", "**Usar el futuro es el error más fácil de cometer.** Basta con calcular algo con "
               "todo el catálogo, por ejemplo qué sismos son réplicas, para que el pasado sepa cosas que "
               "nadie sabía. El resultado parece magnífico y no sirve para nada. Los indicadores de "
               "este add-on nunca miran más allá de su fecha.")
    m.h2("3.7. Por qué no se prueba al azar")
    m.p("La validación cruzada de siempre reparte las filas al azar. Con terremotos es una trampa: dos filas "
        "seguidas ven casi los mismos sismos y comparten la respuesta. Si una sirve para aprender y la otra "
        "para probar, el modelo ya ha visto el examen.", junto=True)
    m.figura("cortes", "Arriba, al azar. Abajo, como lo hace Forecast Evaluation: aprende del pasado, deja "
             "libre lo que dura el plazo y prueba con lo que vino después. Repite en varios cortes.",
             borde=False)
    m.h2("3.8. Qué quiere decir mejorar a una referencia")
    m.p("El error de un pronóstico se mide con el **Brier**: la media de (probabilidad − lo que pasó)², "
        "donde lo que pasó es 1 o 0. Un modelo mejora a una referencia si su Brier es menor, **y la "
        "diferencia no se explica por azar**. Como unas pocas secuencias grandes mandan mucho, hacen falta "
        "muchos años para estar seguro. Por eso la respuesta más frecuente es “no se sabe”, y es una "
        "respuesta honesta.")
    m.p("Forecast Evaluation solo dice que un modelo mejora si gana a **todas** las referencias, cada una con "
        "una confianza del 95 %.")


def contenido(m):
    """Todo el manual, menos la portada y el índice. Lo usan el Word y la web (manual_web.py)."""
    m = ConCifras(m)
    introduccion(m)
    primeros_pasos(m)
    ideas(m)
    widgets_texto.widgets(m)
    ejercicios_texto.escribe(m)
    widgets_texto.indicadores(m)
    lectura_texto.lectura(m)
    lectura_texto.errores(m)
    lectura_texto.mensajes(m)
    lectura_texto.apendices(m)


def escribe(capturas, salida, trabajo, paginas):
    m = Manual(capturas, trabajo, paginas)
    portada(m)
    m.titulo(1, "Índice", indice=False)
    hueco = m.doc.add_paragraph()._p
    contenido(m)
    m.pon_indice(hueco)
    m.cabecera_y_pie("Earthquake Prediction para Orange · Manual de usuario")
    c = m.doc.core_properties
    c.title = "Earthquake Prediction para Orange: manual de usuario"
    c.author, c.subject, c.language = "Gualberto Asencio Cortés", "orange_gualbe_eqp " + VERSION, "es-ES"
    c.comments = c.keywords = ""
    m.doc.save(salida)
    return m.indice


def a_pdf(docx, carpeta):
    with tempfile.TemporaryDirectory() as perfil:
        subprocess.run([SOFFICE, "-env:UserInstallation=file://" + perfil, "--headless",
                        "--convert-to", "pdf", "--outdir", carpeta, docx], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return os.path.join(carpeta, os.path.splitext(os.path.basename(docx))[0] + ".pdf")


def busca_paginas(pdf, indice):
    """En qué página está cada título: las que tienen puntos de relleno son del índice."""
    from pypdf import PdfReader
    textos = ["".join(p.extract_text().split()) for p in PdfReader(pdf).pages]
    i = next(n for n, t in enumerate(textos) if "Índice" in t)
    while textos[i].count("....") > 3 or "Índice" in textos[i][:80]:
        i += 1
    out = {}
    for _, text, _ in indice:
        clave = "".join(text.split())
        i = next(n for n in range(i, len(textos)) if clave in textos[n])
        out[text] = i + 1
    return out, len(textos)


def main():
    capturas, salida = (os.path.abspath(a) for a in sys.argv[1:3])
    docx = os.path.join(salida, NOMBRE + ".docx")
    with tempfile.TemporaryDirectory() as t:
        borrador = os.path.join(t, NOMBRE + ".docx")
        indice = escribe(capturas, borrador, t, {})
        paginas, n = busca_paginas(a_pdf(borrador, t), indice)
        escribe(capturas, docx, t, paginas)
    pdf = a_pdf(docx, salida)
    otra, total = busca_paginas(pdf, indice)
    assert otra == paginas and total == n, "el índice ha movido las páginas"
    print(json.dumps(paginas, ensure_ascii=False, indent=1))
    print("%d páginas, %.1f y %.1f MB" % (total, os.path.getsize(docx) / 1e6,
                                        os.path.getsize(pdf) / 1e6))


if __name__ == "__main__":
    main()
