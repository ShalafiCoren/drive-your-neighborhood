# -*- coding: utf-8 -*-
"""Las barcas fondeadas y las sombrillas de la playa, una a una, de la foto -> bajado\\limpio\\playa_vista.json. Uso: python -I barcas.py salida.jpg"""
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
from tiras import Foto

M = c.lee_json(os.path.join(c.DATOS, "mar.json"))
mar = Polygon(M["poligonos"][0][0], M["poligonos"][0][1:]).buffer(0)
foto, k = Foto(), 8.0
sale = {"barcas": [], "sombrillas": []}
hojas = []
import calles as K
s, o = K.lee()
muelles = unary_union([Polygon(v["xy"]).buffer(1.5) if len(v["xy"]) > 3 else shapely.LineString(v["xy"]).buffer(3) for v in o["vias"].values() if v["tags"].get("man_made") == "pier"])
for x0, y0, x1, y1 in ((880, -1200, 1130, -950), (930, -1010, 1230, -800)):
    X, Y = np.meshgrid(np.arange(x0, x1, 1 / k), np.arange(y1, y0, -1 / k))
    im = foto.color(X, Y)
    lab = cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    en = np.zeros(X.shape, np.uint8)
    q = mar.buffer(-1.2).difference(muelles).intersection(box(x0, y0, x1, y1))
    for g in getattr(q, "geoms", [q]):
        cv2.fillPoly(en, [np.round((np.array(g.exterior.coords) - (x0, y1)) * (k, -k)).astype(np.int32)], 1)
        for h in g.interiors:
            cv2.fillPoly(en, [np.round((np.array(h.coords) - (x0, y1)) * (k, -k)).astype(np.int32)], 0)
    claro = ((lab[..., 0] > 47) | (np.hypot(lab[..., 1], lab[..., 2] + 6) > 16)) & (en > 0)
    claro = cv2.morphologyEx(claro.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, z, st, _ = cv2.connectedComponentsWithStats(claro)
    for i in range(1, n):
        A = st[i, 4] / k / k
        if not 3.2 < A < 60:
            continue
        a, b = np.nonzero(z == i)
        P = np.stack([X[a, b], Y[a, b]], 1)
        m = P.mean(0)
        w, v = np.linalg.eigh(np.cov((P - m).T))
        u = v[:, 1]
        t, r = (P - m) @ u, (P - m) @ v[:, 0]
        largo, ancho = np.ptp(t), np.ptp(r)
        if largo < 2.8 or largo / max(ancho, .1) < 1.35 or A / (largo * ancho) < .5:
            continue
        # la proa es la punta más fina
        f = [np.ptp(r[(t * s_) > .30 * largo]) if ((t * s_) > .30 * largo).sum() > 5 else 9 for s_ in (1, -1)]
        u = u if f[0] < f[1] else -u
        if any(math.hypot(m[0] - q["x"], m[1] - q["y"]) < 2 for q in sale["barcas"]):
            continue
        col = np.median(im[a, b][lab[a, b, 0] > np.percentile(lab[a, b, 0], 40)], 0)
        sale["barcas"].append(dict(x=round(float(m[0]), 2), y=round(float(m[1]), 2), rumbo=round(math.degrees(math.atan2(u[0], u[1])) % 360, 1), largo=round(float(largo), 1), ancho=round(float(ancho), 1), color="#%02x%02x%02x" % tuple(int(q) for q in col[::-1])))
        cv2.drawContours(im, cv2.findContours((z == i).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], -1, (0, 0, 255), 1)
        p = ((m - (x0, y1)) * (k, -k)).astype(int)
        cv2.arrowedLine(im, tuple(int(v_) for v_ in p), tuple(int(v_) for v_ in p + (u * (k, -k) * largo * .7).astype(int)), (0, 255, 255), 1)
    hojas.append(cv2.resize(im, None, fx=.55, fy=.55, interpolation=cv2.INTER_AREA))
c.guarda_json(os.path.join(c.BAJADO, "limpio", "playa_vista.json"), sale, indent=0)
print(len(sale["barcas"]), "barcas; largos", np.percentile([q["largo"] for q in sale["barcas"]], [5, 50, 95]).round(1))
h = max(i.shape[0] for i in hojas)
cv2.imencode(".jpg", np.hstack([cv2.copyMakeBorder(i, 0, h - i.shape[0], 0, 6, cv2.BORDER_CONSTANT) for i in hojas]), [1, 88])[1].tofile(sys.argv[1])
