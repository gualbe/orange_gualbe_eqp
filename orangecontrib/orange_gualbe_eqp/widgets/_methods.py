# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Lo que comparten los widgets de referencias, evaluación y pronóstico."""
from AnyQt.QtGui import QColor

from ..core.features import _short
from ..i18n import tr
from ._common import GREEN, GREY, ORANGE, num, percent

PURPLE = "#8A63B0"
#: Las referencias se llaman siempre igual en las señales; aquí, cómo se enseñan
NAMES = ("Usual frequency", "Poisson", "Recent activity", "ETAS")
COLORS = dict(zip(NAMES, (GREY, GREEN, ORANGE, PURPLE)))
EXTRA = ("#C2577A", "#3E9C9C", "#9A7B2F", "#5B6FC0")


def shown(name):
    return tr(name) if name in NAMES else name


def chance(p):
    """Una probabilidad, sin 0 % ni 100 % que no lo son."""
    if p < .001:
        text = tr("less than {}").format(percent(.001, 1))
    elif p > .999:
        text = tr("more than {}").format(percent(.999, 1))
    else:
        text = percent(p, 1 if p < .0995 or p > .99 else 0)
    return text.replace(" %", "\N{NO-BREAK SPACE}%")


def days(value):
    return num(value, 0 if value % 1 == 0 else 1)


def target(task, term=True):
    """«M ≥ 6 en los 30 días siguientes, a 100 km o menos de…»; sin ``term``, no dice los días."""
    text = "M ≥ %s" % _short(task.target).replace(".", num(.5, 1)[1])
    if term:
        text = tr("{} in the next {} days").format(text, days(task.horizon))
    if task.zone.kind == "circle":
        text += ", " + tr("within {} km of {}, {}").format(
            num(task.zone.km, 0), num(task.zone.lat, 2), num(task.zone.lon, 2))
    return text


def soft(color, alpha):
    c = QColor(color)
    c.setAlpha(alpha)
    return c


def dot(color):
    return "<span style='color:%s'>●</span>" % color
