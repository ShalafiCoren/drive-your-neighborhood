# -*- coding: utf-8 -*-
"""Por tipo de cuerpo del Catastro (CONSTRU): cuántos, superficie, altura de IMIDA y altura que mide la nube dentro."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import json, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, rasterio
from collections import defaultdict
from rasterio.features import rasterize
from rasterio.transform import from_origin
from mide_nube import junta
sys.stdout.reconfigure(encoding="utf-8")
L = sys.argv[1]; e0, n0, e1, n1 = map(float, sys.argv[2:6])
P, C, R, falta = junta(os.path.join(L, "imida_i3s"), e0, n0, e1, n1)
with rasterio.open(os.path.join(L, "listo", "terreno_50cm_4x4km.tif")) as r:
    w = r.window(e0, n0, e1, n1); T = r.read(1, window=w)
h = P[:, 2] - T[((n1 - P[:, 1]) / .5).astype(int).clip(0, T.shape[0] - 1), ((P[:, 0] - e0) / .5).astype(int).clip(0, T.shape[1] - 1)]
d = [f for f in json.load(open(os.path.join(L, "listo", "edificios_alturas_9x9km.geojson"), encoding="utf-8"))["features"] if f["geometry"]]
cel = .25; k = int((e1 - e0) / cel); tr = from_origin(e0, n1, cel, cel)
idn = rasterize([(f["geometry"], i + 1) for i, f in enumerate(d)], (k, k), transform=tr, dtype=np.int32)
q = idn[((n1 - P[:, 1]) / cel).astype(int).clip(0, k - 1), ((P[:, 0] - e0) / cel).astype(int).clip(0, k - 1)]
b = C == 6
print("puntos de edificio: %d; dentro de alguna planta: %.1f %%; dentro ampliando 1 m:" % (b.sum(), 100 * (q[b] > 0).mean()), end=" ")
import cv2
g = cv2.dilate((idn > 0).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
print("%.1f %%" % (100 * g[((n1 - P[b, 1]) / cel).astype(int).clip(0, k - 1), ((P[b, 0] - e0) / cel).astype(int).clip(0, k - 1)].mean()))
fuera = b & (q == 0)
print("altura de los puntos de edificio: dentro mediana %.2f, fuera mediana %.2f" % (np.median(h[b & (q > 0)]), np.median(h[fuera])))
s = defaultdict(lambda: [0, 0., [], [], 0])
ar = np.bincount(idn.ravel(), minlength=len(d) + 1) * cel * cel
orden = np.argsort(q); qs = q[orden]
for i, f in enumerate(d):
    if ar[i + 1] == 0: continue
    a, z = np.searchsorted(qs, [i + 1, i + 2]); j = orden[a:z]
    t = s[f["properties"]["constru"]]
    t[0] += 1; t[1] += ar[i + 1]; t[2].append(f["properties"]["bldgheight"]); t[4] += (C[j] == 6).sum()
    if len(j) >= 4: t[3].append(np.percentile(h[j], 75))
print("%-10s %6s %9s %10s %12s %10s" % ("tipo", "cuerpos", "m2", "alto IMIDA", "p75 nube", "ptos edif"))
for t, v in sorted(s.items(), key=lambda x: -x[1][1])[:16]:
    print("%-10s %6d %9.0f %10.2f %12.2f %10d" % (t, v[0], v[1], np.median(v[2]), np.median(v[3]) if v[3] else np.nan, v[4]))
