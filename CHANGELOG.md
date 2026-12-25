# Cambios

Cada versión se publica a la vez en GitHub (release `vX.Y.Z`) y en
[PyPI](https://pypi.org/project/orange-gualbe-eqp/).

## 0.1.0

Primera versión, sin publicar. Del catálogo a la tabla para aprender, con cinco widgets en inglés y
español:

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
- Un workflow de ejemplo con los sismos de Hualien (Taiwán).
