# -*- coding: utf-8 -*-
"""De lo medido a las dos capas de la corona: datos\\corona\\arboles y datos\\corona\\plantaciones.

Sitio, ancho y si es pino, palmera o ciprés: la red (arboles_red.py). Color: la copa de arboles_mide.py que cae debajo. Altura: láser de 2016, si no el de 2009, si no lo corriente.
Las plantaciones: arboles_filas.py. Lo que se lee en la foto se lleva al marco del Catastro con el mismo campo que usa la foto del suelo (encaje.Campo): cada árbol cae sobre su copa.
Uso: python -I arboles_escribe.py corona [mira]        con `mira` cuenta y no escribe"""
import collections
import glob
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arboles_ver as V
import arboles_base as B
import comun as c
import coronas as Q
import calles as K
import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.affinity import translate
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree
from especies import azar
from encaje import Campo

SAL = Q.RAIZ
MEDIO = lambda h: K.ANCHO[h] / 2
SIN_ARBOLES = ("cultivo", "invernadero", "balsa", "pista", "salina", "agua")            # dentro no hay árboles sueltos; en la linde (4 m), sí
MANO = os.path.join(V.HECHO, "a_mano.json")                                             # lo corregido mirando: {"quita": [[x, y, radio]…], "pon": [[x, y, alto, copa, especie]…], "especie": [[x, y, radio, especie]…]} en el mapa


def partes(g):
    if g.is_empty:
        return []
    return [g] if g.geom_type == "Polygon" else [q for q in getattr(g, "geoms", []) if q.geom_type == "Polygon"]


def poligono(p):
    g = Polygon(p[0], p[1:])
    return g if g.is_valid else g.buffer(0)


def en(geos, P):
    """Para cada punto, el índice de un polígono que lo tiene dentro (o -1)."""
    r = np.full(len(P), -1)
    if len(geos):
        i, j = STRtree(geos).query(P, predicate="intersects")
        r[i] = j
    return r


def lee_copas(k):
    """Las copas medidas por color, con las de las teselas de al lado."""
    T, ya = [], set()
    for i, j in Q.teselas(k):
        for q in [(i + a, j + b) for a in (-1, 0, 1) for b in (-1, 0, 1)]:
            f = os.path.join(V.HECHO, c.nombre(*q) + ".json")
            if q not in ya and os.path.exists(f):
                T += c.lee_json(f)
            ya.add(q)
    return T


def lee_red(k):
    T = []
    TS = set(Q.teselas(k))
    for f in glob.glob(os.path.join(V.HECHO, "red_[0-9]*_[0-9]*.json")):
        for x, y, R, p, pi, pa, ci in c.lee_json(f):
            T.append(dict(x=x, y=y, R=R, p=p, pino=pi, palma=pa, cipres=ci))
    x, y = Campo().inv([t["x"] for t in T], [t["y"] for t in T])
    S = []
    for t, a, z in zip(T, x, y):
        if c.tesela(a, z) in TS:
            t["fx"], t["fy"], t["x"], t["y"] = t["x"], t["y"], float(a), float(z)
            S.append(t)
    return S


def lee_campos(k):
    """Los campos de una corona y los de las otras que se metan en ella (una parcela puede ser de dos)."""
    C, ya = [], set()
    for f in sorted(glob.glob(os.path.join(V.HECHO, "campos_[123]_*.json")), key=lambda f: ("campos_%d" % k not in f, f)):
        for q in c.lee_json(f):
            if q["vale"]:
                z = (q["ref"], round(q["origen"][0] / 9), round(q["origen"][1] / 9), round(q["rumbo"] / 4))
                if z not in ya:
                    ya.add(z)
                    C.append(q)
    return C


def lee_capa(k, capa, campo=None, valor=None):
    G = []
    for i, j in Q.teselas(k):
        f = os.path.join(SAL, capa, c.nombre(i, j) + ".json")
        if os.path.exists(f):
            G += [(poligono(p["poligono"]), p) for p in c.lee_json(f) if campo is None or p.get(campo) in valor]
    return G


def calzadas(k, b):
    """Las de datos\\corona si ya están; donde no, el eje con su ancho corriente."""
    G, hay = [], []
    for i, j in Q.teselas(k):
        f = os.path.join(SAL, "calzadas", c.nombre(i, j) + ".json")
        if os.path.exists(f):
            G += [poligono(p["poligono"]) for p in c.lee_json(f)]
            hay.append(Q.cuadro(i, j))
    hay = unary_union(hay) if hay else Polygon()
    shapely.prepare(hay)
    G += [g.buffer(MEDIO(h)) for h, _, g in b["vias"] if h != "track" and not hay.contains(g)]
    return G, not hay.is_empty


def especie_campo(q):
    """Por el color de la copa: el olivo y el almendro son grises; el resto de aquí son limoneros y, menos, naranjos."""
    a, b, s = q["a"], q["b"], q.get("suelo_a")
    if b < 1.2 or (a > -2.6 and b < 3.6):
        return "olivo"
    if a > -1.2:                                                                        # más pardo que verde: almendro. En el juego no lo hay; el olivo es lo que más se le parece
        return "olivo"
    return "limonero" if azar(round(q["origen"][0] / 150), round(q["origen"][1] / 150)) < .74 else "naranjo"


def plantaciones(C, tapa, zona):
    """Los campos, ya en el mapa y sin casas, balsas ni calzadas encima. -> lista de dict"""
    CA = Campo()
    TT = STRtree(tapa)
    shapely.prepare(zona)
    F, puestos = [], []
    for q in sorted(C, key=lambda q: -q["area"]):
        x, y = q["origen"]
        dx, dy = [float(z) for z in CA(x, y)]
        g = unary_union([poligono(p) for p in q["poligonos"]]) if q["poligonos"] else Polygon()
        g = translate(g, -dx, -dy)
        if g.is_empty or not zona.intersects(g):
            continue
        i = TT.query(g, predicate="intersects")
        if len(i):
            g = g.difference(unary_union([tapa[z] for z in i]).buffer(.6)).buffer(-1).buffer(1)
        for z in puestos:                                                                # dos lecturas de un mismo sitio: manda la primera
            if z.intersects(g):
                g = g.difference(z.buffer(.3))
        g = unary_union([z for z in partes(g) if z.area > 180]).simplify(.4)
        if g.is_empty:
            continue
        puestos.append(g)
        paso = q["arboles"] or float(np.clip(round(q["filas"] * .62 * 2) / 2, 2.5, 4.))
        copa = float(np.clip(q["copa"], .9, 1.02 * q["filas"]))
        alto = float(np.clip(.62 * copa + .75, 1.2, 5.))
        F.append(dict(g=g, q=q, especie=especie_campo(q), paso=paso, copa=copa, alto=alto, llena=float(np.clip(q["llena"], .3, 1.)), origen=(x - dx, y - dy)))
    return F


if __name__ == "__main__":
    k = int(sys.argv[1])
    b = B.lee(k)
    T, C, col = lee_red(k), lee_campos(k), lee_copas(k)
    TS = Q.teselas(k)
    P = shapely.points([(t["x"], t["y"]) for t in T])
    V.alturas([t for t in T if t.update(mx=t["x"], my=t["y"], x=t["fx"], y=t["fy"]) is None])
    for t in T:
        t["x"], t["y"] = t["mx"], t["my"]
    D, I = cKDTree(np.array([(t["x"], t["y"]) for t in col])).query([(t["fx"], t["fy"]) for t in T])
    for t, d, i in zip(T, D, I):
        q = col[i] if d < max(1.3, .8 * t["R"]) else None
        t["a"], t["b"], t["mancha"] = (q["a"], q["b"], q["area"]) if q else (None, None, 0)
    asfalto, medidas = calzadas(k, b)
    print(len(T), "de la red |", len(C), "campos | calzadas:", len(asfalto), "medidas" if medidas else "por el eje", flush=True)
    campos = plantaciones(C, b["casas"] + b["agua"] + b["invernaderos"] + asfalto, b["zona"])

    # ---------------------------------------------------------------- lo que está en una plantación no se repite
    dentro = np.zeros(len(T), bool)
    if campos:
        i, j = STRtree([f["g"].buffer(2.2) for f in campos]).query(P, predicate="intersects")
        for a, z in zip(i, j):
            f = campos[z]
            if 2 * T[a]["R"] < 1.5 * f["copa"] + .8 or f["g"].buffer(-.5).contains(P[a]):
                dentro[a] = True

    # ---------------------------------------------------------------- los árboles sueltos
    casas = b["casas"]
    en_casa = np.zeros(len(T))
    i, j = STRtree(casas).query(P, predicate="intersects")
    if len(i):
        en_casa[i] = shapely.distance(P[i], shapely.boundary(np.array(casas, dtype=object)[j]))
    fuera = shapely.intersects(Q.mar(), P)
    for G in (b["agua"], b["invernaderos"], b["pistas"]):
        fuera |= en(G, P) >= 0
    # el uso del suelo: en un cultivo, un invernadero o una balsa no hay árboles sueltos, salvo en la linde
    S = lee_capa(k, "suelos")
    uso = np.array(["?"] * len(T), dtype=object)
    i, j = STRtree([g for g, _ in S]).query(P, predicate="intersects")
    for a, z in zip(i, j):
        uso[a] = S[z][1]["uso"]
    sin = unary_union([g.buffer(.06, join_style=2) for g, p in S if p["uso"] in SIN_ARBOLES])
    llano = np.zeros(len(T), bool)
    i = np.nonzero(np.isin(uso, SIN_ARBOLES))[0]
    if len(i):
        llano[i] = shapely.distance(P[i], sin.boundary) > 4
    refs = list(b["parcelas"])
    n_parc = en([b["parcelas"][r] for r in refs], P)
    rust = np.array([n >= 0 and len(refs[n]) == 14 and refs[n][5].isalpha() for n in n_parc])
    TA = STRtree(asfalto)
    pisa = collections.defaultdict(list)
    for a, z in zip(*TA.query(P, predicate="dwithin", distance=.35)):
        pisa[a].append(z)
    cerca = np.full(len(T), 99.)
    (i, _), d = STRtree([g for _, _, g in b["vias"]]).query_nearest(P, max_distance=14, return_distance=True, all_matches=False)
    cerca[i] = d
    sale = collections.defaultdict(list)
    cuenta = collections.Counter()
    mano = c.lee_json(MANO) if os.path.exists(MANO) else {}
    quita = cKDTree(np.array([q[:2] for q in mano["quita"]])) if mano.get("quita") else None
    cambia = mano.get("especie") or []
    for n, t in enumerate(T):
        h = t["h16"] or t["h09"]
        R, p = t["R"], t["p"]
        px, py = t["x"], t["y"]
        if dentro[n]:
            cuenta["en plantación"] += 1
            continue
        if fuera[n]:
            cuenta["agua, invernadero o pista"] += 1
            continue
        if llano[n]:
            cuenta["dentro de un cultivo, invernadero, balsa o pista"] += 1
            continue
        lim = .30 if uso[n] in ("urbano", "parque", "solar", "industrial", "camping", "pinar", "deportivo", "cementerio", "cultivo_arbolado", "golf") else .38
        if h and h > 1.6:
            lim -= .08
        if p < lim:
            cuenta["poco seguro"] += 1
            continue
        if en_casa[n] > .9 and not (h and h > 5):
            cuenta["encima de una casa"] += 1
            continue
        if quita is not None and any(math.hypot(px - mano["quita"][q][0], py - mano["quita"][q][1]) < mano["quita"][q][2] for q in quita.query_ball_point((px, py), 60)):
            cuenta["quitado a mano"] += 1
            continue
        copa = 2 * R
        a, z_b = t["a"] if t["a"] is not None else -3., t["b"] if t["b"] is not None else 3.
        z, z2 = azar(t["fx"], t["fy"]), azar(t["fx"], t["fy"], 1)
        if n in pisa:                                                       # el tronco no va en la calzada: a la orilla más cercana, o fuera
            g = unary_union([asfalto[q] for q in pisa[n]])
            e = g.boundary
            q = e.interpolate(e.project(P[n]))
            d = q.distance(P[n])
            if g.contains(P[n]):
                if d > min(2.2, .75 * R + .4):
                    cuenta["en la calzada"] += 1
                    continue
                f = (d + .5) / max(d, .05)
                px, py = (px + (q.x - px) * f, py + (q.y - py) * f) if d > .05 else (px, py)
        calle = n_parc[n] < 0 and cerca[n] < 13
        # qué es
        if t["palma"] > .45:
            if h and h > 8 and copa < .5 * h or copa < 3.6 and (h or 0) > 6:
                e = "washingtonia"
            else:
                e = "canaria" if copa > 6.2 or (copa > 5 and a < -2.8) else "datilera" if copa > 3.4 or h else "cica" if copa < 2.4 else "datilera"
        elif t["cipres"] > .5:
            e = "cipres"
        elif t["pino"] > .5 and (copa > 3.6 or (h or 0) > 5):
            e = "pino"
        elif h and h > 9 and copa < .36 * h:
            e = "washingtonia"
        elif calle and copa < 5:
            e = "ficus"
        elif (rust[n] or uso[n] == "cultivo_arbolado") and copa < 6.5:
            e = "olivo" if z_b < 1.8 or a > -2. else "limonero" if azar(round(px / 40), round(py / 40)) < .7 else "naranjo"
        elif copa > 4.6:
            e = "pimentero" if z_b > 3.2 else "olivo" if a > -2.2 and z < .6 else "ficus"
        elif copa > 2.4:
            e = "olivo" if a > -2.1 and z_b < 2.5 else "limonero" if z_b > 4 and z < .7 else "naranjo" if z < .5 else "ficus" if z < .65 else "limonero" if z < .8 else "pimentero"
        else:
            e = "adelfa" if z < .3 else "seto_hoja" if z < .5 else "naranjo" if z < .75 else "ficus" if z < .9 else "cica"
        for q in cambia:
            if math.hypot(px - q[0], py - q[1]) < q[2]:
                e = q[3]
        # la altura
        if e in ("washingtonia", "cipres"):
            alto = h if h and h > 3 else 7 + 4 * z2 if e == "washingtonia" else 1.8 * copa + 2.5
            copa = min(copa, 3.8 if e == "washingtonia" else 2.4)
        elif e in ("datilera", "canaria"):
            alto = max(h, .75 * copa, 3.) if h else 3.2 + .5 * copa * (.5 + z2 * .7)
        else:
            copa = min(copa, 11.)
            alto = .8 * copa + .7 + .5 * z2 if not h else max(h, .55 * copa + .5)
            if h and h > 2.4 * copa + 2:
                alto = 1.3 * copa + 1
        if e in ("adelfa", "seto_hoja", "bola", "cica"):
            alto = min(alto, 3.2 if e == "adelfa" else 2.4)
        i, j = c.tesela(px, py)
        sale[i, j].append([round(px, 1), round(py, 1), round(float(alto), 1), round(float(copa), 1), e])
        cuenta["ESPECIE " + e] += 1
    for q in mano.get("pon") or []:
        if c.tesela(q[0], q[1]) in set(TS):
            sale[c.tesela(q[0], q[1])].append(q)
            cuenta["puesto a mano"] += 1

    na = np_ = 0
    cu = collections.Counter()
    for i, j in TS:
        L = sale.get((i, j), [])
        na += len(L)
        M = []
        q = Q.cuadro(i, j)
        for f in campos:
            if f["g"].intersects(q):
                for g in partes(f["g"].intersection(q)):
                    if g.area < 40:
                        continue
                    M.append({"poligono": [[[round(a, 1), round(z, 1)] for a, z in list(h.coords)[:-1]] for h in [g.exterior, *g.interiors]],
                              "especie": f["especie"], "rumbo": round(f["q"]["rumbo"], 1), "entre_filas": round(f["q"]["filas"], 2), "entre_arboles": round(f["paso"], 2),
                              "alto": round(f["alto"], 1), "copa": round(f["copa"], 1), "llena": round(f["llena"], 2), "origen": [round(f["origen"][0], 1), round(f["origen"][1], 1)]})
                    cu[f["especie"]] += g.area / 1e4
        np_ += len(M)
        if "mira" not in sys.argv:
            c.guarda_json(os.path.join(SAL, "arboles", c.nombre(i, j) + ".json"), L, separators=(",", ":"))
            c.guarda_json(os.path.join(SAL, "plantaciones", c.nombre(i, j) + ".json"), M, separators=(",", ":"))
    print("corona", k, "|", len(TS), "teselas |", na, "árboles |", len(campos), "campos en", np_, "trozos |", {e: round(z, 1) for e, z in cu.items()}, "ha")
    for a, z in cuenta.most_common():
        print("   %6d %s" % (z, a))
