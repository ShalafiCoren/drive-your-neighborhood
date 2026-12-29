# -*- coding: utf-8 -*-
"""Contrasta las fuentes en un kilómetro: suelo de la nube contra el terreno, puntos de edificio contra plantas del Catastro, alturas contra alturas."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import json
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import rasterio
from rasterio.features import rasterize
from rasterio.transform import from_origin
from mide_nube import junta
sys.stdout.reconfigure(encoding="utf-8")
L = sys.argv[1]
e0, n0, e1, n1 = map(float, sys.argv[2:6])
P, C, R, falta = junta(os.path.join(L, "imida_i3s"), e0, n0, e1, n1)


def en(ruta, x, y):
    with rasterio.open(ruta) as r:
        w = r.window(e0 - 5, n0 - 5, e1 + 5, n1 + 5)
        a, t = r.read(1, window=w, boundless=True, fill_value=-9999).astype(float), r.window_transform(w)
    a[a <= -9000] = np.nan
    j, i = ((x - t.c) / t.a).astype(int), ((y - t.f) / t.e).astype(int)
    return a[i.clip(0, a.shape[0] - 1), j.clip(0, a.shape[1] - 1)]


def dice(n, d):
    d = d[np.isfinite(d)]
    m = np.median(d)
    print("%-62s n %7d  mediana %+.2f  desviación robusta %.2f  p5 %+.2f p95 %+.2f" % (n, len(d), m, 1.4826 * np.median(np.abs(d - m)), *np.percentile(d, [5, 95])))


s = C == 2
T = os.path.join(L, "listo", "terreno_50cm_4x4km.tif")
dice("suelo de la nube (2016-17) menos terreno 0,5 m (2023-24)", P[s, 2] - en(T, P[s, 0], P[s, 1]))
dice("superficie 5 m del IGN (2009) menos terreno, en puntos de suelo", en(os.path.join(L, "listo", "superficie_5m_2009_9x9km.tif"), P[s, 0], P[s, 1]) - en(T, P[s, 0], P[s, 1]))
b = C == 6
h = P[b, 2] - en(T, P[b, 0], P[b, 1])
dice("altura de los puntos de edificio sobre el terreno", h)
dice("la misma altura en el normalizado de edificios de 2009", en(os.path.join(L, "listo", "alto_edificios_2m5_2009_9x9km.tif"), P[b, 0], P[b, 1]))
v = np.isin(C, (4, 5))
dice("altura de los puntos de vegetación media y alta", P[v, 2] - en(T, P[v, 0], P[v, 1]))
# encaje en planta: qué parte de los puntos de edificio cae dentro de las plantas del Catastro, moviendo la nube
d = json.load(open(os.path.join(L, "listo", "edificios_alturas_9x9km.geojson"), encoding="utf-8"))["features"]
cel = 0.25
tr = from_origin(e0, n1, cel, cel)
k = int((e1 - e0) / cel)
sobre = [f for f in d if f["geometry"] and (f["properties"]["bldgheight"] or 0) > 2 and f["properties"]["constru"] not in ("P", "ZPAV", "PI")]
m = rasterize([(f["geometry"], 1) for f in sobre], (k, k), transform=tr, dtype=np.uint8)
print("cuerpos de edificio altos en el cuadro: %d; superficie construida %.1f %%" % (len(sobre), 100 * m.mean()))
mej = []
for dx in np.arange(-2, 2.01, .5):
    for dy in np.arange(-2, 2.01, .5):
        j, i = ((P[b, 0] + dx - e0) / cel).astype(int), ((n1 - P[b, 1] - dy) / cel).astype(int)
        q = (i >= 0) & (j >= 0) & (i < k) & (j < k)
        mej.append((m[i[q], j[q]].mean(), dx, dy))
z = [x for x in mej if x[1] == 0 and x[2] == 0][0]
print("puntos de edificio dentro de plantas: %.1f %% sin mover; máximo %.1f %% moviendo (%.1f, %.1f) m" % (100 * z[0], 100 * max(mej)[0], *max(mej)[1:]))
# altura del Catastro+LiDAR de IMIDA contra la mediana de los puntos de cada cuerpo
idn = rasterize([(f["geometry"], n + 1) for n, f in enumerate(sobre)], (k, k), transform=tr, dtype=np.int32)
j, i = ((P[b, 0] - e0) / cel).astype(int).clip(0, k - 1), ((n1 - P[b, 1]) / cel).astype(int).clip(0, k - 1)
q = idn[i, j]
dif, cuantos = [], []
for n in np.unique(q[q > 0]):
    hh = h[q == n]
    cuantos.append(len(hh))
    if len(hh) >= 5:
        dif.append(sobre[n - 1]["properties"]["bldgheight"] - np.percentile(hh, 90))
print("puntos de edificio por cuerpo: mediana %d, p10 %d, p90 %d; cuerpos con 5 o más: %d de %d" % (np.median(cuantos), *np.percentile(cuantos, [10, 90]), len(dif), len(sobre)))
dice("altura de IMIDA menos el p90 de los puntos de cada cuerpo", np.array(dif))
