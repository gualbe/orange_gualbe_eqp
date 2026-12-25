# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Capítulo 5: los ejercicios. Las cifras, entre dobles corchetes, son las que calcula ejercicios.py."""

from cifras import CIFRAS

DATOS = (("hualien.csv", "Hualien (Taiwán), M ≥ 4,5, de 1973 a 2024. Es el de los workflows de ejemplo",
          "USGS", "2, 3, 6, 7 y 8"),
         ("sur_espana_usgs.csv", "Sur de España y norte de África, M ≥ 3, desde 1986, con formato español",
          "USGS", "4"),
         ("sur_espana_emsc.csv", "La misma zona, M ≥ 3, desde 1998", "EMSC", "4, 5 y 9"),
         ("mundo_usgs.csv", "El mundo, M ≥ 4,5, del 25 de noviembre al 25 de diciembre de 2026", "USGS", "1"),
         ("japon_usgs.csv", "Este de Japón, a menos de 400 km de 38,3° N 142,4° E, M ≥ 4,5, desde 1973",
          "USGS", "10"))


def escribe(m):
    assert CIFRAS["e9_mejoran"] == "0", "el ejercicio 9 y el apartado 1.3 dicen que ninguno mejora"
    m.h1("5. Ejercicios paso a paso")
    m.p("Diez ejercicios, del catálogo al pronóstico. Los cinco primeros enseñan a conocer un catálogo; del "
        "sexto al octavo, a preparar los datos y a no engañarse; los dos últimos, a evaluar un modelo y a "
        "leer un pronóstico.")
    m.tabla(["N.º", "Ejercicio", "Aprenderás a…"], [
        ["1", "Los terremotos del último mes", "Descargar y explorar"],
        ["2", "Una secuencia de réplicas", "Elegir en el tiempo y animar"],
        ["3", "¿Desde qué magnitud es de fiar?", "Medir la completitud y b"],
        ["4", "El sur de España, según quién lo cuente", "Importar un fichero y descubrir un cambio de red"],
        ["5", "Separar las réplicas", "Comparar dos métodos y no fiarse de ninguno"],
        ["6", "Del catálogo a la tabla", "Hacer una pregunta que se pueda aprender"],
        ["7", "La trampa del azar", "Probar un modelo como se va a usar"],
        ["8", "Lo que ya se sabe", "Entender Poisson, actividad reciente y ETAS"],
        ["9", "¿Mejora mi modelo?", "Leer el veredicto y resistir la tentación"],
        ["10", "Un pronóstico al día", "Llegar a una probabilidad, con lo que vale"]], [1.1, 7.0, 8.5])
    m.h2("5.1. Los datos")
    m.p("Los servicios sísmicos corrigen sus catálogos y añaden sismos cada día: si descargas hoy, tus "
        "cifras serán algo distintas. Para que las de este manual se puedan repetir, los datos están "
        "guardados tal como estaban el **25 de diciembre de 2026**:", junto=True)
    m.tabla(["Fichero", "Qué contiene", "Fuente", "Ejercicios"], [["`%s`" % a, *b] for a, *b in DATOS],
            [4.2, 7.9, 1.9, 2.6], 9)
    m.p("Están en la versión web del manual, para descargar, y en la carpeta `manual/datos` de "
        "https://github.com/gualbe/orange_gualbe_eqp. `hualien.csv` viene, además, dentro del add-on: es el que "
        "abren los workflows de ejemplo. Para usar cualquiera, marca «Mis datos» en Earthquake Catalog y "
        "pulsa «Abrir un fichero…».")
    m.recuadro("nota", "Los ejercicios 1 y 10 se hacen con datos al día, y ahí tus cifras **tienen que** ser "
               "otras. Las demás deberían salirte iguales, o casi: otra versión de Orange puede cambiar un "
               "poco los modelos. Los datos del USGS son de dominio público, y los del EMSC, CC BY 4.0.")
    for f in (uno, dos, tres, cuatro, cinco, seis, siete, ocho, nueve, diez):
        f(m)


def uno(m):
    m.ficha(1, "Los terremotos del último mes", "Inicial", "10 min", "Los de hoy, del USGS (hace falta conexión)")
    m.recuadro("objetivo", "Descargar un catálogo de verdad y ver con tus ojos dónde tiembla la Tierra, y "
               "cuántos sismos pequeños hay por cada grande.")
    m.figura("wf1", "Workflow del ejercicio 1.", 8, borde=False)
    m.pasos("Añade **Earthquake Catalog** y ábrelo. Deja «Servicio sísmico» y «USGS».",
            "En «Desde» pon la fecha de hace un mes. Deja marcados «Hasta ahora» y «Magnitud desde» 4,5.",
            "En «Zona» elige «Todo el mundo» y pulsa «Descargar».",
            "Añade **Catalog Explorer** y conéctalo. Pulsa «Reproducir».",
            "Pon «Magnitud desde» en 5 y arrastra sobre todo el gráfico «Magnitud»: el recuadro «Selección» dice "
            "cuántos hay. Repite con 6 y con 7.")
    m.figura("e1_explorador", "Un mes de terremotos en el mundo, hasta el 25 de diciembre de 2026.", 13.5)
    m.tabla(["Magnitud", "Sismos en un mes", "Lo que diría “diez veces menos por unidad”"], [
        ["4,5 o más", "[[e1_n]]", "–"], ["5 o más", "[[e1_n5]]", "unos 155"],
        ["6 o más", "[[e1_n6]]", "unos 15"], ["7 o más", "[[e1_n7]]", "1 o 2"]], [4.2, 4.8, 7.6])
    m.recuadro("observa", [
        "**No están repartidos**: dibujan los bordes de las placas, sobre todo alrededor del Pacífico.",
        "**Cada mes hay cientos** de M 4,5 o más. Que haya terremotos no es noticia; lo raro sería que no los "
        "hubiera.",
        "Los M 5 cumplen la regla. Los M 6 son menos de la mitad de los esperados: con números tan pequeños, un mes "
        "suelto no dice nada.",
        "El mayor fue un M [[e1_max]] el [[e1_max_dia]], en las Aleutianas (Alaska)."])
    m.recuadro("reto", "¿Cuántos ocurrieron a más de 300 km de profundidad? ¿Dónde?")
    m.recuadro("solucion", "Arrastra en el gráfico «Profundidad (km)» de 300 hacia abajo. Aquel mes fueron "
               "[[e1_hondos]], el más hondo a [[e1_hondo]] km. Están donde una placa se hunde bajo otra: a esas "
               "profundidades solo hay terremotos dentro de la placa que baja.")


def dos(m):
    m.ficha(2, "Una secuencia de réplicas", "Inicial", "10 min", "hualien.csv ([[e2_n]] sismos)")
    m.recuadro("objetivo", "Ver cómo un terremoto grande lo cambia todo durante unos días, y cómo se apaga.")
    m.figura("wf2", "Workflow del ejercicio 2.", 11, borde=False)
    m.pasos("En **Earthquake Catalog**, marca «Mis datos» y abre `hualien.csv`.",
            "Conecta **Catalog Explorer** y mira el gráfico «Número acumulado»: busca los escalones.",
            "Acerca con la rueda el gráfico «Magnitud» hasta ver 2024. Arrastra sobre abril.",
            "Conecta la salida *Selected Events* a un **Data Table** y ordena por «Time».",
            "Quita la selección, lleva la barra de «Animación» hasta abril de 2024 y pulsa «Reproducir».")
    m.figura("e2_abril", "Abril de 2024, elegido en «Magnitud». Se ilumina en todos los gráficos y en el mapa.")
    m.recuadro("observa", [
        "El terremoto de magnitud [[e2_m]] del 2 de abril (3 de abril en Taiwán) tuvo **[[e2_primer_dia]] "
        "réplicas de M 4,5 o más en el primer día**. En el séptimo día, [[e2_septimo]].",
        "En abril hubo [[e2_elegidos]] sismos. En **todo 2023**, [[e2_en2023]].",
        "El 22 de abril la secuencia se reanimó, con otro medio centenar en un día: las réplicas también tienen "
        "réplicas.",
        "Cada escalón del acumulado es una secuencia así. Entre escalones, la pendiente es casi la misma: el "
        "fondo."])
    m.figura("e2_tabla", "Los sismos elegidos, en Data Table.", ancho=14)
    m.recuadro("reto", "Comprueba cuántos sismos hubo en 2023 y calcula cuántas veces más activo fue abril de "
               "2024 que un mes normal de ese año.")
    m.recuadro("solucion", "Fueron [[e2_en2023]] en doce meses: dos y medio al mes. Abril de 2024 tuvo "
               "[[e2_elegidos]], casi setenta veces más. Un modelo que solo mire “lo que ha pasado este mes” "
               "ya sabe mucho.")


def tres(m):
    m.ficha(3, "¿Desde qué magnitud es de fiar?", "Inicial", "15 min", "hualien.csv")
    m.recuadro("objetivo", "Encontrar la magnitud de completitud, estimar b y saber desde qué año se puede "
               "usar el catálogo.")
    m.figura("wf3", "Workflow del ejercicio 3.", 8, borde=False)
    m.pasos("Conecta **Catalog Quality** al catálogo del ejercicio 2.",
            "Lee el resultado, abajo, con «Curvatura máxima + 0,2».",
            "Cambia de método: «Bondad del ajuste» y «Estabilidad de b». Compara.",
            "Vuelve al primero y abre la pestaña «En el tiempo».")
    m.figura("e3_ley", "La ley de Gutenberg-Richter en Hualien y, debajo, cómo cambia b según el corte.",
             recorte=("law", "stability", "verdict"), margen=(16, 36), ancho=11.5)
    m.tabla(["Método", "Mc", "Sismos que quedan", "b"], [
        ["Curvatura máxima + 0,2", "[[e3_mc]]", "[[e3_quedan]] de [[e3_n]]", "[[e3_b]] ± [[e3_sb]]"],
        ["Bondad del ajuste", "[[e3_gft]]", "[[e3_gft_n]]", "[[e3_gft_b]]"],
        ["Estabilidad de b", "[[e3_mbs]]", "[[e3_mbs_n]]", "[[e3_mbs_b]]"]], [5.4, 2.4, 5.2, 3.6])
    m.recuadro("observa", [
        "**b sale prácticamente 1** con los tres métodos: es lo normal, y buena señal.",
        "Los otros dos métodos dan [[e3_gft]], que es la menor magnitud descargada: no pueden saber qué pasa por "
        "debajo. Y con 4,5 el widget avisa de que al final del periodo sigue sin ser completo. Nos quedamos con "
        "[[e3_mc]].",
        "En «En el tiempo» se ve que, hasta principios de los noventa, faltaban sismos incluso de esa magnitud."])
    m.figura("e3_tiempo", "La completitud en el tiempo. Sombreado, cuando faltaban sismos de M [[e3_mc]].",
             recorte=("tabs", "verdict"), margen=4, ancho=11.5)
    m.recuadro("reto", "Marca «Quitar los años en que no era completo». ¿Cuántos sismos quedan? ¿Cambia b?")
    m.recuadro("solucion", "Quedan [[e3_tarde]], y b pasa a [[e3_tarde_b]]: casi igual. Has cambiado cantidad "
               "por calidad. En los ejercicios siguientes no lo marcamos, para tener más terremotos grandes de "
               "los que aprender, y conviene recordarlo.")


def cuatro(m):
    m.ficha(4, "El sur de España, según quién lo cuente", "Inicial", "20 min",
            "sur_espana_usgs.csv y sur_espana_emsc.csv")
    m.recuadro("objetivo", "Importar un fichero con formato español y descubrir que un “cambio en la "
               "actividad sísmica” puede ser solo un cambio en el catálogo.")
    m.figura("wf4", "Workflow del ejercicio 4: lo mismo, con dos catálogos.", 14, borde=False)
    m.pasos("Abre `sur_espana_usgs.csv` con **Earthquake Catalog**. Tiene puntos y coma, coma decimal y la "
            "fecha y la hora en columnas separadas: comprueba que «Columnas» lo ha entendido.",
            "Conecta **Catalog Explorer** y mira el «Número acumulado».",
            "Conecta **Catalog Quality** y abre la pestaña «En el tiempo».",
            "Repite con `sur_espana_emsc.csv` en otro Earthquake Catalog.")
    m.figura("e4_usgs", "El sur de España y el norte de África según el USGS. El acumulado se dobla en 2009.",
             recorte=("splitter",), margen=4, ancho=12.5)
    m.figura("e4_emsc", "La misma zona según el EMSC. Sigue subiendo.", recorte=("splitter",), margen=4,
             ancho=12.5)
    m.tabla(["", "USGS", "EMSC"], [
        ["Sismos de M 3 o más", "[[e4_n]]", "[[e4_emsc_n]]"],
        ["Al año, de 1998 a 2008", "[[e4_antes]]", "[[e4_emsc_antes]]"],
        ["Al año, de 2009 a 2025", "**[[e4_despues]]**", "[[e4_emsc_despues]]"],
        ["Mc y b", "[[e4_mc]] y [[e4_b]]", "[[e4_emsc_mc]] y [[e4_emsc_b]]"]], [6.2, 5.2, 5.2])
    m.recuadro("observa", [
        "Según el USGS, la zona pasó de [[e4_en2008]] sismos en 2008 a **[[e4_en2009]] en 2009**. La Tierra no se "
        "calló: el EMSC siguió registrando unos [[e4_emsc_despues]] al año. Lo que cambió es que el USGS casi dejó de "
        "recoger los pequeños de esta región.",
        "Catalog Quality lo detecta: dice que al final del periodo el catálogo **sigue sin ser completo**, y que "
        "las dos maneras de estimar b no coinciden.",
        "Quien entrene un modelo con ese fichero aprenderá que “desde 2009 no hay terremotos”.",
        "El mismo terremoto de Alhucemas (24 de febrero de 2004) es un M [[e4_alhucemas]] en el USGS y un M "
        "[[e5_g1_m]] en el EMSC: cada uno usa su escala."])
    m.figura("e4_calidad", "Lo que dice Catalog Quality del catálogo del USGS, pestaña «En el tiempo».",
             recorte=("tabs", "verdict"), margen=4, ancho=13)
    m.recuadro("consejo", "El catálogo del USGS se puede usar aquí si te quedas solo con los sismos medianos. "
               "Elige «Elegida a mano» y pon 4,5: quedan [[e4_a45]], y el widget dice que es completo en todo "
               "el periodo.")
    m.recuadro("reto", "En los mapas hay unos pocos puntos de color azul oscuro cerca de Granada. ¿Qué tienen "
               "de raro?")
    m.recuadro("solucion", "Ocurren a más de 600 km de profundidad. En el fichero del USGS hay [[e4_hondos]]; el "
               "mayor, de M [[e4_hondo_m]], el [[e4_hondo_dia]], a [[e4_hondo]] km. Es uno de los pocos sitios "
               "de Europa donde pasa. Por la profundidad, apenas se notan en la superficie.")


def cinco(m):
    m.ficha(5, "Separar las réplicas", "Intermedio", "15 min", "sur_espana_emsc.csv")
    m.recuadro("objetivo", "Separar los sismos independientes de sus réplicas con dos métodos, y ver cuánto "
               "discrepan.")
    m.figura("wf5", "Workflow del ejercicio 5.", 14, borde=False)
    m.pasos("Lleva el catálogo del EMSC a **Catalog Quality**. Quedan [[e5_n]] sismos de M [[e4_emsc_mc]] o "
            "más.",
            "Conecta *Complete Catalog* a **Declustering**. Empieza por «Ventanas de Gardner-Knopoff».",
            "Cambia a «Vecino más próximo» y mira los dos gráficos nuevos.",
            "Conecta *Catalog with Clusters* a un **Data Table** y ordena por «Cluster Size».")
    m.figura("e5_nn", "El vecino más próximo. En el gráfico de arriba a la derecha hay dos jorobas: réplicas "
             "(naranja) y fondo (azul).", recorte=("totals", "histogram", "plane", "map"), margen=(4, 36))
    m.tabla(["", "Gardner-Knopoff", "Vecino más próximo"], [
        ["Independientes", "[[e5_gk_ind]] ([[e5_gk_parte]])", "[[e5_nn_ind]] ([[e5_nn_parte]])"],
        ["Réplicas", "[[e5_gk_replicas]]", "[[e5_nn_replicas]]"],
        ["Precursores", "[[e5_gk_precursores]]", "[[e5_nn_precursores]]"],
        ["Grupos", "[[e5_gk_grupos]]", "[[e5_nn_grupos]]"]], [5.4, 5.6, 5.6])
    m.p("Los grupos mayores, según el vecino más próximo:", junto=True)
    m.tabla(["Fecha del mayor", "Magnitud (EMSC)", "Sismos del grupo"], [
        ["[[e5_g1_dia]]", "[[e5_g1_m]]", "[[e5_g1_n]]"], ["[[e5_g2_dia]]", "[[e5_g2_m]]", "[[e5_g2_n]]"],
        ["[[e5_g3_dia]]", "[[e5_g3_m]]", "[[e5_g3_n]]"], ["[[e5_g4_dia]]", "[[e5_g4_m]]", "[[e5_g4_n]]"]],
        [5.4, 5.6, 5.6])
    m.recuadro("observa", [
        "**Cerca de la mitad de los sismos** son réplicas o precursores de otros.",
        "Los dos métodos no están de acuerdo en más de doscientos sismos. No hay una respuesta verdadera con la "
        "que comparar: esa diferencia es parte de la incertidumbre.",
        "Con los dos, lo que queda **no se reparte al azar en el tiempo**, porque su ritmo cambia a lo largo del "
        "periodo. Ya lo sabíamos: el catálogo solo es completo desde 2007."])
    m.recuadro("atencion", "La salida de este ejercicio describe el pasado, y **no sirve para aprender a "
               "pronosticar**: para saber que un sismo era un precursor hubo que esperar al siguiente.")
    m.recuadro("reto", "Marca «Decidir cada uno solo con el pasado». ¿Cuántos independientes salen? ¿Son los "
               "mismos?")
    m.recuadro("solucion", "Salen [[e5_causal]], casi los mismos en número, pero no los mismos sismos. Ahora el "
               "independiente de cada grupo es el **primero**, y no el mayor, porque en su momento nadie sabía "
               "que vendría otro mayor. Por eso tampoco hay precursores.")


def seis(m):
    m.ficha(6, "Del catálogo a la tabla", "Intermedio", "15 min", "hualien.csv")
    m.recuadro("objetivo", "Convertir un catálogo en una tabla de la que aprender, y ver cómo cambia todo según "
               "la pregunta.")
    m.figura("wf6", "Workflow del ejercicio 6.", 14, borde=False)
    m.pasos("Lleva `hualien.csv` a **Catalog Quality** y *Complete Catalog* a **Seismic Features**.",
            "Haz la pregunta: «Magnitud desde» 6 y «En los próximos» 30 días, en «Todo el catálogo».",
            "Deja «Cada sismo» y la ventana de 50.",
            "En «Ver», recorre los indicadores. Párate en x6 y en b.",
            "Conecta dos **Data Table**: uno a *Features* y otro a *Current Situation*.")
    m.figura("e6_x6", "x6, la mayor magnitud de los últimos 7 días. En naranja, cuando después vino un M ≥ 6.",
             recorte=("shown_combo", "curve", "split", "map_box"), margen=4, ancho=12)
    m.recuadro("observa", [
        "Salen **[[e6_filas]] filas** con 27 indicadores. En el [[e6_si]] vino un M ≥ 6 en 30 días.",
        "x6 vale de media [[e6_x6_si]] antes de un Sí y [[e6_x6_no]] antes de un No. Hay relación, pero "
        "ya sabes por qué: después de uno grande hay más. Aún no has descubierto nada.",
        "Con b, las dos formas casi se tapan.",
        "Las primeras filas tienen huecos: aún no había bastante historia. Orange los rellena o "
        "los salta según el modelo.",
        "*Current Situation* tiene dos filas: su plazo no ha terminado, y la clase está vacía."])
    m.figura("e6_tabla", "La tabla Features. Cada fila, un momento; la clase, lo que pasó después.", ancho=15)
    m.pasos("Cambia «Filas» a «Un intervalo fijo», cada 7 días.", desde=6)
    m.p("Ahora hay [[e6_filas7]] filas, y solo el **[[e6_si7]]** tiene Sí. No ha cambiado la Tierra, sino el "
        "momento en que preguntas: después de un sismo hay más que un martes cualquiera. **[[e6_si7]] es la "
        "cifra honesta** para “los próximos 30 días”, sin saber nada más.")
    m.recuadro("reto", "Cambia la magnitud de la pregunta a 7. ¿Se puede aprender algo?")
    m.recuadro("solucion", "Solo el [[e6_si_m7]] de las filas tiene Sí, y todas vienen de unos pocos "
               "terremotos. El widget avisa: «Casi todas las filas tienen la misma clase». Un modelo que diga "
               "siempre No acertaría el 99 % sin servir de nada.")


def siete(m):
    m.ficha(7, "La trampa del azar", "Intermedio", "20 min", "hualien.csv")
    m.recuadro("objetivo", "Obtener un resultado espectacular, y comprobar que es mentira.")
    m.figura("wf7", "Workflow del ejercicio 7: los mismos modelos, probados de dos maneras.", 13.5, borde=False)
    m.pasos("Parte del ejercicio 6, con la pregunta M ≥ 6 en 30 días y «Cada sismo».",
            "Añade **Random Forest** (100 árboles, con **Replicable training** marcado) y **Logistic "
            "Regression**, sin conectarles datos.",
            "Llévalos a **Test and Score**, junto con *Features*. Deja «Cross validation» con 5 "
            "particiones.",
            "Llévalos también a **Forecast Evaluation**, con *Features* y con *Complete Catalog*.",
            "Compara el AUC del bosque en los dos sitios.")
    m.figura("e7_azar", "Al azar, en Test and Score: el bosque parece un oráculo.", ancho=13)
    m.figura("e7_futuro", "Los mismos modelos y los mismos datos, probados con el futuro.",
             recorte=("verdict", "scores"), margen=6, ancho=14)
    m.tabla(["AUC", "Al azar", "Con el futuro"], [
        ["Bosque aleatorio", "**[[e7_azar_rf]]**", "**[[e7_rf]]**"],
        ["Regresión logística", "[[e7_azar_lr]]", "[[e7_lr]]"],
        ["Actividad reciente (un número)", "–", "[[e7_rec]]"],
        ["ETAS", "–", "[[e7_etas]]"]], [6.6, 5.0, 5.0])
    m.recuadro("observa", [
        "El bosque pasa de [[e7_azar_rf]] a [[e7_rf]]. No es que “empeore un poco”: es que **el primer número no "
        "medía nada útil**. El bosque memorizaba filas y encontraba sus gemelas en la prueba.",
        "Cuanto mejor memoriza un modelo, más engaña: la regresión logística cae menos.",
        "**ETAS**, que no usa ninguno de los 27 indicadores, tiene un AUC de [[e7_etas]]. Y el veredicto del "
        "bosque es que no se puede saber si mejora a las referencias."])
    m.recuadro("consejo", "Si lees un artículo con un AUC de 0,95 en terremotos, busca cómo se hizo la "
               "partición. Si dice “validación cruzada” o “70 % al azar”, ya sabes.")
    m.recuadro("consejo", "A la regresión logística le conviene que los indicadores estén en la misma escala. Conéctale "
               "un **Preprocess** con *Impute Missing Values* y *Normalize Features*; los dos, porque entonces "
               "deja de rellenar los huecos por su cuenta. Aquí su AUC sube a [[e7_lrn]], pero no mejora a las "
               "referencias, ni aquí ni en los ejercicios 9 y 10.")
    m.recuadro("reto", "Pon las filas cada 7 días, que es como se usaría, y repite. ¿Qué pasa con el bosque?")
    m.recuadro("solucion", "Al azar sube a [[e7_azar7_rf]]; con el futuro baja a [[e7_7_rf]], **como tirar una "
               "moneda**, y el veredicto es «No, es peor»: las cuatro referencias le ganan. También ETAS se "
               "queda en [[e7_7_etas]]. En una semana cualquiera, sin nada reciente, casi no hay de qué tirar.")


def ocho(m):
    m.ficha(8, "Lo que ya se sabe", "Intermedio", "15 min", "hualien.csv")
    m.recuadro("objetivo", "Ajustar las tres referencias y entender qué dice cada número.")
    m.figura("wf8", "Workflow del ejercicio 8.", 13, borde=False)
    m.pasos("Con **Seismic Features** en M ≥ 6, 30 días y una fila cada 7, conecta *Features* a **Seismic "
            "Baselines**.",
            "Conecta también *Complete Catalog* a su entrada *Catalog*.",
            "Elige «Poisson, una tasa constante» y lee lo que ha aprendido.",
            "Pasa a «Actividad reciente» y a «ETAS, con réplicas». Compara los gráficos.")
    m.figura("e8_poisson", "Poisson: la misma probabilidad siempre.", recorte=("curve",), margen=4, ancho=13)
    m.figura("e8_etas", "ETAS: un fondo bajo, y picos después de cada sismo grande que se van apagando.",
             recorte=("curve",), margen=4, ancho=13)
    m.tabla(["Lo que dice", "Valor", "Cómo se lee"], [
        ["Sismos al año, desde la magnitud de referencia", "[[e8_al_año]]", "Todos los de M [[e3_mc]] o más, "
         "réplicas incluidas."],
        ["Sismos al año, desde la magnitud objetivo", "[[e8_al_año_m6]]", "Poco más de un M ≥ 6 al año."],
        ["μ: sismos de fondo al día", "[[e8_mu]]", "Uno al mes, más o menos, sin que nada lo desencadene."],
        ["Réplicas directas de un sismo medio", "[[e8_replicas]]", "Muy incierta, porque p está cerca de 1. "
         "Mírala con su error."],
        ["α: cuántas más tienen los grandes", "[[e8_alfa]]", "Uno de una magnitud más tiene 10^0,79, unas seis "
         "veces más réplicas."],
        ["p: lo deprisa que se apagan", "[[e8_p]]", "Cerca de 1: a los diez días, la décima parte que el "
         "primero."]], [5.6, 2.4, 8.6], 9)
    m.recuadro("reto", "Calcula a mano la probabilidad de Poisson para 30 días.")
    m.recuadro("solucion", "1 − exp(−[[e8_al_año_m6]] · 30 / 365) ≈ 0,10: un **10 %**. Es la línea horizontal "
               "del gráfico. No es muy distinta del [[e6_si7]] del ejercicio 6, que cuenta los momentos en vez de "
               "los sismos: como los grandes van en grupos, un mismo periodo se lleva varios.")


def nueve(m):
    m.ficha(9, "¿Mejora mi modelo?", "Avanzado", "25 min", "sur_espana_emsc.csv")
    m.recuadro("objetivo", "Evaluar dos modelos en el sur de España, leer el veredicto y resistir la tentación "
               "de probar hasta que algo salga bien.")
    m.figura("wf9", "Workflow del ejercicio 9.", 12, borde=False)
    m.pasos("Lleva `sur_espana_emsc.csv` a **Catalog Quality** y a **Seismic Features**.",
            "La pregunta: M ≥ 4,5 en 30 días, con una fila cada 7 días. Aquí un M 6 es tan raro que no habría "
            "de qué aprender.",
            "Añade el bosque y la regresión logística del ejercicio 7.",
            "Conéctalos a **Forecast Evaluation**, con *Features* y *Complete Catalog*. Tarda unos segundos.")
    m.figura("e9_evaluacion", "El veredicto, la tabla y los gráficos.", recorte=(
        "verdict", "scores", "molchan", "saved", "legend"), margen=4, ancho=12.5)
    m.tabla(["[[e9_filas]] filas, [[e9_si]] con Sí", "AUC", "Brier", "¿Mejora?"], [
        ["Bosque aleatorio", "[[e9_rf_auc]]", "[[e9_rf_brier]]", "[[e9_rf_v]]"],
        ["Regresión logística", "[[e9_lr_auc]]", "**[[e9_lr_brier]]**", "[[e9_lr_v]]"],
        ["Actividad reciente", "[[e9_rec_auc]]", "[[e9_rec_brier]]", "Referencia"],
        ["ETAS", "[[e9_etas_auc]]", "[[e9_etas_brier]]", "Referencia"]], [6.6, 2.8, 2.8, 4.4])
    m.recuadro("observa", [
        "La regresión logística tiene el **mejor Brier de la tabla**, y aun así el veredicto es «No se sabe». La "
        "diferencia es pequeña y los intervalos se solapan: con otros años podría salir al revés.",
        "El bosque tiene un AUC de [[e9_rf_auc]]: ordena los momentos como lo haría el azar.",
        "“No se sabe” **no** quiere decir “son iguales”: quiere decir que estos datos no bastan."])
    m.h3("La tentación")
    m.p("Ahora cambia la pregunta y los ajustes hasta que algo mejore. Nosotros lo hicimos cuatro veces más:",
        junto=True)
    filas = []
    for i, t in enumerate(("M ≥ 4 en 30 días", "M ≥ 4 en 7 días", "M ≥ 4 en 30 días, contando desde M 3,5",
                           "M ≥ 4,5 en 30 días, contando desde M 3,5"), 1):
        filas.append([t] + ["[[e9_t%d_%s_auc]] · [[e9_t%d_%s_v]]" % (i, k, i, k) for k in ("rf", "lr")]
                     + ["[[e9_t%d_etas_auc]]" % i])
    m.tabla(["Pregunta", "Bosque (AUC y veredicto)", "Logística (AUC y veredicto)", "ETAS (AUC)"], filas,
            [5.6, 4.6, 4.6, 1.8], 9)
    m.p("En diez evaluaciones, **ninguna mejora a todas las referencias**, en [[e9_peores]] es "
        "peor que alguna y en [[e9_no_se_sabe]] no se sabe.")
    m.recuadro("reto", "En la tercera prueba el bosque llega a un AUC de [[e9_t3_rf_auc]] y mejora a dos de las "
               "referencias. ¿Podrías contar solo esa?")
    m.recuadro("solucion", "No. Si pruebas muchas veces, alguna saldrá bien por azar, y contar solo esa es "
               "engañar, aunque sea sin querer. Además, con el mismo bosque y otra magnitud de la pregunta, el "
               "AUC baja a [[e9_t4_rf_auc]]. Lo correcto es decidir la pregunta **antes** de mirar, o contar "
               "todas las pruebas que hiciste.")


def diez(m):
    m.ficha(10, "Un pronóstico al día", "Avanzado", "30 min", "Los de hoy, del USGS, para el este de Japón (hace "
            "falta conexión)")
    m.recuadro("objetivo", "Recorrer el camino entero, del catálogo de hoy a una probabilidad para los próximos 30 "
               "días, y saber qué vale.")
    m.figura("wf10", "Workflow del ejercicio 10.", borde=False)
    m.pasos("En **Earthquake Catalog**, elige «USGS», «Desde» 1973-01-01, «Hasta ahora», «Magnitud desde» 4,5 y "
            "un «Círculo» con centro en 38,3 y 142,4 y 400 km de radio. Pulsa «Descargar»: tarda alrededor de un "
            "minuto.",
            "Conecta **Catalog Quality**, y a continuación **Seismic Features**: M ≥ 6, 30 días, cada 7 días.",
            "Añade **Seismic Baselines** con «ETAS, con réplicas» y conéctale *Features* y *Complete Catalog*.",
            "Añade **Logistic Regression** y conéctale *Features*.",
            "Lleva los dos a **Forecast Evaluation**, con *Features* y *Complete Catalog*.",
            "Añade **Earthquake Forecast** y conéctale el *Model* de la regresión logística, *Current Situation* y "
            "*Evaluation Results*.")
    m.figura("e10_calidad", "El catálogo de Japón: b = [[e10_b]] desde M [[e10_mc]]. El último punto, de "
             "magnitud 9,1, es el terremoto de Tohoku, de 2011.", recorte=("law", "stability", "verdict"),
             margen=(16, 36), ancho=11)
    m.p("El 25 de diciembre de 2026 salieron [[e10_n]] sismos, de los que quedan [[e10_quedan]], y "
        "[[e10_filas]] filas, el [[e10_si]] con Sí.")
    m.h3("Primero, la evaluación")
    m.figura("e10_evaluacion", "La regresión logística, probada con el futuro.", recorte=("verdict", "scores"),
             margen=6)
    m.p("**La regresión logística es peor que tres referencias** (Brier de [[e10_lr_brier]], frente a "
        "[[e10_etas_brier]] de ETAS). En el gráfico del error ahorrado (apartado 7.5) se ve cuándo: después de Tohoku siguió "
        "anunciando casi un 100 % durante demasiado tiempo.")
    m.h3("Después, el pronóstico")
    m.figura("e10_pronostico", "Lo que dijo la regresión logística para los 30 días siguientes, hasta el 24 de "
             "enero de 2027.", recorte=("verdict", "bars", "curve"), margen=4, ancho=12)
    m.tabla(["Método", "Probabilidad de un M ≥ 6 en 30 días"], [
        ["Regresión logística", "[[e10_p_lr]]"], ["Frecuencia habitual", "[[e10_p_usual]]"],
        ["Poisson", "[[e10_p_poisson]]"], ["Actividad reciente", "[[e10_p_rec]]"],
        ["ETAS", "[[e10_p_etas]]"]], [7.0, 9.6])
    m.recuadro("observa", [
        "La regresión logística dice [[e10_p_lr]]. Pero cuando dio valores parecidos en la prueba, vino un sismo "
        "en el **[[e10_parecidas_si]]** de las [[e10_parecidas]] filas: **se queda corta**.",
        "Las referencias van del [[e10_p_rec]] al [[e10_p_poisson]]. Esa horquilla es lo que de verdad se sabe.",
        "Lo que contaríamos: “alrededor de un 20 %, que es lo normal en esa zona”. Y es una buena respuesta: "
        "**no hay nada especial que anunciar**."])
    m.recuadro("reto", "Cambia el modelo por ETAS: conecta el *Model* de Seismic Baselines a otro Earthquake "
               "Forecast. ¿Qué dice, y qué pasó las otras veces?")
    m.recuadro("solucion", "Dice [[e10_p_etas]]. En la prueba, con valores parecidos, vino un sismo en el "
               "[[e10_etas_parecidas_si]] de las filas: esta vez, un poco menos de lo que decía. Es el de menor "
               "Brier, pero ni siquiera de ETAS se puede asegurar que mejore a las otras referencias.")
    m.recuadro("atencion", "El plazo empieza donde acaban los datos. Si vuelves a abrir este workflow dentro de "
               "un mes, el widget avisará de que ya no es un pronóstico: pulsa «Descargar» otra vez.")
