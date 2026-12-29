# -*- coding: utf-8 -*-
"""Que casas son la misma casa repetida: compara la planta del Catastro de cada una con las demas, girandola y dandole la vuelta.
El barrio se hizo por promociones, asi que unos pocos modelos se repiten cientos de veces.

Uso: tipos.py       ->  miradas/tipos.json  [{"n", "area", "casas": [[ref, giro, espejo, parecido]...]}, ...] de mas a menos repetido"""
import collections
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import red
import shapely
from shapely import affinity
from shapely.geometry import Polygon
from shapely.ops import unary_union

DATOS = os.path.join(os.path.dirname(red.RAIZ), "datos")
PARECIDO = .90


def plantas():
    d = os.path.join(DATOS, "edificios")
    for n in sorted(os.listdir(d)):
        if n.endswith(".json"):
            for e in json.load(open(os.path.join(d, n), encoding="utf-8")):
                g = [Polygon(p["poligono"][0], p["poligono"][1:]).buffer(0) for p in e["partes"] if p.get("plantas", 1)]
                if g:
                    u = unary_union([x.buffer(.03) for x in g]).buffer(-.03)
                    if u.geom_type != "Polygon":
                        u = max(u.geoms, key=lambda q: q.area)
                    yield e, u


def centra(g):
    """Planta puesta en el origen y alineada con su rectangulo minimo."""
    r = g.minimum_rotated_rectangle
    c = list(r.exterior.coords)
    l = max(((math.dist(a, b), a, b) for a, b in zip(c, c[1:])), key=lambda t: t[0])
    an = math.degrees(math.atan2(l[2][1] - l[1][1], l[2][0] - l[1][0]))
    m = r.centroid
    return affinity.rotate(affinity.translate(g, -m.x, -m.y), -an, origin=(0, 0)), an


def formas(g):
    for esp in (False, True):
        q = affinity.scale(g, 1, -1, origin=(0, 0)) if esp else g
        for k in (0, 180):
            yield k, esp, affinity.rotate(q, k, origin=(0, 0))


def iou(a, b):
    i = a.intersection(b).area
    return i / (a.area + b.area - i)


def main():
    tipos = []
    for e, g in plantas():
        if not 25 < g.area < 900:
            continue
        q, an = centra(g)
        caja = q.bounds
        mejor = None
        for t in tipos:
            if abs(t["area"] - q.area) > .09 * t["area"] or abs(t["caja"][0] - (caja[2] - caja[0])) > .8 or abs(t["caja"][1] - (caja[3] - caja[1])) > .8:
                continue
            for k, esp, f in formas(q):
                v = iou(t["forma"], f)
                if v > PARECIDO and (mejor is None or v > mejor[0]):
                    mejor = (v, t, k, esp)
        if mejor:
            mejor[1]["casas"].append([e["id"][:14], round(an, 1), mejor[2], mejor[3], round(mejor[0], 3), e.get("ano"), max(p.get("plantas") or 0 for p in e["partes"])])
        else:
            tipos.append({"area": q.area, "caja": (caja[2] - caja[0], caja[3] - caja[1]), "forma": q, "casas": [[e["id"][:14], round(an, 1), 0, False, 1.0, e.get("ano"), max(p.get("plantas") or 0 for p in e["partes"])]]})
    tipos.sort(key=lambda t: -len(t["casas"]))
    s = [{"n": len(t["casas"]), "area": round(t["area"], 1), "caja": [round(v, 2) for v in t["caja"]], "planta": [[round(v, 2) for v in p] for p in t["forma"].exterior.coords[:-1]], "casas": t["casas"]} for t in tipos]
    json.dump(s, open(os.path.join(red.RAIZ, "tipos.json"), "w", encoding="utf-8"), ensure_ascii=False)
    tot = sum(t["n"] for t in s)
    print(tot, "casas,", len(s), "plantas distintas")
    ac = 0
    for i, t in enumerate(s[:24]):
        ac += t["n"]
        print("%2d  %3d casas  %5.1f m2  %5.1f x %4.1f  plantas %s  anos %s  %s   (llevan %d%%)" % (i + 1, t["n"], t["area"], *t["caja"], collections.Counter(c[6] for c in t["casas"]).most_common(2),
              collections.Counter(c[5] for c in t["casas"]).most_common(2), " ".join(c[0][:7] for c in t["casas"][:4]), 100 * ac / tot))


if __name__ == "__main__":
    main()
