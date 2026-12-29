# -*- coding: utf-8 -*-
"""Los recortes dudosos de hojas_stop.py, más grandes. Uso: python -I lupa_stop.py salida.jpg 3,5,14"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import cv2
import numpy as np
from tiras import Foto

L = c.lee_json(os.path.join(c.BAJADO, "limpio", "stop_sin_ver.json"))
Q = [int(q) for q in sys.argv[2].split(",")]
foto, lado, k, col = Foto(), 16., 18, 6
n, filas = int(lado * k), []
for h in range(0, len(Q), col):
    fila = []
    for i in (Q[h:h + col] + [None] * col)[:col]:
        if i is None:
            fila.append(np.zeros((n + 4, n + 4, 3), np.uint8))
            continue
        a, b = np.array(L[i][0]), np.array(L[i][-1])
        m, d = (a + b) / 2, np.hypot(*(b - a))
        u = (b - a) / d
        v = np.array([-u[1], u[0]])
        U, V = np.meshgrid((np.arange(n) + .5) / k - lado / 2, lado / 2 - (np.arange(n) + .5) / k)
        im = cv2.convertScaleAbs(foto.color(m[0] + u[0] * U + v[0] * V, m[1] + u[1] * U + v[1] * V), alpha=1.3, beta=0)
        for s in (-1, 1):
            x = int(n / 2 + s * (d / 2 + .25) * k)
            cv2.line(im, (x, n // 2 - 8), (x, n // 2 + 8), (0, 255, 255), 1)
        for g, w in (((0, 0, 0), 4), ((255, 255, 255), 1)):
            cv2.putText(im, "%d (%.0f, %.0f)" % (i, m[0], m[1]), (4, 18), 0, .55, g, w)
        fila.append(cv2.copyMakeBorder(im, 2, 2, 2, 2, cv2.BORDER_CONSTANT))
    filas.append(np.hstack(fila))
cv2.imencode(".jpg", np.vstack(filas), [1, 90])[1].tofile(sys.argv[1])
