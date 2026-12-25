# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Los widgets, control a control, y los 27 indicadores (capítulos 4 y 6 del manual)."""

WIDGETS = (
    ("earthquakecatalog", "Earthquake Catalog", "**Descarga** un catálogo de seis servicios sísmicos, o lo "
     "hace con tu propio fichero."),
    ("catalogexplorer", "Catalog Explorer", "Lo **enseña** en el mapa y en el tiempo, con animación, y deja "
     "elegir sismos."),
    ("catalogquality", "Catalog Quality", "Dice **desde qué magnitud es de fiar**, quita repetidos y estima "
     "el valor b."),
    ("declustering", "Declustering", "**Separa las réplicas** y comprueba si lo que queda ocurre al azar."),
    ("seismicfeatures", "Seismic Features", "Convierte el catálogo en una **tabla para aprender**: 27 "
     "indicadores y una pregunta."),
    ("seismicbaselines", "Seismic Baselines", "Las **referencias** como modelos de Orange: Poisson, "
     "actividad reciente y ETAS."),
    ("forecastevaluation", "Forecast Evaluation", "**Prueba tu modelo** con el futuro y dice si mejora a las "
     "referencias."),
    ("earthquakeforecast", "Earthquake Forecast", "La **probabilidad** del plazo que empieza ahora, junto a "
     "lo que hace falta para saber cuánto vale."))
CONEXIONES = ["Conexión", "Nombre", "Contenido"]
ANCHOS = [2.0, 4.4, 10.2]


def widgets(m):
    m.h1("4. Los ocho widgets, control a control")
    m.p("Cada apartado enseña el widget con sus controles numerados y dice para qué sirve cada uno. Si "
        "prefieres aprender haciendo, ve a los ejercicios del capítulo 5 y vuelve aquí cuando lo necesites.")
    catalogo(m)
    explorador(m)
    calidad(m)
    replicas(m)
    tabla(m)
    referencias(m)
    evaluacion(m)
    pronostico(m)


def catalogo(m):
    m.h2("4.1. Earthquake Catalog")
    m.p("**¿De dónde saco los terremotos?** De un servicio sísmico público, o de tu propia tabla.")
    m.tabla(CONEXIONES, [
        ["Entrada", "Data", "Opcional: una tabla con un sismo por fila."],
        ["Salida", "Catalog", "Un sismo por fila, por orden de fecha. Recuerda de dónde viene, la zona, el "
         "periodo observado y lo que se le haga después."]], ANCHOS, 9)
    m.figura("e10_catalogo", "Earthquake Catalog con los sismos del este de Japón, descargados del USGS.",
             marcas=("caja:Origen", "service_combo", "caja:Periodo y magnitud", "caja:Zona",
                     "download_button", "again_button", "map", "report_note", "_lang_combo"))
    m.leyenda(
        ("«Origen»", "«Servicio sísmico» para descargar; «Mis datos» para usar una tabla o un fichero."),
        ("«Servicio»", "Uno de los seis de la tabla siguiente. Debajo dice qué cubre."),
        ("«Periodo y magnitud»", "Con «Hasta ahora», el catálogo llega al momento de la descarga. «Magnitud "
         "desde» evita pedir millones de sismos pequeños."),
        ("«Zona»", "Todo el mundo, un rectángulo o un círculo. «Ir a…» trae regiones preparadas. Con «Dibujar "
         "en el mapa» se arrastra: de esquina a esquina, o desde el centro hacia fuera."),
        ("«Descargar»", "Pregunta cuántos sismos hay, parte la petición y espera entre una y otra. Mientras "
         "baja, el botón pasa a «Parar»: lo que ha llegado se conserva, y al volver a pulsar sigue desde ahí."),
        ("«Descargar otra vez» y «Borrar»", "Lo primero lo pide todo de nuevo, porque los servicios corrigen "
         "los sismos pasados. Lo segundo borra del disco lo descargado."),
        ("Mapa", "Funciona sin conexión. Arrastra para moverlo y usa la rueda para acercar."),
        ("Resumen", "Cuántos sismos, de cuándo a cuándo, hasta cuándo se observó y **cómo citar** la fuente."),
        ("Idioma", "Español o inglés, para los ocho widgets."))
    m.h3("Los seis servicios")
    m.tabla(["Servicio", "Qué cubre", "Cuándo elegirlo"], [
        ["**USGS**", "El mundo entero. Completo desde M 4,5 aproximadamente; en Estados Unidos, desde mucho "
         "menos.", "La mejor opción general."],
        ["**EMSC**", "El mundo, con muchos sismos pequeños de Europa y el Mediterráneo desde 1998. Mezcla "
         "magnitudes de muchas redes.", "España, Italia, Grecia, Turquía, el norte de África."],
        ["**INGV**", "Italia, con mucho detalle, desde 1985.", "Italia."],
        ["**ISC**", "El mundo, revisado a mano, con unos dos años de retraso.", "Estudios del pasado."],
        ["**GEOFON**", "El mundo, automático y rápido; solo sismos moderados y grandes.",
         "Ver lo que acaba de pasar."],
        ["**SCEDC**", "El sur de California desde 1932, hasta magnitudes muy pequeñas.",
         "Practicar con un catálogo muy completo."]], [2.4, 8.8, 5.4], 9)
    m.recuadro("nota", "Los seis se han probado con el add-on el 25 de diciembre de 2026, con peticiones "
               "pequeñas. Son servicios públicos y gratuitos: pide solo lo que necesites. Hay un tope de "
               "500.000 sismos por descarga.")
    m.h3("Tus propios datos")
    m.p("Marca «Mis datos» y pulsa «Abrir un fichero…» (CSV, Excel u Orange), o conecta una tabla.",
        junto=True)
    m.figura("e4_importar", "Un fichero escrito por una hoja de cálculo en español: puntos y coma, coma "
             "decimal y fechas día/mes/año.", marcas=(
                 "browse_button", "caja:Columnas", "swap_check", "caja:Fechas", "report_note"))
    m.leyenda(
        ("«Abrir un fichero…»", "El fichero se vuelve a leer al abrir el workflow."),
        ("«Columnas»", "Se reconocen por su nombre, en inglés o en español. **Revísalas**: es donde más se "
         "falla. Si hay hora UTC y hora local, elige la UTC. La hora puede ir con la fecha o aparte."),
        ("«Intercambiar latitud y longitud»", "Para ficheros que las traen al revés. El widget lo sospecha y "
         "avisa."),
        ("«Fechas»", "El orden (día-mes o mes-día) y la diferencia con UTC, si los datos están en hora local."),
        ("Resumen", "Cuántos sismos ha entendido, y cuántas filas han quedado fuera y por qué."))
    m.p("Un sismo sin magnitud se queda, con la magnitud en blanco. Una fila sin fecha o sin posición queda "
        "fuera, y el widget dice cuántas.")
    m.h3("Importar el catálogo español (IGN)")
    m.p("El Instituto Geográfico Nacional no tiene un servicio del tipo que leen los demás, pero deja "
        "descargar su catálogo:", junto=True)
    m.pasos("Abre https://www.ign.es/web/ign/portal/sis-catalogo-terremotos en tu navegador.",
            "Rellena la latitud y la longitud mínimas y máximas, y las fechas de inicio y final. Pon una "
            "magnitud mínima: sin ella salen decenas de miles de sismos muy pequeños.",
            "Pulsa **Enviar**. En la página de resultados, elige **csv** en «Formato de descarga» y pulsa "
            "**Descargar**.",
            "En Earthquake Catalog, marca «Mis datos», pulsa «Abrir un fichero…» y elígelo.",
            "Revisa las columnas: «Fecha», «Hora» (la **UTC**, no la local), «Latitud», «Longitud», "
            "«Profundidad (km)», «Magnitud» y «Tipo de magnitud».")
    m.recuadro("nota", "El widget reconoce los nombres de columna que enseña la página del IGN, y el fichero "
               "del ejercicio 4 imita ese formato. No hemos comprobado el CSV que baja la web: si alguna "
               "columna no se reconoce sola, elígela a mano. Los datos del IGN tienen una licencia compatible "
               "con CC BY 4.0: cita “Instituto Geográfico Nacional (IGN), Catálogo de terremotos”, "
               "https://doi.org/10.7419/162.03.2022.")
    m.h3("Importar el catálogo chileno (CSN)")
    m.p("El Centro Sismológico Nacional de la Universidad de Chile publica sus condiciones de uso en "
        "https://www.sismologia.cl/accesos/uso-de-datos.html. Permiten el uso académico y divulgativo citando "
        "“Centro Sismológico Nacional de la Universidad de Chile”; cualquier otro uso exige su permiso "
        "escrito. El add-on no lee sus páginas web:", junto=True)
    m.pasos("Pide al CSN el catálogo del periodo y la zona que te interesen.",
            "Guárdalo como CSV o Excel, con los nombres de las columnas en la primera fila.",
            "Ábrelo con «Mis datos». Si las horas son locales, indica la diferencia con UTC. Ten en cuenta que "
            "en Chile cambia con el horario de verano: mejor, pide las horas en UTC.")
    m.p("Si te basta con los sismos medianos y grandes, el **USGS** cubre Chile desde M 4,5 aproximadamente, "
        "sin pedir nada a nadie.")


def explorador(m):
    m.h2("4.2. Catalog Explorer", salto=True)
    m.p("**¿Qué hay en este catálogo?** Para mirarlo antes de calcular nada.")
    m.tabla(CONEXIONES, [
        ["Entrada", "Catalog", "Un catálogo."],
        ["Salida", "Selected Events", "Los sismos elegidos, también como catálogo."],
        ["Salida", "Catalog", "Todos, con una columna que dice si estaban elegidos."]], ANCHOS, 9)
    m.figura("e2_abril", "Catalog Explorer con los sismos de abril de 2024 elegidos.", ancho=12.5, marcas=(
        "caja:Vista", "caja:Selección", "caja:Animación", "map", "magnitudes", "totals", "depths",
        "boton:Enviar"))
    m.leyenda(
        ("«Vista»", "El color puede ser la profundidad, la fecha o la magnitud. «Magnitud desde» esconde los "
         "menores; lo escondido no se elige."),
        ("«Selección»", "Cuántos hay elegidos y el mayor. «Quitar selección» y «Ver todo»."),
        ("«Animación»", "«Reproducir» recorre el periodo. Con la barra te paras en una fecha. «Dejar apagado "
         "lo pasado» conserva la huella de lo anterior."),
        ("Mapa", "Arrastra para elegir una zona. Señala un sismo para leer sus datos."),
        ("«Magnitud»", "Cada sismo en su fecha. Arrastra para elegir fechas y magnitudes."),
        ("«Número acumulado»", "Recto: ritmo constante. Un escalón: réplicas. Un cambio de pendiente que dura: "
         "casi siempre, un cambio de la red."),
        ("«Profundidad (km)»", "Para separar los sismos superficiales de los profundos."),
        ("«Enviar»", "Con la casilla marcada, lo elegido sale solo. Si no, al pulsar."))
    m.recuadro("consejo", "Mayúsculas añade a la selección y Ctrl (Comando en el Mac) quita. La rueda acerca y "
               "un doble clic lo enseña todo.")
    m.recuadro("nota", "**Elegir fechas elige también el periodo.** Lo de fuera no se toma por una calma sin "
               "sismos: los widgets siguientes saben que no se miró. Elegir en el mapa conserva el periodo.")


def calidad(m):
    m.h2("4.3. Catalog Quality", salto=True)
    m.p("**¿Desde qué magnitud es de fiar?** Es el paso que nunca hay que saltarse.")
    m.tabla(CONEXIONES, [
        ["Entrada", "Catalog", "Un catálogo."],
        ["Salida", "Complete Catalog", "Lo que queda: desde la magnitud de completitud y sin repetidos."],
        ["Salida", "Removed Events", "Lo demás, con el motivo de cada uno."]], ANCHOS, 9)
    m.figura("e3_ley", "Catalog Quality con los sismos de Hualien, pestaña «Gutenberg-Richter».",
             marcas=("caja:Quitar", "caja:Tipos de magnitud", "caja:Magnitud de completitud", "law",
                     "stability", "verdict"))
    m.leyenda(
        ("«Quitar»", "«Sismos repetidos»: dos registros a pocos segundos y kilómetros, que es como se ve un "
         "sismo cuando lo dan dos redes. «Sucesos que no son terremotos»: voladuras, explosiones…"),
        ("«Tipos de magnitud»", "Las escalas del catálogo y cuántos sismos tiene cada una. Desmarca las que no "
         "quieras mezclar."),
        ("«Magnitud de completitud»", "Cómo se calcula Mc (tabla siguiente) o, a mano, cuál es. «Quitar los "
         "años en que no era completo» elimina el tiempo en que la red aún no llegaba a esa magnitud."),
        ("Ley de Gutenberg-Richter", "Puntos, los sismos de cada magnitud o mayores; barras, los de cada "
         "magnitud; recta, el ajuste desde Mc."),
        ("Valor b según el corte", "Si b sigue cambiando a la derecha de Mc, la completitud está mal puesta."),
        ("Resultado", "Cuántos quedan, Mc, b con su error, a, y si algo no cuadra."))
    m.tabla(["Método", "Cómo lo hace", "Cuándo"], [
        ["Curvatura máxima + 0,2", "La magnitud más frecuente, más una corrección.", "Rápido y estable. Es "
         "el de partida."],
        ["Bondad del ajuste", "La menor magnitud desde la que la recta explica el 95 % de los recuentos (o el "
         "90 %).", "Para contrastar el anterior."],
        ["Estabilidad de b", "La menor desde la que b deja de cambiar.", "Con muchos sismos."],
        ["Elegida a mano", "La que pongas.", "Si la conoces por otra fuente, o para ser estricto."]],
        [4.4, 7.6, 4.6], 9)
    m.figura("e3_tiempo", "Pestaña «En el tiempo». Cada escalón es la completitud de una ventana de sismos. La "
             "parte sombreada es cuando el catálogo aún no era completo desde Mc.", recorte=("tabs", "verdict"),
             margen=4, ancho=13)
    m.recuadro("consejo", "Prueba los tres métodos. Si coinciden, bien; si no, quédate con el mayor: perder "
               "algunos sismos sale más barato que trabajar con un catálogo incompleto.")


def replicas(m):
    m.h2("4.4. Declustering", salto=True)
    m.p("**¿Qué sismos son independientes y cuáles son réplicas o precursores de otros?**")
    m.tabla(CONEXIONES, [
        ["Entrada", "Catalog", "Mejor el completo de Catalog Quality."],
        ["Salida", "Mainshocks", "Solo los independientes."],
        ["Salida", "Catalog with Clusters", "Todos, con su grupo, el tamaño del grupo y su papel."]],
        ANCHOS, 9)
    m.figura("e5_nn", "Declustering con el método del vecino más próximo, en el sur de España.", marcas=(
        "caja:Método", "caja:Si vas a pronosticar", "caja:Resultado", "totals", "timeline", "map",
        "histogram", "plane", "verdict"))
    m.leyenda(
        ("«Método»", "«Ventanas de Gardner-Knopoff» o «Vecino más próximo», con sus ajustes. «Umbral "
         "automático» pone el límite entre los dos grupos del gráfico 7."),
        ("«Decidir cada uno solo con el pasado»", "Quita solo las réplicas de sismos anteriores. Es lo único "
         "que puedes usar si después vas a pronosticar."),
        ("«Resultado»", "Cuántos son independientes, réplicas y precursores, y en cuántos grupos."),
        ("«Número acumulado»", "En naranja, todos; en azul, los independientes. Si el azul es casi recto, la "
         "separación ha funcionado."),
        ("«Magnitud»", "Los mismos sismos en el tiempo."),
        ("Mapa", "Dónde están unos y otros."),
        ("«Distancia al vecino más próximo (log η)»", "A la izquierda, sismos demasiado próximos a otro para "
         "ser casualidad. Puedes arrastrar la línea roja."),
        ("«Sus dos partes: tiempo y espacio»", "La misma distancia, separada en tiempo y en kilómetros."),
        ("Prueba de azar", "Si lo que queda se comporta como un proceso de Poisson, o no."))
    m.tabla(["Método", "Qué hace", "Ajustes"], [
        ["Ventanas de Gardner-Knopoff", "Cada sismo, del mayor al menor, se lleva a los que caen a menos de "
         "tantos kilómetros y días. Sencillo, conocido y expeditivo.", "Tres juegos de ventanas y cuánto se "
         "mira hacia atrás."],
        ["Vecino más próximo", "Busca de qué sismo anterior es más probable que venga cada uno, contando "
         "tiempo, distancia y magnitud. Se adapta a los datos.", "Valor b, dimensión fractal y umbral."]],
        [4.4, 7.8, 4.4], 9)
    m.recuadro("atencion", "**Separar las réplicas usa el futuro**: un sismo es “precursor” porque *después* "
               "vino otro mayor. Con esta salida puedes describir una zona o calcular su ritmo de fondo, pero no "
               "aprender un modelo para pronosticar. El catálogo lo recuerda, y Seismic Features te avisa.")


def tabla(m):
    m.h2("4.5. Seismic Features", salto=True)
    m.p("**De un catálogo a una tabla para aprender**: lo que se sabía en cada momento, y si después vino un "
        "sismo grande.")
    m.tabla(CONEXIONES, [
        ["Entrada", "Catalog", "Mejor el completo de Catalog Quality."],
        ["Salida", "Features", "Las filas cuya respuesta ya se sabe. Para entrenar y probar."],
        ["Salida", "Current Situation", "Las filas cuyo plazo no ha terminado: nadie sabe la respuesta. Para "
         "pronosticar."]], ANCHOS, 9)
    m.figura("e6_x6", "Seismic Features con los sismos de Hualien. Se ve el indicador x6.", marcas=(
        "caja:Qué se pronostica", "caja:Filas", "caja:Sismos que cuentan", "caja:Indicadores", "shown_combo",
        "curve", "split", "map_box", "verdict"))
    m.leyenda(
        ("«Qué se pronostica»", "La pregunta: ¿habrá un sismo de «Magnitud desde» o mayor, «En los próximos» "
         "tantos días, en la «Zona»? La zona puede ser un círculo que dibujes en el mapa."),
        ("«Filas»", "«Cada sismo» o «Un intervalo fijo». **Para pronosticar, un intervalo fijo**: ahora es un "
         "momento cualquiera, no justo después de un sismo."),
        ("«Sismos que cuentan»", "La magnitud de referencia (con «Según la completitud», la de Catalog "
         "Quality) y la ventana: cuántos sismos mira cada indicador. Con menos de 50, b es casi todo ruido."),
        ("«Indicadores»", "Los cinco grupos, explicados en el capítulo 6; cómo se calcula b y desde cuánto un "
         "sismo es “característico”."),
        ("«Ver»", "Qué indicador se enseña."),
        ("En el tiempo", "En naranja, los momentos en que la respuesta fue Sí."),
        ("Antes de un Sí y antes de un No", "Si las dos formas se parecen, ese indicador solo dice poco."),
        ("Mapa", "La zona de la pregunta."),
        ("Resultado", "Filas, indicadores, qué parte tiene Sí y cuántas filas son de la situación actual."))
    m.recuadro("consejo", "Mira siempre la parte de Sí. Con menos del 5 % o más del 95 % casi no hay de qué "
               "aprender: cambia la magnitud o los días hasta que las dos respuestas aparezcan bastantes veces.")
    m.recuadro("nota", "Lo que no se puede calcular **falta**, y nunca es un cero: por ejemplo, los días desde "
               "el último M ≥ 6 cuando aún no ha habido ninguno.")


def referencias(m):
    m.h2("4.6. Seismic Baselines", salto=True)
    m.p("**Lo que la sismología ya sabe, como modelos de Orange.** Se conectan donde cualquier otro "
        "*Learner* o *Model*.")
    m.tabla(CONEXIONES, [
        ["Entrada", "Data", "La salida Features de Seismic Features."],
        ["Entrada", "Catalog", "El mismo catálogo del que salieron las filas. ETAS lo necesita."],
        ["Salida", "Learner", "Para Forecast Evaluation o Test and Score."],
        ["Salida", "Model", "Para Earthquake Forecast."]], ANCHOS, 9)
    m.figura("e8_etas", "Seismic Baselines con ETAS, en Hualien.", marcas=(
        "caja:Referencia", "caja:Nombre en otros widgets", "caja:Lo que ha aprendido", "curve", "verdict"))
    m.leyenda(
        ("«Referencia»", "Poisson, actividad reciente o ETAS. Debajo, qué supone."),
        ("«Nombre en otros widgets»", "Cómo aparece en las tablas. En blanco, el suyo."),
        ("«Lo que ha aprendido»", "Sus parámetros, con su error cuando lo tienen."),
        ("Gráfico", "La probabilidad que da a cada fila. En gris, cuando la respuesta fue Sí."),
        ("Resumen", "De cuántas filas ha aprendido. No dice lo bueno que es: para eso está Forecast "
         "Evaluation."))
    m.tabla(["Referencia", "Fórmula"], [
        ["Poisson", "P = 1 − exp(−λ · 10^(−b·(M − Mref)) · días), donde λ son los sismos al día desde la "
         "magnitud de referencia, Mref, y M es la magnitud de la pregunta."],
        ["Actividad reciente", "Regresión logística con un solo número: la mayor magnitud de los últimos 7 "
         "días, o de los que elijas."],
        ["ETAS", "λ(t) = μ + Σ k · 10^(α·(mᵢ − Mref)) / (t − tᵢ + c)^p, sumando todos los sismos anteriores. "
         "La probabilidad cuenta también las réplicas de las réplicas."]], [3.8, 12.8], 9)
    m.tabla(["Parámetro de ETAS", "Qué significa"], [
        ["μ", "Sismos de fondo al día: los que no desencadena ninguno anterior."],
        ["Réplicas directas de un sismo medio", "Cuántas tiene, tarden lo que tarden. Es una cifra muy "
         "incierta cuando p está cerca de 1."],
        ["α", "Cuántas más réplicas tienen los grandes."],
        ["c y p", "Cómo se apagan. Con p mayor, más deprisa."]], [5.6, 11.0], 9)
    m.recuadro("nota", "Si ETAS no converge, el widget **lo dice y no da ningún modelo**. Suele pasar con pocos "
               "sismos (necesita al menos 50) o con enjambres, que no son secuencias de réplicas. Este ETAS "
               "solo mira el tiempo: no sabe dónde están los sismos.")


def evaluacion(m):
    m.h2("4.7. Forecast Evaluation", salto=True)
    m.p("**¿Tu modelo mejora lo que ya se sabe?** Aprende del pasado, prueba con lo que vino después y compara "
        "siempre con las referencias.")
    m.tabla(CONEXIONES, [
        ["Entrada", "Data", "La salida Features de Seismic Features."],
        ["Entrada", "Learner", "Uno o más modelos sin entrenar, o una referencia."],
        ["Entrada", "Catalog", "Opcional, pero conéctalo: sin él no compara con ETAS."],
        ["Salida", "Evaluation Results", "Para Earthquake Forecast y los widgets de evaluación de Orange (ROC "
         "Analysis, Calibration Plot…)."]], ANCHOS, 9)
    m.figura("e9_evaluacion", "Forecast Evaluation con dos modelos, en el sur de España.", ancho=14, marcas=(
        "caja:Prueba", "caja:Lo que se ha probado", "verdict", "scores", "molchan", "saved", "legend"))
    m.leyenda(
        ("«Prueba»", "Qué parte del principio es solo para aprender y en cuántos cortes se divide el resto. Con "
         "más cortes aprende de un pasado más reciente, y tarda más."),
        ("«Lo que se ha probado»", "La pregunta, las filas, la parte de Sí y los bloques de tiempo de los que "
         "sale la incertidumbre."),
        ("Veredicto", "En una frase, para el método elegido en la tabla."),
        ("Tabla", "Las medidas de cada método, con su intervalo del 95 % debajo. Pulsa una fila para verla en "
         "los gráficos. Las referencias salen siempre."),
        ("«Diagrama de Molchan»", "Qué parte de los sismos se le escapa según el tiempo que pase avisando."),
        ("«Error ahorrado»", "Cuándo se ha ganado o perdido frente a cada referencia."),
        ("Leyenda", "El color de cada método, el mismo en los dos gráficos."))
    m.p("El capítulo 7 explica cómo se lee cada cosa.")


def pronostico(m):
    m.h2("4.8. Earthquake Forecast", salto=True)
    m.p("**La probabilidad del plazo que empieza donde acaban los datos**, y cuánto vale.")
    m.tabla(CONEXIONES, [
        ["Entrada", "Model", "Un modelo entrenado con Features. Puede ser una referencia."],
        ["Entrada", "Current Situation", "La otra salida de Seismic Features. Se usa la fila más reciente."],
        ["Entrada", "Evaluation Results", "Opcional, de Forecast Evaluation. Sin ella no se sabe si fiarse."],
        ["Salida", "Forecast", "Una tabla con la probabilidad de cada método, las fechas y la magnitud."]],
        ANCHOS, 9)
    m.figura("e10_pronostico", "Earthquake Forecast con una regresión logística que, según la evaluación, es "
             "peor que varias referencias. El widget lo dice tres veces.", 13, marcas=(
                 "caja:Qué se pronostica", "caja:Hasta cuándo llegan los datos", "caja:Lo bueno que ha sido",
                 "verdict", "bars", "curve", "message_bar"))
    m.leyenda(
        ("«Qué se pronostica»", "La pregunta que se hizo en Seismic Features."),
        ("«Hasta cuándo llegan los datos»", "**El plazo empieza ahí, no hoy.** Si los datos son viejos, avisa."),
        ("«Lo bueno que ha sido»", "El veredicto de la evaluación y qué pasó las veces que dio un valor "
         "parecido."),
        ("Resultado", "La probabilidad del modelo, y la de las referencias al lado."),
        ("«Probabilidad en el plazo, según cada método»", "Las mismas cifras, en barras."),
        ("En la evaluación", "La probabilidad que fue dando. En gris, cuando vino un sismo. El punto es ahora."),
        ("Avisos", "Lo que hay que saber antes de usar la cifra."))
    m.recuadro("consejo", "La evaluación se empareja **por el nombre**: el *Learner* que va a Forecast "
               "Evaluation y el *Model* que llega aquí tienen que salir del mismo widget.")


GRUPOS = (
    ("Gutenberg-Richter: b, a, η, ΔM", "¿Cómo se reparten los sismos entre pequeños y grandes?", (
        ("b", "Pocos o muchos sismos pequeños por cada grande.",
         "ln(1 + Δ / (Mmed − Mref)) / (Δ · ln 10); o, si lo eliges, por mínimos cuadrados", "Aki; Tinti"),
        ("a", "Logaritmo de los sismos de M ≥ 0 que corresponden a la ventana.", "log₁₀ n + b · Mref",
         "Panakkat"),
        ("eta (η)", "Cuánto se aparta la ventana de la recta.",
         "Σ (log₁₀ Nᵢ − (a − b·Mᵢ))² / (n − 1)", "Panakkat"),
        ("dM (ΔM)", "Si la mayor magnitud ha sido mayor o menor de lo esperado.", "M máxima − a / b",
         "Panakkat"),
        ("sigma b", "Lo incierto que es b.", "ln 10 · b² · √(Σ (Mᵢ − Mmed)² / (n·(n − 1)))", "Shi"))),
    ("Energía y ciclos: T, M media, dE½, μ, c", "¿Cuánta energía sale, y a qué ritmo?", (
        ("T", "Días que abarca la ventana. Pocos quieren decir mucha actividad.", "fecha − t₁", "Panakkat"),
        ("Mean magnitude", "Magnitud media.", "Σ Mᵢ / n", "Panakkat"),
        ("log dE1/2", "Raíz de la energía liberada por día, en logaritmo.",
         "log₁₀(Σ √Eᵢ / T), con Eᵢ = 10^(11,8 + 1,5·Mᵢ) ergios", "Panakkat"),
        ("mu (μ)", "Días entre sismos característicos: los que superan en 1 (o lo que pongas) la magnitud de "
         "referencia. Hacen falta dos.", "media de los intervalos", "Panakkat"),
        ("c", "Si son regulares (cerca de 0) o van al azar (cerca de 1). Hacen falta tres.",
         "desviación típica de los intervalos / μ", "Panakkat"))),
    ("Cambios de b y P(M): x1 a x7", "¿Está cambiando algo?", (
        ("x1", "Cambio de b en los 4 últimos sismos.", "b(i) − b(i−4)", "Reyes"),
        ("x2", "Cambio de b, de hace 8 a hace 4 sismos.", "b(i−4) − b(i−8)", "Reyes"),
        ("x3", "De hace 12 a hace 8.", "b(i−8) − b(i−12)", "Reyes"),
        ("x4", "De hace 16 a hace 12.", "b(i−12) − b(i−16)", "Reyes"),
        ("x5", "De hace 20 a hace 16.", "b(i−16) − b(i−20)", "Reyes"),
        ("x6", "Mayor magnitud en los últimos 7 días.", "máx Mᵢ, con t − tᵢ < 7 días", "Reyes"),
        ("x7", "Probabilidad de que un sismo cualquiera llegue a la magnitud de la pregunta.",
         "10^(−b · (M − Mref))", "Reyes"))),
    ("Actividad reciente", "¿Qué ha pasado hace poco?", (
        ("Events 7 d", "Sismos en los últimos 7 días.", "recuento", "–"),
        ("Events 30 d", "En los últimos 30 días.", "recuento", "–"),
        ("Events 90 d", "En los últimos 90 días.", "recuento", "–"),
        ("Events 365 d", "En el último año.", "recuento", "–"),
        ("Max magnitude 30 d", "Mayor magnitud en los últimos 30 días.", "máx Mᵢ, con t − tᵢ < 30 días", "–"),
        ("beta (β)", "Si el último mes ha sido más activo de lo normal en ese año. Por encima de 2, mucho "
         "más.", "(n₃₀ − N·f) / √(N·f·(1 − f)), con N los sismos del año y f = 30/365", "Matthews"),
        ("Days since target", "Días desde el último sismo como el de la pregunta, en su zona.", "t − t último",
         "–"),
        ("Last magnitude", "La del último sismo.", "Mₙ", "–"))),
    ("Posición: extensión y profundidad", "¿Dónde ocurren?", (
        ("Spread", "Distancia típica de los sismos de la ventana a su centro, en km. Baja mucho durante una "
         "secuencia de réplicas.", "R · √(1 − |ū|²), con ū la media de los vectores de posición y R el radio "
         "de la Tierra", "–"),
        ("Mean depth", "Profundidad media, en km.", "Σ hᵢ / n, con los que la tienen", "–"))))


def indicadores(m):
    m.h1("6. Los 27 indicadores")
    m.p("Son las columnas de Seismic Features, en sus cinco grupos. Todos miran la misma **ventana**: los *n* "
        "últimos sismos de la magnitud de referencia (Mref) o mayores, con el de la fila incluido. **Ninguno "
        "mira más allá de la fecha de la fila.**")
    m.p("En las fórmulas, Mᵢ y tᵢ son la magnitud y la fecha de cada sismo de la ventana; Mmed, la media de "
        "las magnitudes; Nᵢ, cuántos sismos de la ventana son como el i-ésimo o mayores; y Δ, el redondeo de "
        "las magnitudes, casi siempre 0,1.")
    total = 0
    for i, (grupo, pregunta, filas) in enumerate(GRUPOS, 1):
        m.h2("6.%d. %s" % (i, grupo))
        m.p("**%s**" % pregunta, junto=True)
        m.tabla(["Columna", "Qué mide", "Fórmula", "Fuente"], [["**%s**" % a, *b] for a, *b in filas],
                [2.9, 5.7, 6.0, 2.0], 8.5)
        total += len(filas)
    assert total == 27, total
    m.p("Las fuentes son: **Aki** (1965) y **Tinti** y Mulargia (1987), para b; **Shi** y Bolt (1982), para su "
        "error; **Panakkat** y Adeli (2007); **Reyes**, Morales-Esteban y Martínez-Álvarez (2013); y "
        "**Matthews** y Reasenberg (1988). Las referencias completas están en el apéndice C. Los indicadores "
        "con “–” son recuentos y medidas directas, sin una fórmula publicada detrás.")
    m.h2("6.6. Cómo usarlos sin engañarse")
    m.lista("**Que un indicador esté publicado no quiere decir que sirva para pronosticar** en tu zona. Mira "
            "sus valores antes de un Sí y antes de un No, y evalúa.",
            "**Muchos dicen lo mismo.** T, Events 365 d y log dE½ suben y bajan juntos con las réplicas.",
            "**b es incierto.** Con 50 sismos, su error es de alrededor de 0,14 cuando b vale 1: los cambios x1 "
            "a x5 son, sobre todo, ruido.",
            "**Los de actividad reciente** recogen casi todo lo que hay que aprender de las réplicas. Es "
            "justo lo que ya hace ETAS.")
