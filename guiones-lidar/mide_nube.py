# -*- coding: utf-8 -*-
"""Junta los trozos bajados de la nube I3S, los pasa a EPSG:25830, los recorta a un rectángulo y mide densidad, clases y suelo.

    python -I mide_nube.py CARPETA E0 N0 E1 N1 [SALIDA.laz]
"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import lepcc
from baja_nube import elige
from pyproj import Transformer

NOMBRE = {0: "sin clasificar", 1: "sin asignar", 2: "suelo", 3: "vegetación baja", 4: "vegetación media", 5: "vegetación alta", 6: "edificio", 7: "ruido",
          8: "clave", 9: "agua", 12: "solape", 18: "ruido alto"}


def junta(carpeta, e0, n0, e1, n1):
    _, hojas = elige(carpeta, e0, n0, e1, n1)
    t = Transformer.from_crs(3857, 25830, always_xy=True)
    P, C, R, falta = [], [], [], 0
    for h in hojas:
        b = [os.path.join(carpeta, "nodos", "%d_%d.bin" % (h["id"], q)) for q in (0, 8, 32)]
        if not (os.path.exists(b[0]) and os.path.exists(b[1])):
            falta += 1
            continue
        p, _ = lepcc.xyz(open(b[0], "rb").read())
        E, N = t.transform(p[:, 0], p[:, 1])
        d = (E >= e0) & (E < e1) & (N >= n0) & (N < n1)
        P.append(np.c_[E, N, p[:, 2]][d])
        C.append(np.frombuffer(open(b[1], "rb").read(), np.uint8)[d])
        R.append(np.frombuffer(open(b[2], "rb").read(), np.uint8)[d] if os.path.exists(b[2]) else np.zeros(d.sum(), np.uint8))
    return np.concatenate(P), np.concatenate(C), np.concatenate(R), falta


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    e0, n0, e1, n1 = map(float, sys.argv[2:6])
    P, C, R, falta = junta(sys.argv[1], e0, n0, e1, n1)
    ha = (e1 - e0) * (n1 - n0)
    print("puntos %d en %.2f km2 -> %.3f p/m2; trozos sin bajar: %d" % (len(P), ha / 1e6, len(P) / ha, falta))
    u = np.unique(P.round(3), axis=0)
    print("puntos distintos: %d (repetidos %d)" % (len(u), len(P) - len(u)))
    pr = R & 15
    print("primeros retornos: %d -> %.3f p/m2" % ((pr == 1).sum(), (pr == 1).sum() / ha))
    for c, n in zip(*np.unique(C, return_counts=True)):
        z = P[C == c, 2]
        print("  clase %2d %-18s %8d  %5.1f %%  z p5 %.2f mediana %.2f p95 %.2f" % (c, NOMBRE.get(int(c), "?"), n, 100 * n / len(C), *np.percentile(z, [5, 50, 95])))
    H = np.histogram2d(P[:, 0], P[:, 1], bins=[np.arange(e0, e1 + 1, 50), np.arange(n0, n1 + 1, 50)])[0] / 2500
    print("densidad por cuadros de 50 m: p5 %.3f p25 %.3f mediana %.3f p75 %.3f p95 %.3f" % tuple(np.percentile(H, [5, 25, 50, 75, 95])))
    # distancia al vecino más próximo, de primeros retornos
    from scipy.spatial import cKDTree
    q = P[pr == 1][:, :2]
    d = cKDTree(q).query(q, k=2)[0][:, 1]
    print("distancia al vecino (1er retorno): p5 %.2f mediana %.2f p95 %.2f m" % tuple(np.percentile(d, [5, 50, 95])))
