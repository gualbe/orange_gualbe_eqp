# orange_gualbe_eqp

<p align="center">
  <img src="https://raw.githubusercontent.com/gualbe/orange_gualbe_eqp/main/assets/banner.svg" alt="orange_gualbe_eqp" width="860">
</p>

<p align="center">
  <a href="https://pypi.org/project/orange-gualbe-eqp/"><img src="https://img.shields.io/pypi/v/orange-gualbe-eqp?label=PyPI&color=blue" alt="PyPI"></a>
  <a href="https://github.com/gualbe/orange_gualbe_eqp/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0--or--later-blue" alt="License: GPL-3.0-or-later"></a>
  <a href="https://orangedatamining.com/"><img src="https://img.shields.io/badge/Orange3-add--on-F7941D" alt="Orange3 add-on"></a>
  <a href="https://doi.org/10.5281/zenodo.25637805"><img src="https://zenodo.org/badge/DOI/10.5281/zenodo.25637805.svg" alt="DOI"></a>
</p>

**[English](#english)** · **[Español](#español)**

## English

Add-on for [Orange Data Mining](https://orangedatamining.com/) that goes **from a seismic catalogue to a forecast that
is always compared with what seismology already knows**. It adds the **Earthquake Prediction** category, with eight
widgets. Their interface and help are in English and Spanish.

> Nobody can predict the place, date and magnitude of an earthquake. What can be estimated is the *probability* of
> exceeding a magnitude in a zone and a term. This is a tool for research and teaching, **not a warning
> system**.

![Catalog Explorer: map of the earthquakes, magnitudes, cumulative number and depth](https://raw.githubusercontent.com/gualbe/orange_gualbe_eqp/main/doc/images/catalogexplorer_en.png)

### Widgets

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

### Installation

In Orange: **Options → Add-ons… → Add more…**, type `orange_gualbe_eqp`, and restart Orange. Or with `pip`, in the same
Python environment as Orange:

```bash
pip install orange_gualbe_eqp
```

It needs nothing but Orange 3.32 or later. Tested on macOS with Orange 3.40 and 3.41; not yet on Windows or Linux, nor
with earlier versions of Orange.

### Example workflows

In Orange, **Help → Example Workflows**: three workflows whose titles start with “Earthquake Prediction”, with notes in
English and Spanish. They use the earthquakes of Hualien (Taiwan) from 1973 to 2024, which come with the add-on:

1. **From a catalogue to a table to learn from**: look at it, check it, separate the aftershocks and prepare the
   indicators.
2. **Why testing at random misleads**: the same model goes from an AUC of 0.95 to 0.62 when it is tested with the
   future, and ETAS reaches 0.71.
3. **A forecast, with what it is worth**: compare a model with the references and keep the best.

### User manual

In Orange, **Help → Add-on User Manuals → Earthquake Prediction**. The manual is in Spanish: what can and cannot be
done, the ideas you need, the eight widgets control by control, the 27 indicators with their formulas, and ten
step-by-step exercises with their data, screenshots and solutions; one is about southern Spain and another uses
up-to-date data. The help of each widget (F1) is in English and Spanish.

- [Manual on the web (Spanish)](https://gualbe.github.io/orange_gualbe_eqp/), with a search box
- [Manual in PDF (Spanish)](https://github.com/gualbe/orange_gualbe_eqp/blob/main/manual/Manual_usuario_orange_gualbe_eqp.pdf)

### Development

How to build, test and publish it: [`DESARROLLO.md`](https://github.com/gualbe/orange_gualbe_eqp/blob/main/DESARROLLO.md) (in Spanish). What changed in each
version: [`CHANGELOG.md`](https://github.com/gualbe/orange_gualbe_eqp/blob/main/CHANGELOG.md) (in Spanish).

### License and authorship

**Author:** Gualberto Asencio Cortés · Copyright © 2026.

Free software under the [GPL-3.0-or-later](https://github.com/gualbe/orange_gualbe_eqp/blob/main/LICENSE), with the additional terms in
[`NOTICE`](https://github.com/gualbe/orange_gualbe_eqp/blob/main/NOTICE): keep the attribution to the author, mark modified versions as such, and publish them
under another name.

It is inspired by [EarthquakesETL](https://github.com/gualbe/orange-earthquakes-etl) (GPL-3), by Elena Carrasco Hurtado,
which already brought earthquake catalogues to Orange and computed indicators. The design and the code are new: it
contains no code from it.

The coastlines of the map are from [Natural Earth](https://www.naturalearthdata.com/) and the data of the example, from
the U.S. Geological Survey; both are in the public domain. The data of the manual are described in
[`manual/datos`](https://github.com/gualbe/orange_gualbe_eqp/tree/main/manual/datos) (in Spanish). It depends on Orange Data Mining (GPL-3.0 or later,
Bioinformatics Laboratory, University of Ljubljana), which is installed separately.

### Citing

With its general Zenodo DOI, which always leads to the latest version:

> Asencio Cortés, G. (2026). *orange_gualbe_eqp* [Software]. Zenodo. https://doi.org/10.5281/zenodo.25637805

The metadata are in [`CITATION.cff`](https://github.com/gualbe/orange_gualbe_eqp/blob/main/CITATION.cff); GitHub gives them in APA or BibTeX format with “Cite
this repository”. Each version also has its own DOI on Zenodo.

## Español

Add-on para [Orange Data Mining](https://orangedatamining.com/) que lleva **de un catálogo sísmico a un pronóstico que
se compara siempre con lo que la sismología ya sabe**. Añade la categoría **Earthquake Prediction**, con ocho widgets.
Su interfaz y su ayuda están en inglés y en español.

> Nadie sabe predecir el lugar, la fecha y la magnitud de un terremoto. Lo que se puede estimar es la *probabilidad* de
> superar una magnitud en una zona y un plazo. Es una herramienta para investigar y enseñar, **no un sistema de
> alerta**.

![Catalog Explorer: mapa de los terremotos, magnitudes, número acumulado y profundidad](https://raw.githubusercontent.com/gualbe/orange_gualbe_eqp/main/doc/images/catalogexplorer_es.png)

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

### Instalación

En Orange: **Options → Add-ons… → Add more…**, escribe `orange_gualbe_eqp` y reinicia Orange. O con `pip`, en el mismo
entorno de Python que Orange:

```bash
pip install orange_gualbe_eqp
```

No necesita nada más que Orange 3.32 o posterior. Probado en macOS con Orange 3.40 y 3.41; en Windows, en Linux y con
versiones anteriores de Orange, todavía no.

### Workflows de ejemplo

En Orange, **Help → Example Workflows**: tres workflows cuyo título empieza por «Earthquake Prediction», con notas en
inglés y en español. Usan los terremotos de Hualien (Taiwán) de 1973 a 2024, que vienen con el add-on:

1. **Del catálogo a la tabla**: verlo, revisarlo, separar las réplicas y preparar los indicadores.
2. **Por qué engaña la prueba al azar**: el mismo modelo pasa de un AUC de 0,95 a 0,62 al probarlo con el futuro, y ETAS
   llega a 0,71.
3. **Un pronóstico, y cuánto vale**: comparar un modelo con las referencias y quedarse con lo mejor.

### Manual de usuario

En Orange, **Help → Add-on User Manuals → Earthquake Prediction**. Qué se puede hacer y qué no, las ideas necesarias, los
ocho widgets control a control, los 27 indicadores con su fórmula y diez ejercicios paso a paso, con sus datos, sus
capturas y sus soluciones; uno es con el sur de España, y otro, con datos al día. La ayuda de cada widget se abre con F1, en inglés y en español.

- [Manual en la web](https://gualbe.github.io/orange_gualbe_eqp/), con buscador
- [Manual en PDF](https://github.com/gualbe/orange_gualbe_eqp/blob/main/manual/Manual_usuario_orange_gualbe_eqp.pdf)

### Desarrollo

Cómo se construye, se prueba y se publica: [`DESARROLLO.md`](https://github.com/gualbe/orange_gualbe_eqp/blob/main/DESARROLLO.md). Qué cambió en cada versión:
[`CHANGELOG.md`](https://github.com/gualbe/orange_gualbe_eqp/blob/main/CHANGELOG.md).

### Licencia y autoría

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

**Origen.** Se inspira en [EarthquakesETL](https://github.com/gualbe/orange-earthquakes-etl) (GPL-3), de
Elena Carrasco Hurtado, que ya llevaba catálogos sísmicos a Orange y calculaba indicadores. El diseño y el
código son nuevos: no contiene código de aquel.

**Componentes de terceros.** Las costas del mapa son de [Natural Earth](https://www.naturalearthdata.com/)
y los datos del ejemplo, del U.S. Geological Survey; ambos, de dominio público. Los datos del manual se
describen en [`manual/datos`](https://github.com/gualbe/orange_gualbe_eqp/tree/main/manual/datos). El add-on depende de Orange Data Mining (GPL-3.0 o
posterior, Bioinformatics Laboratory, Universidad de Liubliana), que se instala
aparte. No se ha copiado código de Orange ni de otros proyectos.

### Cómo citar

Con su DOI general de Zenodo, que remite siempre a la última versión:

> Asencio Cortés, G. (2026). *orange_gualbe_eqp* [Software]. Zenodo. https://doi.org/10.5281/zenodo.25637805

Los metadatos están en [`CITATION.cff`](https://github.com/gualbe/orange_gualbe_eqp/blob/main/CITATION.cff); GitHub los da en formato APA o BibTeX con «Cite this
repository». Cada versión tiene además su propio DOI en Zenodo.
