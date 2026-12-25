# orange_gualbe_eqp

**[English](#english)** · **[Español](#español)**

![Catalog Explorer](https://raw.githubusercontent.com/gualbe/orange_gualbe_eqp/main/doc/images/catalogexplorer_en.png)

## English

Add-on for [Orange Data Mining](https://orangedatamining.com/) that goes **from a seismic catalogue to
a table to learn from**, checking on the way everything that usually goes wrong. Five widgets, in the
**Earthquake Prediction** category, with their interface and help in English and Spanish.

> Nobody can predict the place, date and magnitude of an earthquake. What can be estimated is the
> *probability* of exceeding a magnitude in a zone and a term. This is a tool for research and teaching,
> **not a warning system**.

| Widget | What it does |
|---|---|
| **Earthquake Catalog** | Downloads from USGS, EMSC, INGV, ISC, GEOFON or SCEDC, with an offline map to choose the zone. It can be stopped and resumed, and keeps what it downloads. It also converts your own tables and CSV files. |
| **Catalog Explorer** | Map, magnitudes, cumulative number and depth, with linked selection and animation. |
| **Catalog Quality** | Duplicates, events that are not earthquakes, mixed magnitude types, magnitude of completeness by three methods, and b-value with its uncertainty. |
| **Declustering** | Nearest neighbour (Zaliapin and Ben-Zion) with automatic threshold, and Gardner-Knopoff windows. Poisson test of what is left, and a variant that decides only with the past. |
| **Seismic Features** | 27 seismicity indicators per earthquake or per interval, none of which looks at the future, and the class: will there be an M ≥ X in the next N days? |

In Orange: **Options → Add-ons… → Add more…**, type `orange_gualbe_eqp`, and restart Orange. Or with
`pip`, in the same Python environment as Orange: `pip install orange_gualbe_eqp`. It needs nothing but
Orange. To start, open **Help → Example Workflows** and look for “Earthquake Prediction”.

## Español

Add-on para [Orange Data Mining](https://orangedatamining.com/) que lleva **de un catálogo sísmico a una
tabla de la que aprender**, revisando por el camino todo lo que suele salir mal. Cinco widgets, en la
categoría **Earthquake Prediction**, con la interfaz y la ayuda en inglés y en español.

> Nadie sabe predecir el lugar, la fecha y la magnitud de un terremoto. Lo que se puede estimar es la
> *probabilidad* de superar una magnitud en una zona y un plazo. Es una herramienta para investigar y
> enseñar, **no un sistema de alerta**.

### Instalación

Desde Orange: menú **Options → Add-ons…**, botón **Add more…**, escribe
`orange_gualbe_eqp` y reinicia Orange.

O con `pip`, en el mismo entorno de Python que Orange:

```bash
pip install orange_gualbe_eqp
```

No necesita nada más que Orange.

### Widgets

| Widget | Qué hace |
|---|---|
| **Earthquake Catalog** | Descarga de USGS, EMSC, INGV, ISC, GEOFON o SCEDC, con un mapa sin conexión para elegir la zona. Se puede parar y seguir, y guarda lo que baja. También convierte tablas y ficheros CSV propios. |
| **Catalog Explorer** | Mapa, magnitudes, número acumulado y profundidad, con la selección enlazada y animación. |
| **Catalog Quality** | Repetidos, sucesos que no son terremotos, tipos de magnitud mezclados, magnitud de completitud por tres métodos y valor b con su incertidumbre. |
| **Declustering** | Vecino más próximo (Zaliapin y Ben-Zion) con umbral automático, y ventanas de Gardner-Knopoff. Prueba de Poisson de lo que queda, y una variante que decide solo con el pasado. |
| **Seismic Features** | 27 indicadores por sismo o por intervalo, ninguno de los cuales mira al futuro, y la clase: ¿habrá un M ≥ X en los próximos N días? |

### Workflow de ejemplo

En Orange, menú **Help → Example Workflows**: su título empieza por «Earthquake Prediction». Lleva los
sismos de Hualien (Taiwán) de 1973 a 2024.

Se describe en `assets/generar_ejemplos.py`, que lo monta con los widgets reales
y lo guarda en `orangecontrib/orange_gualbe_eqp/tutorials/`:

```bash
python assets/generar_ejemplos.py
```

## Ayuda de los widgets

La ayuda (F1 / icono "?") se genera con Sphinx dentro del propio paquete y debe
reconstruirse antes de empaquetar:

```bash
pip install sphinx
python -m sphinx -b html doc orangecontrib/orange_gualbe_eqp/_help/html
```

## Mantenimiento y publicación en PyPI

Este repositorio es la **fuente de verdad** del add-on. La publicación en
[PyPI](https://pypi.org/project/orange-gualbe-eqp/) es automática mediante
[Trusted Publishing](https://docs.pypi.org/trusted-publishers/): al publicar una
release `vX.Y.Z` en GitHub, el workflow `.github/workflows/publish.yml` genera la
ayuda, construye el paquete, lo sube a PyPI y adjunta los ficheros a la release.
El workflow rechaza la publicación si la etiqueta no coincide con la versión de
`pyproject.toml`.

## Licencia y autoría

**Autor:** Gualberto Asencio Cortés · Copyright © 2026.

`orange_gualbe_eqp` es software libre bajo la licencia
[GPL-3.0-or-later](https://github.com/gualbe/orange_gualbe_eqp/blob/main/LICENSE)
(GNU GPL versión 3 o posterior), la misma familia de licencia que Orange, del que
el add-on importa y hereda clases.

Además, al amparo del artículo 7 de la GPL-3, el fichero
[`NOTICE`](https://github.com/gualbe/orange_gualbe_eqp/blob/main/NOTICE) añade
unos términos adicionales que se aplican al material del autor:

- **Atribución (7 b):** toda copia o versión modificada, completa o parcial, debe
  conservar el aviso de copyright y la atribución de autoría a Gualberto Asencio
  Cortés en los ficheros fuente, en la documentación y en `NOTICE`.
- **Origen y versiones modificadas (7 c):** no se puede falsear el origen del
  material; las versiones modificadas deben marcarse como distintas del original
  y no pueden presentarse como el add-on original ni como publicadas o
  respaldadas por su autor.
- **Nombres (7 e):** no se concede ningún derecho sobre los nombres
  «orange_gualbe», «Orange Gualbe» ni «Gualbe».

**Forks y versiones derivadas.** Puedes estudiar, modificar y redistribuir el
código en los términos de la GPL-3, pero si distribuyes una versión modificada
debes publicarla con otro nombre de paquete y de proyecto (que no contenga esos
nombres), indicar que es una versión modificada de `orange_gualbe_eqp` y no
presentarla como oficial ni como obra del autor.

**Cómo citar.** Si usas el add-on en un trabajo académico, cítalo con los
metadatos de [`CITATION.cff`](https://github.com/gualbe/orange_gualbe_eqp/blob/main/CITATION.cff)
(GitHub ofrece «Cite this repository» con el formato APA o BibTeX), por ejemplo:

> Asencio Cortés, G. (2026). *orange_gualbe_eqp* (versión X.Y.Z)
> [Software]. https://github.com/gualbe/orange_gualbe_eqp

**Origen.** Se inspira en [EarthquakesETL](https://github.com/gualbe/orange-earthquakes-etl) (GPL-3), de
Elena Carrasco Hurtado, que ya llevaba catálogos sísmicos a Orange y calculaba indicadores. El diseño y el
código son nuevos: no contiene código de aquel.

**Componentes de terceros.** Las costas del mapa son de [Natural Earth](https://www.naturalearthdata.com/)
y los datos del ejemplo, del U.S. Geological Survey; ambos, de dominio público. El add-on depende de Orange Data Mining (GPL-3.0 o
posterior, Bioinformatics Laboratory, Universidad de Liubliana), que se instala
aparte. No se ha copiado código de Orange ni de otros proyectos.
