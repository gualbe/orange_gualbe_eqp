# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""La probabilidad del plazo que empieza ahora, con lo necesario para saber cuánto vale."""
import time

import pyqtgraph as pg
from AnyQt.QtCore import QSize, Qt
from AnyQt.QtWidgets import QSplitter

from Orange.base import Model
from Orange.data import Table
from Orange.evaluation import Results
from Orange.widgets import gui
from Orange.widgets.utils.widgetpreview import WidgetPreview
from Orange.widgets.widget import Input, Msg, Output

from ..core import evaluation as ev
from ..core import forecast as fc
from ..core.catalog import DAY
from ..i18n import tr
from ._base import EqpWidget
from ._common import (BLUE, GREY, Note, TimeAxis, band, date, dark_ink, esc, line, num, percent,
                      plot, yes_spans)
from ._methods import chance, days, shown, soft, target


def _forecast(model, situation, results, _state):
    return fc.make(model, situation, results)


class OWEarthquakeForecast(EqpWidget):
    name = "Earthquake Forecast"
    description = "The probability for the term that begins now, next to that of the references " \
                  "and to what happened other times."
    icon = "icons/owearthquakeforecast.svg"
    priority = 80
    keywords = ["probability", "forecast", "earthquake", "pronóstico", "probabilidad", "current"]

    class Inputs:
        model = Input("Model", Model, default=True)
        situation = Input("Current Situation", Table, default=True)
        results = Input("Evaluation Results", Results)

    class Outputs:
        forecast = Output("Forecast", Table)

    class Warning(EqpWidget.Warning):
        old = Msg("{}")
        worth = Msg("{}")
        quake = Msg("{}")

    want_main_area = True

    def __init__(self):
        super().__init__()
        self.model = self.situation = self.results = self.found = None
        self.clock = time.time

        box = self.tbox(self.controlArea, "What is forecast")
        self.task_note = Note()
        box.layout().addWidget(self.task_note)
        box = self.tbox(self.controlArea, "How far the data go")
        self.data_note = Note()
        box.layout().addWidget(self.data_note)
        box = self.tbox(self.controlArea, "How good it has been")
        self.worth_note = Note()
        box.layout().addWidget(self.worth_note)
        gui.rubber(self.controlArea)
        self.limits_note = Note()
        self.controlArea.layout().addWidget(self.limits_note)

        self.verdict = Note()
        self.mainArea.layout().addWidget(self.verdict)
        self.bars, self.curve = plot(left=pg.AxisItem("left")), plot(bottom=TimeAxis("bottom"))
        self.bars.showGrid(True, False, .12)
        for p in (self.bars, self.curve):
            p.setMinimumSize(220, 110)
        splitter = QSplitter(Qt.Orientation.Vertical)
        splitter.addWidget(self.bars.framed())
        splitter.addWidget(self.curve.framed())
        self.mainArea.layout().addWidget(splitter, 1)
        self.i18n_init("earthquakeforecast")
        self.retranslate_dynamic()

    @Inputs.model
    def set_model(self, model):
        self.model = model

    @Inputs.situation
    def set_situation(self, data):
        self.situation = data

    @Inputs.results
    def set_results(self, results):
        self.results = results

    def handleNewSignals(self):
        self.run()

    def run(self):
        self.halt()
        self.clear_notes()
        for m in (self.Warning.old, self.Warning.worth, self.Warning.quake):
            self.clear_msg(m)
        if self.model is None or self.situation is None:
            self._finish(None)
            return
        self.found = None
        self.retranslate_dynamic()
        self.launch(_forecast, self.model, self.situation, self.results)

    def failed(self):
        self._finish(None)

    def completed(self, f):
        age = (self.clock() - f.start) / DAY
        if self.clock() >= f.end:
            self.say(self.Warning.old, "The data end on {} and this term ended on {}: this is no "
                     "longer a forecast. Download the catalogue again.", date(f.start),
                     date(f.end))
        elif age > max(1, .1 * f.task.horizon):
            self.say(self.Warning.old, "The data end {} days ago, on {}: what came later is not "
                     "taken into account. Download the catalogue again.", num(age, 0),
                     date(f.start))
        worth = {ev.WORSE: "In the evaluation, a reference was better than this model: look at the "
                           "references first.",
                 ev.UNKNOWN: "The evaluation cannot tell whether this model improves on the "
                             "references: look at them too.",
                 ev.FEW: "There were too few data to know whether this model improves on the "
                         "references: look at them too.",
                 fc.NOT_EVALUATED: "Nobody has checked this model: connect its Learner to "
                                   "Forecast Evaluation, and that widget to this one.",
                 fc.OTHER: "The evaluation connected is of another forecast: other magnitude, days "
                           "or zone."}.get(f.status)
        if worth:
            self.say(self.Warning.worth, worth)
        if f.after_quake:
            self.say(self.Warning.quake, "This model has only seen moments when there had just been "
                     "an earthquake, and now is not one of them: it will tend to give too much. "
                     "Choose rows at a fixed interval in Seismic Features.")
        self._finish(f)

    def _finish(self, f):
        self.found = f
        self.retranslate_dynamic()
        self.Outputs.forecast.send(None if f is None else fc.table(f))

    # -- lo que se ve

    def retranslate_dynamic(self):
        f = self.found
        self.limits_note.setText("<small>%s</small>" % tr(
            "A probability is not a prediction, and this is not a warning system. For your safety, "
            "follow your civil protection authorities."))
        self.bars.clear()
        self.curve.clear()
        self.bars.set_heading(tr("Probability in the term, by method"))
        self.curve.set_heading("")
        if f is None:
            self.verdict.setText(tr("Connect a Model, and the output Current Situation of Seismic "
                                    "Features.") if self.task is None else "")
            for n in (self.task_note, self.data_note, self.worth_note):
                n.setText("–")
            return
        self.verdict.setText(self.verdict_text())
        self.task_note.setText(tr("An earthquake of {}").format(target(f.task)))
        self.data_note.setText(self.data_text())
        self.worth_note.setText(self.worth_text())
        self._draw_bars(f)
        self._draw_curve(f)

    def _draw_bars(self, f):
        rows = [(f.name, f.p, BLUE)] + [(shown(n), p, GREY) for n, p in f.references]
        y = [len(rows) - 1 - i for i in range(len(rows))]
        self.bars.addItem(pg.BarGraphItem(
            x0=0, x1=[100 * p for _, p, _ in rows], y=y, height=.56, pen=pg.mkPen(None),
            brushes=[pg.mkBrush(soft(c, 200)) for *_, c in rows]))
        top = max(100 * max(p for _, p, _ in rows) * 1.25, 1)
        for (_, p, _), at in zip(rows, y):
            label = pg.TextItem(chance(p), color=dark_ink(self), anchor=(0, .5))
            label.setPos(100 * p + top * .008, at)
            self.bars.addItem(label)
        names = [n if len(n) <= 26 else n[:25] + "…" for n, *_ in rows]
        self.bars.getAxis("left").setTicks([list(zip(y, map(shown, names)))])
        self.bars.setXRange(0, top, padding=0)
        self.bars.setYRange(-.6, len(rows) - .4, padding=0)

    def _draw_curve(self, f):
        now_t, now_p = f.rows
        first, high = now_t[0], now_p.max()
        if f.past is None:
            self.curve.set_heading(tr("Its probability on the rows of the current situation"))
        else:
            t, p, y = f.past
            self.curve.set_heading(tr("Its probability in the evaluation; in grey, when an "
                                      "earthquake followed. At the end, now"))
            for a, b in yes_spans(t, y > 0):
                self.curve.addItem(band(a, b, GREY, 70))
            first, high = t[0], max(high, p.max())
            self.curve.addItem(line(t, 100 * p, BLUE))
        self.curve.addItem(line(now_t, 100 * now_p, BLUE))
        self.curve.addItem(pg.ScatterPlotItem([f.start], [100 * f.p], size=11,
                                              brush=pg.mkBrush(BLUE), pen=pg.mkPen("w")))
        self.curve.getAxis("left").setLabel("%")
        self.curve.setXRange(first, max(f.start, first + DAY), padding=.02)
        self.curve.setYRange(0, max(105 * high, 1), padding=0)

    def verdict_text(self):
        f = self.found
        text = tr("From {} to {}, probability of an earthquake of {} according to {}: <b>{}</b>.") \
            .format(date(f.start), date(f.end), target(f.task, False), esc(shown(f.name)),
                    chance(f.p))
        if f.references:
            text += " " + tr("The references: {}.").format(", ".join(
                "%s %s" % (shown(n), chance(p)) for n, p in f.references))
        text = "<big>%s</big>" % text
        if f.p < .995:
            text += "<br>" + tr("In {} of every 100 situations like this, it expects none.").format(
                num(100 - 100 * f.p, 0 if .005 <= f.p <= .995 else 1))
        return text

    def data_text(self):
        f = self.found
        lines = [tr("Until {} (UTC)").format("<b>%s</b>" % date(f.start, 16))]
        if not f.task.known_end:
            lines.append(tr("The catalogue does not say until when it was observed: the last "
                            "earthquake is taken as the end."))
        lines.append(tr("Term: {} days, until {}").format(days(f.task.horizon), date(f.end)))
        return "<br>".join(lines)

    def worth_text(self):
        f = self.found
        head = {ev.BETTER: "In the evaluation, <b>it improved on all the references</b>.",
                ev.WORSE: "In the evaluation, <b>a reference was better</b>.",
                ev.UNKNOWN: "In the evaluation, <b>it cannot be told</b> whether it improves on the "
                            "references.",
                ev.FEW: "In the evaluation there were <b>too few data</b> to compare it with the "
                        "references.",
                fc.REFERENCE: "It is one of the references.",
                fc.NOT_EVALUATED: "<b>Not known</b>: it has not been evaluated.",
                fc.OTHER: "<b>Not known</b>: the evaluation is of another forecast."}[f.status]
        text = tr(head)
        if f.past is None:
            return text
        if f.similar is None:
            return text + "<br>" + tr("In the test it never gave a value like this one: there is "
                                      "nothing to compare it with.")
        n, low, high, share, blocks = f.similar
        same = chance(low) == chance(high)
        text += "<br>" + tr("When it gave a similar value ({}), an earthquake followed in <b>{}</b> "
                            "of the {} rows.").format(
                                chance(low) if same else "%s – %s" % (chance(low), chance(high)),
                                percent(share), num(n, 0))
        if blocks < ev.MIN_BLOCKS:
            text += " " + tr("They come from only {} separate periods: take it as a hint.").format(
                blocks)
        return text

    def send_report(self):
        if self.found is None:
            return
        self.report_raw("<p>%s</p><p>%s</p><p>%s</p>" % (
            self.verdict_text(), self.data_text(), self.worth_text()))
        self.report_plot("", self.bars.plotItem)
        self.report_plot("", self.curve.plotItem)
        self.report_raw("<p>%s</p>" % self.limits_note.text())

    def sizeHint(self):
        return QSize(960, 640)


if __name__ == "__main__":  # pragma: no cover
    WidgetPreview(OWEarthquakeForecast).run()
