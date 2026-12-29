# -*- coding: utf-8 -*-
"""Los coches aparcados que se ven en la foto, para saber dónde está de verdad el bordillo: un coche no aparca encima de la acera.

La medida del bordillo (bordes.py) a veces toma por acera la franja de aparcar, porque su suelo es más claro que el del centro de la calle.
Aquí se buscan los coches de toda la calle y se mira a cuántos metros de la línea de parcela está su costado.
No se guarda ni el color ni nada que diga de quién es: solo el sitio, y es un dato interno.

Sale bajado\\limpio\\coches.json: [{x, y, largo, ancho, giro, trozo, u0, u1}] (trozo = índice en bordes.json; u0, u1 = del costado de la tapia al
de la calzada, en metros desde la línea de parcela). Uso: python -I coches.py tx0 ty0 tx1 ty1"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import cv2
import numpy as np
import shapely
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree
from tiras import Foto
cv2.setNumThreads(4)

K = .125
SOMBRA = (-.88, .47)


def capa(nombre, i, j, solo=None):
    f = os.path.join(c.DATOS, nombre, c.nombre(i, j) + ".json")
    return unary_union([Polygon(q["poligono"][0], q["poligono"][1:]).buffer(0) for q in (c.lee_json(f) if os.path.exists(f) else []) if solo is None or solo(q)])


def mascara(g, i, j, n):
    m = np.zeros((n, n), np.uint8)
    for p in shapely.get_parts(g):
        if p.geom_type == "Polygon":
            for k, a in enumerate([p.exterior, *p.interiors]):
                q = np.asarray(a.coords)
                cv2.fillPoly(m, [np.round(np.c_[(q[:, 0] - i * 250) / K, (j * 250 + 250 - q[:, 1]) / K]).astype(np.int32)], 0 if k else 255)
    return m


if __name__ == "__main__":
    B = c.lee_json(os.path.join(c.BAJADO, "limpio", "bordes.json"))
    lin = shapely.linestrings(np.array([[q["a"], q["b"]] for q in B]))
    arb = STRtree(lin)
    foto, sale = Foto(), []
    T = c.teselas(*[int(v) for v in sys.argv[1:5]])
    for i, j in T:
        n = int(250 / K)
        cal, ace = capa("calzadas", i, j, lambda q: q["firme"] != "tierra"), capa("aceras", i, j, lambda q: q["tipo"].startswith("baldosa"))
        if cal.is_empty:
            continue
        q = (np.arange(n) + .5) * K
        X, Y = np.meshgrid(i * 250 + q, j * 250 + 250 - q)
        im = foto.color(X, Y)
        lab = cv2.cvtColor(cv2.GaussianBlur(im, (0, 0), 1.0), cv2.COLOR_BGR2LAB).astype(np.float32)
        x = np.zeros((n, n), np.uint8)
        for g in (cal, ace):
            m = mascara(g, i, j, n) > 0
            w = (m & (lab[..., 0] > 95)).astype(np.float32)
            den = cv2.boxFilter(w, -1, (71, 71)) + 1e-4
            med = np.stack([cv2.boxFilter(lab[..., k] * w, -1, (71, 71)) / den for k in range(3)], -1)
            d = lab - med
            verde = (d[..., 1] < -5) & (lab[..., 2] > 126)
            dif = np.sqrt((d[..., 0] * .8) ** 2 + (d[..., 1] * 1.6) ** 2 + (d[..., 2] * 1.4) ** 2)
            x |= ((dif > 24) & m & ~verde).astype(np.uint8)
        x = cv2.morphologyEx(x, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        x = cv2.morphologyEx(x, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
        k, eti, st, ce = cv2.connectedComponentsWithStats(x)
        for a in range(1, k):
            if not 4.0 / K ** 2 < st[a, 4] < 15 / K ** 2:
                continue
            ys, xs = np.nonzero(eti[st[a, 1]:st[a, 1] + st[a, 3], st[a, 0]:st[a, 0] + st[a, 2]] == a)
            (_, (u, v), g) = cv2.minAreaRect(np.c_[xs, ys].astype(np.float32))
            g = math.radians(-(g + (90 if v > u else 0)))
            u, v = max(u, v) * K, min(u, v) * K
            if not (3.2 < u < 6.4 and 1.35 < v < 3.1 and u / v > 1.45 and st[a, 4] * K * K > .62 * u * v):
                continue
            P = np.c_[i * 250 + (st[a, 0] + xs[::5]) * K, j * 250 + 250 - (st[a, 1] + ys[::5]) * K]
            m = P.mean(0)
            t = [w for w in arb.query(shapely.Point(m), predicate="dwithin", distance=9) if (m - B[w]["a"]) @ np.array(B[w]["n"]) > -.5]
            if not t:
                continue
            w = int(min(t, key=lambda w: lin[w].distance(shapely.Point(m))))
            N = np.array(B[w]["n"])
            U = (P - B[w]["a"]) @ N
            u0, u1 = np.percentile(U, 3), np.percentile(U, 97)
            cruz = abs(math.cos(g) * N[0] + math.sin(g) * N[1])           # 0 = en línea con la calle, 1 = de punta
            sale.append({"x": round(float(m[0]), 1), "y": round(float(m[1]), 1), "largo": round(u, 1), "ancho": round(v, 1), "giro": round(math.degrees(g) % 180), "trozo": w, "u0": round(float(u0), 2), "u1": round(float(u1), 2),
                         "cruz": round(cruz, 2), "sombra": round(max(0., -float(N @ SOMBRA)) * .8, 2), "bordillo": B[w].get("ancho")})
        print(i, j, len(sale), flush=True)
    c.guarda_json(os.path.join(c.BAJADO, "limpio", "coches.json"), sale)
    D = np.array([q["bordillo"] - q["u0"] - q["sombra"] for q in sale if q["bordillo"] and q["cruz"] < .4])
    print(len(sale), "coches; en línea", len(D), "| bordillo menos costado:", np.histogram(D, np.arange(-4, 5.1, .5))[0].tolist(), "de -4 a 5 cada 0,5")
