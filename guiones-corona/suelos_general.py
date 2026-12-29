# -*- coding: utf-8 -*-
"""Vista de conjunto de suelos_final.pkl. Uso: python -I suelos_general.py SALIDA [x0 y0 x1 y1] [m/px] [alfa]"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from suelos_comun import *
import pickle
if __name__ == "__main__":
    a = [float(v) for v in sys.argv[2:]]
    x0, y0, x1, y1 = a[:4] if len(a) >= 4 else (X0, Y0, X1, Y1)
    k = a[4] if len(a) > 4 else (x1 - x0) / 1500
    q = pickle.load(open(os.path.join(c.BAJADO, "limpio", "suelos_final.pkl"), "rb"))
    l = [(z[0], g) for z, g in zip(q["k"], shapely.from_wkb(q["g"]))]
    im = cv2.resize(np.asarray(foto2()), None, fx=2 / k, fy=2 / k, interpolation=cv2.INTER_AREA) if len(a) < 4 else foto1(x0, y0, x1, y1, k)
    print(guarda_img(sys.argv[1] + ".jpg", leyenda(pinta(l, x0, y0, x1, y1, k, a[5] if len(a) > 5 else .5, im=im, bordes=False)), 88))
