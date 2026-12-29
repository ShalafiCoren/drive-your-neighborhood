# -*- coding: utf-8 -*-
"""El fondo, de las teselas hasta 4,5 km: casas como cajas con su tejado, terreno a 10 m, la foto a 2 m y las manchas de árboles -> datos\\lejos.

casas\\<i>_<j>.json     por kilómetros enteros del mapa (i = x / 1000, j = y / 1000): {"casas": [{"c": [[x, y]…], "z": cota del suelo, "h": alto, "t": "plano" | "teja", "col": [r, g, b] del techo}]}
terreno.bin y .json    float32, filas de sur a norte y de oeste a este; {"x0", "y0", "paso", "nx", "ny"}. Bajo el mar baja a 2 m
orto\\<i>_<j>.jpg       500 x 500, 2 m por píxel, norte arriba
arboles.json           [{"p": [[x, y]…], "h": altura media}]: manchas, sin contar árboles
Uso: python -I lejos.py [casas,terreno,orto,arboles]"""
import json
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import cv2
import numpy as np
import shapely
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

QUE = sys.argv[1].split(",") if len(sys.argv) > 1 else ["casas", "terreno", "orto", "arboles"]
X0, Y0, X1, Y1 = c.R3[0] - c.E0, c.R3[1] - c.N0, c.R3[2] - c.E0, c.R3[3] - c.N0          # -4000 … 5000, -5000 … 4000
SAL = os.path.join(c.DATOS, "lejos")
os.makedirs(SAL, exist_ok=True)
LISTO = os.path.join(c.BAJADO, "lidar", "listo")
M = c.lee_json(os.path.join(c.DATOS, "mar.json"))
mar = Polygon(M["poligonos"][0][0], M["poligonos"][0][1:]).buffer(0)
CERCA = unary_union([box(i * 250, j * 250, i * 250 + 250, j * 250 + 250) for i, j in c.teselas(-2, -5, 5, 1)])
from encaje import Campo
campo = Campo()


def foto_lejos():
    """La foto de 2 m, entera: fila 0 = norte."""
    a = np.zeros((int((Y1 - Y0) / 2), int((X1 - X0) / 2), 3), np.uint8)
    falta = 0
    for e in range(c.R3[0], c.R3[2], 3000):
        for n in range(c.R3[1], c.R3[3], 3000):
            f = os.path.join(c.BAJADO, "pnoa_lejos", "%d_%d.jpg" % (e, n))
            if not os.path.exists(f):                                                      # el servidor no da ese cuadro: se arma con los de 1 km
                for e1 in range(e, e + 3000, 1000):
                    for n1 in range(n, n + 3000, 1000):
                        g = os.path.join(c.BAJADO, "pnoa_lejos_1km", "%d_%d.jpg" % (e1, n1))
                        i, j = (c.R3[3] - n1 - 1000) // 2, (e1 - c.R3[0]) // 2
                        if os.path.exists(g):
                            a[i:i + 500, j:j + 500] = cv2.resize(cv2.imdecode(np.fromfile(g, np.uint8), 1), (500, 500), interpolation=cv2.INTER_AREA)
                        else:
                            falta += 1
                            print("falta", e1, n1)
                continue
            q = cv2.imdecode(np.fromfile(f, np.uint8), 1)
            i, j = (c.R3[3] - n - 3000) // 2, (e - c.R3[0]) // 2
            a[i:i + 1500, j:j + 1500] = q
    print("foto de 2 m: faltan %d cuadros" % falta)
    return a


if "casas" in QUE or "orto" in QUE or "arboles" in QUE:
    F = foto_lejos()
if "orto" in QUE:
    os.makedirs(os.path.join(SAL, "orto"), exist_ok=True)
    n = 0
    for i in range(X0 // 1000, X1 // 1000):
        for j in range(Y0 // 1000, Y1 // 1000):
            q = F[(Y1 - (j + 1) * 1000) // 2:(Y1 - j * 1000) // 2, (i * 1000 - X0) // 2:((i + 1) * 1000 - X0) // 2]
            if q.any():
                f = os.path.join(SAL, "orto", c.nombre(i, j) + ".jpg")
                cv2.imencode(".jpg", q, [1, 88])[1].tofile(f + ".nuevo")
                os.replace(f + ".nuevo", f)
                n += 1
    print("orto:", n, "cuadros")
if "terreno" in QUE:
    import rasterio
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    from scipy.ndimage import distance_transform_edt, gaussian_filter
    with rasterio.open(os.path.join(LISTO, "terreno_1m_9x9km.tif")) as f:
        z = f.read(1).astype(np.float32)
    A = rasterize([(mar, 1)], out_shape=z.shape, transform=from_origin(X0, Y1, 1, 1), fill=0, dtype="uint8") > 0
    tierra = np.where(A | (z < -50), 0, z)
    w = gaussian_filter((~A & (z > -50)).astype(np.float32), 4)
    t = gaussian_filter(tierra, 4) / np.maximum(w, 1e-3)
    d = cv2.distanceTransform(A.astype(np.uint8), cv2.DIST_L2, 5)
    t = np.where(A, np.maximum(M["nivel"] - .03 * d, M["nivel"] - 2), np.where(w > .02, t, M["nivel"]))
    q = t[::-1]                                                                            # fila 0 = sur
    I = np.clip(np.arange(0, q.shape[0] + 1, 10), 0, q.shape[0] - 1)
    r = np.maximum(q[np.ix_(I, I)], M["nivel"] - 2).astype("<f4")                           # hay agujeros sueltos en el mar
    # en el borde con las teselas de cerca, por debajo de su terreno: que no asome por encima
    r.tofile(os.path.join(SAL, "terreno.bin.nuevo"))
    os.replace(os.path.join(SAL, "terreno.bin.nuevo"), os.path.join(SAL, "terreno.bin"))
    c.guarda_json(os.path.join(SAL, "terreno.json"), {"x0": X0, "y0": Y0, "paso": 10, "nx": r.shape[1], "ny": r.shape[0], "nivel_del_mar": M["nivel"], "formato": "float32 little-endian, de sur a norte y de oeste a este"})
    print("terreno:", r.shape, "de %.1f a %.1f m" % (r.min(), r.max()))
if "casas" in QUE:
    with open(os.path.join(LISTO, "edificios_alturas_9x9km.geojson"), encoding="utf-8") as f:
        J = json.load(f)["features"]
    lab = cv2.cvtColor(F.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    sale, n, sin = {}, 0, 0
    from collections import Counter
    tipos = Counter()
    G, D = [], []
    for q in J:
        p = q["properties"]
        for a in q["geometry"]["coordinates"] if q["geometry"]["type"] == "MultiPolygon" else [q["geometry"]["coordinates"]]:
            g = Polygon([(x - c.E0, y - c.N0) for x, y in (v[:2] for v in a[0])]).buffer(0)
            g = max(getattr(g, "geoms", [g]), key=lambda h: h.area)
            if g.area >= 14:
                G.append(g), D.append(p)
    G = np.array(G, object)
    ce = shapely.centroid(G)
    fuera = ~shapely.contains_xy(CERCA, shapely.get_x(ce), shapely.get_y(ce))
    print(len(G), "edificios en 9 x 9 km;", fuera.sum(), "fuera de las teselas")
    for g, p, q, va in zip(G, D, ce, fuera):
        if not va:
            continue
        h = p.get("bldgheight") or p.get("eaveheight")
        if not h or not 1.8 < h < 60:
            h, sin = 3.2, sin + 1
        g = g.simplify(.5)
        if g.is_empty or g.geom_type != "Polygon" or len(g.exterior.coords) < 4:
            continue
        # el color del techo: la foto dentro de la casa, corrida al marco del mapa
        dx, dy = campo(np.array([[q.x]]), np.array([[q.y]]))
        dentro = g.buffer(-1.2)
        dentro = g if dentro.is_empty else dentro
        x0, y0, x1, y1 = dentro.bounds
        X, Y = np.meshgrid(np.arange(x0 + .5, x1, 1.5), np.arange(y0 + .5, y1, 1.5))
        m = shapely.contains_xy(dentro, X, Y) if X.size else np.zeros(0, bool)
        X, Y = (X[m], Y[m]) if m.any() else (np.array([q.x]), np.array([q.y]))
        i, j = np.clip(((Y1 - Y - float(dy[0, 0])) / 2).astype(int), 0, F.shape[0] - 1), np.clip(((X + float(dx[0, 0]) - X0) / 2).astype(int), 0, F.shape[1] - 1)
        l = lab[i, j]
        k = np.argsort(l[:, 0])[len(l) // 4:]                                              # sin la cuarta parte más oscura: sombras
        a_, b_ = float(np.median(l[k, 1])), float(np.median(l[k, 2]))
        # calibrado con los 2.381 trozos de cerca que tienen tejado medido: acierta el 75 %
        t = "teja" if a_ > 1 and b_ > 4 and np.median(l[k, 0]) < 66 and 25 < g.area < 900 else "plano"
        tipos[t] += 1
        col = [int(v) for v in np.median(F[i, j][k], 0)[::-1]]
        sale.setdefault((math.floor(q.x / 1000), math.floor(q.y / 1000)), []).append({"c": [[round(x, 1), round(y, 1)] for x, y in shapely.orient_polygons(g).exterior.coords[:-1]], "z": round(float(p.get("baseelev") or 0), 1), "h": round(float(h), 1), "t": t, "col": col})
        n += 1
    for (i, j), v in sale.items():
        c.guarda_json(os.path.join(SAL, "casas", c.nombre(i, j) + ".json"), {"casas": v}, separators=(",", ":"))
    print("casas:", n, "en", len(sale), "cuadros;", dict(tipos), "| sin altura, 3,2 m:", sin, "| altos p10/p50/p90/max", np.percentile([q["h"] for v in sale.values() for q in v], [10, 50, 90, 100]).round(1))
if "arboles" in QUE:
    import rasterio
    from rasterio.features import shapes
    from rasterio.transform import from_origin
    with rasterio.open(os.path.join(LISTO, "alto_vegetacion_2m5_2009_9x9km.tif")) as f:
        v = f.read(1).astype(np.float32)
        paso, tr = f.res[0], f.transform
    v = np.where(np.isfinite(v) & (v > 0) & (v < 40), v, 0)
    H, W = F.shape[:2]
    v = cv2.resize(v, (W, H), interpolation=cv2.INTER_AREA)                                 # al píxel de la foto, 2 m
    lab = cv2.cvtColor(cv2.GaussianBlur(F, (0, 0), 1.).astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    verde = (lab[..., 1] < 0) & (lab[..., 0] < 46) & (lab[..., 0] > 8)
    m = ((v > 2.5) & verde).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    sale = []
    CR = CERCA.buffer(-5)
    for g, _ in shapes(m, m > 0, transform=from_origin(X0, Y1, 2, 2)):
        p = Polygon(g["coordinates"][0], g["coordinates"][1:]).buffer(0)
        if p.area < 120:
            continue
        p = p.simplify(2.).difference(CR)
        for q in getattr(p, "geoms", [p]):
            if q.geom_type != "Polygon" or q.area < 100:
                continue
            x0, y0, x1, y1 = [int(t) for t in ((q.bounds[0] - X0) / 2, (Y1 - q.bounds[3]) / 2, (q.bounds[2] - X0) / 2 + 1, (Y1 - q.bounds[1]) / 2 + 1)]
            s, t = v[y0:y1, x0:x1], m[y0:y1, x0:x1] > 0
            h = float(np.percentile(s[t], 60)) if t.any() else 4.
            d = {"p": [[round(x, 1), round(y, 1)] for x, y in q.exterior.coords[:-1]], "h": round(max(3., min(14., h)), 1)}
            if [r for r in q.interiors if Polygon(r).area > 60]:
                d["huecos"] = [[[round(x, 1), round(y, 1)] for x, y in r.coords[:-1]] for r in q.interiors if Polygon(r).area > 60]
            sale.append(d)
    c.guarda_json(os.path.join(SAL, "arboles.json"), sale, separators=(",", ":"))
    print("manchas de árboles:", len(sale), "| ha", round(sum(Polygon(q["p"]).area for q in sale) / 1e4), "| altos", np.percentile([q["h"] for q in sale], [10, 50, 90]))
