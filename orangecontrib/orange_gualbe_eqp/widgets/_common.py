# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Piezas comunes de los widgets: formatos, ejes, gráficos y ajustes."""
import copy
import html
import math
import numbers
from datetime import datetime, timezone

import numpy as np
import pyqtgraph as pg
from AnyQt.QtCore import QSize, Qt
from AnyQt.QtGui import QPalette
from AnyQt.QtWidgets import QLabel, QVBoxLayout, QWidget

from Orange.widgets.visualize.utils.plotutils import PlotWidget

from ..i18n import get_language

BLUE, ORANGE, GREEN, RED, GREY = "#3F78B8", "#E08A2B", "#4E9A47", "#C8443C", "#8A8A8A"


# -- formatos -------------------------------------------------------------------------

def num(value, digits=2):
    """Número con ``digits`` decimales, separador de miles y la coma del idioma activo."""
    if value is None or not math.isfinite(value):
        return "–"
    text = "{:,.{}f}".format(value, digits)
    if get_language() == "es":
        text = text.translate(str.maketrans(",.", ".,"))
    return text.replace("-", "−")


def short(value, digits=3):
    """Número con ``digits`` cifras significativas, sin notación científica."""
    if value is None or not math.isfinite(value):
        return "–"
    if not value:
        return "0"
    return num(value, max(digits - 1 - int(math.floor(math.log10(abs(value)))), 0))


def percent(value, digits=0):
    return "–" if value is None or not math.isfinite(value) else num(100 * value, digits) + " %"


def seconds(value):
    if value is None or not math.isfinite(value):
        return "–"
    if value < .0995:
        return short(1000 * value, 2) + " ms"
    if value < 99.5:
        return short(value, 2) + " s"
    if value < 5970:
        return short(value / 60, 2) + " min"
    return short(value / 3600, 2) + " h"


def count(value):
    """Número redondo y breve para los ejes: 100k, 1M; nada por debajo de 1."""
    for top, unit in ((1e6, "M"), (1e4, "k")):
        if value >= top * .999:
            return num(value / (top if unit == "M" else 1e3), 0) + unit
    return num(value, 0) if value >= .999 else ""


def date(t, digits=10):
    """Fecha UTC, AAAA-MM-DD; con ``digits`` 16, también la hora."""
    if t is None or not math.isfinite(t):
        return "–"
    try:
        return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d %H:%M")[:digits]
    except (ValueError, OverflowError, OSError):
        return "–"


def esc(text):
    return html.escape(str(text))


def is_dark(widget):
    return widget.palette().color(QPalette.ColorRole.Base).lightness() < 128

def dark_ink(widget, alpha=255):
    """Color del texto del tema activo."""
    ink = widget.palette().color(QPalette.ColorRole.Text)
    ink.setAlpha(alpha)
    return ink


def band(low, high, color, alpha=40):
    """Franja vertical entre dos fechas."""
    fill = pg.mkColor(color)
    fill.setAlpha(alpha)
    item = pg.LinearRegionItem((low, high), movable=False, brush=pg.mkBrush(fill),
                               pen=pg.mkPen(None))
    item.setZValue(-20)
    return item


def rule(value, color, angle=90, dash=True, width=2, movable=False):
    pen = pg.mkPen(color, width=width,
                   style=Qt.PenStyle.DashLine if dash else Qt.PenStyle.SolidLine)
    line = pg.InfiniteLine(value, angle=angle, pen=pen, movable=movable)
    line.setZValue(20)
    return line


# -- gráficos -------------------------------------------------------------------------

class TimeAxis(pg.AxisItem):
    """Eje de fechas en UTC, con números y sin nombres de mes: vale en los dos idiomas."""

    STEPS = (("s", 60), ("s", 300), ("s", 900), ("s", 3600), ("s", 10800), ("s", 21600),
             ("s", 43200), ("D", 1), ("D", 2), ("D", 5), ("D", 10), ("M", 1), ("M", 3), ("M", 6),
             ("Y", 1), ("Y", 2), ("Y", 5), ("Y", 10), ("Y", 20), ("Y", 50), ("Y", 100),
             ("Y", 500))
    SECONDS = {"s": 1, "D": 86400, "M": 2629800, "Y": 31557600}

    def tickValues(self, low, high, size):
        if not high > low:
            return []
        # un año ocupa menos que una fecha entera
        unit, n = next(((u, k) for u, k in self.STEPS if (high - low) / (k * self.SECONDS[u])
                        <= max(size / (52 if u == "Y" else 85), 2)), self.STEPS[-1])
        if unit == "s":
            first = math.ceil(low / n) * n
            out = np.arange(first, high, n, dtype=float)
        else:
            a = np.datetime64(int(low), "s").astype("datetime64[%s]" % unit).astype(int)
            b = np.datetime64(int(high), "s").astype("datetime64[%s]" % unit).astype(int) + 1
            if unit == "D" and n > 1:            # los días 1, 1+n, 1+2n… de cada mes
                days = np.arange(a, b)
                stamp = days.astype("datetime64[D]")
                of = (stamp - stamp.astype("datetime64[M]")).astype(int)
                k = days[(of % n == 0) & (of + n // 2 < 30)]
            else:
                base = 1970 if unit == "Y" else 0
                k = np.arange(-(-(a + base) // n) * n - base, b)[::n]
            out = k.astype("datetime64[%s]" % unit).astype("datetime64[s]").astype(float)
        return [(n * self.SECONDS[unit], [v for v in out if low <= v <= high])]

    def tickStrings(self, values, scale, spacing):
        cut = 4 if spacing >= 3e7 else 7 if spacing >= 2.5e6 else 10
        if spacing < 86400:
            return [date(v, 16)[5:] for v in values]
        return [date(v, cut) for v in values]


class LogAxis(pg.AxisItem):
    """Eje logarítmico cuyas marcas llevan unidades (``text`` recibe el valor real)."""

    def __init__(self, orientation, text):
        super().__init__(orientation)
        self.text = text

    def tickValues(self, low, high, _):
        steps = (1,) if high - low > 3 else (1, 3) if high - low > 1.2 else (1, 2, 5)
        out = [math.log10(s) + d for d in range(math.floor(low), math.ceil(high) + 1)
               for s in steps]
        return [(1, [v for v in out if low <= v <= high])]

    def tickStrings(self, values, scale, spacing):
        return [self.text(10 ** v) for v in values]


class NumberAxis(pg.AxisItem):
    """Eje lineal con la coma decimal del idioma activo."""

    def tickStrings(self, values, scale, spacing):
        digits = max(0, math.ceil(-math.log10(spacing))) if spacing > 0 else 0
        return [num(v * scale, digits) for v in values]


class Plot(PlotWidget):
    """Gráfico con el título fuera (``framed()``): dentro, uno largo ensancha el dibujo y lo
    corta."""

    def framed(self):
        self.heading = Note()
        self.heading.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        frame = QWidget()
        lay = QVBoxLayout(frame)
        lay.setContentsMargins(0, 2, 0, 0)
        lay.setSpacing(2)
        lay.addWidget(self.heading)
        lay.addWidget(self, 1)
        return frame

    def set_heading(self, text, color=GREY):
        self.heading.setText("<span style='color:%s'>%s</span>" % (color, text) if text else "")


def plot(left=None, bottom=None, mouse=False):
    axes = {k: v for k, v in (("left", left or NumberAxis("left")),
                              ("bottom", bottom or NumberAxis("bottom"))) if v is not None}
    out = Plot(axisItems=axes)
    out.setMouseEnabled(mouse, mouse)
    out.hideButtons()
    out.setMenuEnabled(False)
    out.showGrid(True, True, .12)
    return out


# -- series largas ----------------------------------------------------------------------

def yes_spans(t, yes):
    """Las filas seguidas con un Sí, como tramos de tiempo: una franja y no una por fila."""
    edges = np.flatnonzero(np.diff(np.r_[False, yes, False].astype(int)))
    spans = [(t[a], t[min(b, len(t) - 1)]) for a, b in edges.reshape(-1, 2)]
    return merge(spans, (t[-1] - t[0]) / 600)[:400] if spans else []


def merge(spans, gap):
    """Une los tramos separados por menos de lo que se distingue."""
    out = []
    for a, b in spans:
        if out and a - out[-1][1] <= gap:
            out[-1] = out[-1][0], b
        else:
            out.append((a, b))
    return out


def thin(t, v, most):
    """Como mucho ``most`` puntos, guardando el mínimo y el máximo de cada tramo."""
    if len(t) <= most:
        return t, v
    size = math.ceil(len(t) / (most // 2))
    keep = set()
    for i in range(0, len(t), size):
        part = v[i:i + size]
        keep.update((i + int(part.argmin()), i + int(part.argmax())))
    keep = sorted(keep)
    return t[keep], v[keep]


def line(t, v, color, width=1.6):
    """Una serie que puede ser larga. Con más de 1 de grosor, Qt tarda medio segundo en pintar unos
    miles de puntos en zigzag; de grosor 1, unos milisegundos."""
    t, v = thin(t, v, 4000)
    return pg.PlotDataItem(t, v, pen=pg.mkPen(color, width=width if len(t) < 700 else 1))


# -- textos ---------------------------------------------------------------------------

NOTE_WIDTH = 270         # lo más ancho que pide una nota: el panel izquierdo no crece después


class Note(QLabel):
    """Texto con formato que ocupa lo que necesita y deja abrir sus enlaces."""

    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self.setWordWrap(True)
        self.setTextFormat(Qt.TextFormat.RichText)
        self.setOpenExternalLinks(True)
        self.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)

    def sizeHint(self):
        size = super().sizeHint()
        if size.width() > NOTE_WIDTH:
            size = QSize(NOTE_WIDTH, self.heightForWidth(NOTE_WIDTH))
        return size


# -- ajustes guardados ----------------------------------------------------------------

def one_of(values):
    values = list(values)

    def check(v):
        if v not in values:
            raise ValueError(v)
        return v
    return check


def number(low=None, high=None, kind=float):
    """Número finito recortado a ``[low, high]``."""
    def check(v):
        if isinstance(v, (bool, np.bool_)) or not isinstance(v, numbers.Real) \
                or not math.isfinite(v):
            raise ValueError(v)
        v = kind(v)
        v = v if low is None else max(kind(low), v)
        return v if high is None else min(kind(high), v)
    return check


def boolean(v):
    if isinstance(v, (bool, np.bool_)) or (isinstance(v, numbers.Integral) and v in (0, 1)):
        return bool(v)
    raise ValueError(v)


def text(v):
    if not isinstance(v, str):
        raise ValueError(v)
    return v


def sanitize_settings(widget, rules):
    """Un ajuste guardado que ya no vale vuelve a su valor por defecto, sin romper el widget."""
    settings = type(widget).settingsHandler.provider.settings
    for name, check in rules.items():
        try:
            setattr(widget, name, check(getattr(widget, name)))
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
            setattr(widget, name, copy.deepcopy(settings[name].default))
