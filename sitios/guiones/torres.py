# -*- coding: utf-8 -*-
"""Las torres del paseo, en su versión de lejos (menos de 800 triángulos, para el mundo de fuera): el cuerpo con las terrazas comidas y sus bandas, piso a piso.

    corre.py torres.py [1 2 3 …] [foto]
Todo sale de la ficha: las terrazas se comen del cuerpo donde la cara dice que el cristal va metido; cada losa, banda o raya es su canto y su panza.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from obra import *  # noqa: E402,F403

baja()
A = pedido()
CUALES = [int(a) for a in A if a.isdigit()] or [1, 2, 3, 4, 5, 6]
SIN = {"separador", "sombra", "lamas_finas"}


def torre(i, tope=790):
    p = Pieza("torre_ribera_%d" % i, ficha("torre_ribera_%d" % i)["sitio"])
    o = Obra(p)
    f, L, piso = p.f, p.lejos, p.f["bloque"].get("piso") or 2.8
    caras = [(Plano(*c["linea"]), c.get("piezas") or []) for c in f.get("caras") or []]
    # 1. lo que las terrazas se comen del cuerpo
    huecos = []
    for C, l in caras:
        d = [q["d"] if not isinstance(q["d"], (list, tuple)) else q["d"][0] for q in l if q["que"] == "hueco" and q.get("tipo") in ("puerta", "cristalera")]
        d = [v for v in d if v > .8]
        s = [q for q in l if q["que"] == "cuerpo" and q["d"][1] >= .8 and q["x"][1] - q["x"][0] > 1.2 and q["z"][1] - q["z"][0] < 1.2]
        if d and s:
            D = max(d)
            x0, x1 = max(-.05, min(q["x"][0] for q in s)), min(C.L + .05, max(q["x"][1] for q in s))
            huecos.append((Polygon([C.p(x0, 0, -.05)[:2], C.p(x1, 0, -.05)[:2], C.p(x1, 0, D)[:2], C.p(x0, 0, D)[:2]]), min(q["z"][0] for q in s), max(q["z"][1] for q in s)))
    # 2. los cuerpos
    ven = [(C, q) for C, l in caras for q in l if q["que"] == "hueco" and q.get("tipo") == "ventana"]
    for v in f["volumenes"]:
        if v["que"] != "prisma":
            continue
        g = Polygon(v["poligono"]).buffer(0)
        z0, z1 = v["z"]
        if z1 - z0 < 1.2 and g.area < 90 or g.area < 1.2:
            continue
        col, mat = o.c(v["color"]), o.mat(v["color"], v.get("acabado"))
        alto = z1 - z0 > 9
        come = unary_union([h for h, a, b in huecos if a < z1 and b > z0]) if alto else None
        r = g.difference(come) if come is not None and not come.is_empty else g
        for q in poligonos(r, .8):
            q = q.simplify(.12)
            P = antihorario(anillo(q.exterior))
            n = max(1, int(round((z1 - z0) / piso)))
            for k in range(len(P)):
                m = Plano(P[k], P[(k + 1) % len(P)])
                if m.L < .1:
                    continue
                dentro = come is not None and come.buffer(.08).contains(Point(*(m.a + m.t * m.L / 2)))
                nv = sum(1 for C, w in ven if C.t @ m.t > .985 and abs(-(m.a - C.a) @ C.n) < .6 and -.3 < (w["x"][0] + w["x"][1]) / 2 - (m.a - C.a) @ C.t < m.L + .3 and z0 < w["z"][0] < z1) if alto else 0
                ex = n if (nv >= 4 or dentro) and alto else 0
                b = z0 - (.6 if z0 < .1 else 0)
                e = 3.05 / piso
                L.quad(m.p(0, b), m.p(m.L, b), m.p(m.L, z1), m.p(0, z1), tono(col, .72) if dentro else col, mat if mat in (LADRILLO, APLACADO, PIEDRA) and not ex else ENLUCIDO,
                       uv=[(0, (b - z0) * e if ex else b), (m.L, (b - z0) * e if ex else b), (m.L, (z1 - z0) * e if ex else z1), (0, (z1 - z0) * e if ex else z1)], ex=ex)
            L.poli([(*w, z1) for w in P], o.c(v.get("techo"), "#cfc6b8"), AZOTEA, (0, 0, 1))
    te = f["bloque"].get("terrazas") or {}
    panza = te.get("panza") if isinstance(te, dict) else None
    panza = o.c(panza) if panza else None
    # 3. las bandas: canto y, si vuela o se mete, panza
    B = []
    for C, l in caras:
        for q in l:
            if q["que"] != "cuerpo" or q["color"] in SIN:
                continue
            (x0, x1), (z0, z1), (d0, d1) = q["x"], q["z"], sorted(q["d"])
            a = (x1 - x0) * (z1 - z0)
            if d0 == d1 == 0 or a < .09:
                continue
            losa = d1 - d0 > .5 and z1 - z0 < 1.3
            B.append((a * (2.2 if losa else 1.), C, q, losa, d0, d1))
    B.sort(key=lambda b: -b[0])
    for _, C, q, losa, d0, d1 in B:
        t = L.tris() if callable(L.tris) else L.tris
        if t > tope - 4:
            break
        (x0, x1), (z0, z1) = q["x"], q["z"]
        d = d0 if d0 < -.05 or losa else d0 - .06 if d0 > .8 else -.06
        col = o.c(q["color"])
        L.quad(C.p(x0, z0, d), C.p(x1, z0, d), C.p(x1, z1, d), C.p(x0, z1, d), col, ENLUCIDO)
        if losa:
            L.quad(C.p(x0, z0, d1), C.p(x1, z0, d1), C.p(x1, z0, d), C.p(x0, z0, d), panza or o.c("panza", col), ENLUCIDO)
    o.choques()
    if f.get("sustituye"):
        p.sustituye = list(f.get("fincas") or [])
    p.guarda(sombra=False)
    if "foto" in A:
        p.escena(cual=("lejos",))
        for k, v in enumerate(f["vistas"][:2]):
            p.foto(os.path.join(SITIOS, "mirar", "torre%d_%d.jpg" % (i, k)), v["desde"], v["rumbo"], abs(v["cabeceo"]), v["campo"], v["ojo"], tam=(760, 760))


for i in CUALES:
    torre(i)
