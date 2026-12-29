# -*- coding: utf-8 -*-
"""Los árboles, uno a uno: el sitio y la copa salen de la foto de 2025; la altura, del láser de 2016-17 y, si el árbol es más nuevo, de su sombra.

1. Lo verde oscuro con grano es copa (el césped es claro y liso; la sombra no es verde).
2. Una mancha suelta es un árbol. Una masa se parte por sus copas: cada una tiene un centro alejado del borde y un lado con sol.
3. Altura: el punto alto del láser dentro de la copa. Sin láser: el largo de la sombra (sol.py). Sin sombra limpia: lo corriente para esa copa.
Uso: python -I arboles.py tx0 ty0 tx1 ty1        escribe datos\\arboles\\<tx>_<ty>.json y bajado\\limpio\\arboles.json (con todo lo medido)
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import calles as K
import numpy as np
import cv2
cv2.setNumThreads(4)
import shapely
from scipy import ndimage as nd
from skimage.segmentation import watershed
from skimage.feature import peak_local_max
from shapely.geometry import Point, Polygon, box
from shapely.strtree import STRtree
from tiras import Foto
from terreno import Terreno
from tejados import nube

r = .25
MARGEN = 14


def sig(x):
    return 1 / (1 + np.exp(-np.clip(x, -30, 30)))


class Vista:
    """La foto de una tesela, con sus colores medidos y la máscara de copas."""
    def __init__(s, foto, i, j):
        s.x0, s.y1 = i * 250 - MARGEN, j * 250 + 250 + MARGEN
        n = int((250 + 2 * MARGEN) / r)
        X, Y = np.meshgrid(s.x0 + (np.arange(n) + .5) * r, s.y1 - (np.arange(n) + .5) * r)
        s.X, s.Y = X, Y
        im = sum(foto.color(X + dx, Y + dy).astype(np.float32) for dx in (-r / 4, r / 4) for dy in (-r / 4, r / 4)) / 4
        lab = cv2.cvtColor(im / 255, cv2.COLOR_BGR2LAB)
        s.L = lab[..., 0]
        g = lambda q, m: cv2.GaussianBlur(q, (0, 0), m / r)
        s.Ls, s.a, s.b = g(s.L, .3), g(lab[..., 1], .55), g(lab[..., 2], .55)
        m1 = g(s.L, .7)
        s.grano = np.sqrt(np.maximum(g(s.L ** 2, .7) - m1 ** 2, 0))
        verde = sig((-s.a - .9) / .45) * sig((s.b + 2.0) / .6) * sig((51 - s.Ls) / 2.5)
        cesped = (s.Ls > 39) & (s.grano < 2.4) & (s.a < -2.5)                 # liso y claro: hierba, natural o de plástico
        s.verde = np.where(cesped, 0, verde)
        m = s.verde > .5
        m = nd.binary_opening(nd.binary_closing(m, iterations=1), structure=np.ones((3, 3)))
        # el lado en sombra de la propia copa: muy oscuro, pegado a lo verde, y sin el tono morado de la sombra en el suelo
        lado = (s.Ls < 33) & (s.a < .6)
        m2 = nd.binary_propagation(m, mask=m | lado) & nd.binary_dilation(m, iterations=int(1.6 / r))
        m = nd.binary_fill_holes(nd.binary_closing(m | m2, iterations=2)) if False else nd.binary_closing(m | m2, iterations=2)
        s.copa = nd.binary_opening(m, iterations=1)

    def pix(s, x, y):
        return (s.y1 - y) / r - .5, (x - s.x0) / r - .5


def copas(v):
    """-> [(x, y, radio, en_masa)]"""
    d = nd.distance_transform_edt(v.copa) * r
    zona, n = nd.label(v.copa)
    area = np.bincount(zona.ravel()) * r * r
    brillo = cv2.GaussianBlur(v.L, (0, 0), 1.1 / r) - cv2.GaussianBlur(v.L, (0, 0), 3.2 / r)
    # el sol viene del este-sureste: la parte clara de cada copa cae a ese lado; se corre hacia el centro
    brillo = nd.shift(brillo, (-.35 / r, -.6 / r), order=1, mode="nearest")
    f = np.minimum(d, 3.0) + np.where(area[zona] > 90, .22, .06) * np.clip(brillo, -4, 4)
    f = cv2.GaussianBlur(f.astype(np.float32), (0, 0), .45 / r)
    f[~v.copa] = 0
    p = peak_local_max(f, min_distance=int(1.25 / r), threshold_abs=.55, labels=zona, exclude_border=False)
    # en las masas, copas de pino: no hay dos a menos de 2,6 m
    orden = np.argsort(-f[p[:, 0], p[:, 1]])
    ya = []
    for k in orden:
        i, j = p[k]
        sep = 2.7 if area[zona[i, j]] > 260 else 1.9 if area[zona[i, j]] > 60 else 1.4
        if all((i - a) ** 2 + (j - b) ** 2 > (max(sep, .75 * d[a, b]) / r) ** 2 for a, b in ya if abs(a - i) * r < 5 and abs(b - j) * r < 5):
            ya.append((i, j))
    if not ya:
        return []
    m = np.zeros(v.copa.shape, np.int32)
    for k, (i, j) in enumerate(ya):
        m[i, j] = k + 1
    w = watershed(-f, m, mask=v.copa)
    s = []
    ar = np.bincount(w.ravel(), minlength=len(ya) + 1) * r * r
    cen = nd.center_of_mass(np.ones_like(w), w, np.arange(1, len(ya) + 1))
    for k, (ci, cj) in enumerate(cen):
        A = ar[k + 1]
        if A < 1.6:
            continue
        R = math.sqrt(A / math.pi)
        z = area[zona[ya[k][0], ya[k][1]]]
        i, j = ya[k]
        # larga y estrecha: un seto, no un árbol
        q = np.argwhere(w == k + 1)
        e = np.sqrt(np.maximum(np.linalg.eigvalsh(np.cov(q.T)), 1e-6)) if len(q) > 8 else np.array([1., 1.])
        s.append(dict(x=float(v.X[0, 0] + cj * r), y=float(v.Y[0, 0] - ci * r), R=R * (1.12 if z > 260 else 1.04), masa=bool(z > 260), larga=float(e[1] / e[0]), d=float(d[i, j]),
                      L=float(v.Ls[w == k + 1].mean()), a=float(v.a[w == k + 1].mean()), b=float(v.b[w == k + 1].mean()), grano=float(v.grano[w == k + 1].mean())))
    return s


def sombra(v, t, sol, libre):
    """Hasta dónde llega lo oscuro desde el centro de la copa hacia donde cae la sombra -> altura, o None si no se ve limpia."""
    if sol is None or t["masa"]:
        return None
    S = np.arange(0, 16, r / 2)
    u = np.array([sol["ux"], sol["uy"]])
    n = np.array([-u[1], u[0]])
    P = []
    for o in (-.35, 0, .35):
        q = np.array([t["x"], t["y"]]) + n * o * t["R"] + u * S[:, None]
        i, j = v.pix(q[:, 0], q[:, 1])
        P.append(nd.map_coordinates(v.Ls, [i, j], order=1, mode="nearest"))
        if o == 0:
            en = shapely.contains_xy(libre, q[:, 0], q[:, 1])
    L = np.median(P, 0)
    k0 = int(t["R"] * .9 / (r / 2))
    fuera = np.nonzero(L[k0:] > 47)[0]
    if not len(fuera):
        return None
    k = k0 + fuera[0]
    if not en[k0:k + 1].all():                    # cae encima de una casa o una tapia: no vale
        return None
    lejos = S[k] - r / 4
    # copa redonda de radio R con el centro a h: la punta de la sombra está a h·cot + R/sen(el)
    cot = sol["cot"]
    hc = (lejos - t["R"] * math.sqrt(1 + cot * cot) * .92) / cot
    h = hc + t["R"] * .85
    return h if .8 < h < 16 else None


if __name__ == "__main__":
    tx0, ty0, tx1, ty1 = [int(q) for q in sys.argv[1:5]]
    s, o = K.lee()
    foto, Z = Foto(encajada=False), Terreno()              # la foto tal cual y el láser casan entre sí; al escribir se llevan al mapa
    xyz, cl = nube()
    h_ = xyz[:, 2] - Z(xyz[:, 0], xyz[:, 1])
    alto = (h_ > 1.0) & (h_ < 26)
    xy, hp, cp = xyz[alto, :2], h_[alto], cl[alto]
    T = STRtree(shapely.points(xy))
    f = os.path.join(c.BAJADO, "limpio", "sol.json")
    sol = c.lee_json(f) if os.path.exists(f) else None
    casas_ = [g for ref, v in s["partes"].items() for p in v if p["plantas"] > 0 for g in K.partes(p["g"])]
    TC = STRtree(casas_)
    osm = np.array([(v["x"], v["y"]) for v in o["nodos"].values() if v["tags"].get("natural") == "tree"])
    todos = []
    for i, j in c.teselas(tx0, ty0, tx1, ty1):
        if "--solo-nuevas" not in sys.argv or (i, j) not in c.VIEJAS:
            v = Vista(foto, i, j)
            q = box(i * 250 - MARGEN, j * 250 - MARGEN, i * 250 + 250 + MARGEN, j * 250 + 250 + MARGEN)
            casas = shapely.union_all([casas_[k] for k in TC.query(q, predicate="intersects")])
            shapely.prepare(casas)
            libre = q.difference(casas.buffer(.3))
            shapely.prepare(libre)
            for t in copas(v):
                if not (i * 250 <= t["x"] < i * 250 + 250 and j * 250 <= t["y"] < j * 250 + 250):
                    continue
                p = Point(t["x"], t["y"])
                if casas.contains(p) and casas.exterior.distance(p) > .8 if casas.geom_type == "Polygon" else casas.contains(p):
                    d = shapely.distance(casas.boundary, p)
                    if d > 1.0:
                        continue                              # verde en un tejado: musgo o toldo
                k = T.query(p.buffer(max(1.0, t["R"] * .85)), predicate="contains")
                k = k[(cp[k] != 6) | (hp[k] > 1.5)]
                veg = k[np.isin(cp[k], (3, 4, 5, 1))]
                t["laser"] = float(np.sort(hp[veg])[-max(1, len(veg) // 12) - (1 if len(veg) > 8 else 0)]) if len(veg) >= 2 else None
                t["n_laser"] = int(len(veg))
                t["sombra"] = sombra(v, t, sol, libre)
                t["osm"] = bool(len(osm) and np.hypot(osm[:, 0] - t["x"], osm[:, 1] - t["y"]).min() < 2.6)
                t["tesela"] = (i, j)
                todos.append(t)
            print((i, j), sum(t["tesela"] == (i, j) for t in todos), flush=True)
    c.guarda_json(os.path.join(c.BAJADO, "limpio", "arboles_vistos_%s.json" % (sys.argv[5] if len(sys.argv) > 5 else "todo")), todos, separators=(",", ":"))
    print(len(todos), "copas | con láser", sum(t["laser"] is not None for t in todos), "| con sombra", sum(t["sombra"] is not None for t in todos), "| en masa", sum(t["masa"] for t in todos))
    d = np.array([(t["laser"], t["sombra"]) for t in todos if t["laser"] and t["sombra"] and t["n_laser"] >= 3])
    if len(d) > 5:
        print("sombra menos láser: mediana %.2f, dispersión %.2f (%d árboles)" % (np.median(d[:, 1] - d[:, 0]), np.median(np.abs(d[:, 1] - d[:, 0] - np.median(d[:, 1] - d[:, 0]))) * 1.48, len(d)))
