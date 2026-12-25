.. _seismic features:

Seismic Features
================

.. container:: lang-en

   **From a catalogue to a table to learn from**: what was known at each moment, and
   whether a large earthquake followed.

   .. image:: ../images/seismicfeatures_en.png
      :alt: Seismic Features: an indicator over time, its values before a Yes and a No, and the map

   **Input**: **Catalog**, better if it is the complete one of :ref:`catalog quality`.

   **Outputs**

   - **Features**: the rows whose answer is already known, with the class. It is the one to
     train and test models with.
   - **Current Situation**: the rows whose term has not finished. Nobody knows the answer, so
     the class is missing. It is the one to forecast with.

   This is an estimate of probabilities for a zone and a term, for research and teaching.
   Nobody can predict the place, date and magnitude of an earthquake, and this is not a
   warning system.

   **What to forecast**: will there be an earthquake of **magnitude** M or more, in the
   **zone**, in the next N **days**? The zone may be the whole catalogue or a circle that you
   draw on the map; the indicators are always computed with the whole catalogue. If almost
   every row has the same answer, the widget tells you: with so few cases of the other one
   there is nothing to learn from. It also warns if part of the circle is outside the zone of the
   catalogue, or of what was chosen in Catalog Explorer: earthquakes there are missing, and some
   No would be false.

   **Rows**: one per earthquake, or one every so many days. With one per earthquake, the
   active periods have many more rows, and very alike; with a fixed interval, all periods
   count the same. **To forecast, use a fixed interval**: now is any moment, not just after an
   earthquake.

   If the catalogue has stretches that were not observed, each one goes on its own: no window, term
   or row crosses from one to another.

   **Earthquakes that count**: those from the **reference magnitude** up. *From the
   completeness* takes that of Catalog Quality; if the catalogue has not been through it, it
   is estimated by maximum curvature. The **window** is the number of earthquakes that each
   indicator looks at. With fewer than 50, b is mostly noise.

   **No row looks at the future.** Each one only sees the earthquakes up to its date, that
   one included, and all the indicators use the same window. What cannot be computed is
   missing, never zero: for example, x5 without enough history, or c with a single interval.

   **The indicators**

   .. list-table::
      :header-rows: 1
      :widths: 20 80

      * - Column
        - What it is
      * - **b**
        - Slope of Gutenberg-Richter: few or many small earthquakes per large one. By maximum likelihood, corrected for rounding, or by least squares. [AKI65]_ [PA]_
      * - **a**
        - log₁₀ n + b·Mref: logarithm of the earthquakes of M ≥ 0 that the window implies. [PA]_
      * - **eta** (η)
        - Σ(log₁₀ Nᵢ − (a − b·Mᵢ))² / (n − 1): how far the window is from the line. [PA]_
      * - **dM** (ΔM)
        - Largest magnitude observed minus the expected one, a/b. [PA]_
      * - **sigma b**
        - Standard error of b (only with maximum likelihood). [SB82]_
      * - **T**
        - Days from the first earthquake of the window until the row. [PA]_
      * - **Mean magnitude**
        - Mean magnitude of the window. [PA]_
      * - **log dE1/2** (dE½)
        - log₁₀(Σ√E / T), with E = 10^(11.8 + 1.5·M) ergs. In logarithm, because it spans many orders of magnitude. [PA]_
      * - **mu** (μ)
        - Mean days between characteristic earthquakes of the window. It takes two. [PA]_
      * - **c**
        - Standard deviation of those intervals divided by μ: near 0, regular; near 1, random. It takes three. [PA]_
      * - **x1 … x5**
        - Change of b over the last 4 earthquakes, the 4 before, and so on up to 20. [RE]_
      * - **x6**
        - Largest magnitude in the last 7 days. [RE]_
      * - **x7**
        - 10^(−b·(Mtarget − Mref)): probability, by Gutenberg-Richter, that an earthquake reaches the target. [RE]_
      * - **Events 7 … 365 d**
        - Earthquakes in the last 7, 30, 90 and 365 days.
      * - **Max magnitude 30 d**
        - Largest magnitude in the last 30 days.
      * - **beta** (β)
        - Rate of the last 30 days against that of the year, in standard deviations. Above 2, unusual activity. [MR]_
      * - **Days since target**
        - Days since the last earthquake of the target magnitude in the zone.
      * - **Last magnitude**
        - That of the last earthquake.
      * - **Spread, Mean depth**
        - Typical distance to the centre of the window, and its mean depth, in km.

   The reference magnitude and the rounding are the same for all the rows. *From the
   completeness* is decided with the whole catalogue: it is a property of the network, but
   if you want to be strict, set it by hand from an earlier period.

   **The chart** shows any indicator over time, with the moments in which the answer was Yes
   in orange. Below, its values before a Yes and before a No: if both shapes are alike, that
   indicator alone says little. The green line is the value now.

   **How to test a model.** Do not use random cross-validation: neighbouring rows are
   almost the same, and a model that memorises would look excellent. Train with the past,
   test with the future, and leave as many days free in between as the term lasts: the
   class of the last training rows depends on what happens in those days.
   :ref:`forecast evaluation` does all that, and compares with the references.

.. container:: lang-es

   **De un catálogo a una tabla para aprender**: lo que se sabía en cada momento, y si
   después vino un sismo grande.

   .. image:: ../images/seismicfeatures_es.png
      :alt: Seismic Features: un indicador en el tiempo, sus valores antes de un sí y de un no, y el mapa

   **Entrada**: **Catalog**, mejor si es el completo de :ref:`catalog quality`.

   **Salidas**

   - **Features**: las filas cuya respuesta ya se sabe, con la clase. Es la que sirve para
     entrenar y probar modelos.
   - **Current Situation**: las filas cuyo plazo no ha terminado. Nadie sabe la respuesta, así
     que la clase falta. Es la que sirve para pronosticar.

   Esto estima probabilidades para una zona y un plazo, para investigar y enseñar. Nadie sabe
   predecir el lugar, la fecha y la magnitud de un terremoto, y esto no es un sistema de
   alerta.

   **Qué se pronostica**: ¿habrá un sismo de **magnitud** M o mayor, en la **zona**, en los
   próximos N **días**? La zona puede ser todo el catálogo o un círculo que dibujes en el
   mapa; los indicadores se calculan siempre con todo el catálogo. Si casi todas las filas
   tienen la misma respuesta, el widget te lo dice: con tan pocos casos de la otra no hay de
   qué aprender. También avisa si parte del círculo queda fuera de la zona del catálogo, o de lo
   elegido en Catalog Explorer: faltan los sismos de ahí, y algún No sería falso.

   **Filas**: una por sismo, o una cada tantos días. Con una por sismo, las épocas activas
   tienen muchas más filas, y muy parecidas; con un intervalo fijo, todas las épocas cuentan
   igual. **Para pronosticar, usa un intervalo fijo**: ahora es un momento cualquiera, no justo
   después de un sismo.

   Si el catálogo tiene tramos sin observar, cada uno va por su cuenta: ninguna ventana, plazo ni
   fila cruza de uno a otro.

   **Sismos que cuentan**: desde la **magnitud de referencia**. *Según la completitud* toma
   la de Catalog Quality; si el catálogo no ha pasado por él, se estima por curvatura máxima.
   La **ventana** es el número de sismos que mira cada indicador. Con menos de 50, b es sobre
   todo ruido.

   **Ninguna fila mira al futuro.** Cada una solo ve los sismos hasta su fecha, con ese
   incluido, y todos los indicadores usan la misma ventana. Lo que no se puede calcular falta,
   nunca es cero: por ejemplo, x5 sin bastante historia, o c con un solo intervalo.

   **Los indicadores**

   .. list-table::
      :header-rows: 1
      :widths: 20 80

      * - Columna
        - Qué es
      * - **b**
        - Pendiente de Gutenberg-Richter: pocos o muchos sismos pequeños por cada grande. Por máxima verosimilitud, con la corrección del redondeo, o por mínimos cuadrados. [AKI65]_ [PA]_
      * - **a**
        - log₁₀ n + b·Mref: logaritmo de los sismos de M ≥ 0 que corresponden a la ventana. [PA]_
      * - **eta** (η)
        - Σ(log₁₀ Nᵢ − (a − b·Mᵢ))² / (n − 1): cuánto se aparta la ventana de la recta. [PA]_
      * - **dM** (ΔM)
        - Mayor magnitud observada menos la esperada, a/b. [PA]_
      * - **sigma b**
        - Error típico de b (solo con máxima verosimilitud). [SB82]_
      * - **T**
        - Días desde el primer sismo de la ventana hasta la fila. [PA]_
      * - **Mean magnitude**
        - Magnitud media de la ventana. [PA]_
      * - **log dE1/2** (dE½)
        - log₁₀(Σ√E / T), con E = 10^(11,8 + 1,5·M) ergios. En logaritmo, porque abarca muchos órdenes de magnitud. [PA]_
      * - **mu** (μ)
        - Media de días entre los sismos característicos de la ventana. Hacen falta dos. [PA]_
      * - **c**
        - Desviación típica de esos intervalos dividida entre μ: cerca de 0, regulares; cerca de 1, al azar. Hacen falta tres. [PA]_
      * - **x1 … x5**
        - Cambio de b en los 4 últimos sismos, en los 4 anteriores, y así hasta 20. [RE]_
      * - **x6**
        - Mayor magnitud en los últimos 7 días. [RE]_
      * - **x7**
        - 10^(−b·(Mobjetivo − Mref)): probabilidad, según Gutenberg-Richter, de que un sismo llegue al objetivo. [RE]_
      * - **Events 7 … 365 d**
        - Sismos en los últimos 7, 30, 90 y 365 días.
      * - **Max magnitude 30 d**
        - Mayor magnitud en los últimos 30 días.
      * - **beta** (β)
        - Tasa de los últimos 30 días frente a la del año, en desviaciones típicas. Por encima de 2, actividad poco común. [MR]_
      * - **Days since target**
        - Días desde el último sismo de la magnitud objetivo en la zona.
      * - **Last magnitude**
        - La del último sismo.
      * - **Spread, Mean depth**
        - Distancia típica al centro de la ventana y su profundidad media, en km.

   La magnitud de referencia y el redondeo son los mismos en todas las filas. *Según la
   completitud* se decide con todo el catálogo: es una propiedad de la red, pero si quieres
   ser estricto, ponla a mano a partir de una época anterior.

   **El gráfico** enseña cualquier indicador en el tiempo, con los momentos en que la
   respuesta fue sí en naranja. Abajo, sus valores antes de un sí y antes de un no: si las
   dos formas se parecen, ese indicador solo dice poco. La línea verde es el valor de ahora.

   **Cómo probar un modelo.** No uses la validación cruzada al azar: las filas vecinas son
   casi iguales, y un modelo que memorice parecería excelente. Entrena con el pasado, prueba
   con el futuro y deja libres en medio tantos días como dura el plazo: la clase de las
   últimas filas de entrenamiento depende de lo que pase en esos días.
   :ref:`forecast evaluation` hace todo eso, y compara con las referencias.

References / Referencias
------------------------

.. [AKI65] Aki, K. (1965). Maximum likelihood estimate of b in the formula log N = a − bM and its confidence limits. *Bull. Earthq. Res. Inst.* 43, 237-239. With the correction for rounding of Tinti and Mulargia (1987), *BSSA* 77, 2125-2134.
.. [SB82] Shi, Y., Bolt, B. A. (1982). The standard error of the magnitude-frequency b value. *BSSA* 72, 1677-1687.
.. [PA] Panakkat, A., Adeli, H. (2007). Neural network models for earthquake magnitude prediction using multiple seismicity indicators. *Int. J. Neural Syst.* 17, 13-33.
.. [RE] Reyes, J., Morales-Esteban, A., Martínez-Álvarez, F. (2013). Neural networks to predict earthquakes in Chile. *Appl. Soft Comput.* 13, 1314-1328. Martínez-Álvarez, F. et al. (2013). Determining the best set of seismicity indicators to predict earthquakes. *Knowl.-Based Syst.* 50, 198-210. Asim, K. M. et al. (2018). Earthquake prediction model using support vector regressor and hybrid neural networks. *PLOS ONE* 13, e0199004.
.. [MR] Matthews, M. V., Reasenberg, P. A. (1988). Statistical methods for investigating quiescence and other temporal seismicity patterns. *PAGEOPH* 126, 357-372.
