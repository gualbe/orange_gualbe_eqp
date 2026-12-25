# Datos de los ejercicios del manual

Catálogos sísmicos bajados el **25 de diciembre de 2026** con los servicios FDSN de cada organismo
(`manual/fuentes/datos.py`). Los servicios corrigen sus catálogos: una descarga de otro día dará cifras
algo distintas. Las fechas y horas son UTC.

| Fichero | Contenido | Sismos | Fuente |
|---|---|---|---|
| `mundo_usgs.csv` | El mundo, M ≥ 4,5, del 25-11-2026 al 25-12-2026 | 490 | USGS |
| `japon_usgs.csv` | A menos de 400 km de 38,3° N 142,4° E, M ≥ 4,5, desde 1973 | 9.924 | USGS |
| `sur_espana_usgs.csv` | De 34,5° a 38,5° N y de 11° W a 0°, M ≥ 3, desde 1986. Con punto y coma, coma decimal, y fecha y hora separadas, a propósito | 3.124 | USGS |
| `sur_espana_emsc.csv` | La misma zona, M ≥ 3, desde 1998 | 4.874 | EMSC |

Los ejercicios con Hualien (Taiwán) usan `orangecontrib/orange_gualbe_eqp/tutorials/hualien.csv`, que
viene con el add-on.

## Licencias y citas

- **USGS**: dominio público. U.S. Geological Survey, Advanced National Seismic System (ANSS) Comprehensive
  Catalog. https://doi.org/10.5066/F7MS3QZH
- **EMSC**: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). EMSC-CSEM, SeismicPortal,
  https://www.seismicportal.eu. Se ha cambiado el formato (columnas, y redondeo de la posición, la
  profundidad y la magnitud), no los sismos.
