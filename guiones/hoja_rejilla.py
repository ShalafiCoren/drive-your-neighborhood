# -*- coding: utf-8 -*-
"""Un trozo de la foto, ya en el marco del mapa, con rejilla de metros, para leer a ojo dónde está cada cosa.
Uso: python -I hoja_rejilla.py x0 y0 x1 y1 píxeles_por_metro salida.jpg [paso]"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import cv2
import numpy as np
from tiras import Foto


def hoja(foto, x0, y0, x1, y1, k, sal, paso=10):
    X, Y = np.meshgrid(np.arange(x0, x1, 1 / k), np.arange(y1, y0, -1 / k))
    a = foto.color(X, Y).copy()
    b = a.copy()
    for x in range(int(np.ceil(x0 / paso) * paso), int(x1) + 1, paso):
        u = int((x - x0) * k)
        cv2.line(b, (u, 0), (u, a.shape[0]), (255, 255, 255) if x % (5 * paso) else (0, 255, 255), 1)
    for y in range(int(np.ceil(y0 / paso) * paso), int(y1) + 1, paso):
        v = int((y1 - y) * k)
        cv2.line(b, (0, v), (a.shape[1], v), (255, 255, 255) if y % (5 * paso) else (0, 255, 255), 1)
    a = cv2.addWeighted(a, .55, b, .45, 0)
    for x in range(int(np.ceil(x0 / paso) * paso), int(x1) + 1, paso):
        cv2.putText(a, str(x), (int((x - x0) * k) + 2, 12), 0, .42, (0, 255, 255), 1, cv2.LINE_AA)
    for y in range(int(np.ceil(y0 / paso) * paso), int(y1) + 1, paso):
        cv2.putText(a, str(y), (2, int((y1 - y) * k) - 3), 0, .42, (0, 255, 255), 1, cv2.LINE_AA)
    cv2.imencode(".jpg", a, [1, 90])[1].tofile(sal)
    print(sal, a.shape[:2])


if __name__ == "__main__":
    v = sys.argv
    hoja(Foto(), *[float(q) for q in v[1:6]], v[6], int(v[7]) if len(v) > 7 else 10)
