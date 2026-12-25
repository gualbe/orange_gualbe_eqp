# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Mapa sin conexión y nubes de puntos fluidas con cientos de miles de sismos.

El mapa es una proyección equirrectangular con las costas de Natural Earth (dominio público),
que se repite a los dos lados: sobre el meridiano 180 no hay borde. Las nubes se pintan en una
imagen con numpy en lugar de crear un objeto por punto.
"""
import math
from functools import lru_cache

import numpy as np
import pyqtgraph as pg
from AnyQt.QtCore import QPointF, QRectF, Qt, Signal
from AnyQt.QtGui import QColor, QImage, QPainterPath, QTransform

from ..core import geo
from ._common import GREY, NumberAxis, Plot, dark_ink, is_dark, num

# de superficial a profundo; luminosidad media: se ven sobre claro y sobre oscuro
RAMP = ("#F2A33A", "#E5633C", "#C8406F", "#8F45A3", "#5563C1", "#3FA3D0")
DEPTH_STOPS = (0, 35, 70, 150, 300, 700)


def ramp(values, stops=None):
    """Colores (n, 3) de unos valores; gris los que faltan."""
    v = np.asarray(values, float)
    known = np.isfinite(v)
    if stops is None:
        low, high = (v[known].min(), v[known].max()) if known.any() else (0, 1)
        stops = np.linspace(low, high if high > low else low + 1, len(RAMP))
    table = np.array([QColor(c).getRgb()[:3] for c in RAMP], float)
    out = np.empty((len(v), 3), np.uint8)
    for i in range(3):
        out[:, i] = np.interp(np.where(known, v, 0), stops, table[:, i])
    out[~known] = QColor(GREY).getRgb()[:3]
    return out


def radii(mag, low=None):
    """Radio en píxeles según la magnitud: crece deprisa, para que los grandes manden."""
    m = np.asarray(mag, float)
    known = np.isfinite(m)
    if low is None:
        low = m[known].min() if known.any() else 0
    r = 1.6 + .55 * np.maximum(np.where(known, m, low) - low, 0) ** 1.5
    return np.clip(r, 1.6, 17)


@lru_cache(maxsize=64)
def _disc(radius):
    """Desplazamientos de los píxeles de un disco y cuáles son su borde."""
    r = int(math.ceil(radius))
    y, x = np.mgrid[-r:r + 1, -r:r + 1]
    d = np.hypot(x, y)
    inside = d <= radius + .2
    return y[inside], x[inside], (d > radius - 1.1)[inside]


class PointCloud(pg.GraphicsObject):
    """Nube de puntos pintada en una imagen del tamaño de la ventana.

    ``set`` recibe posiciones, colores y radios; ``dim`` marca los que van apagados. Solo se
    rehace la imagen si cambian los datos o lo que se ve. ``copies`` repite la nube en x (las
    vueltas del mapa).
    """

    def __init__(self, copies=(0,)):
        super().__init__()
        self.copies = copies
        self.x = self.y = np.zeros(0)
        self.colors, self.sizes = np.zeros((0, 3), np.uint8), np.zeros(0)
        self.dim = self.shown = None
        self._image, self._key = None, None
        self._bounds = QRectF()
        self.setZValue(5)

    def set(self, x, y, colors, sizes):
        ok = np.isfinite(x) & np.isfinite(y)
        self.x, self.y = np.where(ok, x, np.nan), np.where(ok, y, np.nan)
        self.colors = colors
        self.sizes = np.rint(np.asarray(sizes) * 2) / 2      # medios píxeles: pocos discos
        self.dim = self.shown = None
        self.prepareGeometryChange()
        if ok.any():
            self._bounds = QRectF(QPointF(np.nanmin(x), np.nanmin(y)),
                                  QPointF(np.nanmax(x), np.nanmax(y))).normalized()
        else:
            self._bounds = QRectF()
        self.refresh()

    def mark(self, dim=None, shown=None):
        self.dim, self.shown = dim, shown
        self.refresh()

    def refresh(self):
        self._key = None
        self.update()

    def boundingRect(self):
        # todo lo visible: los puntos sobresalen de sus coordenadas
        view = self.getViewBox()
        return self._bounds if view is None else QRectF(view.viewRect())

    def dataBounds(self, ax, frac=1.0, orthoRange=None):
        b = self._bounds
        if b.isNull() and not len(self.x):
            return None, None
        return (b.left(), b.right()) if ax == 0 else (b.top(), b.bottom())

    def pixelPadding(self):
        return 8

    def viewRangeChanged(self):
        self.prepareGeometryChange()
        self.refresh()

    def viewTransformChanged(self):
        self.prepareGeometryChange()
        self.refresh()

    def paint(self, painter, *_):
        view = self.getViewBox()
        if view is None or not len(self.x):
            return
        # del punto a los píxeles lógicos de la ventana. Lo que hay por debajo (la posición del
        # widget al capturarlo, la densidad de la pantalla) no está aquí: lo pone Qt al pintar.
        t = painter.worldTransform()
        device = painter.device()
        ratio = device.devicePixelRatioF() if hasattr(device, "devicePixelRatioF") else 1.0
        box = t.mapRect(QRectF(view.viewRect()))
        w, h = int(math.ceil(box.width() * ratio)), int(math.ceil(box.height() * ratio))
        if w < 2 or h < 2 or w * h > 6e7:
            return
        key = (w, h, t.m11(), t.m22(), t.dx() - box.x(), t.dy() - box.y())
        if key != self._key:
            self._image = self._render(w, h, t, box, ratio)
            self._image.setDevicePixelRatio(ratio)
            self._key = key
        painter.save()
        painter.setWorldTransform(QTransform())
        painter.drawImage(box.topLeft(), self._image)
        painter.restore()

    def _render(self, w, h, t, box, ratio):
        out = np.zeros((h, w, 4), np.uint8)
        show = np.isfinite(self.x) if self.shown is None else np.isfinite(self.x) & self.shown
        dim = np.zeros(len(self.x), bool) if self.dim is None else self.dim
        edge = 20 * ratio
        # primero los apagados; dentro de cada grupo, los grandes encima
        for faded in (True, False):
            for shift in self.copies:
                px = (t.m11() * (self.x + shift) + t.dx() - box.x()) * ratio
                py = (t.m22() * self.y + t.dy() - box.y()) * ratio
                with np.errstate(invalid="ignore"):
                    use = show & (dim == faded) & (px > -edge) & (px < w + edge) \
                        & (py > -edge) & (py < h + edge)
                i = np.flatnonzero(use)
                if len(i):
                    self._stamp(out, i, px, py, ratio, 60 if faded else 225)
        self._buffer = out                            # la imagen no copia la memoria
        return QImage(out.data, w, h, 4 * w, QImage.Format.Format_RGBA8888)

    def _stamp(self, out, i, px, py, ratio, alpha):
        h, w = out.shape[:2]
        flat = out.reshape(-1, 4).view(np.uint32).reshape(-1)
        rgba = np.empty((len(i), 4), np.uint8)
        rgba[:, :3], rgba[:, 3] = self.colors[i], alpha
        fill = rgba.copy().view(np.uint32).reshape(-1)
        rgba[:, :3] = (rgba[:, :3] * .7).astype(np.uint8)
        rim = rgba.view(np.uint32).reshape(-1)
        size = self.sizes[i]
        ix, iy = np.rint(px[i]).astype(int), np.rint(py[i]).astype(int)
        for s in np.unique(size):
            of = np.flatnonzero(size == s)
            dy, dx, border = _disc(float(s) * ratio)
            for part in range(0, len(of), 50000):
                k = of[part:part + 50000]
                yy, xx = iy[k][:, None] + dy, ix[k][:, None] + dx
                inside = (yy >= 0) & (yy < h) & (xx >= 0) & (xx < w)
                color = np.where(border, rim[k][:, None], fill[k][:, None]) if s >= 3.5 \
                    else np.broadcast_to(fill[k][:, None], yy.shape)
                flat[(yy * w + xx)[inside]] = color[inside]

    def nearest(self, x, y, reach=12):
        """Índice del punto visible más cercano a una posición, a menos de ``reach`` píxeles."""
        view = self.getViewBox()
        if view is None or not len(self.x):
            return None
        sx, sy = (abs(v) for v in view.viewPixelSize())
        best = None
        for shift in self.copies:
            d = np.hypot((self.x + shift - x) / sx, (self.y - y) / sy)
            d = np.where(np.isfinite(d), d, np.inf)
            if self.shown is not None:
                d = np.where(self.shown, d, np.inf)
            i = int(d.argmin())
            if d[i] <= reach + self.sizes[i] and (best is None or d[i] < best[0]):
                best = d[i], i
        return None if best is None else best[1]


class DragBox(pg.ViewBox):
    """Zona de dibujo que, con ``tool`` puesto, avisa del arrastre en lugar de desplazarse."""
    dragged = Signal(object, object, bool, object)      # inicio, actual, terminado, teclas
    clicked = Signal(object, object)

    def __init__(self, tool=None, **kwargs):
        super().__init__(enableMenu=False, **kwargs)
        self.tool = tool

    def mouseDragEvent(self, ev, axis=None):
        if self.tool and ev.button() == Qt.MouseButton.LeftButton and axis is None:
            ev.accept()
            self.dragged.emit(self.mapToView(ev.buttonDownPos()), self.mapToView(ev.pos()),
                              ev.isFinish(), ev.modifiers())
        else:
            super().mouseDragEvent(ev, axis)

    def mouseClickEvent(self, ev):
        if ev.button() == Qt.MouseButton.LeftButton:
            if ev.double():
                self.autoRange()
            else:
                self.clicked.emit(self.mapToView(ev.pos()), ev.modifiers())
            ev.accept()


class DegreeAxis(NumberAxis):
    """Grados con su letra; las longitudes dan la vuelta en 180."""

    def tickValues(self, low, high, size):
        steps = (.01, .02, .05, .1, .2, .5, 1, 2, 5, 10, 15, 30, 45, 90)
        room = max(size / (70 if self.orientation == "bottom" else 45), 2)
        step = next((s for s in steps if (high - low) / s <= room), 90)
        first = math.ceil(low / step - 1e-9) * step
        return [(step, [first + i * step for i in range(int((high - first) / step + 1e-9) + 1)])]

    def tickStrings(self, values, scale, spacing):
        digits = max(0, math.ceil(-math.log10(spacing) - 1e-9)) if spacing > 0 else 0
        east = self.orientation == "bottom"
        out = []
        for v in values:
            if east:
                v = (v + 180) % 360 - 180
                v = 180 if abs(v + 180) < 1e-9 else v
            sign = "" if abs(v) < 1e-9 or abs(v) == 180 and east else \
                ("E" if v > 0 else "W") if east else ("N" if v > 0 else "S")
            out.append("" if abs(v) > 90 and not east else num(abs(v), digits) + "°" + sign)
        return out


@lru_cache(maxsize=3)
def _rings(scale):
    rings = geo.coast(scale)
    box = np.array([(*r.min(0), *r.max(0)) for r in rings])
    return rings, box


class MapView(Plot):
    """Mapa con costas, una nube de sismos y la zona elegida."""
    dragged = Signal(object, object, bool, object)
    clicked = Signal(object, object)
    hovered = Signal(object)

    def __init__(self, parent=None):
        box = DragBox()
        super().__init__(parent, viewBox=box, axisItems={
            "left": DegreeAxis("left"), "bottom": DegreeAxis("bottom")})
        self.view = box
        self.hideButtons()
        self.setMenuEnabled(False)
        # holgados: con el aspecto fijo y límites justos, pyqtgraph descarta el encuadre entero
        box.setLimits(yMin=-600, yMax=600, xMin=-700, xMax=880)
        box.setAspectLocked(True, 1)
        self.land, self.shore = pg.QtWidgets.QGraphicsPathItem(), pg.QtWidgets.QGraphicsPathItem()
        self.zone_item, self.zone_fill = (pg.QtWidgets.QGraphicsPathItem() for _ in range(2))
        self.land.setZValue(-30)
        self.shore.setZValue(-29)
        self.zone_item.setZValue(15)
        self.zone_fill.setZValue(-10)
        for item in (self.land, self.shore, self.zone_item, self.zone_fill):
            self.addItem(item, ignoreBounds=True)
        self.points = PointCloud(copies=(-360, 0, 360))
        self.addItem(self.points, ignoreBounds=True)
        self._drawn = None
        box.sigRangeChanged.connect(self._redraw)
        box.dragged.connect(self.dragged)
        box.clicked.connect(self.clicked)
        self.scene().sigMouseMoved.connect(self._moved)
        self.restyle()
        self.world()

    # -- costas

    def restyle(self):
        dark = is_dark(self)
        self.land.setBrush(pg.mkBrush("#3A3D40" if dark else "#E9E7E1"))
        self.land.setPen(pg.mkPen(None))
        self.shore.setPen(pg.mkPen("#6A7075" if dark else "#A9A69C", width=1))
        self.zone_item.setPen(pg.mkPen("#6FB1F2" if dark else "#1F5FA8", width=2))
        self.zone_fill.setPen(pg.mkPen(None))
        self.zone_fill.setBrush(pg.mkBrush(63, 120, 184, 34))
        self.showGrid(True, True, .1)

    def _redraw(self, *_):
        (x0, x1), (y0, y1) = self.view.viewRange()
        scale = "110m" if x1 - x0 > 100 else "50m" if x1 - x0 > 14 else "10m"
        if self._drawn is not None:
            s, a, b, c, d = self._drawn
            if s == scale and a <= x0 and x1 <= b and c <= y0 and y1 <= d:
                return
        w, h = (x1 - x0) / 2, (y1 - y0) / 2
        a, b, c, d = x0 - w, x1 + w, y0 - h, y1 + h
        rings, box = _rings(scale)
        xs, ys, joined, inner = [], [], [], []
        for turn in (-360, 0, 360):
            hit = (box[:, 0] + turn <= b) & (box[:, 2] + turn >= a) \
                & (box[:, 1] <= d) & (box[:, 3] >= c)
            for i in np.flatnonzero(hit):
                r = rings[i]
                if len(r) < 3:
                    continue
                xs.append(r[:, 0] + turn)
                ys.append(r[:, 1])
                link = np.ones(len(r), np.int32)
                link[-1] = 0
                joined.append(link)
                # el corte del meridiano 180 y el del polo no son costa
                seam = (np.abs(r[:, 0]) > 179.98) | (r[:, 1] < -89.9)
                coast = link.copy()
                coast[:-1][seam[:-1] & seam[1:]] = 0
                inner.append(coast)
        if xs:
            x, y = np.concatenate(xs), np.concatenate(ys)
            self.land.setPath(pg.arrayToQPath(x, y, np.concatenate(joined)))
            self.shore.setPath(pg.arrayToQPath(x, y, np.concatenate(inner)))
        else:
            self.land.setPath(QPainterPath())
            self.shore.setPath(QPainterPath())
        self._drawn = scale, a, b, c, d

    # -- encuadre

    def world(self):
        self.look(-180, 180, -80, 85)

    def look(self, west, east, south, north):
        """Encuadra un rectángulo; ``east`` puede pasar de 180."""
        south, north = max(south, -90), min(north, 90)
        middle = (south + north) / 2
        squeeze = 1.0 if east - west > 200 else max(math.cos(math.radians(middle)), .25)
        self.view.setAspectLocked(True, squeeze)
        self.view.setRange(xRange=(west, east), yRange=(south, north), padding=.06,
                           disableAutoRange=True)

    def look_at(self, lat, lon):
        lat = np.asarray(lat, float)
        if not len(lat):
            self.world()
            return
        west, east = geo.span(lon)
        south, north = float(lat.min()), float(lat.max())
        if east - west > 300:
            self.world()
            return
        pad = max(.3 - (east - west) / 2, .3 - (north - south) / 2, 0)
        self.look(west - pad, east + pad, south - pad, north + pad)

    def look_zone(self, zone):
        if zone is None or zone.kind == "world":
            self.world()
            return
        boxes = zone.boxes()
        west, east = boxes[0][2], boxes[-1][3] + (360 if len(boxes) > 1 else 0)
        self.look(west, east, boxes[0][0], boxes[0][1])

    def sees(self, zone):
        """Si la zona entera está a la vista."""
        if zone.kind == "world":
            return True
        (x0, x1), (y0, y1) = self.view.viewRange()
        boxes = zone.boxes()
        west, east = boxes[0][2], boxes[-1][3] + (360 if len(boxes) > 1 else 0)
        return y0 <= boxes[0][0] and boxes[0][1] <= y1 and any(
            x0 <= west + turn and east + turn <= x1 for turn in (-360, 0, 360))

    # -- zona

    def show_zone(self, zone):
        path = QPainterPath()
        if zone is not None and zone.kind == "rectangle":
            east = zone.east + (360 if zone.west > zone.east else 0)
            for turn in (-360, 0, 360):
                path.addRect(QRectF(zone.west + turn, zone.south, east - zone.west,
                                    zone.north - zone.south))
        elif zone is not None and zone.kind == "circle":
            lat, lon = circle(zone.lat, zone.lon, zone.km)
            for turn in (-360, 0, 360):
                path.addPath(pg.arrayToQPath(lon + turn, lat, "all"))
        self.zone_item.setPath(path)
        self.zone_fill.setPath(path)

    def set_tool(self, tool):
        self.view.tool = tool
        self.setCursor(Qt.CursorShape.CrossCursor if tool else Qt.CursorShape.ArrowCursor)

    def _moved(self, pos):
        if self.view.sceneBoundingRect().contains(pos):
            p = self.view.mapSceneToView(pos)
            self.hovered.emit(self.points.nearest(p.x(), p.y()))
        else:
            self.hovered.emit(None)


def circle(lat, lon, km, n=181):
    """Puntos a ``km`` de un centro por el círculo máximo; la longitud no salta en 180."""
    a, d = np.linspace(0, 2 * np.pi, n), km / geo.EARTH_KM
    la, lo = math.radians(lat), math.radians(lon)
    y = np.arcsin(np.clip(math.sin(la) * math.cos(d)
                          + math.cos(la) * math.sin(d) * np.cos(a), -1, 1))
    x = lo + np.arctan2(np.sin(a) * math.sin(d) * math.cos(la),
                        math.cos(d) - math.sin(la) * np.sin(y))
    return np.degrees(y), np.degrees(np.unwrap(x))


def zone_from_drag(kind, start, now):
    """Zona de un arrastre en el mapa, o ``None`` si es demasiado pequeña."""
    if kind == "rectangle":
        s, n = sorted((max(min(start.y(), 90), -90), max(min(now.y(), 90), -90)))
        w, e = sorted((start.x(), now.x()))
        if n - s < .01 or e - w < .01:
            return None
        return geo.Zone("rectangle", south=round(s, 2), north=round(n, 2), west=round(w, 2),
                        east=round(e, 2))
    lat = max(min(start.y(), 90), -90)
    km = float(geo.distance(lat, start.x(), max(min(now.y(), 90), -90), now.x()))
    if km < 1:
        return None
    return geo.Zone("circle", lat=round(lat, 2), lon=round(float(geo.wrap(start.x())), 2),
                    km=round(km))


__all__ = ["DEPTH_STOPS", "DragBox", "MapView", "PointCloud", "RAMP", "circle", "dark_ink",
           "radii", "ramp", "zone_from_drag"]
