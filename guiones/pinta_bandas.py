# -*- coding: utf-8 -*-
"""Pinta sobre la foto las franjas de bandas.json y los bordillos de bordes.json. Uso: python -I pinta_bandas.py x0 y0 x1 y1 px salida.jpg"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c, calles as K, numpy as np
from recorte import orto
from bandas import puntos
from PIL import ImageDraw
from shapely.geometry import LineString, box
x0, y0, x1, y1 = [float(v) for v in sys.argv[1:5]]; W = int(sys.argv[5])
im = orto(x0, y0, x1, y1, W); d = ImageDraw.Draw(im); k = W / (x1 - x0)
p = lambda q: ((q[0] - x0) * k, (y1 - q[1]) * k)
s, o = K.lee(); B = c.lee_json(os.path.join(c.BAJADO, "limpio", "bandas.json"))
for v, g in K.vias_coche(o, box(x0, y0, x1, y1)):
    b = B.get(str(v["id"]))
    if not b: continue
    S, P, N = puntos(g)
    for l in ("i", "d"):
        t = np.array(b[l]); q = P + N * t[:, None]
        for a in range(len(q) - 1): d.line([p(q[a]), p(q[a + 1])], fill=(0, 255, 255) if b["fia"][a] > .35 else (255, 0, 255), width=2)
    d.line([p(q) for q in P], fill=(255, 255, 0), width=1)
f = os.path.join(c.BAJADO, "limpio", "bordes.json")
for q in c.lee_json(f) if os.path.exists(f) else []:
    a, b = np.array(q["a"]), np.array(q["b"])
    if not q["ancho"] or not (x0 < a[0] < x1 and y0 < a[1] < y1): continue
    d.line([p(a), p(b)], fill=(255, 200, 0), width=1)
    n = q.get("n")
im.save(sys.argv[6], quality=90)
