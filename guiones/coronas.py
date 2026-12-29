# -*- coding: utf-8 -*-
"""Las coronas: las teselas de 250 m que rodean a las 50 del centro, hasta el borde de los 9 x 9 km o el mar. Aquí se dice cuáles son y dónde van.

    import coronas as Q
    Q.teselas(1)        lista de (i, j) de la corona 1, de dentro afuera; esquina suroeste en (250·i, 250·j)
    Q.RAIZ              datos\\corona : cada capa en su carpeta, datos\\corona\\<capa>\\<i>_<j>.json, como en datos\\
    Q.corona_de(i, j)   0 (las 50 del centro), 1, 2, 3 o None (mar, o fuera)
    Q.mar()             polígono del mar"""
import functools
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import shapely
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

RAIZ = os.path.join(c.DATOS, "corona")
CAJAS = {1: (-6, -9, 9, 5), 2: (-10, -13, 13, 9), 3: (-16, -20, 19, 15)}       # de tesela a tesela, las dos incluidas
CENTRO = set(c.teselas(-2, -5, 5, 1))


@functools.lru_cache(None)
def mar():
    m = c.lee_json(os.path.join(c.DATOS, "mar.json"))
    g = unary_union([Polygon(p[0], p[1:]).buffer(0) for p in m["poligonos"]])
    shapely.prepare(g)
    return g


def cuadro(i, j, m=0):
    return box(i * 250 - m, j * 250 - m, i * 250 + 250 + m, j * 250 + 250 + m)


@functools.lru_cache(None)
def _todas():
    r, ya = {}, set(CENTRO)
    for k, (a, b, d, e) in CAJAS.items():
        q = [(i, j) for i in range(a, d + 1) for j in range(b, e + 1) if (i, j) not in ya]
        ya.update(q)
        q = [t for t in q if mar().intersection(cuadro(*t)).area < .985 * 62500]
        r[k] = sorted(q, key=lambda t: (max(-2 - t[0], t[0] - 5, -5 - t[1], t[1] - 1), t))
    return r


def teselas(k):
    return list(_todas()[k])


def corona_de(i, j):
    if (i, j) in CENTRO:
        return 0
    return next((k for k, q in _todas().items() if (i, j) in q), None)


if __name__ == "__main__":
    for k in CAJAS:
        print("corona", k, "de la tesela", CAJAS[k][:2], "a la", CAJAS[k][2:], "|", len(teselas(k)), "teselas con tierra | las primeras", teselas(k)[:6])
