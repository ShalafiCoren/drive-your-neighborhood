# -*- coding: utf-8 -*-
"""Que edificio del Catastro hay en un punto (o cerca), para enlazar un sitio conocido con su finca.
Uso: sitios_busca.py "nombre=x,y" …        (metros locales)"""
import json
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
import pickle
import sys

from shapely.geometry import Point

R = _RAIZ
_c = {}


def catastro():
    if not _c:
        _c.update(pickle.load(open(os.path.join(R, "bajado", "limpio", "catastro.pkl"), "rb")))
        from shapely.strtree import STRtree
        _c["_lp"] = list(_c["parcelas"].values())
        _c["_tp"] = STRtree([q["g"] for q in _c["_lp"]])
        _c["_le"] = list(_c["edificios"].values())
        _c["_te"] = STRtree([q["g"] for q in _c["_le"]])
    return _c


def cerca(x, y, r=25, n=3):
    c = catastro()
    p = Point(x, y)
    l = [(round(c["_le"][i]["g"].distance(p), 1), c["_le"][i]) for i in c["_te"].query(p.buffer(r))]
    return sorted([q for q in l if q[0] <= r], key=lambda q: q[0])[:n]


def dice(ref):
    c = catastro()
    e = c["edificios"].get(ref)
    dire = [d["calle"] + " " + str(d["num"]) for d in c["direcciones"] if ref in d["id"]][:2]
    if not e:
        return "%s sin edificio %s" % (ref, dire)
    pl = sorted({q["plantas"] for q in c["partes"].get(ref, [])})
    b = [round(v) for v in e["g"].bounds]
    return "%s %s ano %s sup %s plantas %s caja %dx%d en (%d,%d) %s" % (ref, e["uso"], e["ano"], e["superficie"], pl, b[2] - b[0], b[3] - b[1], (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, dire)


if __name__ == "__main__":
    for a in sys.argv[1:]:
        n, v = a.split("=")
        x, y = [float(q) for q in v.split(",")]
        print("##", n, (x, y))
        for d, e in cerca(x, y, 40, 3):
            print("    %5.1f m  %s" % (d, dice(e["ref"])))
