# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_eqp. See the LICENSE and NOTICE files for details.
"""Hace de verdad los ejercicios del manual (el 11 es el ejemplo de Python), guarda sus capturas y contrasta sus cifras.

    python ejercicios.py CARPETA_DE_CAPTURAS [1 2 … 11] [--fija]     (con el Python de Orange)

Las cifras del manual no se escriben a mano: los textos las piden por su nombre ([[e3_mc]]) y salen
de cifras.json. Este guion las vuelve a calcular y falla si alguna ha cambiado; con ``--fija``, las
guarda. No usa la red (véase lienzo.py).
"""
import calendar
import fcntl
import json
import os
import re
import subprocess
import sys
import time

import numpy as np

from lienzo import (AHORA, AQUI, DATA, DATOS, HUALIEN, RAIZ, Flujo, errores, foto, hasta, listo, mensajes,
                    notas, pausa)

from AnyQt.QtCore import QDate, QPointF, Qt
from AnyQt.QtWidgets import QRadioButton

from orangecontrib.orange_gualbe_eqp.widgets._common import num

FIJA = "--fija" in sys.argv
CUALES = [a for a in sys.argv[2:] if a.isdigit()] or [str(i) for i in range(1, 12)]
FICHERO = os.path.join(AQUI, "cifras.json")
CAT = "Catalog"
REFERENCIAS = {"poisson": "Poisson, una tasa constante", "recent": "Actividad reciente",
               "etas": "ETAS, con réplicas"}
VEREDICTOS = {"better": "Sí, mejora", "worse": "No, es peor", "unknown": "No se sabe",
              "few": "Pocos datos", "": ""}
cifras = {}


def apunta(**valores):
    for k, v in valores.items():
        cifras[k] = v if isinstance(v, str) else num(v, 0)
        print("   >", k, "=", cifras[k], flush=True)


def dia(a, m, d):
    return float(calendar.timegm((a, m, d, 0, 0, 0)))


def fecha(t):
    return time.strftime("%Y-%m-%d", time.gmtime(t))


def tanto(v):
    return num(100 * v, 0) + " %"


def elige(combo, dato):
    combo.setCurrentIndex(combo.findData(dato))
    combo.activated.emit(combo.currentIndex())


def pulsa(w, texto):
    next(b for b in w.findChildren(QRadioButton) if b.text() == texto).click()


def arrastra(w, panel, x0, y0, x1, y1):
    """Lo mismo que arrastrar con el ratón en un gráfico del explorador."""
    panel.box.dragged.emit(QPointF(x0, y0), QPointF(x1, y1), True, Qt.KeyboardModifier.NoModifier)
    listo(w)


def salida(f, clave, nombre, destino="Table", **mas):
    """Lo que sale por una conexión: se recoge con un widget de destino."""
    k = "%s_%s" % (clave, nombre)
    t = f.pon(k, destino, **mas)
    f.une((clave, nombre, k, DATA))
    pausa(.5)
    return t


def cadena(f, ruta, **indicadores):
    """Earthquake Catalog → Catalog Quality → Seismic Features, con los ajustes de siempre."""
    f.catalogo("c", ruta)
    q, s = f.pon("q", "Qua"), f.pon("s", "Fea")
    f.une(("c", CAT, "q", CAT))
    listo(q)
    f.une(("q", "Complete Catalog", "s", CAT))
    prepara(s, **indicadores)
    return q, s


def prepara(s, objetivo=6.0, dias=30, cada=None, mref=None):
    s.spins["target"].setValue(objetivo)
    s.spins["horizon"].setValue(dias)
    if cada:
        pulsa(s, "Un intervalo fijo")
        s.spins["every"].setValue(cada)
    if mref:
        s.auto_check.setChecked(False)
        s.spins["mref"].setValue(mref)
    listo(s)


def si(s):
    d = s.found.tables[0]
    return float(np.mean(d.Y)), len(d)


def evalua(f, clave="e", modelos=("rf", "lr"), entrada="s", catalogo="q"):
    e = f.pon(clave, "Eva")
    f.une((entrada, "Features", clave, DATA), (catalogo, "Complete Catalog", clave, CAT),
          *[(m, "Learner", clave, "Learner") for m in modelos])
    listo(e)
    return e


def medidas(e):
    """{nombre: (AUC, Brier, veredicto)} de Forecast Evaluation, cuando acabe."""
    pausa(1.5)
    listo(e)
    hasta(lambda: e.found is not None)
    out = {}
    for m in e.found.e.methods:
        out[m.name] = (m.values["auc"][0], m.values["brier"][0], 
                       VEREDICTOS[m.verdict() if m.against else ""])
        print("     ", m.name, [round(v, 4) if isinstance(v, float) else v for v in out[m.name]],
              {a: b.verdict for a, b in m.against.items()} if m.against else "")
    return out


def bosque_y_logistica(f):
    rf = f.pon("rf", "RF")
    rf.use_random_state = True
    rf.n_estimators = 100
    rf.settings_changed()
    f.pon("lr", "LR")
    return rf


def normalizada(f):
    """(AUC, Brier, veredicto) de la regresión logística con un Preprocess que imputa y normaliza."""
    p = f.pon("pre", "Pre")
    p.set_model(p.load({"preprocessors": [("orange.preprocess.impute", {}), ("orange.preprocess.scale", {})]}))
    p.apply()
    f.pon("lrn", "LR")
    f.une(("pre", "Preprocessor", "lrn", "Preprocessor"))
    m = medidas(evalua(f, "en", ("lrn",)))["Logistic Regression"]
    for k in ("en", "lrn", "pre"):
        f.esquema.remove_node(f.nodos.pop(k))
    assert m[2] != "Sí, mejora", "el consejo del ejercicio 7 dice que no mejora"
    return m


def al_azar(ts):
    """{modelo: AUC} de Test and Score, que no enseña su estado."""
    ts.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    ts.show()
    pausa(1)
    hasta(lambda: ts._OWTestAndScore__state.name == "Done", 180)
    pausa(1)
    m = ts.score_table.model
    k = next(j for j in range(m.columnCount())
             if str(m.headerData(j, Qt.Orientation.Horizontal)) == "AUC")
    return {str(m.data(m.index(i, 0))): float(m.data(m.index(i, k))) for i in range(m.rowCount())}


def uno():
    f = Flujo()
    c = f.pon("c", "Cat")
    c.from_edit.setDate(QDate(2026, 11, 25))
    elige(c.zone_combo, "world")
    pausa()
    foto(c, "e1_antes")
    c.download_button.click()
    listo(c)
    notas(c)
    foto(c, "e1_catalogo")
    cat = c.catalog
    mayor = int(np.argmax(cat.mag))
    apunta(e1_n=len(cat), e1_max=num(cat.mag[mayor], 1), e1_max_dia=fecha(cat.time[mayor]),
           e1_max_lugar=cat.place[mayor])
    x = f.pon("x", "Exp")
    f.une(("c", CAT, "x", CAT))
    listo(x)
    for m in (5, 6, 7):
        x.min_spin.setValue(m)
        arrastra(x, x.magnitudes, cat.start - 1, 0, AHORA, 10)
        apunta(**{"e1_n%d" % m: int(x.selected.sum())})
    x.min_spin.setValue(-9.9)
    x.select(None)
    listo(x)
    foto(x, "e1_explorador")
    hondos = float((cat.depth > 300).sum())
    apunta(e1_hondos=hondos, e1_hondo=num(np.nanmax(cat.depth), 0))


def dos():
    f = Flujo()
    c = f.catalogo("c", HUALIEN)
    x = f.pon("x", "Exp")
    f.une(("c", CAT, "x", CAT))
    listo(x)
    notas(x)
    foto(x, "e2_todo")
    cat = x.catalog
    i = int(np.flatnonzero((cat.time > dia(2024, 4, 1)) & (cat.mag > 7))[0])
    a, b = dia(2024, 4, 1), dia(2024, 5, 1)
    arrastra(x, x.magnitudes, a, 0, b, 10)
    notas(x)
    foto(x, "e2_abril")
    n = int(x.selected.sum())
    d1 = int(((cat.time > cat.time[i]) & (cat.time <= cat.time[i] + 86400)).sum())
    año = (cat.time >= dia(2023, 1, 1)) & (cat.time < dia(2024, 1, 1))
    apunta(e2_n=len(cat), e2_m=num(cat.mag[i], 1), e2_elegidos=n, e2_primer_dia=d1,
           e2_en2023=int(año.sum()),
           e2_septimo=int(((cat.time > cat.time[i] + 6 * 86400)
                           & (cat.time <= cat.time[i] + 7 * 86400)).sum()))
    t = salida(f, "x", "Selected Events")
    foto(t, "e2_tabla", (1100, 560))
    assert len(t.input.table if hasattr(t.input, "table") else t.input) == n
    # la animación, parada poco después del sismo grande
    x.select(None)
    x.slider.setValue(int(1000 * (cat.time[i] + 5 * 86400 - cat.start) / (cat.end - cat.start)) + 1)
    pausa(.5)
    foto(x, "e2_animacion")


def tres():
    f = Flujo()
    f.catalogo("c", HUALIEN)
    q = f.pon("q", "Qua")
    f.une(("c", CAT, "q", CAT))
    listo(q)
    notas(q)
    foto(q, "e3_ley")
    g = q.found.fit
    apunta(e3_n=len(f.w("c").catalog), e3_quedan=g.n,
           e3_mc=num(g.mc, 1), e3_b=num(g.b, 2), e3_sb=num(g.sigma, 2))
    q.tabs.setCurrentIndex(1)
    foto(q, "e3_tiempo")
    q.tabs.setCurrentIndex(0)
    for m in ("gft", "mbs"):
        elige(q.method_combo, m)
        listo(q)
        notas(q)
        apunta(**{"e3_%s" % m: num(q.found.fit.mc, 1), "e3_%s_n" % m: q.found.fit.n,
                  "e3_%s_b" % m: num(q.found.fit.b, 2)})
    elige(q.method_combo, "maxc")
    q.controls.drop_early.click()
    listo(q)
    notas(q)
    apunta(e3_tarde=q.found.fit.n, e3_tarde_b=num(q.found.fit.b, 2))


def mayor_hondo(cat):
    """Profundidad, magnitud y fecha del mayor sismo de más de 500 km."""
    i = np.flatnonzero(cat.depth > 500)
    i = i[np.argmax(cat.mag[i])]
    return num(cat.depth[i], 0), num(cat.mag[i], 1), fecha(cat.time[i])


def cuatro():
    f = Flujo()
    c = f.catalogo("c", os.path.join(DATOS, "sur_espana_usgs.csv"))
    notas(c)
    foto(c, "e4_importar", (1000, 760))
    apunta(e4_n=len(c.catalog))
    x, q = f.pon("x", "Exp"), f.pon("q", "Qua")
    f.une(("c", CAT, "x", CAT), ("c", CAT, "q", CAT))
    listo(x)
    listo(q)
    notas(q)
    foto(x, "e4_usgs")
    q.tabs.setCurrentIndex(1)
    foto(q, "e4_calidad")
    a = np.array([time.gmtime(t).tm_year for t in c.catalog.time])
    apunta(e4_b=num(q.found.fit.b, 2), e4_mc=num(q.found.fit.mc, 1), e4_en2004=int((a == 2004).sum()),
           e4_hondos=int((c.catalog.depth > 500).sum()),
           **dict(zip(("e4_hondo", "e4_hondo_m", "e4_hondo_dia"), mayor_hondo(c.catalog))),
           e4_alhucemas=num(c.catalog.mag[(a == 2004)].max(), 1),
           e4_en2008=int((a == 2008).sum()), e4_en2009=int((a == 2009).sum()),
           e4_antes=num(((a >= 1998) & (a <= 2008)).sum() / 11, 0),
           e4_despues=num(((a >= 2009) & (a <= 2025)).sum() / 17, 0))
    elige(q.method_combo, "manual")
    q.manual_spin.setValue(4.5)
    listo(q)
    notas(q)
    apunta(e4_a45=q.found.fit.n)
    c = f.catalogo("c2", os.path.join(DATOS, "sur_espana_emsc.csv"))
    a = np.array([time.gmtime(t).tm_year for t in c.catalog.time])
    x, q = f.pon("x2", "Exp"), f.pon("q2", "Qua")
    f.une(("c2", CAT, "x2", CAT), ("c2", CAT, "q2", CAT))
    listo(x)
    listo(q)
    notas(q)
    foto(x, "e4_emsc")
    apunta(e4_emsc_n=len(c.catalog), e4_emsc_antes=num(((a >= 1998) & (a <= 2008)).sum() / 11, 0),
           e4_emsc_despues=num(((a >= 2009) & (a <= 2025)).sum() / 17, 0),
           e4_emsc_mc=num(q.found.fit.mc, 1), e4_emsc_b=num(q.found.fit.b, 2),
           e4_emsc_quedan=q.found.fit.n)


def cinco():
    f = Flujo()
    f.catalogo("c", os.path.join(DATOS, "sur_espana_emsc.csv"))
    q, d = f.pon("q", "Qua"), f.pon("d", "Dec")
    f.une(("c", CAT, "q", CAT))
    listo(q)
    f.une(("q", "Complete Catalog", "d", CAT))
    listo(d)
    for clave, texto in (("gk", "Ventanas de Gardner-Knopoff"), ("nn", "Vecino más próximo")):
        pulsa(d, texto)
        listo(d)
        notas(d)
        k = d.found.clusters
        papel, n = np.asarray(k.kind), len(k.kind)
        ind = int(np.isin(papel, (0, 1)).sum())
        apunta(**{"e5_%s_ind" % clave: ind, "e5_%s_parte" % clave: tanto(ind / n),
                  "e5_%s_replicas" % clave: int((papel == 3).sum()),
                  "e5_%s_precursores" % clave: int((papel == 2).sum()),
                  "e5_%s_grupos" % clave: k.count})
        foto(d, "e5_" + clave)
    apunta(e5_n=n)
    t = salida(f, "d", "Catalog with Clusters")
    tabla = getattr(t.input, "table", t.input)
    print([v.name for v in tabla.domain.variables + tabla.domain.metas])
    grupo, tam = tabla.get_column("Cluster"), tabla.get_column("Cluster Size")
    mag, cuando = tabla.get_column("Magnitude"), tabla.get_column("Time")
    for j, g in enumerate(sorted({(-s, c) for s, c in zip(tam, grupo) if s == s})[:4]):
        r = np.flatnonzero(grupo == g[1])
        m = r[np.argmax(mag[r])]
        apunta(**{"e5_g%d_n" % (j + 1): int(-g[0]), "e5_g%d_m" % (j + 1): num(mag[m], 1),
                  "e5_g%d_dia" % (j + 1): fecha(cuando[m]),
                  "e5_g%d_lugar" % (j + 1): str(tabla[int(m)]["Place"])})
    d.controls.causal.click()
    listo(d)
    notas(d)
    apunta(e5_causal=int(np.isin(d.found.clusters.kind, (0, 1)).sum()))


def seis():
    f = Flujo()
    _, s = cadena(f, HUALIEN)
    notas(s)
    p, n = si(s)
    apunta(e6_filas=n, e6_si=num(100 * p, 1) + " %")
    elige_indicador(s, "b")
    foto(s, "e6_b")
    elige_indicador(s, "x6")
    foto(s, "e6_x6")
    d = s.found.tables[0]
    x6 = d.get_column("x6")
    apunta(e6_x6_si=num(np.nanmean(x6[d.Y == 1]), 1), e6_x6_no=num(np.nanmean(x6[d.Y == 0]), 1))
    foto(salida(f, "s", "Features"), "e6_tabla", (1100, 560))
    prepara(s, cada=7)
    notas(s)
    p, n = si(s)
    apunta(e6_filas7=n, e6_si7=num(100 * p, 1) + " %")
    prepara(s, objetivo=7.0)
    print(mensajes(s))
    p, n = si(s)
    apunta(e6_si_m7=num(100 * p, 1) + " %")


def aprendido(b):
    """{texto: valor} de lo que dice Seismic Baselines, tal como se lee."""
    texto = b.result_note.text().replace("<br>", "\n")
    return dict(re.findall(r"^(.+): <b>([^<]+)</b>", texto, re.M)) or print(repr(texto))


def elige_indicador(s, nombre):
    i = next(i for i in range(s.shown_combo.count())
             if nombre in (s.shown_combo.itemData(i), s.shown_combo.itemText(i).split(":")[0]))
    s.shown_combo.setCurrentIndex(i)
    s.shown_combo.activated.emit(i)
    pausa(.4)


def siete():
    f = Flujo()
    _, s = cadena(f, HUALIEN)
    bosque_y_logistica(f)
    ts = f.pon("ts", "TS")
    f.une(("s", "Features", "ts", DATA), ("rf", "Learner", "ts", "Learner"),
          ("lr", "Learner", "ts", "Learner"))
    azar = al_azar(ts)
    print(azar)
    foto(ts, "e7_azar", (1000, 520))
    e = evalua(f)
    notas(e)
    foto(e, "e7_futuro")
    m = medidas(e)
    apunta(e7_azar_rf=num(azar["Random Forest"], 2), e7_azar_lr=num(azar["Logistic Regression"], 2),
           e7_rf=num(m["Random Forest"][0], 2), e7_lr=num(m["Logistic Regression"][0], 2),
           e7_etas=num(m["ETAS"][0], 2), e7_rec=num(m[reciente(m)][0], 2))
    apunta(e7_lrn=num(normalizada(f)[0], 2))
    prepara(s, cada=7)
    listo(e)
    azar = al_azar(ts)
    m = medidas(e)
    notas(e)
    foto(e, "e7_cada7")
    apunta(e7_azar7_rf=num(azar["Random Forest"], 2), e7_7_rf=num(m["Random Forest"][0], 2),
           e7_7_etas=num(m["ETAS"][0], 2), e7_7_rf_v=m["Random Forest"][2])


def corto(nombre):
    return {"Usual frequency": "usual", "Recent activity": "rec"}.get(nombre, nombre.lower())


def reciente(m):
    return next(k for k in m if "ecent" in k or "eciente" in k)


APRENDIDO = {
    "Sismos al año, desde la magnitud de referencia": "al_año",
    "Sismos al año, desde la magnitud objetivo": "al_año_m6", "μ: sismos de fondo al día": "mu",
    "Réplicas directas de un sismo medio": "replicas", "α: cuántas más tienen los grandes": "alfa",
    "c (días)": "c", "p: lo deprisa que se apagan": "p"}


def ocho():
    f = Flujo()
    _, s = cadena(f, HUALIEN, cada=7)
    b = f.pon("b", "Bas")
    f.une(("s", "Features", "b", DATA), ("q", "Complete Catalog", "b", CAT))
    listo(b)
    for clave in ("poisson", "recent", "etas"):
        pulsa(b, REFERENCIAS[clave])
        listo(b)
        notas(b)
        foto(b, "e8_" + clave)
        for k, v in aprendido(b).items():
            if k in APRENDIDO:
                apunta(**{"e8_" + APRENDIDO[k]: v})


def nueve():
    f = Flujo()
    ruta = os.path.join(DATOS, "sur_espana_emsc.csv")
    q, s = cadena(f, ruta, objetivo=4.5, cada=7)
    notas(s)
    p, n = si(s)
    apunta(e9_filas=n, e9_si=num(100 * p, 0) + " %")
    bosque_y_logistica(f)
    e = evalua(f)
    notas(e)
    foto(e, "e9_evaluacion")
    m = medidas(e)
    for k, x in (("rf", "Random Forest"), ("lr", "Logistic Regression"), ("etas", "ETAS"),
                 ("rec", reciente(m))):
        apunta(**{"e9_%s_auc" % k: num(m[x][0], 2), "e9_%s_brier" % k: num(m[x][1], 3)})
    apunta(e9_rf_v=m["Random Forest"][2], e9_lr_v=m["Logistic Regression"][2])
    normalizada(f)
    # la tentación: cambiar ajustes hasta que algo salga bien
    vistos = [m[x][2] for x in ("Random Forest", "Logistic Regression")]
    for i, (objetivo, dias, mref) in enumerate((
            (4.0, 30, None), (4.0, 7, None), (4.0, 30, 3.5), (4.5, 30, 3.5)), 1):
        prepara(s, objetivo, dias, mref=mref)
        listo(e)
        print("  probado", objetivo, dias, mref)
        m = medidas(e)
        for k, x in (("rf", "Random Forest"), ("lr", "Logistic Regression"), ("etas", "ETAS")):
            apunta(**{"e9_t%d_%s_auc" % (i, k): num(m[x][0], 2),
                      "e9_t%d_%s_brier" % (i, k): num(m[x][1], 3), "e9_t%d_%s_v" % (i, k): m[x][2]})
        vistos += [m[x][2] for x in ("Random Forest", "Logistic Regression")]
        if i == 3:
            notas(e)
            foto(e, "e9_tentacion")
    apunta(e9_mejoran=vistos.count("Sí, mejora"), e9_peores=vistos.count("No, es peor"),
           e9_no_se_sabe=vistos.count("No se sabe"))


def diez():
    f = Flujo()
    c = f.pon("c", "Cat")
    c.from_edit.setDate(QDate(1973, 1, 1))
    elige(c.zone_combo, "circle")
    for k, v in (("center_lat", 38.3), ("center_lon", 142.4), ("radius", 400)):
        c.zone_spins[k].setValue(v)
    c.download_button.click()
    listo(c)
    notas(c)
    foto(c, "e10_catalogo")
    q, s = f.pon("q", "Qua"), f.pon("s", "Fea")
    f.une(("c", CAT, "q", CAT))
    listo(q)
    notas(q)
    foto(q, "e10_calidad")
    f.une(("q", "Complete Catalog", "s", CAT))
    prepara(s, cada=7)
    notas(s)
    p, n = si(s)
    g = q.found.fit
    apunta(e10_n=len(c.catalog), e10_mc=num(g.mc, 1), e10_b=num(g.b, 2), e10_quedan=g.n, e10_filas=n,
           e10_si=num(100 * p, 0) + " %")
    lr, b = f.pon("lr", "LR"), f.pon("b", "Bas")
    f.une(("s", "Features", "b", DATA), ("q", "Complete Catalog", "b", CAT),
          ("s", "Features", "lr", DATA))
    listo(b)
    pulsa(b, REFERENCIAS["etas"])
    listo(b)
    notas(b)
    foto(b, "e10_etas")
    e = evalua(f, modelos=("lr", "b"))
    notas(e)
    m = medidas(e)
    apunta(**{"e10_%s_%s" % (corto(k).replace("logistic regression", "lr"), c): v
              for k, (a, b_, _) in m.items() for c, v in (("auc", num(a, 2)), ("brier", num(b_, 3)))})
    foto(e, "e10_evaluacion")
    normalizada(f)
    for k, origen in (("p", "lr"), ("p2", "b")):
        w = f.pon(k, "For")
        w.clock = lambda: AHORA
        f.une((origen, "Model", k, "Model"), ("s", "Current Situation", k, "Current Situation"),
              ("e", "Evaluation Results", k, "Evaluation Results"))
        listo(w)
        pausa(.5)
        notas(w)
        print(w.found.p, w.found.references, w.found.status, w.found.similar)
        una = w.found
        if k == "p":
            apunta(**{"e10_p_" + corto(n): tanto(v) for n, v in una.references},
                   e10_p_lr=tanto(una.p), e10_parecidas=una.similar[0],
                   e10_parecidas_si=tanto(una.similar[3]))
        else:
            apunta(e10_etas_parecidas_si=tanto(una.similar[3]))
        foto(w, "e10_pronostico" + k[1:])


def once():
    """El ejemplo de Python del apéndice, tal como sale en el manual."""
    aqui = os.path.dirname(os.path.abspath(__file__))
    r = subprocess.run([sys.executable, os.path.join(aqui, "ejemplo_python.py")], text=True,
                       cwd=os.path.dirname(HUALIEN), capture_output=True, check=False,
                       env=dict(os.environ, PYTHONPATH=RAIZ, QT_QPA_PLATFORM="offscreen"))
    assert not r.returncode and not r.stderr, r.stderr       # el manual no habla de avisos
    apunta(e11_salida=r.stdout.strip())


TODOS = dict(zip("1 2 3 4 5 6 7 8 9 10 11".split(),
                 (uno, dos, tres, cuatro, cinco, seis, siete, ocho, nueve, diez, once)))


def orden(clave):
    return int(re.match(r"e(\d+)", clave).group(1)), clave


def main():
    antes = json.load(open(FICHERO, encoding="utf-8")) if os.path.exists(FICHERO) else {}
    for c in CUALES:
        print("\n===== Ejercicio", c, flush=True)
        TODOS[c]()
    distintas = {k: (antes.get(k), v) for k, v in cifras.items() if antes.get(k) != v}
    if FIJA:
        with open(FICHERO, "a+", encoding="utf-8") as g:    # se pueden pasar varios a la vez
            fcntl.flock(g, fcntl.LOCK_EX)
            g.seek(0)
            todas = {**json.loads(g.read() or "{}"), **cifras}
            g.truncate(0)
            json.dump(dict(sorted(todas.items(), key=lambda kv: orden(kv[0]))), g, indent=0,
                      ensure_ascii=False)
    print("\n%d cifras, %d distintas de las del manual" % (len(cifras), len(distintas)), distintas)
    sys.stdout.flush()
    os._exit(bool(errores) or bool(distintas and not FIJA))


if __name__ == "__main__":
    try:
        main()
    except BaseException:                  # os._exit: Qt a veces falla al cerrarse
        import traceback
        traceback.print_exc()
        os._exit(1)
