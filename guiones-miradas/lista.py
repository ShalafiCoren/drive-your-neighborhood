# -*- coding: utf-8 -*-
"""Las casas de una calle, en el orden en que se pasan, con sus frentes: lo primero que hay que ver antes de pasear.

Uso: lista.py CALLE [todas]      CALLE = nombre corto de paradas.json (cies, mauricio, tabarca...). Sin `todas`, solo las que no tienen ficha.
Sale: finca, frente, largo, linea (de izquierda a derecha visto desde la calle), ano, metros de casa, y desde que paradas se ve mejor.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import red

if __name__ == "__main__":
    b = json.load(open(os.path.join(red.RAIZ, "base.json"), encoding="utf-8"))
    P = [p for p in json.load(open(os.path.join(red.RAIZ, "vistas", "paradas.json"), encoding="utf-8")) if p["n"].rsplit("_", 1)[0] == sys.argv[1]]
    calle = P[0]["calle"]
    f = {n[:14] for n in os.listdir(os.path.join(red.RAIZ, "fichas"))}
    hechas = {k.rsplit("_", 1)[0] for k in json.load(open(os.path.join(red.RAIZ, "vistas", "paseo", "miradas.json"), encoding="utf-8"))}
    print(calle, "-", len(P), "paradas; ya paseadas:", " ".join(p["n"][-3:] for p in P if p["n"] in hechas) or "ninguna")
    L = []
    for r, v in b.items():
        if r in f and "todas" not in sys.argv:
            continue
        for q in v["frentes"]:
            m = [(q["linea"][0][k] + q["linea"][1][k]) / 2 for k in (0, 1)]
            d = sorted((math.dist(m, (p["x"], p["y"])), i) for i, p in enumerate(P))
            u = ((q["linea"][1][0] - q["linea"][0][0]) / max(q["largo"], .1), (q["linea"][1][1] - q["linea"][0][1]) / max(q["largo"], .1))
            p = P[d[0][1]]
            fuera = u[1] * (p["x"] - m[0]) - u[0] * (p["y"] - m[1])          # la parada tiene que estar del lado de la calle
            if d[0][0] < 17 and fuera > 1.5 and q["largo"] > 2.2:
                L.append((d[0][1], fuera, r, q, v, [P[i]["n"][-3:] for _, i in d[:3]]))
    for k, _, r, q, v, c in sorted(L, key=lambda t: (t[0], t[2])):
        print("%s %s  %5.1f m  %.2f,%.2f;%.2f,%.2f  %s  %s m2  %s  paradas %s%s" % (r[:7], q["nombre"], q["largo"], *q["linea"][0], *q["linea"][1], v["ano"] or "-", v["ocupa"], q["calle"] or "", " ".join(c), "   (ya tiene ficha)" if r in f else ""))
