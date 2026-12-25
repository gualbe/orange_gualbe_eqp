# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Un servicio sísmico de mentira, con las rarezas que tenían los de verdad el 25-12-2026."""
import re
import time
from urllib.parse import parse_qs, urlsplit

import numpy as np

import _util  # noqa: F401  (primero: pone el add-on en la ruta)
from orangecontrib.orange_gualbe_eqp.core import fdsn
from orangecontrib.orange_gualbe_eqp.core.catalog import parse_times
from orangecontrib.orange_gualbe_eqp.core.geo import wrap


class Respuesta:
    def __init__(self, code=200, text="", headers=None):
        self.status_code, self._text, self.headers = code, text, headers or {}

    def iter_content(self, size):
        data = self._text.encode("utf-8")
        for i in range(0, len(data), size):
            yield data[i:i + size]

    def close(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass


class Sesion:
    """Responde desde un catálogo. ``antes(n, url)`` puede devolver o lanzar otra cosa."""

    def __init__(self, cat, limite=20000, antes=None, lento=0):
        self.cat, self.limite, self.antes, self.lento = cat, limite, antes, lento
        self.urls = []

    def request(self, method, url, **_):
        self.urls.append(url)
        if self.lento:
            time.sleep(self.lento)
        if self.antes is not None:
            otra = self.antes(len(self.urls), url)
            if otra is not None:
                return otra
        q = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
        host = urlsplit(url).hostname
        c = self.cat
        a, b = (parse_times([q[k]])[0][0] for k in ("starttime", "endtime"))
        w = (c.time >= a) & (c.time <= b)
        if "minmagnitude" in q:
            w &= c.mag >= float(q["minmagnitude"]) - 1e-9
        if "minlatitude" in q:
            s, n, o, e = (float(q[k]) for k in ("minlatitude", "maxlatitude", "minlongitude",
                                                "maxlongitude"))
            assert -180 <= o < e <= 180, "los servicios no entienden esa caja"
            w &= (c.lat >= s) & (c.lat <= n) & (wrap(c.lon) >= o) & (wrap(c.lon) <= e)
        i = np.flatnonzero(w)
        if url.split("?")[0].endswith("/count"):
            if "seismicportal" in host:
                return Respuesta(text='<?xml version="1.0"?>\n<Counts>\n<Events>\n%d\n\n</Events>\n'
                                      '</Counts>' % len(i))
            if "usgs" in host:
                return Respuesta(text='{"count":%d,"maxAllowed":20000}' % len(i))
            return Respuesta(text="<!DOCTYPE html>\n<html><head></head></html>")
        if len(i) > self.limite:
            return Respuesta(400, "Error 400: Bad Request\n\n%d matching events exceeds search "
                                  "limit of %d. Modify the search to match fewer events." % (
                                      len(i), self.limite)) if "usgs" in host else Respuesta(413)
        if not len(i) and "usgs" not in host and "scedc" not in host:
            return Respuesta(204)
        return Respuesta(text=FORMATOS.get(host.split(".")[-2] if "scedc" not in host
                                           else "scedc", _fdsn)(c, i[::-1]))


def _hora(t, sep="-", t_="T"):
    return time.strftime("%%Y%s%%m%s%%d%s%%H:%%M:%%S" % (sep, sep, t_), time.gmtime(np.floor(t))) \
        + ("%.3f" % (t % 1 if t % 1 < .9995 else .999))[1:]


def _fdsn(c, i):
    filas = ["#EventID|Time|Latitude|Longitude|Depth/km|Author|Catalog|Contributor|ContributorID|"
             "MagType|Magnitude|MagAuthor|EventLocationName|EventType"]
    for j in i:
        filas.append("%s|%s|%.4f|%.4f|%.1f|A|B|C|1|Mw|%.1f|--|Taiwan|earthquake" % (
            "e%d" % j, _hora(c.time[j]), c.lat[j], c.lon[j], c.depth[j], c.mag[j]))
    return "\n".join(filas + ["# comentario al final"]) + "\n"


def _usgs(c, i):
    filas = ["time,latitude,longitude,depth,mag,magType,nst,gap,dmin,rms,net,id,updated,place,type,"
             "horizontalError,depthError,magError,magNst,status,locationSource,magSource"]
    for j in i:
        filas.append('%sZ,%.4f,%.4f,%.1f,%.1f,mww,,,,,us,us%d,2024-01-01T00:00:00.000Z,"15 km S of '
                     'Hualien City, Taiwan",earthquake,,,,,reviewed,us,us' % (
                         _hora(c.time[j]), c.lat[j], c.lon[j], c.depth[j], c.mag[j], j))
    return "\n".join(filas) + "\n"


def _scedc(c, i):
    filas = ["#EventID  | Time                | Latitude | Longtitude   | Depth/km | Author | Catalog"
             " | ET | GT   | MagType | Magnitude | MagAuthor | EventLocationName"]
    for j in i:
        filas.append("%d | %s0 | %.5f | %.7f |  %.2f    | CI     | SCEDC   | %s | l |   w     |  %.2f"
                     "     | CI        |   23.8 km (  14.8 mi) NE (az=  34.6) from Inyokern, CA" % (
                         j, _hora(c.time[j], "/", " "), c.lat[j], c.lon[j], c.depth[j],
                         "qb" if j % 10 == 0 else "eq", c.mag[j]))
    return "\n".join(filas + ["", "# of events : %d" % len(i)]) + "\n"


FORMATOS = {"usgs": _usgs, "scedc": _scedc}


def cliente(cat, **kw):
    """(Client sin pausas, sesión)."""
    s = Sesion(cat, **kw)
    return fdsn.Client(s, pause=0), s
