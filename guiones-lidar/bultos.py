# -*- coding: utf-8 -*-
"""Escalones del terreno en las calles: antes y después de limpiar. Calle = a menos de 3 m del eje (datos/red.json, solo lectura).

    python -I bultos.py LIDAR red.json origen.json
Sobresale = terreno menos su apertura de 15 m. Escalón = diferencia con la celda de al lado (1 m)."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import json, sys
import cv2, numpy as np, rasterio
sys.stdout.reconfigure(encoding="utf-8")
cv2.setNumThreads(2)
L, red, org = sys.argv[1:4]
e0, n0, e1, n1 = 692000, 4187000, 694000, 4189000
o = json.load(open(org, encoding="utf-8"))
m = np.zeros((2000, 2000), np.uint8)
for t in json.load(open(red, encoding="utf-8"))["tramos"]:
    if t.get("tipo") in ("footway", "path", "track", "steps", "cycleway", "pedestrian"): continue
    p = np.array(t["linea"], float)
    q = np.c_[p[:, 0] + o["x0"] - e0, n1 - p[:, 1] - o["y0"]]
    cv2.polylines(m, [np.round(q * 16).astype(np.int32)], False, 1, 6, cv2.LINE_8, 4)
c = np.zeros_like(m, bool); c[25:-25, 25:-25] = True
s = c & (m > 0)
for n in ("terreno_1m_9x9km.tif", "terreno_limpio_1m_2x2km.tif"):
    with rasterio.open(os.path.join(L, "listo", n)) as r:
        T = r.read(1, window=r.window(e0, n0, e1, n1)).astype(np.float32)
    b = (T - cv2.GaussianBlur(cv2.morphologyEx(T, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))), (0, 0), 3))[s]
    d = np.maximum(np.abs(np.diff(T, axis=0, prepend=T[:1])), np.abs(np.diff(T, axis=1, prepend=T[:, :1])))[s]
    print("%-28s calles: sobresale p99 %.2f max %.2f m, más de 0,3 m en el %.2f %% | escalón por metro p99 %.2f max %.2f m, más de 0,2 m en el %.2f %%" % (
        n, np.percentile(b, 99), b.max(), 100 * (b > .3).mean(), np.percentile(d, 99), d.max(), 100 * (d > .2).mean()))
