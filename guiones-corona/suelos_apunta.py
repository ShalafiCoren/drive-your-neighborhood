# -*- coding: utf-8 -*-
"""Apunta correcciones con los números que salen en suelos_ver.py --num, y las guarda como puntos en una tanda nueva de suelos_mano.json.

Uso: python -I suelos_apunta.py FICHERO        cada línea: «número[,número…] uso [detalle]»  o  «en x,y[ x,y…] uso [detalle]» (el trozo que hay en ese punto)  o  «pol uso[:detalle] [solo=uso,uso] x,y x,y x,y …» (un polígono dibujado; con solo=, únicamente pisa a esos usos)
Los números valen solo para el suelos_final.pkl de ahora: se apunta, y luego se remata."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from suelos_comun import *
import json
import pickle
from suelos_remata import MANO
CORTO = dict(arb="cultivo_arbolado", cul="cultivo", bar="barbecho", inv="invernadero", mat="matorral", tie="tierra", sol="solar", urb="urbano", ind="industrial", par="parque", bal="balsa", dep="deportivo", sal="salina", pla="playa", pin="pinar", gol="golf", cem="cementerio", cam="camping", pis="pista", bas="base_aerea", ram="rambla")
if __name__ == "__main__":
    q = pickle.load(open(os.path.join(c.BAJADO, "limpio", "suelos_final.pkl"), "rb"))
    G = shapely.from_wkb(q["g"])
    T = shapely.STRtree(G)
    P, Z = [], []
    for l in open(sys.argv[1], encoding="utf-8"):
        l = l.split("#")[0].split()
        if not l:
            continue
        if l[0] == "pol":
            u, _, w = l[1].partition(":")
            so = [a for a in l[2:] if a.startswith("solo=")]
            d = {"poligono": [[float(v) for v in a.split(",")] for a in l[2:] if not a.startswith("solo=")], "uso": CORTO.get(u, u)}
            if so:
                d["solo"] = [CORTO.get(v, v) for v in so[0][5:].split(",")]
            if w:
                d["detalle"] = w
            Z.append(d)
            continue
        if l[0] == "en":                                                  # por sitio en vez de por número
            xy = [a for a in l[1:] if "," in a]
            l = l[1 + len(xy):]
            u, w = CORTO[l[0]], " ".join(l[1:]) or None
            quien = []
            for a in xy:
                i = T.query(Point(*[float(v) for v in a.split(",")]), predicate="within")
                if len(i):
                    quien.append(int(i[0]))
                else:
                    print("   ", a, "no cae en ningún trozo")
        else:
            u, w = CORTO.get(l[1], l[1]), " ".join(l[2:]) or None
            quien = [int(n) for n in l[0].split(",")]
        for i in quien:
            if q["k"][i] == ("tierra", "camino") and G[i].area > 20000:         # la red de caminos es una pieza sola: un punto la cambiaría entera
                print("    ", i, "es la red de caminos (%d m2): no se apunta" % G[i].area)
                continue
            n = "%d (%.0f,%.0f)" % (i, G[i].representative_point().x, G[i].representative_point().y)
            p = shapely.point_on_surface(G[i])
            d = {"x": round(p.x, 1), "y": round(p.y, 1), "uso": u, "era": q["k"][i][0], "m2": round(G[i].area)}
            if w:
                d["detalle"] = w
            P.append(d)
            print(n, q["k"][i], "%d m2" % G[i].area, "->", u, w or "")
    M = json.load(open(MANO, encoding="utf-8")) if os.path.exists(MANO) else {"tandas": []}
    M["tandas"].append({"puntos": P, "poligonos": Z})
    c.guarda_json(MANO, M, indent=1)
    print("tanda", len(M["tandas"]), ":", len(P), "puntos,", len(Z), "polígonos")
