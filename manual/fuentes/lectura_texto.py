# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Cómo leer los resultados, errores habituales, mensajes y apéndices (capítulos 7 a 9 y A a C)."""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))


def lectura(m):
    m.h1("7. Cómo leer los resultados")
    m.h2("7.1. El veredicto")
    m.tabla(["Dice", "Quiere decir", "Qué hacer"], [
        ["**Mejora a todas**", "Su Brier es menor que el de cada una de las referencias, con una confianza del "
         "95 % en cada comparación.", "Celebrarlo con calma: comprueba con otra zona u otro periodo."],
        ["**Es peor**", "Al menos una referencia le gana con esa confianza.", "Usa esa referencia."],
        ["**No se sabe**", "La diferencia puede deberse al azar. No significa que sean iguales.",
         "Usa la referencia, que es más sencilla, o consigue más datos."],
        ["**Pocos datos**", "Hay menos de 8 bloques de tiempo, o Sí en menos de 3 de ellos.",
         "Un catálogo más largo, una magnitud menor o un plazo más corto."]], [3.4, 7.4, 5.8], 9)
    m.p("Es prudente a propósito. Lo probamos con 540 catálogos simulados en los que los indicadores no tenían "
        "relación con la respuesta: en ninguno dijo que un modelo mejoraba. A cambio, a veces dirá «No se sabe» "
        "de un modelo que sí aporta algo.")
    m.h2("7.2. Las medidas")
    m.tabla(["Medida", "Qué pregunta contesta", "Azar", "Perfecto", "Ojo"], [
        ["**Brier**", "¿Cuánto se apartan las probabilidades de lo que pasó?", "El de la frecuencia habitual",
         "0", "Solo se compara entre métodos con la misma pregunta y las mismas filas."],
        ["**AUC**", "¿Da más probabilidad a los Sí que a los No?", "0,5", "1", "No ve si las probabilidades son "
         "exageradas: solo mira el orden."],
        ["**Precisión**", "Cuando da valores altos, ¿acierta?", "La parte de Sí", "1", "Compárala siempre con la "
         "parte de Sí."],
        ["**R**", "Parte de los Sí que anuncia menos parte de los No que anuncia.", "0", "1", "Anunciar es dar "
         "más probabilidad que la habitual."],
        ["**Ganancia**", "¿Cuántas veces más frecuentes son los Sí cuando los anuncia?", "1", "Depende", "Es fácil "
         "tenerla alta anunciando poquísimas veces."]], [2.2, 5.0, 2.6, 1.9, 4.9], 8.5)
    m.recuadro("consejo", "Si solo miras una, que sea el **Brier**, que castiga tanto equivocarse como exagerar. "
               "El veredicto sale de él.")
    m.h2("7.3. Los intervalos")
    m.p("Debajo de cada medida va su intervalo del 95 %: con otros años parecidos, la medida se movería por ahí. "
        "Suelen ser **anchos**, y no es un fallo. Mil quinientas filas no son mil quinientos casos: las seguidas "
        "comparten sismos y plazo. El widget parte el tiempo en 20 bloques como mucho y cuenta con ellos.")
    m.p("Que dos intervalos se solapen no decide nada por sí solo. La comparación entre dos métodos se hace "
        "aparte, con la diferencia en las mismas filas, y es la que da el veredicto.")
    m.h2("7.4. El diagrama de Molchan")
    m.figura("e10_evaluacion", "Diagrama de Molchan (izquierda) y error ahorrado (derecha) del ejercicio 10.",
             recorte=("molchan", "saved", "legend"), margen=(4, 36), ancho=11)
    m.p("Imagina que avisas cuando la probabilidad pasa de un umbral. Al bajarlo, avisas más tiempo (hacia la "
        "derecha) y se te escapan menos sismos (hacia abajo).")
    m.lista("La **diagonal** es avisar al azar: con el 30 % del tiempo se te escapa el 70 % de los sismos.",
            "**Cuanto más abajo, mejor.** Arriba a la izquierda está no avisar nunca; abajo a la derecha, avisar "
            "siempre. Los dos son inútiles, y están en la diagonal.",
            "Si la curva cae mucho al principio y luego va paralela a la diagonal, reconoce las réplicas de los "
            "grandes y poco más.")
    m.h2("7.5. El error ahorrado")
    m.p("Va sumando, fila a fila, lo que ha fallado de más cada referencia. Si la línea **sube**, el modelo va "
        "ganando; si baja, perdiendo. Las líneas verticales son los cortes.")
    m.lista("**Subida constante**: gana casi siempre. Es lo que se busca.",
            "**Un solo escalón**: toda la ventaja viene de una secuencia. Con otra podría ser al revés.",
            "**Se hunde de golpe**: en la figura, la logística pierde frente a ETAS después del terremoto de "
            "2011.")
    m.h2("7.6. La probabilidad final")
    m.pasos("Mira la **de las referencias**. Si se parecen, no hay nada especial.",
            "Mira **lo bueno que ha sido** el modelo. Si es peor que una referencia, quédate con la referencia.",
            "Mira **qué pasó con valores parecidos**. Si dijo 14 % y ocurrió el 28 % de las veces, se queda "
            "corto.",
            "Mira **hasta cuándo llegan los datos**.",
            "Cuéntala con su plazo, su zona, su magnitud y lo normal en esa zona. **Una probabilidad sola no dice "
            "nada.**")
    m.recuadro("atencion", "No conviertas una probabilidad en un “sí” o un “no”, y no la difundas como un aviso. "
               "Si te preocupa un terremoto donde vives, lo útil es saber qué hacer antes, durante y después: lo "
               "explica protección civil.")


def errores(m):
    m.h1("8. Errores habituales")
    m.p("Casi todos dan resultados *mejores* de lo que son. Por eso son difíciles de ver: nadie busca el fallo "
        "cuando todo va bien.")
    for titulo, mal, bien in (
        ("Usar el futuro", "Calcular algo con todo el catálogo y dárselo a filas del pasado: un filtro, una "
         "normalización hecha con todas las filas, una columna añadida a mano.",
         "Usa los indicadores de Seismic Features, y prueba con Forecast Evaluation. Si añades una columna "
         "tuya, pregúntate si ese día se podía saber."),
        ("Separar las réplicas y luego pronosticar", "Es usar el futuro sin darse cuenta: que un sismo sea "
         "precursor o principal se decide con lo que vino después.",
         "Para pronosticar, usa *Complete Catalog*. Si necesitas quitar réplicas, marca «Decidir cada uno solo "
         "con el pasado»."),
        ("Preguntar por una zona mayor que la descargada", "Si el círculo de la pregunta se sale de la zona del "
         "catálogo, faltan sismos, y algunos No son falsos.",
         "Descarga una zona mayor que la de la pregunta. El widget dice qué parte queda fuera."),
        ("Probar muchos modelos y contar el mejor", "Con veinte pruebas, alguna saldrá bien por azar. Pasa igual "
         "al cambiar la magnitud, los días, la ventana o los años.",
         "Decide la pregunta antes de mirar. Si pruebas varias cosas, cuéntalas todas, y confirma la "
         "elegida con una zona o unos años que no hayas tocado."),
        ("Probar al azar", "Las filas seguidas son casi iguales, y el modelo encuentra en la prueba lo que ya "
         "ha visto (ejercicio 7).", "Forecast Evaluation, y no la validación cruzada de Test and Score."),
        ("No mirar la completitud", "Los indicadores miden entonces la red, y no la Tierra (ejercicio 4).",
         "Pasa siempre por Catalog Quality, y mira la pestaña «En el tiempo»."),
        ("Pronosticar con una fila por sismo", "El modelo solo ha visto momentos en los que acababa de haber uno, "
         "y dará de más un día cualquiera.", "En «Filas», elige «Un intervalo fijo»."),
        ("Preguntar por algo demasiado raro", "Con un 1 % de Sí, decir siempre No acierta el 99 %.",
         "Baja la magnitud o alarga el plazo. Y no mires la exactitud: mira el Brier."),
        ("Olvidar lo que es normal", "“Un 20 % de probabilidad” impresiona hasta que se sabe que allí siempre es "
         "un 20 %.", "Da siempre la cifra junto a la de las referencias."),
        ("Usar datos viejos", "El plazo empieza donde acaban los datos. Con un catálogo de hace un mes no se "
         "pronostica el mes que viene.", "Vuelve a pulsar «Descargar» antes de pronosticar.")):
        m.h2(titulo, indice=False)
        m.p(mal)
        m.p("**Qué hacer.** " + bien)


def mensajes(m):
    m.h1("9. Mensajes y problemas frecuentes")
    m.h2("9.1. Al descargar o abrir un fichero")
    c = ["Mensaje", "Causa y solución"]
    a = [7.0, 9.6]
    m.tabla(c, [
        ["«Hay más de … sismos. Sube la magnitud mínima, o acorta el periodo o la zona.»", "El tope es de "
         "500.000. En la mayoría de los casos sobra con pedir desde la magnitud de completitud."],
        ["«… no contesta. Prueba más tarde: lo que ya se había descargado se conserva.»", "El servicio está "
         "saturado o caído. Más tarde, pulsa «Descargar» y seguirá desde ahí. O prueba otro servicio."],
        ["«No hay conexión con …»", "Comprueba la red. En algunas empresas hay que pedir que permitan la "
         "dirección del servicio."],
        ["«Ahí no hay sismos: baja la magnitud, o amplía la zona o el periodo.»", "Puede que el servicio no "
         "cubra esa zona: INGV es Italia y SCEDC, el sur de California."],
        ["«No se distinguen las columnas del fichero…»", "El fichero debe ser una tabla, con los nombres de las "
         "columnas en la primera línea. Quita los títulos de encima."],
        ["«No se puede leer ninguna fecha en la columna …»", "Has elegido otra columna, o un formato raro. En "
         "«Columnas», revisa «Fecha» y «Hora»."],
        ["«Las fechas pueden ser día-mes o mes-día: se leen como día-mes…»", "Ninguna fecha pasa del día 12. Si es "
         "al revés, cámbialo en «Fechas»."],
        ["«La latitud y la longitud están intercambiadas…»", "Marca «Intercambiar latitud y longitud»."],
        ["«Quedan fuera … filas sin una fecha válida.»", "Mira esas filas en el fichero: suelen ser notas al "
         "pie o líneas vacías."]], a, 9)
    m.h2("9.2. Al preparar los datos")
    m.tabla(c, [
        ["«No se puede estimar la completitud con … sismos: hacen falta al menos …»", "Amplía la zona, el "
         "periodo o la magnitud mínima de la descarga. O ponla a mano."],
        ["«Al final del periodo sigue sin ser completo en M …»", "Últimamente faltan sismos de esa magnitud. "
         "Prueba con una mayor, a mano, o con otro servicio."],
        ["«No coinciden: probablemente la completitud cambia con el tiempo.»", "Las dos estimaciones de b se "
         "apartan. Mira «En el tiempo»."],
        ["«Es raro: b suele estar cerca de 1…»", "Revisa la completitud, los tipos de magnitud mezclados y si hay "
         "explosiones de cantera."],
        ["«Esta separación usa el futuro…»", "Es normal en Declustering. Solo importa si vas a pronosticar."],
        ["«Hay … sismos de magnitud … o mayor, y la ventana necesita …»", "Baja la magnitud de referencia o "
         "acorta la ventana."],
        ["«Casi todas las filas tienen la misma clase…»", "La pregunta es demasiado rara o demasiado "
         "frecuente."],
        ["«A este catálogo se le quitaron las réplicas usando el futuro…»", "Conecta *Complete Catalog* de "
         "Catalog Quality, y no la salida de Declustering."],
        ["«El … del círculo objetivo queda fuera de la zona de este catálogo…»", "Haz el círculo menor o "
         "descarga una zona mayor."],
        ["«La magnitud objetivo es menor que la de referencia…»", "La pregunta incluye sismos que al catálogo le "
         "faltan. Súbela."]], a, 9)
    m.h2("9.3. Al evaluar y pronosticar")
    m.tabla(c, [
        ["«ETAS necesita el catálogo: conéctalo a la entrada Catalog.»", "Une *Complete Catalog* con la entrada "
         "*Catalog*, además de *Features* con *Data*."],
        ["«ETAS no ha convergido con estos sismos.»", "Pocos sismos, un enjambre o un catálogo incompleto. Usa "
         "actividad reciente, o amplía la zona o el periodo."],
        ["«No hay bastante pasado del que aprender…»", "Antes de cada prueba tiene que haber 30 filas, con Sí y "
         "con No. Usa un catálogo más largo, una magnitud menor o un plazo más corto."],
        ["«Conecta también el catálogo, para comparar con ETAS…»", "Sin ETAS, el veredicto es más fácil de lo que "
         "debe."],
        ["«No se ha podido evaluar …»", "Ese modelo ha fallado, y dice por qué. Los demás siguen."],
        ["«Nadie ha comprobado este modelo…»", "Conecta su *Learner* a Forecast Evaluation, y ese widget a "
         "Earthquake Forecast."],
        ["«En la evaluación, una referencia fue mejor que este modelo…»", "Usa la referencia."],
        ["«Los datos terminan hace … días…»", "Vuelve a descargar: el pronóstico no sabe lo que ha pasado desde "
         "entonces."],
        ["«La evaluación conectada es de otro pronóstico…»", "Has cambiado la pregunta en un sitio y no en el "
         "otro. Usa el mismo Seismic Features para todo."],
        ["«Este modelo solo ha visto momentos en los que acababa de haber un sismo…»", "En Seismic Features, "
         "elige «Un intervalo fijo»."]], a, 9)
    m.h2("9.4. Preguntas frecuentes")
    for q, r in (
        ("¿Por qué mis cifras no son las del manual?", "Si has descargado los datos, es lo normal: los servicios "
         "los corrigen y añaden sismos. Con los ficheros del manual, deberían salir iguales o casi."),
        ("¿Dónde se guarda lo descargado?", "En la carpeta de datos de Orange, en tu ordenador. «Borrar», en "
         "Earthquake Catalog, lo quita todo. Lo que tiene más de 90 días se renueva al volver a descargar."),
        ("¿Envía algo de mis datos?", "No. Solo sale a la red al pulsar «Descargar», y lo único que envía es la "
         "petición: fechas, zona y magnitud. Los ficheros que abres no salen de tu ordenador."),
        ("¿Qué modelos puedo usar?", "Cualquiera de Orange que dé probabilidades: regresión logística, bosques, "
         "Gradient Boosting, redes neuronales, Naive Bayes…"),
        ("¿Sirve para volcanes o para sismos inducidos?", "Se puede explorar y medir la completitud. Pero son "
         "enjambres, y las referencias, que suponen sismos principales con réplicas, encajan peor."),
        ("¿Cómo cito los datos?", "El resumen de Earthquake Catalog lo dice para cada servicio. Añade la fecha de "
         "la descarga.")):
        m.h3(q)
        m.p(r)


def apendices(m):
    m.h1("Apéndice A. Uso desde Python")
    m.p("Los widgets usan un motor sin ventanas, en `orangecontrib.orange_gualbe_eqp.core`, que puedes llamar "
        "desde **Python Script** o desde un cuaderno, con el Python de Orange. Este programa hace el camino "
        "entero con `hualien.csv`:", junto=True)
    with open(os.path.join(AQUI, "ejemplo_python.py"), encoding="utf-8") as f:
        m.codigo(f.read())
    m.p("Escribe esto:", junto=True)
    m.codigo("[[e11_salida]]")
    m.p("*unknown* quiere decir que no se sabe si la regresión logística mejora a las referencias. Su Brier es "
        "bastante mayor, pero la mayor parte de lo que falla de más viene de uno solo de los cinco periodos de "
        "prueba, y con eso no se puede asegurar que sea peor.")
    m.p("Sin `Normalize`, que pone los indicadores en la misma escala, la regresión logística se para antes de "
        "acabar y su resultado depende de dónde se pare. `Impute` rellena los huecos.")
    m.recuadro("nota", "El motor es del propio add-on y puede cambiar de una versión a otra. Si tu trabajo depende "
               "de él, anota la versión que usaste. Cada módulo cita sus referencias en la cabecera.")

    m.h1("Apéndice B. Glosario")
    m.tabla(["Término", "Significado"], [
        ["AUC", "Cuántas veces un método da más probabilidad a un Sí que a un No. 0,5 es el azar."],
        ["Brier", "Error cuadrático medio de unas probabilidades. Cuanto menor, mejor."],
        ["Catálogo", "Lista de terremotos, con fecha, posición, profundidad y magnitud."],
        ["Completitud (Mc)", "Magnitud desde la que el catálogo no se deja ninguno."],
        ["Corte", "Fecha en la que se para de aprender y se empieza a probar."],
        ["Enjambre", "Muchos sismos seguidos sin uno principal claro."],
        ["Epicentro", "Punto de la superficie que está justo encima de donde empieza el terremoto."],
        ["ETAS", "*Epidemic-Type Aftershock Sequence*: modelo en el que cada sismo puede tener réplicas, y estas "
         "las suyas."],
        ["Independiente", "Sismo que no es réplica ni precursor de otro, según un método."],
        ["Intensidad", "Lo que se nota en un lugar. No es la magnitud."],
        ["Learner y Model", "En Orange, un algoritmo sin entrenar y uno ya entrenado."],
        ["Magnitud (Mw, mb, ML, Ms)", "Tamaño del terremoto. Hay varias escalas; Mw es la que mejor mide los "
         "grandes."],
        ["Magnitud de referencia (Mref)", "Desde la que cuentan los sismos en los indicadores."],
        ["Molchan, diagrama de", "Sismos que se escapan según el tiempo que se pasa avisando."],
        ["Plazo", "Los días a los que se refiere la pregunta."],
        ["Poisson, proceso de", "Sucesos al azar, a ritmo constante y sin memoria."],
        ["Precursor", "Sismo anterior a otro mayor del mismo grupo. Solo se sabe después."],
        ["Probabilidad y predicción", "Una probabilidad dice con qué frecuencia pasa algo así. Una predicción, "
         "que va a pasar: con los terremotos, nadie sabe."],
        ["Referencia", "Método sencillo o ya conocido con el que hay que comparar un modelo."],
        ["Réplica", "Sismo que otro anterior ha desencadenado."],
        ["UTC", "Hora universal. En la España peninsular es una hora menos, o dos en verano."],
        ["Valor b", "Proporción entre sismos pequeños y grandes. Suele estar cerca de 1."],
        ["Ventana", "Los últimos sismos que mira cada indicador."]], [4.8, 11.8], 9)

    m.h1("Apéndice C. Créditos, licencias y referencias")
    m.h2("Autoría y licencia", indice=False)
    m.p("orange_gualbe_eqp es obra de **Gualberto Asencio Cortés**. Es software libre con licencia "
        "GPL-3.0-or-later, con los términos adicionales que recoge el archivo `NOTICE`. Se distribuye sin ninguna "
        "garantía.")
    m.p("Se inspira en **EarthquakesETL**, de **Elena Carrasco Hurtado** (GPL-3), que ya llevaba catálogos "
        "sísmicos a Orange y calculaba indicadores: https://github.com/gualbe/orange-earthquakes-etl. El diseño y "
        "el código de orange_gualbe_eqp son nuevos, y no contienen código de aquel.")
    m.h2("Datos y mapas", indice=False)
    m.lista("**USGS**: U.S. Geological Survey, Advanced National Seismic System (ANSS) Comprehensive Catalog. "
            "Dominio público. https://doi.org/10.5066/F7MS3QZH",
            "**EMSC**: EMSC-CSEM, SeismicPortal. CC BY 4.0. https://www.seismicportal.eu. En "
            "`sur_espana_emsc.csv` solo se ha cambiado el formato.",
            "**Costas y fronteras**: Natural Earth. Dominio público. https://www.naturalearthdata.com",
            "**Orange Data Mining** y sus iconos, que salen en las capturas: Laboratorio de Bioinformática de la "
            "Universidad de Liubliana. GPL-3.0 o posterior. https://orangedatamining.com",
            "**Lo que descargues** es de cada servicio, con sus condiciones. Cítalo como dice el widget.")
    m.h2("Para saber más", indice=False)
    m.lista("Código, versiones e incidencias: https://github.com/gualbe/orange_gualbe_eqp",
            "Paquete: https://pypi.org/project/orange-gualbe-eqp/")
    m.h2("Referencias", indice=False)
    m.lista(*REFERENCIAS)


REFERENCIAS = (
    "Aki, K. (1965). Maximum likelihood estimate of b in the formula log N = a − bM and its confidence limits. "
    "*Bull. Earthq. Res. Inst.* 43, 237-239.",
    "Aki, K. (1981). A probabilistic synthesis of precursory phenomena. En *Earthquake Prediction*, AGU, 566-574.",
    "Asim, K. M. et al. (2018). Earthquake prediction model using support vector regressor and hybrid neural "
    "networks. *PLOS ONE* 13, e0199004.",
    "Baiesi, M. y Paczuski, M. (2004). Scale-free networks of earthquakes and aftershocks. *Phys. Rev. E* 69, "
    "066106.",
    "Brier, G. W. (1950). Verification of forecasts expressed in terms of probability. *Mon. Weather Rev.* 78, "
    "1-3.",
    "Cao, A. y Gao, S. S. (2002). Temporal variation of seismic b-values beneath northeastern Japan island arc. "
    "*Geophys. Res. Lett.* 29(9).",
    "Cornell, C. A. (1968). Engineering seismic risk analysis. *BSSA* 58, 1583-1606.",
    "Gardner, J. K. y Knopoff, L. (1974). Is the sequence of earthquakes in Southern California, with aftershocks "
    "removed, Poissonian? *BSSA* 64, 1363-1367.",
    "Hanssen, A. W. y Kuipers, W. J. A. (1965). On the relationship between the frequency of rain and various "
    "meteorological parameters. *Meded. Verh.* 81, KNMI.",
    "Künsch, H. R. (1989). The jackknife and the bootstrap for general stationary observations. *Ann. Stat.* 17, "
    "1217-1241.",
    "Luen, B. y Stark, P. B. (2012). Poisson tests of declustered catalogues. *Geophys. J. Int.* 189, 691-700.",
    "Martínez-Álvarez, F. et al. (2013). Determining the best set of seismicity indicators to predict "
    "earthquakes. *Knowl.-Based Syst.* 50, 198-210.",
    "Matthews, M. V. y Reasenberg, P. A. (1988). Statistical methods for investigating quiescence and other "
    "temporal seismicity patterns. *PAGEOPH* 126, 357-372.",
    "Molchan, G. M. (1991). Structure of optimal strategies in earthquake prediction. *Tectonophysics* 193, "
    "267-276.",
    "Ogata, Y. (1988). Statistical models for earthquake occurrences and residual analysis for point processes. "
    "*J. Am. Stat. Assoc.* 83, 9-27.",
    "Panakkat, A. y Adeli, H. (2007). Neural network models for earthquake magnitude prediction using multiple "
    "seismicity indicators. *Int. J. Neural Syst.* 17, 13-33.",
    "Reasenberg, P. A. y Jones, L. M. (1989). Earthquake hazard after a mainshock in California. *Science* 243, "
    "1173-1176.",
    "Reyes, J., Morales-Esteban, A. y Martínez-Álvarez, F. (2013). Neural networks to predict earthquakes in "
    "Chile. *Appl. Soft Comput.* 13, 1314-1328.",
    "Shi, Y. y Bolt, B. A. (1982). The standard error of the magnitude-frequency b value. *BSSA* 72, 1677-1687.",
    "Tinti, S. y Mulargia, F. (1987). Confidence intervals of b values for grouped magnitudes. *BSSA* 77, "
    "2125-2134.",
    "Utsu, T., Ogata, Y. y Matsu'ura, R. S. (1995). The centenary of the Omori formula for a decay law of "
    "aftershock activity. *J. Phys. Earth* 43, 1-33.",
    "van der Elst, N. J. (2021). B-positive: a robust estimator of aftershock magnitude distribution in "
    "transiently incomplete catalogs. *JGR Solid Earth* 126, e2020JB021027.",
    "Wiemer, S. y Wyss, M. (2000). Minimum magnitude of completeness in earthquake catalogs. *BSSA* 90, 859-869.",
    "Woessner, J. y Wiemer, S. (2005). Assessing the quality of earthquake catalogues. *BSSA* 95, 684-698.",
    "Zaliapin, I. y Ben-Zion, Y. (2013). Earthquake clusters in southern California I: Identification and "
    "stability. *JGR Solid Earth* 118, 2847-2864.",
    "Zechar, J. D. y Jordan, T. H. (2008). Testing alarm-based earthquake predictions. *Geophys. J. Int.* 172, "
    "715-724.",
    "Las demás, en la ayuda de cada widget (**F1**).")
