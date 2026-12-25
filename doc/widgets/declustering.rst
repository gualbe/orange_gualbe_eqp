.. _declustering:

Declustering
============

.. container:: lang-en

   **Which earthquakes are independent, and which are aftershocks or foreshocks of
   others?** And what is left, does it happen at random?

   .. image:: ../images/declustering_en.png
      :alt: Declustering: cumulative number, magnitudes, map and nearest-neighbour distances

   **Input**: **Catalog**, better if it is the complete one of :ref:`catalog quality`.

   **Outputs**: **Mainshocks**, the independent ones, and **Catalog with Clusters**, all of
   them with their cluster, its size, their role (single, mainshock, foreshock or
   aftershock) and whether they are independent.

   .. warning::

      **This separation uses the future.** An earthquake is called a foreshock because a
      larger one came *later*. If you compute indicators from this output and use them to
      forecast, the past already knows the answer, and the forecast will look better than it
      is. To forecast, use the complete catalogue in :ref:`seismic features`, or tick
      **Decide each one only with the past**: it only removes the aftershocks of earlier
      earthquakes, and what was decided about one does not change with what happens later.
      The catalogue remembers which of the two was used, and Seismic Features warns you, also if
      you filter the mainshocks yourself from **Catalog with Clusters**.

   **Nearest neighbour** [ZB]_ [BP]_

   For each earthquake j it looks for the earlier one i with the smallest

      η = t · r^d · 10^(−b·mᵢ)

   where t is the time between them in years, r the distance in kilometres, b that of
   Gutenberg-Richter and d the fractal dimension of the epicentres. A small η is hard to
   explain by chance. In most regions log η has two humps: the clustered ones (orange) and
   the background (blue). **Automatic threshold** puts the limit where both are equally
   likely; you can also drag the red line. The lower chart splits η into its time part and
   its space part. A catalogue of 50,000 earthquakes takes about 5 seconds, and longer with a
   fractal dimension below 1.

   If there are not two humps (Ashman's D below 2), the threshold is the one that would
   remove 1 % of the earthquakes if they were random, and the widget says so.

   **Gardner-Knopoff windows** [GK]_

   Each earthquake, from the largest to the smallest, takes with it those that fall inside
   its window of kilometres and days, larger the larger its magnitude. **Looking back** is the part of
   the window that is also searched before it, for foreshocks. There are three sets of
   windows: the original ones, those of Uhrhammer and those of Grünthal [VS]_. It is simple and
   well known, and removes much more than the other method.

   **Is what is left random?** Without aftershocks, the usual hypothesis is a Poisson
   process: constant rate, no memory. Two tests [LS]_ are made: the number of earthquakes per
   interval (chi-square) and their dates (Kolmogorov-Smirnov), with Bonferroni's
   correction. A small p says that it is *not* Poisson; a large one does not prove that it
   is.

   There is no true separation to compare with: two methods may disagree a lot, and that
   difference is part of the uncertainty.

.. container:: lang-es

   **¿Qué sismos son independientes, y cuáles son réplicas o precursores de otros?** Y lo
   que queda, ¿ocurre al azar?

   .. image:: ../images/declustering_es.png
      :alt: Declustering: número acumulado, magnitudes, mapa y distancias al vecino más próximo

   **Entrada**: **Catalog**, mejor si es el completo de :ref:`catalog quality`.

   **Salidas**: **Mainshocks**, los independientes, y **Catalog with Clusters**, todos con su
   grupo, el tamaño del grupo, su papel (suelto, principal, precursor o réplica) y si son
   independientes.

   .. warning::

      **Esta separación usa el futuro.** Un sismo se llama precursor porque *después* vino
      otro mayor. Si calculas indicadores con esta salida y pronosticas con ellos, el pasado
      ya sabe la respuesta, y el pronóstico parecerá mejor de lo que es. Para pronosticar,
      usa el catálogo completo en :ref:`seismic features`, o marca **Decidir cada uno solo
      con el pasado**: solo quita las réplicas de sismos anteriores, y lo decidido sobre uno
      no cambia con lo que ocurra después. El catálogo recuerda cuál de las dos se usó, y
      Seismic Features te avisa, también si filtras tú los principales desde **Catalog with
      Clusters**.

   **Vecino más próximo** [ZB]_ [BP]_

   Para cada sismo j se busca el anterior i con el menor

      η = t · r^d · 10^(−b·mᵢ)

   donde t es el tiempo entre los dos en años, r la distancia en kilómetros, b el de
   Gutenberg-Richter y d la dimensión fractal de los epicentros. Un η pequeño cuesta
   explicarlo por azar. En casi todas las regiones log η tiene dos jorobas: los agrupados
   (naranja) y el fondo (azul). El **umbral automático** pone el límite donde los dos son
   igual de probables; también puedes arrastrar la línea roja. El gráfico de abajo separa η
   en su parte de tiempo y su parte de espacio. Un catálogo de 50.000 sismos tarda unos 5
   segundos, y más con una dimensión fractal menor que 1.

   Si no hay dos jorobas (D de Ashman menor que 2), el umbral es el que quitaría el 1 % de
   los sismos si fueran al azar, y el widget lo dice.

   **Ventanas de Gardner-Knopoff** [GK]_

   Cada sismo, del mayor al menor, se lleva a los que caen dentro de su ventana de
   kilómetros y días, más amplia cuanto mayor es su magnitud. **Hacia atrás** es la parte de
   la ventana que se mira también antes de él, para buscar precursores. Hay tres juegos de
   ventanas: las originales, las de Uhrhammer y las de Grünthal [VS]_. Es sencillo y muy
   conocido, y quita mucho más que el otro método.

   **¿Lo que queda es azar?** Sin réplicas, la hipótesis habitual es un proceso de Poisson:
   tasa constante y sin memoria. Se hacen dos pruebas [LS]_: el número de sismos por
   intervalo (ji cuadrado) y sus fechas (Kolmogorov-Smirnov), con la corrección de
   Bonferroni. Una p pequeña dice que *no* es Poisson; una grande no demuestra que lo sea.

   No hay una separación verdadera con la que comparar: dos métodos pueden discrepar mucho,
   y esa diferencia es parte de la incertidumbre.

References / Referencias
------------------------

.. [GK] Gardner, J. K., Knopoff, L. (1974). Is the sequence of earthquakes in Southern California, with aftershocks removed, Poissonian? *BSSA* 64, 1363-1367.
.. [BP] Baiesi, M., Paczuski, M. (2004). Scale-free networks of earthquakes and aftershocks. *Phys. Rev. E* 69, 066106.
.. [ZB] Zaliapin, I., Ben-Zion, Y. (2013). Earthquake clusters in southern California I: Identification and stability. *JGR Solid Earth* 118, 2847-2864. Zaliapin, I. et al. (2008). Clustering analysis of seismicity and aftershock identification. *Phys. Rev. Lett.* 101, 018501.
.. [VS] van Stiphout, T., Zhuang, J., Marsan, D. (2012). Seismicity declustering. *CORSSA*, doi:10.5078/corssa-52382934. Uhrhammer, R. A. (1986). Characteristics of northern and central California seismicity. *Earthquake Notes* 57, 21.
.. [LS] Luen, B., Stark, P. B. (2012). Poisson tests of declustered catalogues. *Geophys. J. Int.* 189, 691-700. Brown, L. D., Zhao, L. H. (2002). A test for the Poisson distribution. *Sankhyā A* 64, 611-625.
