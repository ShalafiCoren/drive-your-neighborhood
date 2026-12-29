# -*- coding: utf-8 -*-
"""Cuanto mas alta esta la acera de una casa que el asfalto por donde iba la camara, segun el laser de 2016.

En la avenida la acera de las casas esta entre 15 y 40 cm por encima del carril: sin esto, la regla del alzado se va eso mismo.
Uso: nivel.py prepara        saca los puntos de suelo de la zona a miradas/suelo_laser.npz (una vez)
     nivel.py REF FRENTE     dice la altura de la camara sobre la acera de esa casa, mirada a mirada
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

import red

FICHERO = os.path.join(red.RAIZ, "suelo_laser.npz")
_p = None


def puntos():
    global _p
    if _p is None:
        _p = np.load(FICHERO)["p"] if os.path.exists(FICHERO) else np.zeros((0, 3), "f4")
    return _p


def asfalto(x, y, r=2.4):
    P = puntos()
    w = (np.abs(P[:, 0] - x) < r) & (np.abs(P[:, 1] - y) < r)
    return float(np.median(P[w, 2])) if w.sum() >= 4 else None


def acera(p, u, n, L, sc):
    """Altura del suelo delante de la tapia, en los 8 metros a cada lado de `sc` (pie de la camara en la tapia)."""
    P = puntos()
    s = (P[:, 0] - p[0]) * u[0] + (P[:, 1] - p[1]) * u[1]
    d = (P[:, 0] - p[0]) * n[0] + (P[:, 1] - p[1]) * n[1]          # hacia la calle
    sc = min(max(sc, 0), L)
    for ancho, largo in ((1.5, 8), (1.5, 16), (2.2, 16)):
        w = (np.abs(s - sc) < largo) & (s > -1) & (s < L + 1) & (d > .05) & (d < ancho)
        if w.sum() >= 5:
            return float(np.median(P[w, 2]))
    return None


def camara(v, p, u, n, L, sobre_asfalto):
    """Altura de la camara sobre la acera de esa tapia; None si el laser no lo dice."""
    a = asfalto(v["x"], v["y"])
    b = acera(p, u, n, L, (v["x"] - p[0]) * u[0] + (v["y"] - p[1]) * u[1])
    if a is None or b is None or abs(b - a) > .9:
        return None
    return sobre_asfalto + a - b


def prepara():
    sys.path.insert(0, os.path.join(os.path.dirname(red.RAIZ), "guiones"))
    import glob
    import comun as c
    import laspy
    l = []
    for f in sorted(glob.glob(os.path.join(c.BAJADO, "lidar", "listo", "nube_2016_*.laz"))):
        q = laspy.read(f)
        k = np.asarray(q.classification) == 2
        l.append(np.c_[q.x[k] - c.E0, q.y[k] - c.N0, q.z[k]])
    P = np.concatenate(l).astype("f4")
    P = P[(P[:, 0] > -450) & (P[:, 0] < 950) & (P[:, 1] > -950) & (P[:, 1] < 200)]
    np.savez_compressed(FICHERO, p=P)
    print(len(P), "puntos de suelo")


if __name__ == "__main__":
    if sys.argv[1] == "prepara":
        prepara()
    else:
        import json
        import alzado as A
        b = json.load(open(os.path.join(red.RAIZ, "base.json"), encoding="utf-8"))
        ref = next(k for k in b if k.startswith(sys.argv[1]))
        f = next(f for f in b[ref]["frentes"] if f["nombre"] == sys.argv[2])
        for c in A.candidatas(*f["linea"], cerca=40)[0]:
            print(c["n"], "camara a %.2f m sobre la acera de la casa" % c["v"]["hc"], "a %.1f m" % c["fuera"])
