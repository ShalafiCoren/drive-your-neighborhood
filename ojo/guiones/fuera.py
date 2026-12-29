# -*- coding: utf-8 -*-
"""Elige por regla sitios de la zona de fuera (las teselas lejanas): los cruces del borde entre las dos zonas y, después, los puntos de calle que más lejos quedan unos de otros.
    python -I fuera.py VERSION SALIDA.json [cuantas=36] [borde=10]"""
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
import json
import math
import sys

ver, sale = sys.argv[1:3]
o = {"cuantas": 36, "borde": 10}
for a in sys.argv[3:]:
    k, v = a.split("=")
    o[k] = int(v)
B = _RAIZ + "/listo/%s/barrio/" % ver
cer = {tuple(t[:2]) for t in json.load(open(B + "indice.json", encoding="utf-8"))["teselas"]}
lej = {tuple(t[:2]) for t in json.load(open(B + "indice_lejos.json", encoding="utf-8"))["teselas"]}
COCHE = ("motorway", "trunk", "primary", "secondary", "tertiary", "residential", "living_street", "unclassified", "service", "road")
P, X = [], []
for t in json.load(open(B + "suelo/red.json", encoding="utf-8"))["tramos"]:
    if not t["tipo"].startswith(COCHE):
        continue
    l = [p[:2] for p in t["linea"]]
    if t["sentido"] < 0:
        l = l[::-1]
    d = [math.dist(a, b) for a, b in zip(l, l[1:])]
    ts = [(int(p[0] // 250), int(p[1] // 250)) for p in l]
    for k in range(len(l) - 1):                              # cruza de una zona a otra: 25 m antes, mirando hacia fuera
        if (ts[k] in cer) != (ts[k + 1] in cer) and (ts[k] in lej or ts[k + 1] in lej) and t["tipo"] != "service":
            a, b = (l[k], l[k + 1]) if ts[k] in cer else (l[k + 1], l[k])
            r = math.atan2(b[0] - a[0], b[1] - a[1])
            X.append((a[0] - 12 * math.sin(r), a[1] - 12 * math.cos(r), math.degrees(r) % 360, t["ancho"]))
    if sum(d) >= 60 and ts[len(ts) // 2] in lej and t["tipo"] != "service":
        k = len(d) // 2
        P.append((*l[k], math.degrees(math.atan2(l[k + 1][0] - l[k][0], l[k + 1][1] - l[k][1])) % 360))
S = []
for q in sorted(X, key=lambda q: -q[3]):
    if len(S) < o["borde"] and all(math.dist(q[:2], s[:2]) > 150 for s in S):
        S.append((*q[:3], "B"))
P.sort()
while len(S) < o["cuantas"] and P:
    S.append((*max(P, key=lambda p: min(math.dist(p[:2], s[:2]) for s in S)), "F"))
q = [min(S)]
S.remove(q[0])
while S:
    q.append(min(S, key=lambda p: math.dist(p[:2], q[-1][:2])))
    S.remove(q[-1])
json.dump({"paradas": [{"n": "%s%02d" % (s[3], k + 1), "x": round(s[0], 1), "y": round(s[1], 1), "rumbo": round(s[2], 1)} for k, s in enumerate(q)]}, open(sale, "w"), indent=0)
print(len(X), "cruces de borde,", len(P), "tramos fuera;", len(q), "elegidos;", "x de %.0f a %.0f, y de %.0f a %.0f" % (min(s[0] for s in q), max(s[0] for s in q), min(s[1] for s in q), max(s[1] for s in q)))
