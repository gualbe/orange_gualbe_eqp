# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""¿Se puede confiar en el catálogo? Lo que sobra, desde qué magnitud es completo y su b."""
import math

import numpy as np
import pyqtgraph as pg
from AnyQt.QtCore import QSize, Qt
from AnyQt.QtWidgets import (QCheckBox, QGridLayout, QPushButton, QSizePolicy, QTabWidget,
                             QVBoxLayout, QWidget)

from Orange.data import DiscreteVariable, Table
from Orange.widgets import gui
from Orange.widgets.settings import Setting
from Orange.widgets.utils.widgetpreview import WidgetPreview
from Orange.widgets.widget import Input, Msg, Output

from ..core import catalog as cat_
from ..core import completeness as gr
from ..core import quality
from ..i18n import say, tr
from ._base import EqpWidget, feed
from ._common import (BLUE, GREY, ORANGE, RED, LogAxis, Note, TimeAxis, band, boolean,
                      count, dark_ink, date, num, number, one_of, plot, rule, sanitize_settings)

METHODS = (("maxc", "Maximum curvature + 0.2"), ("gft", "Goodness of fit"),
           ("mbs", "b-value stability"), ("manual", "Set by hand"))
BOOTSTRAP = 200


class Findings:
    """Todo lo que se calcula, para pintarlo sin volver a calcular."""


def _analyse(table, known, options, state):
    progress, stop = feed(state)
    r = Findings()
    r.table, (r.cat, r.notes) = table, known or cat_.from_table(table)
    c, o = r.cat, options
    progress(.1)
    n = len(c)
    r.reason = np.full(n, -1)
    twice = quality.duplicates(c, o["seconds"], o["km"])
    kinds = {k: quality.is_earthquake(k) for k in set(c.event_type)}
    other = ~np.array([kinds[k] for k in c.event_type], bool) if n else np.zeros(0, bool)
    names = {k: quality.family(k) for k in set(c.magnitude_type)}
    r.scales = np.array([names[k] for k in c.magnitude_type], object)
    r.n_twice, r.n_other = int(twice.sum()), int(other.sum())
    r.others = sorted({k for k, ok in kinds.items() if not ok})
    unknown = ~np.isfinite(c.mag)
    # de lo último que se comprueba a lo primero: manda la primera razón
    r.reason[unknown] = quality.NO_MAGNITUDE
    r.reason[np.isin(r.scales, o["dropped"])] = quality.SCALE
    if o["drop_other"]:
        r.reason[other] = quality.NOT_QUAKE
    if o["drop_twice"]:
        r.reason[twice] = quality.DUPLICATE
    good = r.reason < 0
    r.families = {k: int((r.scales[good | (r.reason == quality.SCALE)] == k).sum())
                  for k in sorted(set(r.scales))}
    r.families = {k: v for k, v in r.families.items() if v}
    mag, time = c.mag[good], c.time[good]
    r.step = max(gr.magnitude_step(mag), .1)
    r.histogram = gr.Histogram(mag, r.step)
    r.mcs = {}
    for i, m in enumerate(gr.METHODS):
        r.mcs[m] = r.histogram.mc(m, BOOTSTRAP)
        progress(.2 + .2 * i)
        if stop():
            break
    r.mc = o["manual"] if o["method"] == "manual" else r.mcs[o["method"]][0]
    r.mc = float(gr.bins(r.mc, r.step) * r.step) if math.isfinite(r.mc) else math.nan
    r.curves = r.histogram.curves()
    window = min(max(200, len(mag) // 40), 1000)
    r.window = window
    r.windows = gr.mc_in_time(time, mag, r.step, "maxc", window, stop)
    progress(.9)
    r.since, r.fit, r.plus = None, None, None
    if math.isfinite(r.mc):
        r.since = gr.complete_since(r.windows, r.mc, r.step)
        if o["drop_early"] and r.since is not None and math.isfinite(r.since):
            r.reason[good & (c.time < r.since)] = quality.EARLY
            good = r.reason < 0
        low = np.zeros(n, bool)
        low[good] = gr.bins(c.mag[good], r.step) < gr.bins(r.mc, r.step)
        r.fit = gr.fit(c.mag[good], r.mc, r.step)
        r.plus = gr.b_positive(c.mag[good], r.step)
        r.reason[low] = quality.BELOW
    return r


class OWCatalogQuality(EqpWidget):
    name = "Catalog Quality"
    description = "Check a catalogue before using it: duplicates, events that are not " \
                  "earthquakes, magnitude of completeness and b-value."
    icon = "icons/owcatalogquality.svg"
    priority = 30
    keywords = ["completeness", "gutenberg", "richter", "b-value", "magnitude", "duplicates",
                "completitud", "duplicados"]

    class Inputs:
        catalog = Input("Catalog", Table)

    class Outputs:
        complete = Output("Complete Catalog", Table, default=True)
        removed = Output("Removed Events", Table)

    class Warning(EqpWidget.Warning):
        advice = Msg("{}")

    drop_twice = Setting(True)
    seconds = Setting(2.0)
    km = Setting(30.0)
    drop_other = Setting(True)
    dropped = Setting([])
    method = Setting("maxc")
    manual = Setting(4.5)
    drop_early = Setting(False)
    tab = Setting(0)

    want_main_area = True

    def __init__(self):
        super().__init__()
        sanitize_settings(self, dict(
            drop_twice=boolean, seconds=number(0, 600), km=number(1, 500), drop_other=boolean,
            dropped=_names, method=one_of(k for k, _ in METHODS), manual=number(-2, 10),
            drop_early=boolean, tab=number(0, 2, int)))
        self.table = self.found = self.known = None

        box = self.tbox(self.controlArea, "Remove")
        self.tcheck(box, "drop_twice", "Repeated earthquakes", callback=self.run)
        row = gui.hBox(box)
        row.layout().addSpacing(20)
        self.tlabel(row, "within")
        self.s_spin = gui.doubleSpin(row, self, "seconds", 0, 600, 1, decimals=0,
                                     callback=self.run)
        self.s_spin.setSuffix(" s")
        self.km_spin = gui.doubleSpin(row, self, "km", 1, 500, 5, decimals=0, callback=self.run)
        self.km_spin.setSuffix(" km")
        for s in (self.s_spin, self.km_spin):
            s.setKeyboardTracking(False)
            self.bind(s.setToolTip, "Two records this close in time and place are taken for the "
                                    "same earthquake seen by two networks. Too wide, it removes "
                                    "real aftershocks.")
        self.tcheck(box, "drop_other", "Events that are not earthquakes", callback=self.run)
        self.removed_note = Note()
        box.layout().addWidget(self.removed_note)

        box = self.tbox(self.controlArea, "Magnitude types")
        self.scale_note = Note()
        box.layout().addWidget(self.scale_note)
        self.scale_grid = QGridLayout()
        self.scale_grid.setContentsMargins(0, 0, 0, 0)
        box.layout().addLayout(self.scale_grid)
        self.scale_checks = {}

        box = self.tbox(self.controlArea, "Magnitude of completeness")
        self.method_combo = self.tchoice("method", METHODS, self.run)
        self.method_combo.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        box.layout().addWidget(self.method_combo)
        row = self.trow(box, "Magnitude")
        self.manual_spin = gui.doubleSpin(row, self, "manual", -2, 10, .1, decimals=1,
                                          callback=self._manual_changed)
        self.manual_spin.setKeyboardTracking(False)
        self.methods_note = Note()
        box.layout().addWidget(self.methods_note)
        self.tcheck(box, "drop_early", "Drop the years before it was complete",
                    callback=self.run)
        self.early_note = Note()
        box.layout().addWidget(self.early_note)
        self.stop_button = QPushButton(autoDefault=False)
        self.bind(self.stop_button.setText, "Stop")
        self.stop_button.clicked.connect(self.halt)
        self.controlArea.layout().addWidget(self.stop_button)
        gui.rubber(self.controlArea)

        self.tabs = QTabWidget()
        self.law = plot(left=LogAxis("left", count))
        self.law.getAxis("left").setLogMode(False)
        self.stability = plot()
        self.periods = plot(bottom=TimeAxis("bottom"))
        self.kinds = plot(bottom=TimeAxis("bottom"))
        for i, (key, ps) in enumerate((("Gutenberg-Richter", (self.law, self.stability)),
                                       ("Over time", (self.periods, self.kinds)))):
            page = QWidget()
            lay = QVBoxLayout(page)
            for p, stretch in zip(ps, (3, 2)):
                p.setMinimumSize(200, 90)
                p.getAxis("left").setWidth(52)
                lay.addWidget(p.framed(), stretch)
            self.tabs.addTab(page, "")
            self.bind(lambda t, i=i: self.tabs.setTabText(i, t), key)
        self.kinds.setXLink(self.periods)
        self.tabs.setCurrentIndex(min(self.tab, 1))
        self.tabs.currentChanged.connect(lambda i: setattr(self, "tab", i))
        self.mainArea.layout().addWidget(self.tabs, 1)
        self.verdict = Note()
        self.mainArea.layout().addWidget(self.verdict)
        self.i18n_init("catalog-quality")
        self.busy(False)
        self.retranslate_dynamic()

    # -- entrada

    @Inputs.catalog
    def set_catalog(self, data):
        self.table, self.known = data, None
        self.run()

    def _manual_changed(self):
        if self.method != "manual":
            self.method = "manual"
            self.method_combo.setCurrentIndex(self.method_combo.findData("manual"))
        self.run()

    def run(self):
        self.halt()
        self.clear_notes()
        self.clear_msg(self.Warning.advice)
        if self.table is None:
            self._finish(None)
            return
        self.launch(_analyse, self.table, self.known, dict(
            seconds=self.seconds, km=self.km, drop_twice=self.drop_twice,
            drop_other=self.drop_other, dropped=list(self.dropped), method=self.method,
            manual=self.manual, drop_early=self.drop_early))

    def busy(self, value):
        self.stop_button.setEnabled(value)

    def failed(self):
        self._finish(None)

    def completed(self, r):
        self.known = r.cat, r.notes
        if r.notes:
            self.say_all(self.Warning.note, r.notes)
        self._finish(r)

    def _finish(self, r):
        self.found = r
        if r is not None and math.isfinite(r.mc) and self.method != "manual":
            self.manual_spin.blockSignals(True)
            self.manual = round(r.mc, 1)
            self.manual_spin.blockSignals(False)
        self.manual_spin.setEnabled(True)
        self._scale_boxes()
        self.retranslate_dynamic()
        if r is None:
            self.Outputs.complete.send(None)
            self.Outputs.removed.send(None)
            return
        if not math.isfinite(r.mc):
            usable = int((r.reason < 0).sum())
            self.say(self.Warning.advice, "The completeness cannot be estimated with {} "
                     "earthquakes: it takes at least {}. Choose another method or set it by "
                     "hand.", usable, gr.MIN_EVENTS)
        keep = r.reason < 0
        c = r.cat.subset(keep)
        if self.drop_early and r.since is not None and math.isfinite(r.since):
            c.start = max(c.start, r.since)
        if math.isfinite(r.mc):
            c = c.step("completeness", mc=round(r.mc, 4), magnitude_step=r.step,
                       method=self.method, b=_plain(r.fit.b), sigma_b=_plain(r.fit.sigma))
        self.Outputs.complete.send(cat_.rows_of(r.table, c))
        gone = r.cat.subset(~keep)
        why = DiscreteVariable("Reason", values=quality.REASONS)
        self.Outputs.removed.send(cat_.rows_of(
            r.table, gone.step("removed"),
            [(why, r.reason[~keep].astype(float))]) if len(gone) else None)

    # -- tipos de magnitud

    def _scale_boxes(self):
        while self.scale_grid.count():
            self.scale_grid.takeAt(0).widget().deleteLater()
        self.scale_checks = {}
        r = self.found
        if r is None or len(r.families) < 2:
            return
        order = sorted(r.families, key=lambda k: -r.families[k])
        for i, k in enumerate(order[:10]):
            box = QCheckBox("%s (%s)" % (k or "?", num(r.families[k], 0)))
            box.setChecked(k not in self.dropped)
            box.toggled.connect(lambda on, k=k: self._scale_changed(k, on))
            self.scale_checks[k] = box
            self.scale_grid.addWidget(box, i // 2, i % 2)

    def _scale_changed(self, k, on):
        self.dropped = [d for d in self.dropped if d != k] + ([] if on else [k])
        self.run()

    # -- lo que se ve

    def retranslate_dynamic(self):
        r = self.found
        for p, text in ((self.law, "Earthquakes of each magnitude or more"),
                        (self.stability, "b-value according to where the catalogue is cut"),
                        (self.periods, "Completeness in windows of {} earthquakes"),
                        (self.kinds, "Magnitudes over time")):
            p.clear()
            p.set_heading(tr(text).format(num(r.window, 0)) if "{}" in text and r is not None
                          else tr(text).format("…"))
        self._texts()
        if r is None or not r.histogram.n:
            return
        self._draw_law(r)
        self._draw_time(r)

    def _draw_law(self, r):
        m, n, b, sigma = r.curves
        ink = dark_ink(self)
        counts = r.histogram.counts
        some = counts > 0
        soft = pg.mkColor(BLUE)
        soft.setAlpha(70)
        low = math.log10(.7)
        self.law.addItem(pg.BarGraphItem(
            x=m[some], y0=np.full(some.sum(), low), height=np.log10(counts[some]) - low,
            width=r.step * .86, brush=pg.mkBrush(soft), pen=pg.mkPen(None)))
        self.law.addItem(pg.ScatterPlotItem(m, np.log10(np.maximum(n, 1)), size=6,
                                            brush=pg.mkBrush(BLUE), pen=pg.mkPen(None)))
        top = math.log10(max(n[0], 2))
        self.law.setYRange(low, top * 1.04 + .05, padding=0)
        self.law.setXRange(m[0] - r.step, m[-1] + r.step, padding=.02)
        if math.isfinite(r.mc):
            self.law.addItem(rule(r.mc, RED))
            self.stability.addItem(rule(r.mc, RED))
            if r.fit.b == r.fit.b:
                x = np.array([r.mc, max(m[-1], r.mc + r.step)])
                self.law.addItem(pg.PlotDataItem(
                    x, np.log10(np.maximum(r.fit.expected(x), 1e-6)),
                    pen=pg.mkPen(ORANGE, width=2.5)))
        ok = np.isfinite(b) & (n >= gr.MIN_EVENTS)
        if ok.any():
            fill = pg.mkColor(BLUE)
            fill.setAlpha(50)
            up = pg.PlotDataItem(m[ok], (b + sigma)[ok], pen=pg.mkPen(None))
            down = pg.PlotDataItem(m[ok], (b - sigma)[ok], pen=pg.mkPen(None))
            for item in (up, down, pg.FillBetweenItem(up, down, brush=pg.mkBrush(fill))):
                self.stability.addItem(item)
            self.stability.addItem(pg.PlotDataItem(
                m[ok], b[ok], pen=pg.mkPen(BLUE, width=2), symbol="o", symbolSize=5,
                symbolBrush=BLUE, symbolPen=None))
            self.stability.addItem(rule(1, ink, angle=0, width=.8))
            self.stability.setYRange(0, min(np.nanmax((b + sigma)[ok]) * 1.1, 2.5), padding=0)
            self.stability.setXRange(m[0] - r.step, m[-1] + r.step, padding=.02)

    def _draw_time(self, r):
        c = r.cat
        w = r.windows[np.isfinite(r.windows[:, 2])]
        if len(w):
            x, y = np.r_[w[:, 0], w[-1, 1]], w[:, 2]
            self.periods.addItem(pg.PlotDataItem(x, y, stepMode="center",
                                                 pen=pg.mkPen(BLUE, width=2)))
            self.periods.setYRange(y.min() - .4, y.max() + .4, padding=0)
        if math.isfinite(r.mc):
            self.periods.addItem(rule(r.mc, RED, angle=0))
            self.kinds.addItem(rule(r.mc, RED, angle=0))
        if r.since is not None and math.isfinite(r.since):
            for p in (self.periods, self.kinds):
                p.addItem(band(c.start, r.since, GREY, 45))
        self.periods.setXRange(c.start, max(c.end, c.start + 86400), padding=.02)
        from ._map import PointCloud
        cloud = PointCloud()
        color = np.empty((len(c), 3), np.uint8)
        # apagado lo que se quita por otras razones que la completitud
        color[:] = pg.mkColor(BLUE).getRgb()[:3]
        color[r.reason >= 0] = pg.mkColor(GREY).getRgb()[:3]
        color[(r.reason == quality.DUPLICATE) | (r.reason == quality.NOT_QUAKE)] = \
            pg.mkColor(ORANGE).getRgb()[:3]
        cloud.set(c.time, c.mag, color, np.full(len(c), 1.5))
        self.kinds.addItem(cloud)
        m = c.mag[np.isfinite(c.mag)]
        if len(m):
            self.kinds.setYRange(m.min(), m.max() + .1, padding=.05)

    def _texts(self):
        r = self.found
        if r is None:
            for note in (self.removed_note, self.scale_note, self.methods_note, self.early_note):
                note.setText("")
                note.hide()
            self.verdict.setText(tr("Connect a catalogue."))
            return
        lines = [say("{} repeated found.", num(r.n_twice, 0))]
        if r.n_other:
            lines.append(tr("{} not earthquakes ({}).").format(
                num(r.n_other, 0), ", ".join(r.others[:4])))
        self._note(self.removed_note, " ".join(lines))
        known = [k for k in r.families if k]
        if len(known) > 1:
            text = tr("The scales are not equivalent: mixing them blurs b and completeness. "
                      "Uncheck those you do not want.")
        elif known:
            text = tr("All of the same scale: {}.").format(known[0])
        else:
            text = tr("The catalogue does not say which scale it uses.")
        self._note(self.scale_note, text)
        self._note(self.methods_note, "<br>".join("%s: %s" % (tr(label), "–" if v != v else (
            "<b>%s</b>" % num(v, 1) + ("" if s != s else " ± %s" % num(s, 2) if s >= .005
            else "")))
            for (key, label) in METHODS[:3] for v, s in (r.mcs.get(key, (math.nan, math.nan)),)))
        if not math.isfinite(r.mc) or not len(r.windows):
            text = ""
        elif r.since is None:
            text = tr("Complete at M {} in the whole period.").format(num(r.mc, 1))
        elif math.isfinite(r.since):
            text = tr("Complete at M {} only since {}.").format(num(r.mc, 1), date(r.since))
        else:
            text = tr("At the end of the period it is still not complete at M {}.").format(
                num(r.mc, 1))
        self._note(self.early_note, text)
        self.verdict.setText(self.verdict_text())

    @staticmethod
    def _note(label, text):
        label.setText(text)
        label.setVisible(bool(text))

    def verdict_text(self):
        r = self.found
        if r is None:
            return ""
        total, kept = len(r.cat), int((r.reason < 0).sum())
        if not total:
            return tr("The catalogue has no earthquakes.")
        text = tr("<b>{} of {} earthquakes</b> are kept.").format(num(kept, 0), num(total, 0))
        if r.fit is None or r.fit.b != r.fit.b:
            return text + " " + tr("There are too few to estimate b.")
        f = r.fit
        text += " " + tr("Completeness M {}; <b>b = {} ± {}</b>, a = {}.").format(
            num(r.mc, 1), num(f.b, 2), num(f.sigma, 2), num(f.a, 2))
        plus, n = r.plus
        if n >= gr.MIN_EVENTS and plus == plus:
            text += " " + tr("b from positive differences, which resists missing aftershocks: "
                             "{}.").format(num(plus, 2))
            if abs(plus - f.b) > .15:
                text += " " + tr("They disagree: the completeness probably changes over time.")
        if f.n < 200:
            text += " " + tr("With fewer than 200 earthquakes b is not reliable.")
        elif not .6 <= f.b <= 1.5:
            text += " " + tr("It is unusual: b tends to be close to 1. Check the completeness "
                             "and the magnitude types.")
        return text

    def send_report(self):
        for text, p in (("Gutenberg-Richter", self.law), ("b-value", self.stability),
                        ("Completeness over time", self.periods)):
            self.report_plot(tr(text), p.plotItem)
        self.report_raw("<p>%s</p>" % self.verdict_text())

    def sizeHint(self):
        return QSize(980, 720)


def _plain(v):
    return None if v is None or v != v else round(float(v), 6)


def _names(v):
    if not isinstance(v, (list, tuple)):
        raise ValueError(v)
    return [x for x in v if isinstance(x, str)]


if __name__ == "__main__":  # pragma: no cover
    WidgetPreview(OWCatalogQuality).run()
