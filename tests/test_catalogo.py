# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Leer catálogos de tablas de todo tipo, y la geometría de las zonas."""
import json

import numpy as np
from Orange.data import (ContinuousVariable, DiscreteVariable, Domain, StringVariable, Table,
                         TimeVariable)

from _util import DIA, T0, catalogo, check, fin, lanza, parecido
from orangecontrib.orange_gualbe_eqp.core import catalog as c, geo
from orangecontrib.orange_gualbe_eqp.i18n import LocalizedError


def textos(**columnas):
    n = len(next(iter(columnas.values())))
    metas = [StringVariable(k.replace("_", " ")) for k in columnas]
    m = np.empty((n, len(metas)), object)
    for i, v in enumerate(columnas.values()):
        m[:, i] = v
    return Table.from_numpy(Domain([], metas=metas), np.empty((n, 0)), metas=m)


# -- distancias y zonas -------------------------------------------------------------------------
parecido(geo.distance(0, 0, 0, 1), np.pi * 6371 / 180, "un grado en el ecuador: 111,195 km", 1e-9)
parecido(geo.distance(0, 179.5, 0, -179.5), np.pi * 6371 / 180, "sobre el meridiano 180", 1e-6)
parecido(geo.distance(90, 0, -90, 33), np.pi * 6371, "de polo a polo", 1e-6)
parecido(geo.distance(36.12, -86.67, 33.94, -118.40), 2886.4444, "Nashville a Los Ángeles", .01)
z = geo.Zone("rectangle", south=-25, north=-15, west=170, east=-175)
check(list(z.contains([-20] * 5, [175, -178, 185, 160, -170])) == [True, True, True, False, False],
      "rectángulo que cruza el meridiano 180")
check(z.boxes() == [(-25, -15, 170, 180), (-25, -15, -180, -175)], "que se pide en dos mitades")
z = geo.Zone("rectangle", south=0, north=1, west=170, east=190)
check(z.west == 170 and z.east == -170, "y se puede escribir con longitudes de más de 180")
z = geo.Zone("rectangle", south=0, north=1, west=170, east=180)
check(z.contains([.5, .5], [180, -180]).all() and len(z.boxes()) == 1, "180 y −180 son lo mismo")
check(geo.Zone("rectangle", south=-90, north=90, west=0, east=360).contains([5], [-3])[0],
      "de 0 a 360 es todo")
z = geo.Zone("circle", lat=-20, lon=179.5, km=300)
rng = np.random.default_rng(0)
la, lo = rng.uniform(-30, -10, 20000), rng.uniform(165, 195, 20000)
dentro = geo.distance(la, lo, -20, 179.5) <= 300
cajas = np.zeros(20000, bool)
for s, n, w, e in z.boxes():
    x = geo.wrap(lo)
    cajas |= (la >= s) & (la <= n) & (x >= w) & (x <= e)
check((z.contains(la, lo) == dentro).all() and cajas[dentro].all() and len(z.boxes()) == 2,
      "las cajas de un círculo lo contienen entero")
check(geo.Zone("circle", lat=89, lon=0, km=500).boxes()[0][2:] == (-180, 180),
      "un círculo sobre el polo abarca todas las longitudes")
for malo in (dict(kind="rectangle", south=5, north=5), dict(kind="rectangle", south=0, north=95),
             dict(kind="circle", lat=95), dict(kind="circle", km=0),
             dict(kind="rectangle", south=0, north=1, west=5, east=5),
             dict(kind="circle", lat=float("nan"))):
    lanza(LocalizedError, lambda m=malo: geo.Zone(**m), "zona imposible %s" % malo)
check(geo.span([170, 175, -170]) == (170.0, 190.0) and geo.span([5]) == (5.0, 5.0),
      "el menor arco que contiene los sismos")
check(json.loads(json.dumps(z.as_dict())) == z.as_dict()
      and geo.Zone.from_dict(z.as_dict()).km == 300, "la zona se guarda y se recupera")
for e in ("110m", "50m", "10m"):
    a = geo.coast(e)
    check(len(a) > 100 and all(np.abs(r[:, 0]).max() <= 180.01 and np.abs(r[:, 1]).max() <= 90.01
                               for r in a), "costas %s: %d contornos" % (e, len(a)))

# -- fechas ------------------------------------------------------------------------------------
DIC = 1387551135.0               # 2013-12-20 14:52:15
for t in ("2013-12-20T14:52:15Z", "2013/12/20 14:52:15", "2013-12-20 14:52:15.000", "20/12/2013 14:52:15",
          "12/20/2013 14:52:15", "2013-12-20T16:52:15+02:00", "2013-12-20 02:52:15 PM", "20-12-2013 14:52:15",
          "2013-12-20T07:52:15-0700"):
    parecido(c.parse_times([t])[0], [DIC], "fecha «%s»" % t, 1e-6)
parecido(c.parse_times([DIC])[0], [DIC], "segundos desde 1970")
parecido(c.parse_times([DIC * 1000])[0], [DIC], "milisegundos")
parecido(c.parse_times(["20131220"])[0], [DIC - (14 * 3600 + 52 * 60 + 15)], "AAAAMMDD")
parecido(c.parse_times([2000.5])[0], [T0 + 183 * DIA], "año decimal")
parecido(c.parse_times(["1755-11-01"])[0], [-6758467200.0], "anterior a 1970: Lisboa, 1755", 1)
parecido(c.parse_times(["2013-12-20 14:52:15"], offset_hours=-3)[0], [DIC + 3 * 3600],
         "hora local de UTC−3")
parecido(c.parse_times(["2013-12-20T14:52:15Z"], offset_hours=-3)[0], [DIC], "salvo si dice que es UTC")
v, dudoso = c.parse_times(["01/02/2013", "03/04/2013"])
check(dudoso and v[0] == 1359676800.0, "día y mes dudosos: día primero, y se avisa")
check(not c.parse_times(["01/02/2013", "13/02/2013"])[1], "un 13 lo aclara")
check(c.parse_times(["01/02/2013"], day_first=False)[0][0] == 1357084800.0, "o lo elige el usuario")
check(np.isnan(c.parse_times(["", "ayer", "2013-02-31", "2013-13-01", "?", None])[0]).all(),
      "lo que no es una fecha, falta")

# -- reconocer columnas ------------------------------------------------------------------------
for nombres, esperado in (
        (["time", "latitude", "longitude", "depth", "mag", "magType", "nst", "gap", "dmin", "rms", "net", "id",
          "updated", "place", "type", "horizontalError", "depthError", "magError", "magNst", "status"],
         dict(time="time", latitude="latitude", longitude="longitude", depth="depth", magnitude="mag",
              magnitude_type="magType", event_type="type", place="place", id="id")),
        (["Evento", "Fecha", "Hora", "Latitud", "Longitud", "Prof. (Km)", "Inten.", "Mag.", "Tipo Mag.",
          "Localización"],
         dict(id="Evento", time="Fecha", hour="Hora", latitude="Latitud", longitude="Longitud",
              depth="Prof. (Km)", magnitude="Mag.", magnitude_type="Tipo Mag.", place="Localización")),
        (["Fecha UTC", "Latitud", "Longitud", "Profundidad [Km]", "Magnitud", "Referencia Geográfica"],
         dict(time="Fecha UTC", latitude="Latitud", longitude="Longitud", depth="Profundidad [Km]",
              magnitude="Magnitud", place="Referencia Geográfica")),
        (["Date", "Time", "Lat", "Lon", "Depth(km)", "Mw"],
         dict(time="Date", hour="Time", latitude="Lat", longitude="Lon", depth="Depth(km)", magnitude="Mw")),
        (["Time", "Latitude", "Longitude", "Depth", "Magnitude", "Magnitude Type", "Event Type", "Place", "Event ID"],
         dict(time="Time", latitude="Latitude", longitude="Longitude", depth="Depth", magnitude="Magnitude",
              magnitude_type="Magnitude Type", event_type="Event Type", place="Place", id="Event ID"))):
    g = c.guess_columns(nombres)
    check(g == esperado, "columnas de %s… %s" % (nombres[:3], "" if g == esperado else g))

# -- de tabla a catálogo ------------------------------------------------------------------------
t = textos(Fecha=["20/12/2013", "19/12/2013", "", "21/12/2013", "22/12/2013"],
           Hora=["14:52:15", "01:00:00", "1:00:00", "3:00:00", "4:00:00"],
           Latitud=["36,5", "37,25", "36", "95", "36"], Longitud=["-7,5", "350", "-7", "-7", "-8"],
           Magnitud=["3,2", "2,8", "3", "3", ""])
cat, notas = c.from_table(t)
check(len(cat) == 3 and list(cat.rows) == [1, 0, 4], "se ordena y se dejan fuera las filas ilegibles")
parecido(cat.lat, [37.25, 36.5, 36], "coma decimal")
parecido(cat.lon, [-10, -7.5, -8], "longitudes de 0 a 360")
check(np.isnan(cat.mag[2]) and np.isnan(cat.depth).all(), "sin magnitud o sin profundidad: falta")
check(len(notas) == 3 and "1 row" in str(notas[0]), "y se avisa de todo (%s)" % "; ".join(map(str, notas)))
lanza(c.SwappedError, lambda: c.from_table(textos(time=["2000-01-01"] * 3, lat=["121", "122", "120"],
                                                  lon=["24"] * 3, mag=["5"] * 3)),
      "coordenadas intercambiadas", "swapped")
cat, _ = c.from_table(textos(time=["2000-01-01"] * 3, lat=["121", "122", "120"], lon=["24"] * 3,
                             mag=["5"] * 3), swap=True)
parecido(cat.lat, [24] * 3, "y se pueden cambiar de sitio")
for falta, texto in (("time", "date"), ("lat", "latitude"), ("mag", "magnitude")):
    k = dict(time=["2000-01-01"], lat=["1"], lon=["2"], mag=["3"])
    k["otra"] = k.pop(falta)
    lanza(c.CatalogError, lambda k=k: c.from_table(textos(**k)), "sin columna de " + falta, texto)
lanza(c.CatalogError, lambda: c.from_table(textos(time=["hola"], lat=["1"], lon=["2"], mag=["3"])),
      "ninguna fecha legible", "No date")
lanza(c.CatalogError, lambda: c.from_table(None), "sin datos")

# columnas numéricas que Orange leyó como categóricas
d = Domain([TimeVariable("time", have_date=True, have_time=True), DiscreteVariable("lat", values=("-20", "20")),
            ContinuousVariable("lon"), DiscreteVariable("mag", values=("5", "6"))])
cat, _ = c.from_table(Table.from_numpy(d, [[T0, 0, 7, 1], [T0 + 1, 1, 8, np.nan]]))
parecido(cat.lat, [-20, 20], "latitudes que Orange tomó por categorías")
parecido(cat.mag, [6, np.nan], "y magnitudes")

# -- ida y vuelta -------------------------------------------------------------------------------
cat = catalogo(200)
cat.place[:] = "Hualien"
cat.magnitude_type[:100] = "mw"
cat.recipe = {"source": "USGS", "steps": [{"step": "download"}]}
t = c.to_table(cat)
json.dumps(t.attributes[c.KEY])
otra, notas = c.from_table(t)
check(all(np.array_equal(getattr(cat, k), getattr(otra, k)) for k in ("time", "lat", "lon", "mag", "depth",
      "place", "magnitude_type")) and not notas, "ida y vuelta sin pérdidas")
check(otra.known_period and (otra.start, otra.end) == (cat.start, cat.end)
      and otra.recipe["source"] == "USGS", "con su periodo observado y su receta")
media, _ = c.from_table(t[:100])
check(not media.known_period and media.end == media.time[-1] and "edited" in str(media.recipe),
      "si alguien recorta la tabla, el periodo observado ya no vale")
extra = [(DiscreteVariable("Kind", values=("a", "b")), np.zeros(len(otra)))]
s = c.rows_of(t, otra.subset(otra.mag > 3.5).step("cut", mc=3.5), )
check(len(s) == (cat.mag > 3.5).sum() and s.domain == t.domain
      and c.from_table(s)[0].last_step("cut")["mc"] == 3.5 and c.from_table(s)[0].known_period,
      "un filtro del add-on sí conserva el periodo")
s = c.rows_of(t, otra, extra)
s = c.rows_of(s, otra, extra)
check([v.name for v in s.domain.metas[-2:]] == ["Kind", "Kind (1)"] and s.metas.shape[1] == 6,
      "columnas añadidas, sin repetir nombre")
vacio, _ = c.from_table(c.to_table(catalogo(0)))
check(len(vacio) == 0 and vacio.known_period, "un catálogo vacío es un catálogo")
fin()
