# -*- coding: utf-8 -*-
"""Las casas con el formato del contrato: sus partes, su alto, su tejado y qué es cada pared (calle, patio o medianera). Lo usan escribe.py (el centro) y corona_casas.py.

    monta(s, HL, calle_, caja, teselas) -> {(i, j): [edificio…]}     HL: alto y tejado de cada trozo; calle_: calzadas y aceras juntas"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import calles as K
import numpy as np
import shapely
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient
from shapely.strtree import STRtree

r2 = lambda v: round(float(v), 2)


def monta(s, HL, calle_, caja, teselas, color=None):
    from calles_teselas import anillos
    todas = []
    for ref, e in s["edificios"].items():
        if e["g"].intersects(caja):
            for p in s["partes"].get(ref, []):
                if p["plantas"] > 0:
                    h = HL.get(p["id"], {})
                    if h.get("piezas"):                      # un trozo que no cabe en un solo tejado, ya partido
                        for q in h["piezas"]:
                            for g in K.partes(Polygon(q["poligono"]).buffer(0)):
                                if g.area > 1:
                                    todas.append((ref, p, orient(g, 1.0), q))
                        continue
                    for g in K.partes(p["g"]):
                        if g.area > 1:
                            todas.append((ref, p, orient(g.simplify(.03), 1.0), h))
    arbol = STRtree([t[2] for t in todas])
    # alturas imposibles: un pino encima de una caseta, o una casa que en 2017 no estaba (el láser da el suelo). Ahí el alto sale de las plantas
    alt = np.array([t[3].get("alero") or 0 for t in todas])
    raras = [n for n, (_, p, g, h) in enumerate(todas) if alt[n] and ((alt[n] > 3 * p["plantas"] + 4.5 and g.area < 26) or alt[n] < (1.5 * p["plantas"] if p["plantas"] > 1 else 1.6))]
    fuera_ = set(raras)
    for n in raras:
        if alt[n] > 3 * todas[n][1]["plantas"] and any(q != n and q not in fuera_ and alt[q] > alt[n] - 1.5 for q in arbol.query(todas[n][2], predicate="dwithin", distance=.3)):
            fuera_.discard(n)                                # va pegada a otra igual de alta: es la misma casa
    for n in fuera_:
        todas[n] = (*todas[n][:3], {})
    print("alturas imposibles, a las plantas:", len(fuera_), "de", int((alt > 0).sum()), flush=True)
    gordas = np.array([t[2].buffer(.12) for t in todas], dtype=object)
    alto = lambda n: 0.35 + 3.0 * n
    H = np.array([t[3].get("alero") or alto(t[1]["plantas"]) for t in todas])
    # todos los lados de todas las casas a la vez
    LA, LB, de = [], [], []
    for n, (_, _, g, _) in enumerate(todas):
        q = np.asarray(g.exterior.coords)[:, :2]
        LA.append(q[:-1]), LB.append(q[1:]), de.append(np.full(len(q) - 1, n))
    LA, LB, de = np.concatenate(LA), np.concatenate(LB), np.concatenate(de)
    lados = shapely.linestrings(np.stack([LA, LB], 1))
    largo = shapely.length(lados)
    i_, j_ = STRtree(gordas).query(lados, predicate="intersects")
    z = j_ != de[i_]
    i_, j_ = i_[z], j_[z]
    pega = shapely.length(shapely.intersection(lados[i_], gordas[j_]))
    cubre, tapa = np.zeros(len(lados)), np.zeros(len(lados))
    np.add.at(cubre, i_, pega)
    m_ = pega > .25 * largo[i_]
    np.maximum.at(tapa, i_[m_], H[j_[m_]])
    dirv = (LB - LA) / np.maximum(largo, 1e-6)[:, None]
    fuera = np.stack([dirv[:, 1], -dirv[:, 0]], 1)
    medio = (LA + LB) / 2
    aCalle, _ = K.Rayos([calle_]).tira(medio, fuera, 15, desde=.15)
    aCasa, _ = K.Rayos([t[2] for t in todas]).tira(medio, fuera, 15, desde=.2)
    print("lados de casa", len(lados), flush=True)
    dirs = {}
    for d in s["direcciones"]:
        dirs.setdefault(d["id"].split(".")[-1], []).append(d)
    por = {}
    for n, (ref, p, g, _) in enumerate(todas):
        por.setdefault(ref, []).append(n)
    donde = np.searchsorted(de, np.arange(len(todas)))
    cuenta = {}
    for ref, ns in por.items():
        e = s["edificios"][ref]
        ct = e["g"].centroid
        i, j = c.tesela(ct.x, ct.y)
        if (i, j) not in teselas:
            continue
        dd = dirs.get(ref, [])
        f, pt = [], []
        for a, n in enumerate(ns):
            _, p, g, hl = todas[n]
            # sin láser (posterior a 2017 o sin puntos): el alto es por plantas y manda la ficha. Un «plano» que no lo es (error grande) queda sin tipo
            tj = hl.get("tejado")
            tj = None if tj == "plano" and hl.get("error", 0) > .33 else tj
            x = {"poligono": anillos(g), "plantas": p["plantas"], "alto": r2(H[n]), "cumbrera": hl.get("cumbrera") if tj != "plano" else r2(H[n]), "tejado": tj, "laser": "alero" in hl}
            if hl.get("caida") is not None and tj:
                x["caida"] = hl["caida"]
            if hl.get("planos") and tj:
                x["planos"] = hl["planos"]
            if hl.get("supuesto"):                           # el tejado sale del color y de la forma, no de medirlo
                x["laser"], x["supuesto"] = False, True
            if color and color.get(p["id"]):
                x["color_techo"] = color[p["id"]]
            pt.append(x)
            for k in range(len(g.exterior.coords) - 1):
                w = donde[n] + k
                x = {"parte": a, "lado": k, "tipo": "patio"}
                if cubre[w] > .5 * largo[w]:
                    x["tipo"], x["tapado"] = "medianera", r2(tapa[w])
                elif largo[w] > .8 and aCalle[w] < min(aCasa[w], 14):
                    x["tipo"] = "calle"
                    if aCalle[w] > .6:
                        x["retiro"] = r2(aCalle[w])
                    if dd:
                        z = min(dd, key=lambda d: (d["x"] - medio[w][0]) ** 2 + (d["y"] - medio[w][1]) ** 2)
                        x["calle"], x["numero"] = z["calle"], z["num"]
                f.append(x)
        cuenta.setdefault((i, j), []).append({"id": ref, "uso": (e["uso"] or "").split("_", 1)[-1] or None, "ano": e["ano"], "suelo": 0, "partes": pt, "color_pared": None,
                                              "color_techo": max(pt, key=lambda q: Polygon(q["poligono"][0]).area).get("color_techo") if color and pt else None, "fachadas": f})
    return cuenta
