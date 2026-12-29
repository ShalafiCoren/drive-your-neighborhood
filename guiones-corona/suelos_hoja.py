# -*- coding: utf-8 -*-
"""Hoja con los sitios marcados a mano, por clase, para ver si están bien. Uso: python -I suelos_hoja.py SALIDA clase [clase…]"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from suelos_comun import *
import suelos_puntos as P

if __name__ == "__main__":
    q = [(i, p) for i, p in enumerate(P.puntos(True)) if p[0] in sys.argv[2:]]
    n, T = 16, 96
    q.sort(key=lambda v: (v[1][1] // 1000, v[1][2] // 1000))
    im = np.zeros(((len(q) + n - 1) // n * T, n * T, 3), np.uint8)
    for z, (i, (u, x, y)) in enumerate(q):
        a = foto1(x - 24, y - 24, x + 24, y + 24, .5)
        cv2.circle(a, (48, 48), 18, (0, 255, 255), 1)
        cv2.putText(a, u + str(i), (2, 11), 0, .36, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(a, u + str(i), (2, 11), 0, .36, (255, 255, 255), 1, cv2.LINE_AA)
        im[z // n * T:z // n * T + T, z % n * T:z % n * T + T] = a
    print(guarda_img(sys.argv[1] + ".jpg", im, 88), im.shape, len(q))
