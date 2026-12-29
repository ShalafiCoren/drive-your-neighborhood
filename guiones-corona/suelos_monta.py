# -*- coding: utf-8 -*-
"""Pone uso a cada cara, funde, simplifica y escribe datos\\corona\\suelos\\<i>_<j>.json.
Uso: python -I suelos_monta.py CORONAS [--sinescribir] [--pinta]     CORONAS = 1 | 0,1,2,3"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from suelos_comun import *
from suelos_rasgos import lee_caras, por_zona, raster
import json
import time
import coronas as Q
from collections import Counter, defaultdict
from shapely.strtree import STRtree

T0 = time.time()
ESCRIBE = {"vertedero": "tierra", "corral": "tierra", "marisma": "matorral", "aparcamiento": "urbano", "labor": "barbecho", "camino": "tierra"}


def dice_color(r, i, osm=None):
    """Uso de un trozo de campo por su color (primera versión, con reglas)."""
    v = {k: float(x[i]) for k, x in r.items()}
    if v["n"] < 6:
        return None
    if v["plast"] > .5 or (osm == "invernadero" and (v["claro"] > .45 or (v["L"] > 52 and abs(v["b"]) < 5))):
        return "invernadero"
    if osm == "cultivo_arbolado" and (v["verde"] > .08 or v["hp"] > 7):
        return "cultivo_arbolado"
    if v["arbol"] > .22 and v["hp"] > 6.5:
        return "cultivo_arbolado"
    if v["verde"] > .33:
        return "cultivo"
    if v["L"] > 50 and v["b"] > 6 and v["hp"] < 9:
        return "barbecho"
    if v["L"] > 60:
        return "barbecho"
    return "matorral"


def etiqueta(F, D):
    """uso y detalle de cada cara (None = mar)."""
    n = len(F)
    ar = shapely.area(F)
    uso, det = [None] * n, [None] * n
    campo = []                                                             # lo que decide el color, por parcela y por lo que dice OSM
    for i, d in enumerate(D):
        if d.get("mar"):
            continue
        us = d.get("usos") or []
        q, u, w = us[0] if us else (99, None, None)
        cl = d.get("clase")
        if u in ("pista", "base_aerea", "salina", "playa", "golf", "deportivo", "cementerio", "camping", "parque", "balsa"):
            uso[i], det[i] = u, w
            if u == "balsa" and any(z[1] in ("salina",) for z in us):
                uso[i], det[i] = "salina", None
            continue
        if u in ("marisma", "matorral", "pinar", "tierra"):
            uso[i], det[i] = u, w
            continue
        if u == "aparcamiento":
            uso[i], det[i] = "urbano", "aparcamiento"
            continue
        if cl == "via":
            uso[i], det[i] = "tierra", "camino"
            continue
        if d.get("pueblo") and cl != "rustica" and cl != "vacia":
            uso[i], det[i] = ("industrial", None) if u == "industrial" else ("urbano", None)
            continue
        if u == "industrial" and cl != "rustica":
            uso[i] = "industrial"
            continue
        campo.append(i)
    gr = defaultdict(list)
    for i in campo:
        d = D[i]
        u = (d.get("usos") or [(99, None, None)])[0][1]
        gr[(d.get("ref") or ("suelta", i), u if u in ("invernadero", "cultivo_arbolado", "solar", "industrial", "urbano", "vertedero", "corral") else "labor")].append(i)
    ks = list(gr)
    ids = raster([unary_union([F[i] for i in gr[k]]) for k in ks], dentro=1.5)
    r = por_zona(ids, len(ks), foto2())
    for z, k in enumerate(ks):
        u = dice_color(r, z + 1, k[1])
        for i in gr[k]:
            cl = D[i].get("clase")
            v, w = u, None
            if cl == "vacia" or (cl is None and k[1] == "solar") or k[1] == "solar":
                v = {"cultivo_arbolado": "cultivo_arbolado", "invernadero": "urbano", "cultivo": "solar", None: "solar"}.get(u, "solar")
                if v == "cultivo_arbolado" and cl == "vacia":
                    v, w = "solar", "con arbolado"
            elif cl is None and k[1] in ("urbano",):
                v = "urbano"
            elif cl is None and D[i].get("pueblo"):
                v = "urbano"
            elif k[1] == "industrial":
                v = "industrial"
            elif cl is None and ar[i] < 4000 and u in (None, "matorral", "barbecho", "invernadero", "cultivo"):
                v, w = "tierra", "borde"
            uso[i], det[i] = v or "tierra", w
    # la franja suelta entre la playa y el agua es playa
    mar = Q.mar()
    pl = unary_union([f for f, u in zip(F, uso) if u == "playa"]).buffer(6)
    for i in campo:
        if D[i].get("clase") is None and not D[i].get("usos") and ar[i] < 25000 and F[i].distance(mar) < 1 and (F[i].intersects(pl) or uso[i] in ("cultivo", "cultivo_arbolado", "invernadero")):
            uso[i], det[i] = "playa", None
    return uso, det


def absorbe(F, uso, det, menor=40.0, fino=1.2):
    """Las astillas se las queda el vecino con más borde común."""
    ar, pe = shapely.area(F), shapely.length(F)
    vivo = np.array([u is not None for u in uso])
    chica = vivo & ((ar < menor) | (2 * ar / np.maximum(pe, .01) < fino)) & np.array([u not in ("balsa", "pista") or a < 8 for u, a in zip(uso, ar)])
    T = STRtree(F)
    orden = np.nonzero(chica)[0][np.argsort(ar[chica])]
    jefe = {}
    a, b = T.query(F[orden], predicate="intersects")
    vec = defaultdict(list)
    for x, y in zip(a, b):
        if orden[x] != y and vivo[y]:
            vec[orden[x]].append(y)
    for vuelta in range(3):
        for i in orden:
            if i in jefe:
                continue
            v = [y for y in vec[i] if not chica[y] or y in jefe]
            if not v:
                continue
            l = shapely.length(shapely.intersection(shapely.boundary(F[i]), shapely.boundary(F[v])))
            if l.max() > .05:
                jefe[i] = v[int(l.argmax())]
    for i in orden:
        k, z = i, 0
        while k in jefe and z < 30:
            k, z = jefe[k], z + 1
        if k != i:
            uso[i], det[i] = uso[k], det[k]
    return uso, det


def funde(F, uso, det):
    g = defaultdict(list)
    for f, u, w in zip(F, uso, det):
        if u is not None:
            g[(ESCRIBE.get(u, u), "aparcamiento" if u == "aparcamiento" else {"marisma": "saladar", "vertedero": None, "corral": "corral", "labor": None}.get(u, w))].append(f)
    k, G = [], []
    for z, l in g.items():
        for p in partes(shapely.union_all(l, grid_size=.05)):
            k.append(z), G.append(p)
    G = np.array(G, object)
    return k, G


def limpia(k, G, tol=.5):
    S = shapely.coverage_simplify(G, tol)
    return S


def escribe(k, S, teselas, callado=False):
    T = STRtree(S)
    n = tot = 0
    for t in teselas:
        q = Q.cuadro(*t)
        sale = []
        for i in T.query(q, predicate="intersects"):
            for p in partes(S[i].intersection(q)):
                if p.area < 1.5:
                    continue
                p = shapely.set_precision(p, .1)
                for h in partes(p):
                    if h.area < 1.5:
                        continue
                    h = shapely.orient_polygons(h)
                    d = {"poligono": [[[round(x, 1), round(y, 1)] for x, y in a.coords[:-1]] for a in [h.exterior, *h.interiors]], "uso": k[i][0]}
                    if k[i][1]:
                        d["detalle"] = k[i][1]
                    sale.append(d)
        sale.sort(key=lambda d: (d["uso"], d["poligono"][0][0]))
        c.guarda_json(os.path.join(SAL, "suelos", c.nombre(*t) + ".json"), sale, separators=(",", ":"))
        n += 1
        tot += len(sale)
    if not callado:
        print("escritas %d teselas, %d trozos" % (n, tot))


if __name__ == "__main__":
    F, D = lee_caras()
    zs = [int(v) for v in sys.argv[1].split(",")]
    te = [t for z in zs for t in (sorted(Q.CENTRO) if z == 0 else Q.teselas(z))]
    zona = unary_union([Q.cuadro(*t, m=30) for t in te])
    shapely.prepare(zona)
    ok = shapely.intersects(zona, F)
    F, D = F[ok], [d for d, v in zip(D, ok) if v]
    print(len(F), "caras; %.0f s" % (time.time() - T0), flush=True)
    uso, det = etiqueta(F, D)
    print("etiquetas; %.0f s" % (time.time() - T0), flush=True)
    uso, det = absorbe(F, uso, det)
    k, G = funde(F, uso, det)
    S = limpia(k, G)
    print("fundido:", len(G), "trozos, vértices", int(shapely.get_num_coordinates(G).sum()), "->", int(shapely.get_num_coordinates(S).sum()), "; %.0f s" % (time.time() - T0), flush=True)
    a = Counter()
    for z, g in zip(k, S):
        a[z[0]] += g.intersection(zona).area / 1e4
    print("hectáreas", [(u, round(v, 1)) for u, v in a.most_common()])
    if "--sinescribir" not in sys.argv:
        escribe(k, S, te)
    if "--pinta" in sys.argv:
        b = [int(v) for v in zona.bounds]
        im = pinta([(z[0], g) for z, g in zip(k, S)], b[0], b[1], b[2], b[3], (b[2] - b[0]) / 1600, .4)
        print(guarda_img("v1_%s.jpg" % sys.argv[1].replace(",", ""), leyenda(im, [u for u, _ in a.most_common()])))
    print("%.0f s" % (time.time() - T0))
