# -*- coding: utf-8 -*-
"""Dónde arranca el coche: en la calle del centro, por su carril, hacia el mar. Uso: python -I inicio.py x y   (metros locales)"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
from shapely.geometry import LineString, Point
x, y = float(sys.argv[1]), float(sys.argv[2])
R = c.lee_json(os.path.join(c.DATOS, "red.json"))
P = Point(x, y)
t = min((t for t in R["tramos"] if t["tipo"] in ("primary", "secondary", "tertiary")), key=lambda t: LineString(t["linea"]).distance(P))
l = LineString(t["linea"]); s = l.project(P)
a, b = l.interpolate(max(0, s - 3)), l.interpolate(min(l.length, s + 3))
if b.x < a.x: a, b = b, a                           # hacia el este: hacia el mar
k = math.hypot(b.x - a.x, b.y - a.y); ux, uy = (b.x - a.x) / k, (b.y - a.y) / k
m = l.interpolate(s)
d = {"x": round(m.x + uy * 1.8, 2), "y": round(m.y - ux * 1.8, 2), "rumbo": round(math.degrees(math.atan2(ux, uy)) % 360, 1), "calle": t["nombre"]}
c.guarda_json(os.path.join(c.DATOS, "inicio.json"), d); print(d)
