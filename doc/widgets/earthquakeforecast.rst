.. _earthquake forecast:

Earthquake Forecast
===================

.. container:: lang-en

   **The probability for the term that begins when the data end**, next to what is needed to know
   what it is worth.

   .. image:: ../images/earthquakeforecast_en.png
      :alt: Earthquake Forecast: probability by method, and that of the model in the evaluation

   .. warning::

      A probability is not a prediction, and this is not a warning system. It is for research and
      teaching. For your safety, follow your civil protection authorities.

   **Inputs**

   - **Model**: trained with the output Features of :ref:`seismic features`. It may be a reference
     of :ref:`seismic baselines`.
   - **Current Situation**: the other output of Seismic Features. The most recent row is used.
   - **Evaluation Results**: optional, from :ref:`forecast evaluation`.

   **Output**: **Forecast**, a table with the probability of each method, the dates and the
   magnitude.

   **What it shows**

   - **The probability**, of the model and of the references. Without an evaluation, the references
     are the usual frequency and Poisson; with it, all of them.
   - **How far the data go.** The term begins there, not today. If they are more than a day old,
     and more than a tenth of the term, it warns; if the term has already ended, it says that it is
     no longer a forecast.
   - **How good it has been**: the verdict of the evaluation, and what happened in the test when
     the model gave a similar value: the tenth of the rows with the closest probability, at least
     30. If it says 20 % and an earthquake followed 40 % of the times, it falls short.
   - **Over time**, its probability in the test. In grey, when an earthquake followed. The dot is
     now.

   **It warns** if nobody has evaluated the model, if it does not improve on the references, or
   if the evaluation is of another forecast. The evaluation is matched **by name**: the Learner of
   Forecast Evaluation and this Model must come from the same widget.

   **One row every so many days, better than one per earthquake.** With one per earthquake, the
   model has only seen moments in which there had just been one, which are the most active. Now is
   almost never one of them, and it will give too much. The widget warns. ETAS and Poisson do not have
   this problem.

.. container:: lang-es

   **La probabilidad del plazo que empieza donde acaban los datos**, junto a lo que hace falta para
   saber cuánto vale.

   .. image:: ../images/earthquakeforecast_es.png
      :alt: Earthquake Forecast: probabilidad según cada método, y la del modelo en la evaluación

   .. warning::

      Una probabilidad no es una predicción, y esto no es un sistema de alerta. Es para investigar
      y enseñar. Para tu seguridad, sigue a protección civil.

   **Entradas**

   - **Model**: entrenado con la salida Features de :ref:`seismic features`. Puede ser una
     referencia de :ref:`seismic baselines`.
   - **Current Situation**: la otra salida de Seismic Features. Se usa la fila más reciente.
   - **Evaluation Results**: opcional, de :ref:`forecast evaluation`.

   **Salida**: **Forecast**, una tabla con la probabilidad de cada método, las fechas y la
   magnitud.

   **Qué enseña**

   - **La probabilidad**, del modelo y de las referencias. Sin evaluación, las referencias son la
     frecuencia habitual y Poisson; con ella, todas.
   - **Hasta cuándo llegan los datos.** El plazo empieza ahí, no hoy. Si tienen más de un día, y
     más de la décima parte del plazo, avisa; si el plazo ya terminó, dice que ya no es un
     pronóstico.
   - **Lo bueno que ha sido**: el veredicto de la evaluación, y qué pasó en la prueba cuando el
     modelo dio un valor parecido: la décima parte de las filas con la probabilidad más cercana,
     al menos 30. Si dice 20 % y vino un sismo el 40 % de las veces, se queda corto.
   - **En el tiempo**, su probabilidad en la prueba. En gris, cuando vino un sismo. El punto es
     ahora.

   **Avisa** si nadie ha evaluado el modelo, si no mejora a las referencias o si la evaluación es
   de otro pronóstico. La evaluación se empareja **por el nombre**: el Learner de Forecast
   Evaluation y este Model tienen que salir del mismo widget.

   **Mejor una fila cada tantos días que una por sismo.** Con una por sismo, el modelo solo ha
   visto momentos en los que acababa de haber uno, que son los más activos. Ahora casi nunca es uno
   de ellos, y dará de más. El widget avisa. A ETAS y a Poisson no les pasa.
