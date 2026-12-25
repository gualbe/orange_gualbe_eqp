# Cambios

Cada versión se publica a la vez en GitHub (release `vX.Y.Z`) y en
[PyPI](https://pypi.org/project/orange-gualbe-eqp/).

## 0.1.0

Primera versión, sin publicar. De un catálogo sísmico a un pronóstico comparado con las referencias, con
ocho widgets en inglés y español:

- **Earthquake Catalog**: descarga de USGS, EMSC, INGV, ISC, GEOFON y SCEDC con un mapa sin conexión;
  pregunta cuántos sismos hay, parte la petición, se puede parar y seguir, y guarda lo bajado en el
  disco. También convierte tablas y ficheros propios.
- **Catalog Explorer**: mapa, magnitudes, acumulado y profundidad con la selección enlazada y animación.
- **Catalog Quality**: repetidos, sucesos que no son terremotos, tipos de magnitud, completitud por tres
  métodos, valor b con su incertidumbre y completitud en el tiempo.
- **Declustering**: vecino más próximo con umbral automático y ventanas de Gardner-Knopoff, con prueba de
  Poisson y una variante que decide solo con el pasado.
- **Seismic Features**: indicadores por sismo o por intervalo, sin usar el futuro, y clase configurable.
  Las filas cuyo plazo no ha terminado salen aparte.
- **Seismic Baselines**: Poisson con Gutenberg-Richter, actividad reciente y ETAS temporal, como modelos
  de Orange. Si ETAS no converge, lo dice y no da ningún modelo.
- **Forecast Evaluation**: aprende del pasado y prueba con el futuro en varios cortes, siempre junto a las
  referencias, con la incertidumbre por bloques de tiempo y un veredicto en lenguaje llano.
- **Earthquake Forecast**: la probabilidad del plazo que empieza ahora, junto a las referencias, a lo que
  pasó con valores parecidos y a la antigüedad de los datos.
- Tres workflows de ejemplo con los sismos de Hualien (Taiwán).
- Manual de usuario en español, en [la web](https://gualbe.github.io/orange_gualbe_eqp/), PDF y Word: las ideas
  necesarias, los widgets control a control, los 27 indicadores y diez ejercicios con sus datos.
