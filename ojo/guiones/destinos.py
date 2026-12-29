# -*- coding: utf-8 -*-
"""Dos vistas de cada sitio de la lista de destinos: donde para el robot, tal como llega (_a), y desde ahí mirando al sitio (_b). ¿Se ve lo que promete el nombre?
    python -I destinos.py VERSION SALIDA.json"""
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
import json
import math
import sys

ver, sale = sys.argv[1:3]
P = []
for l in json.load(open(_RAIZ + "/listo/%s/barrio/suelo/lugares.json" % ver, encoding="utf-8")):
    x, y, (a, b), r = l["x"], l["y"], l["sitio"], math.radians(l["rumbo"])
    u, v = (x - 16 * math.sin(r), y - 16 * math.cos(r)) if math.dist((x, y), (a, b)) < 14 else (x, y)      # pegado al sitio no se ve: desde un poco antes, por la misma calle
    P.append([{"n": l["id"] + "_a", "x": round(x, 1), "y": round(y, 1), "rumbo": l["rumbo"]}, {"n": l["id"] + "_b", "x": round(u, 1), "y": round(v, 1), "rumbo": round(math.degrees(math.atan2(a - u, b - v)) % 360, 1)}])
o = [P.pop(0)]
while P:                                                     # en orden de cercanía, para que cargue poco en cada salto
    o.append(P.pop(min(range(len(P)), key=lambda i: math.dist((P[i][0]["x"], P[i][0]["y"]), (o[-1][0]["x"], o[-1][0]["y"])))))
json.dump({"paradas": [q for p in o for q in p]}, open(sale, "w", encoding="utf-8"), indent=0)
print(len(o), "sitios", 2 * len(o), "vistas")
