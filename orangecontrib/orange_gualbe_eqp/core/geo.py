# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Geometría sobre la esfera: distancias, zonas (también sobre el meridiano 180) y cajas."""
import math

import numpy as np

from ..i18n import LocalizedError

EARTH_KM = 6371.0


def wrap(lon):
    """Longitudes en [-180, 180). Las que ya lo están no se tocan, ni en el último decimal."""
    lon = np.asarray(lon, float)
    return np.where((lon >= -180) & (lon < 180), lon, (lon + 180.0) % 360.0 - 180.0)


def unit(lat, lon):
    """Vectores unitarios, (n, 3)."""
    lat, lon = np.radians(lat), np.radians(lon)
    c = np.cos(lat)
    return np.stack([c * np.cos(lon), c * np.sin(lon), np.sin(lat)], axis=-1)


def distance(lat1, lon1, lat2, lon2):
    """Kilómetros por el círculo máximo (fórmula del semiverseno)."""
    lat1, lon1, lat2, lon2 = (np.radians(np.asarray(v, float)) for v in (lat1, lon1, lat2, lon2))
    h = np.sin((lat2 - lat1) / 2) ** 2 \
        + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_KM * np.arcsin(np.sqrt(np.clip(h, 0, 1)))


def chord(km):
    """Cuerda, con radio 1, de un arco de ``km``."""
    return 2 * np.sin(np.minimum(np.asarray(km, float) / (2 * EARTH_KM), math.pi / 2))


class Zone:
    """El mundo, un rectángulo o un círculo.

    En un rectángulo, ``west > east`` significa que cruza el meridiano 180.
    """

    def __init__(self, kind="world", south=-90.0, north=90.0, west=-180.0, east=180.0,
                 lat=0.0, lon=0.0, km=100.0):
        self.kind = kind
        values = [float(v) for v in (south, north, west, east, lat, lon, km)]
        if not all(map(math.isfinite, values)):
            raise LocalizedError("The zone has an empty value.")
        self.south, self.north, self.west, self.east, self.lat, self.lon, self.km = values
        if kind == "rectangle":
            if not -90 <= self.south < self.north <= 90:
                raise LocalizedError("The south of the zone must be below its north, and both "
                                     "between −90 and 90.")
            if self.east - self.west >= 360:
                self.west, self.east = -180.0, 180.0
            else:
                self.west = float(wrap(self.west))
                self.east = float(wrap(self.east))
                self.east = 180.0 if self.east == -180.0 else self.east
                if self.west == self.east:
                    raise LocalizedError("The west and the east of the zone are the same.")
        elif kind == "circle":
            if not -90 <= self.lat <= 90:
                raise LocalizedError("The latitude of the centre must be between −90 and 90.")
            if not 0 < self.km <= math.pi * EARTH_KM:
                raise LocalizedError("The radius must be more than 0 and at most 20,000 km.")
            self.lon = float(wrap(self.lon))
        elif kind != "world":
            raise ValueError(kind)

    def contains(self, lat, lon):
        lat, lon = np.asarray(lat, float), wrap(lon)
        if self.kind == "circle":
            return distance(lat, lon, self.lat, self.lon) <= self.km
        if self.kind == "world":
            return np.isfinite(lat) & np.isfinite(lon)
        inside = (lat >= self.south) & (lat <= self.north)
        if self.west > self.east:
            return inside & ((lon >= self.west) | (lon <= self.east))
        if self.west == -180.0 and self.east == 180.0:
            return inside & np.isfinite(lon)
        # 180 y −180 son el mismo sitio, y wrap deja −180
        return inside & (lon >= self.west) & (lon <= self.east) \
            | inside & (lon == -180.0) & (self.east == 180.0)

    def sample(self, n=4000):
        """Puntos repartidos por igual en un círculo, también cerca del borde: ``(lat, lon)``."""
        if self.kind != "circle":
            raise ValueError(self.kind)
        i = np.arange(n) + .5
        edge = np.arange(360) * math.pi / 180
        turn = np.r_[i * math.pi * (3 - math.sqrt(5)), edge]
        # área de un casquete: proporcional a 1 − cos(ángulo)
        top = 1 - math.cos(self.km * .999 / EARTH_KM)
        away = np.arccos(1 - np.r_[i / n, np.ones(360)] * top)
        lat0 = math.radians(self.lat)
        lat = np.arcsin(np.clip(math.sin(lat0) * np.cos(away)
                                + math.cos(lat0) * np.sin(away) * np.cos(turn), -1, 1))
        lon = np.arctan2(np.sin(turn) * np.sin(away) * math.cos(lat0),
                         np.cos(away) - math.sin(lat0) * np.sin(lat))
        return np.degrees(lat), wrap(np.degrees(lon) + self.lon)

    def boxes(self):
        """Rectángulos (sur, norte, oeste, este) que cubren la zona, sin cruzar el meridiano
        180; vacío si es el mundo entero."""
        if self.kind == "world":
            return []
        if self.kind == "rectangle":
            s, n, w, e = self.south, self.north, self.west, self.east
        else:
            angle = math.degrees(self.km / EARTH_KM)
            s, n = max(self.lat - angle, -90.0), min(self.lat + angle, 90.0)
            if s <= -90 or n >= 90:              # contiene un polo: todas las longitudes
                w, e = -180.0, 180.0
            else:
                half = math.degrees(math.asin(min(
                    math.sin(math.radians(angle)) / math.cos(math.radians(self.lat)), 1.0)))
                w, e = self.lon - half, self.lon + half
                if w < -180 or e > 180:
                    w, e = float(wrap(w)), float(wrap(e))
            # hacia fuera: el servicio redondea, y luego se filtra con exactitud
            s, n = max(math.floor(s * 1e3) / 1e3, -90.0), min(math.ceil(n * 1e3) / 1e3, 90.0)
            w, e = math.floor(w * 1e3) / 1e3, math.ceil(e * 1e3) / 1e3
            w, e = max(w, -180.0), min(e, 180.0)
        if w > e:
            return [(s, n, w, 180.0), (s, n, -180.0, e)]
        return [(s, n, w, e)]

    def as_dict(self):
        if self.kind == "world":
            return {"kind": "world"}
        names = ("south", "north", "west", "east") if self.kind == "rectangle" \
            else ("lat", "lon", "km")
        return dict(kind=self.kind, **{k: getattr(self, k) for k in names})

    @classmethod
    def from_dict(cls, d):
        return cls(**d)


def span(lon):
    """Oeste y este del menor arco que contiene las longitudes (este puede pasar de 180)."""
    lon = np.unique(wrap(np.asarray(lon, float)[np.isfinite(lon)]))
    if not len(lon):
        return -180.0, 180.0
    gaps = np.diff(np.r_[lon, lon[0] + 360])
    i = int(gaps.argmax())
    west = lon[(i + 1) % len(lon)]
    return float(west), float(west + 360 - gaps[i])


def coast(scale):
    """Costas de Natural Earth a escala ``110m``, ``50m`` o ``10m``: lista de anillos (n, 2) de
    longitud y latitud. Dominio público, https://www.naturalearthdata.com."""
    import os
    with np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "land.npz")) as f:
        steps, starts = f["points_" + scale], f["starts_" + scale]
    return [np.cumsum(r, axis=0) / 1000.0 for r in np.split(steps, starts[1:])]
