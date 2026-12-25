.. _catalog quality:

Catalog Quality
===============

.. container:: lang-en

   **Can this catalogue be trusted, and from which magnitude?** Small earthquakes escape
   the networks; if that is ignored, any indicator measures the network and not the Earth.

   .. image:: ../images/catalogquality_en.png
      :alt: Catalog Quality: Gutenberg-Richter law and stability of b

   **Input**: **Catalog**. **Outputs**: **Complete Catalog**, what is kept, and **Removed
   Events**, the rest, with the reason.

   **What is removed**

   - **Repeated earthquakes**: the same identifier, or two records within a few seconds and
     kilometres, which is how one earthquake looks when two networks report it. The largest
     stays. The defaults (2 s, 30 km) are strict: in a dense aftershock sequence, wider ones
     take real earthquakes.
   - **Events that are not earthquakes**: quarry blasts, explosions, landslides… according to
     what the service says.
   - **Magnitude types** that you uncheck. Mw, mb, ML… are different scales, and mixing them
     blurs b and the completeness. The widget does not convert one into another: the
     conversions depend on the region.

   **Magnitude of completeness (Mc)**, the one from which nothing is missing:

   - *Maximum curvature + 0.2*: the most common magnitude, plus a correction because this
     method falls short. Fast and stable. [WW2000]_ [WO2005]_
   - *Goodness of fit*: the lowest magnitude from which the line explains 95 % of the counts,
     or 90 % if 95 is not reached. [WW2000]_
   - *b-value stability*: the lowest from which b stops changing. It is the most cautious and
     needs many earthquakes. [CG2002]_ [WO2005]_
   - *Set by hand*.

   The ± comes from repeating the estimate with 200 random samples of the same catalogue.
   At least 50 earthquakes are needed.

   **Gutenberg-Richter law**: log₁₀ N(≥M) = a − b·M. The dots are the earthquakes of each
   magnitude or more, the bars those of each magnitude, and the line, the fit. b is
   estimated by maximum likelihood [AKI]_ with the correction for rounded magnitudes [TM]_:

      b = ln(1 + Δ / (M̄ − Mc)) / (Δ·ln 10)

   where Δ is the rounding (usually 0.1) and M̄ the mean magnitude from Mc upwards. Its
   standard error is that of Shi and Bolt [SB]_. Without the correction, b would come out
   biased. *a* belongs to the whole period, not to one year.

   *b from positive differences* [EL]_ looks only at the pairs in which an earthquake is
   larger than the previous one: it resists the moments in which the network misses small
   ones, just after a large one. If it differs much from b, the completeness changes over
   time.

   **Over time**: completeness in consecutive windows with the same number of earthquakes.
   The shaded part is the time in which the catalogue was not yet complete; **Drop the years
   before it was complete** removes it.

   **Next**: with the *Complete Catalog*, :ref:`declustering` and :ref:`seismic features`
   already know the completeness.

.. container:: lang-es

   **¿Se puede confiar en este catálogo, y desde qué magnitud?** Los sismos pequeños se les
   escapan a las redes; si no se tiene en cuenta, cualquier indicador mide la red y no la
   Tierra.

   .. image:: ../images/catalogquality_es.png
      :alt: Catalog Quality: ley de Gutenberg-Richter y estabilidad de b

   **Entrada**: **Catalog**. **Salidas**: **Complete Catalog**, lo que queda, y **Removed
   Events**, lo demás, con el motivo.

   **Qué se quita**

   - **Sismos repetidos**: el mismo identificador, o dos registros a pocos segundos y
     kilómetros, que es como se ve un sismo cuando lo dan dos redes. Se queda el mayor. Los
     valores por defecto (2 s, 30 km) son estrictos: en una secuencia densa de réplicas,
     otros más amplios se llevan sismos de verdad.
   - **Sucesos que no son terremotos**: voladuras de cantera, explosiones, deslizamientos…
     según lo que diga el servicio.
   - Los **tipos de magnitud** que desmarques. Mw, mb, ML… son escalas distintas, y
     mezclarlas desdibuja b y la completitud. El widget no convierte unas en otras: las
     conversiones dependen de la región.

   **Magnitud de completitud (Mc)**, aquella desde la que no falta ninguno:

   - *Curvatura máxima + 0,2*: la magnitud más frecuente, más una corrección porque este
     método se queda corto. Rápido y estable. [WW2000]_ [WO2005]_
   - *Bondad del ajuste*: la menor magnitud desde la que la recta explica el 95 % de los
     recuentos, o el 90 % si no se llega al 95. [WW2000]_
   - *Estabilidad de b*: la menor desde la que b deja de cambiar. Es el más prudente y
     necesita muchos sismos. [CG2002]_ [WO2005]_
   - *Elegida a mano*.

   El ± sale de repetir la estimación con 200 muestras al azar del mismo catálogo. Hacen
   falta al menos 50 sismos.

   **Ley de Gutenberg-Richter**: log₁₀ N(≥M) = a − b·M. Los puntos son los sismos de cada
   magnitud o mayores, las barras los de cada magnitud, y la recta, el ajuste. b se estima
   por máxima verosimilitud [AKI]_ con la corrección de las magnitudes redondeadas [TM]_:

      b = ln(1 + Δ / (M̄ − Mc)) / (Δ·ln 10)

   donde Δ es el redondeo (casi siempre 0,1) y M̄ la magnitud media desde Mc. Su error típico
   es el de Shi y Bolt [SB]_. Sin la corrección, b saldría sesgado. *a* es la de todo el
   periodo, no la de un año.

   *b con diferencias positivas* [EL]_ mira solo las parejas en que un sismo es mayor que el
   anterior: resiste los ratos en que la red se pierde los pequeños, justo después de uno
   grande. Si se aparta mucho de b, la completitud cambia con el tiempo.

   **En el tiempo**: la completitud en ventanas seguidas con el mismo número de sismos. La
   parte sombreada es el tiempo en que el catálogo aún no era completo; **Quitar los años en
   que no era completo** la elimina.

   **Después**: con *Complete Catalog*, :ref:`declustering` y :ref:`seismic features` ya
   conocen la completitud.

References / Referencias
------------------------

.. [AKI] Aki, K. (1965). Maximum likelihood estimate of b in the formula log N = a − bM and its confidence limits. *Bull. Earthq. Res. Inst.* 43, 237-239.
.. [TM] Tinti, S., Mulargia, F. (1987). Confidence intervals of b values for grouped magnitudes. *BSSA* 77, 2125-2134. Marzocchi, W. et al. (2020). How to be fooled searching for significant variations of the b-value. *Geophys. J. Int.* 220, 1845-1856.
.. [SB] Shi, Y., Bolt, B. A. (1982). The standard error of the magnitude-frequency b value. *BSSA* 72, 1677-1687.
.. [EL] van der Elst, N. J. (2021). B-positive: a robust estimator of aftershock magnitude distribution in transiently incomplete catalogs. *JGR Solid Earth* 126, e2020JB021027.
.. [WW2000] Wiemer, S., Wyss, M. (2000). Minimum magnitude of completeness in earthquake catalogs. *BSSA* 90, 859-869.
.. [CG2002] Cao, A., Gao, S. S. (2002). Temporal variation of seismic b-values beneath northeastern Japan island arc. *Geophys. Res. Lett.* 29(9), doi:10.1029/2001GL013775.
.. [WO2005] Woessner, J., Wiemer, S. (2005). Assessing the quality of earthquake catalogues. *BSSA* 95, 684-698.
