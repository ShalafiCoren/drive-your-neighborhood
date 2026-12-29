# -*- coding: utf-8 -*-
"""Varias lupas en una hoja. Uso: python -I suelos_lupas.py SALIDA lado_m x,y [x,y …]"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from suelos_comun import *
if __name__ == "__main__":
    L = float(sys.argv[2])
    T, n, r = 380, 4, []
    for a in sys.argv[3:]:
        x, y = [float(v) for v in a.split(",")]
        im = cv2.resize(foto1(x - L / 2, y - L / 2, x + L / 2, y + L / 2, .25), (T, T), interpolation=cv2.INTER_AREA)
        cv2.putText(im, a, (4, 14), 0, .45, (0, 0, 0), 3)
        cv2.putText(im, a, (4, 14), 0, .45, (0, 255, 255), 1)
        cv2.drawMarker(im, (T // 2, T // 2), (0, 255, 255), cv2.MARKER_CROSS, 10)
        r.append(im)
    while len(r) % min(n, len(r)):
        r.append(np.zeros((T, T, 3), np.uint8))
    m = min(n, len(r))
    print(guarda_img(sys.argv[1] + ".jpg", np.vstack([np.hstack(r[i:i + m]) for i in range(0, len(r), m)]), 90))
