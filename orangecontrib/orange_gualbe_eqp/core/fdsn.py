# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Descarga de catálogos de los servicios sísmicos que siguen la norma FDSN.

Un solo cliente para los seis; lo que cambia de uno a otro está en ``SERVICES``. Las reglas:

* Red solo a esos servidores, solo cuando el usuario lo pide y nunca dos peticiones a la vez.
* Se pide el rectángulo de la zona por trozos de fechas, y se filtra aquí: no todos los servicios
  respetan el radio, los límites ni el meridiano 180.
* Cada trozo se guarda en disco al llegar. Si se para o se cae la red, se sigue donde se quedó.
* El trozo se ajusta solo: se parte si el servicio dice que es demasiado o no contesta a tiempo,
  y crece si trae pocos sismos. Así no hay una petición por día.
"""
import csv
import gzip
import hashlib
import io
import json
import os
import queue
import re
import threading
import time as clock
from datetime import datetime, timezone
from urllib.parse import urlencode, urljoin, urlsplit

import numpy as np

from ..i18n import LocalizedError, LocalizedMessage
from .cancel import Cancelled, check
from .catalog import DAY, YEAR, Catalog, guess_columns, numbers, parse_times
from .geo import Zone, wrap

USER_AGENT = "Mozilla/5.0 (compatible; earthquake-catalog-client/1.0)"
CONNECT, READ = 10, 60           # segundos para conectar y entre dos bloques de datos
RETRIES = 3
PAUSE = .5                       # entre dos peticiones al mismo servicio
MAX_MB = 100
MAX_EVENTS = 500_000
MIN_SLICE = 3600.0               # segundos: un trozo menor ya no se parte
SETTLED = 90 * DAY               # lo reciente se revisa: se vuelve a pedir pasada una hora
FRESH, OLD = 3600.0, 90 * DAY


class ServiceError(LocalizedError):
    """El servicio no responde o devuelve algo que no sirve (el mensaje dice qué hacer)."""


class TooMany(Exception):
    """La petición pasa del límite del servicio: hay que partirla."""


class Service:
    def __init__(self, key, name, url, about, home, cite, count=None, start=1900, csv=False,
                 limit=20000, first=None):
        self.key, self.name, self.url, self.about = key, name, url, about
        self.home, self.cite, self.count, self.start = home, cite, count, start
        self.csv, self.limit, self.first = csv, limit, first

    @property
    def host(self):
        return urlsplit(self.url).hostname


SERVICES = {s.key: s for s in (
    Service("usgs", "USGS", "https://earthquake.usgs.gov/fdsnws/event/1/",
            {"en": "United States Geological Survey. World; the most complete general choice. "
                   "Complete from about M 4.5, and much lower in the United States.",
             "es": "Servicio Geológico de Estados Unidos. Mundial; la mejor opción general. "
                   "Completo desde M 4,5 aproximadamente, y mucho menos en Estados Unidos."},
            "https://earthquake.usgs.gov/earthquakes/search/",
            "U.S. Geological Survey, Earthquake Hazards Program (2017). Advanced National Seismic "
            "System (ANSS) Comprehensive Catalog of Earthquake Events and Products. "
            "https://doi.org/10.5066/F7MS3QZH", "json", csv=True),
    Service("emsc", "EMSC", "https://www.seismicportal.eu/fdsnws/event/1/",
            {"en": "European-Mediterranean Seismological Centre. World, with many small events of "
                   "Europe and the Mediterranean since 1998. Mixes the magnitudes of many networks.",
             "es": "Centro Sismológico Euromediterráneo. Mundial, con muchos sismos pequeños de "
                   "Europa y el Mediterráneo desde 1998. Mezcla las magnitudes de muchas redes."},
            "https://www.seismicportal.eu", "EMSC, European-Mediterranean Seismological Centre, "
            "https://www.seismicportal.eu", "xml", 1998),
    Service("ingv", "INGV", "https://webservices.ingv.it/fdsnws/event/1/",
            {"en": "National Institute of Geophysics and Volcanology. Italy and its surroundings, "
                   "in great detail since 1985.",
             "es": "Instituto Nacional de Geofísica y Vulcanología. Italia y su entorno, con mucho "
                   "detalle desde 1985."},
            "https://terremoti.ingv.it", "ISIDe Working Group (2007). Italian Seismological "
            "Instrumental and Parametric Database (ISIDe). INGV. "
            "https://doi.org/10.13127/ISIDE", None, 1985, limit=10000),
    Service("isc", "ISC", "https://www.isc.ac.uk/fdsnws/event/1/",
            {"en": "International Seismological Centre. World, reviewed by hand and with a delay "
                   "of about two years: good for the past, not for the present.",
             "es": "Centro Sismológico Internacional. Mundial, revisado a mano y con unos dos años "
                   "de retraso: bueno para el pasado, no para el presente."},
            "https://www.isc.ac.uk", "International Seismological Centre (2026), On-line "
            "Bulletin, https://doi.org/10.31905/D808B830", None, 1904),
    Service("geofon", "GEOFON", "https://geofon.gfz.de/fdsnws/event/1/",
            {"en": "GFZ Potsdam. World, automatic and fast, only moderate and large events. It is "
                   "slow to answer: ask for short periods.",
             "es": "GFZ de Potsdam. Mundial, automático y rápido, solo sismos moderados y grandes. "
                   "Tarda en responder: pide periodos cortos."},
            "https://geofon.gfz.de", "GEOFON Data Centre (1993): GEOFON Seismic Network. GFZ. "
            "https://doi.org/10.14470/TR560404", None, 2005, first=60 * DAY),
    Service("scedc", "SCEDC", "https://service.scedc.caltech.edu/fdsnws/event/1/",
            {"en": "Southern California Earthquake Data Center. Southern California since 1932, "
                   "complete to very small magnitudes.",
             "es": "Centro de Datos de Terremotos del Sur de California. Sur de California desde "
                   "1932, completo hasta magnitudes muy pequeñas."},
            "https://scedc.caltech.edu", "SCEDC (2013): Southern California Earthquake Center. "
            "Caltech. Dataset. https://doi.org/10.7909/C3WD3xH1", None, 1932))}
HOSTS = frozenset(s.host for s in SERVICES.values())

EVENT_TYPES = {"eq": "earthquake", "ke": "earthquake", "se": "earthquake", "qb": "quarry blast",
               "sn": "sonic boom", "nt": "nuclear explosion", "sh": "shot", "ls": "landslide",
               "st": "not reported", "lp": "long period", "tr": "tremor", "vt": "volcanic",
               "uk": "not reported", "km": "mining explosion", "sm": "mining explosion",
               "kx": "explosion", "sx": "explosion", "kn": "nuclear explosion",
               "kr": "rock burst", "sr": "rock burst", "ki": "induced earthquake",
               "si": "induced earthquake", "ex": "explosion"}


# -- leer una respuesta ---------------------------------------------------------------------

def parse(text):
    """``Catalog`` de una respuesta en formato texto (|) o CSV; vacío si no trae sismos.

    Los servicios contestan errores con código 200: si no hay una cabecera reconocible, lo que
    ha llegado no es un catálogo.
    """
    text = text.lstrip("\ufeff \r\n")
    lines = text.splitlines()
    if not lines:
        return Catalog([], [], [], [])
    sep = "|" if "|" in lines[0] else ","
    header = [h.strip().lstrip("#").strip() for h in next(csv.reader([lines[0]], delimiter=sep))]
    columns = guess_columns(header)
    if not {"time", "latitude", "longitude", "magnitude"} <= set(columns):
        raise ServiceError("The service sent something that is not a catalogue: “{}”.",
                           _excerpt(text))
    body = [r for r in lines[1:] if r.strip() and not r.startswith("#")]
    rows = list(csv.reader(body, delimiter=sep, quoting=csv.QUOTE_NONE if sep == "|"
                           else csv.QUOTE_MINIMAL))
    # el lugar es texto libre: si lleva el separador, sobran campos
    rows = [[c.strip() for c in r] for r in rows if len(r) >= len(header) - 1]
    if body and not rows:
        raise ServiceError("The service sent something that is not a catalogue: “{}”.",
                           _excerpt("\n".join(body)))
    where = {k: header.index(v) for k, v in columns.items()}

    def column(role):
        i = where.get(role)
        return np.array([r[i] if i is not None and i < len(r) else "" for r in rows], object)
    time, _ = parse_times(column("time"))
    lat, lon = numbers(column("latitude")), numbers(column("longitude"))
    good = np.isfinite(time) & (np.abs(lat) <= 90) & np.isfinite(lon)
    if len(rows) > 10 and good.mean() < .5:
        raise ServiceError("The service sent something that is not a catalogue: “{}”.",
                           _excerpt("\n".join(body)))
    kinds = {k: _event_type(k) for k in set(column("event_type"))}
    scales = {k: _scale(k) for k in set(column("magnitude_type"))}
    return Catalog(time[good], lat[good], wrap(lon[good]), numbers(column("magnitude"))[good],
                   numbers(column("depth"))[good],
                   np.array([scales[k] for k in column("magnitude_type")], object)[good],
                   np.array([kinds[k] for k in column("event_type")], object)[good],
                   column("place")[good], column("id")[good])


def _event_type(text):
    text = text.strip().lower()
    return EVENT_TYPES.get(text, text)


def _scale(text):
    """Tipo de magnitud en minúsculas; SCEDC solo da la letra que va detrás de la M."""
    text = text.strip().lower()
    if text in ("un", "u", "n", "--", "unk", "unknown"):
        return ""
    return "m" + text if len(text) == 1 and text != "m" else text


def _excerpt(text):
    text = re.sub(r"<(script|style).*?</\1>", " ", text[:20000], flags=re.S | re.I)
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]*>", " ", text)).strip()
    return text[:140] + ("…" if len(text) > 140 else "")


# -- peticiones -----------------------------------------------------------------------------

class Client:
    """Peticiones de una en una, con pausa, reintentos y parada."""

    def __init__(self, session=None, pause=PAUSE):
        self._session, self.pause, self._last = session, pause, 0.0
        self.requests = 0

    @property
    def session(self):
        if self._session is None:
            import requests
            self._session = requests.Session()
            self._session.headers["User-Agent"] = USER_AGENT
        return self._session

    def get(self, url, params, should_stop=None, status=None):
        """Texto de la respuesta; vacío si no hay sismos. ``TooMany`` si hay que partir."""
        import requests
        name = next((s.name for s in SERVICES.values() if s.host == urlsplit(url).hostname), url)
        url = url + "?" + urlencode(params)
        waits = (2, 8, 20)
        for attempt in range(RETRIES):
            wait = waits[attempt]
            try:
                code, headers, text = self._once(url, should_stop)
            except requests.Timeout:
                problem = ServiceError(
                    "{} does not answer. Try again later: what was already downloaded is kept.",
                    name)
                if attempt:                       # dos esperas largas bastan: que lo parta
                    problem.slow = True
                    raise problem from None
            except requests.RequestException as e:
                problem = ServiceError("No connection with {}. Check the network and try again: "
                                       "what was already downloaded is kept.", name)
                problem.__cause__ = e
            else:
                if code in (200, 204):
                    return text if code == 200 else ""
                if code == 413 or code == 400 and re.search(
                        r"exceeds? (the )?(search )?limit|too many|more than", text, re.I):
                    raise TooMany()
                if code == 404 and "/query" in url:   # la norma lo admite para «sin sismos»
                    if "resource" not in text and "<html" not in text[:500].lower():
                        return ""
                if code == 429 or code >= 500:
                    problem = ServiceError("{} answers with error {}. Try again later: what was "
                                           "already downloaded is kept.", name, code)
                    asked = headers.get("Retry-After", "")
                    wait = min(float(asked), 60) if str(asked).isdigit() else wait
                else:
                    raise ServiceError("{} rejects the request (error {}): “{}”.", name, code,
                                       _excerpt(text))
            if attempt == RETRIES - 1:
                raise problem
            if status is not None:
                status(LocalizedMessage("{} does not answer; trying again…", name))
            _sleep(wait, should_stop)
        raise problem

    def _once(self, url, should_stop):
        """La petición, en otro hilo: esperar a un servidor lento no impide parar."""
        _sleep(self._last + self.pause - clock.monotonic(), should_stop)
        self.requests += 1
        answers, gone = queue.SimpleQueue(), threading.Event()

        def work():
            try:
                target = url
                for _ in range(4):
                    parts = urlsplit(target)
                    if parts.scheme != "https" or parts.hostname not in HOSTS:
                        raise ServiceError("The address {} is not allowed.", target[:200])
                    answer = self.session.request("GET", target, stream=True,
                                                  timeout=(CONNECT, READ), allow_redirects=False)
                    if answer.status_code not in (301, 302, 303, 307, 308):
                        break
                    target = urljoin(target, answer.headers.get("Location", ""))
                    answer.close()
                else:
                    raise ServiceError("Too many redirects.")
                with answer:
                    data, size = [], 0
                    for block in answer.iter_content(1 << 16):
                        if gone.is_set():
                            return
                        size += len(block)
                        if size > MAX_MB * 2 ** 20:
                            raise TooMany()
                        data.append(block)
                    answers.put(((answer.status_code, answer.headers,
                                  b"".join(data).decode("utf-8", "replace")), None))
            except Exception as e:           # noqa: BLE001  (se lanza en el hilo que espera)
                answers.put((None, e))

        self.session                         # se crea aquí, no en el otro hilo
        threading.Thread(target=work, daemon=True, name="eqp-fdsn").start()
        while True:
            try:
                answer, error = answers.get(timeout=.1)
            except queue.Empty:
                if should_stop is not None and should_stop():
                    gone.set()
                    raise Cancelled() from None
                continue
            self._last = clock.monotonic()
            if error is not None:
                raise error
            return answer


def _sleep(seconds, should_stop):
    end = clock.monotonic() + seconds
    while True:
        check(should_stop)
        left = end - clock.monotonic()
        if left <= 0:
            return
        clock.sleep(min(.1, left))


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")


# -- el trabajo -----------------------------------------------------------------------------

class Request:
    """Lo que se pide: servicio, periodo (``end`` puede ser ``None``: hasta ahora), magnitud
    mínima (o ``None``) y zona."""

    def __init__(self, service, start, end=None, min_magnitude=None, zone=None):
        self.service = SERVICES[service]
        # antes de que el servicio empezara no hay calma: es que no hay datos
        first = datetime(self.service.start, 1, 1, tzinfo=timezone.utc).timestamp()
        self.start, self.end = max(float(start), first), None if end is None else float(end)
        self.min_magnitude = None if min_magnitude is None else float(min_magnitude)
        self.zone = zone or Zone()

    def as_dict(self):
        return dict(service=self.service.key, start=self.start, end=self.end,
                    min_magnitude=self.min_magnitude, zone=self.zone.as_dict())

    @property
    def key(self):
        return hashlib.sha256(json.dumps(self.as_dict(), sort_keys=True).encode()) \
            .hexdigest()[:24]

    def params(self, box, start, end, fmt=None):
        out = dict(starttime=iso(start), endtime=iso(end))
        if box is not None:
            out.update(zip(("minlatitude", "maxlatitude", "minlongitude", "maxlongitude"),
                           ("%g" % v for v in np.round(box, 4))))
        if self.min_magnitude is not None:
            out["minmagnitude"] = "%g" % self.min_magnitude
        if fmt:
            out["format"] = fmt
            out["orderby"] = "time"
        return out


class Downloader:
    """Baja un ``Request`` por trozos, guardándolos en ``folder``."""

    def __init__(self, folder, client=None, now=clock.time):
        self.folder, self.client, self.now = folder, client or Client(), now

    # -- disco

    def _path(self, request, name):
        return os.path.join(self.folder, request.key, name)

    def _write(self, request, name, data):
        path = self._path(request, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".part", "wb") as f:
            f.write(data)
        os.replace(path + ".part", path)

    def _manifest(self, request):
        try:
            with open(self._path(request, "job.json"), encoding="utf-8") as f:
                job = json.load(f)
            if job.get("request") == request.as_dict() and isinstance(job["pieces"], list):
                return job
        except (OSError, ValueError, KeyError, AttributeError):
            pass
        return dict(request=request.as_dict(), pieces=[], total=None)

    def _save(self, request, job):
        self._write(request, "job.json", json.dumps(job).encode())

    def _usable(self, request, job, refresh=False):
        """Los trozos seguidos, desde el principio, que siguen valiendo."""
        out = {}
        for p in job["pieces"]:
            mine = out.setdefault(p["box"], [])
            at = mine[-1]["end"] if mine else request.start
            age = self.now() - p["got"]
            fresh = age < (OLD if p["end"] < p["got"] - SETTLED else FRESH)
            whole = not mine or not mine[-1].get("stale")
            if refresh or not fresh or not whole or p["start"] != at \
                    or not os.path.exists(self._path(request, p["file"])):
                mine.append(dict(p, stale=True))
            else:
                mine.append(p)
        return {b: [p for p in ps if not p.get("stale")] for b, ps in out.items()}

    # -- qué hay sin red

    def stored(self, request):
        """Lo ya descargado, aunque sea antiguo o esté a medias: ``(Catalog, terminado)`` o
        ``None``. No usa la red."""
        job = self._manifest(request)
        if not job["pieces"]:
            return None
        try:
            return self._assemble(request, job["pieces"], job), bool(job.get("finished"))
        except (OSError, ServiceError, EOFError):
            return None

    def _assemble(self, request, pieces, job):
        texts = []
        for p in pieces:
            with gzip.open(self._path(request, p["file"]), "rt", encoding="utf-8") as f:
                texts.append(f.read())
        parts = [parse(t) for t in texts]
        cat = Catalog(*(np.concatenate([getattr(c, k) for c in parts]) if parts else []
                        for k in ("time", "lat", "lon", "mag", "depth", "magnitude_type",
                                  "event_type", "place", "id")))
        # cobertura: hasta donde llegan todas las mitades de la zona
        reach = {}
        for p in pieces:
            reach[p["box"]] = max(reach.get(p["box"], request.start), p["end"])
        boxes = len(request.zone.boxes()) or 1
        end = min(reach.values()) if len(reach) == boxes else request.start
        cat.start, cat.end, cat.known_period = request.start, end, True
        # fuera de lo pedido y repetidos entre trozos o mitades
        keep = (cat.time >= request.start) & (cat.time <= end) \
            & request.zone.contains(cat.lat, cat.lon)
        if request.min_magnitude is not None:
            keep &= cat.mag >= request.min_magnitude - 1e-6
        seen = set()
        for i in np.flatnonzero(keep):
            key = cat.id[i] or (cat.time[i], cat.lat[i], cat.lon[i], cat.mag[i])
            if key in seen:
                keep[i] = False
            seen.add(key)
        cat = cat.subset(keep)
        cat.rows = np.arange(len(cat))
        s = request.service
        cat.recipe = dict(source=s.name, cite=s.cite, zone=request.zone.as_dict(), steps=[dict(
            step="download", service=s.name, min_magnitude=request.min_magnitude,
            downloaded=iso(max((p["got"] for p in pieces), default=self.now())))])
        return cat

    # -- la red

    def count(self, request, start, end, should_stop=None):
        """Sismos que hay, según el propio servicio; ``None`` si no lo dice."""
        kind = request.service.count
        if kind is None:
            return None
        total = 0
        for box in request.zone.boxes() or [None]:
            params = request.params(box, start, end)
            if kind == "json":
                params["format"] = "geojson"
            text = self.client.get(request.service.url + "count", params, should_stop)
            found = re.search(r'"count"\s*:\s*(\d+)' if kind == "json"
                              else r"<Events>\s*(\d+)\s*</Events>", text)
            if not found:
                return None
            total += int(found.group(1))
        return total

    def run(self, request, should_stop=None, progress=None, status=None, refresh=False):
        """``Catalog`` con todo lo pedido. ``progress(fracción)``, ``status(mensaje)``."""
        progress, status = progress or (lambda v: None), status or (lambda m: None)
        now = self.now()
        until = min(now, request.end if request.end is not None else now)
        if not request.start < until:
            raise ServiceError("The start of the period must be before its end, and not in the "
                               "future.")
        job = self._manifest(request)
        good = self._usable(request, job, refresh)
        boxes = request.zone.boxes() or [None]
        job["pieces"] = [p for i in range(len(boxes)) for p in good.get(i, ())]
        job["finished"] = False
        length = (until - request.start) * len(boxes)
        reach = {i: good[i][-1]["end"] if good.get(i) else request.start
                 for i in range(len(boxes))}
        if request.end is None and min(reach.values()) >= now - 600:
            until = min(reach.values())               # recién bajado: no hay nada que añadir
        service, total = request.service, None
        if any(t < until for t in reach.values()):
            status(LocalizedMessage("Asking {} how many earthquakes there are…", service.name))
            total = self.count(request, request.start, until, should_stop)
            if total is not None and total > MAX_EVENTS:
                raise ServiceError(
                    "There are {} earthquakes, more than the {} that can be downloaded at once. "
                    "Raise the minimum magnitude, or shorten the period or the zone.",
                    "{:,}".format(total), "{:,}".format(MAX_EVENTS))
        got = sum(p["n"] for p in job["pieces"])
        for i, box in enumerate(boxes):
            at = reach[i]
            piece = service.first or 2 * YEAR
            if total is not None:
                # holgado: la sismicidad no se reparte por igual, y si se pasa se parte
                piece = (until - request.start) * min(.4 * service.limit / max(total, 1), 1)
            piece, top = max(piece, MIN_SLICE), np.inf
            while at < until:
                check(should_stop)
                end = min(at + piece, until)
                if until - end < piece / 5:           # sin un resto diminuto al final
                    end = until
                status(LocalizedMessage("{}: {} earthquakes; asking from {} to {}…", service.name,
                                        "{:,}".format(got), iso(at)[:10], iso(end)[:10]))
                began = clock.monotonic()
                try:
                    text = self.client.get(service.url + "query", request.params(
                        box, at, end, "csv" if service.csv else "text"), should_stop, status)
                    part = parse(text)
                    if len(part) >= service.limit:    # cortado sin decirlo
                        raise TooMany()
                except (TooMany, ServiceError) as e:
                    if isinstance(e, ServiceError) and not getattr(e, "slow", False):
                        raise
                    if end - at <= MIN_SLICE:
                        if isinstance(e, ServiceError):
                            raise
                        raise ServiceError("{} has too many earthquakes in one hour of {}: raise "
                                           "the minimum magnitude.", service.name,
                                           iso(at)[:10]) from None
                    piece = max((end - at) / 4, MIN_SLICE)
                    if isinstance(e, ServiceError):   # no volver a pedir lo que no contestó
                        top = (end - at) / 2
                    continue
                took = clock.monotonic() - began
                name = "%d-%d-%d.gz" % (i, int(at), int(end))
                self._write(request, name, gzip.compress(text.encode("utf-8"), 5))
                job["pieces"].append(dict(box=i, start=at, end=end, file=name, n=len(part),
                                          got=self.now()))
                self._save(request, job)
                got += len(part)
                at = end
                progress(min(sum(p["end"] - p["start"] for p in job["pieces"]) / length, 1))
                if len(part) < service.limit / 5 and took < 8:
                    piece = min(piece * 3, top)
                elif len(part) > service.limit / 2 or took > 25:
                    piece /= 2
                if got > MAX_EVENTS:
                    raise ServiceError(
                        "There are more than {} earthquakes. Raise the minimum magnitude, or "
                        "shorten the period or the zone.", "{:,}".format(MAX_EVENTS))
        job["finished"] = True
        self._save(request, job)
        status(LocalizedMessage("Reading the catalogue…"))
        return self._assemble(request, job["pieces"], job)


def cache_size(folder):
    total = 0
    for base, _, files in os.walk(folder):
        total += sum(os.path.getsize(os.path.join(base, f)) for f in files)
    return total


def clear_cache(folder):
    """Borra solo lo que guarda este módulo: carpetas de trabajo con sus ficheros."""
    if not os.path.isdir(folder):
        return
    for name in os.listdir(folder):
        path = os.path.join(folder, name)
        if not re.fullmatch(r"[0-9a-f]{24}", name) or not os.path.isdir(path):
            continue
        for f in os.listdir(path):
            if f == "job.json" or f.endswith((".gz", ".part")):
                os.remove(os.path.join(path, f))
        if not os.listdir(path):
            os.rmdir(path)
