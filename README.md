# orange_gualbe_eqp

[![PyPI](https://img.shields.io/pypi/v/orange-gualbe-eqp)](https://pypi.org/project/orange-gualbe-eqp/)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25637805.svg)](https://doi.org/10.5281/zenodo.25637805)

**[English](#english)** · **[Español](#español)**

![Catalog Explorer](https://raw.githubusercontent.com/gualbe/orange_gualbe_eqp/main/doc/images/catalogexplorer_en.png)

## English

Add-on for [Orange Data Mining](https://orangedatamining.com/) that goes **from a seismic catalogue to
a forecast that is always compared with what seismology already knows**. Eight widgets, in the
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
| **Seismic Baselines** | The references as Orange models: Poisson with Gutenberg-Richter, recent activity and temporal ETAS. |
| **Forecast Evaluation** | Learns from the past and tests with the future, in several cuts. AUC, average precision, Brier, R, probability gain and Molchan diagram, with uncertainty by blocks of time, and a plain-language verdict: it improves on all the references, or it does not, or it cannot be told. |
| **Earthquake Forecast** | The probability for the term that begins now, next to that of the references, to what happened other times and to how old the data are. |

In Orange: **Options → Add-ons… → Add more…**, type `orange_gualbe_eqp`, and restart Orange. Or with
`pip`, in the same Python environment as Orange: `pip install orange_gualbe_eqp`. It needs nothing but
Orange. Tested on macOS with Orange 3.40 and 3.41; not yet on Windows or Linux. To start, open **Help → Example Workflows** and look for “Earthquake Prediction”.

### User manual

What can and cannot be done, the ideas you need, the eight widgets control by control, the 27 indicators
with their formulas, and ten step-by-step exercises with their data, screenshots and solutions. **The
manual is in Spanish**; the help of each widget (F1) is in English and Spanish.

- [Manual on the web (Spanish)](https://gualbe.github.io/orange_gualbe_eqp/), with a search box
- [Manual in PDF (Spanish)](https://github.com/gualbe/orange_gualbe_eqp/blob/main/manual/Manual_usuario_orange_gualbe_eqp.pdf)
- [Manual in Word (Spanish)](https://github.com/gualbe/orange_gualbe_eqp/blob/main/manual/Manual_usuario_orange_gualbe_eqp.docx)

### Citing

Cite the add-on with its DOI, [10.5281/zenodo.25637805](https://doi.org/10.5281/zenodo.25637805), which always leads to the latest
version:

> Asencio Cortés, G. (2026). *orange_gualbe_eqp* [Software]. Zenodo.
> https://doi.org/10.5281/zenodo.25637805

## Español

Add-on para [Orange Data Mining](https://orangedatamining.com/) que lleva **de un catálogo sísmico a un
pronóstico que se compara siempre con lo que la sismología ya sabe**. Ocho widgets, en la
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

No necesita nada más que Orange. Se ha probado en macOS con Orange 3.40 y 3.41; en Windows y Linux, todavía no.

### Widgets

| Widget | Qué hace |
|---|---|
| **Earthquake Catalog** | Descarga de USGS, EMSC, INGV, ISC, GEOFON o SCEDC, con un mapa sin conexión para elegir la zona. Se puede parar y seguir, y guarda lo que baja. También convierte tablas y ficheros CSV propios. |
| **Catalog Explorer** | Mapa, magnitudes, número acumulado y profundidad, con la selección enlazada y animación. |
| **Catalog Quality** | Repetidos, sucesos que no son terremotos, tipos de magnitud mezclados, magnitud de completitud por tres métodos y valor b con su incertidumbre. |
| **Declustering** | Vecino más próximo (Zaliapin y Ben-Zion) con umbral automático, y ventanas de Gardner-Knopoff. Prueba de Poisson de lo que queda, y una variante que decide solo con el pasado. |
| **Seismic Features** | 27 indicadores por sismo o por intervalo, ninguno de los cuales mira al futuro, y la clase: ¿habrá un M ≥ X en los próximos N días? |
| **Seismic Baselines** | Las referencias como modelos de Orange: Poisson con Gutenberg-Richter, actividad reciente y ETAS temporal. |
| **Forecast Evaluation** | Aprende del pasado y prueba con el futuro, en varios cortes. AUC, precisión media, Brier, R, ganancia de probabilidad y diagrama de Molchan, con la incertidumbre por bloques de tiempo y un veredicto en lenguaje llano: mejora a todas las referencias, no las mejora o no se puede saber. |
| **Earthquake Forecast** | La probabilidad del plazo que empieza ahora, junto a la de las referencias, a lo que pasó otras veces y a la antigüedad de los datos. |

### Manual de usuario

Qué se puede hacer y qué no, las ideas necesarias, los ocho widgets control a control, los 27 indicadores
con su fórmula y diez ejercicios paso a paso, con sus datos, sus capturas y sus soluciones. Uno de ellos
es con el sur de España, y otro, con datos al día.

- [Manual en la web](https://gualbe.github.io/orange_gualbe_eqp/), con buscador
- [Manual en PDF](https://github.com/gualbe/orange_gualbe_eqp/blob/main/manual/Manual_usuario_orange_gualbe_eqp.pdf)
- [Manual en Word](https://github.com/gualbe/orange_gualbe_eqp/blob/main/manual/Manual_usuario_orange_gualbe_eqp.docx)

### Workflows de ejemplo

En Orange, menú **Help → Example Workflows**: sus títulos empiezan por «Earthquake Prediction». Usan los
sismos de Hualien (Taiwán) de 1973 a 2024.

1. **Del catálogo a la tabla**: verlo, revisarlo, separar las réplicas y preparar los indicadores.
2. **Por qué engaña la prueba al azar**: el mismo modelo pasa de un AUC de 0,95 a 0,62 al probarlo con el
   futuro, y ETAS llega a 0,71.
3. **Un pronóstico, y cuánto vale**: comparar un modelo con las referencias y quedarse con lo mejor.

Se describen en `assets/generar_ejemplos.py`, que los monta con los widgets reales
y los guarda en `orangecontrib/orange_gualbe_eqp/tutorials/`:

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

## Manual de usuario: cómo se rehace

El manual en Word y PDF (`manual/`) y su versión web (`docs/`, para GitHub Pages) salen de los mismos
textos con `manual/fuentes/generar.sh`; no se editan a mano. Con `--capturas` repite además los ejercicios
con los widgets reales, y falla si alguna cifra ha cambiado. Los datos están en `manual/datos/`. No
confundas `docs/` con `doc/`, la ayuda de los widgets.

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

**Cómo citar.** Cita el add-on con su DOI general de Zenodo,
[10.5281/zenodo.25637805](https://doi.org/10.5281/zenodo.25637805), que remite siempre a la
última versión (cada una tiene además el suyo). También puedes tomar los metadatos de
[`CITATION.cff`](https://github.com/gualbe/orange_gualbe_eqp/blob/main/CITATION.cff)
(GitHub ofrece «Cite this repository» con el formato APA o BibTeX), por ejemplo:

> Asencio Cortés, G. (2026). *orange_gualbe_eqp* (versión X.Y.Z)
> [Software]. Zenodo. https://doi.org/10.5281/zenodo.25637805

**Origen.** Se inspira en [EarthquakesETL](https://github.com/gualbe/orange-earthquakes-etl) (GPL-3), de
Elena Carrasco Hurtado, que ya llevaba catálogos sísmicos a Orange y calculaba indicadores. El diseño y el
código son nuevos: no contiene código de aquel.

**Componentes de terceros.** Las costas del mapa son de [Natural Earth](https://www.naturalearthdata.com/)
y los datos del ejemplo, del U.S. Geological Survey; ambos, de dominio público. Los datos del manual se
describen en [`manual/datos`](https://github.com/gualbe/orange_gualbe_eqp/tree/main/manual/datos). El add-on depende de Orange Data Mining (GPL-3.0 o
posterior, Bioinformatics Laboratory, Universidad de Liubliana), que se instala
aparte. No se ha copiado código de Orange ni de otros proyectos.
