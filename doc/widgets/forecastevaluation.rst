.. _forecast evaluation:

Forecast Evaluation
===================

.. container:: lang-en

   **Does your model improve on what is already known?** It learns from the past, is tested with
   what came later, and is always compared with the references.

   .. image:: ../images/forecastevaluation_en.png
      :alt: Forecast Evaluation: verdict, table of measures, Molchan diagram and error saved

   **Inputs**

   - **Data**: the output Features of :ref:`seismic features`.
   - **Learner**: one or more models of Orange, or a reference of :ref:`seismic baselines`.
   - **Catalog**: optional. With it, ETAS is one of the references.

   **Output**: **Evaluation Results**, for :ref:`earthquake forecast` and for the widgets of
   Orange: ROC Analysis, Calibration Plot, Performance Curve…

   **Why not at random?** Two consecutive rows see almost the same past and share the
   earthquakes to come. If one is used to learn and the other to test, the model has already seen
   the answer. In the second example workflow, the same forest goes from an AUC of 0.95 at random
   to 0.62 with the future.

   **How it is tested.** The first part of the period is **only to learn**. The rest is split into
   **cuts** of equal length. For each one, the model learns from all the rows whose term had ended
   when it begins: that leaves as many days free as the term lasts. The more cuts, the more
   recent the past it learns from, and the longer it takes.

   **The references are always there**, even if nothing is connected: the usual frequency of Yes,
   Poisson, recent activity and, with the catalogue, ETAS.

   **The verdict** uses only the Brier score, the mean square error of the probabilities, and the
   difference with each reference.

   - **It improves** only if its error is smaller than that of *all* the references, each with
     95 % confidence.
   - **It is worse** if a reference beats it with that confidence.
   - **It cannot be told** in any other case. It does not mean that they are equal: it means that
     these data are not enough to decide.
   - **Too few data**: fewer than 8 blocks of time, or Yes in fewer than 3 of them.

   Rows are not independent, so the confidence does not come from their number but from **blocks
   of time** of at least two terms, 20 at most [KU]_ [IM]_, corrected because a few large
   sequences weigh a lot [HA]_. With 540 simulated series with aftershocks, in which the
   indicators had no relation to the answer, no model was said to improve. Between two equally good
   forecasts, one of them was wrongly preferred in 8 % of the series, instead of the 5 % of the
   theory: do not take a single comparison by itself as proof. And if you try many models, some will look
   better just by chance.

   **The measures**

   .. list-table::
      :header-rows: 1
      :widths: 20 80

      * - Measure
        - What it says
      * - **AUC**
        - How often it gives more probability to a Yes than to a No. 0.5 is chance. A reference that is constant in each cut can move away from 0.5, because it changes from one cut to another.
      * - **Precision**
        - Average precision: how right it is when it gives high values. Compare it with the frequency of Yes, on the left.
      * - **Brier** [BR]_
        - Mean square error of the probabilities. The smaller, the better.
      * - **R** [HK]_
        - Part of the Yes that it announces, minus part of the No that it announces. 0 is chance.
      * - **Gain** [AK]_
        - How many times more frequent the Yes are when it announces them.

   For R and the gain, “to announce” is to give more probability than the frequency of Yes in the
   training of that cut: nothing is chosen by looking at the test. Below each measure is its 95 %
   interval, by resampling blocks.

   **Molchan diagram** [MO]_: if it announces a part of the time, how many Yes it misses. The
   diagonal is chance; the lower, the better. It counts time and not rows, so that active periods
   do not weigh more.

   **Error saved**: what each reference has got wrong more than the model, added up over time. If
   all the advantage comes from a single step, it comes from a single sequence. The vertical lines are the
   cuts. Click a row of the table to see that method.

.. container:: lang-es

   **¿Tu modelo mejora lo que ya se sabe?** Aprende del pasado, se prueba con lo que vino después
   y se compara siempre con las referencias.

   .. image:: ../images/forecastevaluation_es.png
      :alt: Forecast Evaluation: veredicto, tabla de medidas, diagrama de Molchan y error ahorrado

   **Entradas**

   - **Data**: la salida Features de :ref:`seismic features`.
   - **Learner**: uno o más modelos de Orange, o una referencia de :ref:`seismic baselines`.
   - **Catalog**: opcional. Con él, ETAS es una de las referencias.

   **Salida**: **Evaluation Results**, para :ref:`earthquake forecast` y para los widgets de
   Orange: ROC Analysis, Calibration Plot, Performance Curve…

   **¿Por qué no al azar?** Dos filas seguidas ven casi el mismo pasado y comparten los sismos por
   venir. Si una se usa para aprender y la otra para probar, el modelo ya ha visto la respuesta.
   En el segundo workflow de ejemplo, el mismo bosque pasa de un AUC de 0,95 al azar a 0,62 con
   el futuro.

   **Cómo se prueba.** La primera parte del periodo es **solo para aprender**. El resto se divide
   en **cortes** de igual duración. En cada uno, el modelo aprende de todas las filas cuyo plazo
   había terminado cuando empieza: así quedan libres tantos días como dura el plazo. Con más
   cortes aprende de un pasado más reciente, y tarda más.

   **Las referencias salen siempre**, aunque no conectes nada: la frecuencia habitual de Sí,
   Poisson, la actividad reciente y, con el catálogo, ETAS.

   **El veredicto** usa solo el Brier, el error cuadrático medio de las probabilidades, y la
   diferencia con cada referencia.

   - **Mejora** solo si su error es menor que el de *todas* las referencias, cada una con una
     confianza del 95 %.
   - **Es peor** si una referencia le gana con esa confianza.
   - **No se sabe** en cualquier otro caso. No quiere decir que sean iguales: quiere decir que
     estos datos no bastan para decidirlo.
   - **Pocos datos**: menos de 8 bloques de tiempo, o Sí en menos de 3 de ellos.

   Las filas no son independientes, así que la confianza no sale de cuántas hay, sino de **bloques
   de tiempo** de al menos dos plazos, 20 como mucho [KU]_ [IM]_, con una corrección porque unas
   pocas secuencias grandes pesan mucho [HA]_. Con 540 series simuladas con réplicas, en las que
   los indicadores no tenían relación con la respuesta, no se dijo de ningún modelo que mejorase.
   Entre dos pronósticos igual de buenos, se prefirió a uno por error en el 8 % de las series, y
   no en el 5 % de la teoría: no tomes una sola comparación como prueba. Y si pruebas muchos
   modelos, alguno parecerá mejor solo por azar.

   **Las medidas**

   .. list-table::
      :header-rows: 1
      :widths: 20 80

      * - Medida
        - Qué dice
      * - **AUC**
        - Cuántas veces da más probabilidad a un Sí que a un No. 0,5 es el azar. Una referencia constante en cada corte puede apartarse de 0,5, porque cambia de un corte a otro.
      * - **Precisión**
        - Precisión media: cuánto acierta cuando da valores altos. Compárala con la frecuencia de Sí, a la izquierda.
      * - **Brier** [BR]_
        - Error cuadrático medio de las probabilidades. Cuanto menor, mejor.
      * - **R** [HK]_
        - Parte de los Sí que anuncia menos parte de los No que anuncia. 0 es el azar.
      * - **Ganancia** [AK]_
        - Cuántas veces más frecuentes son los Sí cuando los anuncia.

   En la R y la ganancia, «anunciar» es dar más probabilidad que la frecuencia de Sí en el
   entrenamiento de ese corte: nada se elige mirando la prueba. Bajo cada medida está su
   intervalo del 95 %, remuestreando bloques.

   **Diagrama de Molchan** [MO]_: si anuncia una parte del tiempo, cuántos Sí se le escapan. La
   diagonal es el azar; cuanto más abajo, mejor. Cuenta tiempo y no filas, para que las épocas
   activas no pesen más.

   **Error ahorrado**: lo que cada referencia ha fallado de más que el modelo, sumado en el
   tiempo. Si toda la ventaja viene de un solo escalón, viene de una sola secuencia. Las líneas
   verticales son los cortes. Pulsa una fila de la tabla para ver ese método.

References / Referencias
------------------------

.. [BR] Brier, G. W. (1950). Verification of forecasts expressed in terms of probability. *Mon. Weather Rev.* 78, 1-3.
.. [HK] Hanssen, A. W., Kuipers, W. J. A. (1965). On the relationship between the frequency of rain and various meteorological parameters. *Meded. Verh.* 81, KNMI.
.. [AK] Aki, K. (1981). A probabilistic synthesis of precursory phenomena. In *Earthquake Prediction*, AGU, 566-574.
.. [MO] Molchan, G. M. (1991). Structure of optimal strategies in earthquake prediction. *Tectonophysics* 193, 267-276. Zechar, J. D., Jordan, T. H. (2008). Testing alarm-based earthquake predictions. *Geophys. J. Int.* 172, 715-724.
.. [KU] Künsch, H. R. (1989). The jackknife and the bootstrap for general stationary observations. *Ann. Stat.* 17, 1217-1241.
.. [IM] Ibragimov, R., Müller, U. K. (2010). t-statistic based correlation and heterogeneity robust inference. *J. Bus. Econ. Stat.* 28, 453-468.
.. [HA] Hall, P. (1992). On the removal of skewness by transformation. *J. R. Stat. Soc. B* 54, 221-228.
