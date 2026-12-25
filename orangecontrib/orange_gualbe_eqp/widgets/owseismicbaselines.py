# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Las referencias sismológicas, como un modelo más de Orange."""
import numpy as np
from AnyQt.QtCore import QSize
from AnyQt.QtWidgets import QLineEdit, QPushButton, QSpinBox

from Orange.base import Learner, Model
from Orange.data import Table
from Orange.widgets.settings import Setting
from Orange.widgets.utils.widgetpreview import WidgetPreview
from Orange.widgets import gui
from Orange.widgets.widget import Input, Msg, Output

from ..core import baselines as bl
from ..core import catalog as cat_
from ..i18n import LocalizedError, tr
from ._base import EqpWidget, feed
from ._common import (BLUE, GREY, Note, TimeAxis, band, esc, line, num, number, one_of,
                      plot, sanitize_settings, short, text, yes_spans)
from ._methods import shown, target

KINDS = (("poisson", "Poisson, a constant rate"), ("recent", "Recent activity"),
         ("etas", "ETAS, with aftershocks"))
ABOUT = {
    "poisson": "Earthquakes at a constant rate, with the magnitudes of Gutenberg-Richter. It "
               "always gives the same probability.",
    "recent": "Logistic regression on one single number: the largest magnitude of the last days.",
    "etas": "Every earthquake can have aftershocks, more the larger it is, and they fade with "
            "time. It is the hardest reference to beat. It needs the catalogue."}


class Findings:
    pass


def _fit(data, table, known, o, state):
    _, stop = feed(state)
    r = Findings()
    r.known, r.model, r.error, r.notes = known, None, None, ()
    if table is not None and known is None:
        cat, r.notes = cat_.from_table(table)
        r.known = bl.History(cat), r.notes, any(
            s.get("uses_future") for s in cat.recipe.get("steps", ()))
    history = r.known[0] if r.known else None
    if r.known:
        r.notes = r.known[1]
    kind = bl.KINDS[o["kind"]]
    r.learner = kind(history, o["days"]) if kind is bl.RecentLearner else kind(history)
    r.learner.name = o["name"] or kind.name
    r.future = bool(r.known and r.known[2])
    if data is not None:
        try:
            r.task = bl.Task(data)
            r.future |= r.task.uses_future
            r.time = bl.row_times(data)
            r.learner.should_stop = stop
            r.model = r.learner(data)
            r.p = np.asarray(r.model(data, Model.Probs))[:, 1]
            order = np.argsort(r.time, kind="stable")
            r.time, r.p, r.y = r.time[order], r.p[order], np.asarray(data.Y, float)[order]
        except LocalizedError as e:       # sin modelo, pero el Learner sirve para otros datos
            r.model, r.error = None, e
        finally:
            r.learner.should_stop = None
    if history is None and kind.needs_catalog:
        r.learner = None
    return r


class OWSeismicBaselines(EqpWidget):
    name = "Seismic Baselines"
    description = "What seismology already knows, as models to compare with: constant rate, " \
                  "recent activity and aftershocks (ETAS)."
    icon = "icons/owseismicbaselines.svg"
    priority = 60
    keywords = ["poisson", "etas", "gutenberg", "omori", "reference", "baseline", "earthquake",
                "referencia", "réplicas"]

    class Inputs:
        data = Input("Data", Table, default=True)
        catalog = Input("Catalog", Table)

    class Outputs:
        learner = Output("Learner", Learner, dynamic=False)
        model = Output("Model", Model, dynamic=False)

    class Warning(EqpWidget.Warning):
        future = Msg("{}")

    kind = Setting("etas")
    recent_days = Setting(7)
    given_name = Setting("")

    want_main_area = True

    def __init__(self):
        super().__init__()
        sanitize_settings(self, dict(kind=one_of(k for k, _ in KINDS),
                                     recent_days=number(1, 3650, int), given_name=text))
        self.data = self.table = self.known = self.found = None

        box = self.tbox(self.controlArea, "Reference")
        self.tradios(box, "kind", KINDS, self.run)
        self.about_note = Note()
        box.layout().addWidget(self.about_note)
        self.days_row = self.trow(box, "Look back")
        self.days_spin = QSpinBox(minimum=1, maximum=3650, value=self.recent_days,
                                  keyboardTracking=False)
        self.bind(lambda t: self.days_spin.setSuffix(" " + t), "days")
        self.days_spin.valueChanged.connect(self._days_changed)
        self.days_row.layout().addWidget(self.days_spin)

        box = self.tbox(self.controlArea, "Name in other widgets")
        self.name_edit = QLineEdit(self.given_name)
        self.name_edit.editingFinished.connect(self._name_changed)
        box.layout().addWidget(self.name_edit)

        box = self.tbox(self.controlArea, "What it has learned")
        self.result_note = Note()
        box.layout().addWidget(self.result_note)
        self.stop_button = QPushButton(autoDefault=False)
        self.bind(self.stop_button.setText, "Stop")
        self.stop_button.clicked.connect(self.halt)
        self.controlArea.layout().addWidget(self.stop_button)
        gui.rubber(self.controlArea)

        self.curve = plot(bottom=TimeAxis("bottom"), mouse=True)
        self.curve.setMouseEnabled(True, False)
        self.curve.setMinimumSize(220, 160)
        self.mainArea.layout().addWidget(self.curve.framed(), 1)
        self.verdict = Note()
        self.mainArea.layout().addWidget(self.verdict)
        self.i18n_init("seismicbaselines")
        self.busy(False)
        self.retranslate_dynamic()

    @Inputs.data
    def set_data(self, data):
        self.data = data

    @Inputs.catalog
    def set_catalog(self, data):
        self.table, self.known = data, None

    def handleNewSignals(self):
        self.run()

    def _days_changed(self, value):
        self.recent_days = value
        self.run()

    def _name_changed(self):
        name = self.name_edit.text().strip()
        if name != self.given_name:
            self.given_name = name
            self.run()

    def run(self):
        self.halt()
        self.clear_notes()
        self.clear_msg(self.Warning.future)
        self.found = None
        self.retranslate_dynamic()
        self.launch(_fit, self.data, self.table, self.known,
                    dict(kind=self.kind, days=self.recent_days, name=self.given_name))

    def busy(self, value):
        self.stop_button.setEnabled(value)

    def failed(self):
        self._send(None)

    def completed(self, r):
        self.known = r.known
        if r.notes:
            self.say_all(self.Warning.note, r.notes)
        if r.error is not None:
            self.problem(r.error)
        elif r.learner is None:
            self.say(self.Information.note, "ETAS needs the catalogue: connect it to the input "
                                            "Catalog.")
        if r.future:
            self.say(self.Warning.future, "This catalogue was declustered using the future: what "
                     "is learned from it will look better than it is. Use the complete catalogue.")
        self._send(r)

    def _send(self, r):
        self.found = r
        self.retranslate_dynamic()
        self.Outputs.learner.send(None if r is None else r.learner)
        self.Outputs.model.send(None if r is None else r.model)

    # -- lo que se ve

    def retranslate_dynamic(self):
        r = self.found
        self.days_row.setVisible(self.kind == "recent")
        self.about_note.setText("<small>%s</small>" % tr(ABOUT[self.kind]))
        self.name_edit.setPlaceholderText(bl.KINDS[self.kind].name)
        self.curve.clear()
        self.curve.set_heading(tr("Probability that it gives to each row; in grey, when the "
                                  "answer was Yes"))
        fitted = r is not None and r.model is not None
        if not fitted:
            self.result_note.setText(tr("Nothing yet: connect the output Features of Seismic "
                                        "Features.") if self.data is None else "–")
            self.verdict.setText("")
            return
        lines = []
        for key, value, error in r.model.describe():
            fact = key.text()
            if value is not None and np.isinf(value):
                fact += ": <b>%s</b>" % tr("no limit (p ≤ 1 or α ≥ b)")
            elif value is not None:
                fact += ": <b>%s</b>" % short(value)
                if error is not None:
                    fact += "\N{NO-BREAK SPACE}±\N{NO-BREAK SPACE}%s" % short(error, 2)
            lines.append(fact)
        if not lines:
            lines = [tr("The part of the rows with Yes: {}.").format(short(r.model.p))]
        self.result_note.setText("<br>".join(lines))
        for a, b in yes_spans(r.time, r.y > 0):
            self.curve.addItem(band(a, b, GREY, 70))
        t = r.time
        self.curve.addItem(line(t, 100 * r.p, BLUE))
        self.curve.getAxis("left").setLabel("%")
        self.curve.setXRange(t[0], max(t[-1], t[0] + 86400), padding=.01)
        self.curve.setYRange(0, max(100 * r.p.max() * 1.08, 1), padding=0)
        self.verdict.setText(self.verdict_text())

    def verdict_text(self):
        r = self.found
        return tr("<b>{}</b>, for {}: it has learned from {} rows. These are the rows it learned "
                  "from: they do not say how good it is. For that, connect it to Forecast "
                  "Evaluation.").format(esc(shown(r.learner.name)), target(r.task),
                                        num(len(r.time), 0))

    def send_report(self):
        self.report_items(((tr("Reference"), tr(dict(KINDS)[self.kind])),))
        if self.found is not None and self.found.model is not None:
            self.report_plot("", self.curve.plotItem)
            self.report_raw("<p>%s</p><p>%s</p>" % (self.result_note.text(), self.verdict_text()))

    def sizeHint(self):
        return QSize(960, 560)


if __name__ == "__main__":  # pragma: no cover
    WidgetPreview(OWSeismicBaselines).run()
