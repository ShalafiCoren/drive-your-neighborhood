# -*- coding: utf-8 -*-
"""Escribe la lista exacta de lo que una persona bajaría a mano del CNIG: LAZ de 1 x 1 km y cortes 1:5.000 del MTN50."""
import glob
import json
import os
import sys
import numpy as np
from pyproj import Transformer
from shapely.geometry import box, shape
from shapely.ops import transform
sys.stdout.reconfigure(encoding="utf-8")
S, salida = sys.argv[1], sys.argv[2]
geo = Transformer.from_crs(25830, 4258, always_xy=True).transform
utm = Transformer.from_crs(4258, 25830, always_xy=True).transform
hojas = {}
for f in glob.glob(os.path.join(S, "www.ign.es_wms-inspire_cuadriculas*")):
    t = open(f, encoding="utf-8", errors="replace").read()
    if t.startswith('{"type":"FeatureCollection"'):
        for x in json.loads(t)["features"]:
            g = transform(geo, shape(x["geometry"]))
            hojas[x["id"]] = (x["properties"], g.bounds)
            print(x["id"], x["properties"], [round(v, 6) for v in g.bounds])
lin = []
zonas = {"2x2": box(692000, 4187000, 694000, 4189000), "9x9": box(689000, 4183000, 698000, 4192000)}
cortes = {}
for idh, (p, (w, s, e, n)) in hojas.items():
    num = str(p.get("mtn50") or p.get("hoja") or p.get("numero") or p.get("num") or idh.split(".")[-1])
    for fila in range(8):
        for col in range(8):
            a, b = w + (e - w) * col / 8, n - (n - s) * fila / 8
            c, d = w + (e - w) * (col + 1) / 8, n - (n - s) * (fila + 1) / 8
            q = transform(utm, box(a, d, c, b).segmentize(0.002))
            for z, r in zonas.items():
                if q.intersection(r).area > 1:
                    cortes.setdefault(z, []).append((num, fila + 1, col + 1, [round(v) for v in q.bounds]))
for z in cortes:
    print(z, len(cortes[z]), "cortes 1:5.000")
    for c in sorted(cortes[z])[:12]:
        print("   hoja", c[0], "fila", c[1], "columna", c[2], "UTM", c[3])
json.dump(cortes, open(salida, "w", encoding="utf-8"))
