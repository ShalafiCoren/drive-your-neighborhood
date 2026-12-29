# -*- coding: utf-8 -*-
"""La pintura de las calles de una corona: pasos de peatones donde OpenStreetMap dice que se cruza, y las rayas que lleva cada clase de carretera.

Los pasos se ponen de bordillo a bordillo, con el ancho de calzada de ese punto. Las rayas son las de norma (eje a trazos, carriles, bordes fuera del pueblo) y se cortan
en los cruces y en los pasos: no están leídas en la foto. Uso: python -I corona_marcas.py k          (después de corona_calles.py)"""
import os
import pickle
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import calles as K
import corona_calles as CC
import coronas as Q
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree

MAYOR = {"motorway", "trunk", "primary", "secondary", "tertiary", "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link"}
r2 = lambda v: round(float(v), 2)
pinta = lambda l: [[r2(a), r2(b)] for a, b in l]

if __name__ == "__main__":
    k = int(sys.argv[1])
    _, o = CC.lee(k)
    with open(os.path.join(CC.SITIO, "entera_%d.pkl" % k), "rb") as z:               # lo escribe corona_calles.py
        G = pickle.load(z)
    T = Q.teselas(k)
    calz = {}
    for i, j in T:
        calz[i, j] = unary_union([Polygon(q["poligono"][0], q["poligono"][1:]).buffer(0) for q in c.lee_json(os.path.join(Q.RAIZ, "calzadas", c.nombre(i, j) + ".json")) if q["firme"] != "tierra"] or [Polygon()])
    vias = [(v, g) for v, g in G["vias"] if v["tags"]["highway"] not in ("track",)]
    A = STRtree([g for _, g in vias])
    pasos, P = [], []
    for v in o["nodos"].values():
        t = v["tags"]
        if t.get("highway") != "crossing" or t.get("crossing") in ("unmarked", "no") or t.get("crossing:markings") == "no":
            continue
        q = Point(v["x"], v["y"])
        for n in A.query(q, predicate="dwithin", distance=.6):
            w, g = vias[n]
            if w["tags"]["highway"] in ("service", "motorway"):
                continue
            f = G["fr"][w["id"]]
            m = int(np.argmin(np.hypot(*(f["P"] - (v["x"], v["y"])).T)))
            a, b, e = f["P"][m], f["N"][m], np.array([f["N"][m][1], -f["N"][m][0]])     # b: hacia el bordillo izquierdo; e: a lo largo de la calle
            i_, d_ = f["i"][m] - .15, f["d"][m] + .15
            if not 3 < i_ - d_ < 26 or any(np.hypot(*(np.array(z) - a)) < 7 for z in P):
                continue
            P.append(tuple(a))
            pasos.append({"tipo": "paso_cebra", "poligono": [pinta([a + b * d_ + e * 2, a + b * d_ - e * 2, a + b * i_ - e * 2, a + b * i_ + e * 2])], "ancho": .5, "trazo": [.5, .5], "color": "blanco"})
            break
    zp = unary_union([Polygon(q["poligono"][0]).buffer(1.2) for q in pasos] or [Polygon()])
    rayas = []
    for n, (v, g) in enumerate(vias):
        t, f = v["tags"], G["fr"][v["id"]]
        h = t["highway"]
        ancho = float(np.median(f["i"] - f["d"]))
        uno = t.get("oneway") in ("yes", "1", "true", "-1") or t.get("junction") in ("roundabout", "circular") or h in ("motorway", "motorway_link")
        campo = v["id"] not in G["privadas"] and not any(q in (t.get("sidewalk") or "") for q in ("both", "left", "right", "yes")) and h in MAYOR
        L = []
        car = int(t["lanes"]) if str(t.get("lanes", "")).isdigit() else 0
        if t.get("junction") in ("roundabout", "circular"):
            continue
        linea = lambda q: LineString(f["P"] + f["N"] * np.asarray(q)[:, None])
        trazo = [3.5, 9.0] if h in ("motorway", "trunk") else [2.0, 5.5]
        if not uno and (h in MAYOR or (h == "unclassified" and ancho > 6)) and ancho > 5.4:
            L.append(("eje", linea((f["i"] + f["d"]) / 2), trazo))
        n_c = car if uno and car else 2 if h == "motorway" else 0
        if uno and n_c > 1 and ancho > 2.7 * n_c:
            for q in range(1, n_c):
                L.append(("carril", linea(f["d"] + (f["i"] - f["d"]) * q / n_c), trazo))
        if campo and ancho > 5.4 or h in ("motorway", "trunk"):
            m = .4 if h not in ("motorway", "trunk") else 1.0
            L += [("borde", linea(f["i"] - m), None), ("borde", linea(f["d"] + m), None)]
        if not L:
            continue
        otras = [G["tiras"][vias[q][0]["id"]] for q in A.query(g, predicate="dwithin", distance=12) if q != n and vias[q][0]["tags"]["highway"] != "service" and not (set(vias[q][0]["nodos"][1:-1]) & set())]
        # una vía seguida de otra igual no es un cruce: solo cortan las que llegan de lado
        corta = unary_union([w for w, q in zip(otras, [q for q in A.query(g, predicate="dwithin", distance=12) if q != n and vias[q][0]["tags"]["highway"] != "service"])
                             if not (vias[q][0]["tags"].get("highway") == h and (vias[q][0]["nodos"][0] in (v["nodos"][0], v["nodos"][-1]) or vias[q][0]["nodos"][-1] in (v["nodos"][0], v["nodos"][-1])))] or [Polygon()]).buffer(1.5)
        for tipo, l, tr in L:
            q = l.difference(corta).difference(zp)
            for z in getattr(q, "geoms", [q]):
                if z.geom_type == "LineString" and z.length > 7:
                    rayas.append({"tipo": tipo, "linea": z.simplify(.04), "ancho": .1 if tipo != "borde" else .15, "trazo": tr, "color": "blanco"})
    AR = STRtree([q["linea"] for q in rayas])
    n = [0, 0]
    for i, j in T:
        q, r = Q.cuadro(i, j), []
        for z in pasos:
            if q.contains(Polygon(z["poligono"][0]).centroid):
                r.append(z)
                n[0] += 1
        shapely.prepare(calz[i, j])
        # la raya del borde es de carretera: donde hay acera no se pinta. Y entre el eje y el bordillo tiene que caber un coche
        ac = unary_union([Polygon(w["poligono"][0], w["poligono"][1:]).buffer(1.8) for w in c.lee_json(os.path.join(Q.RAIZ, "aceras", c.nombre(i, j) + ".json")) if w["tipo"].startswith("baldosa")] or [Polygon()])
        hondo = calz[i, j].union(Q.cuadro(i, j, 3).difference(Q.cuadro(i, j, 0))).buffer(-2.15)
        for z in AR.query(q, predicate="intersects"):
            x = rayas[z]["linea"].intersection(q).intersection(calz[i, j].buffer(.1) if rayas[z]["tipo"] == "borde" else hondo)
            x = x.difference(ac) if rayas[z]["tipo"] == "borde" else x
            for l in getattr(x, "geoms", [x]):
                if l.geom_type == "LineString" and l.length > (6 if rayas[z]["tipo"] == "borde" else 2.5):
                    r.append(dict(rayas[z], linea=pinta(l.coords)))
                    n[1] += 1
        c.guarda_json(os.path.join(Q.RAIZ, "marcas", c.nombre(i, j) + ".json"), r, separators=(",", ":"))
    print("corona %d: %d pasos de peatones, %d rayas" % (k, *n), flush=True)
