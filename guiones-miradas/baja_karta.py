# -*- coding: utf-8 -*-
"""Baja un recorrido publico de KartaView (licencia CC-BY-SA, caras y matriculas ya borradas por ellos).

Uso: baja_karta.py SECUENCIA [N_fotos_por_tanda]
Se piden todas las del recorrido, barajadas: el orden no dice que tramo interesa.
"""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo
import red

sec = sys.argv[1]
base = os.path.join(red.RAIZ, "bajado", "kartaview")
lista = os.path.join(base, f"{sec}_fotos.json")
if not os.path.exists(lista):
    red.baja_json(f"https://api.kartaview.org/2.0/sequence/{sec}/photos?itemsPerPage=1000&page=1", lista)
j = json.load(open(lista, encoding="utf-8"))
fotos = sorted(j["result"]["data"], key=lambda p: int(p["sequenceIndex"]))
indice = []
for p in fotos:
    x, y = geo.a_utm(float(p["lat"]), float(p["lng"]))
    indice.append({"i": int(p["sequenceIndex"]), "x": round(x, 1), "y": round(y, 1),
                   "rumbo": float(p.get("heading") or 0), "fecha": p["shotDate"][:19]})
json.dump(indice, open(os.path.join(base, f"{sec}_indice.json"), "w", encoding="utf-8"), indent=0)
orden = list(fotos)
random.Random(7).shuffle(orden)
# Primero las de los 2x2 km del paso 1 (un rectangulo de kilometros enteros), tambien barajadas.
xy = {q["i"]: (q["x"], q["y"]) for q in indice}
orden.sort(key=lambda p: not (692000 <= xy[int(p["sequenceIndex"])][0] <= 694000 and 4187000 <= xy[int(p["sequenceIndex"])][1] <= 4189000))
bien = mal = 0
for n, p in enumerate(orden):
    d = os.path.join(base, sec, "%04d.jpg" % int(p["sequenceIndex"]))
    c, b, t = red.baja(p["imageProcUrl"], d, valido=lambda b, t: b[:2] == b"\xff\xd8")
    if c == 200 and b[:2] == b"\xff\xd8":
        bien += 1
    else:
        mal += 1
        print("falla", p["sequenceIndex"], c, t, flush=True)
    if n % 50 == 0:
        print(n, bien, mal, flush=True)
print("FIN", bien, mal, flush=True)
