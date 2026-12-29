# -*- coding: utf-8 -*-
"""La base aérea, como en cualquier mapa de carreteras: su valla, una llanura y la pista. Quita de datos\\ todo lo de dentro (casas, calles, aceras, rayas, árboles, fincas y
tramos de la red), pinta la foto de liso y deja el contorno en datos\\corona\\base.json. Va siempre lo último, después de rehacer cualquier capa de las coronas.
Uso: python -I base_aerea.py [--mira]          (--mira: solo cuenta lo que queda dentro)"""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import coronas as Q
import cv2
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import linemerge, unary_union
from calles import partes
from calles_teselas import anillos

MUELLES = [(600, -3540, 1000, -3150), (700, -3960, 920, -3760)]    # sus dos muelles, en el mar
Q_SUR = -4990                                                     # donde acaba el mapa
SITIO = os.path.join(c.BAJADO, "limpio", "base_contorno.json")
HOJA = os.path.join(Q.RAIZ, "base.json")
r2 = lambda v: round(float(v), 2)


def contorno():
    """El contorno sale de los usos del suelo la primera vez, y se guarda: luego ya no depende de ellos."""
    if os.path.exists(SITIO):
        q = c.lee_json(SITIO)
        return Polygon(q["base"]), unary_union([Polygon(p) for p in q["pista"]])
    S, P = [], []
    for f in os.listdir(os.path.join(Q.RAIZ, "suelos")):
        for q in c.lee_json(os.path.join(Q.RAIZ, "suelos", f)):
            if q["uso"] in ("base_aerea", "pista"):
                g = Polygon(q["poligono"][0], q["poligono"][1:]).buffer(.3)
                S.append(g)
                if q.get("detalle") == "pista":
                    P.append(g)
    b = max(partes(unary_union(S)), key=lambda g: g.area)
    b = Polygon(Polygon(b.exterior).buffer(5).buffer(-5).exterior).simplify(.4)
    p = [g.minimum_rotated_rectangle.intersection(b) for g in partes(unary_union(P).buffer(1).buffer(-1)) if g.area > 5000]
    c.guarda_json(SITIO, {"base": [[r2(x), r2(y)] for x, y in b.exterior.coords[:-1]], "pista": [[[r2(x), r2(y)] for x, y in g.exterior.coords[:-1]] for g in p]})
    return b, unary_union(p)


def sitio(q):
    if isinstance(q, list):
        return Point(q[:2])
    if "partes" in q:
        return Polygon(q["partes"][0]["poligono"][0]).centroid if q["partes"] else None
    if "poligono" in q:
        return Polygon(q["poligono"][0]).representative_point()
    return LineString(q["linea"]).interpolate(.5, normalized=True)


def lee(capa, t):
    f = os.path.join(Q.RAIZ, capa, c.nombre(*t) + ".json")
    return f, (c.lee_json(f) if os.path.exists(f) else None)


if __name__ == "__main__":
    B, PISTA = contorno()
    dentro, hondo = B.buffer(-1.5), B.buffer(-6)
    T = [t for k in Q.CAJAS for t in Q.teselas(k) if Q.cuadro(*t).intersects(B)]
    mira, cuenta = "--mira" in sys.argv, {}
    suma = lambda k, n: cuenta.__setitem__(k, cuenta.get(k, 0) + n)
    for t in T:
        for capa in ("edificios", "parcelas", "plantaciones", "arboles", "marcas"):
            f, d = lee(capa, t)
            if d:
                z = hondo if capa == "arboles" else dentro
                s = [q for q in d if (lambda p: p is None or not z.contains(p))(sitio(q))]
                suma(capa, len(d) - len(s))
                if len(s) < len(d) and not mira:
                    c.guarda_json(f, s, separators=(",", ":"))
        for capa in ("calzadas", "aceras"):
            f, d = lee(capa, t)
            if d:
                s, n = [], 0
                for q in d:
                    g = Polygon(q["poligono"][0], q["poligono"][1:]).buffer(0)
                    if not g.intersects(dentro):
                        s.append(q)
                        continue
                    n += round(g.intersection(dentro).area)
                    s += [dict(q, poligono=anillos(p)) for p in partes(g.difference(dentro)) if p.area > 1.5 and not p.buffer(-.4).is_empty]
                suma(capa + " m2", n)
                if n and not mira:
                    c.guarda_json(f, s, separators=(",", ":"))
        f, d = lee("bordillos", t)
        if d:
            s, n = [], 0
            for q in d:
                l = LineString(q["linea"])
                if not l.intersects(dentro):
                    s.append(q)
                    continue
                n += round(l.intersection(dentro).length)
                x = l.difference(dentro)
                s += [dict(q, linea=[[r2(a), r2(b)] for a, b in p.coords]) for p in getattr(x, "geoms", [x]) if p.geom_type == "LineString" and p.length > .5]
            suma("bordillos m", n)
            if n and not mira:
                c.guarda_json(f, s, separators=(",", ":"))
        f, d = lee("suelos", t)
        if d is not None:
            C = Q.cuadro(*t)
            otros = [q for q in d if q["uso"] not in ("base_aerea", "pista")]
            suma("suelos que no son llanura ni pista", sum(q["uso"] == "pista" and q.get("detalle") != "pista" for q in d) + sum(Polygon(q["poligono"][0]).representative_point().within(dentro) for q in otros))
            s = []
            for q in otros:
                g = Polygon(q["poligono"][0], q["poligono"][1:]).buffer(0)
                s += [q] if not g.intersects(dentro) else [dict(q, poligono=anillos(p)) for p in partes(g.difference(B)) if p.area > 2]
            for uso, g in (("base_aerea", B.intersection(C).difference(PISTA)), ("pista", PISTA.intersection(C))):
                s += [{"poligono": anillos(p), "uso": uso, **({"detalle": "pista"} if uso == "pista" else {})} for p in partes(g) if p.area > 1]
            if not mira:
                c.guarda_json(f, s, separators=(",", ":"))
    # los muelles pasan a ser mar
    f = os.path.join(Q.RAIZ, "agua.json")
    a = c.lee_json(f)
    M = unary_union([Polygon(p[0], p[1:]).buffer(0) for p in a["mar"]])
    muelle = unary_union([shapely.box(*q) for q in MUELLES]).difference(B.buffer(12)).difference(M)
    muelle = unary_union([p.buffer(.3) for p in partes(muelle) if p.area > 20])
    suma("muelles m2", round(muelle.area))
    if not muelle.is_empty and not mira:
        a["mar"] += [anillos(p) for p in partes(muelle)]
        c.guarda_json(f, a, separators=(",", ":"))
        for t in [t for k in Q.CAJAS for t in Q.teselas(k) if Q.cuadro(*t).intersects(muelle)]:
            f, d = lee("suelos", t)
            s = []
            for q in d or ():
                g = Polygon(q["poligono"][0], q["poligono"][1:]).buffer(0)
                s += [q] if not g.intersects(muelle) else [dict(q, poligono=anillos(p)) for p in partes(g.difference(muelle)) if p.area > 2]
            c.guarda_json(f, s, separators=(",", ":"))
    # la foto: el IGN ya la publica borrosa; aquí va lisa, con la pista pintada
    if not mira:
        for d, lado, L in ((os.path.join(Q.RAIZ, "orto"), None, 250), (os.path.join(c.DATOS, "lejos", "orto"), None, 1000)):
            for f in os.listdir(d):
                if not f.endswith(".jpg"):
                    continue
                i, j = [int(v) for v in f[:-4].split("_")]
                C = shapely.box(i * L, j * L, i * L + L, j * L + L)
                zm = unary_union([shapely.box(*q) for q in MUELLES]).difference(B.buffer(10))
                if not C.intersects(B) and not C.intersects(zm):
                    continue
                r = os.path.join(d, f)
                a = cv2.imdecode(np.fromfile(r, np.uint8), 1)
                k = a.shape[0] / L
                m = np.zeros(a.shape[:2], np.uint8)
                pinta = lambda g, v: [cv2.fillPoly(m, [np.round((np.asarray(p.exterior.coords)[:, :2] - (i * L, j * L + L)) * (k, -k)).astype(np.int32)], v) for p in partes(g.intersection(C))]
                pinta(B, 1), pinta(PISTA, 2)
                ruido = cv2.GaussianBlur(np.random.default_rng(abs(i * 1000 + j)).normal(0, 1, a.shape[:2]), (0, 0), 2.2)[..., None] * 16
                if C.intersects(zm):
                    pinta(zm, 3), pinta(B, 1), pinta(PISTA, 2)
                    lejos_ = np.median(a[(m == 3)], 0) if (m == 3).any() else (60, 52, 38)
                    a = np.where(m[..., None] == 3, np.clip(np.minimum(np.array(lejos_), (75, 66, 50)) + ruido * .15, 0, 255), a).astype(np.uint8)
                for v, col in ((1, (112, 140, 154)), (2, (128, 130, 132))):
                    a = np.where(m[..., None] == v, np.clip(np.array(col) + ruido * (1 if v == 1 else .35), 0, 255), a).astype(np.uint8)
                cv2.imencode(".jpg", a, [1, 88])[1].tofile(r + ".parte")
                os.replace(r + ".parte", r)
                suma("fotos pintadas", 1)
    # de lejos: las casas de los kilómetros enteros
    d = os.path.join(c.DATOS, "lejos", "casas")
    for f in os.listdir(d):
        i, j = [int(v) for v in f[:-5].split("_")]
        if shapely.box(i * 1000, j * 1000, i * 1000 + 1000, j * 1000 + 1000).intersects(B):
            q = c.lee_json(os.path.join(d, f))
            s = [h for h in q["casas"] if not dentro.contains(Point(np.mean(h["c"], 0)))]
            suma("casas de lejos", len(q["casas"]) - len(s))
            if len(s) < len(q["casas"]) and not mira:
                c.guarda_json(os.path.join(d, f), dict(q, casas=s), separators=(",", ":"))
    # la red: ningún tramo entra
    f = os.path.join(c.DATOS, "red.json")
    R = c.lee_json(f)
    fuera, n = [], 0
    for w in R["tramos"]:
        l = LineString(w["linea"])
        if w["tipo"] == "service" and max(p[1] for p in w["linea"]) < Q_SUR and B.bounds[0] < l.centroid.x < B.bounds[2]:
            n += 1                                                  # lo de dentro que sigue al sur, fuera del mapa
            continue
        if not l.intersects(dentro):
            fuera.append(w)
            continue
        x = l.difference(dentro)
        x = linemerge(x) if x.geom_type == "MultiLineString" else x
        p = [q for q in getattr(x, "geoms", [x]) if q.geom_type == "LineString" and q.length > 12]
        n += 1
        for q in p:                                                 # lo de fuera se queda, y acaba en la valla
            a = [[r2(u), r2(v)] for u, v in q.coords]
            y = dict(w, linea=a)
            for k, z in (("a", a[0]), ("b", a[-1])):
                if np.hypot(*(np.array(R["nodos"][w[k]]) - z)) > .05:
                    R["nodos"].append(z)
                    y[k] = len(R["nodos"]) - 1
            fuera.append(y)
    suma("tramos de la red", n)
    if n and not mira:
        c.guarda_json(f, dict(R, tramos=fuera), separators=(",", ":"))
    f = os.path.join(Q.RAIZ, "agua.json")
    a = c.lee_json(f)
    for k in ("balsas", "salinas"):
        s = [p for p in a.get(k) or () if not dentro.contains(Polygon((p["poligono"] if isinstance(p, dict) else p)[0]).representative_point())]
        suma("agua", len(a.get(k) or ()) - len(s))
        a[k] = s
    if not mira:
        if cuenta["agua"]:
            c.guarda_json(f, a, separators=(",", ":"))
        c.guarda_json(HOJA, {"_": "La base aérea: valla sin puerta, llanura y pista. No se entra con el coche. No lleva nombre ni nada de dentro.", "valla": [anillos(B)[0]], "pista": [anillos(p)[0] for p in partes(PISTA)]}, separators=(",", ":"))
    print("contorno: %.0f ha, valla de %.0f m, %d teselas; pista %.1f ha" % (B.area / 1e4, B.length, len(T), PISTA.area / 1e4))
    print("dentro había" if not mira else "queda dentro", {k: v for k, v in cuenta.items()})
