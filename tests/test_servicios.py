# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""El cliente de los servicios sísmicos, sin red: respuestas reales recortadas y un servicio de
mentira con sus límites, sus fallos y sus rarezas."""
import os

import numpy as np
import requests

from _servicio import Respuesta, cliente
from _util import DIA, T0, carpeta, catalogo, check, fin, lanza, parecido
from orangecontrib.orange_gualbe_eqp.core import fdsn, imports
from orangecontrib.orange_gualbe_eqp.core.cancel import Cancelled
from orangecontrib.orange_gualbe_eqp.core.catalog import from_table
from orangecontrib.orange_gualbe_eqp.core.geo import Zone
from orangecontrib.orange_gualbe_eqp.i18n import LocalizedError

fdsn._sleep = lambda s, stop=None: fdsn.check(stop)          # sin esperas de verdad

# -- respuestas reales, copiadas de cada servicio el 25-12-2026
FDSN = ("#EventID|Time|Latitude|Longitude|Depth/km|Author|Catalog|Contributor|ContributorID|MagType|"
        "Magnitude|MagAuthor|EventLocationName")
REALES = {
    "EMSC": FDSN + "\n20240402_0000281|2024-04-02T23:58:09.98Z|23.8719|121.6135|20.0|EMSC|EMSC-RTS|EMSC|"
            "1641639|mw|7.4|EMSC|TAIWAN\n",
    "GEOFON": FDSN + "|EventType\ngfz2024gnxm|2024-04-02T23:58:10.67|23.88|121.678|29.0|||GFZ|gfz2024gnxm|"
              "Mw|7.36||Taiwan|\n",
    "INGV": FDSN.replace("/km", "/Km") + "|EventType\n38091471|2024-04-02T23:58:10.128000|23.6742|121.849|"
            "14.8|SURVEY-INGV-A||||Mwpd|7.3|--|Taiwan [Sea]|earthquake\n",
    "ISC": FDSN + "|EventType\n637103828|2024-04-02T23:58:11.005|23.8366|121.6488|30.6|ISC|ISC|ISC|639332662|"
           "MW|7.37|GCMT|Taiwan|earthquake\n# TAP       Central Weather Bureau (CWB)\n",
    "SCEDC": "#EventID  | Time                | Latitude | Longtitude   | Depth/km | Author | Catalog | ET | GT"
             "   | MagType | Magnitude | MagAuthor | EventLocationName\n38463551 | 2024/04/02 23:58:10.2600 | "
             "23.92833 | 121.7050000 |  2.37    | CI     | SCEDC   | qb | l |   w     |  7.40     | CI        "
             "|   23.8 km (  14.8 mi) NE\n\n# of events : 1\n",
    "USGS": "time,latitude,longitude,depth,mag,magType,nst,gap,dmin,rms,net,id,updated,place,type,"
            "horizontalError,depthError,magError,magNst,status,locationSource,magSource\n"
            "2024-04-02T23:58:12.173Z,23.8356,121.5976,40,7.4,mww,,,,,us,us7000m9g4,2024-06-01T00:00:00Z,"
            "\"15 km S of Hualien City, Taiwan\",earthquake,,,,,reviewed,us,us\n"}
for nombre, texto in REALES.items():
    c = fdsn.parse(texto)
    check(len(c) == 1 and abs(c.time[0] - 1712102290) < 3 and abs(c.lat[0] - 23.8) < .2
          and abs(c.lon[0] - 121.7) < .2 and abs(c.mag[0] - 7.4) < .11 and c.depth[0] > 2
          and c.magnitude_type[0].startswith("mw") and c.id[0] and c.place[0],
          "%s: %s %s M%s %s" % (nombre, c.time[0], c.magnitude_type[0], c.mag[0], c.event_type[0]))
check(fdsn.parse(REALES["SCEDC"]).event_type[0] == "quarry blast", "SCEDC: qb es una voladura")
check(fdsn.parse(REALES["USGS"]).place[0] == "15 km S of Hualien City, Taiwan", "USGS: comas en el lugar")
check(len(fdsn.parse("")) == 0 and len(fdsn.parse(FDSN + "\n")) == 0, "vacío o solo cabecera: sin sismos")
for roto in ("Options for box search have not been set correctly", "<!DOCTYPE html><html>mantenimiento</html>",
             '{"type":"FeatureCollection"}', FDSN + "\nroto\nroto\n"):
    lanza(fdsn.ServiceError, lambda r=roto: fdsn.parse(r), "respuesta 200 que no es un catálogo",
          "not a catalogue")

# -- bajar entero, partiendo, de cada servicio
AHORA = T0 + 4000 * DIA
cat = catalogo(6000, 3650, zona=(-30, 30, 100, 260))
for clave in fdsn.SERVICES:
    dos_mil = max(T0, fdsn.Request(clave, 0).start)
    en = cat.time >= dos_mil
    c, s = cliente(cat, limite=900)
    d = fdsn.Downloader(carpeta(), c, lambda: AHORA)
    fdsn.SERVICES[clave].limit = 900
    p = fdsn.Request(clave, T0, None, 3.5, Zone("rectangle", south=-20, north=20, west=150, east=-140))
    visto = []
    r = d.run(p, progress=visto.append)
    esperado = en & (cat.mag >= 3.5) & p.zone.contains(cat.lat, cat.lon)
    check(len(r) == esperado.sum() and np.allclose(r.time, cat.time[esperado], atol=.01),
          "%s: %d sismos sobre el meridiano 180, en %d peticiones" % (clave, len(r), len(s.urls)))
    check(r.end == AHORA and r.start == dos_mil and r.known_period and visto[-1] == 1,
          "%s: el periodo observado llega hasta ahora" % clave)
check(any("eq" not in k and k == "quarry blast" for k in r.event_type), "y los tipos de suceso se conservan")

p = fdsn.Request("isc", T0, T0 + 3000 * DIA, None, Zone("circle", lat=0, lon=179, km=2500))
c, s = cliente(cat)
r = fdsn.Downloader(carpeta(), c, lambda: AHORA).run(p)
esperado = (cat.time <= T0 + 3000 * DIA) & p.zone.contains(cat.lat, cat.lon)
check(len(r) == esperado.sum() and all("radius" not in u for u in s.urls),
      "círculo: se pide su rectángulo y se recorta aquí (%d)" % len(r))
check(len(s.urls) <= 8, "ocho años en %d peticiones, no una por día" % len(s.urls))

# -- caché
fdsn.SERVICES["usgs"].limit = 20000
hoy = [AHORA]
sitio = carpeta()
p = fdsn.Request("usgs", T0)
c, s = cliente(cat)
d = fdsn.Downloader(sitio, c, lambda: hoy[0])
check(d.stored(p) is None, "nada guardado al principio")
r1 = d.run(p)
n = len(s.urls)
r2 = d.run(p)
check(len(s.urls) == n and len(r2) == len(r1), "la segunda vez no hay red")
r3, listo = fdsn.Downloader(sitio, None, lambda: hoy[0]).stored(p)
check(listo and len(r3) == len(r1) and r3.end == r1.end, "al abrir se lee del disco, sin red")
hoy[0] += 2 * DIA
r2 = d.run(p)
check(n < len(s.urls) <= n + 4 and r2.end == hoy[0], "dos días después se pide solo lo que falta (%d)"
      % (len(s.urls) - n))
n = len(s.urls)
d.run(p, refresh=True)
check(len(s.urls) > n, "y se puede volver a bajar entero")
check(fdsn.cache_size(sitio) > 1000, "ocupa %d kB" % (fdsn.cache_size(sitio) / 1024))
with open(os.path.join(sitio, "del-usuario.txt"), "w") as f:
    f.write("x")
trozo = [f for f in os.listdir(os.path.join(sitio, p.key)) if f.endswith(".gz")][0]
with open(os.path.join(sitio, p.key, trozo), "wb") as f:
    f.write(b"roto")
check(d.stored(p) is None, "una caché rota no se usa")
fdsn.clear_cache(sitio)
check(os.listdir(sitio) == ["del-usuario.txt"], "borrar la caché no toca nada más")

# -- parar y seguir
parar = [False]
c, s = cliente(cat, limite=500, antes=lambda i, u: parar.__setitem__(0, i > 12))
fdsn.SERVICES["usgs"].limit = 500
d = fdsn.Downloader(carpeta(), c, lambda: AHORA)
lanza(Cancelled, lambda: d.run(p, should_stop=lambda: parar[0]), "se para a mitad")
medio, listo = d.stored(p)
check(not listo and 0 < len(medio) < len(cat) and medio.end < AHORA,
      "lo bajado se conserva, con el periodo que cubre (%d)" % len(medio))
s.antes, primeras = None, len(s.urls)
r = d.run(p)
check(len(r) == len(cat) and len(s.urls) - primeras < primeras + 12, "y al seguir se completa")

# -- fallos del servicio
def con(antes, **kw):
    c, s = cliente(cat, antes=antes, **kw)
    return fdsn.Downloader(carpeta(), c, lambda: AHORA), s


fdsn.SERVICES["usgs"].limit = 20000
d, s = con(lambda i, u: Respuesta(503) if i in (1, 3) else Respuesta(429, headers={"Retry-After": "7"})
           if i == 4 else None)
check(len(d.run(p)) == len(cat), "se recupera de errores pasajeros (503 y 429)")
d, s = con(lambda i, u: Respuesta(503))
lanza(fdsn.ServiceError, lambda: d.run(p), "servicio caído", "error 503")
check(len(s.urls) == 3, "tras tres intentos, sin insistir más")


def sin_red(i, u):
    raise requests.ConnectionError("no")


lanza(fdsn.ServiceError, lambda: con(sin_red)[0].run(p), "sin red", "No connection with USGS")


def tarda(i, u):
    q = dict(x.split("=") for x in u.split("?")[1].split("&"))
    a, b = (fdsn.parse_times([q[k].replace("%3A", ":")])[0][0] for k in ("starttime", "endtime"))
    if b - a > 30 * DIA:
        raise requests.ReadTimeout("lento")


g = fdsn.Request("geofon", T0 + 3000 * DIA, T0 + 3300 * DIA, 4)
d, s = con(tarda)
r = d.run(g)
check(len(r) == ((cat.time >= g.start) & (cat.time <= g.end) & (cat.mag >= 4)).sum(),
      "si no contesta a tiempo se piden trozos menores (%d peticiones)" % len(s.urls))
d, s = con(lambda i, u: Respuesta(text="<html>Estamos de mantenimiento</html>") if "query" in u else None)
lanza(fdsn.ServiceError, lambda: d.run(p), "página web en lugar de datos", "mantenimiento")
d, s = con(lambda i, u: Respuesta(400, "Bad starttime value"))
lanza(fdsn.ServiceError, lambda: d.run(p), "petición rechazada", "Bad starttime")
check(len(s.urls) == 1, "que no se repite")
d, s = con(lambda i, u: Respuesta(302, headers={"Location": "https://otro.sitio/x"}))
lanza(fdsn.ServiceError, lambda: d.run(p), "redirección a otro servidor", "not allowed")
d, s = con(lambda i, u: Respuesta(text='{"count":900000}') if "count" in u else None)
lanza(fdsn.ServiceError, lambda: d.run(p), "demasiados sismos", "900,000")
check(len(s.urls) == 1, "y se sabe antes de bajar nada")
muchos = catalogo(300, .01)
c, s = cliente(muchos, limite=100)
lanza(fdsn.ServiceError, lambda: fdsn.Downloader(carpeta(), c, lambda: AHORA).run(
    fdsn.Request("isc", T0, T0 + DIA)), "más del límite en una hora", "one hour")
lanza(fdsn.ServiceError, lambda: con(None)[0].run(fdsn.Request("usgs", AHORA + DIA)), "periodo futuro", "start")
r = con(lambda i, u: Respuesta(204))[0].run(fdsn.Request("isc", T0, None, 9.5))
check(len(r) == 0 and r.known_period and r.end == AHORA, "sin sismos: catálogo vacío, periodo conocido")
check(fdsn.Request("emsc", 0).start == 883612800.0, "EMSC empieza en 1998: lo anterior no es calma")

# -- ficheros del usuario
sitio = carpeta()


def fichero(nombre, texto, cod="utf-8"):
    ruta = os.path.join(sitio, nombre)
    with open(ruta, "w", encoding=cod, newline="") as f:
        f.write(texto)
    return from_table(imports.read(ruta))


c, _ = fichero("ign.csv", "Evento;Fecha;Hora;Latitud;Longitud;Prof. (Km);Inten.;Mag.;Tipo Mag.;Localización\n"
               "es2024abc;03/02/2024;04:05:06;36.51;-7.52;12;;3.2;4;SW CABO SAN VICENTE\n"
               "es2024abd;04/02/2024;14:05:06;37.51;-3.52;;II;2.1;4;NE GRANADA.GR\n", "latin-1")
check(len(c) == 2 and c.time[0] == 1706933106 and c.place[1] == "NE GRANADA.GR" and np.isnan(c.depth[1]),
      "CSV del IGN de España, en latin-1")
c, _ = fichero("csn.csv", "Catálogo\nCentro Sismológico Nacional\n\nFecha UTC,Latitud,Longitud,Profundidad [Km],"
               "Magnitud,Referencia Geográfica\n2010-02-27 06:34:08,-36.29,-73.239,30.1,8.8 Mw,\"Cobquecura, a 63 km\"\n"
               "2010-02-28 06:34:08,-36.29,-73.239,30.1,5.8,x\n")
check(len(c) == 2 and c.mag[1] == 5.8, "con título antes de la cabecera")
check(c.mag[0] == 8.8 and c.magnitude_type[0] == "mw", "«8.8 Mw»: la magnitud y su tipo van juntos")
c, _ = fichero("orange.csv", "time,lat,lon,mag\ntime,continuous,continuous,discrete\n,,,class\n"
               "2010-02-27 06:34:08,1,2,5\n")
check(len(c) == 1 and c.mag[0] == 5, "cabecera de tres filas de Orange")
c, _ = fichero("usgs.csv", REALES["USGS"])
check(len(c) == 1 and c.id[0] == "us7000m9g4", "el CSV de la web del USGS")
lanza(LocalizedError, lambda: fichero("a.csv", ""), "fichero vacío", "empty")
lanza(LocalizedError, lambda: fichero("a.csv", "hola\nadiós\n"), "que no es una tabla", "cannot be told")
lanza(LocalizedError, lambda: fichero("a.csv", "x,y\n1,2\n"), "sin las columnas necesarias", "date")
lanza(LocalizedError, lambda: imports.read(os.path.join(sitio, "nada.csv")), "que no existe", "does not exist")
fin()
