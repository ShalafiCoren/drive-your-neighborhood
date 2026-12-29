# -*- coding: utf-8 -*-
"""De la lista de enmedio.py, las vistas desde la calle: el coche en el eje, 20 m antes del estorbo y mirando hacia él.
    python -I mira_roto.py VERSION ENMEDIO.json SALIDA.json [cuantos=28] [zona=fuera]"""
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
import json
import math
import sys

ver, ent, sale = sys.argv[1:4]
N = int(next((a[8:] for a in sys.argv[4:] if a.startswith("cuantos=")), 28))
Z = next((a[5:] for a in sys.argv[4:] if a.startswith("zona=")), None)
B = _RAIZ + "/listo/%s/barrio/" % ver
COCHE = ("motorway", "trunk", "primary", "secondary", "tertiary", "residential", "living_street", "unclassified", "road")
T = [t for t in json.load(open(B + "suelo/red.json", encoding="utf-8"))["tramos"] if t["tipo"].startswith(COCHE)]
L = [q for q in json.load(open(ent)) if not q["servicio"] and q["que"] != "coche" and not (q["que"] == "valla" and min(q["x"] % 250, 250 - q["x"] % 250, q["y"] % 250, 250 - q["y"] % 250) < 1)]
if Z:
    L = [q for q in L if q["zona"] == Z]
S = []
for q in sorted(L, key=lambda q: -(min(q["eje"], 3) * 10 + min(q["largo"], 40) / 4)):
    m = None
    for t in T:
        l = t["linea"]
        for i, (a, b) in enumerate(zip(l, l[1:])):
            if abs(a[0] - q["x"]) > 200 or abs(a[1] - q["y"]) > 200:
                continue
            dx, dy = b[0] - a[0], b[1] - a[1]
            u = max(0, min(1, ((q["x"] - a[0]) * dx + (q["y"] - a[1]) * dy) / (dx * dx + dy * dy + 1e-9)))
            d = math.hypot(q["x"] - a[0] - u * dx, q["y"] - a[1] - u * dy)
            if m is None or d < m[0]:
                m = (d, l, i, u, t)
    if not m:
        continue
    _d, l, i, u, t = m                                       # hacia atrás por la calle hasta 20 m, por el lado que tenga sitio
    def anda(paso):
        p, k, falta = [l[i][0] + (l[i + 1][0] - l[i][0]) * u, l[i][1] + (l[i + 1][1] - l[i][1]) * u], (i if paso < 0 else i + 1), 20.
        while 0 <= k < len(l) and falta > 0:
            e = math.dist(p, l[k][:2])
            if e >= falta:
                p = [p[0] + (l[k][0] - p[0]) * falta / e, p[1] + (l[k][1] - p[1]) * falta / e]
                falta = 0
            else:
                falta -= e
                p = list(l[k][:2])
                k += paso
        return p, 20 - falta
    a, b = anda(-1), anda(1)
    if t["sentido"] == 0 and b[1] > a[1] + 3:
        a = b
    if a[1] < 6:
        continue
    (x, y), _ = a
    if any(math.dist((x, y), (s["x"], s["y"])) < 25 for s in S):
        continue
    S.append({"n": "R%02d_%s" % (len(S) + 1, q["que"]), "x": round(x, 1), "y": round(y, 1), "rumbo": round(math.degrees(math.atan2(q["x"] - x, q["y"] - y)) % 360, 1), "que": q})
    if len(S) >= N:
        break
o = [S.pop(0)]
while S:
    o.append(S.pop(min(range(len(S)), key=lambda k: math.dist((S[k]["x"], S[k]["y"]), (o[-1]["x"], o[-1]["y"])))))
json.dump({"paradas": o}, open(sale, "w", encoding="utf-8"), indent=0)
print(len(L), "sospechosos;", len(o), "para mirar:", [(s["n"], s["que"]["x"], s["que"]["y"]) for s in o])
