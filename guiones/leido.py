# -*- coding: utf-8 -*-
"""Lo leído a ojo en las tiras de hoja_calle.py, llevado al mapa. Cada lectura es un fichero guiones\\leido\\<nombre>.json:
{"calle", "ruta": "x,y x,y …" (la misma de la tira), "arboles": [[s, t, especie, alto, copa]…], "farolas": [[s, t, alto]…], "cosas": [[s, t, que, {más}]…]}
s = metros desde el principio de la ruta, t = metros a la izquierda del eje. Una farola mira a la calzada.
Sale datos\\calles\\<nombre>.json, con la forma que lee el juego. Uso: python -I leido.py [nombre …]"""
import glob
import json
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
from hoja_calle import marco, ruta

D = os.path.join(c.CASA, "guiones", "leido")
for f in sorted(glob.glob(os.path.join(D, "*.json"))):
    n = os.path.basename(f)[:-5]
    if len(sys.argv) > 1 and n not in sys.argv[1:]:
        continue
    q = c.lee_json(f)
    l = ruta([tuple(float(v) for v in p.split(",")) for p in q["ruta"].split()]) if "ruta" in q else None
    if "linea" in q:                                          # la ruta congelada: si la red cambia, lo leído no se mueve
        from shapely.geometry import LineString
        l = LineString(q["linea"])
    else:
        q["linea"] = [[round(a, 2), round(b, 2)] for a, b in l.coords]
        with open(f, "w", encoding="utf-8", newline="\n") as z:
            json.dump(q, z, ensure_ascii=False)

    def pon(s, t):
        P, N = marco(l, [s])
        p, v = P[0] + N[0] * t, N[0]
        return round(float(p[0]), 2), round(float(p[1]), 2), math.degrees(math.atan2(v[1], -v[0])) % 360      # rumbo de la marcha

    A, C = [], []
    for s, t, e, h, d in q.get("arboles", ()):
        x, y, _ = pon(s, t)
        A.append({"especie": e, "x": x, "y": y, "alto": h, "copa": d})
    for s, t, h in q.get("farolas", ()):
        x, y, r = pon(s, t)
        C.append({"que": "farola", "x": x, "y": y, "rumbo": round((r + (90 if t > 0 else -90)) % 360, 1), "alto": h})
    for s, t, que, mas in q.get("cosas", ()):
        x, y, r = pon(s, t)
        mas = dict(mas)
        C.append({"que": que, "x": x, "y": y, "rumbo": round((r + mas.pop("gira", 0)) % 360, 1), **mas})
    c.guarda_json(os.path.join(c.DATOS, "calles", n + ".json"), {"calle": q["calle"], "de": "foto aérea de 2025, leída tira a tira", "por": "barrio-datos", "seguro": q.get("seguro", .85), "nota": q.get("nota", ""), "cosas": C, "arboles": A}, indent=1)
    print(n, len(C), "cosas", len(A), "árboles; ruta de", round(l.length), "m")
