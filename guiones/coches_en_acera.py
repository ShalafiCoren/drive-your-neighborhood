# -*- coding: utf-8 -*-
"""Busca aceras que en realidad son sitio de aparcar: trozos de acera ancha con coches encima en la foto.
Un coche: mancha de 5 a 13 m2, de 3,2 a 5,8 m de largo y 1,4 a 2,6 de ancho, que se sale del color corriente de esa acera y no es verde.
Sale una lista de sitios con dos coches o más, y una hoja con cada uno. Uso: python -I coches_en_acera.py tx0 ty0 tx1 ty1 salida_"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import cv2
import numpy as np
import shapely
from shapely.geometry import MultiPoint, Polygon, box
from shapely.ops import unary_union
from tiras import Foto

import calles
tx0, ty0, tx1, ty1 = [int(v) for v in sys.argv[1:5]]
foto, K = Foto(), .125
_s, _ = calles.lee()
FI = [p["g"] for p in _s["parcelas"].values() if not calles.es_via(p["ref"])]
arb = shapely.STRtree(FI)
L = []
for i, j in c.teselas(tx0, ty0, tx1, ty1):
    f = os.path.join(c.DATOS, "aceras", c.nombre(i, j) + ".json")
    if not os.path.exists(f):
        continue
    ac = [Polygon(q["poligono"][0], q["poligono"][1:]).buffer(0) for q in c.lee_json(f) if q["tipo"].startswith("baldosa")]
    ac = unary_union(ac)
    ancha = ac.buffer(-.8).buffer(.95)                       # donde cabe un coche a lo ancho
    if ancha.is_empty:
        continue
    n = int(250 / K)
    q = (np.arange(n) + .5) * K
    X, Y = np.meshgrid(i * 250 + q, j * 250 + 250 - q)
    im = foto.color(X, Y)
    pix = lambda g: [np.round(np.c_[(np.asarray(a.coords)[:, 0] - i * 250) / K, (j * 250 + 250 - np.asarray(a.coords)[:, 1]) / K]).astype(np.int32) for a in [g.exterior, *g.interiors]]
    m = np.zeros((n, n), np.uint8)
    for g in shapely.get_parts(ancha):
        if g.geom_type == "Polygon" and g.area > 6:
            p = pix(g)
            cv2.fillPoly(m, [p[0]], 255)
            for a in p[1:]:
                cv2.fillPoly(m, [a], 0)
    lab = cv2.cvtColor(cv2.GaussianBlur(im, (0, 0), 1.0), cv2.COLOR_BGR2LAB).astype(np.float32)
    # el color corriente de la acera, alrededor: media de los claros
    w = (m > 0).astype(np.float32)
    S = 61
    cla = w * (lab[..., 0] > 95)
    den = cv2.boxFilter(cla, -1, (S, S)) + 1e-4
    med = np.stack([cv2.boxFilter(lab[..., k] * cla, -1, (S, S)) / den for k in range(3)], -1)
    d = lab - med
    verde = (d[..., 1] < -5) | ((lab[..., 0] < 70) & (lab[..., 1] < 127))
    dif = np.sqrt((d[..., 0] * .8) ** 2 + (d[..., 1] * 1.6) ** 2 + (d[..., 2] * 1.4) ** 2)
    x = ((dif > 26) & (m > 0) & ~verde).astype(np.uint8)
    x = cv2.morphologyEx(x, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    x = cv2.morphologyEx(x, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    k, eti, st, ce = cv2.connectedComponentsWithStats(x)
    for a in range(1, k):
        if not 3.5 / K ** 2 < st[a, 4] < 14 / K ** 2:
            continue
        ys, xs = np.nonzero(eti[st[a, 1]:st[a, 1] + st[a, 3], st[a, 0]:st[a, 0] + st[a, 2]] == a)
        (_, (u, v), giro) = cv2.minAreaRect(np.c_[xs, ys].astype(np.float32))
        giro = -(giro + (90 if v > u else 0)) % 180                 # del lado largo, en grados desde el este
        u, v = max(u, v) * K, min(u, v) * K
        z = eti == a
        clara = float((lab[..., 0][z] > 175).mean())
        if 2.8 < u < 6 and 1.2 < v < 2.8 and st[a, 4] * K * K > .5 * u * v:
            px, py = i * 250 + ce[a][0] * K, j * 250 + 250 - ce[a][1] * K
            pts = shapely.points(i * 250 + (st[a, 0] + xs[::7]) * K, j * 250 + 250 - (st[a, 1] + ys[::7]) * K)
            q_ = arb.query(shapely.Point(px, py), predicate="dwithin", distance=9)
            dm = shapely.distance(pts, unary_union([FI[w] for w in q_])) if len(q_) else np.array([9.])      # de la tapia al lado de acá y al de allá
            L.append((px, py, round(u, 1), round(v, 1), round(clara, 2), round(giro), round(float(np.percentile(dm, 4)), 2), round(float(np.percentile(dm, 96)), 2)))
print(len(L), "manchas de coche en aceras anchas")
P = np.array([q[:2] for q in L])
g = unary_union([shapely.Point(p).buffer(7.5) for p in P])
sale = []
for z in shapely.get_parts(g):
    s = shapely.contains_xy(z, P[:, 0], P[:, 1])
    if s.sum() >= 2:
        q = P[s]
        sale.append({"n": int(s.sum()), "caja": [round(float(v), 1) for v in (*q.min(0), *q.max(0))]})
sale.sort(key=lambda q: -q["n"])
c.guarda_json(sys.argv[5] + "sitios.json", {"sitios": sale, "coches": [[round(v, 1) for v in q] for q in L]})
print(len(sale), "sitios;", [(q["n"], q["caja"]) for q in sale[:40]])

if "--hojas" in sys.argv:
    k, lado, col, fil = 9, 34., 6, 4
    n = int(lado * k)
    A = {}
    def capa(nombre, i, j):
        if (nombre, i, j) not in A:
            f = os.path.join(c.DATOS, nombre, c.nombre(i, j) + ".json")
            A[nombre, i, j] = c.lee_json(f) if os.path.exists(f) else []
        return A[nombre, i, j]
    for h in range(0, len(sale), col * fil):
        im = np.zeros((fil * (n + 4), col * (n + 4), 3), np.uint8)
        for w, q in enumerate(sale[h:h + col * fil]):
            mx, my = (q["caja"][0] + q["caja"][2]) / 2, (q["caja"][1] + q["caja"][3]) / 2
            X, Y = np.meshgrid(mx - lado / 2 + (np.arange(n) + .5) / k, my + lado / 2 - (np.arange(n) + .5) / k)
            z = cv2.convertScaleAbs(foto.color(X, Y), alpha=1.2, beta=0)
            for cual, colr in (("aceras", (60, 230, 60)), ("calzadas", (255, 90, 40))):
                for i in range(int((mx - lado / 2) // 250), int((mx + lado / 2) // 250) + 1):
                    for j in range(int((my - lado / 2) // 250), int((my + lado / 2) // 250) + 1):
                        for p in capa(cual, i, j):
                            for a in p["poligono"]:
                                cv2.polylines(z, [np.round(np.c_[(np.array(a)[:, 0] - mx + lado / 2) * k, (my + lado / 2 - np.array(a)[:, 1]) * k]).astype(np.int32)], True, colr, 1)
            for p in L:
                if abs(p[0] - mx) < lado / 2 and abs(p[1] - my) < lado / 2:
                    cv2.circle(z, (int((p[0] - mx + lado / 2) * k), int((my + lado / 2 - p[1]) * k)), 4, (0, 0, 255), 1)
            for co, gr in (((0, 0, 0), 3), ((255, 255, 255), 1)):
                cv2.putText(z, "%d (%.0f, %.0f)" % (h + w, mx, my), (4, 14), 0, .42, co, gr, cv2.LINE_AA)
            y0, x0 = (w // col) * (n + 4) + 2, (w % col) * (n + 4) + 2
            im[y0:y0 + n, x0:x0 + n] = z
        cv2.imencode(".jpg", im, [1, 88])[1].tofile("%shoja%d.jpg" % (sys.argv[5], h // (col * fil)))
