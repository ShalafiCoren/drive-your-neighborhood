# -*- coding: utf-8 -*-
"""Al ampliar el mapa hasta el mar se midieron otra vez los bordillos de las 36 teselas de siempre, y en algunos sitios salieron peor.
Aquí se funden las dos medidas: dentro de las 36 manda la de antes, que ya estaba mirada; fuera, la nueva.
Entran bordes_36, bandas_36 (antes) y bordes_50, bandas_50 (la ampliada). Salen bordes.json y bandas.json. Uso: python -I funde_bordes.py"""
import os
import shutil
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import calles as K
import comun as c
import numpy as np
from bandas import puntos
from shapely.geometry import box

D = os.path.join(c.BAJADO, "limpio")
f = lambda n: os.path.join(D, n + ".json")
for q in ("bordes", "bandas"):                             # la primera vez se guarda aparte la medida ampliada
    if not os.path.exists(f(q + "_50")):
        shutil.copy2(f(q), f(q + "_50"))
X0, Y0, X1, Y1 = -500, -1000, 1000, 500
dentro = lambda x, y: (X0 < x) & (x < X1) & (Y0 < y) & (y < Y1)
v, n = c.lee_json(f("bordes_36")), c.lee_json(f("bordes_50"))
medio = lambda q: ((q["a"][0] + q["b"][0]) / 2, (q["a"][1] + q["b"][1]) / 2)
r = [q for q in v if dentro(*medio(q))] + [q for q in n if not dentro(*medio(q))]
print("bordes: %d viejos + %d nuevos" % (sum(dentro(*medio(q)) for q in v), sum(not dentro(*medio(q)) for q in n)))
c.guarda_json(f("bordes"), r)
v, n = c.lee_json(f("bandas_36")), c.lee_json(f("bandas_50"))
s, o = K.lee()
G = {str(w["id"]): g for w, g in K.vias_coche(o, box(-560, -1310, 1560, 560))}
cambian = distintas = 0
for k, q in n.items():
    if k not in v or k not in G:
        continue
    S, P, _ = puntos(G[k])
    if not len(S) == len(q["s"]) == len(v[k]["s"]):
        distintas += 1
        continue
    z = dentro(P[:, 0], P[:, 1])
    for w in ("i", "d", "fia"):
        q[w] = np.where(z, np.array(v[k][w]), np.array(q[w])).round(2).tolist()
    cambian += bool(z.any())
c.guarda_json(f("bandas"), n)
print("bandas: %d vías, %d con lo de antes, %d no casan en puntos; solo viejas %d" % (len(n), cambian, distintas, len(set(v) - set(n))))
