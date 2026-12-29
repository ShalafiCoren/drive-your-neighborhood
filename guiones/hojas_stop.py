# -*- coding: utf-8 -*-
"""Hojas para mirar a ojo las líneas de parar que encuentra marcas.py. Cada recorte va girado: la línea candidata queda horizontal, en el centro, con dos marcas amarillas en sus puntas.
Uso: python -I hojas_stop.py salida_ [todas]"""
import glob
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import cv2
import numpy as np
from tiras import Foto

L = c.lee_json(os.path.join(c.BAJADO, "limpio", "stop_sin_ver.json")) if "--sin-ver" in sys.argv else []
for f in [] if "--sin-ver" in sys.argv else sorted(glob.glob(os.path.join(c.DATOS, "marcas", "*.json"))):
    for q in c.lee_json(f):
        if q["tipo"] == "stop" and not q.get("a_mano"):
            L.append(q["linea"])
foto, lado, k, col = Foto(), 14., 10.2, 12
n, por, idx = int(lado * k), 12 * 9, {}
for h in range(0, len(L), por):
    filas = []
    for f in range(h, min(h + por, len(L)), col):
        fila = []
        for i in range(f, f + col):
            if i >= min(h + por, len(L)):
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
                cv2.line(im, (x, n // 2 - 5), (x, n // 2 + 5), (0, 255, 255), 1)
            cv2.putText(im, "%d" % i, (3, 13), 0, .45, (0, 0, 0), 3)
            cv2.putText(im, "%d" % i, (3, 13), 0, .45, (255, 255, 255), 1)
            fila.append(cv2.copyMakeBorder(im, 2, 2, 2, 2, cv2.BORDER_CONSTANT))
            idx[i] = "%.0f_%.0f" % tuple(m)
        filas.append(np.hstack(fila))
    cv2.imencode(".jpg", np.vstack(filas), [1, 88])[1].tofile("%s%d.jpg" % (sys.argv[1], h // por))
c.guarda_json(sys.argv[1] + "indice.json", idx)
print(len(L), "líneas en", math.ceil(len(L) / por), "hojas")
