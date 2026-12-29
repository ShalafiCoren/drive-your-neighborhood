# -*- coding: utf-8 -*-
"""Una ventana de la foto, sola y con lo que dice la red encima, con regla para apuntar sitios a ojo (metros de la foto).

Uso: python -I arboles_ventana.py x0 y0 lado salida.jpg [corte] [solo]      verde = otro, naranja = pino, rosa = palmera, azul = ciprés; el número es su orden"""
import glob
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arboles_ver as V
import comun as c
import numpy as np
import cv2


def lee(x0, y0, x1, y1, corte):
    """Las de la red en la ventana, de norte a sur: [x, y, R, p, clase]"""
    L = []
    for e in range(int((x0 + c.E0) // 1000) * 1000, int(x1 + c.E0) + 1, 1000):
        for n in range(int((y0 + c.N0) // 1000) * 1000, int(y1 + c.N0) + 1, 1000):
            f = os.path.join(V.HECHO, "red_%d_%d.json" % (e, n))
            for x, y, R, p, pi, pa, ci in (c.lee_json(f) if os.path.exists(f) else []):
                if x0 <= x < x1 and y0 <= y < y1 and p >= corte:
                    L.append((x, y, R, p, "pino" if pi > .5 else "palmera" if pa > .45 else "cipres" if ci > .5 else "otro"))
    L.sort(key=lambda t: (-round(t[1] / 6), t[0]))
    return L


COL = {"otro": (80, 255, 80), "pino": (0, 160, 255), "palmera": (255, 80, 255), "cipres": (255, 220, 0)}

if __name__ == "__main__":
    x0, y0, lado = [float(q) for q in sys.argv[1:4]]
    corte = float(sys.argv[5]) if len(sys.argv) > 5 else .3
    n = 1000
    im = cv2.resize(V.trozo(x0, y0, x0 + lado, y0 + lado, .125), (n, n), interpolation=cv2.INTER_AREA if lado > 125 else cv2.INTER_CUBIC)
    im = cv2.convertScaleAbs(im, alpha=1.15, beta=5)
    a = im.copy()
    k = n / lado
    L = lee(x0, y0, x0 + lado, y0 + lado, corte)
    for i, (x, y, R, p, e) in enumerate(L):
        q = (int((x - x0) * k), int((y0 + lado - y) * k))
        cv2.circle(a, q, max(3, int(R * k)), COL[e], 1 if p < .4 else 2)
        cv2.putText(a, str(i), (q[0] - 7, q[1] + 4), 0, .36, (0, 0, 0), 3)
        cv2.putText(a, str(i), (q[0] - 7, q[1] + 4), 0, .36, (255, 255, 255), 1)
    for z in (im, a):
        for m in range(0, int(lado) + 1, 10):
            t = int(m * k)
            cv2.line(z, (t, 0), (t, 8 if m % 50 else 16), (0, 0, 255), 1)
            cv2.line(z, (0, n - t), (8 if m % 50 else 16, n - t), (0, 0, 255), 1)
            cv2.putText(z, str(m), (t + 2, 20), 0, .33, (0, 0, 255), 1)
            cv2.putText(z, str(m), (10, n - t - 2), 0, .33, (0, 0, 255), 1)
    cv2.imencode(".jpg", np.hstack([im, np.zeros((n, 6, 3), np.uint8), a]) if "solo" not in sys.argv else a, [1, 86])[1].tofile(sys.argv[4])
    print(len(L), "en la ventana")
