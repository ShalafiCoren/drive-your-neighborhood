# -*- coding: utf-8 -*-
"""Pasa OSM a metros locales. Sale `bajado\\limpio\\osm.pkl`: nodos con etiqueta, vías con su línea y relaciones. Uso: python -I lee_osm.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json
import pickle
import comun as c
import numpy as np
from pyproj import Transformer

j = json.load(open(os.path.join(c.BAJADO, "osm", "osm_r3.json"), encoding="utf-8"))["elements"]
# Overpass repite las vías que son miembros de una relación, y la copia viene SIN etiquetas (`out skel`). Vale la que las trae:
# si la pelada pisa a la buena, parece que faltan calles, parques y usos del suelo que sí están.
buenas, repes = {}, 0
for e in j:
    k = (e["type"], e["id"])
    repes += k in buenas
    if k not in buenas or (e.get("tags") and not buenas[k].get("tags")):
        buenas[k] = e
print("registros", len(j), "| repetidos", repes)
j = list(buenas.values())
t = Transformer.from_crs(4326, c.EPSG, always_xy=True)
nod = [e for e in j if e["type"] == "node"]
E, N = t.transform(np.array([e["lon"] for e in nod]), np.array([e["lat"] for e in nod]))
E, N = np.round(E - c.E0, 3), np.round(N - c.N0, 3)
xy = {e["id"]: (float(a), float(b)) for e, a, b in zip(nod, E, N)}
nodos = {e["id"]: {"id": e["id"], "x": xy[e["id"]][0], "y": xy[e["id"]][1], "tags": e["tags"]} for e in nod if e.get("tags")}
vias = {}
for e in j:
    if e["type"] == "way":
        n = [k for k in e["nodes"] if k in xy]
        if len(n) >= 2:
            vias[e["id"]] = {"id": e["id"], "nodos": n, "xy": [xy[k] for k in n], "tags": e.get("tags", {}), "entera": len(n) == len(e["nodes"])}
rel = {e["id"]: {"id": e["id"], "tags": e.get("tags", {}), "miembros": e["members"]} for e in j if e["type"] == "relation"}
os.makedirs(os.path.join(c.BAJADO, "limpio"), exist_ok=True)
with open(os.path.join(c.BAJADO, "limpio", "osm.pkl"), "wb") as f:
    pickle.dump({"nodos": nodos, "vias": vias, "relaciones": rel}, f, protocol=5)
print(len(nodos), "nodos con etiqueta", len(vias), "vías", len(rel), "relaciones")
from collections import Counter
for k in ("highway", "building", "landuse", "natural", "leisure", "amenity", "barrier", "shop", "waterway", "railway", "aeroway", "surface", "junction"):
    q = Counter(v["tags"][k] for v in list(vias.values()) + list(nodos.values()) if k in v["tags"])
    print(k, q.most_common(24))
