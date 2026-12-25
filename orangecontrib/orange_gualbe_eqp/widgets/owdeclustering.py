# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Separa los sismos independientes de sus precursores y réplicas."""

import numpy as np
import pyqtgraph as pg
from AnyQt.QtCore import QRectF, QSize
from AnyQt.QtWidgets import (QPushButton, QSizePolicy, QSplitter, QStackedWidget, QVBoxLayout,
                             QWidget)
from AnyQt.QtCore import Qt

from Orange.data import ContinuousVariable, DiscreteVariable, Table
from Orange.widgets import gui
from Orange.widgets.settings import Setting
from Orange.widgets.utils.widgetpreview import WidgetPreview
from Orange.widgets.widget import Input, Msg, Output

from ..core import catalog as cat_
from ..core import decluster as dc
from ..i18n import LocalizedError, get_language, tr
from ._base import EqpWidget, feed
from ._common import (BLUE, GREY, ORANGE, RED, Note, TimeAxis, boolean, dark_ink, num, number,
                      one_of, percent, plot, rule, sanitize_settings)
from ._map import MapView, PointCloud, radii

METHODS = (("windows", "Gardner-Knopoff windows"), ("neighbours", "Nearest neighbour"))
WINDOWS = (("gardner-knopoff", "Gardner and Knopoff, 1974"), ("uhrhammer", "Uhrhammer, 1986"),
           ("gruenthal", "Grünthal"))
KIND_LABELS = ("Single", "Mainshock", "Foreshock", "Aftershock")


class Findings:
    pass


def _decluster(table, known, links, o, state):
    """``links``: los vecinos ya calculados con los mismos parámetros, o ``None``."""
    progress, stop = feed(state)
    r = Findings()
    r.table, r.links = table, links
    found, r.notes = known or cat_.from_table(table)
    r.all = found
    r.usable = np.isfinite(found.mag)
    r.cat = c = found.subset(r.usable)
    r.method, r.causal = o["method"], o["causal"]
    r.mixture = r.threshold = None
    r.from_chance = False
    if len(c) < 2:
        raise LocalizedError("It takes at least 2 earthquakes with a magnitude.")
    if o["method"] == "windows":
        r.clusters = dc.gardner_knopoff(c, o["window"], o["foreshock"] / 100, r.causal, stop)
    else:
        key = (o["b"], o["df"])
        if links is None or links[0] != key:
            r.links = key, dc.nearest(c, o["b"], o["df"], stop, lambda v: progress(.8 * v))
        near = r.links[1]
        r.mixture = dc.mixture(near.eta)
        if o["auto"] and not r.causal:
            if r.mixture is not None and r.mixture.bimodal:
                r.threshold = r.mixture.threshold
            else:
                r.from_chance = True
                some = np.random.default_rng(0).permutation(len(c))[:dc.SAMPLE]
                chance = dc.nearest(dc.shuffled(c), o["b"], o["df"], stop,
                                    lambda v: progress(.8 + .15 * v), some).eta
                chance = chance[np.isfinite(chance)]
                r.threshold = float(np.quantile(chance, dc.FALLBACK)) if len(chance) else -5.0
        else:
            r.threshold = o["threshold"]
        r.clusters = dc.families(near, r.threshold, c.mag, r.causal)
    progress(.97)
    keep = r.clusters.kept
    seen, length = c.observed(c.time), float(c.observed(c.end))      # sin los huecos
    r.before = dc.poisson_test(seen, 0, length)
    r.after = dc.poisson_test(seen[keep], 0, length)
    return r


class OWDeclustering(EqpWidget):
    name = "Declustering"
    description = "Separate mainshocks from their foreshocks and aftershocks, and test whether " \
                  "what is left is random in time."
    icon = "icons/owdeclustering.svg"
    priority = 40
    keywords = ["aftershocks", "foreshocks", "mainshock", "gardner", "knopoff", "zaliapin",
                "poisson", "réplicas", "precursores"]

    class Inputs:
        catalog = Input("Catalog", Table)

    class Outputs:
        mainshocks = Output("Mainshocks", Table, default=True)
        clusters = Output("Catalog with Clusters", Table)

    class Information(EqpWidget.Information):
        future = Msg("{}")

    method = Setting("neighbours")
    window_kind = Setting("gardner-knopoff")
    foreshock = Setting(100)
    b_value = Setting(1.0)
    dimension = Setting(1.6)
    auto = Setting(True)
    threshold = Setting(-5.0)
    causal = Setting(False)

    want_main_area = True

    def __init__(self):
        super().__init__()
        sanitize_settings(self, dict(
            method=one_of(k for k, _ in METHODS), window_kind=one_of(k for k, _ in WINDOWS),
            foreshock=number(0, 100, int), b_value=number(0, 3), dimension=number(.5, 3),
            auto=boolean, threshold=number(-20, 10), causal=boolean))
        self.table = self.found = self.known = self.links = None

        box = self.tbox(self.controlArea, "Method")
        self.tradios(box, "method", METHODS, self.run)
        self.pages = QStackedWidget()
        page = gui.vBox(None)
        self.window_combo = self.tchoice("window_kind", WINDOWS, self.run)
        self.window_combo.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        row = self.trow(page, "Windows")
        row.layout().addWidget(self.window_combo, 1)
        row = self.trow(page, "Looking back")
        self.fore_spin = gui.spin(row, self, "foreshock", 0, 100, 10, callback=self.run)
        self.fore_spin.setSuffix(" %")
        self.bind(self.fore_spin.setToolTip,
                  "Part of the time window that is also searched before each earthquake, for its "
                  "foreshocks.")
        gui.rubber(page)
        self.pages.addWidget(page)
        page = gui.vBox(None)
        row = self.trow(page, "b-value")
        self.b_spin = gui.doubleSpin(row, self, "b_value", 0, 3, .1, decimals=2,
                                     callback=self.run)
        row = self.trow(page, "Fractal dimension")
        self.df_spin = gui.doubleSpin(row, self, "dimension", .5, 3, .1, decimals=2,
                                      callback=self.run)
        self.auto_check = self.tcheck(page, "auto", "Automatic threshold", callback=self.run)
        row = self.trow(page, "Threshold (log η)")
        self.threshold_spin = gui.doubleSpin(row, self, "threshold", -20, 10, .1, decimals=2,
                                             callback=self._threshold_typed)
        for s in (self.fore_spin, self.b_spin, self.df_spin, self.threshold_spin):
            s.setKeyboardTracking(False)
        gui.rubber(page)
        self.pages.addWidget(page)
        box.layout().addWidget(self.pages)

        box = self.tbox(self.controlArea, "If you are going to forecast")
        self.tcheck(box, "causal", "Decide each one only with the past", callback=self.run)
        note = Note()
        box.layout().addWidget(note)
        self.bind(note.setText,
                  "Knowing that an earthquake was a mainshock takes knowing what came later. With "
                  "this option only aftershocks of earlier events are removed.")

        box = self.tbox(self.controlArea, "Result")
        self.result_note = Note()
        box.layout().addWidget(self.result_note)
        self.stop_button = QPushButton(autoDefault=False)
        self.bind(self.stop_button.setText, "Stop")
        self.stop_button.clicked.connect(self.halt)
        self.controlArea.layout().addWidget(self.stop_button)
        gui.rubber(self.controlArea)

        self.map = MapView()
        self.totals = plot(bottom=TimeAxis("bottom"))
        self.timeline = plot(bottom=TimeAxis("bottom"))
        self.histogram = plot()
        self.plane = plot()
        for p in (self.map, self.totals, self.timeline, self.histogram, self.plane):
            p.setMinimumSize(190, 100)
        for p in (self.totals, self.timeline):
            p.getAxis("left").setWidth(52)
        self.timeline.setXLink(self.totals)
        self.near_box = QWidget()
        lay = QVBoxLayout(self.near_box)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.histogram.framed())
        lay.addWidget(self.plane.framed())
        left, right = QSplitter(Qt.Orientation.Vertical), QSplitter(Qt.Orientation.Horizontal)
        for p in (self.totals, self.timeline):
            left.addWidget(p.framed())
        left.addWidget(self.map)
        right.addWidget(left)
        right.addWidget(self.near_box)
        right.setStretchFactor(0, 3)
        right.setStretchFactor(1, 2)
        self.mainArea.layout().addWidget(right, 1)
        self.verdict = Note()
        self.mainArea.layout().addWidget(self.verdict)
        self.line = rule(0, RED, movable=True)
        self.line.sigPositionChangeFinished.connect(self._threshold_dragged)
        self.i18n_init("declustering")
        self.busy(False)
        self._tell_controls()
        self.retranslate_dynamic()

    # -- entrada

    @Inputs.catalog
    def set_catalog(self, data):
        self.table, self.known, self.links = data, None, None
        self.run()

    def _threshold_typed(self):
        self.auto = False
        self.run()

    def _threshold_dragged(self):
        self.threshold = round(float(self.line.value()), 2)
        self._threshold_typed()

    def _tell_controls(self):
        self.pages.setCurrentIndex([k for k, _ in METHODS].index(self.method))
        self.fore_spin.setEnabled(not self.causal)
        self.auto_check.setEnabled(not self.causal)
        self.near_box.setVisible(self.method == "neighbours")

    def run(self):
        self.halt()
        self.clear_notes()
        self.clear_msg(self.Information.future)
        self._tell_controls()
        if self.table is None:
            self._finish(None)
            return
        self.launch(_decluster, self.table, self.known, self.links, dict(
            method=self.method, window=self.window_kind, foreshock=self.foreshock,
            b=self.b_value, df=self.dimension, auto=self.auto, threshold=self.threshold,
            causal=self.causal))

    def busy(self, value):
        self.stop_button.setEnabled(value)

    def failed(self):
        self._finish(None)

    def completed(self, r):
        self.known, self.links = (r.all, r.notes), r.links
        if r.notes:
            self.say_all(self.Warning.note, r.notes)
        elif r.from_chance:
            self.say(self.Warning.note, "Two separate populations cannot be told apart, so there "
                     "may be few aftershocks. The threshold is the one that would remove 1 % of "
                     "the earthquakes if they were random.")
        if not r.causal:
            self.say(self.Information.future, "This separation uses the future. Do not make "
                     "indicators from it to forecast: use the complete catalogue, or the option "
                     "that decides only with the past.")
        self._finish(r)

    def _finish(self, r):
        self.found = r
        if r is not None and r.threshold is not None:
            self.threshold_spin.blockSignals(True)
            self.threshold = round(r.threshold, 2)
            self.threshold_spin.blockSignals(False)
        self.retranslate_dynamic()
        if r is None:
            self.Outputs.mainshocks.send(None)
            self.Outputs.clusters.send(None)
            return
        k = r.clusters
        step = dict(method=self.method, uses_future=not r.causal, causal=r.causal)
        if self.method == "windows":
            step.update(window=self.window_kind, foreshock=self.foreshock / 100)
        else:
            step.update(b=self.b_value, df=self.dimension, threshold=round(r.threshold, 4))
        done = r.cat.step("declustering", **step)
        self.Outputs.mainshocks.send(cat_.rows_of(r.table, done.subset(k.kept)))
        roles = dict(zip(dc.KINDS, np.bincount(k.kind, minlength=len(dc.KINDS)).tolist()))
        marked = r.cat.step("clusters", method=self.method, roles_use_future=not r.causal,
                            roles=roles)
        self.Outputs.clusters.send(cat_.rows_of(r.table, marked, [
            (ContinuousVariable("Cluster", 0), k.group + 1.0),
            (ContinuousVariable("Cluster Size", 0), k.size.astype(float)),
            (DiscreteVariable("Role", values=dc.KINDS), k.kind.astype(float)),
            (DiscreteVariable("Independent", values=("No", "Yes")), k.kept.astype(float))]))

    # -- lo que se ve

    def retranslate_dynamic(self):
        r = self.found
        self.map.restyle()
        for p, text in ((self.totals, "Cumulative number"), (self.timeline, "Magnitude"),
                        (self.histogram, "Distance to the nearest neighbour (log η)"),
                        (self.plane, "Its two parts: time and space")):
            p.clear()
            p.set_heading(tr(text))
        if r is None:
            self.map.points.set([], [], np.zeros((0, 3), np.uint8), np.zeros(0))
            self.result_note.setText(tr("Connect a catalogue."))
            self.verdict.setText("")
            return
        c, keep = r.cat, r.clusters.kept
        colors = np.empty((len(c), 3), np.uint8)
        colors[:] = pg.mkColor(ORANGE).getRgb()[:3]
        colors[keep] = pg.mkColor(BLUE).getRgb()[:3]
        self.map.points.set(c.lon, c.lat, colors, radii(c.mag))
        self.map.look_at(c.lat, c.lon)
        cloud = PointCloud()
        cloud.set(c.time, c.mag, colors, np.minimum(radii(c.mag), 5))
        self.timeline.addItem(cloud)
        self.timeline.setYRange(c.mag.min(), c.mag.max() + .1, padding=.06)
        for t, color, width in ((c.time, ORANGE, 2), (c.time[keep], BLUE, 2.5)):
            i = np.unique(np.linspace(0, len(t) - 1, 4000).astype(int)) if len(t) else []
            self.totals.addItem(pg.PlotDataItem(t[i], np.asarray(i) + 1,
                                                pen=pg.mkPen(color, width=width)))
        # lo que haría una tasa constante
        self.totals.addItem(pg.PlotDataItem([c.start, c.end], [0, keep.sum()], pen=pg.mkPen(
            dark_ink(self, 150), width=1, style=Qt.PenStyle.DashLine)))
        self.totals.setXRange(c.start, max(c.end, c.start + 86400), padding=.02)
        self.totals.setYRange(0, len(c), padding=.04)
        if r.method == "neighbours":
            self._draw_neighbours(r)
        self.result_note.setText(self.result_text())
        self.verdict.setText(self.verdict_text())

    def _draw_neighbours(self, r):
        near = r.links[1]
        eta = near.eta[np.isfinite(near.eta)]
        if len(eta) < 2:
            return
        low, high = np.quantile(eta, (.001, .999))
        n, edges = np.histogram(eta, bins=60, range=(low - .5, high + .5))
        soft = pg.mkColor(BLUE)
        soft.setAlpha(90)
        self.histogram.addItem(pg.BarGraphItem(
            x0=edges[:-1], x1=edges[1:], height=n, y0=0, brush=pg.mkBrush(soft),
            pen=pg.mkPen(None)))
        if r.mixture is not None:
            x = np.linspace(edges[0], edges[-1], 300)
            scale = len(eta) * (edges[1] - edges[0])
            for i, color in ((0, ORANGE), (1, BLUE)):
                self.histogram.addItem(pg.PlotDataItem(
                    x, scale * r.mixture.density(x, i), pen=pg.mkPen(color, width=2)))
        self.histogram.setYRange(0, n.max() * 1.08, padding=0)
        self.line.blockSignals(True)
        self.line.setValue(r.threshold)
        self.line.blockSignals(False)
        self.histogram.addItem(self.line)
        self.histogram.setXRange(edges[0], edges[-1], padding=.01)
        # densidad en el plano tiempo-espacio
        t, s = near.time[near.valid], near.space[near.valid]
        t0, t1 = np.quantile(t, (.002, .998))
        s0, s1 = np.quantile(s, (.002, .998))
        h, tx, sy = np.histogram2d(t, s, bins=(70, 50), range=((t0 - .3, t1 + .3),
                                                             (s0 - .3, s1 + .3)))
        from ._map import RAMP
        from scipy.ndimage import gaussian_filter
        h = np.sqrt(gaussian_filter(h, .8))
        table = np.array([pg.mkColor(v).getRgb()[:3] for v in RAMP], float)
        level = h / max(h.max(), 1e-9)
        rgba = np.empty(h.shape + (4,), np.uint8)
        for i in range(3):
            rgba[..., i] = np.interp(level, np.linspace(0, 1, len(RAMP)), table[::-1, i])
        rgba[..., 3] = np.clip(level * 900, 0, 255)
        image = pg.ImageItem(rgba)
        image.setRect(QRectF(tx[0], sy[0], tx[-1] - tx[0], sy[-1] - sy[0]))
        self.plane.addItem(image)
        self.plane.addItem(pg.PlotDataItem(
            [tx[0], tx[-1]], [r.threshold - tx[0], r.threshold - tx[-1]],
            pen=pg.mkPen(RED, width=2, style=Qt.PenStyle.DashLine)))
        self.plane.setXRange(tx[0], tx[-1], padding=.01)
        self.plane.setYRange(sy[0], sy[-1], padding=.01)

    def result_text(self):
        r = self.found
        kind = np.bincount(r.clusters.kind, minlength=4)
        kept, n = int(r.clusters.kept.sum()), len(r.cat)
        rows = [tr("<b>{} independent</b> of {} ({})").format(
            num(kept, 0), num(n, 0), percent(kept / n))]
        for i in (dc.AFTER, dc.FORE):
            rows.append("%s: %s" % (tr({dc.AFTER: "Aftershocks", dc.FORE: "Foreshocks"}[i]),
                                    num(int(kind[i]), 0)))
        rows.append("%s: %s" % (tr("Clusters"), num(r.clusters.count, 0)))
        out = int((~r.usable).sum())
        if out:
            rows.append(tr("{} without magnitude are left out.").format(num(out, 0)))
        rows.append("<span style='color:%s'>●</span> %s <span style='color:%s'>●</span> %s" % (
            BLUE, tr("independent"), ORANGE, tr("dependent")))
        return "<br>".join(rows)

    def verdict_text(self):
        r = self.found
        if r.after is None:
            return tr("With fewer than 20 independent earthquakes it cannot be tested whether "
                      "they are random in time.")
        p = r.after.p
        shown = "p &lt; 0.001" if p < .001 else "p = %.3f" % p
        if get_language() == "es":
            shown = shown.replace(".", ",")
        if p >= .05:
            text = tr("What is left <b>is compatible with a Poisson process</b> ({}): no sign of "
                      "aftershocks remains.").format(shown)
        elif r.after.p_chi2 < r.after.p_ks:
            text = tr("What is left <b>is not random in time</b> ({}): there are still groups. "
                      "Either aftershocks remain or the completeness changes.").format(shown)
        else:
            text = tr("What is left <b>is not random in time</b> ({}): its rate changes over the "
                      "period. Check in Catalog Quality since when it is complete.").format(shown)
        if self.found.mixture is not None and r.method == "neighbours":
            m = r.mixture
            text += " " + (tr("The two populations are well separated (D = {}).") if m.bimodal
                           else tr("The two populations overlap (D = {}).")).format(
                               num(m.separation, 1))
        return text

    def send_report(self):
        for text, p in (("Cumulative number", self.totals), ("Magnitude", self.timeline)):
            self.report_plot(tr(text), p.plotItem)
        if self.found is not None:
            if self.found.method == "neighbours":
                self.report_plot(tr("Distance to the nearest neighbour (log η)"),
                                 self.histogram.plotItem)
            self.report_raw("<p>%s</p><p>%s</p>" % (self.result_text(), self.verdict_text()))

    def sizeHint(self):
        return QSize(1100, 740)


if __name__ == "__main__":  # pragma: no cover
    WidgetPreview(OWDeclustering).run()
