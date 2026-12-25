# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""El catálogo sísmico: de una tabla cualquiera a columnas conocidas, y al revés.

Dentro del add-on un catálogo es un ``Catalog``: columnas de numpy ordenadas por fecha, en UTC,
grados y kilómetros. Entre widgets viaja una tabla de Orange con columnas de nombre fijo, y en
``table.attributes[KEY]`` lo que no cabe en las filas: de dónde sale, qué se le ha hecho y,
sobre todo, qué periodo se ha observado. Sin ese periodo no se sabe si después del último sismo
hubo calma o es que ya no se miró.
"""
import copy
import re
import unicodedata
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from Orange.data import (ContinuousVariable, DiscreteVariable, Domain, StringVariable, Table,
                         TimeVariable)

from ..i18n import LocalizedError, LocalizedMessage
from .geo import Zone, span, wrap

KEY = "earthquake_catalog"
DAY = 86400.0
YEAR = 365.25 * DAY
ROLES = ("time", "hour", "latitude", "longitude", "depth", "magnitude", "magnitude_type",
         "event_type", "place", "id")
TIME, LAT, LON, DEPTH, MAG = "Time", "Latitude", "Longitude", "Depth", "Magnitude"
MAGTYPE, EVTYPE, PLACE, ID = "Magnitude Type", "Event Type", "Place", "Event ID"


class CatalogError(LocalizedError):
    """La tabla no se puede leer como un catálogo (el mensaje dice qué falta)."""


class Catalog:
    """Sismos ordenados por fecha. ``rows`` es la fila de cada uno en la tabla de origen."""

    TEXTS = ("magnitude_type", "event_type", "place", "id")

    def __init__(self, time, lat, lon, mag, depth=None, magnitude_type=None, event_type=None,
                 place=None, id=None, start=None, end=None, recipe=None, rows=None, gaps=()):
        time = np.asarray(time, float)
        n = len(time)
        order = np.argsort(time, kind="stable")
        self.time = time[order]
        self.lat, self.lon, self.mag = (np.asarray(v, float)[order] for v in (lat, lon, mag))
        self.depth = np.full(n, np.nan) if depth is None else np.asarray(depth, float)[order]
        given = dict(magnitude_type=magnitude_type, event_type=event_type, place=place, id=id)
        for name, values in given.items():
            values = np.full(n, "", object) if values is None else np.asarray(values, object)
            setattr(self, name, values[order])
        self.rows = (np.arange(n) if rows is None else np.asarray(rows))[order]
        # periodo observado; si no se conoce, del primer al último sismo
        self.known_period = start is not None and end is not None
        self.start = float(start) if start is not None else float(self.time[0]) if n else np.nan
        self.end = float(end) if end is not None else float(self.time[-1]) if n else np.nan
        #: tramos (desde, hasta) del periodo que no se observaron: lo que falta ahí no es calma
        self.gaps = [(float(a), float(b)) for a, b in gaps]
        self.recipe = recipe or {}

    def __len__(self):
        return len(self.time)

    def subset(self, which):
        """Los sismos de una máscara o de unos índices, con el mismo periodo y la misma receta."""
        which = np.asarray(which)
        out = copy.copy(self)
        for name in ("time", "lat", "lon", "mag", "depth", "rows") + self.TEXTS:
            setattr(out, name, getattr(self, name)[which])
        return out

    def step(self, name, **values):
        """Copia con un paso más en la receta."""
        out = copy.copy(self)
        out.recipe = copy.deepcopy(self.recipe)
        out.recipe.setdefault("steps", []).append(dict(step=name, **values))
        return out

    def last_step(self, name):
        for s in reversed(self.recipe.get("steps", [])):
            if s.get("step") == name:
                return s
        return None

    @property
    def spans(self):
        """Tramos observados, en orden: el periodo menos los huecos."""
        out, at = [], self.start
        for a, b in sorted(self.gaps):
            if b > at and a < self.end:
                if a > at:
                    out.append((at, a))
                at = max(at, b)
        if at < self.end or not out:
            out.append((at, max(self.end, at)))
        return out

    def observed(self, time):
        """Las fechas contadas solo con el tiempo observado, desde el comienzo del periodo."""
        time = np.asarray(time, float)
        out = np.zeros(time.shape)
        for a, b in self.spans:
            out += np.clip(time - a, 0, b - a)
        return out

    def piece(self, start, end):
        """Lo ocurrido en un tramo, como un catálogo aparte."""
        out = self.subset((self.time >= start) & (self.time <= end))
        out.start, out.end, out.gaps = start, end, []
        return out


# -- tabla de Orange ------------------------------------------------------------------------

def attributes(catalog):
    """Lo que acompaña a la tabla en ``table.attributes[KEY]``: solo tipos de JSON."""
    n = len(catalog)
    out = copy.deepcopy(catalog.recipe)
    out.update(version=1, rows=n,
               first=float(catalog.time[0]) if n else None,
               last=float(catalog.time[-1]) if n else None)
    out.pop("start", None)
    out.pop("end", None)
    if catalog.known_period:
        out.update(start=catalog.start, end=catalog.end)
    out.pop("gaps", None)
    if len(catalog.spans) > 1:
        out["gaps"] = [list(g) for g in catalog.gaps]
    return out


def _discrete(name, values):
    known = sorted({v for v in values if v})
    code = {v: float(i) for i, v in enumerate(known)}
    return DiscreteVariable(name, values=tuple(known)), \
        np.array([code.get(v, np.nan) for v in values], float)


def time_variable(name=TIME):
    return TimeVariable(name, have_date=True, have_time=True)


def to_table(catalog, name=None, extra=()):
    """Tabla con las columnas de nombre fijo. ``extra``: pares (variable, valores) para metas."""
    n = len(catalog)
    lat, lon, mag, depth = (ContinuousVariable(LAT, 4), ContinuousVariable(LON, 4),
                            ContinuousVariable(MAG, 2), ContinuousVariable(DEPTH, 1))
    mt, mt_values = _discrete(MAGTYPE, catalog.magnitude_type)
    et, et_values = _discrete(EVTYPE, catalog.event_type)
    metas = [mt, et, StringVariable(PLACE), StringVariable(ID)]
    columns = [mt_values, et_values, catalog.place, catalog.id]
    for var, values in extra:
        metas.append(var)
        columns.append(values)
    m = np.empty((n, len(metas)), object)
    for i, c in enumerate(columns):
        m[:, i] = c
    x = np.column_stack([catalog.time, catalog.mag, catalog.lat, catalog.lon, catalog.depth]) \
        if n else np.empty((0, 5))
    table = Table.from_numpy(Domain([time_variable(), mag, lat, lon, depth], metas=metas), x,
                             metas=m)
    table.attributes = {KEY: attributes(catalog)}
    if name:
        table.name = name
    return table


def rows_of(table, catalog, extra=()):
    """Las filas de ``catalog`` en su tabla de origen, con todas sus columnas, la receta al día
    y, si hace falta, columnas nuevas en metas."""
    from Orange.data.util import get_unique_names
    out = table[np.asarray(catalog.rows, int)]
    if extra:
        names = get_unique_names(out.domain, [v.name for v, _ in extra])
        variables = [v if v.name == n else v.copy(name=n) for (v, _), n in zip(extra, names)]
        domain = Domain(out.domain.attributes, out.domain.class_vars,
                        out.domain.metas + tuple(variables))
        old = out.metas
        if not len(out):                             # de una tabla vacía no hay nada que copiar
            out = Table.from_domain(domain, 0)
        else:
            out = out.transform(domain)
        with out.unlocked(*[out.metas] * (len(out) > 0)):
            if not len(out):
                extra = ()
            elif old.shape[1]:
                out.metas[:, :old.shape[1]] = old
            for i, (_, values) in enumerate(extra):
                out.metas[:, old.shape[1] + i] = values
    out.attributes = dict(table.attributes)
    out.attributes[KEY] = attributes(catalog)
    out.name = table.name
    return out


# -- reconocer columnas ---------------------------------------------------------------------

_NAMES = {
    "time": ("time", "datetime", "origintime", "eventtime", "fechahora", "fechayhora", "fechautc",
             "timestamp", "timeutc", "utctime", "utc", "date", "fecha", "dateutc", "datetimeutc",
             "fechahorautc", "origindate", "eventdate"),
    "hour": ("hour", "hora", "timeofday", "horautc", "time", "timeutc", "origintime"),
    "latitude": ("latitude", "lat", "latitud", "epicentrallatitude", "evla"),
    "longitude": ("longitude", "lon", "long", "lng", "longitud", "longtitude", "evlo"),
    "depth": ("depth", "depthkm", "prof", "profkm", "profundidad", "profundidadkm", "evdp"),
    "magnitude": ("magnitude", "mag", "magnitud", "m", "magnitudpreferida", "mw", "ml", "mb",
                  "ms", "md", "preferredmagnitude"),
    "magnitude_type": ("magtype", "magnitudetype", "tipomag", "tipomagnitud", "typemag",
                       "magscale", "scale", "escala"),
    "event_type": ("eventtype", "type", "etype", "tipo", "tipoevento", "et"),
    "place": ("place", "eventlocationname", "location", "localizacion", "lugar", "region",
              "referenciageografica", "placename", "referencia"),
    "id": ("eventid", "id", "evento", "event", "evid", "publicid"),
}


def plain(name):
    """Nombre en minúsculas, sin acentos, unidades entre paréntesis ni signos."""
    text = unicodedata.normalize("NFKD", re.sub(r"[(\[].*?[)\]]|/ ?km", "", str(name)))
    return re.sub(r"[^a-z0-9]", "", text.encode("ascii", "ignore").decode().lower())


def guess_columns(names, is_time=()):
    """``{papel: nombre de columna}`` según los nombres. ``is_time``: columnas que ya son fechas."""
    clean = {n: plain(n) for n in names}
    out = {}
    for role in ROLES:
        if role in ("time", "hour"):
            continue
        for alias in _NAMES[role]:
            found = [n for n in names if clean[n] == alias and n not in out.values()]
            if found:
                out[role] = found[0]
                break
        else:
            if role in ("latitude", "longitude", "magnitude", "depth"):
                start = {"latitude": "lat", "longitude": "lon", "magnitude": "magn",
                         "depth": "depth"}[role]
                found = [n for n in names if clean[n].startswith(start)
                         and n not in out.values() and "type" not in clean[n]
                         and "err" not in clean[n]]
                if len(found) == 1:
                    out[role] = found[0]
    # fecha y hora: juntas o en dos columnas
    dates = [n for n in names if clean[n] in ("date", "fecha", "dateutc", "fechautc",
                                              "origindate", "eventdate") and n not in is_time]
    hours = [n for n in names if clean[n] in _NAMES["hour"] and n not in is_time]
    if dates and hours:
        out["time"], out["hour"] = dates[0], hours[0]
        return out
    for alias in _NAMES["time"]:
        found = [n for n in names if clean[n] == alias]
        if found:
            out["time"] = found[0]
            return out
    if is_time:
        out["time"] = list(is_time)[0]
    return out


def guess_table(table):
    variables = table.domain.variables + table.domain.metas
    return guess_columns([v.name for v in variables],
                         [v.name for v in variables if isinstance(v, TimeVariable)])


# -- valores --------------------------------------------------------------------------------

def numbers(values):
    """Números de textos o de números; acepta coma decimal. Lo que no lo es, falta."""
    values = np.asarray(values)
    if values.dtype.kind in "fiub":
        return values.astype(float)
    text = pd.Series(values, dtype=object).astype(str).str.strip()
    # «1_3» no es un número, aunque float() lo acepte
    text = text.where(~text.str.contains("_", regex=False), "")
    comma = text.str.contains(",", regex=False) & ~text.str.contains(".", regex=False)
    text = text.where(~comma, text.str.replace(",", ".", regex=False))
    return pd.to_numeric(text.str.replace("−", "-", regex=False), errors="coerce") \
        .to_numpy(float, na_value=np.nan)


_CLOCK = (r"(?:[T\s]\s*(?P<h>\d{1,2}):(?P<mi>\d{1,2})(?::(?P<s>\d{1,2}(?:[.,]\d*)?))?"
          r"\s*(?P<ap>[AaPp]\.?\s?[Mm]\.?)?)?\s*(?P<tz>Z|UTC|GMT|[+-]\d{2}:?\d{2}|[+-]\d{2})?$")
_YMD = re.compile(r"^(?P<y>\d{4})[-/.](?P<a>\d{1,2})[-/.](?P<b>\d{1,2})" + _CLOCK)
_XXY = re.compile(r"^(?P<a>\d{1,2})[-/.](?P<b>\d{1,2})[-/.](?P<y>\d{4})" + _CLOCK)


def parse_times(values, offset_hours=0.0, day_first=None):
    """Segundos desde 1970 en UTC, y si el orden de día y mes es ambiguo.

    ``offset_hours`` es la diferencia de la hora de los datos con UTC, salvo en los textos que
    llevan la suya. ``day_first``: ``None`` lo deduce de los propios datos y, si no se puede,
    supone día-mes-año.
    """
    values = np.asarray(values)
    if values.dtype.kind in "fiu":
        return _number_times(values.astype(float)) - offset_hours * 3600, False
    text = pd.Series(values, dtype=object).astype(str).str.strip().str.strip("'\"")
    only_numbers = pd.to_numeric(text.where(text != ""), errors="coerce")
    known = text[~text.isin(("", "nan", "None", "?", "NaT"))]
    if len(known) and only_numbers.notna().sum() >= .9 * len(known):
        return _number_times(only_numbers.to_numpy(float, na_value=np.nan)) \
            - offset_hours * 3600, False
    a = text.str.extract(_YMD)
    b = text.str.extract(_XXY)
    ymd = a["y"].notna().to_numpy()
    part = a.where(a["y"].notna(), b)
    f = {k: pd.to_numeric(part[k].str.replace(",", ".", regex=False), errors="coerce")
         .to_numpy(float, na_value=np.nan) for k in ("y", "a", "b", "h", "mi", "s")}
    other = ~ymd & np.isfinite(f["y"])
    ambiguous = False
    if other.any():
        first, second = f["a"][other], f["b"][other]
        if day_first is None:
            if (first > 12).any() or not (second > 12).any():
                day_first = True
                ambiguous = not (first > 12).any() and bool((first != second).any())
            else:
                day_first = False
    month = np.where(ymd, f["a"], f["b"] if day_first else f["a"])
    day = np.where(ymd, f["b"], f["a"] if day_first else f["b"])
    h, mi, s = (np.nan_to_num(f[k]) for k in ("h", "mi", "s"))
    pm = part["ap"].astype(str).str.lower().str.replace(r"[^apm]", "", regex=True)
    h = np.where((pm == "pm") & (h < 12), h + 12, np.where((pm == "am") & (h == 12), 0, h))
    good = np.isfinite(f["y"]) & (month >= 1) & (month <= 12) & (day >= 1) & (h < 25) \
        & (mi < 60) & (s < 61)
    out = np.full(len(text), np.nan)
    if good.any():
        y, m, d = (v[good].astype(int) for v in (f["y"], month, day))
        base = ((y - 1970) * 12 + m - 1).astype("datetime64[M]")
        date = base.astype("datetime64[D]") + (d - 1)
        real = date.astype("datetime64[M]") == base               # el 31 de febrero no existe
        seconds = date.astype(float) * DAY + h[good] * 3600 + mi[good] * 60 + s[good]
        zone = part["tz"].astype(object).to_numpy()[good]
        shift = np.array([_zone_seconds(z, offset_hours) for z in zone])
        out[good] = np.where(real, seconds - shift, np.nan)
    return out, ambiguous


def _zone_seconds(zone, offset_hours):
    if not isinstance(zone, str):
        return offset_hours * 3600
    if zone in ("Z", "UTC", "GMT"):
        return 0.0
    digits = zone[1:].replace(":", "")
    seconds = int(digits[:2]) * 3600 + int(digits[2:] or 0) * 60
    return -seconds if zone[0] == "-" else seconds


def _number_times(v):
    """Años decimales, fechas AAAAMMDD, segundos o milisegundos desde 1970."""
    known = v[np.isfinite(v)]
    if not len(known):
        return v
    middle = np.median(np.abs(known))
    if 1000 <= middle <= 2200:
        year = np.floor(v)
        ok = np.isfinite(year) & (year > 0)
        out = np.full(len(v), np.nan)
        y = (year[ok].astype(int) - 1970).astype("datetime64[Y]")
        a, b = (t.astype("datetime64[s]").astype(float) for t in (y, y + 1))
        out[ok] = a + (v[ok] - year[ok]) * (b - a)
        return out
    if 1e7 <= middle <= 2.3e7:
        return parse_times(["" if not np.isfinite(x) else "%04d-%02d-%02d" % (
            x // 10000, x // 100 % 100, x % 100) for x in v])[0]
    return v / 1000.0 if middle > 2e10 else v


def _magnitudes(values):
    """Números y, si van juntos («8.8 Mw», como en el CSN de Chile), el tipo; si no, ``None``."""
    if values.dtype != object:
        return numbers(values), None
    parts = pd.Series(values, dtype=object).astype(str).str.extract(
        r"^\s*([-\u2212]?[\d.,]+)\s*([Mm][A-Za-z]{0,3})\s*$")
    if not parts[0].notna().any():
        return numbers(values), None
    return numbers(np.where(parts[0].notna(), parts[0], values)), \
        parts[1].fillna("").str.lower().to_numpy(object)


def _values(table, name):
    """Columna como números o textos. Orange lee como categóricas las numéricas con pocos
    valores: se deshace."""
    var = table.domain[name]
    column = table.get_column(var) if hasattr(table, "get_column") \
        else table.get_column_view(var)[0]
    if isinstance(var, DiscreteVariable):
        names = np.array(list(var.values) + [""], object)
        code = np.asarray(column, float)
        return names[np.where(np.isfinite(code), code, len(var.values)).astype(int)]
    if var.is_string:
        return np.array(["" if v is None or v != v or v in ("?", "nan") else str(v)
                         for v in column], object)
    return np.asarray(column, float)


def _text(table, name):
    v = _values(table, name)
    if v.dtype == object:
        return np.array([str(t).strip() for t in v], object)
    return np.array(["" if x != x else "%g" % x if x % 1 else "%d" % x for x in v], object)


# -- de tabla a catálogo --------------------------------------------------------------------

def from_table(table, columns=None, offset_hours=0.0, day_first=None, swap=False):
    """``(Catalog, avisos)``. Lo que impide leerlo lanza ``CatalogError``."""
    if table is None:
        raise CatalogError("There is no data.")
    own = table.attributes.get(KEY) if isinstance(table.attributes, dict) else None
    chosen = dict(guess_table(table) if columns is None else columns)
    if swap:
        chosen["latitude"], chosen["longitude"] = chosen.get("longitude"), chosen.get("latitude")
    chosen = {k: v for k, v in chosen.items() if v}
    if "time" not in chosen:
        raise CatalogError("There is no column with the date: choose it in “My data” of "
                           "Earthquake Catalog.")
    if "latitude" not in chosen or "longitude" not in chosen:
        raise CatalogError("There are no columns with the latitude and the longitude: choose them "
                           "in “My data” of Earthquake Catalog.")
    if "magnitude" not in chosen:
        raise CatalogError("There is no column with the magnitude: choose it in “My data” of "
                           "Earthquake Catalog.")
    notes = []
    if isinstance(table.domain[chosen["time"]], TimeVariable) and "hour" not in chosen:
        time = _values(table, chosen["time"]) - offset_hours * 3600
    else:
        raw = _values(table, chosen["time"])
        if "hour" in chosen:
            hour = _text(table, chosen["hour"])
            day = _text(table, chosen["time"]) if raw.dtype == object else np.array(
                ["" if not np.isfinite(t) else datetime.fromtimestamp(
                    t, timezone.utc).strftime("%Y-%m-%d") for t in raw], object)
            raw = np.array([("%s %s" % (d, h)).strip() if d else "" for d, h in zip(day, hour)],
                           object)
        time, ambiguous = parse_times(raw, offset_hours, day_first)
        if ambiguous:
            notes.append(LocalizedMessage(
                "The dates could be day-month or month-day: they are read as day-month. Change "
                "it in “My data” if that is wrong."))
    lat, lon = numbers(_values(table, chosen["latitude"])), \
        numbers(_values(table, chosen["longitude"]))
    mag, scale = _magnitudes(_values(table, chosen["magnitude"]))
    depth = numbers(_values(table, chosen["depth"])) if "depth" in chosen else None
    texts = {k: _text(table, chosen[k]) for k in Catalog.TEXTS if k in chosen}
    if scale is not None and "magnitude_type" not in texts:
        texts["magnitude_type"] = scale
    n = len(table)
    beyond = np.abs(lat) > 90
    if beyond.any() and beyond.sum() >= .5 * np.isfinite(lat).sum() \
            and (np.abs(lon[np.isfinite(lon)]) <= 90).all():
        raise SwappedError()
    bad_place = ~np.isfinite(lat) | ~np.isfinite(lon) | beyond | (np.abs(lon) > 360)
    bad_time = ~np.isfinite(time)
    good = ~bad_place & ~bad_time
    if n and bad_time.all():
        raise CatalogError("No date can be read in the column {}.", chosen["time"])
    if n and bad_place.all():
        raise CatalogError("No row has a valid latitude and longitude.")
    if bad_time.any():
        notes.append(LocalizedMessage("{} rows without a valid date are left out.",
                                      int(bad_time.sum())))
    if (bad_place & ~bad_time).any():
        notes.append(LocalizedMessage("{} rows without a valid latitude and longitude are left "
                                      "out.", int((bad_place & ~bad_time).sum())))
    own = _own_recipe(own, time, table)
    out = Catalog(time[good], lat[good], wrap(lon[good]), mag[good],
                  None if depth is None else depth[good], rows=np.flatnonzero(good),
                  start=own.get("start"), end=own.get("end"), gaps=own.get("gaps", ()),
                  recipe={k: v for k, v in own.items()
                          if k not in ("start", "end", "gaps", "rows", "first", "last", "version")},
                  **{k: v[good] for k, v in texts.items()})
    missing = int(np.isnan(out.mag).sum())
    if missing:
        notes.append(LocalizedMessage("{} earthquakes have no magnitude.", missing))
    return out, notes


class SwappedError(CatalogError):
    def __init__(self):
        super().__init__("The latitude and the longitude are swapped: most latitudes are beyond "
                         "90 degrees. Tick “Swap latitude and longitude” in “My data” of "
                         "Earthquake Catalog.")


def _own_recipe(own, time, table):
    """La receta de la tabla. El periodo observado solo vale si nadie ha quitado filas por el
    camino: si alguien recortó las fechas, lo que falta al final no es calma. Los huecos siguen
    siéndolo, salvo que alguien haya añadido sismos dentro."""
    if not isinstance(own, dict) or own.get("version") != 1:
        return {}
    own = copy.deepcopy(own)
    known = time[np.isfinite(time)]
    same = len(time) == own.get("rows") and (
        not len(known) or (known.min() == own.get("first") and known.max() == own.get("last")))
    if not same:
        own.pop("start", None)
        own.pop("end", None)
        edited = dict(step="edited outside the add-on")
        if _roles_removed(own, table):
            edited["uses_future"] = True
        own.setdefault("steps", []).append(edited)
    if any(((time > a) & (time < b)).any() for a, b in own.get("gaps", ())):
        own.pop("gaps")
    return own


def _roles_removed(own, table):
    """Si alguien ha quitado a mano réplicas o precursores de «Catalog with Clusters», que es lo
    mismo que usar la salida Mainshocks: el papel de cada sismo se decidió mirando al futuro."""
    marked = [s for s in own.get("steps", ()) if s.get("step") == "clusters"]
    if not marked or not marked[-1].get("roles_use_future"):
        return False
    before = marked[-1].get("roles", {})
    column = [v for v in table.domain.variables + table.domain.metas
              if isinstance(v, DiscreteVariable) and set(before) <= set(v.values)]
    if not column:
        return True                                  # no se puede saber: mejor avisar de más
    values = _values(table, column[0].name)
    now = {role: int((values == role).sum()) for role in before}
    lost = [role for role in before if before[role] and not now[role]]
    share = len(table) / max(sum(before.values()), 1)
    # que falten los dos tipos de dependientes, o uno del que por azar quedarían varios
    return {"Foreshock", "Aftershock"} <= {r for r in before if not now[r]} and bool(lost) \
        or any(before[role] * share >= 5 for role in lost)


# -- elegir una parte -----------------------------------------------------------------------

def choice(cat, dates=None, zone=None, mag=None, depth=None, mode="set"):
    """Una selección hecha en el mapa o en un gráfico, como diccionario de JSON.

    ``dates``, ``mag`` y ``depth`` son pares; ``zone``, una ``Zone``. Un límite de magnitud o de
    profundidad que no deja fuera ningún sismo no es un límite.
    """
    out = dict(mode=mode)
    inside = np.ones(len(cat), bool)
    if dates is not None:
        out["dates"] = [float(v) for v in dates]
        inside &= (cat.time >= dates[0]) & (cat.time <= dates[1])
    if zone is not None:
        out["zone"] = zone.as_dict()
        inside &= zone.contains(cat.lat, cat.lon)
    for name, limits, values in (("mag", mag, cat.mag), ("depth", depth, cat.depth)):
        if limits is None:
            continue
        v = values[inside]
        with np.errstate(invalid="ignore"):
            low, high = bool((v < limits[0]).any()), bool((v > limits[1]).any())
        if low or high:
            out[name] = [float(limits[0]) if low else None, float(limits[1]) if high else None]
    return out


def guess_choice(cat, hit, mode="set"):
    """Lo mismo cuando solo se sabe qué sismos son: si son todos los de un periodo, se eligieron
    unas fechas; si no, la zona que ocupan."""
    i = np.flatnonzero(hit)
    if not len(i) or len(i) == len(cat):
        return dict(mode=mode)
    if hit[i[0]:i[-1] + 1].all():
        return choice(cat, dates=(cat.time[i[0]], cat.time[i[-1]]), mode=mode)
    lat, (west, east) = cat.lat[i], span(cat.lon[i])
    if lat.max() <= lat.min() or east <= west:
        return dict(mode=mode)
    zone = Zone("rectangle", south=lat.min(), north=lat.max(), west=west, east=east)
    return choice(cat, zone=zone, mode=mode)


def selection(cat, hit, choices):
    """El catálogo de los sismos elegidos, con el periodo, la zona y las magnitudes que de verdad
    siguen a la vista: fuera de ellos, que no haya sismos no significa nada."""
    out = cat.subset(hit)
    cuts = [v for c in choices for v in c.get("dates", ())]
    edges = np.unique(np.r_[cat.start, np.clip(cuts, cat.start, cat.end), cat.end])
    spans, seen = [], []
    for a, b in zip(edges[:-1], edges[1:]):
        active = _active(choices, (a + b) / 2)
        if any(c["mode"] != "remove" for c in active):
            seen.append(active)
            if spans and spans[-1][1] == a:
                spans[-1] = spans[-1][0], b
            else:
                spans.append((a, b))
    if not spans:                                    # un solo sismo, o fechas iguales
        t = out.time if len(out) else np.array([cat.start])
        spans = [(float(t[0]), float(t[-1]))]
    out.start, out.end = float(spans[0][0]), float(spans[-1][1])
    out.gaps = [g for g in cat.gaps] + [(a[1], b[0]) for a, b in zip(spans[:-1], spans[1:])]
    if out.end < cat.end:
        out.known_period = True
    elif not cat.known_period and len(out):          # tampoco se sabía hasta cuándo se observó
        out.start = float(out.time[0])
        out.end = float(out.time[-1])
    low, high, zones, holes = None, None, [], []
    for active in seen:
        for c in active:
            removed = c["mode"] == "remove"
            m0, m1 = c.get("mag", (None, None))
            if removed:                              # de quitar un tramo queda el otro lado
                m0, m1 = (m1, None) if m0 is None else (None, m0)
            low = m0 if low is None else low if m0 is None else max(low, m0)
            high = m1 if high is None else high if m1 is None else min(high, m1)
            if removed:
                if "zone" in c and c["zone"] not in holes:
                    holes.append(c["zone"])
            elif c.get("zone") not in zones:
                zones.append(c.get("zone"))
    return out.step("selection", min_magnitude=low, max_magnitude=high,
                    zones=None if None in zones else zones, holes=holes,
                    uneven=any(a != seen[0] for a in seen[1:]))


def _active(choices, t):
    """Las selecciones que cuentan en un instante, sin las que ya no cambian nada."""
    out = []
    for c in choices:
        if "dates" in c and not c["dates"][0] <= t <= c["dates"][1]:
            if c["mode"] == "set":
                out = []
            continue
        limits = {k: v for k, v in c.items() if k != "dates"}
        if c["mode"] == "set" or len(limits) == 1:   # empezar de nuevo, o añadir o quitar todo
            out = [] if c["mode"] == "remove" else [dict(limits, mode="add")]
        elif limits not in out:
            out.append(limits)
    return out


def share_outside(cat, zone):
    """Parte de la zona que el catálogo no cubre, según su receta: 0 si la cubre entera o si no
    dice cuál es la suya."""
    if zone.kind == "world":
        return 0.0
    lat, lon = zone.sample()
    seen = np.ones(len(lat), bool)
    if isinstance(cat.recipe.get("zone"), dict):
        seen &= Zone.from_dict(cat.recipe["zone"]).contains(lat, lon)
    for s in cat.recipe.get("steps", ()):
        if s.get("step") != "selection":
            continue
        if s.get("zones") is not None:
            inside = np.zeros(len(lat), bool)
            for z in s["zones"]:
                inside |= Zone.from_dict(z).contains(lat, lon)
            seen &= inside
        for z in s.get("holes", ()):
            seen &= ~Zone.from_dict(z).contains(lat, lon)
    return float(1 - seen.mean())
