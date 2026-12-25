# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Baja los catálogos de los ejercicios a manual/datos. Es lo único del manual que usa la red.

    python datos.py CARPETA_TEMPORAL        (con el Python de Orange)

Los servicios corrigen los sismos pasados: si se repite, cambian las cifras del manual, y hay que
volver a pasar ejercicios.py y revisar los textos. Lo que hay se bajó el 25 de diciembre de 2026.
"""
import calendar
import csv
import os
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", ".."))

from orangecontrib.orange_gualbe_eqp.core import fdsn  # noqa: E402
from orangecontrib.orange_gualbe_eqp.core.geo import Zone  # noqa: E402

DATOS = os.path.join(AQUI, "..", "datos")
HOY = "2026-12-25"
SUR = dict(south=34.5, north=38.5, west=-11, east=0)
COLUMNAS = ("time", "latitude", "longitude", "depth", "mag", "magType", "place", "type", "id")
#: fichero -> servicio, desde, magnitud, zona
CATALOGOS = {
    "mundo_usgs": ("usgs", "2026-11-25", 4.5, Zone()),
    "japon_usgs": ("usgs", "1973-01-01", 4.5, Zone("circle", lat=38.3, lon=142.4, km=400)),
    "sur_espana_emsc": ("emsc", "1998-01-01", 3.0, Zone("rectangle", **SUR)),
    "sur_espana_usgs": ("usgs", "1986-01-01", 3.0, Zone("rectangle", **SUR))}


def segundos(dia):
    return float(calendar.timegm(time.strptime(dia, "%Y-%m-%d")))


def n(v, cifras):
    return "" if v != v else ("%.*f" % (cifras, v)).rstrip("0").rstrip(".")


def filas(cat):
    for i in range(len(cat)):
        t = round(cat.time[i])
        yield (time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t)), n(cat.lat[i], 4),
               n(cat.lon[i], 4), n(cat.depth[i], 1), "%.1f" % cat.mag[i], cat.magnitude_type[i],
               cat.place[i], cat.event_type[i], cat.id[i])


def espanol(fila):
    """La misma fila como la escribe una hoja de cálculo en español."""
    t, lat, lon, prof, mag, tipo, lugar, _, id_ = fila
    coma = [v.replace(".", ",") for v in (lat, lon, prof, mag)]
    return (id_, "%s/%s/%s" % (t[8:10], t[5:7], t[:4]), t[11:19], *coma, tipo, lugar)


def main():
    os.makedirs(DATOS, exist_ok=True)
    for nombre, (servicio, desde, mag, zona) in CATALOGOS.items():
        cat = fdsn.Downloader(sys.argv[1]).run(
            fdsn.Request(servicio, segundos(desde), segundos(HOY), mag, zona))
        with open(os.path.join(DATOS, nombre + ".csv"), "w", encoding="utf-8", newline="") as f:
            if nombre == "sur_espana_usgs":
                w = csv.writer(f, delimiter=";", lineterminator="\n")
                w.writerow(("Evento", "Fecha", "Hora UTC", "Latitud", "Longitud",
                            "Profundidad (km)", "Magnitud", "Tipo mag.", "Localización"))
                w.writerows(map(espanol, filas(cat)))
            else:
                w = csv.writer(f, lineterminator="\n")
                w.writerow(COLUMNAS)
                w.writerows(filas(cat))
        print(nombre, len(cat), "sismos")


if __name__ == "__main__":
    main()
