# -*- coding: utf-8 -*-
"""Las casas de una corona, con el formato del contrato. El alto sale, por este orden: del láser de 2016 (tejados.py, 3 x 3 km), de las alturas de edificio del IGN
(9 x 9 km) y de las plantas del Catastro. Donde no hay láser de 2016, que el tejado sea de teja o plano lo dice el color de la foto de 2025, y la cumbrera va
a lo largo de la hilera. Uso: python -I corona_casas.py k          (después de corona_calles.py y corona_suelo.py)"""
import json
import math
import os
import pickle
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import calles as K
import calles_teselas as KT
import casas
import corona_calles as CC
import coronas as Q
import cv2
import numpy as np
import shapely
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree

CAE = math.tan(math.radians(17))                                         # la caída corriente de los tejados de teja de aquí


def alturas_ign():
    """Los edificios con altura del IGN: polígonos en metros locales y su alto."""
    f = os.path.join(c.BAJADO, "limpio", "alturas_ign.pkl")
    if os.path.exists(f):
        with open(f, "rb") as z:                                          # lo escribe esta misma función
            return pickle.load(z)
    with open(os.path.join(c.BAJADO, "lidar", "listo", "edificios_alturas_9x9km.geojson"), encoding="utf-8") as z:
        J = json.load(z)["features"]
    G, H = [], []
    for q in J:
        h = q["properties"].get("bldgheight") or q["properties"].get("eaveheight")
        if not h or not 1.5 < h < 70:
            continue
        for a in q["geometry"]["coordinates"] if q["geometry"]["type"] == "MultiPolygon" else [q["geometry"]["coordinates"]]:
            g = Polygon([(p[0] - c.E0, p[1] - c.N0) for p in a[0]]).buffer(0)
            g = max(getattr(g, "geoms", [g]), key=lambda w: w.area)
            if g.area > 4:
                G.append(g), H.append(float(h))
    with open(f + ".parte", "wb") as z:
        pickle.dump((G, H), z, protocol=5)
    os.replace(f + ".parte", f)
    return G, H


def techo(foto, g):
    """El color del techo en la foto, sin su parte en sombra -> (L, a, b), "#rrggbb"."""
    d = g.buffer(-.8)
    d = g if d.is_empty else d
    x0, y0, x1, y1 = d.bounds
    paso = max(.5, math.sqrt(d.area / 400))
    X, Y = np.meshgrid(np.arange(x0 + paso / 2, x1, paso), np.arange(y0 + paso / 2, y1, paso))
    m = shapely.contains_xy(d, X, Y) if X.size else np.zeros(0, bool)
    if not m.any():
        X, Y, m = np.array([[g.centroid.x]]), np.array([[g.centroid.y]]), np.array([[True]])
    q = foto.color(X[m][None], Y[m][None])[0]
    if not q.any():
        return None, None
    l = cv2.cvtColor(q[None].astype(np.float32) / 255, cv2.COLOR_BGR2LAB)[0]
    k = np.argsort(l[:, 0])[len(l) // 4:]
    b = np.median(q[k], 0)
    return np.median(l[k], 0), "#%02x%02x%02x" % tuple(int(v) for v in b[::-1])


def rumbo_largo(g):
    """La dirección del lado largo de lo que ocupa, y cuánto más largo es que ancho."""
    w = np.array(g.minimum_rotated_rectangle.exterior.coords)[:3] if g.minimum_rotated_rectangle.geom_type == "Polygon" else np.array([[0, 0], [1, 0], [1, 1]])
    a, b = w[1] - w[0], w[2] - w[1]
    if np.hypot(*a) < np.hypot(*b):
        a, b = b, a
    return a / max(np.hypot(*a), 1e-6), np.hypot(*a) / max(np.hypot(*b), 1e-6)


def alturas(k, s, partes, foto, Z):
    """-> {trozo: {alero, cumbrera, tejado, caida, planos}} de los trozos que caen en la corona."""
    f = os.path.join(c.BAJADO, "limpio", "alturas_3km.json")
    L = c.lee_json(f) if os.path.exists(f) else {}
    G, H = alturas_ign()
    T = STRtree(G)
    r, color, de, sin = {}, {}, {"láser de 2016": 0, "alturas del IGN": 0, "plantas": 0}, []
    for id_, plantas, g in partes:
        lab, hexa = techo(foto, g)
        color[id_] = hexa
        if L.get(id_, {}).get("alero"):
            r[id_] = L[id_]
            de["láser de 2016"] += 1
            continue
        q = T.query(g, predicate="intersects")
        a = [G[i].intersection(g).area for i in q]
        h = H[q[int(np.argmax(a))]] if len(a) and max(a) > .35 * g.area else None
        h = None if h is not None and not (1.6 * plantas < h < 4.4 * plantas + 5) else h
        de["alturas del IGN" if h else "plantas"] += 1
        teja = lab is not None and lab[1] > 1 and lab[2] > 4 and lab[0] < 68 and 25 < g.area < 900
        sin.append((id_, g, h, teja, plantas))
    # los de teja que van pegados llevan la misma cumbrera: a lo largo de la hilera
    J = [q for q in sin if q[3]]
    R, padre = STRtree([q[1] for q in J]) if J else None, list(range(len(J)))

    def raiz(i):
        while padre[i] != i:
            padre[i] = padre[padre[i]]
            i = padre[i]
        return i
    for i, q in enumerate(J):
        for j in R.query(q[1], predicate="dwithin", distance=.3):
            if j != i and q[4] == J[j][4] and shapely.length(shapely.intersection(q[1].buffer(.3), J[j][1].exterior)) > 2.5:
                padre[raiz(i)] = raiz(j)
    grupo = {}
    for i in range(len(J)):
        grupo.setdefault(raiz(i), []).append(i)
    rumbo = {}
    for l in grupo.values():
        u, razon = rumbo_largo(unary_union([J[i][1] for i in l]))
        for i in l:
            v = rumbo_largo(J[i][1])[0]
            rumbo[J[i][0]] = u if len(l) > 1 and razon > 1.25 else v
    for id_, g, h, teja, plantas in sin:
        if not teja:
            r[id_] = {"tejado": "plano", "alero": round(h, 2)} if h else {"tejado": "plano"}
            continue
        u = rumbo[id_]
        v = np.array([-u[1], u[0]])                                       # de un alero al otro
        P = np.asarray(g.exterior.coords)[:, :2] @ v
        a, b = float(P.min()), float(P.max())
        sube = min((b - a) / 2 * CAE, 2.6)
        h = h or .35 + 3 * plantas + sube / 2
        al, cu = max(h - sube / 2, 1.9), max(h - sube / 2, 1.9) + sube
        p, m, z = sube / max((b - a) / 2, .1), (a + b) / 2, float(Z(np.array([g.centroid.x]), np.array([g.centroid.y]))[0]) + cu
        r[id_] = {"tejado": "dos_aguas", "alero": round(al, 2), "cumbrera": round(cu, 2), "caida": round(math.degrees(math.atan2(u[0], u[1])) % 180, 1),
                  "planos": [[round(float(v[0]) * p, 5), round(float(v[1]) * p, 5), round(z - p * m, 3)], [round(-float(v[0]) * p, 5), round(-float(v[1]) * p, 5), round(z + p * m, 3)]], "supuesto": True}
    print("altos:", de, "| de teja sin láser:", len(J), flush=True)
    return r, color


if __name__ == "__main__":
    from corona_suelo import Suelo
    from tiras import Foto
    k, t = int(sys.argv[1]), time.time()
    s, _ = CC.lee(k)
    T = Q.teselas(k)
    st = set(T)
    con = {ref: e for ref, e in s["edificios"].items() if c.tesela(e["g"].centroid.x, e["g"].centroid.y) in st}
    if not con:
        sys.exit("sin casas")
    partes = sorted(((p["id"], p["plantas"], max(K.partes(p["g"]), key=lambda q: q.area)) for ref in con for p in s["partes"].get(ref, []) if p["plantas"] > 0 and K.partes(p["g"])), key=lambda q: (q[2].centroid.x // 1000, q[2].centroid.y // 1000))
    HL, color = alturas(k, s, partes, Foto("pnoa1000", 1000, 4096, guarda=3), Suelo())
    calle = []
    for i, j in T:
        for capa in ("calzadas", "aceras"):
            f = os.path.join(Q.RAIZ, capa, c.nombre(i, j) + ".json")
            calle += [Polygon(q["poligono"][0], q["poligono"][1:]).buffer(.02) for q in c.lee_json(f)] if os.path.exists(f) else []
    # el vecino de la medianera puede caer en otra tesela: entran las casas de alrededor
    caja = CC.caja(k, 30)
    C = casas.monta(s, HL, unary_union(calle), caja, st, color)
    for i, j in T:
        c.guarda_json(os.path.join(Q.RAIZ, "edificios", c.nombre(i, j) + ".json"), C.get((i, j), []), separators=(",", ":"))
    print("corona %d: %d edificios en %.0f s" % (k, sum(len(v) for v in C.values()), time.time() - t), flush=True)
