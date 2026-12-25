orange_gualbe_eqp
=================

.. container:: lang-en

   **Earthquake Prediction** add-on for Orange Data Mining: from a seismic catalogue to a
   table to learn from, checking on the way everything that usually goes wrong.

   1. :ref:`earthquake catalog` downloads the catalogue from a public service, or reads
      yours.
   2. :ref:`catalog explorer` shows it on a map and in time.
   3. :ref:`catalog quality` removes what is not needed and finds out from which magnitude
      it is complete.
   4. :ref:`declustering` separates aftershocks and foreshocks, to study the catalogue.
   5. :ref:`seismic features` computes the indicators of each moment, without looking at the
      future, and whether a large earthquake followed.

   **What this is, and what it is not.** Nobody can predict the place, date and magnitude
   of an earthquake. What can be estimated is the *probability* of exceeding a magnitude in
   a zone and a term, and that is what these data are for. It is a tool for research and
   teaching, not a warning system: for your safety, follow your civil protection
   authorities.

   Every widget has a language selector (English / Español) in its status bar; this help
   follows it, and also has its own buttons at the top of each page.

   To start with a ready-made case, open **Help → Example Workflows** in the menu of
   Orange: the example of this add-on starts with “Earthquake Prediction”.

.. container:: lang-es

   Add-on **Earthquake Prediction** para Orange Data Mining: de un catálogo sísmico a una
   tabla de la que aprender, revisando por el camino todo lo que suele salir mal.

   1. :ref:`earthquake catalog` descarga el catálogo de un servicio público, o lee el tuyo.
   2. :ref:`catalog explorer` lo enseña en un mapa y en el tiempo.
   3. :ref:`catalog quality` quita lo que sobra y averigua desde qué magnitud es completo.
   4. :ref:`declustering` separa réplicas y precursores, para estudiar el catálogo.
   5. :ref:`seismic features` calcula los indicadores de cada momento, sin mirar al futuro, y
      si después vino un sismo grande.

   **Qué es esto y qué no es.** Nadie sabe predecir el lugar, la fecha y la magnitud de un
   terremoto. Lo que se puede estimar es la *probabilidad* de superar una magnitud en una
   zona y un plazo, y para eso son estos datos. Es una herramienta para investigar y enseñar,
   no un sistema de alerta: para tu seguridad, sigue a protección civil.

   Cada widget tiene un selector de idioma (English / Español) en su barra de estado; esta
   ayuda lo sigue, y además tiene sus propios botones arriba de cada página.

   Para empezar con un caso resuelto, abre **Help → Example Workflows** en el menú de Orange:
   el ejemplo de este add-on empieza por «Earthquake Prediction».

.. toctree::
   :maxdepth: 1
   :caption: Widgets

   widgets/earthquakecatalog
   widgets/catalogexplorer
   widgets/catalogquality
   widgets/declustering
   widgets/seismicfeatures

.. toctree::
   :maxdepth: 1
   :caption: About / Acerca de

   licencia
