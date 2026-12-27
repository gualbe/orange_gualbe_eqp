# Desarrollo de orange_gualbe_eqp

## Entorno

```bash
git clone https://github.com/gualbe/orange_gualbe_eqp.git
cd orange_gualbe_eqp
python -m venv .venv && source .venv/bin/activate
pip install Orange3 PyQt5 sphinx
pip install -e .
python -m Orange.canvas
```

## Pruebas

Cada `tests/test_*.py` se ejecuta con el Python de Orange, no usa la red y sale con un código distinto de 0 si algo falla:

```bash
python tests/test_widgets.py
```

## Cabecera del README

`assets/banner.svg` sale de la descripción de `pyproject.toml` y del icono y el color de la categoría:

```bash
python3 assets/cabecera.py
```

## Workflows de ejemplo

Se describen en `assets/generar_ejemplos.py`, que los monta con los widgets reales y los guarda en
`orangecontrib/orange_gualbe_eqp/tutorials/`:

```bash
python assets/generar_ejemplos.py
```

`tests/test_ejemplos.py` los abre y contrasta lo que dicen sus notas.

## Ayuda de los widgets

La ayuda (F1 / icono "?") se genera con Sphinx dentro del propio paquete y debe reconstruirse antes de empaquetar:

```bash
pip install sphinx
python -m sphinx -b html doc orangecontrib/orange_gualbe_eqp/_help/html
```

Sus capturas las hace `assets/capturas_ayuda.py`.

## Manual de usuario

El PDF (`manual/`) y la versión web (`docs/`, que publica GitHub Pages) salen de los mismos textos con
`manual/fuentes/generar.sh`; no se editan a mano. Con `--capturas` repite además los ejercicios con los widgets reales, y
falla si alguna cifra ha cambiado. Los datos están en `manual/datos/`: no se descargan catálogos. Funciona en macOS, con
Orange y LibreOffice instalados. El guion hace también un Word, que se queda en el equipo donde se genera: no se sube.
No confundas `docs/` con `doc/`, la ayuda de los widgets.

En Orange, el manual se abre desde **Help → Add-on User Manuals** (`orangecontrib/orange_gualbe_eqp/_manuales.py`).

## Otros guiones

- `assets/generar_costas.py` rehace el mapa, con datos de Natural Earth.
- `assets/contrastar_openquake.py` compara Gardner-Knopoff con OpenQuake, en un entorno aparte. Su resultado está en
  `tests/datos/openquake_gk.json`.
- `assets/medir_falsos_positivos.py` mide cuántas veces el veredicto dice «mejora» sin que haya nada que mejorar. Su
  resultado está en `tests/datos/falsos_positivos.json`; hay que repetirlo si cambia el veredicto.

## Mantenimiento y publicación en PyPI

Este repositorio es la **fuente de verdad** del add-on. La publicación en
[PyPI](https://pypi.org/project/orange-gualbe-eqp/) es automática mediante
[Trusted Publishing](https://docs.pypi.org/trusted-publishers/): al publicar una
release `vX.Y.Z` en GitHub, el workflow `.github/workflows/publish.yml` genera la
ayuda, construye el paquete, lo sube a PyPI y adjunta los ficheros a la release.
El workflow rechaza la publicación si la etiqueta no coincide con la versión de
`pyproject.toml`.
