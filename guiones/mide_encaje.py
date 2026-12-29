# -*- coding: utf-8 -*-
"""¿Cuánto se separan el Catastro y la foto aérea? Desplaza los contornos de las casas y busca dónde caen mejor sobre los bordes de la foto.
Uso: python -I mide_encaje.py [carpeta lado px]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c, calles as K
import numpy as np, cv2
cv2.setNumThreads(4)
from shapely.geometry import box
carpeta, lado, px = (sys.argv[1], int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else ("pnoa500", 500, 4096)
s, o = K.lee(); k = px / lado
A = 24                                             # hasta 24 píxeles a cada lado
tot, n = np.zeros((2 * A + 1, 2 * A + 1)), 0
res = []
for f in sorted(os.listdir(os.path.join(c.BAJADO, carpeta))):
    if not f.endswith(".jpg"): continue
    e, no = [int(v) for v in f[:-4].split("_")]
    x0, y0 = e - c.E0, no - c.N0; q = box(x0, y0, x0 + lado, y0 + lado)
    im = cv2.imdecode(np.fromfile(os.path.join(c.BAJADO, carpeta, f), np.uint8), 0).astype(np.float32)
    im = cv2.GaussianBlur(im, (0, 0), 2)
    g = cv2.magnitude(cv2.Sobel(im, cv2.CV_32F, 1, 0), cv2.Sobel(im, cv2.CV_32F, 0, 1)); g = np.minimum(g, np.percentile(g, 97)); g = (g - g.mean()) / g.std()
    m = np.zeros_like(g)
    ns = 0
    for ref, v in s["partes"].items():
        for p in v:
            if p["plantas"] and p["g"].within(q):
                for a in K.partes(p["g"]):
                    pts = np.array([((X - x0) * k, (y0 + lado - Y) * k) for X, Y in a.exterior.coords], np.float32); cv2.polylines(m, [np.round(pts).astype(np.int32)], True, 1.0, 1); ns += 1
    if ns < 40: continue
    B = m[A:-A, A:-A]; r = cv2.matchTemplate(g, B, cv2.TM_CCORR) / B.sum()       # media del borde bajo el contorno, para cada desplazamiento
    i, j = np.unravel_index(r.argmax(), r.shape); res.append((ns, (j - A) / k, -(i - A) / k)); tot += r * ns; n += ns
    print(f, ns, "casas: mejor encaje a", "%.2f m este, %.2f m norte" % ((j - A) / k, -(i - A) / k), "| en su sitio %.2f, en el mejor %.2f" % (r[A, A], r.max()))
i, j = np.unravel_index(tot.argmax(), tot.shape)
print("TODO", n, "partes: %.2f m este, %.2f m norte" % ((j - A) / k, -(i - A) / k))
w = np.array(res); print("separación entre cuadros (desviación):", np.round(w[:, 1:].std(0), 2))
