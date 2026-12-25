# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""De un catálogo a una tabla para aprender: indicadores del pasado y clase del futuro."""
import math

import numpy as np
import pyqtgraph as pg
from AnyQt.QtCore import QSize, Qt
from AnyQt.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QGridLayout, QHBoxLayout,
                             QLabel, QPushButton, QSizePolicy, QSplitter, QVBoxLayout, QWidget)

from Orange.data import Table
from Orange.widgets import gui
from Orange.widgets.settings import Setting
from Orange.widgets.utils.widgetpreview import WidgetPreview
from Orange.widgets.widget import Input, Msg, Output

from ..core import catalog as cat_
from ..core import completeness as gr
from ..core import features as ft
from ..core.geo import Zone
from ..i18n import tr
from ._base import EqpWidget, feed
from ._common import (BLUE, GREEN, ORANGE, Note, TimeAxis, band, boolean, date, num, number,
                      one_of, percent, plot, rule, sanitize_settings)
from ._map import DEPTH_STOPS, MapView, radii, ramp, zone_from_drag

ROWS = (("event", "Each earthquake"), ("step", "A fixed interval"))
FITS = (("ml", "Maximum likelihood"), ("ls", "Least squares"))
TARGET_ZONES = (("all", "The whole catalogue"), ("circle", "A circle"))
GROUPS = (("gr", "Gutenberg-Richter: b, a, η, ΔM"),
          ("pa", "Energy and cycles: T, mean M, dE½, μ, c"),
          ("bchange", "Changes in b and P(M): x1 to x7"),
          ("recent", "Recent activity"), ("space", "Position: spread and depth"))
ABOUT = {
    "b": "b-value of the window: proportion of small to large earthquakes",
    "a": "a-value: logarithm of the number of earthquakes of magnitude 0 or more in the window",
    "eta": "η: mean square deviation from the Gutenberg-Richter line",
    "dM": "ΔM: largest magnitude observed minus the expected one, a/b",
    "sigma b": "Standard error of b (Shi and Bolt)",
    "T": "Days that the window covers", "Mean magnitude": "Mean magnitude of the window",
    "log dE1/2": "Logarithm of the square root of the energy released per day",
    "mu": "μ: mean days between characteristic earthquakes",
    "c": "c: coefficient of variation of those intervals",
    "x1": "Change of b over the last 4 earthquakes", "x2": "Change of b, 4 to 8 earthquakes ago",
    "x3": "Change of b, 8 to 12 earthquakes ago", "x4": "Change of b, 12 to 16 earthquakes ago",
    "x5": "Change of b, 16 to 20 earthquakes ago", "x6": "Largest magnitude in the last 7 days",
    "x7": "Probability, by Gutenberg-Richter, that an earthquake reaches the target magnitude",
    "Events 7 d": "Earthquakes in the last 7 days",
    "Events 30 d": "Earthquakes in the last 30 days",
    "Events 90 d": "Earthquakes in the last 90 days",
    "Events 365 d": "Earthquakes in the last 365 days",
    "Max magnitude 30 d": "Largest magnitude in the last 30 days",
    "beta": "β: rate of the last 30 days compared with that of the year (Matthews and Reasenberg)",
    "Days since target": "Days since the last earthquake of the target magnitude in the zone",
    "Last magnitude": "Magnitude of the last earthquake",
    "Spread": "Typical distance (km) of the window's earthquakes from their centre",
    "Mean depth": "Mean depth (km) of the window"}


class Findings:
    pass


def _compute(table, known, o, state):
    progress, stop = feed(state)
    r = Findings()
    r.table = table
    r.cat, r.notes = known or cat_.from_table(table)
    c = r.cat
    step = c.last_step("completeness")
    r.measured = None
    if o["auto_mref"]:
        if step:
            r.mref, r.measured = step["mc"], "quality"
            r.mref = max([r.mref] + [s["min_magnitude"] for s in c.recipe["steps"]
                                     if s.get("min_magnitude") is not None])
        else:
            mag = c.mag[np.isfinite(c.mag)]
            width = max(gr.magnitude_step(mag), .1)
            mc = gr.Histogram(mag, width).mc("maxc")[0]
            r.mref = mc if mc == mc else (float(mag.min()) if len(mag) else 0.0)
            r.measured = "here"
    else:
        r.mref = o["mref"]
    r.mref = round(float(r.mref), 2)
    r.complete = step["mc"] if step else None
    r.params = p = ft.Params(
        r.mref, o["target"], o["horizon"], o["n"], o["every"], r.mref + o["above"], o["fit"],
        o["groups"], o["zone"])
    r.cautions = ft.cautions(c, p)
    r.result = ft.compute(c, p, stop, progress)
    r.tables = ft.tables(c, p, r.result, getattr(table, "name", None))
    r.future = r.tables[0].attributes[ft.FEATURES_KEY]["uses_future"]
    return r


class OWSeismicFeatures(EqpWidget):
    name = "Seismic Features"
    description = "Turn a catalogue into a table to learn from: seismicity indicators that only " \
                  "look at the past, and whether a large earthquake followed."
    icon = "icons/owseismicfeatures.svg"
    priority = 50
    keywords = ["earthquake", "forecast", "indicators", "b-value", "precursors", "features",
                "indicadores", "predicción"]

    class Inputs:
        catalog = Input("Catalog", Table)

    class Outputs:
        features = Output("Features", Table, default=True)
        now = Output("Current Situation", Table)

    class Warning(EqpWidget.Warning):
        future = Msg("{}")
        target_low = Msg("{}")
        outside = Msg("{}")
        balance = Msg("{}")

    rows = Setting("event")
    every = Setting(7.0)
    auto_mref = Setting(True)
    mref = Setting(3.0)
    n = Setting(50)
    target = Setting(5.0)
    horizon = Setting(30.0)
    target_zone = Setting("all")
    lat = Setting(23.98)
    lon = Setting(121.6)
    km = Setting(100.0)
    groups = Setting(list(ft.GROUPS))
    fit = Setting("ml")
    above = Setting(1.0)
    shown = Setting("b")

    want_main_area = True

    def __init__(self):
        super().__init__()
        sanitize_settings(self, dict(
            rows=one_of(k for k, _ in ROWS), every=number(.1, 3650), auto_mref=boolean,
            mref=number(-2, 10), n=number(5, 1000, int), target=number(-2, 10),
            horizon=number(.1, 36500), target_zone=one_of(k for k, _ in TARGET_ZONES),
            lat=number(-90, 90), lon=number(-360, 360), km=number(1, 20000), groups=_groups,
            fit=one_of(k for k, _ in FITS), above=number(0, 5), shown=one_of(ABOUT)))
        self.table = self.found = self.known = None

        box = self.tbox(self.controlArea, "What to forecast")
        grid = _grid(box)
        self.spins = {}
        self._row(grid, 0, "Magnitude from", self._spin("target", -2, 10, .1, 1))
        self._row(grid, 1, "In the next", self._spin("horizon", .1, 36500, 1, 1, "days"))
        self.zone_combo = self.tchoice("target_zone", TARGET_ZONES, self._zone_changed)
        self.zone_combo.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self._row(grid, 2, "Zone", self.zone_combo)
        self.circle_row = QWidget()
        g = QGridLayout(self.circle_row)
        g.setContentsMargins(0, 0, 0, 0)
        for i, (key, attr, low, high, step, digits) in enumerate((
                ("Latitude", "lat", -90, 90, .1, 2), ("Longitude", "lon", -360, 360, .1, 2),
                ("Radius (km)", "km", 1, 20000, 10, 0))):
            label = QLabel()
            self.bind(label.setText, key)
            g.addWidget(label, i, 0)
            g.addWidget(self._spin(attr, low, high, step, digits), i, 1)
        g.setColumnStretch(1, 1)
        box.layout().addWidget(self.circle_row)

        box = self.tbox(self.controlArea, "Rows")
        self.tradios(box, "rows", ROWS, self.run)
        grid = _grid(box)
        self._row(grid, 0, "Every", self._spin("every", .1, 3650, 1, 1, "days"))

        box = self.tbox(self.controlArea, "Earthquakes that count")
        self.auto_check = self.tcheck(box, "auto_mref", "From the completeness", callback=self.run)
        grid = _grid(box)
        self._row(grid, 0, "Reference magnitude", self._spin("mref", -2, 10, .1, 1))
        self._row(grid, 1, "Window (earthquakes)", self._spin("n", 5, 1000, 5, 0))

        box = self.tbox(self.controlArea, "Indicators")
        self.group_checks = {}
        for key, text in GROUPS:
            check = QCheckBox()
            self.bind(check.setText, text)
            check.setChecked(key in self.groups)
            check.toggled.connect(lambda on, k=key: self._group_changed(k, on))
            self.group_checks[key] = check
            box.layout().addWidget(check)
        grid = _grid(box)
        self.fit_combo = self.tchoice("fit", FITS, self.run)
        self.fit_combo.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self._row(grid, 0, "b by", self.fit_combo)
        self.fit_combo.setMinimumWidth(168)
        self._row(grid, 1, "Characteristic from +", self._spin("above", 0, 5, .1, 1))
        self.bind(self.spins["above"].setToolTip,
                  "For μ and c, the earthquakes at least this much above the reference magnitude.")
        self.stop_button = QPushButton(autoDefault=False)
        self.bind(self.stop_button.setText, "Stop")
        self.stop_button.clicked.connect(self.halt)
        self.controlArea.layout().addWidget(self.stop_button)
        gui.rubber(self.controlArea)

        top = QHBoxLayout()
        label = QLabel()
        self.bind(label.setText, "Show")
        top.addWidget(label)
        self.shown_combo = QComboBox()
        self.shown_combo.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.shown_combo.activated.connect(self._shown_changed)
        top.addWidget(self.shown_combo, 1)
        self.curve = plot(bottom=TimeAxis("bottom"), mouse=True)
        self.split = plot()
        for p in (self.curve, self.split):
            p.setMinimumSize(180, 110)
        self.curve.setMouseEnabled(True, False)
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addLayout(top)
        lay.addWidget(self.curve.framed(), 3)
        self.map = MapView()
        self.map.setMinimumSize(180, 110)
        self.map.set_tool("draw")
        self.map.dragged.connect(self._drawn)
        self.map_box = QWidget()
        lay2 = QVBoxLayout(self.map_box)
        lay2.setContentsMargins(0, 0, 0, 0)
        self.map_note = Note()
        lay2.addWidget(self.map_note)
        lay2.addWidget(self.map, 1)
        bottom = QSplitter(Qt.Orientation.Horizontal)
        bottom.addWidget(self.split.framed())
        bottom.addWidget(self.map_box)
        splitter = QSplitter(Qt.Orientation.Vertical)
        splitter.addWidget(page)
        splitter.addWidget(bottom)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        self.mainArea.layout().addWidget(splitter, 1)
        self.verdict = Note()
        self.mainArea.layout().addWidget(self.verdict)
        self.i18n_init("seismicfeatures")
        self.busy(False)
        self._tell_controls()
        self.retranslate_dynamic()

    def _spin(self, attr, low, high, step, digits, unit=None):
        spin = QDoubleSpinBox(minimum=low, maximum=high, singleStep=step, decimals=digits,
                              keyboardTracking=False)
        spin.setValue(getattr(self, attr))
        spin.setMinimumWidth(66)
        spin.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        if unit:
            self.bind(lambda t: spin.setSuffix(" " + t), unit)

        def changed(v):
            setattr(self, attr, int(v) if attr == "n" else v)
            if attr == "mref" and self.auto_mref:
                self.auto_mref = False
            if attr == "every" and self.rows != "step":
                return
            self._tell_controls()
            self.run()
        spin.valueChanged.connect(changed)
        self.spins[attr] = spin
        return spin

    def _row(self, grid, i, key, widget):
        label = QLabel()
        self.bind(label.setText, key)
        grid.addWidget(label, i, 0)
        grid.addWidget(widget, i, 1)

    # -- entrada y cambios

    @Inputs.catalog
    def set_catalog(self, data):
        self.table, self.known = data, None
        self.run()

    def _group_changed(self, key, on):
        self.groups = [k for k in ft.GROUPS if (on if k == key else k in self.groups)]
        self.run()

    def _zone_changed(self):
        self._tell_controls()
        self.run()

    def _tell_controls(self):
        circle = self.target_zone == "circle"
        self.circle_row.setVisible(circle)
        self.map_note.setVisible(circle)
        self.spins["every"].setEnabled(self.rows == "step")
        self.map.set_tool("draw" if circle else None)
        if circle:
            self.map.show_zone(self.zone())
        else:
            self.map.show_zone(None)

    def zone(self):
        return Zone("circle", lat=self.lat, lon=self.lon, km=self.km) \
            if self.target_zone == "circle" else Zone()

    def _drawn(self, start, now, finished, _):
        zone = zone_from_drag("circle", start, now)
        if zone is None:
            return
        self.map.show_zone(zone)
        if finished:
            for attr, value in (("lat", zone.lat), ("lon", zone.lon), ("km", zone.km)):
                self._put(attr, value)
            self._zone_changed()

    def _put(self, attr, value):
        spin = self.spins[attr]
        spin.blockSignals(True)
        spin.setValue(value)
        spin.blockSignals(False)
        setattr(self, attr, spin.value())

    def run(self):
        self.halt()
        self.clear_notes()
        for m in (self.Warning.future, self.Warning.target_low, self.Warning.balance,
                  self.Warning.outside):
            self.clear_msg(m)
        self._tell_controls()
        if self.table is None:
            self._finish(None)
            return
        if not self.groups:
            self._finish(None)
            self.say(self.Error.failure, "Choose at least one group of indicators.")
            return
        self.launch(_compute, self.table, self.known, dict(
            auto_mref=self.auto_mref, mref=self.mref, target=self.target, horizon=self.horizon,
            n=self.n, every=self.every if self.rows == "step" else 0, above=self.above,
            fit=self.fit, groups=tuple(self.groups), zone=self.zone()))

    def busy(self, value):
        self.stop_button.setEnabled(value)

    def failed(self):
        self._finish(None)

    def completed(self, r):
        self.known = r.cat, r.notes
        if r.notes:
            self.say_all(self.Warning.note, r.notes)
        if self.auto_mref:
            self._put("mref", r.mref)
            self.mref = r.mref
        if r.future:
            self.say(self.Warning.future, "This catalogue was declustered using the future: the "
                     "indicators know what came later and any forecast made with them will look "
                     "better than it is. Use the complete catalogue.")
        if r.cautions:
            self.say_all(self.Warning.outside, r.cautions)
        if r.params.target < r.mref:
            self.say(self.Warning.target_low, "The target magnitude is below the reference one: "
                     "the catalogue misses some of those earthquakes, and the class would be "
                     "wrong.")
        done = r.result.y[r.result.finished]
        if len(done) and (done.mean() < .02 or done.mean() > .98):
            self.say(self.Warning.balance, "Almost every row has the same class ({} Yes): change "
                     "the magnitude, the days or the zone.", percent(done.mean(), 1))
        elif not len(done):
            self.say(self.Warning.balance, "No row has its term finished: the period is shorter "
                                           "than the horizon.")
        self._finish(r)

    def _finish(self, r):
        self.found = r
        self.retranslate_dynamic()
        self.Outputs.features.send(None if r is None else r.tables[0])
        self.Outputs.now.send(None if r is None else r.tables[1])

    # -- lo que se ve

    def _shown_changed(self):
        self.shown = self.shown_combo.currentData()
        self._draw()

    def retranslate_dynamic(self):
        r = self.found
        self.map.restyle()
        self.map_note.setText("<small>%s</small>" % tr(
            "Drag on the map from the centre outwards to draw the circle."))
        self.shown_combo.clear()
        names = [] if r is None else r.result.names
        for name in names:
            self.shown_combo.addItem("%s — %s" % (name, tr(ABOUT[name])) if len(name) < 3
                                     or name in ("eta", "sigma b", "beta") else tr(ABOUT[name]),
                                     name)
        if names:
            at = names.index(self.shown) if self.shown in names else 0
            self.shown_combo.setCurrentIndex(at)
        self.shown_combo.setEnabled(bool(names))
        if r is None:
            self.map.points.set([], [], ramp([]), radii([]))
        else:
            c = r.cat
            self.map.points.set(c.lon, c.lat, ramp(c.depth, DEPTH_STOPS), radii(c.mag))
            big = c.mag >= r.params.target - 1e-6
            self.map.points.mark(dim=~big if big.any() else None)
            self.map.look_at(c.lat, c.lon)
        self._draw()
        self.verdict.setText(self.verdict_text())

    def _draw(self):
        r = self.found
        self.curve.clear()
        self.split.clear()
        self.curve.set_heading(tr("Over time; in orange, when the answer was Yes"))
        self.split.set_heading(tr("Its values before a Yes and before a No"))
        if r is None:
            return
        name = self.shown_combo.currentData()
        f = r.result
        v = f.x[:, f.names.index(name)]
        t = f.time
        # tramos de Sí seguidos; son franjas, no una por fila
        yes = (f.y > 0) & f.finished
        edges = np.flatnonzero(np.diff(np.r_[False, yes, False].astype(int)))
        spans = [(t[a], t[min(b, len(t) - 1)]) for a, b in edges.reshape(-1, 2)]
        for a, b in _merge(spans, (t[-1] - t[0]) / 600)[:400]:
            self.curve.addItem(band(a, b, ORANGE, 60))
        if (~f.finished).any():
            self.curve.addItem(band(t[~f.finished][0], t[-1], GREEN, 60))
        keep = np.isfinite(v)
        if keep.any():
            tt, vv = _thin(t[keep], v[keep], 3000)
            self.curve.addItem(pg.PlotDataItem(tt, vv, pen=pg.mkPen(BLUE, width=1.4)))
            low, high = np.quantile(v[keep], (.001, .999))
            pad = (high - low) * .08 or .5
            self.curve.setYRange(low - pad, high + pad, padding=0)
        self.curve.setXRange(t[0], max(t[-1], t[0] + 86400), padding=.01)
        done = keep & f.finished
        if done.sum() > 5:
            low, high = np.quantile(v[done], (.005, .995))
            bins = np.linspace(low, high if high > low else low + 1, 31)
            for mask, color in ((done & (f.y == 0), BLUE), (done & (f.y == 1), ORANGE)):
                if mask.sum() > 1:
                    h = np.histogram(np.clip(v[mask], low, high), bins)[0] / mask.sum()
                    soft = pg.mkColor(color)
                    soft.setAlpha(70)
                    self.split.addItem(pg.PlotDataItem(
                        bins, h, stepMode="center", pen=pg.mkPen(color, width=2), fillLevel=0,
                        brush=pg.mkBrush(soft)))
            self.split.setXRange(bins[0], bins[-1], padding=.02)
            self.split.enableAutoRange("y")
            now = v[~f.finished & keep]
            if len(now):
                self.split.addItem(rule(now[-1], GREEN))

    def verdict_text(self):
        r = self.found
        if r is None:
            return tr("Connect a catalogue.") if self.table is None else ""
        f = r.result
        done = int(f.finished.sum())
        text = tr("<b>{} rows</b> and {} indicators; reference magnitude {}.").format(
            num(done, 0), len(f.names), num(r.mref, 1))
        if done:
            text += " " + tr("In <b>{}</b> an earthquake of M ≥ {} followed within {} days.") \
                .format(percent(f.y[f.finished].mean(), 1), num(r.params.target, 1),
                        num(r.params.horizon, 0 if r.params.horizon % 1 == 0 else 1))
        text += " " + tr("<span style='color:{}'>●</span> {} rows of the current situation, until "
                         "{}: their term has not finished and nobody knows the answer.").format(
                             GREEN, num(len(f.y) - done, 0), date(f.time[-1]))
        if not r.cat.known_period:
            text += " " + tr("The catalogue does not say until when it was observed: the last "
                             "earthquake is taken as the end.")
        text += "<br><small>%s</small>" % tr(
            "When testing a model, train with the past, test with the future and leave {} days "
            "free in between.").format(num(r.params.horizon, 0 if r.params.horizon % 1 == 0
                                           else 1))
        return text

    def send_report(self):
        if self.found is not None:
            self.report_items(((tr("Show"), self.shown_combo.currentText()),))
            self.report_plot("", self.curve.plotItem)
            self.report_plot("", self.split.plotItem)
        self.report_raw("<p>%s</p>" % self.verdict_text())

    def sizeHint(self):
        return QSize(1040, 760)


def _merge(spans, gap):
    """Une los tramos separados por menos de lo que se distingue."""
    out = []
    for a, b in spans:
        if out and a - out[-1][1] <= gap:
            out[-1] = out[-1][0], b
        else:
            out.append((a, b))
    return out


def _thin(t, v, most):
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


def _grid(box):
    grid = QGridLayout()
    grid.setContentsMargins(0, 0, 0, 0)
    grid.setColumnStretch(1, 1)
    box.layout().addLayout(grid)
    return grid


def _groups(v):
    if not isinstance(v, (list, tuple)):
        raise ValueError(v)
    return [k for k in ft.GROUPS if k in v]


if __name__ == "__main__":  # pragma: no cover
    WidgetPreview(OWSeismicFeatures).run()
