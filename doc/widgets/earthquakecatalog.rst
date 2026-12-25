.. _earthquake catalog:

Earthquake Catalog
==================

.. container:: lang-en

   **An earthquake catalogue, ready to work with**: downloaded from a public seismic
   service, or made from your own table.

   .. image:: ../images/earthquakecatalog_en.png
      :alt: Earthquake Catalog with the earthquakes around Hualien, Taiwan

   **Input**: **Data** (optional), a table with one earthquake per row.

   **Output**: **Catalog**, one row per earthquake, in order of date: time (UTC), latitude,
   longitude, depth, magnitude and its type, type of event, place and identifier. The table
   remembers its recipe: where it comes from, the zone, the period observed and whatever the
   next widgets do to it.

   **From a service**

   Choose the service, the period, the minimum magnitude and the zone, and press
   **Download**. Nothing is ever asked of the network until you press it.

   - The zone is the whole world, a rectangle or a circle. **Draw on the map** lets you drag
     it; it may cross the 180° meridian (Fiji, for example).
   - The widget asks how many earthquakes there are, splits the period so as not to go over
     the limit of the service, and waits between requests. Up to 500,000 earthquakes.
   - **Stop** keeps what had arrived; pressing Download again goes on from there. If the
     service is down, the same.
   - What is downloaded is kept on your disk. Opening the workflow again reads it from there.
     What is over 90 days old is renewed when you download; **Download again** renews
     everything, because services correct past earthquakes.

   .. list-table::
      :header-rows: 1
      :widths: 14 86

      * - Service
        - What for
      * - USGS
        - World. The best general choice; complete from about M 4.5, and much lower in the
          United States.
      * - EMSC
        - World, with many small earthquakes of Europe and the Mediterranean since 1998. Mixes
          magnitudes of many networks.
      * - INGV
        - Italy, in great detail, since 1985.
      * - ISC
        - World, reviewed by hand, about two years late.
      * - GEOFON
        - World, automatic and fast; moderate and large earthquakes only.
      * - SCEDC
        - Southern California since 1932, to very small magnitudes.

   Cite the service you use: the widget shows how.

   **From your data**

   Connect a table or open a file (CSV, Excel, Orange). The columns are recognised by their
   name, in English or Spanish; check them and correct what is wrong. Decimal commas,
   longitudes from 0 to 360 and dates in many formats are understood. If a date can be read
   in two ways (01/02/2013), the widget says which one it chose. If latitude and longitude
   are swapped, it stops and tells you.

   Rows without a valid date or position are left out, and it says how many. An earthquake
   without a magnitude stays, with the magnitude missing.

   **Spain (IGN) and Chile (CSN)** have no public service of this kind, so they are imported:

   - *Spain*: search in the `catalogue of the Instituto Geográfico Nacional
     <https://www.ign.es/web/ign/portal/sis-catalogo-terremotos>`_, download it as CSV and
     open the file here. Its licence is compatible with CC BY 4.0: cite the IGN.
   - *Chile*: the Centro Sismológico Nacional publishes `its terms of use
     <https://www.sismologia.cl/accesos/uso-de-datos.html>`_, which allow academic and
     outreach use citing “Centro Sismológico Nacional de la Universidad de Chile”; any other
     use needs written permission. This add-on does not read its web pages: ask them for the
     catalogue, or use USGS, which covers Chile from about M 4.5.

.. container:: lang-es

   **Un catálogo de terremotos listo para trabajar**: descargado de un servicio sísmico
   público o hecho con tu propia tabla.

   .. image:: ../images/earthquakecatalog_es.png
      :alt: Earthquake Catalog con los sismos de los alrededores de Hualien, en Taiwán

   **Entrada**: **Data** (opcional), una tabla con un sismo por fila.

   **Salida**: **Catalog**, una fila por sismo, por orden de fecha: fecha y hora (UTC),
   latitud, longitud, profundidad, magnitud y su tipo, tipo de suceso, lugar e
   identificador. La tabla recuerda su receta: de dónde viene, la zona, el periodo observado
   y lo que le hagan los widgets siguientes.

   **De un servicio**

   Elige el servicio, el periodo, la magnitud mínima y la zona, y pulsa **Descargar**. No se
   pide nada a la red hasta que lo pulsas.

   - La zona es todo el mundo, un rectángulo o un círculo. Con **Dibujar en el mapa** se
     arrastra; puede cruzar el meridiano 180 (Fiyi, por ejemplo).
   - El widget pregunta cuántos sismos hay, parte el periodo para no pasar del límite del
     servicio y espera entre peticiones. Hasta 500.000 sismos.
   - **Parar** conserva lo que había llegado; si pulsas Descargar otra vez, sigue desde ahí.
     Si el servicio se cae, igual.
   - Lo descargado se guarda en el disco, y de ahí se lee al volver a abrir el workflow. Lo
     que tiene más de 90 días se renueva al descargar; **Descargar otra vez** lo renueva
     todo, porque los servicios corrigen los sismos pasados.

   .. list-table::
      :header-rows: 1
      :widths: 14 86

      * - Servicio
        - Para qué
      * - USGS
        - Mundial. La mejor opción general; completo desde M 4,5 aproximadamente, y mucho
          menos en Estados Unidos.
      * - EMSC
        - Mundial, con muchos sismos pequeños de Europa y el Mediterráneo desde 1998. Mezcla
          magnitudes de muchas redes.
      * - INGV
        - Italia, con mucho detalle, desde 1985.
      * - ISC
        - Mundial, revisado a mano, con unos dos años de retraso.
      * - GEOFON
        - Mundial, automático y rápido; solo sismos moderados y grandes.
      * - SCEDC
        - Sur de California desde 1932, hasta magnitudes muy pequeñas.

   Cita el servicio que uses: el widget dice cómo.

   **De tus datos**

   Conecta una tabla o abre un fichero (CSV, Excel, Orange). Las columnas se reconocen por su
   nombre, en inglés o en español; revísalas y corrige lo que esté mal. Se entienden la coma
   decimal, las longitudes de 0 a 360 y las fechas en muchos formatos. Si una fecha se puede
   leer de dos maneras (01/02/2013), el widget dice cuál ha elegido. Si la latitud y la
   longitud están intercambiadas, se para y te avisa.

   Las filas sin fecha o sin posición válidas quedan fuera, y dice cuántas. Un sismo sin
   magnitud se queda, con la magnitud en blanco.

   **España (IGN) y Chile (CSN)** no tienen un servicio público de este tipo, así que se
   importan:

   - *España*: busca en el `catálogo del Instituto Geográfico Nacional
     <https://www.ign.es/web/ign/portal/sis-catalogo-terremotos>`_, descárgalo como CSV y
     abre aquí el fichero. Su licencia es compatible con CC BY 4.0: cita al IGN.
   - *Chile*: el Centro Sismológico Nacional publica `sus condiciones de uso
     <https://www.sismologia.cl/accesos/uso-de-datos.html>`_, que permiten el uso académico y
     de divulgación citando «Centro Sismológico Nacional de la Universidad de Chile»;
     cualquier otro uso exige permiso escrito. Este add-on no lee sus páginas web: pídeles el
     catálogo, o usa USGS, que cubre Chile desde M 4,5 aproximadamente.
