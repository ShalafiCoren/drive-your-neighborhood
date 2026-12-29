# -*- coding: utf-8 -*-
"""Paseo por las calles: una parada cada pocos metros, y en cada una a que lados hay casas que mirar.

Uso: paradas.py SALIDA.json [--paso 16] [calle1 calle2 ...]
Sale una lista de paradas en orden de paseo: {"n", "calle", "x", "y", "rumbo" (de la calle), "lados": ["d","i"]}

Orden del barrio: de oeste a este, calle a calle y cada una entera, todas con el mismo paso. Nadie que vea las peticiones puede
deducir que casa interesa. La zona es un rectangulo con calles enteras, no un circulo alrededor de un punto.
"""
import argparse
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "guiones"))
import comun as c
import red
from shapely.geometry import LineString, Point, box
from shapely.ops import linemerge
from shapely.strtree import STRtree
from vistas_de import llano

ZONA = box(-160, -800, 700, 60)            # metros locales: del pinar del oeste a las Islas, con las calles enteras


def corto(nombre):
    t = llano(nombre)
    for q in ("calle ", "avenida ", "islas ", "isla ", "ronda ", "del ", "de ", "la ", "los ", " "):
        t = t.replace(q, "")
    return re.sub(r"[^a-z0-9]", "", t)[:10] or "sinnombre"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("salida")
    ap.add_argument("--paso", type=float, default=16)
    ap.add_argument("calles", nargs="*")
    a = ap.parse_args()
    b = json.load(open(os.path.join(red.RAIZ, "base.json"), encoding="utf-8"))
    r = json.load(open(os.path.join(c.DATOS, "red.json"), encoding="utf-8"))
    # Los frentes con casa que dan de cara a una calle
    fr = []
    for k, v in b.items():
        if not v["ocupa"]:
            continue
        for f in v["frentes"]:
            if f["da"] and f["largo"] >= 2:
                fr.append((LineString(f["linea"]), f, k))
    arbol = STRtree([l for l, _, _ in fr])
    por = {}
    for t in r["tramos"]:
        l = LineString(t["linea"])
        if not l.intersects(ZONA) or t.get("tipo") in ("footway", "path", "cycleway", "steps", "pedestrian"):
            continue
        por.setdefault(t.get("nombre") or "sin nombre", []).append(l)
    sal, puestas = [], []
    # De oeste a este por el centro de cada calle; las que no tienen nombre, al final.
    oeste = {k: sum(l.centroid.x * l.length for l in v) / sum(l.length for l in v) for k, v in por.items()}
    for nombre in sorted(por, key=lambda q: (q == "sin nombre", oeste[q])):
        if a.calles and not any(llano(q) in llano(nombre) for q in a.calles):
            continue
        m = linemerge(por[nombre]) if len(por[nombre]) > 1 else por[nombre][0]
        trozos = list(m.geoms) if hasattr(m, "geoms") else [m]
        trozos.sort(key=lambda l: (round(l.centroid.x + l.centroid.y)))
        n = 0
        hechas = []
        for l in trozos:
            k = max(1, round(l.length / a.paso))
            for i in range(k):
                s = l.length * (i + .5) / k
                p = l.interpolate(s)
                if not ZONA.contains(p) or any(p.distance(q) < a.paso * .55 for q in hechas):
                    continue
                q0, q1 = l.interpolate(max(0, s - 2)), l.interpolate(min(l.length, s + 2))
                h = math.degrees(math.atan2(q1.x - q0.x, q1.y - q0.y)) % 360
                ux, uy = math.sin(math.radians(h)), math.cos(math.radians(h))
                lados, casas = set(), set()
                for j in arbol.query(p.buffer(22)):
                    g, f, ref = fr[j]
                    d = g.distance(p)
                    if d > 19:
                        continue
                    (x0, y0), (x1, y1) = f["linea"]
                    L = math.dist(*f["linea"])
                    nx, ny = (y1 - y0) / L, -(x1 - x0) / L               # hacia fuera de la finca
                    q = g.interpolate(g.project(p))
                    vx, vy = p.x - q.x, p.y - q.y
                    if nx * vx + ny * vy < .55 * math.hypot(vx, vy):      # la parada no esta delante del frente
                        continue
                    if abs(nx * ux + ny * uy) > .6:                        # frente atravesado a la calle
                        continue
                    lados.add("d" if (q.x - p.x) * uy - (q.y - p.y) * ux > 0 else "i")
                    casas.add(ref)
                if not lados:
                    continue
                cerca = [q for q in puestas if math.dist((q["x"], q["y"]), (p.x, p.y)) < (12 if nombre == "Avenida del Mirador" else 7)]
                if cerca:
                    q = cerca[0]
                    if abs(math.sin(math.radians(q["rumbo"] - h))) < .4:
                        if math.cos(math.radians(q["rumbo"] - h)) < 0:
                            lados = {"d" if z == "i" else "i" for z in lados}
                        q["lados"] = sorted(set(q["lados"]) | lados)
                        q["casas"] = sorted(set(q["casas"]) | casas)
                        continue
                n += 1
                hechas.append(p)
                sal.append({"n": "%s_%03d" % (corto(nombre), n), "calle": nombre, "x": round(p.x, 2), "y": round(p.y, 2),
                            "rumbo": round(h, 1), "lados": sorted(lados), "casas": sorted(casas)})
                puestas.append(sal[-1])
    json.dump(sal, open(a.salida, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    import collections
    print(len(sal), "paradas,", sum(2 * len(q["lados"]) for q in sal), "miradas")
    print(collections.Counter(q["calle"] for q in sal).most_common())
    vis = {k for q in sal for k in q["casas"]}
    con = [k for k, w in b.items() if w["ocupa"]]
    print(len(vis), "de", len(con), "casas. Sin ver:", [k for k in con if k not in vis])


if __name__ == "__main__":
    main()
