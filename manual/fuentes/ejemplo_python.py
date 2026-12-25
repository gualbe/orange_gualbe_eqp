import warnings

from Orange.classification import LogisticRegressionLearner
from Orange.preprocess import Impute, Normalize

from orangecontrib.orange_gualbe_eqp.core import catalog, completeness, features
from orangecontrib.orange_gualbe_eqp.core import evaluation, forecast, imports

# Orange llama a scikit-learn a la antigua: funciona, pero avisa
warnings.simplefilter("ignore", FutureWarning)

# 1. Leer un fichero y convertirlo en catálogo (lo mismo que «Mis datos»)
cat, avisos = catalog.from_table(imports.read("hualien.csv"))

# 2. Magnitud de completitud, y quedarse desde ella
h = completeness.Histogram(cat.mag, completeness.magnitude_step(cat.mag))
mc = h.mc("maxc")[0]
completo = cat.subset(cat.mag >= mc - 1e-6)

# 3. Indicadores y clase: ¿un M ≥ 6 en 30 días? Una fila cada 7 días
p = features.Params(mref=mc, target=6, horizon=30, every=7)
tabla, ahora = features.tables(completo, p, features.compute(completo, p))[:2]
print(len(tabla), "filas y", len(ahora), "sin respuesta todavía")

# 4. Evaluar un modelo frente a las referencias, con ETAS entre ellas
aprende = LogisticRegressionLearner(preprocessors=[Impute(), Normalize()], max_iter=1000)
e = evaluation.evaluate(tabla, [aprende], completo)
for m in e.methods:
    print(m.name, "Brier %.3f" % m.values["brier"][0], m.verdict() if m.against else "")

# 5. La probabilidad del plazo que empieza donde acaban los datos
f = forecast.make(aprende(tabla), ahora, e.results)
print("%.0f %%" % (100 * f.p), [(nombre, round(q, 2)) for nombre, q in f.references])
