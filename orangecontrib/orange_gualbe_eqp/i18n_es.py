# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Los textos de la interfaz en español."""
ES = {
    # -- comunes
    "The disk gave an error: {}": "El disco ha dado un error: {}",
    "There is no free space left on the disk.": "No queda espacio libre en el disco.",
    "Language": "Idioma",
    "Saved options not recognised, set to their default value: {}":
        "Opciones guardadas que no se reconocen; pasan a su valor por defecto: {}",
    "Connect a catalogue.": "Conecta un catálogo.",
    "The catalogue has no earthquakes.": "El catálogo no tiene sismos.",
    "Stop": "Parar",
    "Catalogue": "Catálogo",
    "Date": "Fecha",
    "Depth": "Profundidad",
    "Depth (km)": "Profundidad (km)",
    "Magnitude": "Magnitud",
    "Magnitude from": "Magnitud desde",
    "Cumulative number": "Número acumulado",
    "Over time": "En el tiempo",
    "Gutenberg-Richter": "Gutenberg-Richter",
    "Method": "Método",
    "Zone": "Zona",
    "Latitude": "Latitud",
    "Longitude": "Longitud",
    "Radius (km)": "Radio (km)",
    "{} earthquakes": "{} sismos",
    "{} km deep": "a {} km de profundidad",
    "days": "días",
    "b-value": "Valor b",
    # -- leer un catálogo
    "There is no data.": "No hay datos.",
    "There is no column with the date: choose it in “My data” of Earthquake Catalog.":
        "No hay una columna con la fecha: elígela en «Mis datos» de Earthquake Catalog.",
    "There are no columns with the latitude and the longitude: choose them in “My data” of "
    "Earthquake Catalog.":
        "No hay columnas con la latitud y la longitud: elígelas en «Mis datos» de Earthquake "
        "Catalog.",
    "There is no column with the magnitude: choose it in “My data” of Earthquake Catalog.":
        "No hay una columna con la magnitud: elígela en «Mis datos» de Earthquake Catalog.",
    "The dates could be day-month or month-day: they are read as day-month. Change it in “My "
    "data” if that is wrong.":
        "Las fechas pueden ser día-mes o mes-día: se leen como día-mes. Cámbialo en «Mis datos» "
        "si no es así.",
    "No date can be read in the column {}.":
        "No se puede leer ninguna fecha en la columna {}.",
    "No row has a valid latitude and longitude.":
        "Ninguna fila tiene una latitud y una longitud válidas.",
    "{} rows without a valid date are left out.": "Quedan fuera {} filas sin una fecha válida.",
    "{} rows without a valid latitude and longitude are left out.":
        "Quedan fuera {} filas sin una latitud y una longitud válidas.",
    "{} earthquakes have no magnitude.": "{} sismos no tienen magnitud.",
    "The latitude and the longitude are swapped: most latitudes are beyond 90 degrees. Tick "
    "“Swap latitude and longitude” in “My data” of Earthquake Catalog.":
        "La latitud y la longitud están intercambiadas: la mayoría de las latitudes pasa de 90 "
        "grados. Marca «Intercambiar latitud y longitud» en «Mis datos» de Earthquake Catalog.",
    "The file {} does not exist.": "El fichero {} no existe.",
    "The file cannot be read: {}": "No se puede leer el fichero: {}",
    "The file is empty.": "El fichero está vacío.",
    "The file is larger than {} MB.": "El fichero pasa de {} MB.",
    "The columns of the file cannot be told apart: it should be a table separated by commas, "
    "semicolons or tabs, with the names of the columns in the first line.":
        "No se distinguen las columnas del fichero: debe ser una tabla separada por comas, puntos "
        "y coma o tabuladores, con los nombres de las columnas en la primera línea.",
    # -- zonas
    "The zone has an empty value.": "La zona tiene un valor vacío.",
    "The south of the zone must be below its north, and both between −90 and 90.":
        "El sur de la zona debe estar por debajo del norte, y los dos entre −90 y 90.",
    "The west and the east of the zone are the same.":
        "El oeste y el este de la zona son el mismo.",
    "The latitude of the centre must be between −90 and 90.":
        "La latitud del centro debe estar entre −90 y 90.",
    "The radius must be more than 0 and at most 20,000 km.":
        "El radio debe ser mayor que 0 y como mucho 20.000 km.",
    # -- servicios
    "The service sent something that is not a catalogue: “{}”.":
        "El servicio ha enviado algo que no es un catálogo: «{}».",
    "{} does not answer. Try again later: what was already downloaded is kept.":
        "{} no contesta. Prueba más tarde: lo que ya se había descargado se conserva.",
    "No connection with {}. Check the network and try again: what was already downloaded is "
    "kept.":
        "No hay conexión con {}. Comprueba la red y prueba otra vez: lo que ya se había "
        "descargado se conserva.",
    "{} answers with error {}. Try again later: what was already downloaded is kept.":
        "{} contesta con el error {}. Prueba más tarde: lo que ya se había descargado se "
        "conserva.",
    "{} rejects the request (error {}): “{}”.": "{} rechaza la petición (error {}): «{}».",
    "{} does not answer; trying again…": "{} no contesta; se vuelve a intentar…",
    "The address {} is not allowed.": "La dirección {} no está permitida.",
    "Too many redirects.": "Demasiadas redirecciones.",
    "The start of the period must be before its end, and not in the future.":
        "El comienzo del periodo debe ser anterior a su final, y no estar en el futuro.",
    "Asking {} how many earthquakes there are…": "Preguntando a {} cuántos sismos hay…",
    "There are {} earthquakes, more than the {} that can be downloaded at once. Raise the "
    "minimum magnitude, or shorten the period or the zone.":
        "Hay {} sismos, más de los {} que se pueden descargar de una vez. Sube la magnitud "
        "mínima, o acorta el periodo o la zona.",
    "There are more than {} earthquakes. Raise the minimum magnitude, or shorten the period or "
    "the zone.":
        "Hay más de {} sismos. Sube la magnitud mínima, o acorta el periodo o la zona.",
    "{}: {} earthquakes; asking from {} to {}…": "{}: {} sismos; pidiendo de {} a {}…",
    "{} has too many earthquakes in one hour of {}: raise the minimum magnitude.":
        "{} tiene demasiados sismos en una hora del {}: sube la magnitud mínima.",
    "Reading the catalogue…": "Leyendo el catálogo…",
    # -- Earthquake Catalog
    "Source": "Origen",
    "Seismic service": "Servicio sísmico",
    "My data": "Mis datos",
    "Service": "Servicio",
    "Website": "Web",
    "Period and magnitude": "Periodo y magnitud",
    "From": "Desde",
    "To": "Hasta",
    "Until now": "Hasta ahora",
    "Whole world": "Todo el mundo",
    "Rectangle": "Rectángulo",
    "Circle": "Círculo",
    "Go to…": "Ir a…",
    "Taiwan": "Taiwán", "Japan": "Japón", "Chile": "Chile", "Mexico": "México",
    "California": "California", "Italy": "Italia", "Greece and Turkey": "Grecia y Turquía",
    "Iberia and the Maghreb": "Península ibérica y Magreb", "Indonesia": "Indonesia",
    "New Zealand": "Nueva Zelanda", "Fiji and Tonga": "Fiyi y Tonga",
    "South": "Sur", "North": "Norte", "West": "Oeste", "East": "Este",
    "Draw on the map": "Dibujar en el mapa",
    "Download": "Descargar",
    "Download again": "Descargar otra vez",
    "Asks for everything again. The services correct past earthquakes from time to time; what is "
    "over 90 days old is renewed on its own.":
        "Lo pide todo otra vez. Los servicios corrigen de vez en cuando los sismos pasados; lo "
        "que tiene más de 90 días se renueva solo.",
    "Delete": "Borrar",
    "Delete ({} MB)": "Borrar ({} MB)",
    "Deletes from the disk every catalogue downloaded with this widget.":
        "Borra del disco todos los catálogos descargados con este widget.",
    "File or input": "Fichero o entrada",
    "Open a file…": "Abrir un fichero…",
    "Catalogues": "Catálogos",
    "All files": "Todos los ficheros",
    "Data from the input.": "Datos de la entrada.",
    "Connect a table or open a file. The columns are recognised by their name, in English or "
    "Spanish.":
        "Conecta una tabla o abre un fichero. Las columnas se reconocen por su nombre, en inglés "
        "o en español.",
    "Columns": "Columnas",
    "Time of day": "Hora",
    "Magnitude type": "Tipo de magnitud",
    "Event type": "Tipo de suceso",
    "Place": "Lugar",
    "Identifier": "Identificador",
    "Swap latitude and longitude": "Intercambiar latitud y longitud",
    "Dates": "Fechas",
    "Order": "Orden",
    "Detect": "Detectar",
    "Day first (31/12)": "Primero el día (31/12)",
    "Month first (12/31)": "Primero el mes (12/31)",
    "Hours from UTC": "Horas desde UTC",
    "Difference between the time of the data and UTC: 0 if they are in UTC, −3 for UTC−3. Dates "
    "that carry their own zone ignore it.":
        "Diferencia entre la hora de los datos y UTC: 0 si están en UTC, −3 para UTC−3. Las "
        "fechas que llevan su propia zona no la usan.",
    "Stopped: this is what had been downloaded. Press Download to go on.":
        "Parado: esto es lo que se había descargado. Pulsa Descargar para seguir.",
    "The catalogue is no longer on the disk: press Download.":
        "El catálogo ya no está en el disco: pulsa Descargar.",
    "There are no earthquakes there: lower the magnitude, or widen the zone or the period.":
        "Ahí no hay sismos: baja la magnitud, o amplía la zona o el periodo.",
    "The download is not complete: press Download to go on.":
        "La descarga no está completa: pulsa Descargar para seguir.",
    "Choose a service, a period and a zone, and press Download.":
        "Elige un servicio, un periodo y una zona, y pulsa Descargar.",
    "There is no catalogue yet.": "Todavía no hay catálogo.",
    "0 earthquakes.": "0 sismos.",
    "<b>{} earthquakes</b> from {} to {}.": "<b>{} sismos</b> del {} al {}.",
    "Magnitude {} to {}.": "Magnitud de {} a {}.",
    "Observed until {} UTC.": "Observado hasta el {} UTC.",
    "The observed period is not known: it is taken from the first to the last earthquake.":
        "No se sabe qué periodo se observó: se toma del primer al último sismo.",
    "Cite as:": "Citar como:",
    "Drag on the map: from corner to corner for a rectangle, from the centre outwards for a "
    "circle.":
        "Arrastra en el mapa: de esquina a esquina para un rectángulo, desde el centro hacia "
        "fuera para un círculo.",
    "Drag to move the map, wheel to zoom. Colour is depth, from orange (shallow) to blue (deep); "
    "size is magnitude.":
        "Arrastra para mover el mapa, rueda para acercar. El color es la profundidad, de naranja "
        "(superficial) a azul (profundo); el tamaño, la magnitud.",
    # -- Catalog Explorer
    "View": "Vista",
    "Colour": "Color",
    "Selection": "Selección",
    "Select none": "Quitar selección",
    "Show everything": "Ver todo",
    "Animation": "Animación",
    "Play": "Reproducir",
    "Pause": "Pausa",
    "Lasts": "Dura",
    "1 minute": "1 minuto", "30 seconds": "30 segundos", "15 seconds": "15 segundos",
    "Leave the past in grey": "Dejar apagado lo pasado",
    "Send": "Enviar",
    "Send automatically": "Enviar automáticamente",
    "Map": "Mapa",
    "<b>{} earthquakes</b><br>{} to {}": "<b>{} sismos</b><br>{} a {}",
    "<b>{} selected</b>; largest, M {}.": "<b>{} elegidos</b>; el mayor, M {}.",
    "Drag on the map or on a chart. Shift adds, Ctrl (Command) removes.":
        "Arrastra en el mapa o en un gráfico. Mayúsculas añade; Ctrl (Comando) quita.",
    "Point at an earthquake to see its data. Wheel to zoom; double click to see everything.":
        "Señala un sismo para ver sus datos. Rueda para acercar; doble clic para verlo todo.",
    # -- Catalog Quality
    "Remove": "Quitar",
    "Repeated earthquakes": "Sismos repetidos",
    "within": "a menos de",
    "Two records this close in time and place are taken for the same earthquake seen by two "
    "networks. Too wide, it removes real aftershocks.":
        "Dos registros así de próximos en fecha y lugar se toman por el mismo sismo visto por dos "
        "redes. Si es demasiado amplio, quita réplicas de verdad.",
    "Events that are not earthquakes": "Sucesos que no son terremotos",
    "Magnitude types": "Tipos de magnitud",
    "Magnitude of completeness": "Magnitud de completitud",
    "Maximum curvature + 0.2": "Curvatura máxima + 0,2",
    "Goodness of fit": "Bondad del ajuste",
    "b-value stability": "Estabilidad de b",
    "Set by hand": "Elegida a mano",
    "Drop the years before it was complete": "Quitar los años en que no era completo",
    "Earthquakes of each magnitude or more": "Sismos de cada magnitud o mayores",
    "b-value according to where the catalogue is cut": "Valor b según dónde se corta el catálogo",
    "Completeness in windows of {} earthquakes": "Completitud en ventanas de {} sismos",
    "Completeness over time": "Completitud en el tiempo",
    "Magnitudes over time": "Magnitudes en el tiempo",
    "The completeness cannot be estimated with {} earthquakes: it takes at least {}. Choose "
    "another method or set it by hand.":
        "No se puede estimar la completitud con {} sismos: hacen falta al menos {}. Elige otro "
        "método o ponla a mano.",
    "{} repeated found.": "{} repetidos.",
    "{} not earthquakes ({}).": "{} no son terremotos ({}).",
    "The scales are not equivalent: mixing them blurs b and completeness. Uncheck those you do "
    "not want.":
        "Las escalas no son equivalentes: mezclarlas desdibuja b y la completitud. Desmarca las "
        "que no quieras.",
    "All of the same scale: {}.": "Todas de la misma escala: {}.",
    "The catalogue does not say which scale it uses.": "El catálogo no dice qué escala usa.",
    "Complete at M {} in the whole period.": "Completo en M {} en todo el periodo.",
    "Complete at M {} only since {}.": "Completo en M {} solo desde el {}.",
    "At the end of the period it is still not complete at M {}.":
        "Al final del periodo sigue sin ser completo en M {}.",
    "<b>{} of {} earthquakes</b> are kept.": "Quedan <b>{} de {} sismos</b>.",
    "There are too few to estimate b.": "Son demasiado pocos para estimar b.",
    "Completeness M {}; <b>b = {} ± {}</b>, a = {}.":
        "Completitud M {}; <b>b = {} ± {}</b>, a = {}.",
    "b from positive differences, which resists missing aftershocks: {}.":
        "b con diferencias positivas, que resiste la falta de réplicas: {}.",
    "They disagree: the completeness probably changes over time.":
        "No coinciden: probablemente la completitud cambia con el tiempo.",
    "With fewer than 200 earthquakes b is not reliable.":
        "Con menos de 200 sismos, b no es fiable.",
    "It is unusual: b tends to be close to 1. Check the completeness and the magnitude types.":
        "Es raro: b suele estar cerca de 1. Revisa la completitud y los tipos de magnitud.",
    # -- Declustering
    "Gardner-Knopoff windows": "Ventanas de Gardner-Knopoff",
    "Nearest neighbour": "Vecino más próximo",
    "Windows": "Ventanas",
    "Gardner and Knopoff, 1974": "Gardner y Knopoff, 1974",
    "Uhrhammer, 1986": "Uhrhammer, 1986",
    "Grünthal": "Grünthal",
    "Looking back": "Hacia atrás",
    "Part of the time window that is also searched before each earthquake, for its foreshocks.":
        "Parte de la ventana de tiempo que se mira también antes de cada sismo, para buscar sus "
        "precursores.",
    "Fractal dimension": "Dimensión fractal",
    "Automatic threshold": "Umbral automático",
    "Threshold (log η)": "Umbral (log η)",
    "If you are going to forecast": "Si vas a pronosticar",
    "Decide each one only with the past": "Decidir cada uno solo con el pasado",
    "Knowing that an earthquake was a mainshock takes knowing what came later. With this option "
    "only aftershocks of earlier events are removed.":
        "Para saber que un sismo fue el principal hay que saber qué vino después. Con esta opción "
        "solo se quitan las réplicas de sismos anteriores.",
    "Result": "Resultado",
    "It takes at least 2 earthquakes with a magnitude.":
        "Hacen falta al menos 2 sismos con magnitud.",
    "Two separate populations cannot be told apart, so there may be few aftershocks. The "
    "threshold is the one that would remove 1 % of the earthquakes if they were random.":
        "No se distinguen dos poblaciones, así que puede haber pocas réplicas. El umbral es el "
        "que quitaría el 1 % de los sismos si fueran al azar.",
    "This separation uses the future. Do not make indicators from it to forecast: use the "
    "complete catalogue, or the option that decides only with the past.":
        "Esta separación usa el futuro. No saques de ella indicadores para pronosticar: usa el "
        "catálogo completo, o la opción que decide solo con el pasado.",
    "Distance to the nearest neighbour (log η)": "Distancia al vecino más próximo (log η)",
    "Its two parts: time and space": "Sus dos partes: tiempo y espacio",
    "<b>{} independent</b> of {} ({})": "<b>{} independientes</b> de {} ({})",
    "Aftershocks": "Réplicas",
    "Foreshocks": "Precursores",
    "Clusters": "Grupos",
    "{} without magnitude are left out.": "Quedan fuera {} sin magnitud.",
    "independent": "independientes",
    "dependent": "dependientes",
    "With fewer than 20 independent earthquakes it cannot be tested whether they are random in "
    "time.":
        "Con menos de 20 sismos independientes no se puede comprobar si se reparten al azar en el "
        "tiempo.",
    "What is left <b>is compatible with a Poisson process</b> ({}): no sign of aftershocks "
    "remains.":
        "Lo que queda <b>es compatible con un proceso de Poisson</b> ({}): no hay señales de que "
        "queden réplicas.",
    "What is left <b>is not random in time</b> ({}): there are still groups. Either aftershocks "
    "remain or the completeness changes.":
        "Lo que queda <b>no se reparte al azar en el tiempo</b> ({}): sigue habiendo grupos. O "
        "quedan réplicas o cambia la completitud.",
    "What is left <b>is not random in time</b> ({}): its rate changes over the period. Check in "
    "Catalog Quality since when it is complete.":
        "Lo que queda <b>no se reparte al azar en el tiempo</b> ({}): su tasa cambia a lo largo "
        "del periodo. Mira en Catalog Quality desde cuándo es completo.",
    "The two populations are well separated (D = {}).":
        "Las dos poblaciones están bien separadas (D = {}).",
    "The two populations overlap (D = {}).": "Las dos poblaciones se solapan (D = {}).",
    # -- Seismic Features
    "The window needs at least 5 earthquakes.": "La ventana necesita al menos 5 sismos.",
    "The horizon must be longer than 0 days.": "El plazo debe ser mayor que 0 días.",
    "There are {} earthquakes of magnitude {} or more, and the window needs {}. Lower the "
    "reference magnitude or shorten the window.":
        "Hay {} sismos de magnitud {} o mayor, y la ventana necesita {}. Baja la magnitud de "
        "referencia o acorta la ventana.",
    "No row has {} earthquakes before it.": "Ninguna fila tiene {} sismos detrás.",
    "That step makes more than {} rows: use a longer one.":
        "Con ese intervalo salen más de {} filas: usa uno mayor.",
    "What to forecast": "Qué se pronostica",
    "In the next": "En los próximos",
    "The whole catalogue": "Todo el catálogo",
    "A circle": "Un círculo",
    "Rows": "Filas",
    "Each earthquake": "Cada sismo",
    "A fixed interval": "Un intervalo fijo",
    "Every": "Cada",
    "Earthquakes that count": "Sismos que cuentan",
    "From the completeness": "Según la completitud",
    "Reference magnitude": "Magnitud de referencia",
    "Window (earthquakes)": "Ventana (sismos)",
    "Indicators": "Indicadores",
    "Gutenberg-Richter: b, a, η, ΔM": "Gutenberg-Richter: b, a, η, ΔM",
    "Energy and cycles: T, mean M, dE½, μ, c": "Energía y ciclos: T, M media, dE½, μ, c",
    "Changes in b and P(M): x1 to x7": "Cambios de b y P(M): x1 a x7",
    "Recent activity": "Actividad reciente",
    "Position: spread and depth": "Posición: extensión y profundidad",
    "b by": "b por",
    "Maximum likelihood": "Máx. verosimilitud",
    "Least squares": "Mínimos cuadrados",
    "Characteristic from +": "Característicos, desde +",
    "For μ and c, the earthquakes at least this much above the reference magnitude.":
        "Para μ y c, los sismos que superan al menos en esto la magnitud de referencia.",
    "Show": "Ver",
    "Choose at least one group of indicators.": "Elige al menos un grupo de indicadores.",
    "This catalogue was declustered using the future: the indicators know what came later and "
    "any forecast made with them will look better than it is. Use the complete catalogue.":
        "A este catálogo se le quitaron las réplicas usando el futuro: los indicadores saben lo "
        "que vino después y cualquier pronóstico hecho con ellos parecerá mejor de lo que es. Usa "
        "el catálogo completo.",
    "The target magnitude is below the reference one: the catalogue misses some of those "
    "earthquakes, and the class would be wrong.":
        "La magnitud objetivo es menor que la de referencia: al catálogo le faltan algunos de "
        "esos sismos y la clase saldría mal.",
    "Almost every row has the same class ({} Yes): change the magnitude, the days or the zone.":
        "Casi todas las filas tienen la misma clase ({} Yes): cambia la magnitud, los días o la "
        "zona.",
    "No row has its term finished: the period is shorter than the horizon.":
        "Ninguna fila tiene el plazo terminado: el periodo es más corto que el plazo.",
    "Drag on the map from the centre outwards to draw the circle.":
        "Arrastra en el mapa, del centro hacia fuera, para dibujar el círculo.",
    "Over time; in orange, when the answer was Yes":
        "En el tiempo; en naranja, cuando la respuesta fue sí",
    "Its values before a Yes and before a No": "Sus valores antes de un sí y antes de un no",
    "<b>{} rows</b> and {} indicators; reference magnitude {}.":
        "<b>{} filas</b> y {} indicadores; magnitud de referencia {}.",
    "In <b>{}</b> an earthquake of M ≥ {} followed within {} days.":
        "En el <b>{}</b> vino un sismo de M ≥ {} en los {} días siguientes.",
    "<span style='color:{}'>●</span> {} rows of the current situation, until {}: their term has "
    "not finished and nobody knows the answer.":
        "<span style='color:{}'>●</span> {} filas de la situación actual, hasta el {}: su plazo "
        "no ha terminado y nadie sabe la respuesta.",
    "The catalogue does not say until when it was observed: the last earthquake is taken as the "
    "end.":
        "El catálogo no dice hasta cuándo se observó: se toma como final el último sismo.",
    "When testing a model, train with the past, test with the future and leave {} days free in "
    "between.":
        "Al probar un modelo, entrena con el pasado, prueba con el futuro y deja {} días libres "
        "en medio.",
    "b-value of the window: proportion of small to large earthquakes":
        "valor b de la ventana: proporción entre sismos pequeños y grandes",
    "a-value: logarithm of the number of earthquakes of magnitude 0 or more in the window":
        "valor a: logaritmo del número de sismos de magnitud 0 o mayor en la ventana",
    "η: mean square deviation from the Gutenberg-Richter line":
        "η: desviación cuadrática media respecto a la recta de Gutenberg-Richter",
    "ΔM: largest magnitude observed minus the expected one, a/b":
        "ΔM: mayor magnitud observada menos la esperada, a/b",
    "Standard error of b (Shi and Bolt)": "Error típico de b (Shi y Bolt)",
    "Days that the window covers": "Días que abarca la ventana",
    "Mean magnitude of the window": "Magnitud media de la ventana",
    "Logarithm of the square root of the energy released per day":
        "Logaritmo de la raíz de la energía liberada por día",
    "μ: mean days between characteristic earthquakes":
        "μ: media de días entre sismos característicos",
    "c: coefficient of variation of those intervals":
        "c: coeficiente de variación de esos intervalos",
    "Change of b over the last 4 earthquakes": "Cambio de b en los 4 últimos sismos",
    "Change of b, 4 to 8 earthquakes ago": "Cambio de b, de hace 8 a hace 4 sismos",
    "Change of b, 8 to 12 earthquakes ago": "Cambio de b, de hace 12 a hace 8 sismos",
    "Change of b, 12 to 16 earthquakes ago": "Cambio de b, de hace 16 a hace 12 sismos",
    "Change of b, 16 to 20 earthquakes ago": "Cambio de b, de hace 20 a hace 16 sismos",
    "Largest magnitude in the last 7 days": "Mayor magnitud en los últimos 7 días",
    "Probability, by Gutenberg-Richter, that an earthquake reaches the target magnitude":
        "Probabilidad, según Gutenberg-Richter, de que un sismo llegue a la magnitud objetivo",
    "Earthquakes in the last 7 days": "Sismos en los últimos 7 días",
    "Earthquakes in the last 30 days": "Sismos en los últimos 30 días",
    "Earthquakes in the last 90 days": "Sismos en los últimos 90 días",
    "Earthquakes in the last 365 days": "Sismos en los últimos 365 días",
    "Largest magnitude in the last 30 days": "Mayor magnitud en los últimos 30 días",
    "β: rate of the last 30 days compared with that of the year (Matthews and Reasenberg)":
        "β: tasa de los últimos 30 días comparada con la del año (Matthews y Reasenberg)",
    "Days since the last earthquake of the target magnitude in the zone":
        "Días desde el último sismo de la magnitud objetivo en la zona",
    "Magnitude of the last earthquake": "Magnitud del último sismo",
    "Typical distance (km) of the window's earthquakes from their centre":
        "Distancia típica (km) de los sismos de la ventana a su centro",
    "Mean depth (km) of the window": "Profundidad media (km) de la ventana",
    "{} of the target circle is outside the area of this catalogue: earthquakes there are "
    "missing, and some No would be false. Make the circle smaller or download a wider zone.":
        "El {} del círculo objetivo queda fuera de la zona de este catálogo: faltan los sismos de "
        "ahí, y algún No sería falso. Haz el círculo más pequeño o descarga una zona mayor.",
    "The earthquakes above magnitude {} were left out in Catalog Explorer: without them the "
    "class would be false. Select by dates or by zone only.":
        "En Catalog Explorer quedaron fuera los sismos por encima de magnitud {}: sin ellos la "
        "clase sería falsa. Elige solo por fechas o por zona.",
    "The selection made in Catalog Explorer does not cover the same zone and magnitudes all the "
    "time: some changes in these indicators come from the selection, not from the Earth.":
        "La selección de Catalog Explorer no abarca siempre la misma zona y magnitudes: algunos "
        "cambios de estos indicadores vienen de la selección y no de la Tierra.",
}
# {clave: (posición de la cantidad, singular en inglés, singular en español)}
ONE = {
    "{} rows without a valid date are left out.": (
        0, "{} row without a valid date is left out.", "Queda fuera {} fila sin una fecha válida."),
    "{} rows without a valid latitude and longitude are left out.": (
        0, "{} row without a valid latitude and longitude is left out.",
        "Queda fuera {} fila sin una latitud y una longitud válidas."),
    "{} earthquakes have no magnitude.": (
        0, "{} earthquake has no magnitude.", "{} sismo no tiene magnitud."),
    "{} repeated found.": (0, "{} repeated found.", "{} repetido."),
}
