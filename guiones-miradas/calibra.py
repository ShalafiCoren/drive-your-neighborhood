# -*- coding: utf-8 -*-
"""Cuanto campo abarca una captura del paseo: dos miradas de la misma parada son la misma camara girada, asi que lo que sale en las dos
dice la focal (y si el rumbo apuntado es el de verdad). Uso: calibra.py [principio de parada]"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np
from scipy.optimize import least_squares

import alzado as A

W, H = 1400, 1100
M = A.miradas()


def R(h, p):
    h, p = math.radians(h), math.radians(p)
    F = [math.sin(h) * math.cos(p), math.cos(h) * math.cos(p), math.sin(p)]
    D = [math.cos(h), -math.sin(h), 0]
    U = [-math.sin(h) * math.sin(p), -math.cos(h) * math.sin(p), math.cos(p)]
    return np.array([D, U, F])                      # filas: derecha, arriba, delante


def pares(a, b):
    i, j = (cv2.imread(os.path.join(A.PASEO, n + ".jpg"), 0) for n in (a, b))
    s = cv2.SIFT_create(6000, contrastThreshold=.02)
    m1, m2 = np.zeros_like(i), np.zeros_like(j)
    m1[70:1040, 1000:] = 255                        # solo el borde que comparten
    m2[70:1040, :400] = 255
    k1, d1 = s.detectAndCompute(i, m1)
    k2, d2 = s.detectAndCompute(j, m2)
    if d1 is None or d2 is None or len(k1) < 8 or len(k2) < 8:
        return None
    q = cv2.BFMatcher().knnMatch(d1, d2, 2)
    g = [x for x, *y in q if y and x.distance < .72 * y[0].distance]
    if len(g) < 8:
        return None
    p, r = np.float32([k1[x.queryIdx].pt for x in g]), np.float32([k2[x.trainIdx].pt for x in g])
    _, ok = cv2.findHomography(p, r, cv2.RANSAC, 4)
    ok = ok.ravel().astype(bool)
    return p[ok], r[ok]


def rayo(x, f, c):
    v = np.c_[(x[:, 0] - W / 2) / f, -(x[:, 1] - H / 2) / f, np.ones(len(x))]
    v /= np.linalg.norm(v, axis=1)[:, None]
    return v @ c


par = []
for n in sorted(M):
    if n.endswith(("_d1", "_i1")) and n[:-1] + "2" in M and (len(sys.argv) < 2 or n.startswith(sys.argv[1])):
        q = pares(n, n[:-1] + "2")
        if q is not None and len(q[0]) >= 10:
            a, b = M[n], M[n[:-1] + "2"]
            par.append((n, a, b, *q))
print(len(par), "parejas con", [len(p[3]) for p in par])


def uno(q, x):
    f, dh, p = x
    _, a, b, u, v = q
    return (rayo(u, f, R(0, p)) - rayo(v, f, R(dh, p))).ravel() * 1000


sal = []
for q in par:
    s = least_squares(lambda x: uno(q, x), [1120, 60, q[1]["cabeceo"]], loss="soft_l1")
    f, dh, p = s.x
    sal.append((f, dh, p))
    print(q[0], "f=%.0f campo=%.1f  giro real=%.2f (apuntado %.1f)  cabeceo %.2f (apuntado %.1f)  error %.2f mrad  n=%d" % (f, 2 * math.degrees(math.atan(W / 2 / f)), dh, (q[2]["rumbo"] - q[1]["rumbo"]) % 360, p, q[1]["cabeceo"], np.median(np.abs(s.fun)), len(q[3])))
sal = np.array(sal)
print("mediana: f=%.0f campo=%.2f giro=%.2f cabeceo=%.2f" % (np.median(sal[:, 0]), 2 * math.degrees(math.atan(W / 2 / np.median(sal[:, 0]))), np.median(sal[:, 1]), np.median(sal[:, 2])))
# todas a la vez, fiandose del giro apuntado
def todo(x):
    return np.concatenate([(rayo(q[3], x[0], R(q[1]["rumbo"], q[1]["cabeceo"] + x[1])) - rayo(q[4], x[0], R(q[2]["rumbo"], q[2]["cabeceo"] + x[1]))).ravel() * 1000 for q in par])
s = least_squares(todo, [1120, 0], loss="soft_l1")
print("con el giro apuntado: f=%.0f campo=%.2f cabeceo %+.2f  error %.2f mrad" % (s.x[0], 2 * math.degrees(math.atan(W / 2 / s.x[0])), s.x[1], np.median(np.abs(s.fun))))
