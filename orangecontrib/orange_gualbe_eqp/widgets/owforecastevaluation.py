# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Aprender del pasado y probar con lo que vino después, siempre junto a las referencias."""
import numpy as np
import pyqtgraph as pg
from AnyQt.QtCore import QSize, Qt
from AnyQt.QtWidgets import (QAbstractItemView, QHeaderView, QPushButton, QSpinBox, QSplitter,
                             QTableWidget, QTableWidgetItem)

from Orange.base import Learner
from Orange.data import Table
from Orange.evaluation import Results
from Orange.widgets import gui
from Orange.widgets.settings import Setting
from Orange.widgets.utils.widgetpreview import WidgetPreview
from Orange.widgets.widget import Input, Msg, MultiInput, Output

from ..core import catalog as cat_
from ..core import evaluation as ev
from ..i18n import LocalizedMessage, msg_text, tr
from ._base import EqpWidget, feed
from ._common import (BLUE, Note, TimeAxis, dark_ink, esc, line, num, number, percent,
                      plot, rule, sanitize_settings)
from ._common import text as text_
from ._methods import COLORS, EXTRA, days, dot, shown, target

COLUMNS = (("auc", "AUC", "Area under the ROC curve: how often it gives more probability to a Yes "
            "than to a No. 0.5 is chance; 1, perfect."),
           ("ap", "Precision", "Average precision: how right it is when it gives high values. "
            "Compare it with the frequency of Yes."),
           ("brier", "Brier", "Mean square error of the probabilities. The smaller, the better. "
            "The verdict is made with this one."),
           ("r", "R", "R of Hanssen-Kuiper: part of the Yes that it announces, minus part of the "
            "No that it announces. 0 is chance; 1, perfect."),
           ("gain", "Gain", "Probability gain: how many times more frequent the Yes are when it "
            "announces them. 1 is chance."))
VERDICTS = {ev.BETTER: "Yes, it improves", ev.WORSE: "No, it is worse", ev.UNKNOWN: "Cannot be told",
            ev.FEW: "Too few data"}


class Findings:
    pass


def _evaluate(data, learners, table, known, o, state):
    progress, stop = feed(state)
    r = Findings()
    if table is not None and known is None:
        cat, notes = cat_.from_table(table)
        known = cat, notes
    r.known = known
    cat = known[0] if known else None
    r.e = ev.evaluate(data, learners, cat, o["cuts"], o["learn"] / 100, should_stop=stop,
                      progress=progress)
    r.future = r.e.task.uses_future or cat is not None and any(
        s.get("uses_future") for s in cat.recipe.get("steps", ()))
    return r


class OWForecastEvaluation(EqpWidget):
    name = "Forecast Evaluation"
    description = "Train with the past, test with the future, and see whether a model improves on " \
                  "the seismological references."
    icon = "icons/owforecastevaluation.svg"
    priority = 70
    keywords = ["molchan", "brier", "hanssen", "kuiper", "probability gain", "validation",
                "earthquake", "evaluación", "test and score"]

    class Inputs:
        data = Input("Data", Table, default=True)
        learner = MultiInput("Learner", Learner, filter_none=True)
        catalog = Input("Catalog", Table)

    class Outputs:
        results = Output("Evaluation Results", Results)

    class Warning(EqpWidget.Warning):
        future = Msg("{}")
        failures = Msg("{}")
        skipped = Msg("{}")

    cuts = Setting(5)
    learn = Setting(50)
    chosen = Setting("")

    want_main_area = True

    def __init__(self):
        super().__init__()
        sanitize_settings(self, dict(cuts=number(1, 50, int), learn=number(10, 90, int),
                                     chosen=text_))
        self.data = self.table = self.known = self.found = None
        self.learners = []

        box = self.tbox(self.controlArea, "Test")
        for attr, key, low, high, step, unit in (("learn", "Only to learn, the first", 10, 90, 5, " %"),
                                                 ("cuts", "Cuts in the rest", 1, 50, 1, "")):
            row = self.trow(box, key)
            spin = QSpinBox(minimum=low, maximum=high, singleStep=step, suffix=unit,
                            value=getattr(self, attr), keyboardTracking=False)
            spin.valueChanged.connect(lambda v, a=attr: self._changed(a, v))
            row.layout().addWidget(spin)
        self.how_note = Note()
        box.layout().addWidget(self.how_note)

        box = self.tbox(self.controlArea, "What was tested")
        self.result_note = Note()
        box.layout().addWidget(self.result_note)
        self.stop_button = QPushButton(autoDefault=False)
        self.bind(self.stop_button.setText, "Stop")
        self.stop_button.clicked.connect(self.halt)
        self.controlArea.layout().addWidget(self.stop_button)
        gui.rubber(self.controlArea)

        self.verdict = Note()
        self.mainArea.layout().addWidget(self.verdict)
        self.scores = QTableWidget(0, len(COLUMNS) + 2)
        self.scores.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.scores.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.scores.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.scores.verticalHeader().hide()
        head = self.scores.horizontalHeader()
        head.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        head.setStretchLastSection(True)
        head.setMinimumSectionSize(48)
        self.scores.setMinimumSize(260, 110)
        self.scores.itemSelectionChanged.connect(self._row_chosen)
        self.molchan, self.saved = plot(), plot(bottom=TimeAxis("bottom"))
        for p in (self.molchan, self.saved):
            p.setMinimumSize(180, 120)
        bottom = QSplitter(Qt.Orientation.Horizontal)
        bottom.addWidget(self.molchan.framed())
        bottom.addWidget(self.saved.framed())
        bottom.setStretchFactor(0, 2)
        bottom.setStretchFactor(1, 3)
        splitter = QSplitter(Qt.Orientation.Vertical)
        splitter.addWidget(self.scores)
        splitter.addWidget(bottom)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([265, 330])
        self.mainArea.layout().addWidget(splitter, 1)
        self.legend = Note()
        self.mainArea.layout().addWidget(self.legend)
        self.i18n_init("forecastevaluation")
        self.busy(False)
        self.retranslate_dynamic()

    @Inputs.data
    def set_data(self, data):
        self.data = data

    @Inputs.catalog
    def set_catalog(self, data):
        self.table, self.known = data, None

    @Inputs.learner
    def set_learner(self, index, learner):
        self.learners[index] = learner

    @Inputs.learner.insert
    def insert_learner(self, index, learner):
        self.learners.insert(index, learner)

    @Inputs.learner.remove
    def remove_learner(self, index):
        self.learners.pop(index)

    def handleNewSignals(self):
        self.run()

    def _changed(self, attr, value):
        setattr(self, attr, value)
        self.run()

    def run(self):
        self.halt()
        self.clear_notes()
        for m in (self.Warning.future, self.Warning.failures, self.Warning.skipped):
            self.clear_msg(m)
        if self.data is None:
            self._finish(None)
            return
        self.found = None
        self.retranslate_dynamic()
        self.launch(_evaluate, self.data, list(self.learners), self.table, self.known,
                    dict(cuts=self.cuts, learn=self.learn))

    def busy(self, value):
        self.stop_button.setEnabled(value)

    def failed(self):
        self._finish(None)

    def completed(self, r):
        self.known, e = r.known, r.e
        if r.known and r.known[1]:
            self.say_all(self.Warning.note, r.known[1])
        if r.future:
            self.say(self.Warning.future, "This catalogue was declustered using the future: what "
                     "is learned from it will look better than it is. Use the complete catalogue.")
        if e.failures:
            self.say_all(self.Warning.failures, [LocalizedMessage(
                "{} could not be evaluated: {}", _Shown(name), _Reason(why))
                for name, _, why in e.failures])
        if e.skipped:
            self.say(self.Warning.skipped, "{} cuts are left out: before them there was not "
                     "enough to learn from.", e.skipped)
        if self.table is None:
            self.say(self.Information.note, "Connect the catalogue too, to compare with ETAS: it "
                                            "is the hardest reference to beat.")
        self._finish(r)

    def _finish(self, r):
        self.found = r
        self.retranslate_dynamic()
        self.Outputs.results.send(None if r is None else r.e.results)

    # -- lo que se ve

    def current(self):
        """El método destacado: el elegido o, si no, el primer modelo."""
        found = self.found.e.methods
        by = {s.name: s for s in found}
        return by.get(self.chosen) or next(
            (s for kind in ("model", "baseline") for s in found if s.kind == kind),
            found[-1] if found else None)

    def _row_chosen(self):
        rows = self.scores.selectionModel().selectedRows()
        if rows and self.found is not None:
            self.chosen = self.scores.item(rows[0].row(), 0).data(Qt.ItemDataRole.UserRole)
            self._draw()

    def retranslate_dynamic(self):
        self.how_note.setText("<small>%s</small>" % tr(
            "Each cut learns only from the rows whose term had ended when it begins, and is tested "
            "with what came after."))
        self._fill()
        self._draw()

    def colors(self):
        extra, out = iter(EXTRA * 20), {}
        for s in self.found.e.methods:
            out[s.name] = COLORS.get(s.name) or next(extra)
        now = self.current()
        if now is not None and now.name not in COLORS:
            out[now.name] = BLUE
        return out

    def _fill(self):
        t = self.scores
        t.blockSignals(True)
        t.setHorizontalHeaderLabels([tr("Method"), tr("Improves?")]
                                    + [tr(k) if len(k) > 1 else k for _, k, _ in COLUMNS])
        t.horizontalHeaderItem(1).setToolTip(tr("Whether it improves on all the references."))
        for i, (_, _, about) in enumerate(COLUMNS):
            t.horizontalHeaderItem(i + 2).setToolTip(tr(about))
        found = [] if self.found is None else sorted(
            self.found.e.methods, key=lambda s: s.kind == "reference")
        t.setRowCount(len(found))
        now = self.current() if found else None
        for i, s in enumerate(found):
            cells = [shown(s.name),
                     tr("Reference") if s.kind == "reference" else tr(VERDICTS[s.verdict()])]
            for key, *_ in COLUMNS:
                v, low, high = s.values[key]
                digits = 1 if key == "gain" else 3 if key == "brier" else 2
                cells.append(num(v, digits) + ("\n%s – %s" % (num(low, digits), num(high, digits))
                                               if low == low else ""))
            for j, value in enumerate(cells):
                item = QTableWidgetItem(value)
                item.setTextAlignment(int(Qt.AlignmentFlag.AlignVCenter | (
                    Qt.AlignmentFlag.AlignLeft if j < 2
                    else Qt.AlignmentFlag.AlignHCenter)))
                item.setData(Qt.ItemDataRole.UserRole, s.name)
                t.setItem(i, j, item)
            if s is now:
                t.selectRow(i)
        t.resizeRowsToContents()
        t.blockSignals(False)

    def _draw(self):
        for p, text in ((self.molchan, "Molchan diagram: the lower, the better"),
                        (self.saved, "Error saved against each reference: when it rises, the model wins")):
            p.clear()
            p.set_heading(tr(text))
        if self.found is None or not self.found.e.methods:
            self.result_note.setText(tr("Connect the output Features of Seismic Features.")
                                     if self.data is None else "–")
            self.verdict.setText("")
            self.legend.setText("")
            return
        e, now, colors = self.found.e, self.current(), self.colors()
        self.molchan.addItem(pg.PlotDataItem([0, 100], [100, 0], pen=pg.mkPen(
            dark_ink(self, 120), width=1, style=Qt.PenStyle.DashLine)))
        for s in sorted(e.methods, key=lambda s: s is now):
            tau, nu = ev.molchan(s.p, e.y, e.duration)
            some = np.unique(np.linspace(0, len(tau) - 1, 600).astype(int))
            tau, nu = tau[some], nu[some]
            self.molchan.addItem(pg.PlotDataItem(100 * tau, 100 * nu, pen=pg.mkPen(
                colors[s.name], width=3 if s is now else 1.4)))
        self.molchan.setXRange(0, 100, padding=.02)
        self.molchan.setYRange(0, 100, padding=.02)
        self.molchan.getAxis("bottom").setLabel(tr("% of the time"))
        self.molchan.getAxis("left").setLabel(tr("% missed"))

        ends = [0.0]
        self.saved.addItem(rule(0, dark_ink(self, 120), angle=0, width=1))
        for q in e.parts[1:]:
            self.saved.addItem(rule(q.start, dark_ink(self, 60), width=1))
        order = np.argsort(e.time, kind="stable")
        rivals = [s for s in e.methods if s.kind != "model" and s is not now]
        for s in rivals:
            total = np.cumsum(((s.p - e.y) ** 2 - (now.p - e.y) ** 2)[order])
            ends += [total.min(), total.max()]
            self.saved.addItem(line(e.time[order], total, colors[s.name], 2))
        self.saved.setXRange(e.time.min(), e.time.max(), padding=.01)
        pad = (max(ends) - min(ends)) * .06 or 1
        self.saved.setYRange(min(ends) - pad, max(ends) + pad, padding=0)
        legend = " &nbsp;".join("%s %s" % (dot(colors[s.name]), esc(shown(s.name)))
                                for s in e.methods)
        self.legend.setText("<div align='center'>%s</div>" % legend)
        self.result_note.setText(self.tested_text())
        self.verdict.setText(self.verdict_text())

    def tested_text(self):
        e = self.found.e
        return "<br>".join((
            target(e.task),
            tr("{} rows in {} cuts, {} with Yes").format(
                num(len(e.y), 0), len(e.parts), percent(e.y.mean(), 1)),
            tr("{} days free before each cut").format(days(e.task.horizon)),
            tr("Intervals of {}, by blocks of time: {}").format(
                percent(ev.CONFIDENCE), int(e.block.max()) + 1)))

    def verdict_text(self):
        now = self.current()
        name = "<b>%s</b>" % esc(shown(now.name))
        if now.kind == "reference":
            text = tr("{} is a reference: something to compare a model with.").format(name)
            if not any(s.kind != "reference" for s in self.found.e.methods):
                text += " " + tr("Connect a Learner to know whether it improves on them.")
            return text
        verdict = now.verdict()
        closest = min(now.against.items(), key=lambda kv: kv[1].value)
        rival, d = shown(closest[0]), closest[1]
        other = next(s for s in self.found.e.methods if s.name == closest[0])
        base = other.values["brier"][0]

        def part(v):
            return percent(abs(v) / base if base > 0 else 0, 0)
        if verdict == ev.FEW:
            return tr("<b>There are too few data to know</b> whether {} improves on the "
                      "references: it takes at least {} separate blocks of time, and some Yes in "
                      "three of them.").format(name, ev.MIN_BLOCKS)
        if verdict == ev.BETTER:
            return tr("{} <b>improves on all the references</b>. With the hardest one, {}, its "
                      "error is {} smaller (between {} and {}).").format(
                          name, rival, part(d.value), part(d.low), part(d.high))
        beaten = [shown(n) for n, v in now.against.items() if v.verdict == ev.BETTER]
        if verdict == ev.WORSE:
            lost = [shown(n) for n, v in now.against.items() if v.verdict == ev.WORSE]
            text = (tr("{} <b>is worse than a reference</b>: {}. Better use that one.")
                    if len(lost) == 1 else
                    tr("{} <b>is worse than {} references</b>: {}. Better use one of them.")
                    ).format(name, *([len(lost)] if len(lost) > 1 else []), ", ".join(lost))
        else:
            text = tr("<b>It cannot be told whether {} improves on the references.</b> Compared "
                      "with {}, its error may be from {} larger to {} smaller.").format(
                          name, rival, part(min(d.low, 0)), part(max(d.high, 0)))
        if beaten:
            text += " " + tr("It does improve on: {}.").format(", ".join(beaten))
        return text

    def send_report(self):
        if self.found is None or not self.found.e.methods:
            return
        self.report_raw("<p>%s</p><p>%s</p>" % (self.verdict_text(), self.tested_text()))
        self.report_table(tr("Measures"), self.scores)
        self.report_plot(tr("Molchan diagram: the lower, the better"),
                         self.molchan.plotItem)
        self.report_plot(tr("Error saved against each reference: when it rises, the model wins"),
                         self.saved.plotItem)

    def sizeHint(self):
        return QSize(1080, 760)


class _Shown(LocalizedMessage):
    """El nombre de un método, en el idioma activo."""

    def text(self):
        return esc(shown(self.key))


class _Reason(LocalizedMessage):
    """El motivo de un fallo: del motor, traducido; de otros, tal cual."""

    def __init__(self, why):
        super().__init__(str(why))
        self.why = why

    def __str__(self):
        return self.key

    def text(self):
        return self.key if isinstance(self.why, str) else msg_text(self.why)


if __name__ == "__main__":  # pragma: no cover
    WidgetPreview(OWForecastEvaluation).run()
