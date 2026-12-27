# orange_gualbe_eqp — Earthquake Prediction

Predicción de terremotos: catálogos sísmicos, completitud, réplicas, indicadores y pronósticos evaluados frente a referencias, para Orange Data Mining. Responde siempre en español de España. Esta carpeta es la de la
sesión de trabajo `eqp-mant`; la coordinadora del grupo vive en
`../orange-hub` y te manda las peticiones.

Antes de tocar widgets, ayuda o empaquetado lee
`../orange-hub/conocimiento/trampas-orange.md`.

## Identidad

- Distribución y namespace: `orange_gualbe_eqp` / `orangecontrib.orange_gualbe_eqp` (en PyPI
  normalizado como `orange-gualbe-eqp`).
- Categoría: «Earthquake Prediction», color `#4A7FC1`.
- Dependencias: `Orange3>=3.32.0`.
- Repo público https://github.com/gualbe/orange_gualbe_eqp (rama `main`, fuente de
  verdad) · PyPI https://pypi.org/project/orange-gualbe-eqp/
- Idioma de la ayuda: `en`.

## Decisiones fijadas por el usuario

Petición 2026-12-25-eqp-alta. **El diseño y los fallos comprobados de la base están en
`../orange-hub/peticiones/2026-12-25-eqp-alta.md`: léelo antes de trabajar.**

- «Crea un nuevo add-on llamado orange_gualbe_eqp, para predicción de terremotos. Usa de base mi repo
  https://github.com/gualbe/orange-earthquakes-etl . Puede contener errores, defectos y cálculos mal hechos. Crea un add-on
  inspirado en mi repo pero mejora, amplía y corrige todo lo que consideres, para que sea útil, visual, robusto y eficiente.
  Integrado con la misma filosofía que el resto de addons orange_gualbe.»
- **Publicar (repo, push, PyPI, release, Zenodo, GitHub Pages) e instalar en las apps exige su permiso expreso, versión a
  versión.** El permiso de una versión no vale para la siguiente: hay que volver a pedirlo.

Por defecto, mientras el usuario no diga otra cosa (propuesto por la coordinadora):

- Bilingüe EN/ES como fund y green: nombres de widgets, categoría y señales fijos en inglés; el resto, con `i18n.tr()`.
- Autor, el usuario; crédito a Elena Carrasco Hurtado y al repo original (GPL-3) en `NOTICE`, README y `CITATION.cff`.

## Reglas de este add-on

- **Honestidad**: se estiman probabilidades para una zona y un plazo; no se «predicen» terremotos. Todo resultado va junto a
  referencias sismológicas, y si no las mejora, se dice. No es un sistema de alerta.
- **Nada usa el futuro**: ningún indicador de una fila depende de lo que pasa después de ella. Hay un test que lo comprueba.
- Lo que no se puede calcular, falta; nunca es un cero.
- Cada fórmula lleva su referencia bibliográfica y un test con un resultado conocido.
- Sin OpenQuake (AGPL-3), geopandas ni numba: numpy, scipy y lo que ya traen las dos apps.
- Solo hay red cuando el usuario pulsa, y solo a una lista cerrada de servicios sísmicos.

## Widgets

| Widget | Fichero / clase | Qué hace |
|---|---|---|
| Earthquake Catalog | `owearthquakecatalog.py` / `OWEarthquakeCatalog` | Descarga de seis servicios FDSN o datos propios. Salida: Catalog. |
| Catalog Explorer | `owcatalogexplorer.py` / `OWCatalogExplorer` | Mapa y gráficos enlazados, animación y selección. |
| Catalog Quality | `owcatalogquality.py` / `OWCatalogQuality` | Repetidos, completitud, b. Salidas: Complete Catalog, Removed Events. |
| Declustering | `owdeclustering.py` / `OWDeclustering` | Vecino más próximo y Gardner-Knopoff. Salidas: Mainshocks, Catalog with Clusters. |
| Seismic Features | `owseismicfeatures.py` / `OWSeismicFeatures` | Indicadores y clase. Salidas: Features, Current Situation. |
| Seismic Baselines | `owseismicbaselines.py` / `OWSeismicBaselines` | Poisson, actividad reciente y ETAS como Learners. Entradas: Data, Catalog. Salidas: Learner, Model. |
| Forecast Evaluation | `owforecastevaluation.py` / `OWForecastEvaluation` | Cortes en el tiempo frente a las referencias. Entradas: Data, Learner (varios), Catalog. Salida: Evaluation Results. |
| Earthquake Forecast | `owearthquakeforecast.py` / `OWEarthquakeForecast` | Probabilidad del plazo, referencias y lo que vale. Entradas: Model, Current Situation, Evaluation Results. Salida: Forecast. |

El motor, sin Qt, está en `core/`: `catalog` (catálogo y tabla), `geo` (zonas, costas), `fdsn` (descarga y
caché), `imports` (ficheros), `quality`, `completeness`, `decluster`, `features`, `etas`, `baselines` (las
referencias), `evaluation` (cortes, medidas y veredicto), `forecast` y `arrays` (productos sin repartir
entre procesadores). Cada módulo cita sus referencias en la cabecera.

La tabla de un catálogo lleva `attributes["earthquake_catalog"]` (receta: origen, zona, periodo observado y
pasos), y la de indicadores `attributes["earthquake_features"]` (`gap_days` son los días que hay que dejar
libres entre entrenamiento y prueba; `uses_future`, si el catálogo pasó por un Declustering que mira al
futuro).

`assets/contrastar_openquake.py` compara Gardner-Knopoff con OpenQuake en un entorno aparte (nunca en las
apps); su resultado está en `tests/datos/openquake_gk.json`. `assets/generar_costas.py` rehace el mapa y
`assets/capturas_ayuda.py`, las capturas de la ayuda. `assets/medir_falsos_positivos.py` mide los falsos
«mejora»; su resultado está en `tests/datos/falsos_positivos.json`. Si cambia el veredicto de
`core/evaluation.py`, hay que volver a medir.

## Workflows de ejemplo

Tres, en `orangecontrib/orange_gualbe_eqp/tutorials/` (Help → Example Workflows).
Se describen en `assets/generar_ejemplos.py` y se generan con el Python de Orange.app.
`tests/test_ejemplos.py` los abre y contrasta lo que dicen las notas: si cambia un
widget o sus ajustes, hay que regenerarlos.

## Manual de usuario

En español: `manual/` (PDF) y `docs/` (web, para GitHub Pages). El Word que hace el guion se queda en este
equipo (`.gitignore`). En Orange se abre desde Help → Add-on User Manuals (`_manuales.py`). No se editan a mano: los rehace
`manual/fuentes/generar.sh`, y con `--capturas` repite los ejercicios con los widgets reales y falla si
una cifra ya no es la de `cifras.json`. Los textos piden las cifras así: `[[e3_mc]]`.

- Textos: `generar_manual.py` (capítulos 1 a 3), `widgets_texto.py` (4 y 6), `ejercicios_texto.py` (5) y
  `lectura_texto.py` (7 a 9 y apéndices). `manual_web.py` es el adaptador de la web; `web/` es común a
  todos los add-ons y no se toca aquí.
- `manual/datos/` está congelado a 25-12-2026. `datos.py` lo baja otra vez, pero entonces cambian las
  cifras y hay que revisar los textos.
- Si cambia un widget, su ayuda, un ejemplo o el veredicto, hay que rehacer el manual con `--capturas`.
- `docs/` no es `doc/` (la ayuda de los widgets).

## Pruebas

```bash
../orange-hub/scripts/probar.sh .            # humo + tests/test_*.py + ayuda + paquete
../orange-hub/scripts/probar.sh . --rapido   # solo humo y tests, en Orange.app
```

Cada `tests/test_*.py` es un script ejecutable con el Python de Orange que sale con
código distinto de 0 si algo falla.

## Ficheros comunes con los otros add-ons

Iguales en todos salvo el nombre del paquete: `.github/workflows/publish.yml`,
`.gitignore`, `LICENSE`, `assets/ejemplos_lienzo.py`, `manual/fuentes/web/`,
`tests/comprobar_wheel_ejemplos.py`, `_manuales.py`, `tests/test_manuales.py`, `assets/cabecera.py`,
`doc/conf.py` (salvo idioma y estáticos), la estructura de `pyproject.toml`, las secciones del README
(`../orange-hub/conocimiento/presentacion.md`) y la cabecera de `widgets/__init__.py`
(`WIDGET_HELP_PATH` y `registra(NAME)`). Si un
cambio toca uno de ellos, dilo en el informe a la coordinadora.

Licencia y autoría: cada `.py` nuevo lleva la cabecera SPDX y de copyright de los
demás; `NOTICE` (términos adicionales del art. 7 de la GPL-3) y `CITATION.cff` se
mantienen al día, y `NOTICE` recoge cualquier componente o código de terceros.
`../orange-hub/scripts/comparar.sh <ruta>` muestra cuánto difiere.

## Cierre obligatorio de cada mantenimiento

Skill `orange-release`. En resumen: pruebas en verde → `version` en
`pyproject.toml` (parche para correcciones, menor para funciones nuevas) →
sección `## X.Y.Z (AAAA-MM-DD)` en `CHANGELOG.md` → si cambia un widget, su ayuda y
el README → commit en `main` («Descripción (X.Y.Z)») →
`../orange-hub/scripts/publicar.sh .` (push, release `vX.Y.Z`, CI a PyPI e
instalación en Orange.app y Orange-Gualbe.app). Los cambios que solo afectan al
repo no necesitan versión nueva.

## Pendientes conocidos

- Selección con lazo en Catalog Explorer: por ahora, solo rectángulos.
