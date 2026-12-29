# -*- coding: utf-8 -*-
"""Qué hay en OSM a menos de R metros de un punto local. Uso: python -I q_osm.py x y radio [clave]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pickle
import comun as c
from shapely.geometry import LineString, Point
x, y, r = [float(v) for v in sys.argv[1:4]]; k = sys.argv[4] if len(sys.argv) > 4 else None
o = pickle.load(open(os.path.join(c.BAJADO, "limpio", "osm.pkl"), "rb"))
for v in o["vias"].values():
    if v["tags"] and (not k or k in v["tags"]) and LineString(v["xy"]).distance(Point(x, y)) <= r:
        print("via", v["id"], len(v["xy"]), v["tags"])
for v in o["nodos"].values():
    if (not k or k in v["tags"]) and Point(v["x"], v["y"]).distance(Point(x, y)) <= r:
        print("nodo", v["id"], v["x"], v["y"], v["tags"])
