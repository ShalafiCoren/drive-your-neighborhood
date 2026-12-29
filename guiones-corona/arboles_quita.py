# -*- coding: utf-8 -*-
"""Quita de datos\\corona\\arboles los árboles sueltos que caen dentro de un cultivo, un invernadero, una balsa o una pista (datos\\corona\\suelos), a más de 4 m de su borde: los setos de la linde se quedan.

Los quitados se guardan en bajado\\limpio\\arboles_corona\\quitados_suelos.json, por tesela, para poder devolverlos.
Uso: python -I arboles_quita.py mira|escribe [x,y ...]      `mira` solo cuenta; con sitios, además los pinta (comprobar\\arboles_corona\\quita.jpg: rojo = se va, verde = se queda)"""
import collections
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "guiones"))
import comun as c
import coronas as Q
import shapely
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree

USOS = ("cultivo", "invernadero", "balsa", "pista")
BORDE = 4.
REGISTRO = os.path.join(c.BAJADO, "limpio", "arboles_corona", "quitados_suelos.json")


def lee(capa, i, j):
    f = os.path.join(Q.RAIZ, capa, c.nombre(i, j) + ".json")
    return c.lee_json(f) if os.path.exists(f) else []


if __name__ == "__main__":
    orden = sys.argv[1]
    TS = [t for k in (1, 2, 3) for t in Q.teselas(k)]
    G, U = [], []
    for i, j in TS:
        for p in lee("suelos", i, j):
            if p["uso"] in USOS:
                g = Polygon(p["poligono"][0], p["poligono"][1:])
                G.append((g if g.is_valid else g.buffer(0)).buffer(.06, join_style=2))       # así se sueldan los trozos de dos teselas vecinas
                U.append(p["uso"])
    A = STRtree(G)
    todo = unary_union(G)
    linde = STRtree([todo.boundary] if todo.boundary.geom_type == "LineString" else list(todo.boundary.geoms))
    print(len(TS), "teselas,", len(G), "suelos sin árboles,", round(todo.area / 1e4), "ha", flush=True)
    van, cuenta, por = {}, collections.Counter(), collections.Counter()
    total = 0
    nuevo = {}
    for i, j in TS:
        L = lee("arboles", i, j)
        total += len(L)
        if not L:
            continue
        P = shapely.points([(t[0], t[1]) for t in L])
        a, b = A.query(P, predicate="intersects")
        en = dict(zip(a.tolist(), b.tolist()))
        if not en:
            continue
        idx = sorted(en)
        _, d = linde.query_nearest(P[idx], return_distance=True, all_matches=False)
        fuera = {n for n, z in zip(idx, d) if z > BORDE}
        if fuera:
            van[c.nombre(i, j)] = [L[n] for n in sorted(fuera)]
            nuevo[i, j] = [t for n, t in enumerate(L) if n not in fuera]
            for n in fuera:
                cuenta[U[en[n]]] += 1
                por[U[en[n]], i, j] += 1
    n = sum(len(v) for v in van.values())
    print("se van", n, "de", total, "|", dict(cuenta), "| en", len(van), "teselas")
    for (u, i, j), v in por.most_common(8):
        q = van[c.nombre(i, j)]
        q = sorted(q, key=lambda t: t[0])[len(q) // 2]
        print("   %d en %s, cerca de %.0f,%.0f" % (v, u, q[0], q[1]))
    if len(sys.argv) > 2:
        import arboles_ver_ligero as W
        W.pinta(sys.argv[2:], van, lee, os.path.join(c.MIRAR, "arboles_corona", "quita.jpg"))
    if orden == "escribe":
        viejo = c.lee_json(REGISTRO) if os.path.exists(REGISTRO) else {}
        for k, v in van.items():
            viejo[k] = viejo.get(k, []) + v
        c.guarda_json(REGISTRO, viejo, separators=(",", ":"))                                # primero el registro, después las teselas
        for (i, j), L in nuevo.items():
            c.guarda_json(os.path.join(Q.RAIZ, "arboles", c.nombre(i, j) + ".json"), L, separators=(",", ":"))
        print("escrito; el registro lleva", sum(len(v) for v in viejo.values()))
