# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Dibujos del manual: los workflows, los iconos, los esquemas y los ejemplos.

    python flujos.py CARPETA_DE_CAPTURAS        (con el Python de Orange, en macOS o Windows)
"""
import glob
import os

from lienzo import CAPTURAS, DATA, RAIZ, REGISTRO, _oculta, dibuja, errores, pausa

from AnyQt.QtCore import QPointF, QRectF, Qt
from AnyQt.QtGui import QColor, QFont, QImage, QPainter, QPen, QPolygonF
from AnyQt.QtSvg import QSvgRenderer
from AnyQt.QtWidgets import QWidget
from orangecanvas.preview import previewdialog, previewmodel
from orangecanvas.registry import set_global_registry

SUAVES = QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing
CAT, COM, FEA, AHORA, LEA = ("Catalog", "Complete Catalog", "Features", "Current Situation",
                             "Learner")
AZUL, CLARO, NARANJA, GRIS = "#4A7FC1", "#DCE8F6", "#F2A65A", "#E3E3E3"


def icono(nombre):
    svg = QSvgRenderer(os.path.join(RAIZ, "orangecontrib", "orange_gualbe_eqp", "widgets", "icons",
                                    "ow%s.svg" % nombre))
    assert svg.isValid(), nombre
    im = QImage(360, 360, QImage.Format.Format_ARGB32)
    im.fill(0)
    p = QPainter(im)
    p.setRenderHints(SUAVES)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(AZUL))
    p.drawEllipse(4, 4, 352, 352)
    svg.render(p, QRectF(62, 62, 236, 236))
    p.end()
    im.save(os.path.join(CAPTURAS, "icono_%s.png" % nombre))


class Lamina:
    """Un dibujo con cajas, flechas y textos, a tres veces su tamaño."""

    def __init__(self, ancho, alto, k=3):
        self.im = QImage(ancho * k, alto * k, QImage.Format.Format_RGB32)
        self.im.fill(QColor("white"))
        self.p = QPainter(self.im)
        self.p.setRenderHints(SUAVES)
        self.p.scale(k, k)

    def texto(self, x, y, w, h, t, tam=15, negrita=False, color="#1B1B1B",
              donde=Qt.AlignmentFlag.AlignCenter):
        f = QFont("Arial")
        f.setPixelSize(tam)
        f.setBold(negrita)
        self.p.setFont(f)
        self.p.setPen(QColor(color))
        self.p.drawText(QRectF(x, y, w, h), donde | Qt.TextFlag.TextWordWrap, t)

    def caja(self, x, y, w, h, color, borde="#2F5D96", radio=10):
        self.p.setPen(QPen(QColor(borde), 1.5) if borde else Qt.PenStyle.NoPen)
        self.p.setBrush(QColor(color))
        self.p.drawRoundedRect(QRectF(x, y, w, h), radio, radio)

    def flecha(self, x0, x1, y):
        self.p.setPen(QPen(QColor("#555555"), 3))
        self.p.drawLine(QPointF(x0, y), QPointF(x1 - 10, y))
        self.p.setPen(Qt.PenStyle.NoPen)
        self.p.setBrush(QColor("#555555"))
        self.p.drawPolygon(QPolygonF([QPointF(x1, y), QPointF(x1 - 12, y - 7),
                                      QPointF(x1 - 12, y + 7)]))

    def guarda(self, nombre):
        self.p.end()
        self.im.save(os.path.join(CAPTURAS, nombre + ".png"))


def idea():
    cajas = (("Catálogo", "los sismos del pasado", GRIS), ("Limpieza", "¿desde qué magnitud?", CLARO),
             ("Tabla", "lo que se sabía, y qué pasó", CLARO), ("Prueba", "¿mejora lo ya sabido?", CLARO),
             ("Probabilidad", "de un plazo y una zona", AZUL))
    ancho, alto, hueco = 206, 92, 38
    d = Lamina(len(cajas) * (ancho + hueco) - hueco + 8, alto + 8)
    for i, (titulo, texto, color) in enumerate(cajas):
        x, tinta = 4 + i * (ancho + hueco), "#FFFFFF" if color == AZUL else "#1B1B1B"
        d.caja(x, 4, ancho, alto, color)
        d.texto(x, 14, ancho, 32, titulo, 20, True, tinta)
        d.texto(x, 50, ancho, 32, texto, 15, False, tinta)
        if i:
            d.flecha(x - hueco + 5, x - 4, 4 + alto / 2)
    d.guarda("idea")


def fila():
    """Qué ve una fila y qué se le pregunta."""
    d = Lamina(980, 190)
    d.caja(10, 62, 610, 48, CLARO, None, 4)
    d.caja(620, 62, 230, 48, "#FBE3CB", None, 4)
    d.texto(10, 20, 610, 36, "Lo que se sabía: los indicadores miran solo aquí", 17, True, "#2F5D96")
    d.texto(620, 20, 230, 36, "El plazo: la respuesta", 17, True, "#B5651D")
    d.p.setPen(QPen(QColor("#555555"), 2))
    d.p.drawLine(QPointF(10, 86), QPointF(960, 86))
    d.p.setPen(Qt.PenStyle.NoPen)
    for x, r in ((40, 5), (95, 4), (130, 6), (210, 4), (255, 12), (276, 6), (288, 5), (305, 5), (340, 4),
                 (420, 5), (470, 4), (540, 7), (585, 4)):
        d.p.setBrush(QColor(AZUL))
        d.p.drawEllipse(QPointF(x, 86), r, r)
    d.p.setBrush(QColor("#D9480F"))
    d.p.drawEllipse(QPointF(760, 86), 14, 14)
    d.p.setPen(QPen(QColor("#1B1B1B"), 2.5))
    d.p.drawLine(QPointF(620, 54), QPointF(620, 122))
    d.texto(520, 126, 200, 24, "la fecha de la fila", 15, True)
    d.texto(10, 126, 440, 48, "La ventana: los últimos 50 sismos, por ejemplo", 15)
    d.texto(700, 126, 250, 52, "¿Vino un sismo de M ≥ 6 antes de 30 días? Aquí, sí", 15)
    d.guarda("fila")


def cortes():
    """Al azar y con el tiempo, lado a lado."""
    d = Lamina(1000, 268)
    n, lado = 40, 20
    azar = [(i * 7 + i // 5) % 5 == 0 for i in range(n)]
    d.texto(0, 4, 1000, 26, "Al azar: cada fila de prueba tiene al lado filas casi iguales de las que ya "
            "se ha aprendido", 16, True, "#B0336B", Qt.AlignmentFlag.AlignLeft)
    for i, prueba in enumerate(azar):
        d.caja(4 + i * (lado + 4), 34, lado, 30, NARANJA if prueba else "#9DBCE2", None, 3)
    d.texto(0, 86, 1000, 26, "Con el tiempo: se aprende del pasado, se deja libre el plazo y se prueba con "
            "lo que vino después", 16, True, "#2F5D96", Qt.AlignmentFlag.AlignLeft)
    for f, corte in enumerate((20, 26, 32)):
        for i in range(n):
            color = "#9DBCE2" if i < corte - 2 else "#FFFFFF" if i < corte else \
                NARANJA if i < corte + 6 else GRIS
            d.caja(4 + i * (lado + 4), 116 + f * 38, lado, 30, color,
                   "#BBBBBB" if color == "#FFFFFF" else None, 3)
    for x, color, t, borde in ((4, "#9DBCE2", "aprender", None), (150, "#FFFFFF", "libre", "#BBBBBB"),
                               (260, NARANJA, "probar", None), (380, GRIS, "sin usar en ese corte", None)):
        d.caja(x, 240, 18, 18, color, borde, 3)
        d.texto(x + 26, 236, 220, 26, t, 15, donde=Qt.AlignmentFlag.AlignVCenter)
    d.guarda("cortes")


def ejemplos():
    """El cuadro Help → Example Workflows con los del add-on, sin la ruta de este ordenador."""
    set_global_registry(REGISTRO)               # con él dibuja las miniaturas
    d = previewdialog.PreviewDialog()
    d.setModel(previewmodel.PreviewModel(items=[previewmodel.PreviewItem(path=p) for p in sorted(
        glob.glob(os.path.join(RAIZ, "orangecontrib", "orange_gualbe_eqp", "tutorials", "*.ows")))]))
    _oculta(d)
    d.model().delayedScanUpdate()
    pausa(3)
    d.setCurrentIndex(2)
    pausa(1)
    for nombre in ("path-label", "path-text"):
        d.findChild(QWidget, nombre).hide()     # si Orange les cambia el nombre, falla aquí
    pausa(.3)
    d.grab().toImage().save(os.path.join(CAPTURAS, "ejemplos.png"))
    d.hide()


def workflows():
    dibuja("wf_mapa", {
        "c": ("Cat", 0, 100), "x": ("Exp", 200, -20), "q": ("Qua", 200, 100), "d": ("Dec", 420, -20),
        "s": ("Fea", 420, 100), "b": ("Bas", 640, -20), "e": ("Eva", 860, 100), "f": ("For", 1080, 180),
        "m": ("LR", 640, 280, "Tu modelo")},
           [("c", CAT, "x", CAT), ("c", CAT, "q", CAT), ("q", COM, "d", CAT), ("q", COM, "s", CAT),
            ("s", FEA, "b", DATA), ("s", FEA, "e", DATA), ("b", LEA, "e", LEA), ("m", LEA, "e", LEA),
            ("s", FEA, "m", DATA), ("e", "Evaluation Results", "f", "Evaluation Results"),
            ("m", "Model", "f", "Model"), ("s", AHORA, "f", AHORA)])
    dibuja("wf1", {"c": ("Cat", 0, 0), "x": ("Exp", 210, 0)}, [("c", CAT, "x", CAT)])
    dibuja("wf2", {"c": ("Cat", 0, 0), "x": ("Exp", 210, 0), "t": ("Table", 430, 0)},
           [("c", CAT, "x", CAT), ("x", "Selected Events", "t", DATA)])
    dibuja("wf3", {"c": ("Cat", 0, 0), "q": ("Qua", 210, 0)}, [("c", CAT, "q", CAT)])
    dibuja("wf4", {"c": ("Cat", 0, 0, "Catálogo del USGS"), "x": ("Exp", 210, -50), "q": ("Qua", 210, 60),
                   "c2": ("Cat", 460, 0, "Catálogo del EMSC"), "x2": ("Exp", 670, -50),
                   "q2": ("Qua", 670, 60)},
           [("c", CAT, "x", CAT), ("c", CAT, "q", CAT), ("c2", CAT, "x2", CAT), ("c2", CAT, "q2", CAT)])
    dibuja("wf5", {"c": ("Cat", 0, 0), "q": ("Qua", 190, 0), "d": ("Dec", 380, 0), "t": ("Table", 610, 0)},
           [("c", CAT, "q", CAT), ("q", COM, "d", CAT), ("d", "Catalog with Clusters", "t", DATA)])
    dibuja("wf6", {"c": ("Cat", 0, 60), "q": ("Qua", 180, 60), "s": ("Fea", 370, 60),
                   "t": ("Table", 590, 0, "Data Table"), "a": ("Table", 590, 125, "Situación actual")},
           [("c", CAT, "q", CAT), ("q", COM, "s", CAT), ("s", FEA, "t", DATA), ("s", AHORA, "a", DATA)])
    evalua = [("c", CAT, "q", CAT), ("q", COM, "s", CAT), ("s", FEA, "e", DATA), ("q", COM, "e", CAT),
              ("rf", LEA, "e", LEA), ("lr", LEA, "e", LEA)]
    dibuja("wf7", {"c": ("Cat", 0, 150), "q": ("Qua", 170, 150), "s": ("Fea", 350, 50),
                   "rf": ("RF", 350, -170), "lr": ("LR", 350, -60), "t": ("TS", 660, -110),
                   "e": ("Eva", 660, 150)},
           evalua + [("s", FEA, "t", DATA), ("rf", LEA, "t", LEA), ("lr", LEA, "t", LEA)])
    dibuja("wf8", {"c": ("Cat", 0, 0), "q": ("Qua", 180, 0), "s": ("Fea", 360, -60), "b": ("Bas", 560, 0)},
           [("c", CAT, "q", CAT), ("q", COM, "s", CAT), ("s", FEA, "b", DATA), ("q", COM, "b", CAT)])
    dibuja("wf9", {"c": ("Cat", 0, 150), "q": ("Qua", 170, 150), "s": ("Fea", 350, 50),
                   "rf": ("RF", 350, -170), "lr": ("LR", 350, -60), "e": ("Eva", 640, 150)}, evalua)
    dibuja("wf10", {"c": ("Cat", 0, 130), "q": ("Qua", 170, 130), "s": ("Fea", 340, 0),
                    "lr": ("LR", 580, -150), "b": ("Bas", 560, 270), "e": ("Eva", 800, 130),
                    "f": ("For", 1020, -30)},
           [("c", CAT, "q", CAT), ("q", COM, "s", CAT), ("s", FEA, "lr", DATA), ("s", FEA, "b", DATA),
            ("q", COM, "b", CAT), ("s", FEA, "e", DATA), ("q", COM, "e", CAT), ("lr", LEA, "e", LEA),
            ("b", LEA, "e", LEA), ("lr", "Model", "f", "Model"), ("s", AHORA, "f", AHORA),
            ("e", "Evaluation Results", "f", "Evaluation Results")])


if __name__ == "__main__":
    for n in ("earthquakecatalog", "catalogexplorer", "catalogquality", "declustering",
              "seismicfeatures", "seismicbaselines", "forecastevaluation", "earthquakeforecast"):
        icono(n)
    idea()
    fila()
    cortes()
    workflows()
    ejemplos()
    assert not errores
