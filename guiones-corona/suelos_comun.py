# -*- coding: utf-8 -*-
"""Lo que comparten los guiones de suelos: fotos, polígonos de OSM y pintar una comprobación."""
import os
import sys
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "guiones"))
import comun as c
import cv2
import numpy as np
import shapely
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import linemerge, polygonize, unary_union
cv2.setNumThreads(3)
X0, Y0, X1, Y1 = c.R3[0] - c.E0, c.R3[1] - c.N0, c.R3[2] - c.E0, c.R3[3] - c.N0          # -4000, -5000, 5000, 4000
TODO = box(X0, Y0, X1, Y1)
SAL = os.path.join(c.DATOS, "corona")
VER = os.path.join(c.MIRAR, "suelos")
LISTO = os.path.join(c.BAJADO, "lidar", "listo")
os.makedirs(VER, exist_ok=True)
COLOR = {"cultivo_arbolado": (0, 120, 0), "cultivo": (90, 220, 60), "barbecho": (190, 140, 80), "invernadero": (240, 240, 255), "salina": (255, 150, 200), "playa": (255, 230, 120),
         "base_aerea": (120, 120, 200), "pista": (60, 60, 60), "matorral": (150, 160, 60), "pinar": (0, 70, 40), "solar": (220, 100, 40), "parque": (0, 230, 150), "deportivo": (255, 0, 160),
         "golf": (170, 255, 0), "cementerio": (130, 0, 130), "camping": (0, 160, 160), "industrial": (110, 110, 130), "urbano": (235, 70, 70), "balsa": (0, 90, 255), "rambla": (120, 80, 40),
         "tierra": (215, 190, 160), "marisma": (100, 130, 130), "agua": (0, 40, 160)}


def partes(g):
    if g is None or g.is_empty:
        return []
    if g.geom_type == "Polygon":
        return [g]
    return [p for q in getattr(g, "geoms", []) for p in partes(q)]


def foto2():
    """La foto de 2 m de los 9 x 9 km, BGR, fila 0 = norte (copiada de lejos.foto_lejos)."""
    f = os.path.join(c.BAJADO, "limpio", "foto2m_suelos.npy")
    if os.path.exists(f):
        return np.load(f, mmap_mode="r")
    a = np.zeros((4500, 4500, 3), np.uint8)
    for e in range(c.R3[0], c.R3[2], 3000):
        for n in range(c.R3[1], c.R3[3], 3000):
            g = os.path.join(c.BAJADO, "pnoa_lejos", "%d_%d.jpg" % (e, n))
            if not os.path.exists(g):
                for e1 in range(e, e + 3000, 1000):
                    for n1 in range(n, n + 3000, 1000):
                        h = os.path.join(c.BAJADO, "pnoa_lejos_1km", "%d_%d.jpg" % (e1, n1))
                        i, j = (c.R3[3] - n1 - 1000) // 2, (e1 - c.R3[0]) // 2
                        if os.path.exists(h):
                            a[i:i + 500, j:j + 500] = cv2.resize(cv2.imdecode(np.fromfile(h, np.uint8), 1), (500, 500), interpolation=cv2.INTER_AREA)
                continue
            i, j = (c.R3[3] - n - 3000) // 2, (e - c.R3[0]) // 2
            a[i:i + 1500, j:j + 1500] = cv2.imdecode(np.fromfile(g, np.uint8), 1)
    np.save(f, a)
    return a


def anillos(lineas):
    """Polígonos cerrados con trozos de línea (los miembros de una relación)."""
    m = linemerge([LineString(l) for l in lineas if len(l) > 1]) if lineas else None
    return list(polygonize(m)) if m is not None and not m.is_empty else []


def poligonos_osm(o):
    """[(tags, geometría, id)] de vías cerradas y de relaciones multipolígono."""
    r = []
    for w in o["vias"].values():
        if w["tags"] and len(w["xy"]) > 3 and w["nodos"][0] == w["nodos"][-1]:
            g = shapely.make_valid(Polygon(w["xy"]))
            g = MultiPolygon(partes(g))
            if not g.is_empty:
                r.append((w["tags"], g, w["id"]))
    for w in o["relaciones"].values():
        if w["tags"].get("type") != "multipolygon":
            continue
        fu = [o["vias"][m["ref"]]["xy"] for m in w["miembros"] if m["type"] == "way" and m.get("role") != "inner" and m["ref"] in o["vias"]]
        de = [o["vias"][m["ref"]]["xy"] for m in w["miembros"] if m["type"] == "way" and m.get("role") == "inner" and m["ref"] in o["vias"]]
        a = unary_union([p.buffer(0) for p in anillos(fu)])
        if a.is_empty:
            continue
        b = unary_union([p.buffer(0) for p in anillos(de)])
        r.append((w["tags"], MultiPolygon(partes(a.difference(b))), -w["id"]))
    return r


import functools


@functools.lru_cache(1)
def mar2():
    """El mar dentro de los 9 x 9 km. Es el de datos\\mar.json menos la tierra que ahí falta: las Encañizadas y la punta de La Manga, al sureste,
    sacadas de la línea de costa de OSM (la tierra queda a la izquierda de cada línea)."""
    import pickle
    import coronas as Q
    m = Q.mar().intersection(TODO)
    z = box(3900, Y0, X1, -2560)
    o = pickle.load(open(os.path.join(c.BAJADO, "limpio", "osm.pkl"), "rb"))
    L = [LineString(v["xy"]) for v in o["vias"].values() if v["tags"].get("natural") == "coastline" and len(v["xy"]) > 1]
    L = [l.intersection(z) for l in L if l.intersects(z)]
    L = [q for l in L for q in getattr(l, "geoms", [l]) if q.geom_type == "LineString" and q.length > 0]
    caras = list(polygonize(shapely.union_all(np.array(L + [z.boundary], object), grid_size=.05)))
    T = shapely.STRtree(caras)
    voto = np.zeros(len(caras))
    for l in L:
        p = np.array(l.coords)
        d = np.diff(p, axis=0)
        n = np.hypot(*d.T)
        ok = n > .3
        q, u = ((p[:-1] + p[1:]) / 2)[ok], (d / np.maximum(n, 1e-6)[:, None])[ok]
        for s_ in (1, -1):                                                 # 1 = izquierda, tierra
            i, j = T.query(shapely.points(q + s_ * .25 * np.stack([-u[:, 1], u[:, 0]], 1)), predicate="within")
            np.add.at(voto, j, s_ * n[ok][i])
    tierra = unary_union([g for g, v in zip(caras, voto) if v > 0])
    r = MultiPolygon(partes(shapely.difference(m, tierra, grid_size=.05)))
    r = MultiPolygon([p for p in r.geoms if p.area > 25])
    shapely.prepare(r)
    return r


@functools.lru_cache(2)
def cuadro1(f):
    return cv2.imdecode(np.fromfile(f, np.uint8), 1)


def foto1(x0, y0, x1, y1, k=1.0):
    """La foto buena (0,244 m) de un rectángulo local, a k metros por píxel, BGR. Lo que no está bajado sale de la de 2 m."""
    W, H = int(round((x1 - x0) / k)), int(round((y1 - y0) / k))
    F = foto2()
    X, Y = np.meshgrid(x0 + (np.arange(W) + .5) * k, y1 - (np.arange(H) + .5) * k)
    a = cv2.remap(np.asarray(F[max(0, int((Y1 - y1) / 2) - 3):int((Y1 - y0) / 2) + 4, max(0, int((x0 - X0) / 2) - 3):int((x1 - X0) / 2) + 4]),
                  ((X - X0) / 2 - .5 - max(0, int((x0 - X0) / 2) - 3)).astype(np.float32), ((Y1 - Y) / 2 - .5 - max(0, int((Y1 - y1) / 2) - 3)).astype(np.float32), cv2.INTER_LINEAR)
    for e in range(int(np.floor(x0 / 1000)), int(np.ceil(x1 / 1000))):
        for n in range(int(np.floor(y0 / 1000)), int(np.ceil(y1 / 1000))):
            f = os.path.join(c.BAJADO, "pnoa1000", "%d_%d.jpg" % (c.E0 + e * 1000, c.N0 + n * 1000))
            if not os.path.exists(f):
                continue
            q = cuadro1(f)
            if q is None:
                continue
            p = 1000 / q.shape[0]
            if k > p * 1.5:
                q = cv2.resize(q, None, fx=p / k, fy=p / k, interpolation=cv2.INTER_AREA)
                p = 1000 / q.shape[0]
            m = (X >= e * 1000) & (X < (e + 1) * 1000) & (Y >= n * 1000) & (Y < (n + 1) * 1000)
            b = cv2.remap(q, ((X - e * 1000) / p - .5).astype(np.float32), (((n + 1) * 1000 - Y) / p - .5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            a[m] = b[m]
    return a


def guarda_img(nombre, im, q=85):
    f = os.path.join(VER, nombre)
    cv2.imencode(os.path.splitext(f)[1], im, [1, q])[1].tofile(f)
    return f


def lineas(im, g, x0, y1, k, col, grueso=1):
    for p in partes(g):
        for r in [p.exterior, *p.interiors]:
            cv2.polylines(im, [np.round((np.array(r.coords) - (x0, y1)) * (1 / k, -1 / k)).astype(np.int32)], True, col[::-1], grueso, cv2.LINE_AA)


def pinta(sale, x0, y0, x1, y1, k, alfa=.45, im=None, bordes=True, letras=None):
    """La foto con los usos encima. `sale` = [(uso, geometría)]."""
    im = foto1(x0, y0, x1, y1, k) if im is None else im
    b = im.copy()
    t = box(x0, y0, x1, y1)
    for u, g in sale:
        if not g.intersects(t):
            continue
        for p in partes(g):
            cv2.fillPoly(b, [np.round((np.array(r.coords) - (x0, y1)) * (1 / k, -1 / k)).astype(np.int32) for r in [p.exterior, *p.interiors]], COLOR.get(u, (255, 0, 0))[::-1])
    im = cv2.addWeighted(im, 1 - alfa, b, alfa, 0)
    if bordes:
        for u, g in sale:
            if g.intersects(t):
                lineas(im, g, x0, y1, k, COLOR.get(u, (255, 0, 0)))
    return im


def leyenda(im, usos=None):
    y = 16
    for u in usos or COLOR:
        cv2.rectangle(im, (6, y - 11), (22, y + 3), COLOR[u][::-1], -1)
        cv2.putText(im, u, (27, y + 2), cv2.FONT_HERSHEY_SIMPLEX, .45, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(im, u, (27, y + 2), cv2.FONT_HERSHEY_SIMPLEX, .45, (255, 255, 255), 1, cv2.LINE_AA)
        y += 18
    return im
