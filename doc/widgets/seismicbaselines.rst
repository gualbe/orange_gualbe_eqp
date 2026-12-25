.. _seismic baselines:

Seismic Baselines
=================

.. container:: lang-en

   **What seismology already knows, as models of Orange.** Earthquakes cluster by themselves: a
   model that only says “more probable after a large one” is right many times without having
   discovered anything. These are the models to compare yours with.

   .. image:: ../images/seismicbaselines_en.png
      :alt: Seismic Baselines: the parameters of ETAS and its probability over time

   **Inputs**

   - **Data**: the output Features of :ref:`seismic features`.
   - **Catalog**: the same catalogue those rows came from. ETAS needs it.

   **Outputs**: **Learner**, for :ref:`forecast evaluation` or Test and Score, and **Model**, for
   :ref:`earthquake forecast`.

   **The three references**

   .. list-table::
      :header-rows: 1
      :widths: 20 45 35

      * - Reference
        - What it does
        - Without the catalogue
      * - **Poisson** [CO]_
        - Constant rate λ of earthquakes from the reference magnitude, taken to the target one with Gutenberg-Richter: P = 1 − exp(−λ · 10^(−b·(M − Mref)) · days).
        - The part of the training rows with Yes.
      * - **Recent activity** [RJ]_
        - Logistic regression with one number: the largest magnitude of the last days. If there was no earthquake, one step below the reference magnitude.
        - It takes the columns x6 (7 days) or Max magnitude 30 d (30 days). With other days it asks for the catalogue.
      * - **ETAS** [OG]_
        - Every earthquake can have aftershocks, and these theirs.
        - It says that it needs it.

   Each one is fitted with the training rows and the earthquakes before the last of them. For each
   row it uses only those that happened until its date. With fewer than 10 earthquakes in the zone
   (50 for ETAS) there is no model, and the widget says so.

   **ETAS.** Its rate of earthquakes at time t is

      λ(t) = μ + Σ k · 10^(α·(mᵢ − Mref)) / (t − tᵢ + c)^p

   with a sum over the previous earthquakes. μ is the background; α, how much more large
   earthquakes trigger; c and p, how their aftershocks fade (Omori-Utsu [UT]_). It is fitted by
   maximum likelihood. The probability is that of the process itself, counting aftershocks of
   aftershocks, and not that of its present rate.

   - *Direct aftershocks of an average earthquake* counts all its aftershocks, however long they
     take. When p is close to 1 that sum is slow to converge and very uncertain. With p ≤ 1, or α ≥
     b, it has no limit, and the widget says so. The probability is still valid: it only counts
     those that fall within the term.
   - If it is not better than a constant rate, it says that no aftershocks can be told apart from
     chance.
   - If it does not converge, or a parameter goes to its limit, **it says so and gives no model**.
     It usually happens with few earthquakes or with swarms, which are not aftershock sequences.

   It is the ETAS of time: it does not know where the earthquakes are. If the zone is a circle, it
   only looks at those inside it. In the first hours after a large earthquake catalogues miss the
   small ones, and there it falls short.

   **The chart** shows the probability it gives to each row. These are the rows it learned from:
   they do not say how good it is.

.. container:: lang-es

   **Lo que la sismología ya sabe, como modelos de Orange.** Los terremotos se agrupan solos: un
   modelo que solo diga «más probable después de uno grande» acierta muchas veces sin haber
   descubierto nada. Estos son los modelos con los que comparar el tuyo.

   .. image:: ../images/seismicbaselines_es.png
      :alt: Seismic Baselines: los parámetros de ETAS y su probabilidad en el tiempo

   **Entradas**

   - **Data**: la salida Features de :ref:`seismic features`.
   - **Catalog**: el mismo catálogo del que salieron esas filas. ETAS lo necesita.

   **Salidas**: **Learner**, para :ref:`forecast evaluation` o Test and Score, y **Model**, para
   :ref:`earthquake forecast`.

   **Las tres referencias**

   .. list-table::
      :header-rows: 1
      :widths: 20 45 35

      * - Referencia
        - Qué hace
        - Sin el catálogo
      * - **Poisson** [CO]_
        - Tasa constante λ de sismos desde la magnitud de referencia, llevada a la objetivo con Gutenberg-Richter: P = 1 − exp(−λ · 10^(−b·(M − Mref)) · días).
        - La parte de las filas de entrenamiento con Sí.
      * - **Actividad reciente** [RJ]_
        - Regresión logística con un número: la mayor magnitud de los últimos días. Si no hubo ningún sismo, un paso por debajo de la magnitud de referencia.
        - Toma las columnas x6 (7 días) o Max magnitude 30 d (30 días). Con otros días pide el catálogo.
      * - **ETAS** [OG]_
        - Cada sismo puede tener réplicas, y estas las suyas.
        - Dice que lo necesita.

   Cada una se ajusta con las filas de entrenamiento y con los sismos anteriores a la última de
   ellas. Para cada fila usa solo los ocurridos hasta su fecha. Con menos de 10 sismos en la zona
   (50 para ETAS) no hay modelo, y el widget lo dice.

   **ETAS.** Su tasa de sismos en el instante t es

      λ(t) = μ + Σ k · 10^(α·(mᵢ − Mref)) / (t − tᵢ + c)^p

   con una suma sobre los sismos anteriores. μ es el fondo; α, cuánto más desencadenan los
   grandes; c y p, cómo se apagan sus réplicas (Omori-Utsu [UT]_). Se ajusta por máxima
   verosimilitud. La probabilidad es la del propio proceso, contando las réplicas de las
   réplicas, y no la de su tasa de ahora.

   - *Réplicas directas de un sismo medio* cuenta todas las suyas, tarden lo que tarden. Cuando p
     está cerca de 1, esa suma converge despacio y es muy incierta. Con p ≤ 1, o α ≥ b, no tiene
     límite, y el widget lo dice. La probabilidad sigue valiendo: solo cuenta las que caen dentro
     del plazo.
   - Si no es mejor que una tasa constante, dice que no se distingue ninguna réplica del azar.
   - Si no converge, o un parámetro se va a su límite, **lo dice y no da ningún modelo**. Suele
     pasar con pocos sismos o con enjambres, que no son secuencias de réplicas.

   Es el ETAS del tiempo: no sabe dónde están los sismos. Si la zona es un círculo, solo mira los
   de dentro. En las primeras horas tras un sismo grande a los catálogos les faltan los pequeños,
   y ahí se queda corto.

   **El gráfico** enseña la probabilidad que da a cada fila. Son las filas de las que ha
   aprendido: no dicen lo bueno que es.

References / Referencias
------------------------

.. [CO] Cornell, C. A. (1968). Engineering seismic risk analysis. *BSSA* 58, 1583-1606.
.. [RJ] Reasenberg, P. A., Jones, L. M. (1989). Earthquake hazard after a mainshock in California. *Science* 243, 1173-1176.
.. [OG] Ogata, Y. (1988). Statistical models for earthquake occurrences and residual analysis for point processes. *J. Am. Stat. Assoc.* 83, 9-27.
.. [UT] Utsu, T., Ogata, Y., Matsu'ura, R. S. (1995). The centenary of the Omori formula for a decay law of aftershock activity. *J. Phys. Earth* 43, 1-33.
