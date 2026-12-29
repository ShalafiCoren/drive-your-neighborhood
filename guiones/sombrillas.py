# -*- coding: utf-8 -*-
"""Las sombrillas de colores de la playa, una a una: un círculo que no es arena, de 1 a 3 m, con su sombra al oeste-noroeste -> bajado\\limpio\\sombrillas.json. Uso: python -I sombrillas.py salida_"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import cv2
import numpy as np
from shapely.geometry import Point, Polygon
from tiras import Foto
import playa as Y

M = c.lee_json(os.path.join(c.DATOS, "mar.json"))
mar = Polygon(M["poligonos"][0][0], M["poligonos"][0][1:]).buffer(0)
arena = Polygon([*Y.MURETE, (1530, -560), (1500, -640), (1300, -760), (1190, -830), (1140, -835), (1138.3, -806)]).buffer(0).difference(mar.buffer(-3)).buffer(-1.2)
foto, k = Foto(), 10.
S = (math.sin(math.radians(298)), math.cos(math.radians(298)))
sal = []
for h, (x0, y0, x1, y1) in enumerate(((1140, -800, 1290, -640), (1280, -680, 1400, -560), (1380, -620, 1510, -530))):
    X, Y_ = np.meshgrid(np.arange(x0, x1, 1 / k), np.arange(y1, y0, -1 / k))
    im = foto.color(X, Y_)
    lab = cv2.cvtColor(cv2.GaussianBlur(im, (0, 0), 1).astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    base = cv2.resize(cv2.medianBlur(cv2.resize(im, None, fx=.2, fy=.2, interpolation=cv2.INTER_AREA), 31), (im.shape[1], im.shape[0]))
    bl = cv2.cvtColor(base.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    d = lab - bl
    raro = ((d[..., 0] > 7) | (np.hypot(d[..., 1], d[..., 2]) > 8)) & (d[..., 0] > -14)
    negro = d[..., 0] < -11
    en = np.zeros(raro.shape, np.uint8)
    for g in getattr(arena, "geoms", [arena]):
        cv2.fillPoly(en, [np.round((np.array(g.exterior.coords) - (x0, y1)) * (k, -k)).astype(np.int32)], 1)
    z = cv2.morphologyEx((raro & (en > 0)).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    n, q, st, ce = cv2.connectedComponentsWithStats(z)
    for i in range(1, n):
        A = st[i, 4] / k / k
        w, a = st[i, 2] / k, st[i, 3] / k
        if not .7 < A < 9 or max(w, a) > 4.4:
            continue
        u, v = ce[i]
        # la sombra: oscuro a 0,9-2,2 m hacia el oeste-noroeste
        r = max(negro[int(np.clip(v - S[1] * t * k, 0, z.shape[0] - 1)), int(np.clip(u + S[0] * t * k, 0, z.shape[1] - 1))] for t in np.arange(.7, 2.3, .1))
        if not r:
            continue
        m = q == i
        col = np.median(im[m], 0)
        x, y = x0 + u / k, y1 - v / k
        if any(math.hypot(x - o["x"], y - o["y"]) < 1.2 for o in sal) or any(math.hypot(x - a_, y - b_) < 2.2 for a_, b_ in Y.PAJA) or any(Polygon(g["poligono"]).buffer(1).contains(Point(x, y)) for g in Y.CASETAS):
            continue
        sal.append(dict(x=round(x, 2), y=round(y, 2), ancho=round(float(np.clip(2 * math.sqrt(A / math.pi), 1.5, 2.6)), 1), color="#%02x%02x%02x" % tuple(int(t) for t in col[::-1])))
        cv2.circle(im, (int(u), int(v)), int(k * 1.6), (0, 0, 255), 1)
    cv2.imencode(".jpg", im, [1, 88])[1].tofile("%s%d.jpg" % (sys.argv[1], h))
c.guarda_json(os.path.join(c.BAJADO, "limpio", "sombrillas.json"), sal, indent=0)
print(len(sal), "sombrillas")
