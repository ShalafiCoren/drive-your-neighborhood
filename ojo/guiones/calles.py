# -*- coding: utf-8 -*-
"""Elige calles de casas por regla y no a ojo: el punto medio de las que más lejos quedan unas de otras. Sirve para contestar si alguna está más cuidada que las demás.
    python -I calles.py VERSION SALIDA.json [cuantas=36]"""
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
import json
import math
import sys

ver, sale = sys.argv[1:3]
N = int(next((a[8:] for a in sys.argv[3:] if a.startswith("cuantas=")), 36))
B = _RAIZ + "/listo/%s/barrio/" % ver
hay = {tuple(t[:2]) for t in json.load(open(B + "indice.json", encoding="utf-8"))["teselas"]}
P = []
for t in json.load(open(B + "suelo/red.json", encoding="utf-8"))["tramos"]:
    l = [p[:2] for p in t["linea"]]
    if t["tipo"] not in ("residential", "living_street"):
        continue
    if t["sentido"] < 0:
        l = l[::-1]
    d = [math.dist(a, b) for a, b in zip(l, l[1:])]
    if sum(d) < 80:
        continue
    q, k = sum(d) * .35, 0                                   # un poco antes de la mitad: así se ve calle por delante
    while q > d[k]:
        q -= d[k]
        k += 1
    a, b = l[k], l[k + 1]
    x, y = a[0] + (b[0] - a[0]) * q / d[k], a[1] + (b[1] - a[1]) * q / d[k]
    if (int(x // 250), int(y // 250)) in hay:
        P.append((x, y, math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360))
P.sort()
S = [min(P, key=lambda p: math.dist(p[:2], (500, -400)))]
while len(S) < N:
    S.append(max(P, key=lambda p: min(math.dist(p[:2], s[:2]) for s in S)))
o = [min(S)]                                                 # en orden de cercanía, para que cargue poco en cada salto
S.remove(o[0])
while S:
    o.append(min(S, key=lambda p: math.dist(p[:2], o[-1][:2])))
    S.remove(o[-1])
json.dump({"paradas": [{"n": "C%02d" % (k + 1), "x": round(x, 1), "y": round(y, 1), "rumbo": round(r, 1)} for k, (x, y, r) in enumerate(o)]}, open(sale, "w"), indent=0)
print(len(P), "tramos posibles;", len(o), "elegidos; el más cercano a otro, a %.0f m" % min(math.dist(a[:2], b[:2]) for i, a in enumerate(o) for b in o[:i]))
