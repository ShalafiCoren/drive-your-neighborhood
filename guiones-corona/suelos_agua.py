# -*- coding: utf-8 -*-
"""datos\\corona\\agua.json para los 9 x 9 km: {"nivel", "mar", "orilla", "balsas": [{"poligono", "nivel", "borde"}], "salinas": [{"poligono", "nivel", "borde"}]}.

mar      el de datos\\mar.json cortado al rectángulo, menos la tierra que ahí falta al sureste (suelos_comun.mar2)
balsas   las manchas `balsa` de suelos_final.pkl. Nivel: 40 cm por debajo del punto bajo del borde (percentil 10 del terreno entre 0 y 2 m por fuera)
salinas  las charcas de OSM y las lagunas de la reserva. Nivel: el terreno de dentro, que ahí es la lámina de agua, sin pasar del borde
Uso: python -I suelos_agua.py [--pinta] [--prueba]          (--prueba: cuenta y no escribe)"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from suelos_comun import *
import pickle
from suelos_escribe import con_base
import rasterio
from rasterio.windows import Window
Z = rasterio.open(os.path.join(LISTO, "terreno_1m_9x9km.tif"))
MAR = c.lee_json(os.path.join(c.DATOS, "mar.json"))


def cotas(g, m=4):
    """Terreno alrededor de una forma: alturas, X, Y."""
    x0, y0, x1, y1 = g.bounds
    j0, i0 = int(max(0, x0 - m - X0)), int(max(0, Y1 - y1 - m))
    j1, i1 = int(min(Z.width, x1 + m - X0 + 1)), int(min(Z.height, Y1 - y0 + m + 1))
    a = Z.read(1, window=Window(j0, i0, max(1, j1 - j0), max(1, i1 - i0))).astype(np.float32)
    X, Y = np.meshgrid(X0 + j0 + np.arange(a.shape[1]) + .5, Y1 - i0 - np.arange(a.shape[0]) - .5)
    return a, X, Y


def niveles(g):
    """(borde bajo, borde medio, dentro): percentil 10 y mediana del anillo de 0 a 2 m por fuera, y mediana de dentro."""
    a, X, Y = cotas(g)
    v = a > -50
    fu = shapely.contains_xy(g.buffer(2), X, Y) & ~shapely.contains_xy(g, X, Y) & v
    de = shapely.contains_xy(g.buffer(-2), X, Y) & v
    return (float(np.percentile(a[fu], 10)), float(np.median(a[fu])), float(np.median(a[de])) if de.any() else None) if fu.any() else None


def fondo(g):
    a, X, Y = cotas(g)
    d = shapely.contains_xy(g, X, Y) & (a > -50)
    return round(float(np.percentile(a[d], 5)), 2) if d.any() else 1e3


r1 = lambda l: [[round(float(x), 1), round(float(y), 1)] for x, y in l]


def anill(g):
    g = shapely.orient_polygons(g)
    return [r1(a.coords[:-1]) for a in [g.exterior, *g.interiors]]


def orillas(mar):
    """La línea de costa: el borde del mar sin los lados del rectángulo."""
    b = shapely.difference(mar.boundary, TODO.boundary.buffer(.3))
    m = linemerge([l for l in getattr(b, "geoms", [b]) if l.length > .5])
    return [l for l in getattr(m, "geoms", [m]) if l.length > 2]


if __name__ == "__main__":
    q = pickle.load(open(os.path.join(c.BAJADO, "limpio", "suelos_final.pkl"), "rb"))
    k, G = q["k"], shapely.from_wkb(q["g"])
    mar = mar2()
    B, S = [], []
    for z, g in zip(k, G):
        if z[0] not in ("balsa", "salina") or g.area < 12 or z[1] == "cubierta":        # de una balsa cubierta no se ve el agua
            continue
        n = niveles(g)
        if n is None:
            continue
        if z[0] == "balsa":
            B.append({"poligono": anill(g), "nivel": round(n[0] - .4, 2), "borde": round(n[1], 2)})
        else:
            d = {"poligono": anill(g), "nivel": round(min(n[2] if n[2] is not None else n[0] - .2, n[1] - .1), 2), "borde": round(n[1], 2)}
            if z[1] == "canal":                                            # largo y de un solo nivel: el más bajo de dentro, para que no se salga donde la orilla baja
                d["nivel"] = min(d["nivel"], fondo(g))
            if z[1]:
                d["detalle"] = z[1]
            S.append(d)
    # el mar y la orilla los retocó otro el 23-dic en la base (sin muelles), y la base va vacía: de lo que hay escrito se respeta eso y lo que caiga en sus teselas
    f = os.path.join(SAL, "agua.json")
    v = c.lee_json(f) if os.path.exists(f) else None
    base = con_base()
    cae = lambda q: c.tesela(*Polygon(q["poligono"][0]).representative_point().coords[0]) in base
    if v:
        deja = [q for q in v["balsas"] if cae(q)]
        z = shapely.union_all([Polygon(q["poligono"][0]).buffer(0) for q in deja]) if deja else Polygon()
        B = [q for q in B if not cae(q) and Polygon(q["poligono"][0]).buffer(0).intersection(z).area < 100] + deja      # sin repetir la que asoma de una tesela a otra
        S = [q for q in S if not cae(q)] + [q for q in v["salinas"] if cae(q)]
    d = {"nivel": MAR["nivel"], "mar": [anill(p) for p in mar.geoms], "orilla": [r1(l.coords) for l in orillas(mar)], "balsas": B, "salinas": S}
    if v:
        d["nivel"], d["mar"], d["orilla"] = v["nivel"], v["mar"], v["orilla"]
    if "--prueba" in sys.argv:                                             # solo cuenta: no escribe
        print("canales:", [([round(float(t)) for t in Polygon(q["poligono"][0]).representative_point().coords[0]], q["nivel"], q["borde"]) for q in d["salinas"] if q.get("detalle") == "canal"])
    else:
        c.guarda_json(f, d, separators=(",", ":"))
    nb, ns = np.array([b["nivel"] for b in B]), np.array([b["nivel"] for b in S])
    print("mar", len(d["mar"]), "polígonos, %.0f ha" % (mar.area / 1e4), "| orilla", len(d["orilla"]), "líneas, %.1f km" % (sum(LineString(l).length for l in d["orilla"]) / 1000), "| balsas", len(B), "de", nb.min(), "a", nb.max(), "| salinas", len(S), "de", ns.min(), "a", ns.max())
    if "--pinta" in sys.argv:
        im = cv2.resize(np.asarray(foto2()), (1500, 1500), interpolation=cv2.INTER_AREA)
        for p in d["mar"]:
            lineas(im, Polygon(p[0], p[1:]), X0, Y1, 6., (255, 0, 0), 2)
        for l in d["orilla"]:
            cv2.polylines(im, [np.round((np.array(l) - (X0, Y1)) * (1 / 6, -1 / 6)).astype(np.int32)], False, (0, 255, 255), 1)
        for q in d["balsas"]:
            lineas(im, Polygon(q["poligono"][0]), X0, Y1, 6., (0, 90, 255), 1)
        for q in d["salinas"]:
            lineas(im, Polygon(q["poligono"][0]), X0, Y1, 6., (255, 0, 255), 1)
        print(guarda_img("agua.jpg", im))
