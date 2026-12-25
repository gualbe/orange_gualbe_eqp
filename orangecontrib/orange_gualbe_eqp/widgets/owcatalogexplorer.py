# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""El catálogo a la vista: mapa, magnitudes, acumulado y profundidad, con la selección enlazada."""
import numpy as np
import pyqtgraph as pg
from AnyQt.QtCore import QSize, Qt, QTimer
from AnyQt.QtWidgets import QHBoxLayout, QPushButton, QSizePolicy, QSlider, QSplitter, QWidget

from Orange.data import DiscreteVariable, Table
from Orange.widgets import gui
from Orange.widgets.settings import Setting
from Orange.widgets.utils.widgetpreview import WidgetPreview
from Orange.widgets.widget import Input, Output

from ..core import catalog as cat_
from ..core.geo import Zone, wrap
from ..i18n import tr
from ._base import EqpWidget
from ._common import (BLUE, ORANGE, Note, NumberAxis, Plot, TimeAxis, boolean, dark_ink, date,
                      esc, num, number, one_of, rule, sanitize_settings)
from ._map import DEPTH_STOPS, DragBox, MapView, PointCloud, radii, ramp

COLORS = (("depth", "Depth"), ("time", "Date"), ("magnitude", "Magnitude"))
SPEEDS = (("60", "1 minute"), ("30", "30 seconds"), ("15", "15 seconds"))
STEP_MS = 40


def _read(table, state):
    return cat_.from_table(table)


class Panel(Plot):
    """Gráfico con una nube de puntos y selección por arrastre."""

    def __init__(self, left, bottom):
        self.box = DragBox("select")
        super().__init__(viewBox=self.box, axisItems={"left": left, "bottom": bottom})
        self.hideButtons()
        self.setMenuEnabled(False)
        self.showGrid(True, True, .12)
        self.setMinimumSize(180, 70)
        self.getAxis("left").setWidth(58)        # igual en los tres: comparten el eje de fechas
        self.cloud = PointCloud()
        self.addItem(self.cloud)


class OWCatalogExplorer(EqpWidget):
    name = "Catalog Explorer"
    description = "Explore an earthquake catalogue on a map and in time, select events and watch " \
                  "them happen."
    icon = "icons/owcatalogexplorer.svg"
    priority = 20
    keywords = ["earthquake", "map", "seismicity", "timeline", "terremoto", "mapa", "sismicidad"]

    class Inputs:
        catalog = Input("Catalog", Table)

    class Outputs:
        selected = Output("Selected Events", Table, default=True)
        annotated = Output("Catalog", Table)

    color_by = Setting("depth")
    min_shown = Setting(-9.9)
    speed = Setting("30")
    trail = Setting(True)
    auto_apply = Setting(True)
    #: selección guardada con el flujo: índices del catálogo y su huella
    chosen = Setting(None, schema_only=True)

    want_main_area = True

    def __init__(self):
        super().__init__()
        sanitize_settings(self, dict(
            color_by=one_of(k for k, _ in COLORS), min_shown=number(-9.9, 10),
            speed=one_of(k for k, _ in SPEEDS), trail=boolean, auto_apply=boolean,
            chosen=_chosen))
        self.table = self.catalog = None
        self.selected = np.zeros(0, bool)
        self.choices = []                   # con qué fechas, zonas o límites se eligió
        self._cursor = None                 # instante de la animación, o None
        self._rubber = None

        box = self.tbox(self.controlArea, "Catalogue")
        self.facts = Note()
        box.layout().addWidget(self.facts)
        box = self.tbox(self.controlArea, "View")
        self.color_combo = self.tchoice("color_by", COLORS, self._recolor)
        self.color_combo.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        row = self.trow(box, "Colour")
        row.layout().addWidget(self.color_combo, 1)
        self.legend = Note()
        box.layout().addWidget(self.legend)
        row = self.trow(box, "Magnitude from")
        self.min_spin = gui.doubleSpin(row, self, "min_shown", -9.9, 10, .1, decimals=1,
                                       callback=self._remark, addToLayout=False)
        self.min_spin.setSpecialValueText("—")
        self.min_spin.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.min_spin.setKeyboardTracking(False)
        row.layout().addWidget(self.min_spin, 1)

        box = self.tbox(self.controlArea, "Selection")
        self.selection_note = Note()
        box.layout().addWidget(self.selection_note)
        self.clear_button = QPushButton(autoDefault=False)
        self.bind(self.clear_button.setText, "Select none")
        self.clear_button.clicked.connect(lambda: self.select(None))
        self.fit_button = QPushButton(autoDefault=False)
        self.bind(self.fit_button.setText, "Show everything")
        self.fit_button.clicked.connect(self._fit)
        row = QHBoxLayout()
        row.addWidget(self.clear_button)
        row.addWidget(self.fit_button)
        box.layout().addLayout(row)

        box = self.tbox(self.controlArea, "Animation")
        self.play_button = QPushButton(autoDefault=False)
        self.play_button.clicked.connect(self._play_clicked)
        box.layout().addWidget(self.play_button)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 1000)
        self.slider.setValue(1000)
        self.slider.valueChanged.connect(self._slid)
        box.layout().addWidget(self.slider)
        row = self.trow(box, "Lasts")
        self.speed_combo = self.tchoice("speed", SPEEDS)
        row.layout().addWidget(self.speed_combo, 1)
        self.tcheck(box, "trail", "Leave the past in grey", callback=self._remark)
        self.clock = Note()
        box.layout().addWidget(self.clock)
        gui.rubber(self.controlArea)
        gui.auto_commit(self.buttonsArea, self, "auto_apply", "x", commit=self.commit)
        self._apply_texts()

        self.map = MapView()
        self.map.setMinimumSize(190, 160)
        self.map.set_tool("select")
        self.magnitudes = Panel(NumberAxis("left"), TimeAxis("bottom"))
        self.totals = Panel(NumberAxis("left"), TimeAxis("bottom"))
        self.depths = Panel(NumberAxis("left"), TimeAxis("bottom"))
        self.depths.getViewBox().invertY(True)
        self.curve = pg.PlotDataItem(pen=pg.mkPen(BLUE, width=2))
        self.part = pg.PlotDataItem(pen=pg.mkPen(ORANGE, width=2))
        self.totals.addItem(self.curve)
        self.totals.addItem(self.part)
        self.lines = []
        for p in (self.magnitudes, self.totals, self.depths):
            line = rule(0, "#888888", dash=False)
            line.hide()
            p.addItem(line, ignoreBounds=True)
            self.lines.append(line)
            p.box.dragged.connect(lambda a, b, end, keys, p=p: self._dragged(p, a, b, end, keys))
            p.box.clicked.connect(self._clicked)
        for p in (self.totals, self.depths):
            p.setXLink(self.magnitudes)
        self.map.dragged.connect(lambda a, b, end, keys: self._dragged(self.map, a, b, end, keys))
        self.map.clicked.connect(self._clicked)
        self.map.hovered.connect(self._hovered)
        for p in (self.magnitudes, self.depths):
            p.scene().sigMouseMoved.connect(lambda pos, p=p: self._moved(p, pos))
        right = QSplitter(Qt.Orientation.Vertical)
        for p in (self.magnitudes, self.totals, self.depths):
            right.addWidget(p.framed())
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.addWidget(self.map)
        self.splitter.addWidget(right)
        self.splitter.setStretchFactor(0, 3)
        self.splitter.setStretchFactor(1, 2)
        self.splitter.setChildrenCollapsible(True)
        self.mainArea.layout().addWidget(self.splitter, 1)
        self.hint = Note()
        self.hint.setMinimumHeight(self.fontMetrics().height() * 2 + 4)
        self.hint.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.mainArea.layout().addWidget(self.hint)

        self.timer = QTimer(self, interval=STEP_MS)
        self.timer.timeout.connect(self._tick)
        self.i18n_init("catalogexplorer")
        self.retranslate_dynamic()

    def _apply_texts(self):
        """El botón de envío automático lo crea Orange con sus propios textos."""
        from AnyQt.QtWidgets import QCheckBox
        area = self.buttonsArea
        for b in area.findChildren(QPushButton):
            self.bind(b.setText, "Send")
        for c in area.findChildren(QCheckBox):
            self.bind(c.setToolTip, "Send automatically")

    # -- entrada

    @Inputs.catalog
    def set_catalog(self, data):
        self.halt()
        self._pause()
        self.clear_notes()
        self.table = data
        if data is None:
            self._show(None)
        else:
            self.launch(_read, data)

    def completed(self, result):
        found, notes = result
        if notes:
            self.say_all(self.Warning.note, notes)
        self._show(found)

    def failed(self):
        self._show(None)

    def _show(self, found):
        self.catalog = found
        self._cursor = None
        self._quiet(self.slider, 1000)
        n = 0 if found is None else len(found)
        self.selected, self.choices = np.zeros(n, bool), []
        if self.chosen and n and self.chosen[0] == _mark(found):
            i = np.array(self.chosen[1], int)
            self.selected[i[i < n]] = True
            self.choices = list(self.chosen[2])
        c = found if n else cat_.Catalog([], [], [], [])
        size = radii(c.mag)
        color = self._colors(c)
        self.map.points.set(c.lon, c.lat, color, size)
        self.magnitudes.cloud.set(c.time, c.mag, color, np.minimum(size, 7))
        self.depths.cloud.set(c.time, c.depth, color, np.minimum(size, 7))
        self._fit()
        self._remark()
        self.retranslate_dynamic()
        self.commit.now()

    def _colors(self, c):
        if self.color_by == "depth":
            return ramp(c.depth, DEPTH_STOPS)
        return ramp(c.time if self.color_by == "time" else c.mag)

    def _recolor(self):
        c = self.catalog
        if c is not None and len(c):
            color = self._colors(c)
            for cloud in (self.map.points, self.magnitudes.cloud, self.depths.cloud):
                cloud.colors = color
                cloud.refresh()
        self._tell_legend()

    def _fit(self):
        c = self.catalog
        if c is None or not len(c):
            self.map.world()
            return
        self.map.look_at(c.lat, c.lon)
        low, high = min(c.start, c.time[0]), max(c.end, c.time[-1])
        self.magnitudes.setXRange(low, high if high > low else low + 86400, padding=.02)
        for p, v in ((self.magnitudes, c.mag), (self.depths, c.depth)):
            v = v[np.isfinite(v)]
            if len(v):
                p.setYRange(v.min(), max(v.max(), v.min() + .5), padding=.08)
        self.totals.setYRange(0, max(len(c), 1), padding=.05)

    # -- selección

    def _dragged(self, panel, start, now, finished, keys):
        x0, x1 = sorted((start.x(), now.x()))
        y0, y1 = sorted((start.y(), now.y()))
        view = panel.view if panel is self.map else panel.box
        if self._rubber is not None:
            self._rubber[0].removeItem(self._rubber[1])
            self._rubber = None
        if not finished:
            item = pg.QtWidgets.QGraphicsRectItem(x0, y0, x1 - x0, y1 - y0)
            item.setPen(pg.mkPen(dark_ink(self), width=1, style=Qt.PenStyle.DashLine))
            item.setBrush(pg.mkBrush(63, 120, 184, 40))
            item.setZValue(50)
            view.addItem(item, ignoreBounds=True)
            self._rubber = view, item
            return
        c = self.catalog
        if c is None:
            return
        limits = {}
        with np.errstate(invalid="ignore"):
            if panel is self.map:
                hit = (c.lat >= y0) & (c.lat <= y1)
                lon = wrap(c.lon - x0) + 360 * (wrap(c.lon - x0) < 0)
                hit &= lon <= x1 - x0
                south, north = max(y0, -90), min(y1, 90)
                if south < north and x1 > x0:
                    limits["zone"] = Zone("rectangle", south=south, north=north, west=x0, east=x1)
                if self._cursor is not None:             # lo que aún no ha salido no se elige
                    limits["dates"] = c.start, self._cursor
            else:
                hit = (c.time >= x0) & (c.time <= x1)
                limits["dates"] = x0, x1 if self._cursor is None else min(x1, self._cursor)
                if panel is not self.totals:
                    v = c.mag if panel is self.magnitudes else c.depth
                    hit &= (v >= y0) & (v <= y1)
                    limits["mag" if panel is self.magnitudes else "depth"] = y0, y1
        if self.min_shown > -9.9:
            low, high = limits.get("mag", (-np.inf, np.inf))
            limits["mag"] = max(low, self.min_shown - 1e-6), high
        self.select(hit & self._visible(), keys, limits)

    def _clicked(self, _, keys):
        if not keys & (Qt.KeyboardModifier.ShiftModifier | Qt.KeyboardModifier.ControlModifier):
            self.select(None)

    def select(self, hit, keys=Qt.KeyboardModifier.NoModifier, limits=None):
        """Mayúsculas añade a lo elegido; Control (Comando) lo quita. ``limits`` son las fechas,
        la zona, las magnitudes o las profundidades elegidas; sin ellos, se deducen."""
        if hit is None:
            hit, mode = np.zeros(len(self.selected), bool), "set"
        elif keys & Qt.KeyboardModifier.ShiftModifier:
            mode = "add"
        elif keys & Qt.KeyboardModifier.ControlModifier:
            mode = "remove"
        else:
            mode = "set"
        c = self.catalog
        if c is None or not len(c):
            return
        made = cat_.guess_choice(c, hit, mode) if limits is None \
            else cat_.choice(c, mode=mode, **limits)
        if mode == "add":
            hit = self.selected | hit
        elif mode == "remove":
            hit = self.selected & ~hit
        choices = [made] if mode == "set" else self.choices + [made]
        if not hit.any():
            choices = []
        if (hit == self.selected).all() and choices == self.choices:
            return
        self.selected, self.choices = hit, choices
        self.chosen = (_mark(c), np.flatnonzero(hit).tolist(), choices) if hit.any() else None
        self._remark()
        self.commit.deferred()

    def _visible(self):
        c = self.catalog
        shown = np.ones(len(c), bool)
        if self.min_shown > -9.9:
            with np.errstate(invalid="ignore"):
                shown &= c.mag >= self.min_shown - 1e-6
        if self._cursor is not None:
            shown &= c.time <= self._cursor
        return shown

    def _remark(self):
        """Qué se ve y qué va apagado, según selección, magnitud y animación."""
        c = self.catalog
        if c is None or not len(c):
            self.curve.setData([], [])
            self.part.setData([], [])
            self._tell()
            return
        shown = self._visible()
        dim = None
        if self._cursor is not None:
            recent = c.time > self._cursor - (c.end - c.start) / 40
            if self.trail:
                dim = ~recent
            else:
                shown = shown & recent
        elif self.selected.any():
            dim = ~self.selected
        for cloud in (self.map.points, self.magnitudes.cloud, self.depths.cloud):
            cloud.mark(dim, shown)
        base = self._visible()
        self._cumulative(self.curve, c.time[base])
        self._cumulative(self.part, c.time[base & self.selected])
        for line in self.lines:
            line.setVisible(self._cursor is not None)
            if self._cursor is not None:
                line.setValue(self._cursor)
        self._tell()

    @staticmethod
    def _cumulative(curve, times):
        n = np.arange(1, len(times) + 1)
        if len(times) > 4000:                  # más puntos que píxeles no se ven
            i = np.unique(np.linspace(0, len(times) - 1, 4000).astype(int))
            times, n = times[i], n[i]
        curve.setData(times, n)

    # -- animación

    def _play_clicked(self):
        if self.timer.isActive():
            self._pause()
        elif self.catalog is not None and len(self.catalog):
            if self.slider.value() >= 1000:
                self._quiet(self.slider, 0)
            self._fraction = self.slider.value() / 1000
            self.timer.start()
        self._tell()

    def _pause(self):
        self.timer.stop()
        self._tell()

    def _tick(self):
        self._fraction += STEP_MS / 1000 / float(self.speed)
        if self._fraction >= 1:
            self.timer.stop()
        self.slider.setValue(int(1000 * min(self._fraction, 1)))

    def _slid(self, value):
        c = self.catalog
        if c is None or not len(c):
            return
        if not self.timer.isActive():
            self._fraction = value / 1000
        low, high = min(c.start, c.time[0]), max(c.end, c.time[-1])
        self._cursor = None if value >= 1000 else low + (high - low) * value / 1000
        self._remark()

    @staticmethod
    def _quiet(widget, value):
        widget.blockSignals(True)
        widget.setValue(value)
        widget.blockSignals(False)

    # -- salidas

    @gui.deferred
    def commit(self):
        c = self.catalog
        if c is None:
            self.Outputs.selected.send(None)
            self.Outputs.annotated.send(None)
            return
        mark = DiscreteVariable("Selected", values=("No", "Yes"))
        self.Outputs.annotated.send(cat_.rows_of(
            self.table, c, [(mark, self.selected.astype(float))]))
        self.Outputs.selected.send(
            cat_.rows_of(self.table, cat_.selection(c, self.selected, self.choices))
            if self.selected.any() else None)

    # -- textos

    def retranslate_dynamic(self):
        self.map.restyle()
        for p, text in ((self.magnitudes, "Magnitude"), (self.totals, "Cumulative number"),
                        (self.depths, "Depth (km)")):
            p.set_heading(tr(text))
        self._tell_legend()
        self._tell()
        self._tell_hint()

    def _tell_legend(self):
        from ._map import RAMP
        c = self.catalog
        if self.color_by == "depth":
            ends = "0 km", "700 km"
        elif c is None or not len(c):
            ends = "", ""
        elif self.color_by == "time":
            ends = date(c.time[0], 4), date(c.time[-1], 4)
        else:
            known = c.mag[np.isfinite(c.mag)]
            ends = (num(known.min(), 1), num(known.max(), 1)) if len(known) else ("", "")
        self.legend.setText("%s %s %s" % (ends[0], "".join(
            "<span style='color:%s'>■</span>" % r for r in RAMP), ends[1]))

    def _tell(self):
        if not hasattr(self, "timer"):
            return
        c = self.catalog
        self.play_button.setText(tr("Pause") if self.timer.isActive() else tr("Play"))
        some = c is not None and len(c) > 0
        for w in (self.play_button, self.slider, self.fit_button):
            w.setEnabled(some)
        self.clear_button.setEnabled(bool(self.selected.any()))
        if c is None:
            self.facts.setText(tr("Connect a catalogue."))
        elif not some:
            self.facts.setText(tr("The catalogue has no earthquakes."))
        else:
            self.facts.setText(tr("<b>{} earthquakes</b><br>{} to {}").format(
                num(len(c), 0), date(c.time[0]), date(c.time[-1])))
        n = int(self.selected.sum())
        if n:
            m = c.mag[self.selected]
            m = m[np.isfinite(m)]
            self.selection_note.setText(tr("<b>{} selected</b>; largest, M {}.").format(
                num(n, 0), num(m.max(), 1) if len(m) else "–"))
        else:
            self.selection_note.setText(tr("Drag on the map or on a chart. Shift adds, Ctrl "
                                           "(Command) removes."))
        self.clock.setText("<b>%s</b> · %s" % (date(self._cursor), tr("{} earthquakes").format(
            num(int((c.time <= self._cursor).sum()), 0))) if self._cursor is not None else "")

    def _moved(self, panel, pos):
        if panel.box.sceneBoundingRect().contains(pos):
            p = panel.box.mapSceneToView(pos)
            self._tell_hint(panel.cloud.nearest(p.x(), p.y()))

    def _hovered(self, i):
        self._tell_hint(i)

    def _tell_hint(self, i=None):
        c = self.catalog
        if i is not None and c is not None and i < len(c):
            text = " · ".join(t for t in (
                "<b>M %s</b>" % num(c.mag[i], 1), date(c.time[i], 16) + " UTC",
                "" if c.depth[i] != c.depth[i] else tr("{} km deep").format(num(c.depth[i], 0)),
                esc(c.place[i])) if t)
        else:
            text = tr("Point at an earthquake to see its data. Wheel to zoom; double click to "
                      "see everything.")
        self.hint.setText("<small>%s</small>" % text)

    def send_report(self):
        for text, p in (("Map", self.map), ("Magnitude", self.magnitudes),
                        ("Cumulative number", self.totals), ("Depth (km)", self.depths)):
            self.report_plot(tr(text), p.plotItem)

    def onDeleteWidget(self):
        self.timer.stop()
        super().onDeleteWidget()

    def sizeHint(self):
        return QSize(1150, 720)


def _mark(c):
    """Huella del catálogo: la selección guardada solo vale para el mismo."""
    return [len(c), float(c.time[0]), float(c.time[-1])] if len(c) else [0, 0, 0]


def _chosen(v):
    if v is None:
        return None
    mark, index, choices = v
    for c in choices:
        if c["mode"] not in ("set", "add", "remove"):
            raise ValueError(c)
        if "zone" in c:
            Zone.from_dict(c["zone"])
        [float(t) for t in c.get("dates", ())]
        for name in ("mag", "depth"):
            low, high = c.get(name, (None, None))
            [float(t) for t in (low, high) if t is not None]
    return list(mark), [int(i) for i in index if i >= 0], [dict(c) for c in choices]


if __name__ == "__main__":  # pragma: no cover
    WidgetPreview(OWCatalogExplorer).run()
