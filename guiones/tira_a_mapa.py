# -*- coding: utf-8 -*-
"""Pasa de una tira (tiras.py) al mapa: nombre|tipo, inicio aproximado de la tira y parejas s,t. Uso: python -I tira_a_mapa.py "Avenida del Mirador" primary 267 -277 35,-4 148,-5"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c, math
from shapely.geometry import LineString
from shapely.ops import linemerge, substring
def piezas(nombre, tipo):
    R = c.lee_json(os.path.join(c.DATOS, "red.json")); ls = [LineString(t["linea"]) for t in R["tramos"] if t["nombre"] == nombre and t["tipo"] == tipo and LineString(t["linea"]).length > 3]
    g = linemerge(ls) if len(ls) > 1 else ls[0]; r = []
    for q in (g.geoms if hasattr(g, "geoms") else [g]):
        a = 0
        while a < q.length - 6: r.append(substring(q, a, min(q.length, a + 148))); a += 148
    return r
def punto(l, s, t, h=1.5):
    p, a, b = l.interpolate(s), l.interpolate(max(0, s - h)), l.interpolate(min(l.length, s + h)); k = math.hypot(b.x - a.x, b.y - a.y)
    return round(p.x - (b.y - a.y) / k * t, 2), round(p.y + (b.x - a.x) / k * t, 2)
if __name__ == "__main__":
    x, y = float(sys.argv[3]), float(sys.argv[4])
    l = min(piezas(sys.argv[1], sys.argv[2]), key=lambda q: math.dist(q.coords[0], (x, y)))
    print("inicio", l.coords[0]); print([list(punto(l, *[float(v) for v in q.split(",")])) for q in sys.argv[5:]])
