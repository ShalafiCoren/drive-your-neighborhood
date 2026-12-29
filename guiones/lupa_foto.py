# -*- coding: utf-8 -*-
"""Un trozo de la foto aérea tal cual (sin encajar), con una rejilla fina. Uso: python -I lupa_foto.py x0 y0 x1 y1 píxeles salida.jpg [rejilla]"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np
from tiras import Foto
x0, y0, x1, y1 = [float(v) for v in sys.argv[1:5]]
W = int(sys.argv[5])
k = W / (x1 - x0)
H = int((y1 - y0) * k)
X, Y = np.meshgrid(x0 + (np.arange(W) + .5) / k, y1 - (np.arange(H) + .5) / k)
im = cv2.convertScaleAbs(Foto(encajada=False).color(X, Y), alpha=1.25, beta=6)
p = float(sys.argv[7]) if len(sys.argv) > 7 else 5
for x in np.arange(np.ceil(x0 / p) * p, x1, p):
    u = int((x - x0) * k)
    cv2.line(im, (u, 0), (u, 9), (0, 255, 255), 1)
    cv2.putText(im, "%g" % x, (u + 3, 14), 0, .42, (0, 0, 0), 3)
    cv2.putText(im, "%g" % x, (u + 3, 14), 0, .42, (0, 255, 255), 1)
for y in np.arange(np.ceil(y0 / p) * p, y1, p):
    v = int((y1 - y) * k)
    cv2.line(im, (0, v), (9, v), (0, 255, 255), 1)
    cv2.putText(im, "%g" % y, (12, v + 4), 0, .42, (0, 0, 0), 3)
    cv2.putText(im, "%g" % y, (12, v + 4), 0, .42, (0, 255, 255), 1)
cv2.imencode(".jpg", im, [1, 90])[1].tofile(sys.argv[6])
