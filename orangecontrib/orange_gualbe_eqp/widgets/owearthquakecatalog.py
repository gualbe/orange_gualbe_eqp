# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Un catálogo sísmico: de un servicio público o de los datos del usuario."""
import os
import time
from datetime import datetime, timezone

from AnyQt.QtCore import QDate, QSize, Qt
from AnyQt.QtWidgets import (QCheckBox, QComboBox, QDateEdit, QDoubleSpinBox, QFileDialog,
                             QGridLayout, QHBoxLayout, QLabel, QPushButton, QSizePolicy,
                             QStackedWidget, QVBoxLayout, QWidget)

from Orange.data import Table
from Orange.misc import environ
from Orange.widgets import gui
from Orange.widgets.settings import Setting
from Orange.widgets.utils.widgetpreview import WidgetPreview
from Orange.widgets.widget import Input, Msg, Output

from ..core import catalog as cat_
from ..core import fdsn, imports
from ..core.geo import Zone
from ..i18n import LocalizedError, localized, tr
from ._base import EqpWidget, feed
from ._common import (Note, boolean, date, esc, num, number, one_of, sanitize_settings, short,
                      text)
from ._map import DEPTH_STOPS, MapView, radii, ramp, zone_from_drag

SOURCES = ("service", "data")
ZONES = (("world", "Whole world"), ("rectangle", "Rectangle"), ("circle", "Circle"))
# (clave, nombre, sur, norte, oeste, este)
PLACES = (("taiwan", "Taiwan", 21, 26, 119, 123.5), ("japan", "Japan", 29, 47, 128, 148),
          ("chile", "Chile", -45, -17, -77, -66), ("mexico", "Mexico", 13, 24, -107, -91),
          ("california", "California", 32, 42, -125, -114), ("italy", "Italy", 35, 48, 6, 19),
          ("greece", "Greece and Turkey", 33, 43, 18, 45),
          ("iberia", "Iberia and the Maghreb", 33, 44, -12, 5),
          ("indonesia", "Indonesia", -12, 8, 93, 142),
          ("newzealand", "New Zealand", -49, -33, 165, -177),
          ("fiji", "Fiji and Tonga", -26, -13, 174, -171))
ROLE_LABELS = {
    "time": "Date", "hour": "Time of day", "latitude": "Latitude", "longitude": "Longitude",
    "depth": "Depth (km)", "magnitude": "Magnitude", "magnitude_type": "Magnitude type",
    "event_type": "Event type", "place": "Place", "id": "Identifier"}
ORDERS = (("auto", "Detect"), ("day", "Day first (31/12)"), ("month", "Month first (12/31)"))


def cache_folder():
    return os.path.join(environ.data_dir(versioned=False), "orange_gualbe_eqp", "catalogs")


def _download(request, folder, refresh, state):
    progress, stop = feed(state)
    out = fdsn.Downloader(folder).run(
        request, should_stop=stop, progress=progress, refresh=refresh,
        status=lambda m: state.set_status(m.text()))
    return out, True, [], None


def _stored(request, folder, state):
    found = fdsn.Downloader(folder).stored(request)
    return (found[0], found[1], [], None) if found else (None, True, [], None)


def _convert(table, path, columns, offset, day_first, swap, state):
    if table is None:
        table = imports.read(path)
    out, notes = cat_.from_table(table, columns, offset, day_first, swap)
    return out, True, notes, table


class OWEarthquakeCatalog(EqpWidget):
    name = "Earthquake Catalog"
    description = "Download an earthquake catalogue from a public seismic service, or turn your " \
                  "own table into one."
    icon = "icons/owearthquakecatalog.svg"
    priority = 10
    keywords = ["earthquake", "seismic", "catalog", "usgs", "emsc", "ingv", "isc", "fdsn",
                "terremoto", "sismo", "catálogo"]

    class Inputs:
        data = Input("Data", Table)

    class Outputs:
        catalog = Output("Catalog", Table)

    class Warning(EqpWidget.Warning):
        partial = Msg("{}")

    source = Setting("service")
    service = Setting("usgs")
    date_from = Setting("2000-01-01")
    date_to = Setting("2025-01-01")
    until_now = Setting(True)
    use_magnitude = Setting(True)
    min_magnitude = Setting(4.5)
    zone_kind = Setting("rectangle")
    south = Setting(21.0)
    north = Setting(26.0)
    west = Setting(119.0)
    east = Setting(123.5)
    center_lat = Setting(23.98)
    center_lon = Setting(121.6)
    radius = Setting(150.0)
    #: lo último que se bajó: al abrir el flujo se vuelve a leer del disco
    delivered = Setting(None)
    path = Setting("")
    columns = Setting({})
    offset = Setting(0.0)
    order = Setting("auto")
    swap = Setting(False)

    settings_version = 1
    want_main_area = True

    def __init__(self):
        super().__init__()
        self._sanitize()
        self.table = None             # la de la entrada
        self.read_table = None        # la del fichero
        self.catalog = None
        self._refresh = False
        self._partial = False

        self.radios = self.tradios(self.tbox(self.controlArea, "Source"), "source",
                                   (("service", "Seismic service"), ("data", "My data")),
                                   self._source_changed)
        self.pages = QStackedWidget()
        self.pages.addWidget(self._service_page())
        self.pages.addWidget(self._data_page())
        self.controlArea.layout().addWidget(self.pages)
        gui.rubber(self.controlArea)

        self.map = MapView()
        self.map.setMinimumSize(260, 180)
        self.map.dragged.connect(self._drawn)
        self.map.hovered.connect(self._hovered)
        self.mainArea.layout().addWidget(self.map, 1)
        self.hint = Note()
        self.hint.setMinimumHeight(self.fontMetrics().height() * 2 + 6)
        self.hint.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.mainArea.layout().addWidget(self.hint)
        self.report_note = Note()
        self.mainArea.layout().addWidget(self.report_note)

        self.i18n_init("earthquakecatalog")
        self._source_changed(send=False)
        self._zone_changed(look=True)
        self.retranslate_dynamic()
        if self.source == "service" and self.delivered:
            self._later(self._reopen)
        elif self.source == "data" and self.path:
            self._later(self.convert)

    def _sanitize(self):
        day = lambda v: datetime.strptime(v, "%Y-%m-%d") and v
        sanitize_settings(self, dict(
            source=one_of(SOURCES), service=one_of(fdsn.SERVICES), date_from=day, date_to=day,
            until_now=boolean, use_magnitude=boolean, min_magnitude=number(-2, 10),
            zone_kind=one_of(k for k, _ in ZONES), south=number(-90, 90), north=number(-90, 90),
            west=number(-360, 360), east=number(-360, 360), center_lat=number(-90, 90),
            center_lon=number(-360, 360), radius=number(1, 20000), path=text,
            offset=number(-14, 14), order=one_of(k for k, _ in ORDERS), swap=boolean,
            columns=_mapping, delivered=_job))

    # -- la página de los servicios

    def _service_page(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        box = self.tbox(None, "Service")
        lay.addWidget(box)
        self.service_combo = self.tchoice(
            "service", [(k, lambda s=s: s.name) for k, s in fdsn.SERVICES.items()],
            self._service_changed)
        box.layout().addWidget(self.service_combo)
        self.about = Note()
        box.layout().addWidget(self.about)

        box = self.tbox(None, "Period and magnitude")
        lay.addWidget(box)
        grid = _grid(box)
        self.from_edit, self.to_edit = self._date_edit("date_from"), self._date_edit("date_to")
        self._row(grid, 0, "From", self.from_edit)
        self._row(grid, 1, "To", self.to_edit)
        self.now_check = self._check("until_now", "Until now", self._period_changed)
        grid.addWidget(self.now_check, 1, 2)
        self.mag_check = self._check("use_magnitude", "Magnitude from", self._period_changed)
        grid.addWidget(self.mag_check, 2, 0)
        self.mag_spin = self._spin("min_magnitude", -2, 10, .1, 1)
        grid.addWidget(self.mag_spin, 2, 1)

        box = self.tbox(None, "Zone")
        lay.addWidget(box)
        self.zone_combo = self.tchoice("zone_kind", ZONES, self._zone_kind_changed)
        self.place_combo = QComboBox()
        self.place_combo.addItem("")
        for key, *_ in PLACES:
            self.place_combo.addItem("", key)
        self.bind_fn(lambda: [self.place_combo.setItemText(i, tr(t)) for i, t in enumerate(
            ["Go to…"] + [p[1] for p in PLACES])])
        self.place_combo.activated.connect(self._place_chosen)
        for combo in (self.zone_combo, self.place_combo):
            combo.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        top = QHBoxLayout()
        top.addWidget(self.zone_combo, 1)
        top.addWidget(self.place_combo, 1)
        box.layout().addLayout(top)
        self.zone_pages = QStackedWidget()
        self.zone_spins = {}
        for rows in ((), (("South", "south", -90, 90), ("North", "north", -90, 90),
                          ("West", "west", -360, 360), ("East", "east", -360, 360)),
                     (("Latitude", "center_lat", -90, 90), ("Longitude", "center_lon", -360, 360),
                      ("Radius (km)", "radius", 1, 20000))):
            page_ = QWidget()
            g = QGridLayout(page_)
            g.setContentsMargins(0, 0, 0, 0)
            for i, (label, attr, low, high) in enumerate(rows):
                spin = self._spin(attr, low, high, 10 if attr == "radius" else .5,
                                  0 if attr == "radius" else 2, self._zone_typed)
                self.zone_spins[attr] = spin
                name = QLabel()
                self.bind(name.setText, label)
                g.addWidget(name, i // 2, 2 * (i % 2))
                g.addWidget(spin, i // 2, 2 * (i % 2) + 1)
            self.zone_pages.addWidget(page_)
        box.layout().addWidget(self.zone_pages)
        self.draw_button = QPushButton(checkable=True, autoDefault=False)
        self.bind(self.draw_button.setText, "Draw on the map")
        self.draw_button.toggled.connect(self._draw_toggled)
        box.layout().addWidget(self.draw_button)

        self.download_button = QPushButton(autoDefault=False)
        self.download_button.clicked.connect(self._download_clicked)
        lay.addWidget(self.download_button)
        row = QHBoxLayout()
        self.again_button = QPushButton(autoDefault=False, flat=False)
        self.bind(self.again_button.setText, "Download again")
        self.bind(self.again_button.setToolTip,
                  "Asks for everything again. The services correct past earthquakes from time to "
                  "time; what is over 90 days old is renewed on its own.")
        self.again_button.clicked.connect(lambda: self.download(refresh=True))
        self.clear_button = QPushButton(autoDefault=False)
        self.clear_button.clicked.connect(self._clear_cache)
        self.bind(self.clear_button.setToolTip,
                  "Deletes from the disk every catalogue downloaded with this widget.")
        row.addWidget(self.again_button, 1)
        row.addWidget(self.clear_button, 1)
        lay.addLayout(row)
        lay.addStretch(1)
        return page

    def _date_edit(self, attr):
        edit = QDateEdit(displayFormat="yyyy-MM-dd", calendarPopup=True)
        edit.setDateRange(QDate(1000, 1, 1), QDate(2200, 1, 1))
        edit.setDate(QDate.fromString(getattr(self, attr), "yyyy-MM-dd"))

        def changed(d):
            setattr(self, attr, d.toString("yyyy-MM-dd"))
            self._period_changed()
        edit.dateChanged.connect(changed)
        return edit

    def _spin(self, attr, low, high, step, decimals, callback=None):
        spin = QDoubleSpinBox(minimum=low, maximum=high, singleStep=step, decimals=decimals,
                              keyboardTracking=False)
        spin.setValue(getattr(self, attr))
        spin.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        spin.setMinimumWidth(82)

        def changed(v):
            setattr(self, attr, v)
            (callback or self._period_changed)()
        spin.valueChanged.connect(changed)
        return spin

    def _check(self, attr, key, callback):
        check = QCheckBox()
        self.bind(check.setText, key)
        check.setChecked(getattr(self, attr))

        def changed(on):
            setattr(self, attr, bool(on))
            callback()
        check.toggled.connect(changed)
        return check

    def _row(self, grid, i, key, widget):
        label = QLabel()
        self.bind(label.setText, key)
        grid.addWidget(label, i, 0)
        grid.addWidget(widget, i, 1)

    # -- la página de los datos propios

    def _data_page(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        box = self.tbox(None, "File or input")
        lay.addWidget(box)
        self.file_note = Note()
        box.layout().addWidget(self.file_note)
        self.browse_button = QPushButton(autoDefault=False)
        self.bind(self.browse_button.setText, "Open a file…")
        self.browse_button.clicked.connect(self._browse)
        box.layout().addWidget(self.browse_button)

        box = self.tbox(None, "Columns")
        lay.addWidget(box)
        grid = _grid(box)
        self.column_combos = {}
        for i, role in enumerate(cat_.ROLES):
            combo = self.column_combos[role] = QComboBox()
            combo.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            combo.setMinimumWidth(110)
            combo.activated.connect(lambda _, r=role: self._column_chosen(r))
            self._row(grid, i, ROLE_LABELS[role], combo)
        self.swap_check = self._check("swap", "Swap latitude and longitude", self.convert)
        box.layout().addWidget(self.swap_check)

        box = self.tbox(None, "Dates")
        lay.addWidget(box)
        grid = _grid(box)
        self.order_combo = self.tchoice("order", ORDERS, self.convert)
        self.order_combo.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self._row(grid, 0, "Order", self.order_combo)
        self.offset_spin = self._spin("offset", -14, 14, .5, 1, self.convert)
        self._row(grid, 1, "Hours from UTC", self.offset_spin)
        self.bind(self.offset_spin.setToolTip,
                  "Difference between the time of the data and UTC: 0 if they are in UTC, −3 for "
                  "UTC−3. Dates that carry their own zone ignore it.")
        lay.addStretch(1)
        return page

    # -- entradas

    @Inputs.data
    def set_data(self, data):
        had = self.table is not None
        self.table = data
        if data is not None and self.source != "data":
            self.radios["data"].setChecked(True)          # quien conecta datos quiere usarlos
        elif self.source == "data" and (data is not None or had):
            self._fill_columns()
            self.convert()

    # -- cambios

    def _source_changed(self, send=True):
        self.pages.setCurrentIndex(SOURCES.index(self.source))
        # la página oculta no debe imponer su altura
        for i in range(2):
            self.pages.widget(i).setSizePolicy(
                QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred
                if i == self.pages.currentIndex() else QSizePolicy.Policy.Ignored)
        self.pages.adjustSize()
        self.draw_button.setChecked(False)
        self.map.show_zone(self.zone() if self.source == "service" else None)
        self._fill_columns()
        if send:
            self.halt()
            self.clear_notes()
            self.clear_msg(self.Warning.partial)
            if self.source == "data":
                self.convert()
            else:
                self._deliver(None, True)
                self._reopen()
        self._tell()

    def _service_changed(self):
        self.about.setText(self._about())
        self._period_changed()

    def _about(self):
        s = fdsn.SERVICES[self.service]
        return "%s <a href='%s'>%s</a>" % (esc(localized(s.about)), s.home, tr("Website"))

    def _period_changed(self):
        self.to_edit.setEnabled(not self.until_now)
        self.mag_spin.setEnabled(self.use_magnitude)
        self._tell()

    def _zone_kind_changed(self):
        self._zone_changed(look=True)

    def _zone_typed(self):
        """Escrita con números: si queda fuera de la vista, el mapa va a ella."""
        zone = self.zone()
        self._zone_changed(look=zone is not None and not self.map.sees(zone))

    def _zone_changed(self, look=False):
        index = [k for k, _ in ZONES].index(self.zone_kind)
        self.zone_pages.setCurrentIndex(index)
        self.zone_pages.setVisible(index > 0)
        self.draw_button.setVisible(index > 0)
        if not index:
            self.draw_button.setChecked(False)
        zone = self.zone()
        self.map.show_zone(zone)
        if look:
            self.map.look_zone(zone)
        self._tell()

    def zone(self):
        """La zona elegida, o ``None`` si lo escrito no es posible."""
        try:
            if self.zone_kind == "rectangle":
                return Zone("rectangle", self.south, self.north, self.west, self.east)
            if self.zone_kind == "circle":
                return Zone("circle", lat=self.center_lat, lon=self.center_lon, km=self.radius)
            return Zone()
        except LocalizedError:
            return None

    def _place_chosen(self, i):
        self.place_combo.setCurrentIndex(0)
        if i > 0:
            _, _, *box = PLACES[i - 1]
            self._set_zone(Zone("rectangle", *box))
            self.map.look_zone(self.zone())

    def _set_zone(self, zone):
        names = dict(south="south", north="north", west="west", east="east") \
            if zone.kind == "rectangle" else dict(center_lat="lat", center_lon="lon", radius="km")
        self.zone_kind = zone.kind
        self.zone_combo.setCurrentIndex(self.zone_combo.findData(zone.kind))
        for attr, name in names.items():
            spin = self.zone_spins[attr]
            spin.blockSignals(True)
            spin.setValue(getattr(zone, name))
            spin.blockSignals(False)
            setattr(self, attr, spin.value())
        self._zone_changed()

    def _draw_toggled(self, on):
        self.map.set_tool("draw" if on else None)
        self._tell_hint()

    def _drawn(self, start, now, finished, _):
        zone = zone_from_drag(self.zone_kind, start, now)
        if zone is None:
            return
        if finished:
            self._set_zone(zone)
            self.draw_button.setChecked(False)
        else:
            self.map.show_zone(zone)

    # -- descargar

    def request(self):
        """``Request`` de lo elegido; ``LocalizedError`` si algo no es posible."""
        zone = {"rectangle": lambda: Zone("rectangle", self.south, self.north, self.west,
                                          self.east),
                "circle": lambda: Zone("circle", lat=self.center_lat, lon=self.center_lon,
                                       km=self.radius)}.get(self.zone_kind, Zone)()
        start = _stamp(self.date_from)
        end = None if self.until_now else _stamp(self.date_to)
        if start >= (end or time.time()):
            raise LocalizedError("The start of the period must be before its end, and not in the "
                                 "future.")
        return fdsn.Request(self.service, start, end,
                            self.min_magnitude if self.use_magnitude else None, zone)

    def _download_clicked(self):
        if self.task is not None:
            self._stop()
        else:
            self.download()

    def download(self, refresh=False):
        self.halt()
        self.clear_notes()
        self.clear_msg(self.Warning.partial)
        try:
            request = self.request()
        except LocalizedError as e:
            self.problem(e)
            return
        self._asked = request.as_dict()
        self.launch(_download, request, cache_folder(), refresh)

    def _stop(self):
        self.halt()
        self._recover("Stopped: this is what had been downloaded. Press Download to go on.")

    def _recover(self, why):
        """Tras parar o fallar, entrega lo que ya está en el disco."""
        try:
            request = self.request()
            found = fdsn.Downloader(cache_folder()).stored(request)
        except (LocalizedError, OSError):
            found = None
        if found and len(found[0]):
            self.delivered = request.as_dict()
            self._deliver(*found)
            if why and not found[1]:
                self.say(self.Warning.partial, why)
        self._tell()

    def _reopen(self):
        """Lee del disco lo que se entregó la última vez. Sin red."""
        if self.delivered:
            job = self.delivered
            self._asked = job
            self.launch(_stored, fdsn.Request(
                job["service"], job["start"], job["end"], job["min_magnitude"],
                Zone.from_dict(job["zone"])), cache_folder())

    def _clear_cache(self):
        self.halt()
        fdsn.clear_cache(cache_folder())
        self._tell()

    # -- convertir

    def _browse(self):
        start = os.path.dirname(self.path) if self.path else os.path.expanduser("~")
        name, _ = QFileDialog.getOpenFileName(
            self, tr("Open a file…"), start,
            "%s (*.csv *.txt *.tsv *.dat *.xlsx *.xls *.tab *.pkl);;%s (*)" % (
                tr("Catalogues"), tr("All files")))
        if name:
            self.open_file(name)

    def open_file(self, name):
        self.path, self.read_table, self.columns = name, None, {}
        self.swap_check.blockSignals(True)          # era cosa del fichero anterior
        self.swap_check.setChecked(False)
        self.swap_check.blockSignals(False)
        self.swap = False
        self.convert()

    def _source_table(self):
        return self.table if self.table is not None else self.read_table

    def _fill_columns(self):
        table = self._source_table()
        names = [] if table is None else [
            v.name for v in table.domain.variables + table.domain.metas]
        guessed = cat_.guess_table(table) if table is not None else {}
        for role, combo in self.column_combos.items():
            combo.clear()
            combo.addItem("—", "")
            for n in names:
                combo.addItem(n, n)
            chosen = self.columns.get(role)
            if chosen is None or chosen and chosen not in names:
                chosen = guessed.get(role, "")
            combo.setCurrentIndex(max(combo.findData(chosen), 0))
            combo.setEnabled(bool(names))
        where = tr("Data from the input.") if self.table is not None else \
            esc(os.path.basename(self.path)) if self.path else \
            tr("Connect a table or open a file. The columns are recognised by their name, in "
               "English or Spanish.")
        self.file_note.setText(where)
        self.browse_button.setEnabled(self.table is None)

    def _column_chosen(self, role):
        self.columns = dict(self.columns, **{
            role: self.column_combos[role].currentData() or ""})
        self.convert()

    def _chosen(self, table):
        """Las columnas elegidas y, donde no se ha elegido, las reconocidas."""
        out = cat_.guess_table(table)
        names = {v.name for v in table.domain.variables + table.domain.metas}
        out.update({k: v for k, v in self.columns.items() if not v or v in names})
        return out

    def convert(self):
        if self.source != "data":
            return
        self.halt()
        self.clear_notes()
        self.clear_msg(self.Warning.partial)
        table = self._source_table()
        if table is None and not self.path:
            self._deliver(None, True)
            self._tell()
            return
        if table is None:
            self.launch(_read, self.path)
            return
        self._fill_columns()
        self.launch(_convert, table, None, self._chosen(table), self.offset,
                    {"auto": None, "day": True, "month": False}[self.order], self.swap)

    # -- resultados

    def busy(self, value):
        self._tell()

    def completed(self, result):
        if isinstance(result, Table):                    # el fichero, recién leído
            self.read_table = result
            self._later(self.convert)
            return
        found, finished, notes, _ = result
        if self.source == "service":
            if found is None:                            # ya no está en el disco
                self.say(self.Information.note, "The catalogue is no longer on the disk: press "
                                                "Download.")
                self._deliver(None, True)
                return
            self.delivered = self._asked
        self._deliver(found, finished)
        if notes:
            self.say_all(self.Warning.note, notes)
        if not len(found):
            self.say(self.Warning.note, "There are no earthquakes there: lower the magnitude, or "
                                        "widen the zone or the period.")
        elif not finished:
            self.say(self.Warning.partial, "The download is not complete: press Download to go "
                                           "on.")

    def failed(self):
        if self.source == "service":
            self._recover(None)
        else:
            self._deliver(None, True)

    def _deliver(self, found, finished):
        self.catalog = found
        self._partial = not finished
        if found is None:
            self.map.points.set([], [], ramp([]), radii([]))
            self.Outputs.catalog.send(None)
        else:
            self.map.points.set(found.lon, found.lat, ramp(found.depth, DEPTH_STOPS),
                                radii(found.mag))
            if self.source == "data":
                self.map.look_at(found.lat, found.lon)
            name = "%s %s–%s" % (found.recipe.get("source", tr("Catalogue")),
                                 date(found.start, 4), date(found.end, 4)) \
                if self.source == "service" else getattr(self._source_table(), "name", None)
            if self.source == "data":
                found.recipe.setdefault("source", name)
            self.Outputs.catalog.send(cat_.to_table(found, name))
        self._tell()

    # -- textos

    def retranslate_dynamic(self):
        self.about.setText(self._about())
        self._fill_columns()
        self.map.restyle()
        self._period_changed()

    def _tell(self):
        if not hasattr(self, "report_note"):
            return
        working = self.task is not None
        self.download_button.setText(tr("Stop") if working else tr("Download"))
        self.again_button.setEnabled(not working and self.delivered is not None)
        size = fdsn.cache_size(cache_folder())
        self.clear_button.setEnabled(not working and size > 0)
        self.clear_button.setText(tr("Delete ({} MB)").format(short(size / 2 ** 20, 2))
                                  if size else tr("Delete"))
        self.report_note.setText(self.report_text())
        self._tell_hint()

    def report_text(self):
        c = self.catalog
        if c is None:
            return tr("Choose a service, a period and a zone, and press Download.") \
                if self.source == "service" else tr("There is no catalogue yet.")
        if not len(c):
            return tr("0 earthquakes.")
        known = c.mag[c.mag == c.mag]
        lines = [tr("<b>{} earthquakes</b> from {} to {}.").format(
            num(len(c), 0), date(c.time[0]), date(c.time[-1]))]
        if len(known):
            lines.append(tr("Magnitude {} to {}.").format(num(known.min(), 1), num(known.max(), 1)))
        if c.known_period:
            lines.append(tr("Observed until {} UTC.").format(date(c.end, 16)))
        else:
            lines.append(tr("The observed period is not known: it is taken from the first to the "
                            "last earthquake."))
        cite = c.recipe.get("cite")
        if cite:
            lines.append("<br><small>%s %s</small>" % (tr("Cite as:"), esc(cite)))
        return " ".join(lines)

    def _tell_hint(self, i=None):
        c = self.catalog
        if i is not None and c is not None and i < len(c):
            depth = "" if c.depth[i] != c.depth[i] else tr("{} km deep").format(num(c.depth[i], 0))
            text_ = " · ".join(t for t in (
                "<b>M %s</b>" % num(c.mag[i], 1), date(c.time[i], 16) + " UTC", depth,
                esc(c.place[i])) if t)
        elif self.draw_button.isChecked():
            text_ = tr("Drag on the map: from corner to corner for a rectangle, from the centre "
                       "outwards for a circle.")
        else:
            text_ = tr("Drag to move the map, wheel to zoom. Colour is depth, from orange "
                       "(shallow) to blue (deep); size is magnitude.")
        self.hint.setText("<small>%s</small>" % text_)

    def _hovered(self, i):
        self._tell_hint(i)

    def send_report(self):
        self.report_plot("", self.map.plotItem)
        self.report_raw("<p>%s</p>" % self.report_text())

    def sizeHint(self):
        return QSize(1000, 700)


def _read(path, state):
    return imports.read(path)


def _grid(box):
    grid = QGridLayout()
    grid.setContentsMargins(0, 0, 0, 0)
    grid.setColumnStretch(1, 1)
    box.layout().addLayout(grid)
    return grid


def _stamp(day):
    return datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp()


def _mapping(v):
    if not isinstance(v, dict):
        raise ValueError(v)
    return {k: x for k, x in v.items() if k in cat_.ROLES and isinstance(x, str)}


def _job(v):
    if v is None:
        return None
    fdsn.Request(v["service"], v["start"], v["end"], v["min_magnitude"], Zone.from_dict(v["zone"]))
    return v


if __name__ == "__main__":  # pragma: no cover
    WidgetPreview(OWEarthquakeCatalog).run()
