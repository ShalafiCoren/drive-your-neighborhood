# -*- coding: utf-8 -*-
"""A que altura va la camara: el mismo trozo de asfalto visto desde dos paradas seguidas solo coincide si la altura supuesta es la de verdad.
Se pone el suelo «desde arriba» (planta) con cada mirada y se casan los detalles. Uso: calibra_alto.py CALLE"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np

import alzado as A

M = A.miradas()
PPM = 40


def planta(v, n, x0, y0, x1, y1, hc):
    """El suelo (Z = 0) visto desde arriba, en metros del mapa."""
    W, H = int((x1 - x0) * PPM), int((y1 - y0) * PPM)
    X, Y = np.meshgrid(x0 + (np.arange(W) + .5) / PPM, y1 - (np.arange(H) + .5) / PPM)
    a, b, z = A.proyecta(v, X, Y, np.zeros_like(X), 1400, 1100, hc)
    ok = (z > .5) & (a > 5) & (a < 1395) & (b > 5) & (b < 1030)
    foto = cv2.imread(os.path.join(A.PASEO, n + ".jpg"), 0)
    im = cv2.remap(foto, np.where(ok, a, -1).astype(np.float32), np.where(ok, b, -1).astype(np.float32), cv2.INTER_AREA)
    r = np.hypot(X - v["x"], Y - v["y"])
    return cv2.createCLAHE(3, (8, 8)).apply(im), (ok & (r < 13)).astype(np.uint8) * 255


def main():
    calle = sys.argv[1]
    hc0 = 2.4
    ns = sorted(n for n in M if n.startswith(calle))
    par = sorted({n.rsplit("_", 1)[0] for n in ns})
    sift = cv2.SIFT_create(2500, contrastThreshold=.012)
    todo = []
    for s1, s2 in zip(par[:-1], par[1:]):
        for t1 in ("d1", "d2", "i1", "i2", "o"):
            for t2 in ("d1", "d2", "i1", "i2", "o"):
                a, b = s1 + "_" + t1, s2 + "_" + t2
                if a not in M or b not in M:
                    continue
                va, vb = M[a], M[b]
                base = math.hypot(va["x"] - vb["x"], va["y"] - vb["y"])
                if not 5 < base < 20:
                    continue
                cx, cy = (va["x"] + vb["x"]) / 2, (va["y"] + vb["y"]) / 2
                c = (cx - 13, cy - 13, cx + 13, cy + 13)
                (i, mi), (j, mj) = planta(va, a, *c, hc0), planta(vb, b, *c, hc0)
                if cv2.countNonZero(cv2.bitwise_and(mi, mj)) < 4 * PPM * PPM:
                    continue
                k1, d1 = sift.detectAndCompute(i, mi)
                k2, d2 = sift.detectAndCompute(j, mj)
                if d1 is None or d2 is None or len(k1) < 20 or len(k2) < 20:
                    continue
                g = [m for m, *o in cv2.BFMatcher().knnMatch(d1, d2, 2) if o and m.distance < .85 * o[0].distance]
                if len(g) < 6:
                    continue
                P, Q = np.array([k1[m.queryIdx].pt for m in g]) / PPM, np.array([k2[m.trainIdx].pt for m in g]) / PPM
                D = Q - P
                D[:, 1] *= -1
                D = D[np.hypot(*D.T) < 3]
                if len(D) < 6:
                    continue
                # el grupo mas nutrido de desplazamientos (radio 12 cm)
                n = [(np.hypot(*(D - q).T) < .12).sum() for q in D]
                m = D[np.hypot(*(D - D[int(np.argmax(n))]).T) < .12]
                if len(m) < 6 or len(m) < .12 * len(D):
                    continue
                e = np.array([vb["x"] - va["x"], vb["y"] - va["y"]]) / base
                al, tr = float(np.median(m @ e)), float(np.median(m @ np.array([-e[1], e[0]])))
                # planta supuesta r' = r*hc0/hc  ->  desplazamiento entre las dos = base*(1 - hc0/hc)
                hc = hc0 / (1 - al / base)
                todo.append((hc, len(m), tr))
                print(a, b, "casan %d de %d · corrido %.2f a lo largo, %.2f de lado · alto de camara %.3f" % (len(m), len(D), al, tr, hc))
    if todo:
        h = np.array(todo)
        o = np.argsort(h[:, 0])
        w = np.cumsum(h[o, 1])
        print("ALTO DE CAMARA %.3f m sobre el asfalto (mediana con peso, %d parejas; de %.2f a %.2f)" % (h[o][np.searchsorted(w, w[-1] / 2), 0], len(h), *np.percentile(h[:, 0], [15, 85])))


if __name__ == "__main__":
    main()
