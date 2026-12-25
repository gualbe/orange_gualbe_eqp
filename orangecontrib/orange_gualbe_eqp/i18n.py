# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Soporte multi-idioma (inglés / español) del add-on, sin dependencias de Qt.

* ``tr(key)`` devuelve la traducción de una cadena escrita en inglés.
* El idioma activo se persiste en ``~/.config/orange_gualbe_eqp/settings.json``
  y lo comparten todos los widgets.
* ``LocalizedMessage`` / ``LocalizedError`` permiten que el núcleo produzca
  mensajes que los widgets muestran en el idioma activo.
"""
import json
import locale
import os

LANGUAGES = ("en", "es")
LANGUAGE_NAMES = {"en": "English", "es": "Español"}
_state = {"lang": None}


def config_path():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "orange_gualbe_eqp", "settings.json")


def _default_language():
    try:
        loc = locale.getlocale()[0] or os.environ.get("LANG", "")
    except Exception:  # pylint: disable=broad-except
        loc = os.environ.get("LANG", "")
    return "es" if str(loc).lower().startswith("es") else "en"


def get_language():
    if _state["lang"] is None:
        lang = None
        try:
            with open(config_path(), encoding="utf-8") as f:
                lang = json.load(f).get("language")
        except (OSError, ValueError):
            lang = None
        _state["lang"] = lang if lang in LANGUAGES else _default_language()
        write_help_pref(_state["lang"])
    return _state["lang"]


def help_pref_path():
    """Fichero JS, dentro de la ayuda generada, que fija el idioma que muestra
    la documentación abierta con F1 / "?" (el visor de Orange no conserva
    localStorage entre sesiones y no admite parametros en la URL)."""
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "_help", "html", "_static", "lang_pref.js")


def write_help_pref(lang):
    path = help_pref_path()
    try:
        if os.path.isdir(os.path.dirname(path)):
            with open(path, "w", encoding="utf-8") as f:
                f.write('window.ORANGE_GUALBE_EQP_LANG = "%s";\n' % lang)
    except OSError:
        pass


def set_language(lang, persist=True):
    if lang not in LANGUAGES:
        raise ValueError(lang)
    _state["lang"] = lang
    write_help_pref(lang)
    if persist:
        try:
            os.makedirs(os.path.dirname(config_path()), exist_ok=True)
            with open(config_path(), "w", encoding="utf-8") as f:
                json.dump({"language": lang}, f)
        except OSError:
            pass


_missing = set()


def _one(key, fmt, lang):
    """El texto en singular, si la cantidad de la que habla es 1; si no, ``None``."""
    at, *texts = ONE.get(key, (0,))
    return texts[LANGUAGES.index(lang)] if texts and at < len(fmt) and str(fmt[at]) == "1" else None


def say(key, *fmt):
    """``tr`` con sus datos puestos, y en singular si toca."""
    text = _one(key, fmt, get_language()) or tr(key)
    return text.format(*fmt) if fmt else text


def tr(key):
    """Traduce ``key`` (texto en inglés) al idioma activo."""
    if get_language() == "es":
        value = ES.get(key)
        if value is None:
            _missing.add(key)
            return key
        return value
    return key


def missing_keys():
    return sorted(_missing)


class LocalizedMessage:
    """Mensaje con clave en inglés y argumentos de formato."""

    def __init__(self, key, *fmt):
        self.key = key
        self.fmt = fmt

    def __str__(self):
        return (_one(self.key, self.fmt, "en") or self.key).format(*self.fmt)

    def text(self):
        """En el idioma activo, también los mensajes que lleve dentro."""
        return say(self.key, *(v.text() if isinstance(v, LocalizedMessage) else v
                               for v in self.fmt))

    def __repr__(self):
        return "LocalizedMessage(%r, %r)" % (self.key, self.fmt)


class LocalizedError(Exception):
    def __init__(self, key, *fmt):
        self.message = LocalizedMessage(key, *fmt)
        super().__init__(str(self.message) if fmt else key)

    def text(self):
        return self.message.text()


def msg_text(m):
    """Texto traducido de un LocalizedMessage, LocalizedError o str."""
    if isinstance(m, (LocalizedMessage, LocalizedError)):
        return m.text()
    return tr(str(m))


def all_texts(key):
    """La cadena en todos los idiomas (para reconocer textos guardados)."""
    return tuple(t for t in (key, ES.get(key)) if t)


def localized(value):
    """Texto en el idioma activo de un ``dict`` ``{"en": ..., "es": ...}`` o de una cadena en
    inglés (se traduce con ``tr``)."""
    if value is None:
        return ""
    if isinstance(value, dict):
        lang = get_language()
        return value.get(lang) or value.get("en") or next(iter(value.values()), "")
    return tr(str(value))


# Diccionario inglés -> español. Las claves son exactamente las cadenas usadas en el código.
from .i18n_es import ES, ONE  # noqa: E402  pylint: disable=wrong-import-position
