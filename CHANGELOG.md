# Cambios

Cada versión se publica a la vez en GitHub (release `vX.Y.Z`) y en
[PyPI](https://pypi.org/project/orange-gualbe-eqp/).

## 0.2.0 (2026-12-27)

- Nuevo: el manual de usuario se abre desde Orange, en **Help → Add-on User Manuals → Earthquake Prediction**.
  En ese submenú aparecen los manuales de todos los add-ons `orange_gualbe` instalados que ya incluyan esta
  novedad.
- La página del add-on en GitHub y en PyPI tiene las mismas secciones en inglés y en español.
- El manual se publica en PDF y en la web; ya no en Word.
- Los widgets no cambian: no hay que repetir nada.

## 0.1.0 (2026-12-25)

Primera versión. Add-on para [Orange Data Mining](https://orangedatamining.com/) que lleva de un catálogo de
terremotos a la probabilidad de que ocurra uno grande en una zona y un plazo, comparada siempre con lo que la
sismología ya sabe.

**No predice terremotos ni es un sistema de alerta.** Estima probabilidades, para investigar y enseñar. En los
casos del manual (Taiwán, sur de España y Japón), ningún modelo probado mejora a las referencias, y el add-on
lo dice. Para tu seguridad, sigue a protección civil.

Son ocho widgets, en la categoría **Earthquake Prediction**, con la interfaz y la ayuda en inglés y español:

- **Earthquake Catalog**: descarga de USGS, EMSC, INGV, ISC, GEOFON y SCEDC con un mapa sin conexión;
  pregunta cuántos sismos hay, parte la petición, se puede parar y seguir, y guarda lo bajado en el
  disco. También convierte tablas y ficheros propios.
- **Catalog Explorer**: mapa, magnitudes, acumulado y profundidad con la selección enlazada y animación.
- **Catalog Quality**: repetidos, sucesos que no son terremotos, tipos de magnitud, completitud por tres
  métodos, valor b con su incertidumbre y completitud en el tiempo.
- **Declustering**: vecino más próximo con umbral automático y ventanas de Gardner-Knopoff, con prueba de
  Poisson y una variante que decide solo con el pasado.
- **Seismic Features**: 27 indicadores por sismo o por intervalo, sin usar el futuro, y la pregunta: ¿habrá un
  sismo de esa magnitud en los próximos días? Las filas cuyo plazo no ha terminado salen aparte.
- **Seismic Baselines**: Poisson con Gutenberg-Richter, actividad reciente y ETAS temporal, como modelos
  de Orange: son las referencias. Si ETAS no converge, lo dice y no da ningún modelo.
- **Forecast Evaluation**: aprende del pasado y prueba con el futuro en varios cortes, siempre junto a las
  referencias, con la incertidumbre por bloques de tiempo y un veredicto en lenguaje llano.
- **Earthquake Forecast**: la probabilidad del plazo que empieza ahora, junto a las referencias, a lo que
  pasó con valores parecidos y a la antigüedad de los datos.

Para empezar:

- Tres workflows de ejemplo, en **Help → Example Workflows**, con los sismos de Hualien (Taiwán).
- [Manual de usuario](https://gualbe.github.io/orange_gualbe_eqp/) en español, también en PDF y Word: las ideas
  necesarias, los widgets control a control, los 27 indicadores y diez ejercicios con sus datos.

Se ha probado en macOS, con Orange 3.40 (Python 3.11) y 3.41 (Python 3.12). En Windows, en Linux y con
versiones anteriores de Orange no se ha probado: si algo falla, cuéntalo en
[Issues](https://github.com/gualbe/orange_gualbe_eqp/issues).

Se inspira en [EarthquakesETL](https://github.com/gualbe/orange-earthquakes-etl), de Elena Carrasco Hurtado, que
ya llevaba catálogos sísmicos a Orange. El diseño y el código son nuevos.
