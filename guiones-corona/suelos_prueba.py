# -*- coding: utf-8 -*-
"""Comprueba lo escrito: que cada tesela esté entera, sin solapes, cortada por su cuadro, anillos en su sentido y usos conocidos. Uso: python -I suelos_prueba.py 1[,2,3,0]"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from suelos_comun import *
import coronas as Q
from collections import Counter
USOS = set("cultivo_arbolado cultivo barbecho invernadero salina playa base_aerea pista matorral pinar solar parque deportivo golf cementerio camping industrial urbano balsa rambla tierra".split())
mal, a, n, kb = [], Counter(), 0, 0
for z in [int(v) for v in sys.argv[1].split(",")]:
    for t in sorted(Q.CENTRO) if z == 0 else Q.teselas(z):
        f = os.path.join(SAL, "suelos", c.nombre(*t) + ".json")
        if not os.path.exists(f):
            mal.append((t, "no está"))
            continue
        kb += os.path.getsize(f) / 1024
        l = c.lee_json(f)
        q = Q.cuadro(*t)
        g = [Polygon(d["poligono"][0], d["poligono"][1:]) for d in l]
        n += len(g)
        for d, p in zip(l, g):
            a[d["uso"]] += p.area / 1e4
            if d["uso"] not in USOS:
                mal.append((t, "uso raro", d["uso"]))
            if not p.exterior.is_ccw or any(r.is_ccw for r in p.interiors):
                mal.append((t, "anillo al revés"))
            if any(r[0] == r[-1] for r in d["poligono"]):
                mal.append((t, "repite punto"))
            if not p.is_valid:
                mal.append((t, "no válido", d["uso"], round(p.area)))
            if not q.buffer(.06).covers(p):
                mal.append((t, "se sale"))
        v = [p.buffer(0) for p in g]
        u = unary_union(v)
        s = sum(p.area for p in v) - u.area
        tierra = q.difference(Q.mar())
        h = tierra.difference(u).area
        if s > 12:
            mal.append((t, "solape m2", round(s, 1)))
        if h > 40:
            mal.append((t, "hueco m2", round(h)))
print("trozos", n, "| %.0f KB" % kb, "| fallos", len(mal))
print(Counter(m[1] for m in mal).most_common())
print(mal[:25])
print([(u, round(v, 1)) for u, v in a.most_common()])
